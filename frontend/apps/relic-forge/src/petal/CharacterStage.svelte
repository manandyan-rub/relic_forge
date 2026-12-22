<script lang="ts">
	import { tr, t } from './i18n';
	import { sheetFor, startCanvasSheetLoop, type SheetMeta } from './sheetPlayer';
	import rigs from './wild-rigs.json';
	import rawSheets from './wild-sheets.json';
	import type { World, Reaction } from './types';
	// Both worlds render their chroma-keyed 4K companion loops (walking Traveler / staff-moving Keeper)
	// on a persistent <canvas>. The win celebration belongs to the money count (BigWinCountUp), never here.
	let {
		world,
		reaction,
		reduced = false,
	}: {
		world: World;
		reaction: Reaction;
		feature?: boolean;
		reduced?: boolean;
	} = $props();

	const sheets = rawSheets as Record<string, SheetMeta>;
	const key = $derived(world === 'BLOOM' ? 'bloom-traveler' : 'blight-keeper');
	const idleName = $derived(world === 'BLOOM' ? 'bloom-stage-bro' : 'blight-stage-keeper');
	// Normal, HD or phone sheet, by how large he is really drawn; unset until that is known, so a
	// layout that hides him downloads nothing.
	let variant = $state<string>();
	const idleSheetKey = $derived(sheets[idleName + (variant ?? '')] ? idleName + (variant ?? '') : idleName);
	const winSheetKey = $derived(world === 'BLOOM' ? 'bloom-stage-win' : 'blight-stage-win');
	const idleMeta = $derived(sheets[idleSheetKey]);
	const rig = $derived(rigs[key]);
	const rigSrc = (part: string) => `./art/wild/${key}-${part}.webp?v=6`;
	const sheetUrl = (sKey: string, name: 'sheet' | 'still') => `./art/wild/${sKey}-${name}.webp?v=28`;
	const winSheetUrl = (key: string) => `./art/wild/${key}-sheet.webp?v=28`;

	let canvasEl = $state<HTMLCanvasElement | null>(null);
	$effect(() => {
		const canvas = canvasEl;
		const name = idleName;
		if (!canvas || variant === '-hd') return; // never steps back down: HD is loaded by then
		let frame = 0;
		const measure = () => {
			cancelAnimationFrame(frame);
			frame = requestAnimationFrame(() => {
				if (canvas.offsetWidth) variant = sheetFor(canvas, name, sheets).slice(name.length);
			});
		};
		const observer = new ResizeObserver(measure);
		observer.observe(canvas);
		window.addEventListener('resize', measure);
		return () => {
			observer.disconnect();
			window.removeEventListener('resize', measure);
			cancelAnimationFrame(frame);
		};
	});

	$effect(() => {
		const canvas = canvasEl;
		const meta = idleMeta;
		const key = idleSheetKey;
		if (!meta || !canvas || reduced || variant === undefined) return;
		return startCanvasSheetLoop(canvas, meta, key, sheetUrl(key, 'sheet'), { loop: true });
	});

	// Have the celebration downloaded before the money count opens (it is decoded only when shown).
	$effect(() => {
		if (reduced || innerHeight < 560) return; // the count screen has no room for him there
		const drawn = Math.min(innerWidth - 48, innerHeight * 0.45) * (devicePixelRatio || 1);
		const name = drawn >= sheets[winSheetKey].frameW * 0.7 ? `${winSheetKey}-hd` : winSheetKey;
		void fetch(winSheetUrl(name)).then((r) => r.blob()).catch(() => {});
	});
</script>
<aside class="character-stage" data-reaction={reaction} aria-label={`${world === 'BLOOM' ? tr('The Lantern Traveler') : tr('The Withered Keeper')}: ${t(({idle:'ready',spin:'spinning',anticipation:'ready',win:'win',wild:'wild',intro:'freeSpins',big:'bigWin',ending:'complete'} as const)[reaction])}`}>
	<div class="character-figure">
		<div class="stand-spot" aria-hidden="true"></div>
		<div class="character-art stage-rig-wrap" role="img" aria-label={world === 'BLOOM' ? tr('Magical forest traveler holding a lantern staff') : tr('Hooded Blight creature with a chained weapon')}>
			{#key key}
				{#if idleMeta}
					<div class="stage-rig stage-loop-rig" style:aspect-ratio={`${idleMeta.frameW} / ${idleMeta.frameH}`}>
						<img class="stage-loop-img" src={sheetUrl(idleName, 'still')} alt="" draggable="false" />
						{#if !reduced}
							<canvas class="stage-loop-canvas" bind:this={canvasEl} width={idleMeta.frameW} height={idleMeta.frameH} aria-hidden="true"></canvas>
						{/if}
					</div>
				{:else}
					<div class="stage-rig" style:aspect-ratio={`${rig.width} / ${rig.height}`}>
						<img class="char-base" src={rigSrc('base')} alt="" draggable="false" />
						{#each rig.parts as part (part.name)}
							<img class="char-part" data-anim={part.anim} src={rigSrc(part.name)} alt="" draggable="false"
								style:left={`${part.left}%`} style:top={`${part.top}%`} style:width={`${part.width}%`} style:height={`${part.height}%`}
								style:transform-origin={`${part.originX}% ${part.originY}%`} />
						{/each}
					</div>
				{/if}
			{/key}
		</div>
	</div>
</aside>
