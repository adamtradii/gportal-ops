#!/usr/bin/env python3
"""Real fuel tanks inside the four white fuel towers of the airbase, and the owner's Camelus diesel dock on the helipad, fed by them: writes the data pack.

  python3 scripts/fuel/fuel_towers.py                  writes pack/datapacks/fuel_pack.zip
  python3 scripts/fuel/fuel_towers.py <out folder>     writes the same files into a folder (for a test world)

What it is, how to use it and what was tested: docs/airbase/FUEL.md. Tests: python3 scripts/test_fuel_towers.py

The towers come from the owner's airbase blueprint (military_airbase_rot, placed at -1132 69 4600). Each is a hollow drum of white concrete,
7 wide and 7 high, with a red band. Its looks stay, except for one upright window, 1 wide and 5 high, towards the aisle: behind it stands the tank
and shows its level. The lowest block of the window stays open, to connect a pipe. (Create's tanks take a bucket by hand only in creative; in survival a pipe to a
Spout over a Depot fills buckets.) The owner connects the refinery to the towers.
The dock is the owner's drawing camelus_diesel_dock, block for block, plus one small tank at its "Diesel in".
Commands: /function fuel:start   fuel:dock   fuel:park   fuel:look   fuel:dock_off   fuel:undo"""
import json, os, sys, zipfile
OX, OY, OZ = -1132, 69, 4600
TOWERS = {1: (36, 290, 1), 2: (46, 290, -1), 3: (36, 300, 1), 4: (46, 300, -1)}      # number: centre x, centre z in the blueprint, side of the aisle
NAMES = {1: 'north-west', 2: 'north-east', 3: 'south-west', 4: 'south-east'}
FUEL = {1: 'Diesel', 2: 'Gasoline', 3: 'Diesel', 4: 'Gasoline'}                      # west of the aisle diesel, east of it gasoline
TANK, WALL, AIR, GLASS = 'create:fluid_tank', 'minecraft:white_concrete', 'minecraft:air', 'create:framed_glass'
H0, H1 = 1, 6                                                                    # the tank: from the ground to the red band
FULL = 3 * 3 * (H1 - H0 + 1) * 8                                                 # Create: 8 buckets for each block of a tank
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
AROUND = 'x=-1082..-1040,z=4888..4912'                                           # another vehicle with its middle in here would be in the way
WIDE = 'x=-1090..-1032,z=4872..4918'                                             # the truck itself is 26 long: with its middle in here it may stand where the dock comes
ARM = 'volume=72,mass=18..20'                                                    # the arm has no name: 6 x 4 x 3 blocks, weight 19 (the load does not count: measured empty and full)
PORTS = {'name=%s' % TRUCK: ((-2, 0, 6), (-1, 0, 6)), ARM: ((-3, -1, 0), (-3, 0, 0), (2, -1, 0), (2, 0, 0))}      # connectors that can hang on something else, seen from the middle of the vehicle's own plot
IN_TO_TANK = (-7, 2, -4)                                                         # from the truck's filling port to the first block of its tank, in the truck's own blocks
TRUCK_FULL = 864
# The pumps of the truck have to be switched on AFTER docking: from the second time on nothing flows otherwise (docs/airbase/FUEL.md, "The one trap")
HOW = 'To fill it: 1. Take the seat and press R. 2. Pull the lever at the dock. 3. On the truck, beside the dock: click the round red wheel once, then turn the lever "Switch power pump" off, wait a second, turn it on. 4. Put coal into the red engine.'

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
GROUND = ['minecraft:' + b for b in ('dirt', 'grass_block', 'coarse_dirt', 'rooted_dirt', 'stone', 'andesite', 'diorite', 'granite', 'tuff', 'gravel', 'sand', 'clay', 'air', 'cave_air', 'coal_ore', 'iron_ore', 'copper_ore', 'pumpkin')]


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


def tell(text, color='green', who='@s'):
    return 'tellraw %s [{"text":"[Fuel] ","color":"dark_green"},{"text":%s,"color":"%s"}]' % (who, json.dumps(text), color)


def runs(cells):
    """as few fill commands as possible for cells that stand in a line: [box]"""
    out, cells = [], list(cells); i = 0
    while i < len(cells):
        j = i
        while j + 1 < len(cells) and sum(abs(a - b) for a, b in zip(cells[j], cells[j + 1])) == 1 and \
                (j == i or tuple(b - a for a, b in zip(cells[j], cells[j + 1])) == tuple(b - a for a, b in zip(cells[j - 1], cells[j]))): j += 1
        out.append(box(cells[i:j + 1])); i = j + 1
    return out


