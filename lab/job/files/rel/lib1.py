#!/usr/bin/env python3
"""checks.py <n> [part ...]: the release tester's own look at the finished world. Only the saved world, the plan and the pack's building files are read; no team's checker or code.
parts: route light fluid doors owner outside spawn blueprint sky      (needs runs/<n>/a_shapes.txt or a_shapes.txt: what the game says about the shapes of the blocks)
Files: world = evening snapshot runs/<n>/world (or --world), before = the copy the evening began with."""
import argparse, collections, glob, json, math, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import anvil as A

S = '/tmp/claude-0/s/964308353904/scratchpad'; H = S + '/dress'
PLAN = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/data/plan_phase1.json'))
ap = argparse.ArgumentParser(); ap.add_argument('n'); ap.add_argument('parts', nargs='*'); ap.add_argument('--world'); ap.add_argument('--before', default=S + '/live/now0422'); ap.add_argument('--huts', default=S + '/colony-cmd/out3/huts.json')
ap.add_argument('--hill', default=S + '/runs_hill/5'); ap.add_argument('--air', default=S + '/runs/6'); ap.add_argument('--overlay', default='', help='folder of a hill pack: its planned blocks are laid over the world and the building boxes are filled, for a look before any lab run (no light, no doors)'); ap.add_argument('--suffix', default='', help='added to the names of the checks, for a second look at another moment'); ap.add_argument('--style', default='/home/user/wt-dress/pack/us-military-base/dist/US Military Base')
OUT = []; SUF = ''; AIR0 = (-1232, 4570)          # north-west corner of the airbase plan's grid


def res(name, ok, text):
    ok = None if ok is None else bool(ok); name += SUF
    OUT.append([name, 'PASS' if ok is True else 'FAIL' if ok is False else 'INFO', text]); print('%s  %s: %s' % (OUT[-1][1], name, text), flush=True)


# ---------------------------------------------------------------- shapes
class Shapes:
    def __init__(self, path):
        self.t = {}
        for l in open(path):
            q = l.rstrip('\n').split('\t')
            if len(q) > 8: self.t[q[0]] = q
        self.unknown = collections.Counter()

    def of(self, st):
        """(bottom, top) of the space a body cannot enter, None = nothing there; doors, gates and open trapdoors count as passable for people"""
        q = self.t.get(st); b = A.base(st)
        if q is None or q[1] == '?':
            if st in ('missing',): return (0., 1.)
            if q is None: self.unknown[st] += 1
            return (0., 1.) if q is None or q[1] == '?' else None
        if not q[1]: return None
        v = [tuple(float(k) for k in s.split(',')) for s in q[1].split(';')]; return min(k[1] for k in v), max(k[4] for k in v)

    def arrays(self, pal):
        n = len(pal.names); lo, hi = np.full(n, 9., np.float32), np.full(n, -9., np.float32)
        for i, st in enumerate(pal.names):
            k = self.of(st)
            if k: lo[i], hi[i] = k
        return lo, hi

    def flag(self, pal, col): return np.array([self.t.get(s, [''] * 9)[col] == '1' for s in pal.names], bool)


FALLS = re.compile(r'(^|:)(sand|red_sand|gravel|suspicious_sand|suspicious_gravel|.*concrete_powder|anvil|chipped_anvil|damaged_anvil|dragon_egg|.*_sand|.*_gravel|guano_block|scaffolding|pointed_dripstone)$'); DOOR = re.compile(r'_door$|_fence_gate$')
PLANT = re.compile(r'(leaves|leaf_pile|_log|_wood|grass$|fern|flower|sapling|sprout|reed|bush|vine|mushroom|toadstool|dandelion|poppy|tulip|azure|allium|cornflower|lily|orchid|daisy|sugar_cane|kelp|seagrass|moss_carpet|barley|cattail|clover|petal|roots|pumpkin|berry|cactus|bamboo|lichen|coral)')


def fluid(st): b = A.base(st); return b in ('minecraft:water', 'minecraft:lava', 'minecraft:bubble_column', 'minecraft:kelp', 'minecraft:kelp_plant', 'minecraft:seagrass', 'minecraft:tall_seagrass') or 'waterlogged=true' in st or b.endswith(':oil') or 'molten' in b and 'dormant' not in b


# ---------------------------------------------------------------- where one can stand and drive
def tops(box, lo, hi, extra_pass=None):
    """for every block with a body: height of its top H and free height above it C (metres); nan where nothing carries"""
    ny, nz, nx = box.ids.shape; Hh = np.full(box.ids.shape, np.nan, np.float32); C = np.full(box.ids.shape, np.nan, np.float32); nxt = np.full((nz, nx), 1e6, np.float32); L, U = lo[box.ids], hi[box.ids]
    if extra_pass is not None: p = extra_pass[box.ids]; L = np.where(p, 9, L); U = np.where(p, -9, U)
    for j in range(ny - 1, -1, -1):
        y = box.y0 + j; m = U[j] > -5; t = y + U[j]; Hh[j][m] = t[m]; C[j][m] = (nxt - t)[m]; nxt = np.where(m, y + L[j], nxt)
    return Hh, C


def flood(Hh, C, starts, need, up, down, where=None):
    """all supports reachable from the start supports by steps to the four neighbours; returns a bool array"""
    ny, nz, nx = Hh.shape; ok = np.nan_to_num(C, nan=-1) >= need
    if where is not None: ok &= where
    seen = np.zeros(Hh.shape, bool); q = collections.deque()
    for s in starts:
        if ok[s] and not seen[s]: seen[s] = True; q.append(s)
    cols = [[None] * nx for _ in range(nz)]
    while q:
        j, z, x = q.popleft(); h = Hh[j, z, x]; c = C[j, z, x]
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            b, a = z + dz, x + dx
            if not (0 <= b < nz and 0 <= a < nx): continue
            if cols[b][a] is None: cols[b][a] = [int(k) for k in np.nonzero(ok[:, b, a])[0]]
            for k in cols[b][a]:
                if seen[k, b, a]: continue
                d = Hh[k, b, a] - h
                if -down - 1e-3 <= d <= up + 1e-3 and (d <= 0 and C[k, b, a] - need >= -d - 1e-3 or d > 0 and c - need >= d - 1e-3): seen[k, b, a] = True; q.append((k, b, a))
    return seen


def support(box, Hh, x, z, h, tol=1.01):
    """index of the support nearest to height h in column x z"""
    c = Hh[:, z - box.z0, x - box.x0]; d = np.abs(np.nan_to_num(c, nan=1e9) - h); j = int(d.argmin()); return (j, z - box.z0, x - box.x0) if d[j] <= tol else None


# ---------------------------------------------------------------- (a) walk and drive
def footprints(width, length, nhead):
    """covered cells of a body for every heading and for centres on whole and half blocks: {(head, fz, fx): [(dz, dx)]}"""
    out = {}
    for k in range(nhead):
        t = 2 * math.pi * k / nhead; ux, uz = math.cos(t), math.sin(t)
        for fz in (0, 1):
            for fx in (0, 1):
                cells = set(); r = int(math.hypot(width, length) / 2) + 2
                for dz in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        hit = False
                        for sz in (0.02, .25, .5, .75, .98):
                            for sx in (0.02, .25, .5, .75, .98):
                                px, pz = dx + sx - fx * .5, dz + sz - fz * .5; a = px * ux + pz * uz; b = -px * uz + pz * ux
                                if abs(a) < length / 2 - .01 and abs(b) < width / 2 - .01: hit = True; break
                            if hit: break
                        if hit: cells.add((dz, dx))
                out[k, fz, fx] = sorted(cells)
    return out


def drivable(h, ceil, width, length, height, nhead):
    """ok[head, 2z, 2x]: the body can stand there: closed floor under every covered block, no step over half a block inside it, free up to `height` above its highest floor block"""
    nz, nx = h.shape; has = ~np.isnan(h); H0 = np.where(has, h, -1e3).astype(np.float32); C0 = np.where(has, ceil, -1e3).astype(np.float32); ok = np.zeros((nhead, 2 * nz, 2 * nx), bool)
    ex = np.zeros_like(has); ez = np.zeros_like(has); ex[:, :-1] = np.abs(H0[:, 1:] - H0[:, :-1]) > .5 + 1e-3; ez[:-1] = np.abs(H0[1:] - H0[:-1]) > .5 + 1e-3
    def shift(a, dz, dx, fill):
        o = np.full(a.shape, fill, a.dtype); z0, z1, x0, x1 = max(0, -dz), min(nz, nz - dz), max(0, -dx), min(nx, nx - dx)
        if z0 < z1 and x0 < x1: o[z0:z1, x0:x1] = a[z0 + dz:z1 + dz, x0 + dx:x1 + dx]
        return o
    for (k, fz, fx), cells in footprints(width, length, nhead).items():
        cs = set(cells); g = np.ones((nz, nx), bool); hi = np.full((nz, nx), -1e6, np.float32); lo = np.full((nz, nx), 1e6, np.float32)
        for dz, dx in cells:
            g &= shift(has, dz, dx, False); hi = np.maximum(hi, shift(H0, dz, dx, -1e3)); lo = np.minimum(lo, shift(C0, dz, dx, -1e3))
            if (dz, dx + 1) in cs: g &= ~shift(ex, dz, dx, True)
            if (dz + 1, dx) in cs: g &= ~shift(ez, dz, dx, True)
        ok[k, fz::2, fx::2] = g & (lo - hi >= height - 1e-3)
    return ok


