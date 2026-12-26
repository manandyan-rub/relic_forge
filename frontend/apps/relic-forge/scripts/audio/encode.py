"""Rendered WAV files -> the MP3 files and the cue map the game loads."""
import json, subprocess
from engine import *

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); AUDIO = os.path.join(APP, 'static', 'audio')


def mp3(wav, name): subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', wav, '-codec:a', 'libmp3lame', '-q:a', '4', '-ar', '44100', '-map_metadata', '-1', os.path.join(AUDIO, name + '.mp3')], check=True)


if __name__ == '__main__':
    places = {'music': {}, 'sfx': {}}
    for n in ('bloom-bed', 'bloom-tune', 'bloom-feature', 'blight-bed', 'blight-tune', 'blight-feature'):
        y = sf.read(f'{OUT}/{n}.wav', dtype='float32')[0]; k = SR // 2; sf.write(f'{OUT}/tmp.wav', np.concatenate([y[-k:], y, y[:k]]), SR, 'FLOAT'); mp3(f'{OUT}/tmp.wav', n); places['music'][n] = round(len(y) / SR, 6)
    os.remove(f'{OUT}/tmp.wav')
    for w in ('bloom', 'blight'): mp3(f'{OUT}/sfx-{w}.wav', f'sfx-{w}'); places['sfx'][w] = json.load(open(f'{OUT}/sfx-{w}.json'))
    with open(os.path.join(APP, 'src', 'petal', 'audio-map.json'), 'w', newline='\n') as f: json.dump(places, f, indent='\t')
    print({f: os.path.getsize(os.path.join(AUDIO, f)) // 1024 for f in sorted(os.listdir(AUDIO))}, 'KB')
