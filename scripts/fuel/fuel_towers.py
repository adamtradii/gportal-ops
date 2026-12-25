#!/usr/bin/env python3
"""Real fuel tanks inside the four white fuel towers of the airbase, and the owner's Camelus diesel dock on the helipad, fed by them: writes the data pack.

  python3 scripts/fuel/fuel_towers.py                  writes pack/datapacks/fuel_pack.zip
  python3 scripts/fuel/fuel_towers.py <out folder>     writes the same files into a folder (for a test world)

What it is, how to use it and what was tested: docs/airbase/FUEL.md. Tests: python3 scripts/test_fuel_towers.py

The towers come from the owner's airbase blueprint (military_airbase_rot, placed at -1132 69 4600). Each is a hollow drum of white concrete,
7 wide and 7 high, with a red band. Its looks stay, except for one upright window, 1 wide and 5 high, towards the aisle: behind it stands the tank
and shows its level. The lowest block of the window stays open: there a pipe of the owner's own can be connected. (Create's tanks take a bucket by hand only in creative; in
survival a pipe to a Spout over a Depot fills buckets.)
Under the ground lies the towers' side of the pipeline from the oil station: from two inlets west of the towers (INLET) to the two diesel and the two gasoline tanks. The pack of the oil
station brings its two pipes up to the block west of each inlet; the pipes join by themselves, whichever pack comes first.
The dock is the owner's drawing camelus_diesel_dock, block for block, plus one small tank at its "Diesel in".
Commands: /function fuel:start   fuel:dock   fuel:park   fuel:how   fuel:look   fuel:dock_off   fuel:undo   fuel:undo_full"""
import json, os, sys, zipfile
OX, OY, OZ = -1132, 69, 4600
TOWERS = {1: (36, 290, 1), 2: (46, 290, -1), 3: (36, 300, 1), 4: (46, 300, -1)}      # number: centre x, centre z in the blueprint, side of the aisle
NAMES = {1: 'north-west', 2: 'north-east', 3: 'south-west', 4: 'south-east'}
FUEL = {1: 'Diesel', 2: 'Gasoline', 3: 'Diesel', 4: 'Gasoline'}                      # west of the aisle diesel, east of it gasoline
TANK, WALL, AIR, GLASS = 'create:fluid_tank', 'minecraft:white_concrete', 'minecraft:air', 'create:framed_glass'
H0, H1 = 1, 6                                                                    # the tank: from the ground to the red band
FULL = 3 * 3 * (H1 - H0 + 1) * 8                                                 # Create: 8 buckets for each block of a tank
APART = 4                                                                        # ticks between two towers
GAS, DIE, CRU = (-1176, 69, 4865), (-1176, 69, 4869), (-1186, 68, 4869)          # the owner's refinery: lowest north-west block of its gasoline, diesel and crude oil tank
SIZE = {GAS: 576, DIE: 576, CRU: 648}

# ---- the dock. Cells as in the owner's drawing (x, y, z): there the truck heads south and the dock stands on its left. Here the truck heads east,
# so everything is turned a quarter to the left: south becomes east, west becomes south.
DX, DY, DZ = -1072, 70, 4894                                                     # where the drawing's corner 0 0 0 comes: the south edge of the helipad
TURN = {'north': 'west', 'west': 'south', 'south': 'east', 'east': 'north'}
GRAY, YELLOW, STONE = 'minecraft:gray_concrete', 'minecraft:yellow_concrete', 'minecraft:polished_andesite'
PIPE, PLATE, FLOOR = 'mekanism:basic_mechanical_pipe', 'simulated:docking_connector', 'minecraft:smooth_stone'


def at(x, y, z): return DX + z, DY + y, DZ - x                                   # a cell of the drawing in the world


def pipe(*open_to): return 'create:fluid_pipe[%s]' % ','.join('%s=%s' % (d, 'true' if d in [TURN.get(o, o) for o in open_to] else 'false') for d in ('down', 'east', 'north', 'south', 'up', 'west'))


def board(facing, *text, glow=0):
    return 'minecraft:birch_wall_sign[facing=%s]{is_waxed:1b,front_text:{color:"black",has_glowing_text:%db,messages:[%s]}}' % (TURN[facing], glow, ','.join("'%s'" % json.dumps(t) for t in (*text, '', '', '')[:4]))


