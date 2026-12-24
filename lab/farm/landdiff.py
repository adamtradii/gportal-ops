#!/usr/bin/env python3
"""landdiff.py <before folder> <after folder> [out.npz]: which cells of the land are another block now (two folders with r.x.z.mca files, own reader, needs numpy).

A chunk that differs only in its clocks is the same. Grass that became dirt and the like is counted apart ("by itself").
As a module: diff(before, after) -> {file: {'cells': n, 'soft': n, 'box': [x0, x1, y0, y1, z0, z1], 'kinds': [[old, new, n], ...], 'xyz': array, 'old': [...], 'new': [...]}}"""
import collections
import concurrent.futures
import glob
import os
import re
import struct
import sys
import zlib

import numpy as np

CLOCKS = re.compile(rb'\x04\x00(?:\x0aLastUpdate|\x0dInhabitedTime).{8}', re.S)
AIR = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}
SOFT = re.compile(r'(leaves|grass|dirt|fern|vine|sprout|snow|bush|flower|mushroom|sapling|litter|guano|water|kelp|seagrass|moss|amethyst|farmland|wheat|carrot|potato|beetroot|sugar_cane|bamboo|cactus|berry|lichen|fire)')


def chunks(path):
    """{place in the file: unpacked bytes}"""
    out = {}
    if not os.path.exists(path):
        return out
    b = open(path, 'rb').read()
    for i in range(1024 if len(b) >= 8192 else 0):
        o = int.from_bytes(b[4 * i:4 * i + 3], 'big') * 4096
        if o:
            out[i] = zlib.decompress(b[o + 5:o + 4 + int.from_bytes(b[o:o + 4], 'big')])
    return out


def skip(b, p, t):
    """the place behind the value of kind t at p"""
    if t in (1, 2, 3, 4, 5, 6):
        return p + (0, 1, 2, 4, 8, 4, 8)[t]
    if t == 8:
        return p + 2 + struct.unpack_from('>H', b, p)[0]
    if t in (7, 11, 12):
        return p + 4 + struct.unpack_from('>i', b, p)[0] * {7: 1, 11: 4, 12: 8}[t]
    if t == 9:
        k, n = b[p], struct.unpack_from('>i', b, p + 1)[0]
        p += 5
        if k in (1, 2, 3, 4, 5, 6):
            return p + n * (0, 1, 2, 4, 8, 4, 8)[k]
        for _ in range(n):
            p = skip(b, p, k)
        return p
    while b[p]:
        k, n = b[p], struct.unpack_from('>H', b, p + 1)[0]
        p = skip(b, p + 3 + n, k)
    return p + 1


def fields(b, p, want):
    """{name: (kind, place)} of a compound at p, only the wanted names; and the place behind it"""
    out = {}
    while b[p]:
        k, n = b[p], struct.unpack_from('>H', b, p + 1)[0]
        name = b[p + 3:p + 3 + n]
        p += 3 + n
        if name in want:
            out[name] = (k, p)
        p = skip(b, p, k)
    return out, p + 1


def state(b, p):
    """'name[key=value,...]' of one palette entry, and the place behind it"""
    f, end = fields(b, p, (b'Name', b'Properties'))
    q = f[b'Name'][1]
    s = b[q + 2:q + 2 + struct.unpack_from('>H', b, q)[0]].decode()
    if b'Properties' in f:
        q, v = f[b'Properties'][1], []
        while b[q]:
            n = struct.unpack_from('>H', b, q + 1)[0]
            k = b[q + 3:q + 3 + n].decode()
            q += 3 + n
            n = struct.unpack_from('>H', b, q)[0]
            if not (k == 'distance' and s.endswith('leaves')):
                v.append('%s=%s' % (k, b[q + 2:q + 2 + n].decode()))
            q += 2 + n
        if v:
            s += '[%s]' % ','.join(sorted(v))
    return s, end


