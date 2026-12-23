"""Free Spins gift: the owner's green-screen clip of the box untying, opening and pouring out light.

    python scripts/prepare-gift.py [upscaled.mkv]

The 720p clip (art/sources/gift/opening-gift-box.mp4) is first upscaled 3x to 4K with Video2X
(Real-ESRGAN, animevideov3), which this script runs itself unless the upscaled file is passed in.
It is then keyed with a soft matte, so rays, stars and the floor shadow stay see-through, and saved
as sprite sheets in three sizes per world. Blight gets the same animation in wine and copper.
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CLIP = ROOT / 'art' / 'sources' / 'gift' / 'opening-gift-box.mp4'
OUT = ROOT / 'static' / 'art' / 'gift'
META = ROOT / 'src' / 'petal' / 'gift-sheets.json'
VIDEO2X = Path('C:/Program Files/Video2X Qt6/video2x.exe')

spec = importlib.util.spec_from_file_location('loops', ROOT / 'scripts' / 'prepare-wild-loops.py')
loops = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loops)

FIRST, LAST = 24, 93  # the box only sits there before frame 24
CROP = (0.115, 0.0, 0.89, 1.0)  # ribbons, lid and light, as fractions of the frame
SIZES = {'-hd': (720, 522), '': (480, 348), '-sm': (288, 209)}


def upscale(target: Path) -> Path:
	subprocess.run([str(VIDEO2X), '-i', str(CLIP), '-o', str(target), '-d', '0', '-p', 'realesrgan',
		'--realesrgan-model', 'realesr-animevideov3', '-s', '3', '-c', 'libx264', '-e', 'crf=8',
		'--pix-fmt', 'yuv444p', '--no-copy-streams', '--no-progress'], check=True)
	return target


def green_plate(frame: np.ndarray) -> np.ndarray:
	"""The empty green screen: a smooth curve fitted to the clean green of the first frame."""
	h, w = frame.shape[:2]
	small = cv2.resize(frame, (240, 135), interpolation=cv2.INTER_AREA)
	clean = cv2.erode(((small[:, :, 1] - np.maximum(small[:, :, 0], small[:, :, 2])) > 70).astype(np.uint8), np.ones((9, 9))) > 0

	def terms(hh: int, ww: int) -> np.ndarray:
		y, x = np.mgrid[-1 : 1 : hh * 1j, -1 : 1 : ww * 1j]
		return np.stack([x**i * y**j for i in range(6) for j in range(6 - i)], axis=-1)

	fit = np.linalg.lstsq(terms(135, 240)[clean], small[clean], rcond=None)[0]
	return np.clip(terms(h, w) @ fit, 0, 255).astype(np.float32)


def key(frame: np.ndarray, plate: np.ndarray) -> np.ndarray:
	"""Matte against the clean green plate, then take the green back out. Returns premultiplied RGBA 0..1."""
	f = frame.astype(np.float32)
	b, g, r = f[:, :, 0], f[:, :, 1], f[:, :, 2]
	plate_excess = np.maximum(plate[:, :, 1] - np.maximum(plate[:, :, 0], plate[:, :, 2]), 60.0)
	screen = (g - np.maximum(r, b)) / plate_excess  # 1 = bare green screen, 0 = covered
	alpha = np.clip((0.95 - screen) / 0.75, 0.0, 1.0)
	rgb = np.clip((f - (1.0 - alpha[:, :, None]) * plate) / np.maximum(alpha, 0.04)[:, :, None], 0.0, 255.0)[:, :, ::-1].copy()
	# See-through edges, rays and shadow may not be greener than warm light is. The dull green box stays.
	warm = rgb[:, :, 0] * 0.84 + rgb[:, :, 2] * 0.16
	free = np.maximum(1.0 - loops.smoothstep(0.9, 1.0, alpha), loops.smoothstep(125.0, 160.0, rgb[:, :, 1]))
	rgb[:, :, 1] = rgb[:, :, 1] * (1 - free) + np.minimum(rgb[:, :, 1], warm) * free
	# Dense glow over the screen: the screen has almost no red, so red alone tells how strong the light is.
	light = loops.smoothstep(-6.0, 14.0, g - r) * loops.smoothstep(130.0, 165.0, g) * loops.smoothstep(60.0, 100.0, r) * (1 - loops.smoothstep(0.35, 0.55, screen))
	power = np.clip((r - plate[:, :, 2]) / (235.0 - plate[:, :, 2]), 0.0, 1.0)
	pale = np.clip((b - plate[:, :, 0]) / np.maximum(r - plate[:, :, 2], 1.0), 0.3, 1.0)
	glow = np.dstack([np.full_like(r, 255.0), 196.0 + 59.0 * pale, 255.0 * pale])
	pre = rgb * alpha[:, :, None] * (1 - light[:, :, None]) + glow * power[:, :, None] * light[:, :, None]
	alpha = alpha * (1 - light) + power * light
	return np.dstack([pre / 255.0, alpha]).astype(np.float32)


def blight(pre: np.ndarray) -> np.ndarray:
	"""Green box to dark wine, gold ribbon to copper; the light keeps its warmth."""
	alpha = pre[:, :, 3:]
	rgb = np.clip(pre[:, :, :3] / np.maximum(alpha, 1e-3), 0, 1)
	hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
	h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
	green = loops.smoothstep(46.0, 56.0, h) * (1 - loops.smoothstep(165.0, 190.0, h)) * (1 - loops.smoothstep(0.62, 0.78, v)) * loops.smoothstep(0.9, 0.99, pre[:, :, 3])
	gold = (1 - green) * loops.smoothstep(8.0, 20.0, h) * (1 - loops.smoothstep(50.0, 60.0, h)) * (1 - 0.6 * loops.smoothstep(0.85, 1.0, v))
	wine = cv2.cvtColor(np.dstack([np.full_like(h, 346.0), np.clip(s * 1.25, 0, 0.66), v * 0.8]).astype(np.float32), cv2.COLOR_HSV2RGB)
	copper = cv2.cvtColor(np.dstack([np.maximum(h - 14.0, 0.0), np.clip(s * 1.15, 0, 1), v * 0.97]).astype(np.float32), cv2.COLOR_HSV2RGB)
	for tone, weight in ((wine, green[:, :, None]), (copper, gold[:, :, None])):
		rgb = rgb * (1 - weight) + tone * weight
	return np.dstack([rgb * alpha, alpha]).astype(np.float32)


def straight(pre: np.ndarray) -> np.ndarray:
	a = pre[:, :, 3:]
	return (np.dstack([np.clip(pre[:, :, :3] / np.maximum(a, 1e-3), 0, 1), np.clip(a, 0, 1)]) * 255.0).round().astype(np.uint8)


def main() -> None:
	args = [a for a in sys.argv[1:] if not a.startswith('--')]
	preview = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--preview=')), None)
	with tempfile.TemporaryDirectory() as tmp:
		source = Path(args[0]) if args else upscale(Path(tmp) / 'gift.mkv')
		cap = cv2.VideoCapture(str(source))
		frames = []
		while True:
			ok, frame = cap.read()
			if not ok:
				break
			frames.append(cv2.resize(frame, (1920, 1080), interpolation=cv2.INTER_AREA))
		cap.release()
	plate = green_plate(frames[0].astype(np.float32))
	x0, y0, x1, y1 = (round(c * s) for c, s in zip(CROP, (1920, 1080, 1920, 1080)))
	h, w = y1 - y0, x1 - x0
	# Light reaches the edge of the clip: fade it out instead of ending in a straight line.
	fx = np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * 0.07)
	fy = np.arange(h) / (h * 0.16)
	fade = np.outer(loops.smoothstep(0, 1, np.minimum(fy, 1)), loops.smoothstep(0, 1, np.minimum(fx, 1))).astype(np.float32)[:, :, None]

	def cut(i: int) -> dict:
		pre = key(frames[i][y0:y1, x0:x1], plate[y0:y1, x0:x1]) * fade
		return {suffix: cv2.resize(pre, size, interpolation=cv2.INTER_AREA) for suffix, size in SIZES.items()}

	wanted = [FIRST + i for i in (0, 22, 40, 46, 56, 69)] if preview else range(FIRST, LAST + 1)
	with ThreadPoolExecutor(6) as pool:
		cuts = list(pool.map(cut, wanted))
	look = lambda world, suffix: [straight(blight(c[suffix]) if world == 'blight' else c[suffix]) for c in cuts]
	if preview:
		rows = [np.hstack(look(world, '-hd')) for world in ('bloom', 'blight')]
		Image.fromarray(np.vstack(rows), 'RGBA').save(preview)
		return
	OUT.mkdir(parents=True, exist_ok=True)
	loops.OUT_DIR = OUT
	loops.FRAME_MS = 1000 / 24

	def save(job: tuple[str, str]):
		world, suffix = job
		images = look(world, suffix)
		name = f'{world}-gift{suffix}'
		meta = loops.save_sheet(name, images, 'win', limit=8192 if suffix == '-hd' else loops.MAX_SHEET_DIM)
		(OUT / f'{name}-still.webp').unlink(missing_ok=True)
		if suffix == '':  # reduced motion and fallback: open and glowing
			Image.fromarray(images[-1], 'RGBA').save(OUT / f'{name}-still.webp', 'WEBP', quality=88)
		return name, meta

	with ThreadPoolExecutor(3) as pool:
		meta = dict(pool.map(save, [(world, suffix) for world in ('bloom', 'blight') for suffix in SIZES]))
	META.write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
	main()
