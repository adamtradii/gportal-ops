import sys
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from design import *
d=Design(S+'base/joint/plan_phase1.json',S+'runs/6/world/region').build(); v=d.v; T=v.T; k=v.cls()[T]
names=[base(q) for q in v.states]; doorish=np.array([('door' in n and 'trapdoor' not in n) for n in names])[T]
free=np.isin(k,[C_AIR,C_PLANT,C_WATER,C_LAVA,C_OTHERFLUID,C_SOFT])&~doorish
ins=d.A|d.REC|d.RREC
for q in d.HOLE: ins[q[1]-v.y0,q[2]-v.z0,q[0]-v.x0]=True
# close the two gates with an imagined wall in the plane of their faces
bl=free.copy(); bl[:, 4781-4-v.z0:4791+5-v.z0, -1162-v.x0]=False; bl[:, 4853-4-v.z0:4866+5-v.z0, -1195-v.x0]=False
seen=np.zeros_like(bl); seen[70-v.y0,4820-v.z0,-1206-v.x0]=True
while True:
    n=seen.copy()
    for q in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)): n|=sh(seen,*q)
    n&=bl
    if (n==seen).all(): break
    seen=n
out=seen&~ins; print('reachable cells inside',int(seen.sum()),'of them outside the planned spaces:',int(out.sum()),v.pos(out)[:10]); miss=ins&free&~seen; print('planned free cells not reachable:',int(miss.sum()),v.pos(miss)[:6])
b=sorted({(p[0],p[2]) for p in v.pos(out)}); print('columns',len(b),b[:10])
