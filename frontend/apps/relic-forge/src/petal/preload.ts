import { art, rules } from './config';
import { giftStill } from './gift';
import { roomArt } from './room';
import type { World } from './types';

const PARTS = ['cabinet', 'corner', 'reels', 'tile-frame', 'spin', 'stop', 'knob', 'knob-on', 'wild-tile', 'scatter-tile', 'keeper-tile', 'traveler-tile', 'guardian-tile'] as const;
const symbols = Object.keys(rules.paytable);

export const frameUrl = (world: World, part: string) => `./art/frame/${world.toLowerCase()}-${part}.webp?v=1`;
export const blurUrl = (world: World, symbol: string) => `./art/blur/${world.toLowerCase()}-${symbol}.webp?v=1`;
export const winSheetUrl = (world: World, symbol: string) => `./art/win/${world.toLowerCase()}-${symbol}.webp?v=1`;

/** The companion beside the reels, in the sizes this screen can use. */
const companion = (world: World) => (innerWidth < 700 ? ['-sm'] : ['', '-hd']).map((size) => `./art/wild/${world === 'BLOOM' ? 'bloom-stage-bro' : 'blight-stage-keeper'}${size}-still.webp?v=29`);

/** Everything the first screen and the first spin of a world show: about 1 MB. */
export const firstScreen = (world: World) => [
	roomArt(world),
	...PARTS.map((part) => frameUrl(world, part)),
	...[...symbols, 'wild', 'scatter'].map((symbol) => art(world, symbol === 'keeper' ? 'keeper-symbol' : symbol)),
	...[...symbols, 'wild', 'scatter'].map((symbol) => blurUrl(world, symbol)),
	giftStill(world),
	...companion(world),
	...['logo-the-last-petal', 'word-bloom', 'word-blight'].map((name) => `./art/brand/${name}.webp?v=1`),
];

/** Resolves when every picture has loaded or failed; a missing picture never blocks the game. */
export function loadPictures(urls: string[], onprogress: (share: number) => void = () => {}): Promise<void> {
	let done = 0;
	return Promise.all(
		urls.map(async (url) => {
			const picture = new Image();
			picture.src = url;
			await picture.decode().catch(() => {});
			onprogress(++done / urls.length);
		}),
	).then(() => {});
}

/** Fetches what comes next into the browser's cache, a few at a time, once the game is on screen. */
export function loadLater(world: World): () => void {
	const queue = [...symbols.map((symbol) => winSheetUrl(world, symbol)), ...firstScreen(world === 'BLOOM' ? 'BLIGHT' : 'BLOOM')];
	const stop = new AbortController();
	const next = async (): Promise<void> => {
		const url = queue.shift();
		if (!url || stop.signal.aborted) return;
		await fetch(url, { signal: stop.signal }).then((response) => response.arrayBuffer()).catch(() => {});
		return next();
	};
	const timer = setTimeout(() => { void next(); void next(); }, 1500);
	return () => { clearTimeout(timer); stop.abort(); };
}
