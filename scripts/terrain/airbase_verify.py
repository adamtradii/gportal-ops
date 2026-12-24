#!/usr/bin/env python3
"""Independent check of an airbase terrain datapack run.

  python3 airbase_verify.py --before <regiondir> --after <world dir> --plan <plan2.npz> --pack <zip> --out <dir> [--route json]

Prints one line per check (PASS / FAIL / NOT CHECKED), writes report.json, report.md and PNG maps to --out.
Exit code 0 only if every check passed.
"""
import argparse, collections, gzip, json, os, re, struct, sys, time, zipfile, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np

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
    out['states'] = states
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
    # megatorches present before (anywhere in this chunk)
    mt = []
    if b:
        for y, bs in secs[0].items():
            if any(p['Name'] == 'torchmaster:megatorch' for p in bs['palette']):
                A = ids(bs); tid = [i for i, n in enumerate(states) if n.startswith('torchmaster:megatorch')]
                for j in np.nonzero(np.isin(A, tid))[0]:
                    after = None
                    if y in secs[1]:
                        after = states[ids(secs[1][y])[j]]
                    mt.append((int(cx * 16 + (j & 15)), int(y * 16 + (j >> 8)), int(cz * 16 + ((j >> 4) & 15)), after))
    out['mt'] = mt
    return out

