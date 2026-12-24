"""The music: Bloom (D major waltz) and Blight (D minor), each as a bed, a tune and a Free Spins version."""
import sys, numpy as np
from engine import *
from scipy.io import wavfile
os.makedirs(OUT,exist_ok=True)

# ---------------------------------------------------------------- Bloom: storybook waltz, D major, 3/4
BC='Dmaj9 Bm7 Gmaj7 A7sus F#m7 Bm7 Em9 A7 Dmaj9 Bm7 Gmaj7 Gm6 D/F# B7 Em7 D6 Gmaj7 A/G F#m7 Bm7 Em7 A7 Dmaj7 D7 Gmaj7 Gm6 D/F# Bm7 E7 A7sus A7 Dadd9'.split()
BM='''F#5:1 A5:.5 B5:.5 A5:1 | F#5:1.5 E5:.5 D5:1 | B4:1 D5:.5 E5:.5 G5:1 | E5:2 A4:.5 D5:.5 |
A5:1 C#6:.5 B5:.5 A5:1 | F#5:1 D5:1 F#5:1 | G5:1 F#5:.5 E5:.5 B4:1 | C#5:2 E5:1 |
F#5:1 A5:.5 B5:.5 D6:1 | D6:1 B5:.5 A5:.5 F#5:1 | G5:1 B5:1 D6:1 | Bb5:2 G5:1 |
A5:1 F#5:.5 G5:.5 A5:1 | D#5:1 F#5:1 A5:1 | G5:1 E5:.5 D5:.5 B4:1 | D5:2 -:1'''
BB='''B4:2 D5:1 | C#5:2 E5:1 | A4:1 C#5:1 E5:1 | D5:2 F#5:1 | G5:1.5 F#5:.5 E5:1 | C#5:1 E5:1 G5:1 | F#5:2 E5:1 | D5:1 E5:.5 F#5:.5 A5:1'''
BA='''B5:1 A5:.5 B5:.5 D6:1 | Bb5:1 A5:.5 G5:.5 E5:1 | F#5:1 A5:1 D6:1 | D6:1 B5:1 F#5:1 | G#5:1 B5:1 E5:1 | A5:2 G5:1 | C#5:1 E5:.5 G5:.5 A5:1 | A5:1.5 F#5:.5 E5:1'''
cl=lambda s:' '.join(s.replace('|',' ').split())
def tr(p,k):
    p.ev=[(b,d,n+k,v) for b,d,n,v in p.ev]
