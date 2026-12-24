"""Cells that behave badly when a builder places them: falling blocks without support, open water, single racks side by side, blocks that need support from the ground.
usage: special.py <pack folder>"""
import sys, glob, os, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tags_dump import info
SUB = ('structurize:blocksubstitution', 'structurize:blocksolidsubstitution', 'structurize:blockfluidsubstitution', 'structurize:blocktagsubstitution')
OPEN = ('torch', 'fence', 'wall', 'pane', 'bars', 'carpet', 'sign', 'button', 'lever', 'ladder', 'rail', 'lantern', 'chain', 'door', 'plate', 'banner', 'rod', 'flower', 'sapling')
root = sys.argv[1].rstrip('/'); out = collections.defaultdict(list); cnt = collections.Counter()
for p in sorted(glob.glob(root+'/**/*.blueprint', recursive=True)):
    n, (W, H, D), g, pal, st, off, te, tags = info(p); rel = os.path.relpath(p, root)[:-10]
    air = [b in ('minecraft:air', 'minecraft:cave_air') for b in pal]
    fall = [b.split(':')[1] in ('sand', 'red_sand', 'gravel', 'anvil', 'chipped_anvil', 'damaged_anvil', 'dragon_egg', 'suspicious_sand', 'suspicious_gravel', 'scaffolding', 'pointed_dripstone') or b.endswith('concrete_powder') for b in pal]
    water = [b in ('minecraft:water', 'minecraft:flowing_water') for b in pal]; rack = [b == 'minecolonies:blockminecoloniesrack' for b in pal]
    for y, z, x in np.argwhere(np.isin(g, [i for i, v in enumerate(fall) if v])):
        cnt['falling '+pal[g[y, z, x]]] += 1; b = pal[g[y-1, z, x]] if y else None
        if b is None: out['falling block on the lowest layer, stands on whatever is there'].append((rel, pal[g[y, z, x]], (int(x), int(y), int(z))))
        elif b in ('minecraft:air', 'structurize:blocksubstitution', 'minecraft:water') or any(k in b for k in OPEN): out['falling block over '+b].append((rel, pal[g[y, z, x]], (int(x), int(y), int(z))))
    for y, z, x in np.argwhere(np.isin(g, [i for i, v in enumerate(water) if v])):
        cnt['water'] += 1
        for nm, dx, dy, dz in (('side', 1, 0, 0), ('side', -1, 0, 0), ('side', 0, 0, 1), ('side', 0, 0, -1), ('below', 0, -1, 0)):
            a, b, c = x+dx, y+dy, z+dz
            if not (0 <= a < W and 0 <= c < D): out['water at the edge of the file'].append((rel, (int(x), int(y), int(z)))); continue
            if b < 0: out['water on the lowest layer'].append((rel, (int(x), int(y), int(z)))); continue
            q = pal[g[b, c, a]]; s = st[g[b, c, a]]
            if water[g[b, c, a]] or s.get('waterlogged') == 'true': continue
            if air[g[b, c, a]] or q in SUB[:1]+SUB[3:] or any(k in q for k in ('torch', 'carpet', 'sign', 'button', 'lever', 'ladder', 'rail', 'plate', 'flower', 'sapling', 'sugar', 'short_grass')): out[f'water next to {q} ({nm})'].append((rel, (int(x), int(y), int(z))))
    for y, z, x in np.argwhere(np.isin(g, [i for i, v in enumerate(rack) if v and 'single' in st[i]['variant']])):
        for dx, dz in ((1, 0), (0, 1)):
            if x+dx < W and z+dz < D and rack[g[y, z+dz, x+dx]] and 'single' in st[g[y, z+dz, x+dx]]['variant']: out['two single racks side by side, game joins them'].append((rel, (int(x), int(y), int(z))))
print({k: v for k, v in cnt.most_common()})
for k, v in out.items():
    f = collections.Counter(q[0] for q in v); print(f'{len(v)}x {k} in {len(f)} files:', [(a, b) for a, b in f.most_common(12)], 'e.g.', v[0])
