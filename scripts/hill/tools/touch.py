import sys,json,collections
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
live=sys.argv[1] if len(sys.argv)>1 else S+'live/now0422/region'
t=np.load('out/target.npz'); o=[int(q) for q in t['origin']]; T=t['T']; ch=t['changed']
b=R.load_world(live,o[0],o[0]+T.shape[2]-1,o[1],o[1]+T.shape[0]-1,o[2],o[2]+T.shape[1]-1)
k=np.array([klass(q) for q in b.states])[b.ids]; built=np.isin(k,[C_BUILT,C_SOFT])
print('changed cells that hold something built in the live copy:',collections.Counter(base(b.states[i]) for i in b.ids[built&ch]).most_common(20))
near=np.zeros_like(ch)
for q in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)): near|=sh(ch,*q)
m=built&~ch&near; c=collections.defaultdict(list)
for y,z,x in np.argwhere(m).tolist(): c[base(b.states[b.ids[y,z,x]])].append((x+o[0],y+o[1],z+o[2]))
print('built blocks of the live copy that touch a changed cell (not changed themselves):',int(m.sum()))
for n,q in sorted(c.items(),key=lambda q:-len(q[1])): print('%5d %-45s x %d..%d y %d..%d z %d..%d'%(len(q),n,min(a[0] for a in q),max(a[0] for a in q),min(a[1] for a in q),max(a[1] for a in q),min(a[2] for a in q),max(a[2] for a in q)), q[:3])
