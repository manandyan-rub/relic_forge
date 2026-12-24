"""Rendered WAV files -> the MP3 files and the cue map the game loads."""
import json, subprocess, numpy as np, os
from scipy.io import wavfile
from engine import OUT
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../'); O=A+'static/audio/'; SR=44100; meta={'music':{},'sfx':json.load(open(OUT+'/sfx.json'))}
def enc(wav,mp3,kb): subprocess.run(['ffmpeg','-y','-v','error','-i',wav,'-codec:a','libmp3lame','-b:a',f'{kb}k','-ar','44100',mp3],check=True)
for n in('bloom-bed','bloom-tune','bloom-feature','blight-bed','blight-tune','blight-feature'):
    sr,y=wavfile.read(OUT+f'/{n}.wav'); k=SR//2; wavfile.write(OUT+'/tmp.wav',SR,np.concatenate([y[-k:],y,y[:k]])); enc(OUT+'/tmp.wav',O+n+'.mp3',112); meta['music'][n]=round(len(y)/SR,6)
for w in('bloom','blight'): enc(OUT+f'/sfx-{w}.wav',O+f'sfx-{w}.mp3',128)
json.dump(meta,open(A+'src/petal/audio-map.json','w'),indent='\t')
print({f:os.path.getsize(O+f)//1024 for f in sorted(os.listdir(O))})
