<script lang="ts">
	import { phone, startCanvasSheetLoop } from './sheetPlayer';
	import { figureSheets, figureSize, figureUrl, largerSize } from './figures';
	/**
	 * One of the Wild characters, cut to a picture: the Bonus Buy cards and the big-win screen.
	 * `crop` is [top, height] of the part of the drawing that fills the picture. `large` is the big-win
	 * screen, which has pictures of its own. Phones show the sharp still drawing with a slow breath:
	 * two or three film strips would take too much memory.
	 */
	let { name, crop, reduced = false, phase = 0, large = false }: { name: string; crop: [number, number]; reduced?: boolean; phase?: number; large?: boolean } = $props();
	let figure = $state<HTMLElement>();
	let canvas = $state<HTMLCanvasElement>();
	// Unset until the figure is really on screen. A dialog that is still closed measures 0, and
	// choosing then gave the big-win screen the phone pictures at twice their size.
	let size = $state<string>();
	const key = $derived(size === undefined ? undefined : name + size);
	/** The big-win pictures cover only the part of the frame the figure fills. */
	const place = (box?: number[]) => (box ? `inset:${box[1] * 100}% auto auto ${box[0] * 100}%;width:${box[2] * 100}%;height:${box[3] * 100}%` : '');

	$effect(() => {
		const node = figure;
		if (!node || phone || reduced) return;
		const seen = new ResizeObserver(() => {
			// Never steps back down: the larger strip is loaded by then.
			if (node.offsetWidth) size = largerSize(size, figureSize(node.offsetWidth * (window.devicePixelRatio || 1), large));
		});
		seen.observe(node);
		return () => seen.disconnect();
	});
	$effect(() => {
		if (!canvas || !key) return;
		return startCanvasSheetLoop(canvas, figureSheets[key], key, figureUrl(key, 'sheet'), phase);
	});
</script>

<span bind:this={figure} class="bonus-figure" class:breathing={phone && !reduced} style:--top={crop[0]} style:--share={crop[1]} style:--phase={`${-phase}ms`}>
	{#if large}
		<img src={figureUrl(`${name}-xl`, 'still')} style={place(figureSheets[`${name}-xl`].box)} alt="" draggable="false" />
	{:else}
		<img src={figureUrl(name, 'still')} srcset={`${figureUrl(name, 'still')} 1x, ${figureUrl(`${name}-hd`, 'still')} 2x`} alt="" draggable="false" />
	{/if}
	{#if key && !phone && !reduced}<canvas bind:this={canvas} style={place(figureSheets[key].box)} width={figureSheets[key].frameW} height={figureSheets[key].frameH} aria-hidden="true"></canvas>{/if}
</span>
