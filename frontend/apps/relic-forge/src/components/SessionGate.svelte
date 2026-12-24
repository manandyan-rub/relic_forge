<script lang="ts">
 import { tr } from '../petal/i18n';
	import { type Snippet } from 'svelte';
	import Authenticate from '../petal/SessionAuthenticate.svelte';
	import PicturesFirst from '../petal/PicturesFirst.svelte';
	import { stateUrlDerived } from 'state-shared';

	type Props = { children: Snippet };
	const props: Props = $props();
	const hasSession = $derived(Boolean(stateUrlDerived.sessionID() && stateUrlDerived.rgsUrl()));
	const partialSession = $derived(
		Boolean(stateUrlDerived.sessionID()) !== Boolean(stateUrlDerived.rgsUrl()),
	);
	const explicitMock = $derived(import.meta.env.DEV && stateUrlDerived.demo() && !hasSession && !partialSession);
	const requiresRgsSession = $derived(hasSession || stateUrlDerived.replay());
</script>

{#if requiresRgsSession}
	<Authenticate>{@render props.children()}</Authenticate>
{:else if explicitMock}
	<PicturesFirst>{@render props.children()}</PicturesFirst>
{:else}
	<main class="session-error" role="alert">
		<h1>{tr("The Last Petal")}</h1>
		<p>
			{partialSession
				? tr('This session is incomplete. Both sessionID and rgs_url are required.')
				: tr('A Stake session is required. Add ?demo=true only in local development.')}
		</p>
	</main>
{/if}

<style>
	.session-error {
		display: grid;
		min-height: 100vh;
		place-content: center;
		padding: 24px;
		background: #050908;
		color: #f4e8c7;
		font-family: var(--font-ui);
		text-align: center;
	}
	.session-error h1 { color: #f4c95d; }
	.session-error p { max-width: 520px; color: #c9b982; line-height: 1.5; }
</style>


