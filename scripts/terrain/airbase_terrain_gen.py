#!/usr/bin/env python3
"""Airbase in natural terrain + drive-up road -> datapack airbase_terrain.zip (one command: /function terra:start).

Inputs (defaults = the scratchpad of the airbase job, every path can be overridden):
  --wide PREFIX      dense block array of the world copy (PREFIX.npz 'W'[y 0..191, z-4512, x+1440] + PREFIX.pkl (names, block entities))
  --sch DIR          A.npy / P.pkl of the schematic (array [y, z, x] of palette indexes, -1 = no block)
  --entities DIR     entity region files of the same copy (freeze zones round parked things are derived from them)
  --protected FILE   boxes the site audit found (json list of x0,y0,z0,x1,y1,z1,what,kind); entity boxes in it are ignored (see --entities)
  --route FILE       {"P": [[x, z], ...], "profile": [[distance, y], ...] | null}  (or {"routes": {name: {...}}} with --route-name)
  --placement FILE   read: optional "template" entry (id, pos, rotation, forceload boxes, file); written: template, megatorches, route
Outputs in --out: airbase_terrain.zip, plan2.npz (H, edit, F, dr, box, RH + N0, freeze), placement.json, gen_report.json

Rules built in (protection by construction):
  * every fill is `replace #terra:<tag>`; the tags are explicit lists of natural blocks that are present in the columns the pack may edit
  * the only non-natural blocks removed are the buried farm-hut ruin inside the old slab (its box, explicit ids) and carved pumpkins
    that would stick out of the new surface there (exact cells)
  * anything else that is not natural is "protected": a column is edited only if its lowest changed block stays at least 4 above every
    protected block, parked entity, audit box or underground hollow within the margin (8 for machines / block entities / entities /
    audit boxes, 4 for vanilla built blocks and hollows); otherwise the column keeps its existing surface
  * a rim column whose change would touch unsupported sand or gravel outside the mask, or let water in or out, is left alone
"""
import argparse, gzip, hashlib, json, os, pickle, re, struct, sys, zipfile, zlib
import numpy as np

S = '/tmp/claude-0/s/964308353904/scratchpad/'
ap = argparse.ArgumentParser()
ap.add_argument('--wide', default=S + 'wc/wide')
ap.add_argument('--sch', default=S + 'sch')
ap.add_argument('--schematic', default=S + 'sch/schematics/uploaded/Selion/military_airbase.nbt')
ap.add_argument('--entities', default=S + 'fresh/entities')
ap.add_argument('--protected', default='/home/user/wt-audit/docs/airbase/protected.json')
ap.add_argument('--route', default=S + 'terra/route.json')
ap.add_argument('--route-name', default=None)
ap.add_argument('--placement', default=S + 'terra/placement.json')
ap.add_argument('--out', default=S + 'terra')
ap.add_argument('--allow-gaps', action='store_true', help='build even if the road crosses columns that may not be edited')
args = ap.parse_args()
REPORT = {}
def say(*a):
    print(*a); sys.stdout.flush()

# ------------------------------------------------------------------ world copy
W = np.load(args.wide + '.npz')['W']; names, BE = pickle.load(open(args.wide + '.pkl', 'rb'))
AX, AZ = -1440, 4512                                  # origin of W
GX, GX1, GZ, GZ1 = -1232, -938, 4570, 5104            # working grid (plan2.npz is indexed [z-GZ, x-GX])
BX = -1162                                            # west edge of the old cleared slab ("box"); west of it only the road corridor
NX, NZ = GX1 - GX + 1, GZ1 - GZ + 1
sl = (slice(GZ - AZ, GZ1 - AZ + 1), slice(GX - AX, GX1 - AX + 1))
WY = W.shape[0]
nid = {n: i for i, n in enumerate(names)}
def lut(pred): return np.array([bool(pred(n)) for n in names])
def mc(s): return {'minecraft:' + k for k in s.split()}

# ---- block classes (explicit lists; nothing is matched by a loose pattern except "<anything>_ore" and tree parts)
GROUND = mc('stone granite diorite andesite deepslate tuff calcite dripstone_block dirt coarse_dirt rooted_dirt grass_block gravel sand '
            'sandstone clay') | {'create:limestone', 'create:veridium', 'create:asurine', 'create:scoria', 'create:ochrum', 'create:crimsite',
            'tfmg:galena', 'tfmg:fireclay', 'tfmg:lignite', 'tfmg:bauxite', 'mekanism:block_salt', 'create_new_age:magnetite_block'}
def is_ground(n): return n in GROUND or n.endswith('_ore')
AIRS = mc('air cave_air')
FLUID = mc('water bubble_column')
WPLANT = mc('kelp kelp_plant seagrass tall_seagrass') | {'garnished:vermilion_kelp', 'garnished:vermilion_kelp_plant', 'garnished:voltaic_sea_grass'}
LPLANT = mc('short_grass fern tall_grass large_fern dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip pink_tulip '
            'oxeye_daisy cornflower lily_of_the_valley sunflower lilac rose_bush peony dead_bush brown_mushroom red_mushroom sweet_berry_bush '
            'moss_carpet azalea flowering_azalea sugar_cane') | {'biomesoplenty:barley', 'biomesoplenty:toadstool', 'biomesoplenty:sprout',
            'biomesoplenty:reed', 'biomesoplenty:yellow_maple_leaf_pile', 'biomesoplenty:orange_maple_leaf_pile', 'biomesoplenty:red_maple_leaf_pile',
            'farmersdelight:wild_onions', 'farmersdelight:wild_cabbages', 'farmersdelight:wild_beetroots', 'farmersdelight:wild_carrots',
            'farmersdelight:wild_potatoes', 'farmersdelight:wild_tomatoes', 'farmersdelight:wild_rice', 'farmersdelight:sandy_shrub'}
FRAGILE = mc('brown_mushroom red_mushroom') | {'biomesoplenty:toadstool'}      # pop off on any block update beside them (light)
SOFT = {'ars_nouveau:sourceberry_bush'}               # grows wild but is also farmed: never replaced, margin 4 like a vanilla built block
SOLIDPLANT = mc('pumpkin')                                    # natural patch pumpkins, buried in the slab
def is_tree(n): return (n.endswith('_leaves') or n.endswith('_log')) and 'stripped' not in n
def is_open(n): return n in AIRS or n in FLUID or n in WPLANT or n in LPLANT or is_tree(n) or n == 'minecraft:glow_lichen'
def is_natural(n): return is_ground(n) or is_open(n) or n in SOLIDPLANT
# world-generated things that are neither replaced nor a reason to freeze a column
IGNORE = mc('lava obsidian magma_block smooth_basalt raw_copper_block raw_iron_block amethyst_block budding_amethyst amethyst_cluster '
            'large_amethyst_bud medium_amethyst_bud small_amethyst_bud mob_spawner carved_pumpkin jack_o_lantern bedrock')
def is_ignore(n): return n in IGNORE or n.startswith('lootr:') or n.startswith('molten_vents:')
# the buried world-generated farm-hut ruin inside the old slab (owner: nothing of theirs is inside the old slab)
RUIN_IDS = mc('spruce_stairs spruce_trapdoor spruce_slab spruce_fence_gate oak_planks oak_fence dark_oak_fence mossy_cobblestone '
              'mossy_cobblestone_slab mossy_stone_bricks mossy_stone_brick_stairs farmland coarse_dirt attached_pumpkin_stem pumpkin_stem '
              'smoker') | {'farmersdelight:carrot_crate', 'farmersdelight:cabbage_crate', 'farmersdelight:straw_bale', 'farmersdelight:cutting_board'}
RUIN_SEED = (-1110, 66, 4888)                         # a block of the ruin; its box is measured from the copy
PUMPKIN_JUNK = mc('carved_pumpkin jack_o_lantern')
GRAVITY = mc('sand gravel red_sand')

L_ground, L_open, L_nat, L_ign = lut(is_ground), lut(is_open), lut(is_natural), lut(is_ignore)
L_air = lut(lambda n: n in AIRS); L_wet = lut(lambda n: n in FLUID or n in WPLANT); L_fluid = lut(lambda n: n in FLUID)
L_wplant, L_lplant = lut(lambda n: n in WPLANT), lut(lambda n: n in LPLANT or n == 'minecraft:glow_lichen')
L_grav = lut(lambda n: n in GRAVITY); L_vanilla = lut(lambda n: n.startswith('minecraft:') or n in SOFT); L_frag = lut(lambda n: n in FRAGILE)
# ground for "where is the surface": the same notion the verifier uses (natural ground incl. a few world-generated solids)
SURF_EXTRA = mc('podzol mycelium mud red_sand red_sandstone basalt snow_block packed_ice ice terracotta obsidian magma_block smooth_basalt '
                'raw_copper_block raw_iron_block bedrock moss_block') | {'molten_vents:dormant_molten_crimsite', 'molten_vents:dormant_molten_scoria',
                'molten_vents:dormant_molten_veridium'}
