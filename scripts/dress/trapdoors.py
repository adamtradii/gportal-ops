#!/usr/bin/env python3
"""trapdoors.py <world after> <world before> <a_shapes>: for every field of check h3: where the sky opens into it, how deep one falls, and what closed its old way out"""
import sys, os, collections; H = os.path.dirname(os.path.abspath(__file__)); after, before, shp = sys.argv[1:4]; sys.path.insert(0, H); sys.argv = ['checks.py', 'x']
src = open(H + '/checks.py').read().split("if __name__ == '__main__':")[0].replace("    good = set(home); q = collections.deque(good)\n", "    global DBG; DBG = (seen, back, set(home), W, C, J)\n    good = set(home); q = collections.deque(good)\n")
G = {'__name__': 'x', '__file__': H + '/checks.py'}; exec(compile(src, 'checks', 'exec'), G); A = G['A']; import numpy as np
p = A.Palette(); q = (-1345, -1080, 55, 118, 4600, 4985); n = A.Box(A.Regions(after + '/region'), p, *q, False, False); b = A.Box(A.Regions(before + '/region'), p, *q, False, False); sp = G['Shapes'](shp)
now, _ = G['trapped'](n, sp); seen, back, home, W, C, J = G['DBG']; was, _ = G['trapped'](b, sp); new = {k: [y for y in v if not any(abs(y - u) < 3 for u in was.get(k, ()))] for k, v in now.items()}; new = {k: v for k, v in new.items() if v}
OUT = []; trap = {(k[0], k[1], y) for k, v in new.items() for y in v}
for g in [g for g in G['fields'](new) if len(g) >= 3]:
    cells = {(x, z): new[x, z] for x, z in g}; doors = collections.Counter(); ex = {}
    for (x, z), ys in cells.items():
        for y in ys:
            j = [j for j in range(W.shape[0]) if W[j, z - q[4], x - q[0]] == W[j, z - q[4], x - q[0]] and abs(W[j, z - q[4], x - q[0]] - y) < .06]
            for u in back.get(('s', j[0], z - q[4], x - q[0]), ()) if j else ():
                if u[0] == 's':
                    ux, uz, uy = u[3] + q[0], u[2] + q[4], float(W[u[1], u[2], u[3]])
                    if (ux, uz, round(uy, 1)) not in trap: doors[ux, uz, round(uy, 1)] += 1; ex[ux, uz, round(uy, 1)] = (x, y, z)
    sky = sum(J[z - q[4], x - q[0]] >= 0 and abs(float(W[J[z - q[4], x - q[0]], z - q[4], x - q[0]]) - max(ys)) < .06 for (x, z), ys in cells.items())
    fall = [(k, v, round(k[2] - v[1], 1)) for k, v in ex.items()]; fall.sort(key=lambda t: -t[2]); print('%4d places x %d..%d z %d..%d y %.0f..%.0f: under open sky %d; ways in from outside: %d, deepest falls %s' % (len(g), min(k[0] for k in g), max(k[0] for k in g), min(k[1] for k in g), max(k[1] for k in g), min(min(v) for v in cells.values()), max(max(v) for v in cells.values()), sky, len(fall), fall[:5]))
    OUT.append(dict(places=len(g), x=[min(k[0] for k in g), max(k[0] for k in g)], z=[min(k[1] for k in g), max(k[1] for k in g)], y=[min(min(v) for v in cells.values()), max(max(v) for v in cells.values())], ways_in=[dict(stand=[int(k[0]), k[2], int(k[1])], lands=[int(v[0]), v[1], int(v[2])], fall=d) for k, v, d in fall]))
import json; json.dump(OUT, open(H + '/trap-openings.json', 'w'), indent=1)
