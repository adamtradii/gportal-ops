import sys,json,zlib,glob
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
d=sys.argv[1]
for p in glob.glob(d+'/r.-3.9.mca'):
    raw=open(p,'rb').read()
    for i in range(1024):
        o=int.from_bytes(raw[4*i:4*i+3],'big')*4096
        if not o: continue
        n=int.from_bytes(raw[o:o+4],'big')
        for e in RS.read_nbt(zlib.decompress(raw[o+5:o+4+n]),('Entities',)).get('Entities',()):
            if 'glue' in e['id'] or 'contraption' in e['id'] or 'minecart' in e['id']:
                x,y,z=[float(q) for q in e['Pos']]
                if -1330<x<-1100 and 4600<z<4990: print(e['id'],[round(q,1) for q in (x,y,z)],{k:(str(v)[:160]) for k,v in e.items() if k in ('From','To','Controller','InitialOrientation','Passengers')})
