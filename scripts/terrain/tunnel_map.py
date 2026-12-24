#!/usr/bin/env python3
"""Find and map the bored tunnels beside the airbase site. Read-only: works on copies of the world, never on the server.

  python3 scripts/terrain/tunnel_map.py --fresh <copy with region/ and entities/> --out <dir>
        [--pristine <region dir regenerated from the world's seed>] [--plan plan2.npz] [--note "how fresh the copy is"]

Writes <out>/tunnels.json and <out>/tunnels.png and prints a summary.

How it decides what is a tunnel (every number in the output is measured from the files given):
 1. Signature: every enclosed underground air column is listed as (first air y, height). A bored tunnel shows as one
    sharp peak (here: air y 69..78, 10 high); natural caves spread over all values.
 2. Pristine difference (when --pristine is given): the same chunks regenerated from the seed on a lab server.
    "natural ground there, plain air now" = dug. This is exact and also finds digging of any other shape.
 3. The boring machine is read from the entity files (a minecart contraption with a wall of drills).
The tunnel boxes in SEGMENTS were found with 1 and 2; each run re-measures them and lists bore columns outside them.
"""
import argparse, collections, gzip, json, math, os, re, struct, sys, zlib
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont

Y0, Y1 = -64, 191
WIN = (-1392, -1105, 4608, 5007)            # x0, x1, z0, z1 of the loaded window (chunk aligned)
BAND = (69, 78)                              # the bore: air y 69..78, floor block y 68, roof block y 79
FLOOR, ROOF = BAND[0] - 1, BAND[1] + 1
SEGMENTS = [                                 # (x0, x1, z0, z1) boxes of each tunnel, found by the row scan
    dict(id='T1', name='North-south tunnel, west lane', axis='z',
         boxes=[(-1236, -1217, 4679, 4780), (-1237, -1218, 4781, 4849)]),
    dict(id='T2', name='North-south tunnel, east lane', axis='z', boxes=[(-1216, -1197, 4765, 4849)]),
    dict(id='T3', name='East-west tunnel', axis='x', boxes=[(-1302, -1197, 4850, 4869)]),
]
GATE = (-1133, 69, 4843)                     # airbase rear gate (lead's design)
ROAD = [(-1133, 4843), (-1141, 4843), (-1150, 4838), (-1155, 4827), (-1157, 4808), (-1157, 4774), (-1160, 4759),
        (-1171, 4750), (-1186, 4748), (-1200, 4752), (-1209, 4760), (-1213, 4770), (-1213, 4783)]
HILLTOP = (-1257, -1232, 4791, 4816)         # the hilltop building the lead took for the "industrial area"
VEHICLE = dict(length=13, width=7, height=5)  # the Humvee, as given by the lead


# ---------------------------------------------------------------- reading the files
def nbt(b):
    p = 0

    def rd(n):
        nonlocal p
        v = b[p:p + n]; p += n
        return v

    def u(f): return struct.unpack('>' + f, rd(struct.calcsize(f)))[0]

    def s(): return rd(u('H')).decode('utf8', 'replace')

    def t(k):
        if k == 1: return u('b')
        if k == 2: return u('h')
        if k == 3: return u('i')
        if k == 4: return u('q')
        if k == 5: return u('f')
        if k == 6: return u('d')
        if k == 7: return rd(u('i'))
        if k == 8: return s()
        if k == 9:
            e = u('b'); n = u('i')
            return [t(e) for _ in range(n)]
        if k == 10:
            o = {}
            while True:
                e = u('b')
                if e == 0: return o
                nm = s(); o[nm] = t(e)
        if k == 11:
            n = u('i'); return struct.unpack(f'>{n}i', rd(4 * n))
        if k == 12:
            n = u('i'); return struct.unpack(f'>{n}Q', rd(8 * n))
    k = u('b'); s()
    return t(k)


def raw_chunks(path):
    """every stored chunk of one region-format file as parsed NBT"""
    b = open(path, 'rb').read()
    for i in range(1024):
        o = int.from_bytes(b[i * 4:i * 4 + 3], 'big') * 4096
        if not o: continue
        n = int.from_bytes(b[o:o + 4], 'big'); c = b[o + 4]; raw = b[o + 5:o + 4 + n]
        yield nbt(zlib.decompress(raw) if c == 2 else gzip.decompress(raw) if c == 1 else raw)


def one_chunk(a):
    d, cx, cz = a
    p = f'{d}/r.{cx >> 5}.{cz >> 5}.mca'
    if not os.path.exists(p): return cx, cz, None
    with open(p, 'rb') as b:
        b.seek(4 * ((cx & 31) + (cz & 31) * 32)); o = int.from_bytes(b.read(3), 'big') * 4096
        if not o: return cx, cz, None
        b.seek(o); n = int.from_bytes(b.read(4), 'big'); c = b.read(1)[0]; raw = b.read(n - 1)
    ch = nbt(zlib.decompress(raw) if c == 2 else gzip.decompress(raw) if c == 1 else raw)
    if ch.get('Status') != 'minecraft:full': return cx, cz, None
    out = {}
    for s in ch['sections']:
        bs = s.get('block_states')
        if not bs: continue
        pal = [q['Name'] for q in bs['palette']]; da = bs.get('data')
        if da is None: ids = np.zeros(4096, np.int16)
        else:
            bits = max(4, (len(pal) - 1).bit_length()); per = 64 // bits; w = np.array(da, np.uint64)
            ids = np.stack([(w >> np.uint64(k * bits)) & np.uint64((1 << bits) - 1) for k in range(per)], 1).reshape(-1)[:4096].astype(np.int16)
        out[s['Y']] = (pal, ids.reshape(16, 16, 16))
    return cx, cz, out


def load_window(d, names=None):
    """int16 block-index array W[y-Y0, z-z0, x-x0] of the window, the list of block names, the chunks that are absent"""
    x0, x1, z0, z1 = WIN
    names = list(names) if names else ['minecraft:air']; ix = {n: i for i, n in enumerate(names)}
    W = np.zeros((Y1 - Y0 + 1, z1 - z0 + 1, x1 - x0 + 1), np.int16); have = np.zeros(W.shape[1:], bool); miss = []
    jobs = [(d, cx, cz) for cx in range(x0 >> 4, (x1 >> 4) + 1) for cz in range(z0 >> 4, (z1 >> 4) + 1)]
    with ProcessPoolExecutor(3) as pool:
        for cx, cz, o in pool.map(one_chunk, jobs, chunksize=16):
            if o is None: miss.append((cx, cz)); continue
            x = cx * 16 - x0; z = cz * 16 - z0; have[z:z + 16, x:x + 16] = True
            for Y, (pal, ids) in o.items():
                if not Y0 <= Y * 16 <= Y1: continue
                m = []
                for n in pal:
                    if n not in ix: ix[n] = len(names); names.append(n)
                    m.append(ix[n])
                W[Y * 16 - Y0:Y * 16 - Y0 + 16, z:z + 16, x:x + 16] = np.array(m, np.int16)[ids]
    return W, names, have, miss


