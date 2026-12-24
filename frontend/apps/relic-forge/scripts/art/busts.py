"""Reel portraits of the six characters, cropped from the owner's full-size drawings.
Only framing, a light grade, an ink contour and gentle warping of the original pixels: nothing is repainted."""
import cv2, numpy as np, sys, os
from work import WORK
W=WORK+'/work/'; OUT=WORK+'/busts/'; os.makedirs(OUT,exist_ok=True)
AR=1.55; HEAD=0.10
# x0, width of the crop in the 2000 px drawing; share of the crop height that pokes out above the tile
C={
 'bloom-keeper':   dict(x=22,w=1440,pop=.065,lift=1.06,sat=1.12,gam=.92,rim=(196,236,255)),
 'bloom-traveler': dict(x=0,w=1170,pop=.07,lift=1.08,sat=1.14,gam=.84,rim=(190,238,255)),
 'bloom-guardian': dict(x=120,w=1230,pop=.055,lift=1.05,sat=1.14,gam=.92,rim=(205,240,255)),
 'blight-keeper':  dict(x=165,w=960,pop=.08,lift=1.10,sat=1.25,gam=.84,rim=(150,200,255)),
 'blight-traveler':dict(x=45,w=1200,pop=.085,lift=1.08,sat=1.12,gam=.78,rim=(160,205,255)),
 'blight-guardian':dict(x=20,w=1150,pop=.08,lift=1.10,sat=1.14,gam=.74,rim=(160,205,255)),
}
TAU=2*np.pi
s=lambda t,k=1,p=0: np.sin(TAU*(t*k+p))
bump=lambda t,c,w: 0 if abs(((t-c+1.5)%1)-.5)>=w else .5+.5*np.cos(np.pi*abs(((t-c+1.5)%1)-.5)/w)
# bones in drawing pixels: ellipse region (cx,cy,rx,ry), feather, pivot, motion(t)->(deg,dx,dy)
B={
 'bloom-keeper':[
  dict(e=(730,300,470,470),f=.55,p=(740,760),m=lambda t:(4.5*s(t),0,-14*abs(s(t,1)))),
  dict(e=(170,470,260,330),f=.45,p=(330,860),m=lambda t:(-7*s(t,1,.12)-3,0,-34*(.5+.5*s(t,1,.1)))),
  dict(e=(1290,760,260,300),f=.45,p=(1080,960),m=lambda t:(15*s(t,2,.2),0,-10*s(t,2,.2))),],
 'bloom-traveler':[
  dict(e=(650,330,470,430),f=.5,p=(650,640),m=lambda t:(4.2*s(t),0,-12*abs(s(t)))),
  dict(e=(88,350,86,205),f=.22,p=(95,150),m=lambda t:(7*s(t,1,.18)+3,0,0)),],
 'bloom-guardian':[
  dict(e=(565,220,300,330),f=.5,p=(570,470),m=lambda t:(5.2*s(t),0,-14*abs(s(t)))),
  dict(e=(1230,560,330,260),f=.6,p=(900,620),m=lambda t:(-9*s(t,2,.1)-5,0,-14)),],
 'blight-keeper':[
  dict(e=(660,260,330,360),f=.55,p=(660,560),m=lambda t:(5.5*s(t),0,-10*abs(s(t)))),
  dict(e=(900,90,190,170),f=.6,p=(800,120),m=lambda t:(9*s(t,1,-.16),0,0)),],
 'blight-traveler':[
  dict(e=(650,560,460,480),f=.5,p=(660,980),m=lambda t:(3.4*s(t),0,-20*abs(s(t,2)))),
  dict(e=(940,200,240,260),f=.6,p=(800,230),m=lambda t:(9*s(t,1,-.15),0,0)),],
 'blight-guardian':[
  dict(e=(600,430,430,430),f=.5,p=(620,800),m=lambda t:(3.6*s(t),0,-18*abs(s(t,2)))),
  dict(e=(1000,150,240,200),f=.6,p=(860,170),m=lambda t:(8*s(t,1,-.15),0,0)),],
}
# glows added in the win loop: x,y,r (drawing px), BGR
E={'bloom-traveler':[(98,400,210,(90,190,255))],
 'blight-keeper':[(607,322,30,(70,190,255)),(662,312,30,(70,190,255))],
 'blight-traveler':[(462,520,95,(60,140,255)),(622,502,95,(60,140,255))],
 'blight-guardian':[(478,452,90,(50,110,255)),(650,452,90,(50,110,255))]}

