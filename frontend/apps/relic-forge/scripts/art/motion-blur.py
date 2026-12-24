"""The streaked copy of every symbol that shows while a reel is at full speed."""
import cv2, numpy as np, os
from PIL import Image
from work import APP,WORK
T=APP+'static/art/blur/'; os.makedirs(T,exist_ok=True); os.chdir(WORK); tot=0; sheet=[]
for w in('bloom','blight'):
    for s in['keeper','traveler','guardian','flower','lantern','key','book','mushroom','wild','scatter']:
        im=np.array(Image.open(f'cells/{w}-{s}.png').convert('RGBA')).astype(np.float32)/255; H,W=im.shape[:2]; cell=H/1.4
        im[...,:3]*=im[...,3:]; pad=int(cell*.5); im=cv2.copyMakeBorder(im,pad,pad,0,0,cv2.BORDER_CONSTANT)
        n=int(cell*.42)|1; k=np.hanning(n+2)[1:-1]; k=(k*.5+.5); k/=k.sum(); b=cv2.sepFilter2D(im,-1,np.float32([1]),k.astype(np.float32)); b=cv2.GaussianBlur(b,(0,0),sigmaX=1.6,sigmaY=.8)
        b=b[pad:-pad]; a=b[...,3:]; b[...,:3]=np.where(a>1e-3,b[...,:3]/np.maximum(a,1e-3),0)
        o=Image.fromarray((np.clip(b,0,1)*255+.5).astype(np.uint8)).resize((164,round(164*H/W)),Image.LANCZOS); o.save(T+f'{w}-{s}.webp','WEBP',quality=72,method=6); tot+=os.path.getsize(T+f'{w}-{s}.webp'); sheet.append(o)
print(round(tot/1024),'KB',sheet[0].size)
s=Image.new('RGB',(10*170,2*160),'#e9dcb9')
for i,o in enumerate(sheet): s.paste(o,((i%10)*170,(i//10)*160),o)
s.save('blur-sheet.jpg')
