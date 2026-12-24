#!/usr/bin/env python3
"""hilllib.py - the tools behind hill.py: the block volume (before world and finished world), block classes, the plan as cells, the way from two worlds to commands,
the replay of those commands, and the datapack framework (taken over from the airbase pack's generator terra/gen2.py: one driver function that books its own next call
first, loading in batches, guards, marks for finished steps, self-check, release of exactly the chunks this pack forced).
Coordinates are world coordinates, boxes are inclusive (x0, x1, y0, y1, z0, z1) unless a comment says otherwise."""
import hashlib, json, math, os, re, sys, zipfile
import numpy as np

S = '/tmp/claude-0/s/964308353904/scratchpad/'
for p_ in (S + 'base/v2', S + 'base/joint'):
    if p_ not in sys.path: sys.path.insert(0, p_)
import render3d as R
import r3d_scene as RS

AIR = 'minecraft:air'
mc = lambda s: {'minecraft:' + k for k in s.split()}
AIRS = mc('air cave_air void_air')
WATERS = mc('water bubble_column seagrass tall_seagrass kelp kelp_plant') | {'garnished:vermilion_kelp_plant', 'garnished:vermilion_kelp', 'garnished:voltaic_sea_grass'}
LAVAS = mc('lava')
GRAV = mc('sand gravel red_sand suspicious_sand suspicious_gravel') | {'tfmg:sulfur_dust_block'}
GROUND = mc('stone granite diorite andesite deepslate tuff calcite dripstone_block dirt coarse_dirt rooted_dirt grass_block podzol mycelium mud clay sandstone red_sandstone gravel sand red_sand '
            'smooth_basalt basalt magma_block obsidian amethyst_block budding_amethyst raw_copper_block raw_iron_block moss_block snow_block packed_ice ice terracotta bedrock farmland dirt_path') | {
    'create:limestone', 'create:veridium', 'create:asurine', 'create:scoria', 'create:ochrum', 'create:crimsite', 'tfmg:galena', 'tfmg:fireclay', 'tfmg:lignite', 'tfmg:bauxite',
    'mekanism:block_salt', 'create_new_age:magnetite_block', 'cgs:guano_block'}
PLANTS = mc('short_grass fern tall_grass large_fern dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip pink_tulip oxeye_daisy cornflower lily_of_the_valley sunflower lilac '
            'rose_bush peony dead_bush brown_mushroom red_mushroom sweet_berry_bush moss_carpet glow_lichen vine sugar_cane pumpkin carved_pumpkin jack_o_lantern cobweb snow azalea flowering_azalea '
            'hanging_roots small_amethyst_bud medium_amethyst_bud large_amethyst_bud amethyst_cluster pointed_dripstone brown_mushroom_block red_mushroom_block mushroom_stem') | {
    'biomesoplenty:barley', 'biomesoplenty:toadstool', 'biomesoplenty:sprout', 'biomesoplenty:reed', 'biomesoplenty:yellow_maple_leaf_pile', 'biomesoplenty:orange_maple_leaf_pile',
    'biomesoplenty:red_maple_leaf_pile', 'farmersdelight:wild_onions', 'farmersdelight:wild_cabbages', 'farmersdelight:wild_beetroots', 'farmersdelight:wild_carrots', 'farmersdelight:wild_potatoes',
    'farmersdelight:wild_tomatoes', 'farmersdelight:wild_rice', 'farmersdelight:sandy_shrub', 'ars_nouveau:sourceberry_bush'}
SOFTBUILT = re.compile(r'(rail$|torch$|carpet$|button$|lever$|pressure_plate$|_sign$|banner$|ladder$|(^|_)door$|sliding_door$|redstone_wire$|candle$|tripwire)')
C_AIR, C_WATER, C_LAVA, C_GROUND, C_GRAV, C_PLANT, C_LOG, C_LEAF, C_BUILT, C_SOFT, C_OTHERFLUID = range(11)


def base(st): return st.split('[')[0]


def klass(st):
    n = base(st)
    if n in AIRS: return C_AIR
    if n in WATERS: return C_WATER
    if n in LAVAS: return C_LAVA
    if n in ('ad_astra:oil', 'createdieselgenerators:diesel'): return C_OTHERFLUID
    if n in GRAV: return C_GRAV
    if n in GROUND or n.endswith('_ore'): return C_GROUND
    if n in PLANTS: return C_PLANT
    if n.endswith('_log') and 'stripped' not in n or n.endswith('_wood') and 'stripped' not in n: return C_LOG
    if n.endswith('_leaves'): return C_LEAF
    if SOFTBUILT.search(n.split(':')[1]): return C_SOFT
    return C_BUILT


