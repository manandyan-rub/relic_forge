"""Convert all 10 4K chroma-keyed Google Flow character MP4 clips (6 Wild breathing
loops, 2 left-side stage companion loops, and 2 winning celebration animations)
into transparent RGBA static WebP sprite sheets (`<key>-sheet.webp`), static RGBA
stills (`<key>-still.webp`), and metadata (`src/petal/wild-sheets.json`) for
60Hz/120Hz-vsync-aligned `<canvas>` playback over the native room backgrounds.

Pipeline features:
- Cut at the clips' full 4K, inside a box round the figure; everything is scaled
  down only once it is cut, so the outlines come out smooth.
- Coarse-to-fine normalized-convolution local background estimation (handles flat
  green screens, radial spotlight streaks, and cyclorama floor gradients) with
  Vlahos linear green-excess matting, targeted garment/leaf protection, pre-polish
  clamped color unmixing, Keeper white-canvas crevice inversion, and a cut line
  that follows the drawing's own ink outline (see cut_figure) and is agreed
  between neighbouring frames, so nothing blinks (see steady_outline). The light
  line some drawings have just inside it takes the colour of the cloth beside it
  (see without_rim_light).
- Planted-foot optical-flow camera drift cancellation + union-bounds framing +
  motion-adaptive 3-tap temporal edge stabilization + 2x Farneback optical-flow
  loop bridges.

Usage:
    python scripts/prepare-wild-loops.py [name...]          every size of these characters (default: all)
    python scripts/prepare-wild-loops.py --small [name...]  only the phone sheets, from the HD ones
"""
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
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
# Every clip is saved at least twice: an HD sheet, used wherever the character is drawn big enough
# to show it, and the normal sheet, which is the HD cut scaled down.
HD_SCALE = 1.5
# Phones: a third, small sheet with the hair-thin highlights calmed (see small_frame).
SM_SCALE = 0.6
# The big-win screen draws these far larger than anything else does. Their own sheet is half as large
# again as HD and cut to the figure, so it takes no more memory than HD does with its empty margins.
XL_SCALE = 2.25
CHEER = ('bloom-grandma', 'bloom-gnome', 'blight-skull', 'blight-brute')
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


# The clips are cut at their full 4K. Distances written for 720p scale with this.
K = 3
FULL_W, FULL_H = 1280 * K, 720 * K

# Drawn on white once: a thin light line still runs round the black outline of these. How deep (4K pixels)
# it may reach; the brute has hardly any, and in the keepers most of it is inked before the cut.
HALOED = {'bloom-gnome': 14.0, 'blight-skull': 11.0, 'blight-brute': 5.0, 'blight-keeper': 5.0, 'blight-stage-keeper': 5.0}
# These have a light line just inside the outline as well.
RIM_LIT = (*HALOED, 'bloom-stage-bro')
# Where the traveler's twig is in the film (x0, y0, x1, y1).
TWIG = (2004, 716, 2331, 835)


def disc(size: float) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(size) | 1,) * 2)


def protected(f: np.ndarray, key: str, x0: int, y0: int, full_w: int) -> tuple[np.ndarray, np.ndarray]:
    """Greens that belong to the figure: leaves and eyes by place, Grandma's pine coat by colour.

    `f` is the part of a frame `full_w` wide that starts at x0, y0.
    """
    h, w = f.shape[:2]
    b, g, r = f[:, :, 0], f[:, :, 1], f[:, :, 2]
    full_h = full_w * 9 // 16

    def box(left: float, right: float, top: float, bottom: float, soft: float) -> np.ndarray:
        out = np.zeros((h, w), dtype=np.float32)
        rows = slice(max(0, int(full_h * top) - y0), max(0, int(full_h * bottom) - y0))
        out[rows, max(0, int(full_w * left) - x0) : max(0, int(full_w * right) - x0)] = 1.0
        return cv2.GaussianBlur(out, (0, 0), soft * full_w / 1280)

    leaves = np.zeros((h, w), dtype=np.float32)
    if key == 'bloom-gnome':
        # His ear and hat start right after the potted flower, and the gap between must stay green screen.
        # The screen is a purer green than any leaf.
        purity = (g - np.maximum(r, b)) / np.maximum(g, 1.0)
        leaves = box(0.32, 0.4245, 0.24, 0.52, 1.5) * (1.0 - smoothstep(0.70, 0.78, purity))
    if key == 'bloom-traveler':
        # His irises are green: without this they are keyed out as if they were green screen
        # (one turned into a hole, the other black). The box lies fully inside the face.
        # So is the pale flame of his lantern, but the screen has hardly any red.
        leaves = np.maximum(box(0.436, 0.486, 0.215, 0.295, 0.8), smoothstep(170.0, 205.0, r))
    pine = np.zeros((h, w), dtype=np.float32)
    if key == 'bloom-grandma':
        pine = smoothstep(-10.0, 4.0, b - r) * (1.0 - smoothstep(120.0, 155.0, g))
    return leaves, pine


def green_limit(r: np.ndarray, g: np.ndarray, b: np.ndarray, key: str, leaves: np.ndarray) -> np.ndarray:
    """The most green a pixel close to the green screen may keep."""
    mixed = 0.53 * r + 0.47 * b
    most = np.maximum(r, b)
    if key == 'bloom-grandma':
        # The light along her coat is a pale yellow; mixing red and blue would turn it pink.
        pale = smoothstep(105.0, 140.0, np.minimum(r, g)) * (1.0 - smoothstep(48.0, 72.0, r - b))
        coat = smoothstep(-6.0, 8.0, b - r) * (1.0 - smoothstep(88.0, 132.0, g))
        return (mixed * (1.0 - pale) + most * 0.96 * pale) * (1.0 - coat) + most * 1.24 * coat
    if key == 'bloom-gnome':
        return mixed * (1.0 - leaves) + np.maximum(most * 1.22, 0.92 * g) * leaves
    return mixed if key.startswith('bloom') else np.where(most > 62.0, most * 0.98, mixed)


