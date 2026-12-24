"""World-copy reader for the airbase verifier: region files -> dense numpy arrays of block states.

load(region_dir)  -> dict(S=uint16[y,z,x] state ids, states=[str], names=[str], sn=int32[state]->name id,
                          BE=[block entity dicts inside the window], bio=uint8[y/4,z/4,x/4], bnames=[str],
                          status={(cx,cz):str}, missing=[(cx,cz,why)])
entities(entity_dir) -> list of entity dicts (id, Pos, ...) from the entity region files
Window: x X0..X1, z Z0..Z1 (chunk aligned), y YMIN..YMAX (whole build height).
Only numpy integer arrays are kept; block names live in small python lists.
"""
import os, sys, zlib, gzip, struct, pickle
import numpy as np
from concurrent.futures import ProcessPoolExecutor

X0, X1, Z0, Z1 = -1440, -929, 4512, 5119
YMIN, YMAX = -64, 319
NY, NZ, NX = YMAX - YMIN + 1, Z1 - Z0 + 1, X1 - X0 + 1


def nbt(b):
    p = 0

    def r(n):
        nonlocal p
        v = b[p:p + n]
        p += n
        return v

    def u(f):
        return struct.unpack('>' + f, r(struct.calcsize(f)))[0]

    def s():
        return r(u('H')).decode('utf8', 'replace')

    def t(k):
        if k == 1: return u('b')
        if k == 2: return u('h')
        if k == 3: return u('i')
        if k == 4: return u('q')
        if k == 5: return u('f')
        if k == 6: return u('d')
        if k == 7: return r(u('i'))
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
            n = u('i'); return struct.unpack(f'>{n}i', r(4 * n))
        if k == 12:
            n = u('i'); return np.frombuffer(r(8 * n), '>u8')
        raise ValueError('tag %d' % k)

    k = u('b'); s()
    return t(k)


def raw_chunk(d, cx, cz):
    """-> (bytes or None, why)"""
    fn = f'{d}/r.{cx >> 5}.{cz >> 5}.mca'
    if not os.path.exists(fn) or os.path.getsize(fn) < 8192:
        return None, 'no region file'
    with open(fn, 'rb') as f:
        f.seek(4 * ((cx & 31) + (cz & 31) * 32))
        o = int.from_bytes(f.read(3), 'big') * 4096
        if not o:
            return None, 'not generated'
        f.seek(o)
        n = int.from_bytes(f.read(4), 'big'); c = f.read(1)[0]
        if c & 128:
            ext = f'{d}/c.{cx}.{cz}.mcc'
            if not os.path.exists(ext):
                return None, 'external chunk file missing'
            raw = open(ext, 'rb').read(); c &= 127
        else:
            raw = f.read(n - 1)
    if c == 2: return zlib.decompress(raw), ''
    if c == 1: return gzip.decompress(raw), ''
    if c == 3: return raw, ''
    return None, 'compression %d' % c


def unpack(data, bits, count):
    per = 64 // bits
    w = np.asarray(data, np.uint64)
    out = np.empty((len(w), per), np.uint16)
    mask = np.uint64((1 << bits) - 1)
    for k in range(per):
        out[:, k] = (w >> np.uint64(k * bits)) & mask
    return out.reshape(-1)[:count]


def state_str(p):
    pr = p.get('Properties')
    if not pr: return p['Name']
    return p['Name'] + '[' + ','.join(f'{k}={pr[k]}' for k in sorted(pr)) + ']'


