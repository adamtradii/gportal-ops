"""Self-check of the yard road in routes.json against the data it was designed from. Read-only.

Uses only routes.json and the raw copies (yard/win.* = block states of the newest world copy, yard/schem.* = the airbase schematic,
ents.pkl = entities); nothing of the design script. Prints one line per check and exits 1 if any check fails.
Run:  python3 check_yard.py [routes.json]
"""
import json, math, pickle, sys
import numpy as np

S = '/tmp/claude-0/s/964308353904/scratchpad/'
R = S + 'road/'
ROUTES = sys.argv[1] if len(sys.argv) > 1 else R + 'routes.json'
X_MIN, X_MAX = -1168, -1133          # the only columns a road cell may be in
PAD_X, GATE_X = -1169, -1132
STRIP = (-1168, -1163)
KINDS = {'full', 'slab_bottom', 'slab_top', 'shoulder', 'lamp'}
MIN_TURN = 12.1                      # the Humvee's tightest turn (Offroad wheel mount: 30 degrees of steering, wheelbase 7)

d = np.load(R + 'yard/win.npz'); W = d['W']; X0, X1, Z0, Z1, Y0, Y1 = [int(v) for v in d['win']]
states, BE = pickle.load(open(R + 'yard/win.pkl', 'rb')); names = [q.split('[')[0] for q in states]
SA = np.load(R + 'yard/schem.npy'); spal, ssize, _ = pickle.load(open(R + 'yard/schem.pkl', 'rb'))
AIRY = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air', 'minecraft:water', 'minecraft:lava'}
PLANT = ('short_grass', 'tall_grass', 'fern', 'leaves', '_log', 'dandelion', 'poppy', 'pumpkin', 'leaf_pile', 'sprout', 'bush', 'flower', 'mushroom',
         'daisy', 'cornflower', 'allium', 'azalea', 'sapling', 'vine', 'tulip', 'orchid', 'bluet', 'lilac', 'peony', 'rose', 'sugar_cane', 'moss_carpet', 'snow')
# natural ground of this pack (vanilla and modded stone, soil and ores), as in the site audit's classifier
NATURAL = set('minecraft:' + q for q in 'stone granite diorite andesite dirt grass_block gravel sand sandstone deepslate tuff calcite clay dripstone_block '
              'smooth_basalt coarse_dirt rooted_dirt magma_block amethyst_block budding_amethyst moss_block raw_copper_block podzol mud snow_block red_sand'.split())
NATURAL |= {'create:asurine', 'create:limestone', 'create:scoria', 'create:veridium', 'create:crimsite', 'create:ochrum', 'tfmg:galena', 'tfmg:fireclay',
            'tfmg:lignite', 'tfmg:bauxite', 'mekanism:block_salt', 'create_new_age:magnetite_block', 'cgs:guano_block'}


def nm(x, y, z): return names[W[y - Y0, z - Z0, x - X0]]
def st(x, y, z): return states[W[y - Y0, z - Z0, x - X0]]
def open_(n): return n in AIRY or (any(q in n for q in PLANT) and not any(q in n for q in ('stripped', 'planks', 'carved', 'jack_o')))
def natural(n): return n in NATURAL or n.endswith('_ore') or open_(n)


def top(x, z):
    for y in range(Y1, Y0 - 1, -1):
        if not open_(nm(x, y, z)): return y, st(x, y, z)


def sch(x, y, z):
    sx, sy, sz = z - 4600, y - 69, -969 - x
    if not (0 <= sx < SA.shape[2] and 0 <= sy < SA.shape[0] and 0 <= sz < SA.shape[1]): return None
    i = SA[sy, sz, sx]; return None if i < 0 else spal[i]


def half(block): return '_slab[' in block and 'type=bottom' in block
def surf(y, block): return y + (0.5 if half(block) else 1.0)


o = json.load(open(ROUTES))['options']; yd = o['yard']; cells = yd['cells']
fails = []


def check(name, ok, detail=''):
    print('%-4s %s%s' % ('ok' if ok else 'FAIL', name, (': ' + detail) if detail else ''))
    if not ok: fails.append(name)


# ---- 1. format
bad = [c for c in cells if len(c) != 5 or c[4] not in KINDS or not all(isinstance(v, int) for v in c[:3]) or not isinstance(c[3], str)]
sc = {}; dup = []; lamp = {}
for x, z, y, b, k in cells:
    if k == 'lamp': lamp.setdefault((x, z), []).append((y, b)); continue
    if (x, z) in sc: dup.append((x, z))
    sc[(x, z)] = (y, b, k)
