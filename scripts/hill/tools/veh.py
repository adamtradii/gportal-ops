"""where may the middle of a parked vehicle (12 x 7 body, any direction, bottom on the floor) not be when the work runs: new solid blocks would come into its space"""
import sys,json
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
f=sys.argv[1] if len(sys.argv)>1 else 'out'
t=np.load(f+'/target.npz'); st=json.loads(bytes(t['states']).decode()); o=[int(q) for q in t['origin']]; T=t['T']; ch=t['changed']
r=json.load(open(f+'/report.json')); b=R.load_world(r['before'],o[0],o[0]+T.shape[2]-1,o[1],o[1]+T.shape[0]-1,o[2],o[2]+T.shape[1]-1)
soft=(C_AIR,C_WATER,C_LAVA,C_PLANT,C_OTHERFLUID)
sT=~np.isin(np.array([klass(q) for q in st])[T],soft); sB=~np.isin(np.array([klass(q) for q in b.states])[b.ids],soft)
new=(sT&~sB)[69-o[1]:76-o[1]].any(0)                       # a solid block that was not there, in the height of a vehicle
free0=(~sB[69-o[1]:74-o[1]]).all(0)                        # places where a vehicle can stand today
rad=7.0; k=int(rad); bad=np.zeros_like(new)
for dz in range(-k-1,k+2):
    for dx in range(-k-1,k+2):
        if math.hypot(max(0,abs(dx)-.5),max(0,abs(dz)-.5))<=rad: bad|=sh(new[None],0,dz,dx)[0]
# only where a vehicle fits today: its middle has at least 3 free columns round it
fit=free0.copy()
for dz in range(-3,4):
    for dx in range(-3,4): fit&=sh(free0[None],0,dz,dx)[0]
z0,x0=o[2],o[0]
print('columns where a vehicle could stand today inside x -1310..-1141:',int(fit.sum()),'; of them new blocks would come within 7 blocks:',int((fit&bad).sum()))
for z in range(4690,4925,3):
    row=''.join(('X' if bad[z-z0,x-x0] else 'o') if fit[z-z0,x-x0] else ('+' if new[z-z0,x-x0] else '.') for x in range(-1306,-1140,2))
    if 'X' in row or 'o' in row: print(z,row)
np.savez('tmp/veh.npz',bad=bad&fit,fit=fit)
