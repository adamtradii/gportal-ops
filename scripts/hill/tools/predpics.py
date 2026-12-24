import sys
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build/tmp')
import predworld
from design import *; import persp
d=Design(S+'base/joint/plan_phase1.json',S+'live/now0422/region').build(); s=d.v.sc; O=S+'base/build/tmp/'; c=s.crop(-1310,-1125,58,130,4660,4930)
V={'r1':((-1138.5,70.7,4790),(-1163,76.6,4785.8),78),'r2':((-1145,73,4851),(-1160,68,4870),85),'r3':((-1150,73,4884),(-1185,69,4871),80),'r4':((-1170,70.5,4866),(-1150,69,4872),85),'r5':((-1140,75,4812),(-1160,69,4822),80)}
for k in sys.argv[1:]: e,l,f=V[k]; persp.shot(c,O+k+'.png',eye=e,look=l,fov=f,far=300)
if 'iso' in sys.argv: pass
R.picture(s.crop(-1185,-1130,60,100,4795,4890),O+'r6.png',yaw=325,pitch=35,size=(1700,1200),detail=4,light='day')
