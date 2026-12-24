"""Engineer Shop (MineColonies builder's hut, hut block blockhutbuilder), levels 1-5.

A small hangar-type shed (arched green roof, deepslate ribs, hazard-framed open front) that grows into the base's
combat-engineer workshop: benches along the west wall, MineColonies racks for building materials along the east wall,
a yellow centre line down the working aisle, and from level 4 a fenced material yard on the east side.

level   shed (outside)   walls  racks  adds
  1      9 x  9           3      2     bench (crafting table, stonecutter), two crates
  2      9 x 11           3      4     smithing table, more crates
  3     13 x 13           4      8     wider and higher shed, 5-wide door, roof lights, windows, planning desk
  4     13 x 17           4     12     material yard with gate, anvil, side door to the yard
  5     15 x 19           5     16     bigger shed and yard, office corner, yard floodlight
The front wall stays on z = 0 and the hut block stays just inside it, so every upgrade grows north and sideways.
"""
from canvas import Canvas, AIR
import kit
from kit import P, B

G = 0
MID = 4                                    # x of the centre line at every level
#          x0  x1  zb   wall rise door racks(cells along the wall, height)
LEVELS = {1: (0, 8, -8, 3, 3, 3, (2, 1)),
          2: (0, 8, -10, 3, 3, 3, (4, 1)),
          3: (-2, 10, -12, 4, 4, 5, (4, 2)),
          4: (-2, 10, -16, 4, 4, 5, (6, 2)),
          5: (-3, 11, -18, 5, 4, 5, (8, 2))}
HUT = (1, G + 1, -1)                       # just inside the front wall, west of the door


def build(level):
    x0, x1, zb, wall_h, rise, door_w, (rack_n, rack_h) = LEVELS[level]
    c = Canvas()
    shell = kit.shed_shell(c, x0, zb, x1, 0, G, wall_h=wall_h, rise=rise, door_w=door_w,
                           light=P['light'] if level >= 3 else None, front=3)
    crown = shell['crown']
    xw, xe = x0 + 1, x1 - 1                # inner cells along the west / east wall

    kit.hut(c, HUT[0], HUT[1], HUT[2], 'builder', facing='north')

    # light: lanterns under the crown at levels 1-2; from level 3 sea lanterns in the crown (shed_shell) plus
    # lanterns hung from the vault over both side aisles, so the benches and racks are lit as well
    if level < 3:
        for z in range(-2, zb, -4):
            kit.lantern(c, MID, crown - 1, z)
    else:
        for z in range(-3, zb + 1, -5):
            for x in (xw + 1, xe - 1):
                kit.arch_lantern(c, x0, x1, shell['spring'], rise, x, z)

    # east wall: racks for the building materials
    kit.rack_row(c, xe, G + 1, -3, 'north', rack_n, rack_h)

    # west wall: the work benches
    bench = [('crafting', -3), ('stonecutter', -4)]
    if level >= 2:
        bench.append(('smithing', -6))
    if level >= 3:
        bench += [('cartography', -8), ('lectern', -9)]
    if level >= 4:
        bench.append(('anvil', -11))
    for what, z in bench:
        if what == 'crafting':
            c.set(xw, G + 1, z, P['crafting'])
        elif what == 'stonecutter':
            c.set(xw, G + 1, z, B('stonecutter', facing='east'))
        elif what == 'smithing':
            c.set(xw, G + 1, z, B('smithing_table'))
        elif what == 'cartography':
            c.set(xw, G + 1, z, B('cartography_table'))
        elif what == 'lectern':
            c.set(xw, G + 1, z, B('lectern', facing='east', has_book=False, powered=False))
        elif what == 'anvil':
            c.set(xw, G + 1, z, B('anvil', facing='north'))

    # back wall: stock (empty barrels as crates, timber, cut stone)
    zs = zb + 1
    kit.barrel(c, xw, G + 1, zs)
    kit.barrel(c, xw + 1, G + 1, zs)
    if level >= 2:
        kit.barrel(c, xw, G + 2, zs)
        c.set(xe, G + 1, zs, B('spruce_log', axis='x'))
        c.set(xe - 1, G + 1, zs, B('spruce_log', axis='x'))
    if level >= 3:
        c.set(xe, G + 2, zs, B('spruce_log', axis='x'))
        for x in (MID - 1, MID, MID + 1):
            c.set(x, G + 1, zs, P['heavy'])
        c.set(MID, G + 2, zs, P['heavy'])

    # windows (2 x 2, one course above the base) once the walls are 4 high: west wall and back wall
    if level >= 3:
        kit.windows_row(c, zb + 2, -2, x0, G + 2, 'z', gap=3, margin=1)
        for x in (x0 + 2, x1 - 3):
            kit.window(c, x, G + 2, zb, 'x')

    if level >= 4:
        _yard(c, level, x1, zb)
    if level >= 5:
        # office corner in the north-west: desk, seat, shelf
        kit.table(c, xw + 1, G + 1, zb + 3)
        kit.table(c, xw + 2, G + 1, zb + 3)
        kit.stool(c, xw + 1, G + 1, zb + 4, 'north')
        c.set(xw, G + 1, zb + 3, P['bookshelf'])
        c.set(xw, G + 2, zb + 3, P['bookshelf'])
    return c


