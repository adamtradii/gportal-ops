#!/usr/bin/env python3
"""Writes pack/datapacks/oil_pack.zip: the oil station north of the airfield, the land round it and its two pipes to the white fuel towers.

    python3 scripts/oil/oil_site.py                       writes the zip into the kit's place, prints its sha256 (then: python3 scripts/base_kit.py add --replace pack/datapacks/oil_pack.zip)
    python3 scripts/oil/oil_site.py <file.zip>            the same, but somewhere else: to look at it or to test it
    OIL_LAND=<folder> python3 scripts/oil/oil_site.py     the same, but the old land is read in a copy of the world (a folder with region/r.X.Z.mca)

What the pack does, its messages and its tests: docs/airbase/OIL.md. Never edit the zip. Tests: python3 scripts/test_oil_pack.py

Where everything comes from:
  the station    decorations/oil/oil_station.blueprint of the building pack. On the server the building tool sets it (structurize paste). This program reads the same file, so that the pack can
                 check every block and every setting: a new station file = write the pack again, and both go up together.
  the pipes      their last pieces under the towers and the dock's pipe come from scripts/fuel/fuel_towers.py
  the old land   the undo brings it back, so the pack itself holds it: every place that the work changes, as it was in the copy of the world of 2026-12-24, 10:12 PM Pacific. This program reads it there
                 again (recorded). A place that is not on that record is one that the work leaves as it was. When the plan needs other places the program stops: then give it a copy of the world (OIL_LAND)."""
import collections, gzip, hashlib, io, json, os, re, struct, sys, zipfile, zlib

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'fuel'))
import fuel_towers as TOWERS  # noqa: E402

ZIP = os.path.join(ROOT, 'pack', 'datapacks', 'oil_pack.zip')
STATION = os.path.join(ROOT, 'pack', 'us-military-base', 'dist', 'US Military Base', 'decorations', 'oil', 'oil_station.blueprint')
PACK, FILE = 'US.Military.Base', 'decorations.oil.oil_station'                 # the same file for the command structurize paste (points for spaces and folders)
HILLTOP = os.path.join(ROOT, 'pack', 'datapacks', 'hilltop_pack.zip')          # its lists of the colony's people, animals and monsters and of things that stand about

G = 69                                                                         # ground block of the hangar road and of the station
LOT = (-1124, -1101, 4717, 4740)                                               # x west, x east, z north, z south: 24 x 24, the front (south) looks at the hangar road
AIR, GRASS, M = 'minecraft:air', 'minecraft:grass_block[snowy=false]', 'minecraft:'
PIPE = 'mekanism:basic_mechanical_pipe'
HQ, MEADOW = '-1184 70 4905', '-1112.5 74 4700.5'                              # people of the colony go to the headquarters, animals to the meadow behind the station
bid = lambda s: s.split('[')[0]
short = lambda s: bid(s).replace('minecraft:', '')


# ======================================================================================================================== files of the game
def nbt(b):
    """the game's data format as plain Python values (arrays = tuples)"""
    p = 0

    def num(f):
        nonlocal p
        v = struct.unpack_from('>' + f, b, p)[0]; p += struct.calcsize('>' + f); return v

    def text():
        nonlocal p
        n = num('H'); s = b[p:p + n].decode('utf-8', 'replace'); p += n; return s

    def val(t):
        nonlocal p
        if t <= 6: return num('_bhiqfd'[t])
        if t == 8: return text()
        if t == 9: k, n = num('b'), num('i'); return [val(k) for _ in range(n)]
        if t == 10:
            o = {}
            while True:
                k = num('b')
                if not k: return o
                q = text(); o[q] = val(k)
        n, (f, size) = num('i'), {7: ('b', 1), 11: ('i', 4), 12: ('q', 8)}[t]; v = struct.unpack_from('>%d%s' % (n, f), b, p); p += n * size; return v
    k = num('b'); text(); return val(k)


def state(q):
    """a block of a palette as the commands write it, its properties in the order of the alphabet"""
    v = q.get('Properties') or {}; return q['Name'] + ('[%s]' % ','.join('%s=%s' % (k, v[k]) for k in sorted(v)) if v else '')


def snbt(v):
    if isinstance(v, dict): return '{%s}' % ','.join('%s:%s' % (k, snbt(q)) for k, q in v.items())
    if isinstance(v, str): return json.dumps(v)
    if isinstance(v, tuple): return '[I;%s]' % ','.join(map(str, v))
    if isinstance(v, list): return '[%s]' % ','.join(map(snbt, v))
    return repr(v) + 'd' if isinstance(v, float) else str(v)


# ======================================================================================================================== the land before the work
NAT = {'grass_block', 'dirt', 'coarse_dirt', 'podzol', 'rooted_dirt', 'stone', 'granite', 'diorite', 'andesite', 'gravel', 'sand', 'clay', 'tuff', 'deepslate', 'calcite', 'dripstone_block', 'mud', 'moss_block'}
def earth(n): return n in NAT or n.endswith('_ore')
def plant(n): return n in ('short_grass', 'tall_grass', 'fern', 'large_fern', 'dandelion', 'poppy', 'azure_bluet', 'oxeye_daisy', 'cornflower', 'vine', 'dead_bush', 'sweet_berry_bush', 'brown_mushroom', 'red_mushroom', 'pumpkin', 'leaf_litter', 'snow') or n.endswith(('_tulip', '_leaves', '_sapling', '_leaf_pile', '_bush')) or n.startswith('biomesoplenty:') and not n.endswith('_log')
def natural(s): n = short(s); return n in NAT | {'air', 'cave_air', 'void_air', 'light'} or plant(n) or n.endswith(('_ore', 'fir_log')) or n == 'pumpkin'


BARE = [(-1123, 73, 4728), (-1123, 74, 4728), (-1119, 74, 4728)]               # air in the copy of the world. The first version of the pack (00ad9179) did not look at these three places, so its record does not know them


class Recorded:
    """the land out of the pack's own functions. at(cell) = block, None = not on record: the work leaves that place as it was"""
    whole = False

    def __init__(self, path):
        with zipfile.ZipFile(path) as z: f = {n.split('/')[-1][:-11]: z.read(n).decode().split('\n') for n in z.namelist() if n.endswith('.mcfunction')}
        self.cells, self.stays, self.top = {}, set(), {}
        lines = lambda name: (l for n in f if re.fullmatch(name, n) for l in f[n]); c3 = r'(-?\d+) (-?\d+) (-?\d+)'
        for l in lines(r'look_\d+'):                                             # every place of the work, with the kind of block
            m = re.match(r'execute unless block %s (\S+) ' % c3, l)
            if m: self.cells[int(m[1]), int(m[2]), int(m[3])] = m[4]
        for l in lines(r'uback_\d+'):                                            # the blocks that the undo brings back, with everything
            m = re.fullmatch(r'setblock %s (\S+)' % c3, l) or re.fullmatch(r'fill %s (-?\d+) \2 \3 (\S+)' % c3, l)
            if m: a, y, z = int(m[1]), int(m[2]), int(m[3]); self.cells.update({(x, y, z): m[m.lastindex] for x in range(a, (int(m[4]) if m.lastindex == 5 else a) + 1)})
        for l in lines('uends|ushell'):                                          # under the towers; earth and leaves beside the work
            m = re.fullmatch(r'execute if block %s (\S+) run setblock \1 \2 \3 (\S+)' % c3, l)
            if m:
                c = int(m[1]), int(m[2]), int(m[3]); self.cells[c] = m[5]
                if m[4] == AIR: self.stays.add(c)
        for c in BARE: self.cells.setdefault(c, AIR)
        for l in lines(r'veh_\d+'):                                              # how high the ground lies, from the question whether a vehicle stands on it
            m = re.match(r'execute positioned (-?\d+)\.50 (\d+)\.10 (-?\d+)\.50 in_sub_level', l)
            if m: c = int(m[1]) - (m[1][0] == '-'), int(m[3]) - (m[3][0] == '-'); self.top[c] = max(self.top.get(c, 0), int(m[2]) - 1)

    def at(self, c): return self.cells.get(c)
    def height(self, x, z, level): return self.top.get((x, z), level)


class World:
    """the same out of a copy of the world"""
    whole, stays = True, ()

    def __init__(self, folder): self.folder = os.path.join(folder, 'region') if os.path.isdir(os.path.join(folder, 'region')) else folder; self.chunks = {}

    def chunk(self, cx, cz):
        if (cx, cz) not in self.chunks:
            with open(os.path.join(self.folder, 'r.%d.%d.mca' % (cx >> 5, cz >> 5)), 'rb') as f:
                f.seek(4 * ((cx & 31) + 32 * (cz & 31))); at = int.from_bytes(f.read(3), 'big'); f.seek(4096 * at); n, kind = struct.unpack('>IB', f.read(5)); d = f.read(n - 1); assert at and kind == 2, 'no land at chunk %d %d' % (cx, cz)
            out = {}
            for s in nbt(zlib.decompress(d))['sections']:
                q = s.get('block_states')
                if q: out[s['Y']] = [state(k) for k in q['palette']], q.get('data')
            self.chunks[cx, cz] = out
        return self.chunks[cx, cz]

    def at(self, c):
        x, y, z = c; pal, data = self.chunk(x >> 4, z >> 4).get(y >> 4, ([AIR], None))
        if not data: return pal[0]
        w = max(4, (len(pal) - 1).bit_length()); n = 64 // w; i = (y & 15) * 256 + (z & 15) * 16 + (x & 15); return pal[(data[i // n] >> w * (i % n)) & ((1 << w) - 1)]

    def height(self, x, z, level): return next(y for y in range(100, -64, -1) if earth(short(self.at((x, y, z)))))