L_surf = lut(lambda n: is_ground(n) or n in SURF_EXTRA)

def topmost(mask3):                                   # highest y where mask3 is true, -1 if none
    t = WY - 1 - np.argmax(mask3[::-1], 0)
    return np.where(mask3.any(0), t, -1)
G0w = topmost(L_surf[W])                              # natural ground of the whole window
N0 = G0w[sl].astype(int)
Wg = W[:, sl[0], sl[1]]                               # the grid part, [y, z, x]
z, x = np.mgrid[GZ:GZ1 + 1, GX:GX1 + 1].astype(float)
box = x >= BX
Yall = np.arange(WY)[:, None, None]

def dist(m, mx):                                      # chamfer distance to the mask, capped at mx steps
    d = np.where(m, 0., 1e6)
    for _ in range(mx):
        p = np.pad(d, 1, constant_values=1e6)
        d = np.minimum(d, np.minimum.reduce([p[:-2, 1:-1] + 1, p[2:, 1:-1] + 1, p[1:-1, :-2] + 1, p[1:-1, 2:] + 1,
                                             p[:-2, :-2] + 1.414, p[2:, 2:] + 1.414, p[:-2, 2:] + 1.414, p[2:, :-2] + 1.414]))
    return d
def maxfilt(a, r):                                    # square (Chebyshev) max filter, radius r
    out = a.copy()
    for ax in (0, 1):
        src = out.copy()
        for k in range(1, r + 1):
            for sgn in (-1, 1):
                sh = np.roll(src, sgn * k, ax)
                if ax == 0:
                    if sgn > 0: sh[:k] = -999
                    else: sh[-k:] = -999
                else:
                    if sgn > 0: sh[:, :k] = -999
                    else: sh[:, -k:] = -999
                out = np.maximum(out, sh)
    return out
ss = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))
def noise(sc, seed):
    r = np.random.default_rng(seed); u, v = (z - GZ) / sc, (x - GX) / sc
    g = r.uniform(-1, 1, (int(NZ / sc) + 3, int(NX / sc) + 3)); i, j = u.astype(int), v.astype(int)
    f = lambda t: t * t * t * (t * (6 * t - 15) + 10); a, b = f(u - i), f(v - j)
    return (g[i, j] * (1 - b) + g[i, j + 1] * b) * (1 - a) + (g[i + 1, j] * (1 - b) + g[i + 1, j + 1] * b) * a

# ------------------------------------------------------------------ airbase template (design fixed: corner, rotation, ground level)
XE, PY, ZN = -969, 69, 4600                           # schematic (sx, sy, sz) -> world (XE - sz, PY + sy, ZN + sx)
A3 = np.load(os.path.join(args.sch, 'A.npy')); SP = pickle.load(open(os.path.join(args.sch, 'P.pkl'), 'rb'))
M = (A3 >= 0).any(0).T[:, ::-1]
F = np.zeros((NZ, NX), bool); F[ZN - GZ:ZN - GZ + A3.shape[2], XE - (A3.shape[1] - 1) - GX:XE + 1 - GX] = M
WE = XE - (A3.shape[1] - 1)                           # west fence x
D = dist(F, 80)
tpl = {'id': 'terra:military_airbase', 'pos': [XE, PY, ZN], 'rotation': 'clockwise_90', 'file': args.schematic,
       'forceload': [[XE, ZN, XE + A3.shape[2], ZN + A3.shape[1]]]}        # the command checks the UNROTATED box from the corner
place_in = {}
if os.path.exists(args.placement):
    try: place_in = json.load(open(args.placement))
    except Exception as e: say('placement.json unreadable, using defaults:', e)
if isinstance(place_in.get('template'), dict) and all(k in place_in['template'] for k in ('id', 'pos', 'rotation', 'forceload')):
    t_in = place_in['template']; tpl.update({k: t_in[k] for k in ('id', 'pos', 'rotation', 'forceload')})
    if t_in.get('file'): tpl['file'] = t_in['file']
    say('template step taken from placement.json:', {k: tpl[k] for k in ('id', 'pos', 'rotation', 'forceload')})
# megatorches (layout fixed by the lead): row A at schematic z 59, row B at schematic z 158, 56 apart, symmetric about the runway midpoint
MT = [(q, 59) for q in (32, 88, 144, 200, 256, 312, 368, 424)] + [(q, 158) for q in (144, 200, 256, 312)]
_g = SP.index('minecraft:grass_block')
for q, w in MT: assert A3[0, w, q] == _g and (A3[1:, w, q] < 0).all(), ('megatorch not on free grass', q, w)
TORCH = [(XE - w, PY + 1, ZN + q) for q, w in MT]

# ------------------------------------------------------------------ road centre line (ONE list; a route file replaces it)
P = [(WE - 1, 4843), (WE - 9, 4843), (-1150, 4838), (-1155, 4827), (-1157, 4808), (-1157, 4774), (-1160, 4759), (-1171, 4750), (-1186, 4748),
     (-1200, 4752), (-1209, 4760), (-1213, 4770), (-1213, 4783)]
PROFILE = None; route_src = 'built-in provisional route'
if os.path.exists(args.route):
    r_ = json.load(open(args.route))
    if 'routes' in r_:
        rs = r_['routes']; key = args.route_name or r_.get('choice') or (list(rs)[0] if isinstance(rs, dict) else 0)
        r_ = rs[key] if isinstance(rs, dict) else (next(q for q in rs if q.get('name') == key) if isinstance(key, str) else rs[key])
    P = [tuple(q) for q in r_['P']]; PROFILE = r_.get('profile') or None; route_src = args.route
assert tuple(P[0]) == (WE - 1, 4843), ('the road must start at the gate tie-in', P[0])
def smooth(p, k=3):
    p = np.array(p, float)
    for _ in range(k):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]): q += [a * .75 + b * .25, a * .25 + b * .75]
        q.append(p[-1]); p = np.array(q)
    return p
C = smooth(P); seg = np.hypot(*np.diff(C, axis=0).T); L = seg.sum(); cs = np.r_[0, seg.cumsum()]
t = np.arange(0, L, .5); cx = np.interp(t, cs, C[:, 0]); cz = np.interp(t, cs, C[:, 1])
ex, ez = int(round(P[-1][0])), int(round(P[-1][1]))
END = float(N0[ez - GZ, ex - GX])
if PROFILE: prof = np.interp(t, [q[0] for q in PROFILE], [q[1] for q in PROFILE])
else: prof = PY + (END - PY) * np.clip((t - 10) / (L - 20), 0, 1)
dr = np.full((NZ, NX), 1e6); sr = np.zeros((NZ, NX))
for a, b, s_ in zip(cx, cz, t):
    d = np.hypot(x - a, z - b); m = d < dr; dr[m] = d[m]; sr[m] = s_
RH = np.round(2 * np.interp(sr, t, prof)) / 2; HALF = 3.6
road = (dr <= HALF) & ~F
say('road: %s, length %.0f, from y %.1f to y %.1f' % (route_src, L, prof[0], prof[-1]))

# ------------------------------------------------------------------ what must never be touched: CEIL map
# CEIL[z, x] = highest y of anything protected within the margin of this column (-999 = nothing). A column may be edited only if the lowest
# block the pack changes in it is >= CEIL + 4.
NATw = L_nat[W]; IGNw = L_ign[W]
ruin_ids = lut(lambda n: n in RUIN_IDS)
# ruin box: grow from the seed over ruin-id cells (6-connected within 3 blocks)
rz, rx, ry = RUIN_SEED[2] - AZ, RUIN_SEED[0] - AX, RUIN_SEED[1]
rm = ruin_ids[W[40:90, rz - 40:rz + 41, rx - 40:rx + 41]]
ruin_box = None
if rm[ry - 40, 40, 40] or rm[ry - 42:ry - 37, 38:43, 38:43].any():
    seen = np.zeros_like(rm); seen[ry - 42:ry - 37, 38:43, 38:43] = rm[ry - 42:ry - 37, 38:43, 38:43]
    while True:                                       # dilate by 3 and keep ruin cells, until stable
        g = seen.copy()
        for ax in range(3):                           # cube of radius 3 (axis after axis on the growing mask)
            src = g.copy()
            for k in (1, 2, 3):
                for sgn in (-1, 1):
                    g |= np.roll(src, sgn * k, ax)
        g &= rm
        if (g == seen).all(): break
        seen = g
    yy, zz, xx = np.nonzero(seen)
    ruin_box = (int(xx.min()) + rx - 40 + AX, int(yy.min()) + 40, int(zz.min()) + rz - 40 + AZ, int(xx.max()) + rx - 40 + AX, int(yy.max()) + 40, int(zz.max()) + rz - 40 + AZ)
    assert ruin_box[0] >= BX + 20 and ruin_box[3] - ruin_box[0] < 60 and ruin_box[5] - ruin_box[2] < 60, ('ruin box implausible', ruin_box)
    say('farm-hut ruin box (measured):', ruin_box, 'cells', int(seen.sum()))
