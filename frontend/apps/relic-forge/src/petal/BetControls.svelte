<script lang="ts">
 import { tr, t } from './i18n';
 import UiIcon from './UiIcon.svelte';
 import './bet-bar.css';
 let { bet, balance, win, winSize=0, winning=false, locked, canSpin, busy, stoppable=false, auto, turbo, autoAllowed, turboAllowed, canOpenBonus, openBonus, showBonus=true, change, balanceValue=Infinity, spin, stop, toggleAuto, toggleTurbo, betLevels=[], betValue=0, format=(n:number)=>String(n), setBet }: { bet: string; balance: string; win: string; /** Length of the final amount, so the type keeps its size while the meter counts up. */ winSize?: number; winning?: boolean; locked: boolean; canSpin: boolean; busy: boolean; stoppable?: boolean; auto: number; turbo: boolean; autoAllowed: boolean; turboAllowed: boolean; canOpenBonus:boolean;openBonus:()=>void; /** Off while the Bonus Buy sign hangs beside the reels. */ showBonus?:boolean; balanceValue?: number; change: (n: number) => void; spin: () => void; stop?: () => void; toggleAuto: () => void; toggleTurbo: () => void; betLevels?: number[]; betValue?: number; format?: (n:number)=>string; setBet?: (n:number)=>void } = $props();
 let menu = $state(false);
 let picker = $state<HTMLElement>();
 const first = $derived(betLevels.indexOf(betValue) <= 0);
 const last = $derived(betLevels.indexOf(betValue) >= betLevels.length - 1);
 $effect(()=>{ if(locked) menu=false; });
 $effect(()=>{
  if(!menu) return;
  const away=(e: PointerEvent)=>{ if(picker && !picker.contains(e.target as Node)) menu=false; };
  const key=(e: KeyboardEvent)=>{ if(e.key==='Escape'){ menu=false; e.stopPropagation(); } };
  window.addEventListener('pointerdown',away,true); window.addEventListener('keydown',key,true);
  return ()=>{ window.removeEventListener('pointerdown',away,true); window.removeEventListener('keydown',key,true); };
 });
 // Highest Stake bet level the balance covers (bets must always be one of Stake's levels).
 const maxLevel = $derived([...betLevels].filter(l=>l<=balanceValue+1e-9).sort((a,b)=>b-a)[0]);
 function choose(level: number){ setBet?.(level); menu=false; }
 function press(){ if(stoppable) stop?.(); else spin(); }
</script>
<!-- Balance and Win on the left, the Spin flower in the exact middle, the bet on the right. -->
<footer class="bet-controls" class:auto-running={auto>0} class:with-bonus={showBonus}>
 <div class="bar-side bar-left">
  <div class="readout wallet"><small>{tr("BALANCE")}</small><strong style:--chars={balance.length}>{balance}</strong></div>
  <div class="readout win-meter" class:lit={winning}><small>{tr("WIN")}</small><strong style:--chars={Math.max(win.length, winSize)}>{win}</strong></div>
 </div>
 <div class="bar-center">
  <button class="secondary-control token" class:active={auto>0} disabled={!autoAllowed || (locked && auto===0)} onclick={toggleAuto} aria-label={auto ? tr('Stop autoplay') : tr('Start 10 autoplay spins')}><span class="token-face">{#if auto}<b>{auto}</b>{:else}<UiIcon name="auto" size={26}/>{/if}</span><small>{auto ? tr('STOP AUTO') : tr('AUTO PLAY')}</small></button>
  <button class="spin-button" class:spinning={busy} class:stop-mode={stoppable} disabled={!canSpin && !stoppable} onclick={press} aria-label={stoppable ? tr('Stop') : tr("Spin")}>
   <span class="spin-art" aria-hidden="true"></span><span class="spin-art spin-art-stop" aria-hidden="true"></span>
   {#if stoppable}<UiIcon name="stop" size={34}/>{:else}<UiIcon name="spin" size={46}/>{/if}
   <span class="spin-label">{stoppable ? tr('Stop') : tr('SPIN')}</span>
  </button>
  <button class="secondary-control token" class:active={turbo} disabled={!turboAllowed} onclick={toggleTurbo} aria-label={tr("Toggle turbo")} aria-pressed={turbo}><span class="token-face"><UiIcon name="turbo" size={26}/></span><small>{tr("TURBO")}</small></button>
 </div>
 <div class="bar-side bar-right">
  <div class="bet-picker" bind:this={picker}>
   <button class="bet-step" disabled={locked || first} onclick={() => change(-1)} aria-label={tr("Decrease bet")}><UiIcon name="minus" size={20}/></button>
   <button class="bet-value readout" disabled={locked || !betLevels.length} onclick={()=>menu=!menu} aria-haspopup="listbox" aria-expanded={menu} aria-label={tr("BET")}><small>{tr("BET")}<UiIcon name="chevron" size={11}/></small><strong style:--chars={bet.length}>{bet}</strong></button>
   <button class="bet-step" disabled={locked || last} onclick={() => change(1)} aria-label={tr("Increase bet")}><UiIcon name="plus" size={20}/></button>
   {#if menu}
    <div class="bet-menu" role="listbox" aria-label={tr("BET")}>
     {#if maxLevel !== undefined}<button class="bet-max" role="option" aria-selected={maxLevel===betValue} onclick={()=>choose(maxLevel!)}>{t('maximum')} · {format(maxLevel)}</button>{/if}
     {#each betLevels as level (level)}<button role="option" aria-selected={level===betValue} class:current={level===betValue} onclick={()=>choose(level)}>{format(level)}</button>{/each}
    </div>
   {/if}
  </div>
  {#if showBonus}<button class="bonus-buy-button" disabled={!canOpenBonus} onclick={openBonus} aria-label={tr("Open Bonus Buy")}><UiIcon name="flower" size={26}/><span>{tr("BONUS BUY")}<small>{tr("10 FREE SPINS")}</small></span></button>{/if}
 </div>
</footer>
