import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
s=R.load_world(S+'runs_hill/10/world/region',-1245,-1208,60,110,4668,4700)
g=lambda x,y,z: s.states[s.ids[y-s.y0,z-s.z0,x-s.x0]]
# everything in the cutting that is not natural
k={}
for z in range(4670,4691):
    for x in range(-1240,-1212):
        for y in range(64,90):
            b=g(x,y,z)
            if klass(b) not in (C_AIR,C_GROUND,C_GRAV,C_PLANT,C_LOG,C_LEAF): k.setdefault(b,[]).append((x,y,z))
for a,q in k.items(): print(len(q),a,q[:10])
print('height map of the cutting: lowest standing height per column (y of the feet)')
def feet(x,z,lo=60,hi=108):
    out=[]
    for y in range(lo,hi):
        a,b,c=g(x,y-1,z),g(x,y,z),g(x,y+1,z)
        if klass(a) in (C_GROUND,C_GRAV,C_BUILT) and klass(b) in (C_AIR,C_PLANT,C_SOFT) and klass(c) in (C_AIR,C_PLANT,C_SOFT): out.append(y)
    return out
for z in range(4674,4694): print(z,' '.join('%3s'%(','.join(str(q) for q in feet(x,z)[:1]) or '-') for x in range(-1240,-1212)))
print('ladder column and the wall behind it'); 
for y in range(78,66,-1): print(y,[g(-1218,y,z).split(':')[1][:20] for z in range(4675,4682)],[g(-1219,y,z).split(':')[1][:14] for z in range(4677,4681)],[g(-1217,y,z).split(':')[1][:14] for z in range(4677,4681)])
