import sys,time; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/road')
from route_tools import *
t0=time.time(); site=load_site(); print('site loaded %.1fs'%(time.time()-t0))
base=dict(name='baseline (lead)',P=[(-1133,4843),(-1141,4843),(-1150,4838),(-1155,4827),(-1157,4808),(-1157,4774),(-1160,4759),(-1171,4750),(-1186,4748),(-1200,4752),(-1209,4760),(-1213,4770),(-1213,4783)],profile='linear')
t0=time.time(); r=evaluate(base,site); print('eval %.1fs'%(time.time()-t0)); print(report(r))
