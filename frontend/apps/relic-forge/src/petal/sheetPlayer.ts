export interface SheetMeta {
	cols: number;
	rows: number;
	count: number;
	frameW: number;
	frameH: number;
	frameMs: number;
	/** Play the frames there and back: a swing between two still poses. */
	pingpong?: boolean;
	/** A sheet cut to the figure: the part of the full frame it covers (left, top, width, height as shares). */
	box?: number[];
}

export interface SheetLoopOptions {
	initialElapsedMs?: number;
	loop?: boolean;
	keepPaintedOnCleanup?: boolean;
	/** The first frame is on screen. */
	onStart?: () => void;
	onError?: () => void;
	onEnded?: () => void;
}

const sheetCache = new Map<string, Promise<CanvasImageSource>>();
const resolvedSheets = new Map<string, CanvasImageSource>();

export function getResolvedSheet(cacheKey: string): CanvasImageSource | null {
	return resolvedSheets.get(cacheKey) ?? null;
}

export function loadSheetSource(cacheKey: string, url: string): Promise<CanvasImageSource> {
	const cached = sheetCache.get(cacheKey);
	if (cached) return cached;
	const promise = (async (): Promise<CanvasImageSource> => {
		if (typeof createImageBitmap === 'function') {
			try {
				const res = await fetch(url);
				if (res.ok) {
					const bmp = await createImageBitmap(await res.blob());
					resolvedSheets.set(cacheKey, bmp);
					return bmp;
				}
			} catch {
				// Fall back to HTMLImageElement decoding below.
			}
		}
		const img = new Image();
		img.decoding = 'async';
		img.src = url;
		if (typeof img.decode === 'function') {
			await img.decode();
		} else {
			await new Promise<void>((resolve, reject) => {
				img.onload = () => resolve();
				img.onerror = () => reject(new Error(`Failed to load ${url}`));
			});
		}
		resolvedSheets.set(cacheKey, img);
		return img;
	})().catch((err) => {
		sheetCache.delete(cacheKey);
		throw err;
	});
	sheetCache.set(cacheKey, promise);
	return promise;
}

// Every character has a normal sheet, an HD one (`<name>-hd`, 1.5x) and a phone one (`<name>-sm`).
// Sheets are large once decoded (4 bytes a pixel), so they share a budget: past it, the ones that
// were used longest ago and are not playing are dropped. They come back from the browser's cache.
//
// A whole sheet can be 6000 px wide: drawing from it makes the GPU re-upload all of it for every
// frame, which drops animations to a few fps. So a character sheet is cut into small per-frame
// bitmaps once, when it loads.
type Frame = { image: CanvasImageSource; x: number; y: number };
const frameSets = new Map<string, Frame[]>();
const frameLoads = new Map<string, Promise<Frame[]>>();

function loadFrames(cacheKey: string, url: string, meta: SheetMeta): Promise<Frame[]> {
	const pending = frameLoads.get(cacheKey);
	if (pending) return pending;
	const load = (async () => {
		const sheet = await loadSheetSource(cacheKey, url);
		const at = Array.from({ length: meta.count }, (_, i) => ({ x: (i % meta.cols) * meta.frameW, y: Math.floor(i / meta.cols) * meta.frameH }));
		let frames: Frame[];
		if (typeof ImageBitmap !== 'undefined' && sheet instanceof ImageBitmap) {
			const cut = await Promise.all(at.map(({ x, y }) => createImageBitmap(sheet, x, y, meta.frameW, meta.frameH)));
			frames = cut.map((image) => ({ image, x: 0, y: 0 }));
			resolvedSheets.delete(cacheKey);
			sheetCache.delete(cacheKey);
			sheet.close();
		} else frames = at.map((spot) => ({ image: sheet, ...spot }));
		frameSets.set(cacheKey, frames);
		keepWithinBudget(cacheKey);
		return frames;
	})().catch((err) => {
		frameLoads.delete(cacheKey);
		throw err;
	});
	frameLoads.set(cacheKey, load);
	return load;
}

/** Download and cut a sheet ahead of time. */
export function preloadSheet(cacheKey: string, url: string, meta: SheetMeta) {
	void loadFrames(cacheKey, url, meta).catch(() => {});
}