LAND = World(os.environ['OIL_LAND']) if os.environ.get('OIL_LAND') else Recorded(ZIP)
at = LAND.at
def name(x, y, z): s = at((x, y, z)); return '' if s is None else short(s)


# ======================================================================================================================== the station, from its file, turned by 180 degrees
def read_station():
    with open(STATION, 'rb') as f: d = nbt(gzip.decompress(f.read()))
    size = d['size_x'], d['size_y'], d['size_z']; ids = [q for v in d['blocks'] for q in (v >> 16 & 0xffff, v & 0xffff)]; pal = [state(q) for q in d['palette']]
    o = d['optional_data']['structurize']['primary_offset']; o = o['x'], o['y'], o['z']; me = next(t for t in d['tile_entities'] if t and (t['x'], t['y'], t['z']) == o)
    ground = next(o[1] + t['tagPos']['y'] for t in me['blueprintDataProvider']['posTagMap'] if any(q['tagName'] == 'groundlevel' for q in t['tagNameList']))
    return size, pal, ids, o, ground, [t for t in d['tile_entities'] if t]


(W, H, D), PAL, IDS, (AX, AY, AZ), GROUND, TILES = read_station()
assert (W, D) == (LOT[1] - LOT[0] + 1, LOT[3] - LOT[2] + 1), (W, D)
Y0 = G - GROUND; TOP = Y0 + H - 1
turned = lambda x, y, z: (LOT[0] + W - 1 - x, Y0 + y, LOT[2] + D - 1 - z)
ANCHOR = turned(AX, AY, AZ)
KEEP = ('structurize:blocksubstitution', 'structurize:blocksolidsubstitution', 'structurize:blocktagsubstitution')           # "leave what is there"
STN = {turned(x, y, z): PAL[IDS[(y * D + z) * W + x]] for y in range(H) for z in range(D) for x in range(W)}
STN = {c: AIR if bid(s) in KEEP else s for c, s in STN.items() if bid(s) not in KEEP or c[1] > G}                            # above the ground nothing is left there after the lot was cleared: also these places are looked at
DATA = {turned(t['x'], t['y'], t['z']): {k: v for k, v in t.items() if k not in ('x', 'y', 'z', 'id')} for t in TILES}      # what the file says about single blocks: settings, fuel, text
one = lambda kind: next(c for c, s in STN.items() if bid(s) == kind)
BEARING, HEAD, ENGINE = one('createdieselgenerators:pumpjack_bearing'), one('createdieselgenerators:pumpjack_head'), one('createdieselgenerators:large_diesel_engine')
GATE_X = tuple(sorted(c[0] for c, s in STN.items() if 'fence_gate' in s and c[1] == G + 1 and c[2] == LOT[2])); assert len(GATE_X) == 2, GATE_X


def beam():
    """the places of the moving beam and of what hangs on it. As soon as the pump runs they are empty in the world, so nothing is said about them"""
    core = {c for c, s in STN.items() if bid(s) in ('createdieselgenerators:pumpjack_bearing_b', 'createdieselgenerators:pumpjack_head', 'create:linear_chassis', 'create:radial_chassis')}; out = set(core)
    lo = [min(c[i] for c in core) for i in range(3)]; hi = [max(c[i] for c in core) for i in range(3)]
    for c, s in STN.items():
        if s != AIR and c != BEARING and lo[2] <= c[2] <= hi[2] and lo[0] - 2 <= c[0] <= hi[0] + 2 and lo[1] - 3 <= c[1] <= hi[1] + 3: out.add(c)
    return out


BEAM = beam()

