import sys,collections
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/leadchk')
from box import box
S='/tmp/claude-0/s/964308353904/scratchpad/'
F=S+'fresh/region'; P=S+'lab-tunnels/world/region'
AIR=('minecraft:air','minecraft:cave_air','minecraft:void_air')
def cls(n):
    if n is None: return '?'
    if n in AIR: return '.'
    if 'water' in n: return '~'
    return '#'
# (a) cross-sections of T3 at x=-1250 and x=-1198, and T1 at z=4720
for x in (-1250,-1198):
    b=box(F,x,x,64,82,4846,4873)
    print(f'T3 cross-section at x={x}: rows y 82..64, cols z 4846..4873')
    for y in range(82,63,-1): print(f'{y:3d} '+''.join(cls(b.get((x,y,z))) for z in range(4846,4874)))
b=box(F,-1241,-1212,64,82,4720,4720)
print('T1/T2 cross-section at z=4720: rows y 82..64, cols x -1241..-1212')
for y in range(82,63,-1): print(f'{y:3d} '+''.join(cls(b.get((x,y,4720))) for x in range(-1241,-1211)))
b=box(F,-1241,-1193,64,82,4800,4800)
print('T1/T2 cross-section at z=4800: rows y 82..64, cols x -1241..-1193')
for y in range(82,63,-1): print(f'{y:3d} '+''.join(cls(b.get((x,y,4800))) for x in range(-1241,-1192)))
# (b) ground profile along z lines
for z in (4843,4850,4855,4860,4866):
    b=box(F,-1204,-1120,55,110,z,z)
    row=[]
    for x in range(-1204,-1119):
        top=None
        for y in range(110,54,-1):
            n=b.get((x,y,z))
            if n is not None and n not in AIR:
                top=(y,n.split(':')[1][:14]); break
        row.append(top)
    print(f'profile z={z} (x: topY name) every 3rd x:')
    print('  '+' | '.join(f'{x}:{row[x+1204][0]} {row[x+1204][1]}' for x in range(-1204,-1119,3) if row[x+1204]))
# (d) pad blocks at y 68 and y 69
b=box(F,-1196,-1162,66,70,4843,4874)
for y in (67,68,69,70):
    c=collections.Counter(b.get((x,y,z)) for x in range(-1189,-1168) for z in range(4845,4873))
    print('pad y',y,c.most_common(6))
# (c) hilltop building: fresh vs pristine
bf=box(F,-1260,-1229,98,130,4788,4819); bp=box(P,-1260,-1229,98,130,4788,4819)
same=sum(1 for k in bf if bf[k]==bp.get(k)); print('hilltop box cells',len(bf),'pristine cells',len(bp),'identical',same)
def built(n): return n is not None and any(t in n for t in ('brick','planks','cobble','glass','stairs','slab','fence','door','lantern','chest','log','wall','polished','smooth','tile','deepslate_','andesite','lootr','bed','table','barrel','carpet','wool','torch'))
cf=collections.Counter(n for n in bf.values() if built(n)); cp=collections.Counter(n for n in bp.values() if built(n))
print('fresh built-type blocks',sum(cf.values()),cf.most_common(12)); print('pristine built-type blocks',sum(cp.values()),cp.most_common(12))
diff=collections.Counter((bp.get(k),bf[k]) for k in bf if bf[k]!=bp.get(k)); print('differences (pristine->fresh):',sum(diff.values()),diff.most_common(25))
