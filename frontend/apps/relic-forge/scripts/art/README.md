# Art pipeline

What is whose:

- **The owner's drawings** (`art/sources`): the six characters, Wild, Scatter, both rooms, the logo, the gifts and all character
  films. The scripts here only crop, grade, outline and gently warp them; no character is repainted.
- **Drawn in code by Claude (AI)**, as vector pictures in these files: the ten low symbols and their winning actions
  (`bloom.mjs`, `blight.mjs`), the cabinet, corners, card frames and tiles (`frames.mjs`), the buttons (`buttons.mjs`)
  and the six Bonus Buy backdrops (`scenes.mjs`). They share one kit (`kit.mjs`): ink line, light from the top left, shading.

`./run.sh` rebuilds everything into `static/art`. The previous low symbols, cut from the characters' costumes, are in the
git history and in `art/sources/symbols`.

Checked on 24 December 2026 from a fresh checkout: every file it writes is byte for byte the one in `static/art`.
