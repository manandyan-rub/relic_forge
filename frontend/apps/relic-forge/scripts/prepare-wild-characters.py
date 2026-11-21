"""Cut the supplied character drawings into a base layer plus moving parts for the
character Wild columns. Pixels are never repainted: each part is an alpha-masked
copy of the original, and the base keeps a small overlap ring around each pivot so
small rotations never open a gap at the joint.

    python scripts/prepare-wild-characters.py

Coordinates below are authored on a 600 px-tall crop of each drawing.
"""
from pathlib import Path
import json, math
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'art' / 'sources'
OUT = ROOT / 'static' / 'art' / 'wild'
HEIGHT = 640
AUTHOR_H = 600

CHARACTERS = {
	'bloom-grandma': dict(src='Ռիմա2_20260607152304.png', parts=[
		dict(name='hand', anim='wave', pivot=(326, 182), overlap=14,
			poly=[(318, 150), (352, 146), (418, 160), (419, 198), (360, 202), (318, 200)]),
	]),
	'bloom-gnome': dict(src='Untitled91_0004-35-53.png', parts=[
		# Both arms stay still (owner's choice); the gnome only breathes.
	]),
	'bloom-traveler': dict(src='Untitled90 (2).png', parts=[
		dict(name='lantern', anim='swing', pivot=(38, 52), overlap=6,
			poly=[(0, 46), (49, 46), (49, 160), (0, 160)]),
	]),
	'blight-skull': dict(src='Untitled92 (2).png', parts=[
		dict(name='stone', anim='bob', pivot=(128, 262), overlap=14,
			poly=[(36, 212), (132, 212), (138, 302), (36, 304)]),
	]),
	'blight-brute': dict(src='Untitled108 (1).png', parts=[
		dict(name='fist', anim='pump', pivot=(66, 262), overlap=12,
			poly=[(0, 218), (72, 218), (72, 302), (0, 302)]),
	]),
	'blight-keeper': dict(src='Untitled94 (1).png', parts=[
		# Chain and spiked ball only: a narrow column for the chain, a box for the ball,
		# clear of the hand wrap and hanging cloth strands beside it.
		dict(name='flail', anim='pendulum', pivot=(75, 172), overlap=4,
			poly=[(67, 172), (81, 172), (81, 244), (104, 252), (104, 316), (36, 316), (36, 252), (67, 244)]),
	]),
}


def load(name):
	im = Image.open(SOURCES / name).convert('RGBA')
	im = im.crop(im.getchannel('A').getbbox())
	return im.resize((round(im.width * HEIGHT / im.height), HEIGHT), Image.Resampling.LANCZOS)


def main():
	OUT.mkdir(parents=True, exist_ok=True)
	manifest = {}
	k = HEIGHT / AUTHOR_H
	for key, spec in CHARACTERS.items():
		im = load(spec['src'])
		w, h = im.size
		base_alpha = im.getchannel('A')
		rig = dict(width=w, height=h, parts=[])
		for part in spec['parts']:
			poly = [(x * k, y * k) for x, y in part['poly']]
			px, py = part['pivot'][0] * k, part['pivot'][1] * k
			mask = Image.new('L', im.size, 0)
			ImageDraw.Draw(mask).polygon(poly, fill=255)
			mask = mask.filter(ImageFilter.GaussianBlur(0.8))
			piece = im.copy()
			piece.putalpha(ImageChops.multiply(base_alpha, mask))
			box = piece.getchannel('A').getbbox()
			piece = piece.crop(box)
			# Remove the part from the base, except a ring around the pivot that stays as overlap.
			keep = Image.new('L', im.size, 0)
			if 'keep' in part:
				ImageDraw.Draw(keep).polygon([(x * k, y * k) for x, y in part['keep']], fill=255)
			else:
				r = part['overlap'] * k
				ImageDraw.Draw(keep).ellipse([px - r, py - r, px + r, py + r], fill=255)
			# Seam filler: near the joint, the base also keeps a thin strip along the inside of the
			# cut line, so a rotating part always has original pixels behind it (no light slivers).
			hard = Image.new('L', im.size, 0)
			ImageDraw.Draw(hard).polygon(poly, fill=255)
			band = ImageChops.subtract(hard, hard.filter(ImageFilter.MinFilter(13)))
			joint = Image.new('L', im.size, 0)
			jr = part.get('joint', 46) * k
			ImageDraw.Draw(joint).ellipse([px - jr, py - jr, px + jr, py + jr], fill=255)
			keep = ImageChops.lighter(keep, ImageChops.multiply(band, joint))
			cut = ImageChops.subtract(mask, keep)
			base_alpha = ImageChops.subtract(base_alpha, cut)
			piece.save(OUT / f"{key}-{part['name']}.webp", 'WEBP', quality=90, method=6)
			rig['parts'].append(dict(
				name=part['name'], anim=part['anim'],
				left=box[0] / w * 100, top=box[1] / h * 100,
				width=(box[2] - box[0]) / w * 100, height=(box[3] - box[1]) / h * 100,
				originX=(px - box[0]) / (box[2] - box[0]) * 100, originY=(py - box[1]) / (box[3] - box[1]) * 100,
			))
		base = im.copy()
		base.putalpha(base_alpha)
		base.save(OUT / f'{key}-base.webp', 'WEBP', quality=90, method=6)
		manifest[key] = rig
		print(key, im.size, [p['name'] for p in rig['parts']])
	(ROOT / 'src' / 'petal' / 'wild-rigs.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')


if __name__ == '__main__':
	main()
