<script lang="ts">
	import type { World } from './types';
	/**
	 * The amount just won, stamped over the reels. It counts up with the win meter, holds for a
	 * moment and then drops toward the meter. Bigger wins get a bigger stamp and more sparks.
	 */
	let { amount, ratio, world, format, id }: { amount: number; ratio: number; world: World; format: (n: number) => string; id: number } = $props();
	const size = $derived(ratio >= 10 ? 'large' : ratio >= 3 ? 'medium' : 'small');
	const sparks = $derived(size === 'large' ? 18 : size === 'medium' ? 12 : 7);
</script>

{#key id}
	<div class="win-plaque {size}" data-world={world} aria-hidden="true">
		<span class="plaque-rays"></span>
		{#each Array.from({ length: sparks }, (_, i) => i) as i (i)}<i style:--a={`${(i / sparks) * 360 + (i % 3) * 7}deg`} style:--d={`${(i % 4) * 34}ms`}></i>{/each}
		<strong style:--chars={format(amount).length}>{format(amount)}</strong>
	</div>
{/key}
