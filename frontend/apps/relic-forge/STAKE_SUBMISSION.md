# The Last Petal: Stake Engine submission guide

Prepared 9 November 2026, math re-checked 23 December 2026, front end reworked 24 to 26 December 2026 after the December rejection (low quality assets, poor animations, poor bet UI bar, bad sound design). What changed is in `README.md` › *Stake review response (December 2026)*. Guideline IDs are in brackets (`stake-engine.com/docs/approval-guidelines/*`).

## 1. What to upload

| Part | Upload this | Notes |
|---|---|---|
| Front end | contents of `frontend/apps/relic-forge/build/` (`index.html` at the root) | Rebuild with `pnpm build`. About 78 MB, 222 files, static only, no external hosts. Characters and the gift come in three sizes, and four characters in a larger one for the big-win screen; a player only downloads the size and world they see: about 3.8 MB before the first spin. |
| Math | the 17 files in `math/games/relic_forge/library/stake_upload/` | Unchanged by the December front-end work: if the math in Studio is already this version, there is nothing to upload. `index.json` + 8 `lookUpTable_*.csv` + 8 `books_*.jsonl.zst` (~320 MB). Regenerate with `run.py --sims 100000` (≈5 min), then rebuild this folder. |

Studio also needs a **3:4 tile and a 16:9 cover** built in the Media editor: bright background, one enlarged character, no extra text such as "BONUS" or "5000x".

## 2. Math (measured from the upload files)

| Mode | Cost | RTP | Hit rate | Max win | Max-win odds | Sims |
|---|---|---|---|---|---|---|
| BLOOM | 1× | 96.20% | 34.17% | 5,000× | 1 in 2,000,000 | 110,020 |
| BLIGHT | 1× | 96.20% | 29.30% | 5,000× | 1 in 2,000,000 | 110,020 |
| BLOOM_STANDARD_BONUS | 30× | 96.20% | 83.93% | 5,000× | 1 in 16,667 | 50,001 |
| BLOOM_SUPER_BONUS | 359× | 96.20% | 93.30% | 5,000× | 1 in 200 | 50,001 |
| BLOOM_MYTHIC_BONUS | 623× | 96.20% | 92.93% | 5,000× | 1 in 200 | 50,001 |
| BLIGHT_STANDARD_BONUS | 230× | 96.20% | 87.21% | 5,000× | 1 in 200 | 50,001 |
| BLIGHT_SUPER_BONUS | 824× | 96.20% | 93.81% | 5,000× | 1 in 200 | 50,001 |
| BLIGHT_MYTHIC_BONUS | 1000× | 96.20% | 90.19% | 5,000× | 1 in 200 | 50,001 |

Free Spins trigger: three Scatters on **any three reels and any row**, drawn from each round's own seed (before 23 December they always sat on reels 1, 3 and 5, row 2). Only the BLOOM and BLIGHT files changed; the six bonus-buy files, all prices and `index.json` are the same as before.

Contract v2: every Wild is a **double Wild** (fills its reel and the next; the last reel takes the one before). Each Wild's multiplier counts once per line.

Re-checked 23 December 2026 on the upload files themselves: every one of the 520,046 books matches its lookup row and `finalWin`, all carry contract `last-petal-v2` (the one the front end expects), and 320 real books (30 per bonus mode, 70 per world: top wins, random wins, losses, Free Spins triggers) decode in the game. All critical tests pass: base cost 1×, base std dev ≥ 0.6, RTP 96.0–96.7%, max win ≤ 1,000,000×, cost ≤ 50,000×. All non-critical tests pass too: cost ≤ 5,000×, std dev ≤ 60, CVaR, tail probabilities and ETL are all inside the limits, so no exposure penalty should apply. Every book matches its lookup row and `finalWin`. `run.py --command verify-strict` passes 54/54. Replay IDs for each scenario are in `math/games/relic_forge/library/last_petal_dev/REPLAY_EVENT_IDS.md`.

