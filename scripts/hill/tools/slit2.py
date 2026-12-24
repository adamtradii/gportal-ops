import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
b=R.load_world(S+'runs/10/world/region',-1236,-1212,60,112,4768,4788); w=R.load_world(S+'runs_hill/10/world/region',-1236,-1212,60,112,4768,4788)
g=lambda s,x,y,z: s.states[s.ids[y-s.y0,z-s.z0,x-s.x0]]
ch=lambda s,x,y,z: '.' if klass(g(s,x,y,z)) in (C_AIR,C_PLANT) else 'o' if klass(g(s,x,y,z)) in (C_GROUND,C_GRAV) else 'W' if klass(g(s,x,y,z)) in (C_WATER,) else 'B'
for y in range(85,77,-1):
    print('y',y,'   before (x -1236..-1212)      finished')
    for z in range(4770,4786): print('  %d %s   %s'%(z,''.join(ch(b,x,y,z) for x in range(-1236,-1211)),''.join(ch(w,x,y,z) for x in range(-1236,-1211))))
# sky: which columns of the hollow are open to the sky
for z in range(4773,4782): print(z,[ (x, next((y for y in range(111,60,-1) if klass(g(w,x,y,z)) not in (C_AIR,C_PLANT,C_LEAF,C_LOG)),None)) for x in range(-1230,-1218)])
