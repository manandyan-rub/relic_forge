"""Clean the blotchy room backgrounds and export them at full quality.

The room sources (art/sources/Untitled97_Restored*.jpg, 9922x7016) carry a posterize/cutout
look: many tiny random colour specks and jagged shape edges. This script:
  1. downsizes with area averaging (merges sub-pixel specks),
  2. runs mean-shift filtering, which pulls each small spot into the main colour of its area
     while keeping the edges between real shapes,
  3. removes leftover isolated specks with a median pass and smooths jagged edges,
  4. exports a lossless PNG master plus a high-quality WebP for the game,
  5. makes the 1440 px Bloom room for small windows (`--small` does only this, from the game's room).

Usage: python scripts/clean-room-art.py [--out DIR] [--preview] [--small]
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'art' / 'sources'
ROOMS = {
    'bloom-room': 'Untitled97_Restored2.jpg',
    'blight-room': 'Untitled97_Restored_20260607113127.jpg',
}
MASTER_WIDTH = 3840   # lossless master (4K)
WEB_WIDTH = 2560      # what the game loads; >= any desktop it is shown on with `cover`
WEB_QUALITY = 95
SMALL_WIDTH = 1440     # keep in step with src/petal/room.ts


def read(path: Path) -> np.ndarray:
    data = np.fromfile(str(path), dtype=np.uint8)  # handles non-ASCII paths on Windows
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def write(path: Path, img: np.ndarray, params=()) -> None:
    ok, buf = cv2.imencode(path.suffix, img, list(params))
    assert ok, path
    buf.tofile(str(path))


def clean(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    work_w = 1920 * 2  # mean-shift is slow; run it at master size
    img = cv2.resize(img, (work_w, round(h * work_w / w)), interpolation=cv2.INTER_AREA)
    # Merge small spots into the dominant colour of their area (edge preserving).
    img = cv2.pyrMeanShiftFiltering(img, sp=7, sr=22, maxLevel=1)
    # Remove isolated leftover specks.
    img = cv2.medianBlur(img, 5)
    # Smooth stair-stepped edges without blurring flat areas: light bilateral pass.
    img = cv2.bilateralFilter(img, d=7, sigmaColor=18, sigmaSpace=5)
    return img


def small_room(folder: Path) -> None:
    """At half size the last fine specks turn into jagged noise, so they go before scaling down."""
    img = cv2.GaussianBlur(cv2.medianBlur(read(folder / 'bloom-room.webp'), 5), (0, 0), 0.8)
    img = cv2.resize(img, (SMALL_WIDTH, round(img.shape[0] * SMALL_WIDTH / img.shape[1])), interpolation=cv2.INTER_AREA)
    write(folder / 'bloom-room-small.webp', img, (cv2.IMWRITE_WEBP_QUALITY, 92))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=ROOT / 'static' / 'art')
    ap.add_argument('--master', type=Path, default=None, help='folder for the lossless PNG masters')
    ap.add_argument('--preview', action='store_true', help='also write before/after crops')
    ap.add_argument('--small', action='store_true', help='only remake the small Bloom room')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.small:
        small_room(args.out)
        return
    for key, name in ROOMS.items():
        src = read(SOURCES / name)
        out = clean(src)
        if args.master:
            args.master.mkdir(parents=True, exist_ok=True)
            m = cv2.resize(out, (MASTER_WIDTH, round(out.shape[0] * MASTER_WIDTH / out.shape[1])), interpolation=cv2.INTER_AREA)
            write(args.master / f'{key}-clean-{MASTER_WIDTH}.png', m, (cv2.IMWRITE_PNG_COMPRESSION, 9))
        web = cv2.resize(out, (WEB_WIDTH, round(out.shape[0] * WEB_WIDTH / out.shape[1])), interpolation=cv2.INTER_AREA)
        write(args.out / f'{key}.webp', web, (cv2.IMWRITE_WEBP_QUALITY, WEB_QUALITY))
        if args.preview and args.master:
            before = cv2.resize(src, (out.shape[1], out.shape[0]), interpolation=cv2.INTER_AREA)
            H, W = out.shape[:2]
            for label, (x0, y0, x1, y1) in {'shelf': (.80, .0, .98, .25), 'sofa': (.55, .40, .75, .60), 'window': (.42, .0, .70, .35)}.items():
                box = (slice(int(y0 * H), int(y1 * H)), slice(int(x0 * W), int(x1 * W)))
                write(args.master / f'{key}-compare-{label}.png', np.hstack([before[box], out[box]]))
        print('cleaned', key)
    small_room(args.out)


if __name__ == '__main__':
    main()
