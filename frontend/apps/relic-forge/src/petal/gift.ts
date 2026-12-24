import rawSheets from './gift-sheets.json';
import { preloadSheet, type SheetMeta } from './sheetPlayer';
import type { World } from './types';

const sheets = rawSheets as Record<string, SheetMeta>;

/** Width of the gift on the award screen: as large as fits with the prize above and the button below. */
export function giftWidth() {
	const chrome = innerHeight <= 300 ? 64 : innerHeight <= 500 ? 76 : 130;
	return Math.round(Math.min(innerWidth, (innerHeight - chrome) / 0.96, 660));
}

/** The gift animation for this world, in the size that suits the screen (see scripts/prepare-gift.py). */
export function giftSheet(world: World) {
	const base = `${world.toLowerCase()}-gift`;
	const drawn = giftWidth() * (window.devicePixelRatio || 1);
	const memory = (navigator as Navigator & { deviceMemory?: number }).deviceMemory;
	const hd = drawn >= 520 && innerWidth > 600 && !(memory !== undefined && memory < 4);
	const key = drawn <= 300 ? `${base}-sm` : hd ? `${base}-hd` : base;
	return { key, meta: sheets[key], url: `./art/gift/${key}-sheet.webp?v=1` };
}

export const giftStill = (world: World) => `./art/gift/${world.toLowerCase()}-gift-still.webp?v=1`;

/** Call as soon as Free Spins are likely, so the opening plays without a wait. */
export function preloadGift(world: World) {
	const { key, meta, url } = giftSheet(world);
	preloadSheet(key, url, meta);
}
