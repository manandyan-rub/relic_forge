<script lang="ts">
 import { tr, t } from './i18n';
	import { onMount } from 'svelte';
	import { roomArt } from './room';
	import RoomFx from './RoomFx.svelte';
	import FreeSpinsGift from './FreeSpinsGift.svelte';
	import { giftWidth } from './gift';
	import type { World } from './types';

	let {
		world,
		count,
		reduced,
		oncontinue,
		onreveal,
		onopen,
	}: {
		world: World;
		count: number;
		reduced: boolean;
		oncontinue: (stopAutoplay?: boolean) => void;
		onreveal: () => void;
		/** The gift starts to open, or (`landed`) shows everything at once. */
		onopen?: (landed: boolean) => void;
	} = $props();

	const id = $props.id();
	let dialog = $state<HTMLDialogElement>();
	let startButton = $state<HTMLButtonElement>();
	let dismissed = false;
	let giftReady = $state(false);
	let rewardRevealed = $state(false);
	let revealTimer: ReturnType<typeof setTimeout> | undefined;
	let content = $state<HTMLElement>();
	let giftW = $state(giftWidth());
	let sceneExtra = $state(0);
	let lift = $state(0);

	/*
	 * Bloom: the gift stands on the round coffee table of the painted room. The table is left of the
	 * middle of the painting, so the scene is made a little wider to bring it to the centre of the
	 * screen; the presentation then moves up or down until the box rests on the table top.
	 */
	const ROOM_RATIO = 2560 / 1810;
	const TABLE_TOP = { x: 0.445, y: 0.662 }; // in the room painting
	const BOX_FOOT = 0.835; // lowest corner of the box, in the gift frame
	function place() {
		if (!dialog) return;
		giftW = giftWidth();
		const { clientWidth: w, clientHeight: h } = dialog;
		if (world !== 'BLOOM' || !w) return;
		const off = 1 - 2 * TABLE_TOP.x;
		const byHeight = h * ROOM_RATIO;
		sceneExtra = w + off * byHeight <= byHeight ? off * byHeight : (w * off) / (1 - off);
		const paintingH = Math.max(w + sceneExtra, byHeight) / ROOM_RATIO;
		const table = h / 2 + (TABLE_TOP.y - 0.5) * paintingH;
		requestAnimationFrame(() => {
			const gift = content?.querySelector<HTMLElement>('.gift');
			if (!content || !gift) return;
			// offsetTop ignores the entry animation and the current lift.
			const top = content.offsetTop;
			const foot = top + gift.offsetTop + gift.offsetHeight * BOX_FOOT;
			const spare = 8;
			lift = Math.round(Math.max(spare - top, Math.min(h - spare - top - content.offsetHeight, table - foot)));
		});
	}
	let loadTimer: ReturnType<typeof setTimeout> | undefined;

	function finishReveal() {
		if (rewardRevealed || dismissed) return;
		clearTimeout(revealTimer);
		rewardRevealed = true;
		onreveal();
	}

	function reveal() {
		if (giftReady || dismissed) return;
		clearTimeout(loadTimer);
		giftReady = true;
		onopen?.(reduced);
		if (reduced) finishReveal();
		else revealTimer = setTimeout(finishReveal, 2500);
	}

	function continueOnce(stopAutoplay = false) {
		if (dismissed) return;
		dismissed = true;
		oncontinue(stopAutoplay);
	}

	function handleClick(event: MouseEvent) {
		event.stopPropagation();
		continueOnce();
	}

	function handleKeydown(event: KeyboardEvent) {
		event.stopPropagation();
		if (event.key === ' ' || event.key === 'Enter' || event.key === 'Escape') {
			event.preventDefault();
			if (!event.repeat) continueOnce(event.key === 'Escape');
		}
	}

	function handleCancel(event: Event) {
		event.preventDefault();
		event.stopPropagation();
		continueOnce(true);
	}

	onMount(() => {
		const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
		const previousOverflow = document.documentElement.style.overflow;
		const previousGutter = document.documentElement.style.scrollbarGutter;
		document.documentElement.style.overflow = 'hidden';
		document.documentElement.style.scrollbarGutter = 'auto';
		dialog?.showModal();
		dialog?.addEventListener('keydown', handleKeydown);
		startButton?.focus({ preventScroll: true });
		place();
		const ro = new ResizeObserver(() => place());
		if (dialog) ro.observe(dialog);
		// A stalled decorative image must never hold up the feature.
		if (!giftReady) loadTimer = setTimeout(() => {
			giftReady = true;
			onopen?.(true);
			finishReveal();
		}, 2500);
		return () => {
			clearTimeout(loadTimer);
			clearTimeout(revealTimer);
			ro.disconnect();
			dialog?.removeEventListener('keydown', handleKeydown);
			if (dialog?.open) dialog.close();
			document.documentElement.style.overflow = previousOverflow;
			document.documentElement.style.scrollbarGutter = previousGutter;
			if (
				previous?.isConnected &&
				!previous.matches(':disabled, [aria-disabled="true"]') &&
				!previous.closest('[inert]')
			) {
				previous.focus({ preventScroll: true });
			}
		};
	});
