"""Airbase in natural terrain + drive-up road to the hilltop industrial building -> datapack airbase_terrain.zip"""
import sys,json,zipfile,re,gzip,numpy as np,pickle
S='/tmp/claude-0/s/964308353904/scratchpad/'; sys.path.insert(0,S)
from hm import ground
W=np.load(S+'wc/wide.npz')['W'];n,BE=pickle.load(open(S+'wc/wide.pkl','rb'));AX,AZ=-1440,4512
GX,GX1,GZ,GZ1=-1232,-938,4570,5104          # working grid
BX=-1162                                     # west edge of the free area; west of it only the road corridor
NX,NZ=GX1-GX+1,GZ1-GZ+1;sl=(slice(GZ-AZ,GZ1-AZ+1),slice(GX-AX,GX1-AX+1))
G0,_=ground(W,n);N0=G0[sl].astype(float);
exec(open(S+'ind.py').read().split("m=art[W[60:]]")[0].split("NAT=")[1].join(['NAT=','']));_m=art[W][:,sl[0],sl[1]]
art=(_m&(np.arange(_m.shape[0])[:,None,None]>=N0-7)).any(0)   # built blocks at or just under the surface

z,x=np.mgrid[GZ:GZ1+1,GX:GX1+1].astype(float);box=x>=BX
rng=np.random.default_rng(4861)
ss=lambda t:(lambda c:c*c*(3-2*c))(np.clip(t,0,1))
def noise(sc,seed):
    r=np.random.default_rng(seed);u,v=(z-GZ)/sc,(x-GX)/sc;g=r.uniform(-1,1,(int(NZ/sc)+3,int(NX/sc)+3));i,j=u.astype(int),v.astype(int);f=lambda t:t*t*t*(t*(6*t-15)+10);a,b=f(u-i),f(v-j)
    return (g[i,j]*(1-b)+g[i,j+1]*b)*(1-a)+(g[i+1,j]*(1-b)+g[i+1,j+1]*b)*a
def dist(m,mx):
    d=np.where(m,0.,1e6)
    for _ in range(mx):
        p=np.pad(d,1,constant_values=1e6);d=np.minimum(d,np.minimum.reduce([p[:-2,1:-1]+1,p[2:,1:-1]+1,p[1:-1,:-2]+1,p[1:-1,2:]+1,p[:-2,:-2]+1.414,p[2:,2:]+1.414,p[:-2,2:]+1.414,p[2:,:-2]+1.414]))
    return d
# ---- airbase: clockwise_90, corner at XE,PY,ZN -> covers x XE-163..XE, z ZN..ZN+456; its layer 0 is the ground surface
XE,PY,ZN=-969,69,4600
A3=np.load(S+'sch/A.npy');M=(A3>=0).any(0).T[:,::-1]
F=np.zeros((NZ,NX),bool);F[ZN-GZ:ZN-GZ+457,XE-163-GX:XE+1-GX]=M
D=dist(F,80);WE=XE-163
# ---- road centre line
P=[(WE-1,4843),(WE-9,4843),(-1150,4838),(-1155,4827),(-1157,4808),(-1157,4774),(-1160,4759),(-1171,4750),(-1186,4748),(-1200,4752),(-1209,4760),(-1213,4770),(-1213,4783)]
def smooth(p,k=3):
    p=np.array(p,float)
    for _ in range(k):
        q=[p[0]]
        for a,b in zip(p[:-1],p[1:]):q+=[a*.75+b*.25,a*.25+b*.75]
        q.append(p[-1]);p=np.array(q)
    return p
C=smooth(P);seg=np.hypot(*np.diff(C,axis=0).T);L=seg.sum();cs=np.r_[0,seg.cumsum()]
t=np.arange(0,L,.5);cx=np.interp(t,cs,C[:,0]);cz=np.interp(t,cs,C[:,1])
END=N0[4783-GZ,-1213-GX];prof=PY+(END-PY)*np.clip((t-10)/(L-20),0,1)
dr=np.full((NZ,NX),1e6);sr=np.zeros((NZ,NX))
for a,b,s_ in zip(cx,cz,t):
    d=np.hypot(x-a,z-b);m=d<dr;dr[m]=d[m];sr[m]=s_
