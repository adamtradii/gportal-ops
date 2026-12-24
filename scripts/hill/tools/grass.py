import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
t=np.load(S+'runs_hill/11/target.npz'); o=[int(q) for q in t['origin']]; n=t['T'].shape; bx=(o[0],o[0]+n[2]-1,o[1],o[1]+n[0]-1,o[2],o[2]+n[1]-1)
b=R.load_world(S+'runs/10/world/region',*bx); w=R.load_world(S+'runs_hill/11/world/region',*bx); nb=np.array([base(q) for q in b.states])[b.ids]; nw=np.array([base(q) for q in w.states])[w.ids]; ch=t['changed']
g=(nb=='minecraft:grass_block')&(nw=='minecraft:dirt')&~ch; d=(nb=='minecraft:dirt')&(nw=='minecraft:grass_block')&~ch; up=sh(nw,1,0,0); cls=np.array([klass(q) for q in w.states])[w.ids]; cov=np.isin(sh(cls,1,0,0),[C_GROUND,C_GRAV,C_BUILT,C_LOG,C_WATER])
print('grass -> dirt outside the work',int(g.sum()),'of them under a whole block:',int((g&cov).sum()),'; dirt -> grass',int(d.sum())); near=grow(ch,2); print('within 2 blocks of the work:',int((g&near).sum())); 
import collections; print(collections.Counter(up[g].tolist()).most_common(6)); p=np.argwhere(g); print('x %d..%d z %d..%d y %d..%d'%(p[:,2].min()+o[0],p[:,2].max()+o[0],p[:,1].min()+o[2],p[:,1].max()+o[2],p[:,0].min()+o[1],p[:,0].max()+o[1]))
