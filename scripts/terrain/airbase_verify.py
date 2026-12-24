#!/usr/bin/env python3
"""Independent check of an airbase terrain datapack run (design of 2026-12-24: yard road, 12 megatorches, placement.json).

  python3 airbase_verify.py --before <regiondir> --after <world dir> --plan <plan2.npz> --pack <zip> --out <dir>
        [--placement placement.json] [--routes routes.json] [--route-option yard|combined] [--original military_airbase.nbt]
        [--protected protected.json] [--tunnels tunnels.json] [--before-entities <dir>] [--jobs n]

Everything is read from the two worlds; the generator's plan is used only as "the columns the pack may edit" and
"the surface it promised".  Prints one line per check (PASS / FAIL / SKIPPED...), writes result.json (same content as
report.json), report.md and PNG maps to --out.  Exit code 0 only when no check FAILED.

Checks (names of the first version in brackets):
  T0 placement.json, the pack's place command and its structure file agree; the placed file is the owner's airbase
  T1 block ids [V1]   T2 properties   T3 walls / bars / fences joined as in the game's own placement   T4 block entities
  T5 footprint columns hold nothing else   T6 nothing above y 69 on the apron round the footprint   (T7: information)
  M1..M5 megatorches: the 12 cells, waterlogged=false, no water near, footing, no extra one [V2]
  R1 road cells   R2 support   R3 clear air   R4 steps   R5 flush at gate and pad   R6 yard strip list   R7 no other road
     material   R8 lamp posts   R9 keep-clear boxes   [V6 replaced; no route file: SKIPPED-NO-ROUTE]
  P1 pad box   P2 west of the pad edge   P3 yard strip   P4 tunnels   P5 protected.json boxes   P6 owner's megatorches [V2]
  P7 outside the mask [V5a]   P8 inside the mask and junk limits [V5b]   P9 block entities [V5c]
  E2 dropped items / falling blocks [V3]   E3 entities in protected boxes [V5d]   (E1 wheels: information)
  G1 hollows [V3]   G2 surface against the plan [V4]   G3 water [V7]   G4 plants [V8]
Unit tests: test_airbase_verify.py
"""
import argparse, collections, gzip, hashlib, json, os, re, struct, sys, time, zipfile, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np

S_DEFAULT = os.environ.get('AIRBASE_S', '/tmp/claude-0/s/964308353904/scratchpad')

# ---------------------------------------------------------------- design constants (lead's brief, 2026-12-24)
ORIG_POS, ORIG_ROT = (-969, 69, 4600), 'clockwise_90'      # the owner's schematic (457 x 35 x 164) as the game places it
GATE_X, GATE_Z = (-1133, -1132), (4838, 4848)              # rear gate; drive surface = top of the y 69 blocks
PAD_X, PAD_Z = (-1196, -1169), (4843, 4874)                # owner's iron pad + pumpjack: nothing changes, at any y
WEST_X = -1169                                             # nothing changes at x <= this
STRIP_X = (-1168, -1163)                                   # owner's yard strip: only listed road cells (+ support, + air above)
TUNNEL_MARGIN = 8                                          # blocks, box distance in 3-D
SUPPORT_MAX = 6                                            # deepest support fill accepted under a listed road cell
CLEAR = 5                                                  # cells of air required above a drive-surface cell
STEP = 0.5
MEGATORCH = 'torchmaster:megatorch'
WHEEL = 'offroad:borehead_contraption_entity'
def megatorch_cells():
    return [(-1028, 70, 4632 + 56 * k) for k in range(8)] + [(-1127, 70, z) for z in (4744, 4800, 4856, 4912)]
OLD_ROAD = {'minecraft:polished_deepslate', 'minecraft:polished_deepslate_slab', 'minecraft:yellow_concrete',
            'minecraft:polished_deepslate_wall', 'minecraft:lantern'}          # materials of the dropped hill road
DRIVE = ('full', 'slab_bottom', 'slab_top'); KINDS = DRIVE + ('shoulder', 'lamp')
# The cells where the game's own placement of the owner's schematic (sha256 below, clockwise_90 at ORIG_POS) ends with another
# property than the stored state rotated: bars, walls and fences that join a neighbour.  Read from four placements made by the game
# itself in the lab (open air and on a floor, two server runs: identical every time), lifted to y 69.
ORIG_SHA = 'ccf247c8b3866fd9d23e6b21a0995809d734b059647822a0f489cf7d7be861c8'
# the pre-rotated copy the lead chose (rotation none at -1132 69 4600): same cells, same stored states as the original rotated (checked by T0 when the original is at hand)
ROT_SHA, ROT_POS = '82369c7320d4395384ff26d72aba66d0f1354356a17f79b3fe0eaedf341def5d', (-1132, 69, 4600)
_SETTLED = {
    'minecraft:iron_bars[east=false,north=false,south=true,waterlogged=false,west=false]':
        [(-1130, 71, 4849), (-1130, 72, 4849)],
    'minecraft:iron_bars[east=true,north=true,south=true,waterlogged=false,west=false]':
        [(-1130, 71, 4850), (-1130, 71, 4851), (-1130, 71, 4852), (-1130, 71, 4854), (-1130, 72, 4850), (-1130, 72, 4851), (-1130, 72, 4852), (-1130, 72, 4854)],
    'minecraft:polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none]':
        [(-1118, 71, 4829), (-1118, 72, 4829), (-1118, 73, 4829), (-1118, 74, 4829), (-1118, 75, 4829), (-1118, 76, 4829), (-1118, 77, 4829), (-1118, 78, 4829)],
    'minecraft:spruce_fence[east=false,north=false,south=true,waterlogged=false,west=false]':
        [(-1028, 75, 4700), (-1028, 75, 4956)],
    'minecraft:iron_bars[east=true,north=false,south=false,waterlogged=false,west=false]':
        [(-972, 71, 4601), (-972, 71, 5055), (-972, 72, 4601), (-972, 72, 5055), (-972, 73, 4601), (-972, 73, 5055)],
}
SETTLED = {c: st for st, v in _SETTLED.items() for c in v}

# ---------------------------------------------------------------- NBT / Anvil
def nbt(b):
    p = 0
    S = {1: struct.Struct('>b'), 2: struct.Struct('>h'), 3: struct.Struct('>i'), 4: struct.Struct('>q'), 5: struct.Struct('>f'), 6: struct.Struct('>d')}
    H = struct.Struct('>H'); I = struct.Struct('>i')
    def s():
        nonlocal p
        n = H.unpack_from(b, p)[0]; p += 2 + n
        return b[p - n:p].decode('utf8', 'replace')
    def i4():
        nonlocal p
        p += 4
        return I.unpack_from(b, p - 4)[0]
    def t(k):
        nonlocal p
        if k in S:
            st = S[k]; p += st.size
            return st.unpack_from(b, p - st.size)[0]
        if k == 8: return s()
        if k == 10:
            o = {}
            while True:
                e = b[p]; p += 1
                if e == 0: return o
                nm = s(); o[nm] = t(e)
        if k == 9:
            e = b[p]; p += 1; n = i4()
            return [t(e) for _ in range(n)]
        if k in (7, 11, 12):
            n = i4(); dt, w = {7: ('>i1', 1), 11: ('>i4', 4), 12: ('>u8', 8)}[k]
            a = np.frombuffer(b, dt, n, p); p += n * w
            return a
        raise ValueError('bad tag %d' % k)
    k = b[p]; p += 1; s()
    return t(k)

def read_chunk(f, cx, cz):
    i = 4 * ((cx & 31) + (cz & 31) * 32); f.seek(i); h = f.read(4)
    o = int.from_bytes(h[:3], 'big') * 4096
    if len(h) < 4 or not o: return None
    f.seek(o); n = int.from_bytes(f.read(4), 'big'); c = f.read(1)[0]
    if c & 128:
        raise RuntimeError('external .mcc chunk %d,%d not supported' % (cx, cz))
    raw = f.read(n - 1)
    if c == 2: raw = zlib.decompress(raw)
    elif c == 1: raw = gzip.decompress(raw)
    elif c != 3: raise RuntimeError('unsupported chunk compression %d' % c)
    return nbt(raw)

def state_name(p):
    pr = p.get('Properties')
    return p['Name'] + ('[' + ','.join('%s=%s' % kv for kv in sorted(pr.items())) + ']' if pr else '')

def unpack(pal, data):
    if data is None or len(pal) == 1: return np.zeros(4096, np.int32)
    bits = max(4, (len(pal) - 1).bit_length()); per = 64 // bits
    w = data.astype(np.uint64)
    sh = (np.arange(per, dtype=np.uint64) * np.uint64(bits))
    return ((w[:, None] >> sh) & np.uint64((1 << bits) - 1)).reshape(-1)[:4096].astype(np.int32)

YMIN, YMAX = -64, 319
WX0, WX1, WZ0, WZ1, WY1 = -1232, -929, 4560, 5119, 255     # dense window (chunk aligned)

def chunk_job(a):
    bdir, adir, rx, rz, cx, cz = a
    out = {'cx': cx, 'cz': cz}
    res = []
    for d in (bdir, adir):
        path = os.path.join(d, 'r.%d.%d.mca' % (rx, rz))
        if not os.path.exists(path): res.append(None); continue
        with open(path, 'rb') as f: res.append(read_chunk(f, cx, cz))
    b, af = res
    out['have'] = (b is not None, af is not None)
    if b is None and af is None: return out
    out['status'] = tuple(c.get('Status') if c else None for c in res)
    secs = [{}, {}]
    for k, c in enumerate(res):
        if c:
            for s in c.get('sections', []):
                if 'block_states' in s: secs[k][s['Y']] = s['block_states']
    states = ['minecraft:air']; ix = {'minecraft:air': 0}
    def ids(bs):
        if bs is None: return np.zeros(4096, np.int32)
        pal = []
        for p in bs['palette']:
            n = state_name(p)
            if n not in ix: ix[n] = len(states); states.append(n)
            pal.append(ix[n])
        return np.array(pal, np.int32)[unpack(pal, bs.get('data'))]
    inwin = WX0 <= cx * 16 <= WX1 and WZ0 <= cz * 16 <= WZ1
    diffs = []; win = [{}, {}]
    for y in sorted(set(secs[0]) | set(secs[1])):
        if not YMIN <= y * 16 <= YMAX: continue
        bs, as_ = secs[0].get(y), secs[1].get(y)
        both = b is not None and af is not None
        same = both and bs is not None and as_ is not None and bs['palette'] == as_['palette'] and np.array_equal(bs.get('data'), as_.get('data'))
        win_y = inwin and y * 16 <= WY1
        if same and not win_y: continue
        A = ids(bs)
        B = A if same else ids(as_)
        if both and not same:
            j = np.nonzero(A != B)[0]
            if len(j):
                diffs.append((cx * 16 + (j & 15), y * 16 + (j >> 8), cz * 16 + ((j >> 4) & 15), A[j], B[j]))
        if win_y:
            win[0][y] = A.astype(np.int16); win[1][y] = B.astype(np.int16)
    out['diff'] = [np.concatenate([d[i] for d in diffs]).astype(np.int32) for i in range(5)] if diffs else None
    out['win'] = win if inwin else None
    bes = []
    for c in res:
        bes.append([(e['id'], e['x'], e['y'], e['z']) for e in c.get('block_entities', [])] if c else [])
    out['be'] = bes
    orphan = []
    for _, bx, by, bz in bes[0]:
        bs = secs[0].get(by >> 4)
        if bs is not None:
            n = bs['palette'][unpack(bs['palette'], bs.get('data'))[((by & 15) << 8) | ((bz & 15) << 4) | (bx & 15)]]['Name']
        else: n = 'minecraft:air'
        if n in ('minecraft:air', 'minecraft:cave_air'): orphan.append((bx, by, bz))
    out['orphan'] = orphan
    # megatorches present before (anywhere in this chunk): (x, y, z, state before, state after or None)
    mt = []
    if b:
        for y, bs in secs[0].items():
            if any(p['Name'] == MEGATORCH for p in bs['palette']):
                A = ids(bs); tid = [i for i, n in enumerate(states) if n.split('[')[0] == MEGATORCH]
                for j in np.nonzero(np.isin(A, tid))[0]:
                    after = None
                    if y in secs[1]:
                        after = states[ids(secs[1][y])[j]]
                    elif af is not None: after = 'minecraft:air'
                    mt.append((int(cx * 16 + (j & 15)), int(y * 16 + (j >> 8)), int(cz * 16 + ((j >> 4) & 15)), states[A[j]], after))
    out['mt'] = mt
    out['states'] = states
    return out