# ======================================================================================================================== the plan of the land round the station: {place: block}
WEST, EAST = -1128, -1100                                                      # two short fences close the airfield again on both sides of the lane
OPEN, POSTS, FENCE_Z = (-1126, -1118), (-1127, -1117), 4741                    # the way through the airfield's fence: 9 wide (a Humvee is 7), right behind the hangar road
BACK = (4715, 4716)                                                            # level path behind the station
def area(x0, x1, z0, z1): return {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
lot = area(*LOT)
FLAT = lot | area(LOT[0] - 1, LOT[1] + 1, BACK[0], 4732) | area(WEST, LOT[0] - 1, 4732, 4740) | area(EAST, EAST, 4732, 4740)
def pseudo(x, z, k=0): return int(hashlib.md5(('%d %d %d' % (x, z, k)).encode()).hexdigest()[:6], 16) / 0xffffff
AS_IT_IS = (2, 'cf6500a96b8b')                                                # planned places where the land has that very block already: how many, and a checksum of them


def plan():
    new = {}
    def put(x, y, z, s): new[x, y, z] = s if ':' in s else M + s
    # ---- the ground: level at y 69; outside it the land rises again by one block a step until it meets the meadow
    near = {c: 0 for c in FLAT}
    for d in range(1, 7):
        for (x, z), v in list(near.items()):
            if v != d - 1: continue
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    if (x + i, z + j) not in near and (abs(i) + abs(j) < 2 or d % 2 == 0): near[x + i, z + j] = d                # corners a little rounder than a square
    cut, slope = {}, set()
    for (x, z), d in near.items():
        if z >= FENCE_Z or x <= -1130: continue
        t = G + d; h = LAND.height(x, z, t)
        if h > t or d == 0 and h != G: cut[x, z] = (h, t); slope |= {(x, z)} if d else set()
    for (x, z), (h, t) in cut.items():
        for y in range(t + 1, h + 1): put(x, y, z, AIR)
        assert at((x, t, z)) is None or earth(name(x, t, z)), (x, t, z, name(x, t, z))
        if (x, z) not in lot and t < h: put(x, t, z, GRASS)
    touched = set(cut) | lot | area(WEST, -1118, 4732, 4742) | area(EAST, EAST, 4732, 4740)
    # ---- trees whose foot stands on ground that goes: the whole tree, also the leaves beside the site that hang on it
    round_ = [(x, y, z) for x in range(-1142, -1083) for z in range(4690, 4746) for y in range(66, 112)]
    logs = {c for c in round_ if name(*c).endswith('fir_log')}; leaves = {c for c in round_ if c not in LAND.stays and name(*c).endswith('fir_leaves')}
    left, gone = set(logs), set()
    while left:
        q = [left.pop()]; tree = set(q)
        while q:
            a = q.pop()
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for k in (-1, 0, 1):
                        b = (a[0] + i, a[1] + j, a[2] + k)
                        if b in left: left.discard(b); tree.add(b); q.append(b)
        feet = {(x, z) for x, y, z in tree if earth(name(x, y - 1, z))}
        if not LAND.whole or feet & (set(cut) | lot | area(WEST, EAST, 4712, 4740)): gone |= tree                                   # on record are only the trees that go
    own = {c: c in gone for c in logs}; ring = list(logs)
    for d in range(1, 8):                                                      # leaves belong to the nearest wood, as in the game
        nxt = []
        for c in ring:
            for b in nb(c):
                if b in leaves and b not in own: own[b] = own[c]; nxt.append(b)
        ring = nxt
    for c in gone | {c for c in leaves if own.get(c)}: new[c] = AIR
    # ---- plants on ground that changes
    for x, z in touched | slope:
        y = LAND.height(x, z, G + near.get((x, z), 0)) + 1
        while plant(name(x, y, z)) and not name(x, y, z).endswith('_leaves'): put(x, y, z, AIR); y += 1
    # ---- fences: the airfield's own pattern (two rows of stone brick, three of bars, a post with a cap)
    def fence(x, z, post=False):
        for y in (G, G + 1): put(x, y, z, 'stone_bricks')
        for y in range(G + 2, G + 5): put(x, y, z, 'polished_deepslate' if post else 'iron_bars')
        if post: put(x, G + 5, z, 'polished_deepslate_slab[type=bottom,waterlogged=false]')
    for z in range(4732, 4741): fence(WEST, z, z == 4732); fence(EAST, z, z == 4732)
    for x in range(WEST + 1, LOT[0]): fence(x, 4732)
    # ---- the way through the airfield's fence and the drive to the hangar road
    for x in range(OPEN[0], OPEN[1] + 1):
        put(x, G, FENCE_Z, 'yellow_concrete' if x == -1122 else 'gray_concrete')
        for y in range(G + 1, G + 6):
            if name(x, y, FENCE_Z) not in ('', 'air'): put(x, y, FENCE_Z, AIR)
    for x in range(OPEN[0] + 1, OPEN[1]): put(x, G, 4742, 'gray_concrete')
    for z in range(4733, 4741):
        for x in (-1126, -1125): put(x, G, z, 'gray_concrete')
        put(-1127, G, z, 'light_gray_concrete')
    for x in POSTS:
        put(x, G, FENCE_Z, 'stone_bricks')
        for y in range(G + 1, G + 6): put(x, y, FENCE_Z, 'polished_deepslate')
        put(x, G + 6, FENCE_Z, 'sea_lantern')
    # ---- behind the station: a small path at its back gate, steps up to the meadow, the airbase's lamp post
    for x in GATE_X:
        for z in BACK: put(x, G, z, 'polished_andesite')
        for k, z in enumerate(range(BACK[0] - 1, BACK[0] - 6, -1)):
            h = LAND.height(x, z, None)
            if near.get((x, z)) and h is not None and G + 1 + k <= h: put(x, G + 1 + k, z, 'stone_brick_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]')
    x, z = GATE_X[1] + 2, BACK[0]; put(x, G + 1, z, 'polished_deepslate'); put(x, G + 5, z, 'sea_lantern')
    for y in range(G + 2, G + 5): put(x, y, z, 'polished_deepslate_wall')
    # ---- the new slope is a meadow again
    built = {c for c, s in new.items() if s != AIR}
    for x, z in sorted(slope | {c for c in cut if c not in lot}):
        t = cut[x, z][1]
        if new.get((x, t, z)) == GRASS and (x, t + 1, z) not in built and pseudo(x, z) < .3: put(x, t + 1, z, 'fern' if pseudo(x, z, 1) < .35 else 'short_grass')
    new = {c: s for c, s in new.items() if not (c[:1] + c[2:] in lot and c[1] <= G)}                                             # under and in the lot the station decides
    same = sorted(c for c, s in new.items() if at(c) in (None, s)); seen = len(same), hashlib.sha256(repr(same).encode()).hexdigest()[:12]
    if seen != AS_IT_IS: sys.exit('oil_site.py: the plan has changed places that are not on record %s. Give it a copy of the world: OIL_LAND=<folder> (then set AS_IT_IS to what it prints).' % (seen,))
    return {c: s for c, s in new.items() if at(c) not in (None, s) and not (c in STN and c[1] >= G)}


# ======================================================================================================================== the two pipes
N6 = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
def nb(c): return [(c[0] + i, c[1] + j, c[2] + k) for i, j, k in N6]
OUT = {'diesel': (-1121, 67, 4740), 'gasoline': (-1118, 67, 4740)}             # the last piece of each pipe inside the lot
LEVEL = {'diesel': 67, 'gasoline': 65}                                         # two and four blocks under the ground: pipes that touch become one pipe


def ways():
    """{fuel: (my pieces, the last pieces under the towers)}"""
    feed = TOWERS.feed(); i = feed.index(TOWERS.INLET['Gasoline']); ends = {'diesel': feed[:i], 'gasoline': feed[i:]}; dock = set(TOWERS.way()); out = {}
    for f, s in OUT.items():
        assert bid(STN[s]) == PIPE, s
        y = LEVEL[f]; a = (s[0], s[1], LOT[3] + 1); z = LOT[3] + (3 if f == 'diesel' else 1)                                   # the diesel turns only at z 4743, so that the two never touch
        way = [a] + ([(a[0], a[1], z)] if z != a[2] else []) + ([(a[0], y, z)] if y != a[1] else []) + ([(-1119, y, z)] if a[0] != -1119 else []) + [(-1119, y, 4895), (-1100, y, 4895)]
        mine = TOWERS.line(way); every = set(mine) | set(ends[f]); seen, q = {mine[0]}, [mine[0]]
        while q:
            for n in nb(q.pop()):
                if n in every and n not in seen: seen.add(n); q.append(n)
        assert seen == every and not any(n in dock for c in every for n in nb(c) + [c]), f
        out[f] = mine, ends[f]
    a, b = (set(out[f][0]) | set(out[f][1]) for f in out); assert not any(n in b for c in a for n in nb(c) + [c]); return out


WAY = ways(); MINE = WAY['diesel'][0] + WAY['gasoline'][0]; ENDS = WAY['diesel'][1] + WAY['gasoline'][1]

# ======================================================================================================================== all places: what was there, what comes
SITE = plan(); INLOT = lambda c: c[:1] + c[2:] in lot
CLEAR = {c: AIR for c, s in SITE.items() if s == AIR}; LAY = {c: s for c, s in SITE.items() if s != AIR}
OLD = {c: at(c) for c in list(SITE) + list(STN) + MINE + ENDS}
if None in OLD.values(): sys.exit('oil_site.py: %s is not on record. Give it a copy of the world: OIL_LAND=<folder>.' % (next(c for c, s in OLD.items() if s is None),))
NEW = {**{c: PIPE for c in MINE + ENDS}, **STN, **SITE}
# What the work changes of itself: earth beside it that lay in the dark gets grass (under the pipes too, grass creeps down there without light), leaves of the trees next door may wither. The undo looks at these places too
SHELL = {n: at(n) for c in list(SITE) + [c for c in STN if OLD[c] != AIR] for n in nb(c) if n not in OLD and at(n) == 'minecraft:dirt'}
SHELL.update({n: at(n) for n in ((x, y - 1, z) for x, y, z in MINE) if n not in OLD and at(n) == 'minecraft:dirt'})
LEAF = {c: at(c) for c in ((x, y, z) for x in range(-1140, -1085) for z in range(4696, 4746) for y in range(69, 100)) if c not in OLD and name(*c).endswith('fir_leaves')}

chunk = lambda c: (c[0] >> 4, c[2] >> 4)
BOX = (min(c[0] for c in SITE), G, min(c[2] for c in SITE), max(c[0] for c in SITE), TOP, max(c[2] for c in SITE))
RUNS = sorted({chunk(c) for c in STN if c[2] <= 4735})                         # stay loaded for good: the machines and the start of the pipes (the next chunks tick along beside them)
RING = 4                                                                       # a parked vehicle appears only when all its chunks are loaded: so four chunks more on every side while the work goes on
CH = sorted({(x, z) for x in range((BOX[0] >> 4) - RING, (BOX[3] >> 4) + RING + 1) for z in range((BOX[2] >> 4) - RING, (BOX[5] >> 4) + RING + 1)} | {chunk(c) for c in MINE + ENDS})


def witnesses():
    """One block of ours in every chunk that the work touches. They are set in the very tick in which the record begins, before anything else changes there. The game saves changed land within seconds but the record
    of a pack only every five minutes: after a power cut these blocks say that the bare land round them is our own work and not the owner's."""
    by = collections.defaultdict(list)
    for c in OLD:
        if c not in ENDS and bid(OLD[c]) != bid(NEW[c]): by[chunk(c)].append(c)
    ok = lambda c: c not in BEAM and not natural(NEW[c]) and '[' not in NEW[c] and natural(OLD[c])
    return [min(filter(ok, by[k]), key=lambda c: (not NEW[c].startswith(M), c[1], c[2], c[0])) for k in sorted(by)]


WIT = witnesses()


def want(c):
    """what the block has to hold when the building tool is through, in the types the game saves (read in a saved world where the tool had set the whole station alone)"""
    k, d = bid(STN[c]), DATA[c]
    if k.startswith('tfmg:') and k.endswith('_pipe'): return '{Locked:%db}' % d['Locked']
    if k == 'create:stockpile_switch': return '{OnAboveAmount:%rf,OffBelowAmount:%rf,Inverted:%db}' % (float(d['OnAboveAmount']), float(d['OffBelowAmount']), d['Inverted'])
    if k == 'create:blaze_burner': return '{isCreative:%db}' % d['isCreative']
    if k == PIPE: return '{connection:%s}' % snbt(d['connection'])
    if k in ('createdieselgenerators:pumpjack_crank', 'create:linear_chassis'): return '{ScrollValue:%d}' % d['ScrollValue']
    if c == ENGINE: return '{Upgrade:%s,ScrollValue:%d}' % (json.dumps(d['Upgrade']), d['ScrollValue'])
    if k == 'minecraft:spruce_wall_sign': return '{front_text:{messages:[%s]}}' % ','.join("'%s'" % json.dumps(json.loads(q)['text']) for q in d['front_text']['messages'])


WANT = {c: want(c) for c in sorted(DATA) if c in STN and want(c)}
START = sorted(c for c in DATA if bid(STN.get(c, '')) == 'tfmg:steel_fluid_tank' and 'TankContent' in DATA[c])     # one tank: its first diesel turns the engine until the plant feeds itself
assert START and {bid(STN[c]) for c in DATA if c not in WANT and c not in START} <= {'minecolonies:decorationcontroller', 'minecraft:barrel'}
WARM = next(c for c in WAY['diesel'][0] if c[1:] == (67, 4761)); assert natural(OLD[WARM]) and WARM not in WIT                # see F['cool'] below

# ======================================================================================================================== lists of blocks and of living things
def tag(v): return json.dumps({'replace': False, 'values': [q if q.startswith((M, '#' + M)) else {'id': q, 'required': False} for q in v]}, indent=0) + '\n'
SOIL = 'grass_block dirt coarse_dirt podzol rooted_dirt mud dirt_path farmland stone granite diorite andesite tuff gravel sand red_sand clay deepslate calcite dripstone_block moss_block cobblestone mossy_cobblestone'.split()
GREEN = 'short_grass tall_grass fern large_fern dead_bush vine brown_mushroom red_mushroom pumpkin attached_pumpkin_stem pumpkin_stem snow sweet_berry_bush moss_carpet sugar_cane glow_lichen cobweb'.split()
MODDED = ['biomesoplenty:' + q for q in 'fir_log fir_leaves fir_sapling clover huge_clover_petal sprout bush high_grass high_grass_plant tundra_shrub toadstool yellow_maple_leaf_pile orange_maple_leaf_pile red_maple_leaf_pile'.split()]
ORES = ['create:zinc_ore', 'tfmg:lead_ore', 'tfmg:nickel_ore', 'tfmg:lithium_ore'] + ['mekanism:%s_ore' % q for q in ('osmium', 'tin', 'lead', 'uranium', 'fluorite')]
NOTE = [M + q for q in 'air cave_air grass_block dirt short_grass fern tall_grass[half=lower] tall_grass[half=upper] large_fern[half=lower] large_fern[half=upper]'.split() + SOIL[2:] + GREEN[4:]] + [
    M + q for q in ('dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip pink_tulip oxeye_daisy cornflower lily_of_the_valley torchflower '
                    'spruce_sapling oak_sapling birch_sapling coal_ore copper_ore iron_ore water lava fire').split()] + MODDED                                  # natural differences that the undo can bring back
OURS = sorted(({bid(s) for s in list(STN.values()) + list(LAY.values()) if s != AIR} | {'create:glass_fluid_pipe', 'create:fluid_pipe', 'create:encased_fluid_pipe', 'minecraft:cauldron', 'minecraft:lava_cauldron'}) - {'minecraft:barrel'})
assert all(natural(s) or bid(s) in OURS for s in OLD.values())                 # a barrel is not on this list: at a place where the plan has none it belongs to the owner
LOOSE = re.compile(r'sign$|lever$|lantern$|ladder$|button$|chain$|torch$|carpet$|door$|rail$|rod$|_bars$|switch$|exhaust$|flarestack$|pressure_plate$')
ALIEN = {(-1117, 70, 4743): M + 'spruce_log', (-1113, 70, 4747): M + 'spruce_log', (-1117, 79, 4751): M + 'green_concrete', (-1138, 70, 4733): 'minecolonies:blockhutcitizen', (-1144, 70, 4749): 'minecolonies:blockhutguardtower'}     # certainly not
# mine: the watchtower beside the road, the roof of the first hangar, the pilots' quarters, the guard tower. One of the five is enough
assert not any(natural(k) or k in OURS for k in ALIEN.values()) and (not LAND.whole or all(bid(at(c)) == k for c, k in ALIEN.items()))
HANGS = re.compile(r'sign$|lever$|lantern$|ladder$|button$|torch$|carpet$|door$|pressure_plate$')


def tags():
    with zipfile.ZipFile(HILLTOP) as z: of = lambda k: [q if isinstance(q, str) else q['id'] for q in json.loads(z.read('data/hilltop/tags/entity_type/%s.json' % k))['values']]; folk, keep, animals = of('folk'), of('keep'), sorted(set(of('animals')) | set(of('monsters')))
    mc = lambda q: [M + k for k in q.split()]; ores = ['#minecraft:%s_ores' % q for q in ('coal', 'copper', 'iron', 'gold', 'lapis', 'redstone', 'diamond', 'emerald')]
    fluids = ['createdieselgenerators:' + q for q in ('crude_oil', 'diesel', 'gasoline', 'biodiesel', 'ethanol')] + ['tfmg:crude_oil', 'tfmg:diesel', 'tfmg:gasoline']
    drive = [q for q in OURS if q.startswith(('create:', 'createdieselgenerators:', 'createcasing:')) and re.search(r'shaft|cog|gearbox|clutch|pump$|engine|crank|motor', q)]
    plants = sorted({bid(s) for s in OLD.values() if plant(bid(s)[10:])} - {'minecraft:short_grass', 'minecraft:fern'})
    return {'block/nature': tag(mc('air cave_air void_air fire') + [M + q for q in SOIL + GREEN] + ['#minecraft:flowers', '#minecraft:saplings', '#minecraft:leaves'] + ores + MODDED + ORES),
            'block/wet': tag(mc('water lava') + fluids), 'block/ours': tag(OURS), 'block/drive': tag(drive), 'block/earth': tag(mc('grass_block dirt')),
            'block/open': tag(mc('air cave_air void_air short_grass fern snow') + ['#minecraft:flowers', '#minecraft:leaves', '#minecraft:saplings'] + mc('tall_grass large_fern') + plants + ['biomesoplenty:clover']),
            'entity_type/folk': tag(folk), 'entity_type/animals': tag(animals), 'entity_type/keep': tag(keep)}


# ======================================================================================================================== helpers for the commands
def rows(cells):
    """{place: block} -> straight runs of the same block along x: (x0, x1, y, z, block)"""
    by, out = collections.defaultdict(dict), []
    for (x, y, z), s in cells.items(): by[y, z][x] = s
    for (y, z), r in sorted(by.items()):
        k = sorted(r); i = 0
        while i < len(k):
            j = i
            while j + 1 < len(k) and k[j + 1] == k[j] + 1 and r[k[j + 1]] == r[k[i]]: j += 1
            out.append((k[i], k[j], y, z, r[k[i]])); i = j + 1
    return out


def fill(a, b, y, z, s, only=None): return 'setblock %d %d %d %s' % (a, y, z, s) if a == b and not only else 'fill %d %d %d %d %d %d %s%s' % (a, y, z, b, y, z, s, ' replace ' + only if only else '')
def parts(l, n): return [l[i:i + n] for i in range(0, len(l), n)]


def say(t):
    """a line of chat. More than 256 characters would make the game leave out the WHOLE function (seen on the lab farm)"""
    full = re.sub(r'\$\(\w+\)', '-11065', '[Oil] ' + t); assert len(full) <= 256 and "'" not in t, (len(full), full); return 'say [Oil] ' + t


sc = lambda n, v: 'scoreboard players set %s oil %s' % (n, v)
add = lambda n, k=1: 'scoreboard players add %s oil %d' % (n, k)
fn = lambda n: 'function oil:' + n
xyz = lambda c: '%d %d %d' % tuple(c)
arg = lambda c: ' {x:%d,y:%d,z:%d}' % tuple(c)
sel = lambda b: 'x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (b[0], b[1], b[2], b[3] - b[0], b[4] - b[1], b[5] - b[2])
RUN = 'execute unless data storage oil:base {run:1b} run return fail'                  # no inner function does anything when somebody types it by hand
WORK = 'execute unless data storage oil:base {begun:1b} run return fail'               # no step touches the land before the start is on record
YES = 'execute unless score yes oil matches 1 run return fail'                         # nor before the judge has said yes
BEGUN, DONE = 'data storage oil:base {begun:1b}', 'data storage oil:base {done:1b}'
CHECK = 'data storage oil:base {done:1b,job:"start"}'                                  # oil:start typed again on a finished station: only a look. Nothing is changed, nobody has to go away, cars and chests may stand there
LEAVE = 'execute if %s run return 0' % CHECK
order = lambda c: (c[1], c[2], c[0])


def files():
    """{name of the function: its lines}"""
    F = {}; prog, back_prog = ['eyes'], ['ueyes']                                      # the steps of oil:start and of oil:undo, one every two ticks
    # ================================================================ the typed lines
    other = 'execute if data storage oil:base {run:1b} run ' + fn('alive'), 'execute if data storage oil:base {run:1b} if score alive oil matches 1 run return run ' + say('Already running. Please wait for the next message.')
    here = ['execute unless dimension minecraft:overworld run return run ' + say('Not started, nothing was changed: this works in the normal world only. Go there and type it again.'),
            'execute unless entity @s[type=minecraft:player] run return run ' + say('Not started, nothing was changed: a player has to type this in the game.'), *other]
    started = say('Started (pack @VERSION@). I load the land and look at it first; this takes a few seconds. Please stay away from the north end of the hangar road until I say Done.')
    F['start'] = here + ['data modify storage oil:base job set value "start"', fn('go'),
                         'execute if %s run return run ' % DONE + say('The oil station is built. I look at it once more (pack @VERSION@); this takes a few seconds.'), started]
    F['again'] = here + ['execute unless %s run return run ' % DONE + say('The station is not finished yet. Type /function oil:start.'), 'data modify storage oil:base job set value "again"', fn('go'), started]
    F['undo'] = [
        'execute unless dimension minecraft:overworld run return run ' + say('Nothing was changed: this works in the normal world only. Go there and type it again.'), *other,
        'execute unless data storage oil:base {begun:1b} run return run ' + say('I have no record of an oil station, so there is nothing to take away. If one stands here all the same (a power cut can lose the record): type /function oil:start first, then this line again.'),
        'scoreboard objectives add oil dummy', 'execute store result score now oil run time query gametime',
        'execute if score ask oil matches 1.. run scoreboard players operation now oil -= ask oil',
        'execute if score ask oil matches 1.. if score now oil matches 0..1200 run return run ' + fn('undo_go'),
        'execute store result score ask oil run time query gametime',
        say('This takes the oil station and its pipes away and brings the old meadow back. All fuel in its tanks and pipes is lost, the white towers keep theirs. Are you sure? Then type /function oil:undo again within a minute.')]
    F['undo_go'] = ['execute unless data storage oil:base {begun:1b} run return fail', 'data modify storage oil:base job set value "undo"', fn('go'), say('Taking the oil station away (pack @VERSION@). This takes about a minute. Please stay away from it until I say Done.')]
    F['stop'] = ['# only for emergencies: ends a run at once and lets the land go', 'execute unless data storage oil:base {run:1b} run return run ' + say('Nothing is running.'), fn('end'), say('Stopped. /function oil:start goes on from here, /function oil:undo brings the old land back.')]
    F['alive'] = ['# is a run going on right now, or was it cut off by a stop of the server?', 'scoreboard objectives add oil dummy', sc('alive', 0), 'execute store result score now oil run time query gametime',
                  'scoreboard players operation now oil -= beat oil', 'execute if score now oil matches 0..60 run ' + sc('alive', 1)]
    zero = 'looks vrows yes stands eyes test beam again dat tell ready fuel strict'.split()
    F['go'] = ['execute unless data storage oil:base job run return fail', 'scoreboard objectives add oil dummy', 'scoreboard objectives add oil_fl dummy'] + [sc(q, 0) for q in zero] + [sc('four', 4)] + [
        sc(q, 0) for q in 'step calm wait odd foreign things veh ppl said pst bad round ask miss nat full'.split()] + [
        'execute store result score beat oil run time query gametime', 'tag @a remove oil_by', 'execute if entity @s[type=minecraft:player] run tag @s add oil_by',
        'data remove storage oil:undo new', 'data modify storage oil:base run set value 1b', 'schedule function oil:hold_1 1t replace']

    # ================================================================ the land is loaded: only the chunks that nobody else holds are mine, and only those are let go again
    first, open_ = [], set(CH); far = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))
    while open_:                                                                       # a few chunks first, one a tick: each brings its neighbours along
        c = min(open_, key=lambda c: (c[1], c[0])); near = [(c[0] + i, c[1] + j) for i in range(3) for j in range(3) if (c[0] + i, c[1] + j) in CH]
        b = max(near, key=lambda q: (sum(far(q, o) <= 2 for o in open_), q)); first.append(b); open_ -= {o for o in open_ if far(b, o) <= 2}
    steps = [[c] for c in first] + parts([c for c in sorted(CH, key=lambda c: (c[1], c[0])) if c not in first], 8)
    for i, q in enumerate(steps):
        F['hold_%d' % (i + 1)] = [RUN] + ['execute unless score c_%d_%d oil_fl matches 1 store success score c_%d_%d oil_fl run forceload add %d %d' % (x, z, x, z, x * 16, z * 16) for x, z in q] + [
            'schedule function oil:%s %s replace' % ('hold_%d' % (i + 2) if i + 1 < len(steps) else 'tick', '20t' if i + 1 == len(first) else '1t')]
    F['release'] = [RUN] + ['execute if score c_%d_%d oil_fl matches 1 run forceload remove %d %d' % (x, z, x * 16, z * 16) for x, z in CH]
    F['loaded'] = [RUN, sc('away', 0)] + ['execute unless loaded %d %d %d run %s' % (x * 16, G, z * 16, add('away')) for x, z in CH]
    F['keep'] = [RUN, '# the machines and the start of the pipes stay loaded: these chunks are mine until oil:undo'] + [
        l for i, (x, z) in enumerate(RUNS) for l in ('execute if score c_%d_%d oil_fl matches 1 run data modify storage oil:base keep.k%d set value 1b' % (x, z, i), 'scoreboard players set c_%d_%d oil_fl 0' % (x, z))]
    F['unkeep'] = [RUN] + ['execute if data storage oil:base keep.k%d run forceload remove %d %d' % (i, x * 16, z * 16) for i, (x, z) in enumerate(RUNS)] + ['data remove storage oil:base keep']

    # ================================================================ the loop. Nothing goes on by itself after a stop or a power cut: the line is typed again
    F['tick'] = [RUN, 'schedule function oil:tick 2t replace', 'execute store result score beat oil run time query gametime',
                 'execute if score step oil matches 0 run return run ' + fn('waiting'), fn('loaded'), 'execute if score away oil matches 1.. run return run ' + fn('gone'), sc('gone', 0), add('step'),
                 'execute if score step oil matches 3.. unless %s run ' % CHECK + fn('folk'), 'execute if score ppl oil matches 1.. run return run ' + fn('people'),
                 'execute if data storage oil:base {job:"undo"} run return run ' + fn('steps_undo'), fn('steps_start')]
    F['waiting'] = [RUN, add('wait'), fn('loaded'), 'execute if score wait oil matches 1200.. run return run ' + fn('late'), 'execute if score away oil matches 1.. run return run ' + sc('calm', 0), add('calm'),
                    '# all loaded: 3 seconds more, so that parked vehicles are there too', 'execute if score calm oil matches 30.. run ' + sc('step', 1)]
    F['late'] = [RUN, say('STOPPED, nothing was changed: the land did not load within two minutes. Please type the line again.'), fn('end')]
    F['gone'] = [RUN, '# a part of my land is not loaded any more: wait for it', add('gone'), 'execute if score gone oil matches 600.. run ' + say('STOPPED: the land does not load. Please type the line again, it goes on from here.'),
                 'execute if score gone oil matches 600.. run ' + fn('end')]
    F['end'] = [RUN, 'schedule clear oil:tick', fn('release'), 'tag @a remove oil_by'] + ['data remove storage oil:base ' + k for k in ('run', 'job', 'at')] + ['data remove storage oil:undo new', 'scoreboard objectives remove oil_fl', 'scoreboard objectives remove oil']

    # ================================================================ people, animals, things
    wide = sel((BOX[0] - 1, G, BOX[2], BOX[3] + 1, TOP + 2, BOX[5]))
    F['folk'] = [RUN, sc('ppl', 0), 'execute if entity @a[%s,gamemode=!spectator] run %s' % (wide, sc('ppl', 1)), 'execute unless entity @e[type=!minecraft:player,%s] run return 0' % wide,
                 'tp @e[type=#oil:folk,%s] %s' % (wide, HQ), 'tp @e[type=#oil:animals,%s] %s' % (wide, MEADOW)]
    F['people'] = [RUN, '# somebody is on the site: wait, do not count this step', 'scoreboard players remove step oil 1', add('pst'),
                   'execute if score pst oil matches 1 run ' + say('Please step off the site of the oil station (x %d to %d, z %d to %d). I go on as soon as nobody stands there.' % (BOX[0] - 1, BOX[3] + 1, BOX[2], BOX[5])),
                   'execute if score pst oil matches 3000.. run ' + say('STOPPED: somebody stood on the site for five minutes. Please type the line again, it goes on from here.'), 'execute if score pst oil matches 3000.. run ' + fn('end')]

    # ================================================================ looks: every place that the work touches is as it was, or as it will be, or natural. Everything else belongs to the owner
    look = ['execute unless block %s %s %srun %s' % (xyz(c), bid(OLD[c]), '' if natural(NEW[c]) or bid(NEW[c]) == bid(OLD[c]) else 'unless block %s %s ' % (xyz(c), bid(NEW[c])), fn('bare' if NEW[c] == AIR else 'odd') + arg(c))
            for c in sorted(OLD, key=order) if bid(OLD[c]) != bid(NEW[c]) or bid(OLD[c]) == AIR]
    LK = parts(look, 1100)
    for i, q in enumerate(LK): F['look_%d' % (i + 1)] = [RUN, LEAVE] + q + [add('looks')]; prog.append('look_%d' % (i + 1))
    # a trial question first, about the blocks of the houses next door (ALIEN): only when one of them is taken for foreign may the judge say yes (a function that did not load would see nothing)
    def eyes(*both): return [RUN, LEAVE, sc('test', 1)] + [l for f in both for l in [sc('foreign', 0)] + [fn(f) + arg(c) for c in ALIEN] + ['execute if score foreign oil matches 1.. run ' + add('eyes')]] + [sc('test', 0), sc('foreign', 0), sc('odd', 0)]
    F['eyes'] = eyes('odd', 'bare') + ['# is work of mine here although I have no record of it?'] + ['execute unless %s if block %s %s run %s' % (BEGUN, xyz(c), NEW[c], add('again', 2 if NEW[c] == PIPE else 1)) for c in WIT]
    F['ueyes'] = eyes('uodd', 'ubare')
    F['odd'] = [RUN, add('odd'), sc('kind', 3), '$execute positioned $(x) $(y) $(z) run ' + fn('kind'),
                '$execute if score kind oil matches 1 unless score test oil matches 1 unless score again oil matches 1.. unless data storage oil:base {begun:1b} run function oil:note {x:$(x),y:$(y),z:$(z)}', '$execute if score kind oil matches 3 run function oil:foreign {x:$(x),y:$(y),z:$(z)}']
    for k, f in (('bare', 'odd'), ('ubare', 'uodd')): F[k] = [RUN, '# this place is empty in my plan: also a block of a kind that I use (a lantern, a door) belongs to the owner here', sc('strict', 1), '$function oil:%s {x:$(x),y:$(y),z:$(z)}' % f, sc('strict', 0)]
    F['kind'] = [RUN, '# 1 = nature, 2 = mine, 3 = the owner\'s', 'execute if block ~ ~ ~ #oil:nature run ' + sc('kind', 1), 'execute if %s if block ~ ~ ~ #oil:wet run %s' % (BEGUN, sc('kind', 2)), 'execute if score strict oil matches 1 run return 0',
                 'execute if %s if block ~ ~ ~ #oil:ours run %s' % (BEGUN, sc('kind', 2)), 'execute if block ~ ~ ~ %s run %s' % (PIPE, sc('kind', 2)), '# no record, but my own blocks in the ground: a power cut in the middle of the work', 'execute if score again oil matches 2.. if block ~ ~ ~ #oil:ours run ' + sc('kind', 2)]
    F['foreign'] = [RUN, add('foreign'), 'execute if score test oil matches 1 run return 0', '$execute if score foreign oil matches ..6 run ' + say('Something of yours stands at $(x) $(y) $(z).')]
    # natural, but not what my copy of the land says: remembered for the undo. Not when work of mine is there already without a record (score `again`): then the land is bare because of me. The long list of kinds stands in a
    # function without $: the game reads a function with $ anew for every place, 500 places with the whole list in it took 0.7 seconds
    F['note'] = [RUN, '$data modify storage oil:base at set value {x:$(x),y:$(y),z:$(z)}', '$execute positioned $(x) $(y) $(z) run ' + fn('note_b'),
                 'execute if data storage oil:base at.b run data modify storage oil:undo new append from storage oil:base at', add('nat')]
    F['note_b'] = [RUN] + ['execute if block ~ ~ ~ %s run return run data modify storage oil:base at.b set value "%s"' % q for q in [(q, q) for q in NOTE] + [('#minecraft:leaves', AIR)]]
    # vehicles: the exact question "has a vehicle a block here?", three heights over the ground in every column, every second place higher up
    V = set()
    for x, z in {(c[0], c[2]) for c in SITE} | lot:
        for g in {LAND.height(x, z, None), G if (x, z) in FLAT else LAND.height(x, z, None)}: V |= {(x + .5, g + k, z + .5) for k in (1.1, 1.95, 2.9)}
    V |= {(x + 1., y + .5, z + 1.) for y in range(G + 5, TOP + 2, 2) for x in range(LOT[0], LOT[1] + 1, 2) for z in range(LOT[2], LOT[3] + 1, 2)}
    VP = parts(sorted(V), 620); veh = ['veh_%d' % (i + 1) for i in range(len(VP))]; prog += veh
    for k, q in zip(veh, VP): F[k] = [RUN, LEAVE] + ['execute positioned %.2f %.2f %.2f in_sub_level @e[distance=..150] unless block ~ ~ ~ minecraft:air run %s' % (*c, add('veh')) for c in q] + [add('vrows')]
    F['things'] = [RUN, LEAVE, sc('things', 0), 'execute centered_in_sub_level @e[x=%d..%d,y=%d..%d,z=%d..%d] run %s' % (BOX[0], BOX[3] + 1, G, TOP + 1, BOX[2], BOX[5] + 1, add('veh')), 'execute as @e[type=#oil:keep,%s] run %s' % (sel(BOX), fn('thing'))]
    moving = 'execute if %s if entity @s[type=create:stationary_contraption] run return 0' % BEGUN
    F['thing'] = [RUN, '# the beam of our own pump moves: it is one thing for the game', 'execute if entity @s[type=create:stationary_contraption] if block %s createdieselgenerators:pumpjack_bearing run return 0' % xyz(BEARING), moving,
                  add('things'), 'execute if score things oil matches ..5 run ' + say('On the site stands: @s.')]
    # the one gate: only when everything was looked at and nothing is in the way
    judge = lambda looks: [RUN] + ['execute if score %s oil matches 1.. run return run %s' % (k, fn(f)) for k, f in (('veh', 'no_vehicle'), ('foreign', 'no_foreign'), ('things', 'no_things'))] + [
        'execute unless score %s oil matches %d run return run %s' % (k, n, fn('no_look')) for k, n in (('looks', looks), ('vrows', len(VP)), ('eyes', 2))] + [sc('yes', 1)]
    F['judge'] = ['execute if %s run return run ' % CHECK + sc('yes', 1) if l == RUN else l for l in judge(len(LK))]; F['judge'].insert(0, RUN); prog += ['things', 'judge', 'trial', 'isthere', 'begin']
    stop = lambda t: [RUN, 'execute unless data storage oil:base {begun:1b} run ' + say('STOPPED, nothing was changed: ' + t), 'execute if data storage oil:base {begun:1b} run ' + say('STOPPED: ' + t), fn('end')]
    F['no_vehicle'] = stop('a vehicle stands on or over the site of the oil station (x %d to %d, z %d to %d). Drive it away, then type the line again.' % (BOX[0], BOX[3], BOX[2], BOX[5]))
    F['no_foreign'] = [RUN, 'execute if score foreign oil matches 7.. run ' + say('There are more such places than the six I have named.')] + stop('something that is not from me stands where the oil station or its pipes are (see the lines above). Take it away, then type the line again.')[1:]
    F['no_things'] = stop('something stands on the site of the oil station (see the lines above). Take it away, then type the line again.')
    F['no_look'] = stop('I could not look at everything. Send this line to Claude.')
    sure = 'execute unless score yes oil matches 1 run return run ' + fn('no_look')

    # ================================================================ is the station there already, is it in the building pack, may the work begin?
    CK = parts(['execute unless block %s %s run %s' % (xyz(c), bid(STN[c]), add('bad')) for c in sorted(STN, key=order) if c not in BEAM and STN[c] != AIR], 1300); nst = sum(map(len, CK))
    for i, q in enumerate(CK): F['stn_%d' % (i + 1)] = [RUN] + q
    blocks = [fn('stn_%d' % (i + 1)) for i in range(len(CK))]
    paste = lambda y: 'execute store result score ok oil run structurize paste %d %d %d %s %s R180 true @a[tag=oil_by,limit=1]' % (ANCHOR[0], y, ANCHOR[2], PACK, FILE)
    skip = 'execute if score stands oil matches 1 run return 0'; yard = sel((LOT[0], G + 1, LOT[2], LOT[1], TOP + 1, LOT[3])); beam_ = 'create:stationary_contraption'
    F['trial'] = [RUN, '# far above the world the building tool places nothing, but it has to read the file: is the station in the building pack? Until here nothing was changed', sure, LEAVE,
                  'execute unless entity @a[tag=oil_by] run return run ' + fn('nobody'), sc('ok', 0), paste(1000), 'execute if score ok oil matches 0 run return run ' + fn('no_file')]
    F['isthere'] = [RUN, '# the only way to the land', sure, '# oil:again: from here on the station counts as unfinished', 'execute if data storage oil:base {job:"again"} run data remove storage oil:base done', '# does the station stand already (typed again)?', sc('bad', 0)] + blocks + [
        fn('beam'), fn('data'), '# a power cut can lose the moving beam alone, and a machine can stand there without its data: then the building tool goes over it once more',
        'execute unless %s if score beam oil matches 0 run %s' % (DONE, add('bad')), 'execute unless %s if score dat oil matches 1.. run %s' % (DONE, add('bad')),
        'execute if score bad oil matches 0 run ' + sc('stands', 1), '# finished: a few blocks that somebody took away or changed are only counted at the end', 'execute if score bad oil matches 1..40 if %s run %s' % (DONE, sc('stands', 1)),
        'execute if score bad oil matches 41.. if %s run return run %s' % (DONE, fn('lost')), sc('ready', 1)]
    F['beam'] = [RUN, '# the beam of the pump: as blocks in its place, or in motion', sc('beam', 0), 'execute if block %s createdieselgenerators:pumpjack_head run %s' % (xyz(HEAD), sc('beam', 1)),
                 'execute if entity @e[type=%s,%s] run %s' % (beam_, yard, sc('beam', 1))]
    F['begin'] = [RUN, 'execute unless score ready oil matches 1 run return run ' + fn('no_look'), 'execute if data storage oil:base {begun:1b} run return 0', 'data modify storage oil:base begun set value 1b',
                  'data modify storage oil:base pack set value "@VERSION@"', 'data modify storage oil:undo odd set value []', 'execute if data storage oil:undo new run data modify storage oil:undo odd set from storage oil:undo new', 'data remove storage oil:undo new',
                  'execute if score again oil matches 1.. run ' + say('I find work of mine from before, but no record of it (was there a power cut?). I go on with it.'),
                  '# one block of mine in every chunk before anything else changes there'] + ['execute if block %s #oil:nature run setblock %s %s' % (xyz(c), xyz(c), NEW[c]) for c in WIT]
    count = lambda k, f: ['execute store result storage oil:base at.n int 1 run scoreboard players get %s oil' % k, fn(f) + ' with storage oil:base at']
    F['lost'] = [RUN] + count('bad', 'lost2') + [fn('end')]
    F['lost2'] = [RUN, '$' + say('PROBLEM: $(n) blocks of the finished station are missing or are other blocks now. I change nothing by myself. To put them back (all that stands stays, with its fuel) type /function oil:again.')]
    F['nobody'] = [RUN, 'scoreboard players remove step oil 1', add('round'), 'execute if score round oil matches 1 run ' + say('The player who typed the line is gone. I wait for a minute.'),
                   'execute if score round oil matches 600.. run ' + say('STOPPED: the player who typed the line is not here. Please type it again.'), 'execute if score round oil matches 600.. run ' + fn('end')]
    F['no_file'] = stop('the building pack on this server has no oil station yet (decorations, oil). Put the newest building pack on the server, then type the line again.')

    # ================================================================ the station. The building tool sets a whole building in ONE tick, and the game loads every kind of machine at its first use: together 742 ms on the
    # slowest test machine. So the work is spread over small steps before the tool comes, and the tool has only about 185 blocks left (126 ms).
    # The trap: the tool passes over a block whose state stands there already, and gives it none of the data in the file (fuel of the engine, settings of the switches). So nothing that has data is set before it.
    def step(k, lines, *guard): F[k] = [RUN, WORK, *guard] + lines; prog.append(k)
    clear = ['fill %d %d %d %d %d %d minecraft:air replace #oil:nature' % (LOT[0], y, LOT[2], LOT[1], y, LOT[3]) for y in range(TOP, G, -1)]
    old_beam = ['# put down once more over itself: a bearing that turns puts its beam back when it goes; the building tool sets both anew', 'execute if block %s createdieselgenerators:pumpjack_bearing run setblock %s minecraft:air' % (xyz(BEARING), xyz(BEARING)),
                'kill @e[type=%s,%s]' % (beam_, yard), 'kill @e[type=minecraft:marker,tag=usmb_oil,%s]' % yard]
    for i, q in enumerate(parts(clear, 6)): step('clear_%d' % (i + 1), (old_beam if i == 0 else []) + q, skip)

    def portions(cells, n):
        """runs of blocks in portions of about n blocks, from below"""
        out, k = [[]], 0
        for v in sorted(rows(cells), key=lambda v: (v[2], v[3], v[0])):
            if k + v[1] - v[0] + 1 > n: out.append([]); k = 0
            out[-1].append(fill(*v, '#oil:nature')); k += v[1] - v[0] + 1
        return [q for q in out if q]
    plain = {c: s for c, s in STN.items() if s != AIR and '[' not in s and s.startswith((M, 'create:industrial')) and c not in BEAM and s != 'minecraft:bedrock'}; assert not set(plain) & set(DATA)
    for i, q in enumerate(portions(plain, 170)): step('pre_%d' % (i + 1), q, skip)
    late = lambda c, s: c in BEAM or c in DATA or bid(s) in ('minecraft:bedrock', 'minecraft:water_cauldron', 'createdieselgenerators:pumpjack_bearing') or bool(LOOSE.search(bid(s))) and bid(s) != 'minecraft:iron_bars'
    kinds = collections.defaultdict(dict)                                              # what has no data in the file: {kind: {place: block}}
    for c, s in STN.items():
        if s != AIR and c not in plain and not late(c, s): kinds[bid(s)][c] = s
    # one of every other kind stands for two ticks at one place outside the lot, under the ground in the way of my own pipe, only so that the game knows it. Then my pipe comes there
    seen = {}
    for c in sorted(STN, key=lambda c: (c not in DATA, order(c))):
        k = bid(STN[c])
        if late(c, STN[c]) and not k.startswith((M, 'minecolonies:')) and k != 'create:industrial_iron_block' and (k not in kinds or k == PIPE) and k not in seen: seen[k] = c
    for i, c in enumerate(sorted(seen.values(), key=lambda c: bid(STN[c]) == PIPE)):
        d = {k: v for k, v in DATA.get(c, {}).items() if k not in ('Upgrade', 'TankContent', 'Uninitialized')}      # no fuel, and no silencer: an engine that goes throws it on the floor
        step('warm_%d' % (i + 1), ['setblock %s %s%s' % (xyz(WARM), STN[c], snbt(d) if d else '')], skip)
    step('cool', ['setblock %s minecraft:air' % xyz(WARM), 'setblock %s %s' % (xyz(WARM), PIPE)], skip)
    sets = [q for k in sorted(kinds, key=lambda k: (k.startswith(M), k)) for q in portions(kinds[k], 120 if k.startswith(M) else 60)]
    for i, q in enumerate(sets): step('set_%d' % (i + 1), q, skip)
    # has every machine its data? Counted in the score `dat`; the first diesel only as long as the work is not finished
    bare = lambda c: 'execute if block %s %s unless data block %s %s run ' % (xyz(c), bid(STN[c]), xyz(c), WANT[c])
    fuel = [sc('fuel', 0)] + ['execute if data block %s TankContent.Fluid run %s' % (xyz(c), sc('fuel', 1)) for c in START]
    F['data'] = [RUN, sc('dat', 0)] + [bare(c) + fn('nodata') + arg(c) for c in WANT] + ['execute if data storage oil:base {done:1b} run return 0'] + fuel + ['execute if score fuel oil matches 0 run ' + add('dat')]
    F['nodata'] = [RUN, add('dat'), '$execute if score tell oil matches 1 if score dat oil matches ..3 run ' + say('The machine at $(x) $(y) $(z) has not the settings I gave it.')]
    silencer = 'data remove block %s Upgrade' % xyz(ENGINE)
    step('redo', ['# a machine without its data goes, so that the building tool sets it anew', bare(ENGINE) + silencer] + [bare(c) + 'setblock %s minecraft:air' % xyz(c) for c in WANT] + fuel + ['execute if score fuel oil matches 0 run setblock %s minecraft:air' % xyz(c) for c in START], skip)
    step('paste', [sure, 'execute unless entity @a[tag=oil_by] run return run ' + fn('nobody'), sc('round', 0), sc('ok', 0), paste(ANCHOR[1]), 'execute if score ok oil matches 0 run return run ' + fn('no_file')], skip)
    F['pasted'] = [RUN, skip, '# wait until the building tool has set every block', add('round'), 'execute if score round oil matches ..5 run return run scoreboard players remove step oil 1', 'scoreboard players operation part oil = round oil',
                   'scoreboard players operation part oil %= four oil', 'execute if score part oil matches 1.. run return run scoreboard players remove step oil 1', sc('bad', 0)] + blocks + [
                   'execute if score bad oil matches 0 run return run ' + sc('stands', 1), 'execute if score round oil matches ..600 run return run scoreboard players remove step oil 1', fn('half'), fn('end')]; prog.append('pasted')
    F['half'] = [RUN] + count('bad', 'half2')
    F['half2'] = [RUN, '$' + say('PROBLEM: the building tool did not finish the station, $(n) blocks are missing. Type /function oil:start again. If this line comes a second time, send it to Claude.')]

    # ================================================================ the land round it and the pipes
    cut = [fill(*r[:4], AIR, '#oil:nature') for r in sorted(rows({c: AIR for c in CLEAR if natural(OLD[c])}), key=lambda r: -r[2])]
    kept = 'execute if %s run return 0' % DONE                                         # a finished station is only looked at
    for i, q in enumerate(parts(cut, 260)): step('cut_%d' % (i + 1), q, kept)
    lay = [fill(*r[:4], AIR, bid(r[4])) for r in rows({c: OLD[c] for c in CLEAR if not natural(OLD[c])})]                    # the airfield's old fence, block for block
    for a, b, y, z, s in sorted(rows(LAY), key=lambda r: (plant(bid(r[4])[10:]), r[2])):
        lay += [fill(a, b, y, z, s, k) for k in ['#oil:nature'] + sorted({bid(OLD[x, y, z]) for x in range(a, b + 1) if not natural(OLD[x, y, z])})]
    for i, q in enumerate(parts(lay, 260)): step('lay_%d' % (i + 1), q, kept)
    pipes = lambda cells: [fill(*r, '#oil:nature') for r in rows({c: PIPE for c in cells})]
    step('pipe_1', pipes(MINE), kept)
    step('pipe_2', ['# are they laid already? Then they belong to the fuel pack (or a power cut has lost my record): the undo leaves them. What is missing comes all the same',
                    'execute unless block %s %s run data modify storage oil:base ends set value 1b' % (xyz(ENDS[0]), PIPE)] + pipes(ENDS) + ['fill %s %s %s replace minecraft:smooth_stone' % (xyz(c), xyz(c), PIPE) for c in ENDS if bid(OLD[c]) == 'minecraft:smooth_stone'], kept)

    # ================================================================ everything is looked at again
    soft = lambda s: '#oil:earth' if bid(s) in ('minecraft:grass_block', 'minecraft:dirt') else '#oil:open' if plant(bid(s)[10:]) else bid(s)          # a sheep makes earth out of grass at any time, and eats plants
    miss = lambda c, s: 'execute unless block %s %s run %s' % (xyz(c), s, fn('miss') + arg(c))
    chk = [miss(c, soft(s)) for c, s in sorted(LAY.items()) if not plant(bid(s)[10:])] + [miss(c, '#oil:open') for c in sorted(CLEAR)] + [miss(c, PIPE) for c in MINE + ENDS]
    for i, q in enumerate(parts(chk, 1300)): F['chk_%d' % (i + 1)] = [RUN] + q; prog.append('chk_%d' % (i + 1))
    F['miss'] = [RUN, add('miss'), '$execute if score miss oil matches ..5 run ' + say('This place is not as planned: $(x) $(y) $(z).')]
    F['fin'] = [RUN, sc('bad', 0)] + blocks + ['execute if score bad oil matches 1.. run scoreboard players operation miss oil += bad oil', fn('keep'), fn('beam'), sc('tell', 1), fn('data'), sc('tell', 0),
                'execute if score beam oil matches 0 run ' + fn('no_beam'), 'execute if score miss oil matches 1.. run ' + fn('problem'), 'execute if score dat oil matches 1.. run ' + fn('no_data'),
                'execute if score miss oil matches 0 if score beam oil matches 1 if score dat oil matches 0 run ' + fn('good'), fn('end')]; prog.append('fin')
    F['no_data'] = [RUN] + count('dat', 'no_data2')
    F['no_data2'] = [RUN, '$execute if data storage oil:base {done:1b} run return run ' + say('Machines with other settings than I gave them: $(n). I leave them as they are. To set them anew type /function oil:again.'),
                     '$' + say('PROBLEM: machines that have not got their settings: $(n). Type /function oil:start again: it sets them anew. If this line comes a second time, send it to Claude.')]
    F['no_beam'] = [RUN, 'execute if data storage oil:base {done:1b} run return run ' + say('PROBLEM: the moving beam of the pump is gone, so no oil comes up. To put it back (all that stands stays, with its fuel) type /function oil:again.'),
                    say('PROBLEM: the moving beam of the pump is missing. Type /function oil:start again. If this line comes a second time, send it to Claude.')]
    F['problem'] = [RUN] + count('miss', 'problem2')
    F['problem2'] = [RUN, '$execute if data storage oil:base {done:1b} run return run ' + say('I looked at everything: $(n) places are not as I built them. I leave them as they are. To put them back type /function oil:again.'),
                     '$' + say('PROBLEM: $(n) places are not as planned. Type /function oil:start again. If this line comes a second time, send it to Claude.')]
    F['good'] = [RUN, 'execute if data storage oil:base {done:1b} run return run ' + say('All is there and as planned. Nothing to do.'), 'data modify storage oil:base done set value 1b',
                 say('Done. The oil station stands at the north end of the hangar road. Both pipes lead under the ground to the white fuel towers.'),
                 say('Self-check passed: %d blocks of the station, %d of the land round it and %d pieces of pipe are as planned.' % (nst, len(SITE), len(MINE) + len(ENDS))),
                 say('The station works day and night, also when nobody is near. Gasoline comes to the white towers at once. Diesel comes about 15 minutes later, because the station fills its own tanks first.'),
                 'execute unless block -1096 70 4891 create:fluid_tank run ' + say('The white towers have no tanks yet: stand beside them and type /function fuel:start.'),
                 'execute unless data block %s {Running:1b} run %s' % (xyz(BEARING), say('If the pump does not move: right-click the big bearing at %s once with an empty hand.' % xyz(BEARING))),
                 say('Now type /save-all flush and wait for "Saved the game". If you want your meadow back: /function oil:undo')]

    # ================================================================ the way back
    UL = parts(['execute unless block %s %s %srun %s' % (xyz(c), bid(NEW[c]), 'unless block %s %s ' % (xyz(c), bid(OLD[c])) if NEW[c] == AIR and not natural(OLD[c]) else '', fn('ubare' if NEW[c] == AIR else 'uodd') + arg(c)) for c in sorted(NEW, key=order)], 1300)
    for i, q in enumerate(UL): F['ulook_%d' % (i + 1)] = [RUN] + q + [add('looks')]; back_prog.append('ulook_%d' % (i + 1))
    F['uodd'] = [RUN, sc('kind', 3), '$execute positioned $(x) $(y) $(z) run ' + fn('kind'), '$execute if score kind oil matches 3 unless block $(x) $(y) $(z) #oil:wet run function oil:foreign {x:$(x),y:$(y),z:$(z)}']
    F['ufull'] = [RUN] + ['execute if data block %s Items[0] run %s' % (xyz(c), fn('fullat') + arg(c)) for c, s in STN.items() if bid(s).split(':')[1] in ('barrel', 'chest', 'depot', 'lectern')]
    F['fullat'] = [RUN, add('foreign'), '$' + say('There are things in the barrel at $(x) $(y) $(z). Take them out first.')]
    F['ujudge'] = judge(len(UL)) + ['data remove storage oil:base done']; back_prog += ['ufull', *veh, 'things', 'ujudge']

    def undo(k, lines, *guard): F[k] = [RUN, *guard, YES] + lines; back_prog.append(k)
    loose = {f: [fill(*r[:4], AIR) for r in rows({c: 'x' for c, s in STN.items() if LOOSE.search(bid(s)) and bool(HANGS.search(bid(s))) == f})] for f in (True, False)}
    undo('udrive', ['# first the moving beam and the drive, so that no pump pushes any more'] + ['kill @e[type=%s,%s]' % (k, yard) for k in (beam_, 'create:super_glue', 'minecraft:marker,tag=usmb_oil')] + [
        'execute if block %s createdieselgenerators:large_diesel_engine run %s' % (xyz(ENGINE), silencer)] + loose[True] + [                                       # what hangs on something goes before the thing it hangs on
        'fill %d %d %d %d %d %d minecraft:air replace #oil:drive' % (LOT[0], Y0, LOT[2], LOT[1], TOP, LOT[3])] + loose[False], WORK)
    for i, q in enumerate(parts(range(TOP, G, -1), 2)): undo('uclear_%d' % (i + 1), ['fill %d %d %d %d %d %d minecraft:air' % (LOT[0], y, LOT[2], LOT[1], y, LOT[3]) for y in q], WORK)
    tens = [(a, min(a + 9, TOP)) for a in range(G + 1, TOP + 1, 10)]; F['rest'] = [RUN]; back_prog += ['rest'] * 5
    undo('uwet', ['# once more: what a pipe spilled or the beam left behind'] + ['fill %d %d %d %d %d %d minecraft:air replace #oil:wet' % (LOT[0] - 3, a, LOT[2] - 3, LOT[1] + 3, b, LOT[3] + 3) for a, b in tens] + [
        'fill %d %d %d %d %d %d minecraft:air' % (LOT[0], a, LOT[2], LOT[1], b, LOT[3]) for a, b in tens] + ['kill @e[type=%s,%s]' % (beam_, yard)], WORK); back_prog += ['rest'] * 5 + ['uwet']
    # the old land: solid things from below, then wood, leaves, plants
    def rank(s): n = short(s); return 2 if n.endswith('_leaves') else 3 if plant(n) else 1 if n.endswith('_log') else 0
    old = {c: s for c, s in OLD.items() if c in STN or c in SITE or c in WAY['diesel'][0] or c in WAY['gasoline'][0]}
    gone = [fill(*r) for r in sorted(rows({c: s for c, s in old.items() if s == AIR and not INLOT(c)}), key=lambda r: -r[2])]
    lines = gone + [fill(*r) for r in sorted(rows({c: s for c, s in old.items() if s != AIR}), key=lambda r: (rank(r[4]), r[2], r[3], r[0]))]
    for i, q in enumerate(parts(lines, 300)): undo('uback_%d' % (i + 1), q, WORK)
    undo('uends', ['execute unless data storage oil:base {ends:1b} run return 0', '# the white towers have their tanks now: then these pieces are theirs', 'execute if block -1096 70 4891 create:fluid_tank run return 0'] + [
        'execute if block %s %s run setblock %s %s' % (xyz(c), PIPE, xyz(c), OLD[c]) for c in ENDS])
    undo('ushell', ['# earth that got grass while it lay in the light, leaves that withered'] + ['execute if block %s %s run setblock %s %s' % (xyz(c), was, xyz(c), s) for was, q in (('minecraft:grass_block', SHELL), (AIR, LEAF)) for c, s in sorted(q.items())])
    F['ucount'] = [RUN, sc('left', 0), sc('notes', 0)]; back_prog.append('ucount')
    for i, q in enumerate(parts(['execute unless block %s %s run %s' % (xyz(c), soft(s), add('left')) for c, s in sorted(old.items())], 1300)): F['uchk_%d' % (i + 1)] = [RUN] + q; back_prog.append('uchk_%d' % (i + 1))
    F['unote'] = [RUN, '# what was different from my copy on the day of the work', 'execute unless data storage oil:undo odd[0] run return 0', add('notes'), 'data modify storage oil:base at set from storage oil:undo odd[0]',
                  fn('unote2') + ' with storage oil:base at', 'data remove storage oil:undo odd[0]', 'execute if score notes oil matches ..3000 run ' + fn('unote')]
    F['unote2'] = [RUN, '$setblock $(x) $(y) $(z) $(b)']; back_prog += ['unote', 'ufin']
    F['ufin'] = [RUN, YES, fn('unkeep'), 'execute store result storage oil:base at.n int 1 run scoreboard players get left oil', 'execute store result storage oil:base at.k int 1 run scoreboard players get notes oil',
                 'execute if score left oil matches 1.. run ' + fn('ubad') + ' with storage oil:base at', 'execute if score left oil matches 0 run ' + fn('ugood'), '# the record goes last', 'data remove storage oil:undo odd'] + [
                 'data remove storage oil:base ' + k for k in ('begun', 'done', 'ends', 'pack')] + [fn('end')]
    F['ubad'] = [RUN, '$' + say('Done, but $(n) places are not as they were before. Send this line to Claude.')]
    F['ugood'] = [RUN, say('Done. The oil station and its pipes are gone, the meadow, the trees and the fence are as they were. The white towers keep their fuel.'), say('Now type /save-all flush and wait for "Saved the game".')]

    # ================================================================ the two programs
    for k, p in (('steps_start', prog), ('steps_undo', back_prog)): F[k] = [RUN] + ['execute if score step oil matches %d run return run %s' % (i, fn(q)) for i, q in enumerate(p, 2)] + ['# further than the last step: should never happen', fn('end')]
    return F


