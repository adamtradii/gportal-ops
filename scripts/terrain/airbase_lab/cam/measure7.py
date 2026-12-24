"""python3 measure7.py <tag> [plan dir]    numbers for the looks findings: straight sand|gravel edges, straight grass colour lines, coast mix, tree cover in the lane, floating bits"""
import sys,collections
from cam import *
tag=sys.argv[1]; P=np.load(sys.argv[2]+'/plan2.npz')
W,n,B,bn,_=world(tag); W=np.asarray(W); B=np.asarray(B)
solid=~lutb(n,lambda q: is_air(q) or is_water(q) or is_plant(q) or is_leaf(q) or is_log(q))[W]
G=W.shape[0]-1-np.argmax(solid[::-1],0)+Y0
E=np.zeros(G.shape,bool); sl=(slice(4570-Z0,4570-Z0+535),slice(-1232-X0,-1232-X0+295)); E[sl]=P['edit']&~P['F']&~P['road']
b=[base(q).split(':')[1] for q in n]; T=np.take_along_axis(W,(G-Y0)[None],0)[0]
cls=np.array([1 if q=='sand' else 2 if q=='gravel' else 3 if q in('grass_block','dirt') else 4 for q in b])[T]
def runs(D_):
    r=[]
    for k in range(D_.shape[0]):
        i=0;q=D_[k]
        while i<len(q):
            if q[i]:
                j=i
                while j+1<len(q) and q[j+1]: j+=1
                r.append((j-i+1,k,i)); i=j+1
            else: i+=1
    return r
r=[]
for ax in (0,1):
    c=cls if ax==0 else cls.T; m=E if ax==0 else E.T; g=G if ax==0 else G.T
    r+=runs((c[1:]!=c[:-1])&m[1:]&m[:-1]&(np.maximum(c[1:],c[:-1])<=2)&(np.minimum(g[1:],g[:-1])>=52))
L_=np.array([q[0] for q in r]); print('sand|gravel edges (y>=52): longest straight',sorted(L_)[::-1][:8],'share of length in runs of 6+: %.0f %%'%(100*L_[L_>=6].sum()/L_.sum()))
a=B[(68-Y0)//4]; col=np.array([pic4.grass(q) for q in bn]); dc=lambda p,q: np.abs(col[p]-col[q]).sum(-1); out=[]
for ax in (1,0):
    A=a if ax==1 else a.T; g=G if ax==1 else G.T; d=(dc(A[:,1:],A[:,:-1])>25)&(np.minimum(g[:,1:],g[:,:-1])>=62)
    for l,k,i in runs(d.T): out.append((l,'x' if ax==1 else 'z',k+(X0 if ax==1 else Z0),i+(Z0 if ax==1 else X0)))
print('longest straight visible grass colour lines:',sorted(out,reverse=True)[:6])
sea=G<62; nb=np.zeros(G.shape,bool); nb[1:]|=sea[:-1]; nb[:-1]|=sea[1:]; nb[:,1:]|=sea[:,:-1]; nb[:,:-1]|=sea[:,1:]
s=~sea&nb&E; c=collections.Counter(cls[s].tolist()); t=int(s.sum()); print('new coast: %d shore columns,'%t,{k:'%d %%'%(100*c.get(v,0)/t) for k,v in (('sand',1),('gravel',2),('grass',3),('stone',4))})
w=0
for z in range(4600,5060):
    x=-968
    while G[z-Z0,x-X0]>=62: x+=1
    w+=cls[z-Z0,x-1-X0]<=2
print('east side: rows with beach %d of 460'%w)
tr=lutb(n,lambda q: is_leaf(q) or is_log(q))[W].any(0).astype(float)
q=sorted((tr[z-Z0:z-Z0+59,x-X0:x-X0+8].mean(),x,z) for x in range(-1160,-1077) for z in range(4668,4675)); print('lowest tree cover in an 8 x 59 window of the new wood: %.0f %% at x %d'%(100*q[0][0],q[0][1]))
if tag.startswith('l') or True:                                  # floating bits: components that do not reach the ground
    so=~lutb(n,lambda q: is_air(q) or is_water(q) or is_plant(q))[W]; re_=np.zeros_like(so); re_[0]=so[0]
    while True:
        k=re_.sum()
        for ax in range(3):
            R=np.moveaxis(re_,ax,0); S_=np.moveaxis(so,ax,0)
            for i in range(1,R.shape[0]): R[i]|=R[i-1]&S_[i]
            for i in range(R.shape[0]-2,-1,-1): R[i]|=R[i+1]&S_[i]
        if re_.sum()==k: break
    fl=so&~re_; fl[:60-Y0]=False; yy,zz,xx=np.nonzero(fl); inm=(xx+X0>=-1168)&(xx+X0<=-938)&(zz+Z0>=4570)&(zz+Z0<=5104)
    pts=set(zip(yy[inm].tolist(),zz[inm].tolist(),xx[inm].tolist())); comp=[]
    while pts:
        p=pts.pop(); st=[p]; cc=[p]
        while st:
            y,z,x=st.pop()
            for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                e=(y+d[0],z+d[1],x+d[2])
                if e in pts: pts.remove(e); st.append(e); cc.append(e)
        comp.append(cc)
    comp.sort(key=len,reverse=True); print('floating pieces at x -1168..-938, y >= 60: %d'%len(comp))
    for cc in comp[:14]:
        y,z,x=np.array(cc).T; print('   %d cells x %d..%d y %d..%d z %d..%d %s'%(len(cc),x.min()+X0,x.max()+X0,y.min()+Y0,y.max()+Y0,z.min()+Z0,z.max()+Z0,dict(collections.Counter(base(n[W[p]]).split(':')[1] for p in cc).most_common(3))))
