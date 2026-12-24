import sys
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from design import *
d=Design(S+'base/joint/plan_phase1.json',S+'runs/6/world/region').build(); v=d.v; T=v.T; k=v.cls()[T]
ins=d.A|d.REC
for q in d.HOLE: ins[q[1]-v.y0,q[2]-v.z0,q[0]-v.x0]=True
free=np.isin(k,[C_AIR,C_PLANT]); solid=~np.isin(k,[C_AIR,C_PLANT,C_WATER,C_LAVA])
stand=ins&free&sh(free,1)&sh(solid,-1)
L=R.light_levels(v.sc); l=L[stand]; print('standable cells inside:',int(stand.sum()),'lowest light',int(l.min()),'under 8:',int((l<8).sum()))
import collections
dark=np.argwhere(stand&(L<8)); c=collections.Counter(); ex={}
for y,z,x in dark.tolist():
    key=(y+v.y0,base(v.states[T[y-1,z,x]])); c[key]+=1; ex.setdefault(key,[]).append((x+v.x0,y+v.y0,z+v.z0,int(L[y,z,x])))
for q,n in c.most_common(30): print(n,q,ex[q][:4])