def bloom(fs=False):
    bpm=150 if fs else 108; K=2 if fs else 0; beats=96; A={}; B={}
    harp=Part(P['harp'],-3,-.3,.34); pad=Part(P['slow'],-4 if not fs else -5,.05,.4,jit=.02); bass=Part(P['pizz'],-3,.0,.16,hi=2600); cb=Part(P['cbass'],-6,0,.2)
    ooh=Part(P['ooh'],-9,.15,.5,jit=.02); pz=Part(P['pizz'],-5,.32,.3); box=Part(P['box'],-1,-.06,.36); cel=Part(P['celesta'],-7,.12,.36); clar=Part(P['clar'],-8,.24,.34); fl=Part(P['flute'],-7,-.2,.4)
    gl=Part(P['glock'],-5,.4,.5); kit=Part(48,-3 if not fs else -9,.1,.3,kit=True); horn=Part(P['horn'],-8,-.3,.45,jit=.015); st=Part(P['strings'],-4,-.15,.34,jit=.01); tim=Part(P['timp'],-3,0,.35); tk=Part(P['taiko'],-10,0,.3)
    prev=None; pv2=None
    for i,c in enumerate(BC):
        b=i*3; pcs,bp=chord(c); ar=arp(c,50); hv=60 if i<16 else 66
        for j,k in enumerate((0,2,3,4,3,2)): harp.add(b+j*.5,1.1 if j else 1.6,ar[k],hv+(12 if j==0 else 0)-(3 if j%2 else 0))
        prev=voice(pcs,62,prev); pad.add(b,3.05,prev,52); r=near(bp,40); bass.add(b,.9,r,86); cb.add(b,2.6,r,46)
        if i%4==3: bass.add(b+2,.6,near((bp+7)%12,43),66)
        pv2=voice(pcs[:4],69,pv2,3)
        for q in(1,2): pz.add(b+q,.34,pv2,58 if q==1 else 50)
        if fs:
            tk.add(b,.5,near(bp,41),78 if i%2==0 else 66); tk.add(b+2.5,.3,near(bp,48),44)
            for q in range(6): st.add(b+q*.5,.26,pv2,66 if q%2==0 else 48)
            for q in(1,2): kit.add(b+q,.2,54,62-q*8)
            for q in range(6): kit.add(b+q*.5,.1,70,46 if q%2 else 34)
            kit.add(b,.3,36,64)
            if i%8==7: 
                for q in range(8): kit.add(b+1+q*.25,.1,38,34+q*7)
                kit.add(b+2.98,.6,49,74)
        else:
            if i%4==0: kit.add(b,.8,81,40)
            for q in(1,2): kit.add(b+q,.1,82,30 if q==1 else 24)
        if 16<=i<24 or fs: ooh.add(b,3,[near(p,67) for p in pcs[:3]],50)
    pad.swell(0,48,84,108); pad.swell(48,72,108,92); pad.swell(72,96,92,84)
    mel1,mel2,mel3=cl(BM),cl(BB),cl(BA)
    box.line(0,mel1,76); cel.line(0,mel1,60); clar.line(48,mel2,70,leg=1.0); box.line(48,mel2,44,oct=1); box.line(72,mel3,80); cel.line(72,mel3,66); fl.line(72,mel3,58,leg=1.0)
    # clarinet answers in the long bars of the first half, then holds a quiet line under the last tune
    clar.line(9,'F#4:1 G4:1 A4:1',52); clar.line(21,'E4:1 F#4:1 G4:1',52); clar.line(33,'D5:1.5 Bb4:.5 G4:1',54); clar.line(45,'F#4:1 A4:1 D5:1',52); clar.line(72,'D5:3 D5:3 A4:3 B4:3 B4:3 D5:3 C#5:3 A4:2',50,leg=1.0)
    for b,ns in((11,'E6 A6 D7'),(23,'C#6 E6 A6'),(35,'D6 G6 Bb6'),(46,'A6 D7 F#7'),(71,'F#6 A6 D7'),(94,'A6 E7 A7')):
        for j,x in enumerate(ns.split()): gl.add(b+j*.25,1,x,54-j*4)
    if fs:
        horn.line(0,'A4:3 B4:3 B4:3 D5:3 C#5:3 D5:3 B4:3 C#5:3 A4:3 B4:3 B4:3 Bb4:3 A4:3 A4:3 B4:3 A4:3 B4:3 C#5:3 C#5:3 D5:3 B4:3 C#5:3 D5:3 C5:3 D5:3 Bb4:3 A4:3 B4:3 B4:3 D5:3 C#5:3 A4:3',62,leg=1.0)
        fl.line(0,mel1,66,oct=1); gl.line(0,mel1,44,oct=1); gl.line(72,mel3,50,oct=1); cel.line(48,mel2,62,oct=1)
        for i in range(0,32,8): tim.add(i*3,1,near(chord(BC[i])[1],45),70)
        harp.vol=-6; box.vol=0; cel.vol=-4
        parts=dict(harp=harp,pad=pad,bass=bass,cb=cb,ooh=ooh,pz=pz,box=box,cel=cel,clar=clar,fl=fl,gl=gl,kit=kit,horn=horn,st=st,tim=tim,tk=tk)
        for n,p in parts.items():
            if n!='kit': tr(p,K)
        return {'bloom-feature':(parts,bpm,beats,-18.5)}
    return {'bloom-bed':(dict(harp=harp,pad=pad,bass=bass,cb=cb,ooh=ooh),bpm,beats,-23.0),'bloom-tune':(dict(pz=pz,box=box,cel=cel,clar=clar,fl=fl,gl=gl,kit=kit),bpm,beats,-22.0)}

