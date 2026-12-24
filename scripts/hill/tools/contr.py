import sys,json,zlib,glob,collections
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
d=sys.argv[1]; t=np.load('out/target.npz'); o=[int(q) for q in t['origin']]; ch=t['changed']
def unl(p):
    p&=(1<<64)-1; x=p>>38; z=(p>>12)&0x3FFFFFF; y=p&0xFFF
    if x>=1<<25: x-=1<<26
    if z>=1<<25: z-=1<<26
    if y>=1<<11: y-=1<<12
    return x,y,z
def show(e,dep=0,pos=None):
    if e['id'].startswith('create:') and 'Contraption' in e:
        c=e['Contraption']; bl=c['Blocks']['BlockList']; pal=[q['Name'] for q in c['Blocks']['Palette']]; P=[]
        for b in bl:
            q=b.get('Pos'); 
            if isinstance(q,int): q=unl(q)
            elif isinstance(q,dict): q=(q['X'],q['Y'],q['Z'])
            else: q=tuple(int(a) for a in q)
            P.append((q,pal[b['State']]))
        print(e['id'],'pos',[round(float(q),2) for q in e['Pos']],'anchor',c.get('Anchor'),'blocks',len(P),'local x %d..%d y %d..%d z %d..%d'%(min(p[0][0] for p in P),max(p[0][0] for p in P),min(p[0][1] for p in P),max(p[0][1] for p in P),min(p[0][2] for p in P),max(p[0][2] for p in P)),{k:str(v)[:90] for k,v in e.items() if k not in ('Contraption','Pos')})
        print('   ',collections.Counter(p[1] for p in P).most_common(12)); return P
    for q in e.get('Passengers',()): return show(q)
for p in glob.glob(d+'/r.-3.9.mca'):
    raw=open(p,'rb').read()
    for i in range(1024):
        f=int.from_bytes(raw[4*i:4*i+3],'big')*4096
        if not f: continue
        n=int.from_bytes(raw[f:f+4],'big')
        for e in RS.read_nbt(zlib.decompress(raw[f+5:f+4+n]),('Entities',)).get('Entities',()):
            if e['id'] in ('create:stationary_contraption','minecraft:minecart'):
                x,y,z=[float(q) for q in e['Pos']]; print('==',e['id'],x,y,z); P=show(e)
                if not P: continue
                import math
                ax,ay,az=math.floor(x),math.floor(y),math.floor(z)
                for rot in range(4):
                    cells=[]
                    for (a,b,c),nm in P:
                        for _ in range(rot): a,c=-c,a
                        cells.append((ax+a,ay+b,az+c))
                    for up in (0,1):
                        hit=[q for q in cells if all(0<=u<m for u,m in zip((q[1]+up-o[1],q[2]-o[2],q[0]-o[0]),ch.shape)) and ch[max(0,q[1]+up-1-o[1]):q[1]+up+2-o[1],max(0,q[2]-1-o[2]):q[2]+2-o[2],max(0,q[0]-1-o[0]):q[0]+2-o[0]].any()]
                        print('   rotation',rot*90,'raised',up,': x %d..%d y %d..%d z %d..%d'%(min(q[0] for q in cells),max(q[0] for q in cells),min(q[1] for q in cells)+up,max(q[1] for q in cells)+up,min(q[2] for q in cells),max(q[2] for q in cells)),'blocks within 1 of a changed cell:',len(hit),hit[:4])
