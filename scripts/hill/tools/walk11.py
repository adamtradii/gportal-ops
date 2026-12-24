import sys; sys.dont_write_bytecode=True; HP='/tmp/claude-0/s/964308353904/scratchpad/wf/evening/hill-place/'; ME='/tmp/claude-0/s/964308353904/scratchpad/base/build/tmp/hp/'; sys.path.insert(0,HP)
import base; base.D=ME
from walk import *
box=(-1310,-1120,60,112,4650,4930)
for k in('bp','np'):
    w=W(k); D=walk(w,(-1220,69,4685),box,maxdrop=3.0); xs=[a[0]+box[0] for a in D]; zs=[a[1]+box[4] for a in D]; hs=[a[2] for a in D]
    print(k,'from the cutting north of tunnel 1 one can walk to',len(D),'places, x %d..%d z %d..%d y %.0f..%.0f'%(min(xs),max(xs),min(zs),max(zs),min(hs),max(hs)))
    print('   through the small door into the hall (-1218 69 4696):',any(a[0]+box[0]==-1218 and a[1]+box[4]==4696 for a in D),' foot of the ladder (-1218 69 4679):',any(a[0]+box[0]==-1218 and a[1]+box[4]==4679 for a in D))
    E=walk(w,(-1218,75,4678),box,maxdrop=3.0); print('   from the top of the ladder (-1218 75 4678) one can walk to',len(E),'places, x %d..%d z %d..%d'%(min(a[0] for a in E)+box[0],max(a[0] for a in E)+box[0],min(a[1] for a in E)+box[4],max(a[1] for a in E)+box[4]))