inruin = np.zeros(W.shape, bool)
if ruin_box:
    inruin[ruin_box[1]:ruin_box[4] + 1, ruin_box[2] - AZ:ruin_box[5] - AZ + 1, ruin_box[0] - AX:ruin_box[3] - AX + 1] = True
JUNKw = inruin & ruin_ids[W]
# create:cut_* stone beside a molten vent is part of the vent (world-generated)
vent = lut(lambda n: n.startswith('molten_vents:'))[W]; cut = lut(lambda n: n.startswith('create:cut_'))[W]
if vent.any():
    vy, vz, vx = np.nonzero(vent); near_vent = np.zeros(W.shape, bool)
    for a, b, c in zip(vy, vz, vx): near_vent[:a + 6, max(0, b - 7):b + 8, max(0, c - 7):c + 8] = True     # the pipe below and its collar
    IGNw |= cut & near_vent
built = ~NATw & ~IGNw & ~JUNKw
bv = built & L_vanilla[W]; bm = built & ~L_vanilla[W]
top_bv = topmost(bv).astype(int); top_bm = topmost(bm).astype(int)
top_bv[top_bv < 0] = -999; top_bm[top_bm < 0] = -999
be_top = np.full(G0w.shape, -999)
be_skip = lambda i: i.startswith('lootr:') or i == 'minecraft:mob_spawner'
for e in BE:
    i_, ex_, ey_, ez_ = e[0], e[1], e[2], e[3]
    if be_skip(i_) or not (AX <= ex_ < AX + W.shape[2] and AZ <= ez_ < AZ + W.shape[1]) or not (0 <= ey_ < WY): continue
    if JUNKw[ey_, ez_ - AZ, ex_ - AX] or IGNw[ey_, ez_ - AZ, ex_ - AX]: continue
    be_top[ez_ - AZ, ex_ - AX] = max(be_top[ez_ - AZ, ex_ - AX], ey_)
CEIL_P = {'machine or block entity (8)': maxfilt(np.maximum(top_bm, be_top), 8), 'vanilla built block (4)': maxfilt(top_bv, 4)}
CEIL = np.maximum(*CEIL_P.values())
# underground hollows outside the slab (natural caves or the owner's tunnels): air runs of 3 or more below the ground surface
# a hollow counts when it is at least 6 high, has at least 2 blocks of natural ground right above it, and is wide (12 of the 25 columns
# round it are hollow too): the bored tunnels are 20 wide and 10 high; one-block pockets under an overhang are not hollows
airw = L_air[W]; grw = L_surf[W]; run = np.zeros(W.shape, np.int16)
for y in range(1, WY): run[y] = np.where(airw[y], run[y - 1] + 1, 0)
roof = np.zeros(W.shape, bool); roof[:-2] = grw[1:-1] & grw[2:]
void = (run >= 6) & roof
void_top = topmost(void).astype(int)
vcol = (void_top >= 0).astype(np.int16); pv = np.pad(vcol, 2)
wide = sum(pv[2 + a:2 + a + vcol.shape[0], 2 + b:2 + b + vcol.shape[1]] for a in range(-2, 3) for b in range(-2, 3)) >= 12
void_top = np.where((void_top >= 0) & wide, void_top, -999)
CEIL_P['underground hollow (4)'] = maxfilt(void_top, 4)
CEIL_P['underground hollow (4)'][:, BX - AX:] = -999    # not for the old slab (the owner: nothing of theirs is inside it)
CEIL = np.maximum(CEIL, CEIL_P['underground hollow (4)'])
REPORT['hollows'] = {'columns': int((void_top > -999).sum()), 'top_y': sorted({int(v) for v in np.unique(void_top[void_top > -999])})[-12:]}
# audit boxes (entity boxes come from the entity files instead, so they disappear when the things are gone)
prot_boxes = []
if args.protected and os.path.exists(args.protected):
    for b in json.load(open(args.protected)):
        if '(entity)' in b.get('what', ''): continue
        prot_boxes.append((b['x0'], b['y0'], b['z0'], b['x1'], b['y1'], b['z1'], b.get('what', ''), 8))
# entities
def nbt(b):
    p = 0
    def r(n):
        nonlocal p; v = b[p:p + n]; p += n; return v
    def u(f): return struct.unpack('>' + f, r(struct.calcsize(f)))[0]
    def s(): return r(u('H')).decode('utf8', 'replace')
    def tg(k):
        if k == 1: return u('b')
        if k == 2: return u('h')
        if k == 3: return u('i')
        if k == 4: return u('q')
        if k == 5: return u('f')
        if k == 6: return u('d')
        if k == 7: return r(u('i'))
        if k == 8: return s()
        if k == 9:
            e = u('b'); n = u('i'); return [tg(e) for _ in range(n)]
        if k == 10:
            o = {}
            while True:
                e = u('b')
                if e == 0: return o
                nm = s(); o[nm] = tg(e)
        if k == 11: n = u('i'); return struct.unpack('>%di' % n, r(4 * n))
        if k == 12: n = u('i'); return struct.unpack('>%dq' % n, r(8 * n))
    k = u('b'); s(); return tg(k)
def read_entities(d):
    out = []
    if not d or not os.path.isdir(d): return None
    for fn in sorted(os.listdir(d)):
        fp = os.path.join(d, fn)
        if not fn.endswith('.mca') or os.path.getsize(fp) < 8192: continue
        with open(fp, 'rb') as f:
            head = f.read(4096)
            for i in range(1024):
                o = int.from_bytes(head[4 * i:4 * i + 3], 'big') * 4096
                if not o: continue
                f.seek(o); n = int.from_bytes(f.read(4), 'big'); c = f.read(1)[0]; raw = f.read(n - 1)
                raw = zlib.decompress(raw) if c == 2 else gzip.decompress(raw) if c == 1 else raw
                out += nbt(raw).get('Entities', [])
    return out
PLACED = re.compile(r'item_frame|painting|armor_stand|minecart|boat|contraption|glue|display|leash|cannon|fish_mount|package')
ents = read_entities(args.entities); pockets = []; ent_boxes = {}
if ents is None: say('WARNING: no entity files at', args.entities, '- entity freeze zones NOT derived')
for e in ents or []:
    i_ = e.get('id', ''); px, py, pz = (int(np.floor(v)) for v in e['Pos'])
    if not (AX <= px < AX + W.shape[2] and AZ <= pz < AZ + W.shape[1]): continue
    if i_.startswith('lootr:'):
        if PLACED.search(i_): pockets.append((px, py, pz, i_))
        continue
    pad = 4 if PLACED.search(i_) else (1 if e.get('CustomName') else None)
    if pad is None: continue
    prot_boxes.append((px - pad, py - pad, pz - pad, px + pad, py + pad, pz + pad, i_ + (' ' + e['CustomName'] if e.get('CustomName') else ''), 8))
    k = i_; b = ent_boxes.get(k)
    ent_boxes[k] = (min(px, b[0]) if b else px, min(pz, b[1]) if b else pz, max(px, b[2]) if b else px, max(pz, b[3]) if b else pz, (b[4] if b else 0) + 1)
CEIL_P['audit box or parked entity (8)'] = np.full(CEIL.shape, -999)
for (x0, y0, z0, x1, y1, z1, what, mg) in prot_boxes:
    a0, a1 = max(0, z0 - mg - AZ), min(W.shape[1], z1 + mg - AZ + 1); b0, b1 = max(0, x0 - mg - AX), min(W.shape[2], x1 + mg - AX + 1)
    if a0 < a1 and b0 < b1: CEIL_P['audit box or parked entity (8)'][a0:a1, b0:b1] = np.maximum(CEIL_P['audit box or parked entity (8)'][a0:a1, b0:b1], y1)
CEIL = np.maximum(CEIL, CEIL_P['audit box or parked entity (8)'])
CEILg = CEIL[sl]
REPORT['entity_zones'] = {k: {'x': [v[0], v[2]], 'z': [v[1], v[3]], 'count': v[4]} for k, v in ent_boxes.items()}
say('parked/placed entities that make freeze zones:', REPORT['entity_zones'])
say('loot frames kept in an untouched pocket:', pockets)

