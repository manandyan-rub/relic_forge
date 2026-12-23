"""Layers for the 3:4 game tile in Stake's Media editor, made from the original drawings.

Writes art/stake-tile/background.jpg and foreground.png (transparent), both 1536x2048 and aligned:
Stake lays its own colour fade, title and studio name over the lower half, so there is no text here.

Usage:
    python scripts/prepare-stake-tile.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'art' / 'sources'
OUT = ROOT / 'art' / 'stake-tile'
W, H = 1536, 2048


def background() -> Image.Image:
    room = Image.open(SRC / 'Untitled97_Restored2.jpg').convert('RGB')
    rw, rh = room.size
    # The window sits behind his head; the table and rug would only end up under the title.
    h = rh * 0.86
    w = h * W / H
    left = rw * 0.535 - w / 2
    im = np.asarray(room.crop((round(left), round(rh * 0.02), round(left + w), round(rh * 0.02 + h))).resize((W, H), Image.LANCZOS))
    im = cv2.GaussianBlur(im, (0, 0), 3.2).astype(np.float32)  # a little depth, so he stands out
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((x - W / 2) / (W * 0.46)) ** 2 + ((y - H * 0.30) / (H * 0.32)) ** 2))[:, :, None]
    im = im + (255 - im) * glow * np.array([0.34, 0.29, 0.16], np.float32)
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


def foreground() -> Image.Image:
    gnome = Image.open(SRC / 'Untitled91_0004-35-53.png').convert('RGBA')
    a = np.asarray(gnome).copy()
    small = cv2.resize((a[:, :, 3] > 60).astype(np.uint8), None, fx=0.25, fy=0.25, interpolation=cv2.INTER_NEAREST)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(small, connectivity=8)
    keep = np.isin(labels, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 400]).astype(np.uint8)
    keep = cv2.resize(cv2.dilate(keep, np.ones((5, 5), np.uint8)), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_NEAREST)
    a[:, :, 3] *= keep  # stray brush marks
    gnome = Image.fromarray(a)
    gnome = gnome.crop(gnome.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox())
    w = round(W * 0.88)
    gnome = gnome.resize((w, round(gnome.height * w / gnome.width)), Image.LANCZOS)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.paste(gnome, ((W - w) // 2, round(H * 0.045)))
    return out


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    background().save(OUT / 'background.jpg', quality=94, subsampling=0)
    foreground().save(OUT / 'foreground.png', optimize=True)
    for p in sorted(OUT.iterdir()):
        print(p.relative_to(ROOT).as_posix(), Image.open(p).size, Image.open(p).mode, p.stat().st_size // 1024, 'KB')
