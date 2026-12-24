#!/usr/bin/env python3
"""lost.py <world after a crash> <complete world> <huts.json>: chunks and blocks of the evening that are not on disk (building boxes left out, natural growth left out)"""
import sys, os, json, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, diskwatch as D, anvil as A
a, b, hf = sys.argv[1:4]; pal = D.A.Palette(); huts = [q['box'] for q in json.load(open(hf))['buildings']]; soft = re.compile(r'air$|grass|fern|flower|sprout|clover|dandelion|poppy|leaves|vine|moss|water|dirt$|sapling|bush|farmland|snow$|petal|mushroom|toadstool|redstone_ore|solar|leaf')
rows = []; total = 0
for x, z in D.WATCH:
    q = '%s/region/r.%d.%d.mca'; u, v = (D.content(q % (w, x >> 5, z >> 5), x, z, pal) for w in (a, b))
    if not u or not v: continue
    d = u[1] != v[1]
    if not d.any(): continue
    s = pal.mask(lambda n: bool(soft.search(A.base(n)))); d &= ~(s[u[1]] & s[v[1]]) ; i, k = np.nonzero(d)
    y, cz, cx = (i - 4) * 16 + (k >> 8), z * 16 + ((k >> 4) & 15), x * 16 + (k & 15); keep = np.ones(len(i), bool)
    for h in huts: keep &= ~((cx >= min(h[0], h[3])) & (cx <= max(h[0], h[3])) & (cz >= min(h[2], h[5])) & (cz <= max(h[2], h[5])) & (y >= min(h[1], h[4]) - 1) & (y <= max(h[1], h[4])))
    n = int(keep.sum()); total += n
    if n > 20: rows.append((n, x * 16, z * 16))
hill = [r for r in rows if r[1] < -1168]; print('chunks with lost work: %d (hill side %d, airbase side %d), blocks lost %d' % (len(rows), len(hill), len(rows) - len(hill), total)); print('biggest:', sorted(rows, reverse=True)[:10])