def nearest_colour(core: np.ndarray, channels: tuple[np.ndarray, ...]) -> tuple[np.ndarray, ...]:
    """Every pixel outside `core` takes the colour of the core pixel nearest to it."""
    _, near = cv2.distanceTransformWithLabels((~core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core)
    order = np.zeros(int(near.max()) + 1, dtype=np.int64)
    order[near[ys, xs]] = np.arange(len(ys))
    pick = order[near]
    return tuple(np.where(core, c, c[ys[pick], xs[pick]]) for c in channels)


def contacts(labels: np.ndarray, n: int, other: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Where each of the `n` labelled parts touches `other`: in how many places, and how wide the widest is."""
    touching = (labels > 0) & (cv2.dilate(other.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    m, places, sizes, _ = cv2.connectedComponentsWithStats(touching.astype(np.uint8), connectivity=8)
    owner = np.zeros(m, dtype=np.int64)
    owner[places[touching]] = labels[touching]
    width = np.zeros(n)
    np.maximum.at(width, owner[1:], sizes[1:, [cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT]].max(axis=1))
    return np.bincount(owner[1:], minlength=n), width


def without_loose_ends(solid: np.ndarray) -> np.ndarray:
    """Drop what the light line held to the figure: loose bits, short bumps, and threads on a hair-thin link.

    Such threads would come and go from frame to frame. Tips, spikes and straps grow out of the figure
    at the full width of its outline, so they stay.
    """
    body = cv2.morphologyEx(solid, cv2.MORPH_OPEN, disc(11))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(body, connectivity=8)
    body[np.isin(labels, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] < 1500])] = 0

    n, labels, stats, _ = cv2.connectedComponentsWithStats(solid & (1 - body), connectivity=8)
    reach = np.zeros(n)
    np.maximum.at(reach, labels.ravel(), cv2.distanceTransform(1 - body, cv2.DIST_L2, 5).ravel())
    places, width = contacts(labels, n, body)
    thread = (width < 9.0) & ((places <= 1) | (stats[:, cv2.CC_STAT_AREA] < 900))
    gone = (reach <= 9.0) | thread
    gone[0] = False
    return np.where(gone[labels], 0, solid).astype(np.uint8)


def small_notches(solid: np.ndarray) -> np.ndarray:
    """The small notches the light line left in the outline.

    Never part of a slit between arm and body, nor of a small gap: those narrow as the figure breathes, and
    closed like this they would shut in one jump.
    """
    notches = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, disc(9)) - solid
    n, labels, stats, _ = cv2.connectedComponentsWithStats(notches, connectivity=8)
    places, _ = contacts(labels, n, 1 - solid - notches)
    slit = (places > 1) | (stats[:, cv2.CC_STAT_AREA] > 130)
    slit[0] = False
    _, gaps, room, _ = cv2.connectedComponentsWithStats(1 - solid, connectivity=4)
    closing = room[:, cv2.CC_STAT_AREA] < 3000
    return np.where(slit[labels] | closing[gaps], 0, notches).astype(np.uint8)


def black_pinholes(solid: np.ndarray, lum: np.ndarray) -> np.ndarray:
    """How far (0..1) each tiny gap amid black cloth counts as cloth: paper between the pen strokes.

    Gradual, because a hard limit makes a gap near it blink. The loop of a light hat string and the
    corners of larger openings stay open.
    """
    filled = np.zeros(solid.shape, dtype=np.float32)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(1 - solid, connectivity=4)
    openings = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 600]
    near_opening = cv2.dilate(np.isin(labels, openings).astype(np.uint8), disc(31))
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area >= 600:
            continue
        spot = np.s_[max(0, y - 8) : y + h + 8, max(0, x - 8) : x + w + 8]
        gap = labels[spot] == i
        around = (cv2.dilate(gap.astype(np.uint8), disc(15)) > 0) & (solid[spot] > 0)
        if around.any() and not near_opening[spot][gap].any():
            cloth = 1.0 - smoothstep(50.0, 70.0, lum[spot][around].mean())
            filled[spot][gap] = cloth * (1.0 - smoothstep(300.0, 600.0, np.float32(area)))
    return filled


def cut_figure(
    matte: np.ndarray, r: np.ndarray, g: np.ndarray, b: np.ndarray, key: str
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """End the figure on its own ink outline (4K pixels) and give the last pixels the colour just inside.

    Where a light line runs outside the black one (HALOED) it is peeled off from outside until ink is
    reached, together with the dark fringe between it and the screen, but only where ink really follows
    within a few pixels: bare arms and light cloth stay whole. The cut line is then smoothed over a few
    4K pixels, less than one on screen.
    """
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    matte = cv2.GaussianBlur(matte, (0, 0), 0.9)
    haloed, pinholes = key in HALOED, np.zeros(matte.shape, dtype=np.float32)
    if haloed:
        solid = (matte > 0.5).astype(np.uint8)
        depth = cv2.distanceTransform(solid, cv2.DIST_L2, 5)

        def lies_behind(what: np.ndarray, reach: int) -> np.ndarray:
            return cv2.dilate(np.where(what, depth, 0.0).astype(np.float32), disc(reach)) > depth + 0.8

        # The drawing's own outline is a thick stroke; the dark fringe outside the light line is a thin one.
        ink = cv2.morphologyEx(((lum < 58.0) & (solid > 0)).astype(np.uint8), cv2.MORPH_OPEN, disc(5)) > 0
        # A light line is peeled, never a whole light surface; and only a wide bright line has a fringe.
        pale = ((solid > 0) & (lum > 64.0)).astype(np.uint8)
        surface = cv2.dilate(cv2.morphologyEx(pale, cv2.MORPH_OPEN, disc(15)), disc(5))
        light = (pale > surface) & (depth <= HALOED[key]) & lies_behind(ink, 23)
        fringe = (solid > 0) & ~ink & (depth <= min(4.0, HALOED[key] - 5.0)) & lies_behind(light & (lum > 140.0), 13)
        peel = (light | fringe).astype(np.uint8)
        outside, cross = 1 - solid, cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
        for _ in range(20):
            outside |= cv2.dilate(outside, cross) & peel
        solid = 1 - outside
        solid = without_loose_ends(solid)
        ticks = small_notches(solid)
        solid = solid | ticks
        alpha = smoothstep(0.30, 0.70, cv2.GaussianBlur(solid.astype(np.float32), (0, 0), 2.0))
        if key.startswith('blight'):
            pinholes = black_pinholes(solid, lum)
            closed = cv2.GaussianBlur(np.maximum(solid, pinholes > 0).astype(np.float32), (0, 0), 2.0)
            alpha += (smoothstep(0.30, 0.70, closed) - alpha) * cv2.dilate(pinholes, disc(9))
    else:
        alpha = smoothstep(0.22, 0.78, cv2.GaussianBlur(matte, (0, 0), 1.3))

    # The last pixels are part screen.
    depth = cv2.distanceTransform((alpha > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    core = depth > 2.2
    if haloed:
        # The closed ticks still hold bits of the light line, and the pinholes paper: both turn to ink.
        core &= (cv2.dilate(ticks, disc(5)) == 0) & (cv2.dilate(pinholes, disc(9)) == 0)
        # So do the last specks of it right on the cut; the drawing's highlights are longer.
        _, labels, stats, _ = cv2.connectedComponentsWithStats((core & (lum > 58.0)).astype(np.uint8), connectivity=8)
        on_the_cut = np.unique(labels[(labels > 0) & (depth < 5.0)])
        core &= ~np.isin(labels, on_the_cut[stats[on_the_cut, cv2.CC_STAT_AREA] < 120])
        return (alpha, *nearest_colour(core, (r, g, b)))

    # The others have an ink outline hardly thicker than that, or none. Taken apart from the screen, each pixel
    # of it comes out a little different, a dotted line; so along the edge they share their colour.
    trust = matte * matte
    share = cv2.GaussianBlur(trust, (0, 0), 1.2) + 1e-4
    soft = [cv2.GaussianBlur(c * trust, (0, 0), 1.2) / share for c in (r, g, b)]
    ink = 1.0 - smoothstep(40.0, 64.0, 0.299 * soft[0] + 0.587 * soft[1] + 0.114 * soft[2])
    ink = np.maximum(ink, 1.0 - cv2.dilate(core.astype(np.uint8), disc(7))) * (1.0 - smoothstep(2.2, 4.0, depth))
    return (alpha, *(c * (1.0 - ink) + s * ink for c, s in zip(nearest_colour(core, (r, g, b)), soft)))


def without_glints(
    alpha: np.ndarray, r: np.ndarray, g: np.ndarray, b: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Close the slits in a cloak where the screen glints through in a pale green, with the cloth beside them."""
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    # Not the flame of the lantern, which is brighter, nor the dark green strokes of the drawing.
    glint = smoothstep(8.0, 18.0, g - np.maximum(r, b)) * smoothstep(85.0, 110.0, lum) * (1.0 - smoothstep(205.0, 225.0, lum))
    # Nor the edge of a real opening, which is more air than cloth.
    glint = cv2.dilate(glint * (alpha > 0.42), disc(17))
    cloth = nearest_colour((glint < 0.02) & (alpha > 0.9), (r, g, b))
    glint = cv2.GaussianBlur(glint, (0, 0), 1.5)
    return np.maximum(alpha, glint), *(c * (1.0 - glint) + f * glint for c, f in zip((r, g, b), cloth))


def without_rim_light(rgba: np.ndarray) -> np.ndarray:
    """Let no thin line just inside the ink outline be lighter than the cloth beside it.

    These drawings have a light line there almost all the way round, and at the size of the game it reads as
    a white edge left over from the cutting. Only a line with a wide body right behind it counts: strings,
    leaves and claws are light themselves, and stay. So do the pink flowers of the gnome's plant.
    """
    r, g, b, alpha = cv2.split(rgba.astype(np.float32))
    alpha /= 255.0
    lum = (0.299 * r + 0.587 * g + 0.114 * b) * alpha
    depth = cv2.distanceTransform((alpha > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    line = smoothstep(8.0, 22.0, lum - cv2.morphologyEx(lum, cv2.MORPH_OPEN, disc(13)))
    line *= smoothstep(4.0, 9.0, cv2.dilate(depth, disc(25)) - depth) * (1.0 - smoothstep(20.0, 30.0, depth))
    line *= 1.0 - smoothstep(4.0, 12.0, cv2.GaussianBlur((np.minimum(r, b) - g) * alpha, (0, 0), 6.0))
    line = cv2.GaussianBlur(cv2.dilate(line, disc(3)), (0, 0), 0.7)

    # The cloth is what is neither line nor ink: the average close by, or further off where there is none.
    cloth = ((line < 0.1) & (depth > 9.0) & (lum > 26.0)).astype(np.float32)
    parts = [cv2.resize(c * cloth, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA) for c in (r, g, b, 1.0)]
    close, wide = (cv2.GaussianBlur(np.dstack(parts), (0, 0), reach) for reach in (2.75, 10.0))
    found = smoothstep(0.02, 0.10, close[:, :, 3:])
    tone = close[:, :, :3] / (close[:, :, 3:] + 1e-4) * found + wide[:, :, :3] / (wide[:, :, 3:] + 1e-4) * (1.0 - found)
    tone = cv2.split(cv2.resize(0.85 * tone, alpha.shape[::-1], interpolation=cv2.INTER_LINEAR))
    out = rgba.copy()
    for i, (c, t) in enumerate(zip((r, g, b), tone)):
        out[:, :, i] = np.clip(c * (1.0 - line) + np.minimum(c, t) * line, 0.0, 255.0)
    return out


def quiet_threads(
    alpha: np.ndarray, r: np.ndarray, g: np.ndarray, b: np.ndarray, spare: np.ndarray, rags: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Darken the thin light threads in Blight's black clothes: paper showing between dense pen strokes.

    Strongly in the `rags` (the keepers' hems) and along the outline, softly elsewhere, where the lines
    also give the cloth its folds. Teeth, eyes, metal and the warm highlights of the drawing stay as
    they are, and so does everything in `spare`.
    """
    lum = (0.299 * r + 0.587 * g + 0.114 * b) * alpha
    depth = cv2.distanceTransform((alpha > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    thread, hairline = (
        smoothstep(12.0, 34.0, lum - cv2.morphologyEx(lum, cv2.MORPH_OPEN, disc(widest))) for widest in (13, 7)
    )
    amid_black = 1.0 - smoothstep(38.0, 62.0, cv2.GaussianBlur(lum, (0, 0), 22))
    paper = 1.0 - smoothstep(16.0, 30.0, r - b)
    strong = np.maximum(rags, 1.0 - smoothstep(12.0, 20.0, depth))
    # In the rags the thinnest go whatever their colour: green spill left them yellow or pink.
    darken = np.maximum(np.maximum(0.85 * thread * strong, 0.5 * hairline) * paper, 0.85 * hairline * rags)
    keep = 1.0 - darken * amid_black * (1.0 - spare)
    return r * keep, g * keep, b * keep


def figure_box(path: Path, start: int, end: int) -> tuple[int, int, int, int]:
    """The part of the 4K frame the figure needs over the whole clip, in multiples of K."""
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    seen = np.zeros((FULL_H // 8, FULL_W // 8), dtype=np.uint8)
    for _ in range(start, end + 1):
        ok, frame = cap.read()
        if not ok:
            break
        b, g, r = cv2.split(cv2.resize(frame, seen.shape[::-1], interpolation=cv2.INTER_AREA).astype(np.float32))
        seen |= (g - np.maximum(r, b) < 0.36 * np.maximum(g, 1.0)).astype(np.uint8)
    cap.release()
    ys, xs = np.where(cv2.morphologyEx(seen, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
    pad = 84
    x0, y0 = (max(0, int(v.min()) * 8 - pad) // K * K for v in (xs, ys))
    x1, y1 = (min(full, (int(v.max()) + 1) * 8 + pad) // K * K for v, full in ((xs, FULL_W), (ys, FULL_H)))
    return x0, y0, x1, y1


def key_4k(bgr_4k: np.ndarray, key: str, area: tuple[int, int, int, int]) -> np.ndarray:
    """Cut the figure out of the `area` of one 4K frame: anti-aliased RGBA."""
    x0, y0, x1, y1 = area
    is_bloom = key.startswith('bloom')

    # The green screen as it would look behind the figure, from the whole frame at 720p.
    small = cv2.resize(bgr_4k, (1280, 720), interpolation=cv2.INTER_AREA).astype(np.float32)
    leaves, pine = protected(small, key, 0, 0, 1280)
    exc = small[:, :, 1] - np.maximum(small[:, :, 2], small[:, :, 0])
    seed = smoothstep(0.36, 0.52, exc / np.maximum(small[:, :, 1], 1.0)) * smoothstep(38.0, 72.0, exc)
    bg_local = estimate_local_bg(small, seed * (1.0 - leaves) * (1.0 - pine))[y0 // K : y1 // K, x0 // K : x1 // K]
    bg_local = cv2.resize(bg_local, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
    bg_b, bg_g, bg_r = bg_local[:, :, 0], bg_local[:, :, 1], bg_local[:, :, 2]
    bg_exc_local = np.maximum(28.0, bg_g - np.maximum(bg_r, bg_b))

    f = bgr_4k[y0:y1, x0:x1].astype(np.float32)
    b, g, r = f[:, :, 0], f[:, :, 1], f[:, :, 2]
    g_exc = g - np.maximum(r, b)
    g_dom = g_exc / np.maximum(g, 1.0)
    leaf_guard, pine_seed_block = protected(f, key, x0, y0, FULL_W)

    # 1. Vlahos linear green-excess matte
    alpha_raw = 1.0 - smoothstep(0.08, 0.86, g_exc / bg_exc_local)

    # 2. Targeted foreground green-garment guards (Bloom olive cloth, Gnome leaves, Grandma pine coat & socks)
    if is_bloom:
        olive_guard = smoothstep(15.0, 30.0, r - b) * (1.0 - smoothstep(0.24, 0.38, (g - r) / np.maximum(g, 1.0)))
        alpha_raw = np.maximum(np.maximum(alpha_raw, olive_guard), np.maximum(leaf_guard, pine_seed_block))

    # 3. Clear green floor shadows & bright cyclorama spotlight streaks
    f_sum = np.maximum(r + g + b, 1.0)
    bg_sum = np.maximum(bg_r + bg_g + bg_b, 1.0)
    norm_cd = np.sqrt(
        ((r / f_sum) - (bg_r / bg_sum)) ** 2
        + ((g / f_sum) - (bg_g / bg_sum)) ** 2
        + ((b / f_sum) - (bg_b / bg_sum)) ** 2
    )
    yy = np.arange(y0, y1, dtype=np.float32)[:, None] / (FULL_H - 1)
    min_lum = 0.36 - 0.24 * smoothstep(0.72, 0.86, yy)
    shadow_clear = (
        (1.0 - smoothstep(0.045, 0.080, norm_cd))
        * smoothstep(min_lum, min_lum + 0.16, g / np.maximum(bg_g, 1.0))
        * (1.0 - leaf_guard)
        * (1.0 - pine_seed_block)
    )
    # Streaks are bright; ink that caught a green tint is not.
    bright = smoothstep(0.20, 0.32, g / np.maximum(bg_g, 1.0))
    streak_clear = smoothstep(0.52, 0.66, g_dom) * (1.0 - smoothstep(0.055, 0.095, norm_cd)) * (1.0 - leaf_guard) * bright
    alpha_raw = (alpha_raw * (1.0 - np.maximum(shadow_clear, streak_clear))).astype(np.float32)

    # 4. Unmix RGB using safe alpha floor & local interior RGB ceiling
    a_unmix = np.maximum(alpha_raw, 0.30)
    w_unmix = 1.0 - smoothstep(0.75, 0.98, alpha_raw)
    r_u = r * (1.0 - w_unmix) + ((r - (1.0 - alpha_raw) * bg_r) / a_unmix) * w_unmix
    g_u = g * (1.0 - w_unmix) + ((g - (1.0 - alpha_raw) * bg_g) / a_unmix) * w_unmix
    b_u = b * (1.0 - w_unmix) + ((b - (1.0 - alpha_raw) * bg_b) / a_unmix) * w_unmix

    around = np.ones((4 * K + 1, 4 * K + 1), np.uint8)
    r_cap_local = cv2.dilate(np.where(alpha_raw > 0.80, r, 0.0).astype(np.float32), around)
    b_cap_local = cv2.dilate(np.where(alpha_raw > 0.80, b, 0.0).astype(np.float32), around)
    has_interior = (r_cap_local > 1.0) | (b_cap_local > 1.0)
    r_u = np.where(has_interior & (alpha_raw < 0.85), np.minimum(r_u, np.maximum(r, r_cap_local)), r_u)
    b_u = np.where(has_interior & (alpha_raw < 0.85), np.minimum(b_u, np.maximum(b, b_cap_local)), b_u)

    # 5. Remove isolated background dust (< 40px at 720p; a loose twig of the traveler's is just as small)
    solid = (cv2.GaussianBlur(alpha_raw, (0, 0), 1.6) > 0.4).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    least = (200 if key.endswith(('keeper', 'traveler')) else 40) * K * K
    solid[np.isin(labels, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] < least])] = 0
    if key == 'bloom-traveler':
        # The twig behind his shoulder hangs on a line so thin that it came and went.
        twig = np.s_[TWIG[1] - y0 : TWIG[3] - y0, TWIG[0] - x0 : TWIG[2] - x0]
        solid[twig] = cv2.morphologyEx(solid, cv2.MORPH_OPEN, disc(17))[twig]
    matte = alpha_raw * (cv2.dilate(solid, disc(9)) > 0)

    # 6. Distance-field inward green spill suppression (& Keeper white-canvas crevice inversion)
    dist_in = cv2.distanceTransform((matte >= 0.20).astype(np.uint8), cv2.DIST_L2, 5)
    ring = 1.0 - smoothstep(3.5 * K, 7.5 * K, dist_in) if is_bloom else 1.0
    g_final = g_u * (1.0 - ring) + np.minimum(g_u, green_limit(r_u, g_u, b_u, key, leaf_guard)) * ring

    chain = rags = np.zeros_like(dist_in)
    if 'keeper' in key:
        # White paper shows between the pen strokes of his rags, and in a thin line all round him: ink it.
        # In his chain the same white tells one link from the next, so there it stays, as grey metal.
        white = (
            (1.0 - smoothstep(9.0, 18.0, r_u - b_u))
            * smoothstep(-6.0, 2.0, g_u - r_u)
            * smoothstep(26.0, 54.0, g_final)
        )
        # On the side of his empty hand nothing shines, so there the warm white between his fingers is paper too.
        right = smoothstep(0.64, 0.72, np.linspace(0.0, 1.0, solid.shape[1], dtype=np.float32))
        white = np.maximum(white, smoothstep(140.0, 175.0, b_u) * (1.0 - smoothstep(20.0, 32.0, r_u - b_u)) * right)
        quarter = cv2.resize(solid, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
        thick = cv2.dilate(cv2.morphologyEx(quarter, cv2.MORPH_OPEN, disc(17)), disc(9))
        thin = cv2.resize(1 - thick, solid.shape[::-1], interpolation=cv2.INTER_NEAREST).astype(np.float32)
        rags = np.repeat(smoothstep(0.622, 0.65, yy), solid.shape[1], axis=1)
        chain = cv2.GaussianBlur(thin, (0, 0), 3.0) * smoothstep(6.0, 10.0, dist_in) * (1.0 - rags) * (1.0 - right)
        white = white * (1.0 - 0.45 * chain)
        r_u, g_final, b_u = (c * (1.0 - white) + ink * white for c, ink in ((r_u, 16.0), (g_final, 13.0), (b_u, 10.0)))

    alpha, r_u, g_final, b_u = cut_figure(matte, r_u, g_final, b_u, key)
    if key == 'bloom-stage-bro':
        alpha, r_u, g_final, b_u = without_glints(alpha, r_u, g_final, b_u)
    if not is_bloom:
        r_u, g_final, b_u = quiet_threads(alpha, r_u, g_final, b_u, chain, rags)
    return np.dstack([np.clip(c, 0.0, 255.0) for c in (r_u, g_final, b_u, alpha * 255.0)]).astype(np.uint8)


def steady_outline(frames: list[np.ndarray], films: list[np.ndarray], floor: float) -> list[np.ndarray]:
    """One answer for one drawing, all through the loop.

    Every frame is cut on its own, and where a thread or a gap is close to a limit the answer flips from one
    frame to the next. So each frame also asks the four before and the four after it: their cuts, moved along
    the motion of the film, count in full where the film looks the same (`films`, a quarter of the size) and
    `floor` elsewhere. Where the majority disagrees, that patch is drawn again from all of them.
    """
    h, w = frames[0].shape[:2]
    film_h, film_w = films[0].shape[:2]
    gray = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in films]
    film_x, film_y = np.meshgrid(np.arange(film_w, dtype=np.float32), np.arange(film_h, dtype=np.float32))
    full_x, full_y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))

    def moved(image: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        return cv2.remap(image, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)

    def one(i: int) -> np.ndarray:
        flow_to = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        out = frames[i].copy()
        own = out[:, :, 3].astype(np.float32) / 255.0
        total, weight = own.copy(), np.ones_like(own)
        others = []
        for j in range(max(0, i - 4), min(len(frames), i + 5)):
            if j == i:
                continue
            flow = flow_to.calc(gray[i], gray[j], None)
            unlike = np.abs(moved(films[j], film_x + flow[:, :, 0], film_y + flow[:, :, 1]) - films[i]).max(axis=2)
            alike = 1.0 - smoothstep(10.0, 26.0, cv2.GaussianBlur(unlike, (0, 0), 0.8))
            trust = floor + (1.0 - floor) * cv2.resize(alike, (w, h), interpolation=cv2.INTER_LINEAR)
            flow = cv2.resize(flow, (w, h), interpolation=cv2.INTER_LINEAR)
            x, y = full_x + flow[:, :, 0] * (w / film_w), full_y + flow[:, :, 1] * (h / film_h)
            total += trust * moved(frames[j][:, :, 3], x, y) / 255.0
            weight += trust
            others.append((frames[j], x, y, trust))
        vote = total / weight

        wrong = cv2.morphologyEx((np.abs(vote - own) > 0.42).astype(np.uint8), cv2.MORPH_OPEN, disc(3))
        n, patches, stats, _ = cv2.connectedComponentsWithStats(cv2.dilate(wrong, disc(13)), connectivity=8)
        for k in range(1, n):
            px, py, pw, ph = stats[k, :4]
            spot = np.s_[max(0, py - 6) : py + ph + 6, max(0, px - 6) : px + pw + 6]
            share = cv2.GaussianBlur((patches[spot] == k).astype(np.float32), (0, 0), 2.0)[:, :, None]
            mine = out[spot].astype(np.float32)
            solid = mine[:, :, 3:] / 255.0
            colour = mine[:, :, :3] * solid
            for other, x, y, trust in others:
                theirs = moved(other, x[spot], y[spot])
                counts = theirs[:, :, 3:] / 255.0 * trust[spot][:, :, None]
                colour += theirs[:, :, :3] * counts
                solid += counts
            colour = np.where(solid > 0.02, colour / np.maximum(solid, 0.02), mine[:, :, :3])
            alpha = 255.0 * smoothstep(0.30, 0.70, vote[spot])
            out[spot] = np.clip(mine * (1.0 - share) + np.dstack([colour, alpha]) * share + 0.5, 0, 255).astype(np.uint8)
        return out

    with ThreadPoolExecutor(4) as voters:
        return list(voters.map(one, range(len(frames))))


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


def post_despill_tile(
    rgba: np.ndarray, key: str, scale: float = 1.0, view: tuple[int, int, int, int] | None = None
) -> np.ndarray:
    """Gentle continuous boundary despill at final tile resolution (`view`: see build_framed_sequence)."""
    out = rgba.astype(np.float32)
    r, g, b, a = out[:, :, 0], out[:, :, 1], out[:, :, 2], out[:, :, 3]
    fg = (a > 128.0).astype(np.uint8)
    dist = cv2.distanceTransform(fg, cv2.DIST_L2, 5)
    ring = 1.0 - smoothstep(2.0 * scale, 4.0 * scale, dist)

    leaves = np.zeros(a.shape, dtype=np.float32)
    if key == 'bloom-gnome':
        # Left-side flowerpot leaves in 4K Gnome clip
        h, w = (round(WILD_H * scale), round(WILD_W * scale)) if view else a.shape
        whole = np.zeros((h, w), dtype=np.float32)
        whole[int(h * 0.14) : int(h * 0.56), int(w * 0.02) : int(w * 0.45)] = 1.0
        whole = cv2.GaussianBlur(whole, (9, 9), 2.5)
        leaves = whole[view[1] : view[1] + view[3], view[0] : view[0] + view[2]] if view else whole
    cap = green_limit(r, g, b, key, leaves)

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


def camera_drift(
    rgba_frames: list[np.ndarray], key: str, role: str
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pan (x, y) and zoom of the film's camera in every frame; none where it stands still."""
    # The brute's camera never moves, but his club swings among the tracked ground points and the
    # correction then slid his whole body up to 9 px: use his frames as filmed.
    if role == 'walk' or key == 'blight-brute':
        still = np.zeros(len(rgba_frames), dtype=np.float32)
        return still, still, still + 1.0
    ys, xs = np.where(rgba_frames[0][:, :, 3] > 190)
    # At 1440p, where the tracking was tuned.
    share = 2 / K
    shrunk = [cv2.resize(fr, None, fx=share, fy=share, interpolation=cv2.INTER_AREA) for fr in rgba_frames]
    corners = (round(int(v) * share) for v in (xs.min(), ys.min(), xs.max(), ys.max()))
    dx, dy, zoom = track_foot_camera_drift(shrunk, *corners)
    return dx / share, dy / share, zoom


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
    drift: tuple[np.ndarray, np.ndarray, np.ndarray],
    out_w: int,
    out_h: int,
    view: tuple[int, int, int, int] | None = None,
) -> list[np.ndarray]:
    """Union-bounds non-clipping framing, foot drift stabilization, temporal edge smoothing, and optional 2x loop bridge.

    With `view` (x, y, width, height in output pixels) only that part of the frame is made, at
    XL_SCALE and without the contact shadow.
    """
    is_walk = role == 'walk'
    is_stage = role in ('walk', 'sway', 'win')

    ref = rgba_frames[0]
    ref_ys, _ = np.where(ref[:, :, 3] > 190)
    ref_cy0, ref_cy1 = int(ref_ys.min()), int(ref_ys.max())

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

    cam_dx, cam_dy, cam_scale = drift
    over = 1.5 if view else 2  # XL is close to the size of the clip already
    scale = XL_SCALE if view else HD_SCALE
    hi_w, hi_h = out_w * over, out_h * over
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
        size = (hi_w, hi_h)
        if view:
            tx_i, ty_i = tx_i - view[0] * over, ty_i - view[1] * over
            size = (round(view[2] * over), round(view[3] * over))
        mat_i = np.float32([[s_eff, 0.0, tx_i], [0.0, s_eff, ty_i]])
        warped = cv2.warpAffine(
            pm,
            mat_i,
            size,
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0.0, 0.0, 0.0, 0.0),
        )
        hi_pm.append(warped)

    # Motion-adaptive 3-tap temporal stabilization on stationary/planted-foot animations
    n_hi = len(hi_pm)
    if not is_walk:
        p_prev = hi_pm[0]
        for i in range(n_hi):
            p_curr = hi_pm[i]
            p_next = hi_pm[min(n_hi - 1, i + 1)]
            avg3 = 0.25 * p_prev + 0.50 * p_curr + 0.25 * p_next
            a_diff = np.maximum(np.abs(p_curr[:, :, 3:4] - p_prev[:, :, 3:4]), np.abs(p_curr[:, :, 3:4] - p_next[:, :, 3:4]))
            motion_w = smoothstep(14.0, 55.0, a_diff)
            if view:
                # Shown this large, mixing three frames softens the drawing itself: only the outline is steadied.
                inside = (np.minimum(np.minimum(p_prev[:, :, 3], p_next[:, :, 3]), p_curr[:, :, 3]) > 250.0).astype(np.uint8)
                motion_w = np.maximum(motion_w, smoothstep(1.5, 5.0, cv2.distanceTransform(inside, cv2.DIST_L2, 5))[:, :, None])
            hi_pm[i] = avg3 * (1.0 - motion_w) + p_curr * motion_w
            p_prev = p_curr

    if role == 'sway':
        seq_hi = sway_frames(hi_pm)
    elif seam_k <= 0:
        seq_hi = list(hi_pm)
    else:
        flows = flow_pair(hi_pm[-1], hi_pm[0])
        bridge_hi = [frame_between(hi_pm[-1], hi_pm[0], flows, i / (seam_k + 1)) for i in range(1, seam_k + 1)]
        seq_hi = hi_pm + bridge_hi

    shadow_w = core_w * (scale_hi * (0.42 if key == 'bloom-grandma' else 0.50))
    shadow_pm = None if is_stage or view else make_contact_shadow(shadow_w, out_w, out_h, scale)
    final_rgba: list[np.ndarray] = []
    for pm_hi in seq_hi:
        pm_lo = cv2.resize(pm_hi, view[2:] if view else (out_w, out_h), interpolation=cv2.INTER_AREA)
        # Sharpen ONLY interior RGB (where alpha > 215), keeping anti-aliased alpha silhouette 100% smooth
        interior = smoothstep(215.0, 250.0, pm_lo[:, :, 3:4])
        sharpen = 0.3 if view else 0.45
        blur_rgb = cv2.GaussianBlur(pm_lo[:, :, :3], (0, 0), 0.9)
        sharp_rgb = np.clip(pm_lo[:, :, :3] * (1.0 + sharpen) - blur_rgb * sharpen, 0.0, 255.0)
        pm_lo[:, :, :3] = pm_lo[:, :, :3] * (1.0 - interior) + np.minimum(sharp_rgb, pm_lo[:, :, 3:4]) * interior
        comp = pm_lo if shadow_pm is None else composite_over_pm(pm_lo, shadow_pm)
        final_rgba.append(post_despill_tile(from_premult(comp), key, scale, view))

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


def process_clip(
    key: str, filename: str, role: str, h_frac: float, start_frame: int, end_frame: int, seam_k: int
) -> dict[str, dict]:
    path = DRIVE_DIR / filename
    if not path.exists():
        print(f'skip {key}: {path} not found')
        return {}
    cv2.setNumThreads(2)
    area = figure_box(path, start_frame, end_frame)
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    frames: list[np.ndarray] = []
    films: list[np.ndarray] = []
    x0, y0, x1, y1 = area
    with ThreadPoolExecutor(5) as cutters:
        waiting = []
        for _ in range(start_frame, end_frame + 1):
            ok, frame_4k = cap.read()
            if not ok:
                break
            waiting.append(cutters.submit(key_4k, frame_4k, key, area))
            films.append(cv2.resize(frame_4k[y0:y1, x0:x1], None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA))
            if len(waiting) >= 8:
                frames.append(waiting.pop(0).result())
        frames += [w.result() for w in waiting]
    cap.release()
    if key in HALOED:
        # A swinging chain is never quite where the others expect it: there only true likeness counts.
        frames = steady_outline(frames, films, floor=0.25 if role == 'wild' else 0.0)
    drift = camera_drift(frames, key, role)
    if key in RIM_LIT:
        # Not before: on the skull's black boots that light line is all there is to measure the drift by.
        with ThreadPoolExecutor(4) as painters:
            for i, painted in enumerate(painters.map(without_rim_light, frames)):
                frames[i] = painted

    small_w, small_h = {'wild': (WILD_W, WILD_H), 'win': (WIN_W, WIN_H)}.get(role, (STAGE_W, STAGE_H))
    framing = {'h_frac': h_frac, 'seam_k': seam_k, 'key': key, 'role': role, 'drift': drift}
    big = build_framed_sequence(frames, **framing, out_w=round(small_w * HD_SCALE), out_h=round(small_h * HD_SCALE))
    small = [from_premult(cv2.resize(to_premult(f), (small_w, small_h), interpolation=cv2.INTER_AREA)) for f in big]
    tiny = [small_frame(f, (round(small_w * SM_SCALE), round(small_h * SM_SCALE)), key) for f in big]
    sheets = {
        key: save_sheet(key, small, role),
        f'{key}-hd': save_sheet(f'{key}-hd', big, role, limit=8192),
        f'{key}-sm': save_sheet(f'{key}-sm', tiny, role),
    }
    if key in CHEER:
        sheets[f'{key}-xl'] = cheer_sheet(frames, big, framing)
    return sheets


def cheer_sheet(frames: list[np.ndarray], big: list[np.ndarray], framing: dict) -> dict:
    """The big-win sheet: framed exactly like the HD one (`big`), larger, and trimmed to the figure.

    `box` in the metadata is the part of the full frame it covers: left, top, width and height as shares.
    """
    # Above the strength of the contact shadow, which this sheet does without.
    ys, xs = np.where(np.max([f[:, :, 3] for f in big], axis=0) > 120)
    grow = XL_SCALE / HD_SCALE
    out_w, out_h = round(WILD_W * XL_SCALE), round(WILD_H * XL_SCALE)
    x0, y0 = max(0, int((xs.min() - 8) * grow)), max(0, int((ys.min() - 8) * grow))
    x1, y1 = min(out_w, math.ceil((xs.max() + 9) * grow)), min(out_h, math.ceil((ys.max() + 9) * grow))
    view = (x0, y0, x1 - x0, y1 - y0)
    trimmed = build_framed_sequence(frames, **framing, out_w=out_w, out_h=out_h, view=view)
    made = save_sheet(f"{framing['key']}-xl", trimmed, framing['role'], limit=8192)
    return {**made, 'box': [round(v, 5) for v in (x0 / out_w, y0 / out_h, view[2] / out_w, view[3] / out_h)]}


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


def save_picture(picture: Image.Image, path: Path, quality: int, alpha_quality: int) -> None:
    """Windows can hold a picture for a moment (a virus scan, a preview): wait rather than lose the whole run."""
    for pause in (1, 2, 4, 8, 0):
        try:
            return picture.save(path, 'WEBP', quality=quality, alpha_quality=alpha_quality, method=6)
        except OSError:
            if not pause:
                raise
            time.sleep(pause)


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
    save_picture(Image.fromarray(final_rgba[still_idx], 'RGBA'), still_path, quality=88, alpha_quality=92)
    save_picture(sheet_img, sheet_path, quality=84, alpha_quality=90)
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


def write_meta(meta: dict[str, dict]) -> None:
    META_PATH.write_text(json.dumps(meta, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def main() -> None:
    phones_only = '--small' in sys.argv
    only = {a for a in sys.argv[1:] if not a.startswith('--')}
    known: dict[str, dict] = json.loads(META_PATH.read_text(encoding='utf-8')) if META_PATH.exists() else {}
    made: dict[str, dict] = {}
    if phones_only:
        small_sheets(only, known)
    else:
        # The longest first; four at a time take about 12 GB.
        clips = sorted((c for c in CLIPS if not only or c[0] in only), key=lambda c: c[4] - c[5])
        with ProcessPoolExecutor(max(1, min(4, len(clips)))) as workers:
            jobs = [workers.submit(process_clip, *clip) for clip in clips]
            for job in as_completed(jobs):
                # After every character: if a later one fails, the pictures made so far still fit their data.
                if not job.exception():
                    made.update(job.result())
                    write_meta({**known, **made})
        for job in jobs:
            job.result()
    # A full run leaves out what is no longer made.
    write_meta({**known, **made} if only or phones_only else made)
    print(f'Wrote {META_PATH}')


if __name__ == '__main__':
    main()
