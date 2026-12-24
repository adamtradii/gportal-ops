"""Option "yard": road from the airbase rear gate to the east edge of the owner's iron pad, as explicit cells.
Reads the newest world copy only. Writes nothing to any world."""
import sys,json,math; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/road')
from base import *; from classify import kind
from route_tools import smooth, sample, radius, HALF, SHOULDER
T=np.load(R+'terr.npz'); Wa=np.asarray(W)
K=np.array([kind(n) for n in names]); SOLID=(K=='ground')|(K=='built')
FULL='minecraft:polished_deepslate'; SLAB='minecraft:polished_deepslate_slab[type=bottom,waterlogged=false]'; LINE='minecraft:yellow_concrete'
GRAVEL='minecraft:gravel'; WALL='minecraft:polished_deepslate_wall'; LANTERN='minecraft:lantern[hanging=false,waterlogged=false]'
def top(x,z):
    """(y, block name) of the highest solid block (natural ground or built; plants ignored)."""
    col=Wa[:,z-Z0,x-X0]; ys=np.nonzero(SOLID[col])[0]; y=int(ys.max()); return y,names[col[y]]
def above(x,z,y0,y1):
    """non-air blocks in the column between y0 and y1 inclusive"""
    return [(y,names[Wa[y,z-Z0,x-X0]]) for y in range(y0,y1+1) if Wa[y,z-Z0,x-X0]!=0]
# ---- geometry
ZC=4849                                   # arrival row (centre); road rows ZC-3 .. ZC+3 at the pad
P=[(-1133,4845),(-1139,4845),(-1150,4849),(-1158,4849),(-1169,4849)]
XE,XBOX,XSTRIP0,XPAD=-1133,-1162,-1168,-1169     # first road column, box edge, west end of the strip, pad edge column
X_FULL_HI=-1143; X_SLAB=(-1149,-1144)             # x >= -1143: full blocks y 69; -1149..-1144: bottom slabs at y 69 on full y 68; x <= -1150: full y 68
def level(x):
    if x>=X_FULL_HI: return 69,'full'
    if X_SLAB[0]<=x<=X_SLAB[1]: return 69,'slab_bottom'
    return 68,'full'
t,cx,cz,L=sample(P); Rr=radius(cx,cz)
def dist(x,z):
    d=np.hypot(cx-x,cz-z); i=int(d.argmin()); return float(d[i]),float(t[i])
if __name__=='__main__':
    print('centre line length %.1f, min centre radius %.1f'%(L,Rr.min()))
    for x in range(-1133,-1171,-1):
        col=[z for z in range(4836,4860) if dist(x,z)[0]<=HALF]
        print(x,'rows',col[0],'..',col[-1],level(x),' ground now:',[top(x,z)[0] for z in col],' blocks above road level:',sum(len(above(x,z,level(x)[0]+1,76)) for z in col))
    for z in range(4844,4856): print('pad edge  z',z,[('%d %s'%top(x,z)).replace('minecraft:','') for x in (-1171,-1170,-1169,-1168)], 'above x-1169:',above(-1169,z,69,76))
