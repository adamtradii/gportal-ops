"""branch.py pred|<region>: branch logs that show an end face to the air only since the work"""
import sys
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build/tmp'); sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/v2')
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
if sys.argv[1]=='pred': import predworld
from design import *
d = Design(S + 'base/joint/plan_phase1.json', S + 'live/now0422/region' if sys.argv[1]=='pred' else sys.argv[1]).build(); v=d.v; T,B=v.T,v.B; st=v.states
kt=v.cls()[T]; kb=v.k0 if hasattr(v,'k0') else v.cls()[B]
for ax,qs in (('x',((0,0,1),(0,0,-1))),('z',((0,1,0),(0,-1,0)))):
    m=np.array([('_log' in s or '_wood' in s) and 'axis=%s'%ax in s for s in st])[T]&(T==B)
    for q in qs:
        n=sh(kt,*[-a for a in q]); o=sh(kb,*[-a for a in q]); e=m&np.isin(n,[C_AIR])&~np.isin(o,[C_AIR,C_PLANT])
        for y,z,x in np.argwhere(e): print(ax,q,(x+v.x0,y+v.y0,z+v.z0),st[T[y,z,x]],'was beside:',st[B[y-(-q[0]),z+q[1],x+q[2]]],'prot',bool(d.PROT[y,z,x]))
