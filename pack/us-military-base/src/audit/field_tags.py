"""For each plantation field: work tags, the block under the tag, the block where the plant grows, and what the module of MineColonies wants there.
usage: field_tags.py <pack folder>..."""
import sys, glob, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tags_dump import info
WORK = {'sugar': ('up', 20), 'cactus': ('up', 20), 'bamboo': ('up', 20), 'twistv_vine': ('up', 20), 'kelp': ('up', 20), 'glowb_vine': ('down', 20), 'weepv_vine': ('down', 20),
        'cocoa': ('side', 20), 'vine': ('at', 20), 'crimsonp_ground': ('up', 121), 'warpedp_ground': ('up', 121), 'seagrass': ('up', 121), 'seapickle': ('up', 10)}
FIELD = {'sugar': 'sugar_field', 'cactus': 'cactus_field', 'bamboo': 'bamboo_field', 'twistv_vine': 'twistv_field', 'kelp': 'kelp_field', 'glowb_vine': 'glowb_field', 'weepv_vine': 'weepv_field', 'cocoa': 'cocoa_field', 'vine': 'vine_field',
         'crimsonp_ground': 'crimsonp_field', 'warpedp_ground': 'warpedp_field', 'seagrass': 'seagrass_field', 'seapickle': 'seapickle_field'}
for root in sys.argv[1:]:
    print('##', os.path.basename(root.rstrip('/')))
    for p in sorted(glob.glob(root+'/**/*.blueprint', recursive=True)):
        n, (W, H, D), g, pal, st, off, te, tags = info(p)
        if not off or pal[g[off[1], off[2], off[0]]] != 'minecolonies:blockhutplantationfield': continue
        def at(x, y, z):
            if not (0 <= x < W and 0 <= y < H and 0 <= z < D): return 'OUTSIDE'
            i = g[y, z, x]; return pal[i].split(':')[1]+('*' if st[i].get('waterlogged') == 'true' else '')
        for w, (how, mx) in WORK.items():
            if w not in tags and FIELD[w] not in tags: continue
            on, pl = collections.Counter(), collections.Counter()
            for t in tags[w]:
                x, y, z = (a+b for a, b in zip(t, off)); on[at(x, y, z)] += 1
                for dx, dy, dz in {'up': [(0, 1, 0)], 'down': [(0, -1, 0)], 'at': [], 'side': [(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)]}[how]: pl[at(x+dx, y+dy, z+dz)] += 1
            print(f'{os.path.relpath(p, root)[:-10]:45} {w:16} tags {len(tags[w]):3} max {mx:3} fieldtag {FIELD[w] in tags} on {dict(on)} plant {how} {dict(pl)}')
