<script lang="ts">
 import { tr, t, number as num } from './i18n';
	import { onDestroy, tick, untrack } from 'svelte';
	import { SvelteMap } from 'svelte/reactivity';
	import UiIcon from './UiIcon.svelte';
	import type { SymbolId, World, Wild, LineWin } from './types';
	import WinningPayline from './WinningPayline.svelte';
	import ReelSymbol from './ReelSymbol.svelte';
	import ExpandingWild from './ExpandingWild.svelte';
	import ReelVfxCanvas from './ReelVfxCanvas.svelte';
	import PaylineBird from './PaylineBird.svelte';
	import './animations.css';
	import './wins.css';
	let {
		board,
		world,
		spinning,
		wilds,
		sticky,
		highlights,
		line,
		reduced,
		turbo = false,
		quick = false,
		winCells = [],
		bird = true,
		birdMs,
		spin = 0,
		onreelstop,
		onanticipate,
	}: {
		board: SymbolId[][];
		world: World;
		spinning: boolean;
		wilds: Wild[];
		sticky: boolean;
		highlights: string[];
		line?: LineWin;
		reduced: boolean;
		turbo?: boolean;
		quick?: boolean;
		winCells?: string[];
		/** Let the world's bird fly the counted line; birdMs is one crossing. */
		bird?: boolean;
		birdMs?: number;
		/** The Free Spin being played, for the title rail. */
		spin?: number;
		onreelstop?: (reel: number, column: SymbolId[]) => void;
		onanticipate?: () => void;
	} = $props();
	let anticipating = $state<number[]>([]);
	let thumped = $state<number[]>([]);
	let justLanded = $state(false);
	let landedTimer: ReturnType<typeof setTimeout> | undefined;
	let stopTimers: ReturnType<typeof setTimeout>[] = [];
	let thumpTimers: ReturnType<typeof setTimeout>[] = [];
	let vfx = $state<{
		burstReelStop: (reel: number, specialRows?: { row: number; kind: 'scatter' | 'wild' }[]) => void;
		burstWildExpand: (reels: number[]) => void;
		burstWinLine: (positions: { reel: number; row: number }[], big?: boolean, comet?: boolean) => void;
		setAnticipation: (reels: number[]) => void;
		clear: () => void;
	}>();
	let knownWilds = new Set<string>();
	let lastLineRef: LineWin | undefined;

	/**
	 * Reel motion. Every reel falls: symbols enter at the top and leave at the bottom.
	 * A spin has three parts: a short pull upwards, a fast roll through a long strip (streaked while
	 * it is at full speed), and a stop that drops the authoritative column in, runs a little past
	 * the line and springs back.
	 */
	let phase = $state<'idle' | 'rolling' | 'landing'>('idle');
	const SPEED = { normal: 19, turbo: 27 }; // cells per second at full speed
	const FILLERS = 11; // cells between two copies of the resting column in the rolling strip
	const LANDING_FILLERS = 3; // cells between the old column and the outcome when a reel stops
	const FIRST_STOP = 330, STOP_GAP = 150, SUSPENSE = 900; // ms
	const TURBO_FIRST_STOP = 90, TURBO_STOP_GAP = 26;
	const BRAKE = 118, SPRING = 230; // ms: last cells into the stop, then the spring back

	type Strip = { cells: SymbolId[]; outcomeAt: number; landing: boolean };
	let strips = $state<Strip[]>([]);
	let motionTurbo = $state(false);
	const tracks = new SvelteMap<number, HTMLElement>();
	// Bookkeeping for the running motion. Nothing on screen reads these, so they need no reactivity.
	/* eslint-disable svelte/prefer-svelte-reactivity */
	const ramps = new Map<number, () => void>();
	const landings = new Set<Animation>();
	const waiting = new Set<() => void>();
	const landed = new Set<number>();
	/* eslint-enable svelte/prefer-svelte-reactivity */
	let wasSpinning = false;
	let generation = 0;
	let slammed = false;
	let settlement: Promise<void> = Promise.resolve();

	// Cells that only fly past: a fixed mix of paying symbols per reel, never Wilds or Scatters.
	const PASSING: SymbolId[] = ['flower', 'keeper', 'lantern', 'book', 'traveler', 'key', 'mushroom', 'guardian'];
	const passing = (reel: number, count: number, from = 0) => Array.from({ length: count }, (_, i) => PASSING[((i + from) * 5 + reel * 3) % PASSING.length]);

	/** Rolling strip: [column, fillers, column again, one spare cell for the pull upwards]. */
	function rollingStrip(column: SymbolId[], reel: number): Strip {
		return { cells: [...column, ...passing(reel, FILLERS), ...column, column[0]], outcomeAt: -1, landing: false };
	}
	const lap = $derived(board[0].length + FILLERS); // cells in one seamless lap

	function cancelMotion() {
		generation++;
		for (const cancel of ramps.values()) cancel();
		ramps.clear();
		for (const animation of landings) animation.cancel();
		landings.clear();
		for (const release of [...waiting]) release();
		waiting.clear();
		for (const timer of stopTimers) clearTimeout(timer);
		stopTimers = [];
		for (const timer of thumpTimers) clearTimeout(timer);
		thumpTimers = [];
		anticipating = [];
		thumped = [];
		vfx?.setAnticipation([]);
	}

	/** Slam-stop: every reel still turning drops onto the same authoritative board at once. */
	export function hurry() {
		slammed = true;
		for (const release of [...waiting]) release();
		for (const animation of landings) animation.updatePlaybackRate(3.2);
	}

	// Begin at the resting symbols, then accelerate each reel into the loop.
	function reelMotion(node: HTMLElement, reel: number) {
		tracks.set(reel, node);
		const animation = node.getAnimations()[0];
		let frame = 0;
		let cancelled = false;
		if (animation && !reduced) {
			animation.pause();
			animation.currentTime = 0;
			const begins = performance.now() + (motionTurbo ? reel * 6 : 90 + reel * 42);
			const accelerate = motionTurbo ? 60 : 190;
			const advance = (now: number) => {
				if (cancelled) return;
				if (now < begins) {
					frame = requestAnimationFrame(advance);
					return;
				}
				const progress = Math.min(1, (now - begins) / accelerate);
				animation.playbackRate = Math.max(0.03, progress * progress * (3 - 2 * progress));
				if (animation.playState === 'paused') animation.play();
				if (progress > 0.62) node.dataset.fast = '1';
				if (progress < 1) frame = requestAnimationFrame(advance);
			};
			frame = requestAnimationFrame(advance);
		}
		const cancel = () => {
			cancelled = true;
			cancelAnimationFrame(frame);
		};
		ramps.set(reel, cancel);
		return {
			destroy() {
				cancel();
				if (tracks.get(reel) === node) tracks.delete(reel);
				if (ramps.get(reel) === cancel) ramps.delete(reel);
			},
		};
	}

	/** Resolves after `ms`, or at once when the player presses Stop. */
	const until = (ms: number) => new Promise<void>((resolve) => {
		if (slammed || ms <= 0) return resolve();
		const done = () => { clearTimeout(timer); waiting.delete(done); resolve(); };
		const timer = setTimeout(done, ms);
		waiting.add(done);
	});

	async function landReel(reel: number, column: SymbolId[], delay: number, run: number, slowReels: number[]) {
		await until(delay);
		if (generation !== run) return;
		const node = tracks.get(reel);
		const rolling = node?.getAnimations()[0];
		const viewport = node?.parentElement;
		// Layout pixels, not on-screen pixels: the whole stage is CSS-scaled to fit the window.
		const height = viewport?.clientHeight ?? 0;
		if (!node || !viewport || !(height > 0)) return stopped(reel, column, slowReels, run);
		ramps.get(reel)?.();
		const fast = motionTurbo || quick || slammed;
		const rate = rolling?.playState === 'running' ? rolling.playbackRate : 0;
		rolling?.pause();
		const rows = column.length;
		const cell = height / rows;
		const transform = getComputedStyle(node).transform;
		const offset = transform === 'none' ? 0 : -new DOMMatrixReadOnly(transform).m42 / cell; // cells hidden above the window
		const first = Math.max(0, Math.floor(offset + 1e-4));
		const part = Math.max(0, offset - first);
		const strip = strips[reel].cells;
		// Keep every cell that is visible now; the outcome waits above it. The spare cell on top
		// shows for a moment when the reel runs past its line.
		const visible = strip.slice(first, first + rows + 1);
		while (visible.length < rows + 1) visible.push(strip[visible.length % strip.length]);
		const between = LANDING_FILLERS + (fast ? 0 : 2);
		const cells = [...passing(reel, 1, 3), ...column, ...passing(reel, between, 5), ...visible];
		const from = 1 + rows + between + part, over = fast ? 0.1 : 0.2;
		strips[reel] = { cells, outcomeAt: 1, landing: true };
		await tick();
		if (generation !== run) return;
		const y = (cellsAbove: number) => `translate3d(0,${-cellsAbove * cell}px,0)`;
		const speed = (motionTurbo ? SPEED.turbo : SPEED.normal) * Math.max(0.55, rate || 1);
		const brakeCells = 1.15, straight = from - 1 - brakeCells;
		const straightMs = Math.max(40, (straight / speed) * 1000), brakeMs = fast ? 84 : BRAKE, springMs = fast ? 130 : SPRING, total = straightMs + brakeMs + springMs;
		const animation = node.animate(
			[
				{ transform: y(from), easing: 'linear' },
				{ transform: y(1 + brakeCells), offset: straightMs / total, easing: 'cubic-bezier(.2,.62,.45,1)' },
				{ transform: y(1 - over), offset: (straightMs + brakeMs) / total, easing: 'cubic-bezier(.35,0,.35,1)' },
				{ transform: y(1 + over * 0.28), offset: (straightMs + brakeMs + springMs * 0.6) / total, easing: 'ease-in-out' },
				{ transform: y(1) },
			],
			{ duration: total, fill: 'forwards' },
		);
		landings.add(animation);
		if (slammed) animation.updatePlaybackRate(1.6);
		// The outcome sharpens as the reel brakes.
		stopTimers.push(setTimeout(() => { delete node.dataset.fast; }, straightMs * 0.72 / animation.playbackRate));
		stopTimers.push(setTimeout(() => stopped(reel, column, slowReels, run), (straightMs + brakeMs * 0.8) / animation.playbackRate));
		await animation.finished.catch(() => undefined);
		delete node.dataset.fast;
		stopped(reel, column, slowReels, run);
	}

	/** The moment a reel hits its line: sound, dust, and the next reel's suspense. */
	function stopped(reel: number, column: SymbolId[], slowReels: number[], run: number) {
		if (generation !== run || landed.has(reel)) return;
		landed.add(reel);
		anticipating = anticipating.filter((r) => r !== reel);
		if (!reduced) {
			thumped = [...thumped.filter((r) => r !== reel), reel];
			thumpTimers.push(setTimeout(() => { thumped = thumped.filter((r) => r !== reel); }, 520));
			const specials: { row: number; kind: 'scatter' | 'wild' }[] = [];
			column.forEach((sym, row) => { if (sym === 'scatter' || sym === 'wild') specials.push({ row, kind: sym }); });
			vfx?.burstReelStop(reel, specials);
		}
		onreelstop?.(reel, column);
		const next = slowReels.find((r) => !landed.has(r));
		if (next !== undefined && !slammed && reel === next - 1) {
			anticipating = [next];
			onanticipate?.();
		}
		vfx?.setAnticipation(anticipating);
	}

	async function land(next: SymbolId[][]) {
		if (reduced || phase !== 'rolling') {
			phase = 'idle';
			return;
		}
		const run = generation;
		landed.clear();
		slammed = quick;
		const fast = motionTurbo || quick;
		// Two Scatters already showing: the remaining reels keep turning, one at a time, in the light.
		const scattersBefore = next.map((_, reel) => next.slice(0, reel).flat().filter((s) => s === 'scatter').length);
		const slowReels = fast ? [] : next.map((_, reel) => reel).filter((reel) => scattersBefore[reel] >= 2);
		let extra = 0;
		const stops = next.map((column, reel) => {
			if (slowReels.includes(reel)) extra += SUSPENSE;
			const delay = (fast ? TURBO_FIRST_STOP + reel * TURBO_STOP_GAP : FIRST_STOP + reel * STOP_GAP) + extra;
			return landReel(reel, column, delay, run, slowReels);
		});
		phase = 'landing';
		await Promise.all(stops);
		if (generation === run) {
			phase = 'idle';
			anticipating = [];
			vfx?.setAnticipation([]);
			justLanded = true;
			clearTimeout(landedTimer);
			landedTimer = setTimeout(() => (justLanded = false), 650);
		}
	}

	// The event presenter waits for the actual landing before highlighting wins.
	export async function settle() {
		await tick();
		await settlement;
	}

	$effect(() => {
		const active = spinning;
		const next = board;
		const reduce = reduced;
		untrack(() => {
			if (reduce) {
				cancelMotion();
				phase = 'idle';
			} else if (active && (!wasSpinning || phase === 'idle')) {
				cancelMotion();
				motionTurbo = turbo;
				slammed = false;
				strips = next.map((column, reel) => rollingStrip(column, reel));
				phase = 'rolling';
			} else if (!active && wasSpinning) settlement = land(next);
			wasSpinning = active;
		});
	});
	$effect(() => {
		const currentWilds = wilds;
		const reduce = reduced;
		untrack(() => {
			const nextKeys = new Set(currentWilds.map((w) => `${w.reel}:${w.multiplier}:${(w.reels ?? [w.reel]).join(',')}`));
			if (!reduce) {
				for (const w of currentWilds) {
					const k = `${w.reel}:${w.multiplier}:${(w.reels ?? [w.reel]).join(',')}`;
					if (!knownWilds.has(k)) vfx?.burstWildExpand(w.reels ?? [w.reel]);
				}
			}
			knownWilds = nextKeys;
		});
	});
	$effect(() => {
		const activeLine = !spinning && phase === 'idle' ? line : undefined;
		const reduce = reduced;
		untrack(() => {
			if (activeLine && activeLine !== lastLineRef && !reduce) {
				vfx?.burstWinLine(activeLine.positions, activeLine.win >= 2000, !bird);
			}
			lastLineRef = activeLine;
		});
	});
	onDestroy(() => { cancelMotion(); clearTimeout(landedTimer); vfx?.clear(); });
