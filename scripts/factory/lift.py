#!/usr/bin/env python3
"""The factory's lift with three stops (factory, farm, Great Hall), its ladder and the gallery to the farm, as one block list. factory_pack.py builds it; docs/airbase/FACTORY.md, "How it works", says how it works.

    python3 scripts/factory/lift.py <folder>         writes lift.json: palette [{state, nbt, step}], cells [x, y, z, number in the palette], and what a lift needs besides: cabin, entities, check, repair, undo

ONE parameter: CORNER (env, "x,y,z") = lowest corner of the factory's body in the world, with 7 blocks west of it for the shaft. HALL (env) = floor block of the hall above. Further stops: one more line in STOPS.
The two lifts of the power station: lifts.py. The server script that hangs the cabins on their ropes: oil_start.js (its copy in pack/basekit/ goes onto the server).
Local cells: u = x - cx (east +), w = z - cz (south +); ring |u| or |w| = 2, cabin |u|,|w| <= 1; v = y - floor block of the stop (0 floor, 1 and 2 the person, 4 roof)."""
import os, sys, json, hashlib, collections, pathlib
CORNER = tuple(int(q) for q in os.environ.get('CORNER', '-1257,42,4920').split(','))
HALL = int(os.environ.get('HALL', '68'))
CX, CZ = CORNER[0] + 4, CORNER[2] + 8                       # middle of the shaft
F1, F2, F3 = CORNER[1] + 1, CORNER[1] + 10, HALL            # floor blocks: factory, farm, hall
#        floor block, short name (4 letters at most: the panel in the cabin), long name, name on the sign
STOPS = [(F1, 'FAC', 'Factory', 'Factory'), (F2, 'FARM', 'Farm', 'Farm'), (F3, 'HALL', 'Great Hall', 'Great Hall')]
RPM = int(os.environ.get('RPM', '64')); PIT = F1 - 1; TOP = F3 + 7           # PIT: water under the lowest stop; TOP: height of the pulley
FARM_WALL, ROOF = CORNER[0] + 44, CORNER[1] + 9             # x of the farm's west wall, y of the foundry's roof
SILL, HATCH, LANDING = 'createdeco:industrial_iron_sheet_metal', 'createdeco:industrial_iron_trapdoor', 'createdeco:locked_industrial_iron_door'
BRICK, POST, LAMP, GLASS, AIR = 'minecraft:stone_bricks', 'minecraft:polished_deepslate', 'minecraft:sea_lantern', 'create:framed_glass', 'minecraft:air'
PANE = 'create:framed_glass_trapdoor[facing=%s,half=bottom,open=true,powered=false,waterlogged=false]'
RAIL = os.environ.get('RAIL') == '1'                         # a rail in front of the farm's west wall: factory.json has its own railing there, so it is left out
STEPS = ['dig', 'solid', 'machine', 'small', 'liquid', 'cabin']
WHY = {'dig': 'air first', 'solid': 'walls, floors, glass, lamps: stand alone', 'machine': 'contacts, motor, pulley, red lamps: no order among them',
       'small': 'things that hang on another block: doors (lower half, then upper half), glass flaps, ladder from below, hatch, buttons, signs', 'liquid': 'the water in the pit, when everything round it stands',
       'cabin': 'the cabin at the hall, last of all blocks; then the glue, then the marker (`entities`). A second later it hangs on the rope and its blocks are GONE from the world: never compare them with the world afterwards, use `check`'}

def sign(*l):
    m = ','.join("'%s'" % json.dumps({'text': q}, separators=(',', ':')) for q in (list(l) + [''] * 4)[:4])
    return '{front_text:{messages:[%s],color:"white",has_glowing_text:1b},is_waxed:1b}' % m

class Plan:
    def __init__(self): self.C = {}; self.cabin = {}
    def put(self, x, y, z, state, step=None, nbt=None): self.C[x, y, z] = (state, nbt, step or ('dig' if state == AIR else 'solid'))
    def at(self, u, y, w, state, step=None, nbt=None): self.put(CX + u, y, CZ + w, state, step, nbt)
    def cab(self, u, v, w, state, nbt=None): self.cabin[CX + u, F3 + v, CZ + w] = (state, nbt)