RH=np.round(2*np.interp(sr,t,prof))/2;HALF=3.6
road=(dr<=HALF)&~F;print('road length %.0f, climbs %d, grade 1 in %.1f'%(L,END-PY,(L-20)/(END-PY)))
# ---- heights
E=np.zeros((NZ,NX));den=E.copy();soft=E.copy();dl=E+1e9;ds=E+1e9
edge=[(q,BX-1) for q in range(GZ,GZ1+1)]+[(q,GX1) for q in range(GZ,GZ1+1)]+[(GZ,q) for q in range(BX,GX1+1)]+[(GZ1,q) for q in range(BX,GX1+1)]
raw=G0[:, :].astype(float)
def h_at(zq,xq): w=raw[max(0,zq-AZ-2):zq-AZ+3,xq-AX] if xq in(BX-1,GX1) else raw[zq-AZ,xq-AX-2:xq-AX+3]; return float(np.median(w))
for zq,xq in edge:
    zz=zq-1 if zq==GZ and xq>=BX else (zq+1 if zq==GZ1 and xq>=BX else zq);h=h_at(min(zz,5119),xq);d2=(z-zq)**2+(x-xq)**2+.5
    w=d2**-2;E+=w*h;den+=w
    if h<61:soft+=w;ds=np.minimum(ds,d2)
    else:dl=np.minimum(dl,d2)
E/=den;ds,dl=np.sqrt(ds),np.sqrt(dl);sea=(np.pi/2/soft)**(1/3)
nn=noise(60,11)*8+noise(26,1)*5+noise(11,2)*2
wing=np.minimum(np.minimum(z-4672+(x+1162)*.22,5084-z+(x+1162)*.1),-1055-x)   # land north and south of the hangars, joined to the shore in the west
coast=np.maximum(np.maximum(17+nn-D,np.minimum(wing,40)+nn*1.2),(ds-dl*1.25)*.6-60*(dl>70))
hill=PY+.6+2.4*noise(52,3)+1.4*noise(24,4)+3.2*np.clip(noise(40,6),0,1)
land=62.4+(np.maximum(hill,66)-62.4)*ss(coast/20)
bed=61.6+np.maximum(coast,-60)*.6+1.2*noise(12,6)
T=np.where(coast>0,land,np.maximum(bed,47))
de=np.minimum.reduce([x-BX+1,GX1-x+.0,z-GZ,GZ1-z]).clip(0)
reach=np.clip(abs(E-T)*2.0,8,8+30*ss((ds-dl+24)/40))
H=E+(T-E)*ss(de/reach)
H=PY+(H-PY)*ss((D-4)/np.clip(abs(H-PY)*1.6,8,22))      # flat apron round the fence, then ease into the land
for _ in range(2):
    p=np.pad(H,1,mode='edge');H=(4*H+p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])/8
