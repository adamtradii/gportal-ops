#!/usr/bin/env python3
"""plancells.py: the columns of every street, path and way of the current plan, drawn by the plan's own tool (joint/planlib.py: corners are filled for trucks) -> plancells.pkl {id: (phase, kind, x, z, height of the feet)}"""
import json, os, pickle, sys
S = '/tmp/claude-0/s/964308353904/scratchpad'; H = os.path.dirname(os.path.abspath(__file__)); J = S + '/base/joint'; plan = sys.argv[1] if len(sys.argv) > 1 else S + '/base/phases/plan.json'
os.chdir(J); sys.dont_write_bytecode = True; sys.path.insert(0, J); os.environ.setdefault('JOINT_GROUND', 'plan_work/g_run8')
import ground as G, planlib as L                                                                          # noqa: E402
P = json.load(open(plan)); G.load(); pl, _ = L.load(P); el = {q.id: q for q in L.elements(pl)}; out = {}
for e in pl['surface']:
    if e['kind'] in ('fence', 'terrain', 'pad'): continue
    x, z, y = L.surface_cells(e); out[e['id']] = (e.get('phase', 1), e['kind'], x.tolist(), z.tolist(), [v / 2. for v in e['_h2'].tolist()], e.get('y') == 'ground')
for w in P['ways']:
    if w['kind'] not in ('vehicle', 'walk', 'ramp'): continue
    x, z, h = el[w['id']].cols; out[w['id']] = (w.get('phase', 1), w['kind'], [int(v) for v in x], [int(v) for v in z], [int(v) / 2. for v in h], False)
pickle.dump(out, open(H + '/plancells.pkl', 'wb')); print('%d streets and ways: %s' % (len(out), {k: len(v[2]) for k, v in out.items()}))
