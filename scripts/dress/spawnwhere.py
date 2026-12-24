#!/usr/bin/env python3
"""spawnwhere.py <n>: the places where the game itself would let a monster appear (a_spawn*.txt), sorted by what they are"""
import sys, os, re, json, collections, runpy
sys.argv, n = [sys.argv[0], sys.argv[1]], sys.argv[1]
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import anvil as A, numpy as np
src = open(H + '/checks.py').read().split("if __name__ == '__main__':")[0]; G = {'__name__': 'x', '__file__': H + '/checks.py'}; exec(compile(src, 'checks', 'exec'), G)
R = '%s/runs/%s/' % (H, n); P = A.Palette(); W = R + 'world'; reg = A.Regions(W + '/region'); b = A.Box(reg, P, -1330, -960, 55, 112, 4590, 5135, light=True); huts = json.load(open(json.load(open(R + 'facts.json'))['parts']['colony']['file'].rsplit('/', 1)[0] + '/huts.json'))['buildings']; SP = G['spaces']()
NAT = re.compile(r'grass_block|dirt|podzol|mud$|sand$|gravel|stone$|granite$|andesite$|diorite$|tuff|coarse|rooted|moss_block|leaves|_log|clay|deepslate$|snow|ice|calcite|ore$|water')
def where(x, y, z):
    for q in huts:
        k = q['box']
        if min(k[0], k[3]) <= x <= max(k[0], k[3]) and min(k[1], k[4]) - 1 <= y <= max(k[1], k[4]) and min(k[2], k[5]) <= z <= max(k[2], k[5]): return 'building: ' + q['name']
    for name, k in SP:
        if k[0] <= x <= k[3] and k[1] - 1 <= y <= k[4] and k[2] <= z <= k[5]: return 'hall or tunnel: ' + name
    f = A.base(b.at(x, y - 1, z)) if b.at(x, y, z).startswith(('minecraft:air', 'minecraft:cave_air')) or 'carpet' in b.at(x, y, z) else A.base(b.at(x, y, z))
    if NAT.search(f): return 'natural ground (%s)' % ('hilltop or slope, y %d and up' % (y // 10 * 10) if y > 74 else 'at road height')
    return 'paved or built, outside: ' + ('y %d..%d' % (y // 5 * 5, y // 5 * 5 + 4))
for k in ('spawn', 'spawn_airbase'):
    t = [l.rstrip('\n').split('\t') for l in open(R + 'a_%s.txt' % k)]; bad = [tuple(int(v) for v in q[0].split()) for q in t if len(q) > 1 and q[1].startswith('SPAWN')]; tot = sum(1 for _ in open(R + 'q_%s.txt' % k)); c = collections.Counter(); ex = collections.defaultdict(list); fl = collections.defaultdict(collections.Counter)
    for x, y, z in bad: w = where(x, y, z); c[w] += 1; ex[w].append((x, y, z)); fl[w][A.base(b.at(x, y - 1, z)).split(':')[1]] += 1
    print('==', k, 'asked', tot, 'possible', len(bad))
    for w, m in c.most_common(): e = ex[w]; print('%5d  %-52s x %d..%d z %d..%d y %d..%d  floor %s  e.g. %s' % (m, w, min(q[0] for q in e), max(q[0] for q in e), min(q[2] for q in e), max(q[2] for q in e), min(q[1] for q in e), max(q[1] for q in e), fl[w].most_common(3), e[:2]))
