# Full characters from the owner's 5788 px originals, trimmed, 2000 px tall working copies.
import os
from PIL import Image, ImageDraw
from work import APP,WORK
Image.MAX_IMAGE_PIXELS=None
S=APP+'art/sources/'; os.chdir(WORK); os.makedirs('work',exist_ok=True)
src={'bloom-keeper':'Untitled91_0004-35-53.png','bloom-traveler':'Untitled90 (2).png','bloom-guardian':'Ռիմա2_20260607152304.png','blight-keeper':'Untitled94 (1).png','blight-traveler':'Untitled92 (2).png','blight-guardian':'Untitled108 (1).png'}
tiles=[]
for k,f in src.items():
    im=Image.open(S+f).convert('RGBA')
    a=im.getchannel('A').point(lambda v:255 if v>24 else 0)
    # ignore stray specks: bbox of the downscaled, eroded alpha
    from PIL import ImageFilter
    sm=a.resize((im.width//8,im.height//8),Image.BOX).point(lambda v:255 if v>120 else 0).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(5))
    x0,y0,x1,y1=[v*8 for v in sm.getbbox()]
    box=(max(0,x0-16),max(0,y0-16),min(im.width,x1+16),min(im.height,y1+16)); full=im.width
    # The game shows the later drawing of this character, with an open hand instead of the stone: same layout, half the size.
    if k=='blight-traveler': im=Image.open(S+'blight-gift-presenter.png').convert('RGBA')
    im=im.crop([round(v*im.width/full) for v in box])
    h=2000; im=im.resize((round(im.width*h/im.height),h),Image.LANCZOS); im.save(f'work/{k}.png'); print(k,im.size)
    g=Image.new('RGBA',im.size,'#cdbf9c'); g.alpha_composite(im); d=ImageDraw.Draw(g)
    for x in range(0,im.width,200): d.line([(x,0),(x,h)],fill=(200,0,0,255),width=3); d.text((x+6,6),str(x),fill='red',font_size=48)
    for y in range(0,h,200): d.line([(0,y),(im.width,y)],fill=(0,0,200,255),width=3); d.text((6,y+4),str(y),fill='blue',font_size=48)
    tiles.append(g.convert('RGB').resize((round(im.width*.4),800)))
W=sum(t.width for t in tiles[:3]); W=max(W,sum(t.width for t in tiles[3:])); s=Image.new('RGB',(W,1600),'white')
for r in range(2):
    x=0
    for t in tiles[r*3:r*3+3]: s.paste(t,(x,r*800)); x+=t.width
s.save('characters-sheet.jpg',quality=85); print(s.size)
