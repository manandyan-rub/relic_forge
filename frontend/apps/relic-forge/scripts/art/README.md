# Art pipeline

What is whose:

- **The owner's drawings** (`art/sources`): the six characters, Wild, Scatter, both rooms, the logo, the gifts and all character
  films. The scripts here only crop, grade, outline and gently warp them; no character is repainted.
- **Drawn in code by Claude (AI)**, as vector pictures in these files: the ten low symbols and their winning actions
  (`bloom.mjs`, `blight.mjs`), the cabinet, corners, card frames and tiles (`frames.mjs`), the buttons (`buttons.mjs`)
  and the six Bonus Buy backdrops (`scenes.mjs`). They share one kit (`kit.mjs`): ink line, light from the top left, shading.

`./run.sh` rebuilds everything into `static/art`. The previous low symbols were cut from the characters' costumes: the finished
pictures are in the git history (`last-petal-rebuild`), and the drawings they came from are still in `art/sources`.

Checked on 24 December 2026 from a fresh checkout: every file it writes is byte for byte the one in `static/art`.
The Cursed Axe and the characters' winning action were drawn again later that day on another computer, so those files differ in a
few bytes from a rebuild.
