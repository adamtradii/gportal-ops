import sys,ctypes,re
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/terra/w7/cam/py')
from lib import *
import importlib.util
spec=importlib.util.spec_from_file_location('pic4',S+'terra/x4/pic4.py'); pic4=importlib.util.module_from_spec(spec); spec.loader.exec_module(pic4)
L=ctypes.CDLL(D+'py/ray.so')
_c={}
def shape_of(n):
    b=base(n).split(':')[1]
    if is_air(n): return 0
    if is_water(n): return 7
    if b.endswith('_slab'): return 2 if 'type=bottom' in n else 3 if 'type=top' in n else 1
    if 'carpet' in b or b.endswith('leaf_pile') or 'pressure_plate' in b: return 5
    if b.endswith('_leaves'): return 9
    if is_plant(n): return 4
    if b.endswith('_wall') or b.endswith('_fence') or 'torch' in b or 'rod' in b or b in('chain','lever','ladder') or 'button' in b: return 6
    if 'iron_bars' in b or b.endswith('_pane'): return 8
    return 1
def vol(tag):
    if tag in _c: return _c[tag]
    W,n,B,bn,win=world(tag); W=np.ascontiguousarray(W)
    sh=np.array([shape_of(x) for x in n],np.uint8)
    b=[base(x).split(':')[-1] for x in n]
    rgb=np.array([next((c for k,c in pic4.FIX if k in q),(150,130,150)) for q in b],np.float32)
    tint=np.array([1 if q in pic4.TG else 2 if q in pic4.TF else 0 for q in b],np.uint8)
    # biome colour at surface height of each column
    air=lutb(n,is_air); H=W.shape[0]-1-np.argmax(~air[W][::-1],0)
    b2=np.take_along_axis(np.asarray(B),np.clip(H[None]//4,0,B.shape[0]-1),0)[0]
    gl=np.array([pic4.grass(q) for q in bn]+[pic4.grass('minecraft:plains')]); fl=np.array([pic4.foli(q) for q in bn]+[pic4.foli('minecraft:plains')]); wl=np.array([pic4.rgb(pic4.WC.get(q,0x3f76e4)) for q in bn]+[pic4.rgb(0x3f76e4)])
    nz,nx=H.shape
    def bl(a,r=2):
        p=np.pad(a,((r,r),(r,r),(0,0)),mode='edge'); o=np.zeros_like(a)
        for i in range(2*r+1):
            for j in range(2*r+1): o+=p[i:i+nz,j:j+nx]
        return np.ascontiguousarray((o/(2*r+1)**2).astype(np.float32))
    _c[tag]=(W,n,sh,np.ascontiguousarray(rgb),tint,bl(gl[b2]),bl(fl[b2]),bl(wl[b2]),H)
    return _c[tag]
def P_(a,t): return a.ctypes.data_as(ctypes.POINTER(t))
def shot(tag,eye,look,out=None,w=1200,h=700,fov=70,ortho=False,span=60,sun=(-.45,.75,-.48),fog=0.0009,cells=False):
    W,n,sh,rgb,tint,G,Fo,Wa,H=vol(tag)
    e=np.array([eye[0]-X0,eye[1]-Y0,eye[2]-Z0],float); l=np.array([look[0]-X0,look[1]-Y0,look[2]-Z0],float)
    f=l-e; f/=np.linalg.norm(f); up=np.array([0,1.,0]) if abs(f[1])<.999 else np.array([0,0,-1.])
    r=np.cross(f,up); r/=np.linalg.norm(r); u=np.cross(r,f)
    cam=np.concatenate([e,f,r,u]).astype(np.float32); s=np.array(sun,np.float32); s/=np.linalg.norm(s)
    o=np.zeros((h,w,3),np.float32); dp=np.zeros((h,w),np.float32); ce=np.zeros((h,w,4),np.int32)
    ny,nz,nx=W.shape
    L.render(nx,ny,nz,P_(W,ctypes.c_int16),P_(sh,ctypes.c_uint8),P_(rgb,ctypes.c_float),P_(tint,ctypes.c_uint8),P_(G,ctypes.c_float),P_(Fo,ctypes.c_float),P_(Wa,ctypes.c_float),
        w,h,P_(cam,ctypes.c_float),ctypes.c_float(np.radians(fov)),int(ortho),ctypes.c_float(span),P_(s,ctypes.c_float),ctypes.c_float(fog),P_(o,ctypes.c_float),P_(dp,ctypes.c_float),P_(ce,ctypes.c_int))
    im=Image.fromarray(np.clip(o,0,255).astype(np.uint8))
    if out: im.save(out)
    return (im,dp,ce) if cells else im
def label(im,t):
    d=ImageDraw.Draw(im)
    try: f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
    except OSError: f=ImageFont.load_default(15)
    d.rectangle([0,0,8+d.textlength(t,font=f),20],fill=(0,0,0)); d.text((4,1),t,fill=(255,255,255),font=f); return im
def stack(ims,horiz=False,gap=6):
    if horiz:
        o=Image.new('RGB',(sum(i.width for i in ims)+gap*(len(ims)-1),max(i.height for i in ims)),(255,255,255)); x=0
        for i in ims: o.paste(i,(x,0)); x+=i.width+gap
    else:
        o=Image.new('RGB',(max(i.width for i in ims),sum(i.height for i in ims)+gap*(len(ims)-1)),(255,255,255)); y=0
        for i in ims: o.paste(i,(0,y)); y+=i.height+gap
    return o