def one(a):
    d, cx, cz = a
    try:
        raw, why = raw_chunk(d, cx, cz)
    except Exception as e:  # damaged chunk: report, never guess
        return cx, cz, 'error %r' % (e,)
    if raw is None: return cx, cz, why
    ch = nbt(raw)
    pal = []; ix = {}
    ids = np.zeros((NY, 16, 16), np.uint16)
    bpal = []; bix = {}
    bio = np.zeros((NY // 4, 4, 4), np.uint8)
    air = None
    for s in ch.get('sections', []):
        y = s['Y'] * 16
        if not YMIN <= y <= YMAX: continue
        bs = s.get('block_states')
        if bs is not None:
            lp = [state_str(p) for p in bs['palette']]
            m = np.empty(len(lp), np.uint16)
            for i, q in enumerate(lp):
                if q not in ix: ix[q] = len(pal); pal.append(q)
                m[i] = ix[q]
            da = bs.get('data')
            if da is None or len(lp) == 1:
                ids[y - YMIN:y - YMIN + 16] = m[0]
            else:
                bits = max(4, (len(lp) - 1).bit_length())
                ids[y - YMIN:y - YMIN + 16] = m[unpack(da, bits, 4096)].reshape(16, 16, 16)
        else:
            if 'minecraft:air' not in ix: ix['minecraft:air'] = len(pal); pal.append('minecraft:air')
            ids[y - YMIN:y - YMIN + 16] = ix['minecraft:air']
        bb = s.get('biomes')
        if bb is not None:
            lp = bb['palette']; m = np.empty(len(lp), np.uint8)
            for i, q in enumerate(lp):
                if q not in bix: bix[q] = len(bpal); bpal.append(q)
                m[i] = bix[q]
            da = bb.get('data'); yb = (y - YMIN) // 4
            if da is None or len(lp) == 1:
                bio[yb:yb + 4] = m[0]
            else:
                bits = max(1, (len(lp) - 1).bit_length())
                bio[yb:yb + 4] = m[unpack(da, bits, 64)].reshape(4, 4, 4)
    # sections that are absent are air
    have = {s['Y'] for s in ch.get('sections', [])}
    for sy in range(YMIN // 16, YMAX // 16 + 1):
        if sy not in have:
            if 'minecraft:air' not in ix: ix['minecraft:air'] = len(pal); pal.append('minecraft:air')
            ids[sy * 16 - YMIN:sy * 16 - YMIN + 16] = ix['minecraft:air']
    be = ch.get('block_entities', [])
    for e in be:  # arrays are not picklable-cheap: keep small things only
        for k in list(e):
            if isinstance(e[k], np.ndarray): e[k] = e[k].tolist()
    return cx, cz, (pal, ids, bpal, bio, _plain(be), ch.get('Status'), ch.get('InhabitedTime'))


def _plain(o):
    if isinstance(o, np.ndarray): return o.tolist()
    if isinstance(o, dict): return {k: _plain(v) for k, v in o.items()}
    if isinstance(o, list): return [_plain(v) for v in o]
    return o


def load(d, workers=4):
    states = ['minecraft:air']; ix = {'minecraft:air': 0}
    bnames = []; bix = {}
    S = np.zeros((NY, NZ, NX), np.uint16)
    bio = np.full((NY // 4, NZ // 4, NX // 4), 255, np.uint8)
    BE = []; status = {}; missing = []; inhabited = {}
    jobs = [(d, cx, cz) for cx in range(X0 >> 4, (X1 >> 4) + 1) for cz in range(Z0 >> 4, (Z1 >> 4) + 1)]
    with ProcessPoolExecutor(workers) as p:
        for cx, cz, r in p.map(one, jobs, chunksize=8):
            if isinstance(r, str):
                missing.append((cx, cz, r)); continue
            pal, ids, bpal, b, be, st, inh = r
            m = np.empty(len(pal), np.uint16)
            for i, q in enumerate(pal):
                if q not in ix:
                    ix[q] = len(states); states.append(q)
                m[i] = ix[q]
            assert len(states) < 65535
            x = cx * 16 - X0; z = cz * 16 - Z0
            S[:, z:z + 16, x:x + 16] = m[ids]
            mb = np.empty(max(1, len(bpal)), np.uint8)
            for i, q in enumerate(bpal):
                if q not in bix: bix[q] = len(bnames); bnames.append(q)
                mb[i] = bix[q]
            bio[:, z // 4:z // 4 + 4, x // 4:x // 4 + 4] = mb[b]
            BE += [e for e in be if X0 <= e['x'] <= X1 and Z0 <= e['z'] <= Z1]
            status[(cx, cz)] = st; inhabited[(cx, cz)] = inh
    names = []; nix = {}; sn = np.zeros(len(states), np.int32)
    for i, q in enumerate(states):
        nm = q.split('[')[0]
        if nm not in nix: nix[nm] = len(names); names.append(nm)
        sn[i] = nix[nm]
    return dict(S=S, states=states, names=names, sn=sn, BE=BE, bio=bio, bnames=bnames, status=status,
                missing=missing, inhabited=inhabited)


def save(w, prefix):
    np.savez_compressed(prefix + '.npz', S=w['S'], bio=w['bio'], sn=w['sn'])
    pickle.dump({k: v for k, v in w.items() if k not in ('S', 'bio', 'sn')}, open(prefix + '.pkl', 'wb'))


def restore(prefix):
    z = np.load(prefix + '.npz'); w = pickle.load(open(prefix + '.pkl', 'rb'))
    w.update(S=z['S'], bio=z['bio'], sn=z['sn'])
    return w


def cached(region_dir, prefix, workers=4):
    """load a region folder once; the cache is keyed on the files' size + mtime"""
    key = sorted((f, os.path.getsize(os.path.join(region_dir, f)), int(os.path.getmtime(os.path.join(region_dir, f))))
                 for f in os.listdir(region_dir) if f.endswith('.mca'))
    if os.path.exists(prefix + '.pkl') and os.path.exists(prefix + '.npz'):
        w = pickle.load(open(prefix + '.pkl', 'rb'))
        if w.get('key') == key:
            return restore(prefix)
    w = load(region_dir, workers); w['key'] = key; save(w, prefix)
    return w


def entities(d):
    """all entities of the entity region files in folder d (whole files, not only the window)"""
    out = []
    if not os.path.isdir(d): return out
    for fn in sorted(os.listdir(d)):
        if not fn.endswith('.mca') or os.path.getsize(os.path.join(d, fn)) < 8192: continue
        with open(os.path.join(d, fn), 'rb') as f:
            head = f.read(4096)
            for i in range(1024):
                o = int.from_bytes(head[4 * i:4 * i + 3], 'big') * 4096
                if not o: continue
                f.seek(o); n = int.from_bytes(f.read(4), 'big'); c = f.read(1)[0]; raw = f.read(n - 1)
                try:
                    raw = zlib.decompress(raw) if c == 2 else gzip.decompress(raw) if c == 1 else raw
                    ch = nbt(raw)
                except Exception as e:
                    out.append({'id': '?unreadable', 'Pos': [0, 0, 0], 'file': fn, 'err': repr(e)}); continue
                for e in ch.get('Entities', []):
                    out.append(_plain(e))
    return out


if __name__ == '__main__':
    import time
    t = time.time(); w = cached(sys.argv[1], sys.argv[2])
    print('loaded', sys.argv[1], 'states', len(w['states']), 'names', len(w['names']), 'block entities', len(w['BE']),
          'missing chunks', len(w['missing']), w['missing'][:3], 'biomes', w['bnames'], '%.0f s' % (time.time() - t))
    import collections
    print('chunk status', collections.Counter(w['status'].values()))
