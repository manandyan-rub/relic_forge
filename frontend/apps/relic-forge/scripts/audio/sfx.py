"""All effects of both worlds, tuned to the key of their music, cut into one file per world."""
import json, os, numpy as np
from engine import *
from scipy.io import wavfile
from scipy.signal import stft, istft
R=np.random.default_rng(11); IRB=room(1.5,.6,3,.012); IRD=room(2.4,.42,5,.02)
def T(sec): return np.arange(int(sec*SR))/SR
def st(x): return np.stack([x,x],1).astype(np.float32) if x.ndim==1 else x.astype(np.float32)
def noise(sec,f0,f1,width=.5,curve=1.,seed=None):
    """band of noise whose centre glides from f0 to f1 (width in octaves)"""
    n=int(sec*SR); w=np.random.default_rng(seed or 5).standard_normal((2,n+4096)); f,t,Z=stft(w,SR,nperseg=1024,noverlap=896)
    p=np.clip(t/sec,0,1)**curve; c=f0*(f1/f0)**p; M=np.exp(-.5*(np.log2(np.maximum(f,20)[:,None]/c[None])/width)**2); _,y=istft(Z*M[None],SR,nperseg=1024,noverlap=896); y=y[:,:n].T; return (y/np.abs(y).max()).astype(np.float32)
def env(sec,a,d,hold=0): t=T(sec); return (np.minimum(1,t/max(a,1e-4))*np.where(t<a+hold,1,np.exp(-(t-a-hold)/d)))[:,None].astype(np.float32)
def thump(f0,f1,sec,d): t=T(sec); f=f1+(f0-f1)*np.exp(-t/.018); return st(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/d)*np.minimum(1,t/.0015))
def tick(f,sec=.03,d=.006,seed=1): t=T(sec); return st((np.sin(2*np.pi*f*t)*.7+np.random.default_rng(seed).standard_normal(len(t))*.3)*np.exp(-t/d)*np.minimum(1,t/.0005))
def put(dst,src,at,g=1.):
    i=int(at*SR); n=min(len(src),len(dst)-i)
    if n>0: dst[i:i+n]+=src[:n]*g
    return dst
def blank(sec): return np.zeros((int(sec*SR),2),np.float32)
def orch(sec,ir,parts,bpm=120): y,_=mix({str(i):p for i,p in enumerate(parts)},bpm,1,ir,loop=False,tail=1.2,length=sec); return y[:int(sec*SR)]
def sec2b(s): return s*2 # at 120 bpm
def run(prog,notes,at,step,dur=.6,vel=80,vol=0,pan=0,wet=.3,slope=0):
    p=Part(prog,vol,pan,wet,jit=0,vjit=3)
    for i,k in enumerate(notes.split() if isinstance(notes,str) else notes): p.add(sec2b(at+i*step),sec2b(dur),k,int(vel+slope*i))
    return p
def hit(prog,notes,at,dur=.8,vel=90,vol=0,pan=0,wet=.35): return Part(prog,vol,pan,wet,jit=0,vjit=2).add(sec2b(at),sec2b(dur),notes.split() if isinstance(notes,str) else notes,vel)
def kit(evs,vol=0,wet=.3): 
    p=Part(48,vol,0,wet,kit=True,jit=0,vjit=2)
    for at,k,v,*d in evs: p.add(sec2b(at),sec2b(d[0] if d else .3),k,v)
    return p
def fade(y,out=.12): n=int(out*SR); y=y.copy(); y[-n:]*=np.linspace(1,0,n)[:,None]**1.5; return y
def lvl(y,db): return y*(10**(db/20)/max(1e-6,np.abs(y).max()))
def fold(y,sec): # make a periodic loop of `sec`
    L=int(round(sec*SR)); o=np.zeros((L,2),np.float32)
    for k in range(0,len(y),L): s=y[k:k+L]; o[:len(s)]+=s
    return o
