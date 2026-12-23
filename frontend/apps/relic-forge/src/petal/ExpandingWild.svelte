<script lang="ts">
	import { tr, t } from './i18n';
	import type { Wild, World } from './types';
	import { sheetFor, startCanvasSheetLoop, type SheetMeta } from './sheetPlayer';
	import rigs from './wild-rigs.json';
	import rawSheets from './wild-sheets.json';
	// `active`: this Wild is part of the winning line being shown, so the card lights up
	// instead of the payline being drawn across the character.
	let { wild, world, sticky, active = false, reduced = false }: { wild: Wild; world: World; sticky: boolean; active?: boolean; reduced?: boolean } = $props();
	const sheets = rawSheets as Record<string, SheetMeta>;
	// Each world has three character Wilds; the reel picks which one steps in.
	const cast: Record<World, (keyof typeof rigs)[]> = {
		BLOOM: ['bloom-grandma', 'bloom-gnome', 'bloom-traveler'],
		BLIGHT: ['blight-skull', 'blight-brute', 'blight-keeper'],
	};
	const key = $derived(cast[world][wild.reel % 3]);
	const sheetMeta = $derived(sheets[key]);
	const hasBreathLoop = $derived(Boolean(sheetMeta));
	const rig = $derived(rigs[key]);
	// A double Wild fills two columns, so the character stands at full size across both.
	const covered = $derived(wild.reels ?? [wild.reel]);
	const first = $derived(Math.min(...covered));
	const span = $derived(covered.length);
	const src = (name: string) => `./art/wild/${key}-${name}.webp?v=29`;

	let canvasEl = $state<HTMLCanvasElement | null>(null);
	let stillImgEl = $state<HTMLImageElement | null>(null);

	$effect(() => {
		const meta = sheetMeta;
		const canvas = canvasEl;
		if (!meta || !canvas || reduced) {
			stillImgEl?.classList.remove('canvas-ready');
			return;
		}
		const phaseMs = ((wild.reel % 5) * 680) % (meta.count * meta.frameMs);
		const sheet = sheetFor(canvas, key, sheets);
		return startCanvasSheetLoop(canvas, sheets[sheet], sheet, `./art/wild/${sheet}-sheet.webp?v=29`, phaseMs);
	});
</script>
<div class="expanded-wild char-wild" class:sticky class:in-line={active} class:has-loop={hasBreathLoop} data-character={key} class:double={span === 2} style:grid-column={`${first + 1} / span ${span}`} aria-label={`${t('reel')} ${wild.reel+1}, ${sticky?t('stickyWild'):t('petalWild')}, ${wild.multiplier}×`}>
	<div class="char-wild-head">
		<strong class="char-wild-mult">{wild.multiplier}×</strong>
		<small>{sticky ? tr('STICKY WILD') : tr('PETAL WILD')}</small>
	</div>
	<div class="char-wild-stage">
		{#if hasBreathLoop}
			<div class="char-rig char-loop-rig">
				<img class="char-loop-img" bind:this={stillImgEl} src={src('still')} alt="" draggable="false" />
				{#if !reduced}
					<canvas class="char-loop-canvas" bind:this={canvasEl} width={sheetMeta.frameW} height={sheetMeta.frameH} aria-hidden="true"></canvas>
				{/if}
			</div>
		{:else}
			<div class="char-rig" style:aspect-ratio={`${rig.width} / ${rig.height}`} style:--ratio={rig.width / rig.height} style:--delay={`${(wild.reel % 3) * -0.9}s`}>
				<img class="char-base" src={src('base')} alt="" draggable="false" />
				{#each rig.parts as part (part.name)}
					<img class="char-part" data-anim={part.anim} src={src(part.name)} alt="" draggable="false"
						style:left={`${part.left}%`} style:top={`${part.top}%`} style:width={`${part.width}%`} style:height={`${part.height}%`}
						style:transform-origin={`${part.originX}% ${part.originY}%`} />
				{/each}
			</div>
		{/if}
	</div>
</div>
