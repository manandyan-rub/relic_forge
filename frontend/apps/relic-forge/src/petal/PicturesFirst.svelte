<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { stateBet } from 'state-shared';
	import LoadingScreen from './LoadingScreen.svelte';
	import { firstScreen, loadPictures } from './preload';
	import { available } from './rgs';
	/** Keeps the loading screen up until the first world can be drawn whole, so nothing pops in. */
	let { children }: { children: Snippet } = $props();
	const LONGEST_WAIT = 9000;
	let share = $state(0);
	let ready = $state(false);
	onMount(() => {
		const resumed = String(stateBet.betToResume?.mode ?? '');
		const world = resumed.startsWith('BLIGHT') || !available('BLOOM') ? 'BLIGHT' : 'BLOOM';
		// A slow connection starts the game anyway; the pictures then arrive as they load.
		const timer = setTimeout(() => (ready = true), LONGEST_WAIT);
		const fonts = document.fonts?.ready ?? Promise.resolve();
		void Promise.all([loadPictures(firstScreen(world), (value) => (share = value)), fonts]).then(() => (ready = true));
		return () => clearTimeout(timer);
	});
</script>

{#if ready}{@render children()}{:else}<LoadingScreen {share} />{/if}
