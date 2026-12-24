#!/usr/bin/env python3
"""Site audit: what is built/placed/parked in and near the terrain work area, and what changed between two world copies. Read-only."""
import sys, os, re, zlib, gzip, json, argparse, collections, glob
import warnings
from concurrent.futures import ProcessPoolExecutor
import numpy as np

# ---------------- NBT ----------------
import struct
def nbt(b):
    p = 0
    def u(f, n):
        nonlocal p
        v = struct.unpack_from(f, b, p)[0]; p += n; return v
    def raw(n):
        nonlocal p
        v = b[p:p+n]; p += n; return v
    def s(): return raw(u('>H', 2)).decode('utf8', 'replace')
    def t(k):
        if k == 1: return u('>b', 1)
        if k == 2: return u('>h', 2)
        if k == 3: return u('>i', 4)
        if k == 4: return u('>q', 8)
        if k == 5: return u('>f', 4)
        if k == 6: return u('>d', 8)
        if k == 7: return raw(u('>i', 4))
        if k == 8: return s()
        if k == 9:
            e = u('>b', 1); n = u('>i', 4); return [t(e) for _ in range(n)]
        if k == 10:
            o = {}
            while True:
                e = u('>b', 1)
                if e == 0: return o
                nm = s(); o[nm] = t(e)
        if k == 11:
            n = u('>i', 4); return np.frombuffer(raw(4*n), '>i4')
        if k == 12:
            n = u('>i', 4); return np.frombuffer(raw(8*n), '>u8')
        raise ValueError('bad tag %d' % k)
    k = u('>b', 1); s(); return t(k)

def chunk_nbt(regiondir, cx, cz):
    path = f'{regiondir}/r.{cx>>5}.{cz>>5}.mca'
    if not os.path.exists(path): return None
    with open(path, 'rb') as f:
        f.seek(4*((cx & 31) + (cz & 31)*32)); o = int.from_bytes(f.read(3), 'big')*4096
        if not o: return None
        f.seek(o); n = int.from_bytes(f.read(4), 'big'); c = f.read(1)[0]
        if c & 128:
            with open(f'{regiondir}/c.{cx}.{cz}.mcc', 'rb') as g: data = g.read()
            c &= 127
        else: data = f.read(n-1)
    if c == 2: data = zlib.decompress(data)
    elif c == 1: data = gzip.decompress(data)
    elif c != 3: raise ValueError(f'unsupported compression {c} in {path} chunk {cx},{cz}')
    return nbt(data)

def unpack(bs):
    pal = bs['palette']; da = bs.get('data')
    if da is None or len(pal) == 1: return np.zeros(4096, np.uint16)
    bits = max(4, (len(pal)-1).bit_length()); per = 64//bits
    w = np.asarray(da).astype(np.uint64)
    sh = (np.arange(per, dtype=np.uint64)*np.uint64(bits))
    return ((w[:, None] >> sh) & np.uint64((1 << bits)-1)).reshape(-1)[:4096].astype(np.uint16)

def one(a):
    d, cx, cz = a
    ch = chunk_nbt(d, cx, cz)
    if ch is None: return cx, cz, None
    out = []
    for s in ch.get('sections', []):
        bs = s.get('block_states')
        if bs: out.append((s['Y'], [p['Name'] for p in bs['palette']], unpack(bs).reshape(16, 16, 16)))
    bes = []
    for e in ch.get('block_entities', []):
        items = []
        for k in ('Items', 'items'):
            v = e.get(k)
            if isinstance(v, list): items += [i.get('id') for i in v if isinstance(i, dict)]
        bes.append((e['id'], e['x'], e['y'], e['z'], 'LootTable' in e, len(items)))
    return cx, cz, (out, bes, ch.get('Status'))

# ---------------- window ----------------
X0, X1, Z0, Z1 = -1440, -929, 4512, 5119
Y0, Y1 = -64, 191
NX, NZ, NY = X1-X0+1, Z1-Z0+1, Y1-Y0+1
names = ['minecraft:air']; ix = {'minecraft:air': 0}
def nid(n):
    if n not in ix: ix[n] = len(names); names.append(n)
    return ix[n]

def load(d, pool):
    W = np.zeros((NY, NZ, NX), np.uint16); have = np.zeros((NZ, NX), bool); BE = []
    jobs = [(d, cx, cz) for cx in range(X0 >> 4, (X1 >> 4)+1) for cz in range(Z0 >> 4, (Z1 >> 4)+1)]
    for cx, cz, r in pool.map(one, jobs, chunksize=8):
        if r is None or r[2] not in (None, 'minecraft:full', 'full'): continue
        out, bes, _ = r; BE += bes
        x = cx*16-X0; z = cz*16-Z0; have[z:z+16, x:x+16] = True
        for Y, pal, ids in out:
            if not Y0 <= Y*16 <= Y1: continue
            m = np.array([nid(n) for n in pal], np.uint16)
            W[Y*16-Y0:Y*16-Y0+16, z:z+16, x:x+16] = m[ids]
    return W, have, BE

