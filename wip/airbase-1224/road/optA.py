from design import *
def gate(R=16,cx=-1127,cz=4826.5):
    a=R*math.tan(math.radians(11.25))
    return [(cx+2*a+4,cz+R),(cx+2*a,cz+R)]+arc(cx,cz,R,-90,-180)+[(cx-R,cz-2*a)]
def loop(cx,cz,R,a0=0,a1=180):
    return arc(cx,cz,R,a0,a1)
if __name__=='__main__':
    import sys
    zc=float(sys.argv[1]) if len(sys.argv)>1 else 4724; R=float(sys.argv[2]) if len(sys.argv)>2 else 20
    xl=-1153; 
    A=dict(name='A north loop zc=%d R=%d'%(zc,R),P=gate()+[(-1143,4812),(-1146,4795),(-1151,4772),(xl,zc+28),(xl,zc+8)]
       +loop(xl-R,zc,R)+[(xl-2*R,zc+8),(-1203,4757),(-1211,4778),(-1217,4795),(-1221,4809)],profile='linear')
    r=along(A,10,101.0); print(report(r)); print(r['open_pits_inside_side_slope_reach'])
