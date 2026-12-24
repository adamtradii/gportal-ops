"""Nested barracks towers: put the tower blueprint of level L at each tower hut block in the barracks (rotated like calcRotation does)
and compare cell by cell what the barracks file wants there. usage: towers.py <pack folder> [barracks name] [tower name]"""
import sys, glob, os, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tags_dump import info
R = sys.argv[1]; BN = sys.argv[2] if len(sys.argv) > 2 else 'barracks'; TN = sys.argv[3] if len(sys.argv) > 3 else 'barrackstower'
D4 = ['south', 'west', 'north', 'east']                                    # get2DDataValue order
def rotpos(p, r):                                                          # clockwise quarter turns about the anchor (x,z)
    x, y, z = p
    for _ in range(r): x, z = -z, x
    return x, y, z
def f(p): return glob.glob(R+'/**/'+p+'.blueprint', recursive=True)
for l in range(1, 6):
    a = f(f'{BN}{l}')
    if not a: continue
    n, (W, H, D), g, pal, st, off, te, tags = info(a[0]); print(BN, l, 'size', (W, H, D), 'anchor', off)
    for q in sorted(te):
        nm = pal[g[q[1], q[2], q[0]]]
        if nm != 'minecolonies:blockhutbarrackstower': continue
        wf = st[g[q[1], q[2], q[0]]]['facing']
        for tl in (1, l):
            t = f(f'{TN}{tl}')
            if not t: continue
            tn, (w, h, d), tg, tp, ts, to, tte, _ = info(t[0]); sf = ts[tg[to[1], to[2], to[0]]]['facing']; r = (D4.index(wf)-D4.index(sf)) % 4
            c = collections.Counter(); out = 0; bad = collections.Counter()
            for y in range(h):
                for z in range(d):
                    for x in range(w):
                        dx, dy, dz = rotpos((x-to[0], y-to[1], z-to[2]), r); X, Y, Z = q[0]+dx, q[1]+dy, q[2]+dz; b = tp[tg[y, z, x]]
                        if not (0 <= X < W and 0 <= Y < H and 0 <= Z < D): out += 1; c['outside lot'] += 1; continue
                        p = pal[g[Y, Z, X]]
                        k = 'same' if p == b else 'parent leaves alone' if p == 'structurize:blocksubstitution' else 'parent ground' if p == 'structurize:blocksolidsubstitution' else 'tower leaves alone' if b in ('structurize:blocksubstitution', 'structurize:blocksolidsubstitution') else 'parent AIR over tower block' if p == 'minecraft:air' else 'tower AIR over parent block' if b == 'minecraft:air' else 'different block'
                        c[k] += 1
                        if k in ('parent AIR over tower block', 'tower AIR over parent block', 'different block'): bad[(p.split(':')[1], b.split(':')[1])] += 1
            print('   tower at', q, 'facing', wf, 'tower level', tl, 'turns', r, dict(c), '| top clashes (barracks, tower):', bad.most_common(3))
