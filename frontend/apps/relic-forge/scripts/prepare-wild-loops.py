"""Convert all 10 4K chroma-keyed Google Flow character MP4 clips (6 Wild breathing
loops, 2 left-side stage companion loops, and 2 winning celebration animations)
into transparent RGBA static WebP sprite sheets (`<key>-sheet.webp`), static RGBA
stills (`<key>-still.webp`), and metadata (`src/petal/wild-sheets.json`) for
60Hz/120Hz-vsync-aligned `<canvas>` playback over the native room backgrounds.

Pipeline features:
- 4K (3840x2160) -> 1280x720 INTER_AREA 4:4:4 chroma supersampling (eliminates
  H.264 4:2:0 2x2 chroma stair-stepping before matting).
- Coarse-to-fine normalized-convolution local background estimation (handles flat
  green screens, radial spotlight streaks, and cyclorama floor gradients) with
  Vlahos linear green-excess matting, targeted garment/leaf protection, pre-polish
  clamped color unmixing, and Keeper white-canvas crevice inversion.
- Planted-foot optical-flow camera drift cancellation + union-bounds framing +
  motion-adaptive 3-tap temporal edge stabilization + 2x Farneback optical-flow
  loop bridges.

Usage:
    python scripts/prepare-wild-loops.py
"""
import json
import math
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DRIVE_DIR = ROOT / 'art' / 'sources' / 'flow-wilds' / 'drive'
OUT_DIR = ROOT / 'static' / 'art' / 'wild'
META_PATH = ROOT / 'src' / 'petal' / 'wild-sheets.json'

WILD_W, WILD_H = 360, 508
STAGE_W, STAGE_H = 384, 576
WIN_W, WIN_H = 408, 510  # raised arms: a squarer frame that the figure fills (70 frames stay under MAX_SHEET_DIM)
# Every clip is keyed at 1440p and saved twice: an HD sheet, used wherever the character is drawn
# big enough to show it, and the normal sheet, which is the HD cut scaled down.
HD_SCALE = 1.5
# Phones: a third, small sheet with the hair-thin highlights calmed (see small_frame).
SM_SCALE = 0.6
FRAME_MS = 50  # Exact 3x 16.67ms refresh on 60Hz / 6x on 120Hz displays
SWAY_MS = 1000 / 30
MAX_SHEET_DIM = 4096

# (key, filename, role, h_frac, start_frame, end_frame, seam_k)
# roles:
#   'wild'       -> 360x508, planted feet stabilized, optical-flow loop bridge, contact shadow
#   'walk'       -> 384x576, free walking stride, pose-matched cut (seam_k=0), no contact shadow
#   'sway'       -> 384x576, planted feet stabilized, no contact shadow; one swing between two still
#                   poses, resampled to 30 fps and played there and back, so there is no seam at all
CLIPS = [
    ('bloom-grandma',       '01_breathing_c2175719_4K.mp4',         'wild',       0.74, 30, 68, 9),
    ('bloom-gnome',         '08_breathing_16558a5b_4K.mp4',         'wild',       0.65, 21, 91, 9),
    ('bloom-traveler',      '03_little_bro_breath_35d6eee3_4K.mp4', 'wild',       0.79, 37, 85, 7),
    ('blight-skull',        '10_breathing_c62b45b0_4K.mp4',         'wild',       0.71, 15, 64, 6),
    ('blight-brute',        '09_breathing_a41aeec9_4K.mp4',         'wild',       0.75,  0, 47, 8),
    ('blight-keeper',       '07_breathing_8187b912_4K.mp4',         'wild',       0.81, 10, 81, 8),
    ('bloom-stage-bro',     '02_left_bro_run_7c5c73a6_4K.mp4',      'walk',       0.94, 14, 44, 0),
    ('blight-stage-keeper', '04_moving_staff_82280a29_4K.mp4',      'sway',       0.95, 35, 68, 0),
]


