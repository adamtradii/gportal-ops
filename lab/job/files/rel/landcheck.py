#!/usr/bin/env python3
"""landcheck.py <world folder> <target.npz ...>     every planned cell of a ground pack in a saved world: which hold another block (grass, leaves and small plants left out)
   landcheck.py <world> --like <other world>       cells that differ between two worlds in the area of the base"""
import json, os, re, sys, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anvil as A
norm = lambda s: s if '[' not in s else s[:s.index('[')] + '[' + ','.join(sorted(s[s.index('[') + 1:-1].split(','))) + ']'
PLANT = re.compile(r'vine|grass$|snow|leaf_pile|mushroom|fern|flower|sprout|clover|bush|petals|leaves|_litter|tape')


def soft(p, q):
    """natural changes: p wanted, q there"""
    p, q = A.base(p), A.base(q)
    return p == q or re.match(r'minecraft:(grass_block|dirt|dirt_path|farmland)$', p) and re.match(r'minecraft:(grass_block|dirt|dirt_path|farmland)$', q) or 'leaves' in p and q == 'minecraft:air' or p == 'minecraft:air' and PLANT.search(q) or q == 'minecraft:air' and PLANT.search(p) or p.split(':')[-1] == q.split(':')[-1]


def wrong(world, target):
    """[((x, y, z), wanted, there)], number of planned cells"""
    q = np.load(target); st = [norm(s) for s in json.loads(bytes(q['states']).decode())]; T, ch = q['T'], q['changed']; o = [int(v) for v in q['origin']]; pal = A.Palette(); n = T.shape
    b = A.Box(A.Regions(world + '/region'), pal, o[0], o[0] + n[2] - 1, o[1], o[1] + n[0] - 1, o[2], o[2] + n[1] - 1, False, False); ix = np.array([pal.get(s) for s in st], np.int32); d = np.argwhere(ch & (ix[T] != b.ids)); out = []
    for y, z, x in d.tolist():
        u, v = st[T[y, z, x]], pal.names[b.ids[y, z, x]]
        if not soft(u, v): out.append(((x + o[0], y + o[1], z + o[2]), A.base(u).split(':')[-1], A.base(v).split(':')[-1]))
    return out, int(ch.sum())


def differ(w0, w1, box=(-1420, -930, 40, 150, 4560, 5140)):
    """cells with another block in two worlds: [((x, y, z), first, second)]"""
    pal = A.Palette(); a = A.Box(A.Regions(w0 + '/region'), pal, *box, False, False).ids; b = A.Box(A.Regions(w1 + '/region'), pal, *box, False, False).ids; m = pal.get('missing'); out = []; nm = pal.names
    for y, z, x in np.argwhere((a != b) & (a != m) & (b != m)).tolist():
        u, v = nm[a[y, z, x]], nm[b[y, z, x]]
        if not soft(u, v) and not soft(v, u): out.append(((x + box[0], y + box[2], z + box[4]), A.base(u).split(':')[-1], A.base(v).split(':')[-1]))
    return out


top = lambda L, n=5: '%d %s %s' % (len(L), ', '.join('%s > %s %d' % (*k, v) for k, v in collections.Counter((q[1], q[2]) for q in L).most_common(n)), [q[0] for q in L[:3]])
if __name__ == '__main__':
    if '--like' in sys.argv: print(top(differ(sys.argv[1], sys.argv[3]), 20)); sys.exit()
    for t in sys.argv[2:]: L, n = wrong(sys.argv[1], t); print('%s: %d planned cells, wrong: %s' % (t.split('/')[-1], n, top(L)))
