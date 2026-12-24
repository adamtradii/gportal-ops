"""List entities of the newest copy in the road region (read-only)."""
import sys,zlib,gzip,collections; S='/tmp/claude-0/s/964308353904/scratchpad/'; sys.path.insert(0,S)
from nbtlib_ import nbt
def ents(path):
    b=open(path,'rb').read(); out=[]
    for i in range(1024):
        o=int.from_bytes(b[i*4:i*4+3],'big')*4096
        if not o: continue
        n=int.from_bytes(b[o:o+4],'big'); c=b[o+4]
        raw=b[o+5:o+4+n]
        try: e=nbt(zlib.decompress(raw) if c==2 else gzip.decompress(raw) if c==1 else raw)
        except Exception as ex: print('skip chunk',i,repr(ex)[:60]); continue
        out+=e.get('Entities',[])
    return out
if __name__=='__main__':
    xa,xb,za,zb=-1320,-1120,4680,4920
    allc=collections.Counter(); sel=[]
    for r in('r.-3.9','r.-3.8','r.-2.9'):
        for q in ents(S+f'fresh/entities/{r}.mca'):
            x,y,z=q['Pos']
            if xa<=x<=xb and za<=z<=zb: allc[q['id']]+=1; sel.append(q)
    print(allc.most_common())
    import pickle; pickle.dump([(q['id'],tuple(q['Pos']),{k:(v if len(str(v))<300 else '..') for k,v in q.items() if k in('Item','Contraption','Tags','CustomName','Passengers','Motion','Rotation')}) for q in sel],open(S+'road/ents.pkl','wb'))
    for q in sorted(sel,key=lambda q:(q['id'],q['Pos'][0],q['Pos'][2])):
        if q['id'] in('minecraft:item',) : continue
        mob=q['id'].split(':')[0]=='minecraft' and 'Health' in q and q['id'] not in('minecraft:armor_stand',)
        if mob and q['Pos'][1]<60: continue
        print(q['id'],[round(v,1) for v in q['Pos']],str(q.get('CustomName',''))[:40], ('item '+str(q.get('Item'))[:80]) if 'Item' in q else '')
