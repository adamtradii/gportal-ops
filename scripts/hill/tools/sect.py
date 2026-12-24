import sys,pickle
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
import json
class TT:
    def __init__(self,p):
        t=np.load(p); self.st=json.loads(bytes(t['states']).decode()); self.o=[int(q) for q in t['origin']]; self.T=t['T']
    def get(self,x,y,z): return self.st[self.T[y-self.o[1],z-self.o[2],x-self.o[0]]]
s=TT(S+'base/build/out/target.npz')
sym={}
NAMED={'minecraft:sea_lantern':'*','minecraft:gray_concrete':'=','minecraft:light_gray_concrete':'-','minecraft:yellow_concrete':'Y','minecraft:black_concrete':'X','minecraft:smooth_stone':'S','minecraft:smooth_stone_slab':'s','minecraft:stone_bricks':'B','minecraft:stone_brick_slab':'b','minecraft:polished_deepslate':'P','minecraft:polished_andesite':'N','minecraft:white_concrete':'W'}
def ch(st):
    n=base(st); k=klass(st)
    if n in NAMED: return NAMED[n]
    if k==C_AIR: return '.'
    if k==C_WATER: return '~'
    if k==C_LAVA: return '!'
    if n in ('minecraft:stone','minecraft:andesite','minecraft:diorite','minecraft:granite'): return '#'
    if n=='minecraft:dirt': return 'd'
    if n=='minecraft:grass_block': return 'g'
    if n=='minecraft:gravel': return ':'
    if k==C_GROUND: return 'o'
    if k==C_LOG: return 'L'
    if k==C_LEAF: return 'l'
    if k==C_PLANT: return ','
    return sym.setdefault(n,chr(65+len(sym)))
def secz(z,x0,x1,y0,y1):
    print('z',z,'x',x0,'..',x1)
    for y in range(y1,y0-1,-1): print('%3d'%y,''.join(ch(s.get(x,y,z)) for x in range(x0,x1+1)))
def secx(x,z0,z1,y0,y1):
    print('x',x,'z',z0,'..',z1)
    for y in range(y1,y0-1,-1): print('%3d'%y,''.join(ch(s.get(x,y,z)) for z in range(z0,z1+1)))
def plan(y,x0,x1,z0,z1):
    print('y',y,'x',x0,'..',x1)
    for z in range(z0,z1+1): print(z,''.join(ch(s.get(x,y,z)) for x in range(x0,x1+1)))
a=sys.argv[1:]
i=0
while i<len(a):
    k=a[i]; v=[int(q) for q in a[i+1:i+6]]; {'z':secz,'x':secx,'y':plan}[k](*v); i+=6
print(sym)
