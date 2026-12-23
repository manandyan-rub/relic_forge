import { art } from './config';
import type { World } from './types';

const SMALL_WIDTH = 1440;
const RATIO = 2560 / 1810;

/**
 * Squeezing the full-size Bloom painting into a small window (Stake's popout is about 1200 px wide)
 * turns its fine specks into jagged noise, so small windows get a cleaned 1440 px copy.
 */
export function needsFullRoom(): boolean {
	const covered = Math.max(window.innerWidth, window.innerHeight * RATIO) * (window.devicePixelRatio || 1);
	return covered > SMALL_WIDTH * 1.05;
}

export const roomArt = (world: World, full = needsFullRoom()) => art(world, world === 'BLOOM' && !full ? 'room-small' : 'room');