def drive(ok, starts, goal, nhead, radius):
    """breadth-first search of poses (head, 2z, 2x) from any of the start poses, forward steps of one block and curves of the given radius; returns the list of poses or None and the reached set"""
    dt = 2 * math.pi / nhead; arc = radius * dt; moves = []
    for k in range(nhead):
        t = k * dt; m = [(k, round(2 * math.sin(t)), round(2 * math.cos(t)))]
        for s in (1, -1):
            t2 = t + s * dt; cx, cz = -s * math.sin(t) * radius, s * math.cos(t) * radius; ex, ez = cx + s * math.sin(t2) * radius, cz - s * math.cos(t2) * radius; m.append(((k + s) % nhead, round(2 * ez), round(2 * ex)))
        moves.append(m)
    prev = {s: None for s in starts}; q = collections.deque(starts)
    while q:
        p = q.popleft()
        if goal(p):
            path = [];
            while p is not None: path.append(p); p = prev[p]
            return path[::-1], prev
        for k, dz, dx in moves[p[0]]:
            n = (k, p[1] + dz, p[2] + dx)
            if 0 <= n[1] < ok.shape[1] and 0 <= n[2] < ok.shape[2] and n not in prev and ok[n]: prev[n] = p; q.append(n)
    return None, prev


def near_pose(ok, box, x, z, k, r=3):
    best = None
    for dz in range(-2 * r, 2 * r + 1):
        for dx in range(-2 * r, 2 * r + 1):
            p = (k, int(2 * (z - box.z0)) + dz, int(2 * (x - box.x0)) + dx)
            if 0 <= p[1] < ok.shape[1] and 0 <= p[2] < ok.shape[2] and ok[p] and (best is None or abs(dz) + abs(dx) < best[0]): best = (abs(dz) + abs(dx), p)
    return best[1] if best else None


def overlay(a, b, pal):
    """lays the planned blocks of a hill pack over a box of the world and fills the building boxes with stone (a look before any lab run: no light, no doors)"""
    q = np.load(a.overlay + '/target.npz'); ids = np.array([pal.get(s) for s in json.loads(bytes(q['states']).decode())], np.int32); o = [int(v) for v in q['origin']]; T = ids[q['T']]; ch = q['changed']; n = ch.shape
    y0, z0, x0 = max(o[1], b.y0), max(o[2], b.z0), max(o[0], b.x0); y1, z1, x1 = min(o[1] + n[0] - 1, b.y1), min(o[2] + n[1] - 1, b.z1), min(o[0] + n[2] - 1, b.x1); src = (slice(y0 - o[1], y1 - o[1] + 1), slice(z0 - o[2], z1 - o[2] + 1), slice(x0 - o[0], x1 - o[0] + 1)); v = b.ids[b.cut(x0, x1, y0, y1, z0, z1)]; v[ch[src]] = T[src][ch[src]]
    for h_ in json.load(open(a.huts))['buildings']: x = h_['box']; k = b.cut(min(x[0], x[3]), max(x[0], x[3]), max(69, min(x[1], x[4])), min(b.y1, max(x[1], x[4])), min(x[2], x[5]), max(x[2], x[5])); b.ids[k] = pal.get('minecraft:stone')
    print('planned blocks of %s laid over the world: %d cells' % (a.overlay, int(ch.sum())))


class Look:
    """the hill side of the finished world with everything the checks need"""
    def __init__(self, a, X=(-1330, -1080), Y=(55, 112), Z=(4672, 4960)):
        self.a = a; self.pal = A.Palette(); w = a.world or '%s/runs/%s/world' % (H, a.n); self.reg = A.Regions(w + '/region'); t = time.time(); self.b = A.Box(self.reg, self.pal, *X, *Y, *Z)
        a.overlay and overlay(a, self.b, self.pal)
        f = '%s/runs/%s/a_shapes.txt' % (H, a.n); f = f if os.path.exists(f) else H + '/a_shapes.txt'; self.sh = Shapes(f); self.lo, self.hi = self.sh.arrays(self.pal)
        tape = 'constructiontape'               # the tape round a building site stops nobody
        self.door = self.pal.mask(lambda s: bool(DOOR.search(A.base(s))) and 'iron_door' not in s or tape in s); self.V, self.VC = tops(self.b, self.lo, self.hi); self.W, self.WC = tops(self.b, self.lo, self.hi, self.door)
        print('world read in %.1f s: %d states, not known to the game: %s' % (time.time() - t, len(self.pal.names), self.sh.unknown.most_common(5)))


def spaces():
    """air boxes of the plan: halls, ways, doors and the owner's three tunnels"""
    out = []
    for h in PLAN['halls']: q = h['air']; out += [(h['name'], tuple(k)) for k in (q if isinstance(q[0], list) else [q])]
    out += [('Tunnel 1', (-1237, 69, 4693, -1217, 78, 4849)), ('Tunnel 2', (-1216, 69, 4765, -1197, 78, 4849)), ('Tunnel 3', (-1302, 69, 4850, -1197, 78, 4869)), ('East drive', (-1212, 69, 4781, -1164, 77, 4791)), ('East drive', (-1212, 69, 4781, -1201, 77, 4820))]
    return out + [(d['name'], tuple(d['air'])) for d in PLAN['doors']]


