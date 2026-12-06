<script lang="ts">
	import type { World } from './types';
	/**
	 * Animated details laid over the painted room: fireplace flames, window light and dust,
	 * lamp glow and hopping books (Bloom); candle flames, fog and embers (Blight).
	 * The inner box copies `background: center / cover` of the room image, so every effect is
	 * placed in percent of the painting and stays on its spot at any screen size.
	 */
	let { world, src, reduced = false }: { world: World; src: string; reduced?: boolean } = $props();
	const RATIO = 2560 / 1810; // room image aspect ratio

	// Book spines on the right-hand shelf of the Bloom room, in percent of the painting.
	const books = [
		{ left: 86.45, top: 19.8, w: 0.8, h: 5.55, dur: 3.2, delay: 0.2 },
		{ left: 89.95, top: 19.3, w: 0.95, h: 6.05, dur: 3.9, delay: 1.3 },
	];
	const bloomFlames = [
		{ x: 50, w: 62, h: 88, d: 1.1, s: 0 },
		{ x: 30, w: 46, h: 66, d: 0.8, s: 0.25 },
		{ x: 70, w: 44, h: 60, d: 0.9, s: 0.4 },
		{ x: 42, w: 34, h: 104, d: 0.62, s: 0.1 },
		{ x: 60, w: 30, h: 86, d: 0.7, s: 0.5 },
		{ x: 52, w: 22, h: 118, d: 0.48, s: 0.3 },
	];
	// Blight candle flames (left %, top % of the flame tip area, size scale).
	const candles = [
		{ x: 5.9, y: 54.2, s: 1 }, { x: 7.4, y: 54.6, s: 0.9 },
		{ x: 52.6, y: 56.3, s: 1.1 },
		{ x: 62.9, y: 19.6, s: 0.8 }, { x: 64.2, y: 19.4, s: 0.85 }, { x: 65.6, y: 19.7, s: 0.8 },
		{ x: 93.3, y: 86.4, s: 1 }, { x: 95.1, y: 86.1, s: 1.05 },
	];
	const n = (count: number) => Array.from({ length: count }, (_, i) => i);
	const bookSprite = (b: { left: number; top: number; w: number; h: number; dur: number; delay: number }) =>
		`left:${b.left}%;top:${b.top}%;width:${b.w}%;height:${b.h}%;` +
		`background-size:${10000 / b.w}% ${10000 / b.h}%;` +
		`background-position:${(b.left / (100 - b.w)) * 100}% ${(b.top / (100 - b.h)) * 100}%;` +
		`--dur:${b.dur}s;--delay:${b.delay}s`;
</script>

