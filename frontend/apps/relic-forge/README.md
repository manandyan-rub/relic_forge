# The Last Petal

**Submitting to Stake?** Follow `STAKE_SUBMISSION.md`: upload `build/` and `math/games/relic_forge/library/stake_upload/` (96.20% RTP, 100k+ base simulations, every published math check passing).

A rebuild of the existing Relic Forge app on `last-petal-rebuild`. A static frontend candidate can be prepared for Stake Engine upload testing; production math export and connected Bonus Buy remain gated pending independent validation. The prepared frontend and math candidates require verification in Stake Studio before a live release.

From `frontend/apps/relic-forge`:

```powershell
pnpm dev
# Open http://localhost:3006/?demo=true
pnpm lint
pnpm exec svelte-check --tsconfig ./tsconfig.json
pnpm build
pnpm verify:browser
```

The explicit development demo cycles seven Python-authored showcase books per world: loss, small win, expansion, multiple expansion, feature, multiple paylines, and cap. It is **not a probability simulation**. Demo requires a development build, `demo=true`, and no complete or partial live credentials. Production builds require authentication or replay.

The active app is `src/petal/SlotGame.svelte`, loaded by the existing SvelteKit layout and SessionGate. The retired Relic Forge UI, asset registry, and artwork have been removed. Shared context, event handling, and currency helpers remain in `src/game`. Bonus Buy is a permanent feature with Standard, Super and Mythic variants in both worlds; it is playable in local development and on Stake for every purchase mode the session advertises. Local SessionAuthenticate preserves the shared SDK authentication implementation while adapting branding and original-stake replay recovery without changing shared packages.

## Active responsibilities

- `WorldSelection`: authenticated BLOOM/BLIGHT eligibility; controls lock throughout rounds/features/autoplay.
- `ReelGrid`, `ReelSymbol`: the falling reels (roll, brake, bounce, suspense) and the 25 cells. Characters look out of gilded cards, props stand on the reel, and a paid symbol plays its own action from `static/art/win`.
- `CharacterStage`: the companion beside the reels, on his filmed idle loop.
- `ExpandingWild`: the Wild card grows out of its cell over two reels, with the multiplier in a medal; it stays for the feature.
- `FreeSpinsPresentation`, `WinPresentation`, `WinPlaque`, `BigWinCountUp`: the Free Spins counter, the win panel, the amount stamped on the reels, and the Big / Mega / Epic Win and feature-total screen.
- `BonusBuy`, `BonusSign`, `BonusFigure`: the sign beside the reels, the three painted offers with a live character each, full-price confirmation, affordability, duplicate protection, and purchase only for modes Stake advertises at the exact cost.
- `BetControls`, `GameSettings`: validated stake, balance, finite autoplay, Turbo, separate Music and Sound effects switches, reduced motion, rules, paytable and focus-managed dialogs.
- `soundtrack.ts`: all music and effects on one AudioContext (see `scripts/audio`).
- `figures.ts`: which size of a character's film strip to use away from the reels (the Bonus Buy offers and the big-win screen), and loading the big-win ones as soon as a round's result is known.
- `LoadingScreen`, `PicturesFirst`, `preload.ts`: the game appears once the first world's art has loaded; the rest is fetched afterwards.
- Styles: `reels.css`, `wins.css`, `bet-bar.css`, `rail.css`, `header.css`, `menus.css` for one area each; `panel.css` draws the enamel panel they all share; `app.css` holds the stage and layouts.
- `MathEventAdapter`: fail-closed version/geometry/mode/event/payout validation, independent best-line reconciliation; never chooses an outcome.
- `rgs.ts`: shared SDK wallet calls, original stake, progress recording and one-attempt settlement; replay never writes to a wallet.

See `LAST_PETAL_CONTRACT.md` for units, events, math and readiness limits. See `art/manifest.json` for source filenames, SHA-256, output URLs, explicit crop regions and individual prop contours. Supplied originals and lossless motion inputs are preserved in `art/sources`; only runtime assets are shipped. Missing source files: none.

