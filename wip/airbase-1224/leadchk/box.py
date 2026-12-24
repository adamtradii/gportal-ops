import sys,numpy as np,collections
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad')
import loadw
def box(d,x0,x1,y0,y1,z0,z1):
    """returns dict (x,y,z)->name for the box, reading only needed chunks; missing chunk -> None"""
    out={}
    for cx in range(x0>>4,(x1>>4)+1):
        for cz in range(z0>>4,(z1>>4)+1):
            try: _,_,r=loadw.one((d,cx,cz))
            except FileNotFoundError: r=None
            if r is None or isinstance(r,str):
                continue
            o,be,st=r
            for Y,(pal,ids,bp) in o.items():
                if Y*16>y1 or Y*16+15<y0: continue
                for y in range(max(y0,Y*16),min(y1,Y*16+15)+1):
                    for z in range(max(z0,cz*16),min(z1,cz*16+15)+1):
                        for x in range(max(x0,cx*16),min(x1,cx*16+15)+1):
                            out[(x,y,z)]=pal[ids[y-Y*16,z-cz*16,x-cx*16]]
    return out
