"""Airfield decorations cut straight out of the airbase template, plus kit-made base furniture.

Anchors sit one layer above the pavement (y = 1): the build tool puts the anchor on top of the clicked block, so the
pavement layer replaces the top terrain block (docs/minecolonies/R1-mechanics.md C2).

Decorations have no hut block: builders put them up as plain structures (Decorations tab of the build tool).
Every part keeps the template's ground layer as its own y = 0 (pavement) and stands on solid-ground placeholders.
"""
import airbase
from canvas import Canvas, AIR, KEEP, SOLID
import kit
from kit import P, B

# name, title, template box (x0, x1, z0, z1), anchor in crop coordinates (x, y, z) on the ground layer
CROPS = [
    ('airbase_hangar', 'Aircraft hangar (37 x 49, arched roof, open front)', (149, 187, 101, 151), (19, 1, 1)),
    ('airbase_controltower', 'Control tower', (232, 246, 102, 116), (7, 1, 2)),
    ('airbase_opshut', 'Operations hut (17 x 10)', (231, 249, 119, 130), (9, 1, 1)),
    ('airbase_motorpool', 'Motor pool (two open bays)', (230, 250, 131, 149), (10, 1, 16)),
    ('airbase_barracks', 'Barracks hut (27 x 9, 15 beds)', (251, 279, 112, 122), (14, 1, 1)),
    ('airbase_fueltank', 'Fuel tank', (286, 293, 114, 120), (0, 1, 3)),
    ('airbase_fuelfarm', 'Fuel farm (four tanks)', (282, 306, 113, 131), (0, 1, 9)),
    ('airbase_bunker', 'Ammunition bunker', (282, 294, 134, 148), (6, 1, 14)),
    ('airbase_bunkers', 'Ammunition bunkers (pair)', (282, 307, 134, 148), (13, 1, 14)),
    ('airbase_guardtower', 'Guard tower (decoration, no guard)', (142, 148, 77, 83), (3, 1, 6)),
    ('airbase_helipad', 'Helipad with lights', (254, 304, 78, 108), (25, 1, 30)),
    ('airbase_gate', 'Gate with guard hut', (232, 258, 156, 162), (11, 1, 5)),
]


def _crop(box, anchor):
    def build():
        c = airbase.crop(*box)
        c.hut = anchor
        return c
    return build


def flagpole():
    c = Canvas()
    kit.ground(c, -1, -1, 1, 1, 0, clear=0)
    kit.flagpole(c, 0, 0, 0, h=10)
    for y in range(1, 13):
        for x in range(-1, 7):
            c.set(x, y, 0, AIR, over=False)
    c.hut = (0, 1, 0)
    return c


def floodlight():
    c = Canvas()
    kit.foundation(c, 0, 0, 0, 0, 0)
    kit.floodlight(c, 0, 0, 0, h=8)
    c.hut = (0, 1, 0)
    return c


