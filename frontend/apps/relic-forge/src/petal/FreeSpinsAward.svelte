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
	<div class="content" class:gift-ready={giftReady} bind:this={content} style:--gift-w={`${giftW}px`} style:translate={`0 ${lift}px`}>
		<div class="award-reward">
			<div class="reward-motion" class:revealed={rewardRevealed || reduced} onanimationend={finishReveal}>
				<p class="kicker">{tr("YOU WON")}</p>
				<strong class="count" aria-hidden="true">{count}</strong>
				<h2 id={`${id}-heading`}>{tr("FREE SPINS")}</h2>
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
		--award-accent: #f0d493;
		--award-button: #dfc38a;
		--award-ink: #202317;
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
		--award-accent: #edc09e;
		--award-button: #c39474;
		--award-ink: #25140f;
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
		background: #0b120c80;
	}

	.award[data-world='BLIGHT'] .scene::after {
		background: #160b0890;
	}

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
		margin: 0 0 1.4cqw;
		color: var(--award-accent);
		font-size: max(min(12px, 5cqw), 2.4cqw);
		font-weight: 700;
		letter-spacing: 0.24em;
		text-shadow: 0 1px 8px #000c;
	}

	.count {
		display: block;
		font-family: var(--display-font, serif);
		color: var(--award-accent);
		font-size: 19cqw;
		font-weight: 800;
		font-variant-numeric: tabular-nums lining-nums;
		line-height: 0.88;
		letter-spacing: -0.02em;
		text-shadow: 0 5px 24px #0008;
	}

	h2 {
		margin: 1.7cqw 0 0;
		font-family: var(--display-font, serif);
		font-size: max(11px, 5cqw);
		font-weight: 700;
		line-height: 1.2;
		letter-spacing: 0.15em;
		white-space: nowrap;
		/* Reads over the light and stars that rise out of the gift. */
		text-shadow: 0 0 3px #1a0f06, 0 0 6px #1a0f06, 0 0 12px #1a0f06e6, 0 2px 20px #1a0f06cc;
	}

	button {
		min-width: min(100%, 220px);
		min-height: 52px;
		position: relative;
		z-index: 2;
		margin-top: 12px;
		padding: 14px 26px;
		border: 1px solid #fff2c870;
		border-radius: 12px;
		background: var(--award-button);
		color: var(--award-ink);
		font: inherit;
		font-size: 16px;
		font-weight: 700;
		line-height: 1.3;
		cursor: pointer;
	}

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