H=np.where(box,H,N0)
# road: cut/fill with side slopes no steeper than about 1:1
rb=np.floor(RH);over=np.maximum(dr-HALF-1.2,0)
lo,hi=rb-over*1.0,rb+over*1.15
Hr=np.clip(H,lo,hi);cor=(over<16)&(np.abs(Hr-H)>=.5)|(dr<HALF+1.2)
H=np.where(F|(D<3),H,Hr);H=np.where(D<3,PY,H);H=np.where(F,PY-1,H);H=np.rint(H).astype(int)
near=dist(art&~box,5)<=4;edit=(box|(cor&~near));edit&=~(art&~box);bad=(art&cor&~box)
print('road corridor columns outside the cleared area',int((cor&~box).sum()),'touching built blocks',int(bad.sum()),[(int(a),int(b)) for a,b in zip(x[bad],z[bad])][:6])
print('closest built column to the road surface: %.0f blocks'%dr[art&~box&(x<-1200)&(z<4830)].min())
H=np.where(edit,H,N0).astype(int)
AIR,WATER,GRASS,DIRT,SAND,GRAVEL,STONE,ROAD,LINE,SLAB=range(1,11)
NAME={AIR:'air',WATER:'water',GRASS:'grass_block[snowy=false]',DIRT:'dirt',SAND:'sand',GRAVEL:'gravel',STONE:'stone',ROAD:'polished_deepslate',LINE:'yellow_concrete',SLAB:'polished_deepslate_slab[type=bottom]'}
ylo,yhi=42,128;Y=np.arange(ylo,yhi+1)[:,None,None]
beach=(H<=64)&(coast<13)&box&(D>5);wet=(H<62)&box;gv=noise(17,7)
A=np.zeros((yhi-ylo+1,NZ,NX),np.int8);top=np.where(wet|beach,np.where(gv>.3,GRAVEL,SAND),GRASS);sub=np.where(wet|beach,top,DIRT)
cliff=np.hypot(*np.gradient(H.astype(float)))>1.6
sh=(dr>HALF)&(dr<=HALF+1.2)&~F;top=np.where(sh,GRAVEL,top)
A[(Y>=H-3)&(Y<H)]=np.broadcast_to(sub,A.shape)[(Y>=H-3)&(Y<H)];b=np.broadcast_to(Y==H,A.shape);A[b]=np.broadcast_to(top,A.shape)[b]
A[Y>H]=AIR;A[(Y>H)&(Y<=62)&box]=WATER
fillc=(N0<H)&~box;deep=fillc&edit
for k in range(ylo,yhi+1):                             # embankment outside the area: solid down to the old ground
    m=deep&(k>N0-1)&(k<H-3);A[k-ylo][m]=DIRT
rr=road&edit;full=rr&(RH==rb);half=rr&(RH!=rb)
b=np.broadcast_to((Y==H)&rr,A.shape);A[b]=ROAD
dash=full&(dr<.75)&((sr%8)<4);A[np.broadcast_to((Y==H)&dash,A.shape)]=LINE;A[np.broadcast_to((Y==H+1)&half,A.shape)]=SLAB
A[:,~edit]=0
# under the airbase template: leave its own layer to the template
def rects(m):
    m=m.copy();out=[]
    for r in range(m.shape[0]):
        if not m[r].any():continue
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
    res=[];op={}
    for y in range(lo,hi+2):
        cur=set()
        if y<=hi:
            for z0 in range(0,NZ,32):
                for r,c,r2,c2 in rects(A[y-ylo,z0:z0+32]==code):cur.add((r+z0,c,r2+z0,c2))
        for k in list(op):
            v=(k[2]-k[0]+1)*(k[3]-k[1]+1)*(y-op[k]+1)
            if k not in cur or v>32768:res.append((op.pop(k),y-1,k))
        for k in cur:op.setdefault(k,y)
    return sorted(res)
cmds=[]
def step(code,lo,hi,flt):
    k=len(cmds)
    for a,b_,(r,c,r2,c2) in boxes(code,lo,hi):cmds.append(f'fill {GX+c} {a} {GZ+r} {GX+c2} {b_} {GZ+r2} minecraft:{NAME[code]} replace {flt}')
    print('  ',NAME[code],len(cmds)-k)
for y0 in range(ylo,74,4):
    for z0 in range(GZ,GZ1+1,32):cmds.append(f'fill {BX} {y0} {z0} {GX1} {y0+3} {min(GZ1,z0+31)} minecraft:stone replace #terra:junk')
for c in(DIRT,SAND,GRAVEL,GRASS,ROAD,LINE,SLAB):step(c,ylo,yhi,'#terra:old')
step(WATER,ylo,62,'#terra:old');step(AIR,63,yhi,'#terra:old')
# whole trees standing in the corridor: their logs go, leaves decay
cell=H[1::4,1::4];cb=box[1::4,1::4];bi=np.where(~cb,0,np.where(cell<61,1,np.where((cell<=63)&beach[1::4,1::4],2,3)))
for code,name in((1,'minecraft:cold_ocean'),(2,'minecraft:beach'),(3,'minecraft:plains')):
    for r,c,r2,c2 in rects(bi==code):
        xa,xb=max(BX,GX+c*4),min(GX1,GX+c2*4+3)
        for zz in range(r,r2+1,4):
            for y0 in range(40,88,8):cmds.append(f'fillbiome {xa} {y0} {GZ+zz*4} {xb} {y0+7} {min(GZ1,GZ+min(r2,zz+3)*4+3)} {name}')