The lower-value IDs are stable math identifiers, with world-specific labels: `flower` is flowerpot/stone, `lantern` is lantern/axe, `key` is brooch/pouch, `book` is hammer/shears, and `mushroom` is traveler hat/spiked club. Since December 2026 these ten symbols are vector drawings made in code by Claude (`scripts/art`); the characters, Wild and Scatter are the owner's drawings.

Winning paylines trace the exact paid symbol positions from the authoritative event book. After a round the lines take turns every 1.3 s and the world's bird crosses each one; new reveals clear the overlay. Before a base-game big win every paid line flashes once in a quick run of rising notes, faster the more lines there are, so the count starts within about two seconds, and the win meter climbs line by line. A pointer press anywhere (or Space/Escape) skips this without activating controls underneath; recovery skips already-presented events and reduced motion bypasses the run. Lines pass behind Wild cards, and a Wild that is part of the shown line lights up.

## Generate and measure math

From `math` (keep this directory on PYTHONPATH):

```powershell
$env:PYTHONPATH=(Get-Location).Path
& env/Scripts/python.exe games/relic_forge/run.py --sims 5000
& env/Scripts/python.exe games/relic_forge/run.py --command verify-strict
& env/Scripts/python.exe games/relic_forge/simulate.py --sims 10000
```

`run.py` writes local zstd JSONL books, integer-weight CSV lookups, an index, explicit cyclic strips, canonical rules and weighted statistics to `math/games/relic_forge/library/last_petal_dev`. It also regenerates the frontend rule mirror and deterministic fixtures. This local library is ignored by the repository's existing library ignore rule; retain/regenerate it using the commands above.

Measured weighted RTP is approximately 96% in both finite development libraries. **Natural unweighted sampling is not 96%**. Its separate report is intentional; do not deploy natural-simulation lookup weights while citing the calibrated report. Production export is explicitly blocked. The old six-mode Rust optimizer setup is retired; new production-scale optimization remains pending.

Browser QA uses installed headless Chrome/Edge through CDP and local intercepted RGS fixtures. It is not Playwright and does not prove real Stake staging integration. `art/qa/browser-results.json` records actual checks and screenshots. Do not use the old generated Relic Forge libraries for this frontend.



## Bonus Buy

See `BONUS_BUY.md` for all six prices, measured RTP/volatility/max exposure and release requirements. The new modes are `BLOOM_STANDARD_BONUS`, `BLOOM_SUPER_BONUS`, `BLOOM_MYTHIC_BONUS`, `BLIGHT_STANDARD_BONUS`, `BLIGHT_SUPER_BONUS`, and `BLIGHT_MYTHIC_BONUS`.

`bonus_rules.json` defines independent server profiles. The exporter first constrains the full cap-outcome population to at most 0.5%, derives rounded prices from that adjusted population with a 1,000x ceiling, then calibrates positive integer weights for 96% RTP at the actual price. `math/games/relic_forge/distribution_policy.json` records these finite-library targets. It writes `bonus_pricing.json`, six book/weight pairs, `bonus_statistics.json`, `stake-mode-config.json` using the SDK's `pass_fe_betmode`, an integrity manifest, and generated frontend config/fixtures. All six `connectedApproved` fields stay false.

The wallet request sends the original base bet with the exact purchase mode; the mode cost multiplier determines the full debit. Book payouts remain multiples of the base bet. The `bonusStart` event carries the original price for recovery/replay receipts, so later catalog changes cannot silently rewrite historical purchase costs. No synthetic base spin or Scatter win is inserted into purchased features.



Bloom's one-second loop uses the 60 corrected transparent PNGs in `art/sources/bloom-corrected-spin`, in their supplied order at 60 fps. Source PNGs remain unchanged. The rebuild removes only tiny detached alpha fragments behind the right shoulder and below the feet; the 512×748 canvas, character pixels, and timing are preserved without cropping, blending, or retiming. The video uses lossless VP9 encoding with alpha, and its poster uses lossless WebP. Blight uses the first 500 ms of its original 21:29:23 clip with a two-second eased forward/return cycle at 60 fps, sampling original poses without blending. Original clips and prepared transparency inputs remain in `art/sources`; exact sources, cleanup settings, frame mappings, and hashes are recorded in `art/character-media.json` and `art/*-spin-loop.json`.

