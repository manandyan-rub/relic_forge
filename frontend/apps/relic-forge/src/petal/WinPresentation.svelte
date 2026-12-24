<script lang="ts">
 let { win, size = 0, label, big, warn = false }: { win: string; size?: number; label: string; big: boolean; warn?: boolean } = $props();
</script>
<div class="win-presentation" class:big class:warn aria-live="polite"><small role={warn ? 'alert' : undefined}>{label}</small><strong style:--chars={Math.max(win.length, size)}>{win}</strong></div>
