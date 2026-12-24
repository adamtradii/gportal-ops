# which biome cells (4x4x4) hold plains today at the edge of the earlier grassland pack, per column and height, read straight from the world copy
import sys,zlib,gzip,collections
S='/tmp/claude-0/s/964308353904/scratchpad'
sys.path.insert(0,S)
from nbtlib_ import nbt
import numpy as np
D=sys.argv[1] if len(sys.argv)>1 else S+'/fresh/region'
cache={}
def chunk(cx,cz):
    if (cx,cz) in cache: return cache[(cx,cz)]
    import os
    if not os.path.exists(f'{D}/r.{cx>>5}.{cz>>5}.mca'): return None
    b=open(f'{D}/r.{cx>>5}.{cz>>5}.mca','rb'); b.seek(4*((cx&31)+(cz&31)*32)); o=int.from_bytes(b.read(3),'big')*4096
    if not o: cache[(cx,cz)]=None; return None
    b.seek(o); n=int.from_bytes(b.read(4),'big'); c=b.read(1)[0]; raw=b.read(n-1); b.close()
    ch=nbt(zlib.decompress(raw) if c==2 else gzip.decompress(raw) if c==1 else raw)
    out={}
    for s in ch['sections']:
        bi=s.get('biomes')
        if not bi: continue
        pal=list(bi['palette']); da=bi.get('data')
        if da is None: ids=np.zeros(64,int)
        else:
            bits=max(1,(len(pal)-1).bit_length()); per=64//bits
            w=np.array([v & 0xffffffffffffffff for v in da],np.uint64)
            ids=np.stack([(w>>np.uint64(k*bits))&np.uint64((1<<bits)-1) for k in range(per)],1).reshape(-1)[:64].astype(int)
        out[s['Y']]=(pal,ids.reshape(4,4,4))
    cache[(cx,cz)]=out
    return out
def col(x,z):
    c=chunk(x>>4,z>>4); r={}
    for Y,(pal,ids) in c.items():
        for k in range(4): r[Y*16+k*4]=pal[ids[k,(z&15)>>2,(x&15)>>2]]
    return r
def runs(r):
    out=[]; 
    for y in sorted(r):
        if out and out[-1][2]==r[y]: out[-1][1]=y+3
        else: out.append([y,y+3,r[y]])
    return [(a,b,v.replace('minecraft:','').replace('biomesoplenty:','bop:')) for a,b,v in out]
if __name__=='__main__':
    # west edge column cell x -1164..-1161; just outside -1168..-1165; inside -1160..-1157
    for x in (-1168,-1164,-1160):
        pat=collections.defaultdict(list)
        for z in range(4560,5116,4): pat[tuple(runs(col(x,z)))].append(z)
        print('== x',x)
        for p,zs in pat.items(): print('  z',zs[0],'..',zs[-1],'(%d cells)'%len(zs),p)
    for z in (4564,4568,4572,5100,5104,5108):
        pat=collections.defaultdict(list)
        for x in range(-1172,-932,4): pat[tuple(runs(col(x,z)))].append(x)
        print('== z',z)
        for p,xs in pat.items(): print('  x',xs[0],'..',xs[-1],'(%d cells)'%len(xs),p)
