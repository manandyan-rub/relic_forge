export type World = 'BLOOM' | 'BLIGHT';
export type BonusVariant = 'STANDARD' | 'SUPER' | 'MYTHIC';
export type BonusMode = `${World}_${BonusVariant}_BONUS`;
export type Mode = World | BonusMode;
export type PurchaseQuote = { mode: BonusMode; world: World; stake: number; costMultiplier: number; total: number; currency: string };
export type PurchaseReceiptData = { world: World; bonus: string; multiplier: number; currency: string; baseBet: string; paid: string; win: string | null };
export type SymbolId = 'keeper' | 'traveler' | 'guardian' | 'flower' | 'lantern' | 'key' | 'book' | 'mushroom' | 'wild' | 'scatter';
/** `reel` is the Wild's own reel; `reels` lists every reel it fills (one, or two for a double Wild). */
export type Wild = { reel: number; row?: number; multiplier: number; reels?: number[] };
export type LineWin = { symbol: SymbolId; kind: number; win: number; uncappedWin: number; positions: { reel: number; row: number }[]; meta: { lineIndex: number; winWithoutMult: number; lineMultiplier: number } };
export type BookEvent = { index: number; type: string; board?: SymbolId[][]; gameType?: string; world?: World; mode?: Mode; variant?: BonusVariant; contract?: string; wilds?: Wild[]; sticky?: boolean; wins?: LineWin[]; totalWin?: number; amount?: number; totalFs?: number; total?: number };
export type Round = { roundID?: number | string; betID?: number | string; amount?: number; payout?: number; payoutMultiplier?: number; state?: unknown[]; mode?: string; active?: boolean; event?: string | number | null };
export type Reaction = 'idle' | 'spin' | 'anticipation' | 'win' | 'wild' | 'intro' | 'big' | 'ending';
