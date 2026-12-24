#!/usr/bin/env python3
"""Top-down picture with the game's own biome tints (grass and leaves), 5 x 5 biome blend, hill shading.
python3 pic4.py <out.png> <x0> <x1> <z0> <z1> <scale> <regiondir or npz-prefix> [more dirs ...]     panels side by side"""
import sys,os,pickle,re
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/terra/x4')
import reg
BIOME={'minecraft:plains':(.8,.4),'minecraft:beach':(.8,.4),'biomesoplenty:coniferous_forest':(.45,.5),'biomesoplenty:gravel_beach':(.45,.5),'minecraft:cold_ocean':(.5,.5),'minecraft:deep_cold_ocean':(.5,.5),
 'minecraft:river':(.5,.5),'climaterivers:cold_river':(.25,.8),'biomesoplenty:pumpkin_patch':(.4,.8),'biomesoplenty:aspen_glade':(.4,.8),'minecraft:taiga':(.25,.8),'minecraft:forest':(.7,.8)}
GO={'biomesoplenty:pumpkin_patch':0xddbf4a,'biomesoplenty:aspen_glade':0xddab4a}; FO={'biomesoplenty:pumpkin_patch':0xced14a,'biomesoplenty:aspen_glade':0xd1c24a}
WC={'minecraft:cold_ocean':0x3d57d6,'minecraft:deep_cold_ocean':0x3d57d6,'biomesoplenty:gravel_beach':0x3d57d6,'climaterivers:cold_river':0x3d57d6}
rgb=lambda v: np.array([v>>16,(v>>8)&255,v&255],float)
def tri(t,r,dry,wet,cold):
    t=min(max(t,0),1); r=min(max(r,0),1)*t
    return np.array(cold)*(1-t)+np.array(wet)*r+np.array(dry)*(t-r)
grass=lambda b: rgb(GO[b]) if b in GO else tri(*BIOME.get(b,(.8,.4)),(191,183,85),(71,205,51),(128,180,151))
foli=lambda b: rgb(FO[b]) if b in FO else tri(*BIOME.get(b,(.8,.4)),(174,164,42),(26,191,0),(96,161,123))
FIX=[('white_concrete',(207,213,214)),('black_concrete',(8,10,15)),('light_gray_concrete',(125,125,115)),('gray_concrete',(55,58,62)),('yellow_concrete',(241,175,21)),('red_concrete',(142,33,33)),('green_concrete',(73,91,36)),
 ('brown_concrete',(96,60,32)),('green_terracotta',(76,83,42)),('cyan_terracotta',(87,91,91)),('terracotta',(152,94,68)),('smooth_stone',(159,159,159)),('glass',(120,175,225)),('iron_bars',(137,139,136)),('stone_brick',(122,122,122)),
 ('polished_deepslate',(72,72,73)),('deepslate',(80,80,83)),('andesite',(136,136,137)),('orange_maple_leaves',(124,58,26)),('yellow_maple_leaves',(144,95,10)),('red_maple_leaves',(114,44,43)),('orange_maple_leaf_pile',(139,65,29)),
 ('yellow_maple_leaf_pile',(161,108,0)),('fir_leaves',(47,85,59)),('spruce_leaves',(46,73,46)),('birch_leaves',(66,85,43)),('sandstone',(216,203,155)),('sand',(219,207,163)),('gravel',(131,127,126)),('dirt',(134,96,67)),
 ('froglight',(245,240,220)),('sea_lantern',(172,199,190)),('lantern',(200,150,80)),('orange_wool',(240,118,19)),('white_wool',(233,236,236)),('wool',(200,120,60)),('jack_o',(214,152,52)),('pumpkin',(195,114,24)),
 ('birch_log',(193,179,135)),('fir_log',(141,131,108)),('_log',(120,95,60)),('spruce',(114,84,48)),('dark_oak',(66,43,20)),('poppy',(170,50,40)),('dandelion',(230,200,40)),('allium',(160,110,190)),('cornflower',(90,120,210)),
 ('oxeye',(230,230,220)),('toadstool',(168,119,82)),('snow',(240,244,248)),('planks',(162,130,78)),('stone',(126,126,126)),('granite',(149,103,85)),('diorite',(188,188,188)),('tuff',(108,109,102)),('clay',(160,166,179))]
