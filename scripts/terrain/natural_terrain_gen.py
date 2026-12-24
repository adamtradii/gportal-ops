"""Airport slab -> gentle natural terrain. Reads the world copy, writes the datapack zip. Only x -1162..-985, z 4570..5104."""
import sys,json,zipfile,numpy as np,pickle
S='/tmp/claude-0/s/964308353904/scratchpad/'; sys.path.insert(0,S)
from hm import ground
W=np.load(S+'wc/w.npz')['W'];n,BE=pickle.load(open(S+'wc/w.pkl','rb'));X0,Z0=-1232,4512
BX,BX1,BZ,BZ1=-1162,-985,4570,5104; NX,NZ=BX1-BX+1,BZ1-BZ+1
H0,ok=ground(W,n)
# real ground just outside: ignore lone holes with a median of the 5 nearest cells along the edge
def med(a): p=np.pad(a.astype(float),3,mode='edge'); return np.array([np.median(p[i:i+7]) for i in range(len(a))])
wE=med(H0[BZ-Z0:BZ1-Z0+1,BX-1-X0]);eE=med(H0[BZ-Z0:BZ1-Z0+1,BX1+1-X0]);nE=med(H0[BZ-1-Z0,BX-X0:BX1-X0+1]);sE=med(H0[BZ1+1-Z0,BX-X0:BX1-X0+1])
z,x=np.mgrid[0:NZ,0:NX].astype(float)
rng=np.random.default_rng(4861)
def noise(scale,seed):
    r=np.random.default_rng(seed); g=r.uniform(-1,1,(int(NZ/scale)+3,int(NX/scale)+3)); u,v=z/scale,x/scale
    i,j=u.astype(int),v.astype(int);f=lambda t:t*t*t*(t*(6*t-15)+10);a,b=f(u-i),f(v-j)
    return (g[i,j]*(1-b)+g[i,j+1]*b)*(1-a)+(g[i+1,j]*(1-b)+g[i+1,j+1]*b)*a
ss=lambda t:(lambda c:c*c*(3-2*c))(np.clip(t,0,1))
# edge heights + distance to each edge point
pts=[(k,-1,wE[k]) for k in range(NZ)]+[(k,NX,eE[k]) for k in range(NZ)]+[(-1,k,nE[k]) for k in range(NX)]+[(NZ,k,sE[k]) for k in range(NX)]
P=np.array(pts);sea=P[:,2]<61
num=np.zeros((NZ,NX));den=num.copy();soft=num.copy();dsea=num+1e9;dland=num+1e9;dedge=num+1e9
for a,b,h in P:
    d2=(z-a)**2+(x-b)**2;w=d2**-2.0;num+=w*h;den+=w;d=np.sqrt(d2)
    dedge=np.minimum(dedge,d)
    if h<61:dsea=np.minimum(dsea,d);soft+=d2**-2.0
    else:dland=np.minimum(dland,d)
E=num/den
round_=(np.pi/2/soft)**(1/3)                          # distance to the sea with rounded corners
coast=round_-np.maximum(9,33+34*noise(74,11)+13*noise(30,1)+5*noise(12,2))          # >0 = land
coast=np.maximum(coast,(dsea-dland*1.25+14*noise(26,12)-4)*.6-60*(dland>70))   # land that meets the west shore stays land
hill=66.8+2.6*noise(70,3)+1.5*noise(28,4)+.5*noise(11,5)
land=62.4+(np.maximum(hill,64.6)-62.4)*ss(coast/22)
bed=61.6+np.maximum(coast,-60)*.62+1.2*noise(12,6)
T=np.where(coast>0,land,np.maximum(bed,48))
reach=np.clip(abs(E-T)*2.2,8,8+34*ss((dsea-dland+24)/40))                      # steeper differences get a longer blend
H=E+(T-E)*ss(dedge/reach)
# light smoothing (no 1-block spikes), edges kept
for _ in range(2):
    p=np.pad(H,1,mode='edge');H=(4*H+p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])/8
