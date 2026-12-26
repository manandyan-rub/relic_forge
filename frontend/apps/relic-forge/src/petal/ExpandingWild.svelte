<script lang="ts">
	import { tr, t } from './i18n';
	import type { Wild, World } from './types';
	import { sheetFor, startCanvasSheetLoop, type SheetMeta } from './sheetPlayer';
	import rawSheets from './wild-sheets.json';
	// `active`: this Wild is part of the winning line being shown, so the card lights up
	// instead of the payline being drawn across the character.
	let { wild, world, sticky, active = false, reduced = false }: { wild: Wild; world: World; sticky: boolean; active?: boolean; reduced?: boolean } = $props();
	const sheets = rawSheets as Record<string, SheetMeta>;
	// Each world has three character Wilds; the reel picks which one steps in.
	const cast: Record<World, string[]> = {
		BLOOM: ['bloom-grandma', 'bloom-gnome', 'bloom-traveler'],
		BLIGHT: ['blight-skull', 'blight-brute', 'blight-keeper'],
	};
	const key = $derived(cast[world][wild.reel % 3]);
	const sheetMeta = $derived(sheets[key]);
	const hasBreathLoop = $derived(Boolean(sheetMeta));
	// A double Wild fills two columns, so the character stands at full size across both.
	const covered = $derived(wild.reels ?? [wild.reel]);
	const first = $derived(Math.min(...covered));
	const span = $derived(covered.length);
	const src = (name: string) => `./art/wild/${key}-${name}.webp?v=31`;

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
		return startCanvasSheetLoop(canvas, sheets[sheet], sheet, `./art/wild/${sheet}-sheet.webp?v=31`, phaseMs);
	});
</script>
<div class="expanded-wild char-wild" class:sticky class:in-line={active} class:has-loop={hasBreathLoop} data-character={key} class:double={span === 2} style:grid-column={`${first + 1} / span ${span}`} style:--seed={wild.row ?? 2} style:--seed-side={covered.indexOf(wild.reel) > 0 ? 1 : 0} aria-label={`${t('reel')} ${wild.reel+1}, ${sticky?t('stickyWild'):t('petalWild')}, ${wild.multiplier}×`}>
	<span class="wild-rays" aria-hidden="true"></span>
	<div class="char-wild-stage">
		{#if hasBreathLoop}
			<div class="char-rig char-loop-rig">
				<img class="char-loop-img" bind:this={stillImgEl} src={src('still')} alt="" draggable="false" />
				{#if !reduced}
					<canvas class="char-loop-canvas" bind:this={canvasEl} width={sheetMeta.frameW} height={sheetMeta.frameH} aria-hidden="true"></canvas>
				{/if}
			</div>
		{/if}
	</div>
	<div class="char-wild-head"><strong class="char-wild-mult">{wild.multiplier}×</strong></div>
	<small class="char-wild-name">{sticky ? tr('STICKY WILD') : tr('PETAL WILD')}</small>
	<span class="wild-frame" aria-hidden="true"></span>
</div>