/** The same for a sheet that is sure to be shown: it counts as playing, so the budget cannot drop it, until released. */
export function holdSheet(cacheKey: string, url: string, meta: SheetMeta): () => void {
	playing.set(cacheKey, (playing.get(cacheKey) ?? 0) + 1);
	preloadSheet(cacheKey, url, meta);
	let held = true;
	return () => {
		if (!held) return;
		held = false;
		playing.set(cacheKey, Math.max(0, (playing.get(cacheKey) ?? 1) - 1));
	};
}

const HD = '-hd';
const SMALL = '-sm';
export const phone = Math.min(screen.width, screen.height) < 600;
const BUDGET_BYTES = (phone ? 150 : 420) * 1024 * 1024;
const OVERSAMPLE = 1.5;
const playing = new Map<string, number>();

/**
 * The sheet to use for this canvas: HD where it is drawn big enough to show the difference, and a
 * small one with softened highlights (`-sm`) where fine detail would only turn into white dots.
 */
export function sheetFor(canvas: HTMLCanvasElement, name: string, sheets: Record<string, SheetMeta>): string {
	const base = sheets[name];
	if (!base) return name;
	const share = drawnWidth(canvas, base) / base.frameW;
	if (share > 0 && share <= 0.45 && sheets[name + SMALL]) return name + SMALL;
	const memory = (navigator as Navigator & { deviceMemory?: number }).deviceMemory;
	return share >= 0.7 && sheets[name + HD] && !(memory !== undefined && memory < 4) ? name + HD : name;
}

/** Screen pixels the character covers: layout size times the stage scale, so entry animations do not count. */
function drawnWidth(canvas: HTMLCanvasElement, meta: SheetMeta): number {
	// A dialog sits in the top layer, outside the scaled stage.
	const stage = canvas.closest<HTMLElement>('dialog, .stage');
	const scale = stage?.matches('.stage') && stage.offsetWidth ? stage.getBoundingClientRect().width / stage.offsetWidth : 1;
	const enlarged = Number(getComputedStyle(canvas).getPropertyValue('--enlarged')) || 1;
	return Math.min(canvas.offsetWidth, (canvas.offsetHeight * meta.frameW) / meta.frameH) * scale * enlarged * (window.devicePixelRatio || 1);
}

const frameBytes = (frames: Frame[]) => frames.reduce((sum, { image }) => sum + (typeof ImageBitmap !== 'undefined' && image instanceof ImageBitmap ? image.width * image.height * 4 : 0), 0);

/** `frameSets` is kept in order of use, oldest first. `latest` has just loaded and stays. */
function keepWithinBudget(latest: string) {
	let total = 0;
	for (const frames of frameSets.values()) total += frameBytes(frames);
	for (const [key, frames] of [...frameSets]) {
		if (total <= BUDGET_BYTES) return;
		if (key === latest || playing.get(key)) continue;
		total -= frameBytes(frames);
		for (const { image } of frames) if (typeof ImageBitmap !== 'undefined' && image instanceof ImageBitmap) image.close();
		frameSets.delete(key);
		frameLoads.delete(key);
	}
}

