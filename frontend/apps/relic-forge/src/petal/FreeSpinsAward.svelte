<script lang="ts">
 import { tr, t } from './i18n';
	import { onMount } from 'svelte';
	import { art } from './config';
	import RoomFx from './RoomFx.svelte';
	import FreeSpinsGift from './FreeSpinsGift.svelte';
	import type { World } from './types';

	let {
		world,
		count,
		reduced,
		oncontinue,
		onreveal,
	}: { world: World; count: number; reduced: boolean; oncontinue: (stopAutoplay?: boolean) => void; onreveal: () => void } = $props();

	const id = $props.id();
	let dialog = $state<HTMLDialogElement>();
	let startButton = $state<HTMLButtonElement>();
	let dismissed = false;
	let giftReady = $state(false);
	let rewardRevealed = $state(false);
	let revealTimer: ReturnType<typeof setTimeout> | undefined;
	let presenter = $state<HTMLElement>();
	let standOffset = $state('');

	/*
	 * Bloom: Grandma stands on the round coffee table of the painted room. The room is drawn with
	 * `background: center / cover`, so find the table top on screen and move the presentation so
	 * her slippers land on it, at any window size.
	 */
	const ROOM_RATIO = 2560 / 1810;
	const TABLE_TOP = { x: 0.445, y: 0.662 }; // in the room painting
	const FEET = { x: 0.4, y: 0.975 }; // in the Grandma image
	function placeOnTable() {
		if (world !== 'BLOOM' || !dialog || !presenter) { standOffset = ''; return; }
		const box = dialog.getBoundingClientRect();
		const coverW = Math.max(box.width, box.height * ROOM_RATIO);
		const coverH = coverW / ROOM_RATIO;
		const tx = box.left + (box.width - coverW) / 2 + coverW * TABLE_TOP.x;
		const ty = box.top + (box.height - coverH) / 2 + coverH * TABLE_TOP.y;
		const r = presenter.getBoundingClientRect();
		const [ox, oy] = standOffset ? standOffset.match(/-?[\d.]+/g)!.map(Number) : [0, 0];
		const fx = r.left - ox + r.width * FEET.x;
		const fy = r.top - oy + r.height * FEET.y;
		// Keep the move modest so the presentation never leaves the screen on odd window shapes.
		const clamp = (v: number, m: number) => Math.max(-m, Math.min(m, v));
		let dy = clamp(ty - fy, box.height * 0.12);
		// Never push the "YOU WON / 10 FREE SPINS" text off the top of the screen.
		const reward = presenter.querySelector('.award-reward');
		if (reward) dy = Math.max(dy, box.top + 8 - (reward.getBoundingClientRect().top - oy));
		standOffset = `${clamp(tx - fx, box.width * 0.18).toFixed(1)}px ${dy.toFixed(1)}px`;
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
		if (reduced) finishReveal();
		else revealTimer = setTimeout(finishReveal, 2850);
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
		placeOnTable();
		const settle = requestAnimationFrame(placeOnTable);
		const afterEnter = setTimeout(placeOnTable, 320); // after the 240 ms enter animation
		const ro = new ResizeObserver(() => placeOnTable());
		if (dialog) ro.observe(dialog);
		// A stalled decorative image must never hold up the feature.
		if (!giftReady) loadTimer = setTimeout(() => {
			giftReady = true;
			finishReveal();
		}, 2500);
		return () => {
			clearTimeout(loadTimer);
			clearTimeout(revealTimer);
			cancelAnimationFrame(settle);
			clearTimeout(afterEnter);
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
	style={`--award-room: url("${art(world, 'room')}")`}
	aria-labelledby={`${id}-heading`}
	aria-describedby={`${id}-description`}
	oncancel={handleCancel}
>
	<div class="scene" aria-hidden="true"><RoomFx {world} src={art(world, 'room')} {reduced} /></div>
	<div class="content" class:gift-ready={giftReady}>
		<div class="presentation" style:translate={standOffset || null}>
			<div class="presenter" bind:this={presenter}>
				<span class="presenter-shadow" aria-hidden="true"></span>
				<img
					class="presenter-art"
					src={world === 'BLOOM' ? art(world, 'guardian') : './art/blight-gift-presenter.webp'}
					width={world === 'BLOOM' ? 453 : 780}
					height={world === 'BLOOM' ? 650 : 1300}
					alt=""
				/>
				<div class="award-copy">
					<FreeSpinsGift {world} {reduced} onready={reveal} />
					<div class="award-reward">
						<div class="reward-motion" class:revealed={rewardRevealed || reduced} onanimationend={finishReveal}>
							<p class="kicker">{tr("YOU WON")}</p>
							<strong class="count" aria-hidden="true">{count}</strong>
							<h2 id={`${id}-heading`}>{tr("FREE SPINS")}</h2>
						</div>
					</div>
				</div>
			</div>
		</div>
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
		padding: max(24px, env(safe-area-inset-top, 0px))
			max(24px, env(safe-area-inset-right, 0px))
			max(24px, env(safe-area-inset-bottom, 0px))
			max(24px, env(safe-area-inset-left, 0px));
		overflow: auto;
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

	.scene {
		position: absolute;
		inset: 0;
		z-index: -1;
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
		--presentation-ratio: 1.24;
		width: min(100%, calc((100dvh - 190px) * var(--presentation-ratio)), 980px);
		margin: auto;
		container-type: inline-size;
		animation: award-enter 240ms ease-out both;
	}

	.presentation {
		position: relative;
		width: 100%;
		aspect-ratio: var(--presentation-ratio);
	}

	.presenter {
		position: absolute;
		bottom: 0;
		left: 16%;
		height: 78%;
		aspect-ratio: 453 / 650;
	}

	/* Where she stands: a soft contact shadow on the table top under her slippers. */
	.presenter-shadow {
		position: absolute;
		left: 40%;
		bottom: 0.5%;
		width: 58%;
		height: 6.5%;
		translate: -50% 0;
		border-radius: 50%;
		background: radial-gradient(ellipse closest-side, #1a0e08d9, #1a0e0880 45%, transparent);
		filter: blur(3px);
		pointer-events: none;
	}

	.award[data-world='BLIGHT'] .presenter-shadow {
		left: 50%;
		width: 56%;
		background: radial-gradient(ellipse closest-side, #0a0504e6, #0a050490 45%, transparent);
	}

	.presenter-art {
		position: relative;
		display: block;
		width: 100%;
		height: 100%;
	}

	.award-copy {
		position: absolute;
		left: 90%;
		top: 28%;
		width: clamp(110px, 30cqw, 210px);
		transform: translate(-50%, -96%);
		text-shadow: 0 3px 16px #000c;
	}

	.award-reward {
		position: absolute;
		z-index: 2;
		left: 50%;
		bottom: 60%;
		width: 48cqw;
		transform: translateX(-50%);
		pointer-events: none;
	}

	.reward-motion {
		transform-origin: center bottom;
		animation: reward-emerge 1000ms cubic-bezier(0.2, 0.75, 0.2, 1) 1700ms both;
		animation-play-state: paused;
	}

	.gift-ready .reward-motion {
		animation-play-state: running;
	}

	.reward-motion.revealed {
		animation: none;
	}

	.award[data-world='BLIGHT'] .presenter {
		left: auto;
		right: 18%;
		aspect-ratio: 780 / 1300;
	}

	.award[data-world='BLIGHT'] .award-copy {
		left: -6%;
		top: 46%;
	}

	.kicker {
		margin: 0 0 10px;
		color: var(--award-accent);
		font-size: clamp(10px, 2.1cqw, 14px);
		font-weight: 700;
		letter-spacing: 0.24em;
	}

	.count {
		display: block;
		font-family: var(--display-font, serif);
		color: var(--award-accent);
		font-size: clamp(64px, 19cqw, 130px);
		font-weight: 800;
		font-variant-numeric: tabular-nums lining-nums;
		line-height: 0.88;
		letter-spacing: -0.02em;
		text-shadow: 0 5px 24px #0008;
	}

	h2 {
		margin: 12px 0 0;
		font-family: var(--display-font, serif);
		font-size: clamp(14px, 4.2cqw, 28px);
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
		margin-top: 24px;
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
			transform: translateY(100px) scale(0.2);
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

	@media (max-width: 600px) {
		.content {
			--presentation-ratio: 0.95;
		}
		.presenter {
			left: 10%;
			height: 70%;
		}
		.award[data-world='BLIGHT'] .presenter {
			right: 8%;
		}
		.count {
			font-size: clamp(64px, 24cqw, 120px);
		}
		h2 {
			margin-top: 10px;
			font-size: clamp(17px, 5.2cqw, 26px);
		}
	}

	@media (max-height: 500px) {
		.content {
			--presentation-ratio: 1.24;
		}
		.presenter {
			left: 10%;
			height: 70%;
		}
		.award[data-world='BLIGHT'] .presenter {
			right: 12%;
		}
		.count {
			font-size: clamp(48px, 20cqw, 100px);
		}
		.kicker {
			margin-bottom: 6px;
		}
		h2 {
			margin-top: 8px;
			font-size: clamp(13px, 4.2cqw, 22px);
		}
		button {
			min-height: 46px;
			margin-top: 12px;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.content,
		.reward-motion {
			animation: none;
		}
	}
</style>
