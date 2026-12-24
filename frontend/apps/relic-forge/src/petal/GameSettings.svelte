<script lang="ts">
 import { tr, t, number as num } from './i18n';
 import type { TextKey } from './i18n';
 import UiIcon from './UiIcon.svelte';
 import ReelSymbol from './ReelSymbol.svelte';
 import { onMount } from 'svelte';
 import { rules, worldLabels } from './config';
 import { roomArt } from './room';
 import statistics from './statistics.json';
 import bonusStatistics from './bonus-statistics.json';
 import { bonusCast, bonusConfig, bonusScene } from './bonus';
 import BonusFigure from './BonusFigure.svelte';
 import { giftStill } from './gift';
 import type { BonusVariant, SymbolId, World } from './types';
 type Tab = 'symbols' | 'features' | 'bonus' | 'lines' | 'rtp' | 'controls';
 let { panel, world, close, reduced, setReduced, sound, setSound, music, setMusic, bet = 1, format = (n: number) => String(n), turbo = false, turboAllowed = true, setTurbo }: { panel: 'rules' | 'settings'; world: World; close: () => void; reduced: boolean; setReduced: (v: boolean) => void; sound: boolean; setSound: (v: boolean) => void; music: boolean; setMusic: (v: boolean) => void; bet?: number; format?: (n: number) => string; turbo?: boolean; turboAllowed?: boolean; setTurbo?: (v: boolean) => void } = $props();
 let dialog: HTMLElement;
 let tab = $state<Tab>('symbols');
 const worldName = (w: string) => (w === 'BLOOM' ? 'Bloom' : 'Blight');
 const variantName = (v: string) => `${t(v.toLowerCase() as 'standard' | 'super' | 'mythic')} ${t('bonus')}`;
 // RTP, cost and maximum win per mode, straight from the exported math reports.
 const modeRows = [
  ...statistics.map(s => ({ mode: s.mode, world: s.mode, label: t('baseGame'), cost: 1, rtp: s.weightedRtp, max: s.maxExposureX })),
  ...bonusStatistics.map(s => ({ mode: s.mode, world: s.world, label: variantName(s.variant), cost: s.costMultiplier, rtp: s.weightedRtp, max: s.maxPayoutBaseBetX })),
 ];
 const worldBonuses = $derived(bonusStatistics.filter(s => s.world === world));
 const bonusDetail = (variant: string) => variant === 'STANDARD' ? t('normalWild') : variant === 'SUPER' ? t('guaranteedWild') : t('enhancedWild', { n: num(world === 'BLOOM' ? 8 : 20) });
 /** The multipliers a Wild can carry, per mode, from the same data the math uses. */
 const wildRows = [
  { label: () => t('baseGame'), values: (w: World) => rules.modes[w].multipliers },
  ...(['STANDARD', 'SUPER', 'MYTHIC'] as const).map(v => ({ label: () => variantName(v), values: (w: World) => bonusConfig[`${w}_${v}_BONUS`].multipliers })),
 ];
 // Amounts can be "$0.15" or "Rp 192,000,000.00": the longest one sets the size for all.
 const longestPay = $derived(Math.max(...Object.values(rules.paytable).flat().map(p => format(bet * p / 100).length)));
 const unique = (values: number[]) => values.filter((v, i) => values.indexOf(v) === i);
 // Hovering a symbol in the paytable plays its winning action.
 let shown = $state('');
 const high = ['keeper', 'traveler', 'guardian'];
 const tabs: { id: Tab; label: () => string; icon: 'flower' | 'sparkle' | 'turbo' | 'spin' | 'help' | 'settings' }[] = [
  { id: 'symbols', label: () => t('tabSymbols'), icon: 'flower' },
  { id: 'features', label: () => t('tabFeatures'), icon: 'sparkle' },
  { id: 'bonus', label: () => t('bonusBuy'), icon: 'flower' },
  { id: 'lines', label: () => t('tabLines'), icon: 'spin' },
  { id: 'rtp', label: () => t('rtpCol'), icon: 'help' },
  { id: 'controls', label: () => t('controlsTitle'), icon: 'settings' },
 ];
 const controls: { icon: 'spin' | 'plus' | 'auto' | 'turbo' | 'flower' | 'castle' | 'help' | 'settings' | 'sparkle' | 'close'; key: TextKey }[] = [
  { icon: 'spin', key: 'guideSpin' }, { icon: 'plus', key: 'guideBet' }, { icon: 'auto', key: 'guideAuto' }, { icon: 'turbo', key: 'guideTurbo' },
  { icon: 'flower', key: 'guideBonus' }, { icon: 'castle', key: 'guideWorld' }, { icon: 'help', key: 'guideIcons' },
  { icon: 'settings', key: 'guideSettings' }, { icon: 'sparkle', key: 'guideScreens' }, { icon: 'close', key: 'guideClose' }, { icon: 'spin', key: 'guideReplay' },
 ];
 // Button names are filled in from the same text the buttons use, so the guide always matches them.
 const buttonNames = () => Object.fromEntries((['maximum', 'settings', 'music', 'sound', 'reduceMotion', 'turbo', 'skipCount', 'continue', 'startFreeSpins', 'play', 'playAgain'] as TextKey[]).map(k => [k, t(k)]));
 function selectTab(next: Tab, event?: KeyboardEvent) {
  tab = next;
  dialog.querySelector('.tab-panels')?.scrollTo(0, 0);
  const button = dialog.querySelector<HTMLElement>(`[data-tab="${next}"]`);
  button?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  if (event) button?.focus();
 }
 function tabKeys(event: KeyboardEvent) {
  const i = tabs.findIndex(x => x.id === tab);
  if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
   event.preventDefault();
   selectTab(tabs[(i + (event.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length].id, event);
  }
 }
 onMount(() => {
  const previous = document.activeElement as HTMLElement;
  dialog.querySelector<HTMLElement>('button')?.focus();
  const trap = (e: KeyboardEvent) => {
   if (e.key !== 'Tab') return;
   const focusable = [...dialog.querySelectorAll<HTMLElement>('button,input,summary,[tabindex="0"]')].filter(el => !el.closest('[hidden]'));
   const first = focusable[0], last = focusable.at(-1);
   if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last?.focus(); }
   else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first?.focus(); }
  };
  document.addEventListener('keydown', trap);
  return () => { document.removeEventListener('keydown', trap); previous?.focus({ preventScroll: true }); };
 });
