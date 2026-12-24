"""col.py <region|pred> x0 x1 y0 y1 z0 z1 : blocks of a world"""
import sys
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build/tmp'); sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
if sys.argv[1]=='pred': import predworld
from hilllib import *
a=[int(q) for q in sys.argv[2:8]]; s=R.load_world(S+'live/now0422/region' if sys.argv[1]=='pred' else sys.argv[1],a[0],a[1],a[2],a[3],a[4],a[5])
for y in range(a[3],a[2]-1,-1):
    print('y',y)
    for z in range(a[4],a[5]+1): print('  z%d '%z+' | '.join('%-16s'%(s.states[s.ids[y-s.y0,z-s.z0,x-s.x0]].split(':')[1][:16]) for x in range(a[0],a[1]+1)))
