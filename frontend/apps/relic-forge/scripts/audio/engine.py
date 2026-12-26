"""A small real orchestra.

Notes in, stereo sound out. Every note is a recording of a real instrument: VSCO 2 Community Edition and
the Versilian Community Sample Library, both CC0 (public domain). The recordings are fetched the first time
they are needed and kept in a cache folder, never in the repository. Each one is trimmed to its attack, tuned
by its own measured pitch and brought to one loudness, so the parts can be balanced by numbers.
"""
import hashlib, itertools, os, re, time, urllib.parse, urllib.request, warnings
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import numpy as np
import soundfile as sf
from scipy.fft import irfft, next_fast_len, rfft
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt, sosfiltfilt

warnings.filterwarnings('ignore')
SR = 44100
CACHE = os.environ.get('AUDIO_SOURCES', os.path.join(os.path.expanduser('~'), '.cache', 'last-petal-audio'))
OUT = os.environ.get('AUDIO_OUT', os.path.join(CACHE, 'out'))
RAW = 'https://raw.githubusercontent.com/'
VSCO, VCSL = RAW + 'sgossner/VSCO-2-CE/SFZ/', RAW + 'sgossner/VCSL/sfz/'
used = set()
RECIPE = 4  # raise when the preparation of the recordings changes
LONGEST = {'hold': 7.5, 'ring': 5.}  # seconds of a recording that are ever used

# ------------------------------------------------------------------------------------------------ files


def local(url):
    """Where a source file is kept on this computer."""
    return os.path.join(CACHE, 'src', *urllib.parse.unquote(url.split('://', 1)[1]).replace(':', '_').split('/'))


def fetch(urls):
    """Download what is missing, several files at once."""
    def one(url):
        to = local(url)
        if os.path.exists(to): return
        os.makedirs(os.path.dirname(to), exist_ok=True)
        for attempt in range(5):
            try:
                ask = urllib.request.Request(urllib.parse.quote(url, safe=':/%'), headers={'User-Agent': 'curl/8'})
                with urllib.request.urlopen(ask, timeout=90) as answer: data = answer.read()
                with open(f'{to}.{os.getpid()}', 'wb') as f: f.write(data)
                os.replace(f'{to}.{os.getpid()}', to)
                return
            except Exception as error:
                last = error
                time.sleep(1 + 2 * attempt)
        raise RuntimeError(f'{url}: {last}')
    urls = list(dict.fromkeys(urls))
    missing = [u for u in urls if not os.path.exists(local(u))]
    if missing:
        with ThreadPoolExecutor(16) as pool: list(pool.map(one, missing))
    used.update(urls)


def read(url):
    """A source recording as stereo float32 at 44.1 kHz."""
    fetch([url])
    x, rate = sf.read(local(url), dtype='float32', always_2d=True)
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    x = x[:, :2]
    if rate != SR:
        g = np.gcd(rate, SR)
        x = resample_poly(x, SR // g, rate // g, axis=0).astype(np.float32)
    return x


# ------------------------------------------------------------------------------------------------ small tools
STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def m(name):
    """'F#5' -> 78"""
    p = STEP[name[0].upper()]
    i = 1
    while name[i] in '#b': p += 1 if name[i] == '#' else -1; i += 1
    return p + 12 * (int(name[i:]) + 1)


def filt(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=0).astype(np.float32)
def zero(x, kind, f, order=2): return sosfiltfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=0).astype(np.float32)
def db(x): return 10 ** (x / 20)


