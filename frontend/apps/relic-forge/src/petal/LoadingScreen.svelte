<script lang="ts">
	import { tr } from './i18n';
	/** Shown while the session opens and the first world's pictures load. `share` runs from 0 to 1. */
	let { share = 0 }: { share?: number } = $props();
	let logoFailed = $state(false);
</script>

<main class="petal-loading" aria-busy="true" aria-label={tr('The Last Petal')}>
	<div class="loading-rays" aria-hidden="true"></div>
	{#if logoFailed}<strong>{tr('The Last Petal')}</strong>
	{:else}<img class="loading-logo" src="./art/brand/logo-illustrated.webp?v=1" width="900" height="784" alt="" draggable="false" onerror={() => (logoFailed = true)} />{/if}
	<div class="loading-bar" dir="ltr" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow={Math.round(share * 100)} style:--share={share}>
		<i></i>
		<svg viewBox="0 0 24 24" aria-hidden="true">{#each [0, 60, 120, 180, 240, 300] as angle (angle)}<ellipse cx="12" cy="6.2" rx="3.3" ry="4.9" transform={`rotate(${angle} 12 12)`} fill="#ff9db4" stroke="#3a1712" stroke-width="1.2" />{/each}<circle cx="12" cy="12" r="3" fill="#ffd34d" stroke="#3a1712" stroke-width="1.2" /></svg>
	</div>
</main>

<style>
	.petal-loading {
		position: fixed;
		inset: 0;
		display: grid;
		place-content: center;
		justify-items: center;
		gap: clamp(12px, 4vh, 30px);
		overflow: hidden;
		background: radial-gradient(ellipse at 50% 42%, #4d8a4f, #1f4a35 52%, #0d251c);
		isolation: isolate;
	}
	.loading-rays {
		position: absolute;
		left: 50%;
		top: 42%;
		z-index: -1;
		width: max(140vw, 140vh);
		aspect-ratio: 1;
		translate: -50% -50%;
		background: repeating-conic-gradient(#ffeaa82e 0 8deg, transparent 8deg 22.5deg);
		mask-image: radial-gradient(closest-side, #000 10%, transparent 78%);
		animation: loading-turn 60s linear infinite;
	}
	.loading-logo { display: block; width: min(500px, 78vw, 64vh); height: auto; user-select: none; animation: loading-float 4.2s ease-in-out infinite; }
	strong { color: #fff3c4; font-family: var(--display-font, serif); font-size: 32px; font-style: italic; font-weight: 900; }
	.loading-bar {
		position: relative;
		width: min(330px, 68vw);
		height: 20px;
		border: 2.5px solid #f0c25a;
		border-radius: 999px;
		outline: 2.5px solid #24140d;
		background: #0a1d15;
	}
	.loading-bar i {
		position: absolute;
		inset: 2px auto 2px 2px;
		width: calc((100% - 4px) * var(--share));
		min-width: 12px;
		border-radius: 999px;
		background: linear-gradient(180deg, #fff3c4, #f3ca62 46%, #c98d2c);
		transition: width 0.25s ease-out;
	}
	/* The blossom rolls along the end of the bar. */
	.loading-bar svg {
		position: absolute;
		top: 50%;
		left: calc((100% - 8px) * var(--share) + 4px);
		width: 38px;
		height: 38px;
		translate: -50% -50%;
		filter: drop-shadow(0 2px 3px #0008);
		transition: left 0.25s ease-out;
		animation: loading-turn 2.6s linear infinite;
	}
	@keyframes loading-turn { to { transform: rotate(360deg); } }
	@keyframes loading-float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-7px); } }
	@media (prefers-reduced-motion: reduce) { .loading-rays, .loading-logo, .loading-bar svg { animation: none; } }
</style>
