"""Self-check of the door road (options.door and options.combined in routes.json) against the data. Read-only.

Uses only routes.json and the raw copies (yard/win.* = block states of the newest world copy, yard/schem.* = the airbase schematic,
ents.pkl = entities, the site audit's protected.json if present); nothing of the design scripts.
The last block drives a simple model of the Humvee (12 x 7, wheelbase 7, steering limit 30 degrees as read from the Offroad
wheel mount) along the four ways through the junction and checks that its wheels stay on the paving.
Run:  python3 check_door.py [routes.json]
"""
import hashlib, json, math, os, pickle, sys
import numpy as np

S = '/tmp/claude-0/s/964308353904/scratchpad/'
R = S + 'road/'
ROUTES = sys.argv[1] if len(sys.argv) > 1 else R + 'routes.json'
YARD_SHA = '0faf8ec08d26f0961f0c6301ea138cdcae91e5391d5aab53e55f39cd0083f3ca'     # options.yard as pushed in commit 0f447eb
DOOR_X, DOOR_ROWS, DOOR_TOP = -1162, (4778, 4797), 78     # the future door: first slab column, rows, top of the opening
FENCE = (-1133, -1130); FENCE_GAP = 5
WHEEL_BOX = (-1164, 4841, -1156, 4871)        # the audit's box round the 48 loose borer heads (x0, z0, x1, z1), no margin
KINDS = {'full', 'slab_bottom', 'slab_top', 'shoulder', 'lamp'}

d = np.load(R + 'yard/win.npz'); W = d['W']; X0, X1, Z0, Z1, Y0, Y1 = [int(v) for v in d['win']]
states, BE = pickle.load(open(R + 'yard/win.pkl', 'rb')); names = [q.split('[')[0] for q in states]
SA = np.load(R + 'yard/schem.npy'); spal, ssize, _ = pickle.load(open(R + 'yard/schem.pkl', 'rb'))
AIRY = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air', 'minecraft:water', 'minecraft:lava'}
PLANT = ('short_grass', 'tall_grass', 'fern', 'leaves', '_log', 'dandelion', 'poppy', 'pumpkin', 'leaf_pile', 'sprout', 'bush', 'flower', 'mushroom',
         'daisy', 'cornflower', 'allium', 'azalea', 'sapling', 'vine', 'tulip', 'orchid', 'bluet', 'lilac', 'peony', 'rose', 'sugar_cane', 'moss_carpet', 'snow',
         'toadstool', 'kelp', 'seagrass', 'glow_lichen', 'hanging_roots', 'lily_of_the_valley', 'barley', 'reed', 'wild_', 'sourceberry')
NATURAL = set('minecraft:' + q for q in 'stone granite diorite andesite dirt grass_block gravel sand sandstone deepslate tuff calcite clay dripstone_block '
              'smooth_basalt coarse_dirt rooted_dirt magma_block amethyst_block budding_amethyst moss_block raw_copper_block podzol mud snow_block red_sand'.split())
NATURAL |= {'create:asurine', 'create:limestone', 'create:scoria', 'create:veridium', 'create:crimsite', 'create:ochrum', 'tfmg:galena', 'tfmg:fireclay',
            'tfmg:lignite', 'tfmg:bauxite', 'mekanism:block_salt', 'create_new_age:magnetite_block', 'cgs:guano_block'}


def nm(x, y, z): return names[W[y - Y0, z - Z0, x - X0]]
def open_(n): return n in AIRY or (any(q in n for q in PLANT) and not any(q in n for q in ('stripped', 'planks', 'carved', 'jack_o')))
def natural(n): return n in NATURAL or n.endswith('_ore') or open_(n)
def half(block): return '_slab[' in block and 'type=bottom' in block
def surf(y, block): return y + (0.5 if half(block) else 1.0)


def sch(x, y, z):
    sx, sy, sz = z - 4600, y - 69, -969 - x
    if not (0 <= sx < SA.shape[2] and 0 <= sy < SA.shape[0] and 0 <= sz < SA.shape[1]): return None
    i = SA[sy, sz, sx]; return None if i < 0 else spal[i]


o = json.load(open(ROUTES))['options']; yd, dr, cb = o['yard'], o['door'], o['combined']
APRON_X1 = dr['apron']['x'][1]
fails = []


def check(name, ok, detail=''):
    print('%-4s %s%s' % ('ok' if ok else 'FAIL', name, (': ' + detail) if detail else ''))
    if not ok: fails.append(name)