</script>

<div class="modal-scrim">
 <section bind:this={dialog} class="menu-panel petal-modal" class:rules-dialog={panel === 'rules'} class:settings-dialog={panel === 'settings'} class:blight-dialog={world === 'BLIGHT'} role="dialog" aria-modal="true" aria-label={panel === 'rules' ? t('rules') : t('settings')} tabindex="-1">
  <i class="menu-growth tl" aria-hidden="true"></i><i class="menu-growth tr" aria-hidden="true"></i>
  <button class="modal-close" onclick={close} aria-label={tr('Close dialog')}><UiIcon name="close" size={22} /></button>
  <header class="dialog-head">
   <span class="eyebrow">{tr('THE LAST PETAL')} · {worldName(world)}</span><h2>{panel === 'rules' ? t('rules') : t('settings')}</h2>
  </header>

  {#if panel === 'settings'}
   <div class="settings-list">
    <label class="setting"><span class="menu-token"><UiIcon name="music" size={22} /></span><span class="setting-text">{t('music')}</span><input type="checkbox" role="switch" checked={music} onchange={e => setMusic(e.currentTarget.checked)} /></label>
    <label class="setting"><span class="menu-token"><UiIcon name={sound ? 'sound' : 'mute'} size={22} /></span><span class="setting-text">{t('sound')}</span><input type="checkbox" role="switch" checked={sound} onchange={e => setSound(e.currentTarget.checked)} /></label>
    <label class="setting"><span class="menu-token"><UiIcon name="sparkle" size={22} /></span><span class="setting-text">{t('reduceMotion')}</span><input type="checkbox" role="switch" checked={reduced} onchange={e => setReduced(e.currentTarget.checked)} /></label>
    {#if setTurbo}
     <label class="setting" class:setting-disabled={!turboAllowed}><span class="menu-token"><UiIcon name="turbo" size={22} /></span><span class="setting-text">{t('turbo')}</span><input type="checkbox" role="switch" checked={turbo} disabled={!turboAllowed} onchange={e => setTurbo(e.currentTarget.checked)} /></label>
    {/if}
   </div>
   <p class="settings-note">{t('turboInfo')}</p>
  {:else}
   <div class="rules-tabs" role="tablist" aria-label={t('rules')} tabindex="-1" onkeydown={tabKeys}>
    {#each tabs as item (item.id)}
     <button role="tab" data-tab={item.id} aria-selected={tab === item.id} aria-controls={`rules-${item.id}`} tabindex={tab === item.id ? 0 : -1} class:active={tab === item.id} onclick={() => selectTab(item.id)}><UiIcon name={item.icon} size={17} /><span>{item.label()}</span></button>
    {/each}
   </div>
   <div class="tab-panels">
    <div class="tab-panel" id="rules-symbols" role="tabpanel" hidden={tab !== 'symbols'}>
     <p class="rules-intro">{t('rulesBoard')} <span class="bet-note">{t('valuesAtBet', { bet: format(bet) })}</span></p>
     <div class="special-cards">
      <article class="special-card" onpointerenter={() => shown = 'wild'} onpointerleave={() => shown = ''}><div class="symbol-frame"><ReelSymbol symbol="wild" {world} winning={shown === 'wild' && !reduced} /></div><div><h3>{worldLabels[world].wild}</h3><p>{t('wildCard')}</p></div></article>
      <article class="special-card" onpointerenter={() => shown = 'scatter'} onpointerleave={() => shown = ''}><div class="symbol-frame"><ReelSymbol symbol="scatter" {world} winning={shown === 'scatter' && !reduced} /></div><div><h3>{worldLabels[world].scatter}</h3><p>{t('scatterCard')}</p></div></article>
     </div>
     <!-- Laid out as cards; the roles keep it a table for screen readers. -->
     <!-- svelte-ignore a11y_no_redundant_roles -->
     <table class="paytable" class:long={longestPay > 9} role="table" style:--pay-chars={longestPay}><thead class="visually-hidden" role="rowgroup"><tr role="row"><th role="columnheader">{t('symbol')}</th>{#each [5, 4, 3] as n (n)}<th role="columnheader">{num(n)}</th>{/each}</tr></thead><tbody role="rowgroup">
      {#each Object.entries(rules.paytable) as [id, pays] (id)}
       <tr role="row" class:high={high.includes(id)} onpointerenter={() => shown = id} onpointerleave={() => shown = ''}><th role="rowheader"><span class="symbol-frame"><ReelSymbol symbol={id as SymbolId} {world} winning={shown === id && !reduced} /></span><span class="pay-name">{worldLabels[world][id as SymbolId]}</span></th>
        {#each [...pays].reverse() as p, i (i)}<td role="cell"><span class="pay-count" aria-hidden="true">{num(5 - i)}</span><strong>{format(bet * p / 100)}</strong><small>{num(p / 100)}×</small></td>{/each}</tr>
      {/each}
     </tbody></table>
     <p class="muted">{t('paytableNote')}</p>
    </div>

    <div class="tab-panel" id="rules-features" role="tabpanel" hidden={tab !== 'features'}>
     <div class="feature-block"><span class="feature-art"><img src={giftStill(world)} alt="" draggable="false" /></span><div><h3>{t('freeSpins')}</h3><p>{t('rulesWild')}</p></div></div>
     <div class="feature-block"><span class="feature-art"><span class="symbol-frame"><ReelSymbol symbol="wild" {world} /></span></span><div><h3>{worldLabels[world].wild}</h3>
      <div class="wild-values"><span></span><b class="world-tag">Bloom</b><b class="world-tag dark">Blight</b>
       {#each wildRows as row, i (i)}<span>{row.label()}</span>{#each ['BLOOM', 'BLIGHT'] as const as w (w)}<span class="chips" dir="ltr">{#each unique(row.values(w)) as v (v)}<i>{num(v)}×</i>{/each}</span>{/each}{/each}
      </div>
      <p class="muted">{t('wildValues')}</p></div></div>
     <div class="feature-block"><span class="feature-art worlds"><i style:background-image={`url('${roomArt('BLOOM')}')`}></i><i style:background-image={`url('${roomArt('BLIGHT')}')`}></i></span><div><h3>{t('chooseWorld')}</h3><p>{t('rulesWorlds')}</p></div></div>
     <div class="feature-block"><span class="feature-art"><strong class="cap-medal" dir="ltr"><span>{num(5000)}×</span></strong></span><div><h3>{t('maxWin')}</h3><p>{t('rulesCap')}</p></div></div>
    </div>

    <div class="tab-panel" id="rules-bonus" role="tabpanel" hidden={tab !== 'bonus'}>
     <p>{t('rulesBuy')}</p>
     <div class="bonus-rows">
      {#each worldBonuses as b (b.mode)}
       <article class="bonus-row"><span class="bonus-thumb"><img src={bonusScene(world, b.variant)} alt="" draggable="false" /><BonusFigure {...bonusCast[world][b.variant as BonusVariant]} reduced /></span><div><h3>{variantName(b.variant)}</h3><p>{bonusDetail(b.variant)}</p></div><div class="bonus-price"><strong>{format(bet * b.costMultiplier)}</strong><small>{num(b.costMultiplier)}× · {t('rtpCol')} {num(b.weightedRtp * 100, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%</small></div></article>
      {/each}
     </div>
    </div>

    <div class="tab-panel" id="rules-lines" role="tabpanel" hidden={tab !== 'lines'}>
     <p>{t('rulesBoard')}</p>
     <div class="payline-map" dir="ltr">
      {#each rules.lines as line, i (i)}<svg viewBox="0 0 100 82" aria-label={`${t('line')} ${num(i + 1)}: ${line.map(r => num(r + 1)).join(', ')}`}>
       {#each line as row, r (r)}{#each [0, 1, 2, 3, 4] as c (c)}<rect class:on={c === row} x={20 + r * 15.6} y={4 + c * 15.2} width="13.4" height="13" rx="3" />{/each}{/each}
       <polyline points={line.map((row, r) => `${26.7 + r * 15.6},${10.5 + row * 15.2}`).join(' ')} /><text x="9.5" y="46" text-anchor="middle">{i + 1}</text></svg>{/each}
     </div>
    </div>

    <div class="tab-panel" id="rules-rtp" role="tabpanel" hidden={tab !== 'rtp'}>
     <table class="rtp-table"><thead><tr><th>{t('modeCol')}</th><th>{t('costCol')}</th><th>{t('rtpCol')}</th><th>{t('maxWinCol')}</th></tr></thead><tbody>
      {#each modeRows as row (row.mode)}<tr><th><span class="world-tag" class:dark={row.world === 'BLIGHT'}>{worldName(row.world)}</span> {row.label}</th><td>{num(row.cost)}×</td><td>{num(row.rtp * 100, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%</td><td>{num(row.max)}×</td></tr>{/each}
     </tbody></table>
     <p class="muted">{t('rtpNote')}</p>
    </div>

    <div class="tab-panel" id="rules-controls" role="tabpanel" hidden={tab !== 'controls'}>
     <ul class="controls-guide">
      {#each controls as c (c.key)}<li><span class="menu-token"><UiIcon name={c.icon} size={20} /></span><span>{t(c.key, buttonNames())}</span></li>{/each}
     </ul>
    </div>
    <footer class="rules-foot"><strong>{t('disclaimerTitle')}</strong><p class="disclaimer">{t('disclaimer')}</p></footer>
   </div>
  {/if}
 </section>
</div>
