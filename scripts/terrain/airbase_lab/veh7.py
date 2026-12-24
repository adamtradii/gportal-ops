#!/usr/bin/env python3
"""The owner's assembled vehicles (Sable sub-levels) before and after a run: place, turn, blocks.   python3 veh7.py <sublevels dir before> <sublevels dir after>"""
import sys,os,glob,struct,gzip,zlib,collections,json
import numpy as np
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/terra'); from world_array import nbt
def read(d):
    out={}
    for f in sorted(glob.glob(d+'/**/*.slvls',recursive=True)):
        b=open(f,'rb').read()
        if not any(b): continue
        for v in struct.unpack_from('>1024I',b.ljust(4096,b'\0')):
            if not v: continue
            at=v>>8; g=b.find(b'\x1f\x8b\x08',at*4096,at*4096+64)
            if g<0: print('unreadable record',f,at); continue
            t=nbt(zlib.decompressobj(31).decompress(b[g:]))
            if 'plot' not in t: continue
            c=collections.Counter()
            def pal(x):
                if isinstance(x,dict):
                    bs=x.get('block_states')
                    if isinstance(bs,dict) and 'palette' in bs:
                        P=[q['Name']+json.dumps(q.get('Properties',{}),sort_keys=True) for q in bs['palette']]
                        if 'data' in bs and len(P)>1:
                            bits=max(4,(len(P)-1).bit_length()); per=64//bits; w=np.array(bs['data'],np.uint64)
                            ids=np.stack([(w>>np.uint64(k*bits))&np.uint64((1<<bits)-1) for k in range(per)],1).reshape(-1)[:4096]
                            for i,n in zip(*np.unique(ids,return_counts=True)): c[P[int(i)]]+=int(n)
                        else: c[P[0]]+=4096
                    for q in x.values(): pal(q)
                elif isinstance(x,list):
                    for q in x: pal(q)
            pal(t)
            for k in list(c):
                if k.startswith('minecraft:air'): del c[k]
            p=t.get('pose') or {}; out[str(t.get('uuid') or t.get('UUID') or t.get('id') or len(out))]={'pos':p.get('position'),'turn':p.get('orientation'),'bounds':t.get('world_bounds'),'blocks':c}
    return out
A,B=read(sys.argv[1]),read(sys.argv[2]); print('vehicles before %d, after %d'%(len(A),len(B))); bad=len(A)!=len(B)
key=lambda v:(round(v['pos']['x']),round(v['pos']['z']))
used=set()
for i,a in A.items():
    j=min((k for k in B if k not in used),key=lambda k:(a['pos']['x']-B[k]['pos']['x'])**2+(a['pos']['z']-B[k]['pos']['z'])**2,default=None)
    if j is None: print('GONE',a['pos']); bad=True; continue
    used.add(j); b=B[j]; d=[b['pos'][q]-a['pos'][q] for q in 'xyz']; same=a['blocks']==b['blocks']; far=max(map(abs,d)); bad|=not same or far>.5
    print('vehicle at %.2f %.2f %.2f: moved %.3f %.3f %.3f; blocks %d -> %d, %s; turn %s -> %s'%(*(a['pos'][q] for q in 'xyz'),*d,sum(a['blocks'].values()),sum(b['blocks'].values()),'identical' if same else 'DIFFERENT '+str((a['blocks']-b['blocks'])+(b['blocks']-a['blocks']))[:300],
        {k:round(v,3) for k,v in (a['turn'] or {}).items()},{k:round(v,3) for k,v in (b['turn'] or {}).items()}))
print('RESULT vehicles:','CHANGED' if bad else 'untouched'); sys.exit(bad)
