"""Guard tower (hut block blockhutguardtower), levels 1-5: the airbase guard tower with a guard room between its legs.

5 x 5 on four spruce-log legs. The guard room (bed, hut block, ladder) fills the ground floor at every level;
the lookout platform sits on the room at level 1 and climbs with every level: y 4 / 6 / 7 / 8 / 9.
Level 3 is the tower as it stands on the airbase (platform at 7, roof at 12).
"""
from canvas import Canvas, AIR
import kit
from kit import P, B

G = 0
PLATFORM = {1: 4, 2: 6, 3: 7, 4: 8, 5: 9}
CEILING = 4


def build(level):
    c = Canvas()
    p = PLATFORM[level]
    roof = p + 5
    # site: stone-brick footing 5 x 5 inside a 1-wide apron, air above up to the roof rim
    kit.ground(c, -1, -1, 5, 5, G, P['apron'], clear=roof + 1)
    c.fill((0, G, 0), (4, G, 4), P['heavy'])

    # guard room between the legs
    kit.walls(c, 0, 0, 4, 4, G + 1, 3)
    c.fill((1, G + 1, 1), (3, G + 3, 3), AIR)
    c.fill((0, G + CEILING, 0), (4, G + CEILING, 4), P['plank'])
    kit.door(c, 2, G + 1, 4, 'north')
    c.set(0, G + 2, 2, P['glass'])
    c.set(4, G + 2, 2, P['glass'])
    kit.bed(c, 1, G + 1, 2, 'north')                 # foot (1,1,2), head (1,1,1) in the north-west corner
    kit.hut(c, 3, G + 1, 3, 'guardtower', facing='north')
    kit.barrel(c, 3, G + 1, 1)
    kit.lantern(c, 3, G + 3, 2)                      # hangs from the ceiling

    # legs, platform, rail, roof
    for x in (0, 4):
        for z in (0, 4):
            c.fill((x, G + 1, z), (x, roof - 1, z), B(P['log'], axis='y'))
    c.fill((0, p, 0), (4, p, 4), P['plank'])
    for a in (1, 2, 3):
        for x, z in ((a, 0), (a, 4), (0, a), (4, a)):
            c.set(x, p + 1, z, P['dark'])
    c.fill((0, roof, 0), (4, roof, 4), P['dark'])
    for x in range(-1, 6):
        for z in range(-1, 6):
            if x in (-1, 5) or z in (-1, 5):
                c.set(x, roof, z, B(P['dark_slab'], type='top'))

    # ladder on the inside of the north wall, through the ceiling and the platform, backed by planks above the room
    c.fill((2, G + CEILING, 0), (2, p, 0), P['plank'])
    kit.ladder(c, 2, G + 1, p, 1, 'south')
    c.fill((2, p + 1, 1), (2, p + 2, 1), AIR)

    # light over the platform: a hanging lantern, from level 4 a sea lantern set into the roof
    if level >= 4:
        c.set(2, roof, 2, P['light'])
    else:
        kit.lantern(c, 2, roof - 1, 2)
    if level >= 5:      # aerial on the roof
        c.set(2, roof + 1, 2, P['trim_wall'])
        c.set(2, roof + 2, 2, P['trim_wall'])
        c.set(2, roof + 3, 2, B('minecraft:lightning_rod', facing='up'))
    return c


BUILDINGS = [
    {'name': 'guardtower', 'hut': 'guardtower', 'dir': 'military', 'levels': 5, 'build': build, 'title': 'Guard Tower'},
]
