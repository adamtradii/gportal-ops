"""after every single step of the pack: does sand or gravel hang over a hole that was not there before, or beside a block that has changed (then it falls), does water or lava touch a cell that was opened by the work?  python3 stepcheck.py [folder] [region]"""
import sys,json,re,zipfile
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
import replay
f=sys.argv[1] if len(sys.argv)>1 else 'out_b'; region=sys.argv[2] if len(sys.argv)>2 else S+'runs/6/world/region'
z=zipfile.ZipFile(f+'/hill_pack.zip'); fn=lambda n: z.read('data/hill/function/%s.mcfunction'%n).decode().split('\n')[:-1]
t=np.load(f+'/target.npz'); x0,y0,z0=(int(q) for q in t['origin']); ny,nz,nx=t['T'].shape
s=R.load_world(region,x0,x0+nx-1,y0,y0+ny-1,z0,z0+nz-1); W=s.ids; tags={}
def look():
    k=np.array([klass(q) for q in s.states],np.uint8)[W]; hole=np.isin(k,[C_AIR,C_WATER,C_LAVA,C_PLANT,C_OTHERFLUID]); return k,(k==C_GRAV)&sh(hole,-1),k==C_AIR
k0,h0,a0=look(); W0=np.array(W); worst=[0,0,0]; lv=np.array([base(q) in ('minecraft:water','minecraft:lava') and 'level=0' not in q for q in s.states])[W]; wet0run=lv          # flowing already before
for nm in [re.search(r'run return run function hill:(\S+)$',q).group(1) for q in fn('tick') if re.search(r'matches \d+ run return run function',q)]:
    if not nm.startswith('s_'): continue
    for q in fn(nm):
        if not q.startswith('fill'): continue
        b,st,tag=replay.parse(q)
        if tag not in tags: tags[tag]={e['id'] for e in json.loads(z.read('data/%s/tags/block/%s.json'%tuple(tag.split(':'))))['values']}
        sl=(slice(b[1]-y0,b[4]-y0+1),slice(b[2]-z0,b[5]-z0+1),slice(b[0]-x0,b[3]-x0+1)); i=s.id(st); a=W[sl]; ok=np.array([p.split('[')[0] in tags[tag] for p in s.states]); a[ok[a]&(a!=i)]=i
    k,h,a=look(); mv=W!=W0; tch=mv.copy()
    for q in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)): tch|=sh(mv,*q)
    new=h&(~h0|tch); opened=a&~a0; wet=np.isin(k,[C_WATER,C_LAVA]); near=np.zeros_like(wet)
    for q in ((-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)): near|=sh(wet,*[-c for c in q])
    w=opened&near; woke=np.zeros_like(a)      # water or lava beside a changed block that finds free space at its side or below: it starts to flow now
    if mv.any():
        wt=wet&tch
        for q in ((0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(1,0,0)): woke|=wt&sh(a,*[-c for c in q])
        woke&=~wet0run
    worst=[max(worst[0],int(new.sum())),max(worst[1],int(w.sum())),max(worst[2],int(woke.sum()))]
    if woke.any(): print('after %-6s water or lava woken beside free space %d %s'%(nm,woke.sum(),[(int(x)+x0,int(y)+y0,int(zz)+z0) for y,zz,x in np.argwhere(woke)[:4]]))
    p=lambda m: [(int(x)+x0,int(y)+y0,int(zz)+z0) for y,zz,x in np.argwhere(m)[:4]]
    if new.any() or w.any(): print('after %-6s hanging sand or gravel %d %s   opened cells beside water or lava %d %s'%(nm,new.sum(),p(new),w.sum(),p(w)))
print('worst: hanging',worst[0],', beside water or lava',worst[1],', woken water or lava',worst[2])
