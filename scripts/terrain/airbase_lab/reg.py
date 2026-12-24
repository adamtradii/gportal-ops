"""Region reader with full block states (name + properties) and biomes -> dense int arrays.  y range selectable."""
import os, struct, zlib, gzip
import numpy as np
def nbt(b):
    p=0
    def r(n):
        nonlocal p; v=b[p:p+n]; p+=n; return v
    def u(f): return struct.unpack('>'+f,r(struct.calcsize(f)))[0]
    def s(): return r(u('H')).decode('utf8','replace')
    def tg(k):
        if k==1: return u('b')
        if k==2: return u('h')
        if k==3: return u('i')
        if k==4: return u('q')
        if k==5: return u('f')
        if k==6: return u('d')
        if k==7: return r(u('i'))
        if k==8: return s()
        if k==9:
            e=u('b'); n=u('i'); return [tg(e) for _ in range(n)]
        if k==10:
            o={}
            while True:
                e=u('b')
                if e==0: return o
                nm=s(); o[nm]=tg(e)
        if k==11: n=u('i'); return struct.unpack('>%di'%n,r(4*n))
        if k==12: n=u('i'); return np.frombuffer(r(8*n),'>u8').astype(np.uint64)
    k=u('b'); s(); return tg(k)
_c={}
def chunk(d,cx,cz):
    fp='%s/r.%d.%d.mca'%(d,cx>>5,cz>>5)
    if not os.path.exists(fp): return None
    with open(fp,'rb') as f:
        f.seek(4*((cx&31)+(cz&31)*32)); off=int.from_bytes(f.read(3),'big')*4096
        if not off: return None
        f.seek(off); n=int.from_bytes(f.read(4),'big'); c=f.read(1)[0]; raw=f.read(n-1)
    raw=zlib.decompress(raw) if c==2 else gzip.decompress(raw) if c==1 else raw
    return nbt(raw)
def unpack(data,bits,n):
    per=64//bits; w=np.asarray(data,np.uint64)
    ids=np.stack([(w>>np.uint64(k*bits))&np.uint64((1<<bits)-1) for k in range(per)],1).reshape(-1)[:n]
    return ids.astype(np.int32)
def sname(q,props=True):
    n=q['Name']; p=q.get('Properties')
    if props and p: n+='['+','.join('%s=%s'%(k,p[k]) for k in sorted(p))+']'
    return n
def load(d,x0,x1,z0,z1,y0=0,y1=191,props=True,biomes=False):
    names=['minecraft:air']; ix={'minecraft:air':0}; bn=[]; bx={}
    W=np.zeros((y1-y0+1,z1-z0+1,x1-x0+1),np.int32)
    B=np.full((((y1-y0+1)+3)//4,z1-z0+1,x1-x0+1),-1,np.int16) if biomes else None
    for cx in range(x0>>4,(x1>>4)+1):
        for cz in range(z0>>4,(z1>>4)+1):
            t=chunk(d,cx,cz)
            if t is None: continue
            ax,ax2=max(cx*16,x0),min(cx*16+16,x1+1); az,az2=max(cz*16,z0),min(cz*16+16,z1+1)
            for s in t.get('sections',[]):
                sy=s['Y']*16
                if sy+15<y0 or sy>y1: continue
                bs=s.get('block_states')
                ya,yb=max(sy,y0),min(sy+16,y1+1)
                if bs:
                    pal=[]
                    for q in bs['palette']:
                        nm=sname(q,props)
                        if nm not in ix: ix[nm]=len(names); names.append(nm)
                        pal.append(ix[nm])
                    pal=np.array(pal,np.int32); da=bs.get('data')
                    ids=np.zeros(4096,np.int32) if da is None else unpack(da,max(4,(len(pal)-1).bit_length()),4096)
                    a=pal[ids].reshape(16,16,16)
                    W[ya-y0:yb-y0,az-z0:az2-z0,ax-x0:ax2-x0]=a[ya-sy:yb-sy,az-cz*16:az2-cz*16,ax-cx*16:ax2-cx*16]
                if biomes and s.get('biomes'):
                    pal=[]
                    for q in s['biomes']['palette']:
                        if q not in bx: bx[q]=len(bn); bn.append(q)
                        pal.append(bx[q])
                    pal=np.array(pal,np.int32); da=s['biomes'].get('data')
                    ids=np.zeros(64,np.int32) if da is None else unpack(da,max(1,(len(pal)-1).bit_length()),64)
                    a=pal[ids].reshape(4,4,4)
                    for q in range(4):
                        yy=sy+4*q
                        if yy<y0 or yy>y1: continue
                        e=np.repeat(np.repeat(a[q],4,0),4,1)
                        B[(yy-y0)//4,az-z0:az2-z0,ax-x0:ax2-x0]=e[az-cz*16:az2-cz*16,ax-cx*16:ax2-cx*16]
    return (W,names,B,bn) if biomes else (W,names)
