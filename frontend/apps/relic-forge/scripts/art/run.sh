#!/bin/bash
# Redraw every generated picture of the game. Needs Node, Chrome, playwright-core (npm install --prefix . --no-save playwright-core),
# Python (Pillow, numpy, opencv). Set CHROME_PATH if Chrome is not in /usr/bin. Takes about four minutes.
set -e
export PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
for w in bloom blight; do
  node render.mjs ./$w.mjs out 720 0     # the five props at rest
  node render.mjs ./$w.mjs anim 259 24   # and their winning action, 24 frames
done
node render.mjs ./buttons.mjs btn 400 0  # Spin, Stop and the round knobs
node renderui.mjs                        # cabinet, corners, reel paper, card frames and tiles
node renderscenes.mjs                    # the six Bonus Buy backdrops
python3 extract.py                       # characters from the owner's full-size drawings
python3 busts.py 1116 0                  # portraits on the reels
python3 busts.py 1008 24                 # and their winning action, drawn large: at its own size the outline has steps
python3 room.py
python3 pack.py
echo "Now start 'pnpm dev' and run: node motion-blur.mjs && python3 motion-blur.py"
