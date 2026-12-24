#!/usr/bin/env python3
"""buried.py <world after> <world before> [x0 x1 z0 z1 y0 y1]: old standing places (a player who logged out there) that are inside blocks now"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, anvil as A, importlib.util, re
H=os.path.dirname(os.path.abspath(__file__)); a,b=sys.argv[1:3]; x0,x1,z0,z1,y0,y1=[int(v) for v in sys.argv[3:9]] if len(sys.argv)>8 else (-1168,-929,4560,5119,55,110)
t={}
for l in open(H+'/a_shapes.txt'):
    q=l.rstrip('\n').split('\t')
    if len(q)>8: t[q[0]]=q
p=A.Palette(); N=A.Box(A.Regions(a+'/region'),p,x0,x1,y0,y1,z0,z1,False,False); O=A.Box(A.Regions(b+'/region'),p,x0,x1,y0,y1,z0,z1,False,False)
full=np.array([bool(t.get(s) and t[s][1] and t[s][1]!='?' and any(k.split(',')==['0.0','0.0','0.0','1.0','1.0','1.0'] or [float(v) for v in k.split(',')]==[0,0,0,1,1,1] for k in t[s][1].split(';'))) if s in t else (s not in('minecraft:air','missing')) for s in p.names]); some=np.array([bool(t.get(s) and t[s][1]) if s in t else s not in('minecraft:air','missing') for s in p.names])
stand=some[O.ids[:-2]]&~some[O.ids[1:-1]]&~some[O.ids[2:]]                       # floor, two free blocks above it
top=np.zeros_like(stand); j=stand.shape[0]-1-stand[::-1].argmax(0); z,x=np.nonzero(stand.any(0)); top[j[z,x],z,x]=True      # the uppermost place of every column: outdoors
head=full[N.ids[2:]]; feet=full[N.ids[1:-1]]; print('states without a known shape:',sum(s not in t for s in p.names))
for n,m in (('outdoors (uppermost place of a column)',top),('all places, caves included',stand)):
    k=(m&head); c=(m&head&feet); print('%s: %d old standing places, head inside a full block now: %d (%.1f %%), feet and head: %d'%(n,m.sum(),k.sum(),100*k.sum()/max(1,m.sum()),c.sum()))
k=top&head; y,z,x=np.nonzero(k); print('by place (64 x 64 fields, count):',sorted(((int(q[1]),tuple(int(v) for v in q[0])) for q in zip(*[(lambda u,c:(u.tolist(),c.tolist()))(*np.unique(np.stack([(x+x0)//64*64,(z+z0)//64*64],1),axis=0,return_counts=True))][0])),reverse=True)[:8] if len(x) else 'none')
# how deep: full blocks from the head upwards until the first free block
d=np.zeros(len(x),int)
for i,(yy,zz,xx) in enumerate(zip(y,z,x)):
    q=full[N.ids[yy+2:,zz,xx]]; d[i]=len(q) if q.all() else int((~q).argmax())
print('full blocks above the eyes: ', dict(zip(*[v.tolist() for v in np.unique(d,return_counts=True)])))
i=np.argsort(-d)[:4]; print('deepest:',[(int(x[k]+x0),int(y[k]+y0+1),int(z[k]+z0),int(d[k]),N.at(int(x[k]+x0),int(y[k]+y0+2),int(z[k]+z0))) for k in i])
u=np.unique(np.array([A.base(p.names[N.ids[yy+2,zz,xx]]) for yy,zz,xx in zip(y,z,x)]),return_counts=True); print('head inside:',sorted(zip(u[1].tolist(),u[0].tolist()),reverse=True)[:6])
