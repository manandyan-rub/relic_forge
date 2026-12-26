"""All effects of both worlds: recorded wood, coins, cloth, paper and air, with the instruments of the music
playing in its key. Cut into one file per world."""
import json, sys
from engine import *
from sources import *

# how loud each cue feels (LUFS); the music sits near -22
WANT = dict(click=-33, up=-28, down=-28, open=-27, close=-29, buy=-21.5, spin=-24, roll=-33, stop1=-25, stop2=-25, stop3=-25, stop4=-25, stop5=-24.5, scatter1=-23.5, scatter2=-22, scatter3=-19, suspense=-22.5, wild=-19.5,
            win1=-22.5, win2=-20.5, win3=-19, line=-23.5, count=-20.5, tier=-20, finish=-17.5, award=-18.5)
TOP = dict(stop1=-6.5, stop2=-6.5, stop3=-6.5, stop4=-6.5, stop5=-6, scatter1=-7, scatter2=-6, tier=-4)   # knocks leave room for the music under them
IR = {}


@lru_cache(None)
def taken(name):
    """A recorded sound without the silence around it: (samples at one loudness, seconds to its loudest moment)."""
    def make():
        x = zero(read(TAKES[name]), 'high', 45); e = np.sqrt(average((x ** 2).sum(1), 88)); on = np.nonzero(e > e.max() * .04)[0]; a, b = max(0, on[0] - int(.003 * SR)), min(len(x), on[-1] + int(.03 * SR)); x = x[a:b].copy(); e = e[a:b]
        n = int(.002 * SR); x[:n] *= np.linspace(0, 1, n)[:, None]; n = min(len(x), int(.02 * SR)); x[-n:] *= np.linspace(1, 0, n)[:, None]
        return x * db(-20 - (-.691 + 10 * np.log10(average((kweight(x) ** 2).sum(1), int(.18 * SR)).max() + 1e-12))), e.argmax() / SR, 0.
    fetch([TAKES[name]]); x, peak, _ = kept('take', TAKES[name], make); return x, peak


class Cue:
    """One effect on a time line in seconds. A loop goes round: what sounds past its end comes in again at its start."""

    def __init__(s, sec, world, loop=False):
        s.sec, s.world, s.loop, s.pre = sec, world, loop, 1. if loop else 0.; n = int((s.pre + sec + (4 if loop else .2)) * SR); s.dry = np.zeros((n, 2), np.float32); s.wet = np.zeros((n, 2), np.float32); s.r = np.random.default_rng(7); s.turn = {}; restart()

    def put(s, x, at, gain=0., pan=0., wet=.25, width=1.):
        i = int(round((at + s.pre) * SR))
        if i < 0: x = x[-i:].copy(); i = 0; n = min(len(x), int(.006 * SR)); x[:n] *= np.linspace(0, 1, n)[:, None]
        n = min(len(x), len(s.dry) - i)
        if n > 0: x = place(x[:n], pan, width) * db(gain); s.dry[i:i + n] += x; s.wet[i:i + n] += x * wet
        return s

    def play(s, name, notes, at=0., step=0., sec=.6, vel=80, gain=0., pan=0., wet=.3, rise=0., spread=0., fall=0.):
        """Notes one after another (step) or together (step 0); `fall` lets held notes sink, in dB per second."""
        notes = notes.split() if isinstance(notes, str) else notes
        for i, k in enumerate(notes):
            x, early = voice(name, m(k) if isinstance(k, str) else k, float(np.clip(vel + rise * i + s.r.normal(0, 1.5), 6, 127)), sec)
            if fall: x = x * db(-fall * np.maximum(0, np.arange(len(x)) / SR - early))[:, None].astype(np.float32)
            s.put(x, at + i * step - early, gain, pan + spread * (i / max(1, len(notes) - 1) - .5), wet)
        return s

    def drum(s, name, at=0., vel=90, gain=0., pan=0., wet=.35, rate=1., sec=None):
        t = s.turn[name] = s.turn.get(name, -1) + 1; x, land = hit(name, vel, t, None)
        if rate != 1: x = repitch(x, rate); land /= rate
        if sec: x = shut(x, land + sec)
        return s.put(x, at - land, gain, pan, wet)

    def take(s, name, at=0., gain=0., rate=1., lo=None, hi=None, pan=0., wet=.2, peak=False, a=0., b=None, width=1.):
        """A recorded sound; with `peak` its loudest moment falls on `at`, otherwise its start."""
        x, top = taken(name); x = x[int(a * SR):None if b is None else int(b * SR)].copy(); top = max(0., top - a)
        if a: n = min(len(x), int(.01 * SR)); x[:n] *= np.linspace(0, 1, n)[:, None]
        if b: x = shut(x, len(x) / SR - .03)
        if rate != 1: x = repitch(x, rate); top /= rate
        if lo: x = filt(x, 'high', lo)
        if hi: x = filt(x, 'low', hi)
        return s.put(x, at - (top if peak else 0), gain, pan, wet, width)

    def hold(s, name, notes, vel=80, gain=0., pan=0., wet=.4, turn=.5):
        """A sound that goes on through the whole loop; its end melts into its beginning."""
        L = s.sec + turn; up = np.sin(np.linspace(0, np.pi / 2, int(turn * SR)))[:, None].astype(np.float32)
        for k in notes.split():
            x, early = voice(name, m(k), vel, L + .6); x = x[int((early + .35) * SR):][:int(L * SR)].copy(); x[:len(up)] *= up; x[-len(up):] *= up[::-1]; s.put(x, 0, gain, pan, wet)
        return s

    def done(s, out=.12):
        y = s.dry; w = echo(s.wet, IR[s.world])
        if s.loop: z = w; z[:len(y)] += y; return fold(z, s.sec, s.pre)
        n = int(s.sec * SR); y = y[:n] + w[:n]; f = int(out * SR); y[-f:] *= (np.cos(np.linspace(0, np.pi, f)) * .5 + .5)[:, None]; return y