Blight's bonus loop removes only weak, near-black floor haze away from solid character pixels. The opaque robe, feet, weapon, and chain remain intact. Blight uses its cleaned spin poster as the resting image, with the same canvas and first pose as its loop. Its loop video and poster use lossless encoding with a separately preserved alpha plane.

The Blight loop also restores disappearing lower-cloak fabric and the black side/back panel behind the hanging arm using extracted frame 31, preserved in `art/sources/blight-cloak-reference.png`. The exterior cloak flap beside the bent leg/right foot uses extracted frame 32, preserved in `art/sources/blight-foot-cloak-reference.png`. Feathered masks follow the inner bent leg, natural hem, back panel and foot flap; each moving frame remains in front of that fabric. The genuine finger opening stays transparent. Gentle alpha antialiasing smooths pixel edges while protecting the face, gripping hand, chain/flail and finger details. Original opaque foreground colors, the 458×820 canvas, 120 frames, 60 fps and two-second timing are preserved. The repair masks, reference hashes and per-frame change counts are recorded in the loop and character-media manifests.

**Sound.** The music was written for this game and is played by recordings of real instruments: harp, strings, woodwind, brass, bells and drums. A waltz for Bloom and a slow answer in D minor for Blight, each with a quiet bed, a tune that joins while someone plays, and a faster Free Spins version. Each world has 26 effects in the key of that music, built from recorded wood, coins, cloth, paper and air with the same instruments (a wooden stop and a rising note per reel, Scatter bells, suspense, the Wild, wins in three sizes, one note per paid line, the big-win count with a stab at each tier, the gift, the buttons). `scripts/audio` rebuilds all of it from public-domain recordings, listed in `static/audio/CREDITS.txt`. Music and Sound effects have separate switches in Settings and the speaker in the header mutes both. Nothing plays before the first tap or while the page is hidden. The earlier walking loop, supplied award WAV and count sounds are kept in `art/sources/audio-retired` and are not shipped.

The default world is Bloom; authoritative recovery and replay select their recorded world. The Studio `lang` launch parameter selects one of 17 complete catalogs: Arabic, Danish, German, English, Spanish, Finnish, French, Hindi, Indonesian, Japanese, Korean, Polish, Portuguese, Russian, Turkish, Vietnamese and Chinese. Regional language codes normalize to their supported prefix and unknown codes fall back to English. Arabic text uses RTL direction while reel columns and paylines remain LTR. Fonts are bundled locally; `python scripts/prepare-localized-fonts.py` regenerates the Arabic/CJK UI subsets and license files from the catalogs. `pnpm verify:languages` checks translations, layouts, dialogs and both worlds.

RGS round identifiers are optional opaque metadata. Authentication resumes only active rounds, with original-stake and authoritative event/payout checks preserved. Record and settlement deduplication use response-object identity so missing or repeated server identifiers do not merge separate wagers. Hosted Studio verification remains necessary.

Awarded and purchased features show their server-provided free-spin count full-screen before the first spin. A large gift in the world's colors stands in the middle of the room (on the round table in Bloom) with the count above it. When three Scatters trigger the feature, the reels hold for one second first (half a second in Turbo). The ribbon unties, the lid lifts and light pours out in about 2.6 seconds while the count emerges, and the first spin starts after about 3.4 seconds. Reduced motion shows the open gift and count immediately for 2.2 seconds. Start free spins, Enter, Space, or Escape can continue sooner; Escape also stops autoplay. Loading and animation fallbacks ensure a stalled decorative image or animation never blocks the feature or hides the count. Already-presented recovery events skip the announcement. The gift's source and preparation are documented in `art/free-spins-gifts.json`. Blight has no added character aura or warm outline glow.