# ---------------------------------------------------------------- Blight: withered garden, D minor, 4/4
GC='Dm Dm/C Bbmaj7 A7 Dm Gm6 Edim7 A7b9 Bbmaj7 F/A Gm7 D/F# Gm Bbdim7 Dm/A A7'.split()
GM='''D4:1.5 F4:.5 A4:1 G4:.5 F4:.5 | E4:1.5 D4:.5 E4:2 | F4:1 D4:1 Bb3:1 D4:1 | C#4:3 -:1 |
A4:1.5 Bb4:.5 A4:1 F4:1 | G4:1 Bb4:1 E4:2 | G4:1 Bb4:.5 C#5:.5 E5:2 | C#5:2 A4:2 |
D5:1.5 C5:.5 Bb4:2 | A4:1.5 G4:.5 F4:2 | G4:1 A4:1 Bb4:1 D5:1 | A4:3 F#4:1 |
G4:1 Bb4:1 D5:1 G5:1 | E5:1 G5:1 Bb4:2 | F5:1 E5:.5 D5:.5 A4:2 | C#5:2 E5:1 A4:1'''
def blight(fs=False):
    bpm=132 if fs else 84; beats=64; mel=cl(GM)
    low=Part(P['slow'],-9,-.1,.42,jit=.02); cb=Part(P['cbass'],-8,0,.24); harp=Part(P['harp'],-5,.3,.42); ooh=Part(P['ooh'],-9,0,.6,jit=.02); aah=Part(P['aah'],-12,.0,.5,jit=.02); vc=Part(P['pizz'],-3,-.28,.3,hi=3200)
    bsn=Part(P['bassoon'],-5,-.12,.36); eng=Part(P['enghorn'],-9,.2,.42); box=Part(P['box'],-3,.26,.5); cel=Part(P['celesta'],-4,-.3,.5); tim=Part(P['timp'],-2,0,.42); bell=Part(P['bells'],-7,.35,.6); kit=Part(48,-3 if not fs else -9,.15,.42,kit=True)
    st=Part(P['cello'],4,-.2,.26,jit=.006); va=Part(P['viola'],2,.22,.28,jit=.006); br=Part(P['trombone'],-6,.18,.36); hn=Part(P['horn'],-8,-.24,.42,jit=.012); tk=Part(P['taiko'],-6,0,.32); trm=Part(P['trem'],-14,.3,.45,jit=.02); tr1=Part(P['trumpet'],-7,.2,.4)
    prev=None
    for i,c in enumerate(GC):
        b=i*4; pcs,bp=chord(c); prev=voice(pcs,57,prev); low.add(b,4.1,prev,58); r=near(bp,38); cb.add(b,3.8,r,62); ar=arp(c,45)
        if not fs:
            for j,k in enumerate((0,2,4,3,5,4,3,2)): harp.add(b+j*.5,1.4,ar[k],56+(10 if j==0 else 0)-(5 if j%2 else 0))
            for q,k,v in((0,0,74),(1.5,1,52),(2,2,62),(3.5,1,48)): vc.add(b+q,.5,near(pcs[k%len(pcs)],45),v)
            tim.add(b,1.2,near(bp,41),58); tim.add(b+.5,.8,near(bp,41),40)
            for q,v in((1,38),(2.75,26),(3,34)): kit.add(b+q,.1,75 if q!=2.75 else 76,v)
            for q in range(8): kit.add(b+q*.5,.1,70,18 if q%2 else 26)
            ooh.add(b,4,[near(p,62) for p in pcs[:3]],52)
            if i%4==0: bell.add(b,4,near(bp,62),56)
        else:
            pat=(0,0,1,0,2,0,1,0) 
            for q,k in enumerate(pat): st.add(b+q*.5,.3,near(pcs[k%len(pcs)],50),88 if q%4==0 else 66); va.add(b+q*.5,.3,near(pcs[(k+1)%len(pcs)],62),76 if q%4==0 else 56)
            for q,v in((0,104),(1.5,72),(2,88),(3,62),(3.5,78)): tk.add(b+q,.4,near(bp,41),v)
            for q in range(8): kit.add(b+q*.5,.1,70,48 if q%2 else 34)
            kit.add(b+1,.2,38,58); kit.add(b+3,.2,38,64); kit.add(b,.3,36,84)
            br.add(b,.45,[near(bp,43),near(pcs[1],53)],84); br.add(b+1.5,.3,[near(bp,43),near(pcs[2],50)],68)
            aah.add(b,4,[near(p,65) for p in pcs[:3]],64); trm.add(b,4,[near(p,76) for p in pcs[:3]],46); vc.add(b,.8,near(bp,38),84)
            if i%8==7:
                for q in range(8): kit.add(b+2+q*.25,.1,38,40+q*8)
                kit.add(b+3.98,.8,49,88)
            if i%4==0: tim.add(b,1.5,near(bp,45),84); bell.add(b,4,near(bp,62),58)
    low.swell(0,32,78,108); low.swell(32,48,108,96); low.swell(48,64,96,78)
    if fs:
        hn.line(0,mel,84,oct=0,leg=.98); tr1.line(32,' '.join(mel.split()[0:0]) or cl('''D5:1.5 C5:.5 Bb4:2 | A4:1.5 G4:.5 F4:2 | G4:1 A4:1 Bb4:1 D5:1 | A4:3 F#4:1 | G4:1 Bb4:1 D5:1 G5:1 | E5:1 G5:1 Bb4:2 | F5:1 E5:.5 D5:.5 A4:2 | C#5:2 E5:1 A4:1'''),74)
        cel.line(0,mel,72,oct=1); box.line(0,mel,72,oct=1); cel.vol=-5; box.vol=-4
        return {'blight-feature':(dict(low=low,cb=cb,aah=aah,vc=vc,box=box,cel=cel,tim=tim,bell=bell,kit=kit,st=st,va=va,br=br,hn=hn,tk=tk,trm=trm,tr1=tr1),bpm,beats,-18.5)}
    bsn.line(0,mel,74,leg=1.0); eng.line(32,cl('F4:2 D4:2 | C4:2 A3:2 | Bb3:2 G4:2 | F#4:3 D4:1 | Bb4:2 G4:2 | G4:2 E4:2 | D4:2 F4:2 | E4:2 C#4:2'),58,leg=1.0)
    # the music box answers a beat late, like something remembered
    box.line(.5,mel,54,oct=1); cel.line(16.25,cl('A5:1 F5:1 D5:2 | Bb5:1 G5:1 E5:2 | -:4 | E6:.5 C#6:.5 A5:1 -:2'),50)
    return {'blight-bed':(dict(low=low,cb=cb,harp=harp,ooh=ooh,tim=tim,bell=bell),bpm,beats,-23.0),'blight-tune':(dict(vc=vc,bsn=bsn,eng=eng,box=box,cel=cel,kit=kit),bpm,beats,-22.0)}