def shut(x, sec, f=.03):
    n = min(len(x), int((sec + f) * SR)); x = x[:n].copy(); k = min(n, int(f * SR)); x[-k:] *= (np.cos(np.linspace(0, np.pi, k)) * .5 + .5)[:, None]; return x


def build(w):
    B = w == 'bloom'; C = {}; loops = {}; new = lambda sec, loop=False: Cue(sec, w, loop); v = lambda a, b: a if B else b
    # --- buttons and panels: a tap on wood, counters laid on a pile, a page turned
    c = new(.1).take('wood1', 0, -4, v(1.7, 1.25), lo=250, wet=.05).drum('woodblock', 0, v(52, 48), v(0, 0), wet=.05, rate=v(1.12, .84), sec=.05).take('stack5', 0, v(-9, -10), v(1.05, .8), lo=1500, b=.06, wet=.05); C['click'] = c.done(.05)
    c = new(.42).play('harp', v('A5 D6', 'A4 D5'), 0, .07, .3, 84, wet=.16).take('stack5', 0, -7, v(1, .82), wet=.1); C['up'] = c.done(.14)
    c = new(.42).play('harp', v('D6 A5', 'D5 A4'), 0, .07, .3, 80, wet=.16).take('counter2', 0, -8, v(1, .82), wet=.1); C['down'] = c.done(.14)
    c = new(.7).take('page2', 0, -3, v(1, .86), wet=.15).play('harp', v('D5 A5 D6', 'D4 A4 D5'), .06, .055, .45, 80, 0, .1, .28, spread=.3); C['open'] = c.done(.25)
    c = new(.6).take('page3', 0, -5, v(1, .86), wet=.15).take('bookclose', .1, -7, v(1, .85), wet=.15).play('harp', v('A5 D5', 'A4 D4'), .04, .06, .4, 72, 0, -.1, .28); C['close'] = c.done(.25)
    c = new(1.3).take('coins1', 0, -2, v(1, .88), pan=-.15, wet=.2).take('coins2', .34, -4, v(1, .88), pan=.2, wet=.2).play('glock', v('D6 F#6 A6 D7', 'D6 F6 A6 D7'), .05, .07, .8, 78, -4, .15, .4, spread=.4)
    c.play('harp', v('D4 A4 F#5', 'D3 A3 F4'), .33, .012, .9, 94, 0, -.1).play('cellos-pizz', 'D3 D4' if B else 'D2 D3', .33, 0, .4, 92, -3).drum('triangle', .33, 66, -12, .2, .5); C['buy'] = c.done(.4)
    # --- reels: a push of air and a rising harp, wooden drums turning, five wooden stops climbing the scale
    c = new(.75).take('thunk', 0, -6, v(1.1, .85), wet=.12).take('whoosh1', .22, -2, v(1.3, 1.), lo=140, wet=.15, peak=True).take('ratchet', .03, -13, v(1.1, .85), lo=500, b=.42, wet=.15)
    c.play('harp', v('D4 F#4 A4 B4 D5 F#5 A5 D6', 'D3 F3 A3 C4 D4 F4 A4 D5'), 0, .026, .35, 62, -2, 0, .3, rise=3, spread=.5); C['spin'] = c.done(.3)
    n = v(16, 14); c = new(1., True)
    for i in range(n): c.take(f'wood{1 + i * 3 % 5}', i / n + c.r.uniform(-.003, .003), (0 if i % 4 == 0 else -3) - 2.5 * c.r.random(), v(1.45, .95) * (1 + .03 * (i * 7 % 5)), pan=.5 * ((i * 5 % 7) / 3 - 1), wet=.12)
    x, _ = taken('leaves'); k = int(1.3 * SR); x = zero(filt(x[:k], 'high', v(350, 220)), 'low', v(3800, 1900)).copy(); f = int(.3 * SR); up = np.sin(np.linspace(0, np.pi / 2, f))[:, None]; x[:f] *= up; x[-f:] *= up[::-1]; c.put(x, 0, -13, 0, .1); C['roll'] = c.done(); loops['roll'] = 1.
    for i, a in enumerate(v('D5 E5 F#5 A5 B5', 'D4 F4 G4 A4 C5').split()):
        c = new(.62).take(f'plank{v((0, 2, 4, 3, 2), (0, 2, 3, 0, 2))[i] + 1}', .008, 1 if i < 4 else 2, v(1.05, .88) - .02 * i, wet=.14, peak=True).take(f'wood{i + 1}', .005, -4, v(1.35, .95), wet=.1, peak=True).play('marimba', [a], .004, 0, .45, 88, -1, 0, .2)
        c.play(v('vibes', 'vibeshard'), [m(a) + v(12, 0)], .004, 0, .3, 70, v(-10, -9), 0, .3); C[f'stop{i + 1}'] = c.done(.25)
    # --- Scatter: hand bells and glockenspiel; the third one with the whole hall
    for i, (hi, lo) in enumerate(v([('D6 F#6', 'D5'), ('F#6 A6', 'F#5'), ('A6 D7 F#7', 'A5')], [('A5 D6', 'D4'), ('C6 F6', 'F4'), ('D6 F6 A6', 'A4')])):
        c = new(1.5 if i < 2 else 2.2).take('thunk', 0, -8, v(1, .8), wet=.2).play('glock', hi, 0, .012, 1.2, 96, 1, .12, .5).play('glock', [m(k) + 12 for k in hi.split()][:1], .1, 0, 1., 74, -5, -.2, .55).play('chimes', [m(lo) + v(0, 12)] if i < 2 else v('D5 A5', 'D5 A5'), 0, 0, 1.3, 84, -6, -.1, .5).play('harp', hi.split() + [m(lo) + v(0, 12)], .05, .05, .8, 74, -6, 0, .4, spread=.6)
        if not B: c.play('tubular', [m(lo) + 12], 0, 0, 1.3, 78, -3, .1, .55)
        if i < 2: c.drum('triangle', .0, 64, -8, .3, .5)
        else:
            c.play('harp', v('D4 F#4 A4 D5 F#5 A5 D6 F#6', 'D3 F3 A3 D4 F4 A4 D5 F5'), .02, .035, .8, 80, -3, 0, .4, spread=.8).play('timpani', 'D3', 0, 0, 1., 104, v(2, 5), 0, .4).drum('bassdrum', 0, 92, v(-2, 2)).drum(v('crash', 'gong'), 0, v(74, 84), v(-7, -6), 0, .5)
            c.play('horns-stac', v('D4 A4', 'D3 A3'), 0, 0, .5, 92, -5, -.2, .5).play('violins-trem', v('D5 F#5 A5', 'D5 F5 A5'), .0, 0, 1.1, 76, -10, .2, .5).drum(v('marktree-up', 'marktree-down'), .06, 90, -6, .25, .5)
        C[f'scatter{i + 1}'] = c.done(.6)
    # --- waiting for the third Scatter: trembling strings, a heartbeat, a harp that keeps climbing
    c = new(1.8, True)
    if B: c.hold('violins-trem', 'G4 C#5 E5', 88, -3, -.2).hold('violas-trem', 'E4 A3', 84, -4, .25)
    else: c.hold('violas-trem', 'Bb3 C#4 G4', 88, -3, -.2).hold('cellos-trem', 'E3 E2', 86, -3, .25)
    for q, g in ((0, 0), (.17, -4), (.9, 0), (1.07, -4)): c.drum('bassdrum', q, 78, g + 2, 0, .25, sec=.3).take('soft1', q, g - 4, 1.1, wet=.2)
    for i, k in enumerate(v('A4 C#5 E5 G5 A5 C#6 E6 G6 A6 C#7 E7 G7', 'E4 G4 Bb4 C#5 E5 G5 Bb5 C#6 E6 G6 Bb6 C#7').split()): c.play('harp' if i < 8 else 'glock', [k], i * .15, 0, .3, 54 + 3 * i, -9, .7 * (i / 11 - .5), .4)
    C['suspense'] = c.done(); loops['suspense'] = 1.8
    # --- Wild: something grows, leaps, and lands at 0.5 s
    if B:
        c = new(2.).take('whoosh1', .47, -3, 1.1, lo=150, wet=.2, peak=True).take('leaves2', 0, -9, 1.1, lo=300, b=.6).play('harp', 'D4 E4 F#4 A4 B4 D5 E5 F#5 A5 B5 D6', 0, .042, .6, 66, -1, 0, .35, rise=2, spread=.8).drum('marktree-up', .08, 90, -4, .3, .45)
        c.play('chimes', 'D5 A5', .5, 0, 1.3, 88, -5, -.1, .5).play('glock', 'D6 F#6 A6', .5, .01, 1.3, 100, 1, .15, .5).play('timpani', 'D3', .5, 0, .9, 102, 1).drum('bassdrum', .5, 84, -3).play('horns-stac', 'D4 F#4 A4', .5, 0, .5, 96, -5, -.2, .5).play('trumpets-stac', 'A4 D5', .5, 0, .4, 84, -9, .2, .5).drum('cymbal', .5, 84, -9, 0, .5)
        c.play('glock', 'D7 A6 F#7 D7 A7', .68, .09, .8, 72, -5, 0, .6, rise=-3, spread=1.2)
    else:
        c = new(2.2).take('whoosh1', .47, -2, .72, wet=.25, peak=True).take('creak2', 0, -8, .62, wet=.35, b=.75).play('harp', 'D3 F3 G#3 B3 D4 F4 G#4 B4', 0, .055, .6, 70, -2, 0, .4, rise=2, spread=.8).play('cellos-trem', 'D3 G#3', .02, 0, .5, 84, -6, 0, .4)
        c.play('tubular', 'D4 G#4', .5, 0, 1.5, 100, -1, .1, .55).drum('gong', .5, 92, -2, -.1, .5).drum('bassdrum', .5, 104, 1).play('timpani', 'D3', .5, 0, .9, 106, 1).play('trombones-stac', 'D3 A3', .5, 0, .5, 102, -2, .2, .45).play('horns-stac', 'D3 G#3', .5, 0, .5, 96, -4, -.2, .45).take('chain', .5, -13, .8, wet=.4)
    C['wild'] = c.done(.7)
    # --- wins, in the key of the music
    a = v(('A5 D6 F#6', 'D5 F#5 A5 D6 F#6', 'D5 F#5 A5 B5 D6 F#6 A6 D7'), ('A4 D5 F5', 'D4 F4 A4 D5 F5', 'D4 F4 A4 C5 D5 F5 A5 D6')); h = v(('D4 F#4 A4', 'D4 A4 F#5'), ('D3 F3 A3', 'D3 A3 F4')); up = lambda t: [m(k) + v(0, 12) for k in t.split()]
    c = new(1.05).play('harp', a[0], 0, .085, .6, 88, 0, 0, .3, spread=.4).play('glock', up(a[0]), 0, .085, .6, 72, -6, .1, .4).play('violas-pizz', h[0], 0, 0, .3, 74, -6, -.15).take('coins2', .1, -9, v(1.05, .9), wet=.2); C['win1'] = c.done(.4)
    c = new(1.6).play('harp', a[1], 0, .075, .7, 92, 0, -.1, .3, spread=.5).play('vibeshard', a[1], 0, .075, .6, 84, -3, .15, .35).play('glock', up(a[1]), 0, .075, .7, 76, -5, -.1, .45).play('violas-pizz', h[0], 0, 0, .35, 84, -4).play('harp', h[1], .375, .01, 1., 92, -1).play('cellos-pizz', 'D3', .375, 0, .5, 94, -2)
    c.play('horns-stac', h[0].split()[:2], .375, 0, .4, 76, -9, -.2, .45).take('coins1', .26, -6, v(1, .88), pan=.15).drum('triangle', .375, 62, -12, .3, .5); C['win2'] = c.done(.55)
    c = new(2.3).play('harp', a[2], 0, .065, .8, 94, 0, -.1, .3, spread=.6).play('vibeshard', a[2], 0, .065, .6, 86, -3, .15, .35).play('glock', up(a[2]), 0, .065, .8, 84, -4, -.1, .45).play('violins-spic', a[2], 0, .065, .2, 92, -5, -.2, .35)
    c.play('harp', h[1], .52, .012, 1.4, 98).play('horns-stac', h[0], .52, 0, .6, 96, -3, -.2, .45).play('trumpets-stac', v('A4 D5 F#5', 'A4 D5 F5'), .52, 0, .5, 90, -6, .2, .45).play('timpani', 'D3', .52, 0, 1., 102, 0).drum('crash', .52, 70, -7, .1, .5).drum('bassdrum', .52, 84, -3).play('cellos-pizz', 'D3 A3', .52, 0, .5, 96, -3)
    c.take('coins1', .4, -4, v(1, .88), pan=.2).take('coins2', .85, -7, v(1.05, .9), pan=-.25).play('glock', v('A6 D7 F#7 A7', 'A6 D7 F7 A7'), .72, .09, .8, 60, -8, 0, .6, spread=1.2); C['win3'] = c.done(.8)
    c = new(.75).play('vibeshard', 'D5', 0, 0, .5, 92, -1, 0, .3).play('harp', 'D5', 0, 0, .5, 86, -1, 0, .3).play('glock', 'D6', 0, 0, .5, 78, -2, 0, .4).play('violas-pizz', 'D4', 0, 0, .3, 78, -6, 0, .2); C['line'] = c.done(.35)
    # --- big win: a climbing loop under the count, a stab for every step up, the last chord
    q = .09375; c = new(32 * q, True); V = v([('D', 'F#', 'A', 'D'), ('G', 'B', 'D', 'G')], [('D', 'F', 'A', 'D'), ('Bb', 'D', 'F', 'Bb')])
    for bar in range(2):
        t = V[bar]; b = bar * 16 * q
        for i in range(16):
            o = 4 + min(i // 4, 1) + (i % 4 == 3); k = m(t[i % 4] + str(o)); k += 12 if k < 57 else 0; strong = i % 4 == 0
            c.play('violins-spic', [k], b + i * q, 0, .12, 70 + 26 * strong, -2, -.25, .25).play('violas-spic', [k - 12 if k > 72 else k], b + i * q, 0, .12, 64 + 26 * strong, -5, .25, .25).play('glock', [k + 12], b + i * q, 0, .3, 56 + 14 * strong, -9, .2, .4)
            c.drum('snare', b + i * q, 40 + 2 * i + 6 * bar, -9, .05, .3, sec=.2)
        for i in range(4): r = near(m(t[0] + '3') % 12, 47); c.play('cellos-spic', [r], b + i * 4 * q, 0, .3, 100, 1, .15, .2).play('basses-spic', [r - 12], b + i * 4 * q, 0, .3, 96, 0, 0, .18).play('timpani', [r], b + i * 4 * q, 0, .25, 90 + 5 * i, 1, 0, .25).drum('bassdrum', b + i * 4 * q, 84, -4, 0, .2, sec=.25)
        c.play('horns', [near(m(t[k] + '4') % 12, 64) for k in range(3)], b, 0, 14 * q, 82, -10, -.2, .4, fall=3).drum('crash' if bar == 0 else 'cymbal', b, 58, -12, .1, .5)
    for i in range(6): c.take('coins1' if i % 2 else 'coins2', i * .5 + .04 * c.r.random(), -9 - 2 * c.r.random(), v(1, .88) * (1 + .05 * (i % 3)), pan=.6 * (i % 3 - 1), wet=.2)
    C['count'] = c.done(); loops['count'] = 32 * q
    t = v('D4 F#4 A4 D5', 'D4 F4 A4 D5')
    c = new(1.7).play('trumpets-stac', v('A4 D5 F#5', 'A4 D5 F5'), 0, 0, .5, 108, -1, .2, .4).play('horns-stac', t, 0, 0, .5, 104, -2, -.2, .45).play('trombones-stac', 'D3 A3', 0, 0, .5, 106, -1, .1, .4).play('timpani', 'D3', 0, 0, 1., 110, 1).drum('bassdrum', 0, 104, 0).drum('crash', 0, 96, -3, .1, .45)
    c.play('violins-trem', v('D5 F#5 A5', 'D5 F5 A5'), .02, 0, .9, 88, -7, -.2, .5).play('glock', v('A5 D6 F#6 A6 D7', 'A5 D6 F6 A6 D7'), .03, .045, .9, 92, -4, .1, .5, spread=.8).take('coins1', .1, -8, v(1, .88), pan=-.2); C['tier'] = c.done(.7)
    f1 = v('D4 D4 D4 F#4', 'D4 D4 D4 F4'); c = new(3.6).play('trumpets-stac', f1, 0, .105, .1, 100, -2, .2, .35, rise=3).play('horns-stac', f1, 0, .105, .1, 98, -2, -.2, .4, rise=3).drum('snare', .0, 70, -9, sec=.15).drum('snare', .105, 74, -9, sec=.15).drum('snare', .21, 80, -9, sec=.15).drum('snare', .315, 86, -9, sec=.15)
    c.play('trumpets', v('A4 D5 F#5', 'A4 D5 F5'), .44, 0, 1.7, 106, -1, .2, .4, fall=5).play('horns', v('D4 F#4 A4', 'D4 F4 A4'), .44, 0, 1.9, 104, -1, -.2, .45, fall=5).play('trombones', 'D3 A3', .44, 0, 1.8, 100, -2, .15, .4, fall=5).play('violins', v('D5 F#5 A5', 'D5 F5 A5'), .44, 0, 2.2, 104, -4, -.25, .45, fall=5).play('violas', 'D4 A4', .44, 0, 2.2, 98, -6, .1, .45, fall=5)
    c.play('cellos', 'D3 A3', .44, 0, 2.2, 98, -5, .25, .4, fall=5).play('basses', 'D2', .44, 0, 2.1, 98, -3, .1, .3, fall=5).drum('bassdrum', .44, 112, 1).drum('crash', .44, 106, -2, .1, .45).drum('triangle', .44, 80, -9, .3, .5)
    for i in range(20): c.play('timpani', 'D3', .44 + i * .072, 0, .5, 110 if i == 0 else 56 + 2 * i, 0 if i == 0 else -7, 0, .35)
    c.play('glock', v('D6 F#6 A6 D7 F#7 A6 D7 F#7', 'D6 F6 A6 D7 F7 A6 D7 F7'), .5, .07, 1., 88, -5, 0, .5, spread=1.).play('harp', v('D4 F#4 A4 D5 F#5 A5 D6 F#6 A6', 'D3 F3 A3 D4 F4 A4 D5 F5 A5'), .44, .04, 1.2, 96, -1, 0, .35, spread=.8).take('coins1', .7, -10, v(1, .88), pan=.3).take('coins2', 1.2, -12, v(1, .88), pan=-.3); C['finish'] = c.done(1.2)
    # --- the gift: ribbon and tiptoe, the lid at 1.4 s, light pours out, the number lands at 2.1 s
    c = new(4.).take('cloth1', 0, -5, v(1.15, .95), lo=150, wet=.2).take('ribbon', .1, -9, v(1.05, .88), lo=300, wet=.2).play('violas-pizz', v('D4 E4 F#4 A4 B4 D5', 'D3 E3 F3 A3 Bb3 D4'), .36, .165, .25, 74, -1, 0, .3, rise=4, spread=.5).drum('woodblock', .36, 36, -14, -.2).drum('woodblock', .69, 38, -14, .2).drum('woodblock', 1.02, 42, -14, -.2)
    y, early = voice('violins-trem', m(v('A4', 'A4')), 80, 1.); n = min(len(y), int((1. + early) * SR)); y = shut(y, n / SR); y *= np.linspace(.1, 1, len(y))[:, None] ** 1.5; c.put(y, .42 - early, -7, .2, .45)
    c.take('creak3', 1.16, -10, v(1, .75), wet=.3).take('lid', 1.4, -5, v(1.1, .9), wet=.25, peak=True).drum('marktree-up' if B else 'marktree', 1.42, 90, -5, .25, .45).play('harp', v('D4 F#4 A4 D5 F#5 A5 D6 F#6 A6 D7', 'D3 F3 A3 D4 F4 A4 D5 F5 A5 D6'), 1.4, .052, 1.2, 82, 0, 0, .4, rise=2, spread=.9)
    c.play('violins', v('F#5 A5', 'F5 A5'), 1.45, 0, 1.9, 84, -5, -.25, .5, fall=v(2, 4)).play('violas', v('D4 A4 D5', 'D4 A4 D5'), 1.45, 0, 1.9, 82, -5, .15, .5, fall=v(2, 4)).play('cellos', 'D3 A3', 1.45, 0, 1.9, 80, -5, .25, .45, fall=v(2, 5)).play('glock', v('A5 D6 F#6 A6 D7 A6 F#7 D7', 'A5 D6 F6 A6 D7 A6 F7 D7'), 1.6, .085, 1., 74, -5, 0, .55, spread=1.)
    c.drum('swell', 2.08, 70, -11, -.1, .5).play('timpani', 'D3', 2.1, 0, 1.2, 106, v(1, 5)).drum('bassdrum', 2.1, 96, v(-2, 2)).play('horns', v('D4 F#4 A4', 'D3 F3 A3'), 2.1, 0, 1.2, 98, v(-1, -3), -.2, .45, fall=v(5, 9)).play('trumpets-stac', v('A4 D5 F#5', 'A4 D5 F5'), 2.1, 0, .6, 92, -5, .2, .45).play('chimes', v('D5 A5', 'D4 A4'), 2.1, 0, 1.5, 96, -1, 0, .5).drum('crash', 2.1, 74, -7, .1, .5)
    if not B: c.play('tubular', 'D4', 2.1, 0, 1.6, 84, -5, .1, .55).drum('gong', 2.1, 70, -8, 0, .5)
    C['award'] = c.done(1.1)
    return C, loops


def sprite(w):
    """All cues of a world in one file, and where each one lies in it."""
    IR[w] = room(1.4, .35, 3, .012) if w == 'bloom' else room(2.3, .6, 5, .02, 1.4)
    C, loops = build(w); out = []; places = {}; mark = np.zeros((int(.25 * SR), 2), np.float32); mark[int(.1 * SR) - 18:int(.1 * SR) + 19] = .85 * np.hanning(37)[:, None];   # its peak is exactly at 0.1 s
    out.append(mark); pos = len(mark); peaks = {}
    for k in WANT:
        y = filt(C[k], 'high', 38); y, _ = master(y, WANT[k], TOP.get(k, -3), k in loops); peaks[k] = round(float(20 * np.log10(np.abs(y).max())), 1); pre = post = int(.09 * SR)
        x = np.concatenate([y[-pre:], y, y[:post]]) if k in loops else np.concatenate([np.zeros((pre // 2, 2), np.float32), y, np.zeros((post, 2), np.float32)])   # loops keep their neighbours, so the codec cannot spoil the seam
        s = pos + (pre if k in loops else pre // 2); places[k] = [round(s / SR, 5), round(len(y) / SR, 5)] + ([1] if k in loops else []); out.append(x); pos += len(x)
    y = np.concatenate(out); os.makedirs(OUT, exist_ok=True); sf.write(f'{OUT}/sfx-{w}.wav', np.clip(y, -1, 1), SR, 'FLOAT'); json.dump(places, open(f'{OUT}/sfx-{w}.json', 'w')); print(w, f'{len(y) / SR:.1f} s', peaks, flush=True)


if __name__ == '__main__':
    for w in sys.argv[1:] or ('bloom', 'blight'): sprite(w)
