"""Measure what was rendered: loudness, brightness, notes and hit times of the effects, seams and balance of the music."""
import json
from engine import *

NAMES = 'C C# D D# E F F# G G# A A# B'.split()


def spectrum(y): n = max(len(y), 1 << 17); return np.abs(np.fft.rfft(kweight(y).mean(1) * np.hanning(len(y)), n)) ** 2, np.fft.rfftfreq(n, 1 / SR)


def effects(w):
    y = sf.read(f'{OUT}/sfx-{w}.wav', dtype='float32')[0]; print(f'== {w}: effects')
    for k, (start, length, *loop) in json.load(open(f'{OUT}/sfx-{w}.json')).items():
        a = y[int(start * SR):int((start + length) * SR)]; P, f = spectrum(a); q = (f > 130) & (f < 3000); chroma = np.zeros(12); np.add.at(chroma, (np.round(12 * np.log2(f[q] / 440) + 69) % 12).astype(int), P[q]); top = [NAMES[i] for i in np.argsort(chroma)[::-1][:4] if chroma[i] > chroma.max() * .02]
        e = np.sqrt(average((a ** 2).sum(1), 220)); end = np.nonzero(e > e.max() * .1)[0][-1] / SR
        print(f"{k:9s} {length:4.2f} s {'loop' if loop else '    '} {loudness(np.concatenate([a, a]) if loop else a):6.1f} LUFS  peak {20 * np.log10(np.abs(a).max()):5.1f} dB  centre {(P * f).sum() / P.sum():5.0f} Hz  hits at {e.argmax() / SR:.2f} s, fades by {end:.2f} s  notes {' '.join(top)}")


def music(n):
    y = sf.read(f'{OUT}/{n}.wav', dtype='float32')[0]; twice = np.concatenate([y, y]); step = np.abs(np.diff(np.concatenate([y[-2000:], y[:2000]]), axis=0)).max(1); parts = [loudness(twice[i * SR:(i + 3) * SR], gate=False, block=3.) for i in range(0, int(len(y) / SR), 2)]; P, f = spectrum(y)
    print(f'{n:15s} {len(y) / SR:6.2f} s {loudness(twice):6.1f} LUFS  peak {20 * np.log10(np.abs(y).max()):5.1f} dB  every 3 s {min(parts):.1f} to {max(parts):.1f}  centre {(P * f).sum() / P.sum():5.0f} Hz  step at the seam {step[1999]:.4f} (largest near it {step.max():.4f})')


if __name__ == '__main__':
    print('== music')
    for n in ('bloom-bed', 'bloom-tune', 'bloom-feature', 'blight-bed', 'blight-tune', 'blight-feature'): music(n)
    for w in ('bloom', 'blight'): effects(w)
