from design import *
from optA import gate
P=gate()+[(-1143,4812),(-1145,4796),(-1149,4774),(-1152,4752),(-1157,4738),(-1165,4728),(-1175,4719),(-1184,4710),(-1193,4703)]+\
  [(-1200,4701.5)]+arc(-1206,4716,14.5,90,180)+[(-1220.5,4724),(-1218,4738),(-1213,4752),(-1211,4766),(-1212,4780),(-1216,4794),(-1221,4809)]
S_=dict(name='S shelf loop',P=P,profile='linear')
if __name__=='__main__':
    r=along(S_,10,101.0); print(report(r)); print(r['open_pits_inside_side_slope_reach'])
