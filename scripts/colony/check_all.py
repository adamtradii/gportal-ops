#!/usr/bin/env python3
"""check_all.py <huts.json> [dir]: dumps every box of the chain from the running lab and compares it with its file; then the colony's own record (level, corners, racks, beds) with the file"""
import json, os, subprocess, sys, time, collections
import bpr, geom, compare
H = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[2] if len(sys.argv) > 2 else H + '/dumps'; os.makedirs(D, exist_ok=True); J = json.load(open(sys.argv[1])); B = J['buildings']; R = os.environ.get('PACK', H + '/pack2/US Military Base')
cmds = ['lab dump %d %d %d %d %d %d %s/%s.json' % (*b['box'], D, b['id']) for b in B] + ['lab list %s/colony.json' % D]
for b in B:
    p = '%s/%s.json' % (D, b['id']);  os.path.exists(p) and os.remove(p)
os.path.exists(D + '/colony.json') and os.remove(D + '/colony.json')
subprocess.run([H + '/lab.sh', 'cmd'] + cmds, check=True)
for _ in range(120):
    if os.path.exists(D + '/colony.json'): break
    time.sleep(0.5)
time.sleep(1); col = json.load(open(D + '/colony.json')); by = {q['pos']: q for c in col for q in c['buildings']}; tot = collections.Counter(); bad = 0
for b in B:
    bp, box, c, wrong = compare.compare(R, b['path'], tuple(b['hut']), b['turn'], '%s/%s.json' % (D, b['id'])); assert list(box) == list(b['box']), (box, b['box'])
    q = by.get('%d %d %d' % tuple(b['hut'])); racks = sum(1 for t in bp.te if t.get('id') == 'minecolonies:rack'); beds = sum(1 for t in bp.te if t.get('id') == 'minecraft:bed')
    rec = 'NOT REGISTERED' if not q else 'L%d/%d built %s racks %d (file %d+1) %s' % (q['level'], q['max'], q['built'], q['racks'], racks, q['rot'])
    ok = q and q['level'] == b['level'] and q['built'] and q['racks'] == racks + 1 and q['corner_a'] == '%d %d %d' % tuple(b['box'][:3]) and q['corner_b'] == '%d %d %d' % tuple(b['box'][3:])
    n = c['cells']; w = c['WRONG']; tot.update(c); bad += (not ok) + (w > 0)
    print('%-24s %-40s %-4s cells %6d equal %6d state %3d wrong %3d | %s %s' % (b['name'][:24], b['path'], b['turn'], n, c['equal'] + c['grass/dirt'], c['state'], w, rec, 'OK' if ok else '<<<'))
    for k, m in collections.Counter((x[2], str(x[3]) if x[0] == 'WRONG' else 'state ' + ','.join('%s %s->%s' % (a, *v) for a, v in x[3].items())) for x in wrong).most_common(6): print('       ', m, k)
print('all together', dict(tot)); print('beds registered:', {k: [q['modules'][m].get('getRegisteredBlocks') for m in q['modules'] if 'Bed' in m] for k, q in by.items() if any('Bed' in m for m in q['modules'])}); print('RESULT', 'all good' if not bad else '%d findings' % bad)
