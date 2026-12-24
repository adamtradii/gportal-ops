#!/usr/bin/env python3
"""Airbase in natural terrain + the yard road -> datapack airbase_terrain.zip (one command: /function terra:start).

THE ONE LINE that makes the pack from a new world copy (a folder with region/ and entities/):
  python3 gen2.py --copy <copy folder> --out <empty folder>          (then rebuild.sh does the offline checks and lab_cycle.sh the lab run)

Inputs (defaults = the scratchpad of the airbase job, every path can be overridden):
  --copy DIR         world copy; the block array (--wide) and the vegetation file (--veg) are made from it in OUT/work, --entities = DIR/entities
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
import argparse, glob, gzip, hashlib, json, os, pickle, re, struct, subprocess, sys, zipfile, zlib
import numpy as np

S = '/tmp/claude-0/s/964308353904/scratchpad/'
ap = argparse.ArgumentParser()
ap.add_argument('--copy', default='', help='folder of a world copy (region/, entities/): the block array and the vegetation file are made from it, see above')
ap.add_argument('--wide', default=S + 'wc/wide')
ap.add_argument('--sch', default=S + 'sch')
ap.add_argument('--schematic', default=next(iter(sorted(glob.glob(S + 'sch/schematics/uploaded/*/military_airbase.nbt'))), ''))
ap.add_argument('--entities', default=S + 'fresh/entities')
ap.add_argument('--protected', default='/home/user/wt-audit/docs/airbase/protected.json')
ap.add_argument('--tunnels', default=S + 'tunnels/tunnels.json')
ap.add_argument('--route', default=S + 'road/routes.json')
ap.add_argument('--route-name', default='auto', help='option of the route file; auto = "combined" when it exists, else "yard"')
ap.add_argument('--no-road', action='store_true', help='build without the road even if the route file exists')
ap.add_argument('--template', default=S + 'template/final/placement.json',
                help='json of the pre-rotated structure (id, pos, rotation, forceload, file, proof); "none" = the built-in fallback')
ap.add_argument('--pad-strip', default='yes', help='yes = the strip x -1162..-1157, z 4837..4880 of the old slab beside the owner\'s yard is shaped as well (natural blocks only; nothing at x <= -1163)')
ap.add_argument('--veg', default=S + 'terra/veg.pkl.gz', help='natural vegetation of the two world copies (veg_source.py)')
ap.add_argument('--veglib', default=S + 'terra/veg_lib.pkl.gz', help='the vegetation file whose whole trees and natural pieces are copied to the new land; it stays the same from copy to copy, '
                'so a leaf more or less in a newer copy does not change the forest')
ap.add_argument('--rim-tint', default='yes', help='yes = the 4 x 4 biome cells that straddle the edge of the mask get their natural value back (biome values only, no block; lead 2026-12-24)')
ap.add_argument('--preview', default='', help='stop after the surface model and save H, coast, D to this .npz (for looking at the terrain only)')
ap.add_argument('--yard-strip-ok', default='true', help='road cells at x -1168..-1163 (the yard strip) are allowed (owner: "Road to my yard")')
ap.add_argument('--out', default=S + 'terra')
ap.add_argument('--debug', action='store_true')
args = ap.parse_args()
COPY = {}
if args.copy:                                         # make the two derived inputs from the copy (kept in OUT/work, made again when a region file differs)
    cp_ = os.path.abspath(args.copy); wk_ = os.path.join(os.path.abspath(args.out), 'work'); os.makedirs(wk_, exist_ok=True); here_ = os.path.dirname(os.path.abspath(__file__))
    tool_ = lambda *n: next(p for p in (os.path.join(here_, q) for q in n) if os.path.exists(p))
    COPY = {q: hashlib.sha256(open(os.path.join(cp_, 'region', q), 'rb').read()).hexdigest() for q in sorted(os.listdir(os.path.join(cp_, 'region'))) if q.endswith('.mca')}
    assert COPY and os.path.isdir(cp_ + '/entities'), 'no region files or no entities folder in ' + cp_
    args.entities, args.wide, args.veg = cp_ + '/entities', wk_ + '/wide', wk_ + '/veg.pkl.gz'; stamp_ = wk_ + '/made_from.json'
    if not (os.path.exists(stamp_) and json.load(open(stamp_)) == COPY and all(os.path.exists(q) for q in (args.wide + '.npz', args.wide + '.pkl', args.veg))):
        subprocess.run([sys.executable, tool_('world_array.py', 'airbase_world_array.py'), cp_ + '/region', args.wide], check=True)
        subprocess.run([sys.executable, tool_('veg_source.py', 'airbase_veg_source.py'), '--fresh', cp_ + '/region', '--out', args.veg], check=True)
        json.dump(COPY, open(stamp_, 'w'))
REPORT = {'built_from': {'copy': args.copy or args.wide, 'region_sha256': COPY}}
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

_q = np.load(args.wide + '.npz'); W = _q['W']; HIGH = _q['HI'] if 'HI' in _q.files else None; names, BE = pickle.load(open(args.wide + '.pkl', 'rb'))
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
LITTER = mc('snow vine') | {'biomesoplenty:yellow_maple_leaf_pile', 'biomesoplenty:orange_maple_leaf_pile', 'biomesoplenty:red_maple_leaf_pile'}      # may lie on the slab on the day of the run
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
def noise(sc, seed, wz=0, wx=0):
    r = np.random.default_rng(seed); u, v = np.clip((z - GZ + wz) / sc, 0, NZ / sc), np.clip((x - GX + wx) / sc, 0, NX / sc)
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
WHEEL = 'offroad:borehead_contraption_entity'         # the two walls of 48 floating rock-cutting wheels are gone since the copy of Dec 24 04:21 PT: the pack removes nothing any more
ents = read_entities(args.entities); pockets = []; ent_boxes = {}
if ents is None: say('WARNING: no entity files at', args.entities, '- entity freeze zones NOT derived')
for e in ents or []:
    i_ = e.get('id', ''); ex_, ey_, ez_ = (int(np.floor(v)) for v in e['Pos'])
    if not (VX0 <= ex_ <= VX1 and VZ0 <= ez_ <= VZ1): continue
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
say('parked / placed entities that make freeze zones:', REPORT['entity_zones'])
REPORT['wheels_in_the_copy'] = sum(1 for e in ents or [] if e.get('id') == WHEEL)
if REPORT['wheels_in_the_copy']: say('WARNING: the copy holds %d rock-cutting wheels; this build does not remove them, and the run stops when one is in the work area' % REPORT['wheels_in_the_copy'])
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
# The strip of the old slab right beside the owner's yard (x -1162..-1157, z 4837..4880) is frozen only because of the machine on the pad, which ends at x -1165.  In the strip itself
# stand natural blocks only, so it is shaped as well: one block down per column to the yard.  Left alone, the old slab would end there in a sheer dirt wall.  Nothing at x <= -1163 is
# touched.  A column is opened only when nothing that is not natural stands in or right beside it and no thing INSIDE the work area is the reason for the freeze.
PADSTRIP = box & (xi <= BX + 5) & (zi >= 4837) & (zi <= 4880)
own_col = built[60:].any(0) | (be_top >= 60); _in = np.where(own_col, 1, -999); _in[:, :BX - VX0] = -999
froz_in = maxfilt(_in, 8) > 0
for (x0, y0, z0, x1, y1, z1, what) in prot_boxes:
    if x1 >= BX and x0 <= GX1 and y1 >= 40: froz_in[max(0, z0 - 8 - VZ0):max(0, z1 + 9 - VZ0), max(0, x0 - 8 - VX0):max(0, x1 + 9 - VX0)] = True
beside_own = maxfilt(np.where(own_col, 1, -999), 1) > 0
pad_open = frozen0 & PADSTRIP & ~froz_in[pz, px] & ~beside_own[pz, px] if args.pad_strip == 'yes' else np.zeros((NZ, NX), bool)
CEILb = maxfilt(np.maximum(np.maximum(top_bm, top_bv), be_top), 1)[pz, px]        # what the opened columns must stay 4 above: things in or right beside the column
say('strip beside the yard: %d columns, %d of them opened for shaping' % (int(PADSTRIP.sum()), int(pad_open.sum())))
# which protected ids make them (blocks within 8 of a frozen column, y >= 40)
nearf = maxfilt(np.where(frozen0, 1, -999), 8)
nearw = np.zeros(Nw.shape, bool); nearw[pz, px] = nearf > 0
ids_ = {}
for i in np.unique(V[40:][built[40:] & nearw[None]]): ids_[names[i]] = int(((V[40:] == i) & built[40:] & nearw[None]).sum())
REPORT['freeze'] = {'columns_in_box': int(frozen0.sum()), 'by_rule': fz, 'protected_ids_within_8': dict(sorted(ids_.items(), key=lambda q: -q[1])[:25])}
say('freeze zones inside the box: %d columns' % int(frozen0.sum()), fz)
say('   protected blocks within 8 of them (y >= 40):', REPORT['freeze']['protected_ids_within_8'])

# ------------------------------------------------------------------ natural vegetation, plants and ground of the place (two world copies, see veg_source.py)
import collections
VEG = pickle.loads(gzip.open(args.veg, 'rb').read()) if args.veg and os.path.exists(args.veg) else None
SEEDN = SEEDG = None
if VEG:
    f_ = VEG['flora']['seed']; zs_, xs_ = GZ - f_['z0'], GX - f_['x0']            # the seed copy starts at x -1216: columns west of it are not needed
    SEEDN = np.full((NZ, NX), -1); SEEDG = np.full((NZ, NX), '', object); a0 = max(0, -xs_)
    SEEDN[:, a0:] = f_['top'][zs_:zs_ + NZ, a0 + xs_:xs_ + NX]
    SEEDG[:, a0:] = np.array([n_.split('[')[0] for n_ in f_['names']], object)[f_['ground'][zs_:zs_ + NZ, a0 + xs_:xs_ + NX]]
else: say('WARNING: no vegetation file at', args.veg)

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
    # land north and south of the hangars, running up to the apron of the base (until cycle 3 it fell off beside the runway, which left a
    # straight dry sand ditch along the fence); south of the runway's end it tapers off to the east
    side = 45 - 1.1 * np.clip(x + 1062, 0, None) + 12 * noise(19, 37) * ss((x + 1070) / 20)
    wing = np.minimum(np.minimum(z - 4672 + (x + 1162) * .22, 5084 - z + (x + 1162) * .1), side)
    coast = np.maximum(np.maximum(17 + nn - D, np.minimum(wing, 40) + nn * 1.2), (ds - dl * 1.25) * .6 - 60 * (dl > 70))
    wz, wx = 11 * noise(37, 31) + 4 * noise(15, 32), 11 * noise(41, 33) + 4 * noise(17, 34)      # warped coordinates: no square hills
    hill = PY + .6 + 2.4 * noise(52, 3, wz, wx) + 1.4 * noise(24, 4, wz, wx) + 3.2 * np.clip(noise(40, 6, wz, wx), 0, 1)
    land = 62.4 + (np.maximum(hill, 66) - 62.4) * ss(coast / 20)
    bed = 61.6 + np.maximum(coast, -60) * .6 + 1.2 * noise(12, 6)
    T = np.where(coast > 0, land, np.maximum(bed, 47))
    de = (dist(~can, 80) - 1).clip(0)                 # 0 in the columns next to fixed ground
    reach = np.clip(abs(E - T) * 2.0, 8, 8 + 30 * ss((ds - dl + 24) / 40))
    # where the untouched ground at the edge lies lower than the new land, its level runs on into the new land for 0 to 22 blocks (wavy), so
    # that no straight valley follows the old edge
    run_on = np.clip(9 + 17 * noise(33, 35) + 6 * noise(13, 36), 0, 22) * ss((T - E) / 3) * (E >= 62.5) * (coast > 0)
    H = E + (T - E) * ss((de - run_on).clip(0) / reach)
    # flat apron round the fence, then ease into the land; the distance is warped by noise so that the steps do not run parallel to the fence
    Dw = D + (4.5 * noise(23, 21) + 2.5 * noise(10, 22)) * ss((D - 4) / 7)
    H = PY + (H - PY) * ss((Dw - 4) / np.clip(abs(H - PY) * 1.6, 8, 22))
    # near untouched ground the original relief of the place shows through (at most 3 blocks up or down, gone 16 blocks inside)
    if SEEDN is not None:
        lift = np.clip(SEEDN - H, -3, 3) * (1 - ss(de / 16)) * (SEEDN >= 63) * (E >= 62.5) * ss((D - 8) / 8) * ss((dist(roadcol, 14) - 3) / 6)
        H = H + lift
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
# which part of coast and sea bed is gravel (more than half, as on the natural shore here) and where the beach stops, so that grass reaches the water.  Warped coordinates and a finer
# second noise: no straight cut between sand and gravel, no unbroken bright ring round the airbase
WARPZ, WARPX = 11 * noise(37, 31) + 4 * noise(15, 32), 11 * noise(41, 33) + 4 * noise(17, 34)
gnoise = noise(17, 7, WARPZ, WARPX) + .55 * noise(6, 47) + .5 * noise(3, 53); GRAVEL_FROM = -.05
beachy = noise(34, 48, WARPZ, WARPX) + .35 * noise(8, 49) > -.12
# natural gravel that ends at the edge of the mask runs on a few blocks into it (the original ground of the place shows where), so that no
# straight line between gravel and grass is left
_run = 5 + 11 * np.clip(noise(13, 43) + .55, 0, 1)
gpatch = box & ~F & (((x + 1162) <= _run) | ((GZ1 - z) <= _run)) & (SEEDG == 'minecraft:gravel') & (SEEDN >= 60) if VEG else np.zeros((NZ, NX), bool)
if VEG:                                               # gaps of one or two columns inside the patch belong to it (closing with the natural gravel outside)
    _gv = gpatch | (~box & (SEEDG == 'minecraft:gravel') & (SEEDN >= 60)); gpatch |= box & ~F & (((x + 1162) <= _run + 2) | ((GZ1 - z) <= _run + 2)) & (minfilt(maxfilt(np.where(_gv, 1, 0), 1, 0), 1) > 0)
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
    wet = tn & (H < SEA); beach = tn & (H <= 64) & (coast < 13) & (D > 5) & beachy
    gravp = tn & gpatch & (H >= SEA) & (H <= 69)
    grav = wet | beach | gravp
    top = np.where(grav, np.where((gnoise > GRAVEL_FROM) | gravp, GRAVEL, SAND), GRASS); sub = np.where(grav, top, DIRT)
    # rock faces: where the land steps 3 or more to a neighbour (the notch round the door apron, steep banks) bare stone, not grass
    Hn = np.where(edit, H, N0); step = np.zeros((NZ, NX), int); lowest_nb = Hn.copy()
    for dz_, dx_ in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        _nb = shift2(Hn, dz_, dx_, -999); step = np.maximum(step, np.abs(Hn - _nb) * (_nb > -999)); lowest_nb = np.where(_nb > -999, np.minimum(lowest_nb, _nb), lowest_nb)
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
    # the open side of a rock face is stone all the way down: no band of old slab grass and dirt in it
    A[b(rock & ~same) & (Y > lowest_nb) & (Y < H) & np.isin(cur, [nid[q] for q in ('minecraft:grass_block', 'minecraft:dirt') if q in nid])] = CORE
    # unchanged columns: only bits of natural ground left floating above the surface go
    A[b(same) & (Y > H) & (Y > SEA) & L_ground[cur]] = AIR
    A[b(same) & (Y > H + 1) & lantern_g[ylo:yhi + 1]] = AIR        # a pumpkin lantern of the old slab that hangs in the air (made junk below)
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
bank = frozen0 & (cheb(roadcol, 3) | pad_open)        # freeze-zone columns that are opened: beside the road for its banks, and the strip beside the yard
exempt = roadcol | bank                               # not subject to the vertical clearance rule (the owner approved the road up to the pad)
dropped = np.zeros((NZ, NX), bool); why = {}; road_haz = {}
for rnd in range(6):
    frozen = (frozen0 & ~bank) | dropped
    can = box & ~frozen & ~roadcol
    H, coast, verge, nbnd = surface(can)
    if args.preview:
        np.savez(args.preview, H=H, coast=coast, D=D, can=can, road=roadcol, F=F, box=box, N0=N0, SEEDN=SEEDN); say('preview saved', args.preview); sys.exit(0)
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
        bad = edit & ~exempt & (low < CEILg + 4) | edit & bank & ~roadcol & (low < CEILb + 4)      # too close above something protected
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
# 1b. ground that the plan leaves as it is, but that must be there: the last 4 blocks of every finished column (under the airbase y 65..68, under a road the 3 blocks below it).  In the
#     copy it is solid, so these commands change nothing there; a hole that somebody digs between the copy and the run is filled up again.
fin_top = np.where(F, PY - 1, np.where(roadcol, roadbot - 1, H)); _Y = np.arange(ylo, yhi + 1)[:, None, None]
hold = edit[None] & (_Y <= fin_top) & (_Y >= fin_top - np.where(roadcol, 2, 3)) & L_ground[cur] & ~ch
hold &= box[None]                                     # the yard strip keeps to its list
HOLDB = {'dirt': hold & ~((_Y == fin_top) & (~F & ~roadcol) & np.isin(cur, [nid[q] for q in ('minecraft:grass_block', 'minecraft:stone', 'minecraft:gravel', 'minecraft:sand') if q in nid]))}
for q in ('grass_block', 'stone', 'gravel', 'sand'): HOLDB[q] = hold & (_Y == fin_top) & (~F & ~roadcol) & (cur == nid['minecraft:' + q])
hold_n = 0
for (ra, rb_, ca, cb) in tiles:
    out = []; vol = 0
    for q in ('dirt', 'stone', 'gravel', 'sand', 'grass_block'):
        m_ = HOLDB[q][:, ra:rb_ + 1, ca:cb + 1]
        for (y0, y1, r, c, r2, c2) in tile_boxes(m_, m_):
            out.append('fill %d %d %d %d %d %d minecraft:%s replace #terra:%sopen' % (GX + c + ca, y0 + ylo, GZ + r + ra, GX + c2 + ca, y1 + ylo, GZ + r2 + ra, q, TAGP)); vol += (y1 - y0 + 1) * (r2 - r + 1) * (c2 - c + 1)
    if out: units['solid'].append((out, 0, vol)); hold_n += len(out)
stat['ground that must be there (no change in the copy)'] = hold_n
# 2. the new shape, tile by tile: clear above the surface (top down), water, then the soil layers, sand and gravel on their finished
#    foot, grass last.  A tile is finished within one game tick.
emit((AIR, WATER, DIRT, FILLD, SAND, GRAVEL, GRASS), 'shape', topdown=(AIR, WATER))
# 2b. the place of the airbase once more, whole: nothing natural (a plant, a leaf pile, snow, a fallen block) may be left at y 69..101, whatever the copy held there
AB_Y1 = PY + A3.shape[0] - 1
ab_boxes = []; _cov = F.copy()
for r in range(NZ):
    c = 0
    while c < NX:
        if not _cov[r, c]: c += 1; continue
        c2 = c
        while c2 + 1 < NX and _cov[r, c2 + 1]: c2 += 1
        r2 = r
        while r2 + 1 < NZ and _cov[r2 + 1, c:c2 + 1].all() and (c2 - c + 1) * (r2 - r + 2) * (AB_Y1 - PY + 1) <= 32768: r2 += 1
        _cov[r:r2 + 1, c:c2 + 1] = False; ab_boxes.append((c + GX, r + GZ, c2 + GX, r2 + GZ)); c = c2 + 1
assert sum((a1 - a0 + 1) * (b1 - b0 + 1) for a0, b0, a1, b1 in ab_boxes) == int(F.sum())
for a0, b0, a1, b1 in ab_boxes: units['shape'].append((['fill %d %d %d %d %d %d minecraft:air replace #terra:%srest' % (a0, PY, b0, a1, AB_Y1, b1, TAGP)], 0, (a1 - a0 + 1) * (b1 - b0 + 1) * (AB_Y1 - PY + 1)))      # `rest` = `old` without air: nearly every cell is air already and is passed over at once
SKY = 200                                             # the empty sky that the place of the airbase is compared with before it is laid
if HIGH is not None:
    _h = HIGH[ZN - AZ:ZN - AZ + A3.shape[2], WE - AX:XE + 1 - AX]; assert _h.min() > SKY + AB_Y1 - PY, ('something stands in the sky over the airbase', int(_h.min()))
else: say('WARNING: the block array does not say what stands above y 191')
stat['place of the airbase cleared whole'] = len(ab_boxes)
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
# 4. biomes: values only, no block.  They decide the colour of grass, leaves and water in the game.  The earlier grassland pack had set the whole
#    slab to plains (y 56..135, x -1164..-985, z 4568..5107), so today the golden autumn grass of the pumpkin patch and the aspen glade ends in a
#    straight green line.  The new land gets the natural biome of the place back (still stored in the copy above y 136 and below y 56), carried on
#    where there was sea; near the base it changes to plains along a wavy line.  The cells that straddle the edge of the mask (columns x -1164 and
#    -1163, rows z 4568, 4569 and 5105..5107 lie outside) hold plains from the same earlier pack: they get exactly their own natural value back.
BMP = VEG['biome']; BN = BMP['names']
CX0_, CZ0_ = -1164, 4568                              # origin of the first 4 x 4 cell that touches the mask
CNX, CNZ = (GX1 - CX0_) // 4 + 1, (GZ1 - CZ0_) // 4 + 1
_bz, _bx = (CZ0_ - BMP['z0']) // 4, (CX0_ - BMP['x0']) // 4
bnat = BMP['natural'][_bz:_bz + CNZ, _bx:_bx + CNX].astype(int); btoday = BMP['today'][_bz:_bz + CNZ, _bx:_bx + CNX].astype(int)
WOODS = ('biomesoplenty:coniferous_forest', 'biomesoplenty:pumpkin_patch', 'biomesoplenty:aspen_glade')
OCEANS = ('minecraft:cold_ocean', 'minecraft:deep_cold_ocean')
for n_ in ('minecraft:plains', 'minecraft:beach', 'minecraft:cold_ocean') + WOODS: assert n_ in BN, n_
def cellstat(a, f):                                   # statistic of the mask columns inside every cell (nan outside the mask)
    p = np.full((CNZ * 4, CNX * 4), np.nan); r0, c0 = GZ - CZ0_, BX - CX0_
    q = a[:, BX - GX:].astype(float); p[r0:r0 + q.shape[0], c0:c0 + q.shape[1]] = q
    return f(p.reshape(CNZ, 4, CNX, 4).transpose(0, 2, 1, 3).reshape(CNZ, CNX, 16))
import warnings
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    topc0 = np.take_along_axis(A, np.clip(H - ylo, 0, A.shape[0] - 1)[None], 0)[0]
    c_n = cellstat(np.ones((NZ, NX)), lambda q: np.isfinite(q).sum(2))
    c_h = cellstat(np.where(F, PY, H), lambda q: np.nanmedian(q, 2)); c_d = cellstat(D, lambda q: np.nanmean(q, 2)); c_x = cellstat(x, lambda q: np.nanmean(q, 2))
    c_sand = cellstat((topc0 == SAND) | (topc0 == GRAVEL), lambda q: np.nanmean(q, 2)); c_thr = cellstat(12 + 9 * noise(29, 41) + 6 * noise(12, 42), lambda q: np.nanmean(q, 2)).clip(6, 24) + np.random.default_rng(46).uniform(-5, 5, (CNZ, CNX))      # the last part: one cell more or less from row to row, no straight line
    c_j = cellstat(9 * noise(31, 44) + 4 * noise(13, 45), lambda q: np.nanmean(q, 2))
isw = np.isin(bnat, [BN.index(n_) for n_ in WOODS]); jj, ii = np.nonzero(isw)
fullnat = BMP['natural']; jj, ii = np.nonzero(np.isin(fullnat, [BN.index(n_) for n_ in WOODS])); jj, ii = jj - _bz, ii - _bx; vv = fullnat[jj + _bz, ii + _bx].astype(int)
near_wood = np.zeros((CNZ, CNX), int)
for r_ in range(CNZ):                                 # the nearest natural wood, along the rows rather than across them
    c_ = np.arange(CNX); q_ = np.abs(ii[None] - c_[:, None]) + 2.6 * np.abs(jj[None] - (r_ + np.nan_to_num(c_j[r_]) / 4)[:, None]); near_wood[r_] = vv[q_.argmin(1)]
near_wood = np.where(isw, bnat, near_wood)
b_plain, b_beach, b_sea = BN.index('minecraft:plains'), BN.index('minecraft:beach'), BN.index('minecraft:cold_ocean')
bsoll = np.where((c_d < c_thr) | (c_x > -1046), b_plain, near_wood)
bsoll = np.where((c_sand >= .5) & (c_h >= 61) & (c_d > 5), np.where(np.isin(bnat, [BN.index('biomesoplenty:gravel_beach')]) & (c_x < -1140), bnat, b_beach), bsoll)
bsoll = np.where(c_h < 61, np.where(np.isin(bnat, [BN.index(n_) for n_ in OCEANS]), bnat, b_sea), bsoll)
whole = c_n == 16                                     # cells that lie completely inside the mask
rimcell = (c_n > 0) & ~whole
RIM_TINT = str(args.rim_tint).lower() in ('1', 'true', 'yes')
rimset = rimcell & (btoday == b_plain) & (bnat != b_plain)      # plains today, something else stored above and below in the same column
bsoll = np.where(whole, bsoll, np.where(RIM_TINT & rimset, bnat, btoday))       # straddling cells: the natural value (switch) or left as they are
bio_cmds = []
BIO_Y = (56, 135)                                     # exactly the heights where the earlier pack stored plains
_cxb, _czb = (np.arange(CNX) * 4 + CX0_) >> 4, (np.arange(CNZ) * 4 + CZ0_) >> 4
for czv in np.unique(_czb):                           # one command per chunk and biome: every chunk is re-written (and sent to players) as rarely as possible
    for cxv in np.unique(_cxb):
        rs, cs = np.nonzero(_czb == czv)[0], np.nonzero(_cxb == cxv)[0]; sub_ = bsoll[rs[0]:rs[-1] + 1, cs[0]:cs[-1] + 1]; old_ = btoday[rs[0]:rs[-1] + 1, cs[0]:cs[-1] + 1]
        for v_ in np.unique(sub_[sub_ != old_]):
            for r, c, r2, c2 in rects((sub_ == v_) & (sub_ != old_)):
                bio_cmds.append('fillbiome %d %d %d %d %d %d %s' % (CX0_ + (cs[0] + c) * 4, BIO_Y[0], CZ0_ + (rs[0] + r) * 4, CX0_ + (cs[0] + c2) * 4 + 3, BIO_Y[1], CZ0_ + (rs[0] + r2) * 4 + 3, BN[v_]))
stat['fillbiome'] = len(bio_cmds)
bmap = np.repeat(np.repeat(bsoll, 4, 0), 4, 1)[GZ - CZ0_:GZ - CZ0_ + NZ, BX - CX0_:BX - CX0_ + (GX1 - BX + 1)]        # biome of every column of the box
zone = np.full((NZ, NX), -1); zone[:, BX - GX:] = bmap
allfill = [q for ph in ('pre', 'solid', 'shape') for u in units[ph] for q in u[0]] + road_cmds + bio_cmds
xw = int(xi[edit].min())
_m4 = np.zeros((NZ, NX), bool); _m4[:, BX - GX:] = True
for q in allfill:                                     # hard limits of fill / fillbiome inside a function, and the mask once more
    p = q.split(); a = [int(v) for v in p[1:7]]
    if p[0] == 'fill':
        v = np.prod([a[i + 3] - a[i] + 1 for i in range(3)]); assert 0 < v <= 32768, (v, q)
        assert xw <= a[0] <= a[3] <= GX1 and GZ <= a[2] <= a[5] <= GZ1, q
        assert p[8] == 'replace' and p[9].startswith('#terra:' + TAGP), q
        assert edit[a[2] - GZ:a[5] - GZ + 1, a[0] - GX:a[3] - GX + 1].all(), ('a fill box covers a column outside the mask', q)
    else:
        qv = np.prod([(a[i + 3] // 4 * 4) - (a[i] // 4 * 4) + 1 for i in range(3)]); assert 0 < qv <= 32768, (qv, q)
        lim = 0 if not RIM_TINT else 3
        assert BX - (2 if RIM_TINT else 0) <= a[0] <= a[3] <= GX1 + lim and GZ - (2 if RIM_TINT else 0) <= a[2] <= a[5] <= GZ1 + lim, ('a biome box reaches outside the mask', q)
say('fill commands by kind:', stat)
REPORT['biomes'] = {'cells_by_biome': {BN[v_]: int((bsoll[whole] == v_).sum()) for v_ in np.unique(bsoll[whole])}, 'commands': len(bio_cmds), 'rim_cells_set': int((rimcell & (bsoll != btoday)).sum()),
                    'rim_tint': RIM_TINT}
say('biomes:', REPORT['biomes'])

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

# ------------------------------------------------------------------ the finished world without plants: what is where (ids only)
fnames = list(names); fix_ = dict(nid)
def fid(n):
    n = n.split('[')[0]
    if n not in fix_: fix_[n] = len(fnames); fnames.append(n)
    return fix_[n]
Wf = Vg.astype(np.int16).copy()
Wf[ylo:yhi + 1] = np.where(ch, tgt_id[A], cur)
for (cx_, cy_, cz_, blk, kind) in ROAD:
    if edit[cz_ - GZ, cx_ - GX]: Wf[cy_, cz_ - GZ, cx_ - GX] = fid(blk)
_sp = np.array([fid(n_) for n_ in SP] + [0], np.int16); _zs, _xs = slice(ZN - GZ, ZN - GZ + A3.shape[2]), slice(WE - GX, XE + 1 - GX)
for sy_ in range(A3.shape[0]):
    t_ = A3[sy_].T[:, ::-1]; v_ = Wf[PY + sy_, _zs, _xs]; Wf[PY + sy_, _zs, _xs] = np.where(t_ >= 0, _sp[t_], v_)
for (tx_, ty_, tz_) in TORCH: Wf[ty_, tz_ - GZ, tx_ - GX] = fid(TORCH_STATE)
AIRF = np.array([nid[n_] for n_ in AIRS if n_ in nid]); id_water = nid['minecraft:water']; id_grass = nid['minecraft:grass_block']; id_stone = nid['minecraft:stone']
_sg = np.array([(n_ in names and bool(L_surf[nid[n_]])) or not (n_ in AIRS or n_ in FLUID or n_ in WPLANT or n_ in LPLANT or n_ in LICHEN) for n_ in fnames])
gtop = topmost(_sg[Wf]).astype(int)                   # top solid block of every column of the finished world
surf_id = np.take_along_axis(Wf, gtop[None].clip(0), 0)[0]

# ------------------------------------------------------------------ plants: real ones, copied cell by cell
# Every tree is a tree that stands or stood in this wood: first the halves that the old slab cut off are given back to the trees that still stand
# at its edge, then the original trees of the place (from the terrain the game regenerates from the seed) return to their places, then the new land
# where there was sea gets trees of the neighbouring wood.  Nothing is random at run time, so the lab run and the real run give the same result.
rng = np.random.default_rng(4861)
inmask = lambda x_, z_: BX <= x_ <= GX1 and GZ <= z_ <= GZ1
kc = np.zeros((NZ, NX), bool)
for (x0, y0, z0, x1, y1, z1) in KEEP_CLEAR: kc[z0 - GZ:z1 - GZ + 1, x0 - GX:x1 - GX + 1] = True
frozen_col = (box & ~edit) | PADSTRIP                 # beside the owner's machine: grass only
novg = ~box | (D < 6.5) | roadcol | kc | frozen_col   # no part of a tree in or above these columns
droad = dist(roadcol, 16)
dw = D + 6 * noise(23, 51) + 3 * noise(9, 52); west = x - BX
dens = ss((dw - 9) / 17) * (1 - .5 * ss((west - 25) / 55)) * ss((droad - 2) / 5)        # share of the natural number of trees: thin near the base, full at the old wood
hmax = np.where(dw < 15, 8, np.where(dw < 25, 14, np.where(dw < 38, 24, 45)))
dens = np.where((zone == b_plain) & (D < 24), dens * .5, dens)
state_of = {}; tree_of = {}                           # (x, y, z) -> state, -> number of the tree
placed = []                                           # one record per tree
rimset = {(q[0], q[1], q[2]): q[3] for q in VEG['rim']}
isair = np.zeros(len(fnames) + 1, bool); isair[AIRF] = True
def free_at(x_, y_, z_): return isair[Wf[y_, z_ - GZ, x_ - GX]]
def put_tree(cells, why_, kind_, trunk=None, min_share=.55, trim=False):
    """cells: [(x, y, z, state, is_log)].  Places what is free; refuses when a log is blocked or too much of the crown is lost.
    trim: parts over a road, a keep-clear box or beside the base are left out instead (a tree that reaches over the edge of the clearing)."""
    logs = []; lv = []; lost = 0; nl = 0
    for x_, y_, z_, st_, lg in cells:
        if not inmask(x_, z_): continue
        r, c = z_ - GZ, x_ - GX
        if novg[r, c]:
            if lg and not trim: return None
            if not lg: lost += 1; nl += 1
            continue
        if y_ <= gtop[r, c]:
            if not lg: lost += 1; nl += 1
            continue                                  # below the new ground
        if not free_at(x_, y_, z_): 
            if lg: return None
            lost += 1; nl += 1; continue
        k_ = (x_, y_, z_); has = state_of.get(k_)
        if lg:
            if has and '_log' in has: return None
            logs.append((k_, st_))
        else:
            nl += 1
            if has: lost += 1
            else: lv.append((k_, st_))
    if nl and (nl - lost) / nl < min_share: return None
    n_ = len(placed)
    for k_, st_ in logs + lv: state_of[k_] = st_; tree_of[k_] = n_
    placed.append({'why': why_, 'kind': kind_, 'trunk': trunk, 'logs': len(logs), 'leaves': len(lv)})
    return n_
def logs_down(cells, tcols, base_y):                  # the trunk of a tree at a fixed height reaches down to the new ground
    out = []
    for (tx_, tz_, st_) in tcols:
        if inmask(tx_, tz_):
            for y_ in range(gtop[tz_ - GZ, tx_ - GX] + 1, base_y): out.append((tx_, y_, tz_, st_, True))
    return cells + out
is_lg = lambda s_: s_.split('[')[0].endswith('_log')
def world_cells(t_): return [(t_['x'] + dx_, t_['y'] + dy_, t_['z'] + dz_, s_, is_lg(s_)) for dy_, dz_, dx_, s_ in t_['cells']]
seeds = [t_ for t_ in VEG['trees'] if t_['src'] == 'seed' and t_['leaf']]; olds = [t_ for t_ in VEG['trees'] if t_['src'] == 'fresh' and t_['leaf']]
within8 = lambda x_, z_: BX - 8 <= x_ <= GX1 + 8 and GZ - 8 <= z_ <= GZ1 + 8
kind_of = lambda t_: '%s / %s' % (t_['log'].split(':')[1], (t_['leaf'] or '-').split(':')[1])
covered = set(); inside_seed = []; cnt = collections.Counter(); unmatched = []
for t_ in seeds:                                      # 1a. original trees standing across the edge whose outer half still stands
    wc_ = world_cells(t_); ins = [q for q in wc_ if inmask(q[0], q[2])]
    if not ins: continue
    outs = [q for q in wc_ if not inmask(q[0], q[2])]
    if not outs: inside_seed.append(t_); continue
    o8 = [q for q in outs if within8(q[0], q[2])]; hit = sum(1 for q in o8 if rimset.get(q[:3], '').split('[')[0] == q[3].split('[')[0])
    if hit < 3 or hit / max(1, len(o8)) < .5: cnt['original tree across the edge, outer half gone or different: left out'] += 1; continue
    low = [(q[0], q[2], q[3]) for q in wc_ if q[4] and q[1] == t_['y']]
    got = put_tree(logs_down(wc_, low, t_['y']), 'completed (original)', kind_of(t_), (t_['x'], t_['y'], t_['z']), min_share=.2, trim=all(not novg[q[1] - GZ, q[0] - GX] for q in low if inmask(q[0], q[1])))
    if got is not None:
        cnt['completed from the original'] += 1; covered |= {q[:3] for q in o8}
    else: unmatched.append((t_['x'], t_['y'], t_['z'], kind_of(t_), len(ins)))
for t_ in olds:                                       # 1b. trees outside the edge whose crown was cut: the missing side is the mirror image of the standing side
    wc_ = world_cells(t_); near_ = [q for q in wc_ if q[0] == BX - 1 or (q[2] == GZ1 + 1 and q[0] >= BX)]
    if not near_: continue
    if sum(1 for q in wc_ if q[:3] in covered) > .3 * len([q for q in wc_ if within8(q[0], q[2])]): continue
    if t_['h'] < 4 or not t_['ground'] in ('minecraft:dirt', 'minecraft:grass_block', 'minecraft:rooted_dirt'): cnt['branch stubs without a trunk'] += 1; continue
    two = 1 if t_['tw'] == 4 else 0
    if t_['x'] < BX: ax_ = 2 * t_['x'] + two; new_ = [(ax_ - q[0], q[1], q[2], q[3], False) for q in wc_ if not q[4] and 2 * q[0] < ax_]
    else: ax_ = 2 * t_['z'] + two; new_ = [(q[0], q[1], ax_ - q[2], q[3], False) for q in wc_ if not q[4] and 2 * q[2] > ax_]
    new_ = [q for q in new_ if inmask(q[0], q[2])]
    if new_ and put_tree(new_, 'completed (mirror)', kind_of(t_), (t_['x'], t_['y'], t_['z']), min_share=.1) is not None: cnt['completed by mirroring the standing side'] += 1
def base_ok(cols):                                    # the trunk stands on grass, on ground that is level within 2 blocks
    gs = []
    for (tx_, tz_) in cols:
        if not inmask(tx_, tz_): return None
        r, c = tz_ - GZ, tx_ - GX
        if novg[r, c] or surf_id[r, c] != id_grass or gtop[r, c] <= SEA: return None
        gs.append(gtop[r, c])
    return min(gs) if max(gs) - min(gs) <= 2 else None
trunks = []                                           # (x, z, thick) of the trees set inside
def far_enough(tx_, tz_, gap): return all((tx_ - a_) ** 2 + (tz_ - b_) ** 2 >= gap * gap for a_, b_ in trunks)
iso = {}
VEGLIB = pickle.loads(gzip.open(args.veglib, 'rb').read()) if os.path.exists(args.veglib) else VEG      # fixed library: the forest does not change with a leaf in the newest copy
for t_ in VEGLIB['trees']:                            # whole trees with a crown of their own: the ones that may be copied to other places
    if t_['touch'] or t_['cut'] or not t_['leaf'] or t_['n'] < 4 or t_['h'] < 2: continue
    if t_['tw'] not in (1, 4) or t_['ground'] not in ('minecraft:dirt', 'minecraft:grass_block'): continue
    z_ = {'fir_log': 0, 'birch_log': 2, 'maple_log': 1, 'oak_log': 1}.get(t_['log'].split(':')[1])
    if z_ is None: continue
    if t_['log'] == 'biomesoplenty:maple_log' and 'yellow' in t_['leaf']: z_ = 2
    iso.setdefault(BN.index(WOODS[z_]), []).append(t_)
say('natural trees that may be copied, by wood:', {BN[k_]: len(v_) for k_, v_ in iso.items()})
def turned(t_, k, m):                                 # the tree turned by k quarter turns and mirrored
    o = []
    for dy_, dz_, dx_, s_ in t_['cells']:
        a_, b_ = dx_, dz_
        if m: a_ = -a_
        for _ in range(k): a_, b_ = -b_, a_
        if k % 2 and 'axis=' in s_: s_ = s_.replace('axis=x', 'axis=#').replace('axis=z', 'axis=x').replace('axis=#', 'axis=z')
        o.append((dy_, b_, a_, s_))
    low = [(q[2], q[1]) for q in o if q[0] == 0 and is_lg(q[3])]; ox, oz = min(q[0] for q in low), min(q[1] for q in low)
    return [(q[0], q[1] - oz, q[2] - ox, q[3]) for q in o]
def plant(t_, tx_, tz_, why_, k=0, m=False):
    cs = turned(t_, k, m) if (k or m) else t_['cells']; low = [(tx_ + q[2], tz_ + q[1]) for q in cs if q[0] == 0 and is_lg(q[3])]
    g_ = base_ok(low)
    if g_ is None: return False
    if not all(inmask(tx_ + q[2], tz_ + q[1]) for q in cs): return False          # the whole crown stays inside the mask (no crown is cut at the edge)
    if any(('_log' in state_of.get((a_, g_ + 1, b_), '')) for a_, b_ in low): return False
    if put_tree([(tx_ + dx_, g_ + 1 + dy_, tz_ + dz_, s_, is_lg(s_)) for dy_, dz_, dx_, s_ in cs], why_, kind_of(t_), (tx_, g_ + 1, tz_)) is None: return False
    trunks.append((tx_, tz_)); return True
order_ = rng.permutation(len(inside_seed))
for i_ in order_:                                     # 2. the original trees of the place, on the new ground
    t_ = inside_seed[i_]; tx_, tz_ = t_['x'], t_['z']; r, c = tz_ - GZ, tx_ - GX
    if t_['ground'] not in ('minecraft:dirt', 'minecraft:grass_block') or novg[r, c] or zone[r, c] < 0: continue
    if rng.random() > dens[r, c]: cnt['original trees left out (thinned towards the base)'] += 1; continue
    if t_['h'] > hmax[r, c]:                          # near the base only low ones: another natural tree of the same wood in its place
        cand = [q for q in iso.get(zone[r, c], []) if q['h'] <= hmax[r, c] and q['log'] == t_['log']]
        if cand and plant(cand[int(rng.integers(len(cand)))], tx_, tz_, 'original place, lower tree', int(rng.integers(4)), bool(rng.integers(2))): cnt['original places with a lower tree'] += 1
        continue
    if plant(t_, tx_, tz_, 'original'): cnt['original trees set back'] += 1
RATE = {BN.index(WOODS[0]): 10.1 / 256, BN.index(WOODS[1]): 6.1 / 256, BN.index(WOODS[2]): 3.2 / 256}          # natural trees per column (Biomes O' Plenty placed features: count per chunk)
newland = box & ~F & (gtop > SEA) & (surf_id == id_grass) & ((SEEDN < 63) | ~np.isin(SEEDG, ['minecraft:grass_block', 'minecraft:dirt'])) & ~novg
for zv in sorted(RATE):                               # 3. the new land that was sea or beach
    zz, xx = np.nonzero(newland & (zone == zv))
    if not len(zz): continue
    want = rng.poisson(RATE[zv] * dens[zz, xx].sum()); got = 0
    pr = dens[zz, xx] / dens[zz, xx].sum()
    for i_ in rng.choice(len(zz), size=min(len(zz), want * 6), p=pr, replace=True) if want else []:
        if got >= want: break
        tx_, tz_ = int(xx[i_]) + GX, int(zz[i_]) + GZ; hm = hmax[zz[i_], xx[i_]]
        cand = [q for q in iso.get(zv, []) if q['h'] <= hm]
        if not cand: continue
        t_ = cand[int(rng.integers(len(cand)))]
        if not far_enough(tx_, tz_, 6 if t_['h'] >= 20 else 4): continue
        if plant(t_, tx_, tz_, 'copied to new land', int(rng.integers(4)), bool(rng.integers(2))): got += 1
    cnt['copied to new land (%s)' % BN[zv].split(':')[1]] = got
# 4. along the old edge: more small and middle-sized trees of the same wood, trunk 1 to 10 blocks from the edge, until the first columns inside carry about as
#    many crowns as the last ones outside
def tree_cols():
    m_ = np.zeros((NZ, NX), bool)
    for k_ in state_of: m_[k_[2] - GZ, k_[0] - GX] = True
    return m_
_tl = lut(is_tree); out_tree = _tl[V[:, :, :]].any(0)                                    # [z, x] over the work volume
def smooth_rows(v_, n_):                              # running mean over 2 n + 1 rows, ignoring nan
    w_ = np.isfinite(v_).astype(float); k_ = np.ones(2 * n_ + 1); return np.convolve(np.nan_to_num(v_), k_, 'same') / np.maximum(1e-9, np.convolve(w_, k_, 'same'))
def edge_fill(side):
    """side 'w': rows z along x -1162;  side 's': columns x along z 5104 (only where there is wood on both sides)"""
    got = 0
    for round_ in range(60):
        it = tree_cols()
        if side == 'w':
            oc = smooth_rows(out_tree[OZ:OZ + NZ, BX - 6 - VX0:BX - VX0].mean(1).astype(float), 9)
            land_ = (gtop[:, BX - GX:BX - GX + 6] > SEA) & ~novg[:, BX - GX:BX - GX + 6]
            ic = smooth_rows(np.where(land_.any(1), (it[:, BX - GX:BX - GX + 6] & land_).sum(1) / np.maximum(1, land_.sum(1)), np.nan), 9)
        else:
            oc = smooth_rows(out_tree[GZ1 + 1 - VZ0:GZ1 + 7 - VZ0, OX:OX + NX].mean(0).astype(float), 9)
            land_ = (gtop[NZ - 6:] > SEA) & ~novg[NZ - 6:]
            ic = smooth_rows(np.where(land_.any(0), (it[NZ - 6:] & land_).sum(0) / np.maximum(1, land_.sum(0)), np.nan), 9)
        need_ = np.clip(oc * .86 - ic, 0, None); need_[need_ < .03] = 0
        if need_.sum() <= 0: break
        tries = rng.choice(len(need_), size=160, p=need_ / need_.sum()); hit_ = False; used_ = []
        for t0_ in tries:
            if any(abs(t0_ - u_) < 20 for u_ in used_): continue                     # one tree per place and round, then measure again
            off = int(rng.integers(1, 11))
            r, c = (t0_, BX - GX + off) if side == 'w' else (NZ - 1 - off, t0_)
            if not (0 <= r < NZ and BX - GX <= c < NX) or zone[r, c] not in iso or novg[r, c]: continue
            cand = [q for q in iso[zone[r, c]] if (4 if zone[r, c] == BN.index(WOODS[0]) else 2) <= q['h'] <= 24]     # in the autumn woods mostly bushes, as there
            t_ = cand[int(rng.integers(len(cand)))]
            if not far_enough(int(c + GX), int(r + GZ), 3): continue
            if plant(t_, int(c + GX), int(r + GZ), 'added at the edge', int(rng.integers(4)), bool(rng.integers(2))): got += 1; hit_ = True; used_.append(t0_)
        if not hit_: break
    return got
cnt['added along the west edge'] = edge_fill('w'); cnt['added along the south edge'] = edge_fill('s')
# 5. the lane without trees between the old wood and the new one (x -1150..-1141, z 4672..4730): a few firs of mixed height, each as far from the other trees as it gets
_rl = np.random.default_rng(77); _lane = 0
for t0_ in range(90):
    if _lane >= 8: break
    it = tree_cols(); best = None
    for _ in range(40):
        tx_, tz_ = int(_rl.integers(-1151, -1139)), int(_rl.integers(4670, 4733)); r, c = tz_ - GZ, tx_ - GX
        if novg[r, c] or zone[r, c] != BN.index(WOODS[0]) or not far_enough(tx_, tz_, 5): continue
        w_ = it[max(0, r - 5):r + 6, max(0, c - 5):c + 6].mean()
        if best is None or w_ < best[0]: best = (w_, tx_, tz_)
    if best is None or best[0] > .30: continue
    cand = [q for q in iso[BN.index(WOODS[0])] if 7 <= q['h'] <= min(24, hmax[best[2] - GZ, best[1] - GX])]
    if cand and plant(cand[int(_rl.integers(len(cand)))], best[1], best[2], 'added in the lane', int(_rl.integers(4)), bool(_rl.integers(2))): _lane += 1
cnt['added in the lane between the woods'] = _lane
say('trees:', dict(cnt), '; refused at the edge:', unmatched[:10])

# leaves: distance to the nearest log through leaves, counted as the game does (6 neighbours, at most 6); what is farther would fall off and is left out
lvl = [set() for _ in range(7)]; dst = {}
for k_, s_ in state_of.items():
    if is_lg(s_): dst[k_] = 0; lvl[0].add(k_)
rim_leaf = {}
for k_, s_ in rimset.items():
    if is_lg(s_): dst[k_] = 0; lvl[0].add(k_)
    else:
        v_ = int(re.search(r'distance=(\d)', s_).group(1)); rim_leaf[k_] = v_
        if v_ < 7: dst[k_] = v_; lvl[v_].add(k_)
NB6_ = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
for d_ in range(6):
    for a_, b_, c_ in list(lvl[d_]):
        if dst.get((a_, b_, c_)) != d_: continue
        for da, db, dc in NB6_:
            q = (a_ + da, b_ + db, c_ + dc)
            if q in rim_leaf or (q in state_of and not is_lg(state_of[q])):
                if dst.get(q, 9) > d_ + 1: dst[q] = d_ + 1; lvl[d_ + 1].add(q)
fall = [k_ for k_, s_ in state_of.items() if not is_lg(s_) and k_ not in dst and 'persistent=true' not in s_]
for k_ in fall: del state_of[k_]; del tree_of[k_]
for k_, s_ in list(state_of.items()):
    if not is_lg(s_): state_of[k_] = re.sub(r'distance=\d', 'distance=%d' % dst.get(k_, 7), s_)
rim_changed = {k_: (v_, dst[k_]) for k_, v_ in rim_leaf.items() if k_ in dst and dst[k_] != v_}
say('leaves without a log within 6 left out: %d; leaves outside the mask whose stored distance to a log gets smaller (no visible change): %d' % (len(fall), len(rim_changed)))
assert all(inmask(k_[0], k_[2]) for k_ in state_of), 'a leaf or log outside the mask'

# ground plants: the original ones of every column where the place was dry land, else those of a natural piece of the same wood; thinner near the base
KEEPP = {'minecraft:' + k_ for k_ in ('short_grass fern tall_grass large_fern dandelion poppy allium oxeye_daisy cornflower lily_of_the_valley azure_bluet pumpkin').split()} | {
    'biomesoplenty:sprout', 'biomesoplenty:orange_maple_leaf_pile', 'biomesoplenty:yellow_maple_leaf_pile', 'biomesoplenty:barley'}      # no mushrooms: they need shade and would pop off
SEAP = {'minecraft:seagrass', 'minecraft:tall_seagrass', 'minecraft:kelp', 'minecraft:kelp_plant'}
Fs, Ff = VEGLIB['flora']['seed'], VEGLIB['flora']['fresh']
LIBW = {BN.index(WOODS[0]): (Ff, -1290, -1190, 4650, 4760), BN.index(WOODS[1]): (Ff, -1290, -1175, 4900, 4985), BN.index(WOODS[2]): (Ff, -1290, -1170, 5012, 5100)}      # natural pieces of each wood
flora = {}; fcnt = collections.Counter()
rnd1 = rng.random((NZ, NX)); keep_p = (.30 + .70 * ss((dw - 7) / 20)); rndf = rng.integers(0, 3, (NZ, NX))
def seen_at(f_, x_, z_):
    r, c = z_ - f_['z0'], x_ - f_['x0']; return f_['names'][f_['ground'][r, c]].split('[')[0], f_['names'][f_['p1'][r, c]], f_['names'][f_['p2'][r, c]], bool(f_['wet'][r, c]), int(f_['kelp'][r, c]), int(f_['top'][r, c])
trunk_cols = {(k_[0], k_[2]) for k_, s_ in state_of.items() if is_lg(s_) and k_[1] == gtop[k_[2] - GZ, k_[0] - GX] + 1}
for r, c in zip(*np.nonzero(box & ~F & ~roadcol & (D >= 6.5))):
    x_, z_ = int(c + GX), int(r + GZ); y_ = int(gtop[r, c]) + 1
    if (x_, y_, z_) in state_of or kc[r, c] and not edit[r, c]: continue
    if surf_id[r, c] == id_grass and isair[Wf[y_, r, c]]:                                # dry grass ground
        if zone[r, c] in LIBW: zv = zone[r, c]
        else: zv = None
        g_, p1, p2, wet_, _, t0 = seen_at(Fs, x_, z_)
        if wet_ or t0 < 63 or g_ not in ('minecraft:grass_block', 'minecraft:dirt'):      # there was sea, beach or rock: a natural piece of the same wood
            f_, a0, a1, b0, b1 = LIBW[zv if zv is not None else BN.index(WOODS[0])]
            g_, p1, p2, wet_, _, t0 = seen_at(f_, a0 + (x_ * 1 + 37 * (z_ // (b1 - b0 + 1))) % (a1 - a0 + 1), b0 + z_ % (b1 - b0 + 1))
        b_ = p1.split('[')[0]
        if b_ not in KEEPP or rnd1[r, c] > keep_p[r, c]: continue
        if zv is None:                                                                  # the meadow round the base: grass and flowers only
            if b_ not in ('minecraft:short_grass', 'minecraft:fern', 'minecraft:dandelion', 'minecraft:poppy', 'minecraft:oxeye_daisy', 'minecraft:cornflower'): p1 = 'minecraft:short_grass'
            elif b_ == 'minecraft:fern' and rndf[r, c]: p1 = 'minecraft:short_grass'
            b_ = p1; p2 = 'minecraft:air'
        if b_ == 'minecraft:pumpkin' and (D[r, c] < 14 or droad[r, c] < 4): continue
        if b_ in ('minecraft:tall_grass', 'minecraft:large_fern', 'biomesoplenty:barley'):
            if p2.split('[')[0] != b_ or 'half=lower' not in p1 or not isair[Wf[y_ + 1, r, c]] or (x_, y_ + 1, z_) in state_of: continue
            flora[(x_, y_ + 1, z_)] = p2
        flora[(x_, y_, z_)] = p1; fcnt[b_] += 1
    elif Wf[y_, r, c] == id_water and gtop[r, c] < 60 and edit[r, c] and ch[:, r, c].any():      # sea bed that the pack laid
        g_, p1, p2, wet_, kh, t0 = seen_at(Fs, x_, z_); b_ = p1.split('[')[0]
        if not wet_: g_, p1, p2, wet_, kh, t0 = seen_at(Fs, -1000 + x_ % 60, z_); b_ = p1.split('[')[0]
        if b_ not in SEAP or any(Wf[y_ + i_, r, c] != id_water for i_ in range(2)): continue
        if b_ == 'minecraft:seagrass': flora[(x_, y_, z_)] = 'minecraft:seagrass'
        elif b_ == 'minecraft:tall_seagrass': flora[(x_, y_, z_)] = 'minecraft:tall_seagrass[half=lower]'; flora[(x_, y_ + 1, z_)] = 'minecraft:tall_seagrass[half=upper]'
        else:
            n_ = min(max(1, kh), SEA - 1 - y_)
            if n_ < 2: continue
            for i_ in range(n_ - 1): flora[(x_, y_ + i_, z_)] = 'minecraft:kelp_plant'
            flora[(x_, y_ + n_ - 1, z_)] = 'minecraft:kelp[age=25]'
        fcnt[b_] += 1
assert all(inmask(k_[0], k_[2]) and k_ not in state_of for k_ in flora), 'a plant outside the mask'
assert not any(novg[k_[2] - GZ, k_[0] - GX] for k_ in state_of), 'part of a tree over a road, the base or a keep-clear box'
assert not any((D[k_[2] - GZ, k_[0] - GX] < 6.5) or roadcol[k_[2] - GZ, k_[0] - GX] for k_ in flora), 'a plant at the base or on the road'
say('ground plants:', dict(fcnt))

# commands: one unit per tree (the dirt under its trunk, logs from the bottom up, then leaves), then the ground plants tile by tile
def boxes3(cells):
    """boxes (x0, y0, z0, x1, y1, z1) that hold exactly these cells"""
    rows = {}
    for x_, y_, z_ in cells: rows.setdefault((y_, z_), []).append(x_)
    runs = {}
    for (y_, z_), xs in rows.items():
        xs.sort(); a_ = xs[0]; p_ = a_
        for v_ in xs[1:] + [None]:
            if v_ is None or v_ != p_ + 1: runs.setdefault((y_, a_, p_), []).append(z_); a_ = v_
            p_ = v_
    slabs = {}
    for (y_, a_, b_), zs in runs.items():
        zs.sort(); q_ = zs[0]; p_ = q_
        for v_ in zs[1:] + [None]:
            if v_ is None or v_ != p_ + 1: slabs.setdefault((a_, b_, q_, p_), []).append(y_); q_ = v_
            p_ = v_
    out = []
    for (a_, b_, z0_, z1_), ys in slabs.items():
        ys.sort(); q_ = ys[0]; p_ = q_
        for v_ in ys[1:] + [None]:
            if v_ is None or v_ != p_ + 1: out.append((a_, q_, z0_, b_, p_, z1_)); q_ = v_
            p_ = v_
    return sorted(out, key=lambda q: (q[1], q[2], q[0]))
veg_units = []; by_tree = {}
for k_, n_ in tree_of.items(): by_tree.setdefault(n_, []).append(k_)
tile_key = lambda n_: min((k_[2] // 32, k_[0] // 32) for k_ in by_tree[n_])
for n_ in sorted(by_tree, key=lambda q: (tile_key(q), q)):
    cs = {}; out = []
    for k_ in by_tree[n_]: cs.setdefault(state_of[k_], []).append(k_)
    feet = [(k_[0], k_[1] - 1, k_[2]) for k_ in by_tree[n_] if is_lg(state_of[k_]) and k_[1] == gtop[k_[2] - GZ, k_[0] - GX] + 1 and surf_id[k_[2] - GZ, k_[0] - GX] in (id_grass, id_stone)]
    for g_id, g_nm in ((id_grass, 'grass_block'), (id_stone, 'stone')):
        for b_ in boxes3([q for q in feet if surf_id[q[2] - GZ, q[0] - GX] == g_id]): out.append('fill %d %d %d %d %d %d minecraft:dirt replace minecraft:%s' % (b_ + (g_nm,)))
    for s_ in sorted(cs, key=lambda q: (not is_lg(q), q)):
        for b_ in boxes3(cs[s_]): out.append('fill %d %d %d %d %d %d %s replace minecraft:air' % (b_ + (s_,)))
    veg_units.append((out, len(by_tree[n_]), n_))
feet_all = {(k_[0], k_[2]) for k_, s_ in state_of.items() if is_lg(s_) and k_[1] == gtop[k_[2] - GZ, k_[0] - GX] + 1 and surf_id[k_[2] - GZ, k_[0] - GX] in (id_grass, id_stone)}
gt = {}
for k_, s_ in flora.items(): gt.setdefault((k_[2] // 32, k_[0] // 32), {}).setdefault(s_, []).append(k_)
upper = lambda s_: 'half=upper' in s_ or s_.startswith('minecraft:kelp[')
flora_units = []
for t_ in sorted(gt):
    out = []; n_ = 0
    for s_ in sorted(gt[t_], key=lambda q: (upper(q), q)):
        wet_ = s_.split('[')[0] in SEAP
        for b_ in boxes3(gt[t_][s_]): out.append('fill %d %d %d %d %d %d %s replace minecraft:%s' % (b_ + (s_, 'water' if wet_ else 'air')))
        n_ += len(gt[t_][s_])
    flora_units.append((out, n_, t_))
vegfill = [q for u in veg_units + flora_units for q in u[0]]
for q in vegfill:
    a = [int(v) for v in q.split()[1:7]]; assert BX <= a[0] <= a[3] <= GX1 and GZ <= a[2] <= a[5] <= GZ1 and a[1] >= 31 and a[4] <= 160, q
stat['tree cells'] = len(vegfill) - sum(len(u[0]) for u in flora_units); stat['ground plants'] = sum(len(u[0]) for u in flora_units)
# the finished world with plants
for k_, s_ in list(state_of.items()) + list(flora.items()): Wf[k_[1], k_[2] - GZ, k_[0] - GX] = fid(s_)
for (a_, b_) in feet_all: Wf[gtop[b_ - GZ, a_ - GX], b_ - GZ, a_ - GX] = nid['minecraft:dirt']
trees_n = len([1 for n_ in by_tree]); plants_n = len(flora)
# share of columns under a tree, in the first 12 columns inside the edge and the 12 outside it (whole west edge, by row band)
in_tree = tree_cols(); out_tree = out_tree[OZ:OZ + NZ]
def cover(rows, xa, xb):
    return round(100 * float((out_tree[rows][:, xa - VX0:xb - VX0 + 1] if xb < BX else in_tree[rows][:, xa - GX:xb - GX + 1]).mean()), 1)
bands = {'lead (4640-4770, 4880-5060)': np.r_[4640 - GZ:4771 - GZ, 4880 - GZ:5061 - GZ], '4640-4700': np.r_[4640 - GZ:4701 - GZ], '4701-4777': np.r_[4701 - GZ:4778 - GZ], '4880-4960': np.r_[4880 - GZ:4961 - GZ],
         '4961-5010': np.r_[4961 - GZ:5011 - GZ], '5011-5104': np.r_[5011 - GZ:5105 - GZ]}
_lead = bands['lead (4640-4770, 4880-5060)']; REPORT['tree_cover_by_column'] = {str(x_): cover(_lead, x_, x_) for x_ in range(-1174, -1139)}
REPORT['tree_cover_percent'] = {k_: {'x -1174..-1169': cover(v_, -1174, -1169), 'x -1168..-1163': cover(v_, -1168, -1163), 'x -1162..-1157': cover(v_, -1162, -1157), 'x -1156..-1151': cover(v_, -1156, -1151),
                                     'x -1150..-1140': cover(v_, -1150, -1140)} for k_, v_ in bands.items()}
say('tree cover per column x, lead\'s rows:', REPORT['tree_cover_by_column']); say('tree cover in percent of columns:'); [say('   ', k_, v_) for k_, v_ in REPORT['tree_cover_percent'].items()]
REPORT['vegetation'] = {'trees_by_origin': dict(cnt), 'trees': trees_n, 'logs': sum(1 for s_ in state_of.values() if is_lg(s_)), 'leaves': sum(1 for s_ in state_of.values() if not is_lg(s_)), 'ground_plants': dict(fcnt),
                        'leaves_outside_whose_distance_value_changes': len(rim_changed), 'leaves_outside_list': [[*k_, v_[0], v_[1]] for k_, v_ in sorted(rim_changed.items())][:400]}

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
# plants and litter that nature may put there between the copy and the run (snow, leaf piles, a flower) are cleared as well; none of them is something a player builds with
later = LPLANT | LITTER | mc('cave_air bubble_column')
tag_old = sorted({n_ for n_ in chg_ids if is_natural(n_)} | own | later)
tag_open = sorted({n_ for n_ in present if is_open(n_)} | mc('air water') | later)
tag_rest = [n_ for n_ in tag_old if n_ != 'minecraft:air']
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
# One driver (ab_tick) runs the steps one by one.  It books its own next call before it does anything else, so an error inside a step can cost that
# step but never the rest of the run; every step first checks that its own chunks are loaded (a server restart in the middle just makes it wait),
# and leaves a mark when it has finished; missing marks are repaired before the airbase is placed, or the run stops and says so.
BUDGET = (10000, 500000, 450)                         # per terrain step: changed cells, cells looked at, commands
BUDGET_V = (6000, 500000, 1000)                       # per plant step (many small commands)
GAP = 6                                               # game ticks between two steps
def pack(us, lim):                                    # whole tiles (or whole trees) per function
    parts = []; cur_ = []; nch = vol = 0
    for cmds_, n_, v_ in us:
        if cur_ and (nch + n_ > lim[0] or vol + v_ > lim[1] or len(cur_) + len(cmds_) > lim[2]):
            parts.append((cur_, nch, vol)); cur_ = []; nch = vol = 0
        cur_ = cur_ + cmds_; nch += n_; vol += v_
    if cur_: parts.append((cur_, nch, vol))
    return parts
FP = 'ab_'                                            # every function but the entry points start / reset carries this prefix (the earlier
                                                      # terrain pack has terra:wait and terra:p0..: none of this pack's steps may share a name with it)
OBJ, OBJ_RUN, OBJ_FL = 'abt', 'abt_run', 'abt_fl'     # scoreboard objectives of this pack
STO = 'terra:airbase'                                 # command storage: what is finished in this world
T = lambda n: 'terra:' + FP + n
steps = []                                            # terrain: (name, commands, changed cells, volume)
for ph, tag_ in (('pre', 'a'), ('solid', 'b'), ('shape', 'c')):
    for i, (cmds_, n_, v_) in enumerate(pack(units[ph], BUDGET)): steps.append(('%s%d' % (tag_, i), cmds_, n_, v_))
if road_cmds: steps.append(('road', road_cmds, len(ROAD), len(ROAD)))
for i in range(0, len(bio_cmds), 90): steps.append(('bio%d' % (i // 90), bio_cmds[i:i + 90], 0, 0))
vsteps = []                                           # plants
for i, (cmds_, n_, v_) in enumerate(pack([(u[0], u[1], u[1]) for u in veg_units], BUDGET_V)): vsteps.append(('v%d' % i, cmds_, n_, v_))
for i, (cmds_, n_, v_) in enumerate(pack([(u[0], u[1], u[1]) for u in flora_units], BUDGET_V)): vsteps.append(('g%d' % i, cmds_, n_, v_))
chunks = sorted({(cx_, cz_) for cx_ in range(xw >> 4, (GX1 >> 4) + 1) for cz_ in range(GZ >> 4, (GZ1 >> 4) + 1)} |
                {(cx_, cz_) for (x0, z0, x1, z1) in tpl['forceload'] for cx_ in range(x0 >> 4, (x1 >> 4) + 1) for cz_ in range(z0 >> 4, (z1 >> 4) + 1)})
# /place template asks for every chunk between its corner and corner + size (not rotated): all of them must be in the list
if rot == 'none':
    sz_ = json.load(open(args.template))['template']['size'] if 'size' in json.load(open(args.template)).get('template', {}) else [A3.shape[1], A3.shape[0], A3.shape[2]]
    need_ = {(cx_, cz_) for cx_ in range(tpl['pos'][0] >> 4, ((tpl['pos'][0] + sz_[0]) >> 4) + 1) for cz_ in range(tpl['pos'][2] >> 4, ((tpl['pos'][2] + sz_[2]) >> 4) + 1)}
    assert need_ <= set(chunks), ('chunks the place command asks for are not force-loaded', sorted(need_ - set(chunks))[:10])
holder = lambda c: 'c_%d_%d' % c
VER = '@VER@'                                         # filled in when every function is written: a hash over all functions, all lists and the airbase file
fn = {}

# ---- where animals and people may be: the whole work area, and the road cells in the yard strip
AY0, AY1 = 36, 140
BOXES = ['x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (BX, AY0, GZ, GX1 - BX, AY1 - AY0, GZ1 - GZ)]
_rs = [(c_[0], c_[2]) for c_ in ROAD if c_[0] < BX]
if _rs: BOXES.append('x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (min(q[0] for q in _rs), 66, min(q[1] for q in _rs), BX - 1 - min(q[0] for q in _rs), 10, max(q[1] for q in _rs) - min(q[1] for q in _rs)))
ANIMALS = ['minecraft:' + k_ for k_ in ('allay armadillo bee camel cat chicken cow donkey fox frog goat horse llama mooshroom mule ocelot panda parrot pig polar_bear rabbit sheep '
           'skeleton_horse sniffer trader_llama turtle wandering_trader wolf zombie_horse bat').split()] + ['goblintraders:goblin_trader', 'goblintraders:vein_goblin_trader'] + ['livingthings:' + k_ for k_ in ('crab elephant flamingo giraffe koala lion monkey '
           'ostrich owl peacock penguin raccoon snail shroomie baby_ender_dragon').split()] + ['aquaculture:arrau_turtle', 'aquaculture:box_turtle',
           'aquaculture:starshell_turtle', 'ars_nouveau:starbuncle', 'ars_nouveau:drygmy', 'ars_nouveau:whirlisprig', 'ars_nouveau:alakarkinos', 'ars_nouveau:gift_starby',
           'ars_nouveau:blazing_weald_walker', 'ars_nouveau:cascading_weald_walker', 'ars_nouveau:flourishing_weald_walker', 'ars_nouveau:vexing_weald_walker',
           'ars_elemental:flashing_weald_walker', 'ars_elemental:flashjack_entity', 'waddles:adelie_penguin']
FISH = ['minecraft:' + k_ for k_ in 'axolotl cod dolphin glow_squid pufferfish salmon squid tadpole tropical_fish'.split()] + ['aquaculture:' + k_ for k_ in ('arapaima atlantic_cod '
        'atlantic_halibut atlantic_herring bayad blackfish bluegill boulti brown_shrooma brown_trout capitaine carp catfish gar jellyfish minnow muskellunge pacific_halibut perch '
        'pink_salmon piranha pollock rainbow_trout red_grouper red_shrooma smallmouth_bass synodontis tambaqui tuna').split()] + ['livingthings:mantaray', 'livingthings:seahorse',
        'livingthings:shark', 'create_bic_bit:herring']
# never moved by the pack: when one of these is in the work area the run does not start (people, golems, vehicles, things that hang or stand there, a player's corpse)
KEEP = ['minecraft:' + k_ for k_ in ('villager iron_golem snow_golem armor_stand item_frame glow_item_frame painting leash_knot end_crystal boat chest_boat minecart chest_minecart '
        'furnace_minecart hopper_minecart tnt_minecart command_block_minecart spawner_minecart').split()] + ['minecolonies:citizen', 'minecolonies:visitor', 'minecolonies:cavalry_horse',
        'guardvillagers:guard', 'railways:conductor', 'corpse:corpse', 'create:contraption', 'create:stationary_contraption', 'create:gantry_contraption', 'create:carriage_contraption',
        'create:package', 'create:super_glue', 'create:crafting_blueprint', 'simulated:honey_glue', 'simulated:contraption_diagram', 'createbigcannons:cannon_carriage',
        'createbigcannons:pitch_contraption', 'aeronautics:propeller_bearing_contraption', 'bits_n_bobs:inert_stationary_contraption', WHEEL,
        'securitycraft:sentry', 'securitycraft:security_sea_boat', 'immersive_aircraft:airship', 'immersive_aircraft:cargo_airship', 'immersive_aircraft:biplane',
        'immersive_aircraft:gyrodyne', 'immersive_aircraft:quadrocopter', 'immersive_aircraft:warship', 'immersive_aircraft:bamboo_hopper', 'blueprint:boat', 'blueprint:chest_boat',
        'biomesoplenty:boat', 'biomesoplenty:chest_boat', 'garnished:nut_boat', 'garnished:nut_chest_boat', 'handcrafted:fancy_painting', 'dummmmmmy:target_dummy', 'mekanism:robit',
        'railways:benchcart', 'railways:jukeboxcart', 'sophisticatedstorageinmotion:storage_boat', 'sophisticatedstorageinmotion:storage_minecart',
        'sophisticatedstorageinmotion:storage_raft', 'sophisticatedstorageinmotion:chested_horse_with_storage', 'ad_astra:lander', 'ad_astra:tier_1_rover', 'ad_astra:tier_1_rocket',
        'ad_astra:tier_2_rocket', 'ad_astra:tier_3_rocket', 'ad_astra:tier_4_rocket', 'creatingspace:rocket_contraption', 'create_sa:brass_drone',
        'minecraft:item_display', 'minecraft:block_display', 'minecraft:text_display'] + ['aquaculture:%s_fish_mount' % k_ for k_ in ('oak', 'spruce', 'birch', 'jungle', 'acacia', 'dark_oak')]
# safe places for land animals: level natural ground just west of the mask, open above, away from everything built; for water animals the open sea east of it
def dry_spot(x_, z_):
    r, c = z_ - VZ0, x_ - VX0
    if CEIL[r, c] >= 40: return None
    g_ = int(Nw[r, c])
    if g_ < 63 or names[V[g_, r, c]] != 'minecraft:grass_block': return None
    if any(abs(int(Nw[r + a_, c + b_]) - g_) > 1 for a_ in (-1, 0, 1) for b_ in (-1, 0, 1)): return None
    if not L_air[V[g_ + 1:g_ + 4, r - 1:r + 2, c - 1:c + 2]].mean() > .9 or not L_air[V[g_ + 1:g_ + 4, r, c]].all(): return None
    return g_ + 1
SPOTS = []
for z_ in list(range(4890, 5096)) + list(range(4660, 4766)):
    for x_ in (-1166, -1167, -1165):
        y_ = dry_spot(x_, z_)
        if y_ and all(abs(z_ - q[2]) >= 9 for q in SPOTS): SPOTS.append((x_, y_, z_)); break
    if len(SPOTS) >= 16: break
SEASPOTS = []
for z_ in range(4600, 5080, 60):
    for x_ in (-932, -933, -931):
        w_ = np.isin(V[50:60, z_ - VZ0 - 1:z_ - VZ0 + 2, x_ - VX0 - 1:x_ - VX0 + 2], [id_water])
        if w_.all(): SEASPOTS.append((x_, 55, z_)); break
    if len(SEASPOTS) >= 6: break
assert len(SPOTS) >= 8 and len(SEASPOTS) >= 2, ('too few safe places for animals', SPOTS, SEASPOTS)
say('safe places for animals:', SPOTS, '; for water animals:', SEASPOTS)
clear_ = ' '.join('unless entity @e[type=#%s,%s]' % (T(t_), b_) for b_ in BOXES for t_ in ('animals', 'fish'))
fn['move'] = ['execute %s run return 0' % clear_]
for b_ in BOXES:
    for (x_, y_, z_) in SPOTS:
        fn['move'].append('execute if block %d %d %d #%s if block %d %d %d #%s run tp @e[type=#%s,%s,limit=2] %.1f %d %.1f' % (x_, y_, z_, T('free'), x_, y_ + 1, z_, T('free'), T('animals'), b_, x_ + .5, y_, z_ + .5))
    for (x_, y_, z_) in SEASPOTS:
        fn['move'].append('execute if block %d %d %d minecraft:water run tp @e[type=#%s,%s,limit=3] %.1f %d %.1f' % (x_, y_, z_, T('fish'), b_, x_ + .5, y_, z_ + .5))
# a list of what belongs to somebody: named, tame, saddled, trusted or led animals, and everything in KEEP
# (the game itself calls every camel tame: Camel.isTamed() is always true; the mod Villager Names gives every trader a name and marks it with the tag villagernames.named)
# (the guard calls it once without an entity: `ownok` says that this function was loaded; the count is made here, so that a line that cannot be said does not lose it)
_mine = 'scoreboard players set mine %s 1' % OBJ
fn['own'] = ['scoreboard players set ownok %s 1' % OBJ, 'scoreboard players set mine %s 0' % OBJ, 'execute if data entity @s Owner run ' + _mine, 'execute if entity @s[type=!minecraft:camel] if data entity @s {Tame:1b} run ' + _mine,
             'execute if data entity @s {tamed:1b} run ' + _mine, 'execute if data entity @s Trusted[0] run ' + _mine, 'execute if data entity @s SaddleItem run ' + _mine, 'execute if data entity @s {Saddle:1b} run ' + _mine,
             'execute if data entity @s {FromBucket:1b} run ' + _mine,                    # a fish somebody set down from a bucket
             'execute if entity @s[type=!minecraft:trader_llama] if data entity @s leash run ' + _mine,
             'execute if entity @s[type=!#%s,tag=!villagernames.named] if data entity @s CustomName run %s' % (T('selfnamed'), _mine),
             'execute if score mine %s matches 0 run return 0' % OBJ, 'scoreboard players add own %s 1' % OBJ, 'function ' + T('ownsay')]
fn['ownsay'] = ['execute store result storage %s at.%s int 1 run data get entity @s Pos[%d]' % (STO, 'xyz'[i], i) for i in range(3)] + [
    'function %s with storage %s at' % (T('ownline'), STO)]
fn['ownline'] = ['$say [Airbase] In the work area: @s at $(x) $(y) $(z)']

# ---- entry points
LEAD = ' Send this line to the lead. Do not type anything else yet.'       # every STOPPED and PROBLEM line ends like this (the owner's card says the same)
LEADS = ' Send these lines to the lead. Do not type anything else yet.'
RUNS = 'execute unless data storage %s {run:1b} run return fail' % STO    # first line of every step: typed by hand, outside a run, it does nothing
OVER = ['schedule clear ' + T('tick'), 'data remove storage %s run' % STO, 'scoreboard objectives remove ' + OBJ, 'scoreboard objectives remove ' + OBJ_RUN]
fn['release'] = ['execute if score %s %s matches 1 run forceload remove %d %d' % (holder(c), OBJ_FL, c[0] * 16, c[1] * 16) for c in chunks] + ['scoreboard objectives remove ' + OBJ_FL]
fn['stop'] = ['function ' + T('release')] + OVER
EN = {}                                               # entry points keep their plain names
EN['start'] = [
    'execute unless dimension minecraft:overworld run return run say [Airbase] Not started, nothing was changed: this only works in the normal world.' + LEAD,
    '@NOBASE@',
    'execute if data storage %s {done:1b} run return run say [Airbase] Already built. Nothing to do.' % STO,
    'execute if score busy %s matches 1 run return run say [Airbase] Already running. Wait for the Done message. No message for 10 minutes: tell the lead, do not type anything.' % OBJ_RUN,
    'scoreboard objectives add %s dummy' % OBJ_RUN, 'scoreboard players set busy %s 1' % OBJ_RUN, 'scoreboard objectives remove ' + OBJ, 'scoreboard objectives add %s dummy' % OBJ,
    'scoreboard objectives add %s dummy' % OBJ_FL,
    'scoreboard players set step %s 0' % OBJ, 'scoreboard players set tries %s 0' % OBJ, 'scoreboard players set late %s 0' % OBJ, 'scoreboard players set ptries %s 0' % OBJ,
    'scoreboard players set tplok %s 0' % OBJ, 'scoreboard players set tpltry %s 0' % OBJ, 'scoreboard players set fix %s 0' % OBJ, 'scoreboard players set full %s 0' % OBJ,
    'scoreboard players set vfix %s 0' % OBJ, 'scoreboard players set outw %s 0' % OBJ, 'data modify storage %s run set value 1b' % STO,
    'say [Airbase] Started (pack %s). Loading the area; this takes about half a minute. Stay on your iron pad until the Done message.' % VER,
    'schedule function %s 1t replace' % T('tick')]
EN['reset'] = ['execute in minecraft:overworld run function ' + T('stop'), 'data remove storage %s done' % STO,
               'say [Airbase] Reset. /function terra:start checks everything again; finished terrain, trees and grass are not laid twice.']
# ---- the steps
order_f = sorted(chunks, key=lambda c: (max(abs(c[0] - ((WE - 8) >> 4)), abs(c[1] - (4843 >> 4))), c))       # outward from the gate
LOAD_BATCH = 16
seq = []                                              # (function, ticks until the next step)
for i in range(0, len(order_f), LOAD_BATCH):
    k_ = 'l%d' % (i // LOAD_BATCH)
    # 1 = this pack forced the chunk (and releases it); a chunk that somebody else had forced before answers 0 and is left alone; a 1 is never overwritten
    fn[k_] = ['execute unless score %s %s matches 1 store success score %s %s run forceload add %d %d' % (holder(c), OBJ_FL, holder(c), OBJ_FL, c[0] * 16, c[1] * 16) for c in order_f[i:i + LOAD_BATCH]]; seq.append((k_, 8))
WAIT_MAX, PLACE_MAX, OUT_MAX, LATE_MAX = 180, 15, 120, 400
AGAIN = 'scoreboard players remove step %s 1' % OBJ   # the driver calls the same step once more
fn['wait'] = ['scoreboard players set miss %s 0' % OBJ] + ['execute unless loaded %d 70 %d run scoreboard players add miss %s 1' % (a * 16, b * 16, OBJ) for a, b in chunks] + [
    'execute if score miss %s matches 0 run return 0' % OBJ, 'scoreboard players add tries %s 1' % OBJ,
    'execute if score tries %s matches %d.. run return run function %s' % (OBJ, WAIT_MAX, T('giveup')), AGAIN]
fn['giveup'] = ['say [Airbase] STOPPED, nothing was changed: the area did not finish loading after 3 minutes.' + LEAD, 'function ' + T('stop')]
seq.append(('wait', 20))
# guard: nothing has been changed up to here
tagcell = (-1100, 67, 4800); assert names[Vg[tagcell[1], tagcell[2] - GZ, tagcell[0] - GX]] == 'minecraft:dirt'
sel = lambda t_, b_: '@e[type=#%s,%s]' % (T(t_), b_)
fn['guard'] = [
    'execute if data storage %s {built:1b} run return run say [Airbase] Area loaded. Everything is built already; checking the airbase and the mega torches.' % STO,
    'execute unless data storage %s {terrain:1b} unless block %d %d %d #%s run return run function %s' % ((STO,) + tagcell + (T('old'), T('nolist'))),
    '@NORECORD@',
    'scoreboard players set own %s 0' % OBJ, 'scoreboard players set ownok %s 0' % OBJ, 'function ' + T('own'), 'execute unless score ownok %s matches 1 run return run function %s' % (OBJ, T('nolist')),
    'scoreboard players set veh %s -1' % OBJ, 'function ' + T('veh'),
    'execute if score veh %s matches -1 run return run function %s' % (OBJ, T('noveh')),
    'execute if score veh %s matches 1.. run scoreboard players add own %s 1' % (OBJ, OBJ),
    'execute if score veh %s matches 1.. run say [Airbase] In the work area or right beside it: an assembled vehicle (Humvee, aircraft). Its middle is at x -1174 or further east.' % OBJ] + [
    'execute as %s run function %s' % (sel(t_, b_), T('own')) for b_ in BOXES for t_ in ('animals', 'fish')] + [
    'execute as %s run %s' % (sel('keep', b_.replace('y=%d,' % AY0, 'y=60,').replace('dy=%d,' % (AY1 - AY0), 'dy=%d,' % (AY1 - 60))), q) for b_ in BOXES for q in ('scoreboard players add own %s 1' % OBJ, 'function ' + T('ownsay'))] + [
    'execute if score own %s matches 1.. run return run function %s' % (OBJ, T('ownstop')),
    'function ' + T('people')]
# An assembled vehicle is no entity but a "sub-level" of the mod Sable; its blocks are stored some 20 million blocks away, so no entity box finds it.  Sable's own part of /execute does:
# x and z are ranges of the vehicle's position (its middle), no match is no error.  A function of its own: if the line could not be read, only this function would be missing, and the
# run stops.  A Humvee is 13 long, so with its middle at x -1174 its front ends at the first road block; parked on the pad further west it does not count.
fn['veh'] = ['scoreboard players set veh %s 0' % OBJ, 'execute centered_in_sub_level @e[x=-1174..-930,z=%d..%d] run scoreboard players add veh %s 1' % (GZ - 10, GZ1 + 11, OBJ)]
fn['noveh'] = ['say [Airbase] STOPPED, nothing was changed: the check for assembled vehicles did not run.' + LEAD, 'function ' + T('stop')]
PLAYERS = ['@a[gamemode=!creative,gamemode=!spectator,%s]' % b_ for b_ in BOXES]
fn['people'] = ['execute %s run return run function %s' % (' '.join('unless entity ' + p_ for p_ in PLAYERS), T('go'))] + [
    'execute if score ptries %s matches %d as %s run say [Airbase] @s is standing in the work area. Please walk west onto your iron pad; the build starts by itself when the area is empty.' % (OBJ, k_, p_)
    for k_ in range(0, OUT_MAX, 30) for p_ in PLAYERS] + [
    'scoreboard players add ptries %s 1' % OBJ, 'execute if score ptries %s matches %d.. run return run function %s' % (OBJ, OUT_MAX, T('peoplestop')), AGAIN, 'schedule function %s 20t replace' % T('tick')]
fn['peoplestop'] = ['say [Airbase] STOPPED, nothing was changed: somebody stood in the work area for 2 minutes.' + LEAD, 'function ' + T('stop')]
fn['go'] = ['scoreboard players set full %s 1' % OBJ, 'say [Airbase] Area loaded. Building; this takes a minute or two.'] + ['function ' + T('move')] * 4        # the guard's yes: without it no land step runs
fn['nolist'] = ['say [Airbase] STOPPED, nothing was changed: the pack did not load completely, or the ground is not the expected slab.' + LEAD, 'function ' + T('stop')]
fn['noyes'] = ['say [Airbase] STOPPED before the next step: the check of the work area did not say yes.' + LEAD, 'function ' + T('stop')]
fn['ownstop'] = ['say [Airbase] STOPPED, nothing was changed: the animals, people, vehicles or placed things listed above are in the work area.' + LEADS, 'function ' + T('stop')]
fn['norecord'] = ['say [Airbase] STOPPED, nothing was changed: an airbase stands here already, but the pack has no record of it.' + LEAD, 'function ' + T('stop')]
seq.append(('guard', GAP))
def need_loaded(cmds_):                               # every chunk a step touches must be loaded, else the step is tried again later
    cs = set()
    for q in cmds_:
        w_ = q.split()
        if w_[0] in ('fill', 'fillbiome'): a = [int(v) for v in w_[1:7]]; cs |= {(p_, r_) for p_ in range(a[0] >> 4, (a[3] >> 4) + 1) for r_ in range(a[2] >> 4, (a[5] >> 4) + 1)}
    return ['execute unless loaded %d 70 %d run return run function %s' % (p_ * 16, r_ * 16, T('notloaded')) for p_, r_ in sorted(cs)]
fn['notloaded'] = [AGAIN, 'scoreboard players add late %s 1' % OBJ, 'execute if score late %s matches %d.. run function %s' % (OBJ, LATE_MAX, T('latestop'))]
fn['latestop'] = ['say [Airbase] PROBLEM: part of the area is no longer loaded; the build stopped halfway.' + LEAD, 'function ' + T('stop')]
first_t = len(seq) + 1
for nm_, cmds_, n_, v_ in steps:
    fn[nm_] = need_loaded(cmds_) + cmds_ + ['scoreboard players set s_%s %s 1' % (nm_, OBJ)]; seq.append((nm_, GAP))
last_t = len(seq)
# Repair, before the airbase is placed: one block per step and chunk is looked at (after a crash the marks can be newer than the blocks); a step that lacks its mark or its block is run
# again, in order, and everything is looked at once more.  Only a round without any fault finishes the land; after three repairs the run stops and names the steps.
# Which step lays which cell last: the fill commands are replayed on the copy, in the order of the run.
_tags = {'#terra:' + TAGP + k_: set(v_) for k_, v_ in (('old', tag_old), ('rest', tag_rest), ('open', tag_open), ('lplant', tag_lplant), ('loose', tag_loose), ('junk', junk_ids))}
_rn = list(names); _rx = dict(nid)
def _rid(n):
    if n not in _rx: _rx[n] = len(_rn); _rn.append(n)
    return _rx[n]
_R = cur.astype(np.int16).copy(); _L = np.zeros(_R.shape, np.uint8); assert len(steps) < 255
for i_, (nm_, cmds_, n_, v_) in enumerate(steps, 1):
    for q in cmds_:
        w_ = q.split()
        if w_[0] != 'fill': continue
        a = [int(v) for v in w_[1:7]]; bx_ = np.s_[a[1] - ylo:a[4] - ylo + 1, a[2] - GZ:a[5] - GZ + 1, a[0] - GX:a[3] - GX + 1]; t_ = _rid(w_[7].split('[')[0])
        sub_ = _R[bx_]; ok_ = np.array([n_ in _tags[w_[9]] for n_ in _rn])[sub_] & (sub_ != t_)
        if ok_.any(): sub_[ok_] = t_; _L[bx_][ok_] = i_
_E = np.where(ch, tgt_id[A], cur); _bad = (_E != _R) & ~(np.isin(_E, AIRF) & np.isin(_R, AIRF))          # the replay must give the planned land (road cells: their own list)
for (cx_, cy_, cz_, blk, kind) in ROAD: _bad[cy_ - ylo, cz_ - GZ, cx_ - GX] = _rn[_R[cy_ - ylo, cz_ - GZ, cx_ - GX]] != blk.split('[')[0]
if _bad.any():
    zz = np.argwhere(_bad)[:12]; say('replay of the fill commands: %d cells other than planned' % int(_bad.sum()), [(int(c + GX), int(y_ + ylo), int(r + GZ), _rn[_R[y_, r, c]], _rn[_E[y_, r, c]]) for y_, r, c in zz])
assert not _bad.any(), 'the fill commands do not give the planned land'
del _E, _bad
PROBE_RANK = {q: i_ for i_, q in enumerate(('stone', 'gravel', 'sand', 'water', 'air', 'dirt', 'grass_block'))}      # what stays as it is in the few seconds before the look: stone first, grass last
tprobes = []
_good = (_L > 0) & (_R != cur); _yy, _zz, _xx = np.nonzero(_good); _st = _L[_yy, _zz, _xx].astype(int); _bk = _R[_yy, _zz, _xx].astype(int)
_rk = np.array([PROBE_RANK.get(n_.split(':')[1], 9) for n_ in _rn])[_bk]; _key = _st * 100000 + ((_xx + GX - (GX >> 4) * 16) >> 4) * 256 + ((_zz + GZ - (GZ >> 4) * 16) >> 4)
_or = np.lexsort((_yy * 7919 % 101, _rk, _key)); _k = _key[_or]; _first = np.r_[True, _k[1:] != _k[:-1]]
for j in _or[_first]: tprobes.append((steps[_st[j] - 1][0], int(_xx[j] + GX), int(_yy[j] + ylo), int(_zz[j] + GZ), _rn[_bk[j]]))
_with = {q[0] for q in tprobes}; say('land steps with a block to look at: %d of %d, %d blocks; without: %s' % (len(_with), len(steps), len(tprobes), [q[0] for q in steps if q[0] not in _with]))
del _good, _yy, _zz, _xx, _st, _bk, _rk, _key, _or, _k, _first
fn['tdone'] = ['execute unless block %d %d %d %s run scoreboard players set s_%s %s 0' % (x_, y_, z_, b_, nm_, OBJ) for nm_, x_, y_, z_, b_ in tprobes] + ['scoreboard players set miss %s 0' % OBJ] + [
    'execute unless score s_%s %s matches 1 run scoreboard players add miss %s 1' % (nm_, OBJ, OBJ) for nm_, _, _, _ in steps] + [
    'execute if score miss %s matches 0 run data modify storage %s terrain set value 1b' % (OBJ, STO), 'execute if score miss %s matches 0 run return run say [Airbase] The land is finished. Placing the airbase.' % OBJ,
    'scoreboard players add fix %s 1' % OBJ, 'execute if score fix %s matches 4.. run return run function %s' % (OBJ, T('steplist'))] + [
    'execute unless score s_%s %s matches 1 run function %s' % (nm_, OBJ, T(nm_)) for nm_, _, _, _ in steps] + [AGAIN]
fn['steplist'] = ['execute unless score s_%s %s matches 1 run say [Airbase] step %s did not finish' % (nm_, OBJ, nm_) for nm_, _, _, _ in steps] + [
    'say [Airbase] PROBLEM: the land is not complete (steps above). The airbase was NOT placed.' + LEADS, 'function ' + T('stop')]
seq.append(('tdone', 10))
# the airbase: placed once per world; the answer of the game is kept, a refusal is said out loud and tried again
pa, pb, pc = probes[0], probes[len(probes) // 2], probes[-1]
stands = ' '.join('if block %d %d %d %s' % (p_ + (n_,)) for p_, n_ in (pa, pb, pc))
# the place must be empty: the airbase would overwrite whatever stands there (a chest, a machine, a vehicle parked as blocks).  Every box is compared with the empty sky; only boxes that
# ARE empty count, so a check that cannot be made is not a yes.
fn['free'] = ['execute if data storage %s {placed:1b} run return 0' % STO, 'execute %s run return 0' % stands, 'scoreboard players set free %s 0' % OBJ] + [
    'execute if blocks %d %d %d %d %d %d %d %d %d all run scoreboard players add free %s 1' % (a0, PY, b0, a1, AB_Y1, b1, a0, SKY, b0, OBJ) for a0, b0, a1, b1 in ab_boxes] + [
    'execute if score free %s matches %d run return 0' % (OBJ, len(ab_boxes)), 'function ' + T('occ')]
fn['occ'] = ['execute unless blocks %d %d %d %d %d %d %d %d %d all run say [Airbase] Something stands in the place of the airbase: between x %d and %d, z %d and %d' % (a0, PY, b0, a1, AB_Y1, b1, a0, SKY, b0, a0, a1, b0, b1)
             for a0, b0, a1, b1 in ab_boxes] + ['say [Airbase] STOPPED: the land is finished, the airbase is NOT placed, because its place is not empty (see above).' + LEADS, 'function ' + T('stop')]
fn['notfree'] = ['say [Airbase] STOPPED: the land is finished, the airbase is NOT placed, because the look at its place did not run.' + LEAD, 'function ' + T('stop')]
seq.append(('free', GAP))
fn['tpl'] = ['execute if data storage %s {placed:1b} run scoreboard players set tplok %s 1' % (STO, OBJ), 'execute %s run scoreboard players set tplok %s 1' % (stands, OBJ),
             'execute if score tplok %s matches 1 run return 0' % OBJ,
             'execute unless score free %s matches %d run return run function %s' % (OBJ, len(ab_boxes), T('notfree')),
             'scoreboard players add tpltry %s 1' % OBJ,
             'execute store success score tplok %s run %s' % (OBJ, place_cmd),
             'execute if score tplok %s matches 1 run data modify storage %s placed set value 1b' % (OBJ, STO),
             'execute if score tplok %s matches 1 run return run say [Airbase] The airbase is placed. Planting trees and grass.' % OBJ,
             'execute if score tpltry %s matches 1 run say [Airbase] The game refused to place the airbase (its area is probably not fully loaded yet). Trying again every 2 seconds, at most %d times.' % (OBJ, PLACE_MAX),
             'execute if score tpltry %s matches %d.. run return run function %s' % (OBJ, PLACE_MAX, T('fail')), AGAIN, 'schedule function %s 40t replace' % T('tick')]
fn['fail'] = ['say [Airbase] PROBLEM: the game refused to place the airbase %d times. The land is finished, the airbase is missing.' % PLACE_MAX + LEAD, 'function ' + T('stop')]
seq.append(('tpl', 10))
fn['post'] = list(torch_cmds); seq.append(('post', GAP))
last_move = len(seq) + len(vsteps)
for i, (nm_, cmds_, n_, v_) in enumerate(vsteps):     # each plant step runs once per world (mark in command storage)
    fn[nm_] = ['execute if data storage %s {%s:1b} run return 0' % (STO, nm_)] + need_loaded(cmds_) + cmds_ + ['data modify storage %s %s set value 1b' % (STO, nm_)]; seq.append((nm_, GAP))
# a plant step that an error cut off has no mark: it is run again, twice at most; what is still missing then fails the self-check
_vm = [nm_ for nm_, _, _, _ in vsteps]
fn['vdone'] = ['scoreboard players set miss %s 0' % OBJ] + ['execute unless data storage %s {%s:1b} run scoreboard players add miss %s 1' % (STO, k_, OBJ) for k_ in _vm] + [
    'execute if score miss %s matches 0 run return 0' % OBJ, 'scoreboard players add vfix %s 1' % OBJ, 'execute if score vfix %s matches 3.. run return 0' % OBJ] + [
    'execute unless data storage %s {%s:1b} run function %s' % (STO, k_, T(k_)) for k_ in _vm] + [AGAIN]
seq.append(('vdone', GAP))
SETTLE = 120                                          # ticks between the last plant step and the check + release (leaves, water and falling blocks have settled by then)
fn['settle'] = ['schedule function %s %dt replace' % (T('tick'), SETTLE)] + ['effect give @a[%s] minecraft:resistance 60 4 true' % b_ for b_ in BOXES]; seq.append(('settle', SETTLE))
# ---- the self-check
checks = [(p_, n_, 'airbase block') for p_, n_ in probes]
land = []                                             # samples of the finished land, by kind, spread out: (cell, block, words)
_ta = lambda r, c, n_: isair[Wf[gtop[r, c] + 1:gtop[r, c] + 1 + n_, r, c]].all()
_ok = edit & box & ~F & ~roadcol & ch.any(0); _fe = np.zeros((NZ, NX), bool)
for (a_, b_) in feet_all: _fe[b_ - GZ, a_ - GX] = True
def sample(mask_, n_, gap_, what, cell):              # n_ columns of the mask, at least gap_ blocks apart
    rr, cc = np.nonzero(mask_ & ~_fe); got = []
    for i_ in np.random.default_rng(7).permutation(len(rr)):
        r, c = int(rr[i_]), int(cc[i_])
        if any((r - q[0]) ** 2 + (c - q[1]) ** 2 < gap_ ** 2 for q in got): continue
        cs_ = cell(r, c)
        if cs_ is None: continue
        got.append((r, c)); land.extend(((c + GX, y_, r + GZ), n2_, what) for y_, n2_ in cs_)
        if len(got) >= n_: break
    assert len(got) >= n_, ('too few cells for the self-check', what, len(got))
grs, snd = nid['minecraft:grass_block'], nid['minecraft:sand']; topn = lambda r, c: fnames[surf_id[r, c]].split('[')[0]
sample(_ok & (gtop - N0 >= 3) & (surf_id == grs), 6, 50, 'raised ground', lambda r, c: [(int(gtop[r, c]), topn(r, c))])
sample(_ok & (N0 - gtop >= 2) & (surf_id == grs), 6, 50, 'lowered ground', lambda r, c: [(int(gtop[r, c]), topn(r, c)), (int(N0[r, c]), 'minecraft:air')] if _ta(r, c, int(N0[r, c] - gtop[r, c]) + 1) else None)
sample(_ok & np.isin(surf_id, [snd, nid['minecraft:gravel']]) & (gtop >= SEA) & (gtop <= SEA + 3), 6, 60, 'coast', lambda r, c: [(int(gtop[r, c]), topn(r, c))])
if pad_open.any(): sample(_ok & pad_open & (surf_id == grs) & (N0 - gtop >= 1), 3, 9, 'slope beside the yard', lambda r, c: [(int(gtop[r, c]), topn(r, c)), (int(N0[r, c]), 'minecraft:air')] if isair[Wf[int(N0[r, c]), r, c]] else None)
sample(_ok & (gtop <= SEA - 4) & (N0 > SEA), 4, 60, 'sea where the slab was', lambda r, c: [(SEA, 'minecraft:water'), (int(N0[r, c]), 'minecraft:air')] if Wf[SEA, r, c] == id_water and isair[Wf[int(N0[r, c]), r, c]] else None)
_ro = json.load(open(args.route)).get('options', {}) if args.route and os.path.exists(args.route) else {}
# (the route file lists a cell as x, z, y)
_yc = {(c_[0], c_[2], c_[1]) for c_ in _ro.get('yard', {}).get('cells', [])}; _ap = _ro.get('door', {}).get('apron')
def roadkind(c_):
    if _ap and _ap['x'][0] <= c_[0] <= _ap['x'][1] and _ap['rows'][0] <= c_[2] <= _ap['rows'][1]: return 'level place for the future door'
    return 'road to the yard' if (c_[0], c_[1], c_[2]) in _yc else 'road to the future door'
for k_ in ('road to the yard', 'road to the future door', 'level place for the future door'):
    q_ = [c_ for c_ in ROAD if c_[4] in ('full', 'slab_bottom') and roadkind(c_) == k_]
    if _ro: assert len(q_) >= 5, ('no cells of this kind', k_)
    if q_: land += [((c_[0], c_[1], c_[2]), c_[3], k_) for c_ in q_[len(q_) // 10::max(1, len(q_) // 5)][:5]]
_lc = [c_ for c_ in ROAD if c_[4] == 'lamp' and 'lantern' in c_[3]]; land += [((c_[0], c_[1], c_[2]), c_[3], 'road lamp') for c_ in _lc]
_tr = [(k_, s_) for k_, s_ in state_of.items() if is_lg(s_) and (k_[0], k_[2]) in feet_all and k_[1] == gtop[k_[2] - GZ, k_[0] - GX] + 1]
land += [(_tr[i_][0], _tr[i_][1].split('[')[0], 'tree') for i_ in range(0, len(_tr), max(1, len(_tr) // 8))][:8]
def chk(k_, n_, what): return ['execute unless block %d %d %d %s run scoreboard players add bad %s 1' % (k_ + (n_, OBJ)), 'execute unless block %d %d %d %s run say [Airbase] check failed: %s at %d %d %d' % (k_ + (n_, what) + k_)]
fn['fin'] = ['scoreboard players set bad %s 0' % OBJ]
for (p_, n_, w_) in checks: fn['fin'] += chk(p_, n_, w_)
for (tx_, ty_, tz_) in TORCH:                         # dry, on the airbase's grass, nothing above
    fn['fin'] += chk((tx_, ty_, tz_), TORCH_STATE, 'mega torch') + chk((tx_, ty_ - 1, tz_), 'minecraft:grass_block', 'grass under the mega torch') + chk((tx_, ty_ + 1, tz_), 'minecraft:air', 'free space above the mega torch')
for k_ in _vm: fn['fin'] += ['execute unless data storage %s {%s:1b} run %s' % (STO, k_, q) for q in ('scoreboard players add bad %s 1' % OBJ, 'say [Airbase] check failed: trees and grass, step %s did not finish' % k_)]
fn['fin'] += ['execute if score full %s matches 1 run function %s' % (OBJ, T('fin2'))]
fn['fin2'] = [q for (p_, n_, w_) in land for q in chk(p_, n_, w_)]
fn['fin'] += ['execute if score bad %s matches 0 run data modify storage %s done set value 1b' % (OBJ, STO), 'execute if score bad %s matches 0 run data modify storage %s built set value 1b' % (OBJ, STO), 'execute if score bad %s matches 0 run data modify storage %s version set value "%s"' % (OBJ, STO, VER),
              'execute if score bad %s matches 0 run say [Airbase] Done. Self-check passed: the airbase stands, %d of %d mega torches are in place, land, road and trees are finished.' % (OBJ, len(TORCH), len(TORCH)),
              'execute if score bad %s matches 0 run say [Airbase] Now type /save-all flush and wait for "Saved the game". Wait 10 seconds, then type it once more.' % OBJ,
              'execute if score bad %s matches 0 run tellraw @a {"text":"[Airbase] Done.","color":"green"}' % OBJ,
              'execute unless score bad %s matches 0 run say [Airbase] PROBLEM: the self-check failed (see the lines above).' % OBJ + LEADS,
              'function ' + T('stop')]
seq.append(('fin', GAP))
# ---- the driver
NSTEP = len(seq)
_g = [k_ for k_, _ in seq].index('guard') + 1; assert _g + 1 == first_t
fn['tick'] = [RUNS, 'schedule function %s %dt replace' % (T('tick'), GAP), 'scoreboard players add step %s 1' % OBJ,
              'execute if score step %s matches %d.. unless score full %s matches 1 unless data storage %s {built:1b} run return run function %s' % (OBJ, first_t, OBJ, STO, T('noyes')),      # nothing is built without the guard's yes
              'execute if data storage %s {terrain:1b} if score step %s matches %d..%d run scoreboard players set step %s %d' % (STO, OBJ, first_t, last_t + 1, OBJ, last_t + 2),       # terrain is finished in this world: go on with the airbase
              'execute if score full %s matches 1 if score step %s matches %d..%d run function %s' % (OBJ, OBJ, first_t, last_move, T('move')),
              'execute if score full %s matches 1 if score step %s matches %d..%d run function %s' % (OBJ, OBJ, first_t, last_move, T('shield'))]
# somebody who walks in, joins or comes back to life in there all the same: he is not hurt by the ground that rises (resistance for 5 seconds, renewed), and he is told every half minute
fn['shield'] = ['effect give @a[%s] minecraft:resistance 5 4 true' % b_ for b_ in BOXES] + ['scoreboard players remove outw %s 1' % OBJ, 'execute if score outw %s matches 1.. run return 0' % OBJ] + [
    'execute as %s run function %s' % (p_, T('out')) for p_ in PLAYERS]
fn['out'] = ['scoreboard players set outw %s %d' % (OBJ, 600 // GAP), 'say [Airbase] @s is in the work area while it is being built. Walk west onto your iron pad now.']
for i, (nm_, gap_) in enumerate(seq, 1):
    if gap_ != GAP: fn['tick'].append('execute if score step %s matches %d run schedule function %s %dt replace' % (OBJ, i, T('tick'), gap_))
    fn['tick'].append('execute if score step %s matches %d run return run function %s' % (OBJ, i, T(nm_)))
fn['tick'].append('execute if score step %s matches %d.. run function %s' % (OBJ, NSTEP + 1, T('stop')))
# every step does nothing when it is typed by hand outside a run
for k_ in [q for q, _ in seq] + ['fin2', 'move', 'shield', 'out', 'people', 'go', 'veh', 'occ', 'notloaded']:
    if fn[k_][0] != RUNS: fn[k_] = [RUNS] + fn[k_]
# the start looks whether the airbase of a finished record really stands (when that place is loaded); the guard whether one stands without a record
EN['start'][EN['start'].index('@NOBASE@')] = ('execute if data storage %s {done:1b} if loaded %d %d %d unless block %d %d %d %s run return run say [Airbase] PROBLEM: this world\'s record says that the airbase is '
                                              'finished, but it is not there.' % ((STO,) + pa[0] + pa[0] + (pa[1],)) + LEAD)
fn['guard'][fn['guard'].index('@NORECORD@')] = 'execute unless data storage %s {terrain:1b} %s run return run function %s' % (STO, stands, T('norecord'))
assert not any('@' in q[:1] or 'tell the admin' in q.lower() for v_ in list(fn.values()) + list(EN.values()) for q in v_)
fn = {**{FP + k_: v_ for k_, v_ in fn.items()}, **EN}
_hv = hashlib.sha1(json.dumps([sorted(fn.items()), tag_old, tag_open, tag_lplant, tag_loose, sorted(junk_ids), ANIMALS, FISH, KEEP, WHEEL]).encode())
_hv.update(open(tpl['file'], 'rb').read()); VER = _hv.hexdigest()[:10]
fn = {k_: [q.replace('@VER@', VER) for q in v_] for k_, v_ in fn.items()}
known = set(fn)
for k_, v_ in fn.items():                             # every function a command names exists in this pack; every line is one command
    for q in v_:
        assert '\n' not in q and not q.startswith('/') and q.strip() == q, (k_, q)
        for m_ in re.finditer(r'function terra:([a-z0-9_]+)', q):
            if q.startswith('say') or ' run say ' in q: continue
            assert m_.group(1) in known, (k_, q)
ncmd = sum(len(v) for v in fn.values())
assert max(len(v) for v in fn.values()) < 60000
os.makedirs(args.out, exist_ok=True)
zp = os.path.join(args.out, 'airbase_terrain.zip')
z_ = zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED)
tagj = lambda v: json.dumps({'replace': True, 'values': [{'id': k_, 'required': False} for k_ in v]})
def w(nm, data):
    zi = zipfile.ZipInfo(nm, (2026, 12, 24, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o644 << 16; z_.writestr(zi, data)
w('pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'Airbase in natural terrain with the yard road (%s)' % VER}}))
tag_free = ['minecraft:air', 'minecraft:cave_air', 'minecraft:short_grass', 'minecraft:fern', 'minecraft:tall_grass', 'minecraft:large_fern', 'biomesoplenty:sprout', 'biomesoplenty:yellow_maple_leaf_pile',
            'biomesoplenty:orange_maple_leaf_pile', 'minecraft:dandelion', 'minecraft:poppy']
for nm, v in (('old', tag_old), ('rest', tag_rest), ('open', tag_open), ('lplant', tag_lplant), ('loose', tag_loose), ('junk', junk_ids), ('free', tag_free)): w('data/terra/tags/block/%s%s.json' % (TAGP, nm), tagj(v))
w('data/terra/tags/block/junk.json', tagj(junk_ids))   # the same list under the old name: read by the verify suite, used by no command of this pack
for nm, v in (('animals', ANIMALS), ('fish', FISH), ('keep', KEEP), ('selfnamed', ['ars_nouveau:starbuncle'])): w('data/terra/tags/entity_type/%s%s.json' % (TAGP, nm), tagj(v))
ns, nm = tpl['id'].split(':')
w('data/%s/structure/%s.nbt' % (ns, nm), open(tpl['file'], 'rb').read())
for k_, v in fn.items(): w('data/terra/function/%s.mcfunction' % k_, '\n'.join(v) + '\n')
z_.close()

# ------------------------------------------------------------------ plan2.npz, placement.json, report
RH = np.where(np.isnan(roadsurf), 0.0, roadsurf)      # surface height of the road cells (y + 1, or y + 0.5 on a bottom slab); 0 elsewhere
dr = np.where(roadcol & ~lampcol, 0.0, dist(roadcol & ~lampcol, 12) + 4.0)     # 0 on road cells, more than 4 everywhere else
np.savez(os.path.join(args.out, 'plan2.npz'), H=H, edit=edit, F=F, dr=dr, box=box, RH=RH, N0=N0, freeze=freeze, CEIL=CEILg, road=roadcol, lamp=lampcol,
         verge=verge, bank=bank, same=same, changed=ch.any(0), lowest=np.where(ch.any(0), ylo + np.argmax(ch, 0), -999), tree=in_tree, gtop=gtop, zone=zone, biome_names=np.array(BN))
json.dump({'template': {k_: tpl[k_] for k_ in ('id', 'pos', 'rotation', 'forceload', 'file', 'source')}, 'place_command': place_cmd,
           'megatorches': [[int(v) for v in q] for q in TORCH], 'megatorch_state': TORCH_STATE,
           'route': {'source': route_src, 'option': route_meta.get('option'), 'route_option': route_meta.get('option'), 'version': route_meta.get('version'),
                     'door_rows': route_meta.get('door_rows'), 'file_sha256': route_meta.get('file_sha256'), 'cells': len(ROAD), 'columns': int(roadcol.sum()),
                     'yard_strip_ok': strip_ok, 'keep_clear_boxes': len(KEEP_CLEAR), **{k_: route_meta.get(k_) for k_ in ('length', 'width', 'height_change', 'max_step', 'lamp_posts')}},
           'route_option': route_meta.get('option'),
           'probes': [[int(p_[0]), int(p_[1]), int(p_[2]), n_] for p_, n_ in probes], 'forceload_chunks': {'x': [chunks[0][0], chunks[-1][0]], 'z': [min(c[1] for c in chunks), max(c[1] for c in chunks)], 'count': len(chunks)},
           'built_from': REPORT['built_from'], 'version': VER}, open(os.path.join(args.out, 'placement.json'), 'w'), indent=1)
st = model_stats(H, edit)
REPORT.update(version=VER, commands=ncmd, functions=len(fn), steps=[(nm_, len(c_), n_, v_) for nm_, c_, n_, v_ in steps + vsteps], largest_function=max(len(v) for v in fn.values()),
              fill_commands=stat, chunks_forced=len(chunks), trees=trees_n, ground_plants=plants_n, terrain=st, y_range=[ylo, yhi], changed_cells=int(ch.sum()), sequence=[[nm_, g_] for nm_, g_ in seq],
              animal_spots=SPOTS, water_animal_spots=SEASPOTS,
              road={'source': route_src, 'cells': len(ROAD)}, template=place_cmd, template_source=tpl['source'], megatorches=len(TORCH),
              H_range=[int(H[edit].min()), int(H[edit].max())], columns_cut=int((edit & (H < N0)).sum()), columns_filled=int((edit & (H > N0)).sum()))
json.dump(REPORT, open(os.path.join(args.out, 'gen_report.json'), 'w'), indent=1, default=str)
# the predicted finished world (y 30..160 of the whole plan grid, ids; trees and plants with their states; biome of every column), for the picture and
# for the cell by cell comparison with the lab world
np.savez_compressed(os.path.join(args.out, 'pred.npz'), W=Wf[30:161].astype(np.int16), y0=30, x0=GX, z0=GZ, ylo=ylo, yhi=yhi, changed=ch, edit=edit, F=F, bio_x0=CX0_, bio_z0=CZ0_, bio=bsoll, bio_today=btoday)
with gzip.GzipFile(os.path.join(args.out, 'pred.pkl.gz'), 'wb', mtime=0) as f_: f_.write(pickle.dumps({'names': fnames, 'veg': {**state_of, **flora}, 'feet': sorted(feet_all), 'biomes': BN, 'rim_changed': rim_changed}, protocol=4))
say('commands %d in %d functions; terrain steps %d, plant steps %d (largest %d commands, most changed cells in one step %d); chunks forced %d; planned length of the run %.0f s' % (
    ncmd, len(fn), len(steps), len(vsteps), max(len(c_) for _, c_, _, _ in steps + vsteps), max(n_ for _, _, n_, _ in steps + vsteps), len(chunks), sum(g_ for _, g_ in seq) / 20))
say('steps over 3 blocks between edited columns: %d (max %d); rim against untouched ground: max %d, mean %.2f, over 3: %d of %d' % (
    st['steps_over_3_inside'], st['step_max_inside'], st['rim']['max'], st['rim']['mean'], st['rim']['over3'], st['rim']['pairs']))
say('wrote', zp, os.path.getsize(zp), 'bytes, version', VER)
