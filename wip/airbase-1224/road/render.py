"""Small top-down renderer (Pillow only): shaded terrain, trees, water, built blocks, contour lines, x/z ticks."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/road')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
def font(sz):
    for p in('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'):
        try: return ImageFont.truetype(p,sz)
        except Exception: pass
    return ImageFont.load_default()
def fontb(sz):
    for p in('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        try: return ImageFont.truetype(p,sz)
        except Exception: pass
    return font(sz)
def basemap(G,water,tree,built,xa,xb,za,zb,X0,Z0,scale=4,contour=4,lo=60,hi=112,tree_alpha=.55):
    """G: ground height [z,x]; water/tree/built: bool [z,x]. Returns RGB image of x xa..xb, z za..zb (north up)."""
    s=(slice(za-Z0,zb-Z0+1),slice(xa-X0,xb-X0+1)); g=G[s].astype(float)
    t=np.clip((g-lo)/(hi-lo),0,1)[...,None]
    c0=np.array([150,190,120.]);c1=np.array([236,224,170.]);c2=np.array([250,250,245.])
    col=np.where(t<.5,c0+(c1-c0)*(t*2),c1+(c2-c1)*(t*2-1))
    gz,gx=np.gradient(g); sh=np.clip(1+(-gx*.6-gz*.6)*.16,.62,1.3)[...,None]     # light from the north-west
    col=col*sh
    col=np.where(water[s][...,None],np.array([120,165,215.]),col)
    tr=tree[s][...,None]; col=np.where(tr,col*(1-tree_alpha)+np.array([40,105,50.])*tree_alpha,col)
    col=np.where(built[s][...,None],np.array([120,60,160.]),col)
    if contour:
        q=np.floor(g/contour); e=np.zeros(g.shape,bool); e[:-1]|=q[:-1]!=q[1:]; e[:,:-1]|=q[:,:-1]!=q[:,1:]
        col=np.where((e&~water[s]&~built[s])[...,None],col*.78,col)
    im=Image.fromarray(np.clip(col,0,255).astype(np.uint8)).resize(((xb-xa+1)*scale,(zb-za+1)*scale),Image.NEAREST)
    return im
def ticks(im,xa,xb,za,zb,scale,step=20,margin=(46,22),label=True):
    """Paste the map on a canvas with x ticks on top and z ticks on the left. Returns (canvas, offset)."""
    ml,mt=margin; W,H=im.size; cv=Image.new('RGB',(W+ml+8,H+mt+8),(255,255,255)); cv.paste(im,(ml,mt)); d=ImageDraw.Draw(cv); f=font(11)
    for x in range((xa//step)*step,xb+1,step):
        if x<xa: continue
        px=ml+(x-xa)*scale; d.line([(px,mt-4),(px,mt)],fill=(0,0,0)); d.text((px,mt-6),str(x),fill=(0,0,0),font=f,anchor='mb')
    for z in range((za//step)*step,zb+1,step):
        if z<za: continue
        py=mt+(z-za)*scale; d.line([(ml-4,py),(ml,py)],fill=(0,0,0)); d.text((ml-6,py),str(z),fill=(0,0,0),font=f,anchor='rm')
    d.rectangle([ml-1,mt-1,ml+W,mt+H],outline=(0,0,0))
    return cv,(ml,mt)