def smoothstep(edge0: float | np.ndarray, edge1: float | np.ndarray, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / np.maximum(edge1 - edge0, 1e-5), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def estimate_local_bg(f_bgr: np.ndarray, bg_weight: np.ndarray) -> np.ndarray:
    """Coarse-to-fine normalized convolution at 1/8 scale: reconstructs local green screen across character & gaps."""
    h, w = f_bgr.shape[:2]
    sw, sh = 160, 90
    small_f = cv2.resize(f_bgr, (sw, sh), interpolation=cv2.INTER_AREA)
    small_w = cv2.resize(bg_weight, (sw, sh), interpolation=cv2.INTER_AREA)
    small_w = cv2.erode(small_w, np.ones((3, 3), np.uint8), iterations=1)
    w3 = small_w[:, :, None]
    wf = small_f * w3

    def norm_blur(sigma: float) -> tuple[np.ndarray, np.ndarray]:
        num = cv2.GaussianBlur(wf, (0, 0), sigma)
        den = cv2.GaussianBlur(small_w, (0, 0), sigma)[:, :, None]
        return num / np.maximum(den, 1e-4), den

    bg_coarse, _ = norm_blur(32.0)
    bg_mid, den_mid = norm_blur(11.0)
    bg_fine, den_fine = norm_blur(3.2)

    out = bg_coarse
    w_mid = smoothstep(0.04, 0.22, den_mid)
    out = out * (1.0 - w_mid) + bg_mid * w_mid
    w_fine = smoothstep(0.12, 0.45, den_fine)
    out = out * (1.0 - w_fine) + bg_fine * w_fine

    return cv2.resize(out, (w, h), interpolation=cv2.INTER_CUBIC)


# What each clip draws outside its ink outline: the gnome a ragged white rim with loose dark bits
# (clean_outline), most others a thin even halo (peel_halo). The brute has neither, and peeling
# would eat into his light-edged hat and fist.
RIMMED = ('bloom-gnome',)
CLEAN = ('blight-brute',)


def peel_halo(alpha: np.ndarray, lum: np.ndarray, light: float) -> np.ndarray:
    """Peel light pixels inward from the silhouette until ink is reached (at most 5 px of 1440p)."""
    solid = alpha > 0.35
    cross = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    for _ in range(5):
        inner = cv2.erode(solid.astype(np.uint8), cross).astype(bool)
        solid = solid & (inner | (lum <= light))
    return np.minimum(alpha, smoothstep(0.25, 0.9, cv2.GaussianBlur(solid.astype(np.float32), (3, 3), 0.8)))


def clean_outline(
    alpha: np.ndarray, r: np.ndarray, g: np.ndarray, b: np.ndarray, white: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """End the figure on its own ink outline (1440p pixels).

    These clips draw a thin, ragged white rim outside the black outline, with loose dark bits beyond
    it. `white` marks near-white pixels of the original frame; only those hugging the edge with ink
    right behind them are rim. What lies outside the rim goes with it; nothing else is touched.
    """
    disc = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    solid = (alpha > 0.35).astype(np.uint8)
    depth = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    ink_behind = cv2.dilate(np.where(lum < 60.0, depth, 0.0).astype(np.float32), disc(9)) > depth + 0.8
    seed = (solid > 0) & white & (depth <= 6.0) & ink_behind
    # The rim fades out over a pixel: take its light neighbours too, but never the ink itself.
    rim = seed | ((solid > 0) & (cv2.dilate(seed.astype(np.uint8), disc(3)) > 0) & (lum > 62.0) & (depth <= 7.0))
    rim_depth = cv2.dilate(np.where(rim, depth, 0.0).astype(np.float32), disc(7))
    outside = (solid > 0) & (depth <= 5.0) & (rim_depth > depth + 0.3)
    cut = rim | outside
    kept = ((solid > 0) & ~cut).astype(np.uint8)
    # Loose bits the cut left floating.
    n, labels, stats, _ = cv2.connectedComponentsWithStats(kept, connectivity=8)
    near_cut = cv2.dilate(cut.astype(np.uint8), disc(5)) > 0
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 90 and near_cut[labels == i].any():
            kept[labels == i] = 0
    touched = cv2.dilate(cut.astype(np.uint8), disc(5)) > 0
    smooth = smoothstep(0.28, 0.74, cv2.GaussianBlur(kept.astype(np.float32), (0, 0), 1.2))
    out = np.where(touched, np.minimum(smooth, 1.0), alpha)
    # New edge pixels take the colour of the nearest kept one, so no white bleeds back in.
    core = cv2.erode(kept, disc(3))
    _, near = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core)
    order = np.zeros(int(near.max()) + 1, dtype=np.int64)
    order[near[ys, xs]] = np.arange(len(ys))
    pick = order[near]
    recolour = touched & (core == 0)
    r, g, b = (np.where(recolour, c[ys[pick], xs[pick]], c) for c in (r, g, b))
    return out.astype(np.float32), r, g, b


def key_4k_universal(bgr_4k: np.ndarray, key: str, k: int = 1) -> np.ndarray:
    """Downsample 4K -> 1280x720 (k=2: 2560x1440 for HD) and extract anti-aliased RGBA.

    Pixel distances below are written for 720p and scale with k.
    """
    bgr = cv2.resize(bgr_4k, (1280 * k, 720 * k), interpolation=cv2.INTER_AREA)
    h, w = bgr.shape[:2]
    f = bgr.astype(np.float32)
    b, g, r = f[:, :, 0], f[:, :, 1], f[:, :, 2]

    rb_max = np.maximum(r, b)
    g_exc = g - rb_max
    g_dom = g_exc / np.maximum(g, 1.0)

    is_bloom = key.startswith('bloom')

    # Gnome's potted flower leaves sit on viewer's LEFT in the 4K clip (x: 0.32..0.48, y: 0.24..0.52)
    leaf_guard = np.zeros((h, w), dtype=np.float32)
    if key == 'bloom-gnome':
        box = np.zeros((h, w), dtype=np.float32)
        box[int(h * 0.24) : int(h * 0.52), int(w * 0.32) : int(w * 0.48)] = 1.0
        box = cv2.GaussianBlur(box, (11, 11), 3.0)
        leaf_guard = box * smoothstep(30.0, 46.0, b)
    if key == 'bloom-traveler':
        # His irises are green: without this they are keyed out as if they were green screen
        # (one turned into a hole, the other black). The box lies fully inside the face.
        box = np.zeros((h, w), dtype=np.float32)
        box[int(h * 0.215) : int(h * 0.295), int(w * 0.436) : int(w * 0.486)] = 1.0
        leaf_guard = cv2.GaussianBlur(box, (7, 7), 1.6)

    pine_seed_block = np.zeros((h, w), dtype=np.float32)
    if key == 'bloom-grandma':
        pine_seed_block = smoothstep(-10.0, 4.0, b - r) * (1.0 - smoothstep(120.0, 155.0, g))

    bg_seed = smoothstep(0.36, 0.52, g_dom) * smoothstep(38.0, 72.0, g_exc) * (1.0 - leaf_guard) * (1.0 - pine_seed_block)
    bg_local = estimate_local_bg(f, bg_seed)
    bg_b, bg_g, bg_r = bg_local[:, :, 0], bg_local[:, :, 1], bg_local[:, :, 2]
    bg_exc_local = np.maximum(28.0, bg_g - np.maximum(bg_r, bg_b))

    # 1. Vlahos linear green-excess matte
    exc_ratio = g_exc / bg_exc_local
    alpha_raw = 1.0 - smoothstep(0.08, 0.86, exc_ratio)

    # 2. Targeted foreground green-garment guards (Bloom olive cloth, Gnome leaves, Grandma pine coat & socks)
    if is_bloom:
        olive_guard = smoothstep(15.0, 30.0, r - b) * (1.0 - smoothstep(0.24, 0.38, (g - r) / np.maximum(g, 1.0)))
        alpha_raw = np.maximum(alpha_raw, olive_guard)
        alpha_raw = np.maximum(alpha_raw, leaf_guard)
        if key == 'bloom-grandma':
            alpha_raw = np.maximum(alpha_raw, pine_seed_block)

    # 3. Clear green floor shadows & bright cyclorama spotlight streaks
    f_sum = np.maximum(r + g + b, 1.0)
    bg_sum = np.maximum(bg_r + bg_g + bg_b, 1.0)
    norm_cd = np.sqrt(
        ((r / f_sum) - (bg_r / bg_sum)) ** 2
        + ((g / f_sum) - (bg_g / bg_sum)) ** 2
        + ((b / f_sum) - (bg_b / bg_sum)) ** 2
    )
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    min_lum = 0.36 - 0.24 * smoothstep(0.72, 0.86, yy)
    shadow_clear = (
        (1.0 - smoothstep(0.045, 0.080, norm_cd))
        * smoothstep(min_lum, min_lum + 0.16, g / np.maximum(bg_g, 1.0))
        * (1.0 - leaf_guard)
        * (1.0 - pine_seed_block)
    )
    streak_clear = smoothstep(0.52, 0.66, g_dom) * (1.0 - smoothstep(0.055, 0.095, norm_cd)) * (1.0 - leaf_guard)
    alpha_raw *= (1.0 - np.maximum(shadow_clear, streak_clear))

    # 4. Unmix RGB BEFORE contour alpha-polish using safe alpha floor & local interior RGB ceiling
    a_unmix = np.maximum(alpha_raw, 0.30)
    w_unmix = 1.0 - smoothstep(0.75, 0.98, alpha_raw)
    r_u = r * (1.0 - w_unmix) + ((r - (1.0 - alpha_raw) * bg_r) / a_unmix) * w_unmix
    g_u = g * (1.0 - w_unmix) + ((g - (1.0 - alpha_raw) * bg_g) / a_unmix) * w_unmix
    b_u = b * (1.0 - w_unmix) + ((b - (1.0 - alpha_raw) * bg_b) / a_unmix) * w_unmix

    k5 = np.ones((4 * k + 1, 4 * k + 1), np.uint8)
    r_cap_local = cv2.dilate(np.where(alpha_raw > 0.80, r, 0.0).astype(np.float32), k5)
    b_cap_local = cv2.dilate(np.where(alpha_raw > 0.80, b, 0.0).astype(np.float32), k5)
    has_interior = (r_cap_local > 1.0) | (b_cap_local > 1.0)
    r_u = np.where(has_interior & (alpha_raw < 0.85), np.minimum(r_u, np.maximum(r, r_cap_local)), r_u)
    b_u = np.where(has_interior & (alpha_raw < 0.85), np.minimum(b_u, np.maximum(b, b_cap_local)), b_u)

    # 5. Anti-aliased contour polish (preserving soft bright breath mist on Blight)
    is_smoke = (not is_bloom) & (alpha_raw > 0.04) & (alpha_raw < 0.72) & (rb_max > 75.0)
    alpha_blur = cv2.GaussianBlur(alpha_raw.astype(np.float32), (3, 3), 0.85) if k == 1 else cv2.GaussianBlur(alpha_raw.astype(np.float32), (5, 5), 1.1)
    lo_edge, hi_edge = (0.30, 0.80) if is_bloom else (0.42, 0.86)
    alpha = np.where(is_smoke, alpha_raw, smoothstep(lo_edge, hi_edge, alpha_blur))

    # Remove isolated background dust (< 40px)
    _, solid = cv2.threshold(np.clip(alpha * 255.0, 0, 255).astype(np.uint8), 18, 255, cv2.THRESH_BINARY)
    num_l, labels, stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    keep = np.zeros_like(solid, dtype=np.float32)
    for lbl in range(1, num_l):
        if stats[lbl, cv2.CC_STAT_AREA] >= (200 if key == 'blight-keeper' else 40) * k * k:
            keep[labels == lbl] = 1.0
    alpha *= cv2.GaussianBlur(keep, (5, 5), 1.0)

    # 6. Distance-field inward green spill suppression (& Keeper white-canvas crevice inversion)
    fg_mask = (alpha >= 0.20).astype(np.uint8)
    dist_in = cv2.distanceTransform(fg_mask, cv2.DIST_L2, 5)
    ring = 1.0 - smoothstep(3.5 * k, 7.5 * k, dist_in)
    rb_avg = 0.53 * r_u + 0.47 * b_u

    if key == 'bloom-grandma':
        is_cool_coat = smoothstep(-6.0, 8.0, b_u - r_u) * (1.0 - smoothstep(88.0, 132.0, g_u))
        rb_cap = rb_avg * (1.0 - is_cool_coat) + (np.maximum(r_u, b_u) * 1.24) * is_cool_coat
        g_final = g_u * (1.0 - ring) + np.minimum(g_u, rb_cap) * ring
    elif key == 'bloom-gnome':
        rb_cap = rb_avg * (1.0 - leaf_guard) + (np.maximum(r_u, b_u) * 1.22) * leaf_guard
        g_final = g_u * (1.0 - ring) + np.minimum(g_u, rb_cap) * ring
    elif is_bloom:
        g_final = g_u * (1.0 - ring) + np.minimum(g_u, rb_avg) * ring
    else:
        rb_m = np.maximum(r_u, b_u)
        cap_all = np.where(rb_m > 62.0, rb_m * 0.98, rb_avg)
        g_final = np.minimum(g_u, cap_all)

        if 'keeper' in key:
            w_inv = (
                (1.0 - smoothstep(9.0, 18.0, r_u - b_u))
                * smoothstep(-6.0, 2.0, g_u - r_u)
                * smoothstep(26.0, 54.0, g_final)
            )
            lum_fringe = 0.299 * r_u + 0.587 * g_final + 0.114 * b_u
            ink_alpha = 1.0 - smoothstep(32.0, 150.0, lum_fringe)
            alpha = alpha * (1.0 - w_inv) + (alpha * ink_alpha) * w_inv
            r_u = r_u * (1.0 - w_inv) + 16.0 * w_inv
            g_final = g_final * (1.0 - w_inv) + 13.0 * w_inv
            b_u = b_u * (1.0 - w_inv) + 10.0 * w_inv

    if k > 1 and key in RIMMED:
        # Near-white in the frame itself: bright in red and blue (green spills into it) and colourless.
        white = (np.minimum(r, b) > 92.0) & (np.abs(r - b) < 46.0)
        alpha, r_u, g_final, b_u = clean_outline(alpha, r_u, g_final, b_u, white)
    elif k > 1 and key not in CLEAN:
        alpha = peel_halo(alpha, 0.299 * r_u + 0.587 * g_final + 0.114 * b_u, 128.0 if is_bloom else 66.0)

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip(r_u, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip(g_final, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(b_u, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return rgba


def to_premult(rgba: np.ndarray) -> np.ndarray:
    f = rgba.astype(np.float32)
    a = f[:, :, 3:4] / 255.0
    out = np.empty_like(f)
    out[:, :, :3] = f[:, :, :3] * a
    out[:, :, 3:4] = f[:, :, 3:4]
    return out


def from_premult(pm: np.ndarray) -> np.ndarray:
    pm_c = np.clip(pm, 0.0, 255.0)
    a = pm_c[:, :, 3:4] / 255.0
    safe_a = np.maximum(a, 1.0 / 255.0)
    rgb = np.where(a > 1.5 / 255.0, pm_c[:, :, :3] / safe_a, 0.0)
    out = np.zeros(pm.shape, dtype=np.uint8)
    out[:, :, :3] = np.clip(rgb, 0.0, 255.0).astype(np.uint8)
    out[:, :, 3:4] = np.clip(pm_c[:, :, 3:4], 0.0, 255.0).astype(np.uint8)
    return out


def make_contact_shadow(char_width: float, out_w: int, out_h: int, scale: float = 1.0) -> np.ndarray:
    sh = np.zeros((out_h, out_w, 4), dtype=np.float32)
    rx = max(int(36 * scale), int(round(char_width * 0.36)))
    mask = np.zeros((out_h, out_w), dtype=np.uint8)
    cv2.ellipse(mask, (out_w // 2, int(round(out_h * 0.918))), (rx, int(round(11 * scale))), 0, 0, 360, 88, -1)
    mask = cv2.GaussianBlur(mask, (int(13 * scale) * 2 + 1, int(7 * scale) * 2 + 1), 0).astype(np.float32)
    a = mask / 255.0
    sh[:, :, 0] = 22.0 * a
    sh[:, :, 1] = 14.0 * a
    sh[:, :, 2] = 9.0 * a
    sh[:, :, 3] = mask
    return sh


def composite_over_pm(fg_pm: np.ndarray, bg_pm: np.ndarray) -> np.ndarray:
    inv_a = 1.0 - np.clip(fg_pm[:, :, 3:4] / 255.0, 0.0, 1.0)
    return fg_pm + bg_pm * inv_a


def post_despill_tile(rgba: np.ndarray, key: str, scale: float = 1.0) -> np.ndarray:
    """Gentle continuous boundary despill at final tile resolution."""
    out = rgba.astype(np.float32)
    r, g, b, a = out[:, :, 0], out[:, :, 1], out[:, :, 2], out[:, :, 3]
    fg = (a > 128.0).astype(np.uint8)
    dist = cv2.distanceTransform(fg, cv2.DIST_L2, 5)
    ring = 1.0 - smoothstep(2.0 * scale, 4.0 * scale, dist)

    rb_avg = 0.54 * r + 0.46 * b
    if key == 'bloom-grandma':
        is_cool_coat = smoothstep(-6.0, 8.0, b - r) * (1.0 - smoothstep(88.0, 132.0, g))
        cap = rb_avg * (1.0 - is_cool_coat) + (np.maximum(r, b) * 1.24) * is_cool_coat
    elif key == 'bloom-gnome':
        # Left-side flowerpot leaves in 4K Gnome clip
        h, w = a.shape
        leaf_guard = np.zeros(a.shape, dtype=np.float32)
        leaf_guard[int(h * 0.14) : int(h * 0.56), int(w * 0.02) : int(w * 0.45)] = 1.0
        leaf_guard = cv2.GaussianBlur(leaf_guard, (9, 9), 2.5)
        cap = rb_avg * (1.0 - leaf_guard) + (np.maximum(r, b) * 1.22) * leaf_guard
    elif key.startswith('bloom'):
        cap = rb_avg
    else:
        rb_m = np.maximum(r, b)
        cap = np.where(rb_m > 62.0, rb_m * 0.98, rb_avg)

    g_clamped = np.minimum(g, cap)
    out[:, :, 1] = g * (1.0 - ring) + g_clamped * ring
    return np.clip(out, 0, 255).astype(np.uint8)


def track_foot_camera_drift(
    rgba_frames: list[np.ndarray],
    cx0: int,
    cy0: int,
    cx1: int,
    cy1: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Measure Flow virtual-camera pan (dx, dy) and zoom (s) from planted shoes/ankles (bottom 22% of ref)."""
    n = len(rgba_frames)
    dxs = np.zeros(n, dtype=np.float32)
    dys = np.zeros(n, dtype=np.float32)
    scales = np.ones(n, dtype=np.float32)
    if n < 2:
        return dxs, dys, scales

    ref = rgba_frames[0]
    h, w = ref.shape[:2]
    core_h = max(1, cy1 - cy0 + 1)
    shoe_y0 = max(0, cy1 - int(round(core_h * 0.22)))
    shoe_mask = np.zeros((h, w), dtype=np.uint8)
    shoe_mask[shoe_y0 : min(h, cy1 + 4), max(0, cx0 - 4) : min(w, cx1 + 4)] = 255
    shoe_mask = np.where(ref[:, :, 3] > 170, shoe_mask, 0).astype(np.uint8)

    def to_gray_pm(fr: np.ndarray) -> np.ndarray:
        pm = to_premult(fr)
        return np.clip(0.299 * pm[:, :, 0] + 0.587 * pm[:, :, 1] + 0.114 * pm[:, :, 2], 0, 255).astype(np.uint8)

    g0 = to_gray_pm(ref)
    pts0 = cv2.goodFeaturesToTrack(g0, maxCorners=90, qualityLevel=0.01, minDistance=4, mask=shoe_mask)
    if pts0 is None or len(pts0) < 8:
        return dxs, dys, scales

    anchor_x = 0.5 * (cx0 + cx1)
    anchor_y = float(cy1)
    for i in range(1, n):
        gt = to_gray_pm(rgba_frames[i])
        pts1, st, _ = cv2.calcOpticalFlowPyrLK(g0, gt, pts0, None)
        if pts1 is None or st is None:
            dxs[i], dys[i], scales[i] = dxs[i - 1], dys[i - 1], scales[i - 1]
            continue
        ok = st.flatten() == 1
        if int(np.sum(ok)) < 6:
            dxs[i], dys[i], scales[i] = dxs[i - 1], dys[i - 1], scales[i - 1]
            continue
        p0 = pts0[ok].reshape(-1, 2)
        p1 = pts1[ok].reshape(-1, 2)
        dxs[i] = float(np.median(p1[:, 0] - p0[:, 0]))
        dys[i] = float(np.median(p1[:, 1] - p0[:, 1]))
        mat, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=1.8)
        if mat is not None and inl is not None and int(np.sum(inl)) >= 6:
            sc = float(np.hypot(mat[0, 0], mat[1, 0]))
            scales[i] = float(np.clip(sc, 0.975, 1.025))
            ax1 = float(mat[0, 0] * anchor_x + mat[0, 1] * anchor_y + mat[0, 2])
            ay1 = float(mat[1, 0] * anchor_x + mat[1, 1] * anchor_y + mat[1, 2])
            dxs[i] = 0.5 * dxs[i] + 0.5 * (ax1 - anchor_x)
            dys[i] = 0.5 * dys[i] + 0.5 * (ay1 - anchor_y)
        else:
            scales[i] = scales[i - 1]

    kernel = np.array([0.1, 0.2, 0.4, 0.2, 0.1], dtype=np.float32)

    def smooth_vec(v: np.ndarray, v0: float) -> np.ndarray:
        pad_v = np.pad(v, (2, 2), mode='edge')
        sm = np.convolve(pad_v, kernel, mode='valid').astype(np.float32)
        sm[0] = v0
        return sm

    return smooth_vec(dxs, 0.0), smooth_vec(dys, 0.0), smooth_vec(scales, 1.0)


def flow_pair(a_pm: np.ndarray, b_pm: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    def feat(pm: np.ndarray) -> np.ndarray:
        lum = 0.299 * pm[:, :, 0] + 0.587 * pm[:, :, 1] + 0.114 * pm[:, :, 2] + 0.35 * pm[:, :, 3]
        return np.clip(lum, 0, 255).astype(np.uint8)

    fa, fb = feat(a_pm), feat(b_pm)
    flag = cv2.OPTFLOW_FARNEBACK_GAUSSIAN
    return (
        cv2.calcOpticalFlowFarneback(fa, fb, None, 0.5, 4, 27, 4, 7, 1.5, flag),
        cv2.calcOpticalFlowFarneback(fb, fa, None, 0.5, 4, 27, 4, 7, 1.5, flag),
    )


def frame_between(a_pm: np.ndarray, b_pm: np.ndarray, flows: tuple[np.ndarray, np.ndarray], t: float) -> np.ndarray:
    """The frame a share `t` of the way from a to b, moved along the optical flow."""
    h, w = a_pm.shape[:2]
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    t = np.float32(t)

    def warp(pm: np.ndarray, flow: np.ndarray, share: np.float32) -> np.ndarray:
        mx, my = (gx - share * flow[:, :, 0]).astype(np.float32), (gy - share * flow[:, :, 1]).astype(np.float32)
        return cv2.remap(pm, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0.0, 0.0, 0.0, 0.0))

    return (1.0 - t) * warp(a_pm, flows[0], t) + t * warp(b_pm, flows[1], np.float32(1.0 - t))


def sway_frames(frames: list[np.ndarray]) -> list[np.ndarray]:
    """One swing at 30 fps and the speed the 20 fps loops have, easing off towards both still poses."""
    last = len(frames) - 1
    spots = [0.0]
    while spots[-1] < last:
        to_end = min(spots[-1] + 0.3, last - spots[-1])
        spots.append(spots[-1] + (SWAY_MS / FRAME_MS) * (0.35 + 0.65 * min(1.0, max(0.0, to_end) / 5.0)))
    out: list[np.ndarray] = []
    flows, pair = None, -1
    for spot in (p * last / spots[-1] for p in spots):
        i = min(int(spot), last - 1)
        t = spot - i
        if t < 0.02 or t > 0.98:
            out.append(frames[i + round(t)])
            continue
        if pair != i:
            flows, pair = flow_pair(frames[i], frames[i + 1]), i
        out.append(frame_between(frames[i], frames[i + 1], flows, t))
    return out


def build_framed_sequence(
    rgba_frames: list[np.ndarray],
    h_frac: float,
    seam_k: int,
    key: str,
    role: str,
    out_w: int,
    out_h: int,
    hd: bool = False,
) -> list[np.ndarray]:
    """Union-bounds non-clipping framing, foot drift stabilization, temporal edge smoothing, and optional 2x loop bridge."""
    is_walk = role == 'walk'
    is_stage = role in ('walk', 'sway', 'win')

    ref = rgba_frames[0]
    ref_ys, ref_xs = np.where(ref[:, :, 3] > 190)
    ref_cy0, ref_cy1 = int(ref_ys.min()), int(ref_ys.max())
    ref_cx0, ref_cx1 = int(ref_xs.min()), int(ref_xs.max())

    # Union bounds across all frames guarantees raised tools/claws/staffs/hats never clip on any frame
    all_bounds = [np.where(fr[:, :, 3] > 190) for fr in rgba_frames]
    cy0 = min(int(b[0].min()) for b in all_bounds if len(b[0]))
    cy1 = max(int(b[0].max()) for b in all_bounds if len(b[0]))
    cx0 = min(int(b[1].min()) for b in all_bounds if len(b[1]))
    cx1 = max(int(b[1].max()) for b in all_bounds if len(b[1]))

    core_h = max(1, cy1 - cy0 + 1)
    core_w = max(1, cx1 - cx0 + 1)
    if key == 'bloom-grandma':
        shoe_cut = ref_cy1 - int((ref_cy1 - ref_cy0 + 1) * 0.18)
        _, sxs = np.where((ref[:, :, 3] > 190) & (np.arange(ref.shape[0])[:, None] >= shoe_cut))
        core_cx = float(np.mean(sxs)) + 0.05 * core_w
    else:
        core_cx = 0.5 * (cx0 + cx1)
    foot_src_y = float(cy1 if is_walk else ref_cy1)

    # The brute's camera never moves, but his club swings among the tracked ground points and the
    # correction then slid his whole body up to 9 px: use his frames as filmed.
    if is_walk or key == 'blight-brute':
        n_f = len(rgba_frames)
        cam_dx = np.zeros(n_f, dtype=np.float32)
        cam_dy = np.zeros(n_f, dtype=np.float32)
        cam_scale = np.ones(n_f, dtype=np.float32)
    else:
        cam_dx, cam_dy, cam_scale = track_foot_camera_drift(rgba_frames, ref_cx0, ref_cy0, ref_cx1, ref_cy1)

    hi_w, hi_h = out_w * 2, out_h * 2
    max_sc_l = (hi_w * 0.475) / max(1.0, core_cx - cx0)
    max_sc_r = (hi_w * 0.475) / max(1.0, cx1 - core_cx)
    scale_hi = min((hi_h * h_frac) / core_h, (hi_w * 0.94) / core_w, max_sc_l, max_sc_r)
    foot_dst_frac = 0.985 if is_stage else 0.92

    hi_pm: list[np.ndarray] = []
    for idx, fr in enumerate(rgba_frames):
        pm = to_premult(fr)
        s_eff = scale_hi / float(cam_scale[idx])
        src_anchor_x = core_cx + float(cam_dx[idx])
        src_anchor_y = foot_src_y + float(cam_dy[idx])
        tx_i = hi_w * 0.5 - s_eff * src_anchor_x
        ty_i = hi_h * foot_dst_frac - s_eff * src_anchor_y
        mat_i = np.float32([[s_eff, 0.0, tx_i], [0.0, s_eff, ty_i]])
        warped = cv2.warpAffine(
            pm,
            mat_i,
            (hi_w, hi_h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0.0, 0.0, 0.0, 0.0),
        )
        hi_pm.append(warped)

    # Motion-adaptive 3-tap temporal stabilization on stationary/planted-foot animations
    n_hi = len(hi_pm)
    if not is_walk:
        hi_stabilized: list[np.ndarray] = []
        for i in range(n_hi):
            p_prev = hi_pm[max(0, i - 1)]
            p_curr = hi_pm[i]
            p_next = hi_pm[min(n_hi - 1, i + 1)]
            avg3 = 0.25 * p_prev + 0.50 * p_curr + 0.25 * p_next
            a_diff = np.maximum(np.abs(p_curr[:, :, 3:4] - p_prev[:, :, 3:4]), np.abs(p_curr[:, :, 3:4] - p_next[:, :, 3:4]))
            motion_w = smoothstep(14.0, 55.0, a_diff)
            hi_stabilized.append(avg3 * (1.0 - motion_w) + p_curr * motion_w)
        hi_pm = hi_stabilized

    if role == 'sway':
        seq_hi = sway_frames(hi_pm)
    elif seam_k <= 0:
        seq_hi = list(hi_pm)
    else:
        flows = flow_pair(hi_pm[-1], hi_pm[0])
        bridge_hi = [frame_between(hi_pm[-1], hi_pm[0], flows, i / (seam_k + 1)) for i in range(1, seam_k + 1)]
        seq_hi = hi_pm + bridge_hi

    shadow_w = core_w * (scale_hi * (0.42 if key == 'bloom-grandma' else 0.50))
    shadow_pm = None if is_stage else make_contact_shadow(shadow_w, out_w, out_h, HD_SCALE if hd else 1.0)
    final_rgba: list[np.ndarray] = []
    for pm_hi in seq_hi:
        pm_lo = cv2.resize(pm_hi, (out_w, out_h), interpolation=cv2.INTER_AREA)
        # Sharpen ONLY interior RGB (where alpha > 215), keeping anti-aliased alpha silhouette 100% smooth
        interior = smoothstep(215.0, 250.0, pm_lo[:, :, 3:4])
        sharpen = 0.45 if hd else 0.18
        blur_rgb = cv2.GaussianBlur(pm_lo[:, :, :3], (0, 0), 0.9)
        sharp_rgb = np.clip(pm_lo[:, :, :3] * (1.0 + sharpen) - blur_rgb * sharpen, 0.0, 255.0)
        pm_lo[:, :, :3] = pm_lo[:, :, :3] * (1.0 - interior) + np.minimum(sharp_rgb, pm_lo[:, :, 3:4]) * interior
        comp = pm_lo if shadow_pm is None else composite_over_pm(pm_lo, shadow_pm)
        final_rgba.append(post_despill_tile(from_premult(comp), key, HD_SCALE if hd else 1.0))

    return final_rgba


def pick_grid(count: int, fw: int, fh: int, limit: int = MAX_SHEET_DIM) -> tuple[int, int]:
    max_cols = limit // fw
    max_rows = limit // fh
    best: tuple[int, int, int, float] | None = None
    for cols in range(1, max_cols + 1):
        rows = math.ceil(count / cols)
        if rows > max_rows:
            continue
        waste = cols * rows - count
        aspect_err = abs((cols * fw) / (rows * fh) - 1.0)
        if best is None or (waste, aspect_err) < (best[2], best[3]):
            best = (cols, rows, waste, aspect_err)
    if best is None:
        raise ValueError(f'Cannot fit {count} frames of {fw}x{fh} under {limit}px')
    return best[0], best[1]


def verify_sheet_cadence(sheet_path: Path, cols: int, count: int, fw: int, fh: int) -> tuple[float, int, float]:
    decoded = to_premult(np.array(Image.open(sheet_path).convert('RGBA')))
    tiles = [
        decoded[(i // cols) * fh : (i // cols + 1) * fh, (i % cols) * fw : (i % cols + 1) * fw]
        for i in range(count)
    ]
    diffs = [float(np.mean(np.abs(tiles[(i + 1) % count] - tiles[i]))) for i in range(count)]
    peak_i = int(np.argmax(diffs))
    return diffs[peak_i], peak_i, diffs[-1]


# Finished HD frames of these still carried light bits along the outline; the number is how light a
# pixel must be to count. The others are left alone: darkening the edge would speckle grandma's hair.
INK_EDGE = {'bloom-gnome': 78.0, 'blight-stage-keeper': 50.0, 'blight-keeper': 50.0, 'blight-skull': 60.0}


def ink_edge(rgba: np.ndarray, light: float, reach: float = 4.0) -> np.ndarray:
    """Paint light, colourless pixels on the silhouette with the ink next to them; drop loose specks.

    Works on a finished HD frame. The alpha of the figure itself stays as it is, so the outline
    neither shrinks nor starts to shimmer from frame to frame.
    """
    disc = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    weights = np.array([0.299, 0.587, 0.114], np.float32)
    out = rgba.copy()
    a = out[:, :, 3]
    n, labels, stats, _ = cv2.connectedComponentsWithStats((a > 100).astype(np.uint8), connectivity=8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 160 and stats[i, cv2.CC_STAT_TOP] < rgba.shape[0] * 0.86:
            own = labels == i
            a[(cv2.dilate(own.astype(np.uint8), disc(5)) > 0) & (own | (labels == 0))] = 0
    solid = (a > 110).astype(np.uint8)
    depth = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
    rgb = out[:, :, :3].astype(np.float32)
    lum = rgb @ weights
    ink = cv2.erode(np.where(solid[:, :, None] > 0, rgb, 255.0).astype(np.float32), disc(7))
    ink_lum = ink @ weights
    grey = 1.0 - smoothstep(75.0, 125.0, rgb.max(2) - rgb.min(2))
    edge = (1.0 - smoothstep(reach - 1.2, reach + 0.6, depth)) * smoothstep(light, light + 30.0, lum)
    edge = edge * smoothstep(18.0, 45.0, lum - ink_lum) * (1.0 - smoothstep(62.0, 100.0, ink_lum))
    fringe = np.where((a > 2) & (ink_lum < 100.0), smoothstep(light * 0.6, light, lum), 0.0)
    w = (np.where(a > 110, edge, fringe) * grey)[:, :, None]
    out[:, :, :3] = np.clip(rgb * (1.0 - w) + ink * w, 0, 255).astype(np.uint8)
    return out


def process_clip(
    key: str,
    filename: str,
    role: str,
    h_frac: float,
    start_frame: int,
    end_frame: int,
    seam_k: int,
    hd: bool = True,
) -> dict[str, dict[str, int]] | None:
    path = DRIVE_DIR / filename
    if not path.exists():
        print(f'skip {key}: {path} not found')
        return None

    cap = cv2.VideoCapture(str(path))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    s_idx = max(0, min(max(0, total_frames - 12), start_frame))
    e_idx = min(total_frames, end_frame + 1)

    rgba_seg: list[np.ndarray] = []
    cap.set(cv2.CAP_PROP_POS_FRAMES, s_idx)
    for _ in range(s_idx, e_idx):
        ok, frame_4k = cap.read()
        if not ok:
            break
        rgba_seg.append(key_4k_universal(frame_4k, key, 2 if hd else 1))
    cap.release()

    if not rgba_seg:
        print(f'skip {key}: 0 frames decoded')
        return None

    small_w, small_h = {'wild': (WILD_W, WILD_H), 'win': (WIN_W, WIN_H)}.get(role, (STAGE_W, STAGE_H))
    fw, fh = (round(small_w * HD_SCALE), round(small_h * HD_SCALE)) if hd else (small_w, small_h)
    final_rgba = build_framed_sequence(rgba_seg, h_frac=h_frac, seam_k=seam_k, key=key, role=role, out_w=fw, out_h=fh, hd=hd)
    if hd and key in INK_EDGE:
        final_rgba = [ink_edge(f, INK_EDGE[key]) for f in final_rgba]
    small = [from_premult(cv2.resize(to_premult(f), (small_w, small_h), interpolation=cv2.INTER_AREA)) for f in final_rgba]
    tiny = [small_frame(f, (round(small_w * SM_SCALE), round(small_h * SM_SCALE)), key) for f in final_rgba]
    return {
        key: save_sheet(key, small, role),
        f'{key}-hd': save_sheet(f'{key}-hd', final_rgba, role, limit=8192),
        f'{key}-sm': save_sheet(f'{key}-sm', tiny, role),
    }


def small_frame(rgba: np.ndarray, size: tuple[int, int], key: str) -> np.ndarray:
    """A frame for small screens, made from the HD one.

    Fur, rags and beards are full of light lines only a few HD pixels wide. Shrunk to a phone they
    turn into sparkling white dots, so light details thinner than about 1.5 phone pixels are pulled
    towards the tone around them first. Larger light shapes and the brightest bits (teeth, eyes) stay.
    Bloom is barely touched; Blight, dark on a dark room, is lifted a little instead.
    """
    strength, lift = (0.3, 1.0) if key.startswith('bloom') else (0.68, 1.2)
    rgb, a = rgba[:, :, :3].astype(np.float32), rgba[:, :, 3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    # Transparent pixels count as dark, so light bits along the outline are calmed too.
    flat = np.where(a > 128, lum, 0.0).astype(np.float32)
    around = cv2.morphologyEx(flat, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    around = cv2.GaussianBlur(around, (0, 0), 1.5)
    speck = np.maximum(flat - around, 0.0)
    dark = 1.0 - smoothstep(55.0, 120.0, around)
    keep = smoothstep(150.0, 195.0, cv2.GaussianBlur(flat, (0, 0), 1.2))
    target = (lum - speck * strength * dark * (1.0 - keep) * smoothstep(8.0, 26.0, speck)) * lift
    out = rgba.copy()
    out[:, :, :3] = np.clip(rgb * (np.maximum(target, 0.0) / np.maximum(lum, 1.0))[:, :, None], 0, 255).astype(np.uint8)
    return from_premult(cv2.resize(to_premult(out), size, interpolation=cv2.INTER_AREA))


def small_sheets(only: set[str], meta: dict[str, dict[str, int]]) -> None:
    """Rebuild just the phone sheets from the finished HD ones (python prepare-wild-loops.py --small [key...])."""
    for key, _, role, *_ in CLIPS:
        if only and key not in only:
            continue
        m = meta[f'{key}-hd']
        w, h = m['frameW'], m['frameH']
        sheet = np.array(Image.open(OUT_DIR / f'{key}-hd-sheet.webp').convert('RGBA'))
        size = (round(meta[key]['frameW'] * SM_SCALE), round(meta[key]['frameH'] * SM_SCALE))
        cells = [(i // m['cols'] * h, i % m['cols'] * w) for i in range(m['count'])]
        meta[f'{key}-sm'] = save_sheet(f'{key}-sm', [small_frame(sheet[y : y + h, x : x + w], size, key) for y, x in cells], role)


def save_sheet(name: str, final_rgba: list[np.ndarray], role: str, limit: int = MAX_SHEET_DIM) -> dict[str, int]:
    fh, fw = final_rgba[0].shape[:2]
    count = len(final_rgba)
    cols, rows = pick_grid(count, fw=fw, fh=fh, limit=limit)

    sheet_img = Image.new('RGBA', (cols * fw, rows * fh), (0, 0, 0, 0))
    for i, f_rgba in enumerate(final_rgba):
        sheet_img.paste(Image.fromarray(f_rgba, 'RGBA'), ((i % cols) * fw, (i // cols) * fh))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    still_path = OUT_DIR / f'{name}-still.webp'
    sheet_path = OUT_DIR / f'{name}-sheet.webp'
    legacy_loop = OUT_DIR / f'{name}-loop.webp'

    still_idx = count // 2 if role == 'win' else 0
    Image.fromarray(final_rgba[still_idx], 'RGBA').save(still_path, 'WEBP', quality=88, alpha_quality=92, method=6)
    sheet_img.save(sheet_path, 'WEBP', quality=84, alpha_quality=90, method=6)
    if legacy_loop.exists():
        legacy_loop.unlink()

    frame_ms = SWAY_MS if role == 'sway' else FRAME_MS
    peak_diff, peak_i, seam_diff = verify_sheet_cadence(sheet_path, cols, count, fw=fw, fh=fh)
    print(
        f'{name:22s} {count:2d}f ({cols:2d}x{rows} = {cols * fw}x{rows * fh}) @ {1000 / frame_ms:.0f}fps '
        f'({count * frame_ms:.0f}ms) seam={seam_diff:.2f} peak={peak_diff:.2f}@{peak_i} -> '
        f'sheet={sheet_path.stat().st_size // 1024} KB, still={still_path.stat().st_size // 1024} KB'
    )
    return {
        'cols': cols,
        'rows': rows,
        'count': count,
        'frameW': fw,
        'frameH': fh,
        'frameMs': round(frame_ms, 4),
        **({'pingpong': True} if role == 'sway' else {}),
    }


def main() -> None:
    phones_only = '--small' in sys.argv
    only = {a for a in sys.argv[1:] if a != '--small'}
    meta: dict[str, dict[str, int]] = {}
    if META_PATH.exists() and (only or phones_only):
        try:
            meta = json.loads(META_PATH.read_text(encoding='utf-8'))
        except Exception:
            meta = {}
    if phones_only:
        small_sheets(only, meta)
    for spec in [] if phones_only else CLIPS:
        if only and spec[0] not in only:
            continue
        res = process_clip(*spec)
        if res is not None:
            meta.update(res)
    META_PATH.write_text(json.dumps(meta, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(f'Wrote {META_PATH}')


if __name__ == '__main__':
    main()
