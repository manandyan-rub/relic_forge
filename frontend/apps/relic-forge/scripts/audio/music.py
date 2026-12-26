"""The music: Bloom, a storybook waltz in D major, and Blight, its withered answer in D minor. Each has a quiet
bed, a tune that joins while someone plays, and a faster version for Free Spins."""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import soundfile as sf
from engine import *
from sources import NATURE

BLOOM_CHORDS = 'Dmaj9 Bm7 Gmaj7 A7sus F#m7 Bm7 Em9 A7 Dmaj9 Bm7 Gmaj7 Gm6 D/F# B7 Em7 D6 Gmaj7 A/G F#m7 Bm7 Em7 A7 Dmaj7 D7 Gmaj7 Gm6 D/F# Bm7 E7 A7sus A7 Dadd9'.split()
BLOOM_A = '''F#5:1 A5:.5 B5:.5 A5:1 | F#5:1.5 E5:.5 D5:1 | B4:1 D5:.5 E5:.5 G5:1 | E5:2 A4:.5 D5:.5 |
A5:1 C#6:.5 B5:.5 A5:1 | F#5:1 D5:1 F#5:1 | G5:1 F#5:.5 E5:.5 B4:1 | C#5:2 E5:1'''
BLOOM_A2 = '''F#5:1 A5:.5 B5:.5 D6:1 | D6:1 B5:.5 A5:.5 F#5:1 | G5:1 B5:1 D6:1 | Bb5:2 G5:1 |
A5:1 F#5:.5 G5:.5 A5:1 | D#5:1 F#5:1 A5:1 | G5:1 E5:.5 D5:.5 B4:1 | D5:2 -:1'''
BLOOM_B = '''B4:2 D5:1 | C#5:2 E5:1 | A4:1 C#5:1 E5:1 | D5:2 F#5:1 | G5:1.5 F#5:.5 E5:1 | C#5:1 E5:1 G5:1 | F#5:2 E5:1 | D5:1 E5:.5 F#5:.5 A5:1'''
BLOOM_C = '''B5:1 A5:.5 B5:.5 D6:1 | Bb5:1 A5:.5 G5:.5 E5:1 | F#5:1 A5:1 D6:1 | D6:1 B5:1 F#5:1 | G#5:1 B5:1 E5:1 | A5:2 G5:1 | C#5:1 E5:.5 G5:.5 A5:1 | A5:1.5 F#5:.5 E5:1'''
BLIGHT_CHORDS = 'Dm Dm/C Bbmaj7 A7 Dm Gm6 Edim7 A7b9 Bbmaj7 F/A Gm7 D/F# Gm Bbdim7 Dm/A A7'.split()
BLIGHT_A = '''D4:1.5 F4:.5 A4:1 G4:.5 F4:.5 | E4:1.5 D4:.5 E4:2 | F4:1 D4:1 Bb3:1 D4:1 | C#4:3 -:1 |
A4:1.5 Bb4:.5 A4:1 F4:1 | G4:1 Bb4:1 E4:2 | G4:1 Bb4:.5 C#5:.5 E5:2 | C#5:2 A4:2'''
BLIGHT_B = '''D5:1.5 C5:.5 Bb4:2 | A4:1.5 G4:.5 F4:2 | G4:1 A4:1 Bb4:1 D5:1 | A4:3 F#4:1 |
G4:1 Bb4:1 D5:1 G5:1 | E5:1 G5:1 Bb4:2 | F5:1 E5:.5 D5:.5 A4:2 | C#5:2 E5:1 A4:1'''
bars = lambda text: ' '.join(text.replace('|', ' ').split())


def held(parts, chords, length, centre, vel, tie=2, voices=4):
    """A section holding chords: whoever has the same note in the next chord keeps it, as players do."""
    before = None; open_ = {}; events = []
    for i, c in enumerate(chords):
        before = voicing(chord(c)[0], centre, before, voices); now = {}
        for k, n in enumerate(before):
            if n in open_ and open_[n][2] < tie: e = open_[n]; e[1] += length; e[2] += 1
            else: e = [i * length, length, 1, n, k]; events.append(e)
            now[n] = e
        open_ = now
    for b, d, _, n, k in events:
        for part, low, high in parts:
            if low <= k < high: part.add(b, d, n, vel, True)


