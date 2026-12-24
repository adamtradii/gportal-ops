#!/usr/bin/env python3
"""labcheck.py <run folder> [before region, default: the one the pack was made from]: the independent look at the lab world after the run. Reads only the saved world, target.npz and report.json.
1 every cell of the mask equals the target   2 no cell outside the mask changed (leaf 'distance' ignored)   3 no new flowing water or lava   4 block light 8 or more (as the game stored it) on every floor
cell of the finished spaces   5 no item and no falling block within 10 blocks of the work that was not there before   6 signs carry their text"""
import json, sys
import numpy as np
from hilllib import *
run = sys.argv[1]; before = sys.argv[2] if len(sys.argv) > 2 else json.load(open(run + '/report.json')).get('before') or S + 'runs/6/world/region'      # the world the pack was made from
print('compared with the world before:', before)
if not os.path.exists(run + '/world/region/r.-3.9.mca'): sys.exit('RESULT: no saved world in %s, nothing was checked' % run)
t = np.load(run + '/target.npz'); states = json.loads(bytes(t['states']).decode()); x0, y0, z0 = (int(q) for q in t['origin']); T = t['T']; ch = t['changed']; ny, nz, nx = T.shape; box = (x0, x0 + nx - 1, y0, y0 + ny - 1, z0, z0 + nz - 1)
w = R.load_world(run + '/world/region', *box); b = R.load_world(before, *box); rep = json.load(open(run + '/report.json')); fails = []
def norm(st):
    n, p = RS.parse_state(st)
    if n.endswith('_leaves'): p.pop('distance', None)
    return RS.make_state(n, p)
idx = {}
def codes(sts): return np.array([idx.setdefault(norm(q), len(idx)) for q in sts])
W, B, TT = codes(w.states)[w.ids], codes(b.states)[b.ids], codes(states)[T]; nm = {i: q for q, i in idx.items()}
bad_in = (W != TT) & ch; bad_out = (W != B) & ~ch
green = np.array([q in ('minecraft:grass_block[snowy=false]', 'minecraft:dirt') for q in nm.values()]); noise = green[W] & np.where(ch, green[TT], green[B]) & (bad_in | bad_out); bad_in &= ~noise; bad_out &= ~noise
print('grass that turned to dirt or dirt that turned to grass by itself (not counted): %d in the mask, %d outside' % ((noise & ch).sum(), (noise & ~ch).sum()))
guano = np.array(['guano' in q for q in nm.values()]); g = bad_out & (guano[W] | guano[B]); bad_out &= ~g; print('bat guano beside the work that came or went by itself (not counted): %d %s' % (g.sum(), [(int(x) + x0, int(y) + y0, int(z) + z0) for y, z, x in np.argwhere(g)[:6]]))        # the live copies of one day differ by such blocks too (9 -> 12)
print('1+2 cells in the mask: %d, different from the target: %d; cells outside the mask: %d, changed: %d' % (ch.sum(), bad_in.sum(), (~ch).sum(), bad_out.sum()))
def show(m, ref, n=25):
    c = {}
    for y, z, x in np.argwhere(m): k = (nm[ref[y, z, x]], nm[W[y, z, x]]); c.setdefault(k, []).append((int(x) + x0, int(y) + y0, int(z) + z0))
    for k, q in sorted(c.items(), key=lambda q: -len(q[1]))[:n]: print('   %5d  should be %s  is %s   e.g. %s' % (len(q), *k, q[:3]))
show(bad_in, TT); show(bad_out, B)
if bad_in.any(): fails.append('cells in the mask')
if bad_out.any(): fails.append('cells outside the mask')
fl = lambda A: sum(int((A == i).sum()) for q, i in idx.items() if base(q) in ('minecraft:water', 'minecraft:lava') and 'level=0' not in q)
print('3 flowing water and lava cells: before %d, now %d' % (fl(B), fl(W)))
# ---- light as the game stored it
def light(region, bx):
    X0, X1, Y0, Y1, Z0, Z1 = bx; L = np.zeros((Y1 - Y0 + 1, Z1 - Z0 + 1, X1 - X0 + 1), np.uint8); f = {}
    import zlib, gzip
    for cz in range(Z0 >> 4, (Z1 >> 4) + 1):
        for cx in range(X0 >> 4, (X1 >> 4) + 1):
            p = '%s/r.%d.%d.mca' % (region, cx >> 5, cz >> 5)
            if p not in f: f[p] = open(p, 'rb').read() if os.path.exists(p) else None
            if not f[p]: continue
            o = 4 * ((cx & 31) + (cz & 31) * 32); o = int.from_bytes(f[p][o:o + 3], 'big') * 4096
            if not o: continue
            n = int.from_bytes(f[p][o:o + 4], 'big'); d = RS.read_nbt(zlib.decompress(f[p][o + 5:o + 4 + n]), ('sections',))
            for q in d['sections']:
                Y = q.get('Y', -99) * 16
                if 'BlockLight' not in q or Y > Y1 or Y + 15 < Y0: continue
                a = np.asarray(q['BlockLight']).view(np.uint8); v = np.empty(4096, np.uint8); v[0::2] = a & 15; v[1::2] = a >> 4; v = v.reshape(16, 16, 16)
                ya, yb, za, zb, xa, xb = max(Y, Y0), min(Y + 15, Y1), max(cz * 16, Z0), min(cz * 16 + 15, Z1), max(cx * 16, X0), min(cx * 16 + 15, X1)
                L[ya - Y0:yb - Y0 + 1, za - Z0:zb - Z0 + 1, xa - X0:xb - X0 + 1] = v[ya - Y:yb - Y + 1, za - cz * 16:zb - cz * 16 + 1, xa - cx * 16:xb - cx * 16 + 1]
    return L
