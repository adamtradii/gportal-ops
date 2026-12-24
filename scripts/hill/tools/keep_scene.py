"""keep_scene.py <region dir> <out.pkl> : builds the plan on a world and keeps the finished scene for many pictures"""
import sys, pickle
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build'); sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/v2')
from design import *
d = Design(S + 'base/joint/plan_phase1.json', sys.argv[1]).build(); s = d.v.sc
pickle.dump((s.x0, s.y0, s.z0, s.ids, list(s.states), None), open(sys.argv[2], 'wb'), protocol=4)
print(s.ids.shape, len(s.states))