H=np.rint(H).astype(int);H=np.clip(H,46,84)
AIR,WATER,GRASS,DIRT,SAND,GRAVEL,STONE=range(1,8)
NAME={AIR:'air',WATER:'water',GRASS:'grass_block[snowy=false]',DIRT:'dirt',SAND:'sand',GRAVEL:'gravel',STONE:'stone'}
ylo,yhi=42,90;Y=np.arange(ylo,yhi+1)[:,None,None]
gv=noise(17,7);beach=(H<=63)&(coast<14);wet=H<62
A=np.zeros((yhi-ylo+1,NZ,NX),np.int8)
top=np.where(wet|beach,np.where(gv>.25,GRAVEL,SAND),GRASS);sub=np.where(wet|beach,top,DIRT)
A[(Y<H-3)]=STONE                                      # stone only replaces leftovers (plants, planks, water), see the tag
A[(Y>=H-3)&(Y<H)]=np.broadcast_to(sub,A.shape)[(Y>=H-3)&(Y<H)]
A[(Y==H)]=np.broadcast_to(top,A.shape)[(Y==H)]
A[(Y>H)]=AIR;A[(Y>H)&(Y<=62)]=WATER
def rects(m):
    m=m.copy();out=[]
    for r in range(m.shape[0]):
        c=0
        while c<m.shape[1]:
            if not m[r,c]:c+=1;continue
            c2=c
            while c2+1<m.shape[1] and m[r,c2+1]:c2+=1
            r2=r
            while r2+1<m.shape[0] and m[r2+1,c:c2+1].all():r2+=1
            m[r:r2+1,c:c2+1]=False;out.append((r,c,r2,c2));c=c2+1
    return out
def boxes(code,lo,hi):
    """16-wide z slices, vertical merge of equal rectangles -> fill boxes"""
    res=[];open_={}
    for y in range(lo,hi+2):
        cur=set()
        if y<=hi:
            for z0 in range(0,NZ,32):
                for r,c,r2,c2 in rects(A[y-ylo,z0:z0+32]==code):cur.add((r+z0,c,r2+z0,c2))
        for k in list(open_):
            vol=(k[2]-k[0]+1)*(k[3]-k[1]+1)*(y-open_[k]+1)   # size if layer y were added
            if k not in cur or vol>32768: res.append((open_.pop(k),y-1,k))
        for k in cur: open_.setdefault(k,y)
    return sorted(res)
cmds=[]
def emit(code,lo,hi,flt):
    for a,b,(r,c,r2,c2) in boxes(code,lo,hi): cmds.append(f'fill {BX+c} {a} {BZ+r} {BX+c2} {b} {BZ+r2} minecraft:{NAME[code]} replace {flt}')
counts={}
def step(*a):
    k=len(cmds);emit(*a);counts[NAME[a[0]]]=counts.get(NAME[a[0]],0)+len(cmds)-k
for y0 in range(ylo,75,4):
    for z0 in range(BZ,BZ1+1,40): cmds.append(f'fill {BX} {y0} {z0} {BX1} {y0+3} {min(BZ1,z0+39)} minecraft:stone replace #terra:junk')
for c in(DIRT,SAND,GRAVEL,GRASS):step(c,ylo,yhi,'#terra:old')
step(WATER,ylo,62,'#terra:old');step(AIR,63,yhi,'#terra:old')
for z0 in range(BZ,BZ1+1,16): cmds.append(f'fill {BX} {yhi+1} {z0} {BX1} {yhi+10} {min(BZ1,z0+15)} minecraft:air replace #terra:old')
# biomes in 4x4 cells
cell=H[1::4,1::4];bi=np.where(cell<61,1,np.where(cell<=63,2,3))
for code,name in((1,'minecraft:cold_ocean'),(2,'minecraft:beach'),(3,'minecraft:plains')):
    for r,c,r2,c2 in rects(bi==code):
        xa,xb=BX+c*4,min(BX1,BX+c2*4+3)
        for zz in range(r,r2+1,4):
            za,zb=BZ+zz*4,min(BZ1,BZ+min(r2,zz+3)*4+3)
            cmds+=[f'fillbiome {xa} {y0} {za} {xb} {y0+7} {zb} {name}' for y0 in range(40,88,8)]
# plants
grad=np.hypot(*np.gradient(H.astype(float)));grove=noise(33,8);used=[];plants=[]
spawn=(4861-BZ,-1159-BX)
def spot(tries,cond,gap,kinds):
    k=0
    for _ in range(tries):
        r,c=int(rng.integers(6,NZ-6)),int(rng.integers(6,NX-6))
        if not cond(r,c) or (r-spawn[0])**2+(c-spawn[1])**2<100 or any((r-a)**2+(c-b)**2<gap*gap for a,b in used[-4000:]):continue
        if gap>2:used.append((r,c))
        plants.append(f'place feature {kinds[int(rng.integers(len(kinds)))]} {BX+c} {H[r,c]+1} {BZ+r}');k+=1
    return k