def bloom(free_spins=False):
    fs = free_spins; bpm = 150 if fs else 108; n = len(BLOOM_CHORDS); P = {}
    def new(key, *a, **k): P[key] = Part(*a, **k); return P[key]
    harp = new('harp', 'harp', -25.5 if not fs else -27.5, -.32, .34, live=5); cellos = new('cellos', 'cellos', -29.5, .28, .42, loose=.012, live=2); violas = new('violas', 'violas', -29.5, -.12, .42, loose=.012, live=2)
    pizz = new('bass', 'basses-pizz', -26, .08, .18, hi=5200, live=3); bass = new('basses', 'basses', -34, .1, .3, live=2); glow = new('glow', 'vibesbow', -33, .2, .6, live=2)
    for i, c in enumerate(BLOOM_CHORDS):
        b = i * 3; pcs, low = chord(c); up = rising(c, 50)
        for j, k in enumerate((0, 2, 3, 4, 3, 2)): harp.add(b + j * .5, 1.4 if j else 2.2, up[k], (62 if i < 16 else 66) + (12 if j == 0 else 0) - (4 if j % 2 else 0) + (3 if j == 3 else 0))
        r = near(low, 40); pizz.add(b, 1.6, r, 84 if i % 2 == 0 else 76); bass.add(b, 2.9, r, 60, True)
        if i % 4 == 3: pizz.add(b + 2, .9, near((low + 7) % 12, 43), 64)
        if 16 <= i < 24 or fs: glow.add(b, 3, [near(p, 69) for p in pcs[1:3]], 60)
    held([(cellos, 0, 2), (violas, 2, 5)], BLOOM_CHORDS, 3, 61, 62 if not fs else 74)
    for p in (cellos, violas): p.swell(0, 24, -3, -1).swell(24, 48, -1, 0).swell(66, 96, 0, -3)
    bed = dict(P); P.clear()

    off = new('off', 'violas-pizz', -30.5 if not fs else -29, .3, .3, live=5); off2 = new('off2', 'violins-pizz', -31 if not fs else -29.5, -.3, .3, live=5); cel = new('cel', 'vibes', -24, -.05, .36, live=4); top = new('top', 'glock', -30.5, .1, .5, live=4)
    flute = new('flute', 'flute', -23.5, -.16, .36, live=4); clar = new('clar', 'clarinet', -24.5, .2, .34, live=4); vln = new('vln', 'violins', -31, -.25, .42, loose=.012, live=3); spark = new('spark', 'glock', -31, .38, .6, live=4)
    before = None
    for i, c in enumerate(BLOOM_CHORDS):
        before = voicing(chord(c)[0], 69, before, 3)
        for q in (1, 2): off.add(i * 3 + q, .4, before[:2], 66 if q == 1 else 56); off2.add(i * 3 + q, .4, before[2:], 66 if q == 1 else 56)
    a, a2, b_, c_ = bars(BLOOM_A), bars(BLOOM_A2), bars(BLOOM_B), bars(BLOOM_C); full = f'{a} {a2}'
    cel.line(0, a, 84, bar=3); top.line(0, a, 58, 1, bar=3); flute.line(24, a2, 84, legato=True, bar=3); cel.line(24, a2, 58, bar=3)
    clar.line(48, b_, 84, legato=True, bar=3); top.line(48, b_, 46, 1, bar=3); flute.line(72, c_, 88, legato=True, bar=3); cel.line(72, c_, 72, bar=3); top.line(72, c_, 52, 1, bar=3); vln.line(72, c_, 70, -1, legato=True, bar=3)
    # the clarinet answers in the long bars, then holds a quiet line under the last tune
    clar.line(9, 'F#4:1 G4:1 A4:1', 60, legato=True); clar.line(21, 'E4:1 F#4:1 G4:1', 60, legato=True); clar.line(33, 'D5:1.5 Bb4:.5 G4:1', 62, legato=True); clar.line(45, 'F#4:1 A4:1 D5:1', 60, legato=True)
    clar.line(72, 'D5:3 D5:3 A4:3 B4:3 B4:3 D5:3 C#5:3 A4:2', 52, legato=True)
    for b, notes in ((11, 'E6 A6 D7'), (23, 'C#6 E6 A6'), (35, 'D6 G6 Bb6'), (46, 'A6 D7 F#7'), (71, 'F#6 A6 D7'), (94, 'A6 E7 A7')):
        for j, x in enumerate(notes.split()): spark.add(b + j * .25, 1.5, x, 64 - j * 5)
    hits = [(i * 3 + q, 'shaker', 58 if q == 1 else 48) for i in range(n) for q in (1, 2)] + [(i * 3, 'triangle', 60) for i in range(0, n, 4)]
    if not fs: return {'bloom-bed': (bed, [], bpm, n * 3, -23.), 'bloom-tune': (dict(P), hits, bpm, n * 3, -22.)}

    # Free Spins: the same melody a whole tone higher, with the whole orchestra
    P.pop('off'); P.pop('off2'); P.update(bed); P.pop('basses'); vln.ev = []; cel.ev = []; top.ev = []; flute.ev = []
    sp = new('sp', 'violins-spic', -27.5, -.3, .3, live=6); sp2 = new('sp2', 'violas-spic', -28.5, .25, .3, live=6); low = new('low', 'cellos-spic', -27, .3, .28, live=5); horns = new('horns', 'horns', -27.5, -.2, .45, loose=.01, live=4); timp = new('timp', 'timpani', -28, .05, .4)
    before = None
    for i, c in enumerate(BLOOM_CHORDS):
        before = voicing(chord(c)[0], 69, before, 3); r = near(chord(c)[1], 45)
        for q in range(6): sp.add(i * 3 + q * .5, .4, before[1:], 84 if q == 0 else 72 if q % 2 == 0 else 60); sp2.add(i * 3 + q * .5, .4, before[:1], 82 if q == 0 else 70 if q % 2 == 0 else 58)
        low.add(i * 3, .6, r, 90); low.add(i * 3 + 1, .4, near((chord(c)[1] + 7) % 12, 50), 64); low.add(i * 3 + 2, .4, near((chord(c)[1] + 7) % 12, 50), 60)
        if i % 8 == 0: timp.add(i * 3, 2, near(chord(c)[1], 47), 84)
        if i % 8 == 7: timp.add(i * 3 + 2, .5, near(chord(c)[1], 47), 66); timp.add(i * 3 + 2.5, .5, near(chord(c)[1], 47), 74)
    flute.line(0, full, 86, 1, legato=True, bar=3); flute.line(48, b_, 80, 1, legato=True, bar=3); flute.line(72, c_, 90, 1, legato=True, bar=3)
    vln.level = -24; vln.line(0, full, 84, legato=True, bar=3); vln.line(48, b_, 78, legato=True, bar=3); vln.line(72, c_, 92, legato=True, bar=3)
    cel.level = -28; cel.line(0, full, 78, bar=3); cel.line(72, c_, 82, bar=3); top.level = -29.5; top.line(0, full, 66, 1, bar=3); top.line(72, c_, 70, 1, bar=3); clar.level = -27
    horns.line(0, 'A4:3 B4:3 B4:3 D5:3 C#5:3 D5:3 B4:3 C#5:3 A4:3 B4:3 B4:3 Bb4:3 A4:3 A4:3 B4:3 A4:3 B4:3 C#5:3 C#5:3 D5:3 B4:3 C#5:3 D5:3 C5:3 D5:3 Bb4:3 A4:3 B4:3 B4:3 D5:3 C#5:3 A4:3', 74, legato=True)
    hits = []
    for i in range(n):
        b = i * 3; hits += [(b, 'bassdrum', 74 if i % 2 == 0 else 64), (b + 1, 'tambourine', 66), (b + 2, 'tambourine', 58)] + [(b + q * .5, 'shaker', 58 if q % 2 else 48) for q in range(6)]
        if i % 8 == 7: hits += [(b + 1 + q * .25, 'snare', 42 + q * 7) for q in range(8)] + [(b + 2.98, 'crash', 78), (b + 2.98, 'swell', 70)]
        if i % 4 == 0: hits += [(b, 'triangle', 66)]
    for p in P.values(): p.shift(2)
    return {'bloom-feature': (dict(P), hits, bpm, n * 3, -18.5)}


