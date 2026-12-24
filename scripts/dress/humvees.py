#!/usr/bin/env python3
"""humvees.py <world>: card line 11 on the finished base: which of the two Humvees can leave first (body 7 wide, 12 long, 6 high, curve radius 13, forward only, from the poses they stand in)"""
import sys, os, math; H = os.path.dirname(os.path.abspath(__file__)); world = sys.argv[1]; sys.path.insert(0, H); sys.argv = ['checks.py', 'x', '--world', world]
src = open(H + '/checks.py').read().split("if __name__ == '__main__':")[0]; G = {'__name__': 'x', '__file__': H + '/checks.py'}; exec(compile(src, 'checks', 'exec'), G); import numpy as np
a = G['ap'].parse_args(); L = G['Look'](a); b = L.b; V, VC = L.V, L.VC; s = G['support'](b, V, -1137, 4843, 70, .6); f = G['flood'](V, VC, [s], 6.0, .5, .5); has = f.any(0); j = f.shape[0] - 1 - f[::-1].argmax(0); zz, xx = np.indices(has.shape); h = np.where(has, V[j, zz, xx], np.nan); ceil = np.where(has, V[j, zz, xx] + VC[j, zz, xx], np.nan)
print('is the floor under the Humvee on the pad part of the road surface:', sum(has[z - b.z0, x - b.x0] for z in range(4853, 4860) for x in range(-1184, -1172)), 'of 84 columns')
hole = (-1184, 4856); N = 24
def closed(h, boxes):
    q = h.copy()
    for x0, x1, z0, z1 in boxes: q[z0 - b.z0:z1 - b.z0 + 1, x0 - b.x0:x1 - b.x0 + 1] = np.nan
    return q
def turned(cx, cz, deg, l=12, w=7):
    out = []
    for z in range(int(cz) - 9, int(cz) + 10):
        for x in range(int(cx) - 9, int(cx) + 10):
            t = math.radians(deg); dx, dz = x + .5 - cx, z + .5 - cz; u, v = dx * math.cos(t) + dz * math.sin(t), -dx * math.sin(t) + dz * math.cos(t)
            if abs(u) < l / 2 and abs(v) < w / 2: out.append((x, x, z, z))
    return out
pad, gate = (-1178.2, 4856.5, 0.0), (-1199.4, 4858.8, 24.4); goal = lambda p: b.x0 + p[2] / 2 > -1140 and 4835 < b.z0 + p[1] / 2 < 4850
for name, me, other in (('Humvee on the pad first, the other still in the gate', pad, gate), ('Humvee in the gate first, the other still on the pad', gate, pad), ('Humvee in the gate, the pad is free', gate, None)):
    hh = closed(h, turned(*other) if other else []); 
    if name.startswith('Humvee on'): hh = np.where(np.isnan(hh) & (np.abs(zz + b.z0 - hole[1]) == 0) & (np.abs(xx + b.x0 - hole[0]) == 0), 69.0, hh)                       # it stands over the hole already
    ok = G['drivable'](hh, ceil, 7, 12, 6, N); k0 = round(me[2] / 15) % N; st = [(k % N, k1, k2) for k in (k0 - 1, k0, k0 + 1) for k1 in range(int(2 * (me[1] - b.z0)) - 2, int(2 * (me[1] - b.z0)) + 3) for k2 in range(int(2 * (me[0] - b.x0)) - 2, int(2 * (me[0] - b.x0)) + 3) if ok[k % N, k1, k2]]
    if not st: print(name, '-> the start pose itself does not fit (', k0, ')'); continue
    p, seen = G['drive'](ok, st, goal, N, 13); at = {(k[2] // 2 + b.x0, k[1] // 2 + b.z0) for k in seen}; print(name, '->', 'gets out onto the road to the airbase, %d half steps' % len(p) if p else 'does NOT get out; reached x %d..%d z %d..%d' % (min(q[0] for q in at), max(q[0] for q in at), min(q[1] for q in at), max(q[1] for q in at)))
    if p: print('    way:', [(round(b.x0 + q[2] / 2, 1), round(b.z0 + q[1] / 2, 1), q[0] * 15) for q in p[::max(1, len(p) // 9)]])
print('floor and free height under the pad Humvee (x -1186..-1170, z 4851..4862); floor height minus 69, then free height')
for z in range(4851, 4863): print(z, ' '.join('%5s' % ('--' if np.isnan(h[z - b.z0, x - b.x0]) else '%+.1f' % (h[z - b.z0, x - b.x0] - 69)) for x in range(-1186, -1169)), '|', ' '.join('%3s' % ('--' if np.isnan(h[z - b.z0, x - b.x0]) else '%d' % min(99, ceil[z - b.z0, x - b.x0] - h[z - b.z0, x - b.x0])) for x in range(-1186, -1169)))
for w, l, hi in ((7, 12, 6), (7, 12, 5), (6, 12, 6), (6, 11, 5), (5, 11, 5)):
    hh = np.where(np.isnan(h) & (zz + b.z0 == hole[1]) & (xx + b.x0 == hole[0]), 69.0, h); cc = np.where((zz + b.z0 == hole[1]) & (xx + b.x0 == hole[0]), 99.0, ceil); ok = G['drivable'](hh, cc, w, l, hi, N); st = [(k % N, k1, k2) for k in (-1, 0, 1) for k1 in range(int(2 * (4856.5 - b.z0)) - 2, int(2 * (4856.5 - b.z0)) + 3) for k2 in range(int(2 * (-1178.2 - b.x0)) - 2, int(2 * (-1178.2 - b.x0)) + 3) if ok[k % N, k1, k2]]
    p, seen = G['drive'](ok, st, goal, N, 13) if st else (None, {}); print('pad Humvee as %d x %d x %d: %s start poses, %s' % (w, l, hi, len(st), 'gets out, way %s' % [(round(b.x0 + q[2] / 2, 1), round(b.z0 + q[1] / 2, 1), q[0] * 15) for q in p[::max(1, len(p) // 7)]] if p else 'does not get out'))
