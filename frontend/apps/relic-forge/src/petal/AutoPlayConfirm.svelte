<script lang="ts">
 import { tr, t } from './i18n';
	import { onMount } from 'svelte';
	let { bet, maximum, confirm, close }: { bet: string; maximum: string; confirm: () => void; close: () => void } = $props();
	let dialog: HTMLDialogElement;
	let cancelButton: HTMLButtonElement;
	let dismissed = false;
	function finish(start = false) { if (dismissed) return; dismissed = true; if (start) confirm(); else close(); }
	function key(event: KeyboardEvent) { event.stopPropagation(); if (event.key === 'Escape') { event.preventDefault(); finish(); } }
	onMount(() => {
		const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
		dialog.showModal(); cancelButton.focus({ preventScroll: true });
		dialog.addEventListener('keydown', key);
		return () => { dialog.removeEventListener('keydown', key); dialog.close(); if (previous?.isConnected && !previous.matches(':disabled')) previous.focus({ preventScroll: true }); };
	});
</script>

<dialog bind:this={dialog} class="menu-panel auto-confirm" aria-labelledby="autoplay-title" oncancel={event => { event.preventDefault(); finish(); }}>
	<i class="menu-growth tl" aria-hidden="true"></i><i class="menu-growth tr" aria-hidden="true"></i>
	<div class="menu-body">
		<span class="eyebrow">{tr("THE LAST PETAL")}</span>
		<h2 id="autoplay-title">{tr("Start autoplay?")}</h2>
		<p>{t('autoLimit',{bet,maximum})}</p>
		<p>{tr("You can stop autoplay at any time. A spin already in progress will finish.")}</p>
		<div class="actions">
			<button bind:this={cancelButton} type="button" onclick={() => finish()} aria-label={tr("Cancel autoplay")}>{tr("Cancel")}</button>
			<button type="button" onclick={() => finish(true)} aria-label={tr("Confirm 10 autoplay spins")}>{tr("Start 10 spins")}</button>
		</div>
	</div>
</dialog>
