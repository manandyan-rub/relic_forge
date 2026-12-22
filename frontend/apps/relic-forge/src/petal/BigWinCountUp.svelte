<script lang="ts">
	import { tr, t, locale } from './i18n';
	import { art } from './config';
	import { stateBet } from 'state-shared';
	import { currencyStep } from '../game/currency';
	import { onMount } from 'svelte';
	import { sheetFor, startCanvasSheetLoop, type SheetMeta } from './sheetPlayer';
	import rawSheets from './wild-sheets.json';
	import type { World } from './types';
	import type { createWinCountAudio } from './winCountAudio';

	let {
		world, amount, multiplier, format, reduced, sound, countAudio, oncontinue, kicker, title,
	}: {
		world: World;
		/** Defaults give the big-win screen; the free-spins summary passes its own heading. */
		kicker?: string;
		title?: string;
		amount: number;
		multiplier: number;
		format: (amount: number) => string;
		reduced: boolean;
		sound: boolean;
		countAudio?: ReturnType<typeof createWinCountAudio>;
		oncontinue: (stopAutoplay?: boolean) => void;
	} = $props();

	const id = $props.id();
	let dialog = $state<HTMLDialogElement>();
	let button = $state<HTMLButtonElement>();
	let fxCanvas = $state<HTMLCanvasElement>();
	let charCanvas = $state<HTMLCanvasElement>();
	const sheets = rawSheets as Record<string, SheetMeta>;
	const winCharKey = $derived(world === 'BLOOM' ? 'bloom-stage-win' : 'blight-stage-win');
	const winCharMeta = $derived(sheets[winCharKey]);

	$effect(() => {
		const canvas = charCanvas;
		const name = winCharKey;
		if (!canvas || !sheets[name] || reduced) return;
		let stop: (() => void) | undefined;
		// The dialog opens after mount, so measure on the next frame; small screens hide the character.
		const opening = requestAnimationFrame(() => {
			if (!canvas.offsetWidth) return;
			const key = sheetFor(canvas, name, sheets);
			// At the video's own 24 fps; a longer count keeps him cheering instead of freezing on the last frame.
			const meta = { ...sheets[key], frameMs: 1000 / 24 };
			stop = startCanvasSheetLoop(canvas, meta, key, `./art/wild/${key}-sheet.webp?v=28`, { loop: false, swayFrom: Math.round(meta.count * 0.6) });
		});
		return () => { cancelAnimationFrame(opening); stop?.(); };
	});
	const HOLD_MS = 1400;
	const countMs = $derived(multiplier >= 100 ? 3600 : multiplier >= 50 ? 2940 : 2460);
	let displayed = $state(0);
	let counting = $state(true);
	let mounted = false;
	let dismissed = false;
	let frame = 0;
	let fxFrame = 0;
	let hold: ReturnType<typeof setTimeout> | undefined;
	const target = $derived(format(amount));
	const ratio = $derived(`${new Intl.NumberFormat(locale(), { maximumFractionDigits: 2 }).format(multiplier)}×`);
	const liveMult = $derived(amount > 0 ? (displayed / amount) * multiplier : multiplier);
	const tier = $derived<'big' | 'mega' | 'epic'>(liveMult >= 100 ? 'epic' : liveMult >= 50 ? 'mega' : 'big');

	type FxParticle = {
		kind: 'coin' | 'petal' | 'spark' | 'ring';
		x: number;
		y: number;
		vx: number;
		vy: number;
		size: number;
		endSize?: number;
		rot: number;
		vrot: number;
		spin: number;
		vspin: number;
		life: number;
		maxLife: number;
		color: string;
		accent?: string;
	};
	const fxParticles: FxParticle[] = [];
	let fxWidth = 1;
	let fxHeight = 1;
	let fxDpr = 1;
	let lastTier: 'big' | 'mega' | 'epic' = 'big';
	let rayAngle = 0;

	const FX_PALETTE = {
		BLOOM: {
			rayA: 'rgba(255, 224, 130, 0.22)',
			rayB: 'rgba(255, 190, 82, 0.08)',
			petals: ['#ffc8ba', '#f69e98', '#ffe3a8', '#ffd8cc'],
			sparks: ['#fff7d4', '#ffd86e', '#ffae3d'],
			coinFace: '#f7ca62',
			coinEdge: '#b8761a',
			ring: '#ffe492',
		},
		BLIGHT: {
			rayA: 'rgba(234, 136, 206, 0.22)',
			rayB: 'rgba(240, 146, 98, 0.08)',
			petals: ['#d878b8', '#a85296', '#f2aa82', '#82468a'],
			sparks: ['#ffe4f6', '#ec86ce', '#ff9452'],
			coinFace: '#e8a878',
			coinEdge: '#8a4834',
			ring: '#f094d4',
		},
	} as const;

	function triggerCelebrationBurst(strong = false) {
		if (reduced || !fxCanvas) return;
		const pal = FX_PALETTE[world];
		const cx = fxWidth / 2;
		const cy = fxHeight * 0.48;
		fxParticles.push({
			kind: 'ring',
			x: cx,
			y: cy,
			vx: 0,
			vy: 0,
			size: Math.min(fxWidth, fxHeight) * 0.06,
			endSize: Math.min(fxWidth, fxHeight) * (strong ? 0.62 : 0.44),
			rot: 0,
			vrot: 0,
			spin: 0,
			vspin: 0,
			life: 0,
			maxLife: strong ? 0.72 : 0.54,
			color: pal.ring,
		});
		const count = strong ? 44 : 24;
		for (let i = 0; i < count; i++) {
			const angle = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.22;
			const speed = (strong ? 160 : 120) + Math.random() * 260;
			const roll = i % 3;
			fxParticles.push({
				kind: roll === 0 ? 'coin' : roll === 1 ? 'petal' : 'spark',
				x: cx,
				y: cy,
				vx: Math.cos(angle) * speed,
				vy: Math.sin(angle) * speed - 90,
				size: roll === 0 ? 9 + Math.random() * 5 : roll === 1 ? 7 + Math.random() * 5 : 3 + Math.random() * 3,
				rot: Math.random() * Math.PI * 2,
				vrot: (Math.random() - 0.5) * 8,
				spin: Math.random() * Math.PI * 2,
				vspin: 6 + Math.random() * 7,
				life: 0,
				maxLife: 1.05 + Math.random() * 0.65,
				color: roll === 0 ? pal.coinFace : roll === 1 ? pal.petals[i % pal.petals.length] : pal.sparks[i % pal.sparks.length],
				accent: pal.coinEdge,
			});
		}
	}

	function startFxLoop() {
		if (reduced || !fxCanvas) return;
		const resize = () => {
			if (!fxCanvas) return;
			const rect = fxCanvas.getBoundingClientRect();
			fxWidth = Math.max(1, rect.width);
			fxHeight = Math.max(1, rect.height);
			fxDpr = Math.min(2, window.devicePixelRatio || 1);
			fxCanvas.width = Math.round(fxWidth * fxDpr);
			fxCanvas.height = Math.round(fxHeight * fxDpr);
		};
		resize();
		const ro = new ResizeObserver(resize);
		ro.observe(fxCanvas);
		triggerCelebrationBurst(false);
		// Pre-seed ambient petals & sparks so the very first rendered frame is already alive.
		const seedPal = FX_PALETTE[world];
		for (let i = 0; i < 24; i++) {
			const isPetal = i % 2 === 0;
			fxParticles.push({
				kind: isPetal ? 'petal' : 'spark',
				x: Math.random() * fxWidth,
				y: Math.random() * fxHeight,
				vx: (Math.random() - 0.5) * 60,
				vy: isPetal ? 35 + Math.random() * 55 : -(40 + Math.random() * 70),
				size: isPetal ? 6.5 + Math.random() * 4 : 2.6 + Math.random() * 2.5,
				rot: Math.random() * Math.PI * 2,
				vrot: (Math.random() - 0.5) * 5,
				spin: 0,
				vspin: 0,
				life: 0.2,
				maxLife: 2.2 + Math.random() * 1.1,
				color: isPetal ? seedPal.petals[i % seedPal.petals.length] : seedPal.sparks[i % seedPal.sparks.length],
			});
		}

		let prev = performance.now();
		let spawnCarry = 0;

		const render = (now: number) => {
			if (dismissed || !fxCanvas) return;
			const dt = Math.min(0.05, Math.max(0.001, (now - prev) / 1000));
			prev = now;
			if (document.hidden) {
				fxFrame = requestAnimationFrame(render);
				return;
			}

			const ctx = fxCanvas.getContext('2d');
			if (!ctx) return;

			const pal = FX_PALETTE[world];
			const intensity = tier === 'epic' ? 1.45 : tier === 'mega' ? 1.2 : 1;
			rayAngle += dt * (counting ? 0.24 * intensity : 0.12);

			// Continuous upward fountain of coins, petals, and sparks while open.
			const rate = (counting ? 24 : 12) * intensity;
			spawnCarry += dt * rate;
			while (spawnCarry >= 1 && fxParticles.length < 130) {
				spawnCarry -= 1;
				const roll = Math.random();
				const fromBottom = roll < 0.6;
				const x = fromBottom
					? fxWidth * (0.2 + Math.random() * 0.6)
					: Math.random() * fxWidth;
				const y = fromBottom ? fxHeight + 16 : -16;
				const kind = roll < 0.34 ? 'coin' : roll < 0.72 ? 'petal' : 'spark';
				fxParticles.push({
					kind,
					x,
					y,
					vx: (Math.random() - 0.5) * (fromBottom ? 190 : 75),
					vy: fromBottom ? -(320 + Math.random() * 260) : 70 + Math.random() * 90,
					size: kind === 'coin' ? 8 + Math.random() * 4.5 : kind === 'petal' ? 6.5 + Math.random() * 4.5 : 2.6 + Math.random() * 2.8,
					rot: Math.random() * Math.PI * 2,
					vrot: (Math.random() - 0.5) * 6.5,
					spin: Math.random() * Math.PI * 2,
					vspin: 5 + Math.random() * 6,
					life: 0,
					maxLife: fromBottom ? 1.85 + Math.random() * 0.8 : 2.6 + Math.random() * 1.1,
					color:
						kind === 'coin'
							? pal.coinFace
							: kind === 'petal'
								? pal.petals[Math.floor(Math.random() * pal.petals.length)]
								: pal.sparks[Math.floor(Math.random() * pal.sparks.length)],
					accent: pal.coinEdge,
				});
			}

			ctx.save();
			ctx.setTransform(fxDpr, 0, 0, fxDpr, 0, 0);
			ctx.clearRect(0, 0, fxWidth, fxHeight);

			// Rotating volumetric sunburst rays in two batched passes (zero per-ray allocations).
			const cx = fxWidth / 2;
			const cy = fxHeight * 0.48;
			const maxR = Math.hypot(fxWidth, fxHeight) * 0.72;
			const rayCount = tier === 'epic' ? 16 : 12;
			ctx.save();
			ctx.translate(cx, cy);
			ctx.rotate(rayAngle);
			ctx.globalCompositeOperation = 'lighter';
			for (let parity = 0; parity < 2; parity++) {
				const grad = ctx.createRadialGradient(0, 0, 12, 0, 0, maxR);
				grad.addColorStop(0, parity === 0 ? pal.rayA : pal.rayB);
				grad.addColorStop(0.55, 'rgba(255, 210, 120, 0.04)');
				grad.addColorStop(1, 'transparent');
				ctx.fillStyle = grad;
				ctx.beginPath();
				for (let i = parity; i < rayCount; i += 2) {
					const a0 = (i / rayCount) * Math.PI * 2;
					const a1 = a0 + (Math.PI / rayCount) * 0.72;
					ctx.moveTo(0, 0);
					ctx.arc(0, 0, maxR, a0, a1);
					ctx.closePath();
				}
				ctx.fill();
			}
			ctx.restore();

			// Update & draw celebration particles (fast batched/no-shadowBlur rendering).
			for (let i = fxParticles.length - 1; i >= 0; i--) {
				const p = fxParticles[i];
				p.life += dt;
				if (p.life >= p.maxLife) {
					fxParticles.splice(i, 1);
					continue;
				}
				const prog = p.life / p.maxLife;
				const alpha = prog < 0.1 ? prog / 0.1 : 1 - Math.max(0, (prog - 0.65) / 0.35);

				if (p.kind !== 'ring') {
					p.vy += (p.kind === 'petal' ? 95 : 260) * dt;
					p.x += p.vx * dt + (p.kind === 'petal' ? Math.sin(p.life * 4 + p.rot) * 24 * dt : 0);
					p.y += p.vy * dt;
					p.rot += p.vrot * dt;
					p.spin += p.vspin * dt;
				}

				ctx.save();
				const a = Math.max(0, Math.min(1, alpha));
				ctx.globalAlpha = a;
				if (p.kind === 'ring') {
					ctx.globalCompositeOperation = 'lighter';
					const r = p.size + ((p.endSize ?? 280) - p.size) * (1 - Math.pow(1 - prog, 3));
					ctx.strokeStyle = p.color;
					ctx.lineWidth = Math.max(1.5, 7 * (1 - prog));
					ctx.beginPath();
					ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
					ctx.stroke();
				} else if (p.kind === 'coin') {
					const squash = Math.max(0.22, Math.abs(Math.cos(p.spin)));
					ctx.translate(p.x, p.y);
					ctx.rotate(p.rot);
					ctx.scale(squash, 1);
					ctx.fillStyle = p.color;
					ctx.strokeStyle = p.accent ?? '#9c5f14';
					ctx.lineWidth = 2;
					ctx.beginPath();
					ctx.arc(0, 0, p.size, 0, Math.PI * 2);
					ctx.fill();
					ctx.stroke();
					ctx.fillStyle = 'rgba(255, 250, 224, 0.55)';
					ctx.beginPath();
					ctx.arc(-p.size * 0.22, -p.size * 0.22, p.size * 0.34, 0, Math.PI * 2);
					ctx.fill();
				} else if (p.kind === 'petal') {
					ctx.translate(p.x, p.y);
					ctx.rotate(p.rot);
					ctx.fillStyle = p.color;
					ctx.beginPath();
					ctx.moveTo(0, -p.size);
					ctx.quadraticCurveTo(p.size * 0.85, -p.size * 0.18, 0, p.size);
					ctx.quadraticCurveTo(-p.size * 0.85, -p.size * 0.18, 0, -p.size);
					ctx.closePath();
					ctx.fill();
				} else {
					const r = p.size * (1 - prog * 0.4);
					ctx.globalCompositeOperation = 'lighter';
					ctx.fillStyle = p.color;
					ctx.globalAlpha = a * 0.32;
					ctx.beginPath();
					ctx.arc(p.x, p.y, r * 2.4, 0, Math.PI * 2);
					ctx.fill();
					ctx.globalAlpha = a;
					ctx.beginPath();
					ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
					ctx.fill();
				}
				ctx.restore();
			}

			ctx.restore();
			fxFrame = requestAnimationFrame(render);
		};
		render(performance.now());
		return () => {
			ro.disconnect();
			cancelAnimationFrame(fxFrame);
		};
	}

	function complete() {
		if (dismissed || !counting) return;
		cancelAnimationFrame(frame);
		displayed = amount;
		counting = false;
		countAudio?.stop();
		if (sound && !document.hidden) countAudio?.finish();
		triggerCelebrationBurst(true);
		hold = setTimeout(() => continueOnce(), reduced ? 1000 : HOLD_MS);
	}

	function continueOnce(stopAutoplay = false) {
		if (dismissed) return;
		dismissed = true;
		cancelAnimationFrame(frame);
		cancelAnimationFrame(fxFrame);
		clearTimeout(hold);
		countAudio?.stop();
		oncontinue(stopAutoplay);
	}

	function advance() { if (counting) complete(); else continueOnce(); }
	function click(event: MouseEvent) { event.stopPropagation(); advance(); }
	function keydown(event: KeyboardEvent) {
		event.stopPropagation();
		if (event.key !== ' ' && event.key !== 'Enter' && event.key !== 'Escape') return;
		event.preventDefault();
		if (event.repeat) return;
		if (event.key === 'Escape') continueOnce(true);
		else advance();
	}
	function cancel(event: Event) { event.preventDefault(); event.stopPropagation(); continueOnce(true); }
	function visibility() { if (document.hidden) countAudio?.stop(); }

	$effect(() => { countAudio?.setMuted(!sound); });
	$effect(() => { if (reduced && mounted) complete(); });
	$effect(() => {
		const next = tier;
		if (mounted && next !== lastTier) {
			lastTier = next;
			triggerCelebrationBurst(next === 'epic');
		}
	});

	onMount(() => {
		mounted = true;
		const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
		const previousOverflow = document.documentElement.style.overflow;
		const previousGutter = document.documentElement.style.scrollbarGutter;
		document.documentElement.style.overflow = 'hidden';
		document.documentElement.style.scrollbarGutter = 'auto';
		dialog?.showModal();
		dialog?.addEventListener('keydown', keydown);
		document.addEventListener('visibilitychange', visibility);
		button?.focus({ preventScroll: true });
		countAudio?.setMuted(!sound);
		const stopFx = startFxLoop();
		if (reduced) complete();
		else {
			if (sound && !document.hidden) countAudio?.start();
			const duration = countMs;
			const start = performance.now();
			const step = (now: number) => {
				if (dismissed || !counting) return;
				const progress = Math.min(1, Math.max(0, (now - start) / duration));
				// Count in whole currency steps (cents, yen...); only the final value is exact.
				const unit = currencyStep(stateBet.currency);
				displayed = progress >= 1 ? amount : Math.min(amount, Math.floor(amount * (1 - (1 - progress) ** 3) / unit) * unit);
				if (progress === 1) complete();
				else frame = requestAnimationFrame(step);
			};
			frame = requestAnimationFrame(step);
		}
		return () => {
			mounted = false;
			dismissed = true;
			stopFx?.();
			cancelAnimationFrame(frame);
			cancelAnimationFrame(fxFrame);
			clearTimeout(hold);
			countAudio?.stop();
			dialog?.removeEventListener('keydown', keydown);
			document.removeEventListener('visibilitychange', visibility);
			if (dialog?.open) dialog.close();
			document.documentElement.style.overflow = previousOverflow;
			document.documentElement.style.scrollbarGutter = previousGutter;
			if (previous?.isConnected && !previous.matches(':disabled, [aria-disabled="true"]') && !previous.closest('[inert]')) previous.focus({ preventScroll: true });
		};
	});