def level(name, pos, full):
    c = '%d %d %d' % pos if len(pos) == 3 else pos
    return ['scoreboard players set #mb fuel 0', 'execute store result score #mb fuel run data get block %s TankContent.Fluid.amount 0.001' % c,
            'tellraw @s [{"text":"[Fuel] ","color":"dark_green"},{"text":"%s: "},{"score":{"name":"#mb","objective":"fuel"},"color":"green"},{"text":" of %d buckets "},{"nbt":"TankContent.Fluid.id","block":"%s","color":"gray"}]' % (name, full, c)]


def files():
    """{function: its lines}"""
    f = {}; b = lambda p: '%d %d %d' % tuple(p)
    near = lambda *ps: ['execute unless loaded %s run return run ' % b(p) + tell('Walk to the white fuel towers first. Nothing was changed.', 'gold') for p in ps]
    head = ['execute unless entity @s[type=minecraft:player] run return run say [Fuel] A player has to type this in the chat.',
            'execute unless dimension minecraft:overworld run return run ' + tell('Go to the normal world first. Nothing was changed.', 'gold')] + near(corner(1), corner(4)) + \
           ['scoreboard objectives add fuel dummy']
    f['start'] = head + ['scoreboard players set #built fuel 0'] + ['function fuel:tower/%d' % n for n in TOWERS] + [
        'execute if score #built fuel matches 1.. run ' + tell('Done. Every tower holds %d buckets, one liquid each. The window towards the aisle shows the level. Its lowest block is open: connect the pipe from your refinery there. Next: /function fuel:dock' % FULL)]
    f['undo'] = head + ['execute if block %s %s run return run ' % (b(PULL[1]), PIPE) + tell('The dock still hangs on the towers. Type /function fuel:dock_off first.', 'gold')] + ['function fuel:back/%d' % n for n in TOWERS]
    f['look'] = head + ['function fuel:level/%d' % n for n in TOWERS] + ['execute if loaded %s if loaded %s run function fuel:level/refinery' % (b(GAS), b(CRU)),
                        'execute if loaded %s if block %s %s run function fuel:level/dock' % (b(CONNECTOR), b(CONNECTOR), PLATE)]
    f['level/refinery'] = sum((['execute if block %s %s run function fuel:level/%s' % (b(p), TANK, k)] for p, k in ((DIE, 'diesel'), (GAS, 'gasoline'), (CRU, 'crude'))), [])
    for p, k, t in ((DIE, 'diesel', 'Diesel tank at the pumpjack'), (GAS, 'gasoline', 'Gasoline tank at the pumpjack'), (CRU, 'crude', 'Crude oil tank at the pumpjack')): f['level/' + k] = level(t, p, SIZE[p])
    f['level/dock'] = ['execute unless data block %s OtherConnector run return run ' % b(CONNECTOR) + tell('Camelus: not docked.', 'gray')] + \
        ['execute store result storage fuel:dock %s int 1 run data get block %s OtherConnector[%d]' % (k, b(CONNECTOR), i) for i, k in enumerate('xyz')] + ['function fuel:level/truck with storage fuel:dock']
    spot = ' '.join('~%d' % v for v in IN_TO_TANK)
    f['level/truck'] = ['$execute positioned $(x) $(y) $(z) if block %s %s run return run function fuel:level/camelus' % (spot, TANK), tell('A vehicle is docked. It is not the Camelus, so I cannot read its tank.', 'gray')]
    f['level/camelus'] = level('Camelus, docked', spot, TRUCK_FULL)
    for n in TOWERS:
        t = tank_box(n); sl = slot_box(n); sg, face = sign(n); c = b(corner(n)); who = 'The %s tower' % NAMES[n]; P = plan(n)
        f['tower/%d' % n] = ['execute if block %s %s run return run ' % (c, TANK) + tell(who + ' has its tank already.', 'gray'), 'scoreboard players set #other fuel 0'] + \
            ['execute unless block %s %s run scoreboard players add #other fuel 1' % (b(p), old) for p, (old, _) in sorted(P.items())] + \
            ['execute unless block %s minecraft:air run scoreboard players add #other fuel 1' % b(sg),
             'execute if score #other fuel matches 1.. run return run ' + tell(who + ' does not look as it was built. I left it alone. Is something of yours inside?', 'gold'),
             'fill %s %s' % (t, TANK), 'fill %s minecraft:air' % sl, 'fill %s %s' % (glass_box(n), GLASS),
             'setblock %s minecraft:dark_oak_wall_sign[facing=%s]{front_text:{color:"white",has_glowing_text:1b,messages:[\'{"text":"TANK %d"}\',\'{"text":"%s"}\',\'{"text":""}\',\'{"text":"%d buckets"}\']}}' % (b(sg), face, n, FUEL[n].upper(), FULL),
             'scoreboard players add #built fuel 1']
        f['back/%d' % n] = ['execute unless block %s %s run return run ' % (c, TANK) + tell(who + ' has no tank.', 'gray'), 'scoreboard players set #mb fuel 0',
             'execute store result score #mb fuel run data get block %s TankContent.Fluid.amount' % c,
             'execute if score #mb fuel matches 1.. run return run ' + tell(who + ' still holds fuel. Pump it out first, then type this again.', 'gold'),
             'setblock %s minecraft:air' % b(sg), 'fill %s minecraft:air' % t,
             'fill %s %s' % (box([p for p, (old, new) in P.items() if new == TANK and old == WALL]), WALL), 'fill %s %s' % (sl, WALL),
             tell(who + ' is as before.')]
        f['level/%d' % n] = level('Tank %d, %s tower' % (n, NAMES[n]), corner(n), FULL)

    # ---- the truck. #trucks: loaded trucks with that name plate. #inway: those that may stand where the dock comes. #others: vehicles at the dock that do not belong to it.
    # #docked: connectors of the truck and its arm that hold on to something. #free: the truck may be moved
    each = lambda sel, name, n=1: 'execute centered_in_sub_level @e[%s] run scoreboard players %s %s fuel 1' % (sel, 'add' if n > 0 else 'remove', name)
    f['truck/count'] = ['scoreboard players set %s fuel 0' % k for k in ('#trucks', '#inway', '#others', '#docked', '#free')] + [
        each('name=%s' % TRUCK, '#trucks'), each('name=%s,%s' % (TRUCK, WIDE), '#inway'), each(AROUND, '#others'), each('name=%s,%s' % (TRUCK, AROUND), '#others', -1), each('%s,%s' % (ARM, AROUND), '#others', -1)] + [
        'execute centered_in_sub_level @e[%s] positioned ~%d ~%d ~%d if data block ~ ~ ~ OtherConnector run scoreboard players add #docked fuel 1' % (sel, *p) for sel, ps in PORTS.items() for p in ps]
    x0, y0, z0, x1, y1, z1 = ROOM
    f['truck/check'] = [
        'execute if block %s %s if data block %s OtherConnector run return run ' % (b(CONNECTOR), PLATE, b(CONNECTOR)) + tell('A truck is docked. Release it with the lever at the dock first.', 'gold'),
        'execute if score #docked fuel matches 1.. run return run ' + tell('The Camelus is docked to something else. Release it first. Nothing was changed.', 'gold'),
        'execute if score #others fuel matches 1.. run return run ' + tell('Another vehicle stands at the south edge of the helipad. Move it away first. Nothing was changed.', 'gold'),
        'execute if score #trucks fuel matches 2.. run return run ' + tell('There are two trucks with the name plate %s here. Drive the one you want by hand.' % TRUCK, 'gold'),
        'execute unless blocks %d %d %d %d %d %d %d 200 %d all run return run ' % (*ROOM, x0, z0) + tell('Something is built where the truck has to stand (south edge of the helipad). Nothing was changed.', 'gold'),
        'execute if entity @a[x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d,nbt=!{RootVehicle:{}}] run return run ' % (x0, y0 - 1, z0, x1 - x0, y1 - y0, z1 - z0) + tell('Somebody stands where the truck comes. Step off the south edge of the helipad, then type it again.', 'gold'),
        'scoreboard players set #free fuel 1']
    me = '@e[name=%s,limit=1]' % TRUCK
    f['truck/move'] = ['execute centered_in_sub_level %s out_sub_level %s run sable teleport @e[%s,distance=..12,sort=nearest,limit=1] %.2f %.2f %.2f %d 0' % (me, me, ARM, *BAY_ARM), 'sable teleport %s %.2f %.2f %.2f %d 0' % (me, *BAY)]
    bay = near(at(0, 0, 0), at(0, 0, 22), ROOM[:3], (x1, y0, z1))
    f['park'] = head + bay + ['execute unless block %s %s run return run ' % (b(CONNECTOR), PLATE) + tell('There is no dock yet. Type /function fuel:dock first.', 'gold'), 'function fuel:truck/count', 'execute if score #trucks fuel matches 0 run return run ' + tell('I cannot find the Camelus (name plate %s) near here. Come closer to it, or drive it here.' % TRUCK, 'gold'),
        'function fuel:truck/check', 'execute if score #free fuel matches 0 run return 0', 'function fuel:truck/move', tell('The Camelus is parked at the dock.'), tell(HOW, 'gray')]

    # ---- the dock and its pipe
    P = way(); ends = {**{p: FLOOR for p in PULL.values()}, END: GRAY}; earth = [p for p in P if p not in ends]; D = [(at(*p), s) for p, s in DOCK]
    first = [s for s in D if s[1].split('[')[0] not in LOOSE]; loose = [s for s in D if s[1].split('[')[0] in LOOSE]
    f['dock'] = head + bay + ['execute if block %s %s run return run ' % (b(CONNECTOR), PLATE) + tell('The dock is there already.', 'gray')] + \
        ['execute unless block %s %s run return run ' % (b(corner(n)), TANK) + tell('Type /function fuel:start first: the diesel towers need their tanks.', 'gold') for n in PULL] + \
        ['scoreboard players set #other fuel 0'] + ['execute unless block %s %s run scoreboard players add #other fuel 1' % (b(p), s) for p, s in sorted(ends.items())] + \
        ['execute unless block %s #fuel:ground run scoreboard players add #other fuel 1' % b(p) for p in earth] + \
        ['execute if score #other fuel matches 1.. run return run ' + tell('Something else lies on the way of the pipe. Nothing was changed.', 'gold')] + \
        ['execute unless block %s minecraft:air run scoreboard players add #other fuel 1' % b(p) for p, _ in D] + \
        ['execute if score #other fuel matches 1.. run return run ' + tell('Something else stands where the dock comes (south edge of the helipad). Nothing was changed.', 'gold'),
         'function fuel:truck/count', 'execute if score #others fuel matches 1.. run return run ' + tell('Another vehicle stands at the south edge of the helipad. Move it away first. Nothing was changed.', 'gold'),
         'execute if score #inway fuel matches 1.. run function fuel:truck/check', 'execute if score #inway fuel matches 1.. if score #free fuel matches 0 run return 0', 'execute if score #inway fuel matches 1.. run function fuel:truck/move'] + \
        ['setblock %s %s{connection:[I;0,2,0,0,0,0]}' % (b(p), PIPE) for p in PULL.values()] + \
        ['fill %s %s' % (r, PIPE) for r in runs([p for p in P if p not in PULL.values()])] + ['setblock %s %s' % (b(p), s) for p, s in first + loose] + [
         tell('Done. The diesel towers 1 and 3 feed the dock at the south edge of the helipad.'),
         'execute if score #inway fuel matches 0 run ' + tell('To park the Camelus there: /function fuel:park'), 'execute if score #inway fuel matches 1.. run ' + tell('The Camelus stood in the way, so I parked it at the dock.'), tell(HOW, 'gray')]
    f['dock_off'] = head + bay + ['execute unless block %s %s run return run ' % (b(PULL[1]), PIPE) + tell('There is no dock.', 'gray'),
         'execute if data block %s OtherConnector run return run ' % b(CONNECTOR) + tell('A truck is docked. Release it with the lever at the dock first.', 'gold'),
         'execute if data block %s Items[0] run return run ' % b(BARREL) + tell('The barrel beside the lamp is not empty. Take the coal out first.', 'gold'),
         'execute if data block %s Inventory.item run return run ' % b(ENGINE) + tell('There is coal in the red engine. Take it out first.', 'gold')] + \
        ['execute if block %s %s run setblock %s minecraft:air' % (b(p), s.split('[')[0], b(p)) for p, s in loose[::-1] + first[::-1]] + \
        ['setblock %s %s' % (b(p), s) for p, s in ends.items()] + ['fill %s minecraft:%s' % (r, m) for m, r in GROUND_WAS] + [
         tell('The dock and its pipe are gone, the ground is as before. What was in the pipe is lost (up to %d buckets), the towers keep their fuel.' % (2 * len(P) + 16))]
    return f


LOOSE = ('minecraft:birch_wall_sign', 'minecraft:lever')                         # hang on another block: set last, taken away first


def pack():
    """{path in the pack: text}"""
    out = {'data/fuel/function/%s.mcfunction' % n: '\n'.join(l) + '\n' for n, l in files().items()}
    out['data/fuel/tags/block/ground.json'] = json.dumps({'values': GROUND}, indent=1) + '\n'
    out['pack.mcmeta'] = json.dumps({'pack': {'pack_format': 48, 'description': 'Real tanks in the white fuel towers and the Camelus dock: /function fuel:start'}}, indent=1) + '\n'
    return out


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
