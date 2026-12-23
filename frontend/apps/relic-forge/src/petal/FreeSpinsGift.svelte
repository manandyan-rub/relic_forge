<script lang="ts">
	import { giftSheet, giftStill } from './gift';
	import { startCanvasSheetLoop } from './sheetPlayer';
	import type { World } from './types';

	// The ribbon unties, the lid lifts and light pours out. Plays once and stays open.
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
			initialElapsedMs: 200, // the box only sits there at first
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
		aspect-ratio: 480 / 348;
		pointer-events: none;
		user-select: none;
	}

	canvas,
	img {
		display: block;
		width: 100%;
		height: 100%;
	}
</style>