def extra():
    f = STOPS[0][0]; return [(CX + 1, PIT, CZ, 'minecraft:ladder[facing=west,waterlogged=true]', 'small'), (CX + 1, f, CZ, 'minecraft:ladder[facing=west,waterlogged=false]', 'small'), (CX + 1, f + 2, CZ - 1, 'minecraft:birch_button[face=wall,facing=west,powered=false]', 'small')]
def build():
    p = Plan(); hall = lambda y: y >= F3
    ring = [(u, w) for u in range(-2, 3) for w in range(-2, 3) if 2 in (abs(u), abs(w))]; inner = [(u, w) for u in (-1, 0, 1) for w in (-1, 0, 1)]
    # ---- shaft
    for u in range(-2, 3):
        for w in range(-2, 3): p.at(u, PIT - 1, w, BRICK); p.at(u, TOP + 1, w, POST)
    for y in range(PIT, TOP + 1):
        for u, w in ring:
            s = BRICK
            if hall(y): s = POST if 2 == abs(u) == abs(w) or y in (F3, F3 + 4, F3 + 6) else GLASS
            p.at(u, y, w, s)
        for u, w in inner: p.at(u, y, w, AIR)
    for y in range(F1 + 1, F3 - 1, 4):                       # light in the shaft: the cabin is lit by the world it passes
        for u, w in ((0, -2), (-2, 0), (0, 2)): p.at(u, y + (1 if u else 0), w, LAMP)
    for u, w in ((-2, 0), (0, -2), (0, 2)): p.at(u, F3 + 4, w, LAMP)
    p.at(0, TOP + 1, 0, LAMP)
    # ---- stops
    for i, (f, short, long, name) in enumerate(STOPS):
        wall = POST if hall(f) else BRICK
        for v in (0, 1, 2, 3):
            for w in (-1, 0, 1): p.at(2, f + v, w, wall)
        p.at(2, f, 0, SILL)
        for v, h in ((1, 'lower'), (2, 'upper')): p.at(2, f + v, 0, LANDING + '[facing=east,half=%s,hinge=left,open=false,powered=false]' % h, 'small')
        p.at(2, f + 2, 1, 'create:elevator_contact[calling=false,facing=west,powered=false,powering=false]', 'machine', '{ShortName:"%s",LongName:"%s",DoorControl:"ALL"}' % (short, long))
        p.at(2, f + 3, 1, 'minecraft:redstone_lamp[lit=false]', 'machine')                       # burns while the cabin is here
        p.at(3, f + 2, 1, 'minecraft:polished_blackstone_button[face=wall,facing=east,powered=false]', 'small')
        p.at(3, f + 2, -1, 'minecraft:dark_oak_wall_sign[facing=east,waterlogged=false]', 'small', sign('LIFT', name, 'Button on the', 'left calls it.'))
        p.at(3, f + 1, -1, 'minecraft:dark_oak_wall_sign[facing=east,waterlogged=false]', 'small', sign('Inside: look at', 'the small panel,', 'scroll to a', 'floor, click.'))
    # ---- ladder in the north east corner, closed off from the shaft; between the floors the wall to the shaft is glass flaps that open by hand. Two of them, the lower one lying at the bottom of its cell and the upper one at
    #      the top, leave 1.6 blocks: a person who sneaks passes (tried with a real client). The first pair of each stretch is level with the cabin's roof when it stands at the stop below: the way out for somebody up there
    for y in range(F1 + 1, F3): p.at(2, y, -2, 'minecraft:ladder[facing=east,waterlogged=false]', 'small')
    for y in range(F1 + 4, F3 - 1):
        if not any(f - 1 <= y <= f + 3 for f, *_ in STOPS): below = max(f for f, *_ in STOPS if f < y); p.at(2, y, -1, (PANE % 'east').replace('half=bottom', 'half=' + ('bottom', 'top')[(y - below - 5) % 2]), 'small')
    p.at(2, F3, -2, HATCH + '[facing=east,half=top,open=false,powered=false,waterlogged=false]', 'small')
    for v in (1, 2): p.at(2, F3 + v, -2, AIR)
    p.at(2, F3 + 3, -2, LAMP); p.at(3, F3 + 3, -2, 'minecraft:dark_oak_wall_sign[facing=east,waterlogged=false]', 'small', sign('LADDER', 'Open the hatch', 'in the floor', 'and climb down.'))
    # ---- engine room: opening in its west wall (x cx+3), ladder beside it
    for w in (-1, 0, 1):
        for v in (1, 2, 3):
            if (CX + 3, F1 + v, CZ + w) not in p.C: p.at(3, F1 + v, w, AIR)
    for v in (1, 2): p.at(3, F1 + v, -2, AIR)
    p.at(4, F1 + 3, -2, 'minecraft:dark_oak_wall_sign[facing=east,waterlogged=false]', 'small', sign('LADDER', 'up to the farm', 'and to the', 'Great Hall'))
    # ---- gallery from the farm stop east to the farm: 3 x 3 inside, everything round it our own stone
    x0, x1 = CX + 3, FARM_WALL - 1
    for x in range(x0, x1 + 1):
        k = x - x0
        for w in range(-2, 3):
            for v in range(0, 5):
                edge = abs(w) == 2 or v in (0, 4); s = BRICK if edge else AIR
                if v == 0 and abs(w) == 1: s = 'minecraft:polished_andesite'
                if v == 4 and w == 0 and k % 6 == 2: s = LAMP
                if abs(w) == 2 and v == 1 and k % 6 == 5: s = LAMP
                if (CX + 3 <= x and (x, F2 + v, CZ + w) in p.C and p.C[x, F2 + v, CZ + w][2] == 'small'): continue
                p.put(x, F2 + v, CZ + w, s)
        if k >= 1: p.put(x, F2, CZ, GLASS)                   # a glass strip to look down on the machines; the roof below it: see `glass_roof`
    for v in (1, 2): p.put(x0, F2 + v, CZ - 2, AIR); p.put(x0, F2 + v, CZ - 3, BRICK)
    p.put(x0, F2 + 3, CZ - 1, 'minecraft:dark_oak_wall_sign[facing=south,waterlogged=false]', 'small', sign('LADDER', 'up to the hall,', 'down to the', 'factory'))
    for v, h in ((1, 'lower'), (2, 'upper')): p.put(FARM_WALL, F2 + v, CZ, 'create:framed_glass_door[facing=east,half=%s,hinge=left,open=false,powered=false,visible=true]' % h, 'small')
    # rail and warning at the farm: the arm's saws strike up to x wall+2, a person on the stone beside the wall (x wall+1) is out of reach (measured)
    for z in range(CZ + 1, CZ + 9) if RAIL else (): p.put(FARM_WALL + 1, F2 + 1, z, 'minecraft:iron_trapdoor[facing=west,half=bottom,open=true,powered=false,waterlogged=false]', 'small')
    p.put(x1, F2 + 2, CZ - 1, 'minecraft:dark_oak_wall_sign[facing=south,waterlogged=false]', 'small', sign('FARM', 'Mind the arm!', 'Stay close to', 'the wall.'))
    # ---- machine room
    p.at(0, TOP, 0, 'create:elevator_pulley[facing=north]', 'machine'); p.at(1, TOP, 0, 'create:creative_motor[facing=west]', 'machine', '{ScrollValue:%d}' % RPM)
    for u, w in inner: p.at(u, PIT, w, 'minecraft:water[level=0]', 'liquid')
    # ---- way out of the pit: two rungs under the door of the lowest stop (below the cabin's floor, nobody in the cabin can touch them) and a button that opens the door from inside (tried with a real client).
    #      No rung higher up: a person in the cabin would stay hanging on it (tried)
    for q in extra(): p.put(*q)
    # ---- the cabin, at the hall
    for u, w in inner: p.cab(u, 0, w, POST); p.cab(u, 4, w, POST)
    p.cab(0, 0, 0, 'minecraft:polished_andesite'); p.cab(0, 4, 0, LAMP)
    for v in (1, 2, 3):
        p.cab(-1, v, -1, PANE % 'south'); p.cab(0, v, -1, PANE % 'south'); p.cab(1, v, -1, PANE % 'west'); p.cab(-1, v, 0, PANE % 'east'); p.cab(-1, v, 1, PANE % 'north')
        if v > 1: p.cab(0, v, 1, PANE % 'north')
        p.cab(1, v, 1, POST)
    p.cab(0, 1, 1, 'create:contraption_controls[facing=north,open=false,virtual=false,waterlogged=false]')
    p.cab(1, 2, 1, 'create:redstone_contact[facing=east,powered=false]')
    for v, h in ((1, 'lower'), (2, 'upper')): p.cab(1, v, 0, 'create:framed_glass_door[facing=west,half=%s,hinge=left,open=false,powered=false,visible=true]' % h)
    p.cab(1, 3, 0, PANE % 'west')
    return p

