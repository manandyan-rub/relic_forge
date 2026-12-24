<script lang="ts">
	import { tr, t, locale } from './i18n';
	import { roomArt } from './room';
	import BonusFigure from './BonusFigure.svelte';
	import { stateBet } from 'state-shared';
	import { currencyStep } from '../game/currency';
	import { onMount } from 'svelte';
	import type { World } from './types';
	import type { Soundtrack } from './soundtrack';

	let {
		world, amount, multiplier, format, reduced, sound, oncontinue, kicker, title,
	}: {
		world: World;
		/** Defaults give the big-win screen; the free-spins summary passes its own heading. */
		kicker?: string;
		title?: string;
		amount: number;
		multiplier: number;
		format: (amount: number) => string;
		reduced: boolean;
		sound: Soundtrack['count'];
		oncontinue: (stopAutoplay?: boolean) => void;
	} = $props();

	const id = $props.id();
	let dialog = $state<HTMLDialogElement>();
	let button = $state<HTMLButtonElement>();
	let fxCanvas = $state<HTMLCanvasElement>();
	const HOLD_MS = 1400;
	// Every tier gets its own stretch of the count, so Mega and Epic arrive as moments of their own
	// however large the win is.
	const stages = $derived(
		multiplier >= 100 ? [{ to: 50, ms: 1150 }, { to: 100, ms: 1150 }, { to: multiplier, ms: 1700 }]
		: multiplier >= 50 ? [{ to: 50, ms: 1250 }, { to: multiplier, ms: 1600 }]
		: [{ to: multiplier, ms: 2300 }],
	);
	/** Share of the final amount shown `elapsed` ms into the count; 1 once it is over. */
	function counted(elapsed: number) {
		let from = 0;
		for (const [i, { to, ms }] of stages.entries()) {
			if (elapsed < ms) {
				const p = Math.max(0, elapsed) / ms;
				return (from + (to - from) * (i === stages.length - 1 ? 1 - (1 - p) ** 3 : p)) / multiplier;
			}
			elapsed -= ms;
			from = to;
		}
		return 1;
	}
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

	// The heading climbs with the count: Big from 20×, Mega from 50×, Epic from 100×.
	const TITLES = { big: 'BIG WIN', mega: 'MEGA WIN', epic: 'EPIC WIN' } as const;
	const heading = $derived(title ?? tr(TITLES[tier]));
	// A long title ("FEATURE COMPLETE") takes two lines, so the characters keep their place beside it.
	const longTitle = $derived(heading.length > 11 && heading.includes(' '));
	const titleCharacters = $derived(longTitle ? Math.max(...heading.split(' ').map((word) => word.length)) : heading.length);
	/** Letters differ in width from script to script, so a title that is still too wide is measured and shrunk. */
	function fitTitle(node: HTMLElement) {
		const text = node.querySelector('span');
		const fit = () => {
			node.style.setProperty('--fit', '1');
			const room = Math.min(node.offsetParent?.clientWidth ?? innerWidth, innerWidth) * 0.95;
			const width = text?.offsetWidth ?? 0;
			if (width > room) node.style.setProperty('--fit', String(room / width));
		};
		fit();
		window.addEventListener('resize', fit);
		return { destroy: () => window.removeEventListener('resize', fit) };
	}
	/** Two of the world's characters cheer from behind the plate. */
	const heroes = $derived<{ name: string; crop: [number, number] }[]>(world === 'BLOOM'
		? [{ name: 'bloom-grandma', crop: [0.16, 0.5] }, { name: 'bloom-gnome', crop: [0.255, 0.5] }]
		: [{ name: 'blight-skull', crop: [0.195, 0.5] }, { name: 'blight-brute', crop: [0.165, 0.5] }]);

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
	/** Coins and petals keep their share of the screen from popout to desktop. */
	const fxScale = () => Math.max(0.5, Math.min(1.7, Math.min(fxWidth, fxHeight) / 620));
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
				size: (roll === 0 ? 14 + Math.random() * 9 : roll === 1 ? 11 + Math.random() * 8 : 3.5 + Math.random() * 3.5) * fxScale(),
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
				size: (isPetal ? 10 + Math.random() * 7 : 3 + Math.random() * 3) * fxScale(),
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
			while (spawnCarry >= 1 && fxParticles.length < 150) {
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
					size: (kind === 'coin' ? 13 + Math.random() * 9 : kind === 'petal' ? 10 + Math.random() * 8 : 3 + Math.random() * 3) * fxScale(),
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
					// A gilded coin with a raised rim and a five-petal flower, seen turning.
					const turn = Math.cos(p.spin), squash = Math.max(0.16, Math.abs(turn)), r = p.size;
					ctx.translate(p.x, p.y);
					ctx.rotate(p.rot);
					ctx.scale(squash, 1);
					ctx.fillStyle = '#2a160a';
					ctx.beginPath();
					ctx.arc(0, 0, r * 1.12, 0, Math.PI * 2);
					ctx.fill();
					ctx.fillStyle = p.accent ?? '#9c5f14';
					ctx.beginPath();
					ctx.arc(0, 0, r, 0, Math.PI * 2);
					ctx.fill();
					ctx.fillStyle = p.color;
					ctx.beginPath();
					ctx.arc(-r * 0.06, -r * 0.08, r * 0.84, 0, Math.PI * 2);
					ctx.fill();
					ctx.fillStyle = p.accent ?? '#9c5f14';
					ctx.beginPath();
					for (let k = 0; k < 5; k++) {
						const q = (k / 5) * Math.PI * 2 - Math.PI / 2;
						ctx.moveTo(Math.cos(q) * r * 0.36 + r * 0.2, Math.sin(q) * r * 0.36);
						ctx.arc(Math.cos(q) * r * 0.36, Math.sin(q) * r * 0.36, r * 0.2, 0, Math.PI * 2);
					}
					ctx.fill();
					ctx.fillStyle = `rgba(255, 252, 230, ${0.25 + 0.6 * Math.max(0, turn)})`;
					ctx.beginPath();
					ctx.ellipse(-r * 0.34, -r * 0.42, r * 0.3, r * 0.15, -0.7, 0, Math.PI * 2);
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
		sound.finish();
		triggerCelebrationBurst(true);
		hold = setTimeout(() => continueOnce(), reduced ? 1000 : HOLD_MS);
	}

	function continueOnce(stopAutoplay = false) {
		if (dismissed) return;
		dismissed = true;
		cancelAnimationFrame(frame);
		cancelAnimationFrame(fxFrame);
		clearTimeout(hold);
		sound.done();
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

	$effect(() => { if (reduced && mounted) complete(); });
	$effect(() => {
		const next = tier;
		if (mounted && next !== lastTier) {
			lastTier = next;
			if (counting) sound.tier();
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
		button?.focus({ preventScroll: true });
		const stopFx = startFxLoop();
		if (reduced) complete();
		else {
			sound.start();
			const start = performance.now();
			const step = (now: number) => {
				if (dismissed || !counting) return;
				const share = counted(now - start);
				// Count in whole currency steps (cents, yen...); only the final value is exact.
				const unit = currencyStep(stateBet.currency);
				displayed = share >= 1 ? amount : Math.min(amount, Math.floor((amount * share) / unit) * unit);
				if (share >= 1) complete();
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
			sound.stop();
			dialog?.removeEventListener('keydown', keydown);
			if (dialog?.open) dialog.close();
			document.documentElement.style.overflow = previousOverflow;
			document.documentElement.style.scrollbarGutter = previousGutter;
			if (previous?.isConnected && !previous.matches(':disabled, [aria-disabled="true"]') && !previous.closest('[inert]')) previous.focus({ preventScroll: true });
		};
	});
</script>

<dialog bind:this={dialog} class="big-win-count" class:reduced data-world={world} data-counting={counting} data-tier={tier} aria-labelledby={`${id}-heading`} aria-describedby={`${id}-total`} oncancel={cancel}>
	<div class="count-backdrop" style:--room={`url('${roomArt(world)}')`} aria-hidden="true">
		<div class="count-aura"></div>
		{#if !reduced}<canvas bind:this={fxCanvas} class="big-win-canvas"></canvas>{/if}
	</div>
	<div class="count-content">
		{#if kicker}<p class="count-kicker">{kicker}</p>{/if}
		{#key heading}<h2 id={`${id}-heading`} data-text={heading} class:long={longTitle} style:--title-characters={titleCharacters} use:fitTitle><span>{heading}</span></h2>{/key}
		<div class="count-stage">
			{#each heroes as hero, i (hero.name)}<span class="count-hero" class:right={i === 1} aria-hidden="true"><BonusFigure {...hero} {reduced} phase={i * 700} /></span>{/each}
			<div class="count-plate">
				<div class="count-amount" dir="ltr" style={`--amount-characters:${Math.max(6, target.length)}`} aria-hidden="true">
					<strong class="count-target">{target}</strong>
					<strong class="count-value">{format(displayed)}</strong>
				</div>
			</div>
		</div>
		<p id={`${id}-total`} class="visually-hidden">{t('youWon')} {target} · {ratio} {t('bet')}.</p>
		<span class="count-multiplier" dir="ltr">{ratio}</span>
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
	.big-win-count[open] { display: grid; place-items: center; }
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
		background: radial-gradient(ellipse 70% 66% at 50% 48%, rgba(34, 74, 40, 0.5) 0%, rgba(9, 24, 14, 0.9) 100%);
	}
	.big-win-count[data-world='BLIGHT'] .count-backdrop::after {
		background: radial-gradient(ellipse 70% 66% at 50% 48%, rgba(92, 28, 84, 0.5) 0%, rgba(24, 7, 28, 0.92) 100%);
	}
	.count-aura {
		position: absolute;
		left: 50%;
		top: 48%;
		width: min(110vw, 1000px);
		height: min(86vh, 700px);
		transform: translate(-50%, -50%);
		border-radius: 50%;
		background: radial-gradient(ellipse at center, var(--count-glow) 0%, transparent 68%);
		opacity: 0.6;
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
	.count-content {
		--plate: min(100vw - 56px, 880px, 122vh);
		position: relative;
		z-index: 3;
		display: grid;
		justify-items: center;
		width: 100%;
		min-width: 0;
		animation: win-modal-in 0.4s cubic-bezier(0.2, 1.3, 0.3, 1) both;
	}
	/* A new tier shakes the room and the frame. The amount itself stays put, so it can be read. */
	.big-win-count[data-tier='mega'] .count-backdrop,
	.big-win-count[data-tier='mega'] .count-plate::before { animation: tier-shake 0.5s ease-out both; }
	.big-win-count[data-tier='epic'] .count-backdrop,
	.big-win-count[data-tier='epic'] .count-plate::before { animation: tier-shake-hard 0.62s ease-out both; }
	.count-kicker {
		margin: 0 0 4px;
		color: var(--count-gold-hi);
		font-size: clamp(0.95rem, 2.2vw, 1.4rem);
		font-weight: 800;
		letter-spacing: 0.2em;
		text-transform: uppercase;
	}
	/* Gold letters over their own ink outline. */
	h2 {
		position: relative;
		z-index: 2;
		max-width: 94vw;
		margin: 0;
		font-family: var(--display-font, serif) !important;
		/* One line in wide windows, whatever the language; the size is capped by the tier. */
		font-size: calc(min(var(--plate) * var(--title-size, 0.142), var(--plate) * var(--title-room, 0.74) / (var(--title-characters) * 0.69)) * var(--fit, 1));
		font-weight: 900;
		line-height: 1;
		white-space: nowrap;
		letter-spacing: 0.01em;
		text-align: center;
		text-transform: uppercase;
		isolation: isolate;
		animation: title-slam 0.62s cubic-bezier(0.2, 1.5, 0.36, 1) both;
	}
	h2.long { --title-size: 0.094; --title-room: 0.6; max-width: calc(var(--plate) * 0.64); white-space: normal; }
	h2 span {
		position: relative;
		z-index: 1;
		color: transparent;
		background: linear-gradient(180deg, #fffdf0 14%, #ffe58e 42%, #f0a92f 66%, #b8621a 90%);
		-webkit-background-clip: text;
		background-clip: text;
		/* Arabic and Hindi reach above and below the line. */
		padding-block: 0.3em;
		-webkit-box-decoration-break: clone;
		box-decoration-break: clone;
		font-family: inherit !important;
	}
	h2::before {
		content: attr(data-text);
		position: absolute;
		inset: 0;
		z-index: 0;
		color: #2a1408;
		-webkit-text-stroke: calc(var(--plate) * 0.026) #2a1408;
		paint-order: stroke fill;
		filter: drop-shadow(0 calc(var(--plate) * 0.011) 0 #2a1408) drop-shadow(0 0 26px var(--count-glow));
	}
	.big-win-count[data-world='BLIGHT'] h2 span { background-image: linear-gradient(180deg, #fff6fc 14%, #ffc4ee 40%, #f06cc6 66%, #a02d84 90%); }
	.big-win-count[data-tier='mega'] h2:not(.long) { --title-size: 0.158; }
	.big-win-count[data-tier='epic'] h2:not(.long) { --title-size: 0.172; }
	/* The characters pop up behind the plate, full height, and bounce with the count. */
	.count-stage {
		position: relative;
		width: var(--plate);
		margin-top: calc(var(--plate) * 0.19);
	}
	.count-hero {
		position: absolute;
		bottom: calc(100% - var(--plate) * 0.022);
		left: calc(var(--plate) * -0.17);
		width: calc(var(--plate) * 0.4);
		aspect-ratio: 1.22;
		transform-origin: 50% 100%;
		animation:
			hero-rise 0.6s cubic-bezier(0.2, 1.25, 0.35, 1) 0.16s both,
			hero-bounce 0.72s ease-in-out 0.8s infinite alternate;
	}
	.count-hero.right {
		right: calc(var(--plate) * -0.17);
		left: auto;
		animation-delay: 0.26s, 1.12s;
	}
	.big-win-count[data-counting='false'] .count-hero { animation-duration: 0.6s, 0.36s; }
	.count-plate {
		position: relative;
		display: grid;
		place-items: center;
		min-height: calc(var(--plate) * 0.2);
		padding: calc(var(--plate) * 0.022) calc(var(--plate) * 0.05);
		isolation: isolate;
	}
	.count-plate::before {
		content: '';
		position: absolute;
		inset: 0;
		z-index: -1;
		border: calc(var(--plate) * 0.058) solid transparent;
		border-image: var(--cabinet) 120 fill / calc(var(--plate) * 0.058) / 0 stretch;
		filter: drop-shadow(0 14px 20px rgba(0, 0, 0, 0.62));
	}
	.count-amount {
		display: grid;
		max-width: 100%;
		color: #fff3bd;
		font-size: min(calc(var(--plate) * 0.17), calc(var(--plate) * 0.88 / (var(--amount-characters) * 0.6)));
		font-family: var(--display-font, serif);
		font-variant-numeric: tabular-nums lining-nums;
		line-height: 1.05;
		-webkit-text-stroke: calc(var(--plate) * 0.011) #2a1408;
		paint-order: stroke fill;
		filter: drop-shadow(0 calc(var(--plate) * 0.006) 0 #2a1408);
		white-space: nowrap;
	}
	.count-amount strong { grid-area: 1 / 1; font-family: inherit; font-weight: 900; text-align: right; }
	.count-target { visibility: hidden; }
	.big-win-count[data-counting='false'] .count-amount { animation: amount-done 0.55s cubic-bezier(0.2, 1.6, 0.35, 1) both; }
	.count-multiplier {
		position: relative;
		z-index: 2;
		margin-top: calc(var(--plate) * -0.022);
		padding: 0.2em 1.1em 0.26em;
		border: 2.5px solid var(--count-gold-hi);
		border-radius: 999px;
		outline: 2.5px solid #2a1408;
		background: linear-gradient(180deg, #ff9a7c, #d8453c 46%, #8e1f2b);
		color: #fff9e8;
		font-size: clamp(1.1rem, calc(var(--plate) * 0.037), 2rem);
		font-weight: 900;
		font-variant-numeric: tabular-nums;
	}
	.big-win-count[data-world='BLIGHT'] .count-multiplier { background: linear-gradient(180deg, #ff9fe0, #b83c93 46%, #571a4c); }
	.big-win-count[data-counting='false'] .count-multiplier { animation: mult-done 0.5s cubic-bezier(0.2, 1.5, 0.35, 1) both; }
	.count-continue {
		margin-top: clamp(14px, 3.4vh, 32px);
		min-width: 190px;
		min-height: 48px;
		padding: 10px 32px;
		border: 2.5px solid var(--count-gold-hi);
		border-radius: 14px;
		outline: 2.5px solid #2a1408;
		background: linear-gradient(180deg, #fff3bd, #f0c25a 50%, #a9691c);
		color: #2a1408;
		font: 900 1.05rem / 1.2 var(--font-ui, sans-serif);
		letter-spacing: 0.06em;
		text-transform: uppercase;
		cursor: pointer;
		user-select: none;
		-webkit-user-select: none;
		transition: transform 0.14s ease, filter 0.15s ease;
	}
	.count-continue:hover { filter: brightness(1.08); transform: translateY(-1.5px); }
	.count-continue:active { transform: translateY(1.5px) scale(0.97); }
	.count-continue:focus-visible { outline: 3px solid var(--count-paper); outline-offset: 4px; }
	.visually-hidden { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; border: 0; }

	.reduced .count-aura,
	.reduced .count-backdrop,
	.reduced .count-plate::before,
	.reduced .count-content,
	.reduced h2,
	.reduced .count-hero,
	.reduced .count-amount,
	.reduced .count-multiplier { animation: none !important; }

	@keyframes aura-breathe {
		from { opacity: 0.42; transform: translate(-50%, -50%) scale(0.94); }
		to { opacity: 0.78; transform: translate(-50%, -50%) scale(1.1); }
	}
	@keyframes win-modal-in {
		from { opacity: 0; transform: scale(0.8); }
		to { opacity: 1; transform: scale(1); }
	}
	@keyframes title-slam {
		0% { opacity: 0; transform: scale(2.4) rotate(-5deg); }
		45% { opacity: 1; transform: scale(0.92) rotate(1.2deg); }
		70% { transform: scale(1.05); }
		100% { opacity: 1; transform: scale(1); }
	}
	@keyframes hero-rise {
		from { transform: translateY(62%) scale(0.86); }
		to { transform: translateY(0) scale(1); }
	}
	@keyframes hero-bounce {
		from { transform: translateY(0) scale(1.03, 0.97) rotate(-1.6deg); }
		to { transform: translateY(-5%) scale(0.98, 1.04) rotate(1.8deg); }
	}
	@keyframes amount-done {
		0% { transform: scale(1); }
		40% { transform: scale(1.13); }
		100% { transform: scale(1); }
	}
	@keyframes mult-done {
		0% { transform: scale(1); }
		45% { transform: scale(1.22); }
		100% { transform: scale(1); }
	}
	@keyframes tier-shake {
		0%, 100% { transform: translate(0, 0); }
		15% { transform: translate(-9px, 5px); }
		35% { transform: translate(8px, -6px); }
		55% { transform: translate(-5px, 3px); }
		75% { transform: translate(3px, -2px); }
	}
	@keyframes tier-shake-hard {
		0%, 100% { transform: translate(0, 0) scale(1); }
		12% { transform: translate(-16px, 9px) scale(1.03); }
		28% { transform: translate(14px, -11px) scale(1.02); }
		44% { transform: translate(-10px, 7px); }
		60% { transform: translate(7px, -5px); }
		78% { transform: translate(-4px, 2px); }
	}

	@media (max-aspect-ratio: 3 / 4) {
		.count-content { --plate: min(100vw - 48px, 700px); }
		h2.long { --title-size: 0.172; --title-room: 0.98; max-width: 94vw; }
		.big-win-count[data-tier] h2:not(.long) { --title-size: 0.19; --title-room: 0.98; }
		.count-stage { margin-top: calc(var(--plate) * 0.34); }
		/* Between title and plate on phones: only the upper half shows. */
		.count-hero { left: calc(var(--plate) * -0.03); width: calc(var(--plate) * 0.5); clip-path: inset(-40% -60% 0); }
		.count-hero.right { right: calc(var(--plate) * -0.03); left: auto; }
		.count-plate { min-height: calc(var(--plate) * 0.26); }
		.count-multiplier { font-size: 1.35rem; }
	}
	@media (max-height: 330px) {
		.count-hero { display: none; }
		.count-stage { margin-top: 8px; }
		.count-continue { min-height: 38px; padding: 5px 22px; margin-top: 10px; }
	}
	@media (prefers-reduced-motion: reduce) {
		.count-aura, .count-content, h2, .count-hero, .count-amount, .count-multiplier { animation: none !important; }
	}
</style>