def blight(free_spins=False):
    fs = free_spins; bpm = 132 if fs else 84; n = len(BLIGHT_CHORDS); P = {}; a, b_ = bars(BLIGHT_A), bars(BLIGHT_B)
    def new(key, *a, **k): P[key] = Part(*a, **k); return P[key]
    cellos = new('cellos', 'cellos', -27.5, .25, .45, loose=.012, live=2); violas = new('violas', 'violas', -29.5, -.15, .45, loose=.012, live=2, hi=5000); basses = new('basses', 'basses', -29, .1, .3, live=2); timp = new('timp', 'timpani', -29 if not fs else -25, .05, .45); bell = new('bell', 'tubular', -31, .34, .6)
    held([(cellos, 0, 2), (violas, 2, 5)], BLIGHT_CHORDS, 4, 56, 64 if not fs else 84)
    for i, c in enumerate(BLIGHT_CHORDS):
        b = i * 4; pcs, low = chord(c); basses.add(b, 3.95, near(low, 38), 66, True)
        if i % 4 == 0: bell.add(b, 6, near(low, 64), 64)
    for p in (cellos, violas): p.swell(0, 28, -3, 0).swell(40, 64, 0, -3)

    if not fs:
        harp = new('harp', 'harp', -26, -.3, .42, live=5); glow = new('glow', 'vibesbow', -31, .1, .65, live=2)
        for i, c in enumerate(BLIGHT_CHORDS):
            b = i * 4; pcs, low = chord(c); up = rising(c, 45); r = near(low, 43)
            for j, k in enumerate((0, 2, 4, 3, 5, 4, 3, 2)): harp.add(b + j * .5, 1.8, up[k], 62 + (10 if j == 0 else 0) - (5 if j % 2 else 0))
            timp.add(b, 1.6, r, 66); timp.add(b + .5, 1.2, r, 48); glow.add(b, 4, [near(p, 65) for p in pcs[1:3]], 60)
        bed = dict(P); P.clear()
        vc = new('vc', 'cellos-pizz', -27.5, -.25, .32, hi=5200, live=5); bsn = new('bsn', 'bassoon', -23.5, -.1, .36, live=4); vln = new('vln', 'violin', -24, .12, .46, loose=.008, live=4); oboe = new('oboe', 'oboe', -29, .24, .42, live=3); box = new('box', 'toyglock', -30, .28, .6, live=5); cel = new('cel', 'vibes', -30, -.3, .5, live=4)
        for i, c in enumerate(BLIGHT_CHORDS):
            pcs = chord(c)[0]
            for q, k, v in ((0, 0, 82), (1.5, 1, 60), (2, 2, 70), (3.5, 1, 56)): vc.add(i * 4 + q, .9, near(pcs[k % len(pcs)], 45), v)
        bsn.line(0, a, 84, legato=True); vln.line(32, b_, 82, legato=True); bsn.line(32, 'F4:2 D4:2 C4:2 A3:2 Bb3:2 G4:2 F#4:3 D4:1 Bb4:2 G4:2 G4:2 E4:2 D4:2 F4:2 E4:2 C#4:2', 56, legato=True)
        oboe.line(16, '-:4 -:2 Bb4:1 G4:1 E5:4 -:2 C#5:1 E5:1', 62, legato=True); oboe.line(48, 'D5:2 Bb4:2 G4:2 E5:2 D5:2 F5:2 E5:3 C#5:1', 56, legato=True)
        # the little bells answer half a beat late, like something remembered
        box.line(.5, a, 60, 2); box.line(32.5, b_, 48, 2); cel.line(16.25, 'A5:1 F5:1 D5:2 Bb5:1 G5:1 E5:2 -:4 E6:.5 C#6:.5 A5:1 -:2', 60)
        hits = [(i * 4 + q, k, v) for i in range(n) for q, k, v in ((1, 'woodblock', 50), (2.75, 'woodblock-high', 38), (3, 'woodblock', 46))] + [(i * 4 + q * .5, 'shaker', 40 if q % 2 else 48) for i in range(n) for q in range(8)]
        return {'blight-bed': (bed, [], bpm, n * 4, -23.), 'blight-tune': (dict(P), hits, bpm, n * 4, -22.)}

    drive = new('drive', 'cellos-spic', -23.5, .28, .26, live=6); drive2 = new('drive2', 'violas-spic', -25.5, -.25, .28, live=6); deep = new('deep', 'basses-spic', -25.5, .1, .24, live=5); bone = new('bone', 'trombones-stac', -26, .2, .38, live=5); horns = new('horns', 'horns', -23.5, -.22, .44, loose=.01, live=4)
    trem = new('trem', 'violins-trem', -31, -.3, .45, live=3); trp = new('trp', 'trumpets', -25.5, .18, .42, loose=.008, live=4); high = new('high', 'violins', -27, -.28, .44, loose=.01, live=3); box = new('box', 'glock', -31, .28, .55, live=5); cel = new('cel', 'vibeshard', -30, -.2, .45, live=5)
    hits = []
    for i, c in enumerate(BLIGHT_CHORDS):
        b = i * 4; pcs, low = chord(c)
        for q, k in enumerate((0, 0, 1, 0, 2, 0, 1, 0)): drive.add(b + q * .5, .42, near(pcs[k % len(pcs)], 50), 100 if q % 4 == 0 else 78 if q % 2 == 0 else 68); drive2.add(b + q * .5, .42, near(pcs[(k + 1) % len(pcs)], 62), 92 if q % 4 == 0 else 72 if q % 2 == 0 else 62)
        for q, v in ((0, 96), (1.5, 74), (2, 86), (3.5, 72)): deep.add(b + q, .5, near(low, 38), v)
        bone.add(b, .5, [near(low, 43), near(pcs[1], 53)], 92); bone.add(b + 1.5, .35, [near(low, 43), near(pcs[2], 50)], 76); trem.add(b, 4, [near(p, 76) for p in pcs[:3]], 66, True)
        hits += [(b + q, 'bassdrum', v) for q, v in ((0, 100), (1.5, 66), (2, 84), (3, 60), (3.5, 74))] + [(b + 1, 'snare', 66), (b + 3, 'snare', 72)] + [(b + q * .5, 'shaker', 62 if q % 2 else 50) for q in range(8)]
        if i % 4 == 0: timp.add(b, 2, near(low, 47), 96)
        if i % 8 == 7: hits += [(b + 2 + q * .25, 'snare', 44 + q * 8) for q in range(8)] + [(b + 3.98, 'crash', 92), (b + 3.98, 'swell', 84)]
    horns.line(0, f'{a} {b_}', 92, legato=True); trp.line(32, b_, 84, legato=True); high.line(0, a, 76, 1, legato=True); high.line(32, b_, 84, 1, legato=True); box.line(0, f'{a} {b_}', 74, 1); cel.line(0, f'{a} {b_}', 74, 1)
    return {'blight-feature': (dict(P), hits, bpm, n * 4, -18.5)}


