<script lang="ts">
	import { giftSheet, giftStill } from './gift';
	import { startCanvasSheetLoop } from './sheetPlayer';
	import type { World } from './types';

	// The ribbon unties, the lid lifts and light pours out; the last frames keep twinkling.
	let {
		world,
		reduced,
		onready,
	}: { world: World; reduced: boolean; onready?: () => void } = $props();

	let canvas = $state<HTMLCanvasElement>();
	let failed = $state(false);
	let notified = false;

	function notifyReady() {
		if (notified) return;
		notified = true;
		onready?.();
	}
	function fail() {
		failed = true;
		notifyReady();
	}

	$effect(() => {
		if (!canvas || reduced) return;
		const { key, meta, url } = giftSheet(world);
		return startCanvasSheetLoop(canvas, meta, key, url, {
			loop: false,
			swayFrom: meta.count - 6,
			onStart: notifyReady,
			onError: fail,
		});
	});
</script>

<div class="gift" data-world={world} aria-hidden="true">
	{#if reduced || failed}
		<img src={giftStill(world)} width="480" height="348" alt="" draggable="false" onload={notifyReady} onerror={notifyReady} />
	{:else}
		<canvas bind:this={canvas}></canvas>
	{/if}
</div>

<style>
	.gift {
		position: relative;
		width: 100%;
		aspect-ratio: 1;
		pointer-events: none;
		user-select: none;
	}

	/* The frame is wider than the box: ribbons, lid and light need the room around it. */
	canvas,
	img {
		position: absolute;
		left: 50%;
		bottom: -24%;
		display: block;
		width: 180%;
		max-width: none;
		height: auto;
		aspect-ratio: 480 / 348;
		transform: translateX(-50.4%);
	}

	.gift[data-world='BLIGHT'] :is(canvas, img) {
		bottom: -18%;
	}
</style>
