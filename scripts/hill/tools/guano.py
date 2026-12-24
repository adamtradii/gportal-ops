import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
for w in sys.argv[1:]:
    s=R.load_world(w,-1324,-1120,30,100,4657,4939); m=np.array(['guano' in q for q in s.states])[s.ids]; p=[(int(x)+s.x0,int(y)+s.y0,int(z)+s.z0) for y,z,x in np.argwhere(m)]
    print(w.replace(S,''),len(p),p[:12])
