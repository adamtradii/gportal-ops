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


def crop(x0, x1, z0, z1, y0=0, y1=34, keep_natural=True, clear_above_paved=True, foundation=2):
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
                    c.blocks[p] = c.reg.norm(st)
                elif y > 0 and clear_above_paved and (not natural or col_has_block):
                    c.blocks[p] = AIR
            if foundation and y0 == 0 and (not natural or col_has_block):
                for d in range(1, foundation + 1):
                    c.blocks[(x - x0, -d, z - z0)] = c.reg.norm(SOLID)
    c.ground_y = 0
    return c
