"""Load the newest world copy window into W.npy (int16 block index) + names/BE pickle. Adapted from $S/loadw.py."""
import sys,zlib,gzip,numpy as np,pickle
from concurrent.futures import ProcessPoolExecutor
S='/tmp/claude-0/s/964308353904/scratchpad/'; sys.path.insert(0,S)
from nbtlib_ import nbt
X0,X1,Z0,Z1=-1440,-929,4512,5119
Y0,Y1=0,191
def one(a):
    d,cx,cz=a
    try: b=open(f'{d}/r.{cx>>5}.{cz>>5}.mca','rb')
    except FileNotFoundError: return cx,cz,None
    i=4*((cx&31)+(cz&31)*32); b.seek(i); o=int.from_bytes(b.read(3),'big')*4096
    if not o:return cx,cz,None
    b.seek(o); n=int.from_bytes(b.read(4),'big'); c=b.read(1)[0]; raw=b.read(n-1)
    if c==4: return cx,cz,'lz4'
    ch=nbt(zlib.decompress(raw) if c==2 else gzip.decompress(raw) if c==1 else raw)
    out={}
    for s in ch['sections']:
        if 'block_states' not in s: continue
        bs=s['block_states'];pal=[p['Name'] for p in bs['palette']];da=bs.get('data')
        if da is None: ids=np.zeros(4096,np.int32)
        else:
            bits=max(4,(len(pal)-1).bit_length());per=64//bits
            w=np.array(da,np.uint64); ids=np.stack([(w>>np.uint64(k*bits))&np.uint64((1<<bits)-1) for k in range(per)],1).reshape(-1)[:4096].astype(np.int32)
        out[s['Y']]=(pal,ids.reshape(16,16,16))
    be=[(e['id'],e['x'],e['y'],e['z']) for e in ch.get('block_entities',[])]
    return cx,cz,(out,be,ch.get('Status'),ch.get('LastUpdate'),ch.get('InhabitedTime'))
def load(d):
    names=['minecraft:air'];ix={'minecraft:air':0}
    W=np.zeros((Y1-Y0+1,Z1-Z0+1,X1-X0+1),np.int16);BE=[];miss=[];meta={}
    jobs=[(d,cx,cz) for cx in range(X0>>4,(X1>>4)+1) for cz in range(Z0>>4,(Z1>>4)+1)]
    with ProcessPoolExecutor(3) as p:
        for cx,cz,r in p.map(one,jobs,chunksize=8):
            if r is None or isinstance(r,str): miss.append((cx,cz,r));continue
            o,be,st,lu,it=r;BE+=be;meta[(cx,cz)]=(st,lu,it)
            for Y,(pal,ids) in o.items():
                if not Y0<=Y*16<=Y1:continue
                m=[]
                for n in pal:
                    if n not in ix: ix[n]=len(names);names.append(n)
                    m.append(ix[n])
                x=cx*16-X0;z=cz*16-Z0;W[Y*16-Y0:Y*16-Y0+16,z:z+16,x:x+16]=np.array(m,np.int16)[ids]
    return W,names,BE,miss,meta
if __name__=='__main__':
    W,n,BE,miss,meta=load(sys.argv[1]); print(W.shape,W.dtype,len(n),'names; missing chunks',len(miss),miss[:6]); np.save(sys.argv[2]+'.npy',W); pickle.dump((n,BE,meta),open(sys.argv[2]+'.pkl','wb'))
