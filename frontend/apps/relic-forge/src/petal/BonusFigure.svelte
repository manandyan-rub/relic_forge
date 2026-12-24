<script lang="ts">
	import { phone, startCanvasSheetLoop, type SheetMeta } from './sheetPlayer';
	import rawSheets from './wild-sheets.json';
	/**
	 * One of the Wild characters, cut to a picture: the Bonus Buy cards and the big-win screen.
	 * `crop` is [top, height] of the part of the drawing that fills the picture. Phones show the
	 * sharp still drawing with a slow breath: two or three film strips would take too much memory.
	 */
	let { name, crop, reduced = false, phase = 0 }: { name: string; crop: [number, number]; reduced?: boolean; phase?: number } = $props();
	const sheets = rawSheets as Record<string, SheetMeta>;
	const still = (size: string) => `./art/wild/${name}${size}-still.webp?v=29`;
	let canvas = $state<HTMLCanvasElement>();
	$effect(() => {
		if (!canvas) return;
		const drawn = canvas.offsetWidth * (window.devicePixelRatio || 1);
		const key = name + (drawn <= 230 ? '-sm' : drawn > 420 ? '-hd' : '');
		return startCanvasSheetLoop(canvas, sheets[key], key, `./art/wild/${key}-sheet.webp?v=29`, phase);
	});
</script>

<span class="bonus-figure" class:breathing={phone && !reduced} style:--top={crop[0]} style:--share={crop[1]} style:--phase={`${-phase}ms`}>
	<img src={still('')} srcset={`${still('')} 1x, ${still('-hd')} 2x`} alt="" draggable="false" />
	{#if !phone && !reduced}<canvas bind:this={canvas} width={sheets[name].frameW} height={sheets[name].frameH} aria-hidden="true"></canvas>{/if}
</span>