def grade(im,c):
    rgb=im[...,:3].astype(np.float32)/255; a=im[...,3:].astype(np.float32)/255
    rgb=np.power(np.clip(rgb,0,1),c['gam'])*c['lift']
    g=rgb.mean(2,keepdims=True); rgb=g+(rgb-g)*c['sat']
    return np.concatenate([np.clip(rgb,0,1),a],2)

def frame(key,t,out_w):
    c=C[key]; src=SRC[key]; H,Wd=src.shape[:2]
    cw=c['w']; ch=cw/AR; ytop=c['pop']*ch-HEAD*ch   # canvas top in drawing px
    oh=int(round(out_w/AR*(1+HEAD))); k=cw/out_w
    X,Y=np.meshgrid(np.arange(out_w,dtype=np.float32),np.arange(oh,dtype=np.float32))
    X=X*k+c['x']; Y=Y*k+ytop
    if t is not None:
        # breathing stretch from the bottom edge
        yb=ytop+oh*k; st=1+.028*s(t,2,-.05); Y=yb-(yb-Y)/st; xc=c['x']+cw/2; X=xc+(X-xc)*(1+.012*s(t,2,-.05))
        DX=np.zeros_like(X); DY=np.zeros_like(Y)
        for b in B[key]:
            cx,cy,rx,ry=b['e']; d=np.sqrt(((X-cx)/rx)**2+((Y-cy)/ry)**2); w=np.clip((1+b['f']*.5-d)/b['f'],0,1); w=w*w*(3-2*w)
            deg,dx,dy=b['m'](t); r=-np.deg2rad(deg); px,py=b['p']; ux,uy=X-px-dx,Y-py-dy
            DX+=w*(px+np.cos(r)*ux-np.sin(r)*uy-X); DY+=w*(py+np.sin(r)*ux+np.cos(r)*uy-Y)
        X=X+DX; Y=Y+DY
    # shrink the drawing first (area average), then sample it: no jagged ink lines at reel size
    f=min(1.,1.35/k); small=SMALL.get((key,round(f,4)))
    if small is None: small=SMALL[(key,round(f,4))]=cv2.resize(src,None,fx=f,fy=f,interpolation=cv2.INTER_AREA)
    im=cv2.remap(small,((X+.5)*f-.5).astype(np.float32),((Y+.5)*f-.5).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0)); im=np.clip(im,0,1)
    rgb=im[...,:3]; a=im[...,3]
    u=out_w/620.
    # light rim from the top left, inside the silhouette
    M=np.float32([[1,0,4.2*u],[0,1,5.2*u]]); sh=cv2.warpAffine(a,M,(a.shape[1],a.shape[0]),borderMode=cv2.BORDER_REPLICATE)
    rl=cv2.GaussianBlur(np.clip(a-sh,0,1),(0,0),1.3*u)*a; rgb=rgb+rl[...,None]*np.array(c['rim'],np.float32)/255*.62*a[...,None]
    glow=np.zeros(rgb.shape,np.float32)
    if key in E:
        for x,y,r,col in E[key]:
            pulse=(.85 if key=='blight-keeper' else .30) if t is None else .45+.55*(.5+.5*s(t,2,-.1))
            gx,gy=(x-c['x'])/k,(y-ytop)/k
            if t is not None:
                b=B[key][1] if key=='bloom-traveler' else B[key][0]; deg,dx,dy=b['m'](t); q=np.deg2rad(deg); px,py=b['p']; vx,vy=x-px,y-py
                nx,ny=px+np.cos(q)*vx-np.sin(q)*vy+dx,py+np.sin(q)*vx+np.cos(q)*vy+dy; gx,gy=(nx-c['x'])/k,(ny-ytop)/k
            XX,YY=np.meshgrid(np.arange(out_w),np.arange(oh)); D=((XX-gx)**2+(YY-gy)**2)/(r/k)**2
            glow+=np.exp(-D*1.6)[...,None]*np.array(col,np.float32)/255*pulse
    # contour: ink then a thin light rim, like the props
    ker=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(round(r))+1,)*2)
    pad=int(12*u)+2; ap=cv2.copyMakeBorder(a,pad,pad,pad,pad,cv2.BORDER_REPLICATE); solid=(ap>.35).astype(np.float32)
    solid=cv2.morphologyEx(solid,cv2.MORPH_CLOSE,ker(2*u))
    inkm=cv2.GaussianBlur(cv2.dilate(solid,ker(3.2*u)),(0,0),.7*u); rimm=cv2.GaussianBlur(cv2.dilate(solid,ker(5.6*u)),(0,0),.8*u); shm=cv2.GaussianBlur(cv2.dilate(solid,ker(5*u)),(0,0),7*u)
    M2=np.float32([[1,0,4*u],[0,1,6*u]]); shm=cv2.warpAffine(shm,M2,(shm.shape[1],shm.shape[0]),borderMode=cv2.BORDER_REPLICATE)
    cut=lambda m:np.clip(m[pad:-pad,pad:-pad],0,1)[...,None]
    inkm,rimm,shm=cut(inkm),cut(rimm),cut(shm)
    dark=np.array((13,20,36) if key.startswith('bloom') else (22,15,29),np.float32)/255; lite=np.array((208,243,255) if key.startswith('bloom') else (180,220,255),np.float32)/255
    def over(dst,da,col,ca): na=ca+da*(1-ca); return (col*ca+dst*da*(1-ca))/np.maximum(na,1e-5),na
    o=np.zeros_like(rgb); oa=np.zeros_like(shm)
    o,oa=over(o,oa,np.array((8,13,29),np.float32)/255,shm*.5); o,oa=over(o,oa,lite,rimm*.8); o,oa=over(o,oa,dark,inkm)
    ca=a[...,None]; col=np.where(ca>1e-3,rgb/np.maximum(ca,1e-3),0); o,oa=over(o,oa,np.clip(col,0,1),ca)
    o=np.clip(o+glow*np.maximum(oa,.0),0,1); ga=np.clip(glow.max(2,keepdims=True)*.55,0,1); o=np.where(oa<.99,np.where(oa+ga>1e-4,(o*oa+np.clip(glow/np.maximum(glow.max(2,keepdims=True),1e-4),0,1)*ga*(1-oa))/np.maximum(oa+ga*(1-oa),1e-4),0),o); oa=oa+ga*(1-oa)
    return (np.concatenate([np.clip(o,0,1),oa],2)*255+.5).astype(np.uint8)

SRC={}; SMALL={}
if __name__=='__main__':
    names=sys.argv[3:] or list(C); fr=int(sys.argv[2]); ow=int(sys.argv[1])
    for k in names:
        im=cv2.imread(W+k+'.png',cv2.IMREAD_UNCHANGED); g=grade(im,C[k]); g[...,:3]*=g[...,3:]
        SRC[k]=g
        if fr==0: cv2.imwrite(f'{OUT}{k}.png',frame(k,None,ow))
        else:
            for i in range(fr): cv2.imwrite(f'{OUT}{k}-{i:02d}.png',frame(k,i/fr,ow))
    print('ok',names)
