import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build/tmp'); sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/v2')
from view import load
a=sys.argv; s=load(a[1]); x0,x1,y0,y1,z0,z1=[int(q) for q in a[2:8]]
for y in range(y1,y0-1,-1):
    print('y',y,'x',x0,'..',x1)
    for z in range(z0,z1+1): print('  z%d '%z+' | '.join('%-22s'%(s.states[s.ids[y-s.y0,z-s.z0,x-s.x0]].split(':')[1][:22]) for x in range(x0,x1+1)))