TX=[36,91,146,201,255,310,365,420];MT=[(q,59) for q in TX]+[(q,158) for q in (151,189,227,265,303)]
_g=pickle.load(open(S+'sch/P.pkl','rb')).index('minecraft:grass_block')
for q,w in MT:assert A3[0,w,q]==_g and (A3[1:,w,q]<0).all(),(q,w)
post=[f'place template terra:military_airbase {XE} {PY} {ZN} clockwise_90']+[f'setblock {XE-w} {PY+1} {ZN+q} torchmaster:megatorch' for q,w in MT]
# lamps along the road
side=1
for s_ in np.arange(14,L-6,18):
    i=int(s_*2);dx,dz=cx[min(i+2,len(cx)-1)]-cx[i-2],cz[min(i+2,len(cz)-1)]-cz[i-2];q=np.hypot(dx,dz);lx,lz=int(round(cx[i]-dz/q*5.2*side)),int(round(cz[i]+dx/q*5.2*side));side=-side
    r,c=lz-GZ,lx-GX
    if edit[r,c] and not F[r,c]:
        h=H[r,c];post+=[f'setblock {lx} {h+1} {lz} minecraft:polished_deepslate_wall',f'setblock {lx} {h+2} {lz} minecraft:polished_deepslate_wall',f'setblock {lx} {h+3} {lz} minecraft:lantern']
grad=np.hypot(*np.gradient(H.astype(float)));grove=noise(30,8);used=[];plants=[];free=box&(D>7)&(dr>8)
def spot(k_,cond,gap,kinds):
    k=0
    for _ in range(k_):
        r,c=int(rng.integers(5,NZ-5)),int(rng.integers(BX-GX+4,NX-5))
        if not free[r,c] or not cond(r,c) or any((r-a)**2+(c-b)**2<gap*gap for a,b in used):continue
        if gap>2:used.append((r,c))
        plants.append(f'place feature {kinds[int(rng.integers(len(kinds)))]} {GX+c} {H[r,c]+1} {GZ+r}');k+=1
    return k
g=lambda r,c:A[H[r,c]-ylo,r,c]==GRASS and grad[r,c]<1.7
conif=lambda r,c:g(r,c) and x[r,c]+18*noise_b[r,c]<-1112
noise_b=noise(35,9)
t1=spot(5000,lambda r,c:conif(r,c) and D[r,c]>10,5,['minecraft:spruce','minecraft:spruce','minecraft:spruce','minecraft:oak'])
t2=spot(5000,lambda r,c:g(r,c) and D[r,c]>10 and grove[r,c]>.0,6,['minecraft:oak','minecraft:oak','minecraft:birch','minecraft:fancy_oak','minecraft:spruce'])
g1=spot(1500,g,0,['minecraft:patch_grass','minecraft:patch_grass','minecraft:patch_grass','minecraft:patch_large_fern','minecraft:flower_default','minecraft:patch_tall_grass'])
g2=spot(500,lambda r,c:H[r,c]<59,0,['minecraft:seagrass_mid','minecraft:seagrass_short','minecraft:kelp'])
print('trees',t1+t2,'grass patches',g1,'sea',g2)
Bz=W[ylo:131][:,sl[0],sl[1]];here={n[i] for i in np.unique(Bz[:,edit])}
nat={'minecraft:'+k for k in 'stone granite diorite andesite dirt grass_block gravel sand sandstone deepslate tuff calcite clay dripstone_block smooth_basalt coarse_dirt rooted_dirt cave_air'.split()}
nat|={k for k in here if k.endswith('_ore') or k in('create:asurine','create:limestone','create:scoria','create:veridium','create:crimsite','create:ochrum','tfmg:galena','tfmg:fireclay','tfmg:lignite','tfmg:bauxite','mekanism:block_salt','create_new_age:magnetite_block','minecraft:raw_copper_block')}
inb={n[i] for i in np.unique(Bz[:,box])}
KEEP=re.compile(r'megatorch|cable|tank|pipe|rail|chest|barrel$|vault|shaft|cog|industrial|copycat|assembler|cannon|torch|create:(?!.*_ore|asurine|limestone|scoria|veridium|crimsite|ochrum|cut_)|mekanism:(?!.*_ore|block_salt)')
junk=sorted(k for k in inb-nat-{'minecraft:lava','minecraft:air'} if not KEEP.search(k) and not re.search('leaves|log',k));old=sorted({k for k in here if not KEEP.search(k)}|{'minecraft:air','minecraft:cave_air','minecraft:water'})
print('never replaced:',sorted(k for k in here if KEEP.search(k)))
print('replaceable outside the area:',sorted({n[i] for i in np.unique(Bz[:,edit&~box])}&set(old)))
extra=['#minecraft:replaceable','#minecraft:flowers','#minecraft:leaves','minecraft:kelp','minecraft:kelp_plant']
for q in cmds:
    p=q.split();a=[int(v) for v in p[1:7]];v=np.prod([a[i+3]-a[i]+1 for i in range(3)]) if p[0]=='fill' else np.prod([((a[i+3]>>2)-(a[i]>>2)+1)*4 for i in range(3)])
    assert 0<v<=32768,(v,q)
    assert GX<=a[0]<=a[3]<=GX1 and GZ<=a[2]<=a[5]<=GZ1,q
