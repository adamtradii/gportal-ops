#!/usr/bin/env python3
"""Every biome cell (4 x 4 x 4) of every chunk around the work area, before against after a run.
python3 bio5.py <run dir>      proof line: columns outside the mask whose biome value changed, all back to the natural value of the same column"""
import sys,collections,gzip,pickle
S='/tmp/claude-0/s/964308353904/scratchpad'; sys.path.insert(0,S); sys.path.insert(0,S+'/terra/x4')
import numpy as np, rimcells as rc
R=sys.argv[1]; BEFORE=open(R+'/before.txt').read().strip() if __import__('os').path.exists(R+'/before.txt') else S+'/fresh'; names={}; nid=lambda n: names.setdefault(n,len(names))
def cube(d,cx,cz):
    rc.cache.clear(); rc.D=d; c=rc.chunk(cx,cz)
    if not c: return None
    a=np.full((96,4,4),-1,np.int16)                       # y -64..319
    for Y,(pal,ids) in c.items():
        if -4<=Y<=19: a[(Y+4)*4:(Y+4)*4+4]=np.array([nid(p) for p in pal],np.int16)[ids]
    return a
BX,GX1,GZ,GZ1=-1162,-938,4570,5104
P=np.load(R+'/pred.npz'); Q=pickle.loads(gzip.open(R+'/pred.pkl.gz').read()); bio=P['bio']; bx0,bz0=int(P['bio_x0']),int(P['bio_z0'])
tot=0; ins=0; strad=0; out=0; ys=collections.Counter(); notnat=0; wrongin=0; colsout=collections.Counter(); kinds=collections.Counter(); miss=0
for cx in range(-1216>>4,(-896>>4)+1):
    for cz in range(4544>>4,(5135>>4)+1):
        a=cube(BEFORE+'/region',cx,cz); b=cube(R+'/world/region',cx,cz)
        if a is None or b is None: miss+=1; continue
        for k,j,i in zip(*np.nonzero(a!=b)):
            y=-64+4*k; z=cz*16+4*j; x=cx*16+4*i; tot+=1; ys[y]+=1
            n_in=sum(1 for xx in range(x,x+4) for zz in range(z,z+4) if BX<=xx<=GX1 and GZ<=zz<=GZ1)
            inv={v:n for n,v in names.items()}; nat=a[(148+64)//4,j,i]
            if n_in==16:
                ins+=1; jj,ii=(z-bz0)//4,(x-bx0)//4
                if Q['biomes'][bio[jj,ii]]!=inv[int(b[k,j,i])]: wrongin+=1
            elif n_in==0: out+=1
            else:
                strad+=1; kinds[(inv[int(a[k,j,i])],inv[int(b[k,j,i])])]+=1
                if b[k,j,i]!=nat: notnat+=1
            if n_in<16:
                for xx in range(x,x+4):
                    for zz in range(z,z+4):
                        if not (BX<=xx<=GX1 and GZ<=zz<=GZ1): colsout[(xx,zz)]+=1
print('chunks compared %d (missing %d); biome cells changed %d, heights y %d..%d'%((-896//16+1216//16+1)*((5135>>4)-(4544>>4)+1),miss,tot,min(ys),max(ys)+3))
print('cells completely inside the mask: %d, other than planned: %d'%(ins,wrongin))
print('cells that straddle the edge: %d, not equal to the natural value of the same column: %d; cells completely outside the mask: %d'%(strad,notnat,out))
xs=[c[0] for c in colsout]; zs=[c[1] for c in colsout]
if xs: print('PROOF LINE: columns outside the mask with a repaired biome value: %d (x %d..%d, z %d..%d), all back to natural: %s'%(len(colsout),min(xs),max(xs),min(zs),max(zs),'YES' if notnat==0 and out==0 else 'NO'))
print('straddling cells, from -> to:',dict(kinds))
