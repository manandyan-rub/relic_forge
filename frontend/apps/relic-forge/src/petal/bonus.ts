import config from './bonus-config.json';
import { tr } from './i18n';
import type { BonusMode, BonusVariant, Mode, World } from './types';
export const bonusConfig = config;
export const bonusModes = Object.keys(config) as BonusMode[];
export const isBonusMode = (mode: string): mode is BonusMode => Object.hasOwn(config,mode);
export const modeCost = (mode: Mode) => isBonusMode(mode) ? config[mode].costMultiplier : 1;
export const modeWorld = (mode: Mode): World => isBonusMode(mode) ? config[mode].world as World : mode;
export const variantTitle = (variant: BonusVariant) => tr(`${variant[0]}${variant.slice(1).toLowerCase()} Bonus`);
/** The Wild character that presents each tier, and the part of the drawing its picture shows ([top, height]). */
export const bonusCast: Record<World, Record<BonusVariant, { name: string; crop: [number, number] }>> = {
	BLOOM: {
		STANDARD: { name: 'bloom-traveler', crop: [0.1, 0.56] },
		SUPER: { name: 'bloom-grandma', crop: [0.15, 0.52] },
		MYTHIC: { name: 'bloom-gnome', crop: [0.24, 0.54] },
	},
	BLIGHT: {
		STANDARD: { name: 'blight-skull', crop: [0.18, 0.55] },
		SUPER: { name: 'blight-brute', crop: [0.15, 0.58] },
		MYTHIC: { name: 'blight-keeper', crop: [0.08, 0.58] },
	},
};
export const bonusScene = (world: World, variant: string) => `./art/bonus/${world.toLowerCase()}-${variant.toLowerCase()}.webp?v=1`;
