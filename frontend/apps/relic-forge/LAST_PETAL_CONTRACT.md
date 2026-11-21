# Last Petal v1 math and presentation contract

Canonical rules: `math/games/relic_forge/rules.json`; generated frontend mirror: `src/petal/rules.json`. Contract discriminator: `last-petal-v2` (v2 adds double Wilds). The active Python model and frontend both require five reel-major columns of five symbols and the same 20 explicit zero-based payline paths. The complete source paytable gives **integer hundredths of total bet**, not line bet. Original game identifier/folder `relic_forge` is retained for local integration continuity; the game title is The Last Petal.

## Sources and scope

RGS flow and progress semantics were checked against official [RGS documentation](https://stake-engine.com/docs/rgs), [wallet endpoints](https://stake-engine.com/docs/rgs/wallet), [math format quick start](https://stake-engine.com/docs/math/quick-start) and [event snapshots](https://stake-engine.com/docs/math/game-state-structure/events). Requests continue to use this repository's Stake Web SDK helpers. Custom Last Petal events are versioned game events, not claims of standardized SDK events.

## Units and rules

- Wallet `amount` and `payout`: integer API currency units, `API_AMOUNT_MULTIPLIER = 1,000,000`.
- Book `payoutMultiplier`, event amounts, winInfo totals, credited line wins and base line wins: integer 0.01x total-bet units. An exported book payout of 120 means 1.20x. The wallet response's `round.payoutMultiplier` uses decimal x (1.20). Fixture wrapping explicitly performs this conversion.
- Display conversion is original round stake × book amount / 100, exactly once. Recovered rounds and replays retain their original wallet amount, independently of the current bet selector.
- Each line pays its highest eligible left-to-right 3/4/5 match. Wild substitutes for eight paying symbols, never Scatter. All-Wild pays Keeper (the highest paytable). Twenty lines are included in the displayed stake.
- **Double Wilds (v2).** A seed Wild on reel r expands over reel r and its partner (r+1, or r−1 for the last reel). If the partner is already Wild (sticky or another new Wild), it fills only reel r. `expandWilds` and `stickyWildState` entries carry `reel` (the anchor), `multiplier` and `reels` (the one or two reels filled).
- One multiplier per Wild, selected by Python. A line adds the multiplier of each **Wild whose reels it crosses within the matched prefix**, once per Wild (a line crossing both reels of a double Wild adds it once); identity 1 when none. Multipliers are not multiplied together or re-applied to `winInfo` totals.
- Bloom multiplier pool: 2, 3. Blight: 2, 3, 5, 10. Full-reel Wilds expand in base and feature play. Base expansion lasts one spin. Feature reels keep their original multipliers and are restored before every reveal. A new Wild on a sticky reel cannot change its multiplier.
- Three Scatters trigger ten Free Spins. No retrigger exists. Optional purchased entries use the separate bonus contract described below. At the round cap, credited line wins stop in ascending line order. `uncappedWin` records raw line arithmetic; `win` is the actual credited amount. The cap is 500,000 book units = 5,000x; feature play stops immediately at the cap.
- The rare explicit cap path uses allowed world multipliers and a legitimate Scatter-triggered feature. It is included in the finite weighted library at approximately 1 in 100 million rounds and is covered by the reported variance/exposure.

## Events

All events have contiguous integer `index`, starting at zero. A purchased feature starts with `bonusStart` instead of a base-game reveal. No event follows finalWin. The entire book is validated before playback; unknown contracts, symbols, events, world mismatches, incorrect dimensions, lost sticky state, missing/bad wins, incorrect multipliers, feature counts or payout mismatches stop play. No live/demo fallback is possible.

| Event | Authoritative payload | Presentation |
|---|---|---|
| reveal | `contract`, `world`, `gameType`, `board[reel][row]`, anticipation | Show seed Wilds and already-sticky full reels. Board cells accept IDs or SDK `{name}` objects. |
| expandWilds | `wilds: [{reel,row,multiplier}]`, `sticky` | Seed Wild pauses; character reacts; vines/roots fill reel. |
| stickyWildState | full `wilds: [{reel,multiplier}]` | Replace feature snapshot after expansion; never choose or alter multipliers. |
| winInfo | `totalWin`, `wins[]` | Highlight exact paths. Each win includes symbol, kind, positions, credited win, uncappedWin and meta (`lineIndex`, `winWithoutMult`, `lineMultiplier`). |
| setWin | single-reveal credited `amount` | Check against winInfo; no wallet credit. |
| setTotalWin | cumulative round `amount` | Round ticker; feature ticker subtracts the base-game total. |
| freeSpinTrigger | `totalFs:10` | Start feature and clear base-only expansion. |
| updateFreeSpin | ordinal `amount:1..10`, `total:10` | Each update must precede exactly one free reveal. |
| freeSpinEnd | feature-only credited `amount` | Feature summary, then finish playback. |
| wincap | `amount:500000` | Cap notice; feature may stop early. |
| finalWin | full-round credited `amount` | Check cumulative amount and wallet payout; exactly one settlement opportunity. |

## Session, recovery and replay

A normal-spin mode is `BLOOM` or `BLIGHT`, cost 1. Six additional Bonus Buy modes are defined in `BONUS_BUY.md`. Authentication must advertise that mode at cost 1 and not as Bonus Buy. The selected world is passed unchanged to `/wallet/play`. Modes/bets are locked throughout the unresolved round and its Free Spins. An explicit local demo never overrides complete or partial session parameters.

For each unacknowledged event, `/bet/event` records its index after presentation. On recovery, the frontend reconstructs earlier board/sticky/counter/win state without animation, resumes after the saved event, and does not place another wager. The full book is still validated first. At most one `/wallet/end-round` attempt is made per active round identity per mounted session, after playback. Already-inactive rounds skip recording and end-round. An uncertain request locks new wagering; reload/authenticate is required rather than retrying financial requests. Read-only replays do not wager, record progress or settle.

Autoplay is a finite ten-spin sequence with a stop control. Jurisdiction flags for autoplay, Turbo and Spacebar are honored. Minimum-round duration uses actual elapsed time even in Turbo/reduced motion. Currency and allowed stake levels come from authentication. Missing or invalid sessions show an error. Responsible net-position/session-time flags are presented when enabled; runtime fullscreen controls do not exist. Bonus Buy remains visible and uses the jurisdiction and connected-release gates described below.

## Development statistics and production boundary

The server generator samples explicit 97-stop cyclic strips, world-specific expanding-Wild probabilities, and server-selected Scatter entry. No frontend RNG exists. `run.py` builds a stratified finite outcome library (5,501 books/world with the default command) and calibrates positive integer group weights to ~96%. Bonus probability is fixed separately; weighted statistics are recomputed from every exported payout and actual rounded CSV weight. Win/loss reweighting means the unweighted generator is a different distribution and is **not** claimed to meet 96%.

The report includes weighted RTP, hit frequency, bonus frequency, population variance/standard deviation, mean triggered-round payout and maximum exposure. Feature-return means include any base win on their trigger and the rare cap tail. These are exact statistics of the finite exported development libraries, not estimates of certified production strips. Natural Monte Carlo reports are separately labeled.

Before submission: build much larger and more varied source libraries, independently validate distribution/tail/feature coverage and rounding for every supported currency, complete new optimizer objectives/acceptance and official RGS verification, obtain provider identifiers, validate real authenticated mode advertising/staging/recovery/replay, and obtain approval. The legacy optimization tool intentionally refuses to run for the new game, and `run.py --command production` refuses export. No math package was uploaded.

## Art and animation boundary

`art/manifest.json` records every actual supplied filename and derivative. Character alpha and aspect ratio are preserved, backgrounds remain separate, originals remain intact. Per-prop contour masks remove atlas neighbors without synthesizing pixels. The rejected basket was replaced by the complete traveler hat; hammer/shears use smaller sizing. All lower symbols use supplied art; the two special flowers are explicitly temporary SVG placeholders awaiting original hand-drawn specials.

Character states provide restrained translation/rotation and aura changes. Complex independent eye/arm/flowerpot motions need separated body/face/arm layers or hand-drawn reaction frames. Both worlds use supplied silent transparent loops during free spins; big-win videos are archived and replaced by the counting presentation below. State/timeline cancellation on unmount never creates a second financial request. Dedicated final specials, character layers, authored audio and final device/performance review remain production art tasks.


## Purchased feature extension

See `BONUS_BUY.md` for current development prices and detailed mode definitions. Canonical profiles are `math/games/relic_forge/bonus_rules.json`; prices are generated into `bonus_pricing.json` and the frontend `bonus-config.json`.

`bonusStart` is the first event of a purchased book, with `contract:last-petal-v1`, `world`, exact six-mode `mode`, `variant`, `totalFs:10`, and positive integer `purchaseCostMultiplier`. It immediately establishes feature state, followed by `updateFreeSpin:1` and a free-game reveal. It awards no base spin, Scatter win or extra bet. `baseGameWins` is zero. Normal spin-in features continue using `freeSpinTrigger` after a genuine Scatter board.

Each purchase has its own multiplier pool and Wild frequency. Super guarantees at least one expanded Wild reel on Free Spin 1. Mythic additionally guarantees at least 8x in Bloom or 20x in Blight. The decoder derives guarantees from the trusted profile and rejects missing or inadequate starting Wilds, rather than accepting a claim from an arbitrary event. All subsequent snapshots obey the existing sticky/full-reel and integer payout rules.

The original stake stays separate from the full purchase cost: request amount is the base bet, full debit is base bet times mode cost, and payout is base bet times book multiplier. RTP and purchase-normalized volatility divide winnings by the full purchase cost. The 5,000x ceiling is relative to the base bet. New purchases must match both the confirmed mode and cost. Recovered/replayed receipts use the price recorded inside the original book, not today's catalog; recovery does not re-run purchase eligibility or place another wager.

A shared transport guard and synchronous presentation lock prevent duplicate requests. Selection/cancellation never charge. Confirmation freezes world, stake, currency, mode and full cost, then revalidates them, available balance, jurisdiction and release approval immediately before purchase. Feature and final totals remain separate from the wallet, which settles once after playback. Replay never writes. Failed or uncertain responses keep wagers locked.

`connectedApproved:true` is generated for every buy mode (released November 2026). Eligibility still requires jurisdiction permission and an authenticated mode advertised at the approved cost with `buyBonus:true`; URL flags cannot bypass this. After independent production validation and a deliberate release, future eligibility must also require jurisdiction permission, an advertised exact mode at the approved cost, and `buyBonus:true`. The current release does not enable connected purchases.

Bloom uses the 60 corrected PNGs in `art/sources/bloom-corrected-spin`, in their supplied order at 60 fps for a one-second loop. Only tiny detached alpha fragments behind the shoulder and below the feet are removed; source PNGs remain unchanged. Blight uses the first 500 ms of its original 21:29:23 video, with a two-second eased forward/return cycle at 60 fps. Neither loop blends poses. Current sources, cleanup settings, frame mappings, and hashes are recorded in `art/character-media.json` and `art/*-spin-loop.json`. Rebuild clips with `scripts/prepare-character-media.py --scratch <temporary-directory>`.

Blight's bonus loop conservatively removes weak, near-black floor haze at least four pixels from solid artwork, within its fixed floor region. Solid robe pixels, feet, and the weapon and chain remain protected. Its resting image uses the cleaned spin poster so its canvas and first pose match the animation. The loop video and poster use lossless encoding with preserved alpha.

The lower Blight cloak and the black side/back panel behind its hanging arm are restored behind all original poses from preserved extracted frame 31. The exterior flap beside its bent leg/right foot is restored from preserved extracted frame 32. Feathered masks follow the inner leg, natural hem, back panel and foot flap while preserving the genuine finger opening. Protected alpha antialiasing smooths the remaining edges without blurring original RGB detail. The face, gripping hand, chain/flail and fingers remain protected; the 458×820 canvas, 120-frame/60-fps two-second loop and source-pose mapping stay fixed. Reference provenance, masks and per-frame repair statistics are included in the media manifests.

Normal base spins use still character artwork. Bloom and Blight use the same grass-walking WAV, restored byte-for-byte from commit `d895f70`, at 0.9 playback speed. The recording loops during base and free-spin reel movement and stops at settlement, mute, world change, hiding, errors or unmount. The earlier per-character MP3 soundtracks and repeating Wild spin taps are not used. Wild multiplier tones play only for Wild expansion. The free-spin award uses the first three seconds of its supplied WAV once in either world and stops if dismissed early. All cues follow Sound effects. Sources and hashes are recorded in `art/bloom-walking-audio.json` and `art/free-spins-award-audio.json`. Cleaned character video frames remain unchanged and their embedded tracks remain silent.

The default world is Bloom; authoritative recovery and replay select their recorded world. The Studio `lang` launch parameter selects one of 17 complete catalogs: Arabic, Danish, German, English, Spanish, Finnish, French, Hindi, Indonesian, Japanese, Korean, Polish, Portuguese, Russian, Turkish, Vietnamese and Chinese. Regional language codes normalize to their supported prefix and unknown codes fall back to English. Arabic text uses RTL direction while reel columns and paylines remain LTR. Fonts are bundled locally; `python scripts/prepare-localized-fonts.py` regenerates the Arabic/CJK UI subsets and license files from the catalogs. `pnpm verify:languages` checks translations, layouts, dialogs and both worlds.

RGS round identifiers are optional opaque metadata. Authentication resumes only active rounds, with original-stake and authoritative event/payout checks preserved. Record and settlement deduplication use response-object identity so missing or repeated server identifiers do not merge separate wagers. Hosted Studio verification remains necessary.

Big wins (20× or more) show one full-screen count of the authoritative `finalWin` amount, including feature totals. The count uses Fluppy Flight's cubic easing, matching 2.46–3.6-second pacing, 1.4-second hold and unchanged count-loop/finish sounds at 0.35 gain, controlled by Sound effects. First click/Space/Enter finishes counting, the next continues, and Escape closes and stops autoplay. Reduced motion shows the exact total immediately with no loop and a one-second hold. Presentation never changes the payout; controls remain locked and the original single record/settlement path resumes after dismissal. Already-presented recovery events skip the counter. Sources and hashes are in `art/win-count-audio.json`.

Both retired big-win videos, separate soundtracks and posters are preserved in the Desktop folder `The Last Petal - Big Win Videos`, outside the runtime and upload build. Original source frames and the historical repair records below remain available. The media preparation script skips archived big-win outputs unless explicitly requested.

Bloom's final-win transparency is reviewed across all 120 frames. The repair plan preserves original opaque colors and matching source poses while restoring missing hammer/staff/lantern/gripping-hand/coattail alpha and removing reviewed matte artifacts and weak exterior/floor haze. The 624×832 canvas, 24-fps five-second timing and original separate audio remain fixed. The corrected clip uses lossless VP9 with an exact alpha plane and matching lossless poster; the manifest records the plan hash and every frame's repair statistics.

Blight's final-win clip uses all 120 user-cleaned RGBA PNGs in their supplied order at 24 fps for five seconds. The unchanged 1920×1080 source PNGs are preserved in `art/sources/blight-cleaned`. One shared 1050×894 crop removes transparent margins with two pixels of padding, preserving visible RGB, alpha and alignment without scaling or repainting. Previous reconstruction masks and patches are no longer used. The exact-alpha lossless VP9, matching first-frame poster, source hashes, archive provenance and unchanged separate soundtrack are recorded in the character-media manifest.


## Distribution correction v2

`distribution_policy.json` governs the finite export: total cap probability includes every generated cap outcome and the forced example. Base modes share a 1e-8 cap budget. Purchased modes preserve the observed source tail up to 0.5%, then solve non-cap low/high probability mass for 96% RTP at a rounded tail-limited price bounded at 1,000x. Integer group weights remain positive and every source payout/event sequence is retained; only purchase-cost metadata changes to match the new price. The exported CSV, index, receipts, SDK metadata and frontend catalog are regenerated together. These local constraints address the supplied Studio screenshots; independent production validation and the connected purchase gate remain in force.
