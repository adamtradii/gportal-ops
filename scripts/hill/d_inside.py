#!/usr/bin/env python3
"""d_inside.py - the look of the halls: walls with ribs, set-back fields and number boards, the coffered roof with one straight row of lamps over every road, floors, road paint, brackets, arches."""
from d_core import *
RIB, PLI, DAD, LIN, FLD, FL2, COR, ROO, RED, RBM, LAM, BOA, DIG, CON = range(1, 15)


class Inside:
    # ------------------------------------------------------------------ walls and roof
    def linings(d):
        v = d.v; ST = STYLE; M = ST['module']; A = d.A; T = v.T; Y = d.Y; T[A & ~d.PROT] = v.id(AIR)
        skin = grow(A, 1) & ~A & ~d.OPEN & ~d.NOGO & ~(d.xx[None] > -1163); lo, hi = runs(A); d.lo, d.hi = lo, hi; d.SOLID = skin.copy()
        LOOK = d.LOOK = ['', ST['rib'], ST['plinth'], ST['dado'], ST['line'], ST['field'], ST['field2'], ST['cornice'], ST['roof'], ST['roof_edge'], ST['roof_beam'], ST['lamp'], ST['board'], ST['digit'], ST['concrete']]
        code = d.code = v.zeros(np.uint8); code[skin] = FLD; airn = np.zeros(A.shape, np.uint8)
        for dx, dz, nm in DIRS4: airn += sh(A, 0, dz, dx)
        corner = v.zeros()
        for a_, b_ in ((0, 1), (1, 2), (2, 3), (3, 0)): corner |= sh(A, 0, DIRS4[a_][1], DIRS4[a_][0]) & sh(A, 0, DIRS4[b_][1], DIRS4[b_][0])
        corner &= skin; near_corner = (sh(corner, 0, 1) | sh(corner, 0, -1) | sh(corner, 0, 0, 1) | sh(corner, 0, 0, -1)) & skin; d.corner = corner
        hang = skin & (np.cumsum(A, 0) > 0)                          # solid cells that hang over finished air (beams, the edge of a higher hall)
        rockish = d.natural | (np.isin(d.k, [C_AIR, C_WATER, C_LAVA, C_PLANT, C_LOG]) & (Y <= d.gh[None] - 3))
        d.REC = v.zeros(); d.bays = []; noset = grow(d.LOTAIR, 2) | grow(d.OPEN, 2) | d.POST; A1 = grow(A, 1, diag=False); alz, alx = (d.zz - LAY.RIB_Z) % M, (d.xx - LAY.RIB_X) % M
        for i, (dx, dz, nm) in enumerate(DIRS4):
            alongz = dz == 0                                         # a wall whose face looks east or west runs along z
            w = sh(A, 0, -dz, -dx) & skin; h = Y - sh(lo, 0, -dz, -dx, fill=-1); c = sh(hi, 0, -dz, -dx, fill=-1) - Y; tm = np.broadcast_to((alz if alongz else alx)[None], w.shape)
            rib = w & ((tm == 0) | corner | near_corner); one = w & (airn == 1)
            look = np.where(h <= 1, PLI, np.where(h <= 3, DAD, np.where(h == 4, LIN, np.where((c == 0) | (h == 9), COR, np.where(h > 9, FL2, FLD)))))
            code[w] = look[w]; code[rib] = RIB; hg = w & hang; code[hg] = np.where(sh(A, -1)[hg], RIB, CON)
            back = sh(rockish & ~d.PROT, 0, dz, dx); alone = ~sh(A1 & ~w, 0, dz, dx); r_ = one & ~rib & ~hang & (h >= 2) & (c >= 1) & (h <= 8) & back & alone & ~d.PROT & ~noset
            bay = {}
            for y, z, x in np.argwhere(r_).tolist(): bay.setdefault((((z + v.z0 - LAY.RIB_Z) if alongz else (x + v.x0 - LAY.RIB_X)) // M, x if dx else z), {}).setdefault((z, x), []).append(y)
            for (n, line), cols in sorted(bay.items()):
                hs = {tuple(q) for q in cols.values()}
                if len(cols) < 3 or len(hs) != 1: continue
                ys_ = sorted(next(iter(hs))); cs = sorted(cols); sp = int(d.ID[ys_[0], cs[0][0] - dz, cs[0][1] - dx])
                d.bays.append(dict(dir=i, dx=dx, dz=dz, nm=nm, bay=n, cols=cs, y0=ys_[0], y1=ys_[-1], space=d.sp[sp - 1].id if sp else '', whole=len(cs) == 7 and ys_[-1] - ys_[0] == 6, line=line))
        # number boards: every third whole bay of a wall, flush with the ribs, a dark field with white figures; all other bays are set back by one block
        run = {}; d.boards = []
        for b in d.bays: run.setdefault((b['dir'], b['line']), []).append(b)
        for q in run.values():
            w_ = [b for b in q if b['whole']]
            if len(w_) >= 2: d.boards += w_[1::3]
        ordr = {'T3': 0, 'T2': 1, 'W1': 1, 'H1': 2, 'T1': 3, 'H2': 4}; d.boards.sort(key=lambda b: (ordr.get(b['space'], 9), -b['bay'], b['dir'])); d.boardno = {id(b): i + 1 for i, b in enumerate(d.boards)}
        for b in d.bays:
            for z, x in b['cols']:
                if id(b) in d.boardno: code[b['y0']:b['y1'] + 1, z, x] = BOA
                else: d.REC[b['y0']:b['y1'] + 1, z, x] = True
        d.REC &= ~d.PROT; T[d.REC] = v.id(AIR); b2 = grow(d.REC, 1) & ~d.REC & ~A & ~d.OPEN & ~d.NOGO; d.SOLID |= b2; d.SOLID &= ~d.REC; code[b2 & (code == 0)] = FLD
        for b in d.bays:
            if id(b) in d.boardno: continue
            for z, x in b['cols']:
                f = int(lo[b['y0'], z - b['dz'], x - b['dx']])
                for y in range(b['y0'], b['y1'] + 1): h = y - f; code[y, z + b['dz'], x + b['dx']] = DAD if h <= 3 else LIN if h == 4 else FLD
        code[d.REC] = 0
        # the roof: beams at the ribs, a light frame round every field, a darker panel one block higher, one straight row of lamps over the middle of every road
        ax = d.axis_x(); d.al8 = np.where(ax, alx, alz); rf = sh(A, -1) & skin; rib = np.broadcast_to((d.al8 == 0)[None], rf.shape); code[rf] = RED; code[rf & rib] = RBM; inner = rf.copy()
        for q in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)): inner &= sh(rf, 0, *q)
        up = sh(d.natural | np.isin(d.k, [C_AIR, C_WATER, C_LAVA, C_PLANT, C_LEAF, C_LOG]), 1) & ~sh(d.PROT | d.PLUG, 1) & ~d.PLUG & ~d.PROT & ~sh(A, 2) & ~sh(d.POST, 1) & ~d.POST
        r2 = d.RREC = inner & ~rib & up; T[r2] = v.id(AIR); d.SOLID &= ~r2; b3 = grow(r2, 1) & ~A & ~r2 & ~d.REC & ~d.OPEN & ~d.NOGO; d.SOLID |= b3; code[r2] = 0; code[b3 & (code == 0)] = ROO; code[sh(r2, -1) & b3] = ROO
        lampcol = np.zeros((v.nz, v.nx), bool)
        for r in d.roads: lampcol |= r['mask'] & ~r['curve'] & (np.abs(r['across']) < (0.51 if r['width'] % 2 else 1.0)) & np.isin(d.al8, [2, 3, 4, 5, 6])     # no zigzag in the bends
        m = rf & lampcol[None]; code[(m & ~r2) | (sh(m & r2, -1) & d.SOLID)] = LAM; d.lampcol = lampcol
        for s in d.sp:                                                # halls with buildings: short lamp rows over the lots too
            if s.kind != 'hall' or s.id == 'H5': continue
            a = rf & sh(A & (d.ID == s.idx), -1); q8 = np.isin(d.al8, [3, 4, 5]); b = s.box
            for lot in d.lots:
                r = lot['rect']
                if lot['e']['where'] != 'underground' or not (b[0] <= r[0] <= b[3] and b[2] <= r[1] <= b[5]): continue
                on = (d.xx >= r[0]) & (d.xx <= r[2]) & (d.zz >= r[1]) & (d.zz <= r[3]) & q8 & (np.isin(d.zz, [r[1] + (r[3] - r[1]) // 4, r[3] - (r[3] - r[1]) // 4]) if s.id in ('H3', 'H4') else np.isin(d.xx, [r[0] + (r[2] - r[0]) // 4, r[2] - (r[2] - r[0]) // 4]))
                q = a & on[None]; code[(q & ~r2) | (sh(q & r2, -1) & d.SOLID)] = LAM
        for i in range(1, len(LOOK)):
            m = (code == i) & d.SOLID & ~d.PROT
            if m.any(): T[m] = v.id(LOOK[i])
        for y, z, x in np.argwhere(corner & ~d.POST).tolist():       # black and yellow on the outer corners
            f = max((int(lo[y, z + dz, x + dx]) if A[y, z + dz, x + dx] else -1) for dx, dz, _ in DIRS4)
            if f >= 0 and 0 <= y - f <= 3 and not d.PROT[y, z, x]: T[y, z, x] = v.id('yellow_concrete' if (y - f) % 2 == 0 else 'black_concrete')

    # ------------------------------------------------------------------ floors
    def floors(d):
        v = d.v; ST = STYLE; A = d.A; T = v.T; d.FL = sh(A, 1) & ~A & ~d.PROT & d.SOLID; f = d.FL; j = np.broadcast_to((d.al8 == 0)[None], f.shape); T[f] = v.id(ST['floor']); T[f & j] = v.id(ST['floor_joint']); wall = v.zeros()
        for dx, dz, _ in DIRS4: wall |= sh(~A & ~d.OPEN, 1, dz, dx)
        T[f & wall] = v.id(ST['floor_edge']); d.fy = np.where(f.any(0), np.argmax(f, 0), -1)
        for y, z, x in np.argwhere(v.sc.named(['lootr:lootr_chest'])[v.B]).tolist():       # the loot chests of the old cellar, sunk in the floor, stay
            if y + v.y0 == 68: d.kept.append(['loot chest of the old cellar, level with the floor', x + v.x0, y + v.y0, z + v.z0])
        # building lots: a thin light line round the place, so that the owner sees where a house will stand
        for lot in d.lots:
            if lot['e']['where'] != 'underground': continue
            r = lot['rect']; m = (d.xx >= r[0]) & (d.xx <= r[2]) & (d.zz >= r[1]) & (d.zz <= r[3]); e = m & ((d.xx == r[0]) | (d.xx == r[2]) | (d.zz == r[1]) | (d.zz == r[3])); z, x = np.nonzero(e & (d.fy >= 0)); T[d.fy[z, x], z, x] = v.id('light_gray_concrete')
        d.paint_roads([r for r in d.roads if not r.get('outside')], d.fy, d.fy >= 0)
        v = d.v; q = 69 - v.y0                                         # the owner's big torch stands in a street: a small light square round its foot, so that a driver sees it and it looks meant
        for z, x in np.argwhere(v.sc.named(['torchmaster:megatorch', 'megatorch'])[v.B[q]] & d.roadmask).tolist():
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if d.roadmask[z + a, x + b] and d.fy[z + a, x + b] == q - 1 and not d.PROT[q - 1, z + a, x + b] and v.T[q - 1, z + a, x + b] != v.id(STYLE['lamp']): v.T[q - 1, z + a, x + b] = v.id(STYLE['street']['edge'])
            d.notes.append('a big torch stands in a street at %d 69 %d: it stays, a light square round its foot' % (x + v.x0, z + v.z0))

    def paint_roads(d, roads, fy, ok, half_y=None):
        """fy = index of the deck block per column; half_y (outside roads) marks columns whose deck is a bottom slab"""
        v = d.v; T = v.T; inner = np.zeros((v.nz, v.nx), np.int8); d.roadmask = getattr(d, 'roadmask', np.zeros((v.nz, v.nx), bool)); fy = np.maximum(fy, 0); prot = np.take_along_axis(d.PROT, fy[None], 0)[0]
        for r in roads: r['mask'] = r['mask'] & ok & ~prot; e = np.abs(r['across']) > r['width'] / 2 - 1 - 1e-3; r['edge'] = e & r['mask']; inner += (r['mask'] & ~e)
        for r in sorted(roads, key=lambda q: {'lane': 0, 'street': 1, 'drive': 2}[q['look']]):
            L_ = STYLE[r['look']]; m = r['mask']; z, x = np.nonzero(m); y = fy[z, x]; half = 0.51 if r['width'] % 2 else 1.0; hs = half_y[z, x] if half_y is not None else np.zeros(len(z), bool)
            deck = ~r['edge'][z, x] | (inner[z, x] > 0); al = np.floor(r['along'][z, x] + 1e-3).astype(int); ac = r['across'][z, x]; st = np.where(deck, np.where(hs, v.id(SLAB(L_['slab'])), v.id(L_['deck'])), np.where(hs, v.id(SLAB(L_['eslab'])), v.id(L_['edge'])))
            if r['look'] != 'lane':
                mark = (np.abs(ac) < half) & np.isin(al % 8, [2, 3, 4, 5] if half == 1.0 else [2, 3, 4]) & (inner[z, x] == 1) & (al >= 2) & (al <= r['end'] - 3) & ~hs & ~(r['curve'][z, x] & (half == 1.0)); st = np.where(mark, v.id(L_['mark']), st)
            T[y, z, x] = st; d.roadmask |= m; k = r['edge'] & (inner == 0) & m
            lamp = k[z, x] & (al % 4 == 0) & ~hs; T[y[lamp], z[lamp], x[lamp]] = v.id(STYLE['lamp'])
            if half < 1: mid = (np.abs(ac) < half) & (al % 8 == 7) & (inner[z, x] == 1); T[y[mid], z[mid], x[mid]] = v.id(STYLE['lamp'])
            for key, a_ in (('stop0', 1), ('stop1', int(r['end']) - 1)):                      # a white stop line across the road
                if r.get(key): s_ = (al == a_) & deck & (np.abs(ac) < r['width'] / 2 - 1); T[y[s_], z[s_], x[s_]] = v.id('white_concrete')

    # ------------------------------------------------------------------ things on the walls and under the roof
    def details(d):
        v = d.v; ST = STYLE; A = d.A; T = v.T; top = A & (d.Y == d.hi) & (d.hi - d.lo >= 7) & ~d.POST; block = d.SWEPT | d.LOTAIR | d.PROT; ribc = np.broadcast_to((d.al8 == 0)[None], A.shape); ax = d.axis_x()
        for dx, dz, nm in DIRS4:                                      # the ribs run round into the roof in two steps
            m = top & ribc & (np.where(ax, dx == 0, dz == 0))[None] & sh(d.SOLID, 0, dz, dx) & sh(d.SOLID, 1) & ~block & ~sh(d.corner, 0, dz, dx)
            m &= ~sh(np.cumsum(A, 0) > 0, 0, dz, dx)                  # not under a beam edge
            T[m] = v.id(ST['rib']); q = sh(m, 0, dz, dx) & top & ~block; T[q] = v.id(STAIR('polished_deepslate_stairs', nm, 'top')); q = sh(m, 1) & A & ~block; T[q] = v.id(STAIR('polished_deepslate_stairs', nm, 'top'))
        for b in d.bays:
            if id(b) in d.boardno: d.text(str(d.boardno[id(b)]), b['cols'], b['y1'] - 1, b['dx'], b['dz']); continue
            y0, y1 = b['y0'], b['y1']; a_ = 'x' if b['dz'] else 'z'
            for z, x in b['cols']:
                T[y0, z, x] = v.id(ST['sill'])
                if y1 - y0 >= 5: T[y1 - 1, z, x] = v.id('chain[axis=%s,waterlogged=false]' % a_); T[y1, z, x] = v.id(SLAB('polished_deepslate_slab', 'top'))
        for b in d.bays:                                              # a lamp in the plinth in the middle of every bay
            z, x = b['cols'][len(b['cols']) // 2]
            if not d.PROT[b['y0'] - 1, z, x]: T[b['y0'] - 1, z, x] = v.id(ST['lamp'])
        for b in d.bays:                                              # and three in the cornice above it: a straight line of light along the top of the walls
            n = len(b['cols'])
            for z, x in b['cols'][n // 2 - 1:n // 2 + 2]:
                y = b['y1'] + 1
                if n >= 5 and d.SOLID[y, z, x] and not d.PROT[y, z, x]: T[y, z, x] = v.id(ST['lamp'])
        w = LAY.RIBWALL                                              # rounded heads of the arches
        for z0, z1 in w['arches']: d.S_(w['x'], w['top'], z0, STAIR('polished_deepslate_stairs', 'north', 'top')); d.S_(w['x'], w['top'], z1, STAIR('polished_deepslate_stairs', 'south', 'top'))

    def text(d, txt, cols, ytop, dx, dz, st=None):
        """letters 3 x 5 (array index of the top row ytop); cols = the columns (z, x) of the wall face, read while looking towards (dx, dz)"""
        v = d.v; st = st or STYLE['digit']; rx, rz = -dz, dx; cs = sorted(cols, key=lambda q: q[1] * rx + q[0] * rz); g = [WIDE.get(c, DIGIT[c]) for c in txt]; W = sum(len(q[0]) + 1 for q in g) - 1
        if W > len(cs): g = [DIGIT[c] for c in txt]; W = len(txt) * 4 - 1
        off = (len(cs) - W) // 2; assert off >= 0, (txt, len(cs))
        for m in g:
            for r in range(5):
                for q in range(len(m[0])):
                    if m[r][q]:
                        z, x = cs[off + q]
                        if not d.PROT[ytop - r, z, x]: v.T[ytop - r, z, x] = v.id(st)
            off += len(m[0]) + 1