check('format: %d surface cells, %d lamp blocks in %d posts, 5 fields each, known kinds, one surface block per column' % (len(sc), sum(len(v) for v in lamp.values()), len(lamp)),
      not bad and not dup and not (set(lamp) & set(sc)), 'bad %s dup %s' % (bad[:3], dup[:3]) if bad or dup else '')
check('kinds match blocks (slab_bottom <-> bottom slab; full <-> full block)', all((k == 'slab_bottom') == half(b) for (y, b, k) in sc.values() if k != 'shoulder'))
check('options present: yard + hilltop_dropped (record only, %d control points)%s' % (len(o['hilltop_dropped']['P']), '; also ' + ', '.join(sorted(set(o) - {'yard', 'hilltop_dropped'})) if len(o) > 2 else ''),
      {'yard', 'hilltop_dropped'} <= set(o) <= {'yard', 'hilltop_dropped', 'door', 'combined'})

# ---- 2. where the cells are
allxz = list(sc) + list(lamp); xs = [c[0] for c in allxz]
check('every cell inside x %d..%d (found x %d..%d, z %d..%d)' % (X_MIN, X_MAX, min(xs), max(xs), min(c[1] for c in allxz), max(c[1] for c in allxz)),
      min(xs) >= X_MIN and max(xs) <= X_MAX)
check('no cell at x <= %d (pad and machines untouched)' % PAD_X, all(x > PAD_X for x in xs))
strip = sorted(c for c in sc if STRIP[0] <= c[0] <= STRIP[1])
check('yard_strip_cells = the %d surface cells at x %d..%d; no lamp post on the strip' % (len(strip), *STRIP),
      sorted(map(tuple, yd['yard_strip_cells'])) == strip and not any(STRIP[0] <= c[0] <= STRIP[1] for c in lamp))

# ---- 3. steps
H = {c: surf(v[0], v[1]) for c, v in sc.items()}
def maxstep(nb):
    m = 0; w = None
    for (x, z), h in H.items():
        for a, b in nb:
            if (x + a, z + b) in H and abs(H[(x + a, z + b)] - h) > m: m = abs(H[(x + a, z + b)] - h); w = ((x, z), (x + a, z + b))
    return m, w
m4, w4 = maxstep(((1, 0), (0, 1))); m8, w8 = maxstep(((1, 1), (1, -1)))
check('max step between side-by-side road cells (along and across) = %.1f' % m4, m4 <= 0.5, str(w4) if m4 > 0.5 else '')
check('max step between diagonal road cells = %.1f' % m8, m8 <= 0.5, str(w8) if m8 > 0.5 else '')
lv = sorted(set(H.values())); check('surface heights used: %s' % lv, lv == [68.5, 69.0, 69.5, 70.0])
drive = {c: v for c, v in sc.items() if v[2] != 'shoulder'}
check('height change gate -> pad = %.1f' % (max(H[c] for c in drive if c[0] == X_MIN) - min(H[c] for c in drive if c[0] == X_MAX)),
      {H[c] for c in drive if c[0] == X_MAX} == {70.0} and {H[c] for c in drive if c[0] == X_MIN} == {69.0} and yd['height_change'] == -1.0 and yd['max_step'] == 0.5)

# ---- 4. flush at both ends (neighbour heights read from the schematic and from the world copy)
g = []
for (x, z), h in H.items():
    if x != X_MAX: continue
    b = sch(GATE_X, 69, z); up = sch(GATE_X, 70, z)
    g.append((z, b, up, h))
rows = sorted(q[0] for q in g)
check('gate end: rows z %d..%d all meet %s at x %d, y 69 with nothing on it (schematic); road surface 70.0 = gate surface 70.0'
      % (rows[0], rows[-1], sorted({q[1] for q in g}), GATE_X),
      all(q[1] == 'minecraft:gray_concrete' and q[2] is None and q[3] == 70.0 for q in g) and rows == list(range(4838, 4849)))
outside = [z for z in (rows[0] - 1, rows[-1] + 1) if sch(GATE_X, 69, z) == 'minecraft:gray_concrete']
check('gate end: the road is exactly as wide as the gate pad (rows beside it at x %d are not gate pad)' % GATE_X, not outside)
p = []
for (x, z), h in H.items():
    if x != X_MIN: continue
    ty, tb = top(PAD_X, z); p.append((z, ty, tb.split('[')[0], h, sc[(x, z)][2], [nm(PAD_X, yy, z) for yy in range(ty + 1, ty + 9) if not open_(nm(PAD_X, yy, z))]))
