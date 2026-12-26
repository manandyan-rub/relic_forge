"""Finished drawings -> static/art and src/petal/win-sheets.json."""
import json, os, glob
from PIL import Image
from work import APP as A,WORK
T=A+'static/art/'; os.chdir(WORK)
for d in('win','frame','blur','bonus'): os.makedirs(T+d,exist_ok=True)
LOW=['flower','lantern','key','book','mushroom']; HIGH=['keeper','traveler','guardian']
meta={}; total=0
def save(im,p,q=88,**k):
    global total; im.save(T+p,'WEBP',quality=q,method=6,**k); total+=os.path.getsize(T+p)
def sheet(frames,cols=6):
    w,h=frames[0].size; rows=(len(frames)+cols-1)//cols; s=Image.new('RGBA',(cols*w,rows*h))
    for i,f in enumerate(frames): s.paste(f,((i%cols)*w,(i//cols)*h))
    return s,dict(cols=cols,rows=rows,count=len(frames),frameW=w,frameH=h,frameMs=42)
for w in('bloom','blight'):
    for n in LOW:
        save(Image.open(f'out/{w}-{n}.png').convert('RGBA').resize((360,360),Image.LANCZOS),f'{w}-{n}.webp',90)
        s,m=sheet([Image.open(f'anim/{w}-{n}-{i:02d}.png').convert('RGBA').resize((216,216),Image.LANCZOS) for i in range(24)]); save(s,f'win/{w}-{n}.webp',80); meta[f'{w}-{n}']=m
    for n in HIGH:
        im=Image.open(f'busts/{w}-{n}.png').convert('RGBA'); im=im.resize((558,round(558*im.height/im.width)),Image.LANCZOS)
        save(im,f"{w}-{'keeper-symbol' if n=='keeper' else n}.webp",90)
        s,m=sheet([Image.open(f'busts/{w}-{n}-{i:02d}.png').convert('RGBA').resize((336,238),Image.LANCZOS) for i in range(24)]); save(s,f'win/{w}-{n}.webp',80); meta[f'{w}-{n}']=m
    U='ui/'
    save(Image.open(U+f'{w}-tile-frame.png').convert('RGBA'),f'frame/{w}-tile-frame.webp',92)
    save(Image.open(U+f'{w}-cabinet.png').convert('RGBA'),f'frame/{w}-cabinet.webp',92)
    save(Image.open(U+f'{w}-corner.png').convert('RGBA'),f'frame/{w}-corner.webp',90)
    save(Image.open(U+f'{w}-reel-back.png').convert('RGB'),f'frame/{w}-reels.webp',86)
    for n in HIGH+['wild','scatter']: save(Image.open(U+f'{w}-{n}-tile.png').convert('RGB'),f'frame/{w}-{n}-tile.webp',84)
    r=Image.open(f'room-{w}.png').convert('RGB'); save(r,f'{w}-room.webp',84)
    if w=='bloom': save(r.resize((1440,round(1440*r.height/r.width)),Image.LANCZOS),'bloom-room-small.webp',84)
    for n,px in(('spin',300),('stop',300),('knob',160),('knob-on',160)): save(Image.open(f'btn/{w}-{n}.png').convert('RGBA').resize((px,px),Image.LANCZOS),f'frame/{w}-{n}.webp',90)
    for n in('standard','super','mythic'): save(Image.open(f'ui/scene-{w}-{n}.png').convert('RGB'),f'bonus/{w}-{n}.webp',80)
json.dump(meta,open(A+'src/petal/win-sheets.json','w'),indent='\t'); print(round(total/1024),'KB', {k:round(os.path.getsize(T+f'win/{k}.webp')/1024) for k in meta})