## 3. Guideline status

| ID | Guideline | Status |
|---|---|---|
| 181 / 274 | Authenticate on `rgs_url`; invalid URL shows an error | PASS. The scheme is added only when missing, and `example.com` shows "session could not be authenticated". |
| 183 / 242 / 187 | Play request, bet levels from authenticate, active-round bet restored | PASS (browser suite). |
| 275 | No Stake Engine loader | PASS. The game has its own loading screen with a progress bar. |
| 213 | Title | PASS. "The Last Petal" contains no restricted terms. |
| 219 / 273 | Currencies and sub-cent payouts | PASS. USD, EUR, CAD, MXN, JPY, USDT, BTC (6 dp), SC/GC follow Stake's table; small payouts widen decimals. |
| 221 | No end-round for 0× | PASS. Skipped when inactive or `payoutMultiplier`/`payout` is 0. |
| 222 | No play without balance | PASS. The button is disabled and "Insufficient balance" is shown. |
| 228 / 104 / 31 / 107 | Space bar, autoplay confirm, >2× confirm, mute all sound | PASS. Space spins even with focus on a bet-bar button (Turbo, Auto, −/+, Bonus) and never presses that button. The speaker in the header mutes everything; Settings has separate Music and Sound effects switches. |
| 227 / 193 / 195 / 194 / 223 | No scroll; 1024×576, 400×225, 800×450, 425×812; no double-tap zoom | PASS (screenshots checked). |
| 25 / 24 / 26 / 27 / 29 / 235 / 185 | Rules: RTP and max win per mode, paytable, lines, mode costs, free spins/no retrigger, controls guide, disclaimer | PASS. Values come from the math reports. |
| 239 / 240 | English; unknown `lang` falls back | PASS (17 languages, 274 checks). |
| 77 / 78 / 225 / 188 | Social mode wording, SC/GC, mode names, replay | PASS. A DOM scan with `social=true&currency=XSC` (main screen, after a spin, every rules tab, settings, bet list, Bonus and its confirmation, autoplay, replay) finds no restricted words and no "$". The painted English "BONUS BUY" banner is not used in social mode (text baked into images counts). |
| 171–174 / 243 | Replay: loads, plays, play again, shows cost, popout S | PASS on the built files against a faked replay server: no wallet calls, footer shows bet, purchase multiplier and real cost (e.g. "$1.00 · 359× · $359.00"), fits and plays at 400×225, 800×450, 1024×576 and 425×812. A real Stake replay is still to be tried. |
| 217 | No child-like characters | **NEEDS A HUMAN: high risk.** The Bloom traveler (main character, reel symbol, bonus card) can read as a teenager. Consider redrawing him as clearly adult (taller proportions, older face, stubble). |
| 253 | Distinct from existing titles | NEEDS A HUMAN. Characters, Wild, Scatter, rooms and gifts are the owner's art; low symbols, cabinet, buttons and Bonus Buy backdrops were drawn in code by Claude (AI) for this game; the music was composed in code for this game and is played, like the effects, by public-domain recordings of real instruments and objects (listed in `static/audio/CREDITS.txt`). The count sounds borrowed from Fluppy Flight are gone. |

## 4. Before you press Submit

In the game description, do not write that the art is "not AI-generated": several character clips were made with a video generator, and since December the low symbols, frames and backdrops were drawn, and the music and effects written, by an AI assistant in code.

1. Upload the front end, publish it, and **select the new version** in Studio before pressing Submit. Launch the game from Studio. Play a normal spin, a win, a Bonus Buy, and a reload mid-feature, with the sound on.
2. Use Studio's **Social Mode** toggle and play once.
3. Open one replay per mode with the IDs above.
4. Build the 3:4 and 16:9 tiles.
5. Decide on the Bloom traveler artwork (guideline 217).

Reviewer star ratings are subjective. Nothing here guarantees the 6/9 points, but every written requirement that can be checked in code passes on this version.
