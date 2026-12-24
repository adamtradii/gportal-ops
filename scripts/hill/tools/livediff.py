"""what changed in the live world since the copy the lab world came from, inside the work volume (names only), and does any of it touch cells the pack changes?"""
import sys,json,collections
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
t=np.load(S+'base/build/out/target.npz'); x0,y0,z0=[int(q) for q in t['origin']]; ny,nz,nx=t['T'].shape; ch=t['changed']; box=(x0,x0+nx-1,y0,y0+ny-1,z0,z0+nz-1)
a=R.load_world(S+'fresh/region',*box); b=R.load_world(S+'live/now0422/region',*box); w=R.load_world(S+'runs/6/world/region',*box)
ix={}; co=lambda s: np.array([ix.setdefault(base(q),len(ix)) for q in s.states])[s.ids]
A,B,W=co(a),co(b),co(w); nm={i:q for q,i in ix.items()}; d=A!=B; print('cells different fresh -> now0422:',int(d.sum()),'of them in the mask of the pack:',int((d&ch).sum()))
c=collections.Counter((nm[A[p]],nm[B[p]]) for p in map(tuple,np.argwhere(d))); print(c.most_common(30))
m=d&grow(ch,1); print('at or beside changed cells:',[(int(x)+x0,int(y)+y0,int(z)+z0,nm[A[y,z,x]],nm[B[y,z,x]]) for y,z,x in np.argwhere(m) if (nm[A[y,z,x]],nm[B[y,z,x]]) not in (('minecraft:grass_block','minecraft:dirt'),('minecraft:dirt','minecraft:grass_block'))][:60])
