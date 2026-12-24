"""Room paintings: smooth the posterised speckle into clean brush patches, then a light depth blur so the reels stand in front."""
import cv2, numpy as np
from PIL import Image
import os
from work import APP,WORK
S=APP+'art/sources/rooms/'; os.chdir(WORK)
def kuwahara(im,r):
    g=im.astype(np.float32); k=r+1
    m=cv2.blur(g,(k,k)); v=cv2.blur(g*g,(k,k))-m*m; v=v.sum(2); o=r//2
    best=None; out=np.zeros_like(g)
    for dx,dy in((-o,-o),(o,-o),(-o,o),(o,o)):
        M=np.float32([[1,0,-dx],[0,1,-dy]]); mm=cv2.warpAffine(m,M,(g.shape[1],g.shape[0]),borderMode=cv2.BORDER_REFLECT); vv=cv2.warpAffine(v,M,(g.shape[1],g.shape[0]),borderMode=cv2.BORDER_REFLECT)
        if best is None: best=vv.copy(); out=mm.copy()
        else: q=vv<best; best[q]=vv[q]; out[q]=mm[q]
    return out
for w in('bloom','blight'):
    im=np.array(Image.open(S+f'{w}-room.webp').convert('RGB'))
    if w=='bloom':
        a=cv2.medianBlur(im,7); a=kuwahara(a,10); a=cv2.bilateralFilter(np.clip(a,0,255).astype(np.uint8),9,34,8).astype(np.float32); a=cv2.GaussianBlur(a,(0,0),1.9)
    else:
        a=cv2.medianBlur(im,3); a=kuwahara(a,4); a=cv2.GaussianBlur(a,(0,0),1.5)
    lum=a.mean(2,keepdims=True)
    # tame the contrast a little: highlights and blacks move toward the middle
    if w=='bloom': a=lum+(a-lum)*1.06; a=(a-128)*.90+122
    else:
        # moonlit violet in the shadows, ember light in the bright parts
        l=np.clip(lum/255,0,1)**.62; sh=np.array([44,24,60],np.float32); mi=np.array([138,86,132],np.float32); hi=np.array([255,206,150],np.float32)
        tone=np.where(l<.5,sh+(mi-sh)*(l/.5),mi+(hi-mi)*((l-.5)/.5)); warm=np.clip((a[...,:1]-a[...,2:])/70-.35,0,1)*np.clip(lum/110,0,1)
        a=tone*.80+a*.42; a=a*(1-warm*.55)+(a*np.array([1.32,.98,.62],np.float32))*warm*.55
    H,Wd=a.shape[:2]; yy,xx=np.mgrid[0:H,0:Wd].astype(np.float32); d=np.sqrt(((xx/Wd-.5)/.62)**2+((yy/H-.46)/.60)**2); vg=1-np.clip(d-.55,0,1)*(.45 if w=='bloom' else .30)
    a=np.clip(a*vg[...,None],0,255).astype(np.uint8)
    Image.fromarray(a).save(f'room-{w}.png')
