import sys,json
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
class TT:
    def __init__(self,p):
        t=np.load(p); self.st=json.loads(bytes(t['states']).decode()); self.o=[int(q) for q in t['origin']]; self.T=t['T']
    def col(self,x,z): return [self.st[i] for i in self.T[:,z-self.o[2],x-self.o[0]]]
t=TT(S+'base/build/'+(sys.argv[5] if len(sys.argv)>5 else 'out')+'/target.npz'); b=R.load_world(S+'runs/6/world/region',-1230,-1120,48,140,4800,4935)
def top(col,y0,kinds):
    for i in range(len(col)-1,-1,-1):
        if klass(col[i]) in kinds: return i+y0
    return 0
K=(C_GROUND,C_GRAV,C_BUILT)
x0,x1,z0,z1=[int(q) for q in sys.argv[1:5]]
for nm,f in (('before',lambda x,z:[b.get(x,y,z) for y in range(48,140)]),('target',lambda x,z:t.col(x,z))):
    print(nm,'x',x0,'..',x1)
    for z in range(z0,z1+1): print(z,' '.join('%2d'%top(f(x,z),48,K) for x in range(x0,x1+1)))