</script>

<dialog
	bind:this={dialog}
	class="award"
	class:reduced
	data-world={world}
	style={`--award-room: url("${roomArt(world)}")`}
	aria-labelledby={`${id}-heading`}
	aria-describedby={`${id}-description`}
	oncancel={handleCancel}
>
	<div class="scene-clip" aria-hidden="true">
		<div class="scene" style:right={`${-sceneExtra}px`}><RoomFx {world} src={roomArt(world)} {reduced} /></div>
	</div>
	{#if !reduced}<div class="award-rays" class:lit={rewardRevealed} aria-hidden="true"></div>{/if}
	<div class="content" class:gift-ready={giftReady} bind:this={content} style:--gift-w={`${giftW}px`} style:translate={`0 ${lift}px`}>
		<div class="award-reward">
			<div class="reward-motion" class:revealed={rewardRevealed || reduced} onanimationend={finishReveal}>
				<p class="kicker">{tr("YOU WON")}</p>
				<strong class="count" data-text={count} aria-hidden="true"><span>{count}</span></strong>
				<h2 id={`${id}-heading`} data-text={tr("FREE SPINS")} style:--letters={tr("FREE SPINS").length}><span>{tr("FREE SPINS")}</span></h2>
			</div>
		</div>
		<FreeSpinsGift {world} {reduced} onready={reveal} />
		<p id={`${id}-description`} class="visually-hidden">
			{t('freeSpins')}: {count}. {t('startFreeSpins')}.
		</p>
		<button bind:this={startButton} type="button" onclick={handleClick}>{tr("Start free spins")}</button>
	</div>
</dialog>

<style>
	.award {
		--award-accent: #ffe9ad;
		--award-rim: #fff3c4;
		--award-letters: linear-gradient(180deg, #fffdf0 14%, #ffe58e 42%, #f0a92f 66%, #b8621a 90%);
		--award-button: linear-gradient(180deg, #fff3bd, #f0c25a 50%, #a9691c);
		--award-light: #ffe28a;
		position: fixed;
		inset: 0;
		display: none;
		width: 100vw;
		height: 100vh;
		height: 100dvh;
		max-width: none;
		max-height: none;
		margin: 0;
		padding: max(24px, env(safe-area-inset-top, 0px)) 0 max(24px, env(safe-area-inset-bottom, 0px));
		overflow: hidden auto;
		overscroll-behavior: contain;
		border: 0;
		box-sizing: border-box;
		background: #0b130c;
		color: #fff4d8;
		font-family: var(--font-ui, sans-serif);
		text-align: center;
		isolation: isolate;
	}

	.award[open] {
		display: grid;
		place-items: center;
	}

	.award[data-world='BLIGHT'] {
		--award-accent: #ffd9c0;
		--award-rim: #ffe6cb;
		--award-letters: linear-gradient(180deg, #fff6fc 14%, #ffc4ee 40%, #f06cc6 66%, #a02d84 90%);
		--award-button: linear-gradient(180deg, #ffe6cb, #e8a572 48%, #a85b31);
		--award-light: #ff9ce0;
		background: #160d0b;
	}

	.award::backdrop {
		background: #090d09;
	}

	.scene-clip {
		position: absolute;
		inset: 0;
		z-index: -1;
		overflow: hidden;
		pointer-events: none;
	}

	.scene {
		position: absolute;
		inset: 0;
		background: var(--award-room) center / cover no-repeat;
		pointer-events: none;
	}

	.scene::after {
		content: '';
		position: absolute;
		inset: 0;
		background: radial-gradient(ellipse 74% 70% at 50% 46%, #1d4a2a73 0%, #07160dd9 100%);
	}

	.award[data-world='BLIGHT'] .scene::after {
		background: radial-gradient(ellipse 74% 70% at 50% 46%, #5c1c5473 0%, #17061cde 100%);
	}

	/* Light turning behind the prize; it brightens when the number lands. */
	.award-rays {
		position: absolute;
		left: 50%;
		top: 40%;
		z-index: -1;
		width: max(130vw, 130vh);
		aspect-ratio: 1;
		translate: -50% -50%;
		background: repeating-conic-gradient(color-mix(in srgb, var(--award-light) 30%, transparent) 0 8deg, transparent 8deg 22.5deg);
		mask-image: radial-gradient(closest-side, #000 14%, #0006 44%, transparent 76%);
		opacity: 0.25;
		pointer-events: none;
		transition: opacity 0.5s;
		animation: award-turn 50s linear infinite;
	}
	.award-rays.lit { opacity: 1; }
	@keyframes award-turn { to { transform: rotate(360deg); } }

	.award[data-world='BLIGHT'] .scene {
		background: var(--award-room) center / cover no-repeat;
	}

	.content {
		position: relative;
		width: var(--gift-w);
		container-type: inline-size;
		animation: award-enter 240ms ease-out both;
	}

	/* Sits above the box; the light and stars rise into its lower edge. */
	.award-reward {
		position: relative;
		z-index: 2;
		margin-bottom: -13cqw;
		pointer-events: none;
	}

	.reward-motion {
		transform-origin: center bottom;
		animation: reward-emerge 900ms cubic-bezier(0.2, 0.75, 0.2, 1) 1200ms both;
		animation-play-state: paused;
	}

	.gift-ready .reward-motion {
		animation-play-state: running;
	}

	.reward-motion.revealed {
		animation: none;
	}

	.kicker {
		margin: 0 0 0.6cqw;
		color: var(--award-accent);
		font-size: max(min(14px, 5cqw), 2.9cqw);
		font-weight: 900;
		letter-spacing: 0.2em;
		text-shadow: 0 2px 0 #2a1408, 0 1px 8px #000c;
	}

	/* Gold letters over their own ink outline, like the big-win titles. */
	.count,
	h2 {
		position: relative;
		display: block;
		width: fit-content;
		margin-inline: auto;
		font-family: var(--display-font, serif);
		font-weight: 900;
		isolation: isolate;
	}
	.count span,
	h2 span {
		position: relative;
		z-index: 1;
		color: transparent;
		background: var(--award-letters);
		-webkit-background-clip: text;
		background-clip: text;
		/* Arabic and Hindi reach above and below the line. */
		padding-block: 0.3em;
		font-family: inherit;
	}
	.count::before,
	h2::before {
		content: attr(data-text);
		position: absolute;
		inset: 0;
		color: #2a1408;
		-webkit-text-stroke: 0.17em #2a1408;
		paint-order: stroke fill;
		filter: drop-shadow(0 0.06em 0 #2a1408) drop-shadow(0 0 22px color-mix(in srgb, var(--award-light) 60%, transparent));
	}
	.count {
		font-size: 21cqw;
		font-variant-numeric: tabular-nums lining-nums;
		line-height: 0.86;
	}

	h2 {
		margin-block: 0.4cqw 0;
		font-size: max(15px, min(9.4cqw, calc(94cqw / (var(--letters, 10) * 0.7))));
		line-height: 1.1;
		letter-spacing: 0.02em;
		white-space: nowrap;
	}

	button {
		min-width: min(100%, 220px);
		min-height: 52px;
		position: relative;
		z-index: 2;
		margin-top: 12px;
		padding: 14px 26px;
		border: 2.5px solid var(--award-rim);
		border-radius: 14px;
		outline: 2.5px solid #2a1408;
		background: var(--award-button);
		color: #2a1408;
		font: inherit;
		font-size: 18px;
		font-weight: 900;
		line-height: 1.25;
		cursor: pointer;
		transition: transform 0.14s, filter 0.14s;
	}
	button:hover { filter: brightness(1.08); transform: translateY(-1.5px); }
	button:active { transform: translateY(1.5px) scale(0.98); }

	button:focus-visible {
		outline: 3px solid var(--award-accent);
		outline-offset: 5px;
	}

	.visually-hidden {
		position: absolute;
		width: 1px;
		height: 1px;
		padding: 0;
		overflow: hidden;
		clip-path: inset(50%);
		white-space: nowrap;
	}

	.reduced .content,
	.reduced .award-rays,
	.reduced .reward-motion {
		animation: none;
	}

	@keyframes reward-emerge {
		from {
			opacity: 0;
			transform: translateY(24cqw) scale(0.2);
		}
		25% {
			opacity: 0;
		}
		to {
			opacity: 1;
			transform: translateY(0) scale(1);
		}
	}

	@keyframes award-enter {
		from {
			opacity: 0;
			transform: translateY(10px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@media (max-height: 500px) {
		.award {
			padding-block: 8px;
		}
		button {
			min-height: 44px;
			margin-top: 4px;
			padding-block: 8px;
		}
	}

	@media (max-height: 300px) {
		button {
			min-height: 34px;
			margin-top: 0;
			padding-block: 4px;
			font-size: 13px;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.content,
		.reward-motion {
			animation: none;
		}
	}
</style>
