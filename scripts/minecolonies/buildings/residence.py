"""Crew quarters (MineColonies residence, hut block blockhutcitizen), levels 1-5.

The airbase barracks hut turned gable end to the front: 9 wide, the door in the south gable, and one bay
(2 blocks) longer to the north with every level: 7 / 9 / 11 / 13 / 15 deep, 1 / 2 / 3 / 4 / 5 beds.
The front never changes, so an upgrade only moves the back wall and adds roof.
"""
from canvas import Canvas, AIR
import kit
from kit import P, B

X0, X1 = 0, 8          # outer wall lines, west / east
ZF = 0                 # front (south) wall line; the building runs north into negative z
G = 0                  # floor / ground layer
WALL_H = 4             # y 1..4: one base course + three wall courses, like the airbase barracks
BEDS = [('w', -3), ('e', -3), ('w', -7), ('e', -7), ('w', -11)]   # side, z of the bed
SIDE_WINDOWS = [-3, -7, -11]                                       # each window covers z and z-1


def build(level):
    c = Canvas()
    depth = 5 + 2 * level
    zb = ZF - (depth - 1)                      # back wall line
    # site: apron 1 wide around (2 deep in front), everything above cleared
    kit.ground(c, X0 - 1, zb - 1, X1 + 1, ZF + 2, G, P['apron'], clear=8)
    kit.room(c, X0, zb, X1, ZF, G, WALL_H)
    kit.gable_roof(c, X0, zb, X1, ZF, G + WALL_H + 1, ridge='z')

    # front: door in the middle, porch lantern under the ridge overhang
    kit.door(c, 4, G + 1, ZF, 'north')
    kit.lantern(c, 4, G + 6, ZF + 1)
    # windows: 2 x 2 gray glass, one row above the base course
    for z in SIDE_WINDOWS:
        if z - 1 >= zb + 2:
            for x in (X0, X1):
                kit.window(c, x, G + 2, z - 1, 'z')
    for x in (2, 5):
        kit.window(c, x, G + 2, zb, 'x')

    # hut block just inside, left of the door
    kit.hut(c, 2, G + 1, ZF - 1, 'citizen', facing='north')

    # beds with a footlocker each; head against the side wall
    for side, z in BEDS[:level]:
        if side == 'w':
            kit.bed(c, 2, G + 1, z, 'west')
            kit.barrel(c, 1, G + 1, z - 1)
        else:
            kit.bed(c, 6, G + 1, z, 'east')
            kit.barrel(c, 7, G + 1, z - 1)
    # the next free bed space holds a table and a seat until a bed takes it
    if level < 5:
        side, z = BEDS[level]
        tx, sx, look = (1, 2, 'west') if side == 'w' else (7, 6, 'east')
        kit.table(c, tx, G + 1, z)
        kit.stool(c, sx, G + 1, z, look)
        kit.table(c, tx, G + 1, z - 1)
    else:
        kit.table(c, 7, G + 1, -11)
        kit.table(c, 7, G + 1, -12)
        kit.stool(c, 6, G + 1, -11, 'east')
        kit.stool(c, 6, G + 1, -12, 'east')
        c.set(7, G + 1, -13, P['bookshelf'])
    kit.chest(c, 6, G + 1, ZF - 1, 'north')
    c.fill((4, G + 1, ZF - 2), (4, G + 1, zb + 2), P['carpet_g'])      # runner down the aisle

    # light: hanging lanterns under the ridge (levels 1-2), sea lanterns set into the ridge from level 3
    for z in range(-2, zb, -4):
        if level >= 3:
            c.set(4, G + 7, z, P['light'])
        else:
            kit.lantern(c, 4, G + 6, z)
    return c


BUILDINGS = [
    {'name': 'residence', 'hut': 'citizen', 'type': 'minecolonies:residence', 'dir': 'fundamentals',
     'levels': 5, 'build': build, 'title': 'Crew Quarters'},
]