xw=int(x[edit].min());FL=[(xw,za,GX1,min(GZ1,za+111)) for za in range(GZ,GZ1+1,112)]
fn={};al=cmds+['##POST']+plants;per=240
parts=[cmds[i:i+per] for i in range(0,len(cmds),per)]+[post]+[plants[i:i+per] for i in range(0,len(plants),per)]
fn['start']=['tellraw @a {"text":"[Airbase] Loading the area. Give it up to a minute.","color":"yellow"}']+['forceload add %d %d %d %d'%q for q in FL]+['scoreboard objectives add terra dummy','schedule function terra:wait 40t replace']
fn['wait']=['scoreboard players set miss terra 0']+[f'execute unless loaded {a} 70 {b} run scoreboard players add miss terra 1' for a in range(xw//16*16,GX1,16) for b in range(GZ//16*16,GZ1+1,16)]+['execute if score miss terra matches 1.. run schedule function terra:wait 20t replace','execute if score miss terra matches 0 run tellraw @a {"text":"[Airbase] Building. This takes about a minute.","color":"yellow"}','execute if score miss terra matches 0 run function terra:p0']
for i,p in enumerate(parts):
    fn[f'p{i}']=p+([f'schedule function terra:p{i+1} 3t replace'] if i+1<len(parts) else ['forceload remove %d %d %d %d'%q for q in FL]+['scoreboard objectives remove terra','tellraw @a {"text":"[Airbase] Done.","color":"green"}'])
z_=zipfile.ZipFile(S+'terra/airbase_terrain.zip','w',zipfile.ZIP_DEFLATED);opt=lambda v:json.dumps({'values':[{'id':k,'required':False} for k in v]})
z_.writestr('pack.mcmeta',json.dumps({'pack':{'pack_format':48,'description':'Airbase in natural terrain with a hill road'}}))
z_.writestr('data/terra/tags/block/junk.json',opt(junk));z_.writestr('data/terra/tags/block/old.json',opt(old+extra));z_.write(S+'sch/schematics/uploaded/Selion/military_airbase.nbt','data/terra/structure/military_airbase.nbt')
for k,v in fn.items():z_.writestr(f'data/terra/function/{k}.mcfunction','\n'.join(v)+'\n')
z_.close();np.savez(S+'terra/plan2.npz',H=H,edit=edit,F=F,dr=dr,box=box,RH=RH);print('commands',len(cmds),'functions',len(fn),'x',xw,GX1,'steepest','')
HH=np.where(F,PY,H);dz=abs(np.diff(HH,axis=0))[edit[1:]&edit[:-1]];dx_=abs(np.diff(HH,axis=1))[edit[:,1:]&edit[:,:-1]];print('steps over 3 blocks inside the work area:',int((dz>3).sum()+(dx_>3).sum()),'max',int(max(dz.max(),dx_.max())))
