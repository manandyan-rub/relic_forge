"""Wild and Scatter symbols from the owner's drawings (art/sources/symbols).

    python scripts/prepare-special-symbols.py

- bloom-wild:   folk flower; the hand-written "wild" under it is removed (too thin to read
                at reel size, and English-only); the paytable names the symbol instead.
- blight-wild:  the spiked star with withered sprigs.
- bloom-scatter:  the flower in its sun of flames.
- blight-scatter: the dark flower on a crescent moon with clouds.

Stray specks on the canvas are dropped, then each image is trimmed (never upscaled).
"""
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'art' / 'sources' / 'symbols'
OUT = ROOT / 'static' / 'art'


def clean(im):
	a = im.getchannel('A')
	body = a.point(lambda v: 255 if v > 20 else 0)
	body = body.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
	keep = body.filter(ImageFilter.MaxFilter(9))
	im.putalpha(ImageChops.multiply(a, keep))
	return im.crop(im.getchannel('A').getbbox())


def without_word(im):
	px = im.load()
	for y in range(355, 428):
		for x in range(185, 338):
			r, g, b, a = px[x, y]
			if a and g >= r - 10:  # the green word and its edge; the pink petals stay
				px[x, y] = (0, 0, 0, 0)
	return im


def save(im, name):
	im.save(OUT / f'{name}.webp', 'WEBP', quality=92, method=6)
	print(name, im.size)


def main():
	save(clean(without_word(Image.open(SRC / 'bloom-wild.png').convert('RGBA'))), 'bloom-wild')
	save(clean(Image.open(SRC / 'blight-wild.png').convert('RGBA')), 'blight-wild')
	save(clean(Image.open(SRC / 'bloom-scatter.png').convert('RGBA')), 'bloom-scatter')
	save(clean(Image.open(SRC / 'blight-scatter.png').convert('RGBA')), 'blight-scatter')


if __name__ == '__main__':
	main()
