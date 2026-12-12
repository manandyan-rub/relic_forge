"""Turn the owner's hand lettering (white on transparent, art/sources/lettering) into game art.

    python scripts/prepare-lettering.py

- the-last-petal: the header logo, baked as a cream fill with an ink outline and a small
  ink drop under it (the same paper-cut look as the rest of the UI).
- bloom / blight: one-colour masks for the world switch; CSS paints them with currentColor
  so the chosen and unchosen states keep their colours. Both are cropped to the same
  vertical band so their baselines line up.

Hairline seams where the letter shapes overlap are closed first (alpha close), so they
never show as light or dark slivers once the art is scaled down.
"""
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'art' / 'sources' / 'lettering'
OUT = ROOT / 'static' / 'art' / 'brand'
INK = (0x24, 0x17, 0x0f)
CREAM = (0xfb, 0xef, 0xd3)


def alpha(name):
	a = Image.open(SRC / f'{name}.webp').convert('RGBA').getchannel('A')
	# Close gaps up to ~4 px wide, then firm up the anti-aliased edge a little.
	return a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))


def solid(a, rgb):
	im = Image.new('RGBA', a.size, rgb + (0,))
	im.putalpha(a)
	return im


def save(im, name, height):
	im = im.resize((round(im.width * height / im.height), height), Image.Resampling.LANCZOS)
	im.save(OUT / f'{name}.webp', 'WEBP', quality=92, method=6)
	print(name, im.size)


def logo():
	a = alpha('the-last-petal')
	box = a.getbbox()
	pad, drop, stroke = 30, 12, 19
	a = a.crop((box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad + drop))
	outline = a.filter(ImageFilter.MaxFilter(stroke))
	under = ImageChops.offset(outline, 0, drop)
	ink = solid(ImageChops.lighter(outline, under), INK)
	ink.alpha_composite(solid(a, CREAM))
	ink = ink.crop(ink.getchannel('A').getbbox())
	save(ink, 'logo-the-last-petal', 168)


def worlds():
	masks = {n: alpha(n) for n in ('bloom', 'blight')}
	boxes = {n: m.getbbox() for n, m in masks.items()}
	top = min(b[1] for b in boxes.values())
	bottom = max(b[3] for b in boxes.values())
	for n, m in masks.items():
		b = boxes[n]
		save(solid(m.crop((b[0], top, b[2], bottom)), (255, 255, 255)), f'word-{n}', 96)


def banners():
	# English Bonus Buy button art (the words are painted in, so other languages keep the
	# translated text button). Trimmed only; never upscaled.
	for w in ('bloom', 'blight'):
		im = Image.open(SRC / f'bonus-buy-{w}.png').convert('RGBA')
		im = im.crop(im.getchannel('A').getbbox())
		im.save(OUT / f'bonus-buy-{w}.webp', 'WEBP', quality=92, method=6)
		print(f'bonus-buy-{w}', im.size)


def illustrated_logo():
	# Full illustrated logo (lantern, staff, hat): loading screen, and the header on larger
	# screens (on a dark plaque); phones keep the lettering-only logo.
	im = Image.open(SRC / 'logo-illustrated.webp').convert('RGBA')
	a = im.getchannel('A')
	body = a.point(lambda v: 255 if v > 20 else 0).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
	im.putalpha(ImageChops.multiply(a, body.filter(ImageFilter.MaxFilter(9))))
	im = im.crop(im.getchannel('A').getbbox())
	im = im.resize((900, round(im.height * 900 / im.width)), Image.Resampling.LANCZOS)
	im.save(OUT / 'logo-illustrated.webp', 'WEBP', quality=90, method=6)
	print('logo-illustrated', im.size)


if __name__ == '__main__':
	OUT.mkdir(parents=True, exist_ok=True)
	logo()
	worlds()
	banners()
	illustrated_logo()