INLET = [(5, 0, 6), (5, 1, 6)]                                                   # the one thing that is not in the drawing: a small tank. Create's pump cannot suck out of Mekanism's pipe itself
DOCK = [((0, 0, z), GRAY if z // 2 % 2 == 0 else YELLOW) for z in range(23)] + [((x, 0, z), STONE) for x in range(1, 5) for z in range(4, 10)] + [((1, 0, 20), STONE)] + [
    ((0, 1, 6), GRAY), ((0, 2, 6), GRAY), ((0, 1, 21), GRAY), ((0, 2, 21), GRAY), ((0, 3, 21), 'minecraft:sea_lantern'), ((0, 4, 21), YELLOW), ((4, 1, 7), GRAY), ((3, 1, 8), GRAY)] + [
    (p, TANK) for p in INLET] + [
    ((0, 3, 6), PLATE + '[facing=%s]' % TURN['west']), ((1, 3, 6), pipe('down', 'west')), ((1, 2, 6), pipe('down', 'up')), ((1, 1, 6), pipe('east', 'up')),
    ((2, 1, 6), 'create:mechanical_pump[facing=%s]' % TURN['west']), ((3, 1, 6), pipe('east', 'west')), ((4, 1, 6), pipe('east', 'west')),
    ((2, 1, 7), 'create:cogwheel[axis=z]'), ((3, 1, 7), 'create:rotation_speed_controller[axis=z]{ScrollValue:256}'), ((3, 2, 7), 'create:large_cogwheel[axis=x]'),
    ((3, 2, 8), 'simulated:red_portable_engine[facing=%s]' % TURN['north']), ((1, 1, 20), 'minecraft:barrel[facing=up]'),
    ((0, 1, 5), board('north', 'Lever', 'docks and', 'releases')), ((5, 1, 7), board('east', 'Diesel in', 'Pipe from', 'your tank', '>')),
    ((3, 1, 9), board('south', 'Coal in the', 'red engine above', 'runs the pump')), ((1, 1, 19), board('north', 'Coal for', 'the truck')),
    ((0, 2, 20), board('north', 'Stop with this', 'lamp beside', 'your window', glow=1)), ((0, 2, 5), 'minecraft:lever[face=wall,facing=%s,powered=false]' % TURN['north'])]
CONNECTOR, ENGINE, BARREL, SMALL = at(0, 3, 6), at(3, 2, 8), at(1, 1, 20), at(*INLET[0])

# ---- the truck (owner's Camelus, name plate EWMTT905) and its rear arm, a vehicle of its own that hangs on it: both have to be moved in the same moment
TRUCK = 'EWMTT905'
BAY = (-1059.23, 74.92, 4900.03, -180)                                           # where the truck's middle comes and which way it points: cab to the east, filling port 3 blocks in front of the connector
BAY_ARM = (-1071.79, 74.08, 4900.03, -270)
ROOM = (-1076, 70, 4895, -1047, 87, 4904)                                        # what the truck needs, with its tank upright
WIDE = 'x=-1090..-1032,z=4872..4918'                                             # the truck itself is 26 long: with its middle in here it may stand where the dock comes
ARM = 'volume=72,mass=18..20'                                                    # the arm has no name: 6 x 4 x 3 blocks, weight 19 (the load does not count: measured empty and full)
REACH = 64                                                                       # so far round the dock everything has to be loaded: a vehicle that is only half loaded is not seen (the longest one of today is 69 long)
FAR = [(ROOM[0] - REACH, 70, 4889 - REACH), (ROOM[3] + REACH, 70, 4904 + REACH), (ROOM[0] - REACH, 70, 4904 + REACH), (ROOM[3] + REACH, 70, 4889 - REACH)]
PORTS = {'name=%s' % TRUCK: ((-2, 0, 6), (-1, 0, 6), (-3, 2, 4)), ARM: ((-3, -1, 0), (-3, 0, 0), (2, -1, 0), (2, 0, 0))}      # connectors that can hang on something else (R, F, C; the arm's four), seen from the middle of the vehicle's own plot
IN_TO_TANK = (-7, 2, -4)                                                         # from the truck's filling port to the first block of its tank, in the truck's own blocks
TRUCK_FULL = 864
# The pumps of the truck have to be switched on AFTER docking: from the second time on nothing flows otherwise (docs/airbase/FUEL.md, "The one trap")
HOW = ['How to fill the Camelus. Park it in its bay first, or type /function fuel:park.',
       '1. In the driver\'s seat press R: the filling port comes out.',
       '2. Pull the lever at the dock. It holds the truck.',
       '3. On the truck, beside the dock: click the round red wheel once. Then turn the lever "Switch power pump" off (down), wait a second, turn it on (up). Do this EVERY time you dock: from the second time on nothing flows without it.',
       '4. Click with coal on the side of the red engine, not on its top. One piece lasts 80 seconds, an empty truck takes 21 pieces and 27 minutes. (A creative blaze cake burns for ever.)',
       '5. It stops by itself when the truck is full. Pull the lever at the dock again, press R, drive off. /function fuel:look shows the level at any time and says what is missing.']
FLIP = 'Turn the truck\'s lever "Switch power pump" off (down), wait a second, turn it on (up).'
LEVER, VALVE = (-3, 1, 1), (-5, 1, -1)                                           # that lever and the valve of the sign "Pipeline valve", seen from the filling port, in the truck's own blocks

# ---- the pipe from the two diesel towers to the dock, two blocks below the ground
DEEP = 67
# what lay on its way in the copy of the world of 2026-12-24, 9:46 PM Pacific: fuel:dock_off puts exactly this back
GROUND_WAS = [
    ('dirt', '-1095 67 4889 -1078 67 4889'),
    ('pumpkin', '-1077 67 4889 -1073 67 4889'),
    ('dirt', '-1072 67 4889 -1066 67 4889'),
    ('dirt', '-1095 67 4890 -1095 67 4900'),
    ('dirt', '-1095 68 4890 -1095 68 4890'),
    ('dirt', '-1095 68 4900 -1095 68 4900'),
    ('dirt', '-1066 68 4889 -1066 68 4889'),
]


# ---- the towers' side of the pipeline from the oil station. Diesel lies two blocks below the ground, gasoline four: so it passes below the dock's pipe. Mekanism pipes that touch become one pipe,
# so between any two of the three there is always a block of earth. Everything from x -1099 to the east is ours, the block west of an inlet belongs to the oil station's pipe.
INLET = {'Diesel': (-1099, 67, 4895), 'Gasoline': (-1099, 65, 4895)}
UNDER_WAS = [                                                                    # what lay there in the copy of 2026-12-24, 10:12 PM Pacific
    ('dirt', '-1099 67 4895 -1099 67 4895'), ('dirt', '-1098 67 4891 -1098 67 4899'), ('dirt', '-1098 68 4891 -1096 68 4891'), ('dirt', '-1098 68 4899 -1096 68 4899'),
    ('stone', '-1099 65 4895 -1097 65 4895'), ('dirt', '-1096 65 4895 -1087 65 4895'), ('dirt', '-1087 65 4891 -1087 65 4894'), ('dirt', '-1087 65 4896 -1087 65 4899'),
    ('dirt', '-1087 66 4891 -1087 68 4891'), ('dirt', '-1087 66 4899 -1087 68 4899'),
    ('smooth_stone', '-1096 69 4891 -1096 69 4891'), ('smooth_stone', '-1096 69 4899 -1096 69 4899'), ('smooth_stone', '-1087 69 4891 -1087 69 4891'), ('smooth_stone', '-1087 69 4899 -1087 69 4899'),
]


def line(points):
    """all cells of a line through the corner points, in order"""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        d = [(q > p) - (q < p) for p, q in zip(a, b)]
        assert sum(map(abs, d)) == 1, (a, b)
        while out[-1] != b: out.append(tuple(p + k for p, k in zip(out[-1], d)))
    return out


def center(n): cx, cz, _ = TOWERS[n]; return cx + (1 if TOWERS[n][2] > 0 else -1) + OX, cz + OZ      # middle of the tank of tower n


PULL = {n: (center(n)[0], 69, center(n)[1]) for n in TOWERS if FUEL[n] == 'Diesel'}                 # under the tanks: here the pipe draws
END = (SMALL[0], 69, SMALL[2])                                                                      # under the dock's small tank


def way():
    """cells of the pipe: from the far tower to the dock, then the branch of the near one"""
    (x, _, z1), (_, _, z3) = PULL[1], PULL[3]
    return line([PULL[3], (x, DEEP, z3), (x, DEEP, END[2]), (END[0], DEEP, END[2]), END]) + line([PULL[1], (x, DEEP + 1, z1)])


def feed():
    """cells of the pieces from the two inlets to the four tanks"""
    d, g = INLET['Diesel'], INLET['Gasoline']; x, X = d[0] + 1, -1087; out = []
    for way_ in ([d, (x, 67, 4895)], [(x, 67, 4891), (x, 67, 4899)], [(x, 68, 4891), (-1096, 68, 4891), (-1096, 69, 4891)], [(x, 68, 4899), (-1096, 68, 4899), (-1096, 69, 4899)],
                 [g, (X, 65, 4895)], [(X, 65, 4891), (X, 65, 4899)], [(X, 66, 4891), (X, 69, 4891)], [(X, 66, 4899), (X, 69, 4899)]): out += [p for p in line(way_) if p not in out]
    return out


def ground(what):
    """{cell: block} of a list of what lay in the ground"""
    out = {}
    for m, r in what:
        v = [int(k) for k in r.split()]; out.update({(x, y, z): 'minecraft:' + m for x in range(v[0], v[3] + 1) for y in range(v[1], v[4] + 1) for z in range(v[2], v[5] + 1)})
    return out


def plan(n):
    """cells of tower n in world coordinates: {pos: (block that has to be there, block that comes)}"""
    cx, cz, s = TOWERS[n]; out = {}
    w = lambda x, y, z: (x + OX, y + OY, z + OZ)
    for x in (cx, cx + s, cx + 2 * s):
        for z in (cz - 1, cz, cz + 1):
            for y in range(H0, H1 + 1): out[w(x, y, z)] = (WALL if y == 1 else AIR, TANK)
    for y in range(1, 6): out[w(cx + 3 * s, y, cz)] = (WALL, AIR if y == 1 else GLASS)     # the window
    return out


def box(cells):
    a = list(zip(*cells)); return ' '.join(str(min(v)) for v in a) + ' ' + ' '.join(str(max(v)) for v in a)


def tank_box(n): return box([p for p, (_, new) in plan(n).items() if new == TANK])


def slot_box(n): return box([p for p, (_, new) in plan(n).items() if new != TANK])


def glass_box(n): return box([p for p, (_, new) in plan(n).items() if new == GLASS])


def sign(n):
    cx, cz, s = TOWERS[n]; return (cx + 4 * s + OX, 3 + OY, cz + 1 + OZ), 'east' if s > 0 else 'west'


def corner(n):
    return tuple(int(v) for v in tank_box(n).split()[:3])                        # Create keeps the content in the lowest north-west block


ME, WHO = '@a[tag=fuel.start]', '@a[tag=fuel.look]'                              # who typed fuel:start, fuel:look: work that goes on some ticks later has no "@s" any more


def tell(text, color='green', who='@s'):
    return 'tellraw %s [{"text":"[Fuel] ","color":"dark_green"},{"text":%s,"color":"%s"}]' % (who, json.dumps(text), color)


def stop(text, color='gold', who='@s'): return 'run return run ' + tell(text, color, who)


b = lambda p: '%d %d %d' % tuple(p)                                              # a place as the game writes it
one = lambda s: s.split('[')[0].split('{')[0]                                    # the name of a block without its states


def runs(cells):
    """as few fill commands as possible for cells that stand in a line: [box]"""
    out, cells = [], list(cells); i = 0
    while i < len(cells):
        j = i
        while j + 1 < len(cells) and sum(abs(a - b) for a, b in zip(cells[j], cells[j + 1])) == 1 and \
                (j == i or tuple(b - a for a, b in zip(cells[j], cells[j + 1])) == tuple(b - a for a, b in zip(cells[j - 1], cells[j]))): j += 1
        out.append(box(cells[i:j + 1])); i = j + 1
    return out


LIQUIDS = ('diesel', 'gasoline', 'crude_oil')


def level(name, pos, full):
    c = '%d %d %d' % pos if len(pos) == 3 else pos; is_ = lambda k: 'data block %s TankContent.Fluid{id:"createdieselgenerators:%s"}' % (c, k)
    say = lambda what: 'tellraw @s [{"text":"[Fuel] ","color":"dark_green"},{"text":"%s: "},{"score":{"name":"#mb","objective":"fuel"},"color":"green"},{"text":" of %d buckets "},%s]' % (name, full, what)
    return ['scoreboard players set #mb fuel 0', 'execute store result score #mb fuel run data get block %s TankContent.Fluid.amount 0.001' % c] + ['execute if %s run ' % is_(k) + say('{"text":"%s","color":"gray"}' % k.replace('_', ' ')) for k in LIQUIDS] + [
            'execute %s run ' % ' '.join('unless ' + is_(k) for k in LIQUIDS) + say('{"nbt":"TankContent.Fluid.id","block":"%s","color":"gray"}' % c)]


# ---- "has a vehicle a block here?" The middle of a vehicle says too little: it can be 69 blocks long. So many places are looked at, each turned into the vehicle's own grid.
IN_CELL = ((.25, .15, .25), (.75, .5, .75), (.5, .85, .5))
BODY = [(ROOM[0], 70, ROOM[2], ROOM[3], 77, ROOM[5]), (-1063, 78, 4897, -1057, ROOM[4], 4903)]      # the truck with a block to spare: its low part, and its tank that stands upright
NEAR = 80                                                                        # the middle of a vehicle that reaches here is at most so far away


def bay_places():
    """where a vehicle is looked for in the truck's bay: every second block, like the black fields of a chess board. Whatever reaches in with two blocks side by side covers one of them"""
    return [(x + .5, y + .5, z + .5) for x0, y0, z0, x1, y1, z1 in BODY for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) if (x + y + z) % 2 == 0]