def _yard(c, level, x1, zb):
    """Fenced material yard against the east wall: light-gray pad, fence on three sides, a 2-wide gateway to the south,
    a door from the shed, piles of timber and stone, at level 5 a floodlight."""
    ya, yb = x1 + 1, x1 + (7 if level == 4 else 8)          # x range of the yard, the fence stands on yb
    zn, zs = zb + 1, -5                                     # z range, fences on zn and zs
    kit.ground(c, ya, zn, yb, zs, G, P['pad'], clear=5)
    kit.fence_run(c, ya, zn, yb, zn, G)
    kit.fence_run(c, yb, zn, yb, zs, G)
    kit.fence_run(c, ya, zs, yb, zs, G)
    for x in (ya, yb):                                      # full posts where the fence meets the wall / at the corner
        for z in (zn, zs):
            c.fill((x, G + 1, z), (x, G + 4, z), P['trim'])
    # gateway in the south fence
    gx = ya + 2
    for x in (gx, gx + 1):
        c.fill((x, G + 1, zs), (x, G + 4, zs), AIR)
        c.set(x, G, zs, P['road'])
    for x in (gx - 1, gx + 2):
        c.fill((x, G + 1, zs), (x, G + 4, zs), P['trim'])
    # paved link from the gateway to the front apron
    kit.ground(c, gx, zs + 1, gx + 1, 3, G, P['apron'], clear=4)
    # door from the shed into the yard (east wall), with its step clear on both sides
    dz = -12
    c.fill((x1, G + 1, dz), (x1, G + 2, dz), AIR)
    kit.door(c, x1, G + 1, dz, 'west')
    # stock piles (nothing that falls)
    for i, z in enumerate(range(zn + 2, zn + 5)):
        c.set(yb - 2, G + 1, z, B('spruce_log', axis='z'))
        c.set(yb - 3, G + 1, z, B('spruce_log', axis='z'))
        if i < 2:
            c.set(yb - 2, G + 2, z, B('spruce_log', axis='z'))
    for x in (yb - 2, yb - 3):
        for z in (zs - 2, zs - 3):
            c.set(x, G + 1, z, P['heavy'])
    c.set(yb - 2, G + 2, zs - 3, P['heavy'])
    kit.barrel(c, ya + 1, G + 1, zn + 2)
    kit.barrel(c, ya + 1, G + 1, zn + 3)
    if level >= 5:
        kit.floodlight(c, yb - 1, G, zn + 1, h=6)


BUILDINGS = [{'name': 'builder', 'hut': 'builder', 'dir': 'fundamentals', 'levels': 5, 'build': build,
              'title': 'Engineer Shop'}]