{#if !reduced}
	<div class="room-fx-frame" aria-hidden="true" style:--ratio={RATIO}>
		<div class="room-fx" data-world={world} style:--room={`url('${src}')`}>
			{#if world === 'BLOOM'}
				<!-- Fireplace -->
				<div class="hearth-light"></div>
				<div class="fire">
					<div class="fire-core"></div>
					{#each bloomFlames as f, i (i)}
						<span class="flame" style={`left:${f.x}%;width:${f.w}%;height:${f.h}%;--d:${f.d}s;--s:${f.s}s`}></span>
					{/each}
					{#each n(9) as i (i)}<i class="ember" style={`--i:${i}`}></i>{/each}
				</div>
				<!-- Window light and dust -->
				<div class="window-glow"></div>
				<div class="beams">{#each n(3) as i (i)}<span style={`--i:${i}`}></span>{/each}</div>
				<div class="motes">{#each n(16) as i (i)}<i style={`--i:${i};top:${(i * 37) % 100}%`}></i>{/each}</div>
				<!-- Table lamp -->
				<div class="lamp-glow"></div>
				<!-- Books that hop on the shelf -->
				{#each books as b, i (i)}
					<span class="book-hole" style={`left:${b.left}%;top:${b.top}%;width:${b.w}%;height:${b.h}%;--dur:${b.dur}s;--delay:${b.delay}s`}></span>
					<span class="book" style={bookSprite(b)}></span>
				{/each}
			{:else}
				{#each candles as c, i (i)}
					<div class="candle" style={`left:${c.x}%;top:${c.y}%;--s:${c.s};--i:${i}`}><span class="candle-glow"></span><span class="candle-flame"></span></div>
				{/each}
				<div class="fog fog-a"></div><div class="fog fog-b"></div>
				<div class="blight-embers">{#each n(14) as i (i)}<i style={`--i:${i}`}></i>{/each}</div>
			{/if}
		</div>
	</div>
{/if}

<style>
	.room-fx-frame {
		position: absolute;
		inset: 0;
		overflow: hidden;
		pointer-events: none;
		container-type: size;
	}
	/* Same geometry as `background: center / cover` of the room. */
	.room-fx {
		position: absolute;
		left: 50%;
		top: 50%;
		width: max(100cqw, calc(100cqh * var(--ratio)));
		aspect-ratio: var(--ratio);
		transform: translate(-50%, -50%);
	}
	.room-fx > *, .fire > * { position: absolute; }

	/* ---------- Bloom: fireplace ---------- */
	.fire { left: 9.4%; top: 47.2%; width: 8.6%; height: 11.4%; mix-blend-mode: screen; }
	.fire-core {
		inset: 30% 6% -6%;
		border-radius: 50%;
		background: radial-gradient(ellipse at 50% 70%, #ffd77acc, #ff8a2a88 45%, transparent 72%);
		filter: blur(6px);
		animation: core 1.9s ease-in-out infinite alternate;
	}
	.flame {
		bottom: 4%;
		translate: -50% 0;
		/* teardrop: round bottom, pointed tip */
		border-radius: 50% 50% 50% 50% / 88% 88% 26% 26%;
		background: radial-gradient(ellipse 48% 62% at 50% 80%, #fff4c8e6 0, #ffc54dcc 28%, #f0702a99 56%, #c0391a00 76%);
		filter: blur(3.5px);
		opacity: 0.9;
		transform-origin: 50% 100%;
		animation: flame var(--d) ease-in-out var(--s) infinite alternate;
	}
	.ember {
		left: calc(22% + var(--i) * 7%);
		bottom: 40%;
		width: 3px;
		height: 3px;
		border-radius: 50%;
		background: #ffcf6a;
		box-shadow: 0 0 6px 2px #ff9a3a;
		opacity: 0;
		animation: ember calc(2.2s + var(--i) * 0.23s) linear calc(var(--i) * -0.61s) infinite;
	}
	.hearth-light {
		left: -4%; top: 34%; width: 38%; height: 50%;
		border-radius: 50%;
		background: radial-gradient(ellipse at 45% 45%, #ffb45a40, transparent 65%);
		mix-blend-mode: screen;
		animation: hearth 2.6s ease-in-out infinite;
	}

	/* ---------- Bloom: window ---------- */
	.window-glow {
		left: 46%; top: 12%; width: 21%; height: 28%;
		background: radial-gradient(ellipse at 50% 55%, #fff1c255, transparent 70%);
		mix-blend-mode: screen;
		animation: breathe 7s ease-in-out infinite;
	}
	.beams { left: 30%; top: 16%; width: 40%; height: 64%; mix-blend-mode: screen; }
	.beams span {
		position: absolute;
		top: 0;
		left: calc(52% + var(--i) * 13%);
		width: calc(9% + var(--i) * 3%);
		height: 100%;
		background: linear-gradient(180deg, #fff2c444, #ffe6a018 60%, transparent);
		transform: skewX(28deg);
		transform-origin: 50% 0;
		filter: blur(6px);
		animation: beam calc(6s + var(--i) * 2.3s) ease-in-out calc(var(--i) * -2s) infinite;
	}
	.motes { left: 36%; top: 20%; width: 32%; height: 48%; }
	.motes i {
		position: absolute;
		left: calc(var(--i) * 6.1%);
		width: 3px;
		height: 3px;
		border-radius: 50%;
		background: #fff3cf;
		box-shadow: 0 0 4px #ffe9b0;
		opacity: 0;
		animation: mote calc(9s + var(--i) * 0.7s) ease-in-out calc(var(--i) * -1.3s) infinite;
	}

	/* ---------- Bloom: lamp ---------- */
	.lamp-glow {
		left: 89.5%; top: 29%; width: 12%; height: 17%;
		border-radius: 50%;
		background: radial-gradient(ellipse, #ffe0a060, transparent 68%);
		mix-blend-mode: screen;
		animation: lamp 4.3s ease-in-out infinite;
	}

	/* ---------- Bloom: hopping books ---------- */
	.book-hole {
		background: #1c0d07;
		border-radius: 2px;
		opacity: 0;
		animation: hole var(--dur) linear var(--delay) infinite;
	}
	.book {
		background-image: var(--room);
		background-repeat: no-repeat;
		transform-origin: 50% 100%;
		filter: drop-shadow(0 2px 2px #0008);
		animation: hop var(--dur) cubic-bezier(.3, .7, .4, 1) var(--delay) infinite;
	}

	/* ---------- Blight: candles, fog, embers ---------- */
	.candle { width: calc(1.1% * var(--s)); height: calc(2.6% * var(--s)); translate: -50% -50%; }
	.candle-glow {
		position: absolute;
		left: 50%; top: 50%;
		width: 900%; height: 420%;
		translate: -50% -50%;
		border-radius: 50%;
		background: radial-gradient(ellipse, #ff9d3a55, #ff6a1a18 45%, transparent 70%);
		mix-blend-mode: screen;
		animation: lamp calc(1.7s + var(--i) * 0.19s) ease-in-out calc(var(--i) * -0.4s) infinite;
	}
	.candle-flame {
		position: absolute;
		inset: 0;
		border-radius: 50% 50% 46% 46% / 66% 66% 34% 34%;
		background: radial-gradient(ellipse 50% 60% at 50% 75%, #fff7d6, #ffc04a 40%, #f0601e00 75%);
		mix-blend-mode: screen;
		filter: blur(1px);
		transform-origin: 50% 100%;
		animation: flame calc(0.5s + var(--i) * 0.07s) ease-in-out infinite alternate;
	}
	.fog {
		left: -20%; width: 140%;
		height: 34%;
		top: 68%;
		background:
			radial-gradient(ellipse 30% 45% at 25% 60%, #8a6a5a2e, transparent 70%),
			radial-gradient(ellipse 25% 40% at 62% 50%, #8a6a5a26, transparent 70%),
			radial-gradient(ellipse 30% 50% at 88% 65%, #8a6a5a2a, transparent 70%);
		filter: blur(10px);
		mix-blend-mode: screen;
		animation: fog 38s ease-in-out infinite alternate;
	}
	.fog-b { top: 74%; animation-duration: 51s; animation-direction: alternate-reverse; opacity: 0.8; }
	.blight-embers { inset: 0; }
	.blight-embers i {
		position: absolute;
		left: calc(4% + var(--i) * 6.9%);
		bottom: 6%;
		width: 3px;
		height: 3px;
		border-radius: 50%;
		background: #ff8a3a;
		box-shadow: 0 0 6px 2px #ff4d1a;
		opacity: 0;
		animation: ash calc(7s + var(--i) * 0.6s) linear calc(var(--i) * -1.1s) infinite;
	}

	@keyframes flame {
		0% { transform: scale(1, 1) skewX(-6deg) rotate(-2deg); opacity: 0.75; }
		30% { transform: scale(0.88, 1.16) skewX(7deg) rotate(2deg); opacity: 1; }
		60% { transform: scale(1.08, 0.86) skewX(-8deg) rotate(-1deg); opacity: 0.85; }
		100% { transform: scale(0.94, 1.1) skewX(4deg) rotate(3deg); opacity: 1; }
	}
	@keyframes core { from { opacity: 0.7; transform: scale(0.96); } to { opacity: 1; transform: scale(1.05); } }
	@keyframes hearth {
		0%, 100% { opacity: 0.75; } 20% { opacity: 1; } 45% { opacity: 0.6; } 60% { opacity: 0.95; } 80% { opacity: 0.7; }
	}
	@keyframes ember {
		0% { opacity: 0; transform: translate(0, 0); }
		12% { opacity: 1; }
		100% { opacity: 0; transform: translate(calc((var(--i) - 4) * 4px), -260%) translateY(-60px); }
	}
	@keyframes breathe { 0%, 100% { opacity: 0.7; } 50% { opacity: 1; } }
	@keyframes beam {
		0%, 100% { opacity: 0.45; translate: 0 0; }
		50% { opacity: 1; translate: -6% 0; }
	}
	@keyframes mote {
		0% { opacity: 0; transform: translate(0, 0); }
		20% { opacity: 0.85; }
		80% { opacity: 0.6; }
		100% { opacity: 0; transform: translate(-40px, 70px); }
	}
	@keyframes lamp { 0%, 100% { opacity: 0.8; } 40% { opacity: 1; } 55% { opacity: 0.86; } }
	/* Long rest, a quick hop with a little tilt, a small bounce, rest again. */
	@keyframes hop {
		0%, 82% { transform: translateY(0) rotate(0); }
		85% { transform: translateY(-24%) rotate(-5deg); }
		88% { transform: translateY(0) rotate(0) scale(1.04, 0.96); }
		90% { transform: translateY(-7%) rotate(2deg); }
		92%, 100% { transform: translateY(0) rotate(0); }
	}
	@keyframes hole { 0%, 82.5% { opacity: 0; } 83%, 91.5% { opacity: 1; } 92%, 100% { opacity: 0; } }
	@keyframes fog { from { transform: translateX(-6%); } to { transform: translateX(6%); } }
	@keyframes ash {
		0% { opacity: 0; transform: translate(0, 0); }
		10% { opacity: 0.9; }
		100% { opacity: 0; transform: translate(calc((var(--i) - 7) * 6px), -55vh); }
	}
</style>
