# Sound pipeline

The music of The Last Petal is written as notes in `music.py` and played by recordings of real instruments.
The effects in `sfx.py` are built from recorded wood, coins, cloth, paper and air with the same instruments.
The melodies and the finished effects are this game's own; the raw recordings under them are free for anyone to use.

```bash
pip install -r requirements.txt   # and ffmpeg on the path
python music.py need   # fetch the instrument recordings (about 420 MB, once; the effects fetch 150 MB more)
python music.py        # six seamless loops
python sfx.py          # one effect file per world, with a cue map
python check.py        # loudness, hit times and notes of every effect, seams of every loop
python encode.py       # static/audio/*.mp3 and src/petal/audio-map.json
```

The recordings are kept in `~/.cache/last-petal-audio`, or in the folder named by `AUDIO_SOURCES`; the rendered
WAV files go to `out` inside it, or to `AUDIO_OUT`. Neither belongs in the repository.

| File | What it is |
| --- | --- |
| `bloom-bed`, `bloom-tune` | Storybook waltz, D major, 108 BPM: harp and strings with a thrush outside the window; vibraphone, flute and clarinet carry the tune. The two layers have the same length and run in step. |
| `bloom-feature` | The same melody at 150 BPM, a whole tone higher, for Free Spins, with the whole orchestra. |
| `blight-bed`, `blight-tune` | Slow, withered answer in D minor, 84 BPM: low strings, kettledrum, wind and a far owl; bassoon, violin and small bells. |
| `blight-feature` | Its Free Spins version, 132 BPM. |
| `sfx-bloom`, `sfx-blight` | 26 cues per world. The first click in the file only cancels the decoder's delay. |

Every music file has half a second of its own loop before and after the loop, so `loopStart`/`loopEnd`
in `src/petal/soundtrack.ts` are seamless whatever delay a browser's MP3 decoder adds.

`engine.py` is the orchestra: it reads the libraries' maps, cuts every recording to its attack, tunes it by its own
measured pitch, brings it to one loudness and places it in a hall. `sources.py` lists the other recordings.

## Where the recordings come from

| Source | Used for | Terms |
| --- | --- | --- |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | strings, woodwind, brass | CC0 |
| [Versilian Community Sample Library](https://github.com/sgossner/VCSL) | harp, bells, vibraphone, marimba, drums, cymbals | CC0 |
| Kenney: RPG, Casino and Impact audio | wood, coins, counters, pages, cloth, creaks | CC0 |
| Ben Burnes: Organic Wooshes, Toolbox Rummaging, Smol Mechanisms, Books Paper Writing | air, a wooden thunk, a ratchet, a page | CC0 |
| US National Park Service sound galleries | thrush, wind, owl, wind in trees | public domain; please credit the National Park Service |

`static/audio/CREDITS.txt` ships the same list with the game.