def split(cells):
    sc = {}; lamp = {}; dup = []
    for x, z, y, b, k in cells:
        if k == 'lamp': lamp.setdefault((x, z), []).append((y, b)); continue
        if (x, z) in sc: dup.append((x, z))
        sc[(x, z)] = (y, b, k)
    return sc, lamp, dup


ysc, ylamp, _ = split(yd['cells']); dsc, dlamp, ddup = split(dr['cells']); csc, clamp, cdup = split(cb['cells'])
# ---- 1. the yard option is untouched; lists are well formed
check('options.yard is exactly the pushed one (sha256 %s...)' % YARD_SHA[:12], hashlib.sha256(json.dumps(yd, sort_keys=True).encode()).hexdigest() == YARD_SHA)
bad = [c for c in dr['cells'] + cb['cells'] if len(c) != 5 or c[4] not in KINDS or not all(isinstance(v, int) for v in c[:3]) or not isinstance(c[3], str)]
check('format: door %d surface cells + %d lamp blocks in %d posts; combined %d surface cells + %d posts; 5 fields, known kinds, one surface block per column'
      % (len(dsc), sum(len(v) for v in dlamp.values()), len(dlamp), len(csc), len(clamp)), not bad and not ddup and not cdup and not (set(dlamp) & set(dsc)))
check('kinds match blocks (slab_bottom <-> bottom slab)', all((k == 'slab_bottom') == half(b) for (y, b, k) in list(dsc.values()) + list(csc.values()) if k != 'shoulder'))
check('no door cell is also a yard cell (door and yard lists do not overlap)', not (set(dsc) & set(ysc)) and not ((set(dsc) | set(dlamp)) & set(ylamp)) and not (set(dlamp) & set(ysc)))
ch = {(c[0], c[1]): c for c in cb['changed_from_yard'] if c[4] != 'removed'}
gone = sorted((c[0], c[1], c[2], c[5]) for c in cb['changed_from_yard'] if c[4] == 'removed')
mv = {tuple(q['frm']): tuple(q['to']) for q in cb['moved_from_yard']}
exp = {c: ((ch[c][2], ch[c][3], ch[c][4]) if c in ch else v) for c, v in ysc.items()}; exp.update(dsc)
ok_ch = all(c in ysc and ysc[c] == (q[2], q[5], q[6]) and q[6] == 'shoulder' and q[4] != 'shoulder' and surf(q[2], q[3]) == surf(q[2], q[5]) for c, q in ch.items())
check('combined surface = every yard cell (with the %d changed_from_yard kerb blocks replaced by road at the same height) + every door cell' % len(ch),
      csc == exp and ok_ch and cb['changed_from_yard'] == dr['changed_from_yard'])
print('     changed_from_yard: %d smooth stone -> polished deepslate, %d smooth stone slab -> polished deepslate slab; x %d..%d, z %d..%d'
      % (sum(1 for q in ch.values() if not half(q[3])), sum(1 for q in ch.values() if half(q[3])), min(c[0] for c in ch), max(c[0] for c in ch), min(c[1] for c in ch), max(c[1] for c in ch)))
explamp = {mv.get(c, c): v for c, v in ylamp.items()}; explamp.update(dlamp)
free = all(t not in csc and t not in dlamp and (t not in ylamp or t in mv) for t in mv.values())
check('combined lamp posts = the door road\'s %d + the yard road\'s %d, of which %d moved (%s); the moved posts\' old blocks are listed as removed; no post on a road cell'
      % (len(dlamp), len(ylamp), len(mv), ', '.join('%s -> %s' % (list(k), list(v)) for k, v in mv.items())),
      clamp == explamp and free and gone == sorted((c[0], c[1], y, b) for c in mv for (y, b) in ylamp[c]) and all(k in ylamp for k in mv) and not (set(clamp) & set(csc)))

# ---- 2. where the door cells are
allxz = list(dsc) + list(dlamp); xs = [c[0] for c in allxz]
check('every door cell inside x %d..%d (found x %d..%d, z %d..%d); none at x <= %d' % (DOOR_X, FENCE[0] - FENCE_GAP, min(xs), max(xs), min(c[1] for c in allxz), max(c[1] for c in allxz), DOOR_X - 1),
      min(xs) >= DOOR_X and max(xs) <= FENCE[0] - FENCE_GAP)