# freeze zones that are certain whatever the plan is: something protected at or near the surface (or anywhere down to y 40 inside the slab)
frozen0 = np.where(box, CEILg >= 40, CEILg >= N0 - 2)
gate = (x >= WE - 8) & (x <= WE - 1) & (z >= 4838) & (z <= 4848)
if (frozen0 & F).any() or (frozen0 & gate).any():
    zz, xx = np.nonzero(frozen0 & (F | gate))
    say('STOP: a freeze zone collides with the airbase footprint or the gate: %d columns, x %d..%d, z %d..%d' % (len(zz), xx.min() + GX, xx.max() + GX, zz.min() + GZ, zz.max() + GZ))
    sys.exit(4)

# ------------------------------------------------------------------ planned surface H (the lead's terrain model, boundary made general)
can = box & ~frozen0                                  # slab columns that get new terrain
pad = np.pad(can, 1, constant_values=False)
bnd = ~pad & (np.roll(pad, 1, 0) | np.roll(pad, -1, 0) | np.roll(pad, 1, 1) | np.roll(pad, -1, 1))   # columns just outside `can`
bz, bx = np.nonzero(bnd); bz = bz - 1 + GZ; bx = bx - 1 + GX                   # world coordinates (may lie one outside the grid)
raw = G0w.astype(float)
def h_at(zq, xq):                                     # median of 5 along the edge, as before
    zi, xi = zq - AZ, xq - AX
    a = raw[max(0, zi - 2):zi + 3, xi]; b = raw[zi, max(0, xi - 2):xi + 3]
    return float(np.median(np.r_[a, b]))
E = np.zeros((NZ, NX)); den = E.copy(); soft = E.copy(); dl = E + 1e9; ds = E + 1e9
for zq, xq in zip(bz.tolist(), bx.tolist()):
    h = h_at(min(max(zq, AZ), AZ + W.shape[1] - 1), min(max(xq, AX), AX + W.shape[2] - 1)); d2 = (z - zq) ** 2 + (x - xq) ** 2 + .5
    w = d2 ** -2; E += w * h; den += w
    if h < 61: soft += w; ds = np.minimum(ds, d2)
    else: dl = np.minimum(dl, d2)