LIVING, KEPT, RIDER = 1, 2, 4
def read_entities(d):
    """-> ({uuid: (id, (x, y, z), item id or None, flags, health or None)}, chunks with an entity record) or None; passengers included"""
    ents = {}; seen = set()
    if not d or not os.path.isdir(d): return None
    def add(e, rider):
        u = tuple(int(v) for v in e.get('UUID', [])) or (e['id'],) + tuple(e['Pos'])
        fl = (LIVING if 'Health' in e else 0) | (KEPT if (e.get('CustomName') or e.get('PersistenceRequired') or 'Owner' in e) else 0) | (RIDER if rider else 0)
        ents[u] = (e['id'], tuple(float(v) for v in e['Pos']), (e.get('Item') or {}).get('id'), fl, float(e['Health']) if 'Health' in e else None)
        for q in e.get('Passengers', []) or []: add(q, True)
    for fn in os.listdir(d):
        m = re.match(r'r\.(-?\d+)\.(-?\d+)\.mca$', fn)
        if not m: continue
        rx, rz = int(m[1]), int(m[2])
        if not (-4 <= rx <= -1 and 7 <= rz <= 11): continue
        path = os.path.join(d, fn)
        if os.path.getsize(path) < 8192: continue
        with open(path, 'rb') as f:
            for i in range(1024):
                c = read_chunk(f, rx * 32 + i % 32, rz * 32 + i // 32)
                f.seek(4096 + 4 * i)
                if c or int.from_bytes(f.read(4), 'big'): seen.add((rx * 32 + i % 32, rz * 32 + i // 32))   # a cleared record keeps its time stamp
                if not c: continue
                for e in c.get('Entities', []): add(e, False)
    return ents, seen

# ---------------------------------------------------------------- block classes
def names_re(s): return set('minecraft:' + k for k in s.split())
GROUND = names_re('stone granite diorite andesite dirt coarse_dirt rooted_dirt grass_block podzol mycelium mud gravel sand red_sand '
    'sandstone red_sandstone clay deepslate tuff calcite dripstone_block smooth_basalt basalt snow_block packed_ice ice terracotta '
    'obsidian magma_block raw_copper_block raw_iron_block bedrock moss_block') | {
    'create:asurine', 'create:limestone', 'create:scoria', 'create:veridium', 'create:crimsite', 'create:ochrum', 'tfmg:galena',
    'tfmg:fireclay', 'tfmg:lignite', 'tfmg:bauxite', 'mekanism:block_salt', 'create_new_age:magnetite_block',
    'molten_vents:dormant_molten_crimsite', 'molten_vents:dormant_molten_scoria', 'molten_vents:dormant_molten_veridium'}
FLUIDAIR = names_re('air cave_air void_air water lava bubble_column')
PLANT = names_re('short_grass tall_grass fern large_fern dead_bush seagrass tall_seagrass kelp kelp_plant vine glow_lichen lily_pad sugar_cane '
    'brown_mushroom red_mushroom brown_mushroom_block red_mushroom_block mushroom_stem moss_carpet snow dandelion poppy blue_orchid allium '
    'azure_bluet red_tulip orange_tulip white_tulip pink_tulip oxeye_daisy cornflower lily_of_the_valley sunflower lilac rose_bush peony '
    'sweet_berry_bush bamboo cactus azalea flowering_azalea pumpkin melon bee_nest pointed_dripstone hanging_roots cocoa pink_petals') | {
    'biomesoplenty:barley', 'biomesoplenty:toadstool', 'garnished:vermilion_kelp', 'garnished:vermilion_kelp_plant', 'garnished:voltaic_sea_grass',
    # world-generated plants of this pack, read from the mod jars' worldgen features (BOP patch_sprouts / patch_reed) and from the
    # seed-regenerated terrain, which holds 1,615 sprouts where the copy has 1,184
    'biomesoplenty:sprout', 'biomesoplenty:reed'}
# a geode is natural ground (budding amethyst cannot be placed by a player); its crystals are natural too
GROUND |= names_re('amethyst_block budding_amethyst')
NATURAL_OTHER = names_re('amethyst_cluster small_amethyst_bud medium_amethyst_bud large_amethyst_bud')
BULKY = names_re('brown_mushroom_block red_mushroom_block mushroom_stem bamboo cactus azalea flowering_azalea pumpkin melon bee_nest pointed_dripstone')
THIN = ('_carpet', 'torch', '_button', 'lever', '_sign', '_banner', 'ladder', '_pressure_plate', 'redstone_wire', 'tripwire', 'rail', 'fire', '_sapling')
PARTIAL = ('_stairs', '_fence', '_wall', '_pane', 'iron_bars', '_door', '_trapdoor', '_fence_gate', 'chain', 'lantern', 'scaffolding')
def is_ore(n): return n.endswith('_ore')
def is_log(n): return n.endswith(('_log', '_wood')) and 'stripped' not in n
def is_leaf(n): return n.endswith('_leaves')
def is_plant(n):
    """small natural plants; leaf piles (BOP *_maple_leaf_piles features) and Farmer's Delight wild crops (patch_wild_* features) are world-generated"""
    return n in PLANT or n.endswith('_leaf_pile') or n.startswith('farmersdelight:wild_')
def is_veg(n): return is_plant(n) or is_log(n) or is_leaf(n) or n.endswith('_sapling')
def is_ground(n): return n in GROUND or is_ore(n) or n.startswith('molten_vents:dormant_molten_')
def is_natural(n): return is_ground(n) or n in FLUIDAIR or is_veg(n) or n in NATURAL_OTHER
WET = names_re('water bubble_column kelp kelp_plant seagrass tall_seagrass')
AIRS = names_re('air cave_air void_air')
def is_passable(n):
    """nothing a wheel stands on: air, fluids, small plants, thin fittings"""
    return n in FLUIDAIR or (is_plant(n) and n not in BULKY) or n.endswith(THIN)

def parse_state(s):
    """'id[k=v,...]' -> (id, {k: v})"""
    i = s.find('[')
    if i < 0: return s, {}
    return s[:i], dict(q.split('=', 1) for q in s[i + 1:-1].split(',') if q)
def fmt_state(name, props):
    return name + ('[' + ','.join('%s=%s' % kv for kv in sorted(props.items())) + ']' if props else '')
def state_diff(want, got):
    """None when the ids differ, else the property names listed in `want` whose value differs in `got`"""
    wn, wp = parse_state(want); gn, gp = parse_state(got)
    if wn != gn: return None
    return {k for k, v in wp.items() if gp.get(k) != v}
def conn_keys(name):
    """properties a block settles from its neighbours when the game places it (they may differ from the stored state)"""
    if name.endswith('_wall'): return {'north', 'east', 'south', 'west', 'up'}
    if name.endswith(('_fence', '_pane')) or name == 'minecraft:iron_bars': return {'north', 'east', 'south', 'west'}
    if name.endswith('_stairs'): return {'shape'}
    if name.endswith('_fence_gate'): return {'in_wall'}
    return set()
def top_offset(state):
    """height of a block's top face above the cell's y"""
    n, p = parse_state(state)
    return 0.5 if n.endswith('_slab') and p.get('type') == 'bottom' else 1.0
def is_support(state):
    """a block that carries what stands on it: full, not air / fluid / plant / leaves / thin or partial shape"""
    n, p = parse_state(state)
    if is_passable(n) or is_leaf(n) or n.endswith(PARTIAL): return False
    return not (n.endswith('_slab') and p.get('type') == 'bottom')

# ---------------------------------------------------------------- helpers
class Vol:
    """dense window of block-state indexes: a[y - y0, z - z0, x - x0] indexes `states` ('id[k=v,...]' strings)"""
    def __init__(self, a, x0, y0, z0, states):
        self.a, self.x0, self.y0, self.z0, self.states = a, x0, y0, z0, states
    def idx(self, x, y, z):
        """state index at the cell(s); -1 outside the window"""
        x, y, z = np.broadcast_arrays(np.asarray(x, np.int64), np.asarray(y, np.int64), np.asarray(z, np.int64))
        j, k, i = x - self.x0, y - self.y0, z - self.z0
        ny, nz, nx = self.a.shape
        ok = (j >= 0) & (j < nx) & (k >= 0) & (k < ny) & (i >= 0) & (i < nz)
        out = np.full(x.shape, -1, np.int32)
        out[ok] = self.a[k[ok], i[ok], j[ok]]
        return out
    def state(self, x, y, z):
        i = int(self.idx(x, y, z))
        return None if i < 0 else self.states[i]
    def find(self, box, pred):
        """cells of box = (x0, x1, y0, y1, z0, z1) inside the window whose state string satisfies pred -> [(x, y, z, state)]"""
        ids = np.array([i for i, s in enumerate(self.states) if pred(s)], np.int64)
        ny, nz, nx = self.a.shape
        j0, j1 = max(0, box[0] - self.x0), min(nx, box[1] - self.x0 + 1)
        k0, k1 = max(0, box[2] - self.y0), min(ny, box[3] - self.y0 + 1)
        i0, i1 = max(0, box[4] - self.z0), min(nz, box[5] - self.z0 + 1)
        if not len(ids) or j0 >= j1 or k0 >= k1 or i0 >= i1: return []
        sub = self.a[k0:k1, i0:i1, j0:j1]
        k, i, j = np.nonzero(np.isin(sub, ids))
        return [(int(c + j0 + self.x0), int(a + k0 + self.y0), int(b + i0 + self.z0), self.states[sub[a, b, c]]) for a, b, c in zip(k, i, j)]

def load_window(regiondir, x0, x1, y0, y1, z0, z1):
    """dense window of one world (for tests and one-off comparisons; main() has its own two-world loader) -> (Vol, {(x, y, z): block entity id})"""
    states = ['minecraft:air']; ix = {'minecraft:air': 0}; be = {}
    a = np.zeros((y1 - y0 + 1, z1 - z0 + 1, x1 - x0 + 1), np.int16)
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            path = os.path.join(regiondir, 'r.%d.%d.mca' % (cx >> 5, cz >> 5))
            if not os.path.exists(path): continue
            with open(path, 'rb') as f: c = read_chunk(f, cx, cz)
            if not c: continue
            for e in c.get('block_entities', []): be[(e['x'], e['y'], e['z'])] = e['id']
            for s in c.get('sections', []):
                bs = s.get('block_states'); Y = s['Y'] * 16
                if bs is None or Y > y1 or Y + 15 < y0: continue
                pal = []
                for p in bs['palette']:
                    n = state_name(p)
                    if n not in ix: ix[n] = len(states); states.append(n)
                    pal.append(ix[n])
                blk = np.array(pal, np.int16)[unpack(pal, bs.get('data'))].reshape(16, 16, 16)
                ya, yb = max(Y, y0), min(Y + 15, y1); xa, xb = max(cx * 16, x0), min(cx * 16 + 15, x1); za, zb = max(cz * 16, z0), min(cz * 16 + 15, z1)
                a[ya - y0:yb - y0 + 1, za - z0:zb - z0 + 1, xa - x0:xb - x0 + 1] = blk[ya - Y:yb - Y + 1, za - cz * 16:zb - cz * 16 + 1, xa - cx * 16:xb - cx * 16 + 1]
    return Vol(a, x0, y0, z0, states), be

def pack_keys(x, y, z):
    """one int64 per cell"""
    return ((np.asarray(x, np.int64) + (1 << 24)) << 37) | ((np.asarray(z, np.int64) + (1 << 24)) << 12) | (np.asarray(y, np.int64) + 2048)
def col_keys(x, z):
    return ((np.asarray(x, np.int64) + (1 << 24)) << 25) | (np.asarray(z, np.int64) + (1 << 24))
def in_box(x, y, z, b):
    """b = (x0, x1, y0, y1, z0, z1), all inclusive"""
    return (x >= b[0]) & (x <= b[1]) & (y >= b[2]) & (y <= b[3]) & (z >= b[4]) & (z <= b[5])
def grow(b, m): return (b[0] - m, b[1] + m, b[2] - m, b[3] + m, b[4] - m, b[5] + m)

def clusters(x, y, z, extra=None, cell=8, top=12):
    """boxes of 8-block connected cells; extra = array of label ids -> names"""
    x, y, z = np.asarray(x), np.asarray(y), np.asarray(z)
    if len(x) == 0: return []
    kx, kz = x // cell, z // cell
    key = (kx.astype(np.int64) << 32) + kz
    u, inv = np.unique(key, return_inverse=True)
    order = np.argsort(inv, kind='stable'); starts = np.searchsorted(inv[order], np.arange(len(u)))
    first = order[starts]
    cells = {(int(kx[j]), int(kz[j])): i for i, j in enumerate(first)}
    lab = np.full(len(u), -1); n = 0
    for c, i in cells.items():
        if lab[i] >= 0: continue
        st = [c]; lab[i] = n
        while st:
            a, b = st.pop()
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    q = cells.get((a + da, b + db))
                    if q is not None and lab[q] < 0: lab[q] = n; st.append((a + da, b + db))
        n += 1
    L = lab[inv]; out = []
    o = np.argsort(L, kind='stable'); cut = np.searchsorted(L[o], np.arange(n + 1))
    for c in range(n):
        s = o[cut[c]:cut[c + 1]]
        d = {'n': int(len(s)), 'x': [int(x[s].min()), int(x[s].max())], 'y': [int(y[s].min()), int(y[s].max())], 'z': [int(z[s].min()), int(z[s].max())]}
        if extra is not None:
            d['ids'] = dict(collections.Counter(extra[s].tolist()).most_common(5))
        out.append(d)
    out.sort(key=lambda d: -d['n'])
    return out[:top] + ([{'more_boxes': len(out) - top, 'n': sum(d['n'] for d in out[top:])}] if len(out) > top else [])

def boxstr(b):
    if 'more_boxes' in b: return '+%d more boxes (%d)' % (b['more_boxes'], b['n'])
    return 'x %d..%d y %d..%d z %d..%d: %d %s' % (*b['x'], *b['y'], *b['z'], b['n'], b.get('ids', ''))

def dist(m, mx):
    d = np.where(m, 0., 1e6)
    for _ in range(mx):
        p = np.pad(d, 1, constant_values=1e6)
        d = np.minimum(d, np.minimum.reduce([p[:-2, 1:-1] + 1, p[2:, 1:-1] + 1, p[1:-1, :-2] + 1, p[1:-1, 2:] + 1,
                                             p[:-2, :-2] + 1.414, p[2:, 2:] + 1.414, p[:-2, 2:] + 1.414, p[2:, :-2] + 1.414]))
    return d

# ---------------------------------------------------------------- template
ROTS = {'none': 0, 'clockwise_90': 1, '180': 2, 'clockwise_180': 2, 'counterclockwise_90': 3}
_DIRS = ['north', 'east', 'south', 'west']
def rot_dir(d, k): return _DIRS[(_DIRS.index(d) + k) % 4] if d in _DIRS else d
def _rail_shape(v, k):
    if v.startswith('ascending_'): return 'ascending_' + rot_dir(v[10:], k)
    a = {rot_dir(q, k) for q in v.split('_')}
    if a == {'north', 'south'}: return 'north_south'
    if a == {'east', 'west'}: return 'east_west'
    return '%s_%s' % ('north' if 'north' in a else 'south', 'east' if 'east' in a else 'west')
def rotate_props(name, props, k):
    """what the game's BlockState.rotate does to the property kinds found in structures (k = quarter turns clockwise)"""
    out = dict(props)
    if not k or not props: return out
    for key in ('facing', 'horizontal_facing'):
        if key in props: out[key] = rot_dir(props[key], k)
    if k % 2 and props.get('axis') in ('x', 'z'): out['axis'] = 'z' if props['axis'] == 'x' else 'x'
    if str(props.get('rotation', '')).isdigit(): out['rotation'] = str((int(props['rotation']) + 4 * k) % 16)
    for d in _DIRS:
        if d in props: out[rot_dir(d, k)] = props[d]
    if name.endswith('rail') and 'shape' in props: out['shape'] = _rail_shape(props['shape'], k)
    return out

def template_world(T, pos, rot):
    """world cells of every block of a structure placed at pos with a rotation (pivot = origin, no mirror: what /place template does)
    -> wx, wy, wz, palette index per block, [(name, rotated props)] per palette entry"""
    k = ROTS[rot]
    pal = T.get('palette') or (T.get('palettes') or [[]])[0]
    tb = np.array([[b['pos'][0], b['pos'][1], b['pos'][2], b['state']] for b in T['blocks']], np.int64).reshape(-1, 4)
    sx, sy, sz, st = tb.T
    dx, dz = ((sx, sz), (-sz, sx), (-sx, -sz), (sz, -sx))[k]
    exp = [(q['Name'], rotate_props(q['Name'], {a: str(b) for a, b in (q.get('Properties') or {}).items()}, k)) for q in pal]
    return pos[0] + dx, pos[1] + sy, pos[2] + dz, st, exp

def template_box(T, pos, rot):
    """the whole box a structure covers once placed (from its size, not from its blocks) -> (x0, x1, y0, y1, z0, z1)"""
    k = ROTS[rot]; sx, sy, sz = (int(v) for v in T['size'])
    ax, az = ((sx - 1, sz - 1), (-(sz - 1), sx - 1), (-(sx - 1), -(sz - 1)), (sz - 1, -(sx - 1)))[k]
    return (pos[0] + min(0, ax), pos[0] + max(0, ax), pos[1], pos[1] + sy - 1, pos[2] + min(0, az), pos[2] + max(0, az))

def _cells(vol, sub, bad, x0, y0, z0, nfirst=40):
    """summary of the cells of a window part selected by a mask"""
    k, i, j = np.nonzero(bad)
    ids = collections.Counter(vol.states[v].split('[')[0] for v in sub[bad].tolist())
    lay = collections.Counter((k + y0).tolist())
    return {'n': int(len(k)), 'by_id': dict(ids.most_common(15)), 'by_layer': {int(a): int(b) for a, b in sorted(lay.items())},
            'first': [[int(c + x0), int(a + y0), int(b + z0), vol.states[sub[a, b, c]]] for a, b, c in zip(k[:nfirst], i[:nfirst], j[:nfirst])],
            'xyz': (j + x0, k + y0, i + z0)}

def footprint_checks(vol, wx, wy, wz, y0, allow=(), ring=2):
    """The structure stores no air, so it clears nothing: what stood in its way stays.  wx, wy, wz: cells that hold a structure block;
    y0: y of its ground layer.  Footprint = the columns that hold any structure block (not the bounding box).
      foreign: cells at y >= y0 in footprint columns that hold neither a structure block nor air (allow = cells excused: megatorches)
      apron:   cells above y0 that are not air in the columns within `ring` of the footprint, outside it
      edge_above: structure blocks above the ground layer in footprint columns that touch a column outside (from the structure alone)"""
    wx, wy, wz = (np.asarray(v, np.int64) for v in (wx, wy, wz))
    X0, X1, Z0, Z1 = int(wx.min()) - ring, int(wx.max()) + ring, int(wz.min()) - ring, int(wz.max()) + ring
    fp = np.zeros((Z1 - Z0 + 1, X1 - X0 + 1), bool); fp[wz - Z0, wx - X0] = True
    grown = fp
    for _ in range(ring):
        q = np.pad(grown, 1)
        grown = q[:-2, :-2] | q[:-2, 1:-1] | q[:-2, 2:] | q[1:-1, :-2] | q[1:-1, 1:-1] | q[1:-1, 2:] | q[2:, :-2] | q[2:, 1:-1] | q[2:, 2:]
    apron = grown & ~fp
    q = np.pad(fp, 1); edge = fp & ~(q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:])
    up = wy > y0
    r = {'cols': int(fp.sum()), 'box_cols': int((int(wx.max()) - int(wx.min()) + 1) * (int(wz.max()) - int(wz.min()) + 1)), 'apron_cols': int(apron.sum()),
         'edge_cols': int(edge.sum()), 'edge_above': int(edge[wz[up] - Z0, wx[up] - X0].sum()), 'top_y': None}
    ny, nz, nx = vol.a.shape
    j0, j1, i0_, i1_, k0 = X0 - vol.x0, X1 - vol.x0 + 1, Z0 - vol.z0, Z1 - vol.z0 + 1, y0 - vol.y0
    if j0 < 0 or i0_ < 0 or j1 > nx or i1_ > nz or k0 < 0 or k0 >= ny:
        r['outside'] = True; r['foreign'] = r['apron'] = None; return r
    r['outside'] = False; r['top_y'] = vol.y0 + ny - 1
    sub = vol.a[k0:, i0_:i1_, j0:j1]
    mine = np.zeros(sub.shape, bool)
    m = (wy >= y0) & (wy - y0 < sub.shape[0])
    mine[wy[m] - y0, wz[m] - Z0, wx[m] - X0] = True
    for x, y, z in allow:
        if 0 <= y - y0 < sub.shape[0] and Z0 <= z <= Z1 and X0 <= x <= X1: mine[y - y0, z - Z0, x - X0] = True
    filled = ~np.array([st.split('[')[0] in AIRS for st in vol.states])[sub]
    r['foreign'] = _cells(vol, sub, filled & fp[None] & ~mine, X0, y0, Z0)
    over = filled & apron[None]; over[0] = False
    r['apron'] = _cells(vol, sub, over, X0, y0, Z0)
    ground = np.array([is_support(st) for st in vol.states])[sub[0]]
    r['apron_no_ground'] = int((apron & ~ground).sum())
    return r

SKIP_TPL = ('minecraft:structure_void', 'minecraft:jigsaw')
def check_template(vol, wx, wy, wz, st, exp, nfirst=25):
    """compare the cells a structure should fill with the world: ids, then properties (connecting blocks apart)"""
    names = [e[0] for e in exp]
    keep = ~np.isin(st, [i for i, n in enumerate(names) if n in SKIP_TPL])
    wx, wy, wz, st = wx[keep], wy[keep], wz[keep], st[keep]
    got = vol.idx(wx, wy, wz)
    nid = {}
    def code(n): return nid.setdefault(n, len(nid))
    want_c = np.array([code(n) for n in names], np.int64)[st]
    got_c = np.array([code(s.split('[')[0]) for s in vol.states] + [-1], np.int64)[got]      # -1 (outside) -> last entry
    outside = got < 0
    idbad = (want_c != got_c) & ~outside
    decayed = idbad & (want_c == code('minecraft:grass_block')) & (got_c == code('minecraft:dirt'))
    idbad &= ~decayed
    rev = {v: k for k, v in nid.items()}
    id_pairs = collections.Counter(zip(want_c[idbad].tolist(), got_c[idbad].tolist()))
    id_pairs = [{'want': rev[a], 'got': rev[b], 'n': n} for (a, b), n in id_pairs.most_common(20)]
    id_first = [{'pos': [int(wx[i]), int(wy[i]), int(wz[i])], 'want': names[st[i]], 'got': vol.states[got[i]]} for i in np.nonzero(idbad)[0][:nfirst]]
    ok = ~idbad & ~decayed & ~outside
    ns = len(vol.states) + 1
    key = st[ok] * ns + got[ok]
    u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    cls = np.zeros(len(u), np.int8); label = [None] * len(u)
    for j, kk in enumerate(u.tolist()):
        pi, wi = divmod(kk, ns)
        name, want = exp[pi]; gp = parse_state(vol.states[wi])[1]
        d = {a for a, b in want.items() if gp.get(a) != b}
        if d:
            cls[j] = 1 if d <= conn_keys(name) else 2
            label[j] = (fmt_state(name, want), vol.states[wi])
    c = cls[inv]; oi = np.nonzero(ok)[0]
    def pairs(v):
        return [{'want': label[j][0], 'got': label[j][1], 'n': int(cnt[j])} for j in np.argsort(-cnt) if cls[j] == v][:40]
    def first(v):
        return [[int(wx[i]), int(wy[i]), int(wz[i])] for i in oi[c == v][:nfirst]]
    return {'n': int(len(st)), 'outside': int(outside.sum()), 'id_bad': int(idbad.sum()), 'decayed': int(decayed.sum()), 'id_pairs': id_pairs, 'id_first': id_first,
            'state_checked': int(ok.sum()), 'st_other': int((c == 2).sum()), 'st_conn': int((c == 1).sum()),
            'other_pairs': pairs(2), 'conn_pairs': pairs(1), 'other_first': first(2), 'conn_first': first(1),
            'conn_cells': [[int(wx[i]), int(wy[i]), int(wz[i]), vol.states[got[i]]] for i in oi[c == 1][:5000]]}

def compare_settled(conn_cells, settled, state_at=None):
    """connecting cells that ended with another property than stored, against the game's own reference placement.
    conn_cells: [[x, y, z, state in the world]]; settled: {(x, y, z): state}; state_at(x, y, z) -> state, for the report
    -> (number as in the reference, [[cell, reference state, world state]] not as in the reference, [[cell, world state]] not in the reference)"""
    got = {(x, y, z): s for x, y, z, s in conn_cells}
    same = sum(1 for k, s in settled.items() if got.get(k) == s)
    missing = [[list(k), s, got.get(k) or (state_at(*k) if state_at else None)] for k, s in sorted(settled.items()) if got.get(k) != s]
    extra = [[list(k), s] for k, s in sorted(got.items()) if k not in settled]
    return same, missing, extra

_BE = {'barrel': 'barrel', 'chest': 'chest', 'trapped_chest': 'trapped_chest', 'blast_furnace': 'blast_furnace', 'furnace': 'furnace', 'smoker': 'smoker',
       'lectern': 'lectern', 'hopper': 'hopper', 'dispenser': 'dispenser', 'dropper': 'dropper', 'brewing_stand': 'brewing_stand', 'beacon': 'beacon',
       'bell': 'bell', 'campfire': 'campfire', 'soul_campfire': 'campfire', 'comparator': 'comparator', 'daylight_detector': 'daylight_detector',
       'enchanting_table': 'enchanting_table', 'ender_chest': 'ender_chest', 'jukebox': 'jukebox', 'spawner': 'mob_spawner', 'beehive': 'beehive',
       'bee_nest': 'beehive', 'conduit': 'conduit', 'chiseled_bookshelf': 'chiseled_bookshelf', 'decorated_pot': 'decorated_pot', 'crafter': 'crafter',
       'command_block': 'command_block', 'chain_command_block': 'command_block', 'repeating_command_block': 'command_block',
       'trial_spawner': 'trial_spawner', 'vault': 'vault', 'suspicious_sand': 'brushable_block', 'suspicious_gravel': 'brushable_block',
       'sculk_sensor': 'sculk_sensor', 'calibrated_sculk_sensor': 'calibrated_sculk_sensor', 'sculk_catalyst': 'sculk_catalyst',
       'sculk_shrieker': 'sculk_shrieker', 'structure_block': 'structure_block', 'end_portal': 'end_portal', 'end_gateway': 'end_gateway'}
def block_entity_id(name):
    """block-entity type a vanilla block carries (None: none, or not a vanilla block known here)"""
    if not name.startswith('minecraft:'): return None
    n = name[10:]
    if n in _BE: return 'minecraft:' + _BE[n]
    for suf, be in (('_bed', 'bed'), ('_hanging_sign', 'hanging_sign'), ('_sign', 'sign'), ('_banner', 'banner'), ('shulker_box', 'shulker_box'),
                    ('_skull', 'skull'), ('_head', 'skull')):
        if n.endswith(suf): return 'minecraft:' + be
    return None

def expected_block_entities(T, wx, wy, wz, st, exp):
    """{(x, y, z): block entity id} for every block of the structure that carries one (from its id, or from its own nbt)"""
    out = {}
    bid = [block_entity_id(e[0]) for e in exp]
    blocks = T['blocks']
    for i in np.nonzero(np.array([b is not None for b in bid])[st])[0].tolist():
        out[(int(wx[i]), int(wy[i]), int(wz[i]))] = bid[st[i]]
    for i, b in enumerate(blocks):
        if 'nbt' in b and bid[b['state']] is None:
            out[(int(wx[i]), int(wy[i]), int(wz[i]))] = b['nbt'].get('id') or exp[b['state']][0]
    return out

def check_block_entities(expect, be_after, box):
    """expect: {(x, y, z): id}; be_after: {(x, y, z): id} of the after-world; box = footprint volume (x0, x1, y0, y1, z0, z1)"""
    want = collections.Counter(expect.values()); found = collections.Counter(); wrong = []
    for p, i in expect.items():
        g = be_after.get(p)
        if g == i: found[i] += 1
        else: wrong.append([list(p), i, g])
    inside = {p: i for p, i in be_after.items() if box[0] <= p[0] <= box[1] and box[2] <= p[1] <= box[3] and box[4] <= p[2] <= box[5]}
    extra = [[list(p), i] for p, i in inside.items() if p not in expect]
    return {'want': dict(want), 'found': dict(found), 'wrong': wrong, 'extra': extra, 'total_in_box': dict(collections.Counter(inside.values()))}

# ---------------------------------------------------------------- megatorches
def check_megatorches(vol, cells, below, box, placed=()):
    """cells: the design cells; below: {cell: state the structure has under it, or None}; box: footprint volume searched for other megatorches;
    placed: [(x, y, z, state)] megatorches the run put down anywhere"""
    cells = [tuple(c) for c in cells]
    r = {'missing': [], 'state_bad': [], 'water': [], 'below_bad': [], 'covered': [], 'extra': []}
    seen = {}
    for c in cells:
        s = vol.state(*c)
        if s is None or parse_state(s)[0] != MEGATORCH: r['missing'].append([list(c), s]); continue
        seen[c] = s
    for q in placed: seen.setdefault(tuple(q[:3]), q[3])
    for c, s in sorted(seen.items()):
        if parse_state(s)[1].get('waterlogged') != 'false': r['state_bad'].append([list(c), s])
    for c in cells:
        x, y, z = c; wet = []
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                for dz in range(-2, 3):
                    if not (dx or dy or dz): continue
                    s = vol.state(x + dx, y + dy, z + dz)
                    if s is None: continue
                    n, p = parse_state(s)
                    if n in ('minecraft:water', 'minecraft:bubble_column') or p.get('waterlogged') == 'true': wet.append([x + dx, y + dy, z + dz, s])
        if wet: r['water'].append({'torch': list(c), 'n': len(wet), 'first': wet[:4]})
        want, got = below.get(c), vol.state(x, y - 1, z)
        if want is None or got is None or state_diff(want, got) != set(): r['below_bad'].append([list(c), want, got])
        up = vol.state(x, y + 1, z)
        if up is not None and parse_state(up)[0] not in AIRS: r['covered'].append([list(c), up])
    want = set(cells)
    r['extra'] = [[x, y, z, s] for x, y, z, s in vol.find(box, lambda s: parse_state(s)[0] == MEGATORCH) if (x, y, z) not in want]
    r['n'] = len(cells); r['present'] = len(cells) - len(r['missing']); r['states_seen'] = len(seen)
    return r

# ---------------------------------------------------------------- road
def pick_option(options, explicit=None, placement=None):
    """which option of routes.json the pack was built from: the flag, else what placement.json names, else "combined" when it exists, else "yard"
    -> (name, where the choice came from)"""
    if explicit: return explicit, 'flag'
    pl = placement if isinstance(placement, dict) else {}
    r = pl.get('route'); cand = [pl.get('route_option'), pl.get('route_name')]; src = r if isinstance(r, str) else None
    if isinstance(r, dict): cand += [r.get('option'), r.get('name'), r.get('route_name')]; src = r.get('source')
    m = re.search(r'option "([^"]+)"', src) if isinstance(src, str) else None
    if m: cand.append(m[1])
    for c in cand:
        if isinstance(c, str) and c in options: return c, 'placement.json'
    if isinstance(options.get('combined'), dict) and options['combined'].get('cells'): return 'combined', 'default: options.combined exists'
    return 'yard', 'default'

def load_route(path, option=None, placement=None):
    """-> (route dict, None, option name, where the name came from) or (None, why it is missing, name, where)"""
    if not path or not os.path.exists(path): return None, 'no file %s' % path, option, None
    try:
        with open(path) as f: d = json.load(f)
    except Exception as e: return None, 'unreadable %s: %s' % (path, e), option, None
    opts = d.get('options') if isinstance(d.get('options'), dict) else {}
    name, src = pick_option(opts, option, placement)
    o = opts.get(name)
    if not isinstance(o, dict) or not o.get('cells'): return None, 'no option "%s" with cells in %s' % (name, path), name, src
    return o, None, name, src

def parse_box6(q):
    """a box written as a dict (x0 .. z1, or x / y / z pairs, or from / to) or as six numbers in either usual order
    -> (x0, x1, y0, y1, z0, z1) or None.  Six bare numbers are told apart by size, which works at this site only (x < -64, y -64..320, z > 320)"""
    try:
        if isinstance(q, dict):
            if isinstance(q.get('box'), (list, tuple)): return parse_box6(q['box'])
            if all(k in q for k in ('x0', 'x1', 'y0', 'y1', 'z0', 'z1')): v = [q['x0'], q['x1'], q['y0'], q['y1'], q['z0'], q['z1']]
            elif all(isinstance(q.get(k), (list, tuple)) and len(q[k]) == 2 for k in ('x', 'y', 'z')): v = [*q['x'], *q['y'], *q['z']]
            elif all(isinstance(q.get(k), (list, tuple)) and len(q[k]) == 3 for k in ('from', 'to')): v = [q['from'][0], q['to'][0], q['from'][1], q['to'][1], q['from'][2], q['to'][2]]
            else: return None
        elif isinstance(q, (list, tuple)) and len(q) == 2 and all(isinstance(a, (list, tuple)) and len(a) == 3 for a in q):
            v = [q[0][0], q[1][0], q[0][1], q[1][1], q[0][2], q[1][2]]
        elif isinstance(q, (list, tuple)) and len(q) == 6:
            n = [int(a) for a in q]
            xs, ys, zs = [a for a in n if a < -64], [a for a in n if -64 <= a <= 320], [a for a in n if a > 320]
            if not len(xs) == len(ys) == len(zs) == 2: return None
            v = xs + ys + zs
        else: return None
        v = [int(a) for a in v]
        return (min(v[0], v[1]), max(v[0], v[1]), min(v[2], v[3]), max(v[2], v[3]), min(v[4], v[5]), max(v[4], v[5]))
    except Exception: return None

def check_keep_clear(vol, boxes):
    """boxes that must be air after the run: [(x0, x1, y0, y1, z0, z1)] -> dict(cells, n not air, by_id, first, outside the window)"""
    r = {'cells': 0, 'n': 0, 'by_id': collections.Counter(), 'first': [], 'outside': 0, 'per_box': []}
    for b in boxes:
        xs, ys, zs = np.arange(b[0], b[1] + 1), np.arange(b[2], b[3] + 1), np.arange(b[4], b[5] + 1)
        Y, Z, X = np.meshgrid(ys, zs, xs, indexing='ij')
        g = vol.idx(X, Y, Z); r['cells'] += g.size; r['outside'] += int((g < 0).sum())
        air = np.array([st.split('[')[0] in AIRS for st in vol.states] + [True])
        bad = ~air[g]
        r['per_box'].append([list(b), int(bad.sum())]); r['n'] += int(bad.sum())
        for x, y, z, i in zip(X[bad].tolist(), Y[bad].tolist(), Z[bad].tolist(), g[bad].tolist()):
            r['by_id'][vol.states[i].split('[')[0]] += 1
            if len(r['first']) < 40: r['first'].append([x, y, z, vol.states[i]])
    r['by_id'] = dict(r['by_id'].most_common(12))
    return r

def norm_kind(k):
    k = str(k).lower()
    for q in ('slab_bottom', 'slab_top', 'full', 'shoulder', 'lamp'):
        if k.startswith(q): return q
    return None

def route_cells(route):
    """-> [(x, z, y, 'id[state]', kind)], problems"""
    out = []; bad = []
    for q in route['cells']:
        try: c = (int(q[0]), int(q[1]), int(q[2]), str(q[3]), norm_kind(q[4]))
        except Exception: bad.append('malformed cell %r' % (q,)); continue
        if c[4] is None: bad.append('unknown kind %r at %d %d %d' % (q[4], c[0], c[2], c[1]))
        out.append(c)
    dup = [k for k, n in collections.Counter((c[0], c[2], c[1]) for c in out).items() if n > 1]
    bad += ['cell listed twice: %d %d %d' % k for k in dup]
    return out, bad

def surface_near(vol, x, z, yref, up=1, down=4):
    """height of the top face of the highest block a wheel would stand on in column x, z, looking from yref + up down to yref - down; None = a hole"""
    for y in range(yref + up, yref - down - 1, -1):
        s = vol.state(x, y, z)
        if s is None: return None
        if not is_passable(parse_state(s)[0]): return y + top_offset(s)
    return None

def check_road(vol, cells, strip_list=None):
    """cells: [(x, z, y, state, kind)] of routes.json; everything is read from the after-world window `vol`"""
    r = {'n': len(cells)}
    listed = {(x, y, z): (s, k) for x, z, y, s, k in cells}
    # R1 block and state
    bad = []; conn = collections.Counter(); conn_first = []
    for (x, y, z), (s, k) in listed.items():
        g = vol.state(x, y, z)
        d = state_diff(s, g) if g is not None else None
        if d is None: bad.append([[x, y, z], s, g])
        elif d:
            if d <= conn_keys(parse_state(s)[0]):
                conn[(s, g)] += 1
                if len(conn_first) < 10: conn_first.append([x, y, z])
            else: bad.append([[x, y, z], s, g])
    r['cells_bad'] = bad; r['cells_conn'] = [{'want': a, 'got': b, 'n': n} for (a, b), n in conn.most_common()]; r['cells_conn_first'] = conn_first
    # R2 support: a solid full block under every cell (a lamp-post piece may stand on the piece below it)
    uns = []
    for (x, y, z), (s, k) in listed.items():
        g = vol.state(x, y - 1, z)
        on_post = k == 'lamp' and listed.get((x, y - 1, z), (None, None))[1] == 'lamp'
        ok = g is not None and (not is_passable(parse_state(g)[0]) if on_post else is_support(g))
        if not ok: uns.append([[x, y, z], k, g])
    r['unsupported'] = uns
    # R8 lamp posts: every listed piece there (ids; a wall may join a neighbour), no gap, the foot on a solid full block
    posts = {}
    for (x, y, z), (s, k) in listed.items():
        if k == 'lamp': posts.setdefault((x, z), []).append((y, s))
    pbad = []
    for (x, z), v in sorted(posts.items()):
        v.sort(); why = []
        if [q[0] for q in v] != list(range(v[0][0], v[0][0] + len(v))): why.append('gap in the listed pieces')
        for yy, s in v:
            g = vol.state(x, yy, z); d = state_diff(s, g) if g is not None else None
            if d is None or not d <= conn_keys(parse_state(s)[0]): why.append('y %d holds %s, not %s' % (yy, g, s))
        g = vol.state(x, v[0][0] - 1, z)
        if g is None or not is_support(g): why.append('stands on %s' % g)
        if why: pbad.append([[x, z], why])
    r['posts'] = len(posts); r['posts_bad'] = pbad; r['post_heights'] = sorted({len(v) for v in posts.values()})
    # R3 clear air above drive cells
    blocked = []; r['drive'] = 0
    for (x, y, z), (s, k) in listed.items():
        if k not in DRIVE: continue
        r['drive'] += 1
        for d in range(1, CLEAR + 1):
            g = vol.state(x, y + d, z)
            if g is None or parse_state(g)[0] not in AIRS: blocked.append([[x, y + d, z], g]); break
    r['blocked'] = blocked
    # R4 steps between neighbouring surface cells (kerbs included, lamp posts not), heights read from the world
    surf = {}; holes = []
    for (x, y, z), (s, k) in listed.items():
        if k == 'lamp' or k is None: continue
        h = surface_near(vol, x, z, y)
        if h is None: holes.append([x, y, z]); continue
        surf[(x, z)] = h
    steps = []; mx = 0.0; npair = 0
    for (x, z), h in surf.items():
        for q in ((x + 1, z), (x, z + 1)):
            if q in surf:
                npair += 1; d = abs(surf[q] - h); mx = max(mx, d)
                if d > STEP + 1e-9: steps.append([[x, z], list(q), h, surf[q]])
    r['steps'] = steps; r['max_step'] = mx; r['pairs'] = npair; r['holes'] = holes
    off = [[x, y, z, y + top_offset(s), surf.get((x, z))] for (x, y, z), (s, k) in listed.items()
           if k != 'lamp' and k is not None and surf.get((x, z)) is not None and abs(surf[(x, z)] - (y + top_offset(s))) > 1e-9]
    r['surface_not_as_listed'] = off
    # R5 flush where the road meets the gate (the next cell east, across the fence line) and the pad (the next cell west, across its edge)
    cols = {(x, z) for x, z, y, s, k in cells}
    ends = {'gate': [], 'pad': []}
    for (x, y, z), (s, k) in listed.items():
        if k == 'lamp' or k is None or (x, z) not in surf: continue
        for end, nx, bx, bz in (('gate', x + 1, GATE_X, GATE_Z), ('pad', x - 1, PAD_X, PAD_Z)):
            if (nx, z) in cols or not (bx[0] <= nx <= bx[1] and bz[0] <= z <= bz[1]): continue
            ends[end].append([[x, z], [nx, z], surf[(x, z)], surface_near(vol, nx, z, y), k])
    for e, v in ends.items():
        r[e + '_pairs'] = len(v)
        r[e + '_drive_pairs'] = sum(1 for q in v if q[4] in DRIVE)
        r[e + '_bad'] = [q for q in v if q[3] is None or abs(q[2] - q[3]) > STEP + 1e-9]
        r[e + '_max'] = max([abs(q[2] - q[3]) for q in v if q[3] is not None], default=None)
    # R6 the strip cells are exactly the listed strip cells
    mine = {(x, z) for x, z, y, s, k in cells if STRIP_X[0] <= x <= STRIP_X[1]}
    if strip_list is None: r['strip_listed'] = None
    else:
        theirs = {(int(q[0]), int(q[1])) for q in strip_list}
        r['strip_listed'] = len(theirs); r['strip_cells'] = len(mine)
        r['strip_only_in_cells'] = sorted(mine - theirs); r['strip_only_in_list'] = sorted(theirs - mine)
        r['strip_list_outside_strip'] = sorted(q for q in theirs if not STRIP_X[0] <= q[0] <= STRIP_X[1])
    return r

def road_allowed(x, y, z, before_natural, after_solid, after_air, cells, support_max=SUPPORT_MAX):
    """True for changed cells explained by a listed road cell: the cell itself, a solid cell at most support_max under the lowest
    listed cell of its column, or air above the highest listed cell of its column; never when the block before was not natural"""
    x, y, z = (np.asarray(v, np.int64) for v in (x, y, z))
    if not len(cells) or not len(x): return np.zeros(len(x), bool)
    lo, hi = {}, {}
    for cx, cz, cy, s, k in cells:
        lo[(cx, cz)] = min(lo.get((cx, cz), cy), cy); hi[(cx, cz)] = max(hi.get((cx, cz), cy), cy)
    ck = np.array(sorted(int(col_keys(a, b)) for a, b in lo), np.int64)
    lov = np.array([lo[k] for k in sorted(lo, key=lambda q: int(col_keys(*q)))], np.int64)
    hiv = np.array([hi[k] for k in sorted(hi, key=lambda q: int(col_keys(*q)))], np.int64)
    k = col_keys(x, z); i = np.clip(np.searchsorted(ck, k), 0, len(ck) - 1); incol = ck[i] == k
    cellk = np.array(sorted(int(pack_keys(cx, cy, cz)) for cx, cz, cy, s, kd in cells), np.int64)
    pk = pack_keys(x, y, z); j = np.clip(np.searchsorted(cellk, pk), 0, len(cellk) - 1); iscell = cellk[j] == pk
    below = incol & (y < lov[i]) & (y >= lov[i] - support_max) & np.asarray(after_solid, bool)
    above = incol & (y > hiv[i]) & np.asarray(after_air, bool)
    return (iscell | below | above) & np.asarray(before_natural, bool)

def stray_road(id_changed, after_is_material, tmpl, listed):
    """changed cells that became a road material without being a listed road cell or a cell of the airbase structure (bool arrays)"""
    return np.asarray(id_changed, bool) & np.asarray(after_is_material, bool) & ~np.asarray(tmpl, bool) & ~np.asarray(listed, bool)

# ---------------------------------------------------------------- protection
def tunnel_boxes(tj):
    """tunnels.json -> [(id, (x0, x1, y0, y1, z0, z1))]"""
    out = []
    for t in tj.get('tunnels', []):
        for b in t.get('boxes_x0_x1_z0_z1', []):
            out.append((t.get('id', '?'), (int(b[0]), int(b[1]), int(t['floor_block_y']), int(t['roof_block_y']), int(b[2]), int(b[3]))))
    return out

def protected_boxes(pj):
    """protected.json -> [dict(box, what, kind, entity type or None)]"""
    out = []
    for q in pj:
        m = re.match(r'\s*\d+\s*x\s*(\S+)\s*\(entity\)', q.get('what', ''))
        out.append({'box': (int(q['x0']), int(q['x1']), int(q['y0']), int(q['y1']), int(q['z0']), int(q['z1'])), 'what': q.get('what', ''),
                    'kind': q.get('kind', ''), 'entity': m[1] if m else None})
    return out

def zone_masks(x, y, z, tboxes=(), pboxes=(), released=()):
    """masks over changed cells: pad box, west of the pad edge, yard strip, near a tunnel, per protected box (released ones apart)"""
    x, y, z = (np.asarray(v, np.int64) for v in (x, y, z))
    m = {'pad': (x >= PAD_X[0]) & (x <= PAD_X[1]) & (z >= PAD_Z[0]) & (z <= PAD_Z[1]), 'west': x <= WEST_X,
         'strip': (x >= STRIP_X[0]) & (x <= STRIP_X[1]) & (z >= PAD_Z[0]) & (z <= PAD_Z[1]),
         'strip_all_z': (x >= STRIP_X[0]) & (x <= STRIP_X[1])}
    t = np.zeros(len(x), bool); per = {}
    for name, b in tboxes:
        q = in_box(x, y, z, grow(b, TUNNEL_MARGIN)); t |= q; per[name] = per.get(name, 0) + int(q.sum())
    m['tunnel'] = t; m['tunnel_per'] = per
    pb = np.zeros(len(x), bool); rel = np.zeros(len(x), bool); pbn = []
    for i, q in enumerate(pboxes):
        k = in_box(x, y, z, q['box']); pbn.append(int(k.sum()))
        if i in released: rel |= k
        else: pb |= k
    m['pbox'] = pb; m['pbox_released'] = rel & ~pb; m['pbox_n'] = pbn
    return m

def wheel_release(pboxes, eb, ea, seen, wheel=WHEEL):
    """protected boxes that only describe the loose wheels stop counting when the after-world shows the wheels gone: no wheel in the box, and an
    entity record (or a cleared one) for every chunk that held one of its wheels before.  -> ({index}, [(index, n before, n after, why not)])"""
    def inside(e, b): return e[0] == wheel and b[0] <= np.floor(e[1][0]) <= b[1] and b[2] <= np.floor(e[1][1]) <= b[3] and b[4] <= np.floor(e[1][2]) <= b[5]
    rel = set(); info = []
    for i, q in enumerate(pboxes):
        if q['entity'] != wheel: continue
        b = q['box']
        before = [e for e in (eb or {}).values() if inside(e, b)]
        n = None if ea is None else sum(1 for e in ea.values() if inside(e, b))
        unseen = {(int(e[1][0] // 16), int(e[1][2] // 16)) for e in before} - set(seen or ())
        why = 'no entity data for the after-world' if n is None else '%d wheels still in it' % n if n else \
              'the after-world has no entity record for %d chunks that held its wheels (was the entities folder copied into the lab world?)' % len(unseen) if unseen else None
        info.append((i, len(before) if eb is not None else None, n, why))
        if why is None: rel.add(i)
    return rel, info

def changed_cubes(x, y, z, size=8):
    """the size-block cubes that hold a changed cell -> set of int keys"""
    x, y, z = (np.asarray(v, np.int64) // size for v in (x, y, z))
    return set(np.unique(((x + (1 << 20)) << 42) | ((z + (1 << 20)) << 21) | (y + (1 << 10))).tolist())
def near_cubes(pos, cubes, size=8):
    """True when the position lies in a cube that holds a changed cell or in one of the 26 cubes round it (so within size .. 2 * size blocks of a change)"""
    cx, cy, cz = (int(np.floor(v)) // size for v in pos)
    return any((((cx + a + (1 << 20)) << 42) | ((cz + c + (1 << 20)) << 21) | (cy + b + (1 << 10))) in cubes for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1))

# What a mob kind's own loot table can give (minecraft: left out).  Read on 2026-12-24 from data/*/loot_table/entities/*.json of the game's
# server jar and of the mod jars of the pack: every vanilla kind with drops, and the mod kinds that live in the world copies.
_DROPS = {
    'aquaculture:tambaqui': 'aquaculture:tambaqui bone_meal',
    'creeperoverhaul:cave_creeper': 'diamond emerald gunpowder raw_gold raw_iron stone',
    'creeperoverhaul:spruce_creeper': 'gunpowder spruce_log',
    'irons_spellbooks:necromancer': 'irons_spellbooks:arcane_essence irons_spellbooks:scroll',
    'livingthings:crab': 'livingthings:crab livingthings:crab_shell',
    'livingthings:flamingo': 'feather pink_dye',
    'livingthings:owl': 'feather',
    'livingthings:raccoon': 'leather',
    'livingthings:snail': 'slime_ball',
    'blaze': 'blaze_rod',
    'bogged': 'arrow bone tipped_arrow',
    'breeze': 'breeze_rod',
    'cat': 'string',
    'cave_spider': 'spider_eye string',
    'chicken': 'chicken feather',
    'cod': 'bone_meal cod',
    'cow': 'beef leather',
    'creeper': 'gunpowder',
    'dolphin': 'cod',
    'donkey': 'leather',
    'drowned': 'copper_ingot rotten_flesh',
    'elder_guardian': 'cod prismarine_crystals prismarine_shard tide_armor_trim_smithing_template wet_sponge',
    'enderman': 'ender_pearl',
    'evoker': 'emerald totem_of_undying',
    'ghast': 'ghast_tear gunpowder',
    'glow_squid': 'glow_ink_sac',
    'guardian': 'cod prismarine_crystals prismarine_shard',
    'hoglin': 'leather porkchop',
    'horse': 'leather',
    'husk': 'carrot iron_ingot potato rotten_flesh',
    'iron_golem': 'iron_ingot poppy',
    'llama': 'leather',
    'magma_cube': 'magma_cream ochre_froglight pearlescent_froglight verdant_froglight',
    'mooshroom': 'beef leather',
    'mule': 'leather',
    'panda': 'bamboo',
    'parrot': 'feather',
    'phantom': 'phantom_membrane',
    'pig': 'porkchop',
    'pillager': 'ominous_bottle',
    'polar_bear': 'cod salmon',
    'pufferfish': 'bone_meal pufferfish',
    'rabbit': 'rabbit rabbit_foot rabbit_hide',
    'ravager': 'saddle',
    'salmon': 'bone_meal salmon',
    'sheep': 'black_wool blue_wool brown_wool cyan_wool gray_wool green_wool light_blue_wool light_gray_wool lime_wool magenta_wool mutton orange_wool pink_wool purple_wool red_wool white_wool yellow_wool',
    'shulker': 'shulker_shell',
    'skeleton': 'arrow bone',
    'skeleton_horse': 'bone',
    'slime': 'slime_ball',
    'snow_golem': 'snowball',
    'spider': 'spider_eye string',
    'squid': 'ink_sac',
    'stray': 'arrow bone tipped_arrow',
    'strider': 'string',
    'trader_llama': 'leather',
    'tropical_fish': 'bone_meal tropical_fish',
    'turtle': 'bowl seagrass',
    'vindicator': 'emerald',
    'warden': 'sculk_catalyst',
    'witch': 'glass_bottle glowstone_dust gunpowder redstone spider_eye stick sugar',
    'wither_skeleton': 'bone coal wither_skeleton_skull',
    'zoglin': 'rotten_flesh',
    'zombie': 'carrot iron_ingot potato rotten_flesh',
    'zombie_horse': 'rotten_flesh',
    'zombie_villager': 'carrot iron_ingot potato rotten_flesh',
    'zombified_piglin': 'gold_ingot gold_nugget rotten_flesh',
    'zombie_variants:cave_zombie': 'carrot iron_ingot potato rotten_flesh',
}
def drops_of(kind):
    v = _DROPS.get(kind[10:] if kind.startswith('minecraft:') else kind)
    return {q if ':' in q else 'minecraft:' + q for q in v.split()} if v else set()

def classify_items(items, eb, ea, dist_to_change, solid_before, far=16.0, reach=4.5, weak=4.0):
    """New item entities: which count against the pack?  items: [(item id, (x, y, z))]; eb / ea: entities before / after;
    dist_to_change(pos) -> blocks to the nearest changed cell; solid_before(x, y, z) -> the before-copy holds a solid full block there.
    Explained (does not count): no changed cell within `far` blocks; or the before-copy holds, within `reach` blocks, a living entity of a
    kind whose loot table gives the item, which is gone after the run and was dying anyway (health <= weak, or standing inside a solid block).
    -> (counted, explained), each [[item id, [x, y, z], note]]"""
    mobs = [(u, e) for u, e in (eb or {}).items() if e[3] & LIVING and not (ea is not None and u in ea)]
    counted, explained = [], []
    for it, pos in items:
        p = [round(float(v), 1) for v in pos]
        d = dist_to_change(pos)
        if d > far:
            explained.append([it, p, 'no changed cell within %d blocks' % far]); continue
        why = None
        for u, e in mobs:
            if it not in drops_of(e[0]) or sum((a - b) ** 2 for a, b in zip(e[1], pos)) > reach * reach: continue
            h = e[4] if len(e) > 4 else None
            buried = bool(solid_before(*(int(np.floor(v)) for v in e[1])))
            if (h is not None and h <= weak) or buried:
                why = '%s stood at %.1f %.1f %.1f in the before-copy with health %s%s and is gone after the run' % (e[0], *e[1], h, ', inside a solid block' if buried else '')
                break
        if why: explained.append([it, p, why])
        else: counted.append([it, p, 'nearest changed cell %.0f blocks away' % d])
    return counted, explained

# ---------------------------------------------------------------- entities
LOOSE = ('minecraft:item', 'minecraft:falling_block', 'minecraft:experience_orb')
def check_entities(eb, ea, seen, boxes, wheel=WHEEL):
    """eb / ea: {uuid: (id, (x, y, z), item, flags)} before / after (None = no data); seen: chunks with an entity record after;
    boxes: protected boxes (x0, x1, y0, y1, z0, z1).  Wheels are counted only; items and falling blocks are judged elsewhere."""
    def inb(p):
        fx, fy, fz = (int(np.floor(v)) for v in p)
        return any(b[0] <= fx <= b[1] and b[2] <= fy <= b[3] and b[4] <= fz <= b[5] for b in boxes)
    r = {'wheels_before': None if eb is None else sum(1 for e in eb.values() if e[0] == wheel),
         'wheels_after': None if ea is None else sum(1 for e in ea.values() if e[0] == wheel),
         'compared': 0, 'lost': [], 'moved': [], 'new': [], 'not_comparable': [], 'mobs_before': 0, 'mobs_gone': 0, 'mobs_moved': 0, 'lost_elsewhere': []}
    if eb is None or ea is None: return r
    for u, e in eb.items():
        if e[0] == wheel or e[0] in LOOSE: continue
        inside = inb(e[1]); mob = bool(e[3] & LIVING) and not e[3] & KEPT
        if not inside:
            if not e[3] & LIVING and u not in ea and (int(e[1][0] // 16), int(e[1][2] // 16)) in seen: r['lost_elsewhere'].append([e[0], [round(v, 1) for v in e[1]]])
            continue
        a = ea.get(u); rec = [e[0], [round(v, 2) for v in e[1]]]
        if mob: r['mobs_before'] += 1
        if a is None:
            if (int(e[1][0] // 16), int(e[1][2] // 16)) not in seen: r['not_comparable'].append(rec)
            elif mob: r['mobs_gone'] += 1
            else: r['lost'].append(rec)
            continue
        r['compared'] += 1
        far = max(abs(p - q) for p, q in zip(e[1], a[1])) > 0.05
        if a[0] != e[0]: r['lost'].append(rec + ['now ' + a[0]])
        elif far and e[3] & LIVING: r['mobs_moved'] += 1
        elif far: r['moved'].append(rec + [[round(v, 2) for v in a[1]]])
    for u, e in ea.items():
        if u in eb or e[0] in LOOSE or e[0] == wheel or not inb(e[1]): continue
        if e[3] & LIVING and not e[3] & KEPT: continue
        r['new'].append([e[0], [round(v, 2) for v in e[1]]])
    return r

# ---------------------------------------------------------------- main
def sha(b): return hashlib.sha256(b).hexdigest()

def pack_commands(cmds):
    """the pack's template placements and setblocks, also when they sit behind `execute ... run`
    -> (sorted distinct [('place', 'template', id, x, y, z[, rotation])], {(x, y, z): block of the last setblock there})"""
    place = set(); sets = {}
    for c in cmds:
        m = re.search(r'(?:^|\brun )place template (\S+) (-?\d+) (-?\d+) (-?\d+)(?: (\S+))?', c)
        if m: place.add(('place', 'template') + tuple(q for q in m.groups() if q is not None))
        m = re.search(r'(?:^|\brun )setblock (-?\d+) (-?\d+) (-?\d+) (\S+)', c)
        if m: sets[(int(m[1]), int(m[2]), int(m[3]))] = m[4]
    return sorted(place), sets

def pick(explicit, *cands):
    """-> (path or None, where it came from)"""
    if explicit: return (explicit, 'flag') if os.path.exists(explicit) else (None, 'flag: %s not found' % explicit)
    for c in cands:
        if c and os.path.exists(c): return c, 'default'
    return None, 'not found: ' + ' | '.join(c for c in cands if c)

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ('before', 'after', 'plan', 'pack', 'out'): ap.add_argument('--' + a, required=True)
    ap.add_argument('--placement', help='placement.json with a "template" entry (default: next to --pack, then $S/terra/placement.json)')
    ap.add_argument('--routes', '--route', dest='routes', help='routes.json (default: next to --pack, then $S/road/routes.json)')
    ap.add_argument('--route-option', '--option', dest='option', help='option of routes.json to check (default: the one placement.json names, else "combined" when it exists, else "yard")')
    ap.add_argument('--original', help='the owner\'s schematic (default $S/sch/.../military_airbase.nbt)')
    ap.add_argument('--protected', help='protected.json of the site audit'); ap.add_argument('--tunnels', help='tunnels.json')
    ap.add_argument('--before-entities', help='entities folder of the before copy (default: beside --before)')
    ap.add_argument('--jobs', type=int, default=min(6, os.cpu_count() or 4))
    args = ap.parse_args(argv); t0 = time.time()
    os.makedirs(args.out, exist_ok=True)
    areg = os.path.join(args.after, 'region')
    pdir = os.path.dirname(os.path.abspath(args.pack))
    f_place, w_place = pick(args.placement, os.path.join(pdir, 'placement.json'), S_DEFAULT + '/terra/placement.json')
    f_route, w_route = pick(args.routes, os.path.join(pdir, 'routes.json'), S_DEFAULT + '/road/routes.json')
    f_orig, w_orig = pick(args.original, S_DEFAULT + '/sch/schematics/uploaded/Selion/military_airbase.nbt')
    f_prot, w_prot = pick(args.protected, '/home/user/wt-audit/docs/airbase/protected.json')
    f_tun, w_tun = pick(args.tunnels, S_DEFAULT + '/tunnels/tunnels.json')
    inputs = {}
    for k, f, w in (('placement', f_place, w_place), ('routes', f_route, w_route), ('original', f_orig, w_orig), ('protected', f_prot, w_prot), ('tunnels', f_tun, w_tun)):
        inputs[k] = {'path': f, 'from': w, 'sha256': sha(open(f, 'rb').read())[:16] if f else None}
        print('input %-9s %s%s' % (k, f or 'NONE', '' if f and w == 'flag' else ' (%s)' % w))
    inputs['pack'] = {'path': args.pack, 'sha256': sha(open(args.pack, 'rb').read())[:16]}

    res = []; info = []
    def check(cid, name, ok, key, line, **detail):
        st = ok if isinstance(ok, str) else ('SKIPPED' if ok is None else ('PASS' if ok else 'FAIL'))
        res.append({'id': cid, 'name': name, 'status': st, 'key': key, 'line': line, **detail})
        print('%-3s %-16s %s: %s' % (cid, st, name, line), flush=True)
    def note(cid, line, **detail):
        info.append({'id': cid, 'line': line, **detail}); print('%-3s %-16s %s' % (cid, 'info', line), flush=True)

    # ------------------------------------------------ pack
    zf = zipfile.ZipFile(args.pack)
    cmds = []
    for nm in zf.namelist():
        if nm.endswith('.mcfunction'): cmds += zf.read(nm).decode().splitlines()
    def tag(n):
        try: return {v['id'] if isinstance(v, dict) else v for v in json.loads(zf.read('data/terra/tags/block/%s.json' % n))['values']}
        except KeyError: return set()
    junk = tag('junk')
    place, sets = pack_commands(cmds)
    pack_torches = {k: v for k, v in sets.items() if v.split('[')[0] == MEGATORCH}
    pack_road_cmds = sum(1 for c in cmds if c.startswith(('fill ', 'setblock ')) and any(m in c for m in ('polished_deepslate', 'yellow_concrete', 'smooth_stone')))

    # ------------------------------------------------ plan
    P = np.load(args.plan)
    edit, H, F, box = (P[k] for k in ('edit', 'H', 'F', 'box'))
    NZ, NX = H.shape; GX, GZ = -1232, 4570

    # ------------------------------------------------ world
    regs = []
    for fn in sorted(os.listdir(args.before)):
        m = re.match(r'r\.(-?\d+)\.(-?\d+)\.mca$', fn)
        if m: regs.append((int(m[1]), int(m[2])))
    jobs = [(args.before, areg, rx, rz, rx * 32 + i, rz * 32 + j) for rx, rz in regs for i in range(32) for j in range(32)]
    states = ['minecraft:air']; six = {'minecraft:air': 0}
    def gid(n):
        i = six.get(n)
        if i is None: i = six[n] = len(states); states.append(n)
        return i
    sh = ((WY1 - YMIN + 1), WZ1 - WZ0 + 1, WX1 - WX0 + 1)
    B = np.zeros(sh, np.int16); A = np.zeros(sh, np.int16)
    have = np.zeros((2,) + sh[1:], bool)
    D = [[], [], [], [], []]; be = [{}, {}]; mtb = []; orphan = set(); lost = []; new = 0; unfull = set()
    with ProcessPoolExecutor(args.jobs) as ex:
        for r in ex.map(chunk_job, jobs, chunksize=4):
            hb, ha = r['have']; cx, cz = r['cx'], r['cz']
            if hb and not ha: lost.append((cx, cz))
            if ha and not hb: new += 1
            if 'states' not in r: continue
            if r['status'][0] not in (None, 'minecraft:full'): unfull.add((cx, cz))
            m = np.array([gid(n) for n in r['states']], np.int32)
            if r['diff']:
                x, y, zz, a, b = r['diff']
                for i, v in enumerate((x, y, zz, m[a], m[b])): D[i].append(v)
            if r['win'] is not None:
                xo, zo = cx * 16 - WX0, cz * 16 - WZ0
                for k, W, got in ((0, B, hb), (1, A, ha)):
                    if not got: continue
                    have[k, zo:zo + 16, xo:xo + 16] = True
                    for yy, ids in r['win'][k].items():
                        yo = yy * 16 - YMIN
                        W[yo:yo + 16, zo:zo + 16, xo:xo + 16] = m[ids].reshape(16, 16, 16)
            for k in (0, 1):
                for e in r['be'][k]: be[k][e[1:]] = e[0]
            mtb += r['mt']; orphan.update(r['orphan'])
    x, y, zz, da, db = [np.concatenate(v) if v else np.zeros(0, np.int32) for v in D]
    del D
    base = [s.split('[')[0] for s in states]
    # Lootr swaps untouched worldgen loot containers for its own on load: not a change made by the pack
    if len(da):
        nb = np.array(base, object)
        lootr = np.isin(nb[da], ['minecraft:chest', 'minecraft:barrel', 'minecraft:trapped_chest']) & np.isin(nb[db], ['lootr:lootr_chest', 'lootr:lootr_barrel', 'lootr:lootr_trapped_chest'])
        x, y, zz, da, db = (v[~lootr] for v in (x, y, zz, da, db))
    else: lootr = np.zeros(0, bool)
    bases = sorted(set(base)); bix = {n: i for i, n in enumerate(bases)}
    bases_a = np.array(bases, object)
    s2b = np.array([bix[n] for n in base], np.int16)
    def lut(pred): return np.array([bool(pred(n)) for n in base])
    L_ground, L_air, L_wet = lut(is_ground), lut(lambda n: n in AIRS), lut(lambda n: n in WET)
    L_water = lut(lambda n: n == 'minecraft:water')
    L_solid = np.array([is_support(s) for s in states])
    vol = Vol(A, WX0, YMIN, WZ0, states)
    states_a = np.array(states, object)
    def pairs_of(m, top=12):
        """most frequent (before -> after) state pairs among the changed cells selected by m"""
        if not m.any(): return {}
        u, n = np.unique(np.stack([da[m], db[m]], 1), axis=0, return_counts=True)
        return {'%s -> %s' % (states[a], states[b]): int(k) for (a, b), k in sorted(zip(u.tolist(), n.tolist()), key=lambda q: -q[1])[:top]}
    def boxes_of(m, top=8): return clusters(x[m], y[m], zz[m], states_a[db[m]], top=top)
    ba, bb = s2b[da], s2b[db]
    Lb = lambda pred: np.array([bool(pred(n)) for n in bases])
    ident = ba != bb                      # the block id changed (not only a property)

    # ------------------------------------------------ route
    placement = {}
    if f_place:
        try:
            with open(f_place) as f: placement = json.load(f)
        except Exception as e: placement = {'_error': str(e)}
    route, why_route, opt_name, opt_src = load_route(f_route or args.routes, args.option, placement)
    print('route option  %s (%s)%s' % (opt_name, opt_src, '' if route else ': ' + str(why_route)))
    cells, route_bad = route_cells(route) if route else ([], [])
    NOROUTE = 'SKIPPED-NO-ROUTE'
    road_mat = OLD_ROAD | {parse_state(c[3])[0] for c in cells}
    road_mat = {n for n in road_mat if not is_natural(n)}
    L_roadmat = lut(lambda n: n in road_mat)
    rdm = np.zeros((NZ, NX), bool)        # plan-grid columns that hold a listed road cell
    for cx_, cz_, cy_, s_, k_ in cells:
        if 0 <= cz_ - GZ < NZ and 0 <= cx_ - GX < NX: rdm[cz_ - GZ, cx_ - GX] = True
    L_nat = lut(is_natural)
    allowed = road_allowed(x, y, zz, L_nat[da], L_solid[db], L_air[db], cells)
    listed_keys = np.array(sorted(int(pack_keys(c[0], c[2], c[1])) for c in cells), np.int64)
    is_listed = np.isin(pack_keys(x, y, zz), listed_keys) if len(cells) else np.zeros(len(x), bool)

    # plan window slice (grid -> dense)
    gz, gx = GZ - WZ0, GX - WX0
    Bg = B[:, gz:gz + NZ, gx:gx + NX]; Ag = A[:, gz:gz + NZ, gx:gx + NX]
    hv = have[0, gz:gz + NZ, gx:gx + NX] & have[1, gz:gz + NZ, gx:gx + NX]
    nochunk = int((edit & ~hv).sum())
    NY = Ag.shape[0]
    def topmost(W, lt, ymax=None):
        out = np.full(W.shape[1:], YMIN - 1, np.int16); left = np.ones(W.shape[1:], bool)
        for k in range(W.shape[0] - 1 if ymax is None else ymax - YMIN, -1, -1):
            hit = left & lt[W[k]]
            out[hit] = k + YMIN; left &= ~hit
            if not left.any(): break
        return out

    def png(name, red, note_=None):
        try:
            from PIL import Image
            g = np.clip((H - 40) * 3, 0, 255).astype(np.uint8)
            im = np.stack([g, g, g], 2)
            im[~edit] = im[~edit] // 3
            im[F] = (im[F] * 0.6 + np.array([0, 0, 90])).astype(np.uint8)
            im[rdm] = [90, 70, 20]
            if note_ is not None: im[note_] = [255, 200, 0]
            im[red] = [255, 0, 0]
            Image.fromarray(im).resize((NX * 2, NZ * 2), Image.NEAREST).save(os.path.join(args.out, name))
        except Exception as e: print('png %s failed: %s' % (name, e))

    # ------------------------------------------------ T template
    tin = placement.get('template') if isinstance(placement.get('template'), dict) else None
    prob = []; tpl = None
    if '_error' in placement: prob.append('placement.json unreadable: ' + placement['_error'])
    pcmd = None
    if len(place) == 1:
        p = place[0]
        try: pcmd = {'id': p[2], 'pos': [int(p[3]), int(p[4]), int(p[5])], 'rotation': p[6] if len(p) > 6 else 'none'}
        except Exception: prob.append('cannot read the pack command %r' % ' '.join(p))
    else: prob.append('the pack holds %d different place template commands' % len(place))
    if tin and all(k in tin for k in ('id', 'pos', 'rotation')):
        tpl = {'id': tin['id'], 'pos': [int(v) for v in tin['pos']], 'rotation': tin['rotation'], 'source': 'placement.json'}
        if pcmd and (pcmd['id'], pcmd['pos'], pcmd['rotation']) != (tpl['id'], tpl['pos'], tpl['rotation']):
            prob.append('pack command "%s" differs from placement.json %s' % (' '.join(place[0]), json.dumps({k: tpl[k] for k in ('id', 'pos', 'rotation')})))
    elif pcmd:
        tpl = dict(pcmd, source='pack command (no template entry in placement.json)')
    T = None; tbytes = None
    if tpl:
        if tpl['rotation'] not in ROTS: prob.append('unknown rotation %r' % tpl['rotation']); tpl = None
    if tpl:
        ns, nm = tpl['id'].split(':', 1) if ':' in tpl['id'] else ('minecraft', tpl['id'])
        zname = 'data/%s/structure/%s.nbt' % (ns, nm)
        if zname in zf.namelist(): tbytes = zf.read(zname)
        else: prob.append('the pack has no %s' % zname)
        pf = (tin or {}).get('file')
        if pf and os.path.exists(pf):
            fb = open(pf, 'rb').read()
            if tbytes is None: tbytes = fb
            elif sha(fb) != sha(tbytes): prob.append('structure in the pack (sha %s) is not the file named in placement.json (sha %s)' % (sha(tbytes)[:12], sha(fb)[:12]))
        elif pf: prob.append('file named in placement.json not found: %s' % pf)
        if tbytes is not None:
            try: T = nbt(gzip.decompress(tbytes))
            except Exception as e: prob.append('structure unreadable: %s' % e)
    exp_w = None; same_note = ''
    if T is not None:
        placed = template_world(T, tpl['pos'], tpl['rotation'])
        exp_w = placed; T_exp = T; ref = 'the placed structure'
        use_settled = (sha(tbytes), tuple(tpl['pos']), tpl['rotation']) in ((ORIG_SHA, ORIG_POS, ORIG_ROT), (ROT_SHA, ROT_POS, 'none'))
        if f_orig:
            ob = open(f_orig, 'rb').read()
            if sha(ob) == sha(tbytes) and (tuple(tpl['pos']), tpl['rotation']) == (ORIG_POS, ORIG_ROT):
                same_note = 'the placed structure is the owner\'s schematic itself, at the original position and rotation'
            else:
                T_orig = nbt(gzip.decompress(ob)); orig = template_world(T_orig, ORIG_POS, ORIG_ROT)
                ko, kp = pack_keys(orig[0], orig[1], orig[2]), pack_keys(placed[0], placed[1], placed[2])
                oo, op = np.argsort(ko), np.argsort(kp)
                so = np.array([fmt_state(*e) for e in orig[4]], object)[orig[3]][oo]; sp = np.array([fmt_state(*e) for e in placed[4]], object)[placed[3]][op]
                if len(ko) != len(kp) or not np.array_equal(ko[oo], kp[op]):
                    prob.append('the placed structure does not fill the same cells as the owner\'s schematic (%d against %d blocks)' % (len(kp), len(ko)))
                else:
                    idd = np.array([a.split('[')[0] != b.split('[')[0] for a, b in zip(so, sp)]); std = (so != sp) & ~idd
                    if idd.any(): prob.append('%d cells of the placed structure hold another block id than the owner\'s schematic' % idd.sum())
                    same_note = 'the placed structure fills the same %d cells with the same ids as the owner\'s schematic; %d cells carry other stored properties %s' % (
                        len(ko), int(std.sum()), dict(collections.Counter('%s | %s' % q for q in zip(so[std].tolist(), sp[std].tolist())).most_common(6)) if std.any() else '')
                exp_w = orig; T_exp = T_orig; ref = 'the owner\'s schematic rotated by the game\'s rule'; use_settled = sha(ob) == ORIG_SHA
        else:
            same_note = 'owner\'s schematic not found: compared with the placed structure only'
            if not use_settled: prob.append('cannot prove that the placed structure is the owner\'s airbase: the schematic was not found and the file is neither it nor the chosen pre-rotated copy')
    check('T0', 'placement', bool(tpl) and T is not None and not prob, len(prob),
          ('%s at %s %s (%s); %s' % (tpl['id'], ' '.join(map(str, tpl['pos'])), tpl['rotation'], tpl['source'], same_note) if tpl else 'no template placement found')
          + (' PROBLEMS: ' + '; '.join(prob) if prob else ''), problems=prob, template=tpl)
    tmpl_mask = np.zeros(A.shape, bool); foot = None; below = {}; expect_be = {}; fp_cols = None; fp_y = None
    if exp_w is None:
        for cid, nm_ in (('T1', 'template ids'), ('T2', 'template states'), ('T3', 'template connecting blocks'), ('T4', 'template block entities'),
                         ('T5', 'footprint columns clear'), ('T6', 'apron round the footprint')):
            check(cid, nm_, False, None, 'no structure to compare with')
    else:
        wx, wy, wz, st_, exp = exp_w
        t = check_template(vol, wx, wy, wz, st_, exp)
        inw = vol.idx(wx, wy, wz) >= 0
        tmpl_mask[wy[inw] - YMIN, wz[inw] - WZ0, wx[inw] - WX0] = True
        foot = (int(wx.min()), int(wx.max()), int(wy.min()), int(wy.max()), int(wz.min()), int(wz.max()))
        over = sum(1 for a, b, c in zip(wx.tolist(), wy.tolist(), wz.tolist()) if (a, b, c) in sets)
        check('T1', 'template ids', not t['id_bad'] and not t['outside'], t['id_bad'] + t['outside'],
              '%d of %d blocks of %s have the right id at their cell, %d wrong (+%d grass turned to dirt, tolerated), %d outside the compared window; footprint x %d..%d y %d..%d z %d..%d; %d template cells are also set by a pack setblock'
              % (t['n'] - t['id_bad'] - t['outside'] - t['decayed'], t['n'], ref, t['id_bad'], t['decayed'], t['outside'], *foot, over),
              mismatches=t['id_pairs'], first=t['id_first'])
        check('T2', 'template states', not t['st_other'] and t['state_checked'] > 0, t['st_other'],
              '%d cells with the right id carry a wrong property (facing, half, axis, waterlogged ...), of %d compared' % (t['st_other'], t['state_checked']),
              pairs=t['other_pairs'], first=t['other_first'])
        plist = '; '.join('%d x %s -> %s' % (q['n'], q['want'].replace('minecraft:', ''), q['got'].replace('minecraft:', '')) for q in t['conn_pairs'][:8]) or 'none'
        if use_settled:
            same, miss, extra = compare_settled(t['conn_cells'], SETTLED, vol.state)
            check('T3', 'template connecting blocks', not miss and not extra and t['state_checked'] > 0, len(miss) + len(extra),
                  '%d walls / bars / fences joined a neighbour (properties other than stored); the game\'s own placement of this schematic has %d such cells: %d are the same here, %d differ from it, %d more that it does not have. Pairs here: %s'
                  % (t['st_conn'], len(SETTLED), same, len(miss), len(extra), plist), not_as_reference=miss[:60], not_in_reference=extra[:60], pairs=t['conn_pairs'])
        else:
            check('T3', 'template connecting blocks', t['state_checked'] > 0, t['st_conn'],
                  '%d walls / bars / fences / stairs joined their neighbours differently from the stored state (the game settles these on placement; no reference placement for this structure, so listed only): %s'
                  % (t['st_conn'], plist), pairs=t['conn_pairs'], first=t['conn_first'])
        expect_be = expected_block_entities(T_exp, wx, wy, wz, st_, exp)
        b4 = check_block_entities(expect_be, be[1], foot)
        check('T4', 'template block entities', not b4['wrong'] and not b4['extra'] and bool(b4['want']), len(b4['wrong']) + len(b4['extra']),
              'expected from the structure %s; found at their cells %s; %d missing or of another type; %d other block entities inside the footprint volume'
              % (dict(sorted(b4['want'].items())), dict(sorted(b4['found'].items())), len(b4['wrong']), len(b4['extra'])),
              wrong=b4['wrong'][:60], extra=b4['extra'][:60], total_in_footprint=b4['total_in_box'])
        sbox = template_box(T, tpl['pos'], tpl['rotation'])
        fp_cols = (wx, wz); fp_y = int(wy.min())
        fc = footprint_checks(vol, wx, wy, wz, sbox[2], allow=[c for c in megatorch_cells() if (vol.state(*c) or '').split('[')[0] == MEGATORCH])
        if fc['outside']:
            check('T5', 'footprint columns clear', False, None, 'the footprint is not inside the compared window')
            check('T6', 'apron round the footprint', False, None, 'the footprint is not inside the compared window')
        else:
            fo, ap_ = fc['foreign'], fc['apron']
            fx, fy, fz = fo.pop('xyz'); axx, ay_, az_ = ap_.pop('xyz')
            check('T5', 'footprint columns clear', not fo['n'], fo['n'],
                  '%d footprint columns (those holding a structure block; the bounding box x %d..%d z %d..%d has %d): %d cells at y %d..%d hold something that is neither a structure block, a design megatorch nor air; by id %s; by layer y %s'
                  % (fc['cols'], sbox[0], sbox[1], sbox[4], sbox[5], fc['box_cols'], fo['n'], sbox[2], fc['top_y'], fo['by_id'], fo['by_layer']),
                  by_id=fo['by_id'], by_layer=fo['by_layer'], first=fo['first'], boxes=clusters(fx, fy, fz))
            check('T6', 'apron round the footprint', not ap_['n'], ap_['n'],
                  '%d columns within 2 of the footprint, outside it: %d cells above y %d are not air; by id %s; by layer y %s; information: %d of those columns have no solid full block at y %d'
                  % (fc['apron_cols'], ap_['n'], sbox[2], ap_['by_id'], ap_['by_layer'], fc['apron_no_ground'], sbox[2]),
                  by_id=ap_['by_id'], by_layer=ap_['by_layer'], first=ap_['first'], boxes=clusters(axx, ay_, az_))
        note('T7', 'structure file: %d blocks above the ground layer in the %d footprint columns that touch a column outside the footprint (0 = nothing of the airbase can join outside terrain sideways)'
             % (fc['edge_above'], fc['edge_cols']), edge_above=fc['edge_above'], edge_cols=fc['edge_cols'])
        ek = pack_keys(wx, wy, wz); eo = np.argsort(ek); eks = ek[eo]
        for c in megatorch_cells():
            k = int(pack_keys(c[0], c[1] - 1, c[2])); i = int(np.searchsorted(eks, k))
            below[c] = fmt_state(*exp[st_[eo[i]]]) if i < len(eks) and eks[i] == k else None

    # ------------------------------------------------ M megatorches
    mcells = megatorch_cells()
    L_mt = np.array([b_ == MEGATORCH for b_ in base])
    newmt = L_mt[db] & ~L_mt[da]
    placed_mt = [(int(a), int(b), int(c), states[d]) for a, b, c, d in zip(x[newmt], y[newmt], zz[newmt], db[newmt])]
    fbox = (foot[0], foot[1], YMIN, WY1, foot[4], foot[5]) if foot else (ORIG_POS[0] - 163, ORIG_POS[0], YMIN, WY1, ORIG_POS[2], ORIG_POS[2] + 456)
    mg = check_megatorches(vol, mcells, below, fbox, placed_mt)
    check('M1', 'megatorch cells', not mg['missing'], len(mg['missing']), '%d of %d design cells (x -1028: z 4632 + 56k; x -1127: z 4744 4800 4856 4912; y 70) hold %s; the pack sets %d megatorches, %d of them on design cells'
          % (mg['present'], mg['n'], MEGATORCH, len(pack_torches), len(set(pack_torches) & set(mcells))), missing=mg['missing'], pack_setblocks=sorted(pack_torches.items()))
    check('M2', 'megatorch state', not mg['state_bad'] and mg['states_seen'] > 0, len(mg['state_bad']),
          '%d of %d megatorches the run put down (or found on design cells) are not waterlogged=false: %s' % (len(mg['state_bad']), mg['states_seen'], dict(collections.Counter(q[1] for q in mg['state_bad']))),
          bad=mg['state_bad'], placed=len(placed_mt))
    check('M3', 'water near megatorches', not mg['water'], sum(q['n'] for q in mg['water']),
          '%d water or waterlogged cells within 2 blocks of the %d design cells (%d torches affected)' % (sum(q['n'] for q in mg['water']), mg['n'], len(mg['water'])), water=mg['water'])
    check('M4', 'megatorch footing', not mg['below_bad'] and not mg['covered'], len(mg['below_bad']) + len(mg['covered']),
          '%d of %d design cells do not stand on the block the structure has there (%s); %d have a block above them'
          % (len(mg['below_bad']), mg['n'], dict(collections.Counter(str(v) for v in below.values())), len(mg['covered'])), below_bad=mg['below_bad'], covered=mg['covered'])
    check('M5', 'extra megatorches', not mg['extra'], len(mg['extra']), '%d megatorches inside the footprint x %d..%d z %d..%d that are not on a design cell'
          % (len(mg['extra']), fbox[0], fbox[1], fbox[4], fbox[5]), extra=mg['extra'])

    # ------------------------------------------------ R road
    in_win = (x >= WX0) & (x <= WX1) & (zz >= WZ0) & (zz <= WZ1) & (y <= WY1)
    is_tmpl = np.zeros(len(x), bool); is_tmpl[in_win] = tmpl_mask[y[in_win] - YMIN, zz[in_win] - WZ0, x[in_win] - WX0]
    stray = stray_road(ident, L_roadmat[db], is_tmpl, is_listed | allowed)       # support of the road's own material under a listed cell is not stray
    if not route:
        for cid, nm_ in (('R1', 'road cells'), ('R2', 'road support'), ('R3', 'road clearance'), ('R4', 'road steps'), ('R5', 'road ends flush'), ('R6', 'yard strip list'),
                         ('R8', 'lamp posts'), ('R9', 'keep-clear boxes')):
            check(cid, nm_, NOROUTE, None, why_route)
        check('R7', 'no hill-road blocks', not stray.any(), int(stray.sum()),
              'no route file, so no road may exist: %d cells became a road material of the dropped hill road %s; the pack holds %d fill/setblock commands naming road materials'
              % (stray.sum(), dict(collections.Counter(bases_a[bb[stray]].tolist()).most_common(6)), pack_road_cmds), boxes=boxes_of(stray), pairs=pairs_of(stray))
    else:
        rr = check_road(vol, cells, route.get('yard_strip_cells'))
        kinds = dict(collections.Counter(c[4] for c in cells))
        others = sorted(k for k, v in ((json.load(open(f_route)).get('options')) or {}).items() if isinstance(v, dict) and v.get('cells') and k != opt_name)
        check('R1', 'road cells', not rr['cells_bad'] and not route_bad, len(rr['cells_bad']) + len(route_bad),
              'option "%s" (%s%s): %d of %d listed cells hold the listed block and state %s; %d wrong or missing; %d connecting cells (lamp-post walls) joined a neighbour %s%s'
              % (opt_name, opt_src, '; other options with cells: ' + ' '.join(others) if others else '',
                 rr['n'] - len(rr['cells_bad']), rr['n'], kinds, len(rr['cells_bad']), sum(q['n'] for q in rr['cells_conn']),
                 [(q['n'], q['got']) for q in rr['cells_conn'][:3]] if rr['cells_conn'] else '', '; route file problems: ' + '; '.join(route_bad[:5]) if route_bad else ''),
              bad=rr['cells_bad'][:80], bad_pairs=dict(collections.Counter('%s | %s' % (q[1], q[2]) for q in rr['cells_bad']).most_common(12)),
              connecting=rr['cells_conn'], connecting_first=rr['cells_conn_first'], route_problems=route_bad)
        check('R2', 'road support', not rr['unsupported'], len(rr['unsupported']), '%d of %d listed cells have no solid full block directly under them %s'
              % (len(rr['unsupported']), rr['n'], dict(collections.Counter(str(q[2]) for q in rr['unsupported']).most_common(5))), unsupported=rr['unsupported'][:80])
        check('R3', 'road clearance', not rr['blocked'] and rr['drive'] > 0, len(rr['blocked']), '%d of %d drive-surface cells lack %d cells of air above them %s'
              % (len(rr['blocked']), rr['drive'], CLEAR, dict(collections.Counter(str(q[1]) for q in rr['blocked']).most_common(5))), blocked=rr['blocked'][:80])
        check('R4', 'road steps', not rr['steps'] and not rr['holes'] and rr['pairs'] > 0, len(rr['steps']) + len(rr['holes']),
              '%d steps above %.1f between neighbouring road cells (along and across; kerbs included), largest step %.1f over %d pairs; %d cells with no surface within 4 below; %d cells whose surface is not the listed height'
              % (len(rr['steps']), STEP, rr['max_step'], rr['pairs'], len(rr['holes']), len(rr['surface_not_as_listed'])),
              steps=rr['steps'][:60], holes=rr['holes'][:60], surface_not_as_listed=rr['surface_not_as_listed'][:60])
        fmt = lambda v: 'none' if v is None else '%.1f' % v
        check('R5', 'road ends flush', not rr['gate_bad'] and not rr['pad_bad'] and rr['gate_drive_pairs'] > 0 and rr['pad_drive_pairs'] > 0, len(rr['gate_bad']) + len(rr['pad_bad']),
              'gate (x %d..%d, z %d..%d): %d road cells touch it (%d drive cells), %d differ by more than %.1f, largest %s; pad edge (x <= %d, z %d..%d): %d touch it (%d drive cells), %d differ, largest %s'
              % (*GATE_X, *GATE_Z, rr['gate_pairs'], rr['gate_drive_pairs'], len(rr['gate_bad']), STEP, fmt(rr['gate_max']),
                 PAD_X[1], *PAD_Z, rr['pad_pairs'], rr['pad_drive_pairs'], len(rr['pad_bad']), fmt(rr['pad_max'])), gate_bad=rr['gate_bad'], pad_bad=rr['pad_bad'])
        if rr['strip_listed'] is None: check('R6', 'yard strip list', False, None, 'routes.json has no yard_strip_cells list')
        else:
            nbad = len(rr['strip_only_in_cells']) + len(rr['strip_only_in_list']) + len(rr['strip_list_outside_strip'])
            check('R6', 'yard strip list', not nbad and rr['strip_listed'] > 0, nbad,
                  'road columns at x %d..%d: %d; yard_strip_cells: %d; %d only in cells, %d only in the list, %d list entries outside the strip'
                  % (*STRIP_X, rr['strip_cells'], rr['strip_listed'], len(rr['strip_only_in_cells']), len(rr['strip_only_in_list']), len(rr['strip_list_outside_strip'])),
                  only_in_cells=rr['strip_only_in_cells'], only_in_list=rr['strip_only_in_list'], outside=rr['strip_list_outside_strip'])
        check('R8', 'lamp posts', not rr['posts_bad'], len(rr['posts_bad']),
              '%d of %d lamp posts complete (every listed piece in place, pieces per post %s) and standing on a solid full block; routes.json lamp_posts lists %s'
              % (rr['posts'] - len(rr['posts_bad']), rr['posts'], rr['post_heights'], len(route['lamp_posts']) if isinstance(route.get('lamp_posts'), list) else 'none'), bad=rr['posts_bad'])
        kc = route.get('keep_clear')
        if not kc: check('R9', 'keep-clear boxes', None, None, 'option "%s" has no keep_clear list' % opt_name)
        else:
            kb = [parse_box6(q) for q in kc]; unread = [q for q, b in zip(kc, kb) if b is None]
            kr = check_keep_clear(vol, [b for b in kb if b])
            check('R9', 'keep-clear boxes', not kr['n'] and not unread and not kr['outside'], kr['n'] + len(unread) + kr['outside'],
                  '%d boxes, %d cells that must be air: %d are not %s; %d entries not understood; %d cells outside the compared window'
                  % (len(kb) - len(unread), kr['cells'], kr['n'], kr['by_id'], len(unread), kr['outside']), per_box=kr['per_box'], first=kr['first'], unread=unread[:10])
        check('R7', 'stray road blocks', not stray.any(), int(stray.sum()),
              '%d cells became a road material (%s) without being a listed road cell or an airbase block %s'
              % (stray.sum(), ' '.join(sorted(n.replace('minecraft:', '') for n in road_mat)), dict(collections.Counter(bases_a[bb[stray]].tolist()).most_common(6))),
              boxes=boxes_of(stray), pairs=pairs_of(stray))

    # ------------------------------------------------ entities (read once)
    ebdir = args.before_entities or os.path.join(os.path.dirname(os.path.abspath(args.before)), 'entities')
    eb, _ = read_entities(ebdir) or (None, set())
    ea, ea_seen = read_entities(os.path.join(args.after, 'entities')) or (None, set())

    # ------------------------------------------------ P protection of the owner's things
    tb = []; pbx = []; perr = []
    if f_tun:
        try: tb = tunnel_boxes(json.load(open(f_tun)))
        except Exception as e: perr.append('tunnels.json unreadable: %s' % e)
    if f_prot:
        try: pbx = protected_boxes(json.load(open(f_prot)))
        except Exception as e: perr.append('protected.json unreadable: %s' % e)
    released, relinfo = wheel_release(pbx, eb, ea, ea_seen)
    zm = zone_masks(x, y, zz, tb, pbx, released)
    x0, x1 = min(r[0] for r in regs) * 512, max(r[0] for r in regs) * 512 + 511
    z0, z1 = min(r[1] for r in regs) * 512, max(r[1] for r in regs) * 512 + 511
    rim = (x < x0 + 48) | (x > x1 - 48) | (zz < z0 + 48) | (zz > z1 - 48)
    proto = np.zeros(len(x), bool)
    if unfull:
        uk = np.array(sorted((a << 32) + (b & 0xffffffff) for a, b in unfull), np.int64)
        proto = np.isin(((x // 16).astype(np.int64) << 32) + ((zz // 16).astype(np.int64) & 0xffffffff), uk)
    def zline(m): return '%d changed cells (%d with another block id, %d with only a property changed)' % (m.sum(), (m & ident).sum(), (m & ~ident).sum())
    m = zm['pad']
    check('P1', 'pad box', not m.any(), int(m.sum()), 'x %d..%d, z %d..%d, every y: %s' % (*PAD_X, *PAD_Z, zline(m)), pairs=pairs_of(m), boxes=boxes_of(m))
    mw = zm['west']; lab_noise = mw & (rim | proto); m = mw & ~lab_noise
    check('P2', 'west of the pad edge', not m.any(), int(m.sum()),
          'x <= %d over the whole copy (x %d.., z %d..%d): %s; not counted: %d cells in the 48-block rim of the copy or in chunks that were unfinished in the before-copy (the lab finishes those by itself)'
          % (WEST_X, x0, z0, z1, zline(m), lab_noise.sum()), pairs=pairs_of(m), boxes=boxes_of(m), rim_pairs=pairs_of(lab_noise, 6), rim_boxes=boxes_of(lab_noise, 4))
    ms = zm['strip']; m = ms & ~allowed
    beyond = zm['strip_all_z'] & ~ms
    check('P3', 'yard strip', not m.any(), int(m.sum()),
          'x %d..%d, z %d..%d: %d changed cells, %d of them explained by listed road cells (the cell, solid support at most %d under it, air above it), %d not; information: %d changed cells in the same x range at other z (terrain blend, judged by P7 / P8)'
          % (*STRIP_X, *PAD_Z, ms.sum(), (ms & allowed).sum(), SUPPORT_MAX, m.sum(), beyond.sum()), pairs=pairs_of(m), boxes=boxes_of(m), allowed_pairs=pairs_of(ms & allowed, 8))
    m = zm['tunnel']
    check('P4', 'tunnels', not m.any() and bool(tb) and not perr, int(m.sum()) if tb else None,
          ('within %d blocks of %d tunnel boxes (%s; floor y 68 to roof y 79): %s' % (TUNNEL_MARGIN, len(tb), ' '.join(sorted({n for n, _ in tb})), zline(m)) if tb else 'no tunnels.json: cannot be proven')
          + (' ' + '; '.join(perr) if perr else ''), per_tunnel=zm['tunnel_per'], pairs=pairs_of(m), boxes=boxes_of(m))
    m = zm['pbox'] & ~allowed; mr = zm['pbox_released'] & ~allowed
    relnote = '; '.join('wheel box %d (x %d..%d y %d..%d z %d..%d) %s' % (i, *pbx[i]['box'], 'released: %s wheels before, 0 after' % nb_ if why is None else 'NOT released: ' + why)
                        for i, nb_, n, why in relinfo)
    check('P5', 'protected boxes', not m.any() and bool(pbx) and not perr, int(m.sum()) if pbx else None,
          ('%d boxes of protected.json: %d changed cells not explained by a listed road cell (%d explained); %s; in released boxes %d other changed cells (information)'
           % (len(pbx), m.sum(), (zm['pbox'] & allowed).sum(), relnote or 'no wheel boxes', mr.sum()) if pbx else 'no protected.json: cannot be proven'),
          per_box=[{'box': list(q['box']), 'what': q['what'], 'changed': n, 'released': i in released} for i, (q, n) in enumerate(zip(pbx, zm['pbox_n'])) if n],
          pairs=pairs_of(m), boxes=boxes_of(m), released_pairs=pairs_of(mr, 8))
    gone = [list(q) for q in mtb if q[4] != q[3]]
    check('P6', 'owner megatorches', not gone, len(gone),
          '%d megatorches stood in the before-copy %s; %d of them changed or gone' % (len(mtb), [list(q[:3]) for q in mtb], len(gone)), changed=gone)

    # P7 outside the mask
    gi, gj = zz - GZ, x - GX
    ingrid = (gi >= 0) & (gi < NZ) & (gj >= 0) & (gj < NX)
    inm = np.zeros(len(x), bool); inm[ingrid] = edit[gi[ingrid], gj[ingrid]]
    b_air, b_wet, b_leaf, b_log, b_plant = Lb(lambda n: n in AIRS), Lb(lambda n: n in WET), Lb(is_leaf), Lb(is_log), Lb(is_plant)
    b_gd = Lb(lambda n: n in ('minecraft:grass_block', 'minecraft:dirt'))
    b_fluid = Lb(lambda n: n in FLUIDAIR)
    out = ~inm
    cat = np.zeros(len(x), np.int8)           # 0 unexplained
    def setc(m, c): cat[m & out & (cat == 0)] = c
    CATS = ['unexplained', 'listed road cells', 'state only (same id)', 'rim of copied regions', 'leaf decay', 'grass/dirt', 'fluids', 'plant growth/loss',
            'new tree from pack next to mask', 'chunk not fully generated before']
    setc(allowed, 1)
    setc(ba == bb, 2)
    setc(rim, 3)
    setc(b_leaf[ba] & (b_air[bb] | b_wet[bb]), 4)
    setc(b_gd[ba] & b_gd[bb], 5)
    setc((b_fluid[ba] & b_fluid[bb]), 6)
    setc((b_plant[ba] | b_air[ba] | b_wet[ba]) & (b_plant[bb] | b_wet[bb]) | (b_plant[ba] & b_air[bb]), 7)
    close = np.zeros(len(x), bool); close[ingrid] = (dist(edit, 8) <= 8)[gi[ingrid], gj[ingrid]]
    setc(close & (b_air[ba] | b_plant[ba] | b_leaf[ba]) & (b_leaf[bb] | b_log[bb]), 8)
    setc(proto, 9)
    un = out & (cat == 0)
    lab = np.array(['%s -> %s' % (bases[a], bases[b]) for a, b in zip(ba[un].tolist(), bb[un].tolist())], object)
    noise = {CATS[c]: int((out & (cat == c)).sum()) for c in range(1, len(CATS))}
    noise_detail = {}
    for c in range(1, len(CATS)):
        m = out & (cat == c)
        if m.any(): noise_detail[CATS[c]] = {'top': pairs_of(m), 'boxes': clusters(x[m], y[m], zz[m], top=6)}
    check('P7', 'outside the mask', not un.any() and not lost, int(un.sum()), '%d unexplained changed blocks outside the edit columns; explained %s; %d chunks lost, %d new chunks'
          % (un.sum(), {k: v for k, v in noise.items() if v}, len(lost), new),
          pairs=dict(collections.Counter(lab.tolist()).most_common(30)), boxes=clusters(x[un], y[un], zz[un], lab, top=15), noise=noise_detail, lost_chunks=lost[:50])
    try:
        from PIL import Image
        W_, Hh = x1 - x0 + 1, z1 - z0 + 1
        im = np.full((Hh, W_, 3), 30, np.uint8)
        ez, ex_ = np.nonzero(edit); im[ez + GZ - z0, ex_ + GX - x0] = [80, 80, 80]
        for m, c in ((out & (cat != 0), [220, 180, 0]), (un, [255, 0, 0])):
            px, pz = x[m] - x0, zz[m] - z0
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    im[np.clip(pz + dz, 0, Hh - 1), np.clip(px + dx, 0, W_ - 1)] = c
        Image.fromarray(im).save(os.path.join(args.out, 'p7_outside.png'))
    except Exception as e: print('png failed', e)

    # P8 inside the mask: nothing built may change; the junk pass stays inside the old slab
    b_nat = Lb(is_natural)
    b_junk = Lb(lambda n: n in junk)
    ch = inm & (ba != bb) & ~b_nat[ba]
    bad = ch & ~b_junk[ba]; jk = ch & b_junk[ba]
    inbox = np.zeros(len(x), bool); inbox[ingrid] = box[gi[ingrid], gj[ingrid]]
    lab = bases_a[ba[bad]]
    cnt = lambda m: dict(collections.Counter(bases_a[ba[m]].tolist()).most_common(40))
    jout = jk & ~inbox
    check('P8', 'inside the mask', not bad.any() and not jout.any(), int(bad.sum() + jout.sum()),
          '%d blocks that are neither natural nor on the pack\'s junk list were changed %s; junk pass: %d junk-list blocks changed, %d of them outside the old slab'
          % (bad.sum(), pairs_of(bad, 6), jk.sum(), jout.sum()),
          ids=cnt(bad), pairs=pairs_of(bad), boxes=clusters(x[bad], y[bad], zz[bad], lab, top=20), junk_removed=cnt(jk),
          junk_boxes=clusters(x[jk], y[jk], zz[jk], bases_a[ba[jk]], top=20), junk_outside_box=cnt(jout), junk_outside_box_boxes=clusters(x[jout], y[jout], zz[jout], bases_a[ba[jout]]))
    png('p8_built.png', _colmap(bad, gi, gj, NZ, NX), _colmap(jk, gi, gj, NZ, NX))

    # P9 block entities
    def inmask(p):
        i, j = p[2] - GZ, p[0] - GX
        return 0 <= i < NZ and 0 <= j < NX and bool(edit[i, j])
    lost_out = []; lost_in = []
    nout = 0
    for p, i in be[0].items():
        nout += not inmask(p)
        if be[1].get(p) != i: (lost_in if inmask(p) else lost_out).append([i, list(p)])
    conv = lambda p, i: (i, be[1].get(p)) in (('minecraft:chest', 'lootr:lootr_chest'), ('minecraft:barrel', 'lootr:lootr_barrel'), ('minecraft:trapped_chest', 'lootr:lootr_trapped_chest'))
    norph = sum(1 for q in lost_out + lost_in if tuple(q[1]) in orphan)
    lost_out = [q for q in lost_out if tuple(q[1]) not in orphan and not conv(tuple(q[1]), q[0])]
    lost_in = [q for q in lost_in if tuple(q[1]) not in orphan and not conv(tuple(q[1]), q[0])]
    dk = pack_keys(x, y, zz); do = np.argsort(dk); dks = dk[do]
    def before_id(p):
        k = int(pack_keys(*p)); i = int(np.searchsorted(dks, k))
        return bases[ba[do[i]]] if i < len(dks) and dks[i] == k else None
    in_junk = [q for q in lost_in if before_id(tuple(q[1])) in junk and inmask(tuple(q[1])) and bool(box[q[1][2] - GZ, q[1][0] - GX])]
    in_nat = [q for q in lost_in if q[0] == 'minecraft:beehive' and q not in in_junk]
    in_bad = [q for q in lost_in if q not in in_junk and q not in in_nat]
    check('P9', 'block entities', not lost_out and not in_bad, len(lost_out) + len(in_bad),
          '%d in the before-copy (%d outside the edit columns); %d lost or changed outside; inside: %d removed with a junk-list block in the old slab %s, %d bee nests, %d others; ignored: %d orphan records on air in the before-copy, %d chests converted by Lootr'
          % (len(be[0]), nout, len(lost_out), len(in_junk), dict(collections.Counter(q[0] for q in in_junk).most_common(8)), len(in_nat), len(in_bad), norph, int(lootr.sum())),
          lost_outside=lost_out[:100], removed_inside_other=in_bad[:100], removed_inside_junk=in_junk[:100])

    # ------------------------------------------------ E entities
    near = dist(edit, 8) <= 8
    def gnear(pos):
        i, j = int(np.floor(pos[2])) - GZ, int(np.floor(pos[0])) - GX
        return 0 <= i < NZ and 0 <= j < NX and near[i, j]
    eboxes = [q['box'] for q in pbx] + [b for _, b in tb] + [(PAD_X[0], PAD_X[1], YMIN, YMAX, PAD_Z[0], PAD_Z[1])]
    er = check_entities(eb, ea, ea_seen, eboxes)
    note('E1', 'wheels (%s): %s in the before-copy, %s after the run (the owner removes them; their absence is expected)' % (WHEEL, er['wheels_before'], er['wheels_after']),
         wheels_before=er['wheels_before'], wheels_after=er['wheels_after'])
    if ea is None: check('E2', 'dropped items, falling blocks', False, None, 'the after-world has no entities folder: cannot be proven')
    else:
        old = eb or {}
        falling = [e[1] for u, e in ea.items() if e[0] == 'minecraft:falling_block' and u not in old]
        fall_old = sum(1 for u, e in ea.items() if e[0] == 'minecraft:falling_block' and u in old)
        cubes16 = changed_cubes(x, y, zz, 16)
        xf, yf, zf = (v.astype(np.float32) + 0.5 for v in (x, y, zz))
        volb = Vol(B, WX0, YMIN, WZ0, states); measured = [0]
        def dist_to_change(pos):
            if not len(xf) or not near_cubes(pos, cubes16, 16): return float('inf')      # no changed cell in its 16-block cube or the 26 round it
            measured[0] += 1
            if measured[0] > 400: return 0.0                                              # too many to measure one by one: they count
            return float(np.sqrt(((xf - pos[0]) ** 2 + (yf - pos[1]) ** 2 + (zf - pos[2]) ** 2).min()))
        def solid_before(fx, fy, fz):
            s_ = volb.state(fx, fy, fz)
            return s_ is not None and is_support(s_)
        fresh_items = [(e[2], e[1]) for u, e in ea.items() if e[0] == 'minecraft:item' and u not in old]
        counted, explained = classify_items(fresh_items, eb, ea, dist_to_change, solid_before)
        shown = [q for q in explained if not q[2].startswith('no changed cell') or gnear(q[1])]     # far items are listed only near the edit columns
        ic = collections.Counter(q[0] for q in counted)
        check('E2', 'dropped items, falling blocks', not falling and not counted and eb is not None, len(falling) + len(counted),
              '%d new falling_block entities (%d already there before); %d new item entities count against the run (a changed cell within 16 blocks, no dying mob to explain them) %s; %d explained (%d by a mob of a kind that drops the item, within about 4 blocks in the before-copy, at health 4 or less or inside a solid block, gone after the run; %d more than 16 blocks from every changed cell, of which %d near the edit columns are listed)%s'
              % (len(falling), fall_old, len(counted), dict(ic.most_common(8)), len(explained), sum(1 for q in explained if not q[2].startswith('no changed cell')),
                 sum(1 for q in explained if q[2].startswith('no changed cell')), sum(1 for q in shown if q[2].startswith('no changed cell')),
                 '' if eb is not None else '; no entities folder for the before-copy: every item counts as new'),
              falling=[[round(v, 1) for v in p] for p in falling[:30]], counted=counted[:300], explained=shown[:300],
              item_boxes=clusters(*(np.array([int(np.floor(q[1][i])) for q in counted], int) for i in range(3)), np.array([str(q[0]) for q in counted], object)))
        for tag_, lst in (('counts', counted), ('explained', shown)):
            for q in lst[:60]: print('      %-9s %s at %.1f %.1f %.1f: %s' % (tag_, q[0], *q[1], q[2]))
            if len(lst) > 60: print('      %-9s ... and %d more (see result.json)' % (tag_, len(lst) - 60))
    if eb is None or ea is None:
        check('E3', 'entities in protected boxes', False, None, 'no entities folder %s: cannot be proven' % ('beside --before' if eb is None else 'in the after-world'))
    else:
        nbad = len(er['lost']) + len(er['moved']) + len(er['new']) + len(er['not_comparable'])
        check('E3', 'entities in protected boxes', not nbad, nbad,
              '%d placed or kept entities compared in %d boxes (protected.json, tunnels, pad): %d lost, %d moved, %d new, %d cannot be compared (their chunk has no entity record in the after-world: copy the entities folder into the lab world); wild mobs there: %d before, %d gone, %d moved (information); placed entities lost elsewhere: %d (information)'
              % (er['compared'], len(eboxes), len(er['lost']), len(er['moved']), len(er['new']), len(er['not_comparable']), er['mobs_before'], er['mobs_gone'], er['mobs_moved'], len(er['lost_elsewhere'])),
              lost=er['lost'][:60], moved=er['moved'][:60], new=er['new'][:60], not_comparable=dict(collections.Counter(q[0] for q in er['not_comparable'])), lost_elsewhere=er['lost_elsewhere'][:60])

    # ------------------------------------------------ G ground
    own_fp = F.copy(); ground_y = ORIG_POS[1] - 1          # footprint columns and the ground level under the structure: from the structure when there is one
    if fp_cols is not None:
        own_fp = np.zeros((NZ, NX), bool); fx_, fz_ = fp_cols
        m = (fz_ - GZ >= 0) & (fz_ - GZ < NZ) & (fx_ - GX >= 0) & (fx_ - GX < NX)
        own_fp[fz_[m] - GZ, fx_[m] - GX] = True; ground_y = fp_y - 1
    Sa = topmost(Ag, L_ground)
    Sf = topmost(Ag, L_ground, ground_y)
    Sa = np.where(own_fp, Sf, Sa)
    Sr = topmost(Ag, L_ground | L_roadmat)        # road columns: the road block counts as the surface
    Sa = np.where(rdm & ~own_fp, Sr, Sa)
    N0 = topmost(Bg, L_ground)
    hollow_l = L_air | L_wet
    hcol = np.zeros((NZ, NX), np.int16); hx = []; hy = []; hz = []; hw = []
    for k in range(NY):
        yy = k + YMIN
        m = edit & hv & (yy > N0) & (yy < Sa)
        if not m.any(): continue
        m &= hollow_l[Ag[k]]
        if m.any():
            hcol += m
            zi, xi = np.nonzero(m); hx.append(xi + GX); hz.append(zi + GZ); hy.append(np.full(len(xi), yy)); hw.append(L_wet[Ag[k][zi, xi]])
    hx, hy, hz = [np.concatenate(v) if v else np.zeros(0, int) for v in (hx, hy, hz)]
    hw = np.concatenate(hw) if hw else np.zeros(0, bool)
    lab = np.where(hw, 'water', 'air').astype(object)
    check('G1', 'hollows', len(hx) == 0 and not nochunk, int((hcol > 0).sum()), '%d columns / %d cells (%d water, %d air) between the new surface and the old ground%s'
          % (int((hcol > 0).sum()), len(hx), int(hw.sum()), int((~hw).sum()), '; %d edit columns lack a chunk' % nochunk if nochunk else ''), boxes=clusters(hx, hy, hz, lab))
    png('g1_hollows.png', hcol > 0)

    exp_h = np.where(own_fp, ground_y, H).astype(int)         # under the structure the ground must end at its foot, whatever the plan says
    col = edit & hv & ~rdm
    diff = np.where(col, Sa.astype(int) - exp_h, 0)
    bad = col & (diff != 0)
    hist = collections.Counter(np.clip(diff[col], -10, 10).tolist())
    HH = np.where(own_fp, ground_y + 1, H).astype(int)
    steps = int(((np.abs(np.diff(HH, axis=0)) > 3) & edit[1:] & edit[:-1]).sum() + ((np.abs(np.diff(HH, axis=1)) > 3) & edit[:, 1:] & edit[:, :-1]).sum())
    zi, xi = np.nonzero(bad)
    lab = np.where(diff[zi, xi] > 0, 'higher', 'lower').astype(object)
    check('G2', 'surface against the plan', not bad.any() and not nochunk, int(bad.sum()),
          '%d of %d edit columns at the expected height (%.3f%%; %d footprint columns: ground top y %d under the structure; elsewhere the plan\'s H); %d higher, %d lower (%d of them in the footprint); histogram (actual - expected, clipped +-10) %s; %d road columns left to R1..R5; information: the plan\'s own H is not %d in %d footprint columns, its F differs from the structure\'s footprint in %d columns, %d planned neighbour steps above 3 blocks'
          % (col.sum() - bad.sum(), col.sum(), 100 * (1 - bad.sum() / max(1, col.sum())), int((own_fp & col).sum()), ground_y, int((diff > 0).sum()), int((diff < 0).sum()), int((bad & own_fp).sum()),
             {k: v for k, v in sorted(hist.items()) if k}, int((rdm & edit).sum()), ground_y, int((own_fp & (H != ground_y)).sum()), int((F ^ own_fp).sum()), steps),
          boxes=clusters(xi + GX, Sa[zi, xi].astype(int), zi + GZ, lab))
    png('g2_surface.png', bad)

    ka = 62 - YMIN
    wet_after = L_wet[Ag[ka + 1:]] & edit[None]
    k_, zi, xi = np.nonzero(wet_after)
    whx, why, whz = xi + GX, k_ + 63, zi + GZ
    lo_k, hi_k = 30 - YMIN, ka
    def beside(Wfull):
        sl = Wfull[lo_k:hi_k + 2, gz - 1:gz + NZ + 1]
        cols = np.arange(gx - 1, gx + NX + 1)
        sl = sl[:, :, np.clip(cols, 0, Wfull.shape[2] - 1)]
        w = L_water[sl]
        nb_ = w[:-1, 1:-1, :-2] | w[:-1, 1:-1, 2:] | w[:-1, :-2, 1:-1] | w[:-1, 2:, 1:-1] | w[1:, 1:-1, 1:-1]
        return L_air[sl[:-1, 1:-1, 1:-1]] & nb_
    bad_a = beside(A) & edit[None] & ~(beside(B) & (Ag[lo_k:hi_k + 1] == Bg[lo_k:hi_k + 1]))
    k_, zi, xi = np.nonzero(bad_a)
    ax, ay, az = xi + GX, k_ + 30, zi + GZ
    check('G3', 'water', len(whx) == 0 and len(ax) == 0, int(len(whx) + len(ax)), '%d water or water-plant cells above y 62 in edit columns; %d new air cells at y 30..62 directly beside or under water in the mask'
          % (len(whx), len(ax)), high_water_boxes=clusters(whx, why, whz), air_beside_water_boxes=clusters(ax, ay, az))
    m7 = np.zeros((NZ, NX), bool); m7[az - GZ, ax - GX] = True; m7[whz - GZ, whx - GX] = True
    png('g3_water.png', m7)

    near5 = dist(own_fp, 8) <= 5
    b_veg = Lb(is_veg)
    newveg = b_veg[bb] & (ba != bb) & ingrid
    newveg[newveg] = ~tmpl_mask[y[newveg] - YMIN, zz[newveg] - WZ0, x[newveg] - WX0]
    inb = newveg.copy(); inb[inb] = box[gi[inb], gj[inb]]
    nlog, nleaf, npl = int((inb & b_log[bb]).sum()), int((inb & b_leaf[bb]).sum()), int((inb & ~b_log[bb] & ~b_leaf[bb]).sum())
    on = newveg.copy(); on[on] = near5[gi[on], gj[on]]
    onr = newveg.copy(); onr[onr] = rdm[gi[onr], gj[onr]]
    feats = sum(bool(re.search(r'(?:^|\brun )place feature ', c)) for c in cmds)
    check('G4', 'plants', not on.any() and not onr.any() and (nlog > 0 or not feats), int(on.sum() + onr.sum()),
          'new in the old slab: %d logs, %d leaves, %d plants (%d place-feature commands in the pack); %d within 5 blocks of the footprint; %d in road columns'
          % (nlog, nleaf, npl, feats, on.sum(), onr.sum()),
          near_footprint=clusters(x[on], y[on], zz[on], bases_a[bb[on]]), on_road=clusters(x[onr], y[onr], zz[onr], bases_a[bb[onr]]))

    # ------------------------------------------------ output
    seen = sorted(set(bases_a[ba].tolist()) | set(base))
    natural = {'ground': sorted(n for n in seen if is_ground(n)), 'vegetation': sorted(n for n in seen if is_veg(n)), 'fluid_air': sorted(FLUIDAIR)}
    notes = ['not checked: Sable/physics sublevels, biomes (fillbiome), contents (NBT) of block entities, chunks outside the copied regions',
             'item entities despawn after 5 minutes, so zero items is weak evidence',
             'logs and leaves count as natural: a player-built log or leaf wall would not be flagged by P8',
             'P3 judges the strip x %d..%d only beside the pad (z %d..%d); the same x range at other z is terrain and falls under P7 / P8' % (*STRIP_X, *PAD_Z),
             'P5: a protected.json box that only describes the loose wheels stops counting once the after-world holds no wheel in it',
             'P2 leaves out the 48-block rim of the copied regions and chunks unfinished in the before-copy: the lab changes those without any pack']
    nfail = sum(r['status'] == 'FAIL' for r in res); npass = sum(r['status'] == 'PASS' for r in res); nskip = len(res) - nfail - npass
    verdict = 'FAIL' if nfail else 'PASS'
    rep = {'result': verdict, 'failed': [r['id'] for r in res if r['status'] == 'FAIL'], 'skipped': [r['id'] for r in res if r['status'].startswith('SKIPPED')],
           'counts': {'pass': npass, 'fail': nfail, 'skipped': nskip}, 'args': vars(args), 'inputs': inputs, 'seconds': round(time.time() - t0, 1),
           'checks': res, 'info': info, 'natural': natural, 'notes': notes}
    dump = lambda o: o.item() if hasattr(o, 'item') else str(o)
    for fn in ('result.json', 'report.json'): json.dump(rep, open(os.path.join(args.out, fn), 'w'), indent=1, default=dump)
    with open(os.path.join(args.out, 'report.md'), 'w') as f:
        f.write('# airbase verify: %s (%d failed, %d passed, %d skipped)\n\n| check | result | what | numbers |\n|---|---|---|---|\n' % (verdict, nfail, npass, nskip))
        for r in res: f.write('| %s | %s | %s | %s |\n' % (r['id'], r['status'], r['name'], r['line'].replace('|', '/')))
        for r in info: f.write('| %s | info | | %s |\n' % (r['id'], r['line'].replace('|', '/')))
        for r in res:
            det = {k: v for k, v in r.items() if k not in ('id', 'name', 'status', 'line', 'key') and v}
            if not det: continue
            f.write('\n## %s %s (%s)\n' % (r['id'], r['name'], r['status']))
            for k, v in det.items():
                if k.endswith('boxes') or k in ('near_footprint', 'on_road'):
                    f.write('\n%s:\n' % k); f.writelines('- %s\n' % boxstr(b) for b in v)
                else: f.write('\n%s: `%s`\n' % (k, json.dumps(v, default=str)[:1500]))
        f.write('\n## Notes\n' + ''.join('- %s\n' % n for n in notes))
        f.write('\n## Treated as natural\n' + ''.join('- %s: %s\n' % (k, ' '.join(v)) for k, v in natural.items()))
    print('RESULT: %s  (%d failed%s, %d passed, %d skipped%s; %d s; result.json in %s)' % (
        verdict, nfail, ': ' + ' '.join(rep['failed']) if nfail else '', npass, nskip, ': ' + ' '.join(rep['skipped']) if nskip else '', time.time() - t0, args.out))
    return 1 if nfail else 0

def _colmap(mask, gi, gj, NZ, NX):
    m = np.zeros((NZ, NX), bool); m[gi[mask], gj[mask]] = True
    return m

if __name__ == '__main__':
    sys.exit(main())