check('fence: nearest door cell is %d columns from the fence line x %d..%d' % (FENCE[0] - max(xs), *FENCE), FENCE[0] - max(xs) >= FENCE_GAP)
ap = [(x, z) for x in range(DOOR_X, APRON_X1 + 1) for z in range(DOOR_ROWS[0], DOOR_ROWS[1] + 1)]
check('apron: all %d columns x %d..%d, rows %d..%d are full blocks at y 68 (surface 69.0)' % (len(ap), DOOR_X, APRON_X1, *DOOR_ROWS),
      all(c in dsc and dsc[c][0] == 68 and not half(dsc[c][1]) for c in ap))
check('apron flush with the tunnel floor at the door: x %d, rows %d..%d all y 68' % (DOOR_X, *DOOR_ROWS), all(dsc[(DOOR_X, z)][0] == 68 and surf(*dsc[(DOOR_X, z)][:2]) == 69.0 for z in range(DOOR_ROWS[0], DOOR_ROWS[1] + 1)))
hill = [max(y for y in range(Y0, Y1 + 1) if not open_(nm(DOOR_X - 1, y, z))) for z in range(DOOR_ROWS[0], DOOR_ROWS[1] + 1)]
print('     the hill at x %d over the door rows stands at y %d..%d today (the opening needs y 69..%d; rows where it is below y %d: %s)'
      % (DOOR_X - 1, min(hill), max(hill), DOOR_TOP, DOOR_TOP + 1, [DOOR_ROWS[0] + i for i, h in enumerate(hill) if h < DOOR_TOP + 1] or 'none'))

# ---- 2b. the door rows and the roof over the bore (natural ground heights, read again here)
top_ = json.load(open(ROUTES)); Gt = np.load(R + 'terr.npz')['G']; g_ = lambda x, z: int(Gt[z - 4512, x + 1440])
def least(z0, xs=range(-1171, -1163)): return min(g_(x, z) - DOOR_TOP for x in xs for z in range(z0, z0 + 20))
scan = {z0: least(z0) for z0 in range(4766, 4787)}; here = least(DOOR_ROWS[0]); best = max(scan.values())
check('door_rows %s and version "%s" are in the file; door_rows = the apron rows' % (top_.get('door_rows'), top_.get('version', '')[:28] + '...'),
      top_.get('door_rows') == list(DOOR_ROWS) == dr['door_rows'] == cb['door_rows'] == dr['apron']['rows'] and bool(top_.get('version')))
check('roof scan: least natural rock above y %d over x -1171..-1164 is %d for rows %d..%d; no 20-row window (north edge 4766..4786) has 3 everywhere (best %d), so the door stays'
      % (DOOR_TOP, here, DOOR_ROWS[0], DOOR_ROWS[1], best), best < 3 and [r['rock_min'] for r in dr['door_rows_scan']] == [scan[z] for z in sorted(scan)])

# ---- 3. steps
H = {c: surf(v[0], v[1]) for c, v in csc.items()}
def maxstep(nb):
    m = 0; w = None
    for (x, z), h in H.items():
        for a, b in nb:
            q = (x + a, z + b)
            if q in H and abs(H[q] - h) > m: m = abs(H[q] - h); w = ((x, z), q)
    return m, w
m4, w4 = maxstep(((1, 0), (0, 1))); m8, w8 = maxstep(((1, 1), (1, -1)))
check('combined: max step between side-by-side cells = %.1f, between diagonal cells = %.1f' % (m4, m8), m4 <= 0.5 and m8 <= 0.5, '%s %s' % (w4, w8) if max(m4, m8) > 0.5 else '')
joins = [(c, q) for c in dsc for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) for q in [(c[0] + a, c[1] + b)] if q in ysc]
flush = [j for j in joins if H[j[0]] == H[j[1]]]; lv = {}
for c, q in joins: lv.setdefault(H[q], []).append(q[0])
check('junction: %d places where a door cell touches a yard cell; %d level, %d with half a block, none more' % (len(joins), len(flush), len(joins) - len(flush)),
      all(abs(H[a] - H[b]) <= 0.5 for a, b in joins))
print('     yard cells met: ' + '; '.join('%.1f at x %d..%d' % (h, min(v), max(v)) for h, v in sorted(lv.items())))
hs = sorted(set(H[c] for c in dsc)); check('door heights used: %s; apron and road start 69.0, merge at the gate 70.0' % hs, hs == [69.0, 69.5, 70.0] and dr['max_step'] == 0.5)

