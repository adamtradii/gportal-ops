"""The airbase template (data/military_airbase.nbt, 457 x 35 x 164, all vanilla) as a source of ready-made parts.

Template axes: x 0..456, y 0..34 (y 0 = the surface layer: grass or pavement), z 0..163.
crop() returns a Canvas whose ground layer is y = 0 and whose origin is the crop's (x0, z0) corner.
"""
import os

import nbtio
from canvas import Canvas, AIR, KEEP, SOLID, fmt

HERE = os.path.dirname(os.path.abspath(__file__))
_CACHE = {}


def load():
    if 'blocks' not in _CACHE:
        root = nbtio.load(os.path.join(HERE, 'data', 'military_airbase.nbt'))
        pal = [fmt(str(p['Name']), {k: str(v) for k, v in p.get('Properties', {}).items()}) for p in root['palette']]
        blocks = {}
        for b in root['blocks']:
            x, y, z = (int(v) for v in b['pos'])
            blocks[(x, y, z)] = pal[int(b['state'])]
        _CACHE['blocks'] = blocks
        _CACHE['size'] = tuple(int(v) for v in root['size'])
    return _CACHE['blocks']


NATURAL = ('minecraft:grass_block', 'minecraft:dirt')


# froglights need frogs and magma cubes; the airbase's own sea lanterns stand in for them in colony blueprints
SURVIVAL_SWAP = {'minecraft:ochre_froglight': 'minecraft:sea_lantern', 'minecraft:verdant_froglight': 'minecraft:sea_lantern',
                 'minecraft:pearlescent_froglight': 'minecraft:sea_lantern'}


def crop(x0, x1, z0, z1, y0=0, y1=34, keep_natural=True, clear_above_paved=True, foundation=2, swap=SURVIVAL_SWAP):
    """Cut a box out of the template.

    keep_natural: grass/dirt of the surface layer becomes KEEP (the builder leaves the terrain alone there).
    clear_above_paved: empty cells above a paved surface cell become AIR up to the highest block of the crop
    (so the part can be built into a hillside); above natural ground they stay unset (KEEP on export).
    foundation: layers of solid-ground placeholder under every paved surface cell."""
    src = load()
    c = Canvas()
    top = y0
    for (x, y, z), st in src.items():
        if x0 <= x <= x1 and z0 <= z <= z1 and y0 <= y <= y1:
            top = max(top, y)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            surf = src.get((x, 0, z))
            natural = surf is None or surf.split('[', 1)[0] in NATURAL
            col_has_block = any((x, y, z) in src for y in range(max(1, y0), y1 + 1))
            for y in range(y0, min(y1, top) + 1):
                st = src.get((x, y, z))
                p = (x - x0, y - y0, z - z0)
                if st is not None:
                    if y == 0 and natural and keep_natural:
                        if col_has_block:
                            c.blocks[p] = c.reg.norm(SOLID)
                        continue
                    if swap and st.split('[', 1)[0] in swap:
                        st = swap[st.split('[', 1)[0]]
                    c.blocks[p] = c.reg.norm(st)
                elif y > 0 and clear_above_paved and (not natural or col_has_block):
                    c.blocks[p] = AIR
            if foundation and y0 == 0 and (not natural or col_has_block):
                for d in range(1, foundation + 1):
                    c.blocks[(x - x0, -d, z - z0)] = c.reg.norm(SOLID)
    c.ground_y = 0
    return c


# ---- text viewer: python3 airbase.py L x0 x1 z0 z1 y0 y1 | X x z0 z1 [y0 y1] | Z z x0 x1 [y0 y1] | find <block> -------
_CH = {'gray_concrete': '#', 'grass_block': ',', 'light_gray_concrete': '=', 'white_concrete': 'W', 'smooth_stone': 's',
       'green_concrete': 'G', 'polished_andesite': 'a', 'polished_deepslate': 'D', 'iron_bars': '|', 'green_terracotta': 'T',
       'stone_bricks': 'B', 'yellow_concrete': 'Y', 'spruce_planks': 'p', 'cyan_terracotta': 'C', 'gray_stained_glass': 'g',
       'polished_deepslate_slab': '_', 'sea_lantern': '*', 'red_concrete': 'R', 'ochre_froglight': 'o', 'spruce_log': 'L',
       'dark_oak_planks': 'k', 'light_blue_stained_glass': 'b', 'dark_oak_slab': '-', 'black_concrete': 'K',
       'verdant_froglight': 'v', 'pearlescent_froglight': 'q', 'iron_block': 'I', 'barrel': 'U', 'green_bed': 'Z',
       'ladder': 'H', 'polished_deepslate_wall': 'i', 'lantern': 'l', 'spruce_fence': 'f', 'spruce_door': 'd',
       'iron_door': 'e', 'stone_button': '.', 'polished_blackstone_stairs': 'S', 'crafting_table': 'c', 'chest': 'h',
       'bookshelf': 'O', 'smithing_table': 'm', 'orange_wool': 'w', 'white_wool': 'x', 'smooth_stone_slab': '~',
       'cartography_table': 't', 'red_wool': 'r', 'lectern': 'j', 'dark_oak_stairs': '/', 'stonecutter': 'u', 'anvil': 'n',
       'blast_furnace': 'F', 'lightning_rod': '!'}


def _ch(st):
    if st is None:
        return ' '
    return _CH.get(st.split('[', 1)[0].split(':', 1)[1], '?')


def _main(a):
    b = load()
    if a[0] == 'L':
        x0, x1, z0, z1, y0, y1 = map(int, a[1:7])
        for y in range(y0, y1 + 1):
            rows = [''.join(_ch(b.get((x, y, z))) for x in range(x0, x1 + 1)) for z in range(z0, z1 + 1)]
            if any(r.strip() for r in rows):
                print('--- y=%d  (x %d..%d left to right, z %d..%d top to bottom)' % (y, x0, x1, z0, z1))
                print('\n'.join(rows))
    elif a[0] == 'X':
        x, z0, z1 = map(int, a[1:4])
        y0, y1 = (int(a[4]), int(a[5])) if len(a) > 5 else (0, 34)
        print('=== section x=%d (z %d..%d left to right)' % (x, z0, z1))
        for y in range(y1, y0 - 1, -1):
            r = ''.join(_ch(b.get((x, y, z))) for z in range(z0, z1 + 1))
            if r.strip():
                print('%2d %s' % (y, r))
    elif a[0] == 'Z':
        z, x0, x1 = map(int, a[1:4])
        y0, y1 = (int(a[4]), int(a[5])) if len(a) > 5 else (0, 34)
        print('=== section z=%d (x %d..%d left to right)' % (z, x0, x1))
        for y in range(y1, y0 - 1, -1):
            r = ''.join(_ch(b.get((x, y, z))) for x in range(x0, x1 + 1))
            if r.strip():
                print('%2d %s' % (y, r))
    elif a[0] == 'find':
        pts = sorted(p for p, st in b.items() if st.split('[', 1)[0].endswith(a[1]))
        print(len(pts), 'x', a[1], pts[:40])
    elif a[0] == 'at':
        print(b.get(tuple(map(int, a[1:4]))))
    print('legend: ' + ' '.join('%s=%s' % (v, k) for k, v in _CH.items()))


if __name__ == '__main__':
    import sys
    _main(sys.argv[1:])
