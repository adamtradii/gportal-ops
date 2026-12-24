import sys, pickle
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build/tmp'); sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/v2')
import predworld
from design import *
d = Design(S + 'base/joint/plan_phase1.json', S + 'live/now0422/region').build(); s = d.v.sc
pickle.dump((s.x0, s.y0, s.z0, s.ids, list(s.states), None), open(S + 'base/build/tmp/scene_p.pkl', 'wb'), protocol=4); print(s.ids.shape, len(s.states), d.notes[-12:])