# ---- 4. wheel wall, machines, what stands there today
ents = [q for q in pickle.load(open(R + 'ents.pkl', 'rb')) if 'borehead' in q[0] and q[1][0] > -1170]
ecols = {(math.floor(q[1][0] + a), math.floor(q[1][2] + b)) for q in ents for a in (-.5, 0, .5) for b in (-.5, 0, .5)}
inbox = [c for c in allxz if WHEEL_BOX[0] <= c[0] <= WHEEL_BOX[2] and WHEEL_BOX[1] <= c[1] <= WHEEL_BOX[3]]
check('wheel wall: no door cell in the columns of the %d loose borer heads, nor in the audit box x %d..%d, z %d..%d; under_entities unchanged (%d yard cells)'
      % (len(ents), WHEEL_BOX[0], WHEEL_BOX[2], WHEEL_BOX[1], WHEEL_BOX[3], len(cb['under_entities'])),
      not (set(allxz) & ecols) and not inbox and cb['under_entities'] == yd['under_entities'] and dr['under_entities'] == [])
pj = '/home/user/wt-audit/docs/airbase/protected.json'
if os.path.exists(pj):
    hit = [b['what'] for b in json.load(open(pj)) for c in allxz if 'borehead' not in b['what'] and b['x0'] - 2 <= c[0] <= b['x1'] + 2 and b['z0'] - 2 <= c[1] <= b['z1'] + 2 and b['y1'] >= 60]
    check('site audit: no door cell within 2 columns of any of its protected boxes that reach the surface (the wheel wall is checked above)', not hit, str(sorted(set(hit))))
odd = {(q[0], q[1], q[2]): q[3] for q in dr['blocks_to_remove_first']}
mach = [(x, y, z, nm(x, y, z)) for x in range(min(xs) - 3, max(xs) + 4) for z in range(min(c[1] for c in allxz) - 3, max(c[1] for c in allxz) + 4)
        for y in range(56, Y1 + 1) if x >= X0 and not natural(nm(x, y, z)) and nm(x, y, z) != 'create:industrial_iron_block' and not (x <= -1169 and y <= 68)]
near = [m for m in mach if (m[0], m[1], m[2]) not in odd and any(abs(m[0] - c[0]) <= 2 and abs(m[2] - c[1]) <= 2 for c in allxz)]
check('nothing built within 2 columns of a door cell (not ground, ore or plant): %d found besides the %d listed in blocks_to_remove_first %s'
      % (len(near), len(odd), [list(k) + [v.split(':')[1]] for k, v in odd.items()]), not near and all(nm(*k) == v for k, v in odd.items()), str(near[:4]))
bes = [(e['id'], e['x'], e['y'], e['z']) for e in BE if any(abs(e['x'] - c[0]) <= 2 and abs(e['z'] - c[1]) <= 2 for c in allxz)]
check('no block entity within 2 columns of a door cell', not bes, str(bes[:4]))

# ---- 5. ids, supports, lamps
ids = sorted({c[3] for c in dr['cells'] + cb['cells']})
check('every block state exists in the airbase schematic or the world copy (%d states)' % len(ids), all(b in spal or b in states for b in ids), str([b for b in ids if b not in spal and b not in states]))
sup = {(q[0], q[1]): (q[2], q[3]) for q in dr['support_needed']}; bad = []
for (x, z), (y, b, k) in list(dsc.items()) + [(c, (min(v)[0], '', 'lamp')) for c, v in dlamp.items()]:
    lo = y - 1
    while open_(nm(x, lo, z)): lo -= 1
    want = (lo + 1, y - 1) if lo < y - 1 else None
    if sup.get((x, z)) != want: bad.append(((x, z), want))
check('supports: every new block has solid ground under it today (%d listed in support_needed); combined list = yard + door' % len(sup),
      not bad and cb['support_needed'] == yd['support_needed'] + dr['support_needed'], str(bad[:4]))
posts_ok = all([q[0] for q in sorted(v)] == list(range(min(v)[0], min(v)[0] + len(v))) and sorted(v)[-1][1] == 'minecraft:sea_lantern' and len(v) == 5 for v in dlamp.values())
adj = all(any((x + a, z + b) in dsc and dsc[(x + a, z + b)][2] == 'shoulder' and surf(*dsc[(x + a, z + b)][:2]) == min(v)[0] + 1 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) for (x, z), v in dlamp.items())
check('lamp posts: %d on the door road, each 5 blocks beside a kerb block at its level; %s' % (len(dlamp), sorted(dlamp)), posts_ok and adj and 2 <= len(dlamp) <= 3)

