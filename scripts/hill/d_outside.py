#!/usr/bin/env python3
"""d_outside.py - the ground outside: level places for the buildings, the two roads in the owner's pack style, slopes of one block per block, retaining walls where a slope has no room,
lamp posts, hedges and trees, so that nothing looks like a shaved square."""
from d_core import *


class Outside:
    def outside(d):
        v = d.v; T = v.T; iy = lambda y: y - v.y0; x, z = d.xx, d.zz; NZ, NX = x.shape
        if not hasattr(d, 'H'): d.H = d.gh.copy()
        PADK = np.zeros((NZ, NX), np.uint8); fixed = np.full((NZ, NX), -1, int); half = np.zeros((NZ, NX), bool); d.padbox = {}
        for e in d.plan['surface']:
            if e['id'] in LAY.PADS: b = e['_box']; m = (x >= b[0]) & (x <= b[3]) & (z >= b[2]) & (z <= b[5]); fixed[m] = iy(int(e['y'])); PADK[m] = 1 if LAY.PADS[e['id']] == 'grass' else 2; d.padbox[e['id']] = b
        d.oroads = []
        for r in LAY.OUT_ROADS:
            r = d.along(dict(r)); al = np.floor(r['along'] + .5); hh = np.zeros((NZ, NX)); 
            for a, h in r['steps']: hh = np.where(r['along'] >= a - .5, h, hh)
            m = r['mask'] & ~d.ROAD0; r['mask'] = m; ys = np.where(hh * 2 % 2 == 1, np.floor(hh), hh - 1).astype(int); fixed[m] = iy(ys[m]); half[m] = (hh[m] * 2 % 2 == 1); PADK[m] = 3; d.oroads.append(r)
        for x0_, z0_, x1_, z1_, y_ in LAY.VERGES: m = (x >= x0_) & (x <= x1_) & (z >= z0_) & (z <= z1_) & (PADK == 0) & ~d.ROAD0 & ~d.PROT[iy(y_) + 1] & ~d.PROT[iy(y_)]; fixed[m] = iy(y_); PADK[m] = 1
        lots = np.zeros((NZ, NX), bool)
        for q in d.lots:
            if q['e']['where'] == 'surface': r = q['rect']; m = (x >= r[0]) & (x <= r[2]) & (z >= r[1]) & (z <= r[3]); lots |= m; assert (fixed[m & (PADK != 3)] == iy(q['floor'])).all(), ('lot not on a level place', q['e']['id'])
        d.SURFLOT = lots
        # where the ground may be shaped: not the yard, the old house, roads that exist, the airbase, nor x > -1141
        house = (np.isin(d.k, [C_BUILT]) & (d.Y > d.gh[None] - 3)).any(0); nogo = d.NOGO[iy(69)] | d.NOGO[iy(76)]; free = ~nogo & ~d.ROAD0 & ~d.F0 & (x <= -1141) & (x >= -1222) & (z >= 4800) & (z <= 4936) & ~grow2(house & ~nogo, 1) & ~d.COVER & (x >= -1200 + 0 * x) | (PADK > 0)
        free |= (x >= -1222) & (x < -1200) & (z >= 4872) & (z <= 4936) & ~grow2(house & ~nogo, 1) & ~d.COVER & ~nogo
        free &= ~((z < 4850) & (x < -1175))
        up = np.where(fixed >= 0, fixed, 999).astype(float); dn = np.where(fixed >= 0, fixed, -999).astype(float); ROADS0 = d.ROAD0 & (z >= 4840)
        for _ in range(12):                                          # banks: at most one block up or down per block
            for a, s in ((up, 1), (dn, -1)):
                n = a.copy()
                for q in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    b = np.full_like(a, 999 if s > 0 else -999); src = [slice(None)] * 2; dst = [slice(None)] * 2
                    if q[0]: src[0], dst[0] = (slice(0, -1), slice(1, None)) if q[0] > 0 else (slice(1, None), slice(0, -1))
                    if q[1]: src[1], dst[1] = (slice(0, -1), slice(1, None)) if q[1] > 0 else (slice(1, None), slice(0, -1))
                    b[tuple(dst)] = a[tuple(src)]; ok = free & (fixed < 0); n = np.where(ok, np.minimum(n, b + 1) if s > 0 else np.maximum(n, b - 1), n)
                a[:] = n
        H = np.where(fixed >= 0, fixed, np.where(free, np.clip(d.gh, dn, up), d.H)).astype(int); H = np.where(d.COVER & (fixed < 0), d.H, H); chg = (H != d.gh) & free & ~d.COVER; work = (chg | (PADK > 0)) & ~d.ROAD0
        d.H = np.where(work, H, d.H); d.WORK = work; d.PADK = PADK
        # trees: every tree on a level place, on or beside a road, on a changed column or hanging into a lot
        near = grow2(PADK > 0, 1) | work; d.fell(near & ~nogo); d.trees(); hang = set()
        inlot = d.LOTAIR & lots[None]; roadair = v.zeros(); rr = grow2(PADK == 3, 1); roadair[:] = rr[None] & (d.Y > d.H[None]) & (d.Y <= d.H[None] + 10)
        for i in np.unique(d.tree_of[(inlot | roadair) & np.isin(d.k, [C_LOG, C_LEAF])]):
            if i and i not in d.felled: hang.add(int(i))
        if hang: m = np.isin(d.tree_of, list(hang)) & ~d.PROT & np.isin(d.k, [C_LOG, C_LEAF]) & (T == v.B); T[m] = 0; d.felled |= hang
        T[np.isin(d.k, [C_LEAF, C_LOG]) & (inlot | roadair) & ~d.PROT] = 0
        grass, dirt, k = v.id(STYLE['grass']), v.id(STYLE['fill']), d.k; stone = v.id('smooth_stone'); rim = v.id('polished_deepslate')
        for zi, xi in np.argwhere(work).tolist():
            h = int(H[zi, xi]); g = int(d.gh[zi, xi]); p = PADK[zi, xi]; col = T[:, zi, xi]; B = v.B[:, zi, xi]; prot = d.PROT[:, zi, xi]
            for y in range(h + 1, min(v.ny, max(g, h) + (36 if lots[zi, xi] else 12 if p else 3))):
                if not prot[y] and (k[y, zi, xi] in (C_GROUND, C_GRAV, C_PLANT, C_WATER, C_LEAF) or p and col[y] != B[y]): col[y] = 0       # also earth and walls of the gate that reach over a road
            for y in range(min(g, h) - 2, h + 1):
                if y < 0 or prot[y]: continue
                if y == h: col[y] = grass
                elif y > g or k[y, zi, xi] in LOOSE + [C_GRAV]: col[y] = dirt
                elif base(v.states[B[y]]) == 'minecraft:grass_block': col[y] = dirt
            if p == 2: col[h] = stone
        for i in ('L3', 'L4'):                                        # stone places get a dark rim, a half step towards the road where the road lies lower
            b = d.padbox[i]
            for X in range(b[0], b[3] + 1):
                for Z in range(b[2], b[5] + 1):
                    if PADK[Z - v.z0, X - v.x0] == 2 and (X in (b[0], b[3]) or Z in (b[2], b[5])): d.S_(X, b_y(d, X, Z), Z, 'polished_deepslate')
        b = d.padbox['L4']; y = 69
        for Z in range(b[2], b[5] + 1):
            if Z <= 4819: d.S_(b[3], y, Z, SLAB('polished_deepslate_slab')); d.S_(b[3], y - 1, Z, 'polished_deepslate')
        for q in LAY.FLUSH_LAMPS: d.S_(*q, STYLE['lamp'])
        fy = np.where(PADK == 3, H, -1); d.paint_roads(d.oroads, fy, PADK == 3, half)
        for zi, xi in np.argwhere(half & (PADK == 3)).tolist():       # a slab needs a whole block under it
            y = int(H[zi, xi]) - 1
            if not d.PROT[y, zi, xi]: T[y, zi, xi] = v.id('gray_concrete')
        for q in LAY.HANGING:
            if base(v.was(*q)) == 'minecraft:grass_block': d.S_(*q, 'air')
        q = LAY.YARD_PATH
        for X in range(q['x0'], q['x1'] + 1):
            d.S_(X, q['y'], q['z_step'], SLAB('smooth_stone_slab'))
            for Z in q['z']: d.S_(X, q['y'], Z, 'smooth_stone')
        d.apron_walls(); d.retain(); d.road_walls(); d.barriers_out(); d.furnish(); d.branch_ends()

    def branch_ends(d):
        """the trees beside a gate lost the leaves in front of it (the airbase cut them): a bare end of a branch that looks at the viewer becomes leaves of the same tree"""
        v = d.v; T = v.T; st = v.states; done = []
        for g in LAY.GATES:
            s = next(q for q in d.sp if q.id == g['door']); xf = s.box[3]; t0, t1 = g['span']; m = v.zeros(); v.box(m, [xf + 1, 74, t0 - 6, min(xf + 8, -1142), g['top'] + 14, t1 + 6])
            for y, z, x in np.argwhere(m & (d.k == C_LOG) & (T == v.B) & ~d.PROT).tolist():
                q = (0, 1) if 'axis=x' in st[T[y, z, x]] else (1, 0) if 'axis=z' in st[T[y, z, x]] else None
                if q is None: continue
                a, b = st[T[y, z + q[0], x + q[1]]], st[T[y, z - q[0], x - q[1]]]; near = [st[T[y + e, z + f, x + h]] for e, f, h in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
                leaf = [w for w in near if klass(w) == C_LEAF and 'persistent' in w]
                if leaf and {klass(a), klass(b)} == {C_AIR, C_LOG}: T[y, z, x] = v.id(leaf[0].replace('persistent=false', 'persistent=true')); done.append((x + v.x0, y + v.y0, z + v.z0))
        if done: d.notes.append('bare branch ends beside the gates turned to leaves: %s' % done)

    def apron_walls(d):
        """walls in front of the bare rock on both sides of the forecourt at the east gate, stepping down with the bank"""
        for zw, zb, x0, x1 in LAY.APRON_WALLS:
            tops = [(X, d.ground_y(X, zb)) for X in range(x0, x1 + 1)]
            for i, (X, h) in enumerate(tops):
                f = d.ground_y(X, zw); h = min(h, 79)
                if h - f < 2 and not (i and tops[i - 1][1] - f >= 2): continue
                h = max(h, f + 1)
                for y in range(f + 1, h + 1): d.S_(X, y, zw, STYLE['rib'] if i % 5 == 0 or y == f + 1 else STYLE['wing'])
                d.S_(X, h + 1, zw, STYLE['cap'])

    def retain(d):
        """a low stone wall wherever a finished level place still ends at a step of two or more"""
        v = d.v; H = d.H; n = 0
        for zi, xi in np.argwhere(d.WORK & (d.PADK != 3)).tolist():
            for q in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                a, b = zi + q[0], xi + q[1]
                if not (0 <= a < v.nz and 0 <= b < v.nx) or d.WORK[a, b] or d.ROAD0[a, b]: continue
                up = int(H[a, b]) - int(H[zi, xi])
                if up >= 2 and not d.SURFLOT[zi, xi]:
                    for y in range(int(H[zi, xi]) + 1, int(H[a, b]) + 1): d.S_(xi + v.x0, y + v.y0, zi + v.z0, STYLE['wing'])
                    d.S_(xi + v.x0, int(H[a, b]) + 1 + v.y0, zi + v.z0, STYLE['cap']); n += 1; break
        d.notes.append('low retaining walls: %d columns' % n)

    def road_walls(d):
        """where the earth still stands two or more blocks above the edge of a new road, its face becomes a stone wall"""
        v = d.v; H = d.H; seen = set()
        for zi, xi in np.argwhere(d.PADK == 3).tolist():
            for q in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                a, b = zi + q[0], xi + q[1]
                if not (0 <= a < v.nz and 0 <= b < v.nx) or (a, b) in seen or d.PADK[a, b] == 3 or d.ROAD0[a, b] or int(H[a, b]) - int(H[zi, xi]) < 2: continue
                seen.add((a, b)); lo, hi = int(H[zi, xi]) + 1, int(H[a, b])
                for y in range(lo, hi + 1): d.S_(b + v.x0, y + v.y0, a + v.z0, STYLE['rib'] if y == lo or (a + b) % 5 == 0 else STYLE['wing'])
                d.S_(b + v.x0, hi + 1 + v.y0, a + v.z0, STYLE['cap'])
        d.notes.append('stone faces beside the new roads: %d columns' % len(seen))

    def barrier(d, cells, post):
        """a hazard barrier across a road: a row of black and yellow with a lamp on both ends. cells = [(x, y of the free cell above the road, z)] in order"""
        for i, (x, y, z) in enumerate(cells):
            d.S_(x, y, z, 'yellow_concrete' if i % 2 == 0 else 'black_concrete')
            if i in (0, len(cells) - 1): d.S_(x, y, z, 'polished_deepslate'); d.S_(x, y + 1, z, post)

    def barriers_out(d):
        for r in d.oroads:
            for key, a in (('barrier0', 0.0), ('barrier1', r['end'])):
                if not r.get(key): continue
                c = sorted((int(z) + d.v.z0, int(x) + d.v.x0) for z, x in np.argwhere(r['mask'] & (np.abs(r['along'] - a) < .5))); d.barrier([(x, int(d.H[z - d.v.z0, x - d.v.x0]) + d.v.y0 + 1, z) for z, x in c], 'lantern[hanging=false,waterlogged=false]')

    def furnish(d):
        """lamp posts, hedges, trees and a little grass"""
        v = d.v
        for X, Z in LAY.LAMP_POSTS:
            y = int(d.H[Z - v.z0, X - v.x0]) + v.y0
            if d.ROAD0[Z - v.z0, X - v.x0] or d.PADK[Z - v.z0, X - v.x0] == 3: d.notes.append('lamp post left out at %d %d' % (X, Z)); continue
            ok = d.S_(X, y, Z, 'polished_deepslate')
            if ok:
                d.S_(X, y + 1, Z, 'polished_deepslate')
                for q in (2, 3, 4): d.S_(X, y + q, Z, 'polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none]')
                d.S_(X, y + 5, Z, STYLE['lamp'])
        hed = np.zeros_like(d.WORK)
        for x0, z0, x1, z1 in LAY.HEDGES:
            for X in range(x0, x1 + 1):
                for Z in range(z0, z1 + 1):
                    if d.SURFLOT[Z - v.z0, X - v.x0] or d.PADK[Z - v.z0, X - v.x0] == 3: continue
                    y = int(d.H[Z - v.z0, X - v.x0]) + v.y0
                    if d.S_(X, y + 1, Z, 'spruce_leaves[distance=7,persistent=true,waterlogged=false]'): hed[Z - v.z0, X - v.x0] = True
        d.plant(hed)

    def plant(d, hed):
        """sets back trees of the place: whole small trees taken from the world, turned round, on level grass"""
        v = d.v; k = d.k; d.trees(); pool = []
        for i, c in d.tree_cells.items():
            b = d.tree_base[i]; low = [q for q in c if q[0] == b[0]]
            if len(low) != 1 or not 4 <= max(q[0] for q in c) - b[0] <= 9: continue
            allc = np.argwhere(d.tree_of == i); 
            if not 60 <= len(allc) <= 160: continue
            y, z, x = b; r = int(np.abs(allc[:, 1:] - [z, x]).max()); sts = [v.states[v.B[tuple(q)]] for q in allc]
            if r > 3 or (allc[:, 0] < y).any(): continue
            kind = base(sts[int(np.argmax([klass(s) == C_LEAF for s in sts]))]); pool.append((kind, len(allc), i, [(int(q[0]) - y, int(q[1]) - z, int(q[2]) - x, s) for q, s in zip(allc, sts)]))
        pool.sort(key=lambda q: (q[0], q[1])); kinds = sorted({q[0] for q in pool}); d.planted = []
        if not pool: d.notes.append('no small trees to copy'); return
        near = sorted(((a, b) for a in range(-3, 4) for b in range(-3, 4)), key=lambda q: (abs(q[0]) + abs(q[1]), q))
        for n, (X0, Z0) in enumerate(LAY.TREES):
            q = [p for p in pool if p[0] == kinds[n % len(kinds)]]; t = q[(n * 7) % len(q)][3]; r = n % 4
            for a, b in near:                                         # the place itself or the nearest one that has room
                if d.plant_one(X0 + a, Z0 + b, t, r): break
            else: d.notes.append('no room for a tree near %d %d' % (X0, Z0))
        d.meadow(hed)

    def plant_one(d, X, Z, t, r):
        v = d.v
        if True:
            zi, xi = Z - v.z0, X - v.x0; y = int(d.H[zi, xi])
            if d.PADK[zi, xi] == 3 or d.SURFLOT[zi, xi] or d.ROAD0[zi, xi] or X >= -1142 or d.PROT[y, zi, xi] or base(v.states[v.T[y, zi, xi]]) != 'minecraft:grass_block': return False
            cells = []
            for dy, dz, dx, st in t:
                for _ in range(r): dz, dx = dx, -dz
                st = st.replace('persistent=false', 'persistent=true')         # a set tree keeps its leaves
                cells.append((y + 1 + dy, zi + dz, xi + dx, st if 'axis' not in st or r % 2 == 0 else st.replace('axis=x', 'axis=T').replace('axis=z', 'axis=x').replace('axis=T', 'axis=z')))
            bad = [c for c in cells if not (0 <= c[0] < v.ny and 0 <= c[1] < v.nz and 0 <= c[2] < v.nx) or klass(v.states[v.T[c[0], c[1], c[2]]]) not in (C_AIR, C_PLANT) or d.PROT[c[0], c[1], c[2]] or d.LOTAIR[c[0], c[1], c[2]] or ((d.PADK[c[1], c[2]] == 3 or d.ROAD0[c[1], c[2]]) and c[0] <= y + 9)]
            if len(bad) > 0.10 * len(cells) or any(c[1] == zi and c[2] == xi and c[0] <= y + 3 for c in bad): return False
            bs = {c[:3] for c in bad}
            for c in cells:
                if c[:3] not in bs: v.T[c[0], c[1], c[2]] = v.id(c[3])
            v.T[y, zi, xi] = v.id('dirt'); d.planted.append((X, y + v.y0 + 1, Z, t[0][3])); return True

    def meadow(d, hed):
        """a little grass on the new green"""
        v = d.v; rng = np.random.default_rng(5); g = v.id(STYLE['grass'])
        for zi, xi in np.argwhere(((d.WORK & (d.PADK != 3)) | d.COVER) & ~d.SURFLOT & ~hed).tolist():
            y = int(d.H[zi, xi])
            if v.T[y, zi, xi] == g and v.T[y + 1, zi, xi] == 0 and not d.PROT[y + 1, zi, xi]:
                q = rng.random()
                if q < .16: v.T[y + 1, zi, xi] = v.id('short_grass')
                elif q < .19: v.T[y + 1, zi, xi] = v.id('fern')


def b_y(d, X, Z): return int(d.H[Z - d.v.z0, X - d.v.x0]) + d.v.y0
