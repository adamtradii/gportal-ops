#!/usr/bin/env python3
"""remake.py <world folder> [out folder]: makes the pack again on another before world (the final airbase result), replays it, and says what is different from the proven pack in out/.
The world folder holds region/ and entities/. Nothing is overwritten in out/."""
import json, os, subprocess, sys
import numpy as np
S = '/tmp/claude-0/s/964308353904/scratchpad/'; H = os.path.dirname(os.path.abspath(__file__))
w = sys.argv[1].rstrip('/'); out = sys.argv[2] if len(sys.argv) > 2 else H + '/out_final'
r = subprocess.run([sys.executable, H + '/hill.py', '--plan', S + 'base/joint/plan_phase1.json', '--before', w + '/region', '--out', out], capture_output=True, text=True); print(r.stdout[-6000:], r.stderr[-2000:])
if r.returncode: sys.exit('hill.py failed: %d' % r.returncode)
a, b = np.load(H + '/out/target.npz'), np.load(out + '/target.npz'); sa, sb = [json.loads(bytes(q['states']).decode()) for q in (a, b)]; assert (a['origin'] == b['origin']).all() and a['T'].shape == b['T'].shape
ix = {q: i for i, q in enumerate(sb)}; A = np.array([ix.get(q, -1) for q in sa])[a['T']]; d = A != b['T']; o = [int(q) for q in b['origin']]; mk = a['changed'] | b['changed']
c = {}
for y, z, x in np.argwhere(d & mk).tolist(): c.setdefault((sa[a['T'][y, z, x]].split('[')[0], sb[b['T'][y, z, x]].split('[')[0]), []).append((x + o[0], y + o[1], z + o[2]))
print('finished worlds: %d cells differ, %d of them in the work of one of the two packs' % (d.sum(), (d & mk).sum()))
for k, q in sorted(c.items(), key=lambda q: -len(q[1]))[:25]: print('%6d  %s -> %s   e.g. %s' % (len(q), k[0], k[1], q[:3]))
ra, rb = json.load(open(H + '/out/report.json')), json.load(open(out + '/report.json')); print('changed cells: %d -> %d; pack %s -> %s; replay %s; checks %s' % (ra['changed_cells'], rb['changed_cells'], ra['version'], rb['version'], rb.get('replay'), rb['checks']))
print('entities in the work boxes:', rb['entities_in_the_area'])