def fence_straight(n=9):
    def build():
        c = Canvas()
        kit.foundation(c, 0, 0, n - 1, 0, 0)
        c.fill((0, 0, 0), (n - 1, 0, 0), P['heavy'])
        kit.fence_run(c, 0, 0, n - 1, 0, 0, height=3, post_every=4)
        c.hut = (n // 2, 1, 0)
        return c
    return build


def fence_corner():
    c = Canvas()
    kit.foundation(c, 0, 0, 4, 0, 0)
    kit.foundation(c, 0, 0, 0, 4, 0)
    c.fill((0, 0, 0), (4, 0, 0), P['heavy'])
    c.fill((0, 0, 0), (0, 0, 4), P['heavy'])
    kit.fence_run(c, 0, 0, 4, 0, 0, height=3, post_every=4)
    kit.fence_run(c, 0, 0, 0, 4, 0, height=3, post_every=4)
    c.hut = (0, 1, 0)
    return c


def fence_gate():
    """7-wide fence piece with a 3-wide opening closed by iron-bar leaves replaced with spruce fence gates."""
    c = Canvas()
    kit.foundation(c, 0, 0, 6, 0, 0)
    c.fill((0, 0, 0), (6, 0, 0), P['heavy'])
    c.fill((2, 0, 0), (4, 0, 0), P['road'])
    for x in (0, 6):
        c.fill((x, 1, 0), (x, 4, 0), P['trim'])
    for x in (1, 5):
        c.fill((x, 1, 0), (x, 4, 0), P['trim'])
    for x in (2, 3, 4):
        c.set(x, 1, 0, B(P['gate'], facing='south'))
        c.fill((x, 2, 0), (x, 3, 0), AIR)
        c.set(x, 4, 0, B(P['trim_slab'], type='top'))
    kit.lantern(c, 1, 5, 0, hanging=False)
    kit.lantern(c, 5, 5, 0, hanging=False)
    c.hut = (3, 1, 0)
    return c


def road_straight(n=6, width=5):
    """Narrow base road (gray concrete). Centre marks 3 on / 3 off like the airbase's perimeter road, so pieces of 6
    join without a break in the rhythm."""
    def build():
        c = Canvas()
        kit.foundation(c, 0, 0, width - 1, n - 1, 0, depth=1)
        c.fill((0, 0, 0), (width - 1, 0, n - 1), P['road'])
        mid = width // 2
        for z in range(n):
            if z % 6 < 3:
                c.set(mid, 0, z, P['line'])
        c.fill((0, 1, 0), (width - 1, 3, n - 1), AIR)
        c.hut = (mid, 1, 0)
        return c
    return build


def main_road(n=6, step=False):
    """The wide base road (as the road from the airbase gate to the yard): 9 wide polished deepslate between smooth
    stone kerbs = 11, yellow centre marks 3 on / 3 off. step=True: the road drops one block towards +z in two half-slab
    steps (the middle third of the piece lies half a block lower)."""
    def build():
        c = Canvas()
        kit.foundation(c, 0, 0, 10, n - 1, -1 if step else 0, depth=1)
        third = n // 3
        for z in range(n):
            phase = 0 if not step else (0 if z < third else 1 if z < 2 * third else 2)
            for x in range(11):
                kerb = x in (0, 10)
                block = P['apron'] if kerb else (P['line'] if x == 5 and z % 6 < 3 and not step else P['trim'])
                slab_id = P['apron_slab'] if kerb else P['trim_slab']
                if phase == 0:
                    c.set(x, 0, z, block)
                    if step:
                        c.set(x, -1, z, P['heavy'])
                elif phase == 1:
                    c.set(x, 0, z, B(slab_id, type='bottom'))
                    c.set(x, -1, z, P['heavy'])
                else:
                    c.set(x, 0, z, AIR)
                    c.set(x, -1, z, block)
        c.fill((0, 1, 0), (10, 4, n - 1), AIR)
        c.hut = (5, 1, 0)
        return c
    return build


def road_cross(width=5):
    c = Canvas()
    n = width + 4
    kit.foundation(c, 0, 0, n - 1, n - 1, 0, depth=1)
    for x in range(n):
        for z in range(n):
            if 2 <= x < 2 + width or 2 <= z < 2 + width:
                c.set(x, 0, z, P['road'])
                c.fill((x, 1, z), (x, 3, z), AIR)
    c.hut = (n // 2, 1, n // 2)
    return c


def jersey_barriers(n=7):
    def build():
        c = Canvas()
        kit.foundation(c, 0, 0, n - 1, 0, 0, depth=1)
        for x in range(n):
            c.set(x, 1, 0, B('minecraft:smooth_stone_slab', type='double') if x % 3 == 2 else P['pad'])
        c.hut = (n // 2, 1, 0)
        return c
    return build


def windsock():
    c = Canvas()
    kit.foundation(c, 0, 0, 0, 0, 0)
    c.fill((0, 1, 0), (0, 5, 0), P['fence'])
    for i, col in enumerate((P['wool_o'], P['wool_w'], P['wool_o'], P['wool_w'])):
        c.set(1 + i, 6, 0, col)
    c.set(0, 6, 0, P['fence'])
    c.hut = (0, 1, 0)
    return c


DECORATIONS = [
    {'name': name, 'title': title, 'dir': 'decorations/airfield', 'build': _crop(box, anchor)}
    for name, title, box, anchor in CROPS
] + [
    {'name': 'base_flagpole', 'title': 'Flagpole with the Stars and Stripes', 'dir': 'decorations/base', 'build': flagpole},
    {'name': 'base_floodlight', 'title': 'Floodlight mast', 'dir': 'decorations/base', 'build': floodlight},
    {'name': 'base_windsock', 'title': 'Windsock', 'dir': 'decorations/base', 'build': windsock},
    {'name': 'base_barriers', 'title': 'Concrete barriers', 'dir': 'decorations/base', 'build': jersey_barriers()},
    {'name': 'fence_straight', 'title': 'Perimeter fence, 9 long', 'dir': 'walls/fence', 'build': fence_straight(9)},
    {'name': 'fence_corner', 'title': 'Perimeter fence corner', 'dir': 'walls/fence', 'build': fence_corner},
    {'name': 'fence_gate', 'title': 'Perimeter fence gate', 'dir': 'walls/fence', 'build': fence_gate},
    {'name': 'road_straight', 'title': 'Base road, 5 wide, 6 long', 'dir': 'infrastructure/roads', 'build': road_straight(6)},
    {'name': 'main_road', 'title': 'Main road, 11 wide with kerbs, 6 long', 'dir': 'infrastructure/roads', 'build': main_road(6)},
    {'name': 'main_road_step', 'title': 'Main road, one block down over 6', 'dir': 'infrastructure/roads',
     'build': main_road(6, step=True)},
    {'name': 'road_cross', 'title': 'Base road crossing', 'dir': 'infrastructure/roads', 'build': road_cross},
]
