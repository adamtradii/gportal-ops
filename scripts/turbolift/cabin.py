"""The turbolift cabin, one design for all stations. Local frame: x right, z depth (door wall z -2, back wall z +2), y 0 = floor block, feet stand on y 1. Outside 5 x 5 x 5.
cells(look) -> {(x,y,z): state} for a door that faces NORTH; place(cells, (cx,fy,cz), face) -> world cells, face n/e/s/w = where the door looks to.
quarter turns clockwise: (x,z) -> (-z,x)"""
TURN={'n':0,'e':1,'s':2,'w':3}; DIRS=('north','east','south','west'); LETTER={'n':'north','e':'east','s':'south','w':'west'}
def turn(x,z,t):
    for _ in range(t%4): x,z=-z,x
    return x,z
def turn_state(s,t):
    if '[' not in s or not t: return s
    n,p=s[:-1].split('['); q=dict(a.split('=',1) for a in p.split(','))
    if q.get('facing') in DIRS: q['facing']=DIRS[(DIRS.index(q['facing'])+t)%4]
    if q.get('axis') in('x','z') and t%2: q['axis']='z' if q['axis']=='x' else 'x'
    side={d:q[d] for d in DIRS if d in q}
    for d in side: q[DIRS[(DIRS.index(d)+t)%4]]=side[d]
    if q.get('rotation','').isdigit(): q['rotation']=str((int(q['rotation'])+4*t)%16)
    return n+'['+','.join(f'{k}={v}' for k,v in q.items())+']'
# the nine parts of the door: (local x, height) -> name. The mod puts part "left" (offset -1) to pos.relative(facing.getClockWise().getOpposite(), -1) = CLOCKWISE of the controller (SlidingDoorBlock.setPlacedBy), and every part
# looks for its controller that way (getController). The other way round (as it was until 25 Dec 12:20 UTC) the side thirds stay solid when the door is open, and a click on them is an error in the mod. controller() below is the mod's own formula, for the check.
OFFSET={'top_left':(-1,2),'top':(0,2),'top_right':(1,2),'left':(-1,1),'center':(0,1),'right':(1,1),'bottom_left':(-1,0),'bottom':(0,0),'bottom_right':(1,0)}
PART={(-x,y):n for n,(x,y) in OFFSET.items()}
CLOCKWISE={'north':(1,0),'east':(0,1),'south':(-1,0),'west':(0,-1)}
def controller(state,pos):
    q=dict(a.split('=') for a in state[:-1].split('[')[1].split(',')); (dx,dz),(x,y)=CLOCKWISE[q['facing']],OFFSET[q['part']]
    return pos[0]+x*dx,pos[1]-y,pos[2]+x*dz                                  # pos.relative(clockwise.getOpposite(), -xOffset).below(yOffset)
DOOR='ad_astra:iron_sliding_door'
def door_state(facing,part,open_=False,locked=False): return f'{DOOR}[facing={facing},locked={str(locked).lower()},open={str(open_).lower()},part={part},powered=false]'
def cells(open_=False,band='minecraft:green_concrete',wall='minecraft:smooth_stone',dark='minecraft:black_concrete',frame='minecraft:polished_deepslate',floor='minecraft:gray_concrete',light='minecraft:sea_lantern',pillar='ad_astra:glowing_iron_pillar[axis=y]',step='ad_astra:marked_iron_pillar[axis=x]',door=True):
    c={}
    for x in range(-2,3):
        for z in range(-2,3):
            edge=max(abs(x),abs(z))==2; corner=abs(x)==2 and abs(z)==2
            if not edge: c[x,0,z]=light if x==z==0 else floor
            elif z==-2 and abs(x)<2: c[x,0,z]=step
            if edge and not(z==-2 and abs(x)<2):
                for y in (1,2,3):
                    if corner: c[x,y,z]=pillar if z==-2 else frame
                    elif z==2: c[x,y,z]=band if y==1 else dark
                    else: c[x,y,z]={1:band,2:dark,3:wall}[y]
            c[x,4,z]=frame if edge else light if x==z==0 else wall
    if door:
        # facing north: clockwise of north = east = +x : part offset x -> local x
        for (px,py),n in PART.items(): c[px,1+py,-2]=door_state('north',n,open_)
    for x in range(-1,2):
        for y in (1,2,3):
            for z in (-1,0,1): c.setdefault((x,y,z),'minecraft:air')
    return c
def place(c,at,face):
    t=TURN[face]; cx,fy,cz=at; o={}
    for (x,y,z),s in c.items():
        a,b=turn(x,z,t); o[cx+a,fy+y,cz+b]=turn_state(s,t)
    return o
