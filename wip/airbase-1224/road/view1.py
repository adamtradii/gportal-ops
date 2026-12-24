import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/road')
from base import *; from render import *; from classify import kind
T=np.load(R+'terr.npz'); G=T['G']; TOPS=T['TOPS']; TOP=T['TOP']; WTOP=T['WTOP']
k=np.array([kind(n) for n in names]); Wa=np.asarray(W)
pump=np.array([('carved_pumpkin' in n or 'jack_o_lantern' in n) for n in names])
builtcol=np.zeros(G.shape,bool); by,bz,bx,bi=[T[q].astype(int) for q in('by','bz','bx','bi')]
m=(by>=G[bz,bx]-6)&~pump[bi]; builtcol[bz[m],bx[m]]=True
water=(WTOP>G)&(WTOP>=60)
xa,xb,za,zb=[int(v) for v in sys.argv[1:5]]; sc=int(sys.argv[5]); out=sys.argv[6]
im=basemap(G,water,T['treecol'],builtcol,xa,xb,za,zb,X0,Z0,scale=sc,contour=int(sys.argv[7]) if len(sys.argv)>7 else 4)
d=ImageDraw.Draw(im); f=font(10)
# spot heights
st=int(sys.argv[8]) if len(sys.argv)>8 else 16
for z in range((za//st)*st+st//2,zb,st):
    for x in range((xa//st)*st+st//2,xb,st):
        d.text(((x-xa)*sc+sc//2,(z-za)*sc+sc//2),str(int(G[z-Z0,x-X0])),fill=(0,0,0),font=f,anchor='mm')
cv,_=ticks(im,xa,xb,za,zb,sc); cv.save(out); print(cv.size)