def order(s):                                                # inside a step: from below; doors lower half first
    return lambda q: (STEPS.index(s[q][2]), q[1], q[2], q[0])

def out():
    p = build(); C = p.C; pal, ix, rows = [], {}, []
    def num(s, t, st):
        k = (s, t, st)
        if k not in ix: ix[k] = len(pal); pal.append({'state': s, **({'nbt': t} if t else {}), 'step': st})
        return ix[k]
    for q in sorted(C, key=order(C)): s, t, st = C[q]; rows.append([*q, num(s, t, st)])
    cab = [[*q, num(p.cabin[q][0], p.cabin[q][1], 'cabin')] for q in sorted(p.cabin, key=lambda q: (q[1], q[2], q[0]))]
    lo = [min(q[i] for q in C) for i in range(3)]; hi = [max(q[i] for q in C) for i in range(3)]
    mid = '%.1f %%s %.1f' % (CX + .5, CZ + .5); box = 'x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (CX - 2, PIT - 2, CZ - 2, 4, TOP - PIT + 4, 4)
    pulley, motor = '%d %d %d' % (CX, TOP, CZ), '%d %d %d' % (CX + 1, TOP, CZ)
    contact = lambda f: '%d %d %d' % (CX + 2, f + 2, CZ + 1)
    ents = [{'what': 'glue that holds the cabin together', 'command': 'summon create:super_glue %s {From:[-1.5d,0.0d,-1.5d],To:[1.5d,5.0d,1.5d]}' % (mid % F3)},
            {'what': 'marker in the pulley: oil_start.js sees it and lets the cabin hang on the rope; it stays there (the script looks after the lift each time this land is loaded)', 'command': 'summon minecraft:marker %s {Tags:["usmb_lift"]}' % (mid % (TOP + .5))}]
    clear = ['kill @e[type=minecraft:marker,tag=usmb_lift]', 'setblock %s minecraft:air' % pulley]
    gone = ['kill @e[type=create:stationary_contraption,%s]' % box, 'kill @e[type=create:super_glue,%s]' % box, 'fill %d %d %d %d %d %d minecraft:air' % (CX - 1, PIT + 1, CZ - 1, CX + 1, TOP - 1, CZ + 1)]
    loose = sorted({pal[i]['state'].split('[')[0] for *_, i in rows if pal[i]['state'].split('[')[0] in (LANDING, HATCH, 'create:elevator_contact', 'minecraft:redstone_lamp', 'create:framed_glass_trapdoor', 'create:framed_glass_door', 'minecraft:polished_blackstone_button', 'minecraft:birch_button')})
    j = {'about': 'lift of the factory with three stops, ladder and the gallery to the farm; world coordinates (overworld). cells = [x, y, z, number in palette], in the order to set them. They go OVER machine/ready/factory.json: where both name a cell, this list is right.',
         'corner': CORNER, 'box': [lo, hi], 'steps': STEPS, 'why': WHY, 'palette': pal, 'cells': rows, 'cabin': cab, 'entities': ents,
         'tags': {'data/minecolonies/tags/block/dangerousblocks.json': {'replace': False, 'values': [{'id': SILL, 'required': False}, {'id': HATCH, 'required': False}]}},
         'glass_roof': {'why': 'wish of the owner\'s lead: glass in the foundry\'s roof under the glass strip of the gallery; instead of stone_bricks', 'state': GLASS, 'cells': [[x, ROOF, CZ] for x in range(CX + 4, FARM_WALL)]},
         'stops': [{'name': n, 'short': s, 'stand_y': f + 1, 'button': [CX + 3, f + 2, CZ + 1], 'door': [CX + 2, f + 1, CZ], 'contact': [CX + 2, f + 2, CZ + 1], 'lobby': [CX + 3.5, f + 1, CZ + .5]} for f, s, n, _ in STOPS],
         'pulley': [CX, TOP, CZ], 'motor': [CX + 1, TOP, CZ], 'rpm': RPM,
         'compare_only_the_block_not_the_state': loose, 'moving': 'cells x %d..%d, y %d..%d, z %d..%d: air when the lift runs (but for the rung and the button inside the lowest door); after a removed pulley the cabin stands there as blocks at the height it had' % (CX - 1, CX + 1, PIT + 1, TOP - 1, CZ - 1, CZ + 1),
         'check': {'when': 'after `entities` ask `wait_for` every 20 ticks, at most 60 seconds (the script hangs the cabin on and makes the first ride past all stops: about 25 seconds); then all of `each_must_be_true`. The land must be loaded and ticking',
                   'wait_for': 'execute if entity @e[type=minecraft:marker,tag=usmb_lift_ok,%s]' % box, 'each_must_be_true': [
             'execute if data block %s {Running:1b}' % pulley, 'execute if entity @e[type=create:stationary_contraption,%s,limit=1]' % box] + ['execute if data block %s {ColumnActive:1b}' % contact(f) for f, *_ in STOPS] + [
             'execute if block %s create:elevator_contact[powering=true]' % contact(F3), 'execute if block %d %d %d %s[open=true]' % (CX + 2, F3 + 1, CZ, LANDING)],
             'count_must_be': [{'command': 'execute if entity @e[type=create:stationary_contraption,%s]' % box, 'is': 1}]},
         'repair': {'why': 'the check fails (power cut in the middle, cabin lost, cabin twice): these commands in ONE tick, then `cabin`, then `entities`, then `check`', 'commands': clear + gone + ['setblock %s create:creative_motor[facing=west]{ScrollValue:%d}' % (motor, RPM), 'setblock %s create:elevator_pulley[facing=north]' % pulley] + ['setblock %d %d %d %s' % q[:4] for q in extra()]},
         'undo': {'why': 'first of all steps of the undo, in ONE tick; then every cell goes back as the pack remembers it (the water of the pit first). Nobody may be in the shaft: ask people to step out', 'commands': clear + gone + ['kill @e[type=minecraft:item,%s]' % box],
                  'people_in_the_shaft': 'execute if entity @e[%s,type=!create:stationary_contraption,type=!create:super_glue,type=!minecraft:marker,type=!minecraft:item]' % box}}
    return j

if __name__ == '__main__':
    o = os.path.abspath(sys.argv[1]); os.makedirs(o, exist_ok=True); j = out(); b = json.dumps(j, separators=(',', ':')).encode(); pathlib.Path(o + '/lift.json').write_bytes(b)
    c = collections.Counter(j['palette'][i]['step'] for *_, i in j['cells'])
    print('cells %d %s, cabin %d, palette %d, box %s, sha256 %s, %d bytes' % (len(j['cells']), dict(c), len(j['cabin']), len(j['palette']), j['box'], hashlib.sha256(b).hexdigest(), len(b)))
