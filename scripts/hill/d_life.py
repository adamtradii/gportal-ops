#!/usr/bin/env python3
"""d_life.py - small things against the walls, the marks of the building lots, lamps until no floor cell is darker than 8, the sealing of water, lava, sand, gravel and hollows, and the final checks."""
from d_core import *

SOIL = {'minecraft:grass_block', 'minecraft:dirt', 'minecraft:coarse_dirt', 'minecraft:rooted_dirt', 'minecraft:podzol', 'minecraft:mycelium', 'minecraft:moss_block', 'minecraft:farmland', 'minecraft:mud'}


class Life:
    def life(d):
        v = d.v
        for r in d.roads:                                             # a road that ends in front of a wall ends with a barrier
            for key, a in (('barrier0', 1.0), ('barrier1', r['end'] - 1.0)):
                if not r.get(key): continue
                c = sorted((int(z) + v.z0, int(x) + v.x0) for z, x in np.argwhere(r['mask'] & (np.abs(r['along'] - a) < .5))); d.barrier([(x, int(d.fy[z - v.z0, x - v.x0]) + v.y0 + 1, z) for z, x in c], 'lantern[hanging=false,waterlogged=false]')
        p = LAY.PARKING
        for z in p['rows']: d.Fb(p['x0'], 68, z, p['x1'], 68, z, 'white_concrete')
        for kind, x, z, f in LAY.LIFE:
            if kind in ('truck', 'jeep', 'crates'): d.blueprint({'truck': 'decorations/base/parked_truck', 'jeep': 'decorations/base/parked_jeep', 'crates': 'decorations/base/crate_stack'}[kind], x, z, f)
            else: d.small(kind, x, z, f)
        for x, y, z, f, t in LAY.SIGNS: d.sign(x, y, z, 'oak_wall_sign[facing=%s,waterlogged=false]' % f, t)

    def free_for(d, x, y, z):
        """may a small thing stand in this cell? finished air, no lot, no road, not where a vehicle passes"""
        v = d.v; q = (y - v.y0, z - v.z0, x - v.x0)
        return v.inside(x, y, z) and d.A[q] and not d.LOTAIR[q] and not d.SWEPT[q] and not d.PROT[q] and not d.roadmask[q[1], q[2]]

    def blueprint(d, name, x, z, f):
        """a decoration of the owner's pack, its first layer above the floor"""
        b = RS.load_blueprint(name); r = RS.FRONT[f]; arr = np.rot90(b['arr'], -r, axes=(1, 2)) if r else b['arr']; skip = ('structurize:', 'minecolonies:', 'minecraft:air'); g = b['ground'] or 0; cells = []
        for y, zz, xx in np.argwhere(arr >= 0).tolist():
            st = b['pal'][arr[y, zz, xx]]
            if st.startswith(skip) or y <= g: continue                    # the finished floor is its ground
            cells.append((x + xx, 69 + y - g - 0, z + zz, RS.rotate_state(st, r)))
        lo = min(c[1] for c in cells); cells = [(a, y - lo + 69, c, s) for a, y, c, s in cells]; bad = [c for c in cells if not d.free_for(*c[:3])]
        if bad: d.notes.append('%s at %d %d left out: %d of %d cells are not free, e.g. %s' % (name, x, z, len(bad), len(cells), bad[0])); return
        for a, y, c, s in cells: d.S_(a, y, c, s)

    def small(d, kind, x, z, f):
        put = []; along = (1, 0) if f in 'ns' else (0, 1)
        P = lambda i, y, st, j=0: put.append((x + along[0] * i + (0 if f in 'ns' else j), 69 + y, z + along[1] * i + (j if f in 'ns' else 0), st)); face = {'n': 'north', 's': 'south', 'e': 'east', 'w': 'west'}[f]
        if kind == 'barrels':
            for i, y, o in ((0, 0, 'up'), (1, 0, face), (2, 0, 'up'), (0, 1, face), (1, 1, 'up')): P(i, y, 'barrel[facing=%s,open=false]' % o)
        elif kind == 'bench':
            for i, st in enumerate(('crafting_table', 'smithing_table', 'stonecutter[facing=%s]' % face, 'polished_deepslate', 'barrel[facing=up,open=false]')): P(i, 0, st)
            P(3, 1, 'lantern[hanging=false,waterlogged=false]')
        elif kind == 'sandbags':
            for i in range(7):
                P(i, 0, 'mud_bricks', 3)
                if i % 2 == 0: P(i, 1, SLAB('mud_brick_slab'), 3)
            for j in (1, 2): P(0, 0, 'mud_bricks', j); P(6, 0, 'mud_bricks', j)
            P(3, 0, 'barrel[facing=up,open=false]', 1)
        bad = [c for c in put if not d.free_for(*c[:3])]
        if bad: d.notes.append('%s at %d %d left out: %s is not free' % (kind, x, z, bad[0][:3])); return
        for a, y, c, st in put: d.S_(a, y, c, st)

    # ------------------------------------------------------------------ building lots: a yellow block where the hut block will stand, the name on it
    def lotmarks(d):
        rot = {'s': 0, 'w': 4, 'n': 8, 'e': 12}; d.MARK = []
        for q in d.lots:
            x, y, z = q['hut']; e = q['e']; w = e['name_on_base'].split(); lines = ['', '']; i = 0
            for t in w:
                if len(lines[i]) + len(t) + 1 > 15 and lines[i]: i = min(i + 1, 1)
                lines[i] = (lines[i] + ' ' + t).strip()
            d.S_(x, y, z, 'yellow_concrete'); d.sign(x, y + 1, z, 'oak_sign[rotation=%d,waterlogged=false]' % rot[e['front']], ['BUILDING PLACE'] + lines); d.MARK += [(x, y, z), (x, y + 1, z)]

    # ------------------------------------------------------------------ light
    def lamps(d):
        """adds lamps in the floor, on a regular lattice first, until every floor cell of the finished spaces has block light 8 or more"""
        v = d.v; ok = d.fy >= 0; zz, xx = np.nonzero(ok); yy = d.fy[zz, xx]; crop = v.sc; lamp = v.id(STYLE['lamp'])
        def level(): L = R.light_levels(crop); return L[yy + 1, zz, xx]
        free = np.array([v.cls()[v.T[y + 1, z, x]] == C_AIR for y, z, x in zip(yy, zz, xx)]); pos = {(int(z), int(x)): i for i, (z, x) in enumerate(zip(zz, xx))}; road = d.roadmask[zz, xx]; al8 = d.al8[zz, xx]; ax = d.axis_x()[zz, xx]
        ac = np.where(ax, zz + v.z0, xx + v.x0); lat = ((al8 == 0) & (ac % 6 == 0)) | ((al8 == 4) & (ac % 6 == 3)); L = level(); n = 0; d.floorlamps = []
        for rnd in range(9):
            dark = free & (L < 8)
            if not dark.any(): break
            if rnd == 0: c = [i for i in np.nonzero(lat & ~road & (v.T[yy, zz, xx] != lamp))[0] if any(dark[pos[q]] for q in ((zz[i] + a, xx[i] + b) for a in range(-6, 7) for b in range(-6 + abs(a), 7 - abs(a))) if q in pos)]
            else:                                                     # what is left: one lamp at a time where it lights most dark cells
                c = []; left = {(int(zz[i]), int(xx[i])) for i in np.nonzero(dark)[0]}
                while left and len(c) < 200:
                    best = None; cand = {(z + a, x + b) for z, x in left for a in range(-3, 4) for b in range(-3 + abs(a), 4 - abs(a))}
                    for q in cand:
                        i = pos.get(q)
                        if i is None or not free[i] or d.PROT[yy[i], q[0], q[1]] or v.T[yy[i], q[0], q[1]] == lamp: continue
                        g = sum(1 for t in left if abs(t[0] - q[0]) + abs(t[1] - q[1]) <= 4) - (3 if road[i] else 0)
                        if best is None or (g, -q[0], -q[1]) > best[0]: best = ((g, -q[0], -q[1]), q)
                    if best is None: break
                    q = best[1]; c.append(pos[q]); left = {t for t in left if abs(t[0] - q[0]) + abs(t[1] - q[1]) > 4}
            for i in c:
                if not d.PROT[yy[i], zz[i], xx[i]]: v.T[yy[i], zz[i], xx[i]] = lamp; d.floorlamps.append((int(xx[i]) + v.x0, int(yy[i]) + v.y0, int(zz[i]) + v.z0)); n += 1
            L = level()
        # the same once more with the thirteen houses standing: they cover the lamps under them and leave narrow lanes along the walls
        inlot = np.zeros((v.nz, v.nx), bool); house = v.zeros()
        for q in d.lots:
            r = q['rect']; v.box(house, [r[0], q['floor'] - 1, r[1], r[2], q['y1'], r[3]])
            if q['e']['where'] == 'underground': inlot[r[1] - v.z0:r[3] - v.z0 + 1, r[0] - v.x0:r[2] - v.x0 + 1] = True
        ins = d.A | d.REC; k_ = v.cls()[v.T]; air = np.isin(k_, [C_AIR, C_PLANT]); st_ = ins & air & sh(air, 1) & sh(~np.isin(k_, [C_AIR, C_PLANT, C_WATER, C_LAVA]), -1) & ~inlot[None]; sy, sz, sx = np.nonzero(st_); m = 0
        for rnd in range(8):
            keep = v.T.copy(); v.T[house] = v.id('stone'); Lh = R.light_levels(crop)[sy, sz, sx]; v.T[:] = keep; bad = Lh < 8
            if not bad.any(): break
            left = {(int(a), int(b), int(c)) for a, b, c in zip(sz[bad], sx[bad], sy[bad])}; c = []
            while left and len(c) < 60:
                best = None
                for q in {(z + a, x + b) for z, x, _ in left for a in range(-3, 4) for b in range(-3 + abs(a), 4 - abs(a))}:
                    i = pos.get(q)
                    if i is None or not free[i] or inlot[q] or d.PROT[yy[i], q[0], q[1]] or v.T[yy[i], q[0], q[1]] == lamp: continue
                    g = sum(1 for t in left if abs(t[0] - q[0]) + abs(t[1] - q[1]) <= 4) - (3 if road[i] else 0)
                    if best is None or (g, -q[0], -q[1]) > best[0]: best = ((g, -q[0], -q[1]), q)
                if best is None: break
                q = best[1]; c.append(pos[q]); left = {t for t in left if abs(t[0] - q[0]) + abs(t[1] - q[1]) > 4}
            if not c: break
            for i in c: v.T[yy[i], zz[i], xx[i]] = lamp; d.floorlamps.append((int(xx[i]) + v.x0, int(yy[i]) + v.y0, int(zz[i]) + v.z0)); m += 1
        d.notes.append('lamps added for the lanes beside the houses: %d; standing places under light 8 with all houses standing: %d of %d %s' % (m, bad.sum(), len(bad), [(int(c) + v.x0, int(a) + v.y0, int(b) + v.z0, int(l)) for a, b, c, l in zip(sy[bad], sz[bad], sx[bad], Lh[bad])][:8])); L = level()
        dark = free & (L < 8); d.dark = [(int(xx[i]) + v.x0, int(yy[i]) + 1 + v.y0, int(zz[i]) + v.z0, int(L[i])) for i in np.nonzero(dark)[0]]
        d.notes.append('floor cells %d, lamps added in the floor %d, cells still under light 8: %d %s' % (free.sum(), n, len(d.dark), d.dark[:6]))

    # ------------------------------------------------------------------ seals
    def seals(d):
        v = d.v; T = v.T; B = v.B; k = d.k; stone = v.id(STYLE['seal']); used = d.A | d.REC | d.RREC | d.OPEN
        for q in d.HOLE: used[q[1] - v.y0, q[2] - v.z0, q[0] - v.x0] = True
        core = used | d.SOLID; ok = ~d.PROT & ~used; under = d.Y <= d.gh[None] - 1; near3 = grow(d.A | d.REC | d.RREC | d.SOLID, 3) & ~core & ok & under
        bad = np.isin(k, [C_WATER, C_LAVA, C_OTHERFLUID, C_GRAV]) & near3 & (T == B); hol = np.isin(k, [C_AIR, C_PLANT]) & grow(d.SOLID, 1) & near3 & (T == B); T[bad | hol] = stone; d.seal_n = [int(bad.sum()), int(hol.sum())]
        # nothing may flow or fall because of the work: looked at from every changed cell outwards until nothing is left to do
        SIX = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)); add = [0, 0, 0]; todo_y = v.ny - 1
        for rnd in range(40):
            kt = v.cls()[T]; ch = T != B; touch = ch.copy()
            for q in SIX: touch |= sh(ch, *q)
            solid = ~np.isin(kt, [C_AIR, C_WATER, C_LAVA, C_OTHERFLUID, C_PLANT, C_SOFT]); fluid = np.isin(kt, [C_WATER, C_LAVA]); lvl = np.array([('level=0' in s or 'level' not in s) for s in v.states]); source = lvl[T]
            hang = (kt == C_GRAV) & ~sh(solid, -1) & touch & ~d.PROT
            hang |= (kt == C_GRAV) & sh(hang, -1) & ~d.PROT                                       # sand or gravel over sand or gravel that will turn to stone
            flow = fluid & ~source & touch & ~d.PROT & ~used                                        # flowing water beside the work: closed
            wet = fluid & source & touch; opened = np.zeros_like(wet)
            for q in SIX[1:]: opened |= (kt == C_AIR) & sh(wet, *[-a for a in q])
            opened |= (kt == C_AIR) & sh(wet, 1); plug = opened & ~used & ~d.PROT
            if (opened & used & ~d.OPEN).any() and rnd == 0: d.notes.append('water or lava touches a finished space: %s' % v.pos(opened & used & ~d.OPEN)[:4])
            m = hang | flow | plug
            if not m.any(): break
            T[m] = stone; add = [add[0] + int(hang.sum()), add[1] + int(flow.sum()), add[2] + int(plug.sum())]
        d.seal_n += add
        # plants whose ground changed go too, so that nothing pops off and lies about
        kt = v.cls()[T]; soil = np.array([base(s) in SOIL or klass(s) in (C_LEAF, C_LOG) for s in v.states])[T]; pl = (kt == C_PLANT) & (T == B) & ~d.PROT; dead = pl & sh(T != B, -1) & ~sh(soil, -1); dead |= pl & sh(dead, -1)
        lich = pl & v.sc.named(['glow_lichen', 'vine'])[B]; nb = np.zeros_like(lich)
        for q in SIX: nb |= sh(T != B, *q)
        dead |= lich & nb; T[dead] = 0; d.seal_n.append(int(dead.sum())); d.orphans()

    def orphans(d):
        """leaves that lose their trunk through the work would wither one by one and drop saplings: they go at once"""
        v = d.v; SIX = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)); wild = np.array(['persistent=false' in s for s in v.states])
        def fed(W):
            k = v.cls()[W]; leaf = k == C_LEAF; cur = np.array([base(s).endswith(('_log', '_wood')) for s in v.states])[W]
            for _ in range(6):
                n = cur.copy()
                for q in SIX: n |= sh(cur, *q) & leaf
                cur = n
            return cur & leaf
        lost = (v.cls()[v.T] == C_LEAF) & wild[v.T] & ~fed(v.T) & fed(v.B); left = lost & (d.PROT | (d.xx[None] > -1141)); lost &= ~left; v.T[lost] = 0
        if lost.any() or left.any(): d.notes.append('leaves without a trunk taken away: %d, left on protected places: %d %s' % (lost.sum(), left.sum(), v.pos(left)[:4]))

    # ------------------------------------------------------------------ last look
    def finish(d):
        v = d.v; T = v.T; B = v.B; T[d.PROT] = B[d.PROT]
        full = np.array([klass(s) in (C_BUILT, C_GROUND, C_GRAV, C_LOG) and not re.search(r'_(wall|stairs|fence|pane|bars|trapdoor|door|sign|button)(\[|$)|chain|lantern|type=top', s) for s in v.states])       # grass under a whole block or a bottom slab turns to dirt anyway
        dark = np.isin(T, [i for i, s in enumerate(v.states) if base(s) == 'minecraft:grass_block']) & sh(full[T], 1) & ((T != B) | sh(T != B, 1)) & ~d.PROT; T[dark] = v.id('dirt'); d.notes.append('grass under new blocks set to dirt: %d' % dark.sum())
        kt = v.cls()[T]; free = np.isin(kt, [C_AIR, C_SOFT, C_PLANT]); say = d.notes.append; ch = T != B
        q = d.SWEPT & ~free & ~d.PROT; d.checks = dict(vehicle_hits=v.pos(q)[:20])
        lot = d.LOTAIR.copy()
        for p in d.MARK: lot[p[1] - v.y0, p[2] - v.z0, p[0] - v.x0] = False
        d.checks['things_in_lots'] = [(p, v.get(*p)) for p in v.pos(lot & ~np.isin(kt, [C_AIR]) & (d.YW > 69))[:20]]
        d.checks['dark_cells'] = d.dark[:20]; d.checks['changed_east_of_-1141'] = int((ch & (d.xx[None] > -1141)).sum()); d.checks['changed_road_cells'] = int((ch & d.ROAD0[None] & (d.YW >= 64)).sum()); d.checks['changed_airbase'] = int((ch & d.F0[None]).sum())
        loose = (kt == C_GRAV) & ch; d.checks['new_sand_or_gravel'] = int(loose.sum())
        for a, b in d.checks.items():
            if b: say('CHECK %s: %s' % (a, b if not isinstance(b, list) else b[:6]))
