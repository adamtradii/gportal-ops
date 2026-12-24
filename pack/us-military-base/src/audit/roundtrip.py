"""Follow BlueprintUtil.readBlueprintFromNBT step by step on each file, then write the blocks again with the formula of engine.py save() and compare.
usage: roundtrip.py <folder> [max files, 0 = all] [-ours]     (-ours adds the checks that only our own files must pass)"""
import sys, glob, os, random, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nbtread import load
def short(v): return ((v & 0xffff) ^ 0x8000) - 0x8000                                    # java (short) cast
def java_decode_loop(ints, sx, sy, sz):
    """convertSaveDataToBlocks, line for line"""
    one = [0]*(len(ints)*2)
    for i in range(len(ints)): one[i*2] = short(int(ints[i]) >> 16); one[i*2+1] = short(int(ints[i]))
    out = np.zeros((sy, sz, sx), np.int32); i = 0
    for y in range(sy):
        for z in range(sz):
            for x in range(sx): out[y][z][x] = one[i]; i += 1
    return out
def java_decode(ints, sx, sy, sz):
    """same thing without loops (checked against the loop version on small files)"""
    one = np.empty(len(ints)*2, np.int16); one[0::2] = (ints >> 16).astype(np.int16); one[1::2] = (ints & 0xffff).astype(np.uint16).astype(np.int16)
    assert len(one) >= sx*sy*sz, 'ArrayIndexOutOfBounds in convertSaveDataToBlocks'
    return one[:sx*sy*sz].reshape(sy, sz, sx).astype(np.int32)
def engine_encode(a):
    flat = a.ravel(); n = len(flat); q = np.zeros(n+(n & 1), dtype=np.int64); q[:n] = flat
    packed = ((q[0::2] << 16) | q[1::2]); return np.where(packed >= 2**31, packed-2**32, packed)