# ---- 6. keep_clear and the room for the hillside
kc = dr['keep_clear']; kca = cb['keep_clear']
def inside(bx, x, y, z): return bx[0] <= x <= bx[3] and bx[1] <= y <= bx[4] and bx[2] <= z <= bx[5]
well = all(len(b) == 6 and b[0] <= b[3] and b[1] <= b[4] and b[2] <= b[5] and b[0] >= DOOR_X for b in kc) and all(len(b) == 6 and b[0] <= b[3] and b[1] <= b[4] and b[2] <= b[5] and b[0] >= -1168 for b in kca)
check('keep_clear: %d boxes (combined %d); the first is the space in front of the door %s' % (len(kc), len(kca), kc[0]),
      well and kc[0] == [DOOR_X, 69, DOOR_ROWS[0], APRON_X1, DOOR_TOP, DOOR_ROWS[1]] and kca[0] == kc[0])
def covered(boxes, sc_):
    miss = []
    for (x, z), (y, b, k) in sc_.items():
        for yy in range(y + 1, y + 6):
            if not any(inside(bx, x, yy, z) for bx in boxes): miss.append((x, yy, z)); break
    return miss
m1 = covered(kc, dsc); m2 = covered(kca, csc)
check('keep_clear covers the 5 blocks above every door cell, and in the combined list above every cell', not m1 and not m2, str((m1[:3], m2[:3])))
blk = [(c, y) for c, v in list(csc.items()) for y in [v[0]] if any(inside(bx, c[0], y, c[1]) for bx in kca)] + [(c, q[0]) for c, v in clamp.items() for q in v if any(inside(bx, c[0], q[0], c[1]) for bx in kca)]
check('no keep_clear box contains a road, kerb or lamp block', not blk, str(blk[:4]))
tod = {}
for bx in kc:
    for x in range(bx[0], bx[3] + 1):
        for z in range(bx[2], bx[5] + 1):
            for y in range(bx[1], bx[4] + 1):
                n = nm(x, y, z)
                if n not in AIRY: tod[n] = tod.get(n, 0) + 1
check('keep_clear holds today only ground, ore and plants to dig away, and the listed jack o\'lantern: %s' % ', '.join('%s %d' % (k.split(':')[1], v) for k, v in sorted(tod.items(), key=lambda q: -q[1])),
      all(natural(n) or n in odd.values() for n in tod))
wr = dr['slope_room']['west_of_road']; inwr = [c for c in list(csc) + list(clamp) if wr[0] <= c[0] <= wr[2] and wr[1] <= c[1] <= wr[3]]
north = [c for c in allxz if c[1] < DOOR_ROWS[0]]
check('room for the hillside: no cell in x %d..%d, rows %d..%d (west of the road, %d columns wide) and none north of row %d' % (wr[0], wr[2], wr[1], wr[3], wr[2] - wr[0] + 1, DOOR_ROWS[0]), not inwr and not north)

# ---- 7. width and shape
rows = {}
for (x, z), v in dsc.items():
    if DOOR_ROWS[1] + 13 <= z <= 4828: rows.setdefault(z, []).append((x, v[2]))
