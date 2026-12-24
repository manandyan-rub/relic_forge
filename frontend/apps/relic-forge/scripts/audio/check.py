"""Measure every effect: loudness, brightness, notes and the moment it hits."""
from engine import OUT
import json, numpy as np, warnings; warnings.filterwarnings('ignore')
from scipy.io import wavfile; import pyloudnorm as pyln
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
J=json.load(open(OUT+'/sfx.json')); names='C C# D D# E F F# G G# A A# B'.split(); SR=44100
fig,ax=plt.subplots(2,8,figsize=(22,6))
for wi,w in enumerate(('bloom','blight')):
    sr,y=wavfile.read(OUT+f'/sfx-{w}.wav'); print('==',w)
    col=0
    for k,v in J[w].items():
        a=y[int(v[0]*SR):int((v[0]+v[1])*SR)].mean(1); n=len(a)
        f=np.abs(np.fft.rfft(a*np.hanning(n),max(n,1<<16)))**2; fr=np.fft.rfftfreq(max(n,1<<16),1/SR); ch=np.zeros(12)
        q=(fr>130)&(fr<2400); pc=(np.round(12*np.log2(fr[q]/440)+69)%12).astype(int); np.add.at(ch,pc,f[q]); top=np.argsort(ch)[::-1][:4]
        e=np.array([np.sqrt((a[i:i+441]**2).mean()) for i in range(0,n-441,220)]); de=np.maximum(0,np.diff(np.log10(e+1e-4))*np.minimum(1,e[1:]/e.max()*2)); on=[round(i*220/SR,2) for i in np.argsort(de)[::-1][:3]]
        z=np.concatenate([a,np.zeros(max(0,SR//2-n))]); L=pyln.Meter(SR,block_size=min(.4,len(z)/SR*.8)).integrated_loudness(z)
        cen=(f*fr).sum()/f.sum(); print(f'{k:9s} {v[1]:4.2f}s  {L:6.1f} LUFS  centroid {cen:5.0f} Hz  notes {" ".join(names[i] for i in top)}  onsets {sorted(on)}')
        if k in('spin','roll','stop1','scatter3','suspense','wild','finish','award'):
            ax[wi][col].specgram(a+1e-6*np.random.randn(n),NFFT=1024,Fs=SR,noverlap=768,cmap='magma',vmin=-130,vmax=-40); ax[wi][col].set_ylim(0,9000); ax[wi][col].set_title(w+' '+k); col+=1
plt.tight_layout(); plt.savefig(OUT+'/effects.png',dpi=60)
