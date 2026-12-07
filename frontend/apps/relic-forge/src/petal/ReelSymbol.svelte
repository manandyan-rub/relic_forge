<script lang="ts">
 import { art, worldLabels } from './config';
 import type { SymbolId, World } from './types';
 let { symbol, world }: { symbol: SymbolId; world: World } = $props();
 // Wild and Scatter are the owner's drawings, each on its own inked colour tile.
 const special = $derived(symbol === 'wild' || symbol === 'scatter');
</script>
<div class="symbol symbol-{symbol}" class:special-art={special} aria-label={worldLabels[world][symbol]}>
 {#if ['keeper','traveler','guardian'].includes(symbol)}
  <img src={art(world,symbol === 'keeper' ? 'keeper-symbol' : symbol)} alt="" draggable="false" />
 {:else if special}
  <img class="special-img" src={art(world,symbol)} alt="" draggable="false"/>
 {:else}
  <img class="prop-art" src={art(world,symbol)} alt="" draggable="false"/>
 {/if}
</div>