# loudness in the mix, place, room
KIT = {'shaker': (-40, .42, .25), 'triangle': (-37, .46, .6), 'tambourine': (-34, .36, .35), 'woodblock': (-35, .4, .45), 'woodblock-high': (-36, -.4, .45), 'snare': (-30, -.08, .4), 'bassdrum': (-30, .04, .35), 'crash': (-31, .15, .5), 'swell': (-34, .1, .5)}


def nature(world, seconds):
    """What lives around the music: a thrush outside the garden window in Bloom, wind and a far owl in Blight."""
    L = int(round(seconds * SR)); T = int(3 * SR); up = np.sin(np.linspace(0, np.pi / 2, T))[:, None].astype(np.float32); out = np.zeros((L, 2), np.float32); far = np.zeros((L + 6 * SR, 2), np.float32); ir = room(2.6, .55, 9, .03, 1.6)

    def steady(pieces, level):   # one recording after another, each melting into the next, the last into the first
        y = pieces[0].copy()
        for x in pieces[1:]:
            if len(y) >= L + T: break
            y[-T:] = y[-T:] * up[::-1] + x[:T] * up; y = np.concatenate([y, x[T:]])
        y = y[:L + T].copy(); y[:T] = y[:T] * up + y[L:L + T] * up[::-1]; y = y[:L]; return y * db(level - loudness(np.concatenate([y, y])))

    def call(name, a, b, at, level, pan, rate=1., lo=300, hi=7000):   # one voice, some way off
        x = filt(filt(read(NATURE[name])[int(a * SR):int(b * SR)], 'high', lo), 'low', hi); f = int(.12 * SR); x[:f] *= up[::T // f][:f]; x[-f:] *= up[::T // f][:f][::-1]
        x = repitch(x, rate); x = place(x * db(level - loudness(x, gate=False)), pan, .5); i = int(at * SR); far[i:i + len(x)] += x

    if world == 'bloom':
        for a, b, at, level, pan in ((2.1, 4., 5.6, -39, .2), (13.2, 15.3, 16.9, -42, .45), (20.6, 22.6, 27.3, -40, .15), (9.2, 11.3, 37.6, -43, .5), (25.6, 27.8, 46.8, -41, .3)): call('thrush1', a, b, at, level, pan, lo=1500)
        wet = .45
    else:
        x = filt(filt(read(NATURE['wind'])[2 * SR:25 * SR], 'high', 110), 'low', 1400); a, b = x, repitch(x[:, ::-1], .93); out += place(steady([a, b, a], -43.), .1, 1.6)
        for a, b, at, level, pan, rate in ((1.8, 3.7, 12.2, -39, -.5, 1.), (3.75, 5.1, 15.2, -41, -.5, 1.02), (1.8, 3.7, 34.6, -43, .55, 1.)): call('owl', a, b, at, level, pan, rate, 250, 2500)
        wet = .9
    w = echo(far, ir) * wet + np.pad(far, ((0, len(ir) - 1), (0, 0))) * .8; return out + fold(w, seconds)


def piece(name, parts, hits, bpm, beats, lufs):
    """Play one piece and close its loop."""
    seconds = beats * 60 / bpm; world = name.split('-')[0]; parts = dict(parts)
    for b, drum, v in hits:
        if drum not in parts: level, pan, wet = KIT[drum]; parts[drum] = Part(drum, level + (4 if 'feature' in name else 0), pan, wet, loose=.004, live=6, lo=48 if drum == 'bassdrum' else None)
        parts[drum].ev.append((b, 1, 60, v, False))
    ir = room(1.9, .35, 3) if world == 'bloom' else room(3., .65, 5, .03, 1.5)
    with ProcessPoolExecutor(6) as pool: y, report = balance(parts, bpm, seconds, ir, pre=1.5, tail=5., pool=pool)
    y = fold(y, seconds, 1.5); y = y - y.mean(0)
    y = y + filt(np.concatenate([y[-SR:], y]), 'high', 2600, 1)[SR:] * (.22 if 'feature' in name else .4)   # a little air
    if name.endswith('bed'): y = y * db(lufs - loudness(np.concatenate([y, y]))) + nature(world, seconds)
    y, had = master(y, lufs); os.makedirs(OUT, exist_ok=True); sf.write(f'{OUT}/{name}.wav', y, SR, 'FLOAT')
    F = np.abs(np.fft.rfft(y.mean(1))) ** 2; fr = np.fft.rfftfreq(len(y), 1 / SR); bands = [F[(fr >= a) & (fr < b)].sum() for a, b in ((25, 120), (120, 400), (400, 2000), (2000, 6000), (6000, 16000))]
    print(f'{name}: {len(y) / SR:.2f} s, peak {20 * np.log10(np.abs(y).max()):.1f} dB, before mastering {had:.1f} LUFS, low/low-mid/mid/high/air %: ' + ' '.join(f'{100 * v / sum(bands):.1f}' for v in bands), flush=True)


if __name__ == '__main__':
    todo = {**bloom(), **bloom(True), **blight(), **blight(True)}
    if sys.argv[1:] == ['need']:
        urls = set()
        for name, (parts, hits, *_) in todo.items():
            for p in parts.values():
                for b, d, k, v, s in p.ev:
                    for dv in (-6, -3, 0, 3, 6):
                        for _ in range(2): urls.add(pick(p.name, k, max(6, min(127, v + dv)))['url'])
        for name in KIT: urls |= {r['url'] for r in regions(name) if r['key'] in DRUMS[name][1]}
        print(len(urls), 'recordings'); fetch(urls); print('have them')
    else:
        for name in sys.argv[1:] or todo: piece(name, *todo[name])