# ---------------- classification ----------------
NS = ('minecraft', 'biomesoplenty', 'garnished')
WORLDGEN_IDS = {'create:asurine', 'create:limestone', 'create:scoria', 'create:veridium', 'create:crimsite', 'create:ochrum',
    'create_new_age:magnetite_block', 'mekanism:block_salt', 'tfmg:galena', 'tfmg:fireclay', 'tfmg:lignite', 'tfmg:bauxite',
    'tfmg:fossilstone', 'tfmg:oil_deposit', 'tfmg:crude_oil', 'ad_astra:oil', 'cgs:guano_block', 'ars_nouveau:sourceberry_bush',
    'minecraft:raw_iron_block', 'minecraft:raw_copper_block', 'minecraft:moss_carpet'}
BUILT_WORDS = ('concrete', 'planks', '_slab', '_stairs', 'brick', 'glass', 'chest', 'barrel', 'furnace', 'rail', 'cobblestone',
    'polished', 'smooth_s', 'torch', 'lantern', 'iron_block', 'fence', 'cut_sand', 'wool', 'ladder', 'crafting', '_bed', 'door',
    'campfire', 'smoker', '_table', 'dispenser', 'dropper', 'lever', 'redstone_lamp', 'tnt', 'hopper', 'piston', '_sign',
    'banner', 'carpet', 'candle', 'potted', 'scaffolding', 'minecraft:chain', 'iron_bars', '_wall', 'glazed', 'terracotta',
    'stripped', 'carved', 'jack_o', 'note_block', 'spawner', 'farmland', 'dirt_path', 'beetroots', 'lightning', 'mud', 'cobbled')

def is_natural(n):
    if n in WORLDGEN_IDS or n.endswith('_ore') or n.startswith('farmersdelight:wild_'): return True
    if n.split(':')[0] not in NS: return False
    return not any(q in n for q in BUILT_WORDS)

AIRS = ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air')
PLANTISH = ('leaves', 'leaf_pile', 'grass', 'fern', 'sprout', 'toadstool', 'mushroom', 'kelp', 'seagrass', 'sea_grass', 'vine', 'lichen',
    'bush', 'flower', 'poppy', 'dandelion', 'allium', 'tulip', 'daisy', 'lily', 'cornflower', 'barley', 'reed', 'sugar_cane', 'snow', 'roots', 'moss_carpet')

def is_soft(n):   # air, fluid, plant: changes among these are noise
    s = n.split(':')[1]
    return n in AIRS or s in ('water', 'lava', 'bubble_column') or (s != 'grass_block' and any(q in s for q in PLANTISH))