def average(x, n):
    """Running mean over n samples, as long as the input."""
    c = np.concatenate([[0.], np.cumsum(x, dtype=np.float64)]); i = np.arange(len(x)); a = np.maximum(i - n // 2, 0); b = np.minimum(a + n, len(x)); return (c[b] - c[a]) / n


def kept(kind, url, make):
    """Prepared recordings stay on disk: (samples, two numbers)."""
    path = os.path.join(CACHE, 'ready', hashlib.sha1(f'{RECIPE} {kind} {url}'.encode()).hexdigest() + '.npz')
    if os.path.exists(path):
        with np.load(path) as z: return z['x'], float(z['a']), float(z['b'])
    x, a, b = make(); os.makedirs(os.path.dirname(path), exist_ok=True); part = f'{path[:-4]}.{os.getpid()}.npz'; np.savez(part, x=x.astype(np.float32), a=a, b=b)
    try: os.replace(part, path)
    except OSError: os.remove(part)
    return x, a, b


# The two ITU BS.1770 filters at 44.1 kHz: how loud a sound feels, not how large its wave is.
def _k():
    f0, G, Q = 1681.974450955533, 3.999843853973347, .7071752369554196
    K = np.tan(np.pi * f0 / SR); Vh = 10 ** (G / 20); Vb = Vh ** .4996667741545416; a0 = 1 + K / Q + K * K
    shelf = ([(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0], [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0])
    f0, Q = 38.13547087602444, .5003270373238773
    K = np.tan(np.pi * f0 / SR); a0 = 1 + K / Q + K * K
    return shelf, ([1, -2, 1], [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0])


_SHELF, _PASS = _k()
def kweight(x): return lfilter(*_PASS, lfilter(*_SHELF, x, axis=0), axis=0)


def loudness(x, block=.4, gate=True):
    """Integrated loudness in LUFS; short sounds are measured as they are."""
    x = np.asarray(x)
    if len(x) < int(block * SR): x = np.concatenate([x, np.zeros((int(block * SR) - len(x), x.shape[1]), np.float32)])
    p = np.concatenate([[0], np.cumsum((kweight(x) ** 2).sum(1))]); n = int(block * SR); h = n // 4
    s = np.arange(0, len(x) - n + 1, h); e = (p[s + n] - p[s]) / n
    if not gate: return -.691 + 10 * np.log10(e.max() + 1e-12)
    e = e[e > 10 ** ((-70 + .691) / 10)]
    if not len(e): return -99.
    e = e[e > e.mean() / 10]
    return -.691 + 10 * np.log10(e.mean() + 1e-12)


# ------------------------------------------------------------------------------------------------ instruments
A, I, S_, W, B_ = 'Aerophones/Edge-blown Aerophones/', 'Idiophones/Struck Idiophones/', 'Membranophones/Struck Membranophones/', 'Chordophones/', 'Idiophones/Friction Idiophones/'
# name: (library, map file, how it behaves, partials to tune by, release in seconds)
#   ring    dies away by itself (harp, bells, plucked strings)
#   hold    sounds as long as it is played (bowed and blown)
INSTRUMENTS = {
    'harp': (VCSL, W + 'Composite Chordophones/Concert Harp', 'ring', 4, 1.2), 'folkharp': (VCSL, W + 'Composite Chordophones/Folk Harp', 'ring', 4, 1.2),
    'glock': (VCSL, I + 'Glockenspiel', 'ring', 1, 2.5), 'toyglock': (VCSL, I + 'Tubular Glockenspiel', 'ring', 1, 2.5), 'chimes': (VCSL, I + 'Hand Chimes', 'ring', 1, 2.5),
    'vibes': (VCSL, I + 'Vibraphone - Soft Mallets', 'ring', 1, .22), 'vibeshard': (VCSL, I + 'Vibraphone - Hard Mallets', 'ring', 1, .22), 'vibesbow': (VCSL, I + 'Vibraphone - Bowed', 'hold', 1, .8),
    'marimba': (VCSL, I + 'Marimba', 'ring', 1, .8), 'xylo': (VCSL, I + 'Xylophone - Medium Mallets', 'ring', 1, .5), 'tubular': (VCSL, I + 'Tubular Bells 1', 'ring', 0, 3.), 'glasses': (VCSL, B_ + 'Wine Glasses - Slow', 'hold', 1, .8),
    'kalimba': (VCSL, 'Idiophones/Plucked Idiophones/Kalimba, Kenya', 'ring', 1, 1.), 'psaltery': (VCSL, W + 'Zithers/Psaltery, Bowed and Plucked - Pluck', 'ring', 3, 1.5),
    'violins': (VSCO, 'ViolinEnsSusVib', 'hold', 5, .30), 'violas': (VSCO, 'ViolaEnsSusVib', 'hold', 5, .32), 'cellos': (VSCO, 'CelloEnsSusVib', 'hold', 5, .34), 'basses': (VSCO, 'ContrabassSusVB', 'hold', 6, .30),
    'violins-spic': (VSCO, 'ViolinEnsSpic', 'ring', 5, .25), 'violas-spic': (VSCO, 'ViolaEnsSpic', 'ring', 5, .25), 'cellos-spic': (VSCO, 'CelloEnsSpic', 'ring', 5, .3), 'basses-spic': (VSCO, 'ContrabassSpic', 'ring', 6, .3),
    'violins-pizz': (VSCO, 'ViolinEnsPizz', 'ring', 4, .4), 'violas-pizz': (VSCO, 'ViolaEnsPizz', 'ring', 4, .4), 'cellos-pizz': (VSCO, 'CelloEnsPizz', 'ring', 5, .6), 'basses-pizz': (VSCO, 'ContrabassPizz', 'ring', 6, .7),
    'violins-trem': (VSCO, 'ViolinEnsTrem', 'hold', 4, .2), 'violas-trem': (VSCO, 'ViolaEnsTrem', 'hold', 4, .3), 'cellos-trem': (VSCO, 'CelloEnsTrem', 'hold', 5, .3), 'violin': (VSCO, 'SViolinVib', 'hold', 5, .10),
    'flute': (VSCO, 'FluteSusVib', 'hold', 3, .06), 'flute-stac': (VSCO, 'FluteStac', 'ring', 3, .1), 'clarinet': (VSCO, 'ClarinetSus', 'hold', 5, .06), 'clarinet-stac': (VSCO, 'ClarinetStac', 'ring', 5, .1), 'oboe': (VSCO, 'OboeSusVib', 'hold', 5, .06),
    'bassoon': (VSCO, 'BassoonSus', 'hold', 6, .07), 'bassoon-stac': (VSCO, 'BassoonStac', 'ring', 6, .1), 'recorder': (VCSL, A + 'Baroque Alto Recorder - SusVib', 'hold', 3, .09), 'tenor-recorder': (VCSL, A + 'Baroque Tenor Recorder - SusVib', 'hold', 3, .09), 'piccolo': (VSCO, 'PiccoloSus', 'hold', 2, .08),
    'horns': (VSCO, 'FHornSus', 'hold', 6, .10), 'horns-stac': (VSCO, 'FHornStac', 'ring', 6, .2), 'trumpets': (VSCO, 'TrumpetSus', 'hold', 6, .08), 'trumpets-stac': (VSCO, 'TrumpetStac', 'ring', 6, .15), 'trombones': (VSCO, 'TromboneSus', 'hold', 7, .14), 'trombones-stac': (VSCO, 'TromboneStac', 'ring', 7, .2), 'tuba': (VSCO, 'TubaSus', 'hold', 7, .16), 'tuba-stac': (VSCO, 'TubaStac', 'ring', 7, .2),
    'timpani': (VCSL, S_ + 'Timpani 1 - Hit', 'ring', 0, 1.2), 'timpani-roll': (VCSL, S_ + 'Timpani 1 - Roll', 'hold', 0, .5),
}
# Some recordings are filed under the written note, not the sounding one; the kettledrums lie between two notes.
OCTAVE = {'glock': 12, 'toyglock': 12, 'xylo': 12}
KETTLES = {'Timpani1': -53, 'Timpani2': 80, 'Timpani3': 47, 'Timpani4': 43, 'Timpani5': 0}
# Drums, cymbals and small bells: (map file, keys in the map that take turns, lands with its first stroke or its loudest moment)
DRUMS = {
    'shaker': (I + 'Shaker, Small', (64, 65), 'stroke'), 'triangle': (I + 'Triangles', (60,), 'stroke'), 'tambourine': (I + 'Tambourine 1', (60,), 'stroke'), 'woodblock': (I + 'Woodblock', (60,), 'stroke'), 'woodblock-high': (I + 'Woodblock', (62,), 'stroke'),
    'snare': (S_ + 'Snare Drum, Modern 1', (61,), 'stroke'), 'snare-roll': (S_ + 'Snare Drum, Modern 1', (63,), 'peak'), 'bassdrum': (S_ + 'Bass Drum 2', (62,), 'stroke'), 'crash': (I + 'Clash Cymbals 1', (60,), 'stroke'), 'cymbal': (I + 'Suspended Cymbal 1', (68,), 'stroke'),
    'swell': (I + 'Suspended Cymbal 1', (64,), 'peak'), 'longswell': (I + 'Suspended Cymbal 1', (65,), 'peak'), 'gong': (I + 'Gong 1', (60,), 'stroke'), 'marktree-up': (I + 'Mark Trees', (62,), 'stroke'), 'marktree-down': (I + 'Mark Trees', (61,), 'stroke'), 'marktree': (I + 'Mark Trees', (60,), 'stroke'),
    'belltree': (I + 'Bell Tree - Stroke', (60, 62), 'stroke'), 'sleighbells': (I + 'Sleigh Bells', (60,), 'stroke'), 'fingercymbals': (I + 'Finger Cymbals', (60,), 'stroke'), 'ratchet': (I + 'Ratchet', (60,), 'stroke'), 'framedrum': (S_ + 'Frame Drum', (60,), 'stroke'),
}
# Takes that slide or wobble so much that they have no clear pitch
SKIP = {'VlnEns_Spic_D5_v2_rr2.wav', 'pizzT_G1_v1_RR2.wav', 'BKCtbss_Pizz_G#1_v1_rr1.wav', 'Violas_trem_C2_v2_rr1.wav', 'MOHorn_sus_G1_v1_1.wav', 'MOHorn_sus_G1_v3_1.wav', 'MOHorn_stac_C1_v2_rr1.wav', 'MOHorn_stac_C1_v2_rr2.wav', 'Sum_SHTrumpet_stac_F2_v2_rr1.wav', 'tenortbn_stac_A#0_v2_rr2.wav'}
DAMPED = {'bassdrum': .28}  # a hand on the skin: seconds in which the ringing dies
_NOTE = re.compile(r'^([a-gA-G])([#b]?)(-?\d+)$')


def _key(v):
    n = _NOTE.match(v)
    return m(n[1].upper() + n[2] + n[3]) if n else int(float(v))


@lru_cache(None)
def regions(name):
    """The instrument's map: which recording plays for which note and strength."""
    lib, path = INSTRUMENTS[name][:2] if name in INSTRUMENTS else (VCSL, DRUMS[name][0]); up = OCTAVE.get(name, 0); url = lib + path + '.sfz'; fetch([url])
    text = re.sub(r'//[^\n]*', '', open(local(url), encoding='utf-8', errors='replace').read()); out = []; ctl, glob, grp = {}, {}, {}
    for head, body in re.findall(r'<(\w+)>([^<]*)', text):
        ops = {a: b.strip() for a, b in re.findall(r'(\w+)=(.*?)(?=\s+\w+=|\s*\n|\s*$)', body)}
        if head == 'control': ctl.update(ops)
        elif head == 'global': glob, grp = ops, {}
        elif head == 'group': grp = ops
        elif head == 'region':
            r = {**glob, **grp, **ops}
            if re.split(r'[\\/]', r['sample'])[-1] in SKIP: continue
            if 'key' in r: r = {'lokey': r['key'], 'hikey': r['key'], 'pitch_keycenter': r['key'], **r}
            folder = '' if lib == VSCO else path.rsplit('/', 1)[0] + '/'
            lo, hi = float(r.get('lovel', 0)), float(r.get('hivel', 127))
            if 'xfin_hivel' in r: lo = (float(r['xfin_lovel']) + float(r['xfin_hivel'])) / 2
            if 'xfout_lovel' in r: hi = (float(r['xfout_lovel']) + float(r['xfout_hivel'])) / 2
            out.append(dict(url=lib + folder + (ctl.get('default_path', '') + r['sample']).replace('\\', '/'), lo=_key(r.get('lokey', '0')) + up, hi=_key(r.get('hikey', '127')) + up, key=_key(r['pitch_keycenter']) + up,
                            vlo=lo, vhi=hi, tune=float(r.get('tune', 0)), offset=int(float(r.get('offset', 0))), turn=int(float(r.get('seq_position', 1)))))
    return out


_turn = {}
def restart(): _turn.clear()


def pick(name, note, vel):
    """The recording for this note and strength; repeated notes take turns between takes."""
    rs = regions(name)
    near = min(max(r['lo'] - note, note - r['hi'], 0) for r in rs); rs = [r for r in rs if max(r['lo'] - note, note - r['hi'], 0) == near]
    close = min(abs(r['key'] - note) for r in rs); rs = [r for r in rs if abs(r['key'] - note) == close] if near else rs
    off = min(max(r['vlo'] - vel, vel - r['vhi'], 0) for r in rs); rs = [r for r in rs if max(r['vlo'] - vel, vel - r['vhi'], 0) == off]
    rs.sort(key=lambda r: (r['turn'], r['url'])); k = (name, rs[0]['url']); _turn[k] = _turn.get(k, -1) + 1
    return rs[_turn[k] % len(rs)]


def _cents(x, f, partials):
    """How far a recording lies from its nominal pitch: the middle opinion of its partials over several moments, those the ear judges pitch by counting most."""
    n = 1 << 17; size = min(len(x), int(max(.18, min(.4, 14 / f)) * SR)); w = np.hanning(size); votes = []
    for at in np.linspace(0, max(0, len(x) - size), 7).astype(int):
        seg = x[at:at + size]; X = np.abs(np.fft.rfft(seg * w, n)) + 1e-12
        for h in range(1, partials + 1):
            c = h * f * n / SR; lo, hi = int(c * 2 ** (-85 / 1200)), int(c * 2 ** (85 / 1200)) + 2
            if hi > n // 2 - 2: break
            k = lo + int(X[lo:hi].argmax())
            if k in (lo, hi - 1): continue
            p, q, r = np.log(X[k - 1:k + 2]); k = k + .5 * (p - r) / (p - 2 * q + r); votes.append((1200 * np.log2(k / c), X[int(round(k))] ** .7 * np.exp(-.5 * (np.log2(h * f / 550) / 1.5) ** 2)))
    if not votes: return None
    v = np.array(sorted(votes)); s = np.cumsum(v[:, 1]); return float(np.interp(s[-1] / 2, s - v[:, 1] / 2, v[:, 0]))


@lru_cache(None)
def recording(name, url, key, tune, offset):
    """One recording made ready: (samples, seconds from its start to full tone, cents to correct)."""
    fetch([url]); return kept(f'{name} {key} {tune}', url, lambda: _prepare(name, url, key, tune, offset))


def _prepare(name, url, key, tune, offset):
    kind, partials = INSTRUMENTS[name][2:4]; x = read(url)[:int((LONGEST[kind] + 2.5) * SR)]; lowest = 440 * 2 ** ((key - 69) / 12)
    x = zero(x, 'high', max(24, min(120, lowest * .55)))
    e = np.sqrt(average((x ** 2).sum(1), 88)); top = e[:int(2.5 * SR)].max(); floor = np.sqrt((x[:max(200, offset // 2)] ** 2).sum(1).mean()) if offset > 400 else 0
    start = max(0, int(np.argmax(e > max(top * (.03 if kind == 'ring' else .05), floor * 3))) - int(.004 * SR)); x = x[start:start + int(LONGEST[kind] * SR)].copy(); e = e[start:]
    n = int(.003 * SR); x[:n] *= np.linspace(0, 1, n)[:, None]
    body = e[:int(.6 * SR)].max(); lag = float(np.argmax(e > body * .5) / SR)
    a = int((lag + (.05 if kind == 'hold' else .015)) * SR); seg = x[a:a + int(1.6 * SR)].mean(1)
    cents = _cents(seg, lowest, partials) if partials and len(seg) > SR // 8 else None
    cents = -tune if cents is None else cents
    if name.startswith('timpani'): cents = KETTLES[os.path.basename(url)[:8]]
    k = (kweight(x[:int(2 * SR)]) ** 2).sum(1); q = int((.45 if kind == 'hold' else .18) * SR); loud = average(k, q)[:int(.9 * SR)].max()
    return x * db(-20 - (-.691 + 10 * np.log10(loud + 1e-12))), lag, cents


def repitch(x, ratio):
    """Play a recording faster or slower: four times oversampled, then a smooth curve through the points."""
    if abs(ratio - 1) < 2e-5: return x
    n = len(x); N = next_fast_len(n + 512, True); X = rfft(x.astype(np.float32), N, axis=0)
    if ratio > 1:
        cut = int(len(X) / ratio); edge = max(1, int(cut * .03)); X[cut:] = 0; X[cut - edge:cut] *= np.linspace(1, 0, edge)[:, None]
    y = irfft(X, N * 4, axis=0) * 4; t = np.arange(int(n / ratio)) * ratio * 4; i = t.astype(int); f = (t - i)[:, None]
    p0, p1, p2, p3 = y[np.maximum(i - 1, 0)], y[i], y[i + 1], y[i + 2]
    return (p1 + .5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0)))).astype(np.float32)


@lru_cache(900)
def pitched(name, url, key, tune, offset, note, sec):
    x, lag, cents = recording(name, url, key, tune, offset); r = 2 ** ((note - key - cents / 100) / 12)
    return repitch(x[:int((sec + .1) * r * SR)], r), lag / r


def longer(x, need):
    """Hold a note longer than it was recorded: its steady middle goes round, each turn faded into the next."""
    if len(x) >= need: return x[:need]
    a, b = int(len(x) * .30), int(len(x) * .80); f = max(400, min(int(.35 * SR), (b - a) // 3)); body = x[a:b]; up = np.sqrt(np.linspace(0, 1, f))[:, None]; out = x[:b].copy()
    while len(out) < need: out[-f:] = out[-f:] * up[::-1] + body[:f] * up; out = np.concatenate([out, body[f:]])
    return out[:need]


def voice(name, note, vel, sec, slur=False):
    """One played note: (samples, how much earlier it has to start so it lands on the beat)."""
    kind, release = INSTRUMENTS[name][2], INSTRUMENTS[name][4]; r = pick(name, note, vel)
    need = np.ceil((sec + release * (3 if kind == 'ring' else 2.2) + (0 if kind == 'ring' else .5)) * 2) / 2
    x, lag = pitched(name, r['url'], r['key'], r['tune'], r['offset'], note, float(need)); g = db(34 * np.log10(max(vel, 8) / 90))
    if kind == 'ring':
        n = min(len(x), int((sec + release * 3) * SR)); y = x[:n].copy(); k = int(sec * SR)
        if k < n: y[k:] *= np.exp(-np.arange(n - k) / (release * SR))[:, None]
        f = min(n, int(.03 * SR)); y[-f:] *= np.linspace(1, 0, f)[:, None]
        return y * g, lag
    skip = int(min(.07, lag * .6) * SR) if slur else 0; n = int((sec + lag) * SR); tail = int(release * 2.2 * SR); y = longer(x[skip:], n + tail).copy()
    y[n:] *= (np.cos(np.linspace(0, np.pi, tail)) * .5 + .5)[:, None] ** 1.6
    if slur: f = int(.045 * SR); y[:f] *= np.sin(np.linspace(0, np.pi / 2, f))[:, None]
    return y * g, max(0, lag - skip / SR)


# ------------------------------------------------------------------------------------------------ parts
class Part:
    """One player or section: notes in beats, how loud it stands in the mix (LUFS), its place and its room."""

    def __init__(s, name, level=-24, pan=0., wet=.25, loose=.006, width=1., lo=None, hi=None, live=4):
        s.name, s.level, s.pan, s.wet, s.loose, s.width, s.lo, s.hi, s.live = name, level, pan, wet, loose, width, lo, hi, live; s.ev = []; s.curve = []

    def add(s, beat, length, notes, vel=80, slur=False):
        for n in (notes if isinstance(notes, (list, tuple)) else [notes]): s.ev.append((beat, length, m(n) if isinstance(n, str) else int(n), vel, slur))
        return s

    def line(s, start, text, vel=80, octave=0, legato=False, accent=5, bar=4):
        """'F#5:1 A5:.5 -:1' = note:beats, '-' is a rest; with legato the notes run into each other."""
        b = start; before = False
        for tok in text.split():
            n, d = tok.split(':'); d = float(d)
            if n != '-': s.add(b, d * (.95 if legato else .94), m(n) + 12 * octave, vel + (accent if abs((b - start) % bar) < 1e-6 else 0), legato and before)
            before = n != '-'; b += d
        return b

    def swell(s, start, end, a, b): s.curve += [(start, a), (end, b)]; return s
    def shift(s, semitones): s.ev = [(b, d, n + semitones, v, l) for b, d, n, v, l in s.ev]; return s


@lru_cache(None)
def stroke(name, url):
    """One drum stroke, cut to its attack: (samples, seconds to the moment that lands on the beat)."""
    fetch([url]); x, land, _ = kept(name, url, lambda: _stroke(name, url)); return x, land


def _stroke(name, url):
    x = zero(read(url), 'high', 28); e = np.sqrt(average((x ** 2).sum(1), 88)); land = DRUMS[name][2]; s = max(0, int(np.argmax(e > e.max() * (.04 if land == 'stroke' else .01))) - int(.004 * SR)); x = x[s:]; e = e[s:]
    n = int(.003 * SR); x[:n] *= np.linspace(0, 1, n)[:, None]; x = x * db(-20 - (-.691 + 10 * np.log10(average((kweight(x) ** 2).sum(1), int(.18 * SR)).max() + 1e-12)))
    return x, float(e.argmax() if land == 'peak' else np.argmax(e > e[:int(.25 * SR)].max() * .8)) / SR, 0.


@lru_cache(400)
def toned(name, url, cents):
    x, land = stroke(name, url); ratio = 2 ** (cents / 1200); sec = 5. if name in ('crash', 'gong', 'triangle', 'cymbal', 'swell', 'longswell', 'marktree', 'marktree-up', 'marktree-down', 'belltree', 'fingercymbals', 'snare-roll') else 1.2
    x = repitch(x[:int((sec + land) * SR)], ratio).copy(); f = min(len(x), int(.05 * SR)); x[-f:] *= np.linspace(1, 0, f)[:, None]
    if name in DAMPED: x *= np.exp(-np.maximum(0, np.arange(len(x)) / SR - land - .12) / DAMPED[name])[:, None].astype(np.float32)
    return x, land / ratio


def hit(name, vel, turn, r):
    """A drum stroke with a slightly different tone every time."""
    path, keys, land = DRUMS[name]; k = keys[turn % len(keys)]; rs = [q for q in regions(name) if q['key'] == k]; off = min(max(q['vlo'] - vel, vel - q['vhi'], 0) for q in rs); rs = sorted((q for q in rs if max(q['vlo'] - vel, vel - q['vhi'], 0) == off), key=lambda q: q['url'])
    x, land = toned(name, rs[(turn // len(keys)) % len(rs)]['url'], int(r.integers(-2, 3)) * 22 if r is not None else 0)
    return x * db(34 * np.log10(max(vel, 8) / 90)), land


def place(x, pan, width):
    mid, side = x.mean(1), (x[:, 0] - x[:, 1]) / 2 * width; a = (pan + 1) * np.pi / 4
    return np.stack([mid * np.cos(a) * 1.4142 + side, mid * np.sin(a) * 1.4142 - side], 1).astype(np.float32)


def perform(part, bpm, seconds, pre=0., tail=4., seed=1):
    """Play a part. `pre` seconds of room are kept before the first beat for slow attacks."""
    r = np.random.default_rng(seed); y = np.zeros((int((pre + seconds + tail) * SR), 2), np.float32); beat = 60 / bpm
    restart(); drum = part.name in DRUMS
    for i, (b, d, n, v, slur) in enumerate(sorted(part.ev)):
        v = float(np.clip(v + r.normal(0, part.live * .6), 6, 127)); x, early = hit(part.name, v, i, r) if drum else voice(part.name, n, v, d * beat, slur)
        at = int((pre + b * beat + (np.clip(r.normal(0, part.loose), -.018, .018) if part.loose else 0) - early) * SR)
        if at < 0: x = x[-at:]; at = 0
        k = min(len(x), len(y) - at)
        if k > 0: y[at:at + k] += x[:k]
    if part.curve:
        c = sorted(part.curve); y *= db(np.interp((np.arange(len(y)) / SR - pre) / beat, [p[0] for p in c], [p[1] for p in c]))[:, None].astype(np.float32)
    if part.lo: y = filt(y, 'high', part.lo)
    if part.hi: y = filt(y, 'low', part.hi)
    return place(y, part.pan, part.width)


def room(seconds=1.9, dark=.5, seed=3, pre=.02, size=1.):
    """A hall: a few early reflections, then a tail in which the high notes die first."""
    r = np.random.default_rng(seed); n = int((seconds * 1.15 + pre) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2), np.float32); edges = [60, 180, 400, 900, 2000, 4200, 9000]
    for c in range(2):
        w = r.standard_normal(n)
        for k in range(6):
            f = np.sqrt(edges[k] * edges[k + 1]); rt = seconds * np.interp(np.log2(f), np.log2([100, 400, 1000, 3000, 8000]), [1.05, 1, .92, 1 - .55 * dark, 1 - .85 * dark])
            band = filt(filt(w, 'high', edges[k], 1), 'low', edges[k + 1], 1); level = np.interp(np.log2(f), np.log2([100, 400, 1500, 4000, 8000]), [.55, 1, .9, .62 - .3 * dark, .4 - .3 * dark])
            grow = np.clip((t - pre) / .03, 0, 1) ** 1.2; out[:, c] += band * level * grow * np.exp(-np.maximum(0, t - pre) * 6.9 / rt)
        for k in range(10):
            d = int((.006 + size * (.0045 * k + r.uniform(0, .004))) * SR); j = np.arange(48); out[d:d + 48, c] += (r.choice([-1, 1]) * 3.2 * .8 ** k * np.exp(-j / (4 + 9 * dark)) * .6).astype(np.float32)
    return out / np.sqrt((out ** 2).sum(0, keepdims=True))


def echo(x, ir): return np.stack([fftconvolve(x[:, c], ir[:, c]) for c in range(2)], 1).astype(np.float32)


def _perform(a): return perform(*a)


def balance(parts, bpm, seconds, ir, pre=0., tail=4., seed=5, pool=None):
    """Play all parts, bring each to its loudness and add the room."""
    total = None; wet = None; report = {}
    names = [n for n in parts if parts[n].ev]; jobs = [(parts[n], bpm, seconds, pre, tail, seed + i) for i, n in enumerate(names)]
    for name, x in zip(names, pool.map(_perform, jobs) if pool else map(_perform, jobs)):
        p = parts[name]; had = loudness(x); x *= db(p.level - had); report[name] = round(had, 1)
        total = x if total is None else total + x; wet = x * p.wet if wet is None else wet + x * p.wet
    w = echo(wet, ir); y = np.zeros((len(w), 2), np.float32); y[:len(total)] += total; return y + w, report


def fold(y, seconds, pre=0.):
    """What sounds before the loop and after it goes round to its other end, so the loop has no seam."""
    L = int(round(seconds * SR)); at = (np.arange(len(y)) - int(pre * SR)) % L; out = np.zeros((L, 2), np.float32)
    for c in range(2): out[:, c] = np.bincount(at, y[:, c], L)
    return out


def limit(y, ceiling=-1.5):
    """Round off the few highest peaks."""
    c = db(ceiling); k = c * .7; a = np.abs(y); return np.where(a > k, np.sign(y) * (k + (c - k) * np.tanh((a - k) / (c - k))), y).astype(np.float32)


def master(y, lufs, ceiling=-1.5, loop=True):
    had = loudness(np.concatenate([y, y]) if loop else y); return limit(y * db(lufs - had), ceiling), had


# ------------------------------------------------------------------------------------------------ harmony
CHORDS = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11), 'maj9': (0, 4, 7, 11, 14), 'm7': (0, 3, 7, 10), 'm9': (0, 3, 7, 10, 14), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), 'sus': (0, 5, 7), '7sus': (0, 5, 7, 10), 'dim7': (0, 3, 6, 9), '7b9': (0, 4, 7, 10, 13), 'add9': (0, 4, 7, 14), 'dim': (0, 3, 6)}


def chord(symbol):
    """'Gm6/Bb' -> (pitch classes, bass)"""
    head, _, bass = symbol.partition('/'); i = 2 if head[1:2] in ('#', 'b') else 1; root = (m(head[:i] + '4')) % 12; pcs = [(root + k) % 12 for k in CHORDS[head[i:]]]
    return pcs, m(bass + '4') % 12 if bass else root


def near(pc, target): return min((pc + 12 * o for o in range(1, 10)), key=lambda n: abs(n - target))


def voicing(pcs, centre, before=None, n=4):
    """A close chord around `centre` that moves as little as possible from the one before."""
    best = None
    for notes in itertools.product(*[[k for k in range(centre - 9, centre + 10) if k % 12 == p] for p in pcs[:n]]):
        v = sorted(notes); cost = abs(sum(v) / len(v) - centre) * .9 + max(0, v[-1] - v[0] - 12) * 2 + (3 if v[1] - v[0] < 3 else 0)
        if before: cost += sum(abs(a - b) for a, b in zip(v, before)) * .5
        if best is None or cost < best[0]: best = (cost, v)
    return best[1]


def rising(symbol, low, count=7):
    """Chord tones upwards from about `low`."""
    pcs, _ = chord(symbol); out = []; k = low
    while len(out) < count:
        if k % 12 in pcs[:4]: out.append(k)
        k += 1
    return out