g=lambda r,c:top[r,c]==GRASS and grad[r,c]<1.2
trees=spot(2600,lambda r,c:g(r,c) and grove[r,c]>.28 and rng.random()<.6,6,['minecraft:oak','minecraft:oak','minecraft:birch','minecraft:fancy_oak','minecraft:spruce'])
trees+=spot(60,lambda r,c:g(r,c),11,['minecraft:oak','minecraft:fancy_oak'])
grass=spot(620,g,0,['minecraft:patch_grass']);fl=spot(110,g,0,['minecraft:flower_default','minecraft:flower_plain','minecraft:patch_tall_grass','minecraft:patch_large_fern'])
deep=spot(420,lambda r,c:H[r,c]<59,0,['minecraft:seagrass_mid','minecraft:seagrass_short','minecraft:kelp'])
land=int((H>=62).sum());print('commands',len(cmds),counts,'trees',trees,'grass',grass,'flowers',fl,'sea plants',deep)
print('land %d%%, heights'%(100*land/H.size),{int(v):int((H==v).sum()) for v in np.unique(H)})
eo=lambda a,b:(int(abs(a-b).max()),float(abs(a-b).mean().round(2)))
print('edge step max/mean W E N S',eo(H[:,0],H0[BZ-Z0:BZ1-Z0+1,BX-1-X0]),eo(H[:,-1],eE),eo(H[0],nE),eo(H[-1],sE));print('steepest step',int(max(abs(np.diff(H,axis=0)).max(),abs(np.diff(H,axis=1)).max())))
np.save(S+'terra/H.npy',H);np.save(S+'terra/top.npy',top)
# tags: what may be replaced = natural blocks and world-gen leftovers actually read in the box
B=W[42:131,BZ-Z0:BZ1-Z0+1,BX-X0:BX1-X0+1];here={n[i] for i in np.unique(B)}
rock=re=None
nat={'minecraft:'+k for k in 'stone granite diorite andesite dirt grass_block gravel sand sandstone deepslate tuff calcite clay dripstone_block smooth_basalt coarse_dirt rooted_dirt cave_air'.split()}
nat|={k for k in here if k.endswith('_ore') or k in('create:asurine','create:limestone','create:scoria','create:veridium','create:crimsite','create:ochrum','tfmg:galena','tfmg:fireclay','tfmg:lignite','tfmg:bauxite','mekanism:block_salt','create_new_age:magnetite_block','minecraft:raw_copper_block')}
junk=sorted(here-nat-{'minecraft:lava','minecraft:air'}); old=sorted(here|{'minecraft:air','minecraft:cave_air','minecraft:water'})
extra=['#minecraft:replaceable','#minecraft:flowers','minecraft:kelp','minecraft:kelp_plant']
print('junk',junk)
for q in cmds:
    p=q.split();a=[int(v) for v in p[1:7]]
    if p[0]=='fill':v=np.prod([a[i+3]-a[i]+1 for i in range(3)])
    else:v=np.prod([((a[i+3]>>2)-(a[i]>>2)+1)*4 for i in range(3)])
    assert 0<v<=32768,(v,q)
    assert BX<=a[0]<=a[3]<=BX1 and BZ<=a[2]<=a[5]<=BZ1,q
fn={};per=220;allc=cmds+plants;parts=[allc[i:i+per] for i in range(0,len(allc),per)]
fn['start']=['tellraw @a {"text":"[Terrain] Loading the area. Give it up to a minute.","color":"yellow"}',f'forceload add {BX} {BZ} {BX1} 4831',f'forceload add {BX} 4832 {BX1} {BZ1}','scoreboard objectives add terra dummy','schedule function terra:wait 40t replace']
fn['wait']=['scoreboard players set miss terra 0']+[f'execute unless loaded {a} 70 {b} run scoreboard players add miss terra 1' for a in range(-1168,-984,16) for b in range(4560,5105,16)]+['execute if score miss terra matches 1.. run schedule function terra:wait 20t replace','execute if score miss terra matches 0 run tellraw @a {"text":"[Terrain] Shaping. This takes about half a minute.","color":"yellow"}','execute if score miss terra matches 0 run function terra:p0']
for i,p in enumerate(parts):
    end=[f'schedule function terra:p{i+1} 3t replace'] if i+1<len(parts) else [f'forceload remove {BX} {BZ} {BX1} 4831',f'forceload remove {BX} 4832 {BX1} {BZ1}','scoreboard objectives remove terra','tellraw @a {"text":"[Terrain] Done. Natural land and shoreline.","color":"green"}']
    fn[f'p{i}']=p+end
z_=zipfile.ZipFile(S+'terra/natural_terrain.zip','w',zipfile.ZIP_DEFLATED)
z_.writestr('pack.mcmeta',json.dumps({'pack':{'pack_format':48,'description':'Airport slab to gentle natural terrain'}}))
opt=lambda v:json.dumps({'values':[{'id':k,'required':False} for k in v]})
z_.writestr('data/terra/tags/block/junk.json',opt(junk));z_.writestr('data/terra/tags/block/old.json',opt(old+extra))
for k,v in fn.items():z_.writestr(f'data/terra/function/{k}.mcfunction','\n'.join(v)+'\n')
z_.close();print('functions',len(fn))
