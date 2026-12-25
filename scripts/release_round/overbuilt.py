#!/usr/bin/env python3
"""Which BUILT blocks of the start land (the owner's own things, hill, camp, works, garrison, great hall, hilltop, towers, colony) do the new packs of a round replace?

    python3 scripts/release_round/overbuilt.py <round> [folder of the land, default $LAB_FARM/base/real]"""
import collections, json, os, sys
import places, land, world as L
rnd = sys.argv[1]; base = sys.argv[2] if len(sys.argv) > 2 else places.farm('base', 'real'); P = land.load(rnd); mine = [f[:-len('_cells.json')] for f in os.listdir(places.round_(rnd, 'lists')) if f.endswith('_cells.json')]
old = json.load(open(places.round_(rnd, 'stand', 'factory_cells.json'))); oldf = {tuple(q[:3]) for q in old['new']}
nat = lambda q: land.NAT.search(land.short(q)) or land.ROCK.search(land.bid(q)) or 'infested' in q or 'budding' in q
for n in sorted(mine):
    p = P[n]; k, w = collections.Counter(), collections.defaultdict(list)
    for c, b in p['new'].items():
        h = L.block(base, *c)
        if nat(h) or land.one(h) == land.one(b) or n == 'factory' and c in oldf: continue
        k[land.bid(h)] += 1; w[land.bid(h)].append(c)
    x = [c for q in w.values() for c in q]; print('%s: %d of its %d places hold a built block of the start land that it replaces' % (n, len(x), len(p['new'])))
    for b, m in k.most_common(40): q = list(zip(*w[b])); print('    %4d %s   x %d..%d y %d..%d z %d..%d' % (m, b, min(q[0]), max(q[0]), min(q[1]), max(q[1]), min(q[2]), max(q[2])))
