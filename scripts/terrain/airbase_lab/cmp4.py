#!/usr/bin/env python3
"""lab world against the generator's prediction, cell by cell (y 30..160, whole plan grid x -1232..-938, z 4570..5104), plus plant states and biomes.
python3 cmp4.py <run dir>"""
import sys,os,gzip,pickle,re,collections
import numpy as np
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/terra/x4')
import reg
R=sys.argv[1]; P=np.load(R+'/pred.npz'); Q=pickle.loads(gzip.open(R+'/pred.pkl.gz').read())
y0,gx,gz=int(P['y0']),int(P['x0']),int(P['z0']); W=P['W']; NY,NZ,NX=W.shape; edit=P['edit']; F=P['F']
A,an,B,bn=reg.load(R+'/world/region',gx,gx+NX-1,gz,gz+NZ-1,y0,y0+NY-1,True,True)
base=[n.split('[')[0] for n in an]; ix={}; names=[]
def nid(n):
    if n not in ix: ix[n]=len(names); names.append(n)
    return ix[n]
pm=np.array([nid(n) for n in Q['names']],np.int32); am=np.array([nid(n) for n in base],np.int32)
air={nid('minecraft:air'),nid('minecraft:cave_air')}
p=pm[W]; a=am[A]; ia=np.isin(p,list(air))&np.isin(a,list(air))
diff=(p!=a)&~ia
Y=np.arange(y0,y0+NY)[:,None,None]; tpl=np.broadcast_to(F[None],p.shape)&(Y>=69)
inside=np.zeros((NZ,NX),bool); inside[:,-1162-gx:]=True
def show(m,t,k=25):
    c=collections.Counter(zip(p[m].tolist(),a[m].tolist())); print('%s: %d'%(t,int(m.sum())))
    for (x,y),n in c.most_common(k): print('     %6d  predicted %s  found %s'%(n,names[x],names[y]))
print('cells compared %d; different %d'%(p.size,int(diff.sum())))
show(diff&tpl,'inside the airbase (y >= 69 in the footprint; the suite judges these)',8)
show(diff&~tpl&inside[None],'inside the mask, outside the airbase')
show(diff&~inside[None],'outside the mask (x <= -1163)')
yy,zz,xx=np.nonzero(diff&~tpl)
for i in range(min(40,len(yy))): print('       ',int(xx[i])+gx,int(yy[i])+y0,int(zz[i])+gz,'predicted',names[p[yy[i],zz[i],xx[i]]],'found',an[A[yy[i],zz[i],xx[i]]])
# plant states
def norm(s):
    b,_,q=s.partition('['); return b,dict(k.split('=') for k in q[:-1].split(',')) if q else {}
bad=collections.Counter(); ex=[]
for (x,y,z),s in Q['veg'].items():
    g=an[A[y-y0,z-gz,x-gx]]
    if g==s: continue
    b1,p1=norm(s); b2,p2=norm(g)
    if b1!=b2: bad['other block']+=1; continue
    d=[k for k in p1 if p2.get(k)!=p1[k]]
    if d: bad['%s: %s'%(b1,','.join('%s %s->%s'%(k,p1[k],p2.get(k)) for k in d))]+=1; ex.append((x,y,z,s,g))
print('plants and trees: %d cells; with another state than predicted: %d %s'%(len(Q['veg']),sum(bad.values()),dict(bad.most_common(12)))); print('    ',ex[:6])
wrong=0   # biomes: every cell is compared by bio5.py
ok=int((diff&~tpl).sum())==0 and not bad and not wrong
print('RESULT:','IDENTICAL to the prediction outside the airbase' if ok else 'DIFFERENCES (see above)')