def ask(name, places):
    """functions that count in #hit the places where a vehicle has a block that is neither the truck nor its arm, in #own those of these two"""
    look = lambda who, score: ['execute positioned %s in_sub_level @e[%sdistance=..%d] unless block ~ ~ ~ minecraft:air run scoreboard players add %s fuel 1' % (' '.join('%.7g' % v for v in p), who, NEAR, score) for p in places]
    return {'cars/' + name: ['scoreboard players set #hit fuel 0', 'scoreboard players set #own fuel 0'] + look('', '#hit') + [
                'execute if score #hit fuel matches 1.. run function fuel:cars/%s_own' % name, 'scoreboard players operation #hit fuel -= #own fuel'],
            'cars/%s_own' % name: look('name=%s,' % TRUCK, '#own') + look(ARM + ',', '#own')}


def somebody(cells, text, seated=False, who='@s'):
    """refuses while a person, a colonist or an animal stands in this box; people who sit in a vehicle do not count, unless asked for"""
    v = [int(k) for k in cells.split()]; w = 'x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (*v[:3], *(q - p for p, q in zip(v[:3], v[3:])))
    return ['execute if entity @a[%s,gamemode=!spectator%s] ' % (w, '' if seated else ',nbt=!{RootVehicle:{}}') + stop(text, who=who), 'execute if entity @e[type=#fuel:folk,%s] ' % w + stop(text, who=who)]


