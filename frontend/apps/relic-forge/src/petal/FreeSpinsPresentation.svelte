<script lang="ts">
 import { tr, t } from './i18n';
	import UiIcon from './UiIcon.svelte';
	// Shown in the win panel's place during the feature: the spin counter and the feature total.
	let {
		active,
		current,
		remaining,
		total,
		size = 0,
	}: { active: boolean; current: number; remaining: number; total: string; size?: number } = $props();
	const progress = $derived(
		remaining === 0
			? tr('Feature complete')
			: current > 0
				? tr(`Free spin ${current} of 10`)
				: tr(`${remaining} free spins`),
	);
</script>

{#if active}
	<div class="free-spins-panel" role="status" aria-atomic="true">
		<strong class="free-spins-count">{progress}</strong>
		<span class="spin-pips" dir="ltr" aria-hidden="true">{#each [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] as n (n)}<i class:played={n < current || remaining === 0} class:now={n === current && remaining > 0}><UiIcon name="flower" size={20} /></i>{/each}</span>
		<small class="free-spins-label">{t('featureWin')}</small>
		<strong class="free-spins-total" title={total} style:--chars={Math.max(total.length, size)}>{total}</strong>
	</div>
{/if}