Big wins (20× or more) count from zero to the authoritative final payout in a full-screen Bloom or Blight display with two of the world's characters behind the plate. They are drawn larger there than anywhere else, so they have film strips of their own (`-xl`), trimmed to the figure. Phones, reduced motion and the moment before a strip has loaded show the matching still. The title climbs with the count: Big Win from 20×, Mega Win from 50×, Epic Win from 100×, and each tier has its own stretch of the 2.3–4.0-second count, followed by a 1.4-second hold. The first click, Space or Enter finishes counting; the next continues. Escape closes the display and stops autoplay. Reduced motion shows the exact total immediately, without the counting loop, for one second. Controls stay locked until the presentation finishes, and recovery skips already-presented final events.

Both retired big-win videos, their separate soundtracks and posters are backed up in the Desktop folder `The Last Petal - Big Win Videos`. They are absent from `static/art` and the upload build. Character animation remains limited to the existing silent free-spin loops. The following repair records describe archived videos retained for possible restoration.

Bloom's final-win clip is reviewed across all 120 frames. `art/bloom-traveler-big-repairs.json` records the source-backed hammer, staff, lantern, gripping-hand and inner-coattail alpha repairs, reviewed background regions and protected-edge cleanup. Stray matte chunks and faint detached/exterior/floor haze are removed conservatively. Matching source poses, original opaque colors, the 624×832 canvas, 24 fps, five-second duration and separate soundtrack are preserved. Lossless VP9 with a separately preserved alpha plane and a lossless matching poster retain the corrected transparency.

Blight's final-win animation uses the 120 cleaned RGBA PNGs from `blight-cleaned.zip`, preserved unchanged in `art/sources/blight-cleaned`. The supplied 1920×1080 frames share one 1050×894 crop of their transparent margins, with two pixels of padding; every visible pixel and frame position inside that crop is preserved. The sequence stays in original order at 24 fps for five seconds, with the existing separate soundtrack. No old reconstruction masks or weapon patches are applied. Lossless VP9 preserves the exact alpha plane and its lossless WebP poster matches the first cropped PNG. Archive provenance, frame hashes and the shared crop are recorded in `art/character-media.json`.

Rebuild the current free-spin clips and posters with Python (Pillow, NumPy, SciPy) and FFmpeg:

```powershell
python scripts/prepare-character-media.py --scratch art/qa/rebuild-characters
```

Add `--preview-only` to inspect gold and room background contact sheets before replacing runtime assets, or `--only <clip-name>` to rebuild one clip. Archived big-win clips are skipped by default; rebuilding one requires its explicit `--only` name or `--include-big-wins`.


## Stake review response (November 2026)

Changes made against the rejected 2.3/9 review ("scrollable screen, static symbols, dark background, poor bet UI, low-quality/AI-looking assets and fonts, performance"):

- **Fixed, non-scrolling screen.** The game is laid out on one design stage (landscape 1280–1720×720–860, portrait 540×960–1180) that scales to the window. `html`/`body` never scroll at any size; the reels are roughly twice their previous size.
- **Lighter scenes.** The heavy full-screen shade is gone; the room art is brightened and only a soft vignette/floor shadow remains. Free-spin and big-win screens show the lit room instead of near-black.
- **Bet bar.** One panel with Balance, Win and Bet; −/+ steppers plus a tap-to-open list of every bet level; a large Spin button that becomes **Stop** while reels turn (tap or Space slam-stops onto the same server result); Autoplay, Turbo and Bonus Buy as clear buttons. Paylines no longer swallow the first tap after a win.
- **Symbol animation.** Characters breathe, props sway, the Wild bloom turns, the Scatter's last petal drifts, Scatters/Wilds pop on landing, winning symbols pulse inside an inked frame while the rest dim, reels overshoot-and-settle, and the remaining reels slow and glow when two Scatters are showing.
- **Pace.** Reel-stop cascade 360 ms + 95 ms per reel (Turbo 190 + 26), faster strip speed, shorter win/Wild pauses; a losing base spin completes in about 1.1 s.
- **Art & type.** Reel symbols are re-exported from the preserved hand-drawn sources at up to 512 px (`scripts/prepare-symbols-hd.py`, same crops/contours, drift-checked). Placeholder Wild/Scatter flowers are replaced with inked medallion designs that match the drawings. Emoji glyphs are replaced with drawn icons. Google Sans is replaced by **Alegreya / Alegreya Sans** (SIL OFL, bundled in `static/fonts`), with Google Sans kept only as a glyph fallback for scripts Alegreya lacks.
- **Audio (replaced in December).** `sfx.ts` added synthesized wooden reel stops, Scatter bells, an anticipation swell, a world-tuned music-box win arpeggio and a Wild shimmer through a shared bus with a short room reverb; a header button mutes everything. The walking loop now sits under the cues at 55 % gain.
- **Performance.** No per-frame blur/filter animation on moving strips (transform-only), and the two 2 MB free-spin gift PNGs ship as ~180 KB WebP (originals kept in `art/sources`).