def files():
    """{function: its lines}. Every command can be typed again at any time: it looks at each place first and only does what is still missing. That is also the way on after a power cut,
    when the game has saved one part of the land and not the other."""
    f = {}
    head = ['execute unless entity @s[type=minecraft:player] run return run say [Fuel] A player has to type this in the chat.',
            'execute unless dimension minecraft:overworld ' + stop('Go to the normal world first. Nothing was changed.')] + [
            'execute unless loaded %s ' % b(p) + stop('Stand on the helipad beside the white fuel towers, then type it again. Nothing was changed.') for p in FAR] + ['scoreboard objectives add fuel dummy']
    zero = lambda *k: ['scoreboard players set %s fuel 0' % q for q in k]
    yes = lambda k: 'execute if score %s fuel matches 1.. ' % k
    no = lambda k: 'execute if score %s fuel matches 0 ' % k
    SAVE = tell('Then type /save-all flush and wait for "Saved the game".', 'gray')

    # ---- the towers
    # one tower after the other, APART ticks from each other: 216 tank blocks at once made one tick of up to a third of a second
    missing = zero('#todo') + ['execute unless block %s %s run scoreboard players add #todo fuel 1' % (b(p), new) for n in TOWERS for p, (_, new) in sorted(plan(n).items()) if new != AIR] + ['execute unless block %s %s run scoreboard players add #todo fuel 1' % (b(p), PIPE) for p in feed()]
    f['start'] = head + missing + [no('#todo') + stop('The four towers have their tanks and pipes already. /function fuel:look shows what is in them.', 'gray'), 'tag @s add fuel.start', 'function fuel:start/1']
    steps = ['tower/%d' % n for n in TOWERS] + ['feed']
    for i, k in enumerate(steps): f['start/%d' % (i + 1)] = ['function fuel:' + k, 'schedule function fuel:start/%d %dt' % (i + 2, APART)]
    f['start/%d' % (len(steps) + 1)] = missing + [
        no('#todo') + 'run ' + tell('Done. Four tanks of %d buckets: diesel in 1 and 3, gasoline in 2 and 4. The windows towards the aisle show the level. The pipe from the oil station comes in under the ground by itself.' % FULL, who=ME),
        yes('#todo') + 'run ' + tell('Not everything is there yet. Read the lines above, then type /function fuel:start again.', 'gold', ME),
        'execute unless block %s %s run ' % (b(CONNECTOR), PLATE) + tell('Next: /function fuel:dock', who=ME), SAVE.replace('@s', ME, 1), 'tag @a remove fuel.start']
    # the pieces of pipe from the inlets to the tanks
    U = ground(UNDER_WAS)
    f['feed'] = ['execute unless loaded %s run return 0' % b(p) for p in (INLET['Diesel'], (-1087, 69, 4899))] + [
        'execute unless block %s %s unless block %s %s ' % (b(p), U[p], b(p), PIPE) + stop('Something else lies where the pipe under the towers comes (at %s). I left the pipe away.' % b(p), who=ME) for p in feed()] + [
        'fill %s %s replace minecraft:%s' % (r, PIPE, m) for m, r in UNDER_WAS]
    f['unfeed'] = zero('#todo') + ['execute if block %s %s run scoreboard players add #todo fuel 1' % (b(p), PIPE) for p in feed()] + [no('#todo') + 'run return 0'] + [
        'fill %s minecraft:%s replace %s' % (r, m, PIPE) for m, r in UNDER_WAS] + [tell('The pieces of pipe under the towers are gone too, the ground is as before.')]
    P = way(); D = [(at(*p), s) for p, s in DOCK]
    # with the pipeline running a tank is never empty: undo_full takes the tanks away together with the fuel. A line of its own, so that nobody loses fuel by typing undo twice
    f['undo'] = head + zero('#sure') + ['function fuel:undo/go']
    f['undo_full'] = head + zero('#sure') + ['scoreboard players add #sure fuel 1', 'function fuel:undo/go']
    f['undo/go'] = ['schedule clear fuel:start/%d' % (i + 2) for i in range(len(steps))] + zero('#todo', '#left') + ['execute if block %s %s run scoreboard players add #todo fuel 1' % (b(p), one(s)) for p, s in [(p, PIPE) for p in P] + D if one(s) not in (GRAY, YELLOW, STONE)] + [
        yes('#todo') + stop('The dock still hangs on the towers. Type /function fuel:dock_off first.')] + ['function fuel:back/%d' % n for n in TOWERS] + [
        'execute if block %s %s run scoreboard players add #left fuel 1' % (b(corner(n)), TANK) for n in TOWERS] + [yes('#left') + 'run return 0', 'function fuel:unfeed', SAVE, 'data remove storage fuel:dock at', 'scoreboard objectives remove fuel']
    west = {k: b((x - 1, y, z)) for k, (x, y, z) in INLET.items()}
    f['level/pipe'] = ['execute unless block %s %s ' % (b(INLET['Diesel']), PIPE) + stop('The pipes under the towers are missing. Type /function fuel:start.'),
        'execute if block %s #fuel:pipe if block %s #fuel:pipe ' % (west['Diesel'], west['Gasoline']) + stop('Pipeline from the oil station: diesel and gasoline are joined.', 'gray'),
        tell('Pipeline from the oil station: not there yet. It has to arrive at %s (diesel) and %s (gasoline).' % (west['Diesel'], west['Gasoline']), 'gray')]
    f['look'] = head + ['function fuel:level/%d' % n for n in TOWERS] + ['function fuel:level/pipe'] + ['execute if loaded %s if loaded %s run function fuel:level/refinery' % (b(GAS), b(CRU)),
                        'execute if block %s %s run function fuel:level/dock' % (b(CONNECTOR), PLATE)]
    f['how'] = [tell(q, 'gray') for q in HOW]
    f['level/refinery'] = ['execute if block %s %s run function fuel:level/%s' % (b(p), TANK, k) for p, k in ((DIE, 'diesel'), (GAS, 'gasoline'), (CRU, 'crude'))]
    for p, k, t in ((DIE, 'diesel', 'Diesel tank at the pumpjack'), (GAS, 'gasoline', 'Gasoline tank at the pumpjack'), (CRU, 'crude', 'Crude oil tank at the pumpjack')): f['level/' + k] = level(t, p, SIZE[p])
    f['level/dock'] = ['execute unless data block %s OtherConnector ' % b(CONNECTOR) + stop('Camelus: not docked.', 'gray')] + \
        ['execute store result storage fuel:dock at.%s int 1 run data get block %s OtherConnector[%d]' % (k, b(CONNECTOR), i) for i, k in enumerate('xyz')] + ['function fuel:level/truck with storage fuel:dock at']
    spot = ' '.join('~%d' % v for v in IN_TO_TANK)
    f['level/truck'] = ['$execute positioned $(x) $(y) $(z) if block %s %s run return run function fuel:level/camelus' % (spot, TANK), tell('A vehicle is docked. It is not the Camelus, so I cannot read its tank.', 'gray')]
    # two seconds later it is read again: is it filling? If not, what is missing, in the order of the way the diesel takes
    here = lambda d: ' '.join('~%d' % v for v in d); amount = lambda score: zero(score) + ['execute store result score %s fuel run data get block %s TankContent.Fluid.amount' % (score, spot)]
    f['level/camelus'] = level('Camelus, docked', spot, TRUCK_FULL) + amount('#before') + ['execute if score #before fuel matches %d.. ' % (TRUCK_FULL * 1000) + stop('The truck is full. Pull the lever at the dock, press R in the driver\'s seat and drive off.', 'green'),
        'tag @s add fuel.look', 'schedule function fuel:level/again 2s']
    f['level/again'] = ['execute if data block %s OtherConnector run function fuel:level/second with storage fuel:dock at' % b(CONNECTOR), 'tag @a remove fuel.look']
    f['level/second'] = ['$execute positioned $(x) $(y) $(z) if block %s %s run function fuel:level/advice' % (spot, TANK)]
    f['level/advice'] = amount('#now') + ['scoreboard players set #left fuel %d' % (TRUCK_FULL * 1000), 'scoreboard players operation #left fuel -= #now fuel', 'scoreboard players operation #now fuel -= #before fuel', yes('#now') + 'run return run function fuel:level/filling',
        'execute unless block %s simulated:red_portable_engine[lit=true] ' % b(ENGINE) + stop('Nothing flows: the red engine at the dock is cold. Click with coal on its side.', who=WHO),
        'execute unless data block %s TankContent.Fluid ' % b(SMALL) + stop('Nothing flows: there is no diesel at the dock. Are towers 1 and 3 empty?', who=WHO),
        'execute if block %s create:fluid_valve[enabled=false] ' % here(VALVE) + stop('Nothing flows: the truck\'s valve is shut. Click the round red wheel at its sign "Pipeline valve" once.', who=WHO),
        'execute if block %s minecraft:lever[powered=true] ' % here(LEVER) + stop('Nothing flows: the truck\'s lever "Switch power pump" is off (down). Turn it on (up).', who=WHO),
        tell('Nothing flows. ' + FLIP + ' Then type /function fuel:look again.', 'gold', WHO)]
    f['level/filling'] = ['scoreboard players operation #left fuel /= #now fuel', 'scoreboard players set #now fuel %d' % (1200 // 40), 'scoreboard players operation #left fuel /= #now fuel', 'scoreboard players add #left fuel 1',
        'tellraw %s [{"text":"[Fuel] ","color":"dark_green"},{"text":"It is filling. Minutes left, with enough coal in the red engine: about ","color":"green"},{"score":{"name":"#left","objective":"fuel"},"color":"green"},{"text":".","color":"green"}]' % WHO]
    for n in TOWERS:
        t = tank_box(n); sl = slot_box(n); sg, face = sign(n); who = 'The %s tower' % NAMES[n]; Q = plan(n); low = tuple(int(v) for v in sl.split()[:3]); S = 'minecraft:dark_oak_wall_sign'
        mine = [(p, new) for p, (_, new) in sorted(Q.items()) if new != AIR]
        f.update(ask('tower_%d' % n, [(x + i, y + j, z + k) for x, y, z in [p for p, (_, new) in sorted(Q.items()) if new != TANK] + [sg] for i, j, k in IN_CELL]))
        f['tower/%d' % n] = ['execute unless loaded %s run return 0' % b(p) for p in (corner(n), sg)] + zero('#todo') + ['execute unless block %s %s run scoreboard players add #todo fuel 1' % (b(p), new) for p, new in mine] + [no('#todo') + 'run return 0'] + \
            ['execute unless block %s %s unless block %s %s ' % (b(p), old, b(p), new) + stop(who + ' does not look as it was built (at %s). I left it alone. Is something of yours inside?' % b(p), who=ME) for p, (old, new) in sorted(Q.items())] + \
            ['execute unless block %s minecraft:air unless block %s %s ' % (b(sg), b(sg), S) + stop(who + ' does not look as it was built (at %s). I left it alone. Is something of yours there?' % b(sg), who=ME)] + \
            somebody(t, 'Somebody is inside: ' + who + ' stays as it is.', True, ME) + ['function fuel:cars/tower_%d' % n, yes('#hit') + stop('A vehicle stands in the window of the %s tower. Move it away, then type it again.' % NAMES[n], who=ME),
             'fill %s %s replace %s' % (t, TANK, WALL), 'fill %s %s replace minecraft:air' % (t, TANK), 'fill %s %s minecraft:air replace %s' % (b(low), b(low), WALL), 'fill %s %s replace %s' % (glass_box(n), GLASS, WALL),
             'execute if block %s minecraft:air run setblock %s %s[facing=%s]{front_text:{color:"white",has_glowing_text:1b,messages:[\'{"text":"TANK %d"}\',\'{"text":"%s"}\',\'{"text":""}\',\'{"text":"%d buckets"}\']}}' % (b(sg), b(sg), S, face, n, FUEL[n].upper(), FULL)]
        f['back/%d' % n] = zero('#todo', '#mb') + ['execute if block %s %s run scoreboard players add #todo fuel 1' % (b(p), new) for p, new in mine] + [no('#todo') + stop(who + ' has no tank.', 'gray')] + \
            ['execute if data block %s TankContent.Fluid run scoreboard players add #mb fuel 1' % b(p) for p, new in mine if new == TANK] + [yes('#sure') + 'run scoreboard players set #mb fuel 0', yes('#mb') + stop(who + ' still holds fuel. Empty it first and type this again, or type /function fuel:undo_full: then the fuel in all towers is lost.'),
             'execute unless block %s minecraft:air unless block %s %s ' % (b(low), b(low), WALL) + stop('Something of yours is in the window of the %s tower (at %s). Take it out first, then type this again.' % (NAMES[n], b(low))),
             'function fuel:cars/tower_%d' % n, yes('#hit') + stop('A vehicle stands in the window of the %s tower. Move it away, then type it again.' % NAMES[n]),
             'execute if block %s %s run setblock %s minecraft:air' % (b(sg), S, b(sg)), 'fill %s %s replace %s' % (box([p for p, (old, new) in Q.items() if new == TANK and old == WALL]), WALL, TANK), 'fill %s minecraft:air replace %s' % (t, TANK),
             'fill %s %s replace %s' % (sl, WALL, GLASS), 'fill %s %s %s replace minecraft:air' % (b(low), b(low), WALL), tell(who + ' is as before.')]
        f['level/%d' % n] = level('Tank %d, %s tower' % (n, NAMES[n]), corner(n), FULL) + ['execute if data block %s TankContent.Fluid unless data block %s TankContent.Fluid{id:"createdieselgenerators:%s"} run ' % (b(corner(n)), b(corner(n)), FUEL[n].lower()) + tell(
            'Careful: tank %d is meant for %s.' % (n, FUEL[n].lower()), 'gold')]

    # ---- the truck. #trucks: loaded trucks with that name plate, #arms: rear arms beside them. #inway: trucks that stand near the dock. #docked: connectors of the truck and its arm that hold on to something. #free: the truck may be moved
    me = '@e[name=%s,limit=1]' % TRUCK; its = '@e[%s,distance=..12,sort=nearest,limit=1]' % ARM
    each = lambda sel, name: 'execute centered_in_sub_level @e[%s] run scoreboard players add %s fuel 1' % (sel, name)
    f['truck/count'] = zero('#trucks', '#arms', '#inway', '#docked', '#free') + [each('name=%s' % TRUCK, '#trucks'), each('name=%s,%s' % (TRUCK, WIDE), '#inway'),
        'execute centered_in_sub_level %s out_sub_level %s centered_in_sub_level %s run scoreboard players add #arms fuel 1' % (me, me, its)] + [
        'execute centered_in_sub_level @e[%s] positioned ~%d ~%d ~%d if data block ~ ~ ~ OtherConnector run scoreboard players add #docked fuel 1' % (sel, *p) for sel, ps in PORTS.items() for p in ps]
    x0, y0, z0, x1, y1, z1 = ROOM; plate = (CONNECTOR[0], CONNECTOR[1], CONNECTOR[2] + 1); edge = '(south edge of the helipad)'
    f.update(ask('bay', bay_places()))
    f['truck/check'] = [
        'execute if data block %s OtherConnector ' % b(CONNECTOR) + stop('A truck is docked. Release it with the lever at the dock first.'),
        'execute if block %s simulated:paired_docking_connector ' % b(plate) + stop('The lever at the dock is on. Switch it off first.'),
        yes('#docked') + stop('The Camelus is docked to something else. Release it first. Nothing was changed.'),
        'execute if score #trucks fuel matches 2.. ' + stop('There are two trucks with the name plate %s here. Drive the one you want by hand.' % TRUCK),
        no('#arms') + stop('I cannot find the rear arm of the Camelus beside it. Park the truck by hand. Nothing was changed.'),
        'execute unless blocks %d %d %d %d %d %d %d 200 %d all ' % (*ROOM, x0, z0) + stop('Something is built where the truck has to stand %s. Nothing was changed.' % edge)] + \
        somebody('%d %d %d %d %d %d' % (x0, y0 - 1, z0, x1, y1, z1), 'Somebody stands where the truck comes. Step off the south edge of the helipad, then type it again.') + [
        'function fuel:cars/bay', yes('#hit') + stop('Another vehicle stands where the truck comes %s. Move it away first. Nothing was changed.' % edge),
        'scoreboard players set #free fuel 1']
    f['truck/move'] = ['execute centered_in_sub_level %s out_sub_level %s run sable teleport %s %.2f %.2f %.2f %d 0' % (me, me, its, *BAY_ARM), 'sable teleport %s %.2f %.2f %.2f %d 0' % (me, *BAY)]
    f['park'] = head + ['execute unless block %s %s ' % (b(CONNECTOR), PLATE) + stop('There is no dock yet. Type /function fuel:dock first.'), 'function fuel:truck/count', no('#trucks') + stop('I cannot find the Camelus (name plate %s) near here. Come closer to it, or drive it here.' % TRUCK),
        'function fuel:truck/check', no('#free') + 'run return 0', 'function fuel:truck/move', tell('The Camelus is parked at the dock.'), 'function fuel:how']

    # ---- the dock and its pipe
    ends = {**{p: FLOOR for p in PULL.values()}, END: GRAY}; was = ground(GROUND_WAS)
    first = [s for s in D if one(s[1]) not in LOOSE]; loose = [s for s in D if one(s[1]) in LOOSE]; ALL = [(p, PIPE) for p in P] + D
    f.update(ask('dock', [(x + i, y + j, z + k) for (x, y, z), _ in D for i, j, k in IN_CELL]))
    f['dock'] = head + zero('#todo') + ['execute unless block %s %s run scoreboard players add #todo fuel 1' % (b(p), one(s)) for p, s in ALL] + [no('#todo') + stop('The dock is there already.', 'gray')] + \
        ['execute unless block %s %s ' % (b(p), TANK) + stop('Type /function fuel:start first: the diesel towers need their tanks.') for n in PULL for p in [q for q, (_, new) in sorted(plan(n).items()) if new == TANK]] + \
        ['execute unless block %s %s unless block %s %s ' % (b(p), ends.get(p) or was[p], b(p), PIPE) + stop('Something else lies on the way of the pipe (at %s). Nothing was changed.' % b(p)) for p in P] + \
        ['execute unless block %s minecraft:air unless block %s %s ' % (b(p), b(p), one(s)) + stop('Something else stands where the dock comes (at %s, south edge of the helipad). Nothing was changed.' % b(p)) for p, s in D] + \
        somebody(box([p for p, _ in D]), 'Somebody stands where the dock comes %s. Step aside, then type it again.' % edge, True) + \
        ['function fuel:cars/dock', yes('#hit') + stop('Another vehicle stands where the dock comes %s. Move it away first. Nothing was changed.' % edge), 'function fuel:truck/count', yes('#own') + 'run scoreboard players add #inway fuel 1',
         yes('#inway') + 'run function fuel:truck/check', yes('#inway') + no('#free')[8:] + 'run return 0', yes('#inway') + 'run function fuel:truck/move'] + \
        ['execute unless block %s %s run setblock %s %s{connection:[I;0,2,0,0,0,0]}' % (b(p), PIPE, b(p), PIPE) for p in PULL.values()] + \
        ['fill %s %s replace %s' % (r, PIPE, m) for r in runs([p for p in P if p not in PULL.values()]) for m in sorted({ends.get(p) or was[p] for p in P if p not in PULL.values() and inside(p, r)})] + \
        ['execute unless block %s %s run setblock %s %s' % (b(p), one(s), b(p), s) for p, s in first + loose] + [
         tell('Done. The diesel towers 1 and 3 feed the dock at the south edge of the helipad.'), SAVE,
         no('#inway') + 'run ' + tell('To park the Camelus there: /function fuel:park'), yes('#inway') + 'run ' + tell('The Camelus stood in the way, so I parked it at the dock.'), 'function fuel:how']
    f['dock_off'] = head + zero('#todo') + ['execute if block %s %s run scoreboard players add #todo fuel 1' % (b(p), one(s)) for p, s in ALL] + [no('#todo') + stop('There is no dock.', 'gray'),
         'execute if data block %s OtherConnector ' % b(CONNECTOR) + stop('A truck is docked. Release it with the lever at the dock first.'),
         'execute if data block %s Items[0] ' % b(BARREL) + stop('The barrel beside the lamp is not empty. Take the coal out first.'),
         'execute if data block %s Inventory.item ' % b(ENGINE) + stop('There is coal in the red engine. Take it out first.')] + \
        ['execute if block %s %s run setblock %s minecraft:air' % (b(p), one(s), b(p)) for p, s in loose[::-1] + first[::-1]] + \
        ['execute if block %s %s run setblock %s %s' % (b(p), PIPE, b(p), s) for p, s in ends.items()] + ['fill %s minecraft:%s replace %s' % (r, m, PIPE) for m, r in GROUND_WAS] + [
         'fill %d %d %d %d %d %d minecraft:dirt replace minecraft:grass_block' % (PULL[1][0], DEEP - 1, END[2], END[0], DEEP - 1, END[2]),      # light falls through a pipe: grass creeps down to the earth below it
         tell('The dock and its pipe are gone, the ground is as before. What was in the pipe is lost (up to %d buckets), the towers keep their fuel.' % (2 * len(P) + 16)), SAVE]
    return f


def inside(p, r): v = [int(k) for k in r.split()]; return all(lo <= q <= hi for lo, q, hi in zip(v[:3], p, v[3:]))


LOOSE = ('minecraft:birch_wall_sign', 'minecraft:lever')                         # hang on another block: set last, taken away first
FOLK = ['minecraft:' + k for k in ('villager', 'wandering_trader', 'iron_golem', 'cow', 'mooshroom', 'pig', 'sheep', 'goat', 'chicken', 'horse', 'donkey', 'mule', 'llama', 'camel', 'wolf', 'cat')] + [{'id': 'minecolonies:' + k, 'required': False} for k in ('citizen', 'visitor')]


def pack():
    """{path in the pack: text}"""
    out = {'data/fuel/function/%s.mcfunction' % n: '\n'.join(l) + '\n' for n, l in files().items()}
    out['data/fuel/tags/entity_type/folk.json'] = json.dumps({'values': FOLK}, indent=1) + '\n'
    out['data/fuel/tags/block/pipe.json'] = json.dumps({'values': [{'id': k, 'required': False} for k in PIPES]}, indent=1) + '\n'
    out['pack.mcmeta'] = json.dumps({'pack': {'pack_format': 48, 'description': 'Real tanks in the white fuel towers and the Camelus dock: /function fuel:start'}}, indent=1) + '\n'
    return out


PIPES = ['mekanism:%s_mechanical_pipe' % k for k in ('basic', 'advanced', 'elite', 'ultimate')]      # what joins an inlet. Create's pumps and pipes do not (measured: nothing flows, a tank has to stand between)
ZIP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pack', 'datapacks', 'fuel_pack.zip')

if __name__ == '__main__':
    P = pack()
    if len(sys.argv) > 1:
        for n, t in P.items(): p = os.path.join(sys.argv[1], n); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(t)
    else:
        with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
            for n in sorted(P): z.writestr(zipfile.ZipInfo(n, (2026, 12, 24, 0, 0, 0)), P[n], zipfile.ZIP_DEFLATED)
    for n in TOWERS: print(n, NAMES[n], 'tank', tank_box(n), 'window', slot_box(n), 'sign', sign(n))
    print('pipe', len(way()), 'cells', runs(way())); print('dock', len(DOCK), 'blocks', box([at(*p) for p, _ in DOCK]), 'connector', CONNECTOR, 'engine', ENGINE, 'barrel', BARREL, 'small tank', SMALL)
