"""The route options (control points + profiles). Run: python3 options.py  -> prints the numbers; build.py writes routes.json / routes.png."""
from design import *
R_GATE=16; GC=(-1127,4826.5)                       # gate bend: centre-line radius 16 round this point, started 10 blocks inside the gate
def gate():
    a=R_GATE*math.tan(math.radians(11.25))
    return [(GC[0]+4,GC[1]+R_GATE)]+arc(GC[0],GC[1],R_GATE,-90,-180)+[(GC[0]-R_GATE,GC[1]-2*a)]
TOP=[(-1209,4766),(-1208.5,4779),(-1212.5,4792),(-1218,4802),(-1221,4812)]      # last leg east of the pit, ending beside the east front
def prof(L,y1=101.0,start=24.0,knots=()):
    return [[0,69.0],[start,69.0]]+[list(k) for k in knots]+[[round(L-10,1),y1],[round(L,1),y1]]
def mk(name,P,knots=(),y1=101.0,start=24.0):
    L=sample(P)[3]; return dict(name=name,P=[[round(float(a),1),round(float(b),1)] for a,b in P],profile=prof(L,y1,start,knots))
BASE=dict(name='baseline',P=[(-1133,4843),(-1141,4843),(-1150,4838),(-1155,4827),(-1157,4808),(-1157,4774),(-1160,4759),(-1171,4750),(-1186,4748),(-1200,4752),(-1209,4760),(-1213,4770),(-1213,4783)],profile='linear')
LOW=[(-1143,4812),(-1145,4796),(-1149,4774),(-1152,4752)]
S_P=gate()+LOW+[(-1157,4738),(-1165,4729),(-1175,4720),(-1184,4712),(-1192,4706.5),(-1198,4705)]+arc(-1203,4720,15,90,180)+[(-1218,4727),(-1217,4739),(-1213,4753)]+TOP
A_P=gate()+LOW[:3]+[(-1153,4750),(-1153,4728)]+arc(-1173,4720,20,0,180)+[(-1193,4728),(-1200,4750)]+TOP
OPT=[mk('north-shoulder',S_P),mk('nose-loop',A_P),BASE]
if __name__=='__main__':
    import sys
    for o in OPT:
        if len(sys.argv)>1 and sys.argv[1] not in o['name']: continue
        r=along(o,10,o.get('y_end')) if len(sys.argv)>2 else evaluate(o,site,o.get('y_end'))
        print(report(r)); print('  pits in reach:',r['open_pits_inside_side_slope_reach']['columns'],r['open_pits_inside_side_slope_reach']['box'],' footprint',r.get('closest_airbase_footprint_outside_gate'),' end',r['end_point'],'\n')
