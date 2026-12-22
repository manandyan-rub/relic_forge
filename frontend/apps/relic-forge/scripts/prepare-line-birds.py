"""Birds for the winning-line fly-through, from our own Dragon Flight art:
the Azure Swift in Bloom, the Archaeopteryx in Blight.

    python scripts/prepare-line-birds.py        (needs ffmpeg with libvpx-vp9 on PATH)

- <bird>-fly-sheet:   the hand-drawn wing frames, cropped on one shared box so the body never jumps.
- <bird>-burst-sheet: the feather-and-dust burst video, resampled to a short one-shot. The video cuts
                      feathers off at its borders, so the frame edges are softened.
Frame layout, draw anchors and sizes go to src/petal/line-birds.json.
"""
import json
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
DRAGON = ROOT.parent / 'dragon-flight' / 'static'
OUT = ROOT / 'static' / 'art' / 'birds'
FLY_HEIGHT = 340
BURST_SIZE = (400, 300)

# box: crop on the 4093x2894 canvas; centre/length: the body between tail and beak;
# size: body length in reel cells; pop: grow the burst from the bird (the Archaeopteryx video
# already starts with the bird itself).
BIRDS = {
	'azure-swift': dict(count=9, order=[1, 2, 3, 4, 5, 6, 7, 9, 2, 1], box=(1080, 540, 2760, 2460),
		centre=(1752, 1764), length=1330, size=0.6, pop=True,
		burst=[0, 1, 2, 4, 6, 8, 11, 14, 17, 20, 23, 26, 30, 34, 38, 42, 46, 50, 54, 58]),
	'archaeopteryx': dict(count=8, order=[8, 7, 6, 5, 4, 3, 2, 1, 7, 8], box=(860, 530, 2770, 2480),
		centre=(1780, 1719), length=1763, size=0.76, pop=False,
		burst=[1, 2, 3, 4, 6, 8, 11, 14, 17, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60]),
}


def sheet(frames, cols, name, frame_ms, **extra):
	w, h = frames[0].size
	rows = -(-len(frames) // cols)
	im = Image.new('RGBA', (cols * w, rows * h), (0, 0, 0, 0))
	for i, f in enumerate(frames):
		im.paste(f, ((i % cols) * w, (i // cols) * h))
	path = OUT / f'{name}-sheet.webp'
	im.save(path, 'WEBP', quality=86, method=6)
	print(name, im.size, path.stat().st_size // 1024, 'KB')
	return dict(cols=cols, rows=rows, count=len(frames), frameW=w, frameH=h, frameMs=frame_ms, **extra)


def fly(name, b):
	x0, y0, x1, y1 = b['box']
	w, h = x1 - x0, y1 - y0
	size = (round(FLY_HEIGHT * w / h), FLY_HEIGHT)
	frames = [Image.open(DRAGON / 'creatures' / name / f'fly-{i:02d}.webp').convert('RGBA')
		.crop(b['box']).resize(size, Image.Resampling.LANCZOS) for i in range(1, b['count'] + 1)]
	return sheet(frames, 3, f'{name}-fly', 38,
		anchorX=round((b['centre'][0] - x0) / w, 4), anchorY=round((b['centre'][1] - y0) / h, 4),
		body=round(b['length'] / w, 4), size=b['size'], order=[i - 1 for i in b['order']])


def burst(name, b):
	mask = Image.new('L', BURST_SIZE, 0)
	ImageDraw.Draw(mask).rounded_rectangle((14, 14, BURST_SIZE[0] - 15, BURST_SIZE[1] - 15), 50, fill=255)
	mask = mask.filter(ImageFilter.GaussianBlur(8))
	with tempfile.TemporaryDirectory() as tmp:
		subprocess.run(['ffmpeg', '-v', 'error', '-c:v', 'libvpx-vp9', '-i', str(DRAGON / 'bursts' / f'{name}.webm'),
			'-an', '-pix_fmt', 'rgba', f'{tmp}/%03d.png'], check=True)
		frames = []
		for i in b['burst']:
			f = Image.open(f'{tmp}/{i + 1:03d}.png').convert('RGBA').resize(BURST_SIZE, Image.Resampling.LANCZOS)
			f.putalpha(ImageChops.multiply(f.getchannel('A'), mask))
			frames.append(f)
	return sheet(frames, 5, f'{name}-burst', 34, anchorX=0.5, anchorY=0.55, pop=b['pop'])


if __name__ == '__main__':
	OUT.mkdir(parents=True, exist_ok=True)
	meta = {name: {'fly': fly(name, b), 'burst': burst(name, b)} for name, b in BIRDS.items()}
	(ROOT / 'src' / 'petal' / 'line-birds.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