SOIL = re.compile(r'(:|_)(stone|granite|diorite|andesite|dirt|coarse_dirt|grass_block|gravel|sand|sandstone|clay|podzol|deepslate|tuff|calcite|mud|snow_block|dirt_path|farmland|rooted_dirt|red_sand|terracotta|asurine|veridium|crimsite|ochrum|limestone|scoria|scorchia|dripstone_block|bedrock|smooth_basalt|galena|lignite|fireclay|bauxite|magnetite_block|block_salt|amethyst_block|fossilstone|netherrack|magma_block|sculk)$|_ore$')
PLANT = ('leaves', '_log', 'grass', 'fern', 'flower', 'sprout', 'toadstool', 'mushroom', 'vine', 'lichen', 'bush', 'sapling', 'dandelion', 'poppy', 'daisy', 'cornflower', 'tulip', 'allium', 'azure', 'lilac', 'peony', 'rose', 'lavender', 'leaf_pile', 'pumpkin', 'sugar_cane', 'kelp', 'seagrass', 'sea_grass', 'moss', 'cobweb', 'webbing', 'lily', 'reed', 'barley', 'wild_', 'clover', 'dripleaf', 'azalea', 'roots', 'cactus', 'dead_bush', 'amethyst_cluster', 'amethyst_bud', 'pointed_dripstone', 'sculk_vein')


def classes(names):
    air = np.array([n in ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air') for n in names])
    fluid = np.array([n in ('minecraft:water', 'minecraft:lava', 'minecraft:bubble_column') for n in names])
    plant = np.array([any(q in n for q in PLANT) and n != 'minecraft:grass_block' for n in names])
    ground = np.array([bool(SOIL.search(n)) and not any(q in n for q in ('brick', 'polished', 'cobble', 'cut_')) for n in names]) & ~plant
    return air, fluid, plant, ground


def read_entities(d):
    out = []
    if not os.path.isdir(d): return out
    for f in sorted(os.listdir(d)):
        if f.endswith('.mca'):
            for ch in raw_chunks(os.path.join(d, f)): out += ch.get('Entities', [])
    return out


def unpack_pos(v):
    x = v >> 38; y = v & 0xFFF; z = (v >> 12) & 0x3FFFFFF
    return (x - (1 << 26) if x >= 1 << 25 else x, y - (1 << 12) if y >= 1 << 11 else y, z - (1 << 26) if z >= 1 << 25 else z)


def contraption_blocks(ct):
    pal = ct['Blocks']['Palette']
    return [(unpack_pos(b['Pos']), pal[b['State']]) for b in ct['Blocks']['BlockList']]


# ---------------------------------------------------------------- small helpers
def clusters(mask, x0, z0, diag=True):
    """connected groups of True cells of a [z, x] mask -> list of dicts (n, x range, z range), largest first"""
    seen = np.zeros(mask.shape, bool); out = []
    nb = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0) and (diag or a == 0 or b == 0)]
    for z, x in zip(*np.nonzero(mask)):
        if seen[z, x]: continue
        seen[z, x] = True; st = [(z, x)]; pts = []
        while st:
            q = st.pop(); pts.append(q)
            for a, b in nb:
                r = (q[0] + a, q[1] + b)
                if 0 <= r[0] < mask.shape[0] and 0 <= r[1] < mask.shape[1] and mask[r] and not seen[r]:
                    seen[r] = True; st.append(r)
        p = np.array(pts)
        out.append(dict(n=len(pts), x=[int(p[:, 1].min()) + x0, int(p[:, 1].max()) + x0], z=[int(p[:, 0].min()) + z0, int(p[:, 0].max()) + z0], cells=pts))
    out.sort(key=lambda c: -c['n'])
    return out


def near(mask, r):
    """True where any True cell of mask lies within r blocks in x and in z (square neighbourhood)"""
    c = np.cumsum(np.cumsum(np.pad(mask.astype(np.int32), ((r + 1, r), (r + 1, r))), 0), 1)
    n0, n1 = mask.shape
    return (c[2 * r + 1:2 * r + 1 + n0, 2 * r + 1:2 * r + 1 + n1] - c[:n0, 2 * r + 1:2 * r + 1 + n1] - c[2 * r + 1:2 * r + 1 + n0, :n1] + c[:n0, :n1]) > 0


def font(sz, bold=False):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''), '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'):
        try: return ImageFont.truetype(p, sz)
        except Exception: pass
    return ImageFont.load_default()


