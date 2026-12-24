#!/usr/bin/env python3
"""d_core.py - the base class of the design: the plan, the block volume, what must stay, the finished spaces, the roads as (along, across) and small helpers in world coordinates."""
import math, os
os.environ.setdefault('JOINT_GROUND', 'g_run6')
from hilllib import *
import ground as G, planlib as PL
import layout_phase1 as LAY

STYLE = dict(
    module=8,                                   # a rib every 8 blocks, lamps follow it
    rib='polished_deepslate', plinth='polished_deepslate', sill='smooth_stone_slab[type=bottom,waterlogged=false]',
    dado='green_terracotta', line='white_concrete', field='stone_bricks', field2='polished_andesite', cornice='smooth_stone', board='gray_concrete', digit='white_concrete',
    roof='deepslate_tiles', roof_edge='polished_andesite', roof_beam='polished_deepslate', lamp='sea_lantern',
    floor='smooth_stone', floor_joint='polished_andesite', floor_edge='polished_deepslate',
    street=dict(edge='light_gray_concrete', deck='gray_concrete', mark='yellow_concrete', slab='polished_deepslate_slab', eslab='smooth_stone_slab'),
    drive=dict(edge='smooth_stone', deck='polished_deepslate', mark='yellow_concrete', slab='polished_deepslate_slab', eslab='smooth_stone_slab'),
    lane=dict(edge='light_gray_concrete', deck='gray_concrete', mark='gray_concrete', slab='polished_deepslate_slab', eslab='smooth_stone_slab'),
    seal='stone', fill='dirt', grass='grass_block[snowy=false]', concrete='light_gray_concrete', concrete2='gray_concrete', wing='stone_bricks', cap='smooth_stone_slab[type=bottom,waterlogged=false]')
DIRS4 = ((0, -1, 'north'), (1, 0, 'east'), (0, 1, 'south'), (-1, 0, 'west'))
OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
DIGIT = {c: [[q == '#' for q in r] for r in rows.split('/')] for c, rows in {
    '0': '###/#.#/#.#/#.#/###', '1': '.#./##./.#./.#./###', '2': '###/..#/###/#../###', '3': '###/..#/###/..#/###', '4': '#.#/#.#/###/..#/..#', '5': '###/#../###/..#/###', '6': '###/#../###/#.#/###',
    '7': '###/..#/..#/.#./.#.', '8': '###/#.#/###/#.#/###', '9': '###/#.#/###/..#/###', 'A': '.#./#.#/###/#.#/#.#', 'B': '##./#.#/##./#.#/##.', 'C': '###/#../#../#../###', 'D': '##./#.#/#.#/#.#/##.',
    'E': '###/#../##./#../###', 'F': '###/#../##./#../#..', 'G': '###/#../#.#/#.#/###', 'H': '#.#/#.#/###/#.#/#.#', 'I': '###/.#./.#./.#./###', 'J': '..#/..#/..#/#.#/###', 'K': '#.#/#.#/##./#.#/#.#',
    'L': '#../#../#../#../###', 'M': '#.#/###/###/#.#/#.#', 'N': '##./#.#/#.#/#.#/#.#', 'O': '###/#.#/#.#/#.#/###', 'P': '###/#.#/###/#../#..', 'Q': '###/#.#/#.#/###/..#', 'R': '##./#.#/##./#.#/#.#',
    'S': '###/#../###/..#/###', 'T': '###/.#./.#./.#./.#.', 'U': '#.#/#.#/#.#/#.#/###', 'V': '#.#/#.#/#.#/#.#/.#.', 'W': '#.#/#.#/###/###/#.#', 'X': '#.#/#.#/.#./#.#/#.#', 'Y': '#.#/#.#/.#./.#./.#.',
    'Z': '###/..#/.#./#../###', '-': '.../.../###/.../...', ' ': '.../.../.../.../...'}.items()}
# wider letters for the names over the gates (3 x 5 is too narrow for M and N)
WIDE = {c: [[q == '#' for q in r] for r in rows.split('/')] for c, rows in {'M': '#...#/##.##/#.#.#/#...#/#...#', 'N': '#...#/##..#/#.#.#/#..##/#...#', 'A': '.##./#..#/####/#..#/#..#', 'E': '####/#.../###./#.../####',
        'S': '.###/#.../.##./...#/###.'}.items()}
STAIR = lambda b, f, half='bottom': '%s[facing=%s,half=%s,shape=straight,waterlogged=false]' % (b, f, half)
SLAB = lambda b, t='bottom': '%s[type=%s,waterlogged=false]' % (b, t)
LOOSE = [C_AIR, C_WATER, C_LAVA, C_OTHERFLUID, C_PLANT, C_LEAF]