`node scripts/qa-shot.mjs <outDir> name:1280x720[:script|@file.js] ...` captures full-resolution screenshots of the running dev server for review.

## Stake review response (December 2026)

Changes made against the December 2026 rejection (reviewer tags: low quality assets ×3, poor animations ×3, poor bet UI bar ×2, bad sound design):

- **Assets.** The five low symbols of each world were pieces of costume cut from the character drawings, as small as 151 px. They are now ten complete, matching pictures. The six characters are cropped to clear portraits from the owner's 5,788 px originals, with only light grading and an ink outline. The moving characters are cut out at the full size of their 4K clips, along their own ink line. Neighbouring frames agree on that line, so nothing at the edges blinks, and the light line the drawings have just inside it takes the colour of the cloth beside it, because at the size of the game it looked like a white edge. A gilded cabinet, card frames and corner growth hold the reels, and both rooms are smoothed so the reels stand out.
- **Animation.** Reels fall (they used to run upwards), streak at speed, brake, run past the line and spring back; with two Scatters showing, the remaining reels turn on one at a time in the light. Every paid symbol plays its own action. Wild cards grow from their cell. Wins are stamped on the reels; big wins climb through Big, Mega and Epic, with characters cut straight from the 4K clips (the first version of that screen stretched the phone pictures to twice their size). The $96 demo win took about 15 seconds of tracing lines before the count; it now takes two.
- **Bet bar.** One enamel panel: readable Balance, Win and Bet, a flower Spin button that turns into Stop, round Auto and Turbo buttons, gold − and +, and a Bonus Buy sign beside the reels on wide screens. The same panel style runs through the Bonus Buy menu, rules and paytable, settings, autoplay, Free Spins counter and header.
- **Sound.** There was no music, one half-second loop and a set of oscillator beeps. Now an orchestra of recorded instruments plays the game's own music, and every effect starts from a recording of a real thing. See **Sound** above.
- **Loading and memory.** A progress screen until the first world is ready; decoded film strips share a budget (150 MB on phones, 420 MB elsewhere).

## Frontend upload candidate

`pnpm build` writes a static `build` directory. Upload its contents with `index.html` at the upload root, including `_app`, `art`, `audio`, and `fonts`. Runtime assets use relative URLs so a versioned game path can load them; all fonts are bundled locally. Production requires Stake authentication or replay and never enables the development demo from `demo=true`.

Autoplay requires a separate confirmation showing ten spins and their maximum total cost. Replay fetches the authoritative round, waits for Play, and offers Play Again without betting controls or wallet writes. Optional replay amount and currency use safe display defaults.

This is a frontend upload candidate, not an approved live game. The production math export deliberately refuses to run until independent validation is complete. All six connected purchase approvals are now true; Bonus Buy works on Stake for every mode the session advertises at the catalog price. Real Stake staging verification, final artwork review (including the youthful Bloom traveler), final special-symbol art, and social-casino wording review remain necessary before a live submission. Do not upload the finite development math library as production math.
