"""Print anchor block, offset, size, ground tag and position tags of each file. usage: tags_dump.py <folder> [filter]"""
import sys, glob, os, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nbtread import load
def grid(n):
    W, H, D = (n[k][1] for k in ('size_x', 'size_y', 'size_z')); ia = n['blocks'][1] & 0xffffffff
    a = np.empty(len(ia)*2, np.int64); a[0::2] = ia >> 16; a[1::2] = ia & 0xffff
    return W, H, D, a[:W*H*D].reshape(H, D, W)
def info(p):
    n = load(p); W, H, D, g = grid(n); pal = [x[1]['Name'][1] for x in n['palette'][2]]; st = [{k: v[1] for k, v in x[1].get('Properties', ('cmp', {}))[1].items()} for x in n['palette'][2]]
    o = n['optional_data'][1]['structurize'][1]['primary_offset'][1] if 'optional_data' in n else None
    off = tuple(o[k][1] for k in 'xyz') if o else None; te = {tuple(t[1][k][1] for k in 'xyz'): t[1] for t in n['tile_entities'][2]}
    tags = collections.defaultdict(list); t = te.get(off)
    if t and 'blueprintDataProvider' in t and 'posTagMap' in t['blueprintDataProvider'][1]:
        for q in t['blueprintDataProvider'][1]['posTagMap'][2]:
            for m in q[1]['tagNameList'][2]: tags[m[1]['tagName'][1]].append(tuple(q[1]['tagPos'][1][k][1] for k in 'xyz'))
    return n, (W, H, D), g, pal, st, off, te, tags
if __name__ == '__main__':
    for p in sorted(glob.glob(sys.argv[1]+'/**/*.blueprint', recursive=True)):
        if len(sys.argv) > 2 and sys.argv[2] not in p: continue
        n, s, g, pal, st, off, te, tags = info(p)
        print(p[len(sys.argv[1]):], s, 'off', off, pal[g[off[1], off[2], off[0]]] if off else None, {k: (v if len(v) < 5 else str(len(v))+'x e.g. '+str(v[0])) for k, v in sorted(tags.items())})
