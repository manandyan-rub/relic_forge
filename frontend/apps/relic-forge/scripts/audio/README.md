# Sound pipeline

All music and effects of The Last Petal are written as notes in these scripts, played by FluidSynth with
the FluidR3 GM soundfont (MIT licence, see `static/audio/FluidR3-LICENSE.txt`) and mixed in numpy. No
sound is taken from another game or library track.

```bash
sudo apt install fluidsynth fluid-soundfont-gm ffmpeg
pip install -r requirements.txt
python3 music.py    # six seamless loops
python3 sfx.py      # one effect file per world, with a cue map
python3 check.py    # loudness, notes and hit times of every effect
python3 encode.py   # static/audio/*.mp3 and src/petal/audio-map.json
```

| File | What it is |
| --- | --- |
| `bloom-bed`, `bloom-tune` | Storybook waltz, D major, 108 BPM. The two layers have the same length and run in step. |
| `bloom-feature` | The same melody at 150 BPM, a whole tone higher, for Free Spins. |
| `blight-bed`, `blight-tune` | Slow, withered answer in D minor, 84 BPM. |
| `blight-feature` | Its Free Spins version, 132 BPM. |
| `sfx-bloom`, `sfx-blight` | 24 cues per world. The first click in the file only cancels the decoder's delay. |

Every music file has half a second of its own loop before and after the loop, so `loopStart`/`loopEnd`
in `src/petal/soundtrack.ts` are seamless whatever delay a browser's MP3 decoder adds.
