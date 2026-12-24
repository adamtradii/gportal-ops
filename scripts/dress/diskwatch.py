#!/usr/bin/env python3
"""diskwatch.py: when does a changed piece of land really lie on the disk? (finding F4)
  record <world folder> <out.pkl> [every s]   looks at the headers of the region files every few seconds while the server runs and keeps every new version of every watched chunk
                                               (blocks only); ends when <out.pkl>.stop exists or nobody touches it for 40 minutes
  report <out.pkl> <world after the stop> <world before>   for every chunk that changed: since when its blocks on disk are the final ones
Reads only. Chunks watched: x -1328..-929, z 4560..5135 (hill, base, airbase)."""
import os, pickle, sys, time, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import anvil as A

CX = range(-1328 >> 4, (-929 >> 4) + 1); CZ = range(4560 >> 4, (5135 >> 4) + 1)
WATCH = [(x, z) for z in CZ for x in CX]


def content(path, cx, cz, pal, only=None):
    """(game time of the save, blocks of the chunk as small numbers) straight from one region file; None = not there, raises when it is being written"""
    if not os.path.exists(path): return None
    with open(path, 'rb') as f:
        i = 4 * ((cx & 31) + 32 * (cz & 31)); f.seek(i); h = f.read(4); o = int.from_bytes(h[:3], 'big') * 4096
        if not o: return None
        f.seek(o); n = int.from_bytes(f.read(4), 'big'); c = f.read(1)[0]; b = f.read(n - 1)
    if c & 128: b = open('%s/c.%d.%d.mcc' % (os.path.dirname(path), cx, cz), 'rb').read(); c &= 127
    q = A.nbt(zlib.decompress(b) if c == 2 else b if c == 3 else __import__('gzip').decompress(b)); a = np.zeros((24, 4096), np.uint16)
    if q.get('xPos') != cx or q.get('zPos') != cz: raise ValueError('another chunk stands there')
    for s in q.get('sections', ()):
        y = s['Y'] + 4
        if not 0 <= y < 24: continue
        bs = s.get('block_states')
        if not bs: a[y] = pal.get('minecraft:air'); continue
        pl = np.array([pal.get(A.state_name(p)) for p in bs['palette']], np.uint16); a[y] = pl[0] if 'data' not in bs else pl[A.unpack(bs['data'], len(pl))]
    return int(q.get('LastUpdate', 0)), a


def record(world, out, every=5.0):
    R = {}; [R.setdefault((x >> 5, z >> 5), []).append((x, z)) for x, z in WATCH]; seen = {}; V = {}; pal = A.Palette(); pal.get('minecraft:air'); T0 = time.time(); passes = []; last = 0
    while True:
        t = time.time(); new = bad = 0
        for (rx, rz), L in R.items():
            p = '%s/region/r.%d.%d.mca' % (world, rx, rz)
            if not os.path.exists(p): continue
            with open(p, 'rb') as f: h = f.read(8192)
            if len(h) < 8192: continue
            for x, z in L:
                i = 4 * ((x & 31) + 32 * (z & 31)); k = h[i:i + 4] + h[4096 + i:4100 + i]
                if (x, z) not in seen: seen[x, z] = k; continue                        # the state at the start is the old world
                if seen[x, z] == k: continue
                try: q = content(p, x, z, pal)
                except Exception: bad += 1; continue                                      # being written at this moment: next time
                seen[x, z] = k; new += 1
                if q: V.setdefault((x, z), []).append((t, q[0], zlib.compress(q[1].tobytes(), 1)))
        passes.append((t, new, bad)); stop = os.path.exists(out + '.stop')
        if new or stop or t - last > 60: pickle.dump(dict(start=T0, passes=passes, pal=pal.names, versions=V), open(out + '.tmp', 'wb')); os.replace(out + '.tmp', out); last = t
        if stop or t - T0 > 2400: os.path.exists(out + '.stop') and os.remove(out + '.stop'); return
        time.sleep(max(0.2, every - (time.time() - t)))


def report(out, after, before, events=(), near=None):
    """rows: chunk, seconds; dict of numbers. events: [(name, epoch)]"""
    d = pickle.load(open(out, 'rb')); pal = A.Palette(); [pal.get(n) for n in d['pal']]; rows = []
    for x, z in WATCH:
        p = '%s/region/r.%d.%d.mca'; f = content(p % (after, x >> 5, z >> 5), x, z, pal); b = content(p % (before, x >> 5, z >> 5), x, z, pal)
        if f is None or b is None: continue
        n = int((f[1] != b[1]).sum())
        if not n: continue
        diff = [(t, int((np.frombuffer(zlib.decompress(c), np.uint16).reshape(24, 4096) != f[1]).sum())) for t, _, c in d['versions'].get((x, z), ())]
        good = None                                                                            # first save after which what lies on disk stays the final land (1 % or 3 blocks may still live: crops, doors, leaves)
        for t, k in reversed(diff):
            if k <= max(3, n // 100): good = t
            else: break
        rows.append(dict(chunk=(x, z), changed=n, since=good, saves=len(diff), versions=[(round(t - d['start'], 1), k) for t, k in diff]))
    return d, rows


if __name__ == '__main__':
    if sys.argv[1] == 'record': record(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 5.0)
    else:
        d, rows = report(sys.argv[2], sys.argv[3], sys.argv[4]); t0 = d['start']; g = sorted(r['since'] - t0 for r in rows if r['since']); print('%d chunks changed, %d on disk with their final land while the recorder ran, %d not' % (len(rows), len(g), len(rows) - len(g)))
        if g: print('seconds after the start of the recorder: first %.0f, half %.0f, last %.0f' % (g[0], g[len(g) // 2], g[-1]))
