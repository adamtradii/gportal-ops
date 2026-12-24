#!/usr/bin/env python3
"""Airbase in natural terrain + the yard road -> datapack airbase_terrain.zip (one command: /function terra:start).

Inputs (defaults = the scratchpad of the airbase job, every path can be overridden):
  --wide PREFIX      dense block array of the world copy (PREFIX.npz 'W'[y 0..191, z-4512, x+1440] + PREFIX.pkl (names, block entities))
  --sch DIR          A.npy / P.pkl of the schematic (array [y, z, x] of palette indexes, -1 = no block)
  --entities DIR     entity region files of the same copy (freeze zones round parked things are derived from them)
  --protected FILE   boxes the site audit found (json list of x0,y0,z0,x1,y1,z1,what,kind); entity boxes in it are ignored (see --entities)
  --tunnels FILE     the tunnel map (boxes of the owner's bored tunnels); only used for a hard assert
  --route FILE       routes.json of the road helper; option --route-name (default "yard") must hold "cells": [[x, z, y, block, kind], ...]
                     kind = full | slab_bottom | slab_top | shoulder | lamp.  No file = no road.
  --template FILE    optional json with a "template" entry {id, pos, rotation, forceload, file}: replaces the built-in template step
Outputs in --out: airbase_terrain.zip, plan2.npz, placement.json, gen_report.json

Rules built in (protection by construction):
  * the pack edits only columns of the old cleared slab ("box": x -1162..-938, z 4570..5104) plus the listed road cells in the yard strip
    x -1168..-1163; hard asserts: nothing at x <= -1169, nothing in the pad box, nothing within 8 blocks of a tunnel box
  * every fill is `replace #terra:<tag>`; the tags are explicit lists of natural blocks that are present in the cells the pack changes
  * the only non-natural blocks removed: pieces of the buried world-generated farm-hut ruin that stick into the airbase (exact cells, explicit
    ids) and world-generated pumpkin lanterns that would stick out of the new surface (exact cells)
  * anything else that is not natural is "protected": a column is edited only if its lowest changed block stays at least 4 above every
    protected block, audit box or parked entity within the margin (8 for machines / block entities / entities / audit boxes, 4 for vanilla
    built blocks); otherwise the column keeps its existing surface (a freeze zone). Road cells are the one exception (owner: "Road to my yard").
  * the result is simulated before anything is written: no water next to air, no sand or gravel without support, no plant losing its
    footing, nothing outside the mask touched by a neighbour update; a column that would break one of these at the rim is left alone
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
ap.add_argument('--tunnels', default=S + 'tunnels/tunnels.json')
ap.add_argument('--route', default=S + 'road/routes.json')
ap.add_argument('--route-name', default='auto', help='option of the route file; auto = "combined" when it exists, else "yard"')
ap.add_argument('--no-road', action='store_true', help='build without the road even if the route file exists')
ap.add_argument('--template', default=S + 'template/final/placement.json',
                help='json of the pre-rotated structure (id, pos, rotation, forceload, file, proof); "none" = the built-in fallback')
ap.add_argument('--removed-entities', default='offroad:borehead_contraption_entity',
                help='entity ids (comma separated) that are removed before the run (the owner kills the floating wheels first): no freeze zone')
ap.add_argument('--yard-strip-ok', default='true', help='road cells at x -1168..-1163 (the yard strip) are allowed (owner: "Road to my yard")')
ap.add_argument('--out', default=S + 'terra')
ap.add_argument('--debug', action='store_true')
args = ap.parse_args()
REPORT = {}
def say(*a):
    print(*a); sys.stdout.flush()

# ------------------------------------------------------------------ geometry
AX, AZ = -1440, 4512                                  # origin of the world array
GX, GX1, GZ, GZ1 = -1232, -938, 4570, 5104            # plan grid (plan2.npz is indexed [z-GZ, x-GX]); other helpers read it: do not change
BX = -1162                                            # west edge of the old cleared slab ("box")
VX0, VX1, VZ0, VZ1 = GX, -929, 4554, 5119             # work volume: the plan grid plus the margin the world array has
NX, NZ = GX1 - GX + 1, GZ1 - GZ + 1
STRIP_X0, STRIP_X1 = -1168, -1163                     # the owner's levelled yard strip between the slab and the pad
PAD_BOX = (-1196, -1169, 4843, 4874)                  # x0, x1, z0, z1: iron pad with the pumpjack (never touched, any y)
SEA = 62

W = np.load(args.wide + '.npz')['W']; names, BE = pickle.load(open(args.wide + '.pkl', 'rb'))
V = np.ascontiguousarray(W[:, VZ0 - AZ:VZ1 - AZ + 1, VX0 - AX:VX1 - AX + 1]).astype(np.int16); del W
WY, VZn, VXn = V.shape
pz, px = slice(GZ - VZ0, GZ1 - VZ0 + 1), slice(GX - VX0, GX1 - VX0 + 1)   # the plan grid inside the work volume
OZ, OX = GZ - VZ0, GX - VX0
nid = {n: i for i, n in enumerate(names)}
def lut(pred): return np.array([bool(pred(n)) for n in names])
def mc(s): return {'minecraft:' + k for k in s.split()}

# ------------------------------------------------------------------ block classes (explicit lists; the only pattern is "<anything>_ore")
GROUND = mc('stone granite diorite andesite deepslate tuff calcite dripstone_block dirt coarse_dirt rooted_dirt grass_block gravel sand '
            'sandstone clay') | {'create:limestone', 'create:veridium', 'create:asurine', 'create:scoria', 'create:ochrum', 'create:crimsite',
            'tfmg:galena', 'tfmg:fireclay', 'tfmg:lignite', 'tfmg:bauxite', 'mekanism:block_salt', 'create_new_age:magnetite_block'}
def is_ground(n): return n in GROUND or n.endswith('_ore')
AIRS = mc('air cave_air')
FLUID = mc('water bubble_column')
WPLANT = mc('kelp kelp_plant seagrass tall_seagrass') | {'garnished:vermilion_kelp', 'garnished:vermilion_kelp_plant', 'garnished:voltaic_sea_grass'}
LPLANT = mc('short_grass fern tall_grass large_fern dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip pink_tulip '
            'oxeye_daisy cornflower lily_of_the_valley sunflower lilac rose_bush peony dead_bush brown_mushroom red_mushroom sweet_berry_bush '
            'moss_carpet') | {'biomesoplenty:barley', 'biomesoplenty:toadstool', 'biomesoplenty:sprout'}
LICHEN = mc('glow_lichen')                            # hangs on side faces; may hold water
SOLIDPLANT = mc('pumpkin')                            # natural patch pumpkins (pumpkin patch biome), many buried in the slab
def is_open(n): return n in AIRS or n in FLUID or n in WPLANT or n in LPLANT or n in LICHEN
def is_natural(n): return is_ground(n) or is_open(n) or n in SOLIDPLANT
# world-generated things that are neither replaced nor a reason to freeze a column
IGNORE = mc('lava obsidian magma_block smooth_basalt raw_copper_block raw_iron_block amethyst_block budding_amethyst amethyst_cluster '
            'large_amethyst_bud medium_amethyst_bud small_amethyst_bud spawner carved_pumpkin jack_o_lantern bedrock') | {'cgs:guano_block'}
# natural vegetation that the pack never replaces (none of it stands inside the box) and that is no reason to freeze a column either
NATVEG = mc('vine sugar_cane bamboo cactus lily_pad azalea flowering_azalea') | {'biomesoplenty:reed', 'biomesoplenty:yellow_maple_leaf_pile',
            'biomesoplenty:orange_maple_leaf_pile', 'biomesoplenty:red_maple_leaf_pile', 'farmersdelight:wild_onions', 'farmersdelight:wild_cabbages',
            'farmersdelight:wild_beetroots', 'farmersdelight:wild_carrots', 'farmersdelight:wild_potatoes', 'farmersdelight:wild_tomatoes',
            'farmersdelight:wild_rice', 'farmersdelight:sandy_shrub'}
def is_tree(n): return (n.endswith('_leaves') or n.endswith('_log')) and 'stripped' not in n
def is_ignore(n): return n in IGNORE or n in NATVEG or is_tree(n) or n.startswith('lootr:') or n.startswith('molten_vents:')
# the buried world-generated farm-hut ruin inside the old slab (identical block for block in terrain regenerated from the seed)
RUIN_IDS = mc('spruce_stairs spruce_trapdoor spruce_slab spruce_fence_gate oak_planks oak_fence dark_oak_fence mossy_cobblestone '
              'mossy_cobblestone_slab mossy_stone_bricks mossy_stone_brick_stairs farmland coarse_dirt attached_pumpkin_stem pumpkin_stem '
              'smoker') | {'farmersdelight:carrot_crate', 'farmersdelight:cabbage_crate', 'farmersdelight:straw_bale', 'farmersdelight:cutting_board'}
RUIN_SEED = (-1114, 70, 4889)                         # a block of the ruin (dark oak fence); the ruin's box is measured from the copy
LANTERNS = mc('carved_pumpkin jack_o_lantern')        # world-generated with the pumpkin patches
GRAVITY = mc('sand gravel red_sand')

L_ground, L_open, L_nat, L_ign = lut(is_ground), lut(is_open), lut(is_natural), lut(is_ignore)
L_air = lut(lambda n: n in AIRS); L_fluid = lut(lambda n: n in FLUID); L_wet = lut(lambda n: n in FLUID or n in WPLANT)
L_wplant, L_lplant, L_lichen = lut(lambda n: n in WPLANT), lut(lambda n: n in LPLANT), lut(lambda n: n in LICHEN)
L_grav = lut(lambda n: n in GRAVITY); L_vanilla = lut(lambda n: n.startswith('minecraft:'))
# "ground" for the question "where is the surface": the same notion the verify suite uses
SURF_EXTRA = mc('podzol mycelium mud red_sand red_sandstone basalt snow_block packed_ice ice terracotta obsidian magma_block smooth_basalt '
                'raw_copper_block raw_iron_block bedrock moss_block') | {'molten_vents:dormant_molten_crimsite', 'molten_vents:dormant_molten_scoria',
                'molten_vents:dormant_molten_veridium'}
L_surf = lut(lambda n: is_ground(n) or n in SURF_EXTRA)

def topmost(mask3):                                   # highest y where mask3 is true, -1 if none
    t = mask3.shape[0] - 1 - np.argmax(mask3[::-1], 0)
    return np.where(mask3.any(0), t, -1)
def dist(m, mx):                                      # chamfer distance to the mask, capped at mx steps
    d = np.where(m, 0., 1e6)
    for _ in range(mx):
        p = np.pad(d, 1, constant_values=1e6)
        d = np.minimum(d, np.minimum.reduce([p[:-2, 1:-1] + 1, p[2:, 1:-1] + 1, p[1:-1, :-2] + 1, p[1:-1, 2:] + 1,
                                             p[:-2, :-2] + 1.414, p[2:, 2:] + 1.414, p[:-2, 2:] + 1.414, p[2:, :-2] + 1.414]))
    return d
def shift2(a, dz_, dx_, fill):                        # a[z + dz_, x + dx_] with `fill` outside
    out = np.full(a.shape, fill, a.dtype)
    zs = slice(max(0, -dz_), a.shape[0] - max(0, dz_)); zt = slice(max(0, dz_), a.shape[0] - max(0, -dz_))
    xs = slice(max(0, -dx_), a.shape[1] - max(0, dx_)); xt = slice(max(0, dx_), a.shape[1] - max(0, -dx_))
    out[zs, xs] = a[zt, xt]
    return out
def maxfilt(a, r, fill=-999):                         # square (Chebyshev) max filter, radius r
    out = a.copy()
    for ax in (0, 1):
        src = out.copy()
        for k in range(1, r + 1):
            for sgn in (-1, 1):
                out = np.maximum(out, shift2(src, sgn * k if ax == 0 else 0, sgn * k if ax == 1 else 0, fill))
    return out
def minfilt(a, r): return -maxfilt(-a, r, fill=-10 ** 6)
ss = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))
z, x = np.mgrid[GZ:GZ1 + 1, GX:GX1 + 1].astype(float)                      # plan grid coordinates
zi, xi = np.mgrid[GZ:GZ1 + 1, GX:GX1 + 1]
def noise(sc, seed):
    r = np.random.default_rng(seed); u, v = (z - GZ) / sc, (x - GX) / sc
    g = r.uniform(-1, 1, (int(NZ / sc) + 3, int(NX / sc) + 3)); i, j = u.astype(int), v.astype(int)
    f = lambda t: t * t * t * (t * (6 * t - 15) + 10); a, b = f(u - i), f(v - j)
    return (g[i, j] * (1 - b) + g[i, j + 1] * b) * (1 - a) + (g[i + 1, j] * (1 - b) + g[i + 1, j + 1] * b) * a

Nw = topmost(L_surf[V]).astype(int)                   # natural ground top of every column of the work volume
N0 = Nw[pz, px]
box = (xi >= BX)
Vg = V[:, pz, px]                                     # the plan grid part of the volume [y, z, x] (a view)

# ------------------------------------------------------------------ airbase template (design fixed: corner, rotation, ground level)
XE, PY, ZN = -969, 69, 4600                           # schematic (sx, sy, sz) -> world (XE - sz, PY + sy, ZN + sx)
A3 = np.load(os.path.join(args.sch, 'A.npy')); SP = pickle.load(open(os.path.join(args.sch, 'P.pkl'), 'rb'))
M = (A3 >= 0).any(0).T[:, ::-1]
F = np.zeros((NZ, NX), bool); F[ZN - GZ:ZN - GZ + A3.shape[2], XE - (A3.shape[1] - 1) - GX:XE + 1 - GX] = M
assert (A3[0] >= 0).T[:, ::-1].sum() == M.sum(), 'the ground layer of the schematic does not cover its whole footprint'
WE = XE - (A3.shape[1] - 1)                           # west fence x (-1132)
D = dist(F, 80)
tpl = {'id': 'terra:military_airbase', 'pos': [XE, PY, ZN], 'rotation': 'clockwise_90', 'file': args.schematic,
       'forceload': [[XE, ZN, XE + A3.shape[2], ZN + A3.shape[1]]],        # /place template checks the UNROTATED box from the corner
       'source': 'built-in baseline: the original structure with clockwise_90; the unrotated check box is force-loaded as well'}
if args.template and args.template != 'none' and os.path.exists(args.template):
    t_in = json.load(open(args.template)); t_in = t_in.get('template', t_in)
    assert isinstance(t_in, dict) and all(k in t_in for k in ('id', 'pos', 'rotation', 'forceload', 'file')), 'template entry incomplete: ' + args.template
    assert t_in.get('proof') == 'IDENTICAL', ('the template file is not proven identical to the original', t_in.get('proof'))
    tpl.update({k: t_in[k] for k in ('id', 'pos', 'rotation', 'forceload', 'file')})
    tpl['source'] = '%s (proof %s, sha256 %s)' % (args.template, t_in.get('proof'), t_in.get('sha256'))
    if t_in.get('sha256'): assert hashlib.sha256(open(tpl['file'], 'rb').read()).hexdigest() == t_in['sha256'], 'structure file does not match its sha256'
    if t_in.get('covers'):                              # the box it fills must be the airbase of the fixed design
        cv = t_in['covers']; assert cv['x'] == [WE, XE] and cv['z'] == [ZN, ZN + A3.shape[2] - 1] and cv['y'][0] == PY, ('template covers another box', cv)
say('template step:', {k: tpl[k] for k in ('id', 'pos', 'rotation', 'forceload')}, '| source:', tpl['source'])
# megatorches (layout fixed by the lead): row A at schematic z 59, row B at schematic z 158, 56 apart, symmetric about the runway midpoint
MT = [(q, 59) for q in (32, 88, 144, 200, 256, 312, 368, 424)] + [(q, 158) for q in (144, 200, 256, 312)]
_g = SP.index('minecraft:grass_block')
for q, w in MT: assert A3[0, w, q] == _g and (A3[1:, w, q] < 0).all(), ('megatorch not on free grass', q, w)
TORCH = [(XE - w, PY + 1, ZN + q) for q, w in MT]
assert sorted(TORCH) == sorted([(-1028, 70, 4632 + 56 * k) for k in range(8)] + [(-1127, 70, zq) for zq in (4744, 4800, 4856, 4912)])
TORCH_STATE = 'torchmaster:megatorch[waterlogged=false]'        # the block's default state is waterlogged=true

# ------------------------------------------------------------------ the yard road: explicit cells from the road helper
ROAD = []                                             # (x, y, z, block, kind)
route_src = 'none (no road)'; route_meta = {}
if not args.no_road and args.route and os.path.exists(args.route):
    r_ = json.load(open(args.route)); opts_ = r_.get('options') or {}
    if args.route_name == 'auto': args.route_name = 'combined' if (opts_.get('combined') or {}).get('cells') else 'yard'
    opt = opts_.get(args.route_name)
    assert opt and opt.get('cells'), 'no option "%s" with cells in %s' % (args.route_name, args.route)
    for c in opt['cells']:
        cx_, cz_, cy_, blk, kind = int(c[0]), int(c[1]), int(c[2]), str(c[3]), str(c[4])
        assert kind in ('full', 'slab_bottom', 'slab_top', 'shoulder', 'lamp'), c
        assert re.fullmatch(r'[a-z0-9_]+:[a-z0-9_/]+(\[[a-z0-9_=,]+\])?', blk), ('odd block id', c)
        ROAD.append((cx_, cy_, cz_, blk, kind))
    assert len({(c[0], c[1], c[2]) for c in ROAD}) == len(ROAD), 'a road cell is listed twice'
    route_src = '%s option "%s"' % (args.route, args.route_name)
    route_meta = {k: opt.get(k) for k in ('P', 'profile', 'width', 'length', 'height_change', 'max_step', 'lamp_posts', 'support_needed', 'keep_clear',
                                          'blocks_to_remove_first', 'apron', 'slope_room', 'door_rows', 'version') if k in opt}
    for k in ('version', 'door_rows'):                # the file may carry them at the top level as well
        if k not in route_meta and k in r_: route_meta[k] = r_[k]
    route_meta['option'] = args.route_name
    route_meta['file_sha256'] = hashlib.sha256(open(args.route, 'rb').read()).hexdigest()
    import shutil
    if os.path.abspath(args.route) != os.path.abspath(os.path.join(args.out, 'routes.json')): shutil.copyfile(args.route, os.path.join(args.out, 'routes.json'))
strip_ok = str(args.yard_strip_ok).lower() in ('1', 'true', 'yes')
roadcol = np.zeros((NZ, NX), bool); roadtop = np.full((NZ, NX), -999); roadbot = np.full((NZ, NX), 999)
roadsurf = np.full((NZ, NX), np.nan); lampcol = np.zeros((NZ, NX), bool)
for (cx_, cy_, cz_, blk, kind) in ROAD:
    assert GX <= cx_ <= GX1 and GZ <= cz_ <= GZ1, ('road cell outside the plan grid', cx_, cz_)
    assert cx_ >= STRIP_X0, ('road cell west of the yard strip (x <= -1169 is never touched)', cx_, cy_, cz_)
    assert cx_ >= BX or strip_ok, ('road cell in the yard strip but the strip is not approved', cx_, cz_)
    r, c = cz_ - GZ, cx_ - GX
    roadcol[r, c] = True; roadtop[r, c] = max(roadtop[r, c], cy_); roadbot[r, c] = min(roadbot[r, c], cy_)
    if kind == 'lamp': lampcol[r, c] = True
for (cx_, cy_, cz_, blk, kind) in ROAD:               # surface height of the drive cells (the lowest cell of a lamp column is its base)
    r, c = cz_ - GZ, cx_ - GX
    if kind != 'lamp': roadsurf[r, c] = cy_ + (0.5 if 'slab' in blk and 'type=bottom' in blk else 1.0)
roadfix = np.where(lampcol, roadbot, roadtop)         # block y of a road column's surface block (a lamp post: its base)
roadlow = roadfix.copy()                              # ground level beside it that does not bury it: a bottom slab sits half a block lower
for (cx_, cy_, cz_, blk, kind) in ROAD:
    if kind != 'lamp' and 'slab' in blk and 'type=bottom' in blk: roadlow[cz_ - GZ, cx_ - GX] = cy_ - 1
KEEP_CLEAR = [tuple(int(v) for v in q) for q in (route_meta.get('keep_clear') or [])]      # boxes x0, y0, z0, x1, y1, z1 that must be air
REMOVE_FIRST = [(int(q[0]), int(q[1]), int(q[2]), str(q[3])) for q in (route_meta.get('blocks_to_remove_first') or [])]
SUPPORT = set()                                       # (x, y, z) that must be made solid under a road cell (listed by the road helper)
for q in route_meta.get('support_needed') or []:
    for yy_ in range(int(q[2]), int(q[3]) + 1): SUPPORT.add((int(q[0]), yy_, int(q[1])))
say('road: %s, %d cells in %d columns (%d in the yard strip)' % (route_src, len(ROAD), int(roadcol.sum()), int((roadcol & ~box).sum())))

# ------------------------------------------------------------------ what must never be touched: CEIL map over the work volume
NATw = L_nat[V]; IGNw = L_ign[V]
ruin_ids = lut(lambda n: n in RUIN_IDS)
rz, rx, ry = RUIN_SEED[2] - VZ0, RUIN_SEED[0] - VX0, RUIN_SEED[1]
rm = ruin_ids[V[40:90, rz - 40:rz + 41, rx - 40:rx + 41]]
assert rm[ry - 40, 40, 40], ('the ruin seed block is not a ruin block', names[V[ry, rz, rx]])
seen = np.zeros_like(rm); seen[ry - 40, 40, 40] = True
while True:                                           # grow over ruin cells within 3 blocks of each other
    g = seen.copy()
    for ax in range(3):
        src = g.copy()
        for k in (1, 2, 3):
            for sgn in (-1, 1): g |= np.roll(src, sgn * k, ax)
    g &= rm
    if (g == seen).all(): break
    seen = g
yy, zz, xx = np.nonzero(seen)
ruin_box = (int(xx.min()) + RUIN_SEED[0] - 40, int(yy.min()) + 40, int(zz.min()) + RUIN_SEED[2] - 40,
            int(xx.max()) + RUIN_SEED[0] - 40, int(yy.max()) + 40, int(zz.max()) + RUIN_SEED[2] - 40)
assert ruin_box[0] >= BX + 20 and ruin_box[3] - ruin_box[0] < 60 and ruin_box[5] - ruin_box[2] < 60 and 60 <= ruin_box[1] and ruin_box[4] <= 75, ('ruin box implausible', ruin_box)
say('farm-hut ruin box (measured from the copy): x %d..%d, y %d..%d, z %d..%d, %d cells' % (ruin_box[0], ruin_box[3], ruin_box[1], ruin_box[4], ruin_box[2], ruin_box[5], int(seen.sum())))
RUINw = np.zeros(V.shape, bool)
RUINw[ruin_box[1]:ruin_box[4] + 1, ruin_box[2] - VZ0:ruin_box[5] - VZ0 + 1, ruin_box[0] - VX0:ruin_box[3] - VX0 + 1] = True
RUINw &= ruin_ids[V]
# create:cut_* stone beside a molten vent is part of the vent (world-generated)
vent = lut(lambda n: n.startswith('molten_vents:'))[V]; cut = lut(lambda n: n.startswith('create:cut_'))[V]
if vent.any():
    near_vent = np.zeros(V.shape, bool)
    for a, b, c in zip(*np.nonzero(vent)): near_vent[:a + 6, max(0, b - 7):b + 8, max(0, c - 7):c + 8] = True     # the pipe below and its collar
    IGNw |= cut & near_vent
    del near_vent
del vent, cut
built = ~NATw & ~IGNw & ~RUINw
bv = built & L_vanilla[V]; bm = built & ~L_vanilla[V]
top_bv = topmost(bv).astype(int); top_bm = topmost(bm).astype(int)
top_bv[top_bv < 0] = -999; top_bm[top_bm < 0] = -999
be_top = np.full(Nw.shape, -999)
be_skip = lambda i: i.startswith('lootr:') or i == 'minecraft:mob_spawner'
for e in BE:
    i_, ex_, ey_, ez_ = e[0], e[1], e[2], e[3]
    if be_skip(i_) or not (VX0 <= ex_ <= VX1 and VZ0 <= ez_ <= VZ1) or not (0 <= ey_ < WY): continue
    if RUINw[ey_, ez_ - VZ0, ex_ - VX0] or IGNw[ey_, ez_ - VZ0, ex_ - VX0]: continue
    be_top[ez_ - VZ0, ex_ - VX0] = max(be_top[ez_ - VZ0, ex_ - VX0], ey_)
CEIL_P = {'machine or block entity (margin 8)': maxfilt(np.maximum(top_bm, be_top), 8), 'vanilla built block (margin 4)': maxfilt(top_bv, 4)}
# audit boxes (entity boxes come from the entity files instead, so they disappear when the things are gone)
prot_boxes = []
if args.protected and os.path.exists(args.protected):
    for b in json.load(open(args.protected)):
        if '(entity)' in b.get('what', ''): continue
        prot_boxes.append((b['x0'], b['y0'], b['z0'], b['x1'], b['y1'], b['z1'], b.get('what', '')))
else: say('WARNING: no audit list at', args.protected)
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
removed_ids = {q for q in args.removed_entities.split(',') if q}
ents = read_entities(args.entities); pockets = []; ent_boxes = {}; removed_seen = {}
if ents is None: say('WARNING: no entity files at', args.entities, '- entity freeze zones NOT derived')
for e in ents or []:
    i_ = e.get('id', ''); ex_, ey_, ez_ = (int(np.floor(v)) for v in e['Pos'])
    if not (VX0 <= ex_ <= VX1 and VZ0 <= ez_ <= VZ1): continue
    if i_ in removed_ids:
        removed_seen[i_] = removed_seen.get(i_, 0) + 1; continue
    if i_.startswith('lootr:'):
        if PLACED.search(i_): pockets.append((ex_, ey_, ez_, i_))
        continue
    pad = 4 if PLACED.search(i_) else (1 if e.get('CustomName') else None)
    if pad is None: continue
    prot_boxes.append((ex_ - pad, ey_ - pad, ez_ - pad, ex_ + pad, ey_ + pad, ez_ + pad, i_ + (' ' + str(e['CustomName']) if e.get('CustomName') else '')))
    b = ent_boxes.get(i_)
    ent_boxes[i_] = (min(ex_, b[0]) if b else ex_, min(ez_, b[1]) if b else ez_, max(ex_, b[2]) if b else ex_, max(ez_, b[3]) if b else ez_, (b[4] if b else 0) + 1)
ck = 'audit box or parked entity (margin 8)'
CEIL_P[ck] = np.full(Nw.shape, -999)
for (x0, y0, z0, x1, y1, z1, what) in prot_boxes:
    a0, a1 = max(0, z0 - 8 - VZ0), min(VZn, z1 + 8 - VZ0 + 1); b0, b1 = max(0, x0 - 8 - VX0), min(VXn, x1 + 8 - VX0 + 1)
    if a0 < a1 and b0 < b1: CEIL_P[ck][a0:a1, b0:b1] = np.maximum(CEIL_P[ck][a0:a1, b0:b1], y1)
CEIL = np.maximum.reduce(list(CEIL_P.values()))
CEILg = CEIL[pz, px]
REPORT['entity_zones'] = {k: {'x': [v[0], v[2]], 'z': [v[1], v[3]], 'count': v[4]} for k, v in ent_boxes.items()}
REPORT['entities_assumed_removed'] = removed_seen
say('parked / placed entities that make freeze zones:', REPORT['entity_zones'])
say('entities in the copy that are assumed REMOVED before the run (no freeze zone):', removed_seen)
say('loot frames kept in an untouched pocket:', pockets)

# freeze zones: something protected within the margin whose top is at y 40 or higher (deep world-generated camps below y 40 are covered by
# the vertical clearance rule further down)
frozen0 = box & (CEILg >= 40)
if (frozen0 & F).any():
    zz, xx = np.nonzero(frozen0 & F)
    say('STOP: a freeze zone collides with the airbase footprint: %d columns, x %d..%d, z %d..%d' % (len(zz), xx.min() + GX, xx.max() + GX, zz.min() + GZ, zz.max() + GZ))
    sys.exit(4)
fz = {}
for k_, v_ in CEIL_P.items():
    m_ = frozen0 & (v_[pz, px] >= 40)
    if m_.any():
        zz, xx = np.nonzero(m_); fz[k_] = {'columns': int(m_.sum()), 'x': [int(xx.min() + GX), int(xx.max() + GX)], 'z': [int(zz.min() + GZ), int(zz.max() + GZ)]}
# which protected ids make them (blocks within 8 of a frozen column, y >= 40)
nearf = maxfilt(np.where(frozen0, 1, -999), 8)
nearw = np.zeros(Nw.shape, bool); nearw[pz, px] = nearf > 0
ids_ = {}
for i in np.unique(V[40:][built[40:] & nearw[None]]): ids_[names[i]] = int(((V[40:] == i) & built[40:] & nearw[None]).sum())
REPORT['freeze'] = {'columns_in_box': int(frozen0.sum()), 'by_rule': fz, 'protected_ids_within_8': dict(sorted(ids_.items(), key=lambda q: -q[1])[:25])}
say('freeze zones inside the box: %d columns' % int(frozen0.sum()), fz)
say('   protected blocks within 8 of them (y >= 40):', REPORT['freeze']['protected_ids_within_8'])

# ------------------------------------------------------------------ planned surface H (the lead's terrain model; boundary made general)
def surface(can):
    """can = slab columns that get new terrain. Everything else is fixed: untouched ground, freeze zones, road columns (at the road's height)."""
    # heights of the fixed columns, on the work volume grid; narrow pits (a natural cave mouth sits right at the slab's west edge) are closed
    # so that the new land does not funnel into them
    # verge: slab columns touching a road column take the road's own ground level (flush with the kerb, never above it); where the
    # untouched ground beside such a column lies 1 or 2 lower (the owner's yard), the verge steps down to it
    vmin = np.full((NZ, NX), 10 ** 6)
    for dz_ in (-1, 0, 1):
        for dx_ in (-1, 0, 1): vmin = np.minimum(vmin, shift2(np.where(roadcol, roadlow, 10 ** 6), dz_, dx_, 10 ** 6))
    verge = can & ~F & (vmin < 10 ** 5)
    Hv = vmin.copy()
    untouched = ~box & ~roadcol
    for dz_, dx_ in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        nbh = shift2(np.where(untouched, N0, 10 ** 6), dz_, dx_, 10 ** 6)
        Hv = np.where(verge & (nbh < Hv) & (nbh >= Hv - 2), nbh, Hv)
    can = can & ~verge
    canw = np.zeros(Nw.shape, bool); canw[pz, px] = can
    dil = maxfilt(np.where(canw, -10 ** 6, Nw), 3, fill=-10 ** 6)             # closing over the fixed columns only (the slab does not count)
    Nc = minfilt(np.where(dil > -10 ** 5, dil, 10 ** 6), 3)
    fixedH = np.where(canw, 0, np.maximum(Nc, Nw)).astype(float)
    fixedH[pz, px] = np.where(roadcol, roadfix, np.where(verge, Hv, fixedH[pz, px]))
    pad = np.pad(canw, 1, constant_values=False)
    bnd = ~canw & (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:])       # fixed columns that touch new terrain
    bz, bx = np.nonzero(bnd)
    def h_at(r, c):                                   # median of 5 along both axes: smooths one-block spikes of the edge
        a = fixedH[max(0, r - 2):r + 3, c][~canw[max(0, r - 2):r + 3, c]]; b = fixedH[r, max(0, c - 2):c + 3][~canw[r, max(0, c - 2):c + 3]]
        return float(np.median(np.r_[a, b]))
    E = np.zeros((NZ, NX)); den = E.copy(); dl = E + 1e9; ds = E + 1e9
    for r, c in zip(bz.tolist(), bx.tolist()):
        on_road = 0 <= r - OZ < NZ and 0 <= c - OX < NX and (roadcol[r - OZ, c - OX] or verge[r - OZ, c - OX])
        h = fixedH[r, c] if on_road else h_at(r, c)
        d2 = (z - (r + VZ0)) ** 2 + (x - (c + VX0)) ** 2 + .5
        w = d2 ** -2; E += w * h; den += w
        if h < 61: ds = np.minimum(ds, d2)
        else: dl = np.minimum(dl, d2)
    E /= den; ds, dl = np.sqrt(ds), np.sqrt(dl)
    nn = noise(60, 11) * 8 + noise(26, 1) * 5 + noise(11, 2) * 2
    wing = np.minimum(np.minimum(z - 4672 + (x + 1162) * .22, 5084 - z + (x + 1162) * .1), -1055 - x)   # land north and south of the hangars
    coast = np.maximum(np.maximum(17 + nn - D, np.minimum(wing, 40) + nn * 1.2), (ds - dl * 1.25) * .6 - 60 * (dl > 70))
    hill = PY + .6 + 2.4 * noise(52, 3) + 1.4 * noise(24, 4) + 3.2 * np.clip(noise(40, 6), 0, 1)
    land = 62.4 + (np.maximum(hill, 66) - 62.4) * ss(coast / 20)
    bed = 61.6 + np.maximum(coast, -60) * .6 + 1.2 * noise(12, 6)
    T = np.where(coast > 0, land, np.maximum(bed, 47))
    de = (dist(~can, 80) - 1).clip(0)                 # 0 in the columns next to fixed ground
    reach = np.clip(abs(E - T) * 2.0, 8, 8 + 30 * ss((ds - dl + 24) / 40))
    H = E + (T - E) * ss(de / reach)
    H = PY + (H - PY) * ss((D - 4) / np.clip(abs(H - PY) * 1.6, 8, 22))      # flat apron round the fence, then ease into the land
    for _ in range(2):
        p = np.pad(H, 1, mode='edge'); H = (4 * H + p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 8
    # limits from the fixed columns: natural land 1:1, sea bed 2:1, and from the road and its verge the land may rise as a steep
    # bank (3:1, a rock face where the hill stands close) but falls away no steeper than 1:1.  Distances to the deciding column are kept.
    def spread(src, slope, sign):
        v = np.where(src, fixedH, sign * 1e6); dd = np.where(src, 0., 1e6)
        for _ in range(200):
            best_v, best_d = v, dd; changed = False
            for dz_, dx_, st in ((1, 0, 1.), (-1, 0, 1.), (0, 1, 1.), (0, -1, 1.), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
                cv = shift2(v, dz_, dx_, sign * 1e6) + sign * slope * st; cd = shift2(dd, dz_, dx_, 1e6) + st
                better = (cv < best_v) if sign > 0 else (cv > best_v)
                if better.any():
                    best_v = np.where(better, cv, best_v); best_d = np.where(better, cd, best_d); changed = True
            v, dd = best_v, best_d
            if not changed: break
        return v, dd
    roadw = np.zeros(Nw.shape, bool); roadw[pz, px] = roadcol | verge
    groups = ((~canw & ~roadw & (fixedH >= SEA), 1.0, 1.0), (~canw & ~roadw & (fixedH < SEA), 2.0, 2.0), (roadw, 3.0, 1.0))
    U = np.full(Nw.shape, 1e6); dU = np.full(Nw.shape, 1e6); Lw = np.full(Nw.shape, -1e6); dLo = np.full(Nw.shape, 1e6)
    for src, s_up, s_dn in groups:
        if not src.any(): continue
        u, du_ = spread(src, s_up, 1); l, dl_ = spread(src, s_dn, -1)
        m_ = u < U; U = np.where(m_, u, U); dU = np.where(m_, du_, dU)
        m_ = l > Lw; Lw = np.where(m_, l, Lw); dLo = np.where(m_, dl_, dLo)
    U = U[pz, px]; Lw = Lw[pz, px]; dU = dU[pz, px]; dLo = dLo[pz, px]
    # where the two bounds cross, the fixed ground itself is a cliff (a steep natural shore, the hill beside the road): go from one
    # side to the other in proportion to the distances
    with np.errstate(invalid='ignore', divide='ignore'):
        Hc = np.where(Lw > U, (Lw * dU + U * dLo) / (dU + dLo), np.clip(H, Lw, U))
    H = np.where(can & (D >= 3), Hc, H)
    H = np.where(D < 3, PY, H); H = np.where(F, PY - 1, H)
    H = np.rint(H).astype(int)
    H = np.where(can, H, N0)
    H = np.where(verge, Hv, H)
    H = np.where(roadcol, roadfix, H)
    return H, coast, verge, int(bnd.sum())

def model_stats(H, edit):
    HH = np.where(F, PY, H)
    dz_ = np.abs(np.diff(HH, axis=0)); dx_ = np.abs(np.diff(HH, axis=1))
    ez_ = edit[1:] & edit[:-1]; ex_ = edit[:, 1:] & edit[:, :-1]
    big = []
    for d_, e_, ax in ((dz_, ez_, 0), (dx_, ex_, 1)):
        zz, xx = np.nonzero((d_ > 3) & e_)
        big += [(int(xx_ + GX), int(zz_ + GZ), int(d_[zz_, xx_])) for zz_, xx_ in zip(zz, xx)]
    st3 = len(big); stmax = int(max(dz_[ez_].max(), dx_[ex_].max()))
    rim = []; rimw = []
    for dz1, dx1 in ((1, 0), (-1, 0), (0, 1), (0, -1)):                      # edited column against a fixed neighbour (its own ground)
        nbH = Nw[OZ + dz1:OZ + dz1 + NZ, OX:OX + NX] if dx1 == 0 else None
        if dx1 != 0:
            nbH = np.full((NZ, NX), -999); cols = np.arange(OX + dx1, OX + dx1 + NX); ok = (cols >= 0) & (cols < VXn)
            nbH[:, ok] = Nw[OZ:OZ + NZ, cols[ok]]
        nbE = shift2(edit, dz1, dx1, False)
        m_ = edit & ~nbE & ~F & (nbH > -999)
        rim.append(np.abs(HH - nbH)[m_]); zz, xx = np.nonzero(m_ & (np.abs(HH - nbH) > 3)); rimw += [(int(a + GX), int(b + GZ), int(HH[b, a]), int(nbH[b, a])) for b, a in zip(zz, xx)]
    rim = np.concatenate(rim)
    return {'steps_over_3_inside': st3, 'step_max_inside': stmax, 'steps_over_3_list': big[:60],
            'rim': {'pairs': int(len(rim)), 'max': int(rim.max()), 'mean': round(float(rim.mean()), 2), 'over3': int((rim > 3).sum()), 'over3_list': rimw[:60]}}

# ------------------------------------------------------------------ block plan
AIR, WATER, CORE, FILLS, DIRT, FILLD, SAND, GRAVEL, GRASS, JUNK, STAB, PLANTAIR = range(1, 13)
NCODE = 13
BLOCK = {AIR: 'air', WATER: 'water', CORE: 'stone', FILLS: 'stone', DIRT: 'dirt', FILLD: 'dirt', SAND: 'sand', GRAVEL: 'gravel',
         GRASS: 'grass_block[snowy=false]', JUNK: 'air', STAB: 'stone', PLANTAIR: 'air'}
FILT = {AIR: 'old', WATER: 'old', CORE: 'old', FILLS: 'open', DIRT: 'old', FILLD: 'open', SAND: 'old', GRAVEL: 'old', GRASS: 'old', JUNK: 'junk',
        STAB: 'loose', PLANTAIR: 'lplant'}
TGT = {c: 'minecraft:' + BLOCK[c].split('[')[0] for c in BLOCK}
CLEAR = 6                                             # cells above a road cell that must be free (5 blocks of clear height over a half slab)
solid_g = ~L_open[Vg]                                 # everything that is not air / water / plant
runs = np.zeros(Vg.shape, np.int16)
for y in range(1, WY): runs[y] = np.where(solid_g[y], runs[y - 1] + 1, 0)
g_run = topmost(runs >= 4).astype(int); del runs      # top of the highest solid run of 4: floating bits and thin crusts do not count as ground
g0 = np.minimum(g_run, N0)
topN = topmost(~L_air[Vg]).astype(int)                # highest block that is not air
gnoise = noise(17, 7)
ruin_g = RUINw[:, pz, px]
lantern_g = lut(lambda n: n in LANTERNS)[Vg]
L_filter = {'old': L_nat, 'open': L_open, 'lplant': L_lplant, 'loose': L_grav}

runs3 = np.zeros(Vg.shape, np.int16)
for y in range(1, PY): runs3[y] = np.where(solid_g[y], runs3[y - 1] + 1, 0)
gF = topmost(runs3 >= 3).astype(int); del runs3     # under the airbase: top of the highest solid run of 3 at or below y 68
C_FARM_IDS = mc('farmland dirt_path')

def build_plan(edit, H, extra, floor_y, prestab):
    """Target of every cell the pack may set: A[y - ylo, z, x] = code (0 = leave alone).  extra = cells added by the hazard pass
    {(y, r, c): code}; floor_y = per column the highest y that must stay exactly as it is (a sensitive block sits beside it)."""
    terr = edit & ~roadcol
    tf = terr & F; tn = terr & ~F
    wet = tn & (H < SEA); beach = tn & (H <= 64) & (coast < 13) & (D > 5)
    grav = wet | beach
    top = np.where(grav, np.where(gnoise > .3, GRAVEL, SAND), GRASS); sub = np.where(grav, top, DIRT)
    # rock faces: where the land steps 3 or more to a neighbour (the notch round the door apron, steep banks) bare stone, not grass
    Hn = np.where(edit, H, N0); step = np.zeros((NZ, NX), int)
    for dz_, dx_ in ((0, 1), (0, -1), (1, 0), (-1, 0)): step = np.maximum(step, np.abs(Hn - shift2(Hn, dz_, dx_, -999)) * (shift2(Hn, dz_, dx_, -999) > -999))
    rock = tn & ~grav & (step >= 3) & (H > SEA)
    top = np.where(rock, CORE, top); sub = np.where(rock, CORE, sub)
    same = tn & (H == N0) & (g0 == N0)                # surface height unchanged and real: the ground itself stays as it is
    lowest = np.where(H - 4 > g0, g0 + 1, np.where(grav, H - 4, H - 3))
    lowest = np.where(tf, np.minimum(gF + 1, PY), lowest)
    lowest = np.where(roadcol, roadbot - 3, lowest)
    ylo = int(lowest[edit].min()) - 2
    yhi = int(max(np.maximum(topN, H)[edit].max(), roadtop.max() + CLEAR)) + 2
    Y = np.arange(ylo, yhi + 1)[:, None, None]
    A = np.zeros((yhi - ylo + 1, NZ, NX), np.int8)
    cur = Vg[ylo:yhi + 1]
    b = lambda m: np.broadcast_to(m, A.shape)
    # --- ordinary terrain columns
    m = b(tn & ~same)
    A[m & (Y > H) & (Y <= SEA)] = WATER
    A[m & (Y > H) & (Y > SEA)] = AIR
    A[m & (Y > g0) & (Y <= H - 4)] = CORE
    A[b(tn & ~same & grav) & (Y == H - 4)] = CORE     # a solid foot under sand and gravel
    for code in (DIRT, SAND, GRAVEL, CORE):
        A[b(tn & ~same & (sub == code)) & (Y >= H - 3) & (Y < H)] = code
    for code in (GRASS, SAND, GRAVEL, CORE):
        A[b(tn & ~same & (top == code)) & (Y == H)] = code
    # unchanged columns: only bits of natural ground left floating above the surface go
    A[b(same) & (Y > H) & (Y > SEA) & L_ground[cur]] = AIR
    # --- under the airbase: the template lays its own ground layer at y 69; below it only holes are filled
    #     (buried pockets below solid ground, like the rooms of the old ruin, stay as they are)
    A[b(tf) & (Y >= PY)] = AIR
    A[b(tf) & (Y == PY - 1) & ~L_ground[cur]] = DIRT
    A[b(tf) & (Y > gF) & (Y >= PY - 4) & (Y < PY - 1)] = FILLD
    A[b(tf) & (Y > gF) & (Y < PY - 4)] = FILLS
    # --- road columns: the listed cells are set by their own commands; free height above, support below
    rc = roadcol & edit
    A[b(rc & box) & (Y > roadtop)] = AIR                                  # on the old slab everything natural above the road goes
    A[b(rc & ~box & ~lampcol) & (Y > roadtop) & (Y <= roadtop + CLEAR)] = AIR
    for (x0, y0, z0, x1, y1, z1) in KEEP_CLEAR:                           # boxes the road helper wants empty (the space in front of the door)
        e_ = edit[z0 - GZ:z1 - GZ + 1, x0 - GX:x1 - GX + 1]
        A[max(y0, ylo) - ylo:y1 - ylo + 1, z0 - GZ:z1 - GZ + 1, x0 - GX:x1 - GX + 1][:, e_] = AIR
    # --- the ruin and the lanterns: pieces where the plan needs air (they would stick into the airbase or out of the ground);
    #     a lantern lying exactly in the new surface is taken out too and the surface block laid in its place
    junk = (A == AIR) & (ruin_g[ylo:yhi + 1] | lantern_g[ylo:yhi + 1])
    A[junk] = JUNK
    junktop = b(tn & ~same) & (Y == H) & lantern_g[ylo:yhi + 1] & (A > 0)
    A[b(rc & box) & (Y < roadbot) & (Y >= roadbot - 3)] = FILLD            # in the yard strip only the listed support blocks
    for (sx_, sy_, sz_) in SUPPORT:
        if edit[sz_ - GZ, sx_ - GX] and ylo <= sy_ <= yhi: A[sy_ - ylo, sz_ - GZ, sx_ - GX] = FILLD
    for (cx_, cy_, cz_, blk, kind) in ROAD:
        if edit[cz_ - GZ, cx_ - GX]: A[cy_ - ylo, cz_ - GZ, cx_ - GX] = 0
    # --- cells added by the hazard pass
    for (yy_, r, c), code in extra.items():
        if ylo <= yy_ <= yhi and edit[r, c]: A[yy_ - ylo, r, c] = code
    A[:, ~edit] = 0
    A[b(floor_y > -999) & (Y <= floor_y)] = 0
    for (ex_, ey_, ez_, _) in pockets:                # untouched pocket round world-generated loot frames
        if GX <= ex_ <= GX1 and GZ <= ez_ <= GZ1 and ylo <= ey_ <= yhi:
            A[max(0, ey_ - 1 - ylo):ey_ + 2 - ylo, max(0, ez_ - 1 - GZ):ez_ + 2 - GZ, max(0, ex_ - 1 - GX):ex_ + 2 - GX] = 0
    junktop &= A > 0
    # loose sand / gravel that is turned to stone before anything beside it changes; where the plan has no other block for the cell it stays stone
    pre3 = np.zeros(A.shape, bool)
    for (yy_, r, c) in prestab:
        if ylo <= yy_ <= yhi and edit[r, c]:
            pre3[yy_ - ylo, r, c] = True
            if A[yy_ - ylo, r, c] == 0: A[yy_ - ylo, r, c] = STAB
    return A, ylo, yhi, grav, same, junktop, pre3, rock

tgt_id = np.full(NCODE, -1, np.int64)
for c_, n_ in TGT.items(): tgt_id[c_] = nid.get(n_, -1)
def changed_cells(A, ylo, yhi, junktop, pre3):
    """cells whose block really changes: the cell passes the filter of its fill and holds another block than the target"""
    cur = Vg[ylo:yhi + 1]
    ok = junktop | (pre3 & (A > 0))
    for code in range(1, NCODE):
        m = A == code
        if not m.any(): continue
        if code == JUNK: ok |= m
        else: ok |= m & L_filter[FILT[code]][cur]
    return (ok & (tgt_id[A] != cur)) | (pre3 & (A > 0))

# classes for the simulation of the result
C_SOLID, C_AIR, C_WATER, C_PLANT, C_GRAV, C_LAVA, C_LICHEN, C_WPLANT, C_SHROOM, C_FARM = range(10)
SHROOM = mc('brown_mushroom red_mushroom') | {'biomesoplenty:toadstool'}       # these also pop off when the light changes
cls_of = np.full(len(names), C_SOLID, np.int8)
cls_of[L_air] = C_AIR; cls_of[L_fluid] = C_WATER; cls_of[L_wplant] = C_WPLANT; cls_of[L_lplant] = C_PLANT; cls_of[L_grav] = C_GRAV
cls_of[L_lichen] = C_LICHEN; cls_of[lut(lambda n: n == 'minecraft:lava')] = C_LAVA; cls_of[lut(lambda n: n in SHROOM)] = C_SHROOM
cls_of[lut(lambda n: n in C_FARM_IDS)] = C_FARM       # farmland and paths turn to dirt under a solid block
code_cls = np.full(NCODE, C_SOLID, np.int8)
for c_ in (AIR, JUNK, PLANTAIR): code_cls[c_] = C_AIR
code_cls[WATER] = C_WATER; code_cls[SAND] = C_GRAV; code_cls[GRAVEL] = C_GRAV
road_cells = {}                                       # (y, r, c) -> block
for (cx_, cy_, cz_, blk, kind) in ROAD: road_cells[(cy_, cz_ - GZ, cx_ - GX)] = blk

def ext3(ylo, yhi):
    """current classes of the plan grid plus one ring of columns and two layers below / above: [y - (ylo-2), z - (GZ-1), x - (GX-1)]"""
    out = np.full((yhi - ylo + 5, NZ + 2, NX + 2), C_SOLID, np.int8)
    z0, z1 = max(VZ0, GZ - 1), min(VZ1, GZ1 + 1); x0, x1 = max(VX0, GX - 1), min(VX1, GX1 + 1)
    out[:, z0 - (GZ - 1):z1 - (GZ - 1) + 1, x0 - (GX - 1):x1 - (GX - 1) + 1] = cls_of[V[ylo - 2:yhi + 3, z0 - VZ0:z1 - VZ0 + 1, x0 - VX0:x1 - VX0 + 1]]
    return out

SIDES = ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
ALL6 = SIDES + ((1, 0, 0), (-1, 0, 0))
def simulate(A, ylo, yhi, edit, fixable, junktop, pre3):
    """Predict what the finished world would do by itself (water flowing, sand or gravel falling, plants popping off).
    Every hazard is seen from a cell X that the pack changes and a sensitive neighbour cell Y that it does not change.
    If Y lies in a column the plan may extend (fixable), Y gets a remedy (returned in fix); otherwise X's column is flagged (haz)."""
    ch = changed_cells(A, ylo, yhi, junktop, pre3)
    before = ext3(ylo, yhi); after = before.copy()
    inner = (slice(2, -2), slice(1, -1), slice(1, -1))
    after[inner] = np.where(ch, code_cls[A], before[inner])
    chx = np.zeros(before.shape, bool); chx[inner] = ch
    for (yy_, r, c), blk in road_cells.items():       # road cells: solid (slabs and walls do not let water through either: close enough)
        if edit[r, c] and ylo <= yy_ <= yhi:
            after[yy_ - ylo + 2, r + 1, c + 1] = C_SOLID; chx[yy_ - ylo + 2, r + 1, c + 1] = True
    def nb(a, sh):                                    # a at X + sh for the inner cells X
        dy, dz_, dx_ = sh
        return a[2 + dy:a.shape[0] - 2 + dy, 1 + dz_:a.shape[1] - 1 + dz_, 1 + dx_:a.shape[2] - 1 + dx_]
    aX = after[inner]; cX = chx[inner]
    pre_x = np.zeros(before.shape, bool); pre_x[inner] = pre3 | (A == STAB)       # already turned to stone first
    isopen = lambda a: (a == C_AIR) | (a == C_PLANT) | (a == C_LICHEN) | (a == C_SHROOM)
    bX = before[inner]
    holds = lambda a: (a == C_SOLID) | (a == C_GRAV) | (a == C_LAVA) | (a == C_FARM)       # a block that sand or gravel can rest on
    fix = {}; haz = np.zeros((NZ, NX), bool); kinds = {}; where = {}; newstab = set()
    # sand / gravel that hangs over nothing TODAY (also stacked on such a block): it falls as soon as anything beside it changes
    gb = before == C_GRAV; hb = holds(before)
    loose = np.zeros(before.shape, bool)
    for k in range(1, before.shape[0]): loose[k] = gb[k] & (~hb[k - 1] | loose[k - 1])
    hazy = np.full((NZ, NX), -999)                    # highest y of a changing cell that has a sensitive cell beside it (sideways)
    def note(kind, maskX, sh, code):
        if not maskX.any(): return
        yy_, r, c = np.nonzero(maskX)
        cr, cc = r + sh[1], c + sh[2]
        ok = (cr >= 0) & (cr < NZ) & (cc >= 0) & (cc < NX)
        can_fix = np.zeros(len(r), bool)
        if code is not None: can_fix[ok] = fixable[cr[ok], cc[ok]]
        kinds[kind] = kinds.get(kind, 0) + int(len(r))
        w = where.setdefault(kind, [])
        if len(w) < 6: w += [(int(c_ + GX), int(y_ + ylo), int(r_ + GZ)) for y_, r_, c_ in list(zip(yy_, r, c))[:6 - len(w)]]
        for a_, b_, c_ in zip(yy_[can_fix] + sh[0] + ylo, cr[can_fix], cc[can_fix]):
            if code == 'PRESTAB': newstab.add((int(a_), int(b_), int(c_)))
            else: fix[(int(a_), int(b_), int(c_))] = code
        haz[r[~can_fix], c[~can_fix]] = True
        if sh[0] == 0 and sh != (0, 0, 0): np.maximum.at(hazy, (r[~can_fix], c[~can_fix]), yy_[~can_fix] + ylo)
        else: np.maximum.at(hazy, (r[~can_fix], c[~can_fix]), 10 ** 6)       # above / below or the cell itself: no level to stop at
    for sh in ALL6:
        aY = nb(after, sh); cY = nb(chx, sh); bY = nb(before, sh)
        # water flows sideways and down into open cells
        if sh != (1, 0, 0):
            note('new water beside open air', cX & (aX == C_WATER) & ~cY & isopen(aY), sh, FILLS)        # remedy: plug the air cell
            note('new water beside new air', cX & (aX == C_WATER) & cY & isopen(aY), sh, None)
        if sh != (-1, 0, 0):
            note('new air beside old water', cX & isopen(aX) & ~cY & ((aY == C_WATER) | (aY == C_WPLANT)), sh, None)
        # sand or gravel that hangs over nothing falls when a neighbour changes (also when it is only woken up between two steps of the run)
        note('loose sand or gravel beside a change', cX & nb(loose, sh) & ~nb(pre_x, sh), sh, 'PRESTAB')
        below_Y = nb(after, (sh[0] - 1, sh[1], sh[2]))
        note('sand or gravel losing its support', cX & ~cY & (aY == C_GRAV) & ~holds(below_Y) & ~nb(loose, sh), sh, STAB)
        # plants and other things that may come off when a neighbour changes
        if sh == (1, 0, 0): note('land plant on a changed block', cX & ~cY & (bY == C_PLANT), sh, PLANTAIR)
        if sh == (-1, 0, 0):
            note('plant buried under a new block', cX & holds(aX) & ~cY & ((bY == C_PLANT) | (bY == C_SHROOM)), sh, FILLD)
            note('water plant buried under a new block', cX & holds(aX) & ~cY & (bY == C_WPLANT), sh, FILLS)
            note('farmland or path under a new block', cX & holds(aX) & ~holds(bX) & ~cY & (bY == C_FARM), sh, None)
        note('mushroom beside a change', cX & ~cY & (bY == C_SHROOM), sh, PLANTAIR)
        note('glow lichen losing its wall', cX & holds(bX) & ~holds(aX) & ~cY & (bY == C_LICHEN), sh, None)
        note('lava beside new water or air', cX & ~holds(aX) & ~cY & (bY == C_LAVA), sh, None)
    note('water plant losing its footing', cX & ~holds(aX) & ~nb(chx, (1, 0, 0)) & (nb(before, (1, 0, 0)) == C_WPLANT), (1, 0, 0), None)
    note('loose sand or gravel that changes', cX & loose[inner] & ~pre_x[inner], (0, 0, 0), 'PRESTAB')
    newloose = cX & (aX == C_GRAV) & ~holds(nb(after, (-1, 0, 0)))
    note('new sand or gravel without support', newloose, (0, 0, 0), None)
    return ch, fix, haz, hazy, kinds, where, newstab

# ------------------------------------------------------------------ mask: iterate until plan, protection and simulation agree
cheb = lambda m, r: maxfilt(np.where(m, 1, -999), r) > 0
bank = frozen0 & cheb(roadcol, 3)                     # freeze-zone columns right beside the road: opened for its banks only (no wall beside the kerbs)
exempt = roadcol | bank                               # not subject to the vertical clearance rule (the owner approved the road up to the pad)
dropped = np.zeros((NZ, NX), bool); why = {}; road_haz = {}
for rnd in range(6):
    frozen = (frozen0 & ~bank) | dropped
    can = box & ~frozen & ~roadcol
    H, coast, verge, nbnd = surface(can)
    edit = can | roadcol
    extra = {}; prestab = set(); n0 = int(dropped.sum()); floor_y = np.full((NZ, NX), -999)
    for it in range(60):
        A, ylo, yhi, grav, same, junktop, pre3, rock = build_plan(edit, H, extra, floor_y, prestab)
        ch, fix, haz, hazy, kinds, where_, newstab = simulate(A, ylo, yhi, edit, edit & ~roadcol, junktop, pre3)
        # a slab column whose cut would touch something sensitive beside it stops its cut at that level instead (keeps its own rock there)
        stop = haz & ~roadcol & ~F & (hazy < 10 ** 5) & (hazy > -999)
        if stop.any():
            sy_ = np.clip(hazy, 0, WY - 1)
            solid_there = L_ground[np.take_along_axis(Vg, sy_[None], 0)[0]] & (N0 >= hazy)
            stop &= solid_there
            floor_y = np.where(stop, np.maximum(floor_y, hazy), floor_y); H = np.where(stop, np.maximum(H, hazy), H)
            haz = haz & ~stop
        low = np.where(ch.any(0), ylo + np.argmax(ch, 0), 999)
        bad = edit & ~exempt & (low < CEILg + 4)      # too close above something protected
        for (yy_, r, c), v in list(fix.items()):      # a buried water plant: take the whole stem below it in one go
            if v == FILLS and L_wplant[Vg[yy_, r, c]]:
                k = yy_ - 1
                while k > 0 and L_wplant[Vg[k, r, c]]: fix[(k, r, c)] = FILLS; k -= 1
        newfix = {k: v for k, v in fix.items() if extra.get(k) != v}
        newstab = newstab - prestab
        say('  round %d pass %d: edit %d columns, changed cells %d; too close to protected %d; rim hazards %d; cells to add %d, loose sand / gravel to fix first %d %s' % (
            rnd, it, int(edit.sum()), int(ch.sum()), int(bad.sum()), int(haz.sum()), len(newfix), len(newstab), kinds))
        if (haz & roadcol).any():
            road_haz = {k: where_[k] for k in where_}
        d_ = (bad | haz) & ~roadcol
        if not d_.any() and not newfix and not newstab and not stop.any(): break
        extra.update(newfix); prestab |= newstab
        for m_, k_ in ((bad & ~roadcol, 'too close to something protected'), (haz & ~roadcol & ~bad, 'rim hazard')): why[k_] = why.get(k_, 0) + int(m_.sum())
        if (bad & F).any():
            say('STOP: protected blocks under the airbase footprint'); sys.exit(4)
        dropped |= d_; edit = edit & ~d_; H = np.where(edit, H, N0)
    else:
        say('STOP: the plan did not settle'); sys.exit(5)
    if int(dropped.sum()) == n0: break                # the surface was computed for exactly this mask
    say('  -> %d more columns left alone; the surface is computed again round them' % (int(dropped.sum()) - n0))
else:
    say('STOP: the mask did not settle'); sys.exit(5)
if (haz & roadcol).any():
    zz, xx = np.nonzero(haz & roadcol)
    say('STOP: a road cell would disturb something beside it that the pack cannot handle:', kinds, road_haz, [(int(a + GX), int(b + GZ)) for b, a in zip(zz, xx)][:10]); sys.exit(6)
freeze = (frozen0 & ~bank) | dropped
REPORT['columns'] = {'edit': int(edit.sum()), 'box': int(box.sum()), 'footprint': int(F.sum()), 'road': int(roadcol.sum()), 'road_in_yard_strip': int((roadcol & ~box).sum()),
                     'freeze_zone': int((frozen0 & ~bank).sum()), 'freeze_zone_opened_for_road_banks': int(bank.sum()), 'left_alone_by_the_checks': why,
                     'box_not_edited': int((box & ~edit).sum()), 'verge': int(verge.sum()), 'cut_stopped_at_a_sensitive_level': int((floor_y > -999).sum())}
REPORT['simulation'] = {'kinds_last_pass': kinds, 'cells_added': {BLOCK[c_] + ' ' + FILT[c_]: sum(1 for v in extra.values() if v == c_) for c_ in set(extra.values())},
                        'loose_sand_gravel_turned_to_stone_first': int(pre3.sum() + (A == STAB).sum() - (pre3 & (A == STAB)).sum()), 'rock_face_columns': int(rock.sum())}
say('mask settled: edit %d columns (box %d); left alone: %s; cells added by the hazard pass: %s; loose sand / gravel made stone first: %d; rock-face columns: %d' % (
    int(edit.sum()), int(box.sum()), why, REPORT['simulation']['cells_added'], REPORT['simulation']['loose_sand_gravel_turned_to_stone_first'], int(rock.sum())))
# keep-clear boxes and the blocks the road helper wants gone first
for (x0, y0, z0, x1, y1, z1) in KEEP_CLEAR:
    sub_ = np.s_[z0 - GZ:z1 - GZ + 1, x0 - GX:x1 - GX + 1]
    assert edit[sub_].all(), ('a keep-clear box covers a column the pack does not edit', (x0, y0, z0, x1, y1, z1))
    assert (np.where(roadcol[sub_], roadtop[sub_], H[sub_]) < y0).all(), ('ground or road inside a keep-clear box', (x0, y0, z0, x1, y1, z1))
    a_ = A[max(y0, ylo) - ylo:y1 - ylo + 1][:, sub_[0], sub_[1]]; c_ = Vg[max(y0, ylo):y1 + 1][:, sub_[0], sub_[1]]
    stay = ~L_air[c_] & ~((a_ == AIR) & L_nat[c_]) & ~(a_ == JUNK)
    assert not stay.any(), ('something that is not natural stands in a keep-clear box', (x0, y0, z0, x1, y1, z1), sorted({names[i] for i in np.unique(c_[stay])}))
for (rx_, ry_, rz_, rid_) in REMOVE_FIRST:
    assert names[Vg[ry_, rz_ - GZ, rx_ - GX]] == rid_ and A[ry_ - ylo, rz_ - GZ, rx_ - GX] == JUNK, ('block to remove first is not handled', (rx_, ry_, rz_, rid_))
REPORT['keep_clear_boxes'] = len(KEEP_CLEAR)

# ------------------------------------------------------------------ hard asserts (decisions D1, D2): where the pack may change anything at all
cur = Vg[ylo:yhi + 1]
chc = ch.any(0)                                       # columns with a changed cell (fills); road cells are in roadcol
touch = chc | (roadcol & edit)
zz, xx = np.nonzero(touch); wx, wz = xx + GX, zz + GZ
assert (wx >= STRIP_X0).all(), 'a cell at x <= -1169 would change'
assert not ((wx >= PAD_BOX[0]) & (wx <= PAD_BOX[1]) & (wz >= PAD_BOX[2]) & (wz <= PAD_BOX[3])).any(), 'a cell inside the pad box would change'
assert not (touch & ~box & ~roadcol).any(), 'a column outside the box that is not a road column would change'
# yard strip: only the listed road cells and the listed support blocks under them
strip_cells = []
for yy_, r, c in zip(*np.nonzero(ch & (xi < BX)[None])):
    q = (int(c + GX), int(yy_ + ylo), int(r + GZ))
    strip_cells.append(q + (names[cur[yy_, r, c]], BLOCK[A[yy_, r, c]]))
bad_strip = [q for q in strip_cells if q[:3] not in SUPPORT]
REPORT['yard_strip'] = {'road_cells': sum(1 for c_ in ROAD if c_[0] < BX), 'support_blocks_filled': len(strip_cells) - len(bad_strip), 'other_cells_changed': bad_strip}
assert not bad_strip, ('in the yard strip something else than road cells and their listed supports would change', bad_strip[:10])
# tunnels: nothing within 8 blocks of a tunnel box
tun = []
if args.tunnels and os.path.exists(args.tunnels):
    for t_ in json.load(open(args.tunnels)).get('tunnels', []):
        for bx0, bx1, bz0, bz1 in t_['boxes_x0_x1_z0_z1']: tun.append((t_['id'], bx0, bx1, bz0, bz1))
    dmin = 10 ** 6
    for (_, bx0, bx1, bz0, bz1) in tun:
        dx_ = np.maximum(np.maximum(bx0 - wx, wx - bx1), 0); dz_ = np.maximum(np.maximum(bz0 - wz, wz - bz1), 0)
        dmin = min(dmin, int(np.maximum(dx_, dz_).min()))
    assert dmin > 8, ('a changed column is within 8 blocks of a tunnel box', dmin)
    REPORT['tunnels'] = {'boxes': len(tun), 'nearest_changed_column_blocks_away': dmin}
    say('tunnels: nearest changed column is %d blocks from a tunnel box (%d boxes)' % (dmin, len(tun)))
else: say('WARNING: no tunnel map at', args.tunnels, '- the tunnel assert was NOT run')
# road cells must only replace natural blocks
blocked = []
for (cx_, cy_, cz_, blk, kind) in ROAD:
    n_ = names[Vg[cy_, cz_ - GZ, cx_ - GX]]
    if not is_natural(n_): blocked.append((cx_, cy_, cz_, n_))
assert not blocked, ('a road cell is occupied by something that is not natural', blocked[:10])

# ------------------------------------------------------------------ boxes -> commands, tile by tile
TILE = 32                                             # tiles are 32 x 32 columns, aligned to the world grid (2 x 2 chunks)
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
def tile_boxes(may, need):
    """may / need: [y, z, x] masks of one tile.  Boxes (y0, y1, r, c, r2, c2) that cover every `need` cell and only `may` cells."""
    if not need.any(): return []
    rr = np.nonzero(need.any((0, 2)))[0]; cc = np.nonzero(need.any((0, 1)))[0]
    r0, r1, c0, c1 = rr.min(), rr.max(), cc.min(), cc.max()
    res = []; op = {}
    ys = np.nonzero(need.any((1, 2)))[0]
    for y in range(ys.min(), ys.max() + 2):
        cur_ = set()
        if y <= ys.max() and need[y].any():
            for r, c, r2, c2 in rects(may[y, r0:r1 + 1, c0:c1 + 1]): cur_.add((r + r0, c + c0, r2 + r0, c2 + c0))
        for k in list(op):
            v = (k[2] - k[0] + 1) * (k[3] - k[1] + 1) * (y - op[k] + 1)
            if k not in cur_ or v > 32768: res.append((op.pop(k), y - 1) + k)
        for k in cur_: op.setdefault(k, y)
    return res
tiles = []
for tz0 in range((GZ // TILE) * TILE, GZ1 + 1, TILE):
    for tx0 in range((BX // TILE) * TILE - TILE, GX1 + 1, TILE):
        ra, rb_ = max(tz0, GZ) - GZ, min(tz0 + TILE - 1, GZ1) - GZ; ca, cb = max(tx0, GX) - GX, min(tx0 + TILE - 1, GX1) - GX
        if ra > rb_ or ca > cb or not edit[ra:rb_ + 1, ca:cb + 1].any(): continue
        tiles.append((ra, rb_, ca, cb))
TAGP = 'ab_'                                          # tag names of this pack: terra:ab_old ... (the game MERGES tags of all enabled packs
                                                      # by name; the earlier terrain pack also has terra:old and terra:junk)
def cmd_fill(y0, y1, r, c, r2, c2, block, flt):
    return 'fill %d %d %d %d %d %d minecraft:%s replace #terra:%s%s' % (GX + c, y0 + ylo, GZ + r, GX + c2, y1 + ylo, GZ + r2, block, TAGP, flt)
stat = {}; units = {'pre': [], 'solid': [], 'shape': []}      # units: (commands, changed cells, volume) of one tile
def emit(codes, phase, topdown=()):
    for (ra, rb_, ca, cb) in tiles:
        At = A[:, ra:rb_ + 1, ca:cb + 1]; cht = ch[:, ra:rb_ + 1, ca:cb + 1]
        out = []; nch = 0; vol = 0
        for code in codes:
            may = At == code; need = may & cht
            bs = tile_boxes(may, need)
            if code in topdown: bs.sort(key=lambda b: -b[0])
            for (y0, y1, r, c, r2, c2) in bs:
                out.append(cmd_fill(y0, y1, r + ra, c + ca, r2 + ra, c2 + ca, BLOCK[code], FILT[code])); vol += (y1 - y0 + 1) * (r2 - r + 1) * (c2 - c + 1)
            k_ = BLOCK[code] + ' <- #' + FILT[code]; stat[k_] = stat.get(k_, 0) + len(bs); nch += int(need.sum())
        if out: units[phase].append((out, nch, vol))
# 0. before anything else: the pieces of the ruin and the lanterns, every land plant inside the changed volume (taken out first so that
#    none pops off and drops an item when its ground changes), loose sand and gravel beside a change
lp = L_lplant[cur] & ch & (A != PLANTAIR)
A_final = A; A = A_final.copy(); A[lp] = PLANTAIR; A[junktop] = JUNK; A[pre3] = STAB
ch_final = ch; ch = ch | (A == STAB)
emit((JUNK, PLANTAIR, STAB), 'pre')
A = A_final; ch = ch_final                            # their cells get their final block in the later phases
# 1. everything that becomes solid below the new surface (water and air under new land, plugs), tile by tile: no new water or air yet
emit((FILLS, CORE), 'solid')
# 2. the new shape, tile by tile: clear above the surface (top down), water, then the soil layers, sand and gravel on their finished
#    foot, grass last.  A tile is finished within one game tick.
emit((AIR, WATER, DIRT, FILLD, SAND, GRAVEL, GRASS), 'shape', topdown=(AIR, WATER))
# 3. the road: every listed cell, merged along x where neighbours are alike
road_cmds = []
by = {}
for (cx_, cy_, cz_, blk, kind) in ROAD:
    if edit[cz_ - GZ, cx_ - GX]: by.setdefault((cy_, cz_, blk), []).append(cx_)
for (cy_, cz_, blk), xs in sorted(by.items(), key=lambda q: (q[0][0], q[0][1], q[0][2])):
    xs = sorted(xs); a = xs[0]; prev = a
    for v in xs[1:] + [None]:
        if v is None or v != prev + 1:
            road_cmds.append('fill %d %d %d %d %d %d %s replace #terra:%sold' % (a, cy_, cz_, prev, cy_, cz_, blk, TAGP)); a = v
        prev = v
stat['road cells'] = len(road_cmds)
# 4. biomes: whole 4 x 4 x 4 cells that lie completely inside edited slab columns
bio_cmds = []
qz0, qx0 = -(-GZ // 4) * 4, -(-GX // 4) * 4
cz_n, cx_n = (GZ1 + 1 - qz0) // 4, (GX1 + 1 - qx0) // 4
sub4 = lambda a: a[qz0 - GZ:qz0 - GZ + cz_n * 4, qx0 - GX:qx0 - GX + cx_n * 4].reshape(cz_n, 4, cx_n, 4)
eb = sub4(edit & box & ~roadcol).all((1, 3))
hq = sub4(H)[:, 1, :, 1]
bq = sub4((H <= 64) & (coast < 13) & box & (D > 5)).any((1, 3))
bi = np.where(~eb, 0, np.where(hq < 61, 1, np.where((hq <= 63) & bq, 2, 3)))
for code, name in ((1, 'minecraft:cold_ocean'), (2, 'minecraft:beach'), (3, 'minecraft:plains')):
    for r, c, r2, c2 in rects(bi == code):
        for r_a in range(r, r2 + 1, 16):
            r_b = min(r2, r_a + 15)
            for c_a in range(c, c2 + 1, 16):
                c_b = min(c2, c_a + 15)
                for y0 in range(40, 88, 8):
                    bio_cmds.append('fillbiome %d %d %d %d %d %d %s' % (qx0 + c_a * 4, y0, qz0 + r_a * 4, qx0 + c_b * 4 + 3, y0 + 7, qz0 + r_b * 4 + 3, name))
stat['fillbiome'] = len(bio_cmds)
allfill = [q for ph in ('pre', 'solid', 'shape') for u in units[ph] for q in u[0]] + road_cmds + bio_cmds
xw = int(xi[edit].min())
for q in allfill:                                     # hard limits of fill / fillbiome inside a function, and the mask once more
    p = q.split(); a = [int(v) for v in p[1:7]]
    v = np.prod([a[i + 3] - a[i] + 1 for i in range(3)])
    assert 0 < v <= 32768, (v, q)
    assert xw <= a[0] <= a[3] <= GX1 and GZ <= a[2] <= a[5] <= GZ1, q
    if p[0] == 'fill':
        assert p[8] == 'replace' and p[9].startswith('#terra:' + TAGP), q
        assert edit[a[2] - GZ:a[5] - GZ + 1, a[0] - GX:a[3] - GX + 1].all(), ('a fill box covers a column outside the mask', q)
    else: assert (edit & box)[a[2] - GZ:a[5] - GZ + 1, a[0] - GX:a[3] - GX + 1].all(), ('a biome box covers a column outside the mask', q)
say('fill commands by kind:', stat)

# ------------------------------------------------------------------ template, megatorches, self-check probes
rot = tpl['rotation']
place_cmd = 'place template %s %d %d %d %s' % (tpl['id'], *tpl['pos'], rot)
# probes for the in-game self-check: schematic blocks above the ground layer, spread over the base (positions hold whichever file is used)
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
torch_cmds = ['execute if block %d %d %d minecraft:air run setblock %d %d %d %s' % (q + q + (TORCH_STATE,)) for q in TORCH]

# ------------------------------------------------------------------ trees and grass (guarded: a spot that is not free ground is skipped)
rng = np.random.default_rng(4861)
grad = np.hypot(*np.gradient(H.astype(float))); grove = noise(30, 8); used = []; plants = []
far = dist(~edit, 12)                                 # distance to columns the pack does not edit
droad = dist(roadcol | verge, 12)
free = box & edit & ~roadcol & (D > 14) & (droad > 8) & (far >= 9)
topcode = np.take_along_axis(A, np.clip(H - ylo, 0, A.shape[0] - 1)[None], 0)[0]
topname = np.where(topcode == GRASS, 1, np.where(topcode == SAND, 2, np.where(topcode == GRAVEL, 3, 0)))
Hs = {1: 'minecraft:grass_block', 2: 'minecraft:sand', 3: 'minecraft:gravel'}
def spot(k_, cond, gap, kinds, sea=False):
    k = 0
    for _ in range(k_):
        r, c = int(rng.integers(5, NZ - 5)), int(rng.integers(BX - GX + 4, NX - 5))
        if not free[r, c] or not cond(r, c) or any((r - a) ** 2 + (c - b) ** 2 < gap * gap for a, b in used): continue
        g_ = Hs.get(int(topname[r, c])) or names[Vg[H[r, c], r, c]]
        if g_ not in Hs.values(): continue
        if gap > 2: used.append((r, c))
        wx_, wy_, wz_ = GX + c, int(H[r, c]) + 1, GZ + r
        plants.append('execute if block %d %d %d minecraft:%s if block %d %d %d %s run place feature %s %d %d %d' % (
            wx_, wy_, wz_, 'water' if sea else 'air', wx_, wy_ - 1, wz_, g_, kinds[int(rng.integers(len(kinds)))], wx_, wy_, wz_)); k += 1
    return k
isg = lambda r, c: (topname[r, c] == 1 or (topcode[r, c] == 0 and names[Vg[H[r, c], r, c]] == 'minecraft:grass_block')) and grad[r, c] < 1.7 and H[r, c] > SEA
noise_b = noise(35, 9)
conif = lambda r, c: isg(r, c) and x[r, c] + 18 * noise_b[r, c] < -1112
t1 = spot(5000, conif, 5, ['minecraft:spruce', 'minecraft:spruce', 'minecraft:spruce', 'minecraft:oak'])
t2 = spot(5000, lambda r, c: isg(r, c) and grove[r, c] > .0, 6, ['minecraft:oak', 'minecraft:oak', 'minecraft:birch', 'minecraft:fancy_oak', 'minecraft:spruce'])
g1 = spot(1500, isg, 0, ['minecraft:patch_grass', 'minecraft:patch_grass', 'minecraft:patch_grass', 'minecraft:patch_large_fern', 'minecraft:flower_default', 'minecraft:patch_tall_grass'])
g2 = spot(500, lambda r, c: H[r, c] < 59 and topname[r, c] in (2, 3), 0, ['minecraft:seagrass_mid', 'minecraft:seagrass_short', 'minecraft:kelp'], sea=True)
say('trees', t1 + t2, 'grass patches', g1, 'sea plants', g2)

# ------------------------------------------------------------------ tags: natural blocks that are present in the cells the pack changes
chg_ids = {names[i] for i in np.unique(cur[ch])} | {names[Vg[c_[1], c_[2] - GZ, c_[0] - GX]] for c_ in ROAD if edit[c_[2] - GZ, c_[0] - GX]}
present = {names[i] for i in np.unique(cur[A > 0])}
junk_cells = (A == JUNK) | junktop
junk_ids = sorted({names[i] for i in np.unique(cur[junk_cells])})
assert all(n_ in RUIN_IDS or n_ in LANTERNS for n_ in junk_ids), junk_ids
REPORT['junk'] = {'ruin_box': ruin_box, 'cells': int(junk_cells.sum()), 'ids': {n_: int(((cur == nid[n_]) & junk_cells).sum()) for n_ in junk_ids},
                  'lanterns': [[int(c + GX), int(a + ylo), int(b + GZ), names[cur[a, b, c]]] for a, b, c in zip(*np.nonzero(junk_cells & lantern_g[ylo:yhi + 1]))],
                  'y_range': [int(np.nonzero(junk_cells.any((1, 2)))[0].min() + ylo), int(np.nonzero(junk_cells.any((1, 2)))[0].max() + ylo)] if junk_cells.any() else None}
own = mc('stone dirt grass_block sand gravel water air')          # what the pack itself lays (a second run must be able to re-shape it)
tag_old = sorted({n_ for n_ in chg_ids if is_natural(n_)} | own)
tag_open = sorted({n_ for n_ in present if is_open(n_)} | mc('air water'))
tag_lplant = sorted(n_ for n_ in present if n_ in LPLANT)
tag_loose = sorted(n_ for n_ in present if n_ in GRAVITY)
not_nat = sorted(n_ for n_ in chg_ids if not is_natural(n_) and n_ not in junk_ids)
assert not not_nat, ('a changed cell holds a block that is not natural', not_nat)
leftc = {n_: int(((cur == nid[n_]) & (A > 0)).sum()) for n_ in sorted(present) if not is_natural(n_) and n_ not in junk_ids}
REPORT['tags'] = {'old': tag_old, 'open': tag_open, 'lplant': tag_lplant, 'loose': tag_loose, 'junk': junk_ids}
REPORT['inside_fill_boxes_but_never_replaced'] = leftc
say('whitelist #terra:old (%d ids):' % len(tag_old), ' '.join(tag_old))
say('#terra:open:', ' '.join(tag_open), '| #terra:lplant:', ' '.join(tag_lplant), '| #terra:loose:', ' '.join(tag_loose))
say('present where the pack fills but NEVER replaced (not in any tag):', leftc)
say('junk: %d cells, ids %s, y %s' % (int(junk_cells.sum()), REPORT['junk']['ids'], REPORT['junk']['y_range']))
# what stays although the plan wants the cell empty or as the surface block (it would stick out of the new ground or sit in the airbase)
Yk = np.arange(ylo, yhi + 1)[:, None, None]
stick = ~L_nat[cur] & ((A == AIR) | (A == WATER) | ((A > 0) & (Yk == H))) & ~junktop
REPORT['not_replaced_at_or_above_surface'] = [[int(c + GX), int(a + ylo), int(b + GZ), names[cur[a, b, c]], int(H[b, c]), bool(F[b, c])] for a, b, c in zip(*np.nonzero(stick))]
say('blocks that stay at or above the planned surface (x, y, z, id, planned surface, in footprint):', REPORT['not_replaced_at_or_above_surface'][:40])
zz, xx = np.nonzero(dropped)
REPORT['left_alone_columns'] = [[int(a + GX), int(b + GZ), int(N0[b, a])] for b, a in zip(zz, xx)]
zz, xx = np.nonzero(floor_y > -999)
REPORT['cut_stopped_columns'] = [[int(a + GX), int(b + GZ), int(floor_y[b, a]), int(H[b, a])] for b, a in zip(zz, xx)]
say('columns whose cut stops at a sensitive level (x, z, level, planned surface):', REPORT['cut_stopped_columns'][:40])
say('columns left alone by the checks (x, z, ground y):', REPORT['left_alone_columns'][:40])
REPORT['cells_added_list'] = [[int(c + GX), int(y_), int(r + GZ), BLOCK[v] + ' <- #' + FILT[v], names[Vg[y_, r, c]]] for (y_, r, c), v in sorted(extra.items())]
say('cells added by the hazard pass:', REPORT['cells_added_list'])

# ------------------------------------------------------------------ functions
BUDGET_CH, BUDGET_VOL, BUDGET_CMD = 25000, 1000000, 400       # per function: changed cells, cells looked at, commands
def pack(us):                                         # whole tiles per function
    parts = []; cur_ = []; nch = vol = 0
    for cmds_, n_, v_ in us:
        if cur_ and (nch + n_ > BUDGET_CH or vol + v_ > BUDGET_VOL or len(cur_) + len(cmds_) > BUDGET_CMD):
            parts.append((cur_, nch, vol)); cur_ = []; nch = vol = 0
        cur_ = cur_ + cmds_; nch += n_; vol += v_
    if cur_: parts.append((cur_, nch, vol))
    return parts
FP = 'ab_'                                            # every function but the entry points start / reset carries this prefix (the earlier
                                                      # terrain pack has terra:wait and terra:p0..: none of this pack's steps may share a name with it)
OBJ, OBJ_RUN, OBJ_FL = 'abt', 'abt_run', 'abt_fl'     # scoreboard objectives of this pack
steps = []                                            # (name, commands, changed cells, volume)
for ph, tag_ in (('pre', 'a'), ('solid', 'b'), ('shape', 'c')):
    for i, (cmds_, n_, v_) in enumerate(pack(units[ph])): steps.append(('%s%s%d' % (FP, tag_, i), cmds_, n_, v_))
if road_cmds: steps.append((FP + 'road', road_cmds, len(ROAD), len(ROAD)))
for i in range(0, len(bio_cmds), 400): steps.append(('%sbio%d' % (FP, i // 400), bio_cmds[i:i + 400], 0, 0))
chunks = sorted({(cx_, cz_) for cx_ in range(xw >> 4, (GX1 >> 4) + 1) for cz_ in range(GZ >> 4, (GZ1 >> 4) + 1)} |
                {(cx_, cz_) for (x0, z0, x1, z1) in tpl['forceload'] for cx_ in range(x0 >> 4, (x1 >> 4) + 1) for cz_ in range(z0 >> 4, (z1 >> 4) + 1)})
holder = lambda c: 'c_%d_%d' % c
VER = hashlib.sha1(('\n'.join(allfill + [place_cmd] + torch_cmds + plants)).encode()).hexdigest()[:10]
fn = {}
# forceload: chunk by chunk, remembering which ones this run marked, so that only those are released afterwards; marked in small
# batches growing outward from the gate (525 chunks at once froze the lab server for 5.5 s, 70 at once for 2.7 s)
seed_c = ((WE - 8) >> 4, 4843 >> 4)
order = sorted(chunks, key=lambda c: (max(abs(c[0] - seed_c[0]), abs(c[1] - seed_c[1])), c))
load = ['execute store success score %s %s run forceload add %d %d' % (holder(c), OBJ_FL, c[0] * 16, c[1] * 16) for c in order]
LOAD_BATCH = 24
lparts = [load[i:i + LOAD_BATCH] for i in range(0, len(load), LOAD_BATCH)]
unload = ['execute if score %s %s matches 1 run forceload remove %d %d' % (holder(c), OBJ_FL, c[0] * 16, c[1] * 16) for c in chunks] + ['scoreboard objectives remove ' + OBJ_FL]
fn['start'] = [
    'execute if data storage terra:airbase {done:1b} run return run say [Airbase] Already built. Nothing to do.',
    'execute if score busy %s matches 1 run return run say [Airbase] Already running. Wait for the Done message.' % OBJ_RUN,
    'scoreboard objectives add %s dummy' % OBJ_RUN, 'scoreboard players set busy %s 1' % OBJ_RUN,
    'scoreboard objectives add %s dummy' % OBJ, 'scoreboard objectives add %s dummy' % OBJ_FL,
    'scoreboard players set tries %s 0' % OBJ, 'scoreboard players set tplok %s 0' % OBJ, 'scoreboard players set tpltry %s 0' % OBJ,
    'say [Airbase] Started (pack %s). Loading the area; this can take a minute.' % VER, 'function terra:%sl0' % FP]
for i, lp_ in enumerate(lparts):
    fn['%sl%d' % (FP, i)] = lp_ + ['schedule function terra:%s %dt replace' % (('%sl%d' % (FP, i + 1), 8) if i + 1 < len(lparts) else (FP + 'wait', 40))]
fn['reset'] = ['data remove storage terra:airbase done', 'scoreboard objectives remove ' + OBJ, 'scoreboard objectives remove ' + OBJ_RUN,
               'say [Airbase] Reset. /function terra:start checks everything again; terrain that is finished and the trees and grass are not laid twice.']
fn[FP + 'wait'] = ['scoreboard players set miss %s 0' % OBJ, 'scoreboard players add tries %s 1' % OBJ] + \
             ['execute unless loaded %d 70 %d run scoreboard players add miss %s 1' % (a * 16, b * 16, OBJ) for a, b in chunks] + [
    'execute if score miss %s matches 1.. if score tries %s matches ..180 run schedule function terra:%swait 20t replace' % (OBJ, OBJ, FP),
    'execute if score miss %s matches 1.. if score tries %s matches 181.. run function terra:%sgiveup' % (OBJ, OBJ, FP),
    'execute if score miss %s matches 0 run function terra:%sgo' % (OBJ, FP)]
# the floating rock-cutting wheels must be gone before anything is built (they hang over the road line; the owner removes them first)
WHEEL = 'offroad:borehead_contraption_entity'
WBOX = (BX - 2, 60, 4835, 24, 50, 45)                 # x, y, z, dx, dy, dz: the part of the mask under the wheel wall at x -1159
fn[FP + 'go'] = [
    'execute if entity @e[type=%s,x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d] run return run function terra:%swheels' % ((WHEEL,) + WBOX + (FP,)),
    'execute if data storage terra:airbase {terrain:1b} run say [Airbase] Area loaded. The terrain is already finished; checking the airbase.',
    'execute if data storage terra:airbase {terrain:1b} run return run function terra:%stpl' % FP,
    'say [Airbase] Area loaded. Building; this takes a minute or two.',
    'function terra:%s' % steps[0][0]]
fn[FP + 'wheels'] = unload + ['say [Airbase] STOPPED, nothing was changed: the floating rock-cutting wheels still hang over the road line (near x -1159, z 4845 to 4868). Remove them first, then run /function terra:start again.',
                         'scoreboard objectives remove ' + OBJ, 'scoreboard objectives remove ' + OBJ_RUN]
fn[FP + 'giveup'] = unload + ['say [Airbase] PROBLEM: the area did not finish loading after 3 minutes. Nothing was built. Run /function terra:start again.',
                         'scoreboard objectives remove ' + OBJ, 'scoreboard objectives remove ' + OBJ_RUN]
for i, (nm_, cmds_, n_, v_) in enumerate(steps):
    fn[nm_] = cmds_ + ['schedule function terra:%s 3t replace' % (steps[i + 1][0] if i + 1 < len(steps) else FP + 'tdone')]
fn[FP + 'tdone'] = ['data modify storage terra:airbase terrain set value 1b', 'schedule function terra:%stpl 3t replace' % FP]
# the airbase: placed once; the command fails silently inside a function when its area is not loaded, so check a block and retry
(px_, py_, pz_), pn_ = probes[0]
fn[FP + 'tpl'] = ['scoreboard players add tpltry %s 1' % OBJ,
             'execute if block %d %d %d %s run scoreboard players set tplok %s 1' % (px_, py_, pz_, pn_, OBJ),
             'execute unless score tplok %s matches 1 run %s' % (OBJ, place_cmd),
             'execute if block %d %d %d %s run scoreboard players set tplok %s 1' % (px_, py_, pz_, pn_, OBJ),
             'execute if score tplok %s matches 1 run schedule function terra:%spost 3t replace' % (OBJ, FP),
             'execute unless score tplok %s matches 1 if score tpltry %s matches ..14 run schedule function terra:%stpl 40t replace' % (OBJ, OBJ, FP),
             'execute unless score tplok %s matches 1 if score tpltry %s matches 15.. run function terra:%sfail' % (OBJ, OBJ, FP)]
fn[FP + 'fail'] = unload + ['say [Airbase] PROBLEM: the airbase structure could not be placed (the terrain is done). Run /function terra:start again or tell the admin.',
                       'scoreboard objectives remove ' + OBJ, 'scoreboard objectives remove ' + OBJ_RUN]
PER = 100
pparts = [plants[i:i + PER] for i in range(0, len(plants), PER)]
fn[FP + 'post'] = torch_cmds + ['schedule function terra:%s 3t replace' % (FP + 'v0' if pparts else FP + 'fin')]
for i, p in enumerate(pparts):                        # each plant step runs once per world (marker in command storage)
    fn['%sv%d' % (FP, i)] = ['schedule function terra:%s 3t replace' % ('%sv%d' % (FP, i + 1) if i + 1 < len(pparts) else FP + 'fin'),
                     'execute if data storage terra:airbase {plants%d:1b} run return 0' % i] + p + ['data modify storage terra:airbase plants%d set value 1b' % i]
nchk = len(probes) + len(TORCH)
fn[FP + 'fin'] = ['scoreboard players set ok %s 0' % OBJ] + \
            ['execute if block %d %d %d %s run scoreboard players add ok %s 1' % (*p_, n_, OBJ) for p_, n_ in probes] + \
            ['execute if block %d %d %d %s run scoreboard players add ok %s 1' % (q + (TORCH_STATE, OBJ)) for q in TORCH] + unload + [
    'execute if score ok %s matches %d run data modify storage terra:airbase done set value 1b' % (OBJ, nchk),
    'execute if score ok %s matches %d run data modify storage terra:airbase version set value "%s"' % (OBJ, nchk, VER),
    'execute if score ok %s matches %d run say [Airbase] Done. Self-check passed: %d of %d airbase blocks and %d of %d mega torches are in place.' % (OBJ, nchk, len(probes), len(probes), len(TORCH), len(TORCH)),
    'execute unless score ok %s matches %d run say [Airbase] PROBLEM: the self-check failed (%d checks expected; see /scoreboard players get ok %s). Tell the admin.' % (OBJ, nchk, nchk, OBJ),
    'execute if score ok %s matches %d run tellraw @a {"text":"[Airbase] Done.","color":"green"}' % (OBJ, nchk),
    'execute if score ok %s matches %d run scoreboard objectives remove %s' % (OBJ, nchk, OBJ),
    'scoreboard objectives remove ' + OBJ_RUN]
ncmd = sum(len(v) for v in fn.values())
assert max(len(v) for v in fn.values()) < 60000
os.makedirs(args.out, exist_ok=True)
zp = os.path.join(args.out, 'airbase_terrain.zip')
z_ = zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED)
tagj = lambda v: json.dumps({'replace': True, 'values': [{'id': k_, 'required': False} for k_ in v]})
def w(nm, data):
    zi = zipfile.ZipInfo(nm, (2026, 12, 24, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o644 << 16; z_.writestr(zi, data)
w('pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'Airbase in natural terrain with the yard road (%s)' % VER}}))
for nm, v in (('old', tag_old), ('open', tag_open), ('lplant', tag_lplant), ('loose', tag_loose), ('junk', junk_ids)): w('data/terra/tags/block/%s%s.json' % (TAGP, nm), tagj(v))
w('data/terra/tags/block/junk.json', tagj(junk_ids))   # the same list under the old name: read by the verify suite, used by no command of this pack
ns, nm = tpl['id'].split(':')
w('data/%s/structure/%s.nbt' % (ns, nm), open(tpl['file'], 'rb').read())
for k_, v in fn.items(): w('data/terra/function/%s.mcfunction' % k_, '\n'.join(v) + '\n')
z_.close()

# ------------------------------------------------------------------ plan2.npz, placement.json, report
RH = np.where(np.isnan(roadsurf), 0.0, roadsurf)      # surface height of the road cells (y + 1, or y + 0.5 on a bottom slab); 0 elsewhere
dr = np.where(roadcol & ~lampcol, 0.0, dist(roadcol & ~lampcol, 12) + 4.0)     # 0 on road cells, more than 4 everywhere else
np.savez(os.path.join(args.out, 'plan2.npz'), H=H, edit=edit, F=F, dr=dr, box=box, RH=RH, N0=N0, freeze=freeze, CEIL=CEILg, road=roadcol, lamp=lampcol,
         verge=verge, bank=bank, same=same, changed=ch.any(0), lowest=np.where(ch.any(0), ylo + np.argmax(ch, 0), -999))
json.dump({'template': {k_: tpl[k_] for k_ in ('id', 'pos', 'rotation', 'forceload', 'file', 'source')}, 'place_command': place_cmd,
           'megatorches': [[int(v) for v in q] for q in TORCH], 'megatorch_state': TORCH_STATE,
           'route': {'source': route_src, 'option': route_meta.get('option'), 'route_option': route_meta.get('option'), 'version': route_meta.get('version'),
                     'door_rows': route_meta.get('door_rows'), 'file_sha256': route_meta.get('file_sha256'), 'cells': len(ROAD), 'columns': int(roadcol.sum()),
                     'yard_strip_ok': strip_ok, 'keep_clear_boxes': len(KEEP_CLEAR), **{k_: route_meta.get(k_) for k_ in ('length', 'width', 'height_change', 'max_step', 'lamp_posts')}},
           'route_option': route_meta.get('option'),
           'probes': [[int(p_[0]), int(p_[1]), int(p_[2]), n_] for p_, n_ in probes], 'forceload_chunks': {'x': [chunks[0][0], chunks[-1][0]], 'z': [min(c[1] for c in chunks), max(c[1] for c in chunks)], 'count': len(chunks)},
           'version': VER}, open(os.path.join(args.out, 'placement.json'), 'w'), indent=1)
st = model_stats(H, edit)
REPORT.update(version=VER, commands=ncmd, functions=len(fn), steps=[(nm_, len(c_), n_, v_) for nm_, c_, n_, v_ in steps], largest_function=max(len(v) for v in fn.values()),
              fill_commands=stat, chunks_forced=len(chunks), trees=t1 + t2, grass_patches=g1, sea_plants=g2, terrain=st, y_range=[ylo, yhi], changed_cells=int(ch.sum()),
              road={'source': route_src, 'cells': len(ROAD)}, template=place_cmd, template_source=tpl['source'], megatorches=len(TORCH),
              H_range=[int(H[edit].min()), int(H[edit].max())], columns_cut=int((edit & (H < N0)).sum()), columns_filled=int((edit & (H > N0)).sum()))
json.dump(REPORT, open(os.path.join(args.out, 'gen_report.json'), 'w'), indent=1, default=str)
if args.debug:                                        # the predicted result of the terrain steps (before template, torches and plants), for comparing with a lab world
    pn = list(names); pix = dict(nid)
    pred = np.where(ch, tgt_id[A], cur).astype(np.int16)
    for (cx_, cy_, cz_, blk, kind) in ROAD:
        b_ = blk.split('[')[0]
        if b_ not in pix: pix[b_] = len(pn); pn.append(b_)
        if edit[cz_ - GZ, cx_ - GX]: pred[cy_ - ylo, cz_ - GZ, cx_ - GX] = pix[b_]
    np.savez_compressed(os.path.join(args.out, 'pred.npz'), pred=pred, ylo=ylo, yhi=yhi, changed=ch)
    pickle.dump(pn, open(os.path.join(args.out, 'pred.pkl'), 'wb'))
say('commands %d in %d functions; terrain steps %d (largest %d commands, most changed cells in one step %d); chunks forced %d' % (
    ncmd, len(fn), len(steps), max(len(c_) for _, c_, _, _ in steps), max(n_ for _, _, n_, _ in steps), len(chunks)))
say('steps over 3 blocks between edited columns: %d (max %d); rim against untouched ground: max %d, mean %.2f, over 3: %d of %d' % (
    st['steps_over_3_inside'], st['step_max_inside'], st['rim']['max'], st['rim']['mean'], st['rim']['over3'], st['rim']['pairs']))
say('wrote', zp, os.path.getsize(zp), 'bytes, version', VER)