wd = {len([1 for x, k in r if k != 'shoulder']) for r in rows.values()}; wa = {len(r) for r in rows.values()}
check('straight part (rows %d..4828): %s to drive on + kerbs = %s wide, centre column %d' % (DOOR_ROWS[1] + 13, sorted(wd), sorted(wa), sorted({sorted(x for x, k in r)[len(r) // 2] for r in rows.values()})[0]),
      wd == {9} and wa == {11} and dr['width'] == 9)
edge = [c for c, v in csc.items() if v[2] != 'shoulder' and not (c[1] <= DOOR_ROWS[1] and c[0] == DOOR_X) and c[0] not in (-1133, -1168)
        and any((c[0] + a, c[1] + b) not in csc for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
check('a kerb or border runs round the whole driving surface (open only at the door, the gate and the pad)', not edge, str(edge[:5]))


# ---- 8. a Humvee-sized body is moved along the four ways through the junction (rear axle on the drive line, body along its direction)
WB, FRONT, REAR, HALFW, TYRE = 7.0, 9.5, 2.5, 3.5, (2.0, 3.0)          # 12 x 7 body, axles 7 apart, tyres 2..3 from the middle line
MIN_TURN = WB / math.tan(math.radians(30))                             # 12.1: Offroad wheel mount, 30 degrees of steering
def dense(pts, step=0.1):
    pts = np.array(pts, float); seg = np.hypot(*np.diff(pts, axis=0).T); cs = np.r_[0, seg.cumsum()]; t = np.arange(0, cs[-1], step)
    return np.c_[np.interp(t, cs, pts[:, 0]), np.interp(t, cs, pts[:, 1])]
def min_radius(p, k=30):
    a, b, c = p[:-2 * k], p[k:-k], p[2 * k:]
    area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 2
    with np.errstate(divide='ignore', invalid='ignore'):
        r = np.where(area > 1e-6, np.hypot(*(b - a).T) * np.hypot(*(c - b).T) * np.hypot(*(a - c).T) / (4 * area), np.inf)
    return float(r.min())
PAVED = set(csc)
def paved(x, z):
    c = (math.floor(x + .5), math.floor(z + .5))
    return c in PAVED or (c[0] >= -1132 and 4838 <= c[1] <= 4848) or (c[0] <= -1169 and 4846 <= c[1] <= 4866) or (c[0] <= DOOR_X - 1 and DOOR_ROWS[0] <= c[1] <= DOOR_ROWS[1])
POSTS = {c: 'lamp post' for c in clamp}
POSTS.update({(-1130, z): 'fence' for z in list(range(4800, 4838)) + list(range(4849, 4900))}); POSTS.update({(-1128, 4837): 'gate pole', (-1128, 4849): 'gate pole'})
POSTS.update({(x, z): 'guard house' for x in range(-1129, -1124) for z in range(4850, 4855)})
ways = {'door -> gate': dr['drive_lines']['door_gate'], 'door -> yard': dr['drive_lines']['door_yard']}
ways['gate -> door'] = ways['door -> gate'][::-1]; ways['yard -> door'] = ways['door -> yard'][::-1]
allok = True; rmin = min(min_radius(dense(v)) for v in ways.values())
for name, ref in ways.items():
    p = dense(ref); off = []; clr = (99.0, None, None); hstep = 0.0; prev = None
    for i in range(len(p) - 1):
        px_, pz_ = p[i]; hd = p[min(i + 3, len(p) - 1)] - p[max(i - 3, 0)]; hd = hd / np.hypot(*hd); c_, s_ = hd
        for a in (0.0, WB):
            for b in (-TYRE[1], -TYRE[0], TYRE[0], TYRE[1]):
                wx, wz = px_ + a * c_ - b * s_, pz_ + a * s_ + b * c_
                if not paved(wx, wz): off.append((round(float(wx), 1), round(float(wz), 1)))
        for (lx, lz), what in POSTS.items():                           # distance from the body to the faces of posts and fence
            u = (lx - px_) * c_ + (lz - pz_) * s_; v = -(lx - px_) * s_ + (lz - pz_) * c_
            dd = math.hypot(max(-REAR - u, 0, u - FRONT), max(-HALFW - v, 0, v - HALFW)) - 0.5
            if dd < clr[0]: clr = (dd, what, (lx, lz))
        hc = H.get((math.floor(px_ + WB * c_ + .5), math.floor(pz_ + WB * s_ + .5)))
        if hc is not None and prev is not None: hstep = max(hstep, abs(hc - prev))
        prev = hc if hc is not None else prev
    ok = not off and clr[0] >= 0.5 and hstep <= 0.5; allok &= ok
    print('     %-13s %3.0f blocks, all tyres on paving: %s; nearest thing to the body: %s at %s, %.1f away; largest step under the front axle %.1f'
          % (name, len(p) * 0.1, 'yes' if not off else 'NO, e.g. %s' % off[:2], clr[1], clr[2], clr[0], hstep))
check('a 12 x 7 body on the drive lines door <-> gate and door <-> yard (tightest bend %.1f, the Humvee can do %.1f): tyres always on paving, body 0.5 or more from every post, pole and fence, no step above 0.5'
      % (rmin, MIN_TURN), allok and rmin >= MIN_TURN)
print('     gate branch %.1f long from the door line to the merge at %s (surface %.1f); the yard branch leaves it at %s and meets the yard road at %.1f'
      % (dr['length'], dr['junction']['gate_branch']['merges_at'], dr['junction']['gate_branch']['surface'], dr['junction']['yard_branch']['leaves_road_at'], dr['junction']['yard_branch']['surface']))
print('RESULT: %s' % ('ALL CHECKS PASS' if not fails else '%d FAILED: %s' % (len(fails), fails)))
sys.exit(1 if fails else 0)