def build(w):
    B=w=='bloom'; ir=IRB if B else IRD; C={}; loops={}
    # --- interface
    c=blank(.1); put(c,tick(1500 if B else 980,.05,.008),0,.7); put(c,thump(420,260,.08,.018),0,.5); C['click']=lvl(c,-13)
    C['up']=lvl(fade(orch(.42,ir,[run(P['kalimba'],'A5 D6' if B else 'A4 D5',0,.07,.3,84,wet=.14)])),-14); C['down']=lvl(fade(orch(.42,ir,[run(P['kalimba'],'D6 A5' if B else 'D5 A4',0,.07,.3,80,wet=.14)])),-14)
    o=orch(.7,ir,[run(P['harp'],'D5 A5 D6' if B else 'D4 A4 D5',.02,.055,.5,74)]); put(o,noise(.3,700,3200,.7)*env(.3,.08,.07),0,.05); C['open']=lvl(fade(o,.25),-13)
    o=orch(.6,ir,[run(P['harp'],'A5 D5' if B else 'A4 D4',.01,.06,.45,66)]); put(o,noise(.26,2600,600,.7)*env(.26,.03,.07),0,.05); C['close']=lvl(fade(o,.25),-15)
    c=orch(1.3,ir,[run(P['glock'],'D6 F#6 A6 D7' if B else 'D6 F6 A6 D7',.05,.07,.8,80,-2),hit(P['harp'],'D4 A4 F#5' if B else 'D3 A3 F4',.33,.9,92),hit(P['pizz'],'D3 D4',.33,.4,96)])
    for i in range(7): put(c,tick(5200+i*370,.05,.012,i),.02+i*.035,.10)
    C['buy']=lvl(fade(c,.4),-9)
    # --- reels
    g='D4 F#4 A4 B4 D5 F#5 A5 D6' if B else 'D3 F3 A3 C4 D4 F4 A4 D5'
    c=orch(.75,ir,[run(P['harp'],g,0,.026,.4,70,-1,slope=3)]); put(c,noise(.5,380 if B else 220,2600 if B else 1300,.8)*env(.5,.16,.1),0,.16); put(c,thump(150,80,.12,.04),0,.35); C['spin']=lvl(fade(c,.3),-11)
    n=19 if B else 16; L=1.0; c=blank(L); r=np.random.default_rng(4)
    for i in range(n):
        at=i/n+r.uniform(-.003,.003); f=(620 if B else 340)*(1+.10*((i*7)%5)/5); x=tick(f,.05,.007,i)*.5; y=thump(f*.5,f*.36,.05,.012)*.5; z=(x+y)*(.75+.25*r.random())*(1. if i%3 else 1.25)
        k=int((at%1)*SR); idx=(np.arange(len(z))+k)%len(c); c[idx]+=z
    F=np.fft.rfftfreq(len(c),1/SR); S=np.fft.rfft(np.random.default_rng(8).standard_normal((len(c),2)),axis=0)*np.exp(-.5*(np.log2(np.maximum(F,20)/(900 if B else 480))/.8)**2)[:,None]; wn=np.fft.irfft(S,len(c),axis=0); wn=wn/np.abs(wn).max(); c=c+wn.astype(np.float32)*.16
    C['roll']=lvl(filt(c,'low',5200),-19); loops['roll']=L
    for i,(a,b) in enumerate(zip(('D5 E5 F#5 A5 B5' if B else 'D4 F4 G4 A4 C5').split(),(128,122,117,112,106) if B else (104,99,95,91,86))):
        c=orch(.62,ir,[hit(P['marimba'],a,.004,.4,74,-1,(i-2)*.22,.2),hit(P['kalimba' if B else 'box'],a,.004,.45,70,-3,(i-2)*.22,.25)]); put(c,thump(b*2.1,b*.62,.2,.055 if B else .075),0,.55); put(c,tick(1150 if B else 700,.05,.007,i+20),0,.22); put(c,tick(2300 if B else 1500,.03,.004,i+40),.012,.10); C[f'stop{i+1}']=lvl(fade(c,.25),-10)
    sc=[('D6 F#6','D5'),('F#6 A6','F#5'),('A6 D7 F#7','A5')] if B else [('A5 D6','D4'),('C6 F6','F4'),('D6 F6 A6','A4')]
    for i,(hi,lo) in enumerate(sc):
        ps=[hit(P['glock'],hi,.0,1.1,96,-1,0,.5),hit(P['celesta'],hi,.03,1.,88,-1,.2,.5),hit(P['bells'],lo,0,1.2,58 if B else 82,-9 if B else -4,0,.5),run(P['harp'],' '.join(hi.split()+[lo]),.05,.05,.7,70,-5)]
        if i==2: ps+=[run(P['harp'],'D4 F#4 A4 D5 F#5 A5 D6 F#6' if B else 'D3 F3 A3 D4 F4 A4 D5 F5',.02,.035,.7,84,-1),hit(P['aah'],'D4 A4 F#5' if B else 'D3 A3 F4',.0,1.3,84,-5,0,.6),hit(P['timp'],'D3' if B else 'D2',0,.9,100,-1)]
        d=1.5 if i<2 else 2.2; c=orch(d,ir,ps); put(c,thump(150,64,.3,.09),0,.42 if i==2 else .24); C[f'scatter{i+1}']=lvl(fade(c,.6),-8-(2-i)*1.5)
    # suspense: tremolo strings, a heartbeat, a rising shimmer; 1.8 s loop
    L=1.8; ch='E4 G4 C#5 E5' if B else 'E3 Bb3 C#4 G4'; tr=Part(P['trem'],0,0,.4,jit=0); tr.add(0,sec2b(5.4),ch.split(),92); y=orch(5.6,ir,[tr])[int(1.8*SR):int(3.6*SR)]
    x=np.linspace(0,1,int(.25*SR))[:,None]; y2=orch(5.6,ir,[tr])[int(3.6*SR):int(3.6*SR)+len(x)]; y=y.copy(); y[:len(x)]=y[:len(x)]*np.sqrt(x)+y2*np.sqrt(1-x); y=lvl(y,-9)
    for q,v in((0,1),(.17,.7),(.9,1),(1.07,.7)): put(y,thump(120,48,.3,.075),q,.34*v)
    for i in range(24): y=y; k=i/24; z=tick(2400*(1+k*1.4) if B else 1300*(1+k*1.4),.05,.013,i); ix=(np.arange(len(z))+int(k*L*SR))%len(y); y[ix]+=z*(.03+.05*k)
    C['suspense']=lvl(y,-11); loops['suspense']=L
    # --- Wild: growth, a leap, and the medal at 0.5 s
    if B:
        c=orch(2.0,ir,[run(P['harp'],'D4 E4 F#4 A4 B4 D5 E5 F#5 A5 B5 D6',.0,.03,.7,72,0,slope=2),run(P['recorder'],'A5 D6',.2,.09,.16,70,-8),hit(P['bells'],'D5 A5',.5,1.2,92,-5),hit(P['glock'],'D6 F#6 A6',.5,1.2,104,-1),hit(P['timp'],'D3',.5,.8,104),hit(P['horn'],'D4 F#4 A4',.5,.7,96,-6)]); put(c,noise(.5,500,5200,.8,.8)*env(.5,.3,.08),0,.16)
    else:
        c=orch(2.2,ir,[run(P['harp'],'D3 F3 G#3 B3 D4 F4 G#4 B4',.0,.04,.6,76),hit(P['bells'],'D4 G#4',.5,1.4,108,-1),hit(P['taiko'],'D2',.5,.8,118,0),hit(P['trombone'],'D3 A3',.5,.6,102,-4),hit(P['aah'],'D3 F3 A3',.1,1.3,84,-7)]); t=T(.6); fm=55+34*t/.6; gr=np.tanh(2.6*np.sin(2*np.pi*np.cumsum(fm)/SR+2.2*np.sin(2*np.pi*27*t)))*np.minimum(1,t/.12)*np.exp(-np.maximum(0,t-.42)/.05); put(c,filt(st(gr),'low',900),0,.24); put(c,noise(.5,260,1700,.8)*env(.5,.3,.08),0,.16)
    put(c,thump(190,52,.4,.11),.5,.6); put(c,tick(3300,.09,.02,3),.5,.2); C['wild']=lvl(fade(c,.7),-6.5)
    # --- wins, in the key of the music
    a=('A5 D6 F#6','D5 F#5 A5 D6 F#6','D5 F#5 A5 B5 D6 F#6 A6 D7') if B else ('A4 D5 F5','D4 F4 A4 D5 F5','D4 F4 A4 C5 D5 F5 A5 D6'); hm=('D4 F#4 A4','D4 A4 F#5') if B else ('D3 F3 A3','D3 A3 F4')
    C['win1']=lvl(fade(orch(1.05,ir,[run(P['box'],a[0],0,.085,.6,88),run(P['glock'],a[0],0,.085,.5,62,-6),hit(P['pizz'],hm[0],0,.3,72,-3)]),.4),-10)
    C['win2']=lvl(fade(orch(1.6,ir,[run(P['box'],a[1],0,.075,.7,92),run(P['celesta'],a[1],0,.075,.7,80,-3,.2),run(P['glock'],a[1],0,.075,.6,66,-5,-.2),hit(P['pizz'],hm[0],0,.35,84),hit(P['harp'],hm[1],.375,1.,88),hit(P['pizz'],'D3',.375,.4,96)]),.55),-8.5)
    C['win3']=lvl(fade(orch(2.3,ir,[run(P['box'],a[2],0,.065,.8,94),run(P['glock'],a[2],0,.065,.7,78,-4,-.2),run(P['strings'],a[2],0,.065,.3,92,-7),hit(P['harp'],hm[1],.52,1.3,98),hit(P['horn'],hm[0],.52,1.,92,-5),hit(P['timp'],'D3',.52,.9,104,-1),kit([(.5,49,64,1.2)],-9)]),.8),-7)
    C['line']=lvl(fade(orch(.75,ir,[hit(P['box' if B else 'celesta'],'D5',.0,.5,92),hit(P['pizz'],'D4',.0,.3,72,-4),hit(P['glock'],'D6',.0,.4,52,-9)]),.35),-11)
    # --- big win: a climbing loop under the count, a stab for every tier, the last chord
    bpm=160; bt=60/bpm; L=8*bt; V=[('D','F#','A','D'),('G','B','D','G')] if B else [('D','F','A','D'),('Bb','D','F','Bb')]; ps=[]; gx=Part(P['glock'],-7,.25,.35,jit=0); sx=Part(P['strings'],-3,-.2,.3,jit=0,vjit=4); px=Part(P['pizz'],-1,.2,.25,jit=0); tx=Part(P['timp'],-5,0,.35,jit=0); hx=Part(P['horn'],-6,-.2,.4,jit=0); kx=Part(48,-10,.1,.3,kit=True,jit=0,vjit=5)
    cyc=2; scale=bpm/120
    for rep in range(cyc):
        for bar in range(2):
            v=V[bar]; o0=rep*8+bar*4
            for q in range(16):
                nm=v[q%4]+str(4+q//4 if q%4<3 else 5+q//4) if q//4<2 else v[q%4]+str(5 if q%4<3 else 6); b=(o0+q*.25)/scale; sx.add(b,.2/scale,nm,72+(16 if q%4==0 else 0)); gx.add(b,.4/scale,m(nm)+12,56+(14 if q%4==0 else 0))
            for q in range(4): px.add((o0+q)/scale,.4/scale,[v[0]+'3',v[2]+'4'],88); tx.add((o0+q)/scale,.4/scale,m(v[0]+'2')+(12 if m(v[0]+'2')<40 else 0),80+q*6)
            hx.add(o0/scale,3.6/scale,[v[0]+'4',v[1]+'4',v[2]+'4'],82)
            for q in range(16): kx.add((o0+q*.25)/scale,.1,38,30+q*2+bar*8)
            kx.add(o0/scale,.8,57 if bar==0 and rep==0 else 36,60)
    y,_=mix(dict(a=gx,b=sx,c=px,d=tx,e=hx,f=kx),120,1,ir,loop=False,tail=1.5,length=L*2+1.5); y=y[int(L*SR):int(L*SR)+int(round(L*SR))].copy()
    r=np.random.default_rng(2)
    for i in range(36): z=tick(4300+r.integers(0,9)*330,.06,.011,i); ix=(np.arange(len(z))+int((i/36*L+r.uniform(0,.02))*SR))%len(y); y[ix]+=z*.05*np.abs(y).max()/.3
    C['count']=lvl(y,-9); loops['count']=L
    tq='D4 F#4 A4 D5' if B else 'D4 F4 A4 D5'
    C['tier']=lvl(fade(orch(1.7,ir,[hit(P['trumpet'],tq,.0,.35,108,-5,.2),hit(P['trombone'],'D3 A3',.0,.4,108,-5,-.2),hit(P['timp'],'D3',0,.8,112),kit([(0,49,104,1.4),(0,36,110)],-4),run(P['glock'],'A5 D6 F#6 A6 D7' if B else 'A5 D6 F6 A6 D7',.02,.045,.8,92,-2,.2,.45)]),.7),-6)
    f1='D4 D4 D4 F#4' if B else 'D4 D4 D4 F4'; big='D3 A3 D4 F#4 A4 D5' if B else 'D3 A3 D4 F4 A4 D5'
    c=orch(3.6,ir,[run(P['trumpet'],f1,0,.105,.09,104,-4,.2),run(P['horn'],f1,0,.105,.09,100,-3,-.2),hit(P['trumpet'],'A4 D5 F#5' if B else 'A4 D5 F5',.44,1.5,112,-4,.2),hit(P['brass'],big,.44,1.5,104,-6),hit(P['strings'],'D4 F#4 A4 D5 F#5' if B else 'D4 F4 A4 D5 F5',.44,1.9,104,-4),hit(P['aah'],'D4 A4 F#5' if B else 'D4 A4 F5',.44,2.,96,-5,0,.5),hit(P['timp'],'D3',.44,1.2,120),kit([(.44,49,116,2.),(.44,57,96,2.),(.44,36,118)],-4),run(P['glock'],'D6 F#6 A6 D7 F#7 A6 D7 F#7' if B else 'D6 F6 A6 D7 F7 A6 D7 F7',.5,.07,.9,90,-3,.25,.5),run(P['harp'],'D4 F#4 A4 D5 F#5 A5 D6 F#6 A6' if B else 'D3 F3 A3 D4 F4 A4 D5 F5 A5',.44,.04,1.,92,-1)]); put(c,thump(170,46,.6,.16),.44,.55); C['finish']=lvl(fade(c,1.2),-4.5)
    # --- the gift: ribbon and lid (to 1.4 s), light pours out, the number lands at 2.1 s
    ps=[run(P['pizz'],'D4 E4 F#4 A4 B4 D5' if B else 'D3 E3 F3 A3 Bb3 D4',.36,.165,.2,72,-1,slope=4),run(P['harp'],'D4 F#4 A4 D5 F#5 A5 D6 F#6 A6 D7' if B else 'D3 F3 A3 D4 F4 A4 D5 F5 A5 D6',1.4,.052,1.,86,0,slope=2),hit(P['aah'],'D4 A4 F#5' if B else 'D3 A3 F4',1.4,1.8,90,-3,0,.6),hit(P['slow'],'D4 F#4 A4 D5' if B else 'D3 F3 A3 D4',1.36,2.1,92,-5),run(P['glock'],'A5 D6 F#6 A6 D7 A6 F#7 D7' if B else 'A5 D6 F6 A6 D7 A6 F7 D7',1.6,.085,.9,76,-5,.3,.5),hit(P['timp'],'D3',2.1,1.,112),hit(P['horn'],'D4 F#4 A4' if B else 'D3 F3 A3',2.1,1.1,100,-4),hit(P['bells'],'D5' if B else 'D4',2.1,1.4,92,-5),kit([(2.1,49,84,1.6)],-7)]
    c=orch(4.0,ir,ps); put(c,noise(.9,1800,4200,.6,seed=9)*env(.9,.3,.22),.42,.05); put(c,thump(260,90,.25,.05),1.39,.4); put(c,noise(1.1,600,7000,.7)*env(1.1,.55,.2),1.3,.10); C['award']=lvl(fade(c,1.1),-5.5)
    return C,loops
# how loud each cue feels (LUFS); the music sits near -22
WANT=dict(click=-33,up=-28,down=-28,open=-27,close=-29,buy=-21.5,spin=-24,roll=-33,stop1=-25,stop2=-25,stop3=-25,stop4=-25,stop5=-24.5,scatter1=-23.5,scatter2=-22,scatter3=-19,suspense=-22.5,wild=-19.5,win1=-22.5,win2=-20.5,win3=-19,line=-23.5,count=-20.5,tier=-18.5,finish=-17.5,award=-18.5)
def loud(y,k):
    import pyloudnorm as pyln
    y=y+filt(y,'high',2600,1)*.42   # a little air: the instrument samples are on the soft side
    n=len(y); z=np.concatenate([y,np.zeros((max(0,SR//2-n),2),np.float32)]); l=pyln.Meter(SR,block_size=min(.4,len(z)/SR*.8)).integrated_loudness(z); y=y*10**((WANT[k]-l)/20)
    c=10**(-2.2/20); kn=c*.55; a=np.abs(y); return np.where(a>kn,np.sign(y)*(kn+(c-kn)*np.tanh((a-kn)/(c-kn))),y).astype(np.float32)
def sprite(w):
    C,loops=build(w); C={k:loud(v,k) for k,v in C.items()}; out=[]; mp={}; pos=0
    mark=blank(.25); mark[int(.1*SR):int(.1*SR)+30]=.8; out.append(mark); pos=len(mark)
    for k,y in C.items():
        pre=post=int(.09*SR)
        if k in loops: x=np.concatenate([y[-pre:],y,y[:post]])   # loops keep their neighbours, so the codec cannot spoil the seam
        else: x=np.concatenate([np.zeros((pre//2,2),np.float32),y,np.zeros((post,2),np.float32)])
        s=pos+(pre if k in loops else pre//2); mp[k]=[round(s/SR,5),round(len(y)/SR,5)]+([1] if k in loops else []); out.append(x); pos+=len(x)
    y=np.concatenate(out); wavfile.write(OUT+f'/sfx-{w}.wav',SR,np.clip(y,-1,1)); print(w,f'{len(y)/SR:.1f}s',{k:round(20*np.log10(np.abs(v).max()),1) for k,v in C.items()}); return mp
if __name__=='__main__': json.dump({w:sprite(w) for w in('bloom','blight')},open(OUT+'/sfx.json','w'),indent='\t')
