import { holdSheet, phone, type SheetMeta } from './sheetPlayer';
import rawSheets from './wild-sheets.json';
import type { World } from './types';

/** The Wild characters as pictures away from the reels: the Bonus Buy cards and the big-win screen. */
export const figureSheets = rawSheets as Record<string, SheetMeta>;
export const figureUrl = (key: string, kind: 'still' | 'sheet') => `./art/wild/${key}-${kind}.webp?v=31`;

/** `crop` is [top, height] of the part of the drawing that fills the picture. */
export type Figure = { name: string; crop: [number, number] };

/** Two of the world's characters cheer from behind the plate of the big-win screen. */
export const cheerers: Record<World, Figure[]> = {
	BLOOM: [{ name: 'bloom-grandma', crop: [0.16, 0.5] }, { name: 'bloom-gnome', crop: [0.255, 0.5] }],
	BLIGHT: [{ name: 'blight-skull', crop: [0.195, 0.5] }, { name: 'blight-brute', crop: [0.165, 0.5] }],
};

const SIZES = ['-sm', '', '-hd', '-xl'];

/**
 * Which film strip to play for a character whose whole frame is `drawn` screen pixels wide.
 * The big-win screen (`large`) bounces them about, so there the strip is clearly larger than the
 * picture; from about 400 px on that takes the `-xl` one, made for this screen only.
 */
export function figureSize(drawn: number, large: boolean): string {
	const memory = (navigator as Navigator & { deviceMemory?: number }).deviceMemory;
	const light = memory !== undefined && memory < 4;
	if (large) return drawn <= 260 || light ? '' : drawn <= 400 ? '-hd' : '-xl';
	return drawn <= 230 ? '-sm' : drawn > 420 && !light ? '-hd' : '';
}

export const largerSize = (a: string | undefined, b: string) => (a !== undefined && SIZES.indexOf(a) > SIZES.indexOf(b) ? a : b);

/** Screen pixels a cheering character's frame will cover: `--plate` and `.count-hero` in BigWinCountUp. */
function cheerWidth() {
	const upright = innerWidth / innerHeight <= 3 / 4;
	const plate = upright ? Math.min(innerWidth - 48, 700) : Math.min(innerWidth - 56, 880, innerHeight * 1.22);
	return ((plate * (upright ? 0.5 : 0.4)) / 1.22 / 0.5) * (360 / 508) * (window.devicePixelRatio || 1);
}

let held: (() => void)[] = [];
/** The big-win screen has closed (or will not come): its characters may be dropped from memory. */
export function releaseCheerers() {
	for (const release of held) release();
	held = [];
}

/**
 * The big-win screen is coming: load its characters while the round still plays. `soon` also unpacks
 * and keeps them; before a whole Free Spins feature they are only fetched, as they take a lot of memory.
 */
export function preloadCheerers(world: World, soon: boolean, reduced: boolean) {
	releaseCheerers();
	for (const { name } of cheerers[world]) {
		new Image().src = figureUrl(`${name}-xl`, 'still');
		if (phone || reduced) continue;
		const key = name + figureSize(cheerWidth(), true);
		const url = figureUrl(key, 'sheet');
		if (soon) held.push(holdSheet(key, url, figureSheets[key]));
		else void fetch(url).then((response) => response.arrayBuffer()).catch(() => {});
	}
}
