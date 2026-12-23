<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { getResolvedSheet, loadSheetSource } from './sheetPlayer';
	import birds from './line-birds.json';
	import type { LineWin, World } from './types';

	// A bird from our Dragon Flight flies along each winning line as it is counted and ends in its
	// feather burst on the last paid symbol: the Azure Swift in Bloom, the Archaeopteryx in Blight.
	let { line, world, reduced, flightMs = 460 }: { line?: LineWin; world: World; reduced: boolean; flightMs?: number } = $props();

	type BirdName = keyof typeof birds;
	const NAMES: Record<World, BirdName> = { BLOOM: 'azure-swift', BLIGHT: 'archaeopteryx' };
	const FADE_MS = 160;
	const sheet = (name: BirdName, part: 'fly' | 'burst') => ({ key: `${name}-${part}`, url: `./art/birds/${name}-${part}-sheet.webp?v=1` });

	type Point = { x: number; y: number };
	/** One counted line: the flight along its cells (in cell units), then the burst at its end. */
	type Flight = { bird: BirdName; path: Point[]; start: number; duration: number; tilt: number; leaving?: number };

	let canvas = $state<HTMLCanvasElement>();
	let reelWindow: HTMLElement | null = null;
	let flights: Flight[] = [];
	let raf = 0;
	// Layout pixels (the stage itself is CSS-scaled), with a margin so nothing clips at the edges.
	let cellW = 1, cellH = 1, pad = 0, scale = 1;

	function measure() {
		if (!canvas || !reelWindow) return;
		const w = reelWindow.clientWidth, h = reelWindow.clientHeight;
		if (!w || !h) return;
		cellW = w / 5;
		cellH = h / 5;
		pad = Math.round(cellW * 0.7);
		canvas.style.left = `${reelWindow.offsetLeft + reelWindow.clientLeft - pad}px`;
		canvas.style.top = `${reelWindow.offsetTop + reelWindow.clientTop - pad}px`;
		canvas.style.width = `${w + pad * 2}px`;
		canvas.style.height = `${h + pad * 2}px`;
		const onScreen = reelWindow.getBoundingClientRect().width / reelWindow.offsetWidth || 1;
		scale = Math.min(2.5, (window.devicePixelRatio || 1) * onScreen);
		const pw = Math.round((w + pad * 2) * scale), ph = Math.round((h + pad * 2) * scale);
		if (canvas.width !== pw || canvas.height !== ph) { canvas.width = pw; canvas.height = ph; }
	}

	/** Smooth curve through every paid cell, so the bird banks instead of turning corners. */
	function along(path: Point[], t: number): Point {
		const segments = path.length - 1;
		const scaled = Math.max(0, Math.min(segments, t * segments));
		const i = Math.min(segments - 1, Math.floor(scaled)), u = scaled - i;
		const p0 = path[Math.max(0, i - 1)], p1 = path[i], p2 = path[i + 1], p3 = path[Math.min(segments, i + 2)];
		const curve = (a: number, b: number, c: number, d: number) =>
			0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u * u * u);
		return { x: curve(p0.x, p1.x, p2.x, p3.x), y: curve(p0.y, p1.y, p2.y, p3.y) };
	}

	function draw(ctx: CanvasRenderingContext2D, key: string, meta: { cols: number; frameW: number; frameH: number; anchorX: number; anchorY: number }, frame: number, at: Point, width: number, angle: number, alpha: number) {
		const image = getResolvedSheet(key);
		if (!image) return;
		const height = width * meta.frameH / meta.frameW;
		ctx.save();
		ctx.globalAlpha = alpha;
		ctx.translate(pad + at.x * cellW, pad + at.y * cellH);
		ctx.rotate(angle);
		ctx.drawImage(image, (frame % meta.cols) * meta.frameW, Math.floor(frame / meta.cols) * meta.frameH, meta.frameW, meta.frameH,
			-width * meta.anchorX, -height * meta.anchorY, width, height);
		ctx.restore();
	}

	function tick(now: number) {
		raf = 0;
		const ctx = canvas?.getContext('2d');
		if (!canvas || !ctx) return;
		// Clear in real pixels: under a scale below 1 the right and bottom edge would keep old feathers.
		ctx.setTransform(1, 0, 0, 1, 0, 0);
		ctx.clearRect(0, 0, canvas.width, canvas.height);
		ctx.setTransform(scale, 0, 0, scale, 0, 0);
		const burstLength = (f: Flight) => birds[f.bird].burst.count * birds[f.bird].burst.frameMs;
		flights = flights.filter((f) => now - f.start < f.duration + burstLength(f) && !(f.leaving && now - f.leaving > FADE_MS));
		// Sizes follow the cell, capped by its height where the cells are wide.
		const unit = Math.min(cellW, cellH * 1.35);
		for (const f of flights) {
			const { fly, burst } = birds[f.bird];
			const age = Math.max(0, now - f.start);
			const fade = f.leaving ? Math.max(0, 1 - (now - f.leaving) / FADE_MS) : 1;
			if (age < f.duration) {
				const t = age / f.duration;
				const eased = t * (0.72 + 0.28 * t); // a last dash into the burst
				const at = along(f.path, eased), ahead = along(f.path, Math.min(1, eased + 0.03));
				const slope = Math.atan2((ahead.y - at.y) * cellH, Math.max(0.001, ahead.x - at.x) * cellW);
				f.tilt += (Math.max(-0.6, Math.min(0.6, slope * 0.8)) - f.tilt) * 0.25;
				const frame = fly.order[Math.floor(age / fly.frameMs) % fly.order.length];
				draw(ctx, sheet(f.bird, 'fly').key, fly, frame, at, unit * fly.size / fly.body, f.tilt, fade * Math.min(1, age / 60));
			} else {
				const since = age - f.duration, k = since / burstLength(f);
				const pop = burst.pop ? 0.55 + 0.45 * Math.min(1, since / 80) : 1;
				const width = unit * 1.55 * pop;
				draw(ctx, sheet(f.bird, 'burst').key, burst, Math.min(burst.count - 1, Math.floor(since / burst.frameMs)), f.path[f.path.length - 1], width, 0, fade * Math.min(1, (1 - k) * 4));
			}
		}
		if (flights.length) raf = requestAnimationFrame(tick);
	}
	function run() { if (!raf) raf = requestAnimationFrame(tick); }

	$effect(() => {
		const current = line;
		untrack(() => {
			if (!current || reduced) {
				// Line dismissed or reels moving again: clear the reels quickly.
				const now = performance.now();
				for (const f of flights) f.leaving ??= now;
				return;
			}
			const bird = NAMES[world];
			if (!getResolvedSheet(sheet(bird, 'fly').key) || !getResolvedSheet(sheet(bird, 'burst').key)) return;
			const cells = [...current.positions].sort((a, b) => a.reel - b.reel).map((p) => ({ x: p.reel + 0.5, y: p.row + 0.5 }));
			if (!cells.length) return;
			measure();
			flights.push({ bird, path: [{ x: cells[0].x - 0.7, y: cells[0].y }, ...cells], start: performance.now(), duration: flightMs, tilt: 0 });
			run();
		});
	});

	// Load only the bird of the current world.
	$effect(() => {
		for (const { key, url } of [sheet(NAMES[world], 'fly'), sheet(NAMES[world], 'burst')]) void loadSheetSource(key, url).catch(() => {});
	});

	onMount(() => {
		reelWindow = canvas?.parentElement?.querySelector('.reel-window') ?? null;
		measure();
		const observer = new ResizeObserver(measure);
		if (reelWindow) observer.observe(reelWindow);
		return () => { observer.disconnect(); cancelAnimationFrame(raf); };
	});
</script>

<canvas bind:this={canvas} class="payline-bird" aria-hidden="true"></canvas>

<style>
	.payline-bird { position: absolute; z-index: 7; pointer-events: none; }
</style>