def clash(parts,name):
    """strong-beat semitone clashes between pitched parts"""
    from collections import defaultdict
    g=defaultdict(list)
    for n,p in parts.items():
        if p.kit: continue
        for b,d,k,v in p.ev:
            for q in np.arange(np.ceil(b*2)/2,b+d-.05,.5): g[float(q)].append((k,n))
    bad=[]
    for q,l in sorted(g.items()):
        pcs=defaultdict(set)
        for k,n in l: pcs[k%12].add(n)
        for a in pcs:
            if (a+1)%12 in pcs and len(pcs)<=4: bad.append((q,a))
    print(name,'thin-texture semitone rubs:',len(bad),bad[:6])

if __name__=='__main__':
    IR={'bloom':room(2.1,.6,3),'blight':room(3.6,.42,5,.03)}; sel=sys.argv[1:]
    for fn in(bloom,blight):
        for fs in(False,True):
            for name,(parts,bpm,beats,lufs) in fn(fs).items():
                if sel and name not in sel: continue
                y,lev=mix(parts,bpm,beats,IR[name.split('-')[0]]); y=filt(y,'high',32); y=y+filt(y,'high',2400,1)*.5
                if name=='blight-bed':
                    r=np.random.default_rng(1); L=len(y); w=r.standard_normal((L,2)).astype(np.float32); f=np.fft.rfftfreq(L,1/SR); S=np.fft.rfft(w,axis=0)*(np.exp(-((f-420)/260)**2)+.35*np.exp(-((f-900)/180)**2))[:,None]; w=np.fft.irfft(S,L,axis=0); t=np.arange(L)/L*2*np.pi; w*=(.55+.45*np.sin(3*t)*np.sin(5*t+1))[:,None]; y+=(w/np.abs(w).max()*.02).astype(np.float32)
                y,l0=master(y,lufs); clash(parts,name)
                wavfile.write(OUT+f'/{name}.wav',SR,y); F=np.abs(np.fft.rfft(y.mean(1)))**2; fr=np.fft.rfftfreq(len(y),1/SR); bd=[F[(fr>=a)&(fr<b)].sum() for a,b in((32,120),(120,400),(400,2000),(2000,6000),(6000,16000))]; T=sum(bd); print('   bands low/lowmid/mid/high/air %:',' '.join(f'{100*x/T:.1f}' for x in bd)); print(f'{name}: {len(y)/SR:.2f}s peak {20*np.log10(np.abs(y).max()):.1f} dBFS  '+' '.join(f'{k}:{v:.0f}' for k,v in lev.items()))