rows = sorted(q[0] for q in p)
check('pad end: rows z %d..%d; pad edge x %d top y %s (%s), nothing above it; drive cells flush (69.0 = 69.0), kerb cells within 0.5'
      % (rows[0], rows[-1], PAD_X, sorted({q[1] for q in p}), ', '.join(sorted({q[2] for q in p}))),
      all(q[1] == 68 and not q[5] and not half(q[2]) and (q[3] == 69.0 if q[4] != 'shoulder' else abs(q[3] - 69.0) <= 0.5) for q in p))

# ---- 5. join with the untouched yard beside the road (strip only; east of it the datapack shapes the ground)
worst = 0; ww = None; n = 0
for (x, z) in strip:
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = (x + a, z + b)
        if q in sc or not (STRIP[0] <= q[0] <= STRIP[1]): continue
        ty, tb = top(*q); n += 1; s_ = abs(surf(ty, tb) - H[(x, z)])
        if s_ > worst: worst = s_; ww = ((x, z), H[(x, z)], q, surf(ty, tb))
check('yard strip: max step from a road or kerb cell to the untouched yard beside it = %.1f (%d joins)' % (worst, n), worst <= 0.5, str(ww) if worst > 0.5 else '')

# ---- 6. machines and block entities (the pad floor = industrial iron blocks and whatever is set in the floor at x <= -1169, y <= 68)
def floor_(x, y, z, n): return n == 'create:industrial_iron_block' or (x <= PAD_X and y <= 68)
mach = []
for x in range(X_MIN - 6, X_MAX + 7):
    for z in range(min(c[1] for c in allxz) - 6, max(c[1] for c in allxz) + 7):
        for y in range(56, 104):
            n_ = nm(x, y, z)
            if natural(n_) or floor_(x, y, z, n_): continue
            mach.append((x, y, z, n_))
bes = [(e['x'], e['y'], e['z'], e['id']) for e in BE if not floor_(e['x'], e['y'], e['z'], nm(e['x'], e['y'], e['z']))]
def nearest(things):
    best = (99, None, None)
    for (x, z) in allxz:
        for t_ in things:
            dd = max(abs(t_[0] - x), abs(t_[2] - z))
            if dd < best[0]: best = (dd, (x, z), t_)
    return best
nb = nearest(mach); ne = nearest(bes)
check('machines: nearest machine block to any cell is %d columns away (%s at %s)' % (nb[0], nb[2][3] if nb[2] else '-', nb[2][:3] if nb[2] else '-'), nb[0] > 2)
check('block entities: nearest one that is not pad floor is %d columns away (%s at %s)' % (ne[0], ne[2][3] if ne[2] else '-', ne[2][:3] if ne[2] else '-'), ne[0] > 2)
touch = sorted({(x, y, z, n_) for (cx_, cz_) in allxz for x in (cx_ - 1, cx_, cx_ + 1) for z in (cz_ - 1, cz_, cz_ + 1) for y in range(56, 104)
                for n_ in [nm(x, y, z)] if not natural(n_) and floor_(x, y, z, n_)})
print('     pad-floor blocks touching the road (unchanged, only driven over): %s' % ', '.join('%s x %d z %d..%d' % (k, PAD_X, min(q[2] for q in touch if q[3] == k), max(q[2] for q in touch if q[3] == k)) for k in sorted({q[3] for q in touch})))
over = [(x, y, z, nm(x, y, z)) for (x, z), v in list(sc.items()) + [(c, (min(q)[0],)) for c, q in lamp.items()] for y in range(v[0], v[0] + 10) if not natural(nm(x, y, z))]
check('nothing built stands in or above a road cell or lamp post today (only ground and plants are replaced or cut)', not over, str(over[:4]))

# ---- 7. block ids
ids = sorted({c[3] for c in cells}); src = {}
for b in ids: src[b] = 'schematic palette' if b in spal else ('world copy' if b in states else None)
check('every block state exists in the airbase schematic or the world copy (%d states)' % len(ids), all(src.values()))
for b in ids: print('     %-102s %s' % (b, src[b]))

# ---- 8. supports and clearances
sup = {(q[0], q[1]): (q[2], q[3]) for q in yd['support_needed']}
bad = []
for (x, z), (y, b, k) in list(sc.items()) + [((c[0], c[1]), (min(v)[0], '', 'lamp')) for c, v in lamp.items()]:
    lo = y - 1
    while open_(nm(x, lo, z)): lo -= 1
    want = (lo + 1, y - 1) if lo < y - 1 else None
    if sup.get((x, z)) != want: bad.append(((x, z), want, sup.get((x, z))))