# ---------------- clustering ----------------
def cluster(ys, zs, xs, g=3):
    """26-connected clusters of points on a g-block grid; returns list of index arrays."""
    cells = collections.defaultdict(list)
    for i, k in enumerate(zip((ys // g).tolist(), (zs // g).tolist(), (xs // g).tolist())): cells[k].append(i)
    seen = set(); out = []
    for k in cells:
        if k in seen: continue
        st = [k]; seen.add(k); mem = []
        while st:
            a = st.pop(); mem += cells[a]
            for d0 in (-1, 0, 1):
                for d1 in (-1, 0, 1):
                    for d2 in (-1, 0, 1):
                        b = (a[0]+d0, a[1]+d1, a[2]+d2)
                        if b in cells and b not in seen: seen.add(b); st.append(b)
        out.append(np.array(mem))
    return sorted(out, key=len, reverse=True)

def bbox(x, y, z): return dict(x0=int(x.min()), y0=int(y.min()), z0=int(z.min()), x1=int(x.max()), y1=int(y.max()), z1=int(z.max()))
def bstr(b): return f"x {b['x0']}..{b['x1']} y {b['y0']}..{b['y1']} z {b['z0']}..{b['z1']}"
def idstr(c, n=6): return ', '.join(f"{k.replace('minecraft:','')} {v}" for k, v in c.most_common(n))

def dilate(m, r):
    for ax in (0, 1):
        c = np.cumsum(np.pad(m, [(r+1, r) if a == ax else (0, 0) for a in (0, 1)]).astype(np.int32), axis=ax)
        n = c.shape[ax]
        hi = c.take(range(2*r+1, n), axis=ax); lo = c.take(range(0, n-2*r-1), axis=ax)
        m = (hi - lo) > 0
    return m

# ---------------- entities / sable ----------------
def load_entities(d):
    out = []
    if not d or not os.path.isdir(d): return out
    for cx in range((X0 >> 4) - 2, (X1 >> 4) + 3):
        for cz in range((Z0 >> 4) - 2, (Z1 >> 4) + 3):
            t = chunk_nbt(d, cx, cz)
            if not t: continue
            st = list(t.get('Entities', []))
            while st:
                e = st.pop(); st += e.get('Passengers', []) or []
                if 'Pos' in e: out.append(e)
    return out

def load_sublevels(d):
    out = []
    for f in sorted(glob.glob(f'{d}/**/*.slvls', recursive=True)) if d and os.path.isdir(d) else []:
        b = open(f, 'rb').read()
        for m in re.finditer(b'\x1f\x8b\x08', b):
            try: t = nbt(zlib.decompressobj(31).decompress(b[m.start():]))
            except Exception as ex: print('warning: unreadable record in', f, repr(ex)[:80]); continue
            if 'plot' not in t: continue
            cnt = collections.Counter(); bec = collections.Counter()
            for c in t['plot'].get('chunks', {}).values():
                for s in c.get('sections', {}).values():
                    bs = s.get('block_states') or s
                    if 'palette' not in bs: continue
                    ids = unpack(bs); pc = np.bincount(ids, minlength=len(bs['palette']))
                    for i, p in enumerate(bs['palette']):
                        if p['Name'] not in AIRS and pc[i]: cnt[p['Name']] += int(pc[i])
                for be in c.get('block_entities', []): bec[be.get('id')] += 1
            out.append(dict(file=os.path.basename(f), pos=t.get('pose', {}).get('position'), bounds=t.get('world_bounds'), blocks=cnt, bes=bec))
    return out

MOBLIKE_KEYS = ('Health',)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--old', required=True); ap.add_argument('--new', required=True)
    ap.add_argument('--entities'); ap.add_argument('--sable'); ap.add_argument('--mask', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with ProcessPoolExecutor(min(4, os.cpu_count() or 2)) as pool:
        Wo, haveo, BEo = load(a.old, pool)
        Wn, haven, BEn = load(a.new, pool)
    if not haven.any(): sys.exit('no chunks read from --new')
    nat = np.array([is_natural(n) for n in names]); soft = np.array([is_soft(n) for n in names])
    airm = np.array([n in AIRS for n in names])

    d = np.load(a.mask)
    EDIT = np.zeros((NZ, NX), bool); FOOT = np.zeros((NZ, NX), bool)
    mh, mw = d['edit'].shape
    MX0, MZ0 = -1232, 4570      # origin of the plan grid
    oz, ox = MZ0-Z0, MX0-X0
    EDIT[oz:oz+mh, ox:ox+mw] = d['edit']; FOOT[oz:oz+mh, ox:ox+mw] = d['F']
    NEAR = dilate(EDIT, 24)
    ents = load_entities(a.entities)
    subs = load_sublevels(a.sable)

    lootframes = [e['Pos'] for e in ents if e['id'].startswith('lootr:')]
    both = haveo & haven
    diff = (Wo != Wn) & both[None, :, :]

    # ---- built clusters in the newest copy ----
    built = ~nat[Wn] & ~airm[Wn]
    ys, zs, xs = np.nonzero(built)
    vals = Wn[ys, zs, xs]; chg = diff[ys, zs, xs]
    bepos = {}
    for b in BEn: bepos[(b[1], b[2], b[3])] = b
    clusters = []
    for c in cluster(ys, zs, xs):
        x = xs[c]+X0; y = ys[c]+Y0; z = zs[c]+Z0
        cnt = collections.Counter({names[i]: int(v) for i, v in zip(*np.unique(vals[c], return_counts=True))})
        bx = bbox(x, y, z)
        bes = collections.Counter(); loot = False
        for p in zip(x.tolist(), y.tolist(), z.tolist()):
            b = bepos.get(p)
            if b: bes[b[0]] += 1; loot = loot or b[4] or b[0].startswith('lootr:')
        nchg = int(chg[c].sum())
        ids = set(cnt)
        why = None
        if any(i.startswith('lootr:') for i in ids) or loot: why = 'has lootr / loot-table containers (generated structure)'
        elif 'minecraft:spawner' in ids: why = 'mob spawner (generated dungeon)'
        elif any(i.startswith('molten_vents:') for i in ids): why = 'molten vent'
        elif any('mossy_' in i for i in ids) or cnt.get('minecraft:cobweb'): why = 'mossy blocks / cobwebs (generated ruin)'
        elif 'minecraft:campfire' in ids and any(i.endswith('_bed') for i in ids) and bx['y1'] < 45: why = 'underground camp (campfire + bed)'
        elif ids <= {'minecraft:carved_pumpkin', 'minecraft:jack_o_lantern'}: why = 'scattered pumpkins (world decoration)'
        elif any(bx['x0']-6 <= p[0] <= bx['x1']+6 and bx['z0']-6 <= p[2] <= bx['z1']+6 and bx['y0']-4 <= p[1] <= bx['y1']+4 for p in lootframes):
            why = 'lootr item frames in it (generated structure)'
        elif bx['y1'] < 40 and all(i.startswith('minecraft:') and any(w in i for w in ('planks', 'fence', 'rail', 'torch', 'cobble', '_wall', 'chain')) for i in ids):
            why = 'deep planks/fence/cobble only (mineshaft-like)'
        if nchg > max(3, len(c)//50): why = None     # touched since the old copy: never call it world-generated
        zi = z-Z0; xi = x-X0
        clusters.append(dict(box=bx, n=len(c), changed=nchg, ids=cnt, bes=bes, worldgen=why,
                             in_mask=int((EDIT[zi, xi] & (y >= 40) & (y <= 140)).sum()), near=bool(NEAR[zi, xi].any())))

    def near_mask(x, z):
        xi, zi = int(np.floor(x))-X0, int(np.floor(z))-Z0
        if not (0 <= xi < NX and 0 <= zi < NZ): return None
        return 'inside' if EDIT[zi, xi] else 'within24' if NEAR[zi, xi] else None

    def whats(cl):
        t = cl['ids']
        if any(k.startswith('create:industrial_iron') for k in t): return 'factory / pumpjack machine (Create, TFMG, diesel)'
        if 'offroad:wheel_mount' in t: return 'Humvee built as blocks (wheel mounts, seats, autocannon)'
        if any(k.startswith('mekanism') for k in t): return 'Mekanism power / storage / machine setup'
        if 'torchmaster:megatorch' in t: return 'megatorch'
        return 'placed blocks: ' + idstr(t, 3)

    # ---- entities near the mask ----
    egroups = collections.defaultdict(list)
    for e in ents:
        w = near_mask(e['Pos'][0], e['Pos'][2])
        if w: egroups[(e['id'], w)].append(e)

    THINGS = ('contraption', 'glue', 'item_frame', 'armor_stand', 'minecart', 'boat', 'painting', 'diagram', 'fish_mount', 'package', 'cart')
    protected = []
    def prot(bx, what, kind, ev): protected.append(dict(**bx, what=what, kind=kind, evidence=ev))

    for cl in clusters:
        if cl['worldgen'] or not cl['near']: continue
        t = cl['ids']
        techy = any(k.split(':')[0] not in NS and k not in WORLDGEN_IDS for k in t)
        kind = 'owner' if (techy or cl['changed']) else 'possibly_owner'
        prot(cl['box'], whats(cl), kind, f"{cl['n']} blocks, {cl['changed']} changed since old copy; {idstr(cl['ids'])}")

    # a vehicle that is standing as blocks gets its own box (it may be assembled and driven away)
    veh = np.array([n.split(':')[0] in ('offroad', 'simulated', 'copycats', 'createbigcannons') for n in names])
    vy, vz, vx = np.nonzero(veh[Wn])
    for c in cluster(vy, vz, vx) if len(vy) else []:
        x = vx[c]+X0; y = vy[c]+Y0; z = vz[c]+Z0
        if NEAR[vz[c], vx[c]].any():
            vc = collections.Counter(names[i] for i in Wn[vy[c], vz[c], vx[c]].tolist())
            prot(bbox(x, y, z), 'vehicle standing as blocks (Humvee parts)', 'owner', idstr(vc))

    # entity boxes: contraption entities carry a span, so pad them. Contraptions are listed out to 48 blocks.
    NEAR48 = dilate(EDIT, 48)
    def near48(x, z):
        xi, zi = int(np.floor(x))-X0, int(np.floor(z))-Z0
        return 0 <= xi < NX and 0 <= zi < NZ and bool(NEAR48[zi, xi])
    things = [e for e in ents if not e['id'].startswith('lootr:') and (
        (any(q in e['id'] for q in THINGS) and near_mask(e['Pos'][0], e['Pos'][2]))
        or ('contraption' in e['id'] and near48(e['Pos'][0], e['Pos'][2]))
        or (e.get('CustomName') and e['id'] != 'minecraft:item' and near_mask(e['Pos'][0], e['Pos'][2])))]
    byid = collections.defaultdict(list)
    for e in things: byid[e['id']].append(e)
    for eid, L in byid.items():
        P = np.array([e['Pos'] for e in L])
        for c in cluster(np.floor(P[:, 1]).astype(int), np.floor(P[:, 2]).astype(int), np.floor(P[:, 0]).astype(int), g=8):
            q = P[c]; pad = 4 if 'contraption' in eid else 1
            glued = []
            for i in c:
                e = L[i]
                for k in ('From', 'To'):
                    if k in e: glued.append([e['Pos'][j] + e[k][j] for j in range(3)] if abs(e[k][0]) < 1000 else list(e[k]))
            lo = np.floor(q.min(0) - pad); hi = np.floor(q.max(0) + pad)
            if glued:
                G = np.array(glued); lo = np.minimum(lo, np.floor(G.min(0))); hi = np.maximum(hi, np.floor(G.max(0)))
            bx = dict(x0=int(lo[0]), y0=int(lo[1]), z0=int(lo[2]), x1=int(hi[0]), y1=int(hi[1]), z1=int(hi[2]))
            prot(bx, f'{len(c)} x {eid} (entity)', 'owner' if eid.startswith(('offroad:', 'simulated:')) or 'contraption' in eid or 'minecart' in eid else 'possibly_owner',
                 f'entity positions x {q[:,0].min():.1f}..{q[:,0].max():.1f} y {q[:,1].min():.1f}..{q[:,1].max():.1f} z {q[:,2].min():.1f}..{q[:,2].max():.1f}')
    for s in subs:
        b = s['bounds']
        if b and any(near_mask(x, z) for x in (b['minX'], b['maxX']) for z in (b['minZ'], b['maxZ'])):
            prot(dict(x0=int(np.floor(b['minX'])), y0=int(np.floor(b['minY'])), z0=int(np.floor(b['minZ'])),
                      x1=int(np.ceil(b['maxX'])), y1=int(np.ceil(b['maxY'])), z1=int(np.ceil(b['maxZ']))),
                 'Sable sub-level (vehicle)', 'owner', f"{sum(s['blocks'].values())} blocks: {idstr(s['blocks'])}")

    # ---- changes ----
    cy, cz, cx = np.nonzero(diff)
    before = Wo[cy, cz, cx]; after = Wn[cy, cz, cx]
    pairs = collections.Counter(zip(before.tolist(), after.tolist()))
    builtv = ~nat & ~airm
    cat = np.zeros(len(cy), np.int8)                 # 0 noise 1 dig 2 build 3 removed build 4 natural block added
    solid = ~soft
    grassdirt = np.array([n in ('minecraft:grass_block', 'minecraft:dirt') for n in names])
    cat[solid[before] & nat[before] & soft[after]] = 1
    cat[soft[before] & solid[after] & nat[after]] = 4
    cat[grassdirt[before] & grassdirt[after]] = 0
    cat[builtv[before] & ~builtv[after]] = 3
    cat[builtv[after]] = 2
    lootm = np.array([n.startswith('lootr:') for n in names])
    cat[lootm[after] & ~airm[before]] = 0        # a chest turned into a lootr chest on first load
    catn = ['natural noise', 'digging', 'building', 'removed build', 'natural block added']
    totals = collections.Counter(cat.tolist())
    sel = np.nonzero(cat != 0)[0]
    chclusters = []
    if len(sel):
        for c in cluster(cy[sel], cz[sel], cx[sel], g=4):
            i = sel[c]
            k = collections.Counter(cat[i].tolist())
            x = cx[i]+X0; y = cy[i]+Y0; z = cz[i]+Z0
            if k[2] == 0 and k[3] == 0 and len(i) < 4: continue
            cp = collections.Counter(zip(before[i].tolist(), after[i].tolist()))
            chclusters.append(dict(box=bbox(x, y, z), n=len(i), k=k,
                pairs=', '.join(f"{names[p].replace('minecraft:','')}>{names[q].replace('minecraft:','')} {v}" for (p, q), v in cp.most_common(5)),
                added=collections.Counter(names[v] for v in after[i][np.isin(cat[i], (2, 4))].tolist()),
                removed=collections.Counter(names[v] for v in before[i][np.isin(cat[i], (1, 3))].tolist()),
                mask=near_mask(x.mean(), z.mean()) or ('inside' if EDIT[cz[i], cx[i]].any() else None)))
    noise_n = totals[0]

    # ---- inside the mask ----
    band = slice(40-Y0, 141-Y0)
    im = built[band] & EDIT[None]
    iy, iz, ix_ = np.nonzero(im)
    inside = collections.defaultdict(list)
    for yy, zz, xx, v in zip((iy+40).tolist(), (iz+Z0).tolist(), (ix_+X0).tolist(), Wn[band][iy, iz, ix_].tolist()):
        inside[v].append((xx, yy, zz))
    wgpos = set()
    for cl in clusters:
        if cl['worldgen']: cl['_wg'] = True
    lab = np.zeros(len(ys), bool)
    for c_, cl in zip(cluster(ys, zs, xs), clusters):
        if cl['worldgen']: lab[c_] = True
    for yy, zz, xx in zip((ys[lab]+Y0).tolist(), (zs[lab]+Z0).tolist(), (xs[lab]+X0).tolist()): wgpos.add((xx, yy, zz))
    inbe = [b for b in BEn if 40 <= b[2] <= 140 and 0 <= b[1]-X0 < NX and 0 <= b[3]-Z0 < NZ and EDIT[b[3]-Z0, b[1]-X0]]

    # ---- report ----
    R = []; W_ = R.append
    W_(f'# Site audit (generated)\n\nold `{a.old}` -> new `{a.new}`; window x {X0}..{X1}, z {Z0}..{Z1}, y {Y0}..{Y1}. '
       f'Chunk columns missing: old {int((~haveo).sum())//256}, new {int((~haven).sum())//256}. Block names only are compared (block-state changes are not seen).\n')
    W_('## A. Changes old -> new\n')
    W_(f'{len(cy)} blocks changed: ' + ', '.join(f'{catn[k]} {v}' for k, v in sorted(totals.items())) + '.\n')
    W_('Top (before > after) pairs: ' + '; '.join(f"{names[p].replace('minecraft:','')} > {names[q].replace('minecraft:','')} {v}" for (p, q), v in pairs.most_common(30)) + '\n')
    W_('Non-noise clusters (at least 4 blocks, or any building):\n\n| box | blocks | dig/build/removed/added | near mask | before > after |\n|---|---|---|---|---|')
    for c in chclusters:
        k = c['k']
        W_(f"| {bstr(c['box'])} | {c['n']} | {k[1]}/{k[2]}/{k[3]}/{k[4]} | {c['mask'] or '-'} | {c['pairs']} |")
    W_('\n## B. Non-natural blocks inside the edit mask (y 40..140), newest copy\n')
    for title, want in (('Possibly the owner\'s', False), ('World-generated leftovers', True)):
        W_(f'\n### {title}\n\n| id | count | box | new since old |\n|---|---|---|---|')
        any_ = False
        for v, L in sorted(inside.items(), key=lambda t: -len(t[1])):
            L2 = [p for p in L if (p in wgpos) == want]
            if not L2: continue
            any_ = True
            x, y, z = (np.array(q) for q in zip(*L2))
            new = sum(bool(diff[yy-Y0, zz-Z0, xx-X0]) for xx, yy, zz in L2)
            W_(f'| {names[v]} | {len(L2)} | {bstr(bbox(x, y, z))} | {new} |')
        if not any_: W_('| (none) | | | |')
        bl = [b for b in inbe if ((b[1], b[2], b[3]) in wgpos) == want]
        W_(f'\nBlock entities ({len(bl)}): ' + (', '.join(f'{k} {v}' for k, v in collections.Counter(b[0] for b in bl).most_common()) or 'none'))
        if not want:
            for b in bl[:60]: W_(f'- {b[0]} at {b[1]},{b[2]},{b[3]}')
    W_('\n## C. Built clusters inside or within 24 blocks of the mask\n\n| box | blocks | verdict | blocks in mask | main ids | block entities |\n|---|---|---|---|---|---|')
    for cl in clusters:
        if not cl['near']: continue
        if cl['worldgen'] and cl['n'] < 3: continue
        W_(f"| {bstr(cl['box'])} | {cl['n']} | {'world-generated: '+cl['worldgen'] if cl['worldgen'] else 'possibly the owner'+chr(39)+'s'} | {cl['in_mask']} | {idstr(cl['ids'])} | {', '.join(f'{k} {v}' for k,v in cl['bes'].most_common(6))} |")
    W_('\n## D. Entities inside or within 24 blocks of the mask\n\n| id | where | count | x | y | z |\n|---|---|---|---|---|---|')
    for (eid, w), L in sorted(egroups.items()):
        P = np.array([e['Pos'] for e in L])
        W_(f'| {eid} | {w} | {len(L)} | {P[:,0].min():.1f}..{P[:,0].max():.1f} | {P[:,1].min():.1f}..{P[:,1].max():.1f} | {P[:,2].min():.1f}..{P[:,2].max():.1f} |')
    # contraption controllers
    ctr = collections.defaultdict(list)
    for e in ents:
        cr = e.get('ControllerRelative')
        if cr is None or not near_mask(e['Pos'][0], e['Pos'][2]): continue
        p = [int(round(e['Pos'][j] + int(cr[j]))) for j in range(3)]
        ctr[(e['id'], round(e['Pos'][0]), p[0] > 1000000)].append(p)
    if ctr:
        W_('\nContraption controllers (the block that drives each contraption entity):')
        for (eid, px, plot), L in sorted(ctr.items()):
            P = np.array(L)
            W_(f'- {len(L)} x {eid} near x {px}: controller x {P[:,0].min()}..{P[:,0].max()} y {P[:,1].min()}..{P[:,1].max()} z {P[:,2].min()}..{P[:,2].max()}' + (' = Sable plot storage (a sub-level), not world coordinates' if plot else ''))
    W_(f'\n## E. Sable sub-levels stored in the newest copy: {len(subs)}\n')
    for s in subs:
        b = s['bounds'] or {}; p = s['pos'] or {}
        fl = any(near_mask(x, z) for x in (b.get('minX', 0), b.get('maxX', 0)) for z in (b.get('minZ', 0), b.get('maxZ', 0)))
        W_(f"- {s['file']}: position {p.get('x',0):.1f},{p.get('y',0):.1f},{p.get('z',0):.1f}; bounds x {b.get('minX',0):.1f}..{b.get('maxX',0):.1f} y {b.get('minY',0):.1f}..{b.get('maxY',0):.1f} z {b.get('minZ',0):.1f}..{b.get('maxZ',0):.1f}; {sum(s['blocks'].values())} blocks ({idstr(s['blocks'])}); within 24 of mask: {fl}")
    W_('\n## F. Protected boxes (protected.json)\n\n| box | kind | what |\n|---|---|---|')
    for p in protected: W_(f"| {bstr(p)} | {p['kind']} | {p['what']} |")
    present = sorted({names[i] for i in np.unique(Wn) if not airm[i]})
    W_('\n## Classification used\n\nNatural ids present: ' + ', '.join(n for n in present if is_natural(n)))
    W_('\n\nBuilt ids present: ' + ', '.join(n for n in present if not is_natural(n)))
    open(f'{a.out}/report.md', 'w').write('\n'.join(R) + '\n')
    json.dump(protected, open(f'{a.out}/protected.json', 'w'), indent=1)

    pictures(a.out, Wn, EDIT, FOOT, clusters, protected, things, subs, chclusters, cy, cz, cx, cat)

    # ---- short summary ----
    print(f'changed blocks {len(cy)}: ' + ', '.join(f'{catn[k]} {v}' for k, v in sorted(totals.items())))
    ci = int(EDIT[cz, cx].sum()); print(f'changed in edit columns: {ci} (of which non-noise {int((EDIT[cz, cx] & (cat != 0)).sum())})')
    print(f'sub-levels: {len(subs)}; entities near mask: {sum(len(v) for v in egroups.values())}')
    print(f'protected boxes: {len(protected)}')
    for p in protected:
        ov = EDIT[max(p['z0']-Z0, 0):max(p['z1']-Z0+1, 0), max(p['x0']-X0, 0):max(p['x1']-X0+1, 0)].any()
        print(f"  {'IN MASK ' if ov else '        '}{p['kind']:14s} {bstr(p)}  {p['what'][:70]}")

def pictures(out, Wn, EDIT, FOOT, clusters, protected, things, subs, chclusters, cy, cz, cx, cat):
    from PIL import Image, ImageDraw
    def colour(n):
        s = n.split(':')[1]
        if not is_natural(n): return (200, 80, 200)
        for k, c in (('water', (40, 80, 170)), ('leaves', (30, 90, 40)), ('leaf', (170, 140, 50)), ('grass', (95, 145, 65)), ('dirt', (130, 95, 60)),
                     ('log', (100, 70, 40)), ('sand', (210, 200, 140)), ('lava', (250, 120, 0)), ('stone', (130, 130, 130))):
            if k in s: return c
        return (150, 150, 150)
    C = np.array([colour(n) for n in names], np.uint8)
    nonair = Wn != 0
    top = NY-1-np.argmax(nonair[::-1], axis=0)
    ids = np.take_along_axis(Wn, top[None], 0)[0]
    base = np.clip(C[ids]*np.clip(0.6+((top+Y0)-60)/150, 0.5, 1.25)[..., None], 0, 255).astype(np.uint8)

    def canvas(img, x0, x1, z0, z1, title):
        S_ = 2; L, T = 44, 30
        im = Image.fromarray(img[z0-Z0:z1-Z0+1, x0-X0:x1-X0+1]).resize(((x1-x0+1)*S_, (z1-z0+1)*S_), 0)
        c = Image.new('RGB', (im.width+L+250, im.height+T+10), 'white'); c.paste(im, (L, T)); dr = ImageDraw.Draw(c)
        P = lambda x, z: (L+(x-x0)*S_, T+(z-z0)*S_)
        for x in range((x0//50+1)*50, x1, 50): px = P(x, z0)[0]; dr.line([(px, T-4), (px, T)], fill='black'); dr.text((px-14, T-15), str(x), fill='black')
        for z in range((z0//50+1)*50, z1, 50): pz = P(x0, z)[1]; dr.line([(L-4, pz), (L, pz)], fill='black'); dr.text((4, pz-5), str(z), fill='black')
        dr.text((L, 2), title + '   (north up; x across, z down)', fill='black')
        return c, dr, P, im.width+L+8

    def outline(dr, P, m, col):
        e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        zz, xx = np.nonzero(e)
        for z, x in zip(zz+Z0, xx+X0):
            p = P(x, z); dr.rectangle([p[0], p[1], p[0]+1, p[1]+1], fill=col)

    def numbered(dr, P, side, items, x0, x1, z0, z1):
        row = 40; n = 0
        for bx, col, text in items:
            if bx['x1'] < x0 or bx['x0'] > x1 or bx['z1'] < z0 or bx['z0'] > z1: continue
            n += 1
            a, b = P(bx['x0'], bx['z0']), P(bx['x1']+1, bx['z1']+1)
            dr.rectangle([a[0]-1, a[1]-1, b[0]+1, b[1]+1], outline=col, width=2)
            dr.text((b[0]+3, a[1]-4), str(n), fill=col)
            dr.text((side, row), f'{n}. {text}'[:40], fill=(0, 0, 0)); row += 13
        return row

    x0, x1, z0, z1 = -1300, -929, 4540, 5119
    c, dr, P, side = canvas(base, x0, x1, z0, z1, 'Site: what stands in and near the work area')
    outline(dr, P, EDIT, (255, 255, 255)); outline(dr, P, FOOT, (255, 255, 0))
    items = [(p, (255, 0, 0) if p['kind'] == 'owner' else (255, 140, 0), p['what']) for p in protected]
    row = numbered(dr, P, side, items, x0, x1, z0, z1)
    for cl in clusters:
        b = cl['box']
        if cl['worldgen'] and cl['n'] > 100 and b['y1'] > 55 and x0 < b['x1'] and b['x0'] < x1 and z0 < b['z1'] and b['z0'] < z1:
            a_, b_ = P(b['x0'], b['z0']), P(b['x1']+1, b['z1']+1); dr.rectangle([a_[0], a_[1], b_[0], b_[1]], outline=(0, 255, 255))
    for e in things:
        p = P(e['Pos'][0], e['Pos'][2]); dr.ellipse([p[0]-2, p[1]-2, p[0]+2, p[1]+2], outline=(0, 0, 0), fill=(255, 0, 255))
    for s in subs:
        b = s['bounds']
        if b: dr.rectangle([*P(b['minX'], b['minZ']), *P(b['maxX'], b['maxZ'])], outline=(0, 0, 255), width=2)
    row += 10
    for col, t in (((255, 255, 255), 'white line: edit mask'), ((200, 200, 0), 'yellow line: airbase footprint'), ((255, 0, 0), 'red box: owner'),
                   ((255, 140, 0), 'orange box: possibly owner'), ((0, 170, 170), 'cyan: generated structure'), ((255, 0, 255), 'magenta dot: entity'), ((0, 0, 255), 'blue: Sable vehicle')):
        dr.rectangle([side, row+2, side+10, row+10], fill=col, outline='black'); dr.text((side+15, row), t, fill='black'); row += 13
    c.save(f'{out}/site.png')

    cimg = (base*0.45).astype(np.uint8)
    cols = {0: (90, 90, 90), 4: (0, 220, 220), 1: (255, 230, 0), 3: (255, 40, 40), 2: (40, 255, 40)}
    for k in (0, 4, 1, 3, 2):
        s = cat == k
        if k == 0: cimg[cz[s], cx[s]] = (170, 170, 170)
        else:
            for dz in (0, 1):
                for dx in (0, 1): cimg[np.minimum(cz[s]+dz, NZ-1), np.minimum(cx[s]+dx, NX-1)] = cols[k]
    c, dr, P, side = canvas(cimg, X0, X1, Z0, Z1, 'Changes, old copy -> new copy')
    outline(dr, P, EDIT, (255, 255, 255))
    big = [q for q in chclusters if q['n'] >= 20 or q['k'][2] >= 5]
    row = numbered(dr, P, side, [(q['box'], (255, 255, 255), f"d{q['k'][1]} b{q['k'][2]} r{q['k'][3]} y{q['box']['y0']}..{q['box']['y1']}") for q in big[:30]], X0, X1, Z0, Z1) + 10
    for col, t in (((40, 255, 40), 'built'), ((255, 40, 40), 'removed build'), ((255, 230, 0), 'dug'), ((0, 220, 220), 'natural block added'), ((170, 170, 170), 'noise'), ((255, 255, 255), 'edit mask')):
        dr.rectangle([side, row+2, side+10, row+10], fill=col, outline='black'); dr.text((side+15, row), t, fill='black'); row += 13
    c.save(f'{out}/changes.png')

if __name__ == '__main__':
    main()
