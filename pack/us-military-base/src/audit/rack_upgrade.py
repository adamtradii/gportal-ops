"""Racks keep their old state on an upgrade when the block is the same (RackPlacementHandler). Replay level 1..n of each family and look for a hidden half (blockrackair) whose partner is not a double.
usage: rack_upgrade.py <pack folder>"""
import sys, glob, os, collections, re, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tags_dump import info
D = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}; OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
root = sys.argv[1].rstrip('/'); fam = collections.defaultdict(dict)
for p in glob.glob(root+'/**/*[0-9].blueprint', recursive=True): fam[p[:-11]][int(p[-11])] = p
def racks(p):
    n, (W, H, Dp), g, pal, st, off, te, tags = info(p); out = {}; sub = set()
    for y, z, x in np.argwhere(np.isin(g, [i for i, b in enumerate(pal) if b == 'minecolonies:blockminecoloniesrack'])): s = st[g[y, z, x]]; out[(int(x)-off[0], int(y)-off[1], int(z)-off[2])] = (s['variant'], s['facing'])
    for y, z, x in np.argwhere(np.isin(g, [i for i, b in enumerate(pal) if b == 'structurize:blocksubstitution'])): sub.add((int(x)-off[0], int(y)-off[1], int(z)-off[2]))
    return out, sub
tot = collections.Counter(); bad = collections.defaultdict(list)
for f, lv in sorted(fam.items()):
    world = {}; prev = None
    for l in sorted(lv):
        r, sub = racks(lv[l])
        new = {k: v for k, v in world.items() if k in r or k in sub}                    # same block stays as it is, other cells are overwritten
        fresh = [k for k in r if k not in new]
        for k in sorted(fresh, key=lambda t: (t[1], t[2], t[0])):
            new[k] = r[k]; x, y, z = k                                                  # placed, then the neighbours run updateShape
            for d, (dx, dz) in D.items():
                q = (x+dx, y, z+dz)
                if q not in new: continue
                v, fc = new[q]; nv, nf = new[k]; back = OPP[d]                            # back = direction from q to k
                if 'single' in v and 'single' in nv: new[k] = ('blockrackair', d); new[q] = ('blockrackempty', back)
                elif 'single' not in v and fc == back:
                    if nf != OPP[fc] or 'single' in nv: new[q] = ('blockrackemptysingle', fc)
                    elif nv != 'blockrackair' and v != 'blockrackair': new[q] = ('blockrackair', fc)
        for k, (v, fc) in new.items():
            tot['racks'] += 1; dx, dz = D[fc]; q = new.get((k[0]+dx, k[1], k[2]+dz)); ok = q and 'single' not in q[0] and q[1] == OPP[fc]
            if v == 'blockrackair' and not ok: bad['hidden rack without a drawn partner'].append((os.path.relpath(lv[l], root)[:-10], k, fc, q))
            elif v == 'blockrackempty' and not ok: bad['long rack drawn without partner'].append((os.path.relpath(lv[l], root)[:-10], k, fc, q))
        world = new
print(dict(tot))
for k, v in bad.items(): print(len(v), k, collections.Counter(q[0] for q in v).most_common(30)); [print('    ', q) for q in v[:6]]
