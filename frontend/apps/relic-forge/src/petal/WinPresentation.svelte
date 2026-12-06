<script lang="ts">
 let { win, label, big, warn = false }: { win: string; label: string; big: boolean; warn?: boolean } = $props();
</script>
<div class="win-presentation" class:big class:warn aria-live="polite"><small role={warn ? 'alert' : undefined}>{label}</small><strong>{win}</strong></div>
