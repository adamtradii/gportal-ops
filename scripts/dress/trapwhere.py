#!/usr/bin/env python3
"""trapwhere.py <n> <world after>: the clusters of check h3 one by one, with what was there before and how deep they lie"""
import sys, os, collections; H = os.path.dirname(os.path.abspath(__file__)); n, w = sys.argv[1:3]; sys.argv = ['checks.py', n, '--world', w]; sys.path.insert(0, H)
import numpy as np, anvil as A
src = open(H + '/checks.py').read().split("if __name__ == '__main__':")[0]; G = {'__name__': 'x', '__file__': H + '/checks.py'}; exec(compile(src, 'checks', 'exec'), G); ap = G['ap']; a = ap.parse_args()
import json; q = json.load(open('%s/runs/%s/facts.json' % (H, n))); a.before = q.get('world', a.before); a.hill = os.path.dirname(q['parts']['hill']['file']); a.air = os.path.dirname(q['parts']['airbase']['file']); a.huts = os.path.dirname(q['parts']['colony']['file']) + '/huts.json'
L = G['Look'](a); G['traps'](a, L); pts = [k for v in L.trap.values() for k in v]; b = L.b; g0 = A.Box(A.Regions(a.before + '/region'), b.pal, b.x0, b.x1, b.y0, b.y1, b.z0, b.z1, False, False)
S0 = {(x, z): y for x, y, z in pts}; left = set(S0); groups = []
while left:                                                                                   # connected fields
    s = left.pop(); g = [s]; q = [s]
    while q:
        x, z = q.pop()
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k = (x + dx, z + dz)
                if k in left: left.remove(k); g.append(k); q.append(k)
    groups.append(g)
sp = G['spaces']()
for g in sorted(groups, key=len, reverse=True):
    xs, zs, ys = [k[0] for k in g], [k[1] for k in g], [S0[k] for k in g]; inside = {nm for nm, k in sp for (x, z) in g if k[0] <= x <= k[3] and k[2] <= z <= k[5] and k[1] - 1 <= S0[x, z] <= k[4]}; same = sum(all(b.at(x, y, z) == g0.at(x, y, z) for y in range(int(S0[x, z]) - 1, int(S0[x, z]) + 3)) for x, z in g)
    floor = collections.Counter(A.base(b.at(x, int(np.ceil(S0[x, z])) - 1, z)).split(':')[1] for x, z in g).most_common(3); print('%4d places  x %d..%d  y %.1f..%.1f  z %d..%d  same blocks as before %d  inside %s  floor %s' % (len(g), min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), same, inside or '-', floor))