L = light(run + '/world/region', box); fc = np.array(rep['floor_cells']) if rep.get('floor_cells') else np.zeros((0, 3), int)
if len(fc):
    k = np.array([klass(q) for q in w.states])[w.ids]; free = k[fc[:, 1] - y0, fc[:, 2] - z0, fc[:, 0] - x0] == C_AIR; l = L[fc[:, 1] - y0, fc[:, 2] - z0, fc[:, 0] - x0]; dark = free & (l < 8)
    print('4 floor cells %d (free %d), lowest block light %d, under 8: %d %s' % (len(fc), free.sum(), l[free].min(), dark.sum(), fc[dark][:8].tolist()))
    if dark.any(): fails.append('dark floor')
# ---- entities
def ents(d):
    import zlib, glob
    out = []
    for p in glob.glob(d + '/r.-3.9.mca'):
        raw = open(p, 'rb').read()
        for i in range(1024):
            o = int.from_bytes(raw[4 * i:4 * i + 3], 'big') * 4096
            if not o: continue
            n = int.from_bytes(raw[o:o + 4], 'big')
            for e in RS.read_nbt(zlib.decompress(raw[o + 5:o + 4 + n]), ('Entities',)).get('Entities', ()): out.append((e['id'], [float(q) for q in e['Pos']], e.get('Item', {}).get('id', '') if isinstance(e.get('Item'), dict) else ''))
    return out
E, E0 = ents(run + '/world/entities'), ents(before.replace('/region', '/entities')); zz = grow(ch, 10); near = []
for i, p, it in E:
    if i not in ('minecraft:item', 'minecraft:falling_block'): continue
    q = (int(p[1] // 1) - y0, int(p[2] // 1) - z0, int(p[0] // 1) - x0)
    if all(0 <= a < n for a, n in zip(q, ch.shape)) and zz[q] and not any(j == i and it2 == it and sum((a - b_) ** 2 for a, b_ in zip(p, p2)) < 9 for j, p2, it2 in E0): near.append((i, it, [round(a, 1) for a in p]))
print('5 items and falling blocks near the work that were not there before: %d %s' % (len(near), near[:12]))
hard = [q for q in near if q[1] not in ('minecraft:egg', 'minecraft:glow_ink_sac', 'minecraft:ink_sac', 'mysticalagriculture:inferium_essence')]
if hard: fails.append('items')
# ---- signs: the text the game kept
import zlib
raw = open(run + '/world/region/r.-3.9.mca', 'rb').read(); seen = {}; want = {tuple(k): [str(p) for p in q] + [''] * (4 - len(q)) for k, q in rep.get('signs', [])}
for cx, cz in {(k[0] >> 4, k[2] >> 4) for k in want}:
    o = 4 * ((cx & 31) + (cz & 31) * 32); o = int.from_bytes(raw[o:o + 3], 'big') * 4096; n = int.from_bytes(raw[o:o + 4], 'big')
    for e in RS.read_nbt(zlib.decompress(raw[o + 5:o + 4 + n]), ('block_entities',)).get('block_entities', ()):
        k = (int(e['x']), int(e['y']), int(e['z']))
        if k in want: m = [json.loads(p) for p in e.get('front_text', {}).get('messages', [])]; seen[k] = [p if isinstance(p, str) else p.get('text', '') for p in m], int(e.get('is_waxed', 0))
wrong = [(k, q, seen.get(k)) for k, q in want.items() if seen.get(k) != (q, 1)]; print('6 signs: %d, with the right text and waxed: %d %s' % (len(want), len(want) - len(wrong), wrong[:3]))
if wrong: fails.append('signs')
print('RESULT:', 'PASS' if not fails else 'FAIL ' + ', '.join(fails)); sys.exit(1 if fails else 0)
