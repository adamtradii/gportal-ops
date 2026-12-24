"""plays the pack on another world than the one it was made from and looks only at the cells of the work"""
import sys,json,re,zipfile,collections
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
import replay
region=sys.argv[1]; zp=sys.argv[2] if len(sys.argv)>2 else 'out/hill_pack.zip'; tg=sys.argv[3] if len(sys.argv)>3 else 'out/target.npz'
z=zipfile.ZipFile(zp); fn=lambda n: z.read('data/hill/function/%s.mcfunction'%n).decode().split('\n')[:-1]
t=np.load(tg); states=json.loads(bytes(t['states']).decode()); x0,y0,z0=(int(q) for q in t['origin']); T=t['T']; ch=t['changed']; ny,nz,nx=T.shape
s=R.load_world(region,x0,x0+nx-1,y0,y0+ny-1,z0,z0+nz-1); W=s.ids; B=W.copy(); tags={}
for nm in [re.search(r'run return run function hill:(\S+)$',q).group(1) for q in fn('tick') if re.search(r'matches \d+ run return run function',q)]:
    if not nm.startswith('s_'): continue
    for q in fn(nm):
        if not q.startswith('fill'): continue
        b,st,tag=replay.parse(q)
        if tag not in tags: tags[tag]={e['id'] for e in json.loads(z.read('data/%s/tags/block/%s.json'%tuple(tag.split(':'))))['values']}
        sl=(slice(b[1]-y0,b[4]-y0+1),slice(b[2]-z0,b[5]-z0+1),slice(b[0]-x0,b[3]-x0+1)); i=s.id(st); a=W[sl]; ok=np.array([p.split('[')[0] in tags[tag] for p in s.states]); a[ok[a]&(a!=i)]=i
tr=np.array([s.id(p) for p in states]); d=(W!=tr[T]); c=collections.Counter(); ex={}
for y,zz,x in np.argwhere(d&ch).tolist(): k=(s.states[W[y,zz,x]].split('[')[0],states[T[y,zz,x]].split('[')[0]); c[k]+=1; ex.setdefault(k,[]).append((x+x0,y+y0,zz+z0))
print('cells of the work that do not end as planned on this world: %d of %d'%((d&ch).sum(),ch.sum())); [print('  %5d is %s, planned %s  %s'%(n,*k,ex[k][:4])) for k,n in c.most_common(12)]
print('cells outside the work that the pack changed on this world:',int(((W!=B)&~ch).sum()))
