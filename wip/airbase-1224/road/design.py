import sys,json; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/road')
from route_tools import *
site=load_site()
def along(route,every=10,y1=None):
    r=evaluate(route,site,y1); A=r['_arrays']; g=site['g']; t,cx,cz,prof=A['t'],A['cx'],A['cz'],A['prof']
    print('  dist     x      z   road  ground(L/C/R)  cut(+)/fill(-)  R')
    for i in range(0,len(t),int(every/0.5)):
        j0=max(i-2,0); j1=min(i+2,len(t)-1); dx,dz=cx[j1]-cx[j0],cz[j1]-cz[j0]; q=np.hypot(dx,dz) or 1
        nx,nz=dz/q,-dx/q                       # right-hand normal (heading (dx,dz); z grows south)
        def gh(off):
            x=int(round(cx[i]+nx*off)); z=int(round(cz[i]+nz*off)); return site['base'][z-g.z0,x-g.x0]
        l,c,rr=gh(-3.6),gh(0),gh(3.6)
        print('  %5.0f %6.0f %6.0f  %5.1f  %3.0f/%3.0f/%3.0f   %+5.1f   %5.0f %s'%(t[i],cx[i],cz[i],prof[i],l,c,rr,c-prof[i],min(A['R'][i],999),'' if cx[i]<BOX_X else 'box'))
    return r
if __name__=='__main__':
    pass
