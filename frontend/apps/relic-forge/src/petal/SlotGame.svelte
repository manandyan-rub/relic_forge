<script lang="ts">
 import { tr, t, locale } from './i18n';
 import UiIcon from './UiIcon.svelte';
 import { onMount, untrack } from 'svelte';
 import { stateBet, stateConfig } from 'state-shared';
 import { API_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
 import { formatCurrency, currencyStep } from '../game/currency';
 import { Tween } from 'svelte/motion';
 import { cubicOut } from 'svelte/easing';
 import { initialBoard, betLevels as developmentBets } from './config';
 import { needsFullRoom, roomArt } from './room';
 import { available, demo, replay, play, record, settle, validateWallet, bonusUnavailableReason } from './rgs';
 import { bonusConfig, isBonusMode, modeCost, modeWorld, variantTitle } from './bonus';
 import type { World, Wild, Reaction, Round, BookEvent, Mode, PurchaseQuote, PurchaseReceiptData, BonusVariant, LineWin } from './types';
 import WorldSelection from './WorldSelection.svelte';
 import CharacterStage from './CharacterStage.svelte';
 import RoomFx from './RoomFx.svelte';
 import ReelGrid from './ReelGrid.svelte';
 import FreeSpinsPresentation from './FreeSpinsPresentation.svelte';
 import FreeSpinsAward from './FreeSpinsAward.svelte';
 import { preloadGift } from './gift';
 import { preloadCheerers, releaseCheerers } from './figures';
 import PurchaseReceipt from './PurchaseReceipt.svelte';
 import WinPresentation from './WinPresentation.svelte';
 import WinPlaque from './WinPlaque.svelte';
 import BigWinCountUp from './BigWinCountUp.svelte';
 import { createSoundtrack } from './soundtrack';
 import { frameUrl, loadLater } from './preload';
 import BetControls from './BetControls.svelte';
 import BonusSign from './BonusSign.svelte';
 import GameSettings from './GameSettings.svelte';
 import BonusBuy from './BonusBuy.svelte';
 import AutoPlayConfirm from './AutoPlayConfirm.svelte';

 let world = $state<World>('BLOOM');
 let board = $state(initialBoard());
 let wilds = $state<Wild[]>([]);
 let busy = $state(true), moving = $state(false), feature = $state(false);
 let freeSpins = $state(0), freeSpinNumber = $state(0), win = $state(0);
 let awardedFreeSpins = $state(0);
 let finishFreeSpinsAward: (()=>void) | undefined;
 let startFreeSpinsAward: (()=>void) | undefined;
 let reaction = $state<Reaction>('idle');
 let error = $state(''), blocked = $state(false), replayDone = $state(false);
 let replayRound = $state.raw<Round | null>(null);
 let replayCost = $state(0), replayMultiplier = $state(1);
 let winningLines = $state<LineWin[]>([]), activeWin = $state(0), lineStake = $state(1);
 let presentingLines = $state(false);
 let showWinningLines = $state(false);
 let finishLines: (()=>void) | undefined;
 let suppressLineClick = false;
 let soundedLines: number[] = [];
 const selectedWin = $derived(winningLines[activeWin]);
 const highlights = $derived(showWinningLines ? selectedWin?.positions.map(p=>`${p.reel}:${p.row}`) ?? [] : []);
 const winCells = $derived(showWinningLines ? [...new Set(winningLines.flatMap(w=>w.positions.map(p=>`${p.reel}:${p.row}`)))] : []);
 const lineDetail = $derived(showWinningLines && selectedWin ? `Line ${selectedWin.meta.lineIndex} · ${money(lineStake*selectedWin.meta.winWithoutMult/100)} × ${selectedWin.meta.lineMultiplier} = ${money(lineStake*selectedWin.win/100)}${selectedWin.win<selectedWin.uncappedWin?tr(' · capped'):''}` : '');
 /** One note per line, a step higher each time; a line sounds once however often it is shown. */
 function playLineCue(index: number, big = false) {
  if (!winningLines[index] || soundedLines.includes(index)) return;
  soundedLines.push(index);
  audio.line(index, winningLines.length, big);
 }
 $effect(()=>{
  const count=winningLines.length;
  if(count<2 || moving || presentingLines || !showWinningLines) return;
  const timer=setInterval(()=>{
   const next=(activeWin+1)%count;
   activeWin=next;
   playLineCue(next, false);
  },LINE_CYCLE_MS);
  return ()=>clearInterval(timer);
 });
 let turbo = $state(false), reduced = $state(false);
 // Music and effects have their own switches in Settings; the speaker in the header turns off
 // whatever is on, and brings the same back.
 let sound = $state(true), music = $state(true);
 let unmuted = { sound: true, music: true };
 const audible = $derived(sound || music);
 function toggleSpeaker() {
  if(audible){unmuted={sound,music};sound=false;music=false;}
  else {sound=unmuted.sound;music=unmuted.music;}
 }
 const audio = createSoundtrack();
 let auto = $state(0), sequence = 0;
 // After a round the winning lines take turns, and the world's bird crosses each one. Before a big
 // win every line flashes once in a quick run of rising notes, faster the more lines there are, so
 // the count starts within about two seconds.
 const LINE_CYCLE_MS = 1300;
 const lineStep = $derived(Math.round(Math.max(115, Math.min(520, 1900 / Math.max(1, winningLines.length)))));
 const BIRD_MS = 460;
 // Fast play moves on before a crossing could finish, so it keeps the plain line.
 const bird = $derived(!presentingLines && !(turbo && busy && (feature || auto>0)));
 let confirmAuto = $state(false);
 let panel = $state<'rules' | 'settings' | 'bonus' | null>(null);
 let receipt = $state<PurchaseReceiptData|null>(null);
 let reelGrid: { settle: () => Promise<void>; hurry: () => void } | undefined;
 let quick = $state(false);
 // Fixed design stage, scaled to fit: the game never scrolls at any window size.
 let viewW = $state(1280), viewH = $state(720);
 // Goes to the full painting when the window grows, and only once that has loaded.
 let fullRoom = $state(needsFullRoom());
 $effect(()=>{
  void viewW;void viewH;
  if(fullRoom||!needsFullRoom())return;
  const picture=new Image();picture.onload=()=>{fullRoom=true;};picture.src=roomArt(world,true);
  return()=>{picture.onload=null;};
 });
 const portrait = $derived(viewW / viewH < 0.9);
 // Stake popout S (400×225) and similar tiny frames: reels + bet bar only.
 const mini = $derived(!portrait && viewH < 280);
 // Short phones (e.g. 320×568) give the board every spare pixel instead of the character.
 const shortPortrait = $derived(portrait && 540 * viewH / viewW < 1000);
 // Phone landscape: header controls move into the side columns so the reels get the full height.
 const shortLandscape = $derived(!portrait && !mini && viewH < 520);
 // Near-square windows (tablet, small desktop window): stack the win panel under full-width reels.
 const squarish = $derived(!portrait && !mini && !shortLandscape && viewW / viewH < 1.45);
 // Wide layouts hang the Bonus Buy sign beside the reels; the others keep it in the bet bar.
 const signLayout = $derived(!portrait && !mini && !squarish);
 const stageW = $derived(mini ? Math.round(Math.min(1000, Math.max(860, 405 * viewW / viewH))) : portrait ? 540 : Math.round(Math.min(1720, Math.max(1280, 720 * viewW / viewH))));
 const stageH = $derived(mini ? 405 : portrait ? Math.round(Math.min(1180, Math.max(960, 540 * viewH / viewW))) : Math.round(Math.min(860, Math.max(720, 1280 * viewH / viewW))));
 const stageScale = $derived(Math.min(viewW / stageW, viewH / stageH));
 let mounted = false;
 let elapsed = $state(0), netPosition = $state(0);
 let countedWin = $state<number | null>(null), countedMultiplier = $state(0);
 let finishBigWin: (() => void) | undefined;
 // Single source of truth for the feature total: the round's running total win (setTotalWin)
 // minus whatever the base spin had already won when the feature started.
 let featureBase = $state(0);
 const featureWin = $derived(Math.max(0, win - featureBase));
 let summaryShown = false;
 let summaryWin = $state<number | null>(null), summaryMultiplier = $state(0);
 let finishSummary: (() => void) | undefined;
 const abort = new AbortController();
 const betLevels = $derived(demo() ? developmentBets : stateConfig.betAmountOptions.filter(b => Number.isFinite(b) && b>0));
 const bet = $derived(stateBet.betAmount);
 const locked = $derived(busy || auto>0 || blocked || replay() || replayDone || !!panel || confirmAuto);
 const validBet = $derived(Number.isFinite(bet) && bet>0 && (betLevels.length ? betLevels.includes(bet) : stateConfig.minBet>0 && stateConfig.stepBet>0 && bet>=stateConfig.minBet && bet<=stateConfig.maxBet && Math.abs(bet/stateConfig.stepBet-Math.round(bet/stateConfig.stepBet))<1e-9));
 const canSpin = $derived(!locked && available(world) && validBet && stateBet.balanceAmount >= bet);
 // Shown instead of sending a wager the balance cannot cover (no /wallet/play leaves the browser).
 const lowBalance = $derived(!busy && !replay() && !replayDone && validBet && stateBet.balanceAmount < bet);
 const stoppable = $derived(busy && !quick && !blocked && !replay() && (moving || reaction==='spin') && countedWin===null && summaryWin===null && awardedFreeSpins===0);
 const canOpenBonus = $derived(!locked && validBet && !stateConfig.jurisdiction?.disabledBuyFeature);
 function money(n: number) { return formatCurrency(n,stateBet.currency || 'USD'); }
 // Wins count up to each new authoritative total, so multi-win rounds update incrementally.
 const winTween = new Tween(0,{duration:420,easing:cubicOut});
 $effect(()=>{const target=win;winTween.set(target,{duration:reduced||target<=winTween.target?0:presentingLines?Math.min(110,lineStep*.8):Math.min(900,(turbo?180:420)+60*Math.log10(1+target/Math.max(bet,1e-9)))});});
 // The stamp over the reels for wins below the big-win screen.
 let plaque = $state<{amount:number;ratio:number;id:number}|null>(null), plaqueId = 0;
 let plaqueTimer: ReturnType<typeof setTimeout> | undefined;
 function stampWin(amount: number, stake: number) {
  if(reduced||!(amount>0))return;
  clearTimeout(plaqueTimer);plaque={amount,ratio:amount/stake,id:++plaqueId};
  plaqueTimer=setTimeout(()=>{plaque=null;},turbo?900:1500);
 }
 function clearStamp(){clearTimeout(plaqueTimer);plaque=null;}
 const shownWin = $derived(winTween.current===win?win:Math.floor(winTween.current/currencyStep(stateBet.currency))*currencyStep(stateBet.currency));
 const shownFeatureWin = $derived(Math.max(0, shownWin - featureBase));
 // Page-relative, like every other picture, so an uploaded build finds them at any path.
 const frameArt = (part: string) => `url('${frameUrl(world,part)}')`;
 const wait = (ms: number, actual = false) => new Promise<void>(resolve => {
  if (!mounted) return resolve();
  const done = () => { clearTimeout(timer); abort.signal.removeEventListener('abort',done); resolve(); };
  const timer = setTimeout(done,actual ? ms : reduced ? 0 : turbo ? Math.min(120,ms*.22) : ms);
  abort.signal.addEventListener('abort',done,{once:true});
 });
 function presentFreeSpinsAward(count: number) {
  if(!mounted)return Promise.resolve();
  awardedFreeSpins=count;
  return new Promise<void>(resolve=>{
   let finished=false;
   let timer: ReturnType<typeof setTimeout> | undefined;
   const done=(ringOut=false)=>{
    if(finished)return;finished=true;
    clearTimeout(timer);abort.signal.removeEventListener('abort',stop);
    audio.awardDone(!ringOut);
    finishFreeSpinsAward=undefined;startFreeSpinsAward=undefined;awardedFreeSpins=0;resolve();
   };
   const stop=()=>done();
   // A beat to read the count, then the spins; the chime rings out over the first one.
   // Reduced motion shows everything at once and keeps its reading time.
   startFreeSpinsAward=()=>{if(!finished&&timer===undefined)timer=setTimeout(()=>done(true),reduced?2200:1100);};
   finishFreeSpinsAward=stop;abort.signal.addEventListener('abort',stop,{once:true});
  });
 }
 function reelStopped(reel: number, column: string[]) {
  audio.reelStop(reel,quick||turbo);
  if(column.includes('scatter'))audio.scatter(board.slice(0,reel+1).flat().filter(x=>x==='scatter').length);
 }
 let suspenseSteps = 0;
 // Pressing Spin (or Space) again while reels turn lands them immediately on the same result.
 function stopReels() {
  if(!busy || quick)return;
  quick=true;audio.click();reelGrid?.hurry();
 }
 function presentBigWin(total: number, stake: number) {
  if(!mounted)return Promise.resolve();
  showWinningLines=false;countedWin=total;countedMultiplier=total/stake;
  return new Promise<void>(resolve=>{
   let finished=false;
   const done=()=>{
    if(finished)return;finished=true;
    abort.signal.removeEventListener('abort',done);
    finishBigWin=undefined;countedWin=null;releaseCheerers();resolve();
   };
   finishBigWin=done;abort.signal.addEventListener('abort',done,{once:true});
  });
 }
 function presentFeatureSummary(total: number, stake: number) {
  if(!mounted)return Promise.resolve();
  showWinningLines=false;summaryWin=total;summaryMultiplier=total/stake;
  return new Promise<void>(resolve=>{
   let finished=false;
   const done=()=>{
    if(finished)return;finished=true;
    abort.signal.removeEventListener('abort',done);
    finishSummary=undefined;summaryWin=null;releaseCheerers();resolve();
   };
   finishSummary=done;abort.signal.addEventListener('abort',done,{once:true});
  });
 }
 /** `from` is what the round had won before these lines; the win meter climbs line by line. */
 function presentWinningLines(from: number, total: number) {
  if(!mounted || !showWinningLines || !winningLines.length || reduced) {win=total;return Promise.resolve();}
  presentingLines=true;activeWin=0;
  const count=winningLines.length, step=lineStep;
  let running=from;
  const countLine=(index: number)=>{
   running+=lineStake*winningLines[index].win/100;
   win=index+1>=count?total:Math.min(total,running);
   playLineCue(index,true);
  };
  countLine(0);
  return new Promise<void>(resolve=>{
   let timer: ReturnType<typeof setTimeout>;
   const done=()=>{clearTimeout(timer);abort.signal.removeEventListener('abort',done);finishLines=undefined;presentingLines=false;showWinningLines=false;win=total;resolve();};
   const next=()=>{
    if(activeWin+1>=count)return done();
    activeWin++;countLine(activeWin);
    // A breath on the last line before the count takes over.
    timer=setTimeout(next,activeWin+1===count&&!turbo?step+320:step);
   };
   timer=setTimeout(next,count===1&&!turbo?step+320:step);
   finishLines=done;abort.signal.addEventListener('abort',done,{once:true});
  });
 }
 function dismissWinningLines() {
  if(!showWinningLines && !presentingLines)return false;
  showWinningLines=false;finishLines?.();return true;
 }
 function skipLinePointer(event: PointerEvent) {
  // A fresh gesture must not inherit suppression from a cancelled earlier tap.
  suppressLineClick=false;
  // Only the blocking big-win line review swallows a tap; idle line cycling never
  // costs the player an extra click before the next spin.
  if(!presentingLines){
   // Idle line cycling: a tap on empty scenery clears it; controls work on the first tap.
   if(showWinningLines && !(event.target as Element)?.closest?.('button,input,select,summary,a,[role="option"],dialog'))dismissWinningLines();
   return;
  }
  if(!dismissWinningLines())return;
  event.preventDefault();event.stopImmediatePropagation();suppressLineClick=true;
 }
 function skipLineClick(event: MouseEvent) {
  if(!suppressLineClick && !(presentingLines && dismissWinningLines()))return;
  suppressLineClick=false;event.preventDefault();event.stopImmediatePropagation();
 }
 function cancelLinePointer() {suppressLineClick=false;}
 function fail(e: unknown) { audio.reelsDown();audio.silence();finishBigWin?.();finishSummary?.();finishFreeSpinsAward?.();error=e instanceof Error?tr(e.message):tr('The round could not be presented safely.'); blocked=true;busy=false;moving=false;auto=0; }
 function choose(next: World) { if (locked || !available(next)) return; world=next;stateBet.activeBetModeKey=next;board=initialBoard();wilds=[];win=0;receipt=null;winningLines=[];activeWin=0;showWinningLines=false;reaction='idle'; }
 function change(n: number) { if (locked) return; const i=betLevels.indexOf(bet); setBet(betLevels[Math.max(0,Math.min(betLevels.length-1,i+n))] ?? bet); }
 function setBet(next: number) { if (locked || !betLevels.includes(next) || next===bet) return; audio.bet(next>bet); stateBet.betAmount=next; }
 async function showEvent(e: BookEvent, stake: number, animate: boolean) {
  const amount=(v=0) => stake*v/100;
  if(e.type==='reveal') {
   reaction='spin';moving=true;
   if(animate){suspenseSteps=0;audio.spin(turbo);}
   if (!feature) wilds=[];
   winningLines=[];activeWin=0;showWinningLines=false;clearStamp();
   if(animate&&!reduced){const end=Date.now()+(feature?150:180)*(turbo?.3:1);while(mounted&&!quick&&Date.now()<end)await wait(25,true);}
   if(!mounted) return;
   board=e.board!;moving=false;
   // Free Spins are coming: fetch the gift opening while the reels stop.
   if(animate&&!reduced&&board.flat().filter(s=>s==='scatter').length>=3)preloadGift(world);
   if(animate) await reelGrid?.settle();
   quick=false;
   audio.reelsDown();
   if(!mounted) return;
   reaction=board.flat().filter(s=>s==='scatter').length>=2?'anticipation':'idle';
  } else if(e.type==='expandWilds') {
   reaction='wild'; if(animate) {audio.wild();await wait(200);}
   wilds=[...wilds.filter(w=>!e.wilds!.some(n=>(n.reels??[n.reel]).some(r=>(w.reels??[w.reel]).includes(r)))),...e.wilds!]; if(animate)await wait(460);
  } else if(e.type==='stickyWildState') wilds=e.wilds!;
  else if(e.type==='winInfo') {
   winningLines=e.wins??[];activeWin=0;lineStake=stake;soundedLines=[];showWinningLines=winningLines.length>0;
   if(animate && winningLines.length>0) playLineCue(0, false);
  } else if(e.type==='setTotalWin') {
   const before=win,total=amount(e.amount);
   if(total/stake>=20 && !feature && animate){await presentWinningLines(before,total);if(!mounted)return;}
   win=total;
   if(e.amount!>0){reaction=win/stake>=20?'big':'win';if(animate){
    if(reaction!=='big'||feature)stampWin(total-before,stake);
    if(reaction!=='big'||reduced||feature)audio.win((total-before)/stake);
    // Free Spins and autoplay move on by themselves: hold until the bird has crossed and burst.
    await wait(showWinningLines&&bird&&(feature||auto>0)?900:220);
   }}
  } else if(e.type==='freeSpinTrigger'||e.type==='bonusStart') {
   const count=e.totalFs!;
   if(e.type==='freeSpinTrigger'&&animate){
    // Let the three Scatters be seen before the gift covers the reels.
    winningLines=[];activeWin=0;showWinningLines=false;
    await wait(turbo?500:1000,true);if(!mounted)return;
   }
   featureBase=win;feature=true;freeSpins=count;freeSpinNumber=0;wilds=[];
   winningLines=[];activeWin=0;showWinningLines=false;
   reaction='intro';
   if(animate)await presentFreeSpinsAward(count);
  }
  else if(e.type==='updateFreeSpin') {freeSpinNumber=e.amount!;freeSpins=11-freeSpinNumber;}
  else if(e.type==='freeSpinEnd') {
   // The feature total always comes from the running total win (setTotalWin); the adapter has
   // already checked that this event's amount equals it.
   freeSpins=0;reaction='ending';
   if(animate){preloadCheerers(world,true,reduced);await wait(500);if(!mounted)return;await presentFeatureSummary(featureWin,stake);summaryShown=true;}
   feature=false;
  }
  else if(e.type==='wincap') {reaction='big';}
  else if(e.type==='finalWin') {
   win=amount(e.amount);freeSpins=0;
   // A feature round already celebrated its total on the summary screen.
   if(animate && !summaryShown && win/stake>=20)await presentBigWin(win,stake);
  }
 }
 async function consume(round: Round, stake: number, recovering=false, expectedMode?:Mode) {
  const decoded=validateWallet(round,stake);
  if(!recovering && decoded.world!==world) throw new Error(tr('Server world does not match the selected wager. Reload to recover.'));
  if(expectedMode && decoded.mode!==expectedMode)throw new Error(tr('Server mode does not match this purchase. Reload to recover.'));
  if(expectedMode && decoded.costMultiplier!==modeCost(expectedMode))throw new Error(tr('Server purchase price does not match the confirmed cost. Reload to recover.'));
  world=decoded.world; stateBet.activeBetModeKey=decoded.mode;
  const receiptCurrency=stateBet.currency||'USD';
  receipt=isBonusMode(decoded.mode)?{world,bonus:variantTitle(bonusConfig[decoded.mode].variant as BonusVariant),multiplier:decoded.costMultiplier,currency:receiptCurrency,baseBet:formatCurrency(stake,receiptCurrency),paid:formatCurrency(stake*decoded.costMultiplier,receiptCurrency),win:null}:null;
  const cursor=round.event==null?-1:Number(round.event);
  if(!Number.isInteger(cursor) || cursor < -1 || cursor>=decoded.events.length)throw new Error(tr('Invalid recovery cursor. Reload to recover this round.'));
  feature=false;freeSpinNumber=0;wilds=[];win=0;featureBase=0;summaryShown=false;
  // The result is known from here on: when it ends on the big-win or feature-total screen, its
  // characters load while the reels still turn.
  const hasFeature=decoded.events.some(e=>e.type==='freeSpinTrigger'||e.type==='bonusStart');
  if(hasFeature||decoded.events.some(e=>e.type==='finalWin'&&e.amount!>=2000))preloadCheerers(world,!hasFeature,reduced);
  for(const e of decoded.events) {
   if(!mounted) return;
   const skip=recovering&&!replay()&&e.index<=cursor;
   await showEvent(e,stake,!skip);
   if(!mounted)return;
   if(!skip)await record(round,e.index);
  }
  if(!mounted)return;
  await settle(round);
  if(isBonusMode(decoded.mode)&&receipt)receipt={...receipt,win:formatCurrency(win,receipt.currency)};
  if(replay())replayDone=true;
 }
 async function run(mode:Mode=world) {
  const cost=modeCost(mode), purchaseMode=isBonusMode(mode);
  if(busy||blocked||replay()||replayDone||modeWorld(mode)!==world||!validBet||stateBet.balanceAmount<bet*cost)return false;
  if(purchaseMode ? (auto>0||Boolean(bonusUnavailableReason(mode))) : !available(world))return false;
  busy=true;quick=false;error='';win=0;featureBase=0;winningLines=[];activeWin=0;showWinningLines=false;reaction='spin';moving=true;
  const stake=bet, started=Date.now();
  try {
   const round=await play(mode,stake,sequence++);
   validateWallet(round,stake);
   if(demo())stateBet.balanceAmount-=stake*cost;
   await consume(round,stake,false,mode);
   if(!mounted)return false;
   if(demo())stateBet.balanceAmount+=win;
   netPosition+=win-stake*cost;
   const minimum=Number(stateConfig.jurisdiction?.minimumRoundDuration)||0;
   const delay=minimum-(Date.now()-started);
   if(delay>0)await wait(delay,true);
   return true;
  }catch(e){fail(e);return false;}
  finally{if(mounted){busy=false;moving=false;quick=false;reaction='idle';}}
 }
 async function spin(){if(canSpin)await run();else if(stoppable)stopReels();}
 async function startReplay(){
  if(!replayRound||busy||blocked)return;
  busy=true;replayDone=false;error='';win=0;reaction='spin';moving=true;
  try { await consume(replayRound,Number(replayRound.amount)/API_AMOUNT_MULTIPLIER); }
  catch(e){fail(e);}
  finally { if(mounted){busy=false;moving=false;reaction='idle';} }
 }
 async function purchase(quote:PurchaseQuote){
  if(panel!=='bonus'||busy||blocked||auto>0||!validBet||quote.world!==world||quote.stake!==bet||quote.currency!==stateBet.currency||quote.costMultiplier!==modeCost(quote.mode)||quote.total!==bet*modeCost(quote.mode)||stateBet.balanceAmount<quote.total||bonusUnavailableReason(quote.mode))return;
  panel=null;audio.buy();
  await run(quote.mode);
 }
 async function toggleAuto(){
  if(auto){auto=0;return;}
  if(!canSpin||stateConfig.jurisdiction?.disabledAutoplay)return;
  confirmAuto=true;
 }
 async function startAuto(){
  confirmAuto=false;
  if(auto||!canSpin||stateConfig.jurisdiction?.disabledAutoplay)return;
  auto=10;
  while(mounted&&auto>0&&!stateConfig.jurisdiction?.disabledAutoplay){
   const ok=await run();if(!ok)break;auto=Math.max(0,auto-1);if(auto)await wait(400);
  }
  auto=0;
 }
 /** Every other button ticks; these have a sound of their own. */
 function clickSound(e: MouseEvent){
  const control=(e.target as Element)?.closest?.('button,input[type="checkbox"]');
  if(!control||control.matches('.spin-button,.bet-step,.bet-menu button,.bonus-buy-button,.modal-close,.bonus-purchase,.count-continue,[data-opens]'))return;
  audio.click();
 }
 function keydown(e: KeyboardEvent){
  if(e.defaultPrevented)return;
  if((e.key==='Escape'||(e.code==='Space'&&presentingLines))&&dismissWinningLines()){e.preventDefault();e.stopImmediatePropagation();return;}
  if(e.key==='Escape'){if(panel!=='bonus')panel=null;auto=0;return;}
  if(e.code==='Space'&&!stateConfig.jurisdiction?.disabledSpacebar&&(barButton(e.target)||!['INPUT','BUTTON','SELECT','TEXTAREA'].includes((e.target as HTMLElement)?.tagName))){e.preventDefault();if(e.repeat)return;if(stoppable)stopReels();else void spin();}
 }
 // Space always spins, even right after a click left focus on Turbo, Auto, -/+ or Bonus Buy;
 // only the bet-level list keeps Space for picking a level.
 function barButton(target: EventTarget|null){
  return target instanceof HTMLButtonElement&&!!target.closest('.bet-controls, .bonus-sign')&&!target.closest('.bet-menu, dialog');
 }
 function keyup(e: KeyboardEvent){
  // A focused button would otherwise "click" itself when Space is released.
  if(e.code==='Space'&&!stateConfig.jurisdiction?.disabledSpacebar&&barButton(e.target))e.preventDefault();
 }
 onMount(()=>{
  mounted=true;
  const fit=()=>{viewW=Math.max(1,window.innerWidth);viewH=Math.max(1,window.innerHeight);};fit();
  window.addEventListener('resize',fit);window.visualViewport?.addEventListener('resize',fit);
  window.addEventListener('pointerdown',skipLinePointer,true);
  window.addEventListener('click',skipLineClick,true);
  window.addEventListener('pointercancel',cancelLinePointer,true);
  const wake=()=>audio.unlock();
  const gestures=['pointerdown','pointerup','touchend','click','keydown'] as const;
  for(const type of gestures)window.addEventListener(type,wake,true);
  window.addEventListener('click',clickSound,true);
  const media=matchMedia('(prefers-reduced-motion: reduce)');reduced=media.matches;
  const motion=()=>{reduced=media.matches;};media.addEventListener('change',motion);
  const timer=setInterval(()=>elapsed++,1000);
  // Local demo only: ?currency= lets currency/social display be checked without a session.
  if(demo()){const code=new URL(location.href).searchParams.get('currency')?.toUpperCase();stateBet.balanceAmount=1000;stateBet.betAmount=1;stateBet.currency=code&&/^[A-Z]{2,5}$/.test(code)?code:'USD';}
  world=available('BLOOM')?'BLOOM':'BLIGHT';stateBet.activeBetModeKey=world;audio.preload(world);
  const stopLoading=loadLater(world);
  const resume=stateBet.betToResume;
  if(resume?.state){
   const round=resume as Round;
   const stake=Number(round.amount)/API_AMOUNT_MULTIPLIER;
   if(replay()){
    try { const decoded=validateWallet(round,stake);world=decoded.world;replayCost=stake*decoded.costMultiplier;replayMultiplier=decoded.costMultiplier;replayRound=$state.snapshot(round) as Round;busy=false; }
    catch(e){fail(e);}
   }else void consume(round,stake,true).then(()=>{if(mounted){stateBet.betToResume=null;busy=false;reaction='idle';}}).catch(fail);
  }else{busy=false;if(replay()){blocked=true;error=tr('This replay has no authoritative round.');}}
  return()=>{mounted=false;auto=0;abort.abort();stopLoading();clearTimeout(plaqueTimer);window.removeEventListener('resize',fit);window.visualViewport?.removeEventListener('resize',fit);clearInterval(timer);media.removeEventListener('change',motion);for(const type of gestures)window.removeEventListener(type,wake,true);window.removeEventListener('click',clickSound,true);window.removeEventListener('pointerdown',skipLinePointer,true);window.removeEventListener('click',skipLineClick,true);window.removeEventListener('pointercancel',cancelLinePointer,true);audio.dispose();};
 });
 $effect(()=>audio.setEffects(sound));
 $effect(()=>audio.setMusic(music));
 // The faster Free Spins music takes over when the gift screen closes, and hands back after the total.
 $effect(()=>audio.scene(world,feature&&awardedFreeSpins===0));
 let panelWasOpen = false;
 $effect(()=>{const open=!!panel||confirmAuto;if(open!==panelWasOpen){panelWasOpen=open;if(open||!busy)untrack(()=>audio.panel(open));}});
 $effect(()=>{if(panel==='bonus'&&!reduced)preloadGift(world);});
 $effect(()=>{if(stateConfig.jurisdiction?.disabledAutoplay)auto=0;if(stateConfig.jurisdiction?.disabledTurbo)turbo=false;if(stateConfig.jurisdiction?.disabledBuyFeature&&panel==='bonus')panel=null;});
</script>

<svelte:window onkeydown={keydown} onkeyup={keyup}/>
<main class="petal-world" class:blight={world==='BLIGHT'} class:in-feature={feature} class:reduced class:portrait class:short-portrait={shortPortrait} class:short-landscape={shortLandscape} class:mini class:squarish class:with-sign={signLayout} data-world={world} data-busy={busy} data-presenting-lines={presentingLines} style:--scene={`url('${roomArt(world,fullRoom)}')`} style:--cabinet={frameArt('cabinet')} style:--corner={frameArt('corner')} style:--reels={frameArt('reels')} style:--card-frame={frameArt('tile-frame')} style:--spin-art={frameArt('spin')} style:--stop-art={frameArt('stop')} style:--knob-art={frameArt('knob')} style:--knob-on-art={frameArt('knob-on')} style:--wild-tile={frameArt('wild-tile')}>
 <div class="scene-art"><RoomFx {world} src={roomArt(world,fullRoom)} {reduced}/></div><div class="scene-shade"></div>
 {#if feature}<div class="feature-light" aria-hidden="true"></div>{/if}
 {#if feature && !reduced}<div class="feature-particles" aria-hidden="true">{#each Array.from({length:30},(_,i)=>i) as i (i)}<span style:--i={i}></span>{/each}</div>{/if}
 <svg class="svg-defs" aria-hidden="true" focusable="false"><defs>
  <filter id="ink-wobble" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.08" numOctaves="2" seed="5"/><feDisplacementMap in="SourceGraphic" scale="1.1" xChannelSelector="R" yChannelSelector="G"/></filter>
  <filter id="ink-wobble-strong" x="-5%" y="-20%" width="110%" height="140%"><feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="9"/><feDisplacementMap in="SourceGraphic" scale="1.8" xChannelSelector="R" yChannelSelector="G"/></filter>
 </defs></svg>
 <div class="stage" style:width={`${stageW}px`} style:height={`${stageH}px`} style:--stage-scale={stageScale} style:--stage-h-px={`${stageH}px`} style:--stage-w-px={`${stageW}px`}>
 <header class="petal-header">
  <div class="title-lockup"><div><h1 class="logo-title" style:--logo="url('./art/brand/logo-the-last-petal.webp?v=1')"><span class="visually-hidden">{tr("The Last Petal")}</span></h1></div></div>
  <WorldSelection {world} {locked} {available} select={choose}/>
  <div class="header-tools">
   <button data-opens onclick={()=>panel='rules'} aria-label={tr("Open game rules")}><UiIcon name="help" size={21}/></button>
   <button data-opens onclick={()=>panel='settings'} aria-label={tr("Open settings")}><UiIcon name="settings" size={20}/></button>
   <button onclick={toggleSpeaker} aria-label={`${t('music')}, ${t('sound')}`} aria-pressed={audible}><UiIcon name={audible?'sound':'mute'} size={21}/></button>
  </div>
 </header>
 <section class="game-scene">
  <CharacterStage {world} {reaction} {feature} {reduced}/>
  <div class="slot-stage">
   <div class="board-wrap" class:telling={!!lineDetail}><ReelGrid bind:this={reelGrid} {turbo} {quick} {board} {world} spinning={moving} {wilds} sticky={feature} {highlights} {winCells} {bird} birdMs={BIRD_MS} spin={freeSpinNumber} line={showWinningLines ? selectedWin : undefined} {reduced} onreelstop={reelStopped} onanticipate={()=>audio.suspense(suspenseSteps++)}/>
    {#if plaque}<WinPlaque {world} amount={plaque.amount} ratio={plaque.ratio} id={plaque.id} format={money}/>{/if}
    <div class="line-detail" aria-live="polite" title={lineDetail}>{lineDetail}</div></div>
  </div>
  <aside class="under-reels info-rail" class:in-feature={feature}>
   <FreeSpinsPresentation active={feature} current={freeSpinNumber} remaining={freeSpins} total={money(shownFeatureWin)} size={money(featureWin).length}/>
   <WinPresentation win={money(shownWin)} size={money(win).length} label={lowBalance ? t('insufficient') : t('win')} big={win/bet>=20} warn={lowBalance}/>
   {#if signLayout && !replay()}<BonusSign {world} disabled={!canOpenBonus} open={()=>panel='bonus'}/>{/if}
   <div class="purchase-summary"><PurchaseReceipt {receipt}/></div>
  </aside>
 </section>
 {#if error}<div class="round-error" role="alert">{error}</div>{/if}
 {#if replay()}
  <footer class="replay-controls" aria-label={tr("Replay controls")}>
   <div><small>{tr("REPLAY BET")}</small><strong>{money(bet)}</strong></div>
   {#if replayMultiplier!==1}<div class="replay-multiplier"><small>{tr("PURCHASE MULTIPLIER")}</small><strong dir="ltr">{new Intl.NumberFormat(locale(),{maximumFractionDigits:2}).format(replayMultiplier)}×</strong></div>{/if}
   <div><small>{tr("TOTAL COST")}</small><strong>{money(replayCost)}</strong></div>
   <button type="button" disabled={busy||blocked||!replayRound} onclick={()=>void startReplay()} aria-label={replayDone?tr('Play replay again'):tr('Play replay')}>{busy?tr('Playing replay…'):replayDone?tr('Play Again'):tr('Play')}</button>
  </footer>
 {:else}
  <BetControls bet={money(bet)} balance={money(stateBet.balanceAmount)} balanceValue={stateBet.balanceAmount} win={money(shownWin)} winSize={money(win).length} winning={win>0 && !busy} {locked} {canSpin} {busy} {stoppable} {auto} {turbo} {canOpenBonus} openBonus={()=>panel='bonus'} showBonus={!signLayout} autoAllowed={!stateConfig.jurisdiction?.disabledAutoplay} turboAllowed={!stateConfig.jurisdiction?.disabledTurbo} {change} spin={()=>void spin()} stop={stopReels} toggleAuto={()=>void toggleAuto()} toggleTurbo={()=>turbo=!turbo} {betLevels} betValue={bet} format={money} {setBet}/>
 {/if}
 <div class="game-footnote"><span>{demo()?tr('DEVELOPMENT DEMO · FIXED SHOWCASE BOOKS'):replay()?tr('READ-ONLY REPLAY'):''}</span><span>{stateConfig.jurisdiction?.displaySessionTimer?tr(`Session ${Math.floor(elapsed/60)}:${String(elapsed%60).padStart(2,'0')}`):''}{stateConfig.jurisdiction?.displayNetPosition?tr(` · Net ${money(netPosition)}`):''}</span></div>
 </div>
 {#if awardedFreeSpins>0}<FreeSpinsAward {world} count={awardedFreeSpins} {reduced} onopen={landed=>audio.award(landed)} onreveal={()=>startFreeSpinsAward?.()} oncontinue={(stopAutoplay=false)=>{if(stopAutoplay)auto=0;finishFreeSpinsAward?.();}}/>{/if}
 {#if confirmAuto}<AutoPlayConfirm bet={money(bet)} maximum={money(bet*10)} confirm={()=>void startAuto()} close={()=>confirmAuto=false}/>{/if}
 {#if summaryWin!==null}<BigWinCountUp {world} kicker={t('freeSpins')} title={tr('Feature complete')} amount={summaryWin} multiplier={summaryMultiplier} format={money} {reduced} sound={audio.count} oncontinue={(stopAutoplay=false)=>{if(stopAutoplay)auto=0;finishSummary?.();}}/>{/if}
 {#if countedWin!==null}<BigWinCountUp {world} amount={countedWin} multiplier={countedMultiplier} format={money} {reduced} sound={audio.count} oncontinue={(stopAutoplay=false)=>{if(stopAutoplay)auto=0;finishBigWin?.();}}/>{/if}
 {#if panel==='bonus'}<BonusBuy {world} stake={bet} currency={stateBet.currency} balance={stateBet.balanceAmount} format={money} reason={bonusUnavailableReason} close={()=>panel=null} {purchase} {reduced}/>
 {:else if panel}<GameSettings {panel} {world} close={()=>panel=null} {reduced} setReduced={v=>reduced=v} {sound} setSound={v=>sound=v} {music} setMusic={v=>music=v} {bet} format={money} {turbo} turboAllowed={!stateConfig.jurisdiction?.disabledTurbo} setTurbo={v=>turbo=v}/>{/if}
</main>