TYPES = {'version': 'byte', 'size_x': 'short', 'size_y': 'short', 'size_z': 'short', 'mcversion': 'int', 'blocks': 'ia', 'palette': 'list', 'tile_entities': 'list', 'entities': 'list', 'required_mods': 'list', 'name': 'str', 'optional_data': 'cmp'}
def check(p, root, ours):
    bad = []; n = load(p); say = lambda m: bad.append(m)
    for k, t in TYPES.items():
        if k not in n: say(f'missing {k}')
        elif n[k][0] != t: say(f'{k} is {n[k][0]}, reader wants {t}')
    if n['version'][1] != 1: say('version is not 1, reader returns null')
    sx, sy, sz = (n[k][1] for k in ('size_x', 'size_y', 'size_z')); ints = n['blocks'][1]; N = sx*sy*sz
    if len(ints) != (N+1)//2: say(f'{len(ints)} ints for {N} blocks')
    a = java_decode(ints, sx, sy, sz)
    if N <= 1500 and not (java_decode_loop(ints, sx, sy, sz) == a).all(): say('fast decode differs from the loop')
    e = engine_encode(a)
    if len(e) != len(ints) or not (e == ints).all(): say(f're-encoded ints differ in {int((e != ints[:len(e)]).sum())} places')
    pal = n['palette'][2]
    if a.min() < 0 or a.max() >= len(pal): say(f'id {a.min()}..{a.max()} outside palette of {len(pal)}')
    if n['palette'][1] not in (0, 10): say('palette is not a list of compounds')
    names = [q[1]['Name'][1] if q[1].get('Name', ('', ''))[0] == 'str' else None for q in pal]
    if None in names: say('palette entry without Name')
    for q in pal:
        pr = q[1].get('Properties')
        if pr and (pr[0] != 'cmp' or any(v[0] != 'str' for v in pr[1].values())): say('palette property is not a string')
    if n['required_mods'][1] not in (0, 8): say('required_mods is not a list of strings')
    o = n['optional_data'][1].get('structurize') if 'optional_data' in n else None; off = None
    if o and 'primary_offset' in o[1]:
        off = o[1]['primary_offset'][1]
        if any(off[k][0] != 'int' for k in 'xyz'): say('primary_offset is not ints')
        off = tuple(off[k][1] for k in 'xyz')
        if not all(0 <= v < s for v, s in zip(off, (sx, sy, sz))): say(f'offset {off} outside the file')
    seen = set(); at = {}
    for t in n['tile_entities'][2]:
        c = t[1]; pos = tuple(c[k][1] for k in 'xyz')
        if any(c[k][0] != 'short' for k in 'xyz') and ours: say(f'tile entity {pos} position is not shorts')
        if not all(0 <= v < s for v, s in zip(pos, (sx, sy, sz))): say(f'tile entity {pos} outside the file'); continue
        if pos in seen: say(f'two tile entities at {pos}')
        seen.add(pos); at[pos] = c
    if ours:
        rel = os.path.relpath(p, root).replace(os.sep, '/'); nm = os.path.basename(p)[:-10]; name = names[a[off[1], off[2], off[0]]] if off else None
        if off is None: say('no primary_offset')
        elif name == 'minecraft:air' or 'substitution' in name and 'tag' not in name: say(f'anchor block is {name}')
        c = at.get(off); d = c.get('blueprintDataProvider') if c else None
        if d is None: say(f'NOTE anchor {name} has no blueprintDataProvider')
        else:
            d = d[1]; g = lambda k: tuple(d[k][1][q][1] for q in 'xyz')
            if d['schematicName'][1] != nm: say(f"schematicName {d['schematicName'][1]}")
            if g('corner1') != tuple(-v for v in off): say(f"corner1 {g('corner1')} wants {tuple(-v for v in off)}")
            if g('corner2') != tuple(s-1-v for s, v in zip((sx, sy, sz), off)): say(f"corner2 {g('corner2')}")
            if 'tag' not in name:
                if c.get('path', ('', None))[1] != rel: say(f"path {c.get('path')} wants {rel}")
            tags = collections.Counter(m[1]['tagName'][1] for q in d['posTagMap'][2] for m in q[1]['tagNameList'][2])
            if tags['groundlevel'] != 1 and 'quarryshaft' not in rel: say(f"{tags['groundlevel']} groundlevel tags")
            for q in d['posTagMap'][2]:
                w = tuple(q[1]['tagPos'][1][k][1]+v for k, v in zip('xyz', off))
                if not all(0 <= v < s for v, s in zip(w, (sx, sy, sz))): say(f'tag outside the file at {w}')
        if n['name'][1] != 'US Military Base/'+rel: say(f"name {n['name'][1]}")
        dup = [k for k, v in collections.Counter(repr(q) for q in pal).items() if v > 1]
        if dup: say(f'{len(dup)} double palette entries')
    return bad, N, len(pal)
if __name__ == '__main__':
    root = sys.argv[1].rstrip('/'); mx = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 0; ours = '-ours' in sys.argv
    fs = sorted(glob.glob(root+'/**/*.blueprint', recursive=True))
    if mx and len(fs) > mx: random.seed(1); fs = sorted(random.sample(fs, mx))
    tot = 0; big = 0; msgs = collections.Counter(); ex = {}; nbad = 0
    for p in fs:
        try: b, N, m = check(p, root, ours)
        except Exception as e: b, N, m = [f'EXCEPTION {type(e).__name__}: {e}'], 0, 0
        tot += N; big = max(big, m); nbad += any(not q.startswith('NOTE') for q in b)
        for q in b: k = q if ours else ''.join(ch for ch in q if not ch.isdigit()); msgs[k] += 1; ex.setdefault(k, os.path.relpath(p, root))
    print(f'{len(fs)} files, {tot} blocks, largest palette {big}, {nbad} files with a problem')
    for k, v in msgs.most_common(40): print(f'  {v}x {k}   e.g. {ex[k]}')