# ---------------------------------------------------------------- the analysis
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fresh', required=True); ap.add_argument('--pristine'); ap.add_argument('--plan'); ap.add_argument('--out', required=True)
    ap.add_argument('--note', default=''); ap.add_argument('--no-picture', action='store_true')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    x0, x1, z0, z1 = WIN; nz, nx = z1 - z0 + 1, x1 - x0 + 1
    W, names, have, miss = load_window(os.path.join(a.fresh, 'region'))
    P = None
    if a.pristine:
        P, names, phave, _ = load_window(a.pristine, names)
    air, fluid, plant, ground = classes(names); solid = ~(air | fluid | plant); ix = {n: i for i, n in enumerate(names)}
    B = lambda x, y, z: names[W[y - Y0, z - z0, x - x0]]
    # ground = highest natural block; top = highest block that is not air or a plant
    H = np.full((nz, nx), -999, np.int16)
    for yi in range(W.shape[0] - 1, -1, -1):
        m = ground[W[yi]] & (H == -999); H[m] = yi + Y0
    R = dict(window=dict(x=[x0, x1], z=[z0, z1], y=[Y0, Y1], chunks_missing_or_unfinished=len(miss)))

    # 1. signature: enclosed underground air columns (first air y, height)
    start = np.full((nz, nx), -1, np.int16); hist = collections.Counter()
    for yi in range(1, W.shape[0]):
        cur = W[yi]; ar = air[cur]
        beg = ar & (start < 0) & solid[W[yi - 1]]; start[beg] = yi
        end = (~ar) & (start >= 0)
        if end.any():
            ok = end & solid[cur] & (H >= yi + Y0) & have
            for s_, n in zip(*np.unique(start[ok], return_counts=True)): hist[(int(s_) + Y0, yi - int(s_))] += int(n)
            start[end] = -1
    top = hist.most_common(6); others = sorted(v for k, v in hist.items() if k[1] >= 4)
    R['signature'] = dict(what='enclosed underground air columns counted by (first air y, height); a bore is one sharp peak',
                          top=[dict(first_air_y=k[0], height=k[1], columns=v) for k, v in top],
                          median_of_all_classes_4_or_higher=int(np.median(others)) if others else 0)

    # 2. the bore band and the boxes
    band = air[W[BAND[0] - Y0:BAND[1] - Y0 + 1]]; cnt = band.sum(0)
    floor_ok = solid[W[FLOOR - Y0]]; roof_blk = solid[W[ROOF - Y0]]
    roofed = roof_blk & (H >= ROOF)                       # rock above the bore
    sky = (H < ROOF)                                      # no natural ground above y 78: open to the sky
    inbox = np.zeros((nz, nx), bool); seg_of = np.full((nz, nx), -1, np.int8)
    for si, s in enumerate(SEGMENTS):
        for (a0, a1, b0, b1) in s['boxes']:
            inbox[b0 - z0:b1 - z0 + 1, a0 - x0:a1 - x0 + 1] = True; seg_of[b0 - z0:b1 - z0 + 1, a0 - x0:a1 - x0 + 1] = si
    full = (cnt == 10) & floor_ok & roofed
    stray = clusters(full & ~inbox, x0, z0)
    R['bore_columns_outside_the_boxes'] = [dict(n=c['n'], x=c['x'], z=c['z']) for c in stray if c['n'] >= 6]
    dug = None
    if P is not None:
        dug = ground[P] & air[W] & phave[None] & have[None]
        dcol = dug.sum(0)
    odd = ~(air | fluid | plant | ground)                 # man-made-type blocks
    ents = read_entities(os.path.join(a.fresh, 'entities'))

    def box_stats(s):
        o = dict(id=s['id'], name=s['name'])
        m = np.zeros((nz, nx), bool)
        for (a0, a1, b0, b1) in s['boxes']: m[b0 - z0:b1 - z0 + 1, a0 - x0:a1 - x0 + 1] = True
        n = int(m.sum()); o['columns'] = n
        o['air_share_of_the_box'] = round(float(band[:, m].mean()), 4)
        if dug is not None:
            o['dug_blocks'] = int(dug[BAND[0] - Y0:BAND[1] - Y0 + 1][:, m].sum())
            o['already_open_before_boring'] = int((air[P[BAND[0] - Y0:BAND[1] - Y0 + 1]] & band)[:, m].sum())
        o['floor_block_y'] = FLOOR; o['walk_level_y'] = BAND[0]; o['roof_block_y'] = ROOF
        o['columns_with_rock_roof'] = int((m & roofed).sum()); o['columns_open_to_the_sky'] = int((m & sky).sum())
        o['columns_roof_open_into_a_cave'] = int((m & ~roof_blk & ~sky).sum())
        hole = m & ~floor_ok
        hl = []
        for c in clusters(hole, x0, z0):
            dep = []
            for z, x in c['cells']:
                col = solid[W[:FLOOR - Y0 + 1, z, x]][::-1]; dep.append(int(np.argmax(col)) if col.any() else 99)
            hl.append(dict(columns=c['n'], x=c['x'], z=c['z'], deepest_drop=max(dep)))
        o['floor_holes'] = hl; o['floor_hole_columns'] = int(hole.sum())
        cov = (H.astype(int) - BAND[1])[m & roofed]
        o['rock_cover_now'] = dict(min=int(cov.min()), max=int(cov.max())) if cov.size else None
        # what stands or lies inside (band + the floor row)
        sub = W[FLOOR - Y0:BAND[1] - Y0 + 1][:, m]; c = collections.Counter(names[i] for i in sub[odd[sub]].tolist())
        o['man_made_type_blocks_inside'] = dict(c.most_common())
        return o, m

    tunnels = []; masks = {}
    for s in SEGMENTS:
        o, m = box_stats(s); masks[s['id']] = m
        bx = s['boxes']; xa = min(b[0] for b in bx); xb = max(b[1] for b in bx); za = min(b[2] for b in bx); zb = max(b[3] for b in bx)
        if s['axis'] == 'z':
            cxm = (bx[0][0] + bx[0][1]) / 2
            o.update(direction='north-south', length=zb - za + 1, width=bx[0][1] - bx[0][0] + 1, height=BAND[1] - BAND[0] + 1,
                     north_end=dict(x=cxm, y=BAND[0], z=za), south_end=dict(x=(bx[-1][0] + bx[-1][1]) / 2, y=BAND[0], z=zb))
        else:
            o.update(direction='east-west', length=xb - xa + 1, width=zb - za + 1, height=BAND[1] - BAND[0] + 1,
                     west_end=dict(x=xa, y=BAND[0], z=(za + zb) / 2), east_end=dict(x=xb, y=BAND[0], z=(za + zb) / 2))
        o['boxes_x0_x1_z0_z1'] = [list(b) for b in bx]
        # clear driving width: widest run of columns per cross-section with a floor and VEHICLE height of air
        hv = VEHICLE['height']; clear = floor_ok & air[W[BAND[0] - Y0:BAND[0] - Y0 + hv]].all(0)
        wmin = None; where = None; narrow = []
        for (a0, a1, b0, b1) in bx:
            rng = range(b0, b1 + 1) if s['axis'] == 'z' else range(a0, a1 + 1)
            for t in rng:
                row = clear[t - z0, a0 - x0:a1 - x0 + 1] if s['axis'] == 'z' else clear[b0 - z0:b1 - z0 + 1, t - x0]
                best = run = 0
                for v in row:
                    run = run + 1 if v else 0; best = max(best, run)
                if wmin is None or best < wmin: wmin, where = best, t
                if best < VEHICLE['width']: narrow.append(t)
        o['clear_width_for_a_%d_high_vehicle' % hv] = dict(narrowest=int(wmin), at=int(where), sections_narrower_than_vehicle=narrow)
        tunnels.append(o)
    R['tunnels'] = tunnels
    allb = np.zeros((nz, nx), bool)
    for m in masks.values(): allb |= m

    # 3. everything dug, by connected piece (only with the pristine copy)
    if dug is not None:
        ys, zs, xs = np.nonzero(dug[:, :, :(-1162 - x0)])          # west of the slab edge
        pts = set(zip(ys.tolist(), zs.tolist(), xs.tolist())); seen = set(); comps = []
        nb = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if (i, j, k) != (0, 0, 0)]
        for p in pts:
            if p in seen: continue
            seen.add(p); st = [p]; comp = []
            while st:
                q = st.pop(); comp.append(q)
                for i, j, k in nb:
                    r = (q[0] + i, q[1] + j, q[2] + k)
                    if r in pts and r not in seen: seen.add(r); st.append(r)
            comps.append(np.array(comp))
        comps.sort(key=lambda c: -len(c))
        same = float((P == W)[:, phave & have].mean())
        R['pristine_difference'] = dict(
            what='chunks regenerated from the seed on a lab server; dug = natural ground there, plain air in the copy',
            area=dict(x=[int(np.nonzero(phave.any(0))[0].min()) + x0, int(np.nonzero(phave.any(0))[0].max()) + x0], z=[int(np.nonzero(phave.any(1))[0].min()) + z0, int(np.nonzero(phave.any(1))[0].max()) + z0], y=[Y0, Y1]),
            identical_share=round(same, 4), dug_blocks_west_of_x_minus_1162=len(pts),
            pieces=[dict(blocks=len(c), x=[int(c[:, 2].min()) + x0, int(c[:, 2].max()) + x0], y=[int(c[:, 0].min()) + Y0, int(c[:, 0].max()) + Y0], z=[int(c[:, 1].min()) + z0, int(c[:, 1].max()) + z0]) for c in comps if len(c) >= 6],
            pieces_under_6_blocks=sum(1 for c in comps if len(c) < 6))

    # 4. openings
    opens = []
    for c in clusters(allb & sky, x0, z0):
        if c['n'] < 4: continue
        opens.append(dict(kind='open to the sky (no rock above the bore)', columns=c['n'], x=c['x'], z=c['z']))
    R['open_to_the_sky'] = opens
    # the north end of T1: what stands north of the first bore row
    t1 = SEGMENTS[0]['boxes'][0]; zN = t1[2]
    bank = [int(H[zN - 1 - z0, x - x0]) for x in range(t1[0], t1[1] + 1)]
    R['north_end_of_T1'] = dict(first_bore_row_z=zN, ground_just_north_min=min(bank), ground_just_north_max=max(bank), floor_block_y=FLOOR,
                                columns_where_the_bank_is_level_with_the_floor=int(sum(1 for b in bank if b <= FLOOR)),
                                note='rock/earth bank north of the end wall; the bore is open to the sky above it on part of the width')
    t3 = SEGMENTS[2]['boxes'][0]
    rf = [float(roofed[t3[2] - z0:t3[3] - z0 + 1, x - x0].mean()) for x in range(t3[0], t3[1] + 1)]
    last_roofed = max((x for x, f in zip(range(t3[0], t3[1] + 1), rf) if f >= 0.5), default=None)
    west_face = [B(t3[0] - 1, y, z) for y in range(BAND[0], BAND[1] + 1) for z in range(t3[2], t3[3] + 1)]
    R['T3_ends'] = dict(west_face_x=t3[0] - 1, west_face_solid_share=round(sum(1 for n in west_face if solid[ix[n]]) / len(west_face), 3),
                        roof_over_at_least_half_the_width_up_to_x=last_roofed, east_mouth_x=t3[1])

    # 5. things inside and beside: markers and machines
    def find(name, ya=Y0, yb=Y1):
        i = ix.get(name)
        if i is None: return []
        y, z, x = np.nonzero(W[ya - Y0:yb - Y0 + 1] == i)
        return sorted(zip((x + x0).tolist(), (y + ya).tolist(), (z + z0).tolist()))
    R['markers'] = {n: find(n) for n in ('torchmaster:megatorch', 'minecraft:powered_rail', 'minecraft:redstone_torch', 'minecraft:rail')}
    R['markers']['minecraft:rail'] = len(R['markers']['minecraft:rail'])
    machines = []
    for e in ents:
        x, y, z = e['Pos']
        if not (x0 <= x <= x1 and z0 <= z <= z1): continue
        if e['id'] == 'minecraft:minecart':
            for p in e.get('Passengers', []):
                ct = p.get('Contraption')
                if not ct: continue
                bl = contraption_blocks(ct); c = collections.Counter(q['Name'] for _, q in bl)
                dr = [k for k, q in bl if q['Name'] == 'create:mechanical_drill']
                m = dict(kind='tunnel drill on a minecart (Create contraption)', pos=[round(v, 2) for v in e['Pos']], blocks=dict(c.most_common()),
                         assembled_at=list(ct.get('Anchor', ())), yaw=p.get('Yaw'), initial_orientation=p.get('InitialOrientation'),
                         stands_on=B(int(math.floor(x)), int(math.floor(y)), int(math.floor(z))))
                if dr:
                    d = np.array(dr); f = collections.Counter(q.get('Properties', {}).get('facing') for k, q in bl if q['Name'] == 'create:mechanical_drill')
                    m['drill_wall'] = dict(drills=len(dr), wide=int(d[:, 0].max() - d[:, 0].min() + 1), high=int(d[:, 1].max() - d[:, 1].min() + 1),
                                           offsets_x=[int(d[:, 0].min()), int(d[:, 0].max())], offsets_y=[int(d[:, 1].min()), int(d[:, 1].max())], offsets_z=[int(d[:, 2].min()), int(d[:, 2].max())],
                                           facing_when_assembled=dict(f))
                    a_ = np.array([k for k, _ in bl]); m['size_xyz'] = [int(a_[:, i].max() - a_[:, i].min() + 1) for i in range(3)]
                machines.append(m)
    bh = [e for e in ents if e['id'] == 'offroad:borehead_contraption_entity' and x0 <= e['Pos'][0] <= x1 and z0 <= e['Pos'][2] <= z1]
    walls = collections.defaultdict(list)
    for e in bh: walls[round(e['Pos'][0])].append(e)
    for k, es in sorted(walls.items()):
        offs = [b[0][1] for b in contraption_blocks(es[0]['Contraption'])]
        machines.append(dict(kind='loose borer heads (offroad:borehead_contraption_entity), parent vehicle not stored in this copy', count=len(es),
                             x=round(float(np.mean([e['Pos'][0] for e in es])), 1), z=[round(min(e['Pos'][2] for e in es), 1), round(max(e['Pos'][2] for e in es), 1)],
                             y_of_anchors=[round(min(e['Pos'][1] for e in es), 1), round(max(e['Pos'][1] for e in es), 1)],
                             lowest_wheel_y=round(min(e['Pos'][1] for e in es) + min(offs), 1), highest_wheel_y=round(max(e['Pos'][1] for e in es) + max(offs) + 1, 1),
                             wheels_face=collections.Counter(q.get('Properties', {}).get('facing') for _, q in contraption_blocks(es[0]['Contraption']) if 'wheel' in q['Name']).most_common(1)[0][0]))
    R['machines'] = machines
    R['glue_entities'] = [[round(v, 1) for v in e['Pos']] for e in ents if e['id'] == 'create:super_glue' and x0 <= e['Pos'][0] <= x1 and z0 <= e['Pos'][2] <= z1]
    # the yard: factory pad and the Humvee standing as blocks
    def bbox(pred, xa, xb, za, zb, ya, yb):
        sel = np.array([pred(n) for n in names]); y, z, x = np.nonzero(sel[W[ya - Y0:yb - Y0 + 1, za - z0:zb - z0 + 1, xa - x0:xb - x0 + 1]])
        return None if not len(x) else dict(x=[int(x.min()) + xa, int(x.max()) + xa], y=[int(y.min()) + ya, int(y.max()) + ya], z=[int(z.min()) + za, int(z.max()) + za], blocks=int(len(x)))
    R['yard'] = dict(factory_pad=bbox(lambda n: n == 'create:industrial_iron_block', -1200, -1160, 4840, 4880, 60, 80),
                     factory_all=bbox(lambda n: any(q in n for q in ('industrial_iron', 'fluid_tank', 'distillation', 'pumpjack', 'diesel', 'heavy_casing')), -1200, -1160, 4840, 4880, -64, 110),
                     humvee_as_blocks=bbox(lambda n: n.startswith('copycats:') or n in ('offroad:wheel_mount', 'simulated:physics_assembler') or n.startswith('createbigcannons:'), -1200, -1160, 4840, 4880, 60, 80),
                     terrace_with_machines=bbox(lambda n: n.startswith('mekanism') or n.startswith('refinedstorage'), -1200, -1175, 4810, 4832, 60, 100))

    # 6. clearance against the plan
    if a.plan:
        p = np.load(a.plan); PX0, PZ0 = -1232, 4570
        pe = np.zeros((nz, nx), bool); ph = H.astype(np.int32).copy(); prh = np.full((nz, nx), np.nan); pdr = np.full((nz, nx), 1e9); pin = np.zeros((nz, nx), bool)
        zs0 = max(z0, PZ0); zs1 = min(z1, PZ0 + p['edit'].shape[0] - 1); xs0 = max(x0, PX0); xs1 = min(x1, PX0 + p['edit'].shape[1] - 1)
        dst = (slice(zs0 - z0, zs1 - z0 + 1), slice(xs0 - x0, xs1 - x0 + 1)); src = (slice(zs0 - PZ0, zs1 - PZ0 + 1), slice(xs0 - PX0, xs1 - PX0 + 1))
        pe[dst] = p['edit'][src]; ph[dst] = np.where(p['edit'][src], p['H'][src], ph[dst]); prh[dst] = p['RH'][src]; pdr[dst] = p['dr'][src]; pin[dst] = True
        zone = allb & near(pe, 12)
        cl = dict(rule='cover = planned surface block y minus 78 (top of the tunnel air); flag when the surface comes within 4 blocks of the roof block y 79 (planned y <= 82), or when fill is planned on an open-sky part or in front of the mouth',
                  edit_mask_west_edge_x=int(np.nonzero(pe.any(0))[0].min()) + x0, per_tunnel=[], flags=[])
        for s in SEGMENTS:
            m = masks[s['id']]; under = m & pe; nr = m & zone
            d = dict(id=s['id'], columns_under_edit_columns=int(under.sum()), columns_within_12_of_an_edit_column=int(nr.sum()))
            if nr.any():
                d.update(roof_block_y=ROOF, ground_now=dict(min=int(H[nr].min()), max=int(H[nr].max())), planned_surface=dict(min=int(ph[nr].min()), max=int(ph[nr].max())),
                         cover_now_min=int((H[nr].astype(int) - BAND[1]).min()), cover_planned_min=int((ph[nr] - BAND[1]).min()))
            if under.any():
                u = under & roofed
                d['under_edit'] = dict(ground_now=dict(min=int(H[under].min()), max=int(H[under].max())), planned_surface=dict(min=int(ph[under].min()), max=int(ph[under].max())),
                                       biggest_cut=int((H[under].astype(int) - ph[under]).max()), biggest_fill=int((ph[under] - H[under].astype(int)).max()),
                                       cover_planned_min=int((ph[u] - BAND[1]).min()) if u.any() else None)
            cl['per_tunnel'].append(d)
        thin = allb & pe & (ph <= ROOF + 3)
        for c in clusters(thin, x0, z0):
            zz = [q[0] for q in c['cells']]; xx = [q[1] for q in c['cells']]
            cl['flags'].append(dict(kind='planned surface within 4 blocks of the tunnel roof (or below it)', columns=c['n'], x=c['x'], z=c['z'],
                                    planned_surface=[int(ph[zz, xx].min()), int(ph[zz, xx].max())], ground_now=[int(H[zz, xx].min()), int(H[zz, xx].max())]))
        fillsky = allb & sky & pe & (ph > H)
        for c in clusters(fillsky, x0, z0):
            cl['flags'].append(dict(kind='fill planned on an open-sky part of a tunnel', columns=c['n'], x=c['x'], z=c['z']))
        # the mouth and its apron: anything planned between the mouth and the mask edge
        mz = (t3[2], t3[3]); apron = np.zeros((nz, nx), bool); apron[mz[0] - z0:mz[1] - z0 + 1, t3[1] + 1 - x0:cl['edit_mask_west_edge_x'] + 12 - x0] = True
        ap_e = apron & pe
        cl['mouth_apron'] = dict(box=dict(x=[t3[1] + 1, cl['edit_mask_west_edge_x'] + 11], z=list(mz)), edit_columns_in_it=int(ap_e.sum()),
                                 planned_surface_in_those=[int(ph[ap_e].min()), int(ph[ap_e].max())] if ap_e.any() else None,
                                 ground_now_in_those=[int(H[ap_e].min()), int(H[ap_e].max())] if ap_e.any() else None,
                                 distance_mouth_to_mask_edge=cl['edit_mask_west_edge_x'] - t3[1])
        # the provisional road above the tunnels
        over = allb & (pdr <= 3.5)
        cl['road_over_tunnels'] = dict(columns=int(over.sum()))
        if over.any():
            zz, xx = np.nonzero(over)
            cl['road_over_tunnels'].update(x=[int(xx.min()) + x0, int(xx.max()) + x0], z=[int(zz.min()) + z0, int(zz.max()) + z0],
                                           road_surface_y=[float(np.nanmin(prh[over])), float(np.nanmax(prh[over]))], planned_surface=[int(ph[over].min()), int(ph[over].max())],
                                           least_rock_between_road_and_tunnel=int((ph[over] - BAND[1]).min()))
        R['clearance'] = cl
        # tie-in: straight line from the gate to the middle of the mouth
        gx, gy, gz = GATE; mx, mzc = t3[1], (t3[2] + t3[3]) // 2; prof = []
        n = int(max(abs(mx - gx), abs(mzc - gz)))
        for i in range(n + 1):
            x = round(gx + (mx - gx) * i / n); z = round(gz + (mzc - gz) * i / n)
            prof.append((x, z, int(H[z - z0, x - x0]), int(ph[z - z0, x - x0]), bool(pe[z - z0, x - x0])))
        R['tie_in'] = dict(
            vehicle=VEHICLE, gate=dict(x=gx, y=gy, z=gz),
            mouth=dict(x=mx, z=[t3[2], t3[3]], floor_block_y=FLOOR, drive_level_y=BAND[0], wide=t3[3] - t3[2] + 1, high=10,
                       leads=['west along T3 to a dead end at x %d' % t3[0], 'north through T1 and T2 (both open off the north side of T3 between x -1237 and x -1197) to z 4679 (T1) and z 4765 (T2)']),
            straight_line_gate_to_mouth=dict(blocks=n, ground_now=dict(min=min(q[2] for q in prof), max=max(q[2] for q in prof)), planned=dict(min=min(q[3] for q in prof), max=max(q[3] for q in prof)),
                                             profile_every_4=[dict(x=q[0], z=q[1], ground_now=q[2], planned=q[3], edit=q[4]) for q in prof[::4]]))
    # 7. freshness
    R['data'] = dict(note=a.note, fresh=os.path.abspath(a.fresh), pristine=os.path.abspath(a.pristine) if a.pristine else None, plan=os.path.abspath(a.plan) if a.plan else None)
    json.dump(R, open(os.path.join(a.out, 'tunnel_measurements.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in R.items() if k not in ('markers',)}, indent=1)[:200000])
    if not a.no_picture:
        picture(a, W, names, H, have, masks, allb, roofed, sky, R, (pe, ph, pdr) if a.plan else None)


# ---------------------------------------------------------------- the picture
def picture(a, W, names, H, have, masks, allb, roofed, sky, R, plan):
    x0, x1, z0, z1 = WIN
    air, fluid, plant, ground = classes(names)
    MX0, MX1, MZ0, MZ1 = -1330, -1121, 4655, 4894; S = 6
    L, TP = 78, 118; mw, mh = (MX1 - MX0 + 1) * S, (MZ1 - MZ0 + 1) * S
    PH = 300                                             # each profile panel
    im = Image.new('RGB', (L + mw + 24, TP + mh + 60 + 2 * (PH + 50) + 20), (255, 255, 255)); d = ImageDraw.Draw(im, 'RGBA')
    f10, f12, f13, f15, fb13, fb16, fb22 = font(11), font(12), font(13), font(15), font(13, True), font(16, True), font(24, True)
    sl = (slice(MZ0 - z0, MZ1 - z0 + 1), slice(MX0 - x0, MX1 - x0 + 1))
    h = H[sl].astype(float); sh = np.clip((h - 55) / 60, 0, 1)
    rgb = np.stack([118 + sh * 88, 150 + sh * 62, 104 + sh * 62], -1)
    gy, gx = np.gradient(h); rgb *= np.clip(1 - 0.07 * (gx + gy), 0.72, 1.22)[..., None]
    topw = np.zeros(h.shape, bool)
    Hs = H[sl]
    for dy in (1, 2):
        yy = np.clip(Hs.astype(int) + dy - Y0, 0, W.shape[0] - 1)
        topw |= fluid[W[yy, np.arange(MZ0 - z0, MZ1 - z0 + 1)[:, None], np.arange(MX0 - x0, MX1 - x0 + 1)[None, :]]]
    rgb[topw] = (120, 165, 215); rgb[~have[sl]] = (240, 240, 240)
    base = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((mw, mh), Image.NEAREST); im.paste(base, (L, TP))
    X = lambda x: L + (x - MX0) * S
    Z = lambda z: TP + (z - MZ0) * S

    def rect(xa, xb, za, zb, **k): d.rectangle([X(xa), Z(za), X(xb + 1) - 1, Z(zb + 1) - 1], **k)

    def label(x, z, text, fnt=f13, fill=(0, 0, 0), bg=(255, 255, 255, 215), anchor='la', pad=3, line=None):
        px, pz = (X(x), Z(z)) if not isinstance(x, tuple) else x
        bb = d.multiline_textbbox((px, pz), text, font=fnt, anchor=anchor, spacing=2)
        if line: d.line([line, ((bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2)], fill=(0, 0, 0, 255), width=1)
        d.rectangle([bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad], fill=bg, outline=(60, 60, 60, 255))
        d.multiline_text((px, pz), text, font=fnt, fill=fill, anchor=anchor, spacing=2)
    # edit mask
    if plan:
        pe, ph, pdr = plan; e = pe[sl]
        ov = Image.new('RGBA', (mw, mh), (0, 0, 0, 0)); o = np.zeros(e.shape + (4,), np.uint8); o[e] = (255, 255, 255, 46)
        ov = Image.fromarray(o, 'RGBA').resize((mw, mh), Image.NEAREST); im.paste(ov, (L, TP), ov)
        edge = e & ~(np.roll(e, 1, 0) & np.roll(e, -1, 0) & np.roll(e, 1, 1) & np.roll(e, -1, 1))
        for z, x in zip(*np.nonzero(edge)):
            d.rectangle([L + x * S + 1, TP + z * S + 1, L + x * S + S - 2, TP + z * S + S - 2], fill=(150, 0, 170, 255))
    # tunnels: rock-roofed part solid colour, open-to-sky part hatched lighter
    tm = allb[sl]; rf = roofed[sl]; sk = sky[sl]
    for z, x in zip(*np.nonzero(tm)):
        c = (255, 150, 0, 235) if not sk[z, x] else (255, 214, 120, 235)
        d.rectangle([L + x * S, TP + z * S, L + x * S + S - 1, TP + z * S + S - 1], fill=c)
    for s in SEGMENTS:
        for (a0, a1, b0, b1) in s['boxes']: rect(a0, a1, b0, b1, outline=(120, 40, 0, 255), width=2)
    # the 1-block wall between the lanes
    d.line([X(-1217) + S // 2, Z(4781), X(-1217) + S // 2, Z(4850)], fill=(90, 30, 0, 255), width=2)
    # road
    pts = [(X(x) + S // 2, Z(z) + S // 2) for x, z in ROAD]
    d.line(pts, fill=(255, 255, 255, 235), width=7 * S // 2, joint='curve'); d.line(pts, fill=(60, 60, 60, 255), width=2)
    # outlines
    y_ = R['yard']
    def box(b, col, w=2):
        if b: rect(b['x'][0], b['x'][1], b['z'][0], b['z'][1], outline=col, width=w)
    rect(*HILLTOP, outline=(0, 70, 200, 255), width=3)
    box(y_['factory_all'], (40, 40, 40, 255), 3); box(y_['humvee_as_blocks'], (200, 0, 0, 255), 3); box(y_['terrace_with_machines'], (0, 110, 110, 255), 2)
    for m in R['machines']:
        if m['kind'].startswith('loose'):
            d.line([X(m['x']), Z(m['z'][0] - 1), X(m['x']), Z(m['z'][1] + 2)], fill=(200, 0, 160, 255), width=4)
        else:
            px, pz = X(m['pos'][0]), Z(m['pos'][2]); d.rectangle([px - 7, pz - 7, px + 7, pz + 7], fill=(255, 255, 0, 255), outline=(0, 0, 0, 255), width=2)
    for (x, y, z) in R['markers']['torchmaster:megatorch']:
        if MX0 <= x <= MX1 and MZ0 <= z <= MZ1: d.ellipse([X(x) - 4, Z(z) - 4, X(x) + S + 4, Z(z) + S + 4], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=2)
    for (x, y, z) in R['markers']['minecraft:powered_rail']:
        if y == BAND[0]: d.rectangle([X(x), Z(z), X(x) + S - 1, Z(z) + S - 1], fill=(200, 0, 0, 255))
    gx_, gy_, gz_ = GATE; d.polygon([(X(gx_) - 9, Z(gz_) + 3), (X(gx_) + 9, Z(gz_) + 3), (X(gx_), Z(gz_) - 14)], fill=(0, 160, 0, 255), outline=(0, 0, 0, 255))
    # ticks
    for x in range(MX0 - MX0 % 10, MX1 + 1, 10):
        if x < MX0: continue
        d.line([X(x), TP - (8 if x % 50 == 0 else 4), X(x), TP], fill=(0, 0, 0, 255)); d.line([X(x), TP + mh, X(x), TP + mh + (8 if x % 50 == 0 else 4)], fill=(0, 0, 0, 255))
        if x % 50 == 0:
            d.text((X(x), TP - 10), f'x {x}', font=f12, fill=(0, 0, 0), anchor='mb'); d.text((X(x), TP + mh + 10), f'x {x}', font=f12, fill=(0, 0, 0), anchor='mt')
            d.line([X(x), TP, X(x), TP + mh], fill=(0, 0, 0, 26))
    for z in range(MZ0 - MZ0 % 10 + 10, MZ1 + 1, 10):
        d.line([L - (8 if z % 50 == 0 else 4), Z(z), L, Z(z)], fill=(0, 0, 0, 255))
        if z % 50 == 0:
            d.text((L - 11, Z(z)), f'z {z}', font=f12, fill=(0, 0, 0), anchor='rm'); d.line([L, Z(z), L + mw, Z(z)], fill=(0, 0, 0, 26))
    d.rectangle([L, TP, L + mw, TP + mh], outline=(0, 0, 0, 255))
    # title
    d.text((L, 12), 'Tunnels beside the airbase site', font=fb22, fill=(0, 0, 0))
    d.text((L, 44), 'Three connected bored tunnels, each 20 blocks wide and 10 high. Floor block y 68 (you walk at y 69), rock roof from y 79 up.', font=f15, fill=(0, 0, 0))
    d.text((L, 66), 'North is up. ' + (a.note or ''), font=f13, fill=(70, 70, 70))
    # north arrow + scale
    ax, az = L + mw - 60, TP + 34
    d.polygon([(ax, az - 22), (ax - 9, az + 6), (ax, az), (ax + 9, az + 6)], fill=(0, 0, 0, 255)); d.text((ax, az + 12), 'N', font=fb16, fill=(0, 0, 0), anchor='mt')
    d.rectangle([L + mw - 190, TP + mh - 30, L + mw - 190 + 20 * S, TP + mh - 24], fill=(0, 0, 0, 255)); d.text((L + mw - 190 + 10 * S, TP + mh - 34), '20 blocks', font=f12, fill=(0, 0, 0), anchor='mb')
    # labels
    t = {o['id']: o for o in R['tunnels']}
    label(-1226.5, 4722, 'TUNNEL 1\nnorth-south\n171 long', fb13, anchor='mm')
    label(-1206.5, 4812, 'TUNNEL 2\nnorth-south\n85 long', fb13, anchor='mm')
    label(-1262, 4859.5, 'TUNNEL 3   east-west, 106 long', fb13, anchor='mm')
    label(-1300, 4882, 'Dead end at x -1302\n(solid rock beyond)', f12, line=(X(-1302), Z(4860)))
    label(-1213, 4660, 'North end of tunnel 1 (z 4679):\nopen to the sky, but a bank\nup to 8 blocks high closes it.\nNo way out at floor level.', f12, line=(X(-1221), Z(4680)))
    label(-1198, 4884, 'MOUTH of the tunnels (x -1197, z 4850 to 4869):\nlevel with the yard, 20 wide. The only way in.', fb13, line=(X(-1197), Z(4862)))
    label(-1160, 4874, 'Pumpjack, tanks and engines\non an iron pad (top y 68)', f12, line=(X(-1172), Z(4868)))
    label(-1166, 4850, 'Humvee', f12, fill=(170, 0, 0), line=(X(-1174), Z(4855)))
    label(-1178, 4800, 'Tunnel drill, parked on a\nminecart (20 x 10 wall of\n200 drills)', f12, line=(X(-1185.5), Z(4817.4)))
    label(-1180, 4828, 'Terrace with machines', f12, fill=(0, 90, 90), line=(X(-1188), Z(4824)))
    label(-1326, 4800, 'Hilltop building (blue box).\nTunnel 1 passes about 30\nblocks below its east edge;\nno shaft links them.', f12, line=(X(-1257), Z(4803)))
    label(-1262, 4738, 'Megatorch', f12, line=(X(-1236), Z(4738)))
    label(-1262, 4842, 'Megatorch', f12, line=(X(-1234), Z(4857)))
    label(-1276, 4683, 'Powered rails (start rails\nof the drill cart)', f12, line=(X(-1226), Z(4683)))
    label(-1180, 4762, 'Powered rails', f12, line=(X(-1206), Z(4768)))
    label(-1150, 4882, 'Loose borer heads (2 walls,\n48 heads each, y 70 to 102)', f12, fill=(150, 0, 120), line=(X(-1159.2), Z(4868)))
    label(-1130, 4830, 'Airbase gate', f12, fill=(0, 110, 0), anchor='ra', line=(X(GATE[0]), Z(GATE[2])))
    label(-1150, 4790, 'Planned road\n(provisional)', f12, anchor='la', line=(X(-1157), Z(4795)))
    # legend
    lx, lz = L + 14, TP + mh - 196
    d.rectangle([lx - 8, lz - 8, lx + 372, lz + 188], fill=(255, 255, 255, 235), outline=(0, 0, 0, 255))
    items = [((255, 150, 0), 'Tunnel under rock (floor y 68, roof y 79)'), ((255, 214, 120), 'Tunnel open to the sky (no roof left)'),
             ((150, 0, 170), 'Edge of the area the terrain work may change'), ((255, 255, 255), 'Planned road, 7 wide (white band)'),
             ((0, 70, 200), 'Hilltop building'), ((40, 40, 40), 'Pumpjack / factory pad'), ((200, 0, 0), 'Humvee; red squares = powered rails'),
             ((200, 0, 160), 'Loose borer heads'), ((255, 255, 0), 'Tunnel drill (parked)')]
    for i, (c, tx) in enumerate(items):
        d.rectangle([lx, lz + i * 20, lx + 22, lz + i * 20 + 13], fill=c + (255,), outline=(0, 0, 0, 255)); d.text((lx + 32, lz + i * 20 - 1), tx, font=f12, fill=(0, 0, 0))

    # side profiles: real blocks along a line; sky, rock, tunnel
    def profile(top, title, axis, fixed, lo, hi, ya=52, yb=116, marks=()):
        n = hi - lo + 1; sx = min(6, (mw) // n); sy = PH // (yb - ya + 1)
        if axis == 'x': col = W[ya - Y0:yb - Y0 + 1, fixed - z0, lo - x0:hi - x0 + 1]; hh = H[fixed - z0, lo - x0:hi - x0 + 1]; tb = allb[fixed - z0, lo - x0:hi - x0 + 1]
        else: col = W[ya - Y0:yb - Y0 + 1, lo - z0:hi - z0 + 1, fixed - x0]; hh = H[lo - z0:hi - z0 + 1, fixed - x0]; tb = allb[lo - z0:hi - z0 + 1, fixed - x0]
        yy = np.arange(ya, yb + 1)[:, None]; ar = air[col] | plant[col]
        img = np.zeros(col.shape + (3,), np.uint8); img[:] = (140, 120, 100)
        img[ar & (yy > hh[None, :])] = (214, 232, 250); img[ar & (yy <= hh[None, :])] = (70, 60, 55)
        img[fluid[col]] = (120, 165, 215)
        bandm = (yy >= BAND[0]) & (yy <= BAND[1]) & tb[None, :] & ar; img[bandm] = (255, 170, 30)
        other = ~(air | fluid | plant | ground)[col]; img[other] = (40, 40, 40)
        pim = Image.fromarray(img[::-1]).resize((n * sx, (yb - ya + 1) * sy), Image.NEAREST); im.paste(pim, (L, top))
        PX = lambda v: L + (v - lo) * sx
        PY = lambda y: top + (yb - y) * sy + sy
        d.rectangle([L, top, L + n * sx, top + (yb - ya + 1) * sy], outline=(0, 0, 0, 255))
        d.text((L, top - 22), title, font=fb13, fill=(0, 0, 0))
        for y in range(60, yb + 1, 10):
            d.line([L - 5, PY(y), L, PY(y)], fill=(0, 0, 0, 255)); d.text((L - 8, PY(y)), f'y {y}', font=f10, fill=(0, 0, 0), anchor='rm'); d.line([L, PY(y), L + n * sx, PY(y)], fill=(0, 0, 0, 22))
        for v in range(lo - lo % 50 + 50, hi + 1, 50):
            d.line([PX(v), top + (yb - ya + 1) * sy, PX(v), top + (yb - ya + 1) * sy + 6], fill=(0, 0, 0, 255)); d.text((PX(v), top + (yb - ya + 1) * sy + 8), f'{axis} {v}', font=f10, fill=(0, 0, 0), anchor='mt')
        if plan:
            pe, ph, pdr = plan
            if axis == 'x': e = pe[fixed - z0, lo - x0:hi - x0 + 1]; pv = ph[fixed - z0, lo - x0:hi - x0 + 1]
            else: e = pe[lo - z0:hi - z0 + 1, fixed - x0]; pv = ph[lo - z0:hi - z0 + 1, fixed - x0]
            for i in range(n):
                if e[i]: d.line([PX(lo + i), PY(int(pv[i])) - sy, PX(lo + i + 1), PY(int(pv[i])) - sy], fill=(220, 0, 0, 255), width=3)
        for v, y, tx, dx, dy in marks:
            lb = (PX(v) + dx, PY(y) + dy); bb = d.multiline_textbbox(lb, tx, font=f12, spacing=2)
            d.line([(PX(v), PY(y)), ((bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2)], fill=(0, 0, 0, 255))
            d.rectangle([bb[0] - 3, bb[1] - 3, bb[2] + 3, bb[3] + 3], fill=(255, 255, 255, 225), outline=(60, 60, 60, 255)); d.multiline_text(lb, tx, font=f12, fill=(0, 0, 0), spacing=2)
        return top + (yb - ya + 1) * sy
    t1 = TP + mh + 60
    b1 = profile(t1, 'Side view along tunnel 3, looking north (cut at z 4860). Orange = tunnel, brown = ground, red line = planned new surface', 'x', 4860, -1330, -1121,
                 marks=[(-1302, 74, 'dead end', -70, -70), (-1205, 80, 'mouth: roof ends,\nopen to the sky', -150, -110), (-1180, 70, 'iron pad + Humvee', -20, -90), (-1133, 70, 'airbase side', -90, -60), (-1262, 74, 'tunnel 3: floor y 68, roof y 79', -60, 60)])
    profile(b1 + 62, 'Side view along tunnel 1, looking west (cut at x -1226). The hilltop is 20 to 30 blocks above the tunnel roof', 'z', -1226, 4655, 4894,
            marks=[(4679, 79, 'north end: open to the sky,\nbank in front', -40, -100), (4784, 74, 'the drill cart was put\ntogether here (z 4784)', -40, 55), (4860, 74, 'crosses tunnel 3', -30, 55), (4760, 105, 'hill surface', 20, -40)])
    im.save(os.path.join(a.out, 'tunnels.png'))
    print('picture', im.size)


if __name__ == '__main__':
    main()