E /= den; ds, dl = np.sqrt(ds), np.sqrt(dl)
nn = noise(60, 11) * 8 + noise(26, 1) * 5 + noise(11, 2) * 2
wing = np.minimum(np.minimum(z - 4672 + (x + 1162) * .22, 5084 - z + (x + 1162) * .1), -1055 - x)   # land north and south of the hangars
coast = np.maximum(np.maximum(17 + nn - D, np.minimum(wing, 40) + nn * 1.2), (ds - dl * 1.25) * .6 - 60 * (dl > 70))
hill = PY + .6 + 2.4 * noise(52, 3) + 1.4 * noise(24, 4) + 3.2 * np.clip(noise(40, 6), 0, 1)
land = 62.4 + (np.maximum(hill, 66) - 62.4) * ss(coast / 20)
bed = 61.6 + np.maximum(coast, -60) * .6 + 1.2 * noise(12, 6)
T = np.where(coast > 0, land, np.maximum(bed, 47))
de = (dist(np.pad(~can, 1, constant_values=True), 80)[1:-1, 1:-1] - 1).clip(0)      # 0 in the columns next to untouched ground
reach = np.clip(abs(E - T) * 2.0, 8, 8 + 30 * ss((ds - dl + 24) / 40))
H = E + (T - E) * ss(de / reach)
H = PY + (H - PY) * ss((D - 4) / np.clip(abs(H - PY) * 1.6, 8, 22))      # flat apron round the fence, then ease into the land
for _ in range(2):
    p = np.pad(H, 1, mode='edge'); H = (4 * H + p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 8
# never steeper than 1:1 against the untouched ground round the new terrain (exact heights of the neighbours, not the median)
Nb = np.pad(N0.astype(float), 1, mode='edge')
for (dz_, dx_) in ((0, 1), (0, -1), (1, 0), (-1, 0)):  # ring outside the grid from the window
    pass
zz_, xx_ = np.mgrid[GZ - 1:GZ1 + 2, GX - 1:GX1 + 2]
Nb = raw[np.clip(zz_ - AZ, 0, W.shape[1] - 1), np.clip(xx_ - AX, 0, W.shape[2] - 1)]
fixed = ~np.pad(can, 1, constant_values=False)
U = np.where(fixed, Nb, 1e6); Lw = np.where(fixed, Nb, -1e6)
for _ in range(120):
    pu = np.pad(U, 1, constant_values=1e6); pl = np.pad(Lw, 1, constant_values=-1e6)
    U2 = np.minimum.reduce([U, pu[:-2, 1:-1] + 1, pu[2:, 1:-1] + 1, pu[1:-1, :-2] + 1, pu[1:-1, 2:] + 1, pu[:-2, :-2] + 1.414, pu[2:, 2:] + 1.414, pu[:-2, 2:] + 1.414, pu[2:, :-2] + 1.414])
    L2 = np.maximum.reduce([Lw, pl[:-2, 1:-1] - 1, pl[2:, 1:-1] - 1, pl[1:-1, :-2] - 1, pl[1:-1, 2:] - 1, pl[:-2, :-2] - 1.414, pl[2:, 2:] - 1.414, pl[:-2, 2:] - 1.414, pl[2:, :-2] - 1.414])
    U2 = np.where(fixed, Nb, U2); L2 = np.where(fixed, Nb, L2)
    if (U2 == U).all() and (L2 == Lw).all(): break
    U, Lw = U2, L2
U = U[1:-1, 1:-1]; Lw = Lw[1:-1, 1:-1]
cliff_rim = can & (Lw > U)                            # the untouched ground itself is a cliff here: meet it half way
Hc = np.where(Lw > U, (Lw + U) / 2, np.clip(H, Lw, U))
H = np.where(can & (D >= 3), Hc, H)
H = np.where(can, H, N0)
# road: cut / fill with side slopes no steeper than about 1:1
rb = np.floor(RH); over = np.maximum(dr - HALF - 1.2, 0)
lo, hi = rb - over * 1.0, rb + over * 1.15
Hr = np.clip(H, lo, hi); cor = (over < 16) & (np.abs(Hr - H) >= .5) | (dr < HALF + 1.2)
H = np.where(F | (D < 3), H, Hr); H = np.where(D < 3, PY, H); H = np.where(F, PY - 1, H); H = np.rint(H).astype(int)
edit = (can | (cor & ~box & ~frozen0)) & ~frozen0
H = np.where(edit, H, N0).astype(int)

# ------------------------------------------------------------------ block plan
AIR, WATER, CORE, WETF, DIRT, SAND, GRAVEL, GRASS, ROAD, LINE, SLAB, JUNK = range(1, 13)
NAME = {AIR: 'air', WATER: 'water', CORE: 'stone', WETF: 'stone', DIRT: 'dirt', SAND: 'sand', GRAVEL: 'gravel', GRASS: 'grass_block[snowy=false]',
        ROAD: 'polished_deepslate', LINE: 'yellow_concrete', SLAB: 'polished_deepslate_slab[type=bottom]', JUNK: 'stone'}
TGT = {AIR: 'minecraft:air', WATER: 'minecraft:water', CORE: 'minecraft:stone', WETF: 'minecraft:stone', DIRT: 'minecraft:dirt', SAND: 'minecraft:sand',
       GRAVEL: 'minecraft:gravel', GRASS: 'minecraft:grass_block', ROAD: 'minecraft:polished_deepslate', LINE: 'minecraft:yellow_concrete',
       SLAB: 'minecraft:polished_deepslate_slab', JUNK: 'minecraft:stone'}
WET_LO = 44                                           # lowest layer of the "water pockets under new land" fill (camps below end at y 39)
SEA = 62
solid_g = ~L_open[Wg]                                 # everything that is not air / water / plant / tree
# ground of a column for the solid core: inside the slab the top of the highest solid run of 4 (floating ore bits do not count);
# outside the slab strictly the highest natural ground block (never fill anything below it: tunnels)
runs = np.zeros(Wg.shape, np.int16)
for y in range(1, WY): runs[y] = np.where(solid_g[y], runs[y - 1] + 1, 0)
g_run = topmost(runs >= 4).astype(int)
g0 = np.where(box, np.minimum(g_run, N0), N0)
topN = topmost(~L_air[Wg]).astype(int)                # highest non-air block (trees, floating bits)

def build_plan(edit, H):
    """-> A (int8 [y - ylo, z, x]), ylo, yhi for the given mask and surface"""
    beach = (H <= 64) & (coast < 13) & box & (D > 5); wet = (H < SEA) & box; gv = noise(17, 7)
    grav = (wet | beach) & ~F
    top = np.where(grav, np.where(gv > .3, GRAVEL, SAND), GRASS); sub = np.where(grav, top, DIRT)
    top = np.where(F, DIRT, top)
    sh = (dr > HALF) & (dr <= HALF + 1.2) & ~F & ~grav; top = np.where(sh, GRAVEL, top)
    same = (H == N0) & ~F & ~(dr <= HALF + 1.2)       # surface height unchanged: the ground itself stays as it is
    lowest = np.where(H > g0, g0 + 1, H - 3); lowest = np.where(grav, np.minimum(lowest, H - 4), lowest)
    lowest = np.where(box & (H >= WET_LO + 4), np.minimum(lowest, WET_LO), lowest)
    ylo = int(lowest[edit].min()) - 1; yhi = int(max(topN[edit].max(), H[edit].max() + 4)) + 1
    Y = np.arange(ylo, yhi + 1)[:, None, None]
    A = np.zeros((yhi - ylo + 1, NZ, NX), np.int8)
    full = lambda m: np.broadcast_to(m, A.shape)
    lay = ~same
    A[(Y >= H - 3) & (Y < H) & lay] = full(sub)[(Y >= H - 3) & (Y < H) & lay]
    A[(Y == H) & lay] = full(top)[(Y == H) & lay]
    A[(Y > g0) & (Y <= H - 4) & lay] = CORE
    A[(Y == H - 4) & (grav & lay)] = CORE            # a solid foot under sand and gravel
    A[(Y >= WET_LO) & (Y <= np.minimum(g0, H - 4)) & (Y <= SEA) & (box & lay)] = WETF    # water plants / water left inside the old slab (filter: wet only)
    A[(Y > H) & ~(same & wet)] = AIR
    A[(Y > H) & (Y <= SEA) & box & ~same] = WATER
    rr = road & edit; fullr = rr & (RH == rb); half = rr & (RH != rb)
    A[(Y == H) & rr] = ROAD
    dash = fullr & (dr < .75) & ((sr % 8) < 4); A[(Y == H) & dash] = LINE; A[(Y == H + 1) & half] = SLAB
    A[:, ~edit] = 0
    for (px, py, pz, _) in pockets:                   # untouched pocket round world-generated loot frames
        if GX <= px <= GX1 and GZ <= pz <= GZ1 and ylo <= py <= yhi:
            A[max(0, py - 1 - ylo):py + 2 - ylo, max(0, pz - 1 - GZ):pz + 2 - GZ, max(0, px - 1 - GX):px + 2 - GX] = 0
    return A, ylo, yhi, grav, same

def changed_cells(A, ylo, yhi):
    """cells whose block id really changes (a fill that meets the same block changes nothing and updates nothing)"""
    cur = Wg[ylo:yhi + 1]
    tg = np.zeros(13, np.int64)
    for c, n_ in TGT.items(): tg[c] = nid.get(n_, -1)
    allowed = L_nat[cur]                               # only whitelisted blocks are ever replaced
    ch = (A > 0) & allowed & (tg[A] != cur)
    ch &= ~((A == WETF) & ~L_wet[cur])
    return ch

# iterate: plan -> drop columns that come too close to protected things or would disturb the outside -> plan again
dropped = np.zeros((NZ, NX), bool); why = {}
for it in range(12):
    A, ylo, yhi, grav, same = build_plan(edit, H)
    ch = changed_cells(A, ylo, yhi)
    anyc = ch.any(0)
    low = np.where(anyc, ylo + np.argmax(ch, 0), 999)
    bad = edit & (low < CEILg + 4)                    # too close to something protected (vertical clearance)
    n1 = int(bad.sum())
    # rim hazards against columns that are not edited
    cur = Wg[ylo:yhi + 1]; Yk = np.arange(ylo, yhi + 1)[:, None, None]
    grav_c = L_grav[cur]; open_c = L_open[cur]
    below_open = np.zeros(cur.shape, bool); below_open[1:] = open_c[:-1]
    unstable = grav_c & below_open                    # sand / gravel with nothing solid under it
    fluid_c = L_wet[cur]; dry_c = open_c & ~fluid_c; frag_c = L_frag[cur]
    tgt_water = (A == WATER); tgt_open = (A == AIR)
    haz = np.zeros((NZ, NX), bool); kinds = [0, 0, 0]
    for (dz_, dx_) in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        def nb(a, fill):                              # value of the neighbour cell in direction (dz_, dx_)
            out = np.full(a.shape, fill, a.dtype)
            zs = slice(max(0, -dz_), a.shape[1] - max(0, dz_)); zt = slice(max(0, dz_), a.shape[1] - max(0, -dz_))
            xs = slice(max(0, -dx_), a.shape[2] - max(0, dx_)); xt = slice(max(0, dx_), a.shape[2] - max(0, -dx_))
            out[:, zs, xs] = a[:, zt, xs if dx_ == 0 else xt] if dx_ == 0 else a[:, zs if dz_ == 0 else zt, xt]
            return out
        out_e = ~nb(edit[None], False)[0]             # neighbour column is not edited (inside the grid; the grid edge is handled below)
        h1 = (ch & (nb(unstable, False) | nb(frag_c, False))).any(0) & out_e
        h2 = (ch & tgt_water & nb(dry_c, False) & (Yk <= SEA)).any(0) & out_e
        h3 = (ch & tgt_open & nb(fluid_c, False)).any(0) & out_e
        haz |= h1 | h2 | h3; kinds[0] += int(h1.sum()); kinds[1] += int(h2.sum()); kinds[2] += int(h3.sum())
    # grid edge: the neighbour outside the grid is taken from the window
    for (zi, xi, wz_, wx_) in [(slice(None), NX - 1, sl[0], GX1 + 1 - AX)]:
        o = W[ylo:yhi + 1, wz_, wx_]; uo = L_grav[o]; uo[1:] &= L_open[o[:-1]]; uo[0] = False
        c_ = ch[:, zi, xi]
        h = (c_ & uo).any(0) | (c_ & (A[:, zi, xi] == WATER) & (L_open[o] & ~L_wet[o]) & (Yk[:, :, 0] <= SEA)).any(0) | (c_ & (A[:, zi, xi] == AIR) & L_wet[o]).any(0)
        haz[zi, xi] |= h
    for (zi, wz_) in [(0, GZ - 1 - AZ), (NZ - 1, GZ1 + 1 - AZ)]:
        o = W[ylo:yhi + 1, wz_, sl[1]]; uo = L_grav[o]; uo[1:] &= L_open[o[:-1]]; uo[0] = False
        c_ = ch[:, zi, :]
        h = (c_ & uo).any(0) | (c_ & (A[:, zi, :] == WATER) & (L_open[o] & ~L_wet[o]) & (Yk[:, 0, :] <= SEA)).any(0) | (c_ & (A[:, zi, :] == AIR) & L_wet[o]).any(0)
        haz[zi, :] |= h
    haz &= edit & ~F
    say('  pass %d: edit %d columns, too close to protected %d, rim hazards %d (loose gravel %d, water out %d, water in %d)' % (it, int(edit.sum()), n1, int(haz.sum()), *kinds))
    if not n1 and not haz.any(): break
    for m_, k_ in ((bad, 'protected below or beside'), (haz, 'rim')): why[k_] = why.get(k_, 0) + int(m_.sum())
    if (bad & F).any():
        say('STOP: protected blocks under the airbase footprint'); sys.exit(4)
    dropped |= bad | haz; edit = edit & ~(bad | haz); H = np.where(edit, H, N0)
else:
    say('STOP: the mask did not settle'); sys.exit(5)
freeze = (frozen0 | dropped) & ~edit
REPORT['columns'] = {'edit': int(edit.sum()), 'box': int(box.sum()), 'footprint': int(F.sum()), 'frozen_surface': int((frozen0 & (box | cor)).sum()),
                     'dropped': why, 'frozen_in_slab': int((box & ~edit).sum())}
# the road must be continuous
gap = road & ~edit
if gap.any():
    zz, xx = np.nonzero(gap); sgap = np.unique(np.round(sr[gap]).astype(int))
    msg = 'ROUTE BLOCKED: %d road columns may not be edited (x %d..%d, z %d..%d; distance along the route %d..%d of %d)' % (
        len(zz), xx.min() + GX, xx.max() + GX, zz.min() + GZ, zz.max() + GZ, sgap.min(), sgap.max(), int(L))
    say(msg)
    for k_, v_ in CEIL_P.items():
        vg = v_[sl]; m_ = gap & (vg == CEILg) & (vg > -999)
        if m_.any():
            sg = np.round(sr[m_]).astype(int)
            say('   blocked by %s: %d columns, along the route %d..%d, protected top y %d..%d, road surface y %d..%d' % (k_, int(m_.sum()), sg.min(), sg.max(), vg[m_].min(), vg[m_].max(), np.floor(RH[m_]).min(), np.floor(RH[m_]).max()))
    REPORT['route_blocked'] = {'columns': int(len(zz)), 'x': [int(xx.min() + GX), int(xx.max() + GX)], 'z': [int(zz.min() + GZ), int(zz.max() + GZ)],
                                         'along': [int(sgap.min()), int(sgap.max())], 'cells': [[int(a + GX), int(b + GZ), int(CEILg[b, a])] for b, a in list(zip(zz, xx))[:40]]}
    if not args.allow_gaps:
        say('  (run with --allow-gaps to build the rest anyway)'); json.dump(REPORT, open(os.path.join(args.out, 'gen_report.json'), 'w'), indent=1); sys.exit(3)

# ------------------------------------------------------------------ boxes -> commands
def rects(m):
    m = m.copy(); out = []
    for r in range(m.shape[0]):
        if not m[r].any(): continue
        c = 0
        while c < m.shape[1]:
            if not m[r, c]: c += 1; continue
            c2 = c
            while c2 + 1 < m.shape[1] and m[r, c2 + 1]: c2 += 1
            r2 = r
            while r2 + 1 < m.shape[0] and m[r2 + 1, c:c2 + 1].all(): r2 += 1
            m[r:r2 + 1, c:c2 + 1] = False; out.append((r, c, r2, c2)); c = c2 + 1
    return out
def boxes(mask3, lo, hi):
    """merge a 3D mask (index 0 = y - ylo) into boxes of at most 32768 blocks: (y0, y1, (r, c, r2, c2))"""
    res = []; op = {}
    for y in range(lo, hi + 2):
        cur = set()
        if y <= hi:
            for z0 in range(0, NZ, 32):
                for r, c, r2, c2 in rects(mask3[y - ylo, z0:z0 + 32]): cur.add((r + z0, c, r2 + z0, c2))
        for k in list(op):
            v = (k[2] - k[0] + 1) * (k[3] - k[1] + 1) * (y - op[k] + 1)
            if k not in cur or v > 32768: res.append((op.pop(k), y - 1, k))
        for k in cur: op.setdefault(k, y)
    return sorted(res)
cmds = []; stat = {}
def emit(code, flt, order=1, mask=None):
    k = len(cmds); m = (A == code) if mask is None else mask
    if not m.any(): stat[NAME[code] + ' ' + flt] = 0; return
    ys = np.nonzero(m.any((1, 2)))[0]
    bs = boxes(m, int(ys.min()) + ylo, int(ys.max()) + ylo)
    if order < 0: bs = sorted(bs, key=lambda b: -b[0])
    for a, b_, (r, c, r2, c2) in bs:
        cmds.append('fill %d %d %d %d %d %d minecraft:%s replace %s' % (GX + c, a, GZ + r, GX + c2, b_, GZ + r2, NAME[code], flt))
    stat[NAME[code] + ' ' + flt] = len(cmds) - k
cur = Wg[ylo:yhi + 1]
# 1. the ruin (exact cells of its box) and carved pumpkins that would stick out of the new ground inside the old slab
junk_cells = JUNKw[ylo:yhi + 1, sl[0], sl[1]] & (A > 0)
Yk = np.arange(ylo, yhi + 1)[:, None, None]
pj = lut(lambda n: n in PUMPKIN_JUNK)[cur] & (A > 0) & (Yk >= H) & box
junk_ids = sorted({names[i] for i in np.unique(cur[junk_cells | pj])})
REPORT['junk'] = {'ruin_box': ruin_box, 'ruin_cells': int(junk_cells.sum()), 'ids': {n_: int(((cur == nid[n_]) & (junk_cells | pj)).sum()) for n_ in junk_ids},
                  'pumpkins_exposed': [[int(c + GX), int(a + ylo), int(b + GZ), names[cur[a, b, c]]] for a, b, c in zip(*np.nonzero(pj))]}
emit(JUNK, '#terra:junk', mask=junk_cells | pj)
# 2. plants first, so nothing pops off and drops when its ground changes
lp = L_lplant[cur] & (A > 0)
k = len(cmds)
for a, b_, (r, c, r2, c2) in boxes(lp, ylo, yhi): cmds.append('fill %d %d %d %d %d %d minecraft:air replace #terra:lplant' % (GX + c, a, GZ + r, GX + c2, b_, GZ + r2))
stat['land plants -> air'] = len(cmds) - k
n_plant_cmds = len(cmds)
# 3. clear above the new surface, from the top down (loose gravel never loses its support before it is gone itself)
k = len(cmds); m = (A == AIR) | (A == WATER)
ysm = np.nonzero(m.any((1, 2)))[0]
bl = [(a, b_, q, AIR) for a, b_, q in boxes(A == AIR, int(ysm.min()) + ylo, int(ysm.max()) + ylo)] + \
     ([(a, b_, q, WATER) for a, b_, q in boxes(A == WATER, ylo, SEA)] if (A == WATER).any() else [])
for a, b_, (r, c, r2, c2), code in sorted(bl, key=lambda b: (-b[0], b[3])):
    cmds.append('fill %d %d %d %d %d %d minecraft:%s replace #terra:old' % (GX + c, a, GZ + r, GX + c2, b_, GZ + r2, NAME[code]))
stat['clear (air / water), top down'] = len(cmds) - k
# 4. solid core and feet first, then the soil layers bottom up, sand and gravel only on finished ground
emit(WETF, '#terra:wet'); emit(CORE, '#terra:old')
for c_ in (DIRT, SAND, GRAVEL, GRASS, ROAD, LINE, SLAB): emit(c_, '#terra:old')
n_terrain = len(cmds)
# 5. biomes: whole 4x4 cells that lie completely inside edited slab columns
k = len(cmds)
qz0, qx0 = -(-GZ // 4) * 4, -(-GX // 4) * 4
cz_n, cx_n = (GZ1 + 1 - qz0) // 4, (GX1 + 1 - qx0) // 4
eb = (edit & box)[qz0 - GZ:qz0 - GZ + cz_n * 4, qx0 - GX:qx0 - GX + cx_n * 4].reshape(cz_n, 4, cx_n, 4).all((1, 3))
Hq = H[qz0 - GZ:qz0 - GZ + cz_n * 4, qx0 - GX:qx0 - GX + cx_n * 4].reshape(cz_n, 4, cx_n, 4)
bq = (((H <= 64) & (coast < 13) & box & (D > 5))[qz0 - GZ:qz0 - GZ + cz_n * 4, qx0 - GX:qx0 - GX + cx_n * 4]).reshape(cz_n, 4, cx_n, 4).any((1, 3))
hq = Hq[:, 1, :, 1]
bi = np.where(~eb, 0, np.where(hq < 61, 1, np.where((hq <= 63) & bq, 2, 3)))
for code, name in ((1, 'minecraft:cold_ocean'), (2, 'minecraft:beach'), (3, 'minecraft:plains')):
    for r, c, r2, c2 in rects(bi == code):
        for r_a in range(r, r2 + 1, 16):
            r_b = min(r2, r_a + 15)
            for c_a in range(c, c2 + 1, 16):
                c_b = min(c2, c_a + 15)
                for y0 in range(40, 88, 8):
                    cmds.append('fillbiome %d %d %d %d %d %d %s' % (qx0 + c_a * 4, y0, qz0 + r_a * 4, qx0 + c_b * 4 + 3, y0 + 7, qz0 + r_b * 4 + 3, name))
stat['fillbiome'] = len(cmds) - k
for q in cmds:                                        # hard limits of fill / fillbiome inside a function
    p = q.split(); a = [int(v) for v in p[1:7]]
    v = np.prod([a[i + 3] - a[i] + 1 for i in range(3)])
    assert 0 < v <= 32768, (v, q)
    assert GX <= a[0] <= a[3] <= GX1 and GZ <= a[2] <= a[5] <= GZ1, q
    if p[0] == 'fill': assert p[8] == 'replace' and p[9].startswith('#terra:'), q

# ------------------------------------------------------------------ template, megatorches, lamps
rot = tpl['rotation']
place_cmd = 'place template %s %d %d %d' % (tpl['id'], *tpl['pos']) + ('' if rot == 'none' else ' ' + rot)
# probes for the in-game self check: schematic blocks above the ground layer, spread over the base
STABLE = {'minecraft:white_concrete', 'minecraft:gray_concrete', 'minecraft:light_gray_concrete', 'minecraft:green_concrete', 'minecraft:green_terracotta',
          'minecraft:stone_bricks', 'minecraft:smooth_stone', 'minecraft:polished_andesite', 'minecraft:cyan_terracotta', 'minecraft:spruce_planks'}
probes = []
for sxq in np.linspace(12, A3.shape[2] - 13, 8).astype(int):
    for szq in (np.linspace(8, A3.shape[1] - 9, 2).astype(int)):
        best = None
        for sy_ in range(1, A3.shape[0]):
            win = A3[sy_, max(0, szq - 30):szq + 31, max(0, sxq - 20):sxq + 21]
            ok = np.isin(win, [i for i, n_ in enumerate(SP) if n_ in STABLE])
            if ok.any():
                bz_, bx_ = np.nonzero(ok); j = np.argmin((bz_ - 30) ** 2 + (bx_ - 20) ** 2)
                best = (max(0, sxq - 20) + int(bx_[j]), sy_, max(0, szq - 30) + int(bz_[j])); break
        if best and best not in [p_[0] for p_ in probes]: probes.append((best, SP[A3[best[1], best[2], best[0]]]))
probes = [((XE - sz_, PY + sy_, ZN + sx_), n_) for (sx_, sy_, sz_), n_ in probes]
assert len(probes) >= 8, probes
lamps = []; side = 1
for s_ in np.arange(14, L - 6, 18):
    i = int(s_ * 2); dx, dz = cx[min(i + 2, len(cx) - 1)] - cx[i - 2], cz[min(i + 2, len(cz) - 1)] - cz[i - 2]; q = np.hypot(dx, dz)
    lx, lz = int(round(cx[i] - dz / q * 5.2 * side)), int(round(cz[i] + dx / q * 5.2 * side)); side = -side
    r, c = lz - GZ, lx - GX
    if 0 <= r < NZ and 0 <= c < NX and edit[r, c] and not F[r, c] and dr[r, c] > HALF:
        h = int(H[r, c]); lamps += [(lx, h + 1, lz, 'minecraft:polished_deepslate_wall'), (lx, h + 2, lz, 'minecraft:polished_deepslate_wall'), (lx, h + 3, lz, 'minecraft:lantern')]
post = ['setblock %d %d %d torchmaster:megatorch' % q for q in TORCH] + ['setblock %d %d %d %s' % q for q in lamps]

# ------------------------------------------------------------------ trees and grass (guarded: a spot that is not free ground is skipped)
rng = np.random.default_rng(4861)
grad = np.hypot(*np.gradient(H.astype(float))); grove = noise(30, 8); used = []; plants = []
far = dist(~edit, 12)                                 # distance to columns the pack does not edit
free = box & edit & (D > 14) & (dr > 9) & (far >= 9)
Hs = {GRASS: 'minecraft:grass_block', SAND: 'minecraft:sand', GRAVEL: 'minecraft:gravel'}
def spot(k_, cond, gap, kinds, sea=False):
    k = 0
    for _ in range(k_):
        r, c = int(rng.integers(5, NZ - 5)), int(rng.integers(BX - GX + 4, NX - 5))
        if not free[r, c] or not cond(r, c) or any((r - a) ** 2 + (c - b) ** 2 < gap * gap for a, b in used): continue
        if gap > 2: used.append((r, c))
        px, py, pz = GX + c, int(H[r, c]) + 1, GZ + r
        g_ = Hs.get(int(A[H[r, c] - ylo, r, c]))
        if not g_: g_ = names[Wg[H[r, c], r, c]]
        plants.append('execute if block %d %d %d minecraft:%s if block %d %d %d %s run place feature %s %d %d %d' % (
            px, py, pz, 'water' if sea else 'air', px, py - 1, pz, g_, kinds[int(rng.integers(len(kinds)))], px, py, pz)); k += 1
    return k
isg = lambda r, c: (A[H[r, c] - ylo, r, c] == GRASS or (A[H[r, c] - ylo, r, c] == 0 and names[Wg[H[r, c], r, c]] == 'minecraft:grass_block')) and grad[r, c] < 1.7
noise_b = noise(35, 9)
conif = lambda r, c: isg(r, c) and x[r, c] + 18 * noise_b[r, c] < -1112
t1 = spot(5000, conif, 5, ['minecraft:spruce', 'minecraft:spruce', 'minecraft:spruce', 'minecraft:oak'])
t2 = spot(5000, lambda r, c: isg(r, c) and grove[r, c] > .0, 6, ['minecraft:oak', 'minecraft:oak', 'minecraft:birch', 'minecraft:fancy_oak', 'minecraft:spruce'])
ntree = len(plants)
g1 = spot(1500, isg, 0, ['minecraft:patch_grass', 'minecraft:patch_grass', 'minecraft:patch_grass', 'minecraft:patch_large_fern', 'minecraft:flower_default', 'minecraft:patch_tall_grass'])
g2 = spot(500, lambda r, c: H[r, c] < 59 and A[H[r, c] - ylo, r, c] in (SAND, GRAVEL), 0, ['minecraft:seagrass_mid', 'minecraft:seagrass_short', 'minecraft:kelp'], sea=True)
say('trees', t1 + t2, 'grass patches', g1, 'sea plants', g2)

# ------------------------------------------------------------------ tags: natural blocks that are present in the cells the pack changes
present = {names[i] for i in np.unique(cur[A > 0])}
old = sorted(n_ for n_ in present if is_natural(n_))
left = sorted(n_ for n_ in present if not is_natural(n_))
tag_open = sorted(n_ for n_ in old if is_open(n_)); tag_wet = sorted(n_ for n_ in old if n_ in FLUID or n_ in WPLANT)
tag_lplant = sorted(n_ for n_ in old if n_ in LPLANT or n_ == 'minecraft:glow_lichen'); tag_wplant = sorted(n_ for n_ in old if n_ in WPLANT)
own = mc('stone dirt grass_block sand gravel water air')          # what the pack itself lays (a second run must be able to re-shape it)
old = sorted(set(old) | own)
leftc = {n_: int(((cur == nid[n_]) & (A > 0)).sum()) for n_ in left}
REPORT['tags'] = {'old': old, 'wet': tag_wet, 'lplant': tag_lplant, 'wplant': tag_wplant, 'junk': junk_ids}
REPORT['never_replaced_inside_changed_volume'] = leftc
say('whitelist #terra:old (%d ids):' % len(old), ' '.join(old))
say('present in the changed volume but NEVER replaced:', leftc)
say('junk ids (ruin box %s + exposed pumpkins):' % (ruin_box,), junk_ids)

# ------------------------------------------------------------------ functions
xw = int(x[edit].min())
FL = [(xw, za, GX1, min(GZ1, za + 111)) for za in range(GZ, GZ1 + 1, 112)]
for (x0, z0, x1, z1) in tpl['forceload']:             # extra boxes the template command needs loaded (at most 256 chunks a command)
    for cxa in range(x0 >> 4, (x1 >> 4) + 1, 16):
        for cza in range(z0 >> 4, (z1 >> 4) + 1, 16):
            FL.append((cxa * 16, cza * 16, min(x1 >> 4, cxa + 15) * 16, min(z1 >> 4, cza + 15) * 16))
chunks = sorted({(cx_, cz_) for (x0, z0, x1, z1) in FL for cx_ in range(x0 >> 4, (x1 >> 4) + 1) for cz_ in range(z0 >> 4, (z1 >> 4) + 1)})
for q in FL: assert ((q[2] >> 4) - (q[0] >> 4) + 1) * ((q[3] >> 4) - (q[1] >> 4) + 1) <= 256, q
VER = hashlib.sha1(('\n'.join(cmds + [place_cmd] + post + plants)).encode()).hexdigest()[:10]
per = 480
fn = {}
T = lambda s_, c_='yellow': 'tellraw @a {"text":"[Airbase] %s","color":"%s"}' % (s_, c_)
fn['start'] = [
    'execute if data storage terra:airbase {done:"%s"} run return run tellraw @a {"text":"[Airbase] Already built by this pack. Nothing to do. (To build again: /function terra:reset, then /function terra:start)","color":"yellow"}' % VER,
    'execute if score busy terra_run matches 1 run return run tellraw @a {"text":"[Airbase] Already running.","color":"yellow"}',
    'scoreboard objectives add terra_run dummy', 'scoreboard players set busy terra_run 1',
    'scoreboard objectives add terra dummy', 'scoreboard players set tries terra 0', 'scoreboard players set tplok terra 0', 'scoreboard players set tpltry terra 0',
    T('Loading the area. Give it up to a minute.')] + ['forceload add %d %d %d %d' % q for q in FL] + ['schedule function terra:wait 40t replace']
fn['reset'] = ['data remove storage terra:airbase done', 'scoreboard objectives remove terra', 'scoreboard objectives remove terra_run',
               T('Reset. /function terra:start builds again.')] + ['data remove storage terra:airbase plants%d' % i for i in range(64)]
fn['wait'] = ['scoreboard players set miss terra 0', 'scoreboard players add tries terra 1'] + \
             ['execute unless loaded %d 70 %d run scoreboard players add miss terra 1' % (a * 16, b * 16) for a, b in chunks] + [
    'execute if score miss terra matches 1.. if score tries terra matches ..180 run schedule function terra:wait 20t replace',
    'execute if score miss terra matches 1.. if score tries terra matches 181.. run function terra:giveup',
    'execute if score miss terra matches 0 run ' + T('Building. This takes about a minute.'),
    'execute if score miss terra matches 0 run function terra:p0']
unload = ['forceload remove %d %d %d %d' % q for q in FL]
fn['giveup'] = unload + ['say [Airbase] PROBLEM: the area did not finish loading after 3 minutes. Nothing was built. Run /function terra:start again.',
                         'scoreboard objectives remove terra', 'scoreboard objectives remove terra_run']
parts = [cmds[i:i + per] for i in range(0, len(cmds), per)]
for i, p in enumerate(parts):
    fn['p%d' % i] = p + ['schedule function terra:%s 3t replace' % ('p%d' % (i + 1) if i + 1 < len(parts) else 'tpl')]
# template with a check and retries (the command fails silently inside a function when its area is not loaded)
(px_, py_, pz_), pn_ = probes[0]
fn['tpl'] = ['scoreboard players add tpltry terra 1', place_cmd,
             'execute if block %d %d %d %s run scoreboard players set tplok terra 1' % (px_, py_, pz_, pn_),
             'execute if score tplok terra matches 1 run schedule function terra:post 3t replace',
             'execute unless score tplok terra matches 1 if score tpltry terra matches ..14 run schedule function terra:tpl 40t replace',
             'execute unless score tplok terra matches 1 if score tpltry terra matches 15.. run function terra:fail']
fn['fail'] = unload + ['say [Airbase] PROBLEM: the airbase structure could not be placed (terrain is done). Run /function terra:start again or tell the admin.',
                       'scoreboard objectives remove terra_run']
pparts = [plants[i:i + per] for i in range(0, len(plants), per)]
fn['post'] = post + ['schedule function terra:%s 3t replace' % ('v0' if pparts else 'fin')]
for i, p in enumerate(pparts):                        # each plant part runs once per world (marker in command storage)
    fn['v%d' % i] = ['schedule function terra:%s 3t replace' % ('v%d' % (i + 1) if i + 1 < len(pparts) else 'fin'),
                     'execute if data storage terra:airbase {plants%d:"%s"} run return 0' % (i, VER)] + p + ['data modify storage terra:airbase plants%d set value "%s"' % (i, VER)]
nchk = len(probes) + len(TORCH)
fn['fin'] = ['scoreboard players set ok terra 0'] + \
            ['execute if block %d %d %d %s run scoreboard players add ok terra 1' % (*p_, n_) for p_, n_ in probes] + \
            ['execute if block %d %d %d torchmaster:megatorch run scoreboard players add ok terra 1' % q for q in TORCH] + unload + [
    'execute if score ok terra matches %d run data modify storage terra:airbase done set value "%s"' % (nchk, VER),
    'execute if score ok terra matches %d run say [Airbase] Done. Self-check passed: %d of %d airbase blocks and %d of %d megatorches are in place.' % (nchk, len(probes), len(probes), len(TORCH), len(TORCH)),
    'execute unless score ok terra matches %d run say [Airbase] PROBLEM: self-check failed (expected %d, see: /scoreboard players get ok terra). Tell the admin.' % (nchk, nchk),
    'execute if score ok terra matches %d run tellraw @a {"text":"[Airbase] Done.","color":"green"}' % nchk,
    'execute if score ok terra matches %d run scoreboard objectives remove terra' % nchk,
    'scoreboard objectives remove terra_run']
ncmd = sum(len(v) for v in fn.values())
assert max(len(v) for v in fn.values()) < 60000
os.makedirs(args.out, exist_ok=True)
zp = os.path.join(args.out, 'airbase_terrain.zip')
z_ = zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED)
tagj = lambda v: json.dumps({'values': [{'id': k_, 'required': False} for k_ in v]})
def w(nm, data):
    zi = zipfile.ZipInfo(nm, (2026, 12, 24, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o644 << 16; z_.writestr(zi, data)
w('pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'Airbase in natural terrain with a hill road (%s)' % VER}}))
for nm, v in (('old', old), ('wet', tag_wet), ('lplant', tag_lplant), ('wplant', tag_wplant), ('junk', junk_ids)): w('data/terra/tags/block/%s.json' % nm, tagj(v))
ns, nm = tpl['id'].split(':')
w('data/%s/structure/%s.nbt' % (ns, nm), open(tpl['file'], 'rb').read())
for k_, v in fn.items(): w('data/terra/function/%s.mcfunction' % k_, '\n'.join(v) + '\n')
z_.close()
np.savez(os.path.join(args.out, 'plan2.npz'), H=H, edit=edit, F=F, dr=dr, box=box, RH=RH, N0=N0, freeze=freeze, CEIL=CEILg, sr=sr)
json.dump({'template': {k_: tpl[k_] for k_ in ('id', 'pos', 'rotation', 'forceload', 'file')}, 'megatorches': [[int(v) for v in q] for q in TORCH],
           'route': {'P': [list(map(float, q)) for q in P], 'profile': PROFILE, 'source': route_src, 'length': round(float(L), 1)},
           'probes': [[int(p_[0]), int(p_[1]), int(p_[2]), n_] for p_, n_ in probes], 'lamps': [[int(v) for v in q[:3]] for q in lamps if q[3] == 'minecraft:lantern'], 'version': VER},
          open(args.placement, 'w'), indent=1)

# ------------------------------------------------------------------ numbers for the report
HH = np.where(F, PY, H)
dz_ = np.abs(np.diff(HH, axis=0)); dx_ = np.abs(np.diff(HH, axis=1))
ez_ = edit[1:] & edit[:-1]; ex_ = edit[:, 1:] & edit[:, :-1]
st3 = int((dz_[ez_] > 3).sum() + (dx_[ex_] > 3).sum()); stmax = int(max(dz_[ez_].max(), dx_[ex_].max()))
# rim: edited column against a neighbour that is not edited (its natural ground)
rim = []
for ax, sgn in ((0, 1), (0, -1), (1, 1), (1, -1)):
    nbH = np.roll(N0, sgn, ax); nbE = np.roll(edit, sgn, ax)
    ok = np.ones((NZ, NX), bool)
    if ax == 0: ok[0 if sgn > 0 else -1] = False
    else: ok[:, 0 if sgn > 0 else -1] = False
    m_ = edit & ~nbE & ok & ~F
    rim.append(np.abs(HH - nbH)[m_])
rim = np.concatenate(rim)
REPORT.update(version=VER, commands=ncmd, functions=len(fn), parts=len(parts), plant_parts=len(pparts), largest_function=max(len(v) for v in fn.values()),
              fill_commands=stat, forceload_boxes=len(FL), chunks_waited=len(chunks), trees=t1 + t2, grass_patches=g1, sea_plants=g2,
              steps_over_3_inside=st3, step_max_inside=stmax, rim={'pairs': int(len(rim)), 'max': int(rim.max()), 'mean': round(float(rim.mean()), 2),
              'over3': int((rim > 3).sum())}, y_range=[ylo, yhi], changed_cells=int(ch.sum()), road={'length': round(float(L), 1), 'climb': round(float(prof[-1] - prof[0]), 1),
              'source': route_src}, template=place_cmd, megatorches=len(TORCH), lamps=len(lamps) // 3)
json.dump(REPORT, open(os.path.join(args.out, 'gen_report.json'), 'w'), indent=1, default=str)
say('fill commands by step:', stat)
say('commands %d in %d functions (%d terrain parts, %d plant parts), largest function %d; forceload boxes %d, chunks waited for %d' % (ncmd, len(fn), len(parts), len(pparts), max(len(v) for v in fn.values()), len(FL), len(chunks)))
say('steps over 3 blocks between edited columns: %d (max %d); rim against untouched ground: max %d, mean %.2f, over 3: %d of %d' % (st3, stmax, rim.max(), rim.mean(), (rim > 3).sum(), len(rim)))
say('wrote', zp, os.path.getsize(zp), 'bytes, version', VER)