# ------------------------------------------------------------------ the work volume: before world B, finished world T (same table of states)
class Vol:
    def __init__(v, region, x0, x1, y0, y1, z0, z1):
        v.sc = R.load_world(region, x0, x1, y0, y1, z0, z1)
        if v.sc.missing: raise SystemExit('chunks missing in %s: %s' % (region, v.sc.missing[:5]))
        v.x0, v.y0, v.z0 = v.sc.x0, v.sc.y0, v.sc.z0
        v.B = v.sc.ids.copy(); v.B.setflags(write=False)
        v.T = v.sc.ids; v.ny, v.nz, v.nx = v.B.shape
        v.x1, v.y1, v.z1 = v.x0 + v.nx - 1, v.y0 + v.ny - 1, v.z0 + v.nz - 1
        v.nb = len(v.sc.states)
        v._k = None
    @property
    def states(v): return v.sc.states
    def id(v, st): return v.sc.id(RS.norm_state(st))
    def cls(v):
        """class of every state (grows with the table)"""
        if v._k is None or len(v._k) != len(v.states): v._k = np.array([klass(q) for q in v.states], np.uint8)
        return v._k
    def sl(v, x0, x1, y0, y1, z0, z1): return v.sc.slices(x0, x1, y0, y1, z0, z1)
    def zeros(v, t=bool): return np.zeros(v.B.shape, t)
    def box(v, m, b, val=True):
        """m[box] = val, box given as x0, y0, z0, x1, y1, z1 (the plan's order)"""
        m[v.sl(b[0], b[3], b[1], b[4], b[2], b[5])] = val
    def pos(v, m): a = np.argwhere(m); return [(int(x) + v.x0, int(y) + v.y0, int(z) + v.z0) for y, z, x in a]
    def inside(v, x, y, z): return v.x0 <= x <= v.x1 and v.y0 <= y <= v.y1 and v.z0 <= z <= v.z1
    def put(v, m, st): v.T[m] = v.id(st)
    def setb(v, x, y, z, st):
        if v.inside(x, y, z): v.T[y - v.y0, z - v.z0, x - v.x0] = v.id(st)
    def get(v, x, y, z): return v.states[v.T[y - v.y0, z - v.z0, x - v.x0]] if v.inside(x, y, z) else AIR
    def was(v, x, y, z): return v.states[v.B[y - v.y0, z - v.z0, x - v.x0]] if v.inside(x, y, z) else AIR
    def before_scene(v): s = v.sc.copy(); s.ids = v.B.copy(); return s


def sh(a, dy=0, dz=0, dx=0, fill=False):
    """out[p] = a[p + (dy, dz, dx)], `fill` outside"""
    out = np.full(a.shape, fill, a.dtype); src, dst = [], []
    for d, n in zip((dy, dz, dx), a.shape):
        src.append(slice(max(0, d), n + min(0, d))); dst.append(slice(max(0, -d), n + min(0, -d)))
    out[tuple(dst)] = a[tuple(src)]
    return out


def grow(m, r=1, diag=True):
    """m and everything within r steps (diag: cube, else 6 neighbours per step)"""
    if diag:
        out = m
        for ax in range(3):
            acc = out.copy()
            for k in range(1, r + 1):
                d = [0, 0, 0]; d[ax] = k; acc |= sh(out, *d); d[ax] = -k; acc |= sh(out, *d)
            out = acc
        return out
    out = m.copy()
    for _ in range(r): out = out | sh(out, 1) | sh(out, -1) | sh(out, 0, 1) | sh(out, 0, -1) | sh(out, 0, 0, 1) | sh(out, 0, 0, -1)
    return out


def runs(A):
    """for every cell of A: index of the lowest and highest cell of its vertical run (-1 elsewhere)"""
    n = A.shape[0]; lo = np.full(A.shape, -1, np.int16); hi = np.full(A.shape, -1, np.int16)
    for y in range(n): lo[y] = np.where(A[y], np.where(A[y - 1], lo[y - 1], y) if y else y, -1)
    for y in range(n - 1, -1, -1): hi[y] = np.where(A[y], np.where(A[y + 1], hi[y + 1], y) if y < n - 1 else y, -1)
    return lo, hi


# ------------------------------------------------------------------ from two worlds to commands
def boxes_for(need, may):
    """covers every cell of `need` with boxes that lie completely in `may`; greedy, x first, then z, then y. Returns [(y0, z0, x0, y1, z1, x1)] (array indexes, inclusive)"""
    need = need.copy(); out = []; ny, nz, nx = need.shape
    ys, zs, xs = np.nonzero(need)
    for y, z, x in zip(ys.tolist(), zs.tolist(), xs.tolist()):
        if not need[y, z, x]: continue
        best = None
        for order in ('xzy', 'zxy', 'yxz'):
            a = [y, z, x]; b = [y, z, x]
            for ax_ in order:
                ax = 'yzx'.index(ax_); lim = need.shape[ax]
                while b[ax] + 1 < lim and b[ax] + 1 - a[ax] < 60:
                    q = [slice(a[i], b[i] + 1) for i in range(3)]; q[ax] = b[ax] + 1
                    if not may[tuple(q)].all() or not need[tuple(q)].any(): break
                    b[ax] += 1
                while a[ax] - 1 >= 0 and b[ax] + 1 - a[ax] < 60:
                    q = [slice(a[i], b[i] + 1) for i in range(3)]; q[ax] = a[ax] - 1
                    if not may[tuple(q)].all() or not need[tuple(q)].any(): break
                    a[ax] -= 1
            n = int(need[a[0]:b[0] + 1, a[1]:b[1] + 1, a[2]:b[2] + 1].sum())
            if best is None or n > best[0]: best = (n, a, b)
        n, a, b = best
        need[a[0]:b[0] + 1, a[1]:b[1] + 1, a[2]:b[2] + 1] = False
        out.append((a[0], a[1], a[2], b[0], b[1], b[2]))
    return out
