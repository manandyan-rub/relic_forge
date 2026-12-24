"""Tiny orchestra: symbolic parts -> FluidSynth (FluidR3 GM, MIT licence) -> stereo mix with our own room, folded into seamless loops."""
import warnings; warnings.filterwarnings('ignore')
import mido, subprocess, numpy as np, os, tempfile, random
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt
SR=44100; SF=os.environ.get('SOUNDFONT','/usr/share/sounds/sf2/FluidR3_GM.sf2'); rng=random.Random(7)
OUT=os.environ.get('AUDIO_OUT','/tmp/last-petal-audio')  # rendered WAV files, before encoding
P=dict(celesta=8,glock=9,box=10,vibes=11,marimba=12,xylo=13,bells=14,nylon=24,bass=32,violin=40,viola=41,cello=42,cbass=43,trem=44,pizz=45,harp=46,timp=47,strings=48,slow=49,aah=52,ooh=53,trumpet=56,trombone=57,tuba=58,mute=59,horn=60,brass=61,oboe=68,enghorn=69,bassoon=70,clar=71,picc=72,flute=73,recorder=74,pan=75,ocarina=79,kalimba=108,tinkle=112,agogo=113,wood=115,taiko=116,tom=117,revcym=119)
N={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def m(name):
    p=N[name[0]]; i=1
    while name[i] in '#b': p+=1 if name[i]=='#' else -1; i+=1
    return p+12*(int(name[i:])+1)
class Part:
    def __init__(s,prog,vol=0,pan=0,wet=.25,kit=False,jit=.008,vjit=6,lo=None,hi=None,att=0):
        s.prog,s.vol,s.pan,s.wet,s.kit,s.jit,s.vjit,s.lo,s.hi,s.att=prog,vol,pan,wet,kit,jit,vjit,lo,hi,att; s.ev=[]; s.cc=[]
    def add(s,beat,dur,note,vel=80):
        for k in (note if isinstance(note,(list,tuple)) else [note]): s.ev.append((beat,dur,m(k) if isinstance(k,str) else k,vel))
        return s
    def line(s,start,seq,vel=80,oct=0,leg=.96):
        """seq: 'F#5:1 A5:.5 -:1' note:beats"""
        b=start
        for tok in seq.split():
            n,d=tok.split(':'); d=float(d)
            if n!='-': s.add(b,d*leg,m(n)+12*oct,vel+(6 if abs(b-round(b))<1e-6 and round(b)%4==0 else 0))
            b+=d
        return b
    def swell(s,start,end,a,b,steps=16):
        for i in range(steps+1): s.cc.append((start+(end-start)*i/steps,11,int(a+(b-a)*i/steps)))
def render(part,bpm,tail=4.):
    mid=mido.MidiFile(ticks_per_beat=960); t=mido.MidiTrack(); mid.tracks.append(t); ch=9 if part.kit else 0
    t.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(bpm))); t.append(mido.Message('program_change',program=part.prog,channel=ch))
    ms=[]
    for b,d,n,v in part.ev:
        j=rng.uniform(-part.jit,part.jit)*bpm/60 if part.jit else 0; b2=max(0,b+j); v2=max(8,min(127,int(v+rng.uniform(-part.vjit,part.vjit))))
        ms.append((b2,1,mido.Message('note_on',note=int(n),velocity=v2,channel=ch))); ms.append((b2+max(.05,d),0,mido.Message('note_off',note=int(n),velocity=0,channel=ch)))
    for b,c,v in part.cc: ms.append((max(0,b),-1,mido.Message('control_change',control=c,value=max(0,min(127,v)),channel=ch)))
    ms.sort(key=lambda x:(x[0],x[1])); last=0
    for b,_,msg in ms: tk=int(round(b*960)); msg.time=max(0,tk-last); last=max(last,tk); t.append(msg)
    t.append(mido.MetaMessage('end_of_track',time=int(tail*bpm/60*960)))
    with tempfile.TemporaryDirectory() as d:
        mid.save(d+'/a.mid'); subprocess.run(['fluidsynth','-ni','-q','-g','0.7','-R','0','-C','0','-r',str(SR),'-T','wav','-O','float','-F',d+'/a.wav',SF,d+'/a.mid'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        sr,x=wavfile.read(d+'/a.wav')
    return x.astype(np.float32)
def filt(x,kind,f,order=2): return sosfilt(butter(order,f,kind,fs=SR,output='sos'),x,axis=0).astype(np.float32)
def room(sec=2.4,bright=.55,seed=3,pre=.018):
    r=np.random.default_rng(seed); n=int(sec*SR); t=np.arange(n)/SR; out=np.zeros((n,2),np.float32)
    for c in range(2):
        w=r.standard_normal(n); lo=filt(w,'low',900); hi=w-lo; hi=filt(hi,'low',6500)
        out[:,c]=lo*np.exp(-t*6.9/sec)+hi*bright*np.exp(-t*6.9/(sec*.55))
        for k in range(9): d=int((.007+.006*k+r.uniform(0,.004))*SR); out[d,c]+=(.5*.78**k)*r.choice([-1,1])*18
    p=np.zeros((int(pre*SR),2),np.float32); out=np.concatenate([p,out]); return out/np.sqrt((out**2).sum(0,keepdims=True))
def pan(x,p): a=(p+1)*np.pi/4; mid=x.mean(1,keepdims=True); w=.45; st=x*(1-w)+mid*w; return st*np.array([[np.cos(a)*1.414,np.sin(a)*1.414]],np.float32)
def mix(parts,bpm,beats,ir,loop=True,tail=3.5,solo=None,length=None):
    L=int(round((length or beats*60/bpm)*SR)); T=L+int(tail*SR)+len(ir); dry=np.zeros((T,2),np.float32); wet=np.zeros((T,2),np.float32); lev={}
    for name,p in parts.items():
        if not p.ev: continue
        x=render(p,bpm,tail)[:T]
        if p.lo: x=filt(x,'high',p.lo)
        if p.hi: x=filt(x,'low',p.hi)
        x=pan(x,p.pan)*10**(p.vol/20); dry[:len(x)]+=x; wet[:len(x)]+=x*p.wet; lev[name]=20*np.log10(np.sqrt((x[:L]**2).mean())+1e-9)
    w=np.stack([fftconvolve(wet[:,c],ir[:,c])[:T] for c in range(2)],1).astype(np.float32); y=dry+w
    if loop:
        out=np.zeros((L,2),np.float32)
        for k in range(0,T,L): seg=y[k:k+L]; out[:len(seg)]+=seg
        y=out
    return y,lev
def master(y,lufs,ceil=-1.5,loop=True):
    import pyloudnorm as pyln
    z=np.concatenate([y,y]) if loop else y
    if len(z)<SR//2: z=np.concatenate([z,np.zeros((SR,2),np.float32)])
    l=pyln.Meter(SR,block_size=min(.4,len(z)/SR*.5)).integrated_loudness(z); y=y*10**((lufs-l)/20); c=10**(ceil/20); a=np.abs(y); k=c*.72
    y=np.where(a>k,np.sign(y)*(k+(c-k)*np.tanh((a-k)/(c-k))),y).astype(np.float32); return y,l
# harmony
CH={'':(0,4,7),'m':(0,3,7),'7':(0,4,7,10),'maj7':(0,4,7,11),'maj9':(0,4,7,11,14),'m7':(0,3,7,10),'m9':(0,3,7,10,14),'6':(0,4,7,9),'m6':(0,3,7,9),'sus':(0,5,7),'7sus':(0,5,7,10),'dim7':(0,3,6,9),'7b9':(0,4,7,10,13),'add9':(0,4,7,14),'dim':(0,3,6)}
def chord(sym):
    b=None
    if '/' in sym: sym,b=sym.split('/')
    i=2 if len(sym)>1 and sym[1] in '#b' else 1; r=(N[sym[0]]+(1 if sym[1:2]=='#' else -1 if sym[1:2]=='b' else 0))%12
    pcs=[(r+k)%12 for k in CH[sym[i:]]]; bp=r if b is None else (N[b[0]]+(1 if b[1:2]=='#' else -1 if b[1:2]=='b' else 0))%12
    return pcs,bp
def near(pc,target): return min((pc+12*o for o in range(1,10)),key=lambda n:abs(n-target))
def voice(pcs,center,prev=None,n=4):
    """close voicing that moves as little as possible from the previous one"""
    if prev is None: return sorted({near(p,center+3*i-3) for i,p in enumerate(pcs[:n])})
    out=[]
    for i,p in enumerate(pcs[:n]): out.append(near(p,prev[min(i,len(prev)-1)]))
    return sorted(set(out))
def arp(sym,low): # rising chord tones from about `low`
    pcs,_=chord(sym); notes=[]; k=low
    while len(notes)<7:
        if k%12 in pcs[:4]: notes.append(k)
        k+=1
    return notes
