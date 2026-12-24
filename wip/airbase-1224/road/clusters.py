"""Cluster every 'built' block (3D, blocks within 4 of each other join) and print each cluster: extent, depth relative to natural ground, contents."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/road')
from base import *; import collections
T=np.load(R+'terr.npz'); G=T['G']; by,bz,bx,bi=[T[k].astype(int) for k in('by','bz','bx','bi')]
cell=collections.defaultdict(list)
for i,(y,z,x) in enumerate(zip(by,bz,bx)): cell[(y//4,z//4,x//4)].append(i)
par={c:c for c in cell}
def f(c):
    while par[c]!=c: par[c]=par[par[c]]; c=par[c]
    return c
for c in cell:
    for dy in(-1,0,1):
        for dz in(-1,0,1):
            for dx in(-1,0,1):
                d=(c[0]+dy,c[1]+dz,c[2]+dx)
                if d in par:
                    a,b=f(c),f(d)
                    if a!=b: par[a]=b
grp=collections.defaultdict(list)
for c,v in cell.items(): grp[f(c)]+=v
out=[]
for g,v in grp.items():
    v=np.array(v); x=bx[v]+X0; z=bz[v]+Z0; y=by[v]; rel=y-G[bz[v],bx[v]]
    ids=collections.Counter(names[j].split(':')[1] if names[j].startswith('minecraft:') else names[j] for j in bi[v])
    out.append(dict(n=len(v),x=(int(x.min()),int(x.max())),z=(int(z.min()),int(z.max())),y=(int(y.min()),int(y.max())),rel=(int(rel.min()),int(rel.max())),ids=ids.most_common(7),idx=v))
import pickle as pk; pk.dump([{k:(o[k] if k!='idx' else o[k].tolist()) for k in o} for o in out],open(R+'clusters.pkl','wb'))
if __name__=='__main__':
    xa,xb,za,zb=[int(a) for a in sys.argv[1:5]] if len(sys.argv)>4 else (-1440,-1100,4560,5119)
    for o in sorted(out,key=lambda o:(o['x'][0],o['z'][0])):
        if o['x'][1]<xa or o['x'][0]>xb or o['z'][1]<za or o['z'][0]>zb: continue
        print('x %d..%d z %d..%d y %d..%d  rel.ground %+d..%+d  n=%d  %s'%(*o['x'],*o['z'],*o['y'],*o['rel'],o['n'],', '.join(f'{a} {b}' for a,b in o['ids'])))