def sign_nbt(lines):
    """a waxed sign with up to four lines"""
    q = ["'\"%s\"'" % t for t in (list(lines) + [''] * 4)[:4]]
    return '{is_waxed:1b,front_text:{color:"black",has_glowing_text:0b,messages:[%s]}}' % ','.join(q)


def v0(v, y): return y - v.y0


def grow2(m, r):
    """a 2-D mask and everything within r columns (squares)"""
    out = m.copy()
    for _ in range(r):
        o = out.copy(); o[1:] |= out[:-1]; o[:-1] |= out[1:]; q = o.copy(); q[:, 1:] |= o[:, :-1]; q[:, :-1] |= o[:, 1:]; out = q
    return out


class Space:
    """one finished space: an existing tunnel, a hall, a way or a door"""
    def __init__(s, el, idx, kind, name, ident): s.el, s.idx, s.kind, s.name, s.id = el, idx, kind, name, ident; s.box = el.bb


class Core:
    def __init__(d, plan, region, phase=1, margin=22, log=print):
        d.log = log; d.notes = []; d.kept = []; d.signs = {}; d.HOLE = []; d.plan, bad = PL.load(plan)
        for lv, t in bad: log('plan %s: %s' % (lv, t))
        assert not [t for lv, t in bad if lv == 'FAIL'], 'the plan file has faults'
        for k in ('halls', 'ways', 'doors', 'plots', 'surface'): d.plan[k] = [e for e in d.plan[k] if not isinstance(e['phase'], (int, float)) or e['phase'] <= phase]
        d.els = PL.elements(d.plan); bb = [[b[0], b[2], b[3], b[5]] for b in G.TUNNELS.values()] + [[e.bb[0], e.bb[2], e.bb[3], e.bb[5]] for e in d.els]
        d.lots = [dict(e=e, **PL.lot(e)) for e in d.plan['plots']]; bb += [q['rect'] for q in d.lots]
        for e in d.plan['surface']:
            xs, zs, _ = PL.surface_cells(e)
            if len(xs): bb.append([int(xs.min()), int(zs.min()), int(xs.max()), int(zs.max())])
        x0, z0 = min(b[0] for b in bb) - margin, min(b[1] for b in bb) - margin; x1, z1 = max(b[2] for b in bb) + margin, max(b[3] for b in bb) + margin
        d.v = v = Vol(region, x0, x1, 48, 140, z0, z1); v.nbt = {}
        log('work volume x %d..%d, y %d..%d, z %d..%d, %d block states' % (v.x0, v.x1, v.y0, v.y1, v.z0, v.z1, len(v.states)))
        k = d.k = v.cls()[v.B]; d.natural = np.isin(k, [C_GROUND, C_GRAV]); d.Y = np.arange(v.ny)[:, None, None]; d.YW = d.Y + v.y0
        d.gh = np.where(d.natural.any(0), v.ny - 1 - np.argmax(d.natural[::-1], 0), -1)                       # natural ground per column (array index)
        d.zz, d.xx = np.mgrid[v.z0:v.z1 + 1, v.x0:v.x1 + 1]
        # cells that never change: everything built today except the cobblestone plugs and the ruined cellar; whole boxes: yard and terrace; the planned roads; the airbase
        built = np.isin(k, [C_BUILT, C_SOFT]); d.PLUG = v.sc.named(['cobblestone', 'mossy_cobblestone', 'oak_planks'])[v.B]
        d.NOGO = (d.xx[None] >= LAY.YARD_X) & (d.xx[None] <= -1163) & (d.zz[None] >= 4843) & (d.zz[None] <= LAY.YARD_Z1) & (d.YW >= 40)
        d.NOGO |= (d.xx[None] >= LAY.TERRACE_X) & (d.xx[None] <= -1180) & (d.zz[None] >= 4812) & (d.zz[None] <= 4830) & (d.YW >= 75)
        q = LAY.STRIP; d.STRIP = (d.xx >= q['x0']) & (d.xx <= q['x1']) & (d.zz >= q['z0']) & (d.zz <= q['z1']); d.STRIP &= ~(built[v0(v, 68)] & ~d.PLUG[v0(v, 68)]); d.NOGO &= ~(d.STRIP[None] & (d.YW >= 66) & (d.YW <= 69))
        q = LAY.CORNER; d.NOGO &= ~(((d.xx >= q[0]) & (d.zz >= q[1]) & (d.xx <= q[2]) & (d.zz <= q[3]))[None] & (d.YW >= 66) & (d.YW <= 80))
        for hx, hy_, hz in LAY.HANGING:
            if v.inside(hx, hy_, hz) and k[hy_ - v.y0, hz - v.z0, hx - v.x0] == C_GROUND and k[hy_ - 1 - v.y0, hz - v.z0, hx - v.x0] == C_AIR: d.NOGO[hy_ - v.y0, hz - v.z0, hx - v.x0] = False; d.gh[hz - v.z0, hx - v.x0] = max(np.nonzero(d.natural[:hy_ - v.y0, hz - v.z0, hx - v.x0])[0])
        d.ROAD0 = np.zeros((v.nz, v.nx), bool); d.road_old = {}
        for x, z, y, b, kind in json.load(open(S + 'road/routes.json'))['options']['combined']['cells']:
            if v.x0 <= x <= v.x1 and v.z0 <= z <= v.z1: d.ROAD0[z - v.z0, x - v.x0] = True; d.road_old.setdefault((x, z), []).append((y, b, kind))
        d.F0 = np.zeros((v.nz, v.nx), bool); d.F0[:] = G.F[v.z0 - G.Z0:v.z1 - G.Z0 + 1, v.x0 - G.X0:v.x1 - G.X0 + 1]                                # airbase footprint
        d.PROT = (built & ~d.PLUG) | d.NOGO | (d.ROAD0[None] & (d.YW >= 64)) | d.F0[None] | (d.xx[None] > -1141) | (built & d.PLUG & (d.xx[None] >= -1196))

    # ------------------------------------------------------------------ small helpers in world coordinates
    def S_(d, x, y, z, st):
        """one block, never on a protected cell"""
        v = d.v
        if not v.inside(x, y, z) or d.PROT[y - v.y0, z - v.z0, x - v.x0]: return False
        v.T[y - v.y0, z - v.z0, x - v.x0] = v.id(st); return True
    def Fb(d, x0, y0, z0, x1, y1, z1, st, only=None):
        v = d.v; x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1)); sl = v.sl(x0, x1, y0, y1, z0, z1); m = ~d.PROT[sl]
        if only is not None: m &= only[sl]
        v.T[sl][m] = v.id(st)
    def sign(d, x, y, z, st, lines):
        if d.S_(x, y, z, st): d.v.nbt[(x, y, z)] = sign_nbt(lines); d.signs[(x, y, z)] = list(lines)
    def kt(d, x, y, z):
        """class of a cell of the finished world"""
        v = d.v; return int(v.cls()[v.T[y - v.y0, z - v.z0, x - v.x0]]) if v.inside(x, y, z) else C_AIR
    def ground_y(d, x, z): return int(d.gh[z - d.v.z0, x - d.v.x0]) + d.v.y0

    # ------------------------------------------------------------------ the finished spaces
    def spaces(d):
        v = d.v; d.sp = []; T = G.TUNNELS
        def add(el, kind, name, ident): d.sp.append(Space(el, len(d.sp) + 1, kind, name, ident))
        mk = lambda i, nm, boxes: PL.Element('hall', dict(id=i, name=nm, _air=[list(b) for b in boxes], shape='box', phase=0, seal=True))
        t1 = list(T['T1']); t1[2] = LAY.T1_FIRST_ROW
        add(mk('T1', 'Tunnel 1', [t1, T['T1b']]), 'tunnel', 'Tunnel 1', 'T1'); add(mk('T2', 'Tunnel 2', [T['T2']]), 'tunnel', 'Tunnel 2', 'T2'); add(mk('T3', 'Tunnel 3', [T['T3']]), 'tunnel', 'Tunnel 3', 'T3')
        for e in d.els: add(e, e.kind if e.kind != 'way' else 'way:' + e.sub, e.name, e.id)
        d.A = v.zeros(); d.ID = v.zeros(np.uint8); order = {'way': 0, 'tunnel': 1, 'hall': 2, 'door': 3}
        for s in sorted(d.sp, key=lambda q: order[q.kind.split(':')[0]]):
            b = s.box; sl = v.sl(b[0], b[3], b[1], b[4], b[2], b[5]); d.A[sl] |= s.el.mask; d.ID[sl][s.el.mask] = s.idx
        d.OPEN = v.zeros(); d.POST = v.zeros()
        for s in d.sp:                                                # a gate: its open face, and solid ground beside and above it over its whole thickness
            if s.kind != 'door': continue
            b = s.box; assert s.el.e['faces'] == 'e', 'only gates that face east are drawn'
            v.box(d.OPEN, [b[3] + 1, b[1], b[2], b[3] + 3, b[4], b[5]]); q = v.zeros(); v.box(q, [b[3] - 1, b[1], b[2] - 6, b[3], b[4] + 6, b[5] + 6]); v.box(q, b, False); d.POST |= q
        d.POST &= ~(d.A & (d.ID == next(s.idx for s in d.sp if s.id == 'W1')))
        d.A &= ~d.POST
        w = LAY.RIBWALL                                              # the wall between tunnels 1 and 2 south of the main street, with wide arches
        for z0, z1 in w['arches']: q = v.zeros(); v.box(q, [w['x'], 69, z0, w['x'], w['top'], z1]); d.A |= q; d.ID[q] = 1
        d.A &= ~(d.PROT & np.isin(d.k, [C_BUILT, C_GROUND, C_GRAV, C_LOG]))
        d.OPEN |= (d.zz[None] <= LAY.T1_FIRST_ROW - 3) & (d.xx[None] >= -1237) & (d.xx[None] <= -1216) & (d.YW >= 69)
        d.OPEN &= ~d.A
        d.LOTAIR = v.zeros(); d.LOTFLOOR = np.zeros((v.nz, v.nx), bool); d.LOTCOL = np.zeros((v.nz, v.nx), bool)
        for q in d.lots:
            r = q['rect']; v.box(d.LOTAIR, [r[0], q['floor'] + 1, r[1], r[2], q['y1'], r[3]]); sl = (slice(r[1] - v.z0, r[3] - v.z0 + 1), slice(r[0] - v.x0, r[2] - v.x0 + 1)); d.LOTCOL[sl] = True
            if q['e']['where'] == 'underground': d.LOTFLOOR[sl] = True

    def sweep(d):
        """what a 12 x 7 x 6 vehicle needs on the plan's drive: nothing may stand there"""
        v = d.v; d.SWEPT = v.zeros(); loops = d.plan.get('loop') or []; loops = [loops] if isinstance(loops, dict) else loops
        for q in loops:
            sam, bad = PL.rounded(q['path'], float(q.get('radius', 13)), bool(q.get('closed', False)))
            for i in range(0, len(sam), 3):
                x, z, h, y, _s = sam[i]; ce, u = PL.body_cells(x, z, h, 0.4); f = int(math.floor(y + .01))
                for cx, cz in ce.tolist():
                    if v.x0 <= cx <= v.x1 and v.z0 <= cz <= v.z1: d.SWEPT[f - v.y0:f - v.y0 + 6, cz - v.z0, cx - v.x0] = True

    # ------------------------------------------------------------------ roads: position along and across the centre line for every column
    def along(d, r):
        v = d.v; path, width = r['path'], r['width']; sam, bad = PL.rounded(path, PL.TURN if len(path) > 2 else 1.0); rr = width / 2 + 1
        al = np.zeros((v.nz, v.nx), np.float32); ac = np.full((v.nz, v.nx), 99., np.float32); best = np.full((v.nz, v.nx), 1e9, np.float32); hy = np.zeros((v.nz, v.nx), np.float32); cv = np.zeros((v.nz, v.nx), bool); end = sam[-1][4]
        for x, z, h, y, s_ in sam:
            a0, a1 = int(max(math.ceil(x - rr), v.x0)), int(min(math.floor(x + rr), v.x1)); b0, b1 = int(max(math.ceil(z - rr), v.z0)), int(min(math.floor(z + rr), v.z1))
            if a0 > a1 or b0 > b1: continue
            sl = (slice(b0 - v.z0, b1 - v.z0 + 1), slice(a0 - v.x0, a1 - v.x0 + 1)); dx, dz = d.xx[sl] - x, d.zz[sl] - z; dist = np.hypot(dx, dz); w = dist < best[sl] - 1e-4
            c, sn = math.cos(math.radians(h)), math.sin(math.radians(h)); best[sl][w] = dist[w]; al[sl][w] = (s_ + dx * c + dz * sn)[w]; ac[sl][w] = (-dx * sn + dz * c)[w]; hy[sl][w] = y; cv[sl][w] = abs((h + 45) % 90 - 45) > 3
        r['along'], r['across'], r['h'], r['end'], r['curve'] = al, ac, hy, end, cv; r['mask'] = (np.abs(ac) <= width / 2 - 1e-3) & (al >= -0.5) & (al <= end + 0.5); return r

    def axis_x(d):
        """columns whose hall runs east-west (tunnel 3, depot hall, gate hall, the east drive)"""
        z, x = d.zz, d.xx; return ((z >= 4850) & (z <= 4920)) | ((x >= -1196) & (z >= 4770) & (z <= 4800))
