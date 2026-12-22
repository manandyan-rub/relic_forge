<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import type { World } from './types';

	let { world, reduced = false }: { world: World; reduced?: boolean } = $props();

	let canvas = $state<HTMLCanvasElement>();
	let raf = 0;
	let running = false;
	let lastTime = 0;
	let width = 1;
	let height = 1;
	let dpr = 1;
	let anticipatingReels: number[] = [];

	type Kind = 'spark' | 'petal' | 'ring' | 'beam' | 'streak';
	interface Particle {
		kind: Kind;
		x: number;
		y: number;
		vx: number;
		vy: number;
		size: number;
		endSize?: number;
		w?: number;
		h?: number;
		rot: number;
		vrot: number;
		life: number;
		maxLife: number;
		color: string;
		glow?: string;
		gravity?: number;
		drag?: number;
	}
	interface Comet {
		points: { x: number; y: number }[];
		progress: number;
		speed: number;
		color: string;
		glow: string;
	}

	const particles: Particle[] = [];
	const comets: Comet[] = [];
	const MAX_PARTICLES = 220;

	const PALETTES = {
		BLOOM: {
			sparks: ['#fff5cc', '#ffd66e', '#ffae42', '#9ee67a'],
			petals: ['#ffcabd', '#f6a29c', '#ffe3a3', '#ffd6c7'],
			ring: '#ffe285',
			beam: 'rgba(255, 224, 130, 0.72)',
			glow: '#ffbe45',
		},
		BLIGHT: {
			sparks: ['#ffe0f2', '#e882c8', '#ff8b4a', '#b67cff'],
			petals: ['#d474b4', '#a85598', '#f0a680', '#7e4884'],
			ring: '#ea86cc',
			beam: 'rgba(232, 130, 200, 0.68)',
			glow: '#d458a8',
		},
	} as const;

	function palette() {
		return PALETTES[world];
	}

	function pick<T>(arr: readonly T[]): T {
		return arr[Math.floor(Math.random() * arr.length)];
	}

	function resize() {
		if (!canvas) return;
		const rect = canvas.getBoundingClientRect();
		width = Math.max(1, rect.width);
		height = Math.max(1, rect.height);
		dpr = Math.min(2, window.devicePixelRatio || 1);
		const targetW = Math.round(width * dpr);
		const targetH = Math.round(height * dpr);
		if (canvas.width !== targetW || canvas.height !== targetH) {
			canvas.width = targetW;
			canvas.height = targetH;
		}
	}

	function push(p: Particle) {
		if (particles.length >= MAX_PARTICLES) particles.shift();
		particles.push(p);
		ensureLoop();
	}

	function ensureLoop() {
		if (running || reduced || !canvas) return;
		resize();
		running = true;
		lastTime = performance.now();
		raf = requestAnimationFrame(tick);
	}

	function stopLoop() {
		running = false;
		cancelAnimationFrame(raf);
	}

	function clearCanvas() {
		if (!canvas) return;
		const ctx = canvas.getContext('2d');
		ctx?.clearRect(0, 0, canvas.width, canvas.height);
	}

	function cellCenter(reel: number, row: number) {
		return {
			x: ((reel + 0.5) / 5) * width,
			y: ((row + 0.5) / 5) * height,
		};
	}

	/** Subtle dust puff on normal reel stop + radiant burst on Scatter/Wild hits. */
	export function burstReelStop(reel: number, specialRows: { row: number; kind: 'scatter' | 'wild' }[] = []) {
		if (reduced || !canvas) return;
		resize();
		const pal = palette();
		const colW = width / 5;
		const baseX = (reel + 0.5) * colW;
		const baseY = height - 6;

		// Soft ground puff where the reel slams home.
		for (let i = 0; i < 6; i++) {
			const spread = (Math.random() - 0.5) * colW * 0.72;
			push({
				kind: 'spark',
				x: baseX + spread,
				y: baseY - Math.random() * 10,
				vx: spread * 0.8 + (Math.random() - 0.5) * 28,
				vy: -24 - Math.random() * 44,
				size: 2.2 + Math.random() * 2.2,
				rot: 0,
				vrot: 0,
				life: 0,
				maxLife: 0.34 + Math.random() * 0.18,
				color: pick(pal.sparks),
				glow: pal.glow,
				gravity: 85,
				drag: 0.94,
			});
		}

		// Dramatic shockwave & star burst on every landed Scatter or Wild.
		for (const item of specialRows) {
			const { x, y } = cellCenter(reel, item.row);
			push({
				kind: 'ring',
				x,
				y,
				vx: 0,
				vy: 0,
				size: colW * 0.14,
				endSize: colW * (item.kind === 'scatter' ? 0.78 : 0.66),
				rot: 0,
				vrot: 0,
				life: 0,
				maxLife: 0.48,
				color: pal.ring,
				glow: pal.glow,
			});
			const count = item.kind === 'scatter' ? 18 : 14;
			for (let i = 0; i < count; i++) {
				const angle = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.25;
				const speed = 70 + Math.random() * 135;
				push({
					kind: i % 3 === 0 ? 'petal' : 'spark',
					x,
					y,
					vx: Math.cos(angle) * speed,
					vy: Math.sin(angle) * speed - 18,
					size: i % 3 === 0 ? 5.5 + Math.random() * 3.5 : 2.6 + Math.random() * 2.6,
					rot: Math.random() * Math.PI * 2,
					vrot: (Math.random() - 0.5) * 8,
					life: 0,
					maxLife: 0.5 + Math.random() * 0.3,
					color: i % 3 === 0 ? pick(pal.petals) : pick(pal.sparks),
					glow: pal.glow,
					gravity: 130,
					drag: 0.92,
				});
			}
		}
	}

	/** Full-height energy pillar, multiplier shockwave, and petal shower for Expanding Wilds. */
	export function burstWildExpand(reels: number[]) {
		if (reduced || !canvas || !reels.length) return;
		resize();
		const pal = palette();
		const colW = width / 5;
		const minR = Math.min(...reels);
		const maxR = Math.max(...reels);
		const cx = ((minR + maxR + 1) / 2) * colW;
		const spanW = (maxR - minR + 1) * colW;

		// Vertical light sweep beam across the expanding columns.
		push({
			kind: 'beam',
			x: cx,
			y: height / 2,
			vx: 0,
			vy: 0,
			size: 1,
			w: spanW * 0.96,
			h: height,
			rot: 0,
			vrot: 0,
			life: 0,
			maxLife: 0.56,
			color: pal.beam,
			glow: pal.glow,
		});

		// Multiplier badge impact shockwave near top of the expanded card.
		push({
			kind: 'ring',
			x: cx,
			y: height * 0.14,
			vx: 0,
			vy: 0,
			size: spanW * 0.12,
			endSize: spanW * 0.68,
			rot: 0,
			vrot: 0,
			life: 0,
			maxLife: 0.58,
			color: pal.ring,
			glow: pal.glow,
		});

		// Explosive cascade of petals & sparks along the Wild pillar.
		for (let i = 0; i < 34; i++) {
			const px = cx + (Math.random() - 0.5) * spanW * 0.88;
			const py = Math.random() * height;
			const isPetal = i % 2 === 0;
			push({
				kind: isPetal ? 'petal' : 'spark',
				x: px,
				y: py,
				vx: (px - cx) * 1.15 + (Math.random() - 0.5) * 85,
				vy: -60 - Math.random() * 140,
				size: isPetal ? 6 + Math.random() * 4.5 : 2.8 + Math.random() * 3,
				rot: Math.random() * Math.PI * 2,
				vrot: (Math.random() - 0.5) * 9,
				life: 0,
				maxLife: 0.68 + Math.random() * 0.42,
				color: isPetal ? pick(pal.petals) : pick(pal.sparks),
				glow: pal.glow,
				gravity: isPetal ? 110 : 185,
				drag: 0.94,
			});
		}
	}

	/** Payline comet streak (off while the bird flies the line) + sparkling cell bursts when a winning line highlights. */
	export function burstWinLine(positions: { reel: number; row: number }[], big = false, comet = true) {
		if (reduced || !canvas || !positions.length) return;
		resize();
		const pal = palette();
		const sorted = [...positions].sort((a, b) => a.reel - b.reel);
		const pts = sorted.map((p) => cellCenter(p.reel, p.row));

		if (comet && pts.length >= 2) {
			comets.push({
				points: pts,
				progress: 0,
				speed: big ? 2.4 : 2.8,
				color: pal.ring,
				glow: pal.glow,
			});
			ensureLoop();
		}

		const perCell = big ? 8 : 5;
		for (const pt of pts) {
			for (let i = 0; i < perCell; i++) {
				const angle = Math.random() * Math.PI * 2;
				const speed = 36 + Math.random() * 92;
				const isPetal = i === 0 || (big && i === 1);
				push({
					kind: isPetal ? 'petal' : 'spark',
					x: pt.x + (Math.random() - 0.5) * 18,
					y: pt.y + (Math.random() - 0.5) * 18,
					vx: Math.cos(angle) * speed,
					vy: Math.sin(angle) * speed - 22,
					size: isPetal ? 5 + Math.random() * 3.5 : 2.2 + Math.random() * 2.4,
					rot: Math.random() * Math.PI * 2,
					vrot: (Math.random() - 0.5) * 7,
					life: 0,
					maxLife: 0.46 + Math.random() * 0.28,
					color: isPetal ? pick(pal.petals) : pick(pal.sparks),
					glow: pal.glow,
					gravity: 95,
					drag: 0.93,
				});
			}
		}
	}

	/** Keep rising energy sparks alive on anticipating Scatter reels. */
	export function setAnticipation(reels: number[]) {
		anticipatingReels = reduced ? [] : [...reels];
		if (anticipatingReels.length) ensureLoop();
	}

	export function clear() {
		particles.length = 0;
		comets.length = 0;
		anticipatingReels = [];
		stopLoop();
		clearCanvas();
	}

	function drawStar(ctx: CanvasRenderingContext2D, x: number, y: number, r: number) {
		ctx.beginPath();
		for (let i = 0; i < 8; i++) {
			const rad = i % 2 === 0 ? r : r * 0.36;
			const a = (i * Math.PI) / 4;
			const px = x + Math.cos(a) * rad;
			const py = y + Math.sin(a) * rad;
			if (i === 0) ctx.moveTo(px, py);
			else ctx.lineTo(px, py);
		}
		ctx.closePath();
		ctx.fill();
	}

	function drawPetal(ctx: CanvasRenderingContext2D, x: number, y: number, size: number, rot: number) {
		ctx.save();
		ctx.translate(x, y);
		ctx.rotate(rot);
		ctx.beginPath();
		ctx.moveTo(0, -size);
		ctx.quadraticCurveTo(size * 0.85, -size * 0.2, 0, size);
		ctx.quadraticCurveTo(-size * 0.85, -size * 0.2, 0, -size);
		ctx.closePath();
		ctx.fill();
		ctx.restore();
	}

	function samplePolyline(pts: { x: number; y: number }[], t: number) {
		const segs = pts.length - 1;
		const scaled = Math.max(0, Math.min(segs, t * segs));
		const idx = Math.min(segs - 1, Math.floor(scaled));
		const local = scaled - idx;
		const a = pts[idx];
		const b = pts[idx + 1];
		return {
			x: a.x + (b.x - a.x) * local,
			y: a.y + (b.y - a.y) * local,
		};
	}

	function tick(now: number) {
		if (!running || !canvas) return;
		const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
		lastTime = now;

		if (document.hidden) {
			raf = requestAnimationFrame(tick);
			return;
		}

		// Spawn continuous rising energy sparks on anticipating columns.
		if (anticipatingReels.length) {
			const pal = palette();
			const colW = width / 5;
			for (const reel of anticipatingReels) {
				if (Math.random() < 0.55) {
					const edge = Math.random() < 0.5 ? 0.08 : 0.92;
					const x = (reel + (Math.random() < 0.65 ? edge : Math.random())) * colW;
					particles.push({
						kind: 'streak',
						x,
						y: height - Math.random() * 24,
						vx: (Math.random() - 0.5) * 18,
						vy: -220 - Math.random() * 190,
						size: 2.2 + Math.random() * 2,
						h: 14 + Math.random() * 16,
						rot: 0,
						vrot: 0,
						life: 0,
						maxLife: 0.45 + Math.random() * 0.28,
						color: pick(pal.sparks),
						glow: pal.glow,
						gravity: 0,
						drag: 0.98,
					});
					if (particles.length > MAX_PARTICLES) particles.shift();
				}
			}
		}

		const ctx = canvas.getContext('2d');
		if (!ctx) {
			stopLoop();
			return;
		}

		ctx.save();
		ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
		ctx.clearRect(0, 0, width, height);

		// Update & draw particles.
		for (let i = particles.length - 1; i >= 0; i--) {
			const p = particles[i];
			p.life += dt;
			if (p.life >= p.maxLife) {
				particles.splice(i, 1);
				continue;
			}
			const t = p.life / p.maxLife;
			const alpha = t < 0.12 ? t / 0.12 : 1 - (t - 0.12) / 0.88;

			if (p.drag) {
				const damp = Math.pow(p.drag, dt * 60);
				p.vx *= damp;
				p.vy *= damp;
			}
			if (p.gravity) p.vy += p.gravity * dt;
			p.x += p.vx * dt;
			p.y += p.vy * dt;
			p.rot += p.vrot * dt;

			ctx.save();
			ctx.globalCompositeOperation = p.kind === 'petal' ? 'source-over' : 'lighter';
			ctx.globalAlpha = Math.max(0, Math.min(1, alpha));

			if (p.kind === 'ring') {
				const radius = p.size + ((p.endSize ?? p.size * 4) - p.size) * (1 - Math.pow(1 - t, 3));
				ctx.globalAlpha *= 0.62;
				ctx.strokeStyle = p.color;
				ctx.lineWidth = Math.max(1, 3.6 * (1 - t));
				ctx.beginPath();
				ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
				ctx.stroke();
			} else if (p.kind === 'beam') {
				const bw = (p.w ?? 80) * (1 - t * 0.25);
				const bh = p.h ?? height;
				const grad = ctx.createLinearGradient(p.x - bw / 2, 0, p.x + bw / 2, 0);
				grad.addColorStop(0, 'transparent');
				grad.addColorStop(0.5, p.color);
				grad.addColorStop(1, 'transparent');
				ctx.fillStyle = grad;
				ctx.globalAlpha = Math.sin(t * Math.PI) * 0.72;
				ctx.fillRect(p.x - bw / 2, 0, bw, bh);
			} else if (p.kind === 'streak') {
				ctx.strokeStyle = p.color;
				ctx.lineWidth = p.size;
				ctx.lineCap = 'round';
				ctx.beginPath();
				ctx.moveTo(p.x, p.y);
				ctx.lineTo(p.x, p.y + (p.h ?? 16));
				ctx.stroke();
			} else if (p.kind === 'petal') {
				ctx.fillStyle = p.color;
				drawPetal(ctx, p.x, p.y, p.size * (0.75 + 0.25 * (1 - t)), p.rot);
			} else {
				ctx.fillStyle = p.color;
				drawStar(ctx, p.x, p.y, p.size * (1 - t * 0.35));
			}
			ctx.restore();
		}

		// Update & draw payline comet trails.
		for (let i = comets.length - 1; i >= 0; i--) {
			const c = comets[i];
			c.progress += c.speed * dt;
			if (c.progress >= 1.25) {
				comets.splice(i, 1);
				continue;
			}
			const headT = Math.min(1, c.progress);
			const head = samplePolyline(c.points, headT);
			const fade = c.progress > 1 ? Math.max(0, 1 - (c.progress - 1) / 0.25) : 1;

			// Emit tiny trail sparks behind the comet head.
			if (c.progress < 1 && Math.random() < 0.65) {
				particles.push({
					kind: 'spark',
					x: head.x + (Math.random() - 0.5) * 6,
					y: head.y + (Math.random() - 0.5) * 6,
					vx: (Math.random() - 0.5) * 35,
					vy: (Math.random() - 0.5) * 35 - 12,
					size: 2.2 + Math.random() * 1.8,
					rot: 0,
					vrot: 0,
					life: 0,
					maxLife: 0.28,
					color: c.color,
					glow: c.glow,
					drag: 0.92,
				});
			}

			ctx.save();
			ctx.globalCompositeOperation = 'lighter';
			ctx.globalAlpha = fade;
			const grad = ctx.createRadialGradient(head.x, head.y, 1, head.x, head.y, 18);
			grad.addColorStop(0, '#ffffff');
			grad.addColorStop(0.38, c.color);
			grad.addColorStop(1, 'transparent');
			ctx.fillStyle = grad;
			ctx.beginPath();
			ctx.arc(head.x, head.y, 18, 0, Math.PI * 2);
			ctx.fill();
			ctx.restore();
		}

		ctx.restore();

		if (particles.length === 0 && comets.length === 0 && anticipatingReels.length === 0) {
			stopLoop();
			clearCanvas();
			return;
		}
		raf = requestAnimationFrame(tick);
	}

	$effect(() => {
		if (reduced) clear();
	});

	onMount(() => {
		resize();
		const ro = new ResizeObserver(resize);
		if (canvas) ro.observe(canvas);
		return () => {
			ro.disconnect();
			stopLoop();
		};
	});

	onDestroy(() => stopLoop());
</script>

{#if !reduced}
	<canvas bind:this={canvas} class="reel-vfx-canvas" aria-hidden="true"></canvas>
{/if}

<style>
	.reel-vfx-canvas {
		position: absolute;
		inset: 0;
		z-index: 6;
		width: 100%;
		height: 100%;
		pointer-events: none;
	}
</style>