def sections(b, names):
    """{height number: 4096 numbers of block states} of one chunk; names = shared table state -> number"""
    f, _ = fields(b, 3 + struct.unpack_from('>H', b, 1)[0], (b'sections',))
    out = {}
    if b'sections' not in f:
        return out
    p = f[b'sections'][1]
    n = struct.unpack_from('>i', b, p + 1)[0]
    p += 5
    for _ in range(n):
        g, p2 = fields(b, p, (b'Y', b'block_states'))
        p = p2
        if b'block_states' not in g:
            continue
        y = struct.unpack_from('>b', b, g[b'Y'][1])[0]
        h, _ = fields(b, g[b'block_states'][1], (b'palette', b'data'))
        q = h[b'palette'][1]
        m = struct.unpack_from('>i', b, q + 1)[0]
        q += 5
        pal = []
        for _ in range(m):
            s, q = state(b, q)
            pal.append(names.setdefault('minecraft:air' if s in AIR else s, len(names)))
        pal = np.array(pal, np.int32)
        if b'data' not in h or m == 1:
            out[y] = np.full(4096, pal[0], np.int32)
            continue
        q = h[b'data'][1]
        a = np.frombuffer(b, '>u8', struct.unpack_from('>i', b, q)[0], q + 4).astype(np.uint64)
        bits = max(4, (m - 1).bit_length())
        per = 64 // bits
        i = np.arange(4096)
        out[y] = pal[((a[i // per] >> ((i % per) * bits).astype(np.uint64)) & np.uint64((1 << bits) - 1)).astype(np.int64)]
    return out


def one(job):
    """the difference of one region file"""
    name, before, after = job
    A, B = chunks(os.path.join(before, name)), chunks(os.path.join(after, name))
    rx, rz = map(int, name.split('.')[1:3])
    names, xyz, old, new, fresh = {}, [], [], [], 0
    for i, b in B.items():
        a = A.get(i)
        if a is None:
            fresh += 1                                                     # a chunk the game has made or stored for the first time
            continue
        if a == b or CLOCKS.sub(b'', a) == CLOCKS.sub(b'', b):
            continue
        S, T = sections(a, names), sections(b, names)
        air = names.setdefault('minecraft:air', len(names))
        cx, cz = (rx * 32 + (i & 31)) * 16, (rz * 32 + (i >> 5)) * 16
        for y in set(S) | set(T):
            u, v = S.get(y), T.get(y)
            u = np.full(4096, air, np.int32) if u is None else u
            v = np.full(4096, air, np.int32) if v is None else v
            d = np.nonzero(u != v)[0]
            if len(d):
                xyz.append(np.stack([cx + (d & 15), y * 16 + (d >> 8), cz + ((d >> 4) & 15)], 1))
                old.append(u[d])
                new.append(v[d])
    lost = len(set(A) - set(B))
    table = list(names)
    if not xyz:
        return name, dict(cells=0, soft=0, box=None, kinds=[], fresh=fresh, lost=lost, xyz=np.zeros((0, 3), np.int32), old=[], new=[], table=table)
    xyz, old, new = np.concatenate(xyz).astype(np.int32), np.concatenate(old), np.concatenate(new)
    base = lambda s: s.split('[')[0]
    soft = np.array([bool(SOFT.search(s)) or s == 'minecraft:air' for s in table])
    q = soft[old] & soft[new]
    hard = ~q
    kinds = collections.Counter((base(table[u]), base(table[v])) for u, v in zip(old[hard], new[hard]))
    h = xyz[hard]
    return name, dict(cells=int(hard.sum()), soft=int(q.sum()), box=[int(z) for k in range(3) for z in (h[:, k].min(), h[:, k].max())] if len(h) else None, kinds=[[u, v, n] for (u, v), n in kinds.most_common(40)],
                      fresh=fresh, lost=lost, xyz=xyz, old=old, new=new, table=table)


def diff(before, after, workers=4):
    files = sorted({os.path.basename(p) for q in (before, after) for p in glob.glob(os.path.join(q, 'r.*.mca')) if os.path.getsize(p)})
    with concurrent.futures.ProcessPoolExecutor(workers) as ex:
        return dict(ex.map(one, [(f, before, after) for f in files]))


def save(d, path):
    """all changed cells of all files: xyz, old, new (numbers into table)"""
    names, xyz, old, new = {}, [], [], []
    for r in d.values():
        if len(r['xyz']):
            t = np.array([names.setdefault(s, len(names)) for s in r['table']], np.int32)
            xyz.append(r['xyz'])
            old.append(t[r['old']])
            new.append(t[r['new']])
    z = np.zeros((0, 3), np.int32), np.zeros(0, np.int32)
    np.savez_compressed(path, xyz=np.concatenate(xyz) if xyz else z[0], old=np.concatenate(old) if old else z[1], new=np.concatenate(new) if new else z[1], table=np.array(list(names) or ['']))


if __name__ == '__main__':
    r = diff(*sys.argv[1:3])
    for f, v in r.items():
        print('%-14s %6d cells are another block, %5d more among air, grass, dirt, water, plants and leaves, %d new chunks%s' % (f, v['cells'], v['soft'], v['fresh'], ', x %d..%d y %d..%d z %d..%d' % tuple(v['box']) if v['box'] else ''))
        for a, b, n in v['kinds'][:12]:
            print('      %6d  %s -> %s' % (n, a, b))
    if len(sys.argv) > 3:
        save(r, sys.argv[3])
