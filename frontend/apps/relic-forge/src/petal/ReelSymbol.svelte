<script lang="ts">
	import { art, worldLabels } from './config';
	import { startCanvasSheetLoop, type SheetMeta } from './sheetPlayer';
	import { blurUrl, frameUrl, winSheetUrl } from './preload';
	import rawSheets from './win-sheets.json';
	import type { SymbolId, World } from './types';
	/**
	 * One reel symbol. The three characters look out of a gilded card, and their hats reach over its
	 * top edge; Wild and Scatter keep the owner's drawings on a card of their own; the five props
	 * stand on the reel. `winning` plays the symbol's own action (the hammer strikes, the lantern
	 * swings...), `blur` adds the streaked copy that shows while the reel is at full speed.
	 */
	let { symbol, world, winning = false, blur = false, phase = 0 }: { symbol: SymbolId; world: World; winning?: boolean; blur?: boolean; phase?: number } = $props();
	const character = $derived(symbol === 'keeper' || symbol === 'traveler' || symbol === 'guardian');
	const special = $derived(symbol === 'wild' || symbol === 'scatter');
	const place = $derived(world.toLowerCase());
	const src = $derived(art(world, symbol === 'keeper' ? 'keeper-symbol' : symbol));
	const sheets = rawSheets as Record<string, SheetMeta>;
	const sheet = $derived(sheets[`${place}-${symbol}`]);
	let canvas = $state<HTMLCanvasElement | null>(null);

	$effect(() => {
		const meta = sheet, key = `win-${place}-${symbol}`;
		if (!canvas || !meta) return;
		return startCanvasSheetLoop(canvas, meta, key, winSheetUrl(world, symbol), phase);
	});
</script>

<div
	class="symbol symbol-{symbol}"
	class:character
	class:special-art={special}
	class:prop={!character && !special}
	class:acting={winning}
	aria-label={worldLabels[world][symbol]}
>
	{#if character || special}
		<span class="card" style:background-image={`url('${frameUrl(world, `${symbol}-tile`)}')`}></span>
		{#if special}<span class="card-rays" aria-hidden="true"></span>{/if}
		<span class="card-frame"></span>
	{/if}
	{#if character}
		<span class="portrait-window">{@render figure()}</span>
	{:else}
		{@render figure()}
	{/if}
	{#if blur}<img class="streak" src={blurUrl(world, symbol)} alt="" draggable="false" decoding="sync" />{/if}
</div>

{#snippet figure()}
	<img class="face" class:special-img={special} {src} alt="" draggable="false" decoding="sync" />
	{#if winning && sheet}<canvas class="face acting-loop" bind:this={canvas} width={sheet.frameW} height={sheet.frameH} aria-hidden="true"></canvas>{/if}
{/snippet}
