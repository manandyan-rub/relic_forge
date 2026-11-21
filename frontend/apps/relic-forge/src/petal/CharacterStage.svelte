<script lang="ts">
 import { tr, t } from './i18n';
 import rigs from './wild-rigs.json';
 import type { World, Reaction } from './types';
 // Both worlds show an animated cut-out of the supplied drawing (breathing plus a moving prop),
 // the same rigs as the Wild reels, in the base game and during free spins alike.
 let { world, reaction }: { world: World; reaction: Reaction; feature?: boolean; reduced?: boolean } = $props();
 const key = $derived(world === 'BLOOM' ? 'bloom-traveler' : 'blight-keeper');
 const rig = $derived(rigs[key]);
 const rigSrc = (part: string) => `./art/wild/${key}-${part}.webp?v=5`;
</script>
<aside class="character-stage" data-reaction={reaction} aria-label={`${world === 'BLOOM' ? tr('The Lantern Traveler') : tr('The Withered Keeper')}: ${t(({idle:'ready',spin:'spinning',anticipation:'ready',win:'win',wild:'wild',intro:'freeSpins',big:'bigWin',ending:'complete'} as const)[reaction])}`}>
 <div class="character-figure">
  <div class="character-art stage-rig-wrap" role="img" aria-label={world === 'BLOOM' ? tr('Magical forest traveler holding a lantern staff') : tr('Hooded Blight creature with a chained weapon')}>
   {#key key}
    <div class="stage-rig" style:aspect-ratio={`${rig.width} / ${rig.height}`}>
     <img class="char-base" src={rigSrc('base')} alt="" draggable="false" />
     {#each rig.parts as part (part.name)}
      <img class="char-part" data-anim={part.anim} src={rigSrc(part.name)} alt="" draggable="false"
       style:left={`${part.left}%`} style:top={`${part.top}%`} style:width={`${part.width}%`} style:height={`${part.height}%`}
       style:transform-origin={`${part.originX}% ${part.originY}%`} />
     {/each}
    </div>
   {/key}
  </div>
 </div>
 <div class="character-caption"><small>{world === 'BLOOM' ? tr('EVERY FLOWER HOLDS A LITTLE') : tr('EVEN IN DARKNESS, THERE IS')}</small><strong>{world === 'BLOOM' ? tr('Magic.') : tr('Power.')}</strong><span>{world === 'BLOOM' ? tr('Let your fortune blossom.') : tr('See what the shadows keep.')}</span></div>
</aside>