export function startCanvasSheetLoop(
	canvas: HTMLCanvasElement,
	meta: SheetMeta,
	cacheKey: string,
	url: string,
	optionsOrPhase: number | SheetLoopOptions = 0,
): () => void {
	const opts: SheetLoopOptions =
		typeof optionsOrPhase === 'number' ? { initialElapsedMs: optionsOrPhase } : optionsOrPhase;
	const loop = opts.loop ?? true;
	const keepPainted = opts.keepPaintedOnCleanup ?? false;
	const initialElapsedMs = opts.initialElapsedMs ?? 0;

	const stillImg = canvas.previousElementSibling;
	if (!keepPainted || canvas.dataset.painted !== '1') {
		stillImg?.classList.remove('canvas-ready');
	}
	const ctx = canvas.getContext('2d');
	if (!ctx) return () => {};
	// The canvas gets half as many pixels again as it is shown at: the scaled stage puts it between
	// screen pixels, which smears an exact fit. Not more than that, though: letting CSS shrink a big canvas skips pixels, which
	// turned the ink outlines into noise on phones; drawImage scales down properly.
	const fit = () => {
		const wanted = Math.ceil(drawnWidth(canvas, meta) * OVERSAMPLE);
		const width = wanted > 0 ? Math.min(meta.frameW, wanted) : meta.frameW;
		const height = Math.round((width * meta.frameH) / meta.frameW);
		if (canvas.width === width && canvas.height === height) return;
		canvas.width = width;
		canvas.height = height;
		ctx.imageSmoothingEnabled = true;
		ctx.imageSmoothingQuality = 'high';
		if (lastFrame >= 0) {
			const shown = lastFrame;
			lastFrame = -1;
			drawFrame(shown);
		}
	};

	const stepBias = Math.min(8, meta.frameMs * 0.14);
	const steps = loop && meta.pingpong ? Math.max(1, meta.count * 2 - 2) : meta.count;
	const loopFrame = (raw: number) => {
		const step = raw % steps;
		return step < meta.count ? step : steps - step;
	};
	const totalMs = Math.max(meta.frameMs, steps * meta.frameMs);
	let disposed = false;
	let ended = false;
	let markedReady = false;
	let raf = 0;
	let lastFrame = -1;
	let prevNow: number | null = null;
	let elapsed = loop ? initialElapsedMs % totalMs : Math.max(0, initialElapsedMs);
	let frames: Frame[] | null = frameSets.get(cacheKey) ?? null;
	playing.set(cacheKey, (playing.get(cacheKey) ?? 0) + 1);
	if (frames) {
		// Most recently used last.
		frameSets.delete(cacheKey);
		frameSets.set(cacheKey, frames);
	}

	const drawFrame = (idx: number) => {
		if (!frames || idx === lastFrame) return;
		lastFrame = idx;
		const { image, x, y } = frames[idx];
		ctx.clearRect(0, 0, canvas.width, canvas.height);
		ctx.drawImage(image, x, y, meta.frameW, meta.frameH, 0, 0, canvas.width, canvas.height);
		if (!markedReady) {
			markedReady = true;
			canvas.dataset.painted = '1';
			stillImg?.classList.add('canvas-ready');
			opts.onStart?.();
		}
	};

	const tick = (now: number) => {
		if (disposed || ended) return;
		if (document.hidden) {
			prevNow = null;
		} else if (frames) {
			if (prevNow !== null) {
				const dt = now - prevNow;
				elapsed += dt > 220 ? meta.frameMs : dt;
			}
			prevNow = now;
			const rawIdx = Math.floor((elapsed + stepBias) / meta.frameMs);
			if (!loop && rawIdx >= meta.count) {
				drawFrame(meta.count - 1);
				ended = true;
				opts.onEnded?.();
				return;
			}
			drawFrame(loop ? loopFrame(rawIdx) : Math.min(meta.count - 1, Math.max(0, rawIdx)));
		}
		raf = requestAnimationFrame(tick);
	};

	fit();
	const resized = new ResizeObserver(fit);
	resized.observe(canvas);
	window.addEventListener('resize', fit);

	const rawFirst = Math.floor((elapsed + stepBias) / meta.frameMs);
	const firstIdx = loop ? loopFrame(rawFirst) : Math.min(meta.count - 1, Math.max(0, rawFirst));
	if (frames) {
		drawFrame(firstIdx);
		raf = requestAnimationFrame(tick);
	} else {
		loadFrames(cacheKey, url, meta)
			.then((loaded) => {
				if (disposed) return;
				frames = loaded;
				drawFrame(firstIdx);
				raf = requestAnimationFrame(tick);
			})
			.catch(() => { if (!disposed) opts.onError?.(); });
	}

	return () => {
		if (disposed) return;
		disposed = true;
		playing.set(cacheKey, Math.max(0, (playing.get(cacheKey) ?? 1) - 1));
		cancelAnimationFrame(raf);
		resized.disconnect();
		window.removeEventListener('resize', fit);
		if (!keepPainted) {
			delete canvas.dataset.painted;
			stillImg?.classList.remove('canvas-ready');
		}
	};
}