def read_entities(d):
    ents = {}; seen = set()
    if not d or not os.path.isdir(d): return None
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
                if c or int.from_bytes(f.read(4), 'big'): seen.add((rx * 32 + i % 32, rz * 32 + i // 32))
                if not c: continue
                for e in c.get('Entities', []):
                    u = tuple(int(v) for v in e.get('UUID', [])) or (e['id'],) + tuple(e['Pos'])
                    ents[u] = (e['id'], tuple(float(v) for v in e['Pos']), (e.get('Item') or {}).get('id'))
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
    'biomesoplenty:barley', 'biomesoplenty:toadstool', 'garnished:vermilion_kelp', 'garnished:vermilion_kelp_plant', 'garnished:voltaic_sea_grass'}
ROADIDS = {'minecraft:polished_deepslate', 'minecraft:yellow_concrete'}
SLAB = 'minecraft:polished_deepslate_slab'
def is_ore(n): return n.endswith('_ore')
def is_log(n): return n.endswith(('_log', '_wood')) and 'stripped' not in n
def is_leaf(n): return n.endswith('_leaves')
def is_veg(n): return n in PLANT or is_log(n) or is_leaf(n) or n.endswith('_sapling')
def is_ground(n): return n in GROUND or is_ore(n)
def is_natural(n): return is_ground(n) or n in FLUIDAIR or is_veg(n)
WET = names_re('water bubble_column kelp kelp_plant seagrass tall_seagrass')
AIRS = names_re('air cave_air void_air')

# ---------------------------------------------------------------- helpers
def clusters(x, y, z, extra=None, cell=8, top=12):
    """boxes of 8-block connected cells; extra = array of label ids -> names"""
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

# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    for a in ('before', 'after', 'plan', 'pack', 'out'): ap.add_argument('--' + a, required=True)
    ap.add_argument('--route'); ap.add_argument('--jobs', type=int, default=min(6, os.cpu_count() or 4))
    args = ap.parse_args(); t0 = time.time()
    os.makedirs(args.out, exist_ok=True)
    areg = os.path.join(args.after, 'region')

    # pack
    z = zipfile.ZipFile(args.pack)
    cmds = []
    for nm in z.namelist():
        if nm.endswith('.mcfunction'): cmds += z.read(nm).decode().splitlines()
    tag = lambda n: {v['id'] if isinstance(v, dict) else v for v in json.loads(z.read('data/terra/tags/block/%s.json' % n))['values']}
    junk = tag('junk')
    place = [c.split() for c in cmds if c.startswith('place template ')]
    sets = {}
    for c in cmds:
        if c.startswith('setblock '):
            p = c.split(); sets[(int(p[1]), int(p[2]), int(p[3]))] = p[4].split('[')[0]
    torches = [k for k, v in sets.items() if v == 'torchmaster:megatorch']
    walls = [k for k, v in sets.items() if v == 'minecraft:polished_deepslate_wall']
    lanterns = [k for k, v in sets.items() if v == 'minecraft:lantern']

    # plan
    P = np.load(args.plan)
    edit, H, F, dr, RH, box = (P[k] for k in ('edit', 'H', 'F', 'dr', 'RH', 'box'))
    NZ, NX = H.shape; GX, GZ = -1232, 4570

    # world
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
    D = [[], [], [], [], []]; be = [{}, {}]; mtb = []; orphan = set(); lost = []; new = 0; unfull = set(); chunk_be_missing = 0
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
    L_ground, L_veg, L_air, L_wet, L_nat = lut(is_ground), lut(is_veg), lut(lambda n: n in AIRS), lut(lambda n: n in WET), lut(is_natural)
    L_road, L_slab, L_leaf, L_log = lut(lambda n: n in ROADIDS), lut(lambda n: n == SLAB), lut(is_leaf), lut(is_log)
    L_water = lut(lambda n: n == 'minecraft:water')

    res = []          # (id, status, line, detail)
    def check(cid, ok, line, **detail):
        st = 'NOT CHECKED' if ok is None else ('PASS' if ok else 'FAIL')
        res.append({'id': cid, 'status': st, 'line': line, **detail})
        print('%-4s %-11s %s' % (cid, st, line), flush=True)

    # plan window slice (grid -> dense)
    gz, gx = GZ - WZ0, GX - WX0
    Bg = B[:, gz:gz + NZ, gx:gx + NX]; Ag = A[:, gz:gz + NZ, gx:gx + NX]
    hv = have[0, gz:gz + NZ, gx:gx + NX] & have[1, gz:gz + NZ, gx:gx + NX]
    nochunk = int((edit & ~hv).sum())
    NY = Ag.shape[0]
    Y = np.arange(YMIN, YMIN + NY, dtype=np.int16)
    def topmost(W, lt, ymax=None):
        out = np.full(W.shape[1:], YMIN - 1, np.int16); left = np.ones(W.shape[1:], bool)
        for k in range(W.shape[0] - 1 if ymax is None else ymax - YMIN, -1, -1):
            hit = left & lt[W[k]]
            out[hit] = k + YMIN; left &= ~hit
            if not left.any(): break
        return out
    def at(W, yy):  # state at per-column y
        return np.take_along_axis(W, np.clip(yy - YMIN, 0, NY - 1).astype(np.int64)[None], 0)[0]
    Z, X = np.mgrid[GZ:GZ + NZ, GX:GX + NX]

    def png(name, red, note=None):
        from PIL import Image
        g = np.clip((H - 40) * 3, 0, 255).astype(np.uint8)
        im = np.stack([g, g, g], 2)
        im[~edit] = im[~edit] // 3
        im[F] = (im[F] * 0.6 + np.array([0, 0, 90])).astype(np.uint8)
        im[dr <= 3.6] = [90, 70, 20]
        if note is not None: im[note] = [255, 200, 0]
        im[red] = [255, 0, 0]
        Image.fromarray(im).resize((NX * 2, NZ * 2), Image.NEAREST).save(os.path.join(args.out, name))

    # ------------------------------------------------ V1 template
    tmpl_mask = np.zeros(A.shape, bool)
    if len(place) != 1 and len({tuple(p) for p in place}) != 1:
        check('V1', None, 'expected one place template command, found %d' % len(place))
    else:
        p = place[0]; XE, PY, ZN = int(p[3]), int(p[4]), int(p[5]); rot = p[6] if len(p) > 6 else 'none'
        ns, nm = p[2].split(':')
        T = nbt(gzip.decompress(z.read('data/%s/structure/%s.nbt' % (ns, nm))))
        if rot != 'clockwise_90':
            check('V1', None, 'rotation %s not supported' % rot)
        else:
            tb = np.array([[*b['pos'], b['state']] for b in T['blocks']], np.int32)
            sx, sy, sz, st = tb.T
            wx, wy, wz = XE - sz, PY + sy, ZN + sx
            tp = T['palette']
            pn = np.array([q['Name'] for q in tp], object)
            keep = ~np.isin(pn[st], ['minecraft:structure_void', 'minecraft:jigsaw'])
            over = np.array([(int(a), int(b), int(c)) in sets for a, b, c in zip(wx, wy, wz)])
            inw = (wx >= WX0) & (wx <= WX1) & (wz >= WZ0) & (wz <= WZ1) & (wy <= WY1)
            m = keep & ~over & inw
            wx, wy, wz, st = wx[m], wy[m], wz[m], st[m]
            tmpl_mask[wy - YMIN, wz - WZ0, wx - WX0] = True
            got = A[wy - YMIN, wz - WZ0, wx - WX0]
            want = np.array([bix.get(q['Name'], -1) for q in tp], np.int32)[st]
            gb = s2b[got]; bad = gb != want
            decayed = bad & (pn[st] == 'minecraft:grass_block') & (bases_a[gb] == 'minecraft:dirt')
            bad &= ~decayed
            mism = collections.Counter(zip(pn[st][bad].tolist(), bases_a[gb[bad]].tolist()))
            first = [{'pos': [int(wx[i]), int(wy[i]), int(wz[i])], 'want': str(pn[st[i]]), 'got': states[got[i]]} for i in np.nonzero(bad)[0][:25]]
            # directional properties under clockwise_90
            R = {'north': 'east', 'east': 'south', 'south': 'west', 'west': 'north'}
            dbad = collections.Counter(); cbad = 0; dn = 0; dfirst = []
            cache = {}
            for i in np.nonzero(~bad & ~decayed)[0]:
                k = (int(st[i]), int(got[i]))
                if k not in cache:
                    pr = tp[k[0]].get('Properties') or {}
                    m_ = re.match(r'[^\[]+(?:\[(.*)\])?$', states[k[1]])
                    g = dict(q.split('=') for q in m_[1].split(',')) if m_[1] else {}
                    wrong = []; checked = False; conn = False
                    for key in ('facing', 'axis', 'half', 'part', 'hinge', 'type'):
                        if key not in pr: continue
                        v = pr[key]
                        if key == 'facing': v = R.get(v, v)
                        if key == 'axis': v = {'x': 'z', 'z': 'x'}.get(v, v)
                        checked = True
                        if g.get(key) != v: wrong.append('%s want %s got %s' % (key, v, g.get(key)))
                    for d0, d1 in R.items():
                        if d0 in pr and g.get(d1) != pr[d0]: conn = True
                    cache[k] = (checked, wrong, conn)
                checked, wrong, conn = cache[k]
                dn += checked; cbad += conn
                if wrong:
                    dbad[(str(pn[k[0]]), wrong[0])] += 1
                    if len(dfirst) < 10: dfirst.append([int(wx[i]), int(wy[i]), int(wz[i])])
            nout = int((keep & ~over & ~inw).sum())
            check('V1', not bad.any() and not dbad and not nout,
                  'template: %d/%d ids match, %d wrong (+%d grass->dirt tolerated); directional %d checked, %d wrong; %d overwritten by setblock, %d outside window; fence/bar/wall connection diffs %d (info)'
                  % (len(st) - bad.sum() - decayed.sum(), len(st), bad.sum(), decayed.sum(), dn, sum(dbad.values()), int(over.sum()), nout, cbad),
                  mismatches=[{'want': a, 'got': b, 'n': n} for (a, b), n in mism.most_common(20)], first=first,
                  direction_wrong=[{'block': a, 'what': b, 'n': n} for (a, b), n in dbad.most_common(15)], direction_first=dfirst)

    # ------------------------------------------------ V2 megatorches
    def sa(p): return states[A[p[1] - YMIN, p[2] - WZ0, p[0] - WX0]].split('[')[0]
    miss = [(list(p), sa(p)) for p in torches if sa(p) != 'torchmaster:megatorch']
    gone = [(m[:3], m[3]) for m in mtb if not (m[3] or '').startswith('torchmaster:megatorch')]
    check('V2', bool(torches) and not miss and not gone, 'megatorches: %d/%d new ones in place; %d existed before, %d of them gone'
          % (len(torches) - len(miss), len(torches), len(mtb), len(gone)), missing_new=miss, lost_old=gone)

    # ------------------------------------------------ entities
    eb, _ = read_entities(os.path.join(os.path.dirname(os.path.abspath(args.before)), 'entities')) or (None, set())
    ea, ea_seen = read_entities(os.path.join(args.after, 'entities')) or (None, set())
    near = dist(edit, 8) <= 8
    def gnear(pos):
        i, j = int(np.floor(pos[2])) - GZ, int(np.floor(pos[0])) - GX
        return 0 <= i < NZ and 0 <= j < NX and near[i, j]

    # ------------------------------------------------ surfaces
    L_surf = L_ground
    Sa = topmost(Ag, L_surf)
    Sf = topmost(Ag, L_surf, 68)
    Sa = np.where(F, Sf, Sa)
    rd = (dr <= 3.6) & ~F
    # road columns: road block counts as the surface
    Sr = topmost(Ag, L_surf | L_road)
    Sa = np.where(rd, Sr, Sa)
    N0 = topmost(Bg, L_ground)

    # ------------------------------------------------ V3 hollows
    hollow_l = L_air | L_wet
    lo = np.minimum(N0, Sa).astype(int); hi = Sa.astype(int)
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
    falling = [(e[1]) for e in (ea or {}).values() if e[0] == 'minecraft:falling_block']
    items = [e for u, e in (ea or {}).items() if e[0] == 'minecraft:item' and gnear(e[1]) and u not in (eb or {})]
    ic = collections.Counter(e[2] for e in items)
    ok = len(hx) == 0 and not falling and not items
    if ea is None or nochunk: ok = False if len(hx) or falling or items else None
    check('V3', ok, 'hollows: %d columns / %d cells (%d water, %d air) between new surface and old ground; %d falling_block entities; %d new item entities near mask %s%s'
          % (int((hcol > 0).sum()), len(hx), int(hw.sum()), int((~hw).sum()), len(falling), len(items), dict(ic.most_common(8)),
             '' if ea is not None else ' (no entities dir)') + ('; %d edit columns lack a chunk' % nochunk if nochunk else ''),
          boxes=clusters(hx, hy, hz, lab), falling=[[round(v, 1) for v in p] for p in falling[:30]],
          item_boxes=clusters(*(np.array([int(np.floor(e[1][i])) for e in items], int) for i in range(3)), np.array([str(e[2]) for e in items], object)))
    png('v3_hollows.png', hcol > 0)

    # ------------------------------------------------ V4 surface vs plan
    exp = H.astype(int)
    col = edit & hv
    diff = np.where(col, Sa.astype(int) - exp, 0)
    bad = col & (diff != 0)
    hist = collections.Counter(np.clip(diff[col], -10, 10).tolist())
    HH = np.where(F, 69, H).astype(int)
    steps = int(((np.abs(np.diff(HH, axis=0)) > 3) & edit[1:] & edit[:-1]).sum() + ((np.abs(np.diff(HH, axis=1)) > 3) & edit[:, 1:] & edit[:, :-1]).sum())
    zi, xi = np.nonzero(bad)
    lab = np.where(diff[zi, xi] > 0, 'higher', 'lower').astype(object)
    check('V4', not bad.any() and not nochunk, 'surface: %d/%d edit columns at planned H (%.3f%%); %d higher, %d lower; histogram (actual-plan, clipped +-10) %s; info: %d planned neighbour steps >3 blocks'
          % (col.sum() - bad.sum(), col.sum(), 100 * (1 - bad.sum() / max(1, col.sum())), int((diff > 0).sum()), int((diff < 0).sum()),
             {k: v for k, v in sorted(hist.items()) if k}, steps),
          boxes=clusters(xi + GX, Sa[zi, xi].astype(int), zi + GZ, lab))
    png('v4_surface.png', bad)

    # ------------------------------------------------ V5 protection
    gi, gj = zz - GZ, x - GX
    ingrid = (gi >= 0) & (gi < NZ) & (gj >= 0) & (gj < NX)
    inm = np.zeros(len(x), bool); inm[ingrid] = edit[gi[ingrid], gj[ingrid]]
    ba, bb = s2b[da], s2b[db]
    Lb = lambda pred: np.array([bool(pred(n)) for n in bases])
    b_air, b_wet, b_leaf, b_log, b_plant = Lb(lambda n: n in AIRS), Lb(lambda n: n in WET), Lb(is_leaf), Lb(is_log), Lb(lambda n: n in PLANT)
    b_gd = Lb(lambda n: n in ('minecraft:grass_block', 'minecraft:dirt'))
    b_fluid = Lb(lambda n: n in FLUIDAIR)
    out = ~inm
    cat = np.zeros(len(x), np.int8)           # 0 unexplained
    def setc(m, c): cat[m & out & (cat == 0)] = c
    CATS = ['unexplained', 'state only (same id)', 'rim of copied regions', 'leaf decay', 'grass/dirt', 'fluids', 'plant growth/loss', 'new tree from pack next to mask', 'chunk not fully generated before']
    setc(ba == bb, 1)
    x0, x1 = min(r[0] for r in regs) * 512, max(r[0] for r in regs) * 512 + 511
    z0, z1 = min(r[1] for r in regs) * 512, max(r[1] for r in regs) * 512 + 511
    setc((x < x0 + 48) | (x > x1 - 48) | (zz < z0 + 48) | (zz > z1 - 48), 2)
    setc(b_leaf[ba] & (b_air[bb] | b_wet[bb]), 3)
    setc(b_gd[ba] & b_gd[bb], 4)
    setc((b_fluid[ba] & b_fluid[bb]), 5)
    setc((b_plant[ba] | b_air[ba] | b_wet[ba]) & (b_plant[bb] | b_wet[bb]) | (b_plant[ba] & b_air[bb]), 6)
    close = np.zeros(len(x), bool); close[ingrid] = (dist(edit, 8) <= 8)[gi[ingrid], gj[ingrid]]
    setc(close & (b_air[ba] | b_plant[ba] | b_leaf[ba]) & (b_leaf[bb] | b_log[bb]), 7)
    if unfull:
        uk = np.array(sorted((a << 32) + (b & 0xffffffff) for a, b in unfull), np.int64)
        setc(np.isin(((x // 16).astype(np.int64) << 32) + ((zz // 16).astype(np.int64) & 0xffffffff), uk), 8)
    lab = np.array(['%s -> %s' % (bases[a], bases[b]) for a, b in zip(ba[out & (cat == 0)].tolist(), bb[out & (cat == 0)].tolist())], object)
    un = out & (cat == 0)
    pairs = collections.Counter(lab.tolist())
    noise = {CATS[c]: int((out & (cat == c)).sum()) for c in range(1, len(CATS))}
    noise_detail = {}
    for c in range(1, len(CATS)):
        m = out & (cat == c)
        if m.any():
            u, n = np.unique(np.stack([ba[m], bb[m]], 1), axis=0, return_counts=True)
            noise_detail[CATS[c]] = {'top': {'%s -> %s' % (bases[a], bases[b]): int(k) for (a, b), k in sorted(zip(u.tolist(), n.tolist()), key=lambda q: -q[1])[:12]},
                                     'boxes': clusters(x[m], y[m], zz[m], top=6)}
    check('V5a', not un.any() and not lost, 'outside mask: %d unexplained changed blocks; noise %s; %d chunks lost, %d new chunks'
          % (un.sum(), {k: v for k, v in noise.items() if v}, len(lost), new),
          pairs=dict(pairs.most_common(30)), boxes=clusters(x[un], y[un], zz[un], lab, top=15), noise=noise_detail, lost_chunks=lost[:50])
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
        Image.fromarray(im).save(os.path.join(args.out, 'v5a_outside.png'))
    except Exception as e: print('png failed', e)

    # V5b inside mask, non-natural before
    b_nat = Lb(is_natural)
    b_junk = Lb(lambda n: n in junk)
    ch = inm & (ba != bb) & ~b_nat[ba]
    bad = ch & ~b_junk[ba]; jk = ch & b_junk[ba]
    inbox = np.zeros(len(x), bool); inbox[ingrid] = box[gi[ingrid], gj[ingrid]]
    lab = bases_a[ba[bad]]
    cnt = lambda m: dict(collections.Counter(bases_a[ba[m]].tolist()).most_common(40))
    check('V5b', not bad.any(), 'inside mask: %d non-natural non-junk blocks changed %s; %d junk-tag blocks changed (%d of them west of the slab, outside box)'
          % (bad.sum(), dict(collections.Counter(lab.tolist()).most_common(6)), jk.sum(), int((jk & ~inbox).sum())),
          ids=cnt(bad), boxes=clusters(x[bad], y[bad], zz[bad], lab, top=20), junk_removed=cnt(jk),
          junk_boxes=clusters(x[jk], y[jk], zz[jk], bases_a[ba[jk]], top=20),
          junk_outside_box=cnt(jk & ~inbox), junk_outside_box_boxes=clusters(x[jk & ~inbox], y[jk & ~inbox], zz[jk & ~inbox], bases_a[ba[jk & ~inbox]]))
    png('v5b_built.png', _colmap(bad, gi, gj, NZ, NX), _colmap(jk, gi, gj, NZ, NX))

    # V5c block entities and entities
    def inmask(p):
        i, j = p[2] - GZ, p[0] - GX
        return 0 <= i < NZ and 0 <= j < NX and bool(edit[i, j])
    lost_out = []; lost_in = []
    nout = 0
    for p, i in be[0].items():
        nout += not inmask(p)
        if be[1].get(p) != i: (lost_in if inmask(p) else lost_out).append([i, list(p)])
    nat_be = {'minecraft:beehive'}
    conv = lambda p, i: (i, be[1].get(p)) in (('minecraft:chest', 'lootr:lootr_chest'), ('minecraft:barrel', 'lootr:lootr_barrel'), ('minecraft:trapped_chest', 'lootr:lootr_trapped_chest'))
    norph = sum(1 for q in lost_out + lost_in if tuple(q[1]) in orphan)
    lost_out = [q for q in lost_out if tuple(q[1]) not in orphan and not conv(tuple(q[1]), q[0])]
    lost_in = [q for q in lost_in if tuple(q[1]) not in orphan and not conv(tuple(q[1]), q[0])]
    check('V5c', not lost_out and not [q for q in lost_in if q[0] not in nat_be],
          'block entities: %d before (%d outside mask); %d lost/changed outside, %d removed inside mask %s; ignored: %d orphan records on air in BEFORE, %d chests converted by Lootr'
          % (len(be[0]), nout, len(lost_out), len(lost_in), dict(collections.Counter(q[0] for q in lost_in).most_common(8)), norph, int(lootr.sum())),
          lost_outside=lost_out[:100], removed_inside=lost_in[:200])

    # V5d placed-type entities (vehicles, contraptions, frames, glue ...)
    keepable = re.compile(r'item_frame|painting|armor_stand|minecart|boat|contraption|glue|display|leash|villager|cannon')
    if eb is None or ea is None:
        check('V5d', None, 'entities: no entities directory next to --before or in --after')
    else:
        old = [(u, e) for u, e in eb.items() if keepable.search(e[0]) and len(u) == 4]
        cof = lambda e: (int(e[1][0] // 16), int(e[1][2] // 16))
        absent = [e for u, e in old if u not in ea and cof(e) not in ea_seen]
        elost = [[e[0], [round(v, 1) for v in e[1]]] for u, e in old if u not in ea and cof(e) in ea_seen]
        check('V5d', False if elost else (None if absent else True),
              'entities: %d placed-type before; %d gone from chunks the lab saved; %d in chunks with no entity record at all in AFTER (lab world did not start with them, cannot be compared) %s'
              % (len(old), len(elost), len(absent), dict(collections.Counter(e[0] for e in absent).most_common(6))),
              entities_lost=elost[:100], not_comparable_boxes=clusters(*(np.array([int(np.floor(e[1][i])) for e in absent], int) for i in range(3)), np.array([e[0] for e in absent], object)))

    # ------------------------------------------------ V6 road
    rdc = rd & hv
    fl = np.floor(RH).astype(int); half = np.abs(RH - fl - .5) < .1
    top = topmost(Ag, L_road | L_slab | L_ground)
    tid = at(Ag, top)
    surf = np.where(L_slab[tid], top + .5, top + 1.)
    want_top = np.where(half, fl + 1, fl)
    okfull = L_road[at(Ag, fl)] & (~half | L_slab[at(Ag, fl + 1)])
    gap = rdc & ~(okfull & (top == want_top))
    notedit = int((rd & ~edit).sum())
    cen = (dr < .75) & ~F & hv
    over = np.zeros((NZ, NX), int)
    for d in (1, 2, 3):
        t_ = at(Ag, top + d); over += rdc & ~L_air[t_]
    def steps_(m, di, dj):
        a = (slice(max(0, di), NZ + min(0, di)), slice(max(0, dj), NX + min(0, dj)))
        b = (slice(max(0, -di), NZ + min(0, -di)), slice(max(0, -dj), NX + min(0, -dj)))
        k = m[a] & m[b] & (np.abs(surf[a] - surf[b]) > .5)
        zi, xi = np.nonzero(k)
        return [(int(xi_ + GX + max(0, dj)), int(z_ + GZ + max(0, di)), float(abs(surf[a][z_, xi_] - surf[b][z_, xi_]))) for z_, xi_ in zip(zi, xi)]
    cstep = steps_(cen, 0, 1) + steps_(cen, 1, 0) + steps_(cen, 1, 1) + steps_(cen, 1, -1)
    wstep = steps_(rdc, 0, 1) + steps_(rdc, 1, 0)
    # length: geodesic over centre cells from the gate end
    import heapq
    cells = {(int(i), int(j)) for i, j in zip(*np.nonzero((dr < .75) & ~F))}
    start = max(cells, key=lambda c: c[1]) if cells else None
    dd = {}
    pq = [(0., start)] if start else []
    while pq:
        d, c = heapq.heappop(pq)
        if c in dd: continue
        dd[c] = d
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                q = (c[0] + a, c[1] + b)
                if (a or b) and q in cells and q not in dd: heapq.heappush(pq, (d + (1.414 if a and b else 1), q))
    length = max(dd.values()) if dd else 0
    far = max(dd, key=dd.get) if dd else None
    climb = float(surf[far] - surf[start]) if dd else 0
    steep = 0; sbox = None
    cl = list(dd)
    if cl:
        ci = np.array(cl); cs_ = surf[ci[:, 0], ci[:, 1]]; cd = np.array([dd[c] for c in cl])
        for k in range(len(cl)):
            w = (np.abs(cd - cd[k]) <= 8)
            v = float(np.max(np.abs(cs_[w] - cs_[k])))
            if v > steep: steep = v; sbox = [int(ci[k, 1] + GX), int(ci[k, 0] + GZ)]
    # gate
    gate = []
    gtop = top
    for wz in range(4838, 4849):
        for wx in (-1133, -1132):
            i, j = wz - GZ, wx - GX
            t = int(topmost(Ag[:, i:i + 1, j:j + 1], L_road | L_slab | L_ground, 71)[0, 0])
            n = states[Ag[t - YMIN, i, j]].split('[')[0]
            above = [states[Ag[t + d - YMIN, i, j]].split('[')[0] for d in (1, 2, 3)]
            if t != 69 or n == SLAB or any(q != 'minecraft:air' for q in above): gate.append([wx, t, wz, n, above])
    # lamps
    lbad = []
    for p in lanterns:
        lx, ly, lz = p
        col_ = [states[A[ly - d - YMIN, lz - WZ0, lx - WX0]].split('[')[0] for d in range(4)]
        if not (col_[0] == 'minecraft:lantern' and col_[1] == col_[2] == 'minecraft:polished_deepslate_wall' and is_ground(col_[3])):
            lbad.append([list(p), col_])
    zi, xi = np.nonzero(gap)
    ids_ = np.array([states[v].split('[')[0] for v in tid[zi, xi]], object)
    used = collections.Counter(base[v] for v in tid[rdc].tolist())
    ok = bool(cells) and not gap.any() and not notedit and not cstep and not gate and not lbad and not over.any()
    check('V6', ok, 'road: %d/%d columns wrong (%d road columns not editable); centre steps >0.5: %d (full width 4-neigh: %d); %d blocked cells within 3 above; length ~%.0f, climb %.1f, steepest 8-block window %.1f at %s; gate bad cells %d/22; lamps %d/%d good'
          % (gap.sum(), rdc.sum(), notedit, len(cstep), len(wstep), over.sum(), length, climb, steep, sbox, len(gate), len(lanterns) - len(lbad), len(lanterns)),
          surface_ids=dict(used.most_common(8)), wrong_boxes=clusters(xi + GX, top[zi, xi].astype(int), zi + GZ, ids_),
          centre_steps=cstep[:30], gate=gate, lamps_bad=lbad)
    png('v6_road.png', gap | ((over > 0) & rdc))

    # ------------------------------------------------ V7 water
    w_hi = []; a_w = []
    ka = 62 - YMIN
    wet_after = L_wet[Ag[ka + 1:]] & edit[None]
    k_, zi, xi = np.nonzero(wet_after)
    whx, why, whz = xi + GX, k_ + 63, zi + GZ
    AWa = A[:, gz - 1:gz + NZ + 1, gx:gx + NX]   # window has margin in z
    pads = ((0, 0), (1, 1), (1, 1))
    lo_k, hi_k = 30 - YMIN, ka
    def beside(Wfull):
        sl = Wfull[lo_k:hi_k + 2, gz - 1:gz + NZ + 1]
        cols = np.arange(gx - 1, gx + NX + 1)
        sl = sl[:, :, np.clip(cols, 0, Wfull.shape[2] - 1)]
        w = L_water[sl]
        nb = w[:-1, 1:-1, :-2] | w[:-1, 1:-1, 2:] | w[:-1, :-2, 1:-1] | w[:-1, 2:, 1:-1] | w[1:, 1:-1, 1:-1]
        return L_air[sl[:-1, 1:-1, 1:-1]] & nb
    bad_a = beside(A) & edit[None] & ~(beside(B) & (Ag[lo_k:hi_k + 1] == Bg[lo_k:hi_k + 1]))
    k_, zi, xi = np.nonzero(bad_a)
    ax, ay, az = xi + GX, k_ + 30, zi + GZ
    check('V7', len(whx) == 0 and len(ax) == 0, 'water: %d water/aquatic cells above y62 in edit columns; %d new air cells y30..62 directly beside/under water in mask'
          % (len(whx), len(ax)), high_water_boxes=clusters(whx, why, whz), air_beside_water_boxes=clusters(ax, ay, az))
    m7 = np.zeros((NZ, NX), bool); m7[az - GZ, ax - GX] = True; m7[whz - GZ, whx - GX] = True
    png('v7_water.png', m7)

    # ------------------------------------------------ V8 vegetation
    Dg = dist(F, 8)
    near5 = Dg <= 5
    newveg = np.zeros(len(x), bool)
    b_veg = Lb(is_veg)
    newveg = b_veg[bb] & (ba != bb) & ingrid
    newveg[newveg] = ~tmpl_mask[y[newveg] - YMIN, zz[newveg] - WZ0, x[newveg] - WX0]
    inb = newveg.copy(); inb[inb] = box[gi[inb], gj[inb]]
    nlog, nleaf, npl = int((inb & b_log[bb]).sum()), int((inb & b_leaf[bb]).sum()), int((inb & ~b_log[bb] & ~b_leaf[bb]).sum())
    on = newveg.copy(); on[on] = near5[gi[on], gj[on]]
    onr = newveg.copy(); onr[onr] = (dr[gi[onr], gj[onr]] <= 3.6)
    covered = [[list(p), states[A[p[1] + 1 - YMIN, p[2] - WZ0, p[0] - WX0]]] for p in torches if not L_air[A[p[1] + 1 - YMIN, p[2] - WZ0, p[0] - WX0]]]
    feats = sum(c.startswith('place feature') for c in cmds)
    check('V8', not on.any() and not onr.any() and not covered and (nlog > 0 or not feats),
          'vegetation in box: %d logs, %d leaves, %d plants new (%d place-feature commands); %d within 5 of footprint; %d on road; %d megatorches covered'
          % (nlog, nleaf, npl, feats, on.sum(), onr.sum(), len(covered)),
          near_footprint=clusters(x[on], y[on], zz[on], bases_a[bb[on]]), on_road=clusters(x[onr], y[onr], zz[onr], bases_a[bb[onr]]), covered=covered)

    if args.route: check('ROUTE', None, '--route given but route comparison is not implemented')

    seen = sorted(set(bases_a[ba].tolist()) | set(base))
    natural = {'ground': sorted(n for n in seen if is_ground(n)), 'vegetation': sorted(n for n in seen if is_veg(n)), 'fluid_air': sorted(FLUIDAIR)}
    print('\nTreated as natural (ids present in this world):')
    for k, v in natural.items(): print('  %s: %s' % (k, ' '.join(v)))
    print('  also any *_ore, *_log/*_wood (not stripped), *_leaves, *_sapling')
    notes = ['not checked: Sable/physics sublevels, biomes (fillbiome), block states outside the template other than id, chunks outside the copied regions',
             'item entities despawn after 5 minutes, so zero items is weak evidence',
             'logs and leaves count as natural: a player-built log or leaf wall would not be flagged by V5b']
    rep = {'args': vars(args), 'seconds': round(time.time() - t0), 'checks': res, 'natural': natural, 'notes': notes}
    json.dump(rep, open(os.path.join(args.out, 'report.json'), 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    with open(os.path.join(args.out, 'report.md'), 'w') as f:
        f.write('# airbase verify\n\n| check | result | numbers |\n|---|---|---|\n')
        for r in res: f.write('| %s | %s | %s |\n' % (r['id'], r['status'], r['line'].replace('|', '/')))
        for r in res:
            det = {k: v for k, v in r.items() if k not in ('id', 'status', 'line') and v}
            if not det: continue
            f.write('\n## %s (%s)\n' % (r['id'], r['status']))
            for k, v in det.items():
                if k.endswith('boxes') or k in ('near_footprint', 'on_road'):
                    f.write('\n%s:\n' % k); f.writelines('- %s\n' % boxstr(b) for b in v)
                else: f.write('\n%s: `%s`\n' % (k, json.dumps(v, default=str)[:1500]))
        f.write('\n## Notes\n' + ''.join('- %s\n' % n for n in notes))
        f.write('\n## Treated as natural\n' + ''.join('- %s: %s\n' % (k, ' '.join(v)) for k, v in natural.items()))
    print('%s  (%d s; report in %s)' % ('ALL PASS' if all(r['status'] == 'PASS' for r in res) else 'NOT ALL PASSED', time.time() - t0, args.out))
    sys.exit(0 if all(r['status'] == 'PASS' for r in res) else 1)

def _colmap(mask, gi, gj, NZ, NX):
    m = np.zeros((NZ, NX), bool); m[gi[mask], gj[mask]] = True
    return m

if __name__ == '__main__':
    main()
