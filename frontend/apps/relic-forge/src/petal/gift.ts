import rawSheets from './gift-sheets.json';
import { preloadSheet, type SheetMeta } from './sheetPlayer';
import type { World } from './types';

const sheets = rawSheets as Record<string, SheetMeta>;

/** The gift animation for this world, in the size that suits the screen (see scripts/prepare-gift.py). */
export function giftSheet(world: World) {
	const base = `${world.toLowerCase()}-gift`;
	// The award scene is laid out from the window alone, so its size is known before it opens.
	const scene = Math.min(innerWidth, (innerHeight - 190) * 1.24, 980);
	const drawn = Math.min(210, Math.max(110, scene * 0.3)) * 1.8 * (window.devicePixelRatio || 1);
	const memory = (navigator as Navigator & { deviceMemory?: number }).deviceMemory;
	const hd = drawn >= 520 && scene > 600 && !(memory !== undefined && memory < 4);
	const key = drawn <= 300 ? `${base}-sm` : hd ? `${base}-hd` : base;
	return { key, meta: sheets[key], url: `./art/gift/${key}-sheet.webp?v=1` };
}

export const giftStill = (world: World) => `./art/gift/${world.toLowerCase()}-gift-still.webp?v=1`;

/** Call as soon as Free Spins are likely, so the opening plays without a wait. */
export function preloadGift(world: World) {
	const { key, meta, url } = giftSheet(world);
	preloadSheet(key, url, meta);
}
