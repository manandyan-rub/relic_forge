"""Bloom Free Spins gift from the owner's drawn frames (art/sources/gift, all on one shared
2000x1414 canvas, so they already line up):

  base.webp       the open box (no lid)
  lid.webp        the lid resting on the box
  lid-lift.webp   the lid tipped up and away

    python scripts/prepare-gift.py

All frames are cut with the same square crop so they stay aligned in the game; stray specks
left on the canvas are removed first.
"""
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'art' / 'sources' / 'gift'
OUT = ROOT / 'static' / 'art'
FRAMES = {'base': 'base.webp', 'lid': 'lid.webp', 'lid-lift': 'lid-lift.webp'}


def clean(im):
	a = im.getchannel('A')
	body = a.point(lambda v: 255 if v > 20 else 0)
	body = body.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))  # drop specks
	keep = body.filter(ImageFilter.MaxFilter(9))  # but never trim the real outline
	im.putalpha(ImageChops.multiply(a, keep))
	return im


def main():
	frames = {k: clean(Image.open(SRC / v).convert('RGBA')) for k, v in FRAMES.items()}
	boxes = [f.getchannel('A').getbbox() for f in frames.values()]
	left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
	right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
	side = max(right - left, bottom - top) + 40
	cx, cy = (left + right) // 2, (top + bottom) // 2
	crop = (cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)
	for k, f in frames.items():
		out = f.crop(crop)
		out.save(OUT / f'bloom-gift-{k}.webp', 'WEBP', quality=92, method=6)
		print(f'bloom-gift-{k}', out.size, out.getchannel('A').getbbox())
	print('crop', crop)


if __name__ == '__main__':
	main()