def route(a, L):
    b = L.b; V, VC = L.V, L.VC
    # the drivable surface, found from the road behind the hangars by half-block steps with 6 blocks of air
    s = support(b, V, -1137, 4843, 70, .6); start = [s] if s else []; f = flood(V, VC, start, 6.0, .5, .5); has = f.any(0); j = f.shape[0] - 1 - f[::-1].argmax(0); zz, xx = np.indices(has.shape); h = np.where(has, V[j, zz, xx], np.nan); ceil = np.where(has, V[j, zz, xx] + VC[j, zz, xx], np.nan)
    multi = int((f.sum(0) > 1).sum()); res('a0 road surface', bool(start) and has.sum() > 3000, 'from the road behind the hangars %d columns can be reached in half-block steps with 6 blocks of air above (%d columns with two levels)' % (has.sum(), multi))
    N = 24; best = {}
    gates = {'East gate': next(d for d in PLAN['doors'] if d['id'] == 'D1')['air'], 'Main gate': next(d for d in PLAN['doors'] if d['id'] == 'D2')['air']}
    def closed(h, box):      # a barrier: no floor there for this test
        q = h.copy(); q[box[2] - b.z0:box[3] - b.z0 + 1, box[0] - b.x0:box[1] - b.x0 + 1] = np.nan; return q
    yard_road = (-1168, -1163, 4836, 4866)                     # the direct road from the airbase to the yard: closed, so that the way must lead through the hill
    for width, length, height in ((7, 12, 6), (7, 7, 6), (8, 12, 6), (9, 12, 6), (7, 12, 7), (7, 12, 8), (5, 9, 5)):
        for name, hh in (('through the hill', closed(h, yard_road)), ('direct road', closed(closed(h, (-1171, -1162, 4776, 4800)), (-1214, -1196, 4840, 4872)))):
            ok = drivable(hh, ceil, width, length, height, N); st = [(12, k, i) for k in range(2 * (4838 - b.z0), 2 * (4849 - b.z0)) for i in range(2 * (-1126 - b.x0), 2 * (-1116 - b.x0)) if ok[12, k, i]]          # on the airbase side of the rear gate, looking west
            if not st: best[width, length, height, name] = (False, 'cannot even stand behind the rear gate', None); continue
            goal = lambda p: -1191 < b.x0 + p[2] / 2 < -1172 and 4846 < b.z0 + p[1] / 2 < 4872
            p, seen = drive(ok, st, goal, N, 13 if width >= 7 else 9); at = {(k[2] // 2 + b.x0, k[1] // 2 + b.z0) for k in seen}
            why = 'poses %d; reached: ' % len(seen) + ', '.join('%s %s' % (n, 'yes' if any(k[0] <= x <= k[1] and k[2] <= z <= k[3] for x, z in at) else 'no') for n, k in (('road to the East gate', (-1158, -1140, 4800, 4830)), ('apron', (-1162, -1141, 4778, 4797)), ('East gate', (-1171, -1163, 4781, 4791)), ('main drive', (-1212, -1200, 4800, 4840)), ('Main gate', (-1199, -1196, 4853, 4866)), ('yard', (-1191, -1172, 4846, 4872))))
            best[width, length, height, name] = (p is not None, why, p)
    m = best[7, 12, 6, 'through the hill']; path = m[2]
    def cells(path, w, l): fp = footprints(w, l, N); return sorted({(p[1] // 2 + dz, p[2] // 2 + dx) for p in path for dz, dx in fp[p[0], p[1] % 2, p[2] % 2]})
    if path:
        c = cells(path, 7, 12); hs = [h[q] for q in c]; cl = [ceil[q] - h[q] for q in c]; mid = [(b.x0 + p[2] / 2, b.z0 + p[1] / 2, float(h[p[1] // 2, p[2] // 2])) for p in path]; ln = sum(math.dist(mid[i][:2], mid[i + 1][:2]) for i in range(len(mid) - 1))
        g = {n: any(k[0] <= x <= k[3] + 1 and k[2] <= z <= k[5] + 1 for x, z, _ in mid) for n, k in gates.items()}; st = max(abs(mid[i][2] - mid[i + 1][2]) for i in range(len(mid) - 1))
        res('a1 drive, airbase - East gate - hill - main gate - yard', all(g.values()), 'a body 7 wide, 12 long, 6 high gets through with curves of 13 blocks: %d blocks of way, passes %s; floor closed under all %d covered columns; heights %.1f to %.1f, biggest step along the way %.2f; least free height %.1f' % (ln, g, len(c), min(hs), max(hs), st, min(cl)))
        json.dump([[round(x, 1), round(z, 1), y, p[0]] for (x, z, y), p in zip(mid, path)], open('%s/runs/%s/route.json' % (H, a.n), 'w'))
        # the same way as spaces for the game's own collision test
        with open('%s/runs/%s/q_sweep.txt' % (H, a.n), 'w') as o:
            for q in c: o.write('%d %.2f %d %d %.2f %d\n' % (b.x0 + q[1], h[q] + .02, b.z0 + q[0], b.x0 + q[1] + 1, max(hs[0], h[q]) + 5.9, b.z0 + q[0] + 1))
    else: res('a1 drive, airbase - East gate - hill - main gate - yard', False, 'a body 7 wide, 12 long, 6 high does not get through: ' + m[1])
    for n, r_ in (('sharpest curve that still gets through', (13, 14, 15, 16, 18, 20)),):
        ok = drivable(closed(h, yard_road), ceil, 7, 12, 6, N); st = [(12, k, i) for k in range(2 * (4838 - b.z0), 2 * (4849 - b.z0)) for i in range(2 * (-1126 - b.x0), 2 * (-1116 - b.x0)) if ok[12, k, i]]; g3 = {r: drive(ok, st, lambda p: -1191 < b.x0 + p[2] / 2 < -1172 and 4846 < b.z0 + p[1] / 2 < 4872, N, r)[0] is not None for r in r_}; res('a3b curves', None, 'the 7 x 12 x 6 body gets through with curves of radius: %s' % g3)
    m = best[7, 12, 6, 'direct road']; res('a2 drive, direct road airbase - yard', m[0], 'the same body on the road from the rear gate straight to the yard: ' + ('gets through' if m[0] else m[1]))
    res('a3 how much room', None, 'gets through the hill: ' + '; '.join('%dx%dx%d %s' % (*k[:3], 'yes' if v[0] else 'no (%s)' % v[1]) for k, v in best.items() if k[3] == 'through the hill'))
    wk = walkers(L); g2 = {n: [wk[:, z - b.z0, x - b.x0].any() for x, z in ((-1137, 4843), (-1150, 4786), (-1206, 4800), (-1206, 4857), (-1180, 4866))] for n in ('x',)}
    res('a4 walk the same way', all(g2['x']), 'on foot from the rear gate: apron, main drive, tunnel 3, yard reached: %s' % g2['x'])
    L.h, L.ceil, L.path = h, ceil, path


def walkers(L):
    if not hasattr(L, 'wk'):
        s = support(L.b, L.W, -1137, 4843, 70, .6); L.wk = flood(L.W, L.WC, [s] if s else [], 1.8, 1.0, 1.0)
    return L.wk


def feet_light(L, m):
    """block light where the feet and the head of a standing body are (the better one) for the supports in mask m: arrays x, h, z, light"""
    b = L.b; j, z, x = np.nonzero(m); h = L.W[j, z, x]; f = np.floor(h + 1e-3).astype(int) - b.y0; ny = b.ids.shape[0]; f = np.clip(f, 0, ny - 2); return x + b.x0, h, z + b.z0, np.maximum(b.bl[f, z, x], b.bl[f + 1, z, x]), b.bl[f, z, x]


def light(a, L):
    wk = walkers(L); b = L.b; lots = json.load(open(a.huts))['buildings'] if os.path.exists(a.huts) else []; inside = np.zeros(wk.shape[1:], bool); lot = np.zeros(wk.shape[1:], bool)
    for n, k in spaces(): inside[k[2] - b.z0:k[5] - b.z0 + 1, k[0] - b.x0:k[3] - b.x0 + 1] = True
    for q in lots: k = q['box']; lot[max(0, k[2] - b.z0):k[5] - b.z0 + 1, max(0, k[0] - b.x0):k[3] - b.x0 + 1] = True
    low = (L.W >= 67.9) & (L.W <= 71.1); m = wk & inside[None] & ~lot[None] & low; x, h, z, l, lf = feet_light(L, m); dark = l < 8
    res('c1 light in tunnels, halls and gates', len(l) > 3000 and not dark.any(), '%d places to stand (without the buildings), lowest block light %d, under 8: %d %s' % (len(l), l.min() if len(l) else -1, dark.sum(), [(int(p), float(q), int(r), int(s)) for p, q, r, s in zip(x[dark], h[dark], z[dark], l[dark])][:8]))
    # in front of the doors of the 13 buildings: 3 columns out from every door in the front face
    rows = []; 
    for q in lots:
        for d in front_doors(L, q): rows.append((q['name'], *d))
    bad = []; n = 0
    for name, x, y, z, (dx, dz) in rows:
        for i in range(1, 4):
            for s in (-1, 0, 1):
                X, Z = x + dx * i + (s if dx == 0 else 0), z + dz * i + (s if dz == 0 else 0); c = support(b, L.W, X, Z, y, 1.6)
                if c is None or not wk[c]: continue
                m1 = np.zeros(wk.shape, bool); m1[c] = True; _, hh, _, l1, _ = feet_light(L, m1); n += 1
                if l1[0] < 8: bad.append((name, X, float(hh[0]), Z, int(l1[0])))
    res('c2 light in front of the doors', not bad and n > 0, '%d places in front of %d front doors of %d buildings; under 8: %d %s' % (n, len(rows), len({r[0] for r in rows}), len(bad), bad[:8]))
    road = wk & ~inside[None] & ~lot[None] & (np.abs(L.W - 69.5) <= 1.6); j = np.isin(b.ids, np.nonzero(b.pal.mask(lambda s: bool(re.search(r'concrete|polished_deepslate|deepslate_tile|smooth_stone|polished_andesite|stone_brick', A.base(s)))))[0]); x, h, z, l, lf = feet_light(L, road & j & (np.arange(wk.shape[2]) + b.x0 < -1133)[None, None])
    res('c3 light on the roads outside', None, '%d places on paved ground outside; block light 0: %d, under 8: %d' % (len(l), (l == 0).sum(), (l < 8).sum()))


TURN = {'NONE': 0, 'R90': 1, 'R180': 2, 'R270': 3}; FRONT = [(0, -1), (1, 0), (0, 1), (-1, 0)]        # the front of a file is its north side


def front_doors(L, q):
    """lower halves of doors within 4 blocks of the front face of a building, with the way out"""
    x0, y0, z0, x1, y1, z1 = q['box']; dx, dz = FRONT[TURN[q['turn']]]; b = L.b; out = []; f = y0 + 1
    for y in range(f, f + 3):
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                st = b.at(x, y, z)
                if A.base(st).endswith('_door') and 'half=lower' in st:
                    far = (x1 - x if dx > 0 else x - x0) if dx else (z1 - z if dz > 0 else z - z0)
                    if far <= 5: out.append((x, y, z, (dx, dz)))
    return out


def doors(a, L):
    wk = walkers(L); b = L.b; lots = json.load(open(a.huts))['buildings']; ok_all = True; rows = []
    for q in lots:
        hx, hy, hz = q['hut']; x0, y0, z0, x1, y1, z1 = q['box']; fl = y0 + 1; dx, dz = FRONT[TURN[q['turn']]]; stands = b.at(hx, hy, hz) == 'missing' or 'blockhut' in b.at(hx, hy, hz)
        near = [(x, z) for x in range(hx - 2, hx + 3) for z in range(hz - 2, hz + 3) if (x, z) != (hx, hz)]; reach = any((lambda c: c and wk[c])(support(b, L.W, x, z, hy, 1.1)) for x, z in near)
        d = front_doors(L, q); dr = [any((lambda c: c and wk[c])(support(b, L.W, x + dx * i, z + dz * i, y, 1.6)) for i in (1, 2, 3)) for x, y, z, _ in d]
        # free front: the row of ground just outside the front face
        fr = [(x, z0 - 1 if dz < 0 else z1 + 1) for x in range(x0, x1 + 1)] if dz else [(x1 + 1 if dx > 0 else x0 - 1, z) for z in range(z0, z1 + 1)]; free = sum(bool((lambda c: c and wk[c])(support(b, L.W, x, z, fl + 1, 1.6))) for x, z in fr)
        good = stands and reach and (not d or any(dr)) and free >= 3; ok_all &= good; rows.append('%s: hut block %s, reached on foot %s, front doors %d (reached %d), free front %d of %d%s' % (q['name'], 'stands' if stands else 'MISSING', 'yes' if reach else 'NO', len(d), sum(dr), free, len(fr), '' if good else '  <<<'))
    res('d1 every building reachable on foot from the airbase', ok_all, '13 buildings' + ''.join('\n        ' + r for r in rows))
    # the ground round the outdoor buildings: 1 and 3 blocks outside the lot
    out = []; bad = 0
    for q in lots:
        if q['id'] not in ('HQ', 'K1', 'T1', 'T2'): continue
        x0, y0, z0, x1, y1, z1 = q['box']; fl = q.get('floor', y0 + 1) + 1
        for r in (1, 3):
            ring = [(x, z) for x in range(x0 - r, x1 + r + 1) for z in (z0 - r, z1 + r)] + [(x, z) for z in range(z0 - r + 1, z1 + r) for x in (x0 - r, x1 + r)]; gs = [ground(L, x, z) for x, z in ring]; hs = [g[0] - fl for g in gs]; w = [(x, z, h) for (x, z), h, g in zip(ring, hs, gs) if (h > 1 or h < -1.5) and NATURAL.search(g[1])]; wall = sum((h > 1 or h < -1.5) and not NATURAL.search(g[1]) for h, g in zip(hs, gs))
            out.append('%s, %d out: %+.1f to %+.1f against the floor; bare earth more than 1 above or 1.5 below: %d of %d columns %s; walls, stairs, posts there: %d' % (q['name'], r, min(hs), max(hs), len(w), len(ring), w[:4], wall)); bad += len(w) if r == 1 else 0
    res('d2 ground round the outdoor buildings', bad == 0, 'level lots' + ''.join('\n        ' + r for r in out))


def ground(L, x, z):
    """height of the natural or paved ground in a column: the highest full block that is no plant and no part of a building above it, seen from y 84 down"""
    b = L.b; c = b.ids[:, z - b.z0, x - b.x0]
    for y in range(min(84, b.y1), b.y0, -1):
        s = b.pal.names[c[y - b.y0]]
        if s != 'minecraft:air' and not PLANT.search(A.base(s)) and L.hi[c[y - b.y0]] > 0 and not re.search(r'fence|bars|lantern|wall|post|chain|torch', s): return y + float(L.hi[c[y - b.y0]]), A.base(s)
    return float(b.y0), 'nothing'


NATURAL = re.compile(r':(grass_block|dirt|coarse_dirt|podzol|rooted_dirt|stone|andesite|diorite|granite|gravel|sand|clay|tuff|.*_ore|mycelium|moss_block)$')


def fluids(a, L):
    b = L.b; names = b.pal.names; fl = b.pal.mask(fluid)[b.ids]; air = np.zeros(b.ids.shape, bool); hall = np.zeros(b.ids.shape, bool)
    for n, k in spaces(): hall[b.cut(k[0], k[3], k[1], min(k[4], b.y1), k[2], k[5])] = True
    free = L.hi[b.ids] < -5; inside = fl & hall; res('b1 no water or lava in the halls', not inside.any(), 'cells of water, lava or other fluids inside the %d planned air boxes: %d %s' % (len(spaces()), inside.sum(), [(int(x) + b.x0, int(y) + b.y0, int(z) + b.z0, names[b.ids[y, z, x]]) for y, z, x in np.argwhere(inside)[:6]]))
    g = hall.copy()
    for ax in range(3): g |= np.roll(hall, 1, ax) | np.roll(hall, -1, ax)
    touch = fl & g & ~hall; res('b2 no fluid behind a hall wall that could run in', None if touch.any() else True, 'fluid cells directly beside, above or below the air boxes: %d %s' % (touch.sum(), [(int(x) + b.x0, int(y) + b.y0, int(z) + b.z0, names[b.ids[y, z, x]]) for y, z, x in np.argwhere(touch)[:8]]))
    fa = b.pal.mask(lambda s: bool(FALLS.search(A.base(s))))[b.ids]; loose = np.zeros_like(fa); loose[1:] = fa[1:] & (free | fl)[:-1]; near = hall.copy()
    for _ in range(12):
        q = near.copy()
        for ax in range(3): q |= np.roll(near, 1, ax) | np.roll(near, -1, ax)
        near = q
    fa2 = b.pal.mask(lambda s: 'anvil' in s)[b.ids]; loose0 = loose & near
    if a.before:
        q0 = A.Box(A.Regions(a.before + '/region'), b.pal, b.x0, b.x1, b.y0, b.y1, b.z0, b.z1, False, False); lo2, hi2 = L.sh.arrays(b.pal); f0 = b.pal.mask(lambda s: bool(FALLS.search(A.base(s))))[q0.ids]; l0 = np.zeros_like(f0); fr0 = (hi2 < -5)[q0.ids] | b.pal.mask(fluid)[q0.ids]; l0[1:] = f0[1:] & fr0[:-1]; loose &= ~l0
    res('b3 nothing hangs loose near the halls', not (loose & near).any(), 'before the evening %d such blocks hung in caves, left as they were; new ones: ' % loose0.sum() + 'sand, gravel and the like with nothing under it within 12 blocks of the halls: %d %s; inside the halls: %d' % ((loose & near).sum(), [(int(x) + b.x0, int(y) + b.y0, int(z) + b.z0, names[b.ids[y, z, x]]) for y, z, x in np.argwhere(loose & near)[:6]], (fa & hall & ~fa2).sum()))
    E = A.entities((a.world or '%s/runs/%s/world' % (H, a.n)) + '/entities'); f = [e[:4] for e in E if e[0] == 'minecraft:falling_block' and -1330 < e[1] < -930]; it = [e for e in E if e[0] == 'minecraft:item' and -1310 < e[1] < -1120 and 4680 < e[3] < 4930 and 66 < e[2] < 84]
    res('b4 no falling blocks saved, litter', not f, 'falling blocks %d; items lying about on the hill side at road height: %d (%s)' % (len(f), len(it), collections.Counter(A.plain(e[4]).get('Item', {}).get('id') for e in it).most_common(8)))


# ---------------------------------------------------------------- (e) and (f): what changed
def chunks_of(folder): return sorted((int(f.split('.')[1]), int(f.split('.')[2])) for f in os.listdir(folder) if f.endswith('.mca') and os.path.getsize(folder + '/' + f) >= 8192)


def differences(a, pal):
    """every changed cell of all chunks that are in the copy: rows x y z before after; plus block entities before and after"""
    rb = A.Regions(a.before + '/region'); ra = A.Regions((a.world or '%s/runs/%s/world' % (H, a.n)) + '/region'); D = []; BE0, BE1 = {}, {}; n = 0; gone = []
    for rx, rz in chunks_of(a.before + '/region'):
        if abs(rx) > 100: continue
        for i in range(1024):
            cx, cz = rx * 32 + i % 32, rz * 32 + i // 32; p = rb.chunk(cx, cz)
            if p is None or not str(p.get('Status', '')).endswith('full'): continue
            q = ra.chunk(cx, cz); n += 1
            if q is None: gone.append((cx, cz)); continue
            s0 = {s['Y']: s.get('block_states') for s in p['sections']}; s1 = {s['Y']: s.get('block_states') for s in q['sections']}
            for Y in s0.keys() | s1.keys():
                u, v = s0.get(Y), s1.get(Y)
                if u is None and v is None: continue
                if u and v and 'data' not in u and 'data' not in v and A.state_name(u['palette'][0]) == A.state_name(v['palette'][0]): continue
                e = []
                for w in (u, v):
                    if not w: e.append(np.full(4096, pal.get('minecraft:air'), np.int32)); continue
                    pl = np.array([pal.get(A.state_name(k)) for k in w['palette']], np.int32); e.append(np.full(4096, pl[0]) if 'data' not in w else pl[A.unpack(w['data'], len(pl))])
                d = np.nonzero(e[0] != e[1])[0]
                if len(d): D.append(np.stack([cx * 16 + d % 16, Y * 16 + d // 256, cz * 16 + d // 16 % 16, e[0][d], e[1][d]], 1))
            for c, o in ((p, BE0), (q, BE1)):
                for t in c.get('block_entities', ()): o[t['x'], t['y'], t['z']] = t
        rb.raw.pop((rx, rz), None); ra.raw.pop((rx, rz), None)
    return (np.concatenate(D) if D else np.zeros((0, 5), int)), BE0, BE1, n, gone


WILD = re.compile(r'^(missing|minecraft:(void_air|cave_air|air|stone|dirt|grass_block|coarse_dirt|rooted_dirt|podzol|mycelium|mud|clay|gravel|sand|red_sand|sandstone|red_sandstone|andesite|diorite|granite|deepslate|tuff|calcite|dripstone_block|pointed_dripstone|amethyst.*|budding_amethyst|.*_amethyst_bud|smooth_basalt|basalt|blackstone|bedrock|obsidian|magma_block|water|lava|bubble_column|ice|packed_ice|blue_ice|snow.*|powder_snow|.*_ore|raw_.*_block|.*leaves|.*_log|.*_wood|.*sapling|.*grass|fern|large_fern|dead_bush|.*mushroom.*|vine|.*vines.*|glow_lichen|kelp.*|.*seagrass|sea_pickle|.*coral.*|sugar_cane|bamboo.*|cactus|melon|pumpkin|carved_pumpkin|lily_pad|.*berry.*|cocoa|.*moss.*|azalea|flowering_azalea|.*dripleaf.*|spore_blossom|hanging_roots|sculk.*|cobweb|dandelion|poppy|blue_orchid|allium|azure_bluet|.*tulip|oxeye_daisy|cornflower|lily_of_the_valley|sunflower|lilac|rose_bush|peony|torchflower|pink_petals|bee_nest|suspicious_.*|farmland|fire)|biomesoplenty:(?!.*(planks|slab|stairs|fence|door|sign|button)).*|.*:.*(_ore|ore$|_bush|leaves|leaf_pile|sprout|barley|reed)|create:(limestone|scoria|scorchia|crimsite|ochrum|asurine|veridium|tuff.*)|cgs:guano_block|tfmg:(lignite|bauxite|galena|fireclay)|create_new_age:magnetite_block|ad_astra:oil|mekanism:block_salt|quark:.*|farmersdelight:(wild_.*|sandy_shrub|brown_mushroom_colony|red_mushroom_colony)|garnished:.*(kelp|grass).*|create_winery:.*|undergarden:.*|ars_nouveau:.*(bush|archwood).*)$')
RUBBLE = ['minecraft:cobblestone', 'minecraft:oak_planks', 'minecraft:spruce_planks', 'minecraft:mossy_cobblestone', 'minecraft:stone_bricks', 'minecraft:cobblestone_stairs', 'minecraft:chest', 'minecraft:torch', 'minecraft:wall_torch']
NOISE = [(r'^minecraft:(chest|barrel|trapped_chest)$', r'^lootr:'),  # the mod Lootr takes over loot chests of the world when they load
    # what the world does by itself: (before, after) as patterns on the names
    (r'^(minecraft:grass_block|minecraft:dirt|minecraft:podzol|minecraft:mycelium)$', r'^(minecraft:grass_block|minecraft:dirt|minecraft:podzol|minecraft:mycelium)$'), (r'leaves|leaf_pile|air$|snow$', r'leaves|leaf_pile|air$|snow$'),
    (r'(water|lava|kelp|seagrass|bubble_column|magma|air|ice|obsidian|cobblestone|stone|fire)$', r'(water|lava|kelp|kelp_plant|seagrass|bubble_column|air|ice|obsidian|cobblestone|stone|fire)$'), (r'(vine|vines|vines_plant|roots|lichen|sugar_cane|reed|bamboo|amethyst.*|mushroom|toadstool|berr.*|crop.*|sapling|air|copper.*|farmland|dirt|dripstone|cactus|grass|fern|sprout|moss.*)$', r'(vine|vines|vines_plant|roots|lichen|sugar_cane|reed|bamboo|amethyst.*|mushroom|toadstool|berr.*|crop.*|sapling|air|copper.*|farmland|dirt|dripstone|cactus|grass|fern|sprout|moss.*)$'),
    (r'(gravel|sand|guano_block|air|water)$', r'(gravel|sand|guano_block|air|water)$')]


def planned(a, D):
    """cells inside the areas the three plans may change: airbase columns (its own mask), hill cells, building boxes"""
    x, y, z = D[:, 0], D[:, 1], D[:, 2]; ok = np.zeros(len(D), bool); why = np.zeros(len(D), np.uint8)
    p = np.load(a.air + '/plan2.npz', allow_pickle=True); m = p['edit'].astype(bool); x0, z0 = AIR0; assert m.shape == (535, 295), m.shape
    i, j = z - z0, x - x0; q = (i >= 0) & (i < m.shape[0]) & (j >= 0) & (j < m.shape[1]); q[q] = m[i[q], j[q]]; why[q & (y >= 20)] = 1          # the slope under water reaches down to y 25
    t = np.load(a.hill + '/target.npz'); o = [int(k) for k in t['origin']]; ch = t['changed']; i, j, k = y - o[1], z - o[2], x - o[0]; q = (i >= 0) & (i < ch.shape[0]) & (j >= 0) & (j < ch.shape[1]) & (k >= 0) & (k < ch.shape[2]); q[q] = ch[i[q], j[q], k[q]]; why[q] = 2
    for b in json.load(open(a.huts))['buildings']: k = b['box']; why[(x >= k[0]) & (x <= k[3]) & (y >= k[1]) & (y <= k[4]) & (z >= k[2]) & (z <= k[5])] = 3
    return why


def owner_outside(a, L):
    pal = A.Palette(); t = time.time(); D, B0, B1, n, gone = differences(a, pal); why = planned(a, D); print('compared %d chunks in %.0f s: %d cells differ' % (n, time.time() - t, len(D)))
    res('f0 the copy is complete', not gone, '%d chunks of the copy looked at, %d of them gone afterwards; %d cells differ: %d in the airbase plan, %d in the hill plan, %d in the 13 building boxes, %d elsewhere' % (n, len(gone), len(D), (why == 1).sum(), (why == 2).sum(), (why == 3).sum(), (why == 0).sum()))
    nm = [A.base(s) for s in pal.names]; have = {(rx * 32 + i % 32, rz * 32 + i // 32) for rx, rz in chunks_of(a.before + '/region') for r0 in [A.Regions(a.before + '/region').data(rx, rz)] for i in range(1024) if r0[4 * i:4 * i + 3] != b'\0\0\0'}
    edge = np.array([any((x + i, z + j) not in have for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, z in zip((D[:, 0] >> 4).tolist(), (D[:, 2] >> 4).tolist())], bool) & (why == 0)          # beside land that is not in the copy: the lab invents that land anew and its ore reaches over the border
    E = D[(why == 0) & ~edge]; pairs = collections.defaultdict(list); noise = 0; state = 0
    for x, y, z, p, q in E.tolist():
        u, v = nm[p], nm[q]
        if u == v: state += 1; pairs['STATE ' + u].append((x, y, z, pal.names[p], pal.names[q])); continue
        if any(re.search(i, u) and re.search(j, v) for i, j in NOISE): noise += 1; pairs['noise'].append((x, y, z)); continue
        pairs[u + ' > ' + v].append((x, y, z))
    real = {k: v for k, v in pairs.items() if k != 'noise' and not k.startswith('STATE')}; built = {k: v for k, v in real.items()}
    top = sorted(real.items(), key=lambda q: -len(q[1]))[:12]; res('f1 nothing outside the planned areas changed', sum(len(v) for v in real.values()) == 0, '%d cells outside the three plans differ (and %d at the edge of the copy, a lab effect): %d natural (grass, leaves, water, gravel in caves), %d only in their state, %d others: %s' % (len(E), edge.sum(), noise, state, sum(len(v) for v in real.values()), '; '.join('%s %d at %s' % (k, len(v), v[0]) for k, v in top)))
    st = sorted(((k, v) for k, v in pairs.items() if k.startswith('STATE') and not re.search('leaves|water|lava|grass|kelp|vine|farmland|fire|copper|amethyst|sugar|bamboo|reed', k)), key=lambda q: -len(q[1])); print('   states only:', [(k, len(v), v[0]) for k, v in st[:12]])
    # ---- the owner's things: everything with an inventory or a machine in it that no world generator puts there, and every block of a placed kind
    skip = re.compile(r'lootr|mob_spawner|trial_spawner|sculk|bed$|campfire|beehive|bee_nest|decorated_pot|brushable|suspicious'); own0 = {k: v for k, v in B0.items() if not skip.search(v['id'])}; lost, moved, inv = [], [], []
    w3 = planned(a, np.array([[*k, 0, 0] for k in own0]) if own0 else np.zeros((0, 5), int))
    for (k, v), w in zip(own0.items(), w3):
        u = B1.get(k)
        if u is not None and u['id'].startswith('lootr:') and 'LootTable' in v: continue            # taken over by the mod Lootr
        if u is None or u['id'] != v['id']:
            if w == 0 or not natural_be(v): lost.append((k, v['id'], u and u['id'], int(w)))
        elif items(u) != items(v): inv.append((k, v['id'], items(v)[:120], items(u)[:120]))
    cnt = collections.Counter(v['id'] for v in own0.values()); res("e1 the owner's machines, chests, torches", not [q for q in lost if q[3] == 0], '%d blocks with contents of their own before (%s ...), gone or replaced: %d %s' % (len(own0), ', '.join('%s %d' % q for q in cnt.most_common(8)), len(lost), lost[:8]))
    res('e2 contents of chests and machines', not inv, 'other items inside than before: %d %s' % (len(inv), inv[:5]))
    built = np.array([not WILD.search(q) for q in nm], bool); c = D[built[D[:, 3]] & (np.array(nm)[D[:, 3]] != np.array(nm)[D[:, 4]])]; w = why[built[D[:, 3]] & (np.array(nm)[D[:, 3]] != np.array(nm)[D[:, 4]])]; k = lambda q: collections.Counter(nm[i] for i in q[:, 3].tolist()).most_common(9)
    P = {'yard machine and pump': (-1194, -1165, -61, 74, 4845, 4872), 'iron pad': (-1196, -1169, 60, 90, 4843, 4874), 'power terrace': (-1198, -1180, 72, 95, 4812, 4830), 'tunnels': (-1302, -1197, 60, 80, 4679, 4869)}; row = []; bad = 0
    for name, q in P.items():
        m = (c[:, 0] >= q[0]) & (c[:, 0] <= q[1]) & (c[:, 1] >= q[2]) & (c[:, 1] <= q[3]) & (c[:, 2] >= q[4]) & (c[:, 2] <= q[5]); v = c[m]; row.append('%s: built blocks of before that are gone or other now: %d %s %s' % (name, m.sum(), k(v), [(nm[i[3]], nm[i[4]], tuple(i[:3])) for i in v.tolist()][:3])); bad += int(m.sum()) if name != 'tunnels' else int((~np.isin(np.array(nm)[v[:, 3]], RUBBLE)).sum())
    m = (w == 0) & np.array([not nm[i].startswith('lootr:') for i in c[:, 4]], bool); row.append('anywhere else outside the plans: %d %s' % (m.sum(), k(c[m])))
    res('e3 yard, terrace, pad and tunnels: placed blocks', bad == 0 and not m.any(), ''.join('\n        ' + r for r in row))
    e0, e1 = A.entities(a.before + '/entities'), A.entities((a.world or '%s/runs/%s/world' % (H, a.n)) + '/entities'); own = re.compile(r'contraption|minecart|glue|item_frame|armor_stand|boat|painting|package|cannon|carriage|drone|_rover|airship|leash'); f = lambda E: collections.Counter((e[0], round(e[1]), round(e[2]), round(e[3])) for e in E if own.search(e[0]) and 'borehead' not in e[0] and 'citizen' not in e[0] and 'visitor' not in e[0] and 4096 < e[3] < 5120); u, v = f(e0), f(e1); miss = u - v; new = v - u
    res('e4 parked and placed things', not miss, 'carts, contraptions, glue, frames before %d, after %d; missing: %s; new: %s; floating wheels left: %d' % (sum(u.values()), sum(v.values()), list(miss)[:6], list(new)[:6], sum('borehead' in e[0] for e in e1)))
    json.dump(dict(pairs={k: [list(q[:3]) for q in v[:200]] for k, v in real.items()}), open('%s/runs/%s/outside.json' % (H, a.n), 'w'))


def natural_be(v): return v['id'] in ('minecraft:chest', 'minecraft:barrel', 'minecraft:furnace', 'minecraft:smoker', 'minecraft:blast_furnace', 'farmersdelight:cutting_board', 'minecraft:lectern', 'minecraft:hopper', 'minecraft:dispenser') and not items(v)


def items(t):
    """what lies in a block, as text, without the things that change by themselves"""
    out = []
    def walk(v):
        if isinstance(v, dict):
            if 'id' in v and ('count' in v or 'Count' in v): out.append('%s x%s' % (v['id'], v.get('count', v.get('Count')))); return
            for q in v.values(): walk(q)
        elif isinstance(v, list):
            for q in v: walk(q)
    walk(t); return ', '.join(sorted(out))


def spawnq(a, L):
    """questions for the game: every place on the roads and in the halls and buildings where a body can stand"""
    wk = walkers(L); b = L.b; low = wk & (L.W >= 67.9) & (L.W < 100); j, z, x = np.nonzero(low); h = L.W[j, z, x]; y = np.floor(h + 1e-3).astype(int); keep = (x + b.x0 <= -1133) & (z + b.z0 >= 4690) & (z + b.z0 <= 4918)
    inside = np.zeros(wk.shape[1:], bool)
    for n, k in spaces(): inside[k[2] - b.z0:k[5] - b.z0 + 1, k[0] - b.x0:k[3] - b.x0 + 1] = True
    pave = np.isin(b.ids, np.nonzero(b.pal.mask(lambda s: bool(re.search(r'concrete|polished_deepslate|deepslate_tile|smooth_stone|polished_andesite|stone_brick|iron_block|terracotta|carpet|planks|bricks', A.base(s)))))[0])[j, z, x]; keep &= inside[z, x] | pave; q = sorted({(int(p) + b.x0, int(r), int(s) + b.z0) for p, r, s in zip(x[keep], y[keep], z[keep])})
    B2 = A.Box(L.reg, b.pal, -1134, -967, 60, 112, 4598, 5058); lo, hi = L.sh.arrays(b.pal); W2, C2 = tops(B2, lo, hi); m2 = (np.nan_to_num(C2, nan=-1) >= 1.8) & (W2 >= 69.9) & (B2.bl[1:].max(0) > -1 if False else True)          # the airbase: every floor of it
    j2, z2, x2 = np.nonzero(m2); y2 = np.floor(W2[j2, z2, x2] + 1e-3).astype(int); air = sorted({(int(p) + B2.x0, int(r), int(s) + B2.z0) for p, r, s in zip(x2, y2, z2)}); L.lo, L.hi = L.sh.arrays(b.pal)
    open('%s/runs/%s/q_spawn.txt' % (H, a.n), 'w').write(''.join('%d %d %d\n' % k for k in q)); open('%s/runs/%s/q_spawn_airbase.txt' % (H, a.n), 'w').write(''.join('%d %d %d\n' % k for k in air[::3])); bl = np.array([b.bl[k[1] - b.y0, k[2] - b.z0, k[0] - b.x0] for k in q]); res('g1 dark places on roads, in halls and buildings', None, '%d places to stand; block light 0 (a monster could appear at night if nothing stops it): %d; the game is asked in the morning' % (len(q), (bl == 0).sum()))


def blueprints(a, L):
    """each building against its file, block names only, turned by my own code"""
    b = L.b; rows = []; bad = 0
    for q in json.load(open(a.huts))['buildings']:
        f = A.Blueprint('%s/%s.blueprint' % (a.style, q['path'])); ids, an = f.turned(TURN[q['turn']]); x0, y0, z0, x1, y1, z1 = q['box']; assert ids.shape == (y1 - y0 + 1, z1 - z0 + 1, x1 - x0 + 1), (q['name'], ids.shape); w = b.ids[b.cut(x0, x1, y0, y1, z0, z1)]
        want = np.array([A.base(s) for s in f.names]); have = np.array([A.base(s) for s in b.pal.names]); u, v = want[ids], have[w]; ph = np.char.startswith(u, 'structurize:'); d = (u != v) & ~ph; soft = d & np.isin(u, ['minecraft:grass_block', 'minecraft:dirt']) & np.isin(v, ['minecraft:grass_block', 'minecraft:dirt']); d &= ~soft
        up = '%s/%s%d.blueprint' % (a.style, q['path'][:-1], q['level'] + 1); work = ''
        if d.any() and q['id'] == 'T1' and os.path.exists(up):            # the engineer raises this one as his first job: every cell must be the old or the new building, or empty while he works
            g = A.Blueprint(up); i2 = g.turned(TURN[q['turn']])[0]; n2 = np.array([A.base(s) for s in g.names]); d &= (v != n2[i2]) & (v != 'minecraft:air'); work = ' (being raised to level %d)' % (q['level'] + 1)
        c = collections.Counter(zip(u[d].tolist(), v[d].tolist())); bad += int(d.sum()); sub = collections.Counter(v[ph].tolist()).most_common(3); rows.append('%s %s: %d cells, other block %d %s; left as it was (placeholder) %d %s' % (q['name'], q['path'].split('/')[-1] + work, ids.size, d.sum(), c.most_common(4), ph.sum(), sub if ph.sum() else ''))
    res('d3 buildings against their files', bad == 0, '%d wrong blocks' % bad + ''.join('\n        ' + r for r in rows))


def hanging(ids, solid):
    """True for blocks without any contact to the ground (over faces and edges); what touches the rim of the looked-at box counts as held"""
    m = solid[ids]; seen = np.zeros(m.shape, bool); seen[0] = m[0]; seen[:, 0] = m[:, 0]; seen[:, -1] = m[:, -1]; seen[:, :, 0] = m[:, :, 0]; seen[:, :, -1] = m[:, :, -1]
    def near(q):
        n = q.copy()
        for ax in range(3): i = [slice(None)] * 3; k = [slice(None)] * 3; i[ax], k[ax] = slice(1, None), slice(None, -1); n[tuple(i)] |= q[tuple(k)]; n[tuple(k)] |= q[tuple(i)]
        return n
    while True:
        a1 = near(seen); n = (a1 | (near(a1) & m)) & m | seen
        for ax1, ax2 in ((0, 1), (0, 2), (1, 2)):
            for s in (1, -1):
                for u in (1, -1):
                    q = np.roll(np.roll(seen, s, ax1), u, ax2); n |= q & m
        if (n == seen).all(): return m & ~seen
        seen = n


def floating(a, L):
    """things that hang in the air after the evening and did not before"""
    b = L.b; hi0 = L.sh.arrays(b.pal)[1]; solid = (hi0 > -5) | b.pal.mask(lambda s: bool(PLANT.search(A.base(s)))); f = hanging(b.ids, solid); q0 = A.Box(A.Regions(a.before + '/region'), b.pal, b.x0, b.x1, b.y0, b.y1, b.z0, b.z1, False, False); lo, hi = L.sh.arrays(b.pal); s2 = (hi > -5) | b.pal.mask(lambda s: bool(PLANT.search(A.base(s)))); f0 = hanging(q0.ids, s2); new = f & ~f0
    c = collections.Counter(A.base(b.pal.names[i]) for i in b.ids[new]); res('h1 nothing new floats in the air', new.sum() == 0, 'blocks of the hill side without any contact to the ground: %d before the evening, %d after, new %d: %s, for example %s' % (f0.sum(), f.sum(), new.sum(), c.most_common(6), [(int(x) + b.x0, int(y) + b.y0, int(z) + b.z0) for y, z, x in np.argwhere(new)[:6]]))


def game(a, L):
    """the answers of the living world (morning): q_* -> a_*"""
    r = '%s/runs/%s/' % (H, a.n)
    if os.path.exists(r + 'a_sweep.txt'):
        t = [l.rstrip('\n').split('\t') for l in open(r + 'a_sweep.txt')]; bad = [q for q in t if q[1] != '0']; res('a5 the same way asked in the game', not bad, "the game's own collision shapes: %d columns of the way from the floor to 5.9 above, blocked: %d %s" % (len(t), len(bad), [q[2][:80] for q in bad[:5]]))
    huts = json.load(open(a.huts))['buildings']; SP = spaces(); pal = A.Palette(); w = a.world or r + 'world'; N = A.Box(A.Regions(w + '/region'), pal, -1330, -960, 55, 112, 4590, 5135, False, False); O = A.Box(A.Regions(a.before + '/region'), pal, -1330, -960, 55, 112, 4590, 5135, False, False)
    nat = re.compile(r'grass_block|dirt|podzol|mud$|sand$|gravel|stone$|granite$|andesite$|diorite$|tuff|coarse|rooted|moss_block|leaves|_log|clay|deepslate$|snow|ice|calcite|ore$|water|pumpkin')
    def where(x, y, z):
        for q in huts:
            k = q['box']
            if min(k[0], k[3]) <= x <= max(k[0], k[3]) and min(k[1], k[4]) - 1 <= y <= max(k[1], k[4]) and min(k[2], k[5]) <= z <= max(k[2], k[5]): return 'building ' + q['name']
        for n, k in SP:
            if k[0] <= x <= k[3] and k[1] - 1 <= y <= k[4] and k[2] <= z <= k[5]: return 'hall or tunnel ' + n
        f = N.at(x, y, z) if N.at(x, y, z) != 'minecraft:air' and not PLANT.search(A.base(N.at(x, y, z))) and 'air' not in A.base(N.at(x, y, z)) else N.at(x, y - 1, z)
        if nat.search(A.base(f)): return 'natural ground, dark at night like before'
        return 'old place, untouched tonight' if O.at(x, y - 1, z) == N.at(x, y - 1, z) and O.at(x, y, z) == N.at(x, y, z) else 'built or paved tonight'
    for k, name in (('spawn', 'g2 no monster can appear on the roads, in the halls and buildings'), ('spawn_airbase', 'g3 no monster can appear on the airbase')):
        if os.path.exists(r + 'a_%s.txt' % k):
            t = [l.rstrip('\n').split('\t') for l in open(r + 'a_%s.txt' % k)]; said = [q[0] for q in t if q[0].startswith('#')]; t = [q for q in t if not q[0].startswith('#')]; n = sum(1 for _ in open(r + 'q_%s.txt' % k)); bad = [tuple(int(v) for v in q[0].split()) for q in t if q[1].startswith('SPAWN')]; c = collections.defaultdict(list)
            for q in bad: c[where(*q)].append(q)
            own = [q for q in ((-1236, 69, 4738), (-1234, 69, 4857), (-1237, 85, 4946)) if 'megatorch' in N.at(*q)]; near = lambda q: any(all(abs(q[i] - m[i]) <= 64 for i in range(3)) for m in own)      # torchmaster.toml megaTorchRadius = 64, a cube
            v = c.pop('built or paved tonight', []); far, cov = [q for q in v if not near(q)], [q for q in v if near(q)]
            if far: c['built or paved tonight'] = far
            if cov: c["built tonight, but inside the reach of one of the owner's %d mega torches" % len(own)] = cov
            hot = {w: v for w, v in c.items() if not w.startswith(('natural', 'old place', 'built tonight, but'))}
            res(name, not hot, 'asked the game at midnight for %d places: %d are dark enough by the light rule; a monster could really appear at %d, sorted: %s; in halls, buildings, on roads and floors of tonight: %d %s; %s (the lab copy has no record of the owner\'s own mega torches, so they do nothing here; on the real server they help as well)' % (n, len(t), len(bad), '; '.join('%s %d (for example %s)' % (w, len(v), v[0]) for w, v in sorted(c.items(), key=lambda q: -len(q[1]))) or 'none', sum(map(len, hot.values())), {w: v[:3] for w, v in list(hot.items())[:5]} or '', (said or [''])[0][:420]))
    for k in ('after', 'morning'):                                           # monsters that stand there already
        if os.path.exists(r + 'ents_%s.txt' % k):
            box = [q for _, q in spaces()] + [q['box'] for q in json.load(open(a.huts))['buildings']] + [(-1200, 67, 4843, -1133, 76, 4883), (-1163, 67, 4776, -1133, 76, 4862), (-1132, 69, 4600, -969, 101, 5056)]; e = [l.rstrip('\n').split('\t') for l in open(r + 'ents_%s.txt' % k)]
            m = [(q[0], round(float(q[1])), round(float(q[2])), round(float(q[3]))) for q in e if len(q) > 5 and q[5] == 'MONSTER' and any(u[0] <= float(q[1]) <= u[3] + 1 and u[1] - 1 <= float(q[2]) <= u[4] + 1 and u[2] <= float(q[3]) <= u[5] + 1 for u in box)]
            end = [q for q in m if q[0] == 'minecraft:enderman']; m = [q for q in m if q not in end]; when = 'end of the evening' if k == 'after' else 'after the restart'          # an enderman jumps 32 blocks through walls into any lit room, no lamp keeps him out
            res('g4 no monster inside, ' + when, not m, 'monsters in the halls, buildings, on the roads and the airbase: %d %s' % (len(m), m[:6]))
            if end: res('g5 an enderman is a guest, ' + when, None, '%s; light does not stop him, he jumps through walls; the game says that no monster can APPEAR in the halls (g2); he does nothing unless somebody looks him in the face' % end[:4])


def vehicles_(a, L):
    """the owner's assembled vehicles: the same blocks as before, the same place, nothing built into them, and do they stand in the way"""
    import vehicles as V
    w = a.world or '%s/runs/%s/world' % (H, a.n); f = lambda d: d + '/sublevels' if os.path.isdir(d + '/sublevels') else d + '/sable/sublevels'; S0, S1 = {}, {}
    for d, o in ((f(a.before), S0), (f(w), S1)):
        for p in sorted(glob.glob(d + '/*.slvls')):
            for _, n in V.blobs(p): o[V.ident(n)] = n                       # the last record of a vehicle counts
    rf = '%s/runs/%s/route.json' % (H, a.n); way = [tuple(q[:2]) for q in json.load(open(rf))] if os.path.exists(rf) else []; bad = []; rows = []; block = []
    for k, n in S0.items():
        b0, c0, e0 = V.vehicle(n); m = S1.get(k)
        if m is None: bad.append(k); rows.append('%s: GONE' % k[:8]); continue
        b1, c1, e1 = V.vehicle(m); q0, q1 = n['pose']['position'], m['pose']['position']; mv = math.dist([q0[i] for i in 'xyz'], [q1[i] for i in 'xyz']); o, c, r = m['pose']['orientation'], m['pose']['rotation_point'], q1; inside = []
        for x, y, z in e1:                                                  # where its parts are in the world now
            v = np.array((x + .5 - c['x'], y + .5 - c['y'], z + .5 - c['z'])); u = np.array((o['x'], o['y'], o['z'])); g = v + 2 * np.cross(u, np.cross(u, v) + o['w'] * v) + (r['x'], r['y'], r['z']); i = [math.floor(s) for s in g]
            if L.b.x0 <= i[0] <= L.b.x1 and L.b.y0 <= i[1] <= L.b.y1 and L.b.z0 <= i[2] <= L.b.z1 and L.hi[L.b.ids[i[1] - L.b.y0, i[2] - L.b.z0, i[0] - L.b.x0]] > -5: inside.append((*i, L.b.at(*i)))
        w1 = m['world_bounds']; hit = any(w1['minX'] - 3.5 < x < w1['maxX'] + 3.5 and w1['minZ'] - 3.5 < z < w1['maxZ'] + 3.5 for x, z in way); same = c0 == c1 and set(e0) == set(e1); ok = same and mv < 1 and not inside; ok or bad.append(k); hit and block.append(k)
        rows.append('%s: %d blocks, %s, middle x %.1f y %.1f z %.1f (moved %.2f), takes x %.1f..%.1f z %.1f..%.1f; world blocks inside its parts: %d %s; %s' % (k[:8], sum(b1.values()), 'the same as before' if same else 'NOT the same', q1['x'], q1['y'], q1['z'], mv, w1['minX'], w1['maxX'], w1['minZ'], w1['maxZ'], len(inside), inside[:3], 'STANDS ON THE WAY of the drive check' if hit else 'beside the way'))
    res("e5 the owner's vehicles are unharmed", not bad, '%d assembled vehicles' % len(S0) + ''.join('\n        ' + r for r in rows)); res('e6 the way is free of parked vehicles', None if block else True, '%d vehicle(s) stand on the way airbase - hill - yard' % len(block))


def surface(b, sh):
    """height of the ground in every column: the highest block with a body that is no plant (seen from above)"""
    hi = sh.arrays(b.pal)[1].copy(); hi[b.pal.mask(lambda s: bool(PLANT.search(A.base(s))) or bool(re.search(r'chain|lantern|_wall|fence|bars|torch|sign', s)))] = -9; h = hi[b.ids] > -5; ny = h.shape[0]; j = ny - 1 - h[::-1].argmax(0); return np.where(h.any(0), b.y0 + j + np.take_along_axis(hi[b.ids], j[None], 0)[0], np.nan)


def pits(a, L):
    """holes one or two blocks wide and three or more deep in the open ground that were not there before, in the whole worked-on area"""
    q = (-1235, -935, 40, 112, 4566, 5110); b1 = A.Box(L.reg, L.b.pal, *q, light=False, be=False); b0 = A.Box(A.Regions(a.before + '/region'), L.b.pal, *q, light=False, be=False); H1, H0 = surface(b1, L.sh), surface(b0, L.sh)
    def deep(h):
        out = np.zeros(h.shape, bool)
        for w, d in ((1, 1), (2, 1), (1, 2), (2, 2)):                       # size of the hole along z and x
            z, x = h.shape; core = np.full(h.shape, -1e3); rim = np.full(h.shape, 1e3)
            for i in range(-1, w + 1):
                for k in range(-1, d + 1):
                    s = np.full(h.shape, np.nan); z0, z1, x0, x1 = max(0, -i), min(z, z - i), max(0, -k), min(x, x - k); s[z0:z1, x0:x1] = h[z0 + i:z1 + i, x0 + k:x1 + k]
                    if 0 <= i < w and 0 <= k < d: core = np.fmax(core, s)
                    elif 0 <= i < w or 0 <= k < d: rim = np.fmin(rim, s)
            m = (rim - core >= 2.9) & (rim < 1e3) & (core > -1e3)
            for i in range(w):
                for k in range(d): out[i:, k:] |= m[:z - i, :x - k]
        return out
    d1, d0 = deep(H1), deep(H0); ch = np.abs(np.nan_to_num(H1) - np.nan_to_num(H0)) > .01; nr = ch.copy()
    for _ in range(8): k = nr.copy(); k[1:] |= nr[:-1]; k[:-1] |= nr[1:]; k[:, 1:] |= nr[:, :-1]; k[:, :-1] |= nr[:, 1:]; nr = k          # within 8 columns of changed ground
    n = d1 & (~d0 | nr) & (np.nan_to_num(H1) >= 60); wet = b1.pal.mask(fluid)[np.take_along_axis(b1.ids, np.clip(np.nan_to_num(H1).astype(int) - b1.y0, 0, b1.ids.shape[0] - 1)[None], 0)[0]]; n &= ~wet; F = np.load(a.air + '/plan2.npz', allow_pickle=True)['F'].astype(bool); fz, fx = np.nonzero(F); fz, fx = fz + AIR0[1] - q[4], fx + AIR0[0] - q[0]; k = (fz >= 0) & (fz < n.shape[0]) & (fx >= 0) & (fx < n.shape[1]); n[fz[k], fx[k]] = False          # not the airbase itself: that is the owner's own drawing
    w = [(int(x) + q[0], float(H1[z, x]), int(z) + q[4], 'was there before' if d0[z, x] else 'new') for z, x in np.argwhere(n)]; shut = [k for k in w if -1238 <= k[0] <= -1216 and k[2] < 4693]; low = [k for k in w if k[1] < 74 and k not in shut]
    res('h2 no pits to fall into', not low, 'holes 1 or 2 blocks wide and 3 or more deep within 8 blocks of changed ground: at road height (under y 74) %d %s; behind the closed north gate %d; higher up on the hill %d %s' % (len(low), low[:8], len(shut), sum(k[1] >= 74 for k in w), [k for k in w if k[1] >= 74][:6]))
    b = L.b; g0 = A.Box(A.Regions(a.before + '/region'), b.pal, b.x0, b.x1, b.y0, b.y1, b.z0, b.z1, False, False); lot = np.zeros(b.ids.shape, bool)
    for k in json.load(open(a.huts))['buildings']: k = k['box']; lot[b.cut(k[0], k[3], k[1], min(k[4], b.y1), k[2], k[5])] = True
    t = np.load(a.hill + '/target.npz'); o = [int(v) for v in t['origin']]; ch = np.zeros(b.ids.shape, bool); c = t['changed']; y, z, x = np.nonzero(c); y, z, x = y + o[1] - b.y0, z + o[2] - b.z0, x + o[0] - b.x0; k = (y >= 0) & (y < b.ids.shape[0]) & (z >= 0) & (z < b.ids.shape[1]) & (x >= 0) & (x < b.ids.shape[2]); ch[y[k], z[k], x[k]] = True
    fm = b.pal.mask(lambda s: bool(re.search(r'(^|:)(sand|red_sand|gravel)$|concrete_powder', A.base(s)))); st = json.loads(bytes(t['states']).decode()); T = np.array([bool(re.search(r'(gravel|sand|powder)$', A.base(s))) for s in st])[t['T']]; pl = np.zeros(b.ids.shape, bool); pl[y[k], z[k], x[k]] = T[np.nonzero(c)][k]
    new = fm[b.ids] & ~fm[g0.ids] & ch & ~lot & ~pl; w = [(int(x) + b.x0, int(y) + b.y0, int(z) + b.z0) for y, z, x in np.argwhere(new)]; res('b5 no gravel or sand fallen into the finished work', not w, 'cells of the hill work that hold gravel or sand although the plan wants something else there: %d %s' % (len(w), w[:8]))


CLIMB = re.compile(r'(^|:|_)(ladder|ladders|vine|vines|scaffolding|metal_scaffolding|andesite_scaffolding|brass_scaffolding|copper_scaffolding)$|_ladder$|^minecraft:(water|bubble_column|kelp|kelp_plant|seagrass|tall_seagrass)$')


def trapped(b, sh):
    """{(x, z): [y]} = places a player on foot can get into (from anywhere on the surface: walking, jumping one block, falling, climbing, swimming) and out of which no way leads to the pad, the airbase road or the edge of the looked-at area"""
    lo, hi = sh.arrays(b.pal); W, C = tops(b, lo, hi, b.pal.mask(lambda s: bool(DOOR.search(A.base(s))) or 'constructiontape' in s)); need = 1.8; ok = np.nan_to_num(C, nan=-1) >= need; ny, nz, nx = b.ids.shape          # doors: iron ones too, the engineer's lab run opened each from both sides
    cl = b.pal.mask(lambda s: bool(CLIMB.search(A.base(s))) or 'waterlogged=true' in s)[b.ids]; segs = {}; cols = {}
    for z, x in np.argwhere(cl.any(0)).tolist():
        ys = np.nonzero(cl[:, z, x])[0] + b.y0; cut = np.nonzero(np.diff(ys) > 1)[0]; segs[z, x] = [(int(u), int(v)) for u, v in zip(ys[np.r_[0, cut + 1]], ys[np.r_[cut, len(ys) - 1]])]
    J = np.where(ok.any(0), ny - 1 - ok[::-1].argmax(0), -1); near = ((0, 1), (0, -1), (1, 0), (-1, 0)); surf = [('s', int(J[z, x]), z, x) for z in range(nz) for x in range(nx) if J[z, x] >= 0]
    home = [('s', *k) for k in (support(b, W, -1137, 4843, 70, .6), support(b, W, -1180, 4866, 69, .6)) if k] + [u for u in surf if u[2] in (0, nz - 1) or u[3] in (0, nx - 1)]
    def col(z, x):
        q = cols.get((z, x))
        if q is None: q = cols[z, x] = [(int(j), float(W[j, z, x]), float(C[j, z, x])) for j in np.nonzero(ok[:, z, x])[0]]
        return q
    seen = set(surf) | set(home); back = collections.defaultdict(list); q = collections.deque(seen)
    while q:
        u = q.popleft(); out = []
        if u[0] == 's':
            _, j, z, x = u; h, c = float(W[j, z, x]), float(C[j, z, x])
            for dz, dx in near:
                n, m = z + dz, x + dx
                if not (0 <= n < nz and 0 <= m < nx): continue
                for k, hk, ck in col(n, m):
                    d = hk - h
                    if d <= 1.26 and (d <= 0 and ck - need >= -d - .01 or d > 0 and c - need >= d - .01): out.append(('s', k, n, m))
                for i, (y1, y2) in enumerate(segs.get((n, m), ())):
                    if y1 - 1.2 <= h <= y2 + 1.2: out.append(('c', n, m, i))
            for i, (y1, y2) in enumerate(segs.get((z, x), ())):
                if y1 - 1.2 <= h <= y2 + 1.2: out.append(('c', z, x, i))
        else:
            _, z, x, i = u; y1, y2 = segs[z, x][i]
            for dz, dx in near + ((0, 0),):
                n, m = z + dz, x + dx
                if not (0 <= n < nz and 0 <= m < nx): continue
                for k, hk, ck in col(n, m):
                    if y1 - 1.2 <= hk <= y2 + 1.26 or hk < y1 and ck - need >= y1 - hk - .01 and (dz, dx) == (0, 0): out.append(('s', k, n, m))
                for i2, (v1, v2) in enumerate(segs.get((n, m), ())):
                    if (n, m, i2) != (z, x, i) and v1 <= y2 + 1 and y1 <= v2 + 1: out.append(('c', n, m, i2))
        for v in out:
            back[v].append(u)
            if v not in seen: seen.add(v); q.append(v)
    good = set(home); q = collections.deque(good)
    while q:
        for v in back[q.popleft()]:
            if v not in good: good.add(v); q.append(v)
    bad = collections.defaultdict(list)
    for u in seen:
        if u not in good and u[0] == 's': bad[u[3] + b.x0, u[2] + b.z0].append(round(float(W[u[1], u[2], u[3]]), 1))
    return bad, len(seen)


def fields(pts):
    """connected fields of {(x, z): [y]}"""
    left = set(pts); out = []
    while left:
        s = left.pop(); g = [s]; q = [s]
        while q:
            x, z = q.pop()
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    k = (x + dx, z + dz)
                    if k in left: left.remove(k); g.append(k); q.append(k)
        out.append(g)
    return sorted(out, key=len, reverse=True)


def traps(a, L):
    """a trap is new when a player could get out of the same place before tonight, or when the place did not exist"""
    q = (-1345, -1080, 55, 118, 4600, 4985); b = A.Box(L.reg, L.pal, *q, False, False); a.overlay and overlay(a, b, L.pal); g0 = A.Box(A.Regions(a.before + '/region'), L.pal, *q, False, False); now, n = trapped(b, L.sh); was, _ = trapped(g0, L.sh)
    new = {k: [y for y in v if not any(abs(y - u) < 3 for u in was.get(k, ()))] for k, v in now.items()}; new = {k: v for k, v in new.items() if v}; F = [g for g in fields(new) if len(g) >= 3]; L.trap = F
    txt = lambda g: '%d places x %d..%d z %d..%d y %.0f..%.0f, floor %s' % (len(g), min(k[0] for k in g), max(k[0] for k in g), min(k[1] for k in g), max(k[1] for k in g), min(min(new[k]) for k in g), max(max(new[k]) for k in g), collections.Counter(A.base(b.at(k[0], int(math.ceil(min(new[k]))) - 1, k[1])).split(':')[1] for k in g).most_common(2))
    K = json.load(open(H + '/known-crevices.json')); known = [g for g in F if any(min(k[0] for k in g) >= f['x'][0] - 1 and max(k[0] for k in g) <= f['x'][1] + 1 and min(k[1] for k in g) >= f['z'][0] - 1 and max(k[1] for k in g) <= f['z'][1] + 1 and min(min(new[k]) for k in g) >= f['y'][0] - 2 and max(max(new[k]) for k in g) <= f['y'][1] + 2 for f in K)]; fresh = [g for g in F if g not in known]
    res('h3 nowhere trapped', not fresh, 'a player on foot, from anywhere on the hill: %d places looked at; places without a way out that were not there or had a way out before tonight, and are not the known crevices on the hilltop: %d fields of 3 or more: %s; for comparison, natural holes without a way out: %d places before, %d now' % (n, len(fresh), [txt(g) for g in fresh[:8]] or 'none', sum(map(len, was.values())), sum(map(len, now.values()))))
    if known: res('h4 known crevices', None, 'finding F10, natural, open before tonight as well, not closed by order of the lead: %d fields inside the hill under crevices on its top; who falls in has to dig: %s' % (len(known), [txt(g) for g in known[:8]]))


def disk(a, L):
    """finding F4: when did each changed chunk really reach the disk (the recorder diskwatch.py looked every 5 s during the evening)"""
    import diskwatch as D
    f = '%s/runs/%s/watch.pkl' % (H, a.n)
    if not os.path.exists(f): return
    F = json.load(open('%s/runs/%s/facts.json' % (H, a.n))); E = [(k, t) for k, t in F.get('events', [])]; d, rows = D.report(f, a.world, a.before); stop = next((t for k, t in E if k == 'stop'), None); n = len(rows)
    if not n: return
    up = lambda t: sum(r['since'] is not None and r['since'] <= t for r in rows); part = lambda q: sum(1 for r in rows if q(r)); last = [(k, up(t + 5)) for k, t in E if t <= (stop or 9e99)]; early = up(stop) if stop else 0
    far = part(lambda r: (r['since'] is None or stop and r['since'] > stop) and max(abs(r['chunk'][0] + 74), abs(r['chunk'][1] - 303)) > 12)
    res('i1 when the new land is really on disk', None, '%d chunks changed in the evening; lying on disk with their final land: %s; %d only through the clean stop, %d of those more than 12 chunks from the pad' % (n, '; '.join('%s: %d' % q for q in last), n - early, far))


PARTS = dict(disk=disk, route=route, pits=pits, traps=traps, vehicles=vehicles_, light=light, fluid=fluids, doors=doors, blueprint=blueprints, spawn=spawnq, float=floating, game=game, owner=owner_outside)
if __name__ == '__main__':
    a = ap.parse_args(); SUF = a.suffix; f = '%s/runs/%s/facts.json' % (H, a.n)
    if os.path.exists(f):                                                # a rehearsal: its own parts and its own copy of the world, unless something else is asked for
        q = json.load(open(f)); given = ' '.join(sys.argv)
        if '--before' not in given: a.before = q.get('world', a.before)
        for k, v in (('hill', 'hill'), ('air', 'airbase')):
            if '--' + k not in given and 'parts' in q: setattr(a, k, os.path.dirname(q['parts'][v]['file']))
        if '--huts' not in given and 'parts' in q: a.huts = os.path.dirname(q['parts']['colony']['file']) + '/huts.json'
        if not a.world: a.world = S + '/lab-dress/world4'
    print('world %s, before %s, hill %s, airbase %s, huts %s' % (a.world, a.before, a.hill, a.air, a.huts)); L = Look(a)
    for p in a.parts or PARTS:
        try: PARTS[p](a, L)
        except Exception as e: import traceback; traceback.print_exc(); res(p, False, 'my own check broke off: %r' % e)
    f = '%s/runs/%s/checks.json' % (H, a.n); old = json.load(open(f)) if os.path.exists(f) else []; json.dump([q for q in old if q[0] not in {k[0] for k in OUT}] + OUT, open(f, 'w'), indent=1); print('%d checks, %d FAIL' % (len(OUT), sum(q[1] == 'FAIL' for q in OUT)))
