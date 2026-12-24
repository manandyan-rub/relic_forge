<script lang="ts">
	import { tr } from './i18n';
	import { giftStill } from './gift';
	import type { World } from './types';
	/** The Bonus Buy sign beside the reels: the glowing gift, framed like the cabinet. */
	let { world, disabled, open }: { world: World; disabled: boolean; open: () => void } = $props();
</script>

<button class="bonus-buy-button bonus-sign" {disabled} onclick={open} aria-label={tr('Open Bonus Buy')}>
	<span class="bonus-face">
		<span class="bonus-glow" aria-hidden="true"></span>
		<img class="bonus-gift" src={giftStill(world)} alt="" draggable="false" />
		<span class="bonus-sparks" aria-hidden="true">{#each [0, 1, 2, 3, 4, 5, 6] as i (i)}<i style:--i={i}></i>{/each}</span>
		<strong>{tr('BONUS BUY')}</strong>
		<small>{tr('10 FREE SPINS')}</small>
	</span>
</button>
