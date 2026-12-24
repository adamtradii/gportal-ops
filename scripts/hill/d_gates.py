#!/usr/bin/env python3
"""d_gates.py - the gates: a wall of concrete with a black and yellow frame two blocks thick, the name in letters above, lamps and a small steel door beside; the closed north gate;
and the earth over every built roof, so that the gates sit in the hill and not in a box."""
from d_core import *


class Gates:
    def gates(d):
        d.WINGS = []
        for g in LAY.GATES:
            s = next(q for q in d.sp if q.id == g['door']); b = s.box; d.gate_east(b[3], b[2], b[5], b[4], g, 2)
        d.north_gate(); d.forecourt()

    def forecourt(d):
        """the strip of natural ground between the main gate and the plates of the yard gets the paving of the drive, as wide as the gate; what the owner placed there stays"""
        v = d.v; q = LAY.STRIP; road = next(r for r in d.roads if r['name'] == 'Main drive'); kept = []
        for z, x in np.argwhere(d.STRIP).tolist():
            X, Z = x + v.x0, z + v.z0; now = v.was(X, 68, Z)
            if d.PROT[v0(v, 68), z, x]: kept.append((base(now), X, 68, Z)); continue
            nb = [v.was(X + a, 68 + b, Z + c) for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
            m_ = [q_ for q_ in nb if klass(q_) in (C_BUILT, C_SOFT) and base(q_) not in ('create:industrial_iron_block', 'minecraft:cobblestone', 'minecraft:oak_planks')]
            if m_: kept.append(('natural ground, it touches ' + base(m_[0]), X, 68, Z)); continue          # the pumpjack and its shafts: not even their neighbours are touched
            al = int(math.floor(road['path'][0][0] - X + 1e-3)); mark = Z == 4858 and al % 8 in (2, 3, 4)
            d.S_(X, 68, Z, 'smooth_stone' if Z in (q['z0'], q['z1']) else 'yellow_concrete' if mark else 'polished_deepslate')
            if Z in (q['z0'], q['z1']) and al % 4 == 0 or Z == 4858 and al % 8 == 7: d.S_(X, 68, Z, STYLE['lamp'])
            if klass(v.was(X, 67, Z)) in LOOSE + [C_GRAV]: d.S_(X, 67, Z, STYLE['fill'])
            elif base(v.was(X, 67, Z)) == 'minecraft:grass_block': d.S_(X, 67, Z, STYLE['fill'])
            if klass(v.was(X, 69, Z)) == C_PLANT: d.S_(X, 69, Z, 'air')
        d.kept += [['placed block in the strip before the main gate', *k[1:], k[0]] for k in kept]

    def gate_east(d, xf, z0, z1, y1, g, deep):
        """a gate whose face looks east at x = xf: opening rows z0..z1, y 69..y1"""
        ST = STYLE; p = g['post']; t0, t1 = g['span']; top = g['top']; v = d.v; fy = y1 + p; hz = lambda a, y: 'yellow_concrete' if ((a + y) // 2) % 2 == 0 else 'black_concrete'
        for z in range(t0, t1 + 1):
            pil = z in (t0, t0 + 1, t1 - 1, t1)
            for y in range(69, top + 1):
                if z0 <= z <= z1 and y <= y1: continue
                fr = z0 - p <= z <= z1 + p and y <= fy
                if y > fy: front = ST['rib'] if pil or y == top else ST['board'] if t0 + 3 <= z <= t1 - 3 else ST['concrete2']
                else: front = hz(z, y) if fr else ST['rib'] if pil or y <= 70 else ST['wing'] if y <= 76 else ST['concrete'] if y <= fy - 1 else ST['field2']
                hidden = d.kt(xf + 1, y, z) not in (C_AIR, C_PLANT, C_LEAF, C_LOG, C_WATER) and d.kt(xf + 1, y + 1, z) not in (C_AIR, C_PLANT, C_LEAF, C_LOG)
                if not hidden or fr: d.S_(xf, y, z, front)
                for u in range(1, deep):
                    if fr: d.S_(xf - u, y, z, hz(z, y) if u == deep - 1 and deep > 2 else ST['rib'])
                    elif u < 2 or y <= y1 + 1: d.S_(xf - u, y, z, ST['concrete2'])
            d.S_(xf, top + 1, z, ST['cap'])
        cols = [(z - v.z0, xf - v.x0) for z in range(t0 + 3, t1 - 2)]; d.text(g['name'], cols, fy + 6 - v.y0, -1, 0)
        for z in (z0 - p - 2, z1 + p + 2):                            # a lamp on each side, framed
            for y in (72, 73, 74, 75): d.S_(xf, y, z, ST['lamp'] if y in (73, 74) else ST['rib'])
            for z_ in (z - 1, z + 1):
                if not (z0 - p <= z_ <= z1 + p): d.Fb(xf, 72, z_, xf, 75, z_, ST['rib'])
        for z in range(z0 + (z1 - z0) % 4 // 2 + 0, z1 + 1, 4): d.S_(xf - 1, y1 + 1, z, ST['lamp'])                       # lamps in the lintel, shining down on the threshold
        d.sign(xf - 1, 71, z1, 'oak_wall_sign[facing=north,waterlogged=false]', g['sign'])
        if g['door'] == LAY.BOARD_END['door']: d.Fb(xf - 1, LAY.BOARD_END['y0'], LAY.BOARD_END['z'], xf - 1, LAY.BOARD_END['y1'], LAY.BOARD_END['z'], ST['rib'])
        if g['door'] == 'D2': d.man_door_straight(xf, g['man'], deep)
        else: d.man_door_room(xf, g['man'], z1)

    def door(d, x, z, room_side):
        """a steel door that closes a passage running east-west; stone buttons on both sides open it"""
        for h, y in (('lower', 69), ('upper', 70)): d.S_(x, y, z, 'iron_door[facing=west,half=%s,hinge=left,open=false,powered=false]' % h)
        d.S_(x + 1, 70, z, 'stone_button[face=wall,facing=north,powered=false]'); d.S_(x - 1, 70, z + 1, 'stone_button[face=wall,facing=west,powered=false]')

    def man_door_straight(d, xf, z, deep):
        """a passage one wide through the pier beside the gate"""
        ST = STYLE
        for x in range(xf - deep + 1, xf + 1):
            for z_ in (z - 1, z + 1): d.Fb(x, 68, z_, x, 72, z_, ST['concrete2'])
            d.S_(x, 68, z, ST['field2']); d.S_(x, 69, z, 'air'); d.S_(x, 70, z, 'air'); d.S_(x, 71, z, ST['rib']); d.HOLE.append((x, 69, z)); d.HOLE.append((x, 70, z))
        for z_ in (z - 1, z + 1): d.Fb(xf, 69, z_, xf, 71, z_, ST['rib'])
        d.door(xf - 1, z, None); d.S_(xf - deep + 1, 71, z, ST['lamp']); d.S_(xf, 72, z, ST['lamp'])

    def man_door_room(d, xf, z, z1):
        """a small guard room beside the drive: steel door outside, open doorway to the drive"""
        ST = STYLE; x0, x1, a0, a1 = xf - 5, xf - 2, z1 + 2, z1 + 5
        d.Fb(x0 - 1, 68, a0 - 1, x1 + 1, 73, a1 + 1, ST['wing']); d.Fb(x0, 68, a0, x1, 68, a1, ST['field2']); d.Fb(x0, 72, a0, x1, 72, a1, ST['concrete2']); d.Fb(x0, 69, a0, x1, 71, a1, 'air')
        d.Fb(x0, 69, a0 - 1, x0 + 1, 70, a0 - 1, 'air'); d.Fb(x0 - 1, 71, a0 - 1, x0 + 2, 71, a0 - 1, ST['rib'])
        for x in range(x0, x1 + 1):
            for zz in range(a0, a1 + 1): d.HOLE += [(x, y, zz) for y in (69, 70, 71)]
        d.HOLE += [(x, y, a0 - 1) for x in (x0, x0 + 1) for y in (69, 70)]
        for x in (xf, xf - 1): d.S_(x, 69, z, 'air'); d.S_(x, 70, z, 'air'); d.S_(x, 68, z, ST['field2']); d.S_(x, 71, z, ST['rib']); d.HOLE += [(x, 69, z), (x, 70, z)]
        for z_ in (z - 1, z + 1): d.Fb(xf, 69, z_, xf, 71, z_, ST['rib'])
        d.door(xf - 1, z, None); d.S_(xf, 72, z, ST['lamp']); d.Fb(x0 + 1, 72, a0 + 1, x0 + 2, 72, a0 + 2, ST['lamp'])
        d.S_(x0, 69, a1, 'barrel[facing=up,open=false]'); d.S_(x0, 69, a1 - 1, 'crafting_table'); d.S_(x0 + 1, 69, a1, STAIR('spruce_stairs', 'south')); d.S_(x0 + 2, 69, a1, STAIR('spruce_stairs', 'south'))
        d.sign(x0, 71, a1, 'oak_wall_sign[facing=east,waterlogged=false]', ['Guard room', 'East gate'])

    def north_gate(d):
        """the closed gate at the north end of tunnel 1: two steel leaves in a black and yellow frame, seen from inside and from the cutting outside"""
        v = d.v; z = LAY.T1_FIRST_ROW - 1; ST = STYLE; x0, x1 = -1236, -1217; m0, m1 = -1233, -1220; mid = (-1227, -1226)
        for x in range(x0 - 1, x1 + 2):
            for y in range(68, 83):
                for zz in (z, z - 1):
                    if y >= 80 and d.ground_y(x, zz) >= y + 1: continue
                    leaf = m0 <= x <= m1 and 69 <= y <= 76; fr = m0 - 2 <= x <= m1 + 2 and 69 <= y <= 78
                    if leaf: st = 'iron_block' if x in (m0, m1) + mid or y in (69, 73, 76) else ('yellow_concrete' if (x + y) % 4 < 2 else 'black_concrete') if y in (70,) else ST['concrete']
                    elif fr: st = 'yellow_concrete' if ((x + y) // 2) % 2 == 0 else 'black_concrete'
                    else: st = ST['rib'] if x in (x0 - 1, x0, x1, x1 + 1) or y <= 70 or y >= 81 else ST['wing']
                    d.S_(x, y, zz, st)
        for x in range(x0 - 1, x1 + 2):
            if d.ground_y(x, z - 1) < 83: d.S_(x, 83, z - 1, ST['cap'])
        for x in (m0 - 3, m1 + 3):
            for y in (73, 74): d.S_(x, y, z, ST['lamp']); d.S_(x, y, z - 1, ST['lamp'])
        d.sign(-1218, 71, z + 1, 'oak_wall_sign[facing=south,waterlogged=false]', ['NORTH GATE', 'closed for now', 'more rooms later'])
        # the small steel door like the ones beside the other two gates: a recess outside (row z - 1) with a button, the door in row z, a button on the inner face. Outside is north
        X = LAY.NORTH_DOOR['x']
        for y in (69, 70): d.S_(X, y, z - 1, 'air'); d.S_(X, y, z, 'iron_door[facing=south,half=%s,hinge=left,open=false,powered=false]' % ('lower' if y == 69 else 'upper')); d.HOLE += [(X, y, z - 1), (X, y, z)]
        d.S_(X, 70, z - 1, 'stone_button[face=wall,facing=west,powered=false]'); d.S_(X - 1, 70, z + 1, 'stone_button[face=wall,facing=south,powered=false]')
        fx, fy, fz = LAY.NORTH_DOOR['floor']
        if klass(v.was(fx, fy, fz)) == C_AIR: d.S_(fx, fy, fz, 'stone')
        lx, a, b, lz = LAY.NORTH_LADDER
        for y in range(a, b + 1):
            if klass(v.was(lx, y, lz - 1)) == C_GROUND and klass(v.was(lx, y, lz)) == C_AIR: d.S_(lx, y, lz, 'ladder[facing=south,waterlogged=false]')
            else: d.notes.append('CHECK no ladder at %d %d %d: %s in front of %s' % (lx, y, lz, v.was(lx, y, lz), v.was(lx, y, lz - 1)))
        n = 0
        for x0_, y0_, z0_, x1_, y1_, z1_ in LAY.FILLS:
            for x in range(x0_, x1_ + 1):
                for y in range(y0_, y1_ + 1):
                    for zz in range(z0_, z1_ + 1):
                        if klass(v.was(x, y, zz)) == C_AIR and v.get(x, y, zz) == v.was(x, y, zz): n += d.S_(x, y, zz, 'stone')
        d.notes.append('slit over the roof of tunnel 2 filled with stone: %d cells' % n)

    def crevices(d):
        """a lid of earth with grass over the deep openings in LAY.CREVICES, level with the ground round them; the caves below stay as they are"""
        if not LAY.CREVICES: return
        v = d.v; T = v.T; k = v.cls()[T]; sol = np.isin(k, [C_GROUND, C_GRAV, C_BUILT]); top = np.where(sol.any(0), v.ny - 1 - np.argmax(sol[::-1], 0), 0)
        def mx(a, r):
            for _ in range(r): p = np.pad(a, 1, mode='edge'); a = np.max([p[1 + i:p.shape[0] - 1 + i, 1 + j:p.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)
            return a
        c = -mx(-mx(top, 4), 4); zone = np.zeros(top.shape, bool)
        for x0, z0, x1, z1 in LAY.CREVICES: zone[z0 - v.z0:z1 - v.z0 + 1, x0 - v.x0:x1 - v.x0 + 1] = True
        need = zone & (c - top >= 3) & ~d.F0 & ~d.ROAD0; h = np.where(need, c, top); d.fell(need); n = 0; grass, dirt = v.id(STYLE['grass']), v.id(STYLE['fill'])
        for z, x in np.argwhere(need).tolist():
            low = min(int(h[z + a, x + b]) for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0))) - 1
            for y in range(int(h[z, x]), min(int(h[z, x]) - 2, low) - 1, -1):
                if d.PROT[y, z, x] or klass(v.states[T[y, z, x]]) not in (C_AIR, C_PLANT, C_LEAF, C_LOG): continue
                T[y, z, x] = grass if y == h[z, x] else dirt; n += 1
            for y in range(int(h[z, x]) + 1, int(h[z, x]) + 3):
                if klass(v.states[T[y, z, x]]) == C_PLANT and not d.PROT[y, z, x]: T[y, z, x] = 0
        d.notes.append('crevices on top of the hill closed: %d columns, %d blocks' % (need.sum(), n))

    # ------------------------------------------------------------------ earth over the built roofs
    def cover(d):
        """raises the ground over every roof that lies bare, in one soft surface from the hill down to the back of the gate fronts"""
        v = d.v; T = v.T; used = d.A | d.REC | d.RREC; body = used | d.SOLID; near = used.any(0); rtop = np.where(body.any(0), v.ny - 1 - np.argmax(body[::-1], 0), -1); need = (rtop >= 0) & (d.gh < rtop + 2) & grow2(near, 1)
        x, z = d.xx, d.zz; H = d.gh.astype(float); iy = lambda y: y - v.y0
        # where earth may be laid at all: behind the gate fronts, round the mouth and round the north end; never in the yard, on roads, against the old house
        zone = np.zeros_like(need); zone |= (x >= -1240) & (x <= -1197) & (z >= 4828) & (z <= 4878); zone |= (x >= -1184) & (x <= -1165) & (z >= 4768) & (z <= 4804); zone |= (x >= -1240) & (x <= -1213) & (z >= 4693) & (z <= 4706)
        zone &= ~d.F0 & ~d.ROAD0; house = (np.isin(d.k, [C_BUILT]) & (d.Y > d.gh[None] - 2) & (d.zz[None] > 4872)).any(0); zone &= ~grow2(house, 2)
        fix = np.full(need.shape, -1.0)
        for g in LAY.GATES:
            s = next(q for q in d.sp if q.id == g['door']); xf = s.box[3]; t0, t1 = g['span']; back = (x == xf - 1 - (1 if g['door'] == 'D1' else 0)) & (z >= t0 + 1) & (z <= t1 - 1); fix[back & zone] = iy(g['top'] - 1)
        free = zone & (need | (fix >= 0)); reach = free.copy()
        for _ in range(11): reach = reach | (grow2(reach, 1) & zone & (d.gh < iy(86)))
        lowb = np.where(need, rtop + 2, -1).astype(float); hold = zone & reach & ~(fix >= 0); cur = np.where(fix >= 0, fix, np.maximum(H, lowb)); base_ = H.copy()
        for _ in range(600):                                          # soft surface between the untouched hill, the backs of the gate fronts and the lowest cover over the roofs
            p = np.pad(cur, 1, mode='edge'); av = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4; cur = np.where(hold, np.maximum(av, np.maximum(base_, lowb)), cur)
        rng = np.random.default_rng(3); n = rng.random(cur.shape); 
        for _ in range(3): p = np.pad(n, 1, mode='edge'); n = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + p[1:-1, 1:-1]) / 5
        n = (n - n.mean()) / n.std() * .35; new = np.where(hold, np.floor(cur + n + .5), np.where(fix >= 0, fix, d.gh)).astype(int); new = np.maximum(new, d.gh); new = np.where(need & zone, np.maximum(new, rtop + 1), new)
        m = zone & (reach | (fix >= 0)) & (new > d.gh); d.H = d.gh.copy(); d.H[m] = new[m]; d.COVER = m
        if (need & ~m & ~zone).any(): d.notes.append('bare roof columns outside the earth zones: %d, e.g. %s' % ((need & ~m & ~zone).sum(), [(int(q[1]) + v.x0, int(q[0]) + v.z0) for q in np.argwhere(need & ~m & ~zone)[:5]]))
        d.raise_ground(m)
        # side walls beside the main gate where the earth ends at the yard: they step down with the ground
        for g in LAY.GATES:
            s = next(q for q in d.sp if q.id == g['door']); xf = s.box[3]; t0, t1 = g['span']
            if g['door'] == 'D1': continue
            for z_ in list(range(4836, t0)) + list(range(t1 + 1, 4884)):
                h = int(d.H[z_ - v.z0, xf - 1 - v.x0]) + v.y0; f = min(d.ground_y(xf + 1, z_), d.ground_y(xf, z_)); 
                if h <= f: continue
                for y in range(f, h + 1): d.S_(xf, y, z_, STYLE['rib'] if (z_ - t0) % 6 == 0 or y in (69, 70) else STYLE['wing'])
                d.S_(xf, h + 1, z_, STYLE['cap'])

    def raise_ground(d, m):
        """lays earth on the columns m up to d.H: dirt, grass on top; what grew there goes, whole trees with it"""
        v = d.v; T = v.T; d.fell(m); dirt, grass = v.id(STYLE['fill']), v.id(STYLE['grass']); filled = v.zeros(); body = d.A | d.REC | d.RREC | d.SOLID; k = v.cls()
        for z, x in np.argwhere(m).tolist():
            h = int(d.H[z, x]); y = h
            while y >= 0 and not body[y, z, x] and (y > d.gh[z, x] or (y == d.gh[z, x])):
                if d.PROT[y, z, x]: break
                if y == h: T[y, z, x] = grass
                elif y > d.gh[z, x] or base(v.states[T[y, z, x]]) == 'minecraft:grass_block': T[y, z, x] = dirt
                y -= 1
            for q in range(h + 1, min(h + 4, v.ny)):
                if k[v.B[q, z, x]] == C_PLANT and not d.PROT[q, z, x]: T[q, z, x] = 0

    # ------------------------------------------------------------------ trees
    def trees(d):
        """labels every tree: trunk (logs that touch) and the leaves nearest to it"""
        if hasattr(d, 'tree_of'): return
        v = d.v; k = d.k; log = (k == C_LOG); leaf = (k == C_LEAF); lab = np.zeros(k.shape, np.int32); d.tree_cells = {}; n = 0; todo = {tuple(q) for q in np.argwhere(log).tolist()}
        while todo:
            s = todo.pop(); n += 1; st = [s]; cells = [s]
            while st:
                y, z, x = st.pop()
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        for c in (-1, 0, 1):
                            q = (y + a, z + b, x + c)
                            if q in todo: todo.discard(q); st.append(q); cells.append(q)
            for q in cells: lab[q] = n
            d.tree_cells[n] = cells
        cur = lab.copy()
        for _ in range(6):                                            # leaves belong to the nearest trunk, at most 6 steps away
            nx = cur.copy()
            for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)): a = sh(cur, *q); w = (nx == 0) & leaf & (a > 0); nx[w] = a[w]
            cur = nx
        d.tree_of = cur; d.tree_base = {i: min(c) for i, c in d.tree_cells.items()}; d.felled = set()

    def fell(d, m, only_base=False):
        """takes away every tree whose trunk stands on (or passes through) the columns m, whole, with its leaves"""
        d.trees(); v = d.v; hit = set()
        for i, c in d.tree_cells.items():
            if i in d.felled: continue
            if any(m[z, x] for _, z, x in c if _ <= d.tree_base[i][0] + 3): hit.add(i)
        if hit:
            w = np.isin(d.tree_of, list(hit)) & ~d.PROT & np.isin(d.k, [C_LOG, C_LEAF]) & (v.T == v.B); v.T[w] = 0; d.felled |= hit
