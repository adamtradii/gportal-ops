"""Airfield decorations cut straight out of the airbase template, plus kit-made base furniture.

Decorations have no hut block: builders put them up as plain structures (Decorations tab of the build tool).
Every part keeps the template's ground layer as its own y = 0 (pavement) and stands on solid-ground placeholders.
"""
import airbase
from canvas import Canvas, AIR, KEEP, SOLID
import kit
from kit import P, B

# name, title, template box (x0, x1, z0, z1), anchor in crop coordinates (x, y, z) on the ground layer
CROPS = [
    ('airbase_hangar', 'Aircraft hangar (37 x 48, arched roof)', (148, 188, 100, 151), (20, 0, 2)),
    ('airbase_controltower', 'Control tower with radar', (230, 248, 100, 118), (9, 0, 18)),
    ('airbase_hq', 'Headquarters block (flat roof)', (231, 255, 129, 150), (12, 0, 21)),
    ('airbase_barracks', 'Barracks hut (27 x 9, 15 beds)', (249, 281, 110, 124), (16, 0, 14)),
    ('airbase_fueltank', 'Fuel tank', (285, 293, 113, 121), (0, 0, 4)),
    ('airbase_fuelfarm', 'Fuel farm (4 tanks)', (282, 307, 112, 132), (0, 0, 10)),
    ('airbase_bunker', 'Ammunition bunker', (283, 293, 137, 150), (5, 0, 13)),
    ('airbase_guardtower', 'Guard tower (decoration, no guard)', (141, 149, 76, 84), (4, 0, 8)),
    ('airbase_helipad', 'Helipad with lights', (254, 305, 78, 109), (26, 0, 31)),
    ('airbase_gate', 'Rear gate with guard hut', (236, 252, 154, 163), (8, 0, 9)),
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
    c.hut = (0, 0, 0)
    return c


def floodlight():
    c = Canvas()
    kit.foundation(c, 0, 0, 0, 0, 0)
    kit.floodlight(c, 0, 0, 0, h=8)
    c.hut = (0, 0, 0)
    return c


def fence_straight(n=9):
    def build():
        c = Canvas()
        kit.foundation(c, 0, 0, n - 1, 0, 0)
        c.fill((0, 0, 0), (n - 1, 0, 0), P['heavy'])
        kit.fence_run(c, 0, 0, n - 1, 0, 0, height=3, post_every=4)
        c.hut = (n // 2, 0, 0)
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
    c.hut = (0, 0, 0)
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
    c.hut = (3, 0, 0)
    return c


def road_straight(n=9, width=5):
    def build():
        c = Canvas()
        kit.foundation(c, 0, 0, width - 1, n - 1, 0, depth=1)
        c.fill((0, 0, 0), (width - 1, 0, n - 1), P['road'])
        mid = width // 2
        for z in range(n):
            if z % 4 in (0, 1):
                c.set(mid, 0, z, P['line'])
        c.fill((0, 1, 0), (width - 1, 3, n - 1), AIR)
        c.hut = (mid, 0, 0)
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
    c.hut = (n // 2, 0, n // 2)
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
    {'name': 'road_straight', 'title': 'Base road, 9 long', 'dir': 'infrastructure/roads', 'build': road_straight(9)},
    {'name': 'road_cross', 'title': 'Base road crossing', 'dir': 'infrastructure/roads', 'build': road_cross},
]