TG=('grass_block','short_grass','fern','tall_grass','large_fern','sprout','sugar_cane'); TF=('oak_leaves','vine','jungle_leaves','acacia_leaves','dark_oak_leaves')
def view(W,names,B,bn,scale,y0,blend=2,hide=None):
    base=[n.split('[')[0].split(':')[-1] for n in names]
    wet=np.array([b in('water','bubble_column','kelp','kelp_plant','seagrass','tall_seagrass') or 'sea_grass' in b or 'vermilion_kelp' in b for b in base]); air=np.array([b in('air','cave_air','void_air') for b in base])
    if hide: air=air|np.array([bool(re.search(hide,n)) for n in names])
    solid=~air[W]; top=W.shape[0]-1-np.argmax(solid[::-1],0); T=np.take_along_axis(W,top[None],0)[0]
    nz,nx=T.shape
    b2=np.take_along_axis(B,np.clip(top[None]//4,0,B.shape[0]-1),0)[0]
    gl=np.array([grass(b) for b in bn]+[grass('minecraft:plains')]); fl=np.array([foli(b) for b in bn]+[foli('minecraft:plains')]); wl=np.array([rgb(WC.get(b,0x3f76e4)) for b in bn]+[rgb(0x3f76e4)])
    def bl(a):
        p=np.pad(a,((blend,blend),(blend,blend),(0,0)),mode='edge'); o=np.zeros_like(a)
        for i in range(2*blend+1):
            for j in range(2*blend+1): o+=p[i:i+nz,j:j+nx]
        return o/(2*blend+1)**2
    G=bl(gl[b2]); Fo=bl(fl[b2]); Wa=bl(wl[b2])
    fix=np.array([next((c for k,c in FIX if k in b),(150,130,150)) for b in base],float)
    isg=np.array([b in TG for b in base]); isf=np.array([b in TF for b in base])
    img=fix[T]*1.0; img=np.where(isg[T][...,None],G*.60,img); img=np.where(isf[T][...,None],Fo*.50,img)
    floor=W.shape[0]-1-np.argmax((~(air|wet))[W][::-1],0); wt=wet[T]; dep=np.clip((top-floor)/18.,0,1)[...,None]
    img=np.where(wt[...,None],Wa*(.75-.45*dep)+np.array((90,90,80))*(1-dep)*.45,img)
    h=top.astype(float); s=np.zeros_like(h); s[1:,1:]=h[1:,1:]-h[:-1,:-1]
    img=img*(1+np.where(wt,0,np.clip(s,-4,4)*.085+np.clip(h+y0-69,-10,40)*.004))[...,None]
    # per-block texture noise so single blocks can be told apart
    r=np.random.default_rng(1).normal(0,.03,(nz,nx,1)); img=img*(1+np.where(wt[...,None],0,r))
    img=img*1.25
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8)).resize((nx*scale,nz*scale),0)
def get(src,x0,x1,z0,z1,y0=40,y1=150):
    W,n,B,bn=reg.load(src,x0,x1,z0,z1,y0,y1,True,True); return W,n,B,bn
if __name__=='__main__':
    out=sys.argv[1]; x0,x1,z0,z1,sc=map(int,sys.argv[2:7]); hide=os.environ.get('HIDE')
    ims=[view(*get(d,x0,x1,z0,z1),sc,40,hide=hide) for d in sys.argv[7:]]
    w=sum(i.width for i in ims)+10*(len(ims)-1); o=Image.new('RGB',(w,ims[0].height),(255,255,255)); x=0
    for i in ims: o.paste(i,(x,0)); x+=i.width+10
    o.save(out); print(out,o.size)
