"""things that hang in the air in the finished world near the work and did not before"""
import sys,json,collections
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
f=sys.argv[1] if len(sys.argv)>1 else 'out'
t=np.load(f+'/target.npz'); st=json.loads(bytes(t['states']).decode()); o=[int(q) for q in t['origin']]; T=t['T']; ch=t['changed']
b=R.load_world(S+'runs/6/world/region',o[0],o[0]+T.shape[2]-1,o[1],o[1]+T.shape[0]-1,o[2],o[2]+T.shape[1]-1)
SIX=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
def hanging(ids,states):
    k=np.array([klass(q) for q in states])[ids]; solid=~np.isin(k,[C_AIR,C_WATER,C_LAVA,C_OTHERFLUID]); cur=np.zeros_like(solid); cur[:8]=solid[:8]
    while True:
        n=cur.copy()
        for q in SIX: n|=sh(cur,*q)
        n&=solid
        if (n==cur).all(): return solid&~cur
        cur=n
hT,hB=hanging(T,st),hanging(b.ids,b.states); near=grow(ch,2); m=hT&near&~hB; print('hanging in the finished world near the work:',int((hT&near).sum()),', new:',int(m.sum()))
c=collections.Counter(); ex={}
for y,z,x in np.argwhere(m).tolist(): k=st[T[y,z,x]].split('[')[0]; c[k]+=1; ex.setdefault(k,[]).append((x+o[0],y+o[1],z+o[2]))
for k,n in c.most_common(15): print('  ',n,k,ex[k][:5])