</script>

<dialog bind:this={dialog} class="big-win-count" class:reduced data-world={world} data-counting={counting} data-tier={tier} aria-labelledby={`${id}-heading`} aria-describedby={`${id}-total`} oncancel={cancel}>
	<div class="count-backdrop" style:--room={`url('${art(world,'room')}')`} aria-hidden="true">
		<div class="count-aura"></div>
		{#if !reduced}<canvas bind:this={fxCanvas} class="big-win-canvas"></canvas>{/if}
	</div>
	<div class="count-content" class:has-character={!reduced && Boolean(winCharMeta)}>
		<p class="count-kicker">{kicker ?? tr("THE LAST PETAL")}</p>
		<h2 id={`${id}-heading`}>{title ?? tr("BIG WIN")}</h2>
		<div class="count-amount" dir="ltr" style={`--amount-characters:${Math.max(6, target.length)}`} aria-hidden="true">
			<strong class="count-target">{target}</strong>
			<strong class="count-value">{format(displayed)}</strong>
		</div>
		<p id={`${id}-total`} class="visually-hidden">{t('youWon')} {target} · {ratio} {t('bet')}.</p>
		<span class="count-multiplier" dir="ltr">{ratio}</span>
		<!-- Celebrating right under the amount. -->
		{#if !reduced && winCharMeta}<div class="count-character" aria-hidden="true"><canvas bind:this={charCanvas} class="count-char-canvas" width={winCharMeta.frameW} height={winCharMeta.frameH}></canvas></div>{/if}
		<button bind:this={button} class="count-continue" type="button" onclick={click}>{counting ? tr('Skip count') : tr('Continue')}</button>
	</div>
</dialog>

<style>
	.big-win-count {
		--count-gold: #f6d57e;
		--count-gold-hi: #fff3c4;
		--count-gold-lo: #bd8328;
		--count-paper: #fff2d2;
		--count-ink: #1e130b;
		--count-glow: rgba(255, 206, 94, 0.56);
		position: fixed;
		inset: 0;
		display: none;
		width: 100vw;
		height: 100vh;
		height: 100dvh;
		max-width: none;
		max-height: none;
		box-sizing: border-box;
		margin: 0;
		padding: max(24px, env(safe-area-inset-top, 0px)) max(24px, env(safe-area-inset-right, 0px)) max(24px, env(safe-area-inset-bottom, 0px)) max(24px, env(safe-area-inset-left, 0px));
		border: 0;
		overflow: auto;
		overscroll-behavior: contain;
		background: #141e13;
		color: var(--count-paper);
		font-family: var(--font-ui, sans-serif);
		text-align: center;
		isolation: isolate;
	}
	.big-win-count[open] { display: grid; grid-template-rows: minmax(0, 1fr); place-items: center; }
	.big-win-count[data-world='BLIGHT'] {
		--count-gold: #f0b688;
		--count-gold-hi: #ffe6cc;
		--count-gold-lo: #a45e38;
		--count-paper: #f8e4d4;
		--count-ink: #22120e;
		--count-glow: rgba(232, 128, 198, 0.54);
		background: #1d1012;
	}
	.big-win-count[data-tier='mega'] { --count-glow: rgba(255, 214, 102, 0.72); }
	.big-win-count[data-tier='epic'] { --count-glow: rgba(255, 224, 124, 0.88); }
	.big-win-count[data-world='BLIGHT'][data-tier='mega'] { --count-glow: rgba(240, 134, 212, 0.72); }
	.big-win-count[data-world='BLIGHT'][data-tier='epic'] { --count-glow: rgba(255, 160, 224, 0.88); }
	.big-win-count::backdrop { background: #0c110b; }

	.count-backdrop {
		position: absolute;
		inset: 0;
		z-index: -1;
		overflow: hidden;
		pointer-events: none;
		background: var(--room) center / cover;
	}
	.count-backdrop::after {
		content: '';
		position: absolute;
		inset: 0;
		background: radial-gradient(ellipse 68% 64% at 50% 48%, rgba(16, 26, 15, 0.66) 0%, rgba(9, 14, 9, 0.9) 100%);
	}
	.big-win-count[data-world='BLIGHT'] .count-backdrop::after {
		background: radial-gradient(ellipse 68% 64% at 50% 48%, rgba(28, 14, 18, 0.68) 0%, rgba(12, 6, 8, 0.92) 100%);
	}
	.count-aura {
		position: absolute;
		left: 50%;
		top: 48%;
		width: min(86vw, 760px);
		height: min(62vh, 520px);
		transform: translate(-50%, -50%);
		border-radius: 50%;
		background: radial-gradient(ellipse at center, var(--count-glow) 0%, transparent 68%);
		opacity: 0.55;
		z-index: 1;
		animation: aura-breathe 1.6s ease-in-out infinite alternate;
	}
	.big-win-canvas {
		position: absolute;
		inset: 0;
		z-index: 2;
		width: 100%;
		height: 100%;
		pointer-events: none;
	}
	/* Amount on top, the character celebrating under it, the button at his feet. */
	.count-character {
		position: relative;
		display: none;
		min-height: 0;
		width: 100%;
	}
	.count-char-canvas {
		/* Out of the flow: he takes the space that is left and never stretches the page. */
		position: absolute;
		inset: 0;
		display: block;
		width: 100%;
		height: 100%;
		object-fit: contain;
		object-position: 50% 100%;
		pointer-events: none;
	}
	/* The Keeper is dark on a dark room. */
	.big-win-count[data-world='BLIGHT'] .count-char-canvas { filter: brightness(1.3); }
	@media (min-height: 560px) {
		.count-character { display: block; }
		.count-content.has-character {
			grid-template-rows: auto auto auto auto minmax(0, 1fr) auto;
			align-content: stretch;
			height: 100%;
			max-height: 1200px;
		}
		.has-character .count-kicker { margin-bottom: 6px; }
		.has-character h2 { margin-bottom: 6px; font-size: clamp(1.9rem, min(5.6vw, 5.4vh), 3.6rem); }
		.has-character .count-amount { font-size: min(clamp(2.8rem, min(14vw, 13vh), 9rem), calc((100vw - 48px) / (var(--amount-characters) * 0.72))); line-height: 1; }
		.has-character .count-multiplier { margin-top: 12px; }
		.has-character .count-character { margin-top: 10px; }
		.has-character .count-continue { margin-top: 10px; }
	}

	.count-content {
		position: relative;
		z-index: 3;
		display: grid;
		justify-items: center;
		width: 100%;
		min-width: 0;
		animation: win-modal-in 0.34s cubic-bezier(0.2, 1.15, 0.3, 1) both;
	}
	.count-kicker {
		display: inline-flex;
		align-items: center;
		gap: 12px;
		margin: 0 0 14px;
		font-size: 0.78rem;
		font-weight: 800;
		letter-spacing: 0.28em;
		color: var(--count-gold-hi);
		text-shadow: 0 2px 6px rgba(0, 0, 0, 0.8) !important;
	}
	.count-kicker::before,
	.count-kicker::after {
		content: '';
		width: 34px;
		height: 1.5px;
		background: linear-gradient(90deg, transparent, var(--count-gold), transparent);
	}
	h2 {
		margin: 0 0 18px;
		font-family: var(--display-font, serif);
		font-size: clamp(2.1rem, 5.6vw, 4.1rem);
		font-style: italic;
		font-weight: 900;
		letter-spacing: 0.08em;
		color: var(--count-gold-hi);
		-webkit-text-stroke: 1.5px #22140a;
		paint-order: stroke fill;
		text-shadow:
			0 4px 0 #1e120a,
			0 0 28px var(--count-glow) !important;
		animation: heading-pop 0.52s cubic-bezier(0.2, 1.5, 0.36, 1) both;
	}
	.count-amount {
		display: grid;
		max-width: 100%;
		color: var(--count-gold-hi);
		font-size: min(clamp(2.8rem, 14vw, 11rem), calc((100vw - 48px) / (var(--amount-characters) * 0.72)));
		font-family: var(--display-font, serif);
		font-weight: 900;
		font-variant-numeric: tabular-nums lining-nums;
		line-height: 1.12;
		-webkit-text-stroke: 2px #1f130a;
		paint-order: stroke fill;
		text-shadow:
			0 6px 0 #1c1108,
			0 0 38px var(--count-glow) !important;
		white-space: nowrap;
	}
	.count-amount strong { grid-area: 1 / 1; text-align: right; }
	.count-target { visibility: hidden; }
	.count-multiplier {
		margin-top: 22px;
		padding: 9px 26px;
		border: 1.5px solid var(--count-gold);
		border-radius: 999px;
		background: rgba(14, 18, 12, 0.72);
		color: var(--count-gold-hi);
		font-size: clamp(1.05rem, 3vw, 1.55rem);
		font-weight: 800;
		font-variant-numeric: tabular-nums;
		box-shadow:
			inset 0 1px 0 rgba(255, 244, 210, 0.3),
			0 6px 18px rgba(0, 0, 0, 0.55),
			0 0 18px var(--count-glow) !important;
		text-shadow: 0 1px 3px rgba(0, 0, 0, 0.8) !important;
	}
	.big-win-count[data-counting='false'] .count-multiplier {
		animation: mult-done 0.5s cubic-bezier(0.2, 1.5, 0.35, 1) both;
	}
	.count-continue {
		margin-top: 34px;
		min-width: 184px;
		padding: 14px 32px;
		border: 1.5px solid var(--count-gold-hi);
		border-radius: 13px;
		background: linear-gradient(180deg, var(--count-gold-hi) 0%, var(--count-gold) 52%, var(--count-gold-lo) 100%);
		color: var(--count-ink);
		font: 900 0.98rem / 1.2 var(--font-ui, sans-serif);
		letter-spacing: 0.08em;
		text-transform: uppercase;
		cursor: pointer;
		user-select: none;
		-webkit-user-select: none;
		box-shadow:
			inset 0 1.5px 0 rgba(255, 255, 255, 0.65),
			0 0 0 2px #1c1108,
			0 8px 22px rgba(0, 0, 0, 0.62) !important;
		transition: transform 0.14s ease, filter 0.15s ease;
	}
	.count-continue:hover { filter: brightness(1.08); transform: translateY(-1.5px); }
	.count-continue:active { transform: translateY(1.5px) scale(0.97); }
	.count-continue:focus-visible { outline: 3px solid var(--count-paper); outline-offset: 5px; }
	.visually-hidden { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; border: 0; }

	.reduced .count-aura,
	.reduced .count-content,
	.reduced h2,
	.reduced .count-multiplier { animation: none; }

	@keyframes aura-breathe {
		from { opacity: 0.42; transform: translate(-50%, -50%) scale(0.94); }
		to { opacity: 0.72; transform: translate(-50%, -50%) scale(1.08); }
	}
	@keyframes win-modal-in {
		from { opacity: 0; transform: scale(0.92); }
		to { opacity: 1; transform: scale(1); }
	}
	@keyframes heading-pop {
		0% { opacity: 0; transform: scale(0.65) translateY(12px); }
		70% { opacity: 1; transform: scale(1.06) translateY(-2px); }
		100% { opacity: 1; transform: scale(1) translateY(0); }
	}
	@keyframes mult-done {
		0% { transform: scale(1); }
		45% { transform: scale(1.14); }
		100% { transform: scale(1); }
	}

	@media (max-height: 500px) {
		.count-kicker { margin-bottom: 8px; }
		h2 { margin-bottom: 10px; font-size: 1.45rem; }
		.count-amount { font-size: min(18vh, calc((100vw - 48px) / (var(--amount-characters) * 0.72))); }
		.count-multiplier { margin-top: 10px; padding: 6px 18px; }
		.count-continue { margin-top: 16px; padding: 10px 24px; }
	}
	@media (prefers-reduced-motion: reduce) {
		.count-aura, .count-content, h2, .count-multiplier { animation: none; }
	}
</style>