</script>

<div
	class="reel-cabinet"
 dir="ltr"
	class:reels-moving={spinning || phase !== 'idle'}
	class:just-landed={justLanded}
	class:showing-wins={winCells.length > 0 && !spinning && phase === 'idle'}
	aria-label={tr("Five reels, five rows, twenty paylines")}
>
	<div class="cabinet-top">
		<span><UiIcon name="sparkle" size={17} /></span><span
			>{#if sticky}{t('freeSpins')}{#if spin > 0}&nbsp;<b dir="ltr">{num(spin)} / {num(10)}</b>{/if}{:else}{world === 'BLOOM' ? tr('THE ENCHANTED GARDEN') : tr('THE WITHERED GARDEN')}{/if}</span
		><span><UiIcon name="sparkle" size={17} /></span>
	</div>
	<div class="reel-window">
		{#each board as column, r (r)}<div
				class="reel-column"
				class:locked={sticky && wilds.some((w) => (w.reels ?? [w.reel]).includes(r))}
				class:reel-in-motion={phase !== 'idle' && !(sticky && wilds.some((w) => (w.reels ?? [w.reel]).includes(r)))}
				class:reel-thump={thumped.includes(r)}
				class:anticipating={anticipating.includes(r)}
				style:--reel={r}
			>
				{#each column as symbol, row (row)}<div
						class="reel-cell"
						class:winning={highlights.includes(`${r}:${row}`)}
						class:win-any={winCells.includes(`${r}:${row}`)}
						style:--row={row}
					>
						<ReelSymbol {symbol} {world} winning={!reduced && phase === 'idle' && !spinning && winCells.includes(`${r}:${row}`)} phase={r * 90} />
					</div>{/each}
				{#if phase !== 'idle' && strips[r] && !(sticky && wilds.some((w) => (w.reels ?? [w.reel]).includes(r)))}
					{@const strip = strips[r]}
					<div class="reel-spin-viewport" aria-hidden="true">
						<div
							class="reel-spin-track"
							class:reel-landing-track={strip.landing}
							class:turbo={motionTurbo}
							style:block-size={`${(strip.cells.length / column.length) * 100}%`}
							style:grid-template-rows={tr(`repeat(${strip.cells.length},minmax(0,1fr))`)}
							style:--lap={`${(lap / strip.cells.length) * -100}%`}
							style:--lap-time={`${Math.round((lap / (motionTurbo ? SPEED.turbo : SPEED.normal)) * 1000)}ms`}
							style:--pull={`${(-0.16 / strip.cells.length) * 100}%`}
							use:reelMotion={r}
						>
							{#each strip.cells as symbol, row (row)}<div class="reel-spin-cell" data-outcome={strip.landing && row >= strip.outcomeAt && row < strip.outcomeAt + column.length ? row - strip.outcomeAt : undefined} style:--row={row - strip.outcomeAt}>
									<ReelSymbol {symbol} {world} blur />
								</div>{/each}
						</div>
					</div>
				{/if}
			</div>{/each}
		<div class="wild-layer">
			{#each wilds as wild (wild.reel)}<ExpandingWild {wild} {world} {sticky} {reduced} active={!spinning && phase === 'idle' && !!line && (wild.reels ?? [wild.reel]).some((r) => line!.positions.some((p) => p.reel === r))} />{/each}
		</div>
		{#if !spinning && phase === 'idle' && line}{#key line}<WinningPayline
					{line}
					{world}
					{reduced}
				/>{/key}{/if}
		<ReelVfxCanvas bind:this={vfx} {world} {reduced} />
	</div>
	<PaylineBird line={bird && !spinning && phase === 'idle' ? line : undefined} {world} {reduced} flightMs={birdMs} />
	{#each ['tl', 'tr', 'bl', 'br'] as corner (corner)}<span class="cabinet-growth {corner}" aria-hidden="true"><i></i></span>{/each}
	{#if sticky}<svg class="cabinet-lamps" aria-hidden="true"><rect class="socket" width="100%" height="100%" rx="17" /><rect class="lamp" width="100%" height="100%" rx="17" /><rect class="lamp b" width="100%" height="100%" rx="17" /></svg>{/if}
	<div class="cabinet-bottom">
		<span>{tr("20 FIXED LINES")}</span><span><UiIcon name="flower" size={17} /></span><span
			>{tr("5,000× MAX WIN")}</span
		>
	</div>
</div>