check('support_needed lists exactly the %d columns with nothing solid under the new block today (%d blocks to fill)' % (len(sup), sum(b - a + 1 for a, b in sup.values())), not bad, str(bad[:4]))
check('every bottom slab has its solid block underneath (existing ground or listed support)', all(not open_(nm(x, y - 1, z)) or (x, z) in sup for (x, z), (y, b, k) in sc.items() if half(b)))
posts_ok = all([q[0] for q in sorted(v)] == list(range(min(v)[0], min(v)[0] + len(v))) and sorted(v)[-1][1] == 'minecraft:sea_lantern' for v in lamp.values())
adj = all(any((x + a, z + b) in sc and sc[(x + a, z + b)][2] == 'shoulder' and surf(*sc[(x + a, z + b)][:2]) == min(v)[0] + 1 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) for (x, z), v in lamp.items())
check('lamp posts: %d, each an unbroken column of %s blocks beside a kerb block, its base level with that kerb' % (len(lamp), sorted({len(v) for v in lamp.values()})), posts_ok and adj and 2 <= len(lamp) <= 4)

# ---- 9. entities
ents = [q for q in pickle.load(open(R + 'ents.pkl', 'rb')) if 'borehead' in q[0] and q[1][0] > -1170]
cols = {(math.floor(q[1][0] + a), math.floor(q[1][2] + b)) for q in ents for a in (-.5, 0, .5) for b in (-.5, 0, .5)}
check('under_entities = the %d road cells in or beside the columns of the %d loose borer heads (x %.1f, y %.1f and up)' % (len(yd['under_entities']), len(ents), sum(q[1][0] for q in ents) / len(ents), min(q[1][1] for q in ents)),
      sorted(map(tuple, yd['under_entities'])) == sorted(c for c in sc if c in cols))
check('no lamp post within 3 blocks of the borer-head plane', all(abs(x + 0.5 - q[1][0]) >= 3 for (x, z) in lamp for q in ents[:1]))

# ---- 10. shape
def smooth(P, k=3):
    p = np.array(P, float)
    for _ in range(k):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]): q += [a * .75 + b * .25, a * .25 + b * .75]
        q.append(p[-1]); p = np.array(q)
    return p
C = smooth(yd['P']); seg = np.hypot(*np.diff(C, axis=0).T); L = float(seg.sum()); cs = np.r_[0, seg.cumsum()]
t = np.arange(0, L, .125); cx = np.interp(t, cs, C[:, 0]); cz = np.interp(t, cs, C[:, 1]); k = 32
a = np.c_[cx[:-2 * k], cz[:-2 * k]]; b = np.c_[cx[k:-k], cz[k:-k]]; c = np.c_[cx[2 * k:], cz[2 * k:]]
area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 2
with np.errstate(divide='ignore', invalid='ignore'):
    rr = np.where(area > 1e-9, np.hypot(*(b - a).T) * np.hypot(*(c - b).T) * np.hypot(*(a - c).T) / (4 * area), np.inf)
check('centre line from P: %.1f long (+ half a block at each end = %.1f), tightest radius %.1f (the Humvee needs %.1f)' % (L, L + 1, rr.min(), MIN_TURN),
      rr.min() >= MIN_TURN + 2 and abs(L + 1 - yd['length']) < 0.2 and tuple(yd['P'][0]) == (X_MAX, 4843) and tuple(yd['P'][-1]) == (X_MIN, 4855))
wd = {x: sum(1 for c in drive if c[0] == x) for x in range(X_MIN, X_MAX + 1)}; wa = {x: sum(1 for c in sc if c[0] == x) for x in range(X_MIN, X_MAX + 1)}
check('width: drive surface %d..%d cells per column (9 on the straights), with kerbs %d..%d (11 on the straights)' % (min(wd.values()), max(wd.values()), min(wa.values()), max(wa.values())),
      wd[X_MIN] == wd[X_MAX] == 9 and wa[X_MIN] == wa[X_MAX] == 11 and min(wd.values()) >= 9 and yd['width'] == 9)
# every drive cell is bordered by road or kerb (no drive cell at the open edge), except at the two ends
edge = [c for c in drive for a_, b_ in ((0, 1), (0, -1)) if (c[0], c[1] + b_) not in sc]
check('a kerb runs along both sides of the whole drive surface', not edge, str(edge[:4]))
runs = {}
for (x, z), h in H.items():
    if (x, z) in drive: runs.setdefault(h, []).append(x)
print('     drive surface 70.0 at x %d..%d, 69.5 (slabs) at x %d..%d, 69.0 at x %d..%d' % (max(runs[70.0]), min(runs[70.0]), max(runs[69.5]), min(runs[69.5]), max(runs[69.0]), min(runs[69.0])))
print('RESULT: %s' % ('ALL %s' % 'CHECKS PASS' if not fails else '%d FAILED: %s' % (len(fails), fails)))
sys.exit(1 if fails else 0)