def pack():
    """{path in the zip: text}. The version in the messages is the checksum of all functions and lists"""
    F, T = files(), tags(); v = hashlib.sha256(json.dumps([F, T], sort_keys=True).encode()).hexdigest()[:10]
    out = {'pack.mcmeta': json.dumps({'pack': {'pack_format': 48, 'description': 'Oil station with pipes to the white fuel towers: /function oil:start (%s)' % v}}) + '\n'}
    out.update({'data/oil/tags/%s.json' % k: T[k] for k in sorted(T)}); out.update({'data/oil/function/%s.mcfunction' % k: '\n'.join(F[k]).replace('@VERSION@', v) + '\n' for k in sorted(F)}); return out


def zipped(texts):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n, t in texts.items(): i = zipfile.ZipInfo(n, (2026, 12, 25, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, t)
    return b.getvalue()


if __name__ == '__main__':
    data = zipped(pack()); to = sys.argv[1] if len(sys.argv) > 1 else ZIP
    with open(to + '.new', 'wb') as f: f.write(data)
    os.replace(to + '.new', to); print(os.path.relpath(to), len(data), 'bytes, sha256', hashlib.sha256(data).hexdigest())
    print('station', len([s for s in STN.values() if s != AIR]), 'blocks, land round it', len(SITE), 'places, pipes', len(MINE), '+', len(ENDS), 'pieces, box', BOX, 'stays loaded', RUNS)
