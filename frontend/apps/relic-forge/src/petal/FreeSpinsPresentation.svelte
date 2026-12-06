<script lang="ts">
 import { tr, t } from './i18n';
	// Shown in the win panel's place during the feature: only the spin counter and the feature total.
	let {
		active,
		current,
		remaining,
		total,
	}: { active: boolean; current: number; remaining: number; total: string } = $props();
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
		<small class="free-spins-label">{t('featureWin')}</small>
		<strong class="free-spins-total" title={total}>{total}</strong>
	</div>
{/if}
