#!/usr/bin/env python3
"""The two lifts of the power station's pack as block lists: same cabin, doors, ladder, pit and script as the factory's lift (lift.py).

    python3 scripts/factory/lifts.py hill <folder>     Great Hall to the hilltop, doors WEST: lift_hill.json
    python3 scripts/factory/lifts.py power <folder>    machine hall to the turbine terrace, doors EAST: lift_power.json
    python3 scripts/factory/lifts.py same              proves that this builder makes the shaft of lift.py, cell for cell
One more lift = one more function like hill() with its place, its stops, and the function of the pack that sets a new cabin (the marker names it).
Everything is built with the doors EAST in local cells (u east, w south) and mirrored when the lift looks WEST."""
import os, sys, json, hashlib, collections, pathlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import lift as M
from lift import SILL, HATCH, LANDING, BRICK, POST, LAMP, GLASS, AIR, PANE, STEPS, sign
SIGN = 'minecraft:dark_oak_wall_sign[facing=%s,waterlogged=false]'

def mirror(s):                                               # east <-> west, and the hinge of a door changes its side
    for a, b in (('facing=east', 'facing=west'), ('hinge=left', 'hinge=right'), ('east=', 'west=')):
        s = s.replace(a, '\0').replace(b, a).replace('\0', b)
    return s

class Lift(M.Plan):
    """cx, cz middle of the shaft; stops [(floor block, short, long, sign)] from below; look 'east' or 'west'; glass(y) = the ring is glass and dark stone there (hall, open air), else stone bricks"""
    def __init__(self, cx, cz, stops, look, glass, rpm=64, text=()):
        super().__init__(); self.cx, self.cz, self.stops, self.d, self.glass, self.rpm = cx, cz, stops, 1 if look == 'east' else -1, glass, rpm
        self.F = [s[0] for s in stops]; self.pit, self.top = self.F[0] - 1, self.F[-1] + 7; self.text = dict(text)
    def at(self, u, y, w, state, step=None, nbt=None): self.put(self.cx + self.d * u, y, self.cz + w, state if self.d > 0 else mirror(state), step, nbt)
    def cab(self, u, v, w, state, nbt=None): self.cabin[self.cx + self.d * u, self.F[-1] + v, self.cz + w] = (state if self.d > 0 else mirror(state), nbt)
    def has(self, u, y, w): return self.C.get((self.cx + self.d * u, y, self.cz + w))
    def extra(self):
        f = self.F[0]; q = [(1, self.pit, 0, 'minecraft:ladder[facing=west,waterlogged=true]'), (1, f, 0, 'minecraft:ladder[facing=west,waterlogged=false]'), (1, f + 2, -1, 'minecraft:birch_button[face=wall,facing=west,powered=false]')]
        return [(self.cx + self.d * u, y, self.cz + w, s if self.d > 0 else mirror(s), 'small') for u, y, w, s in q]
    def shaft(self):
        F, top, pit, at = self.F, self.top, self.pit, self.at; last = F[-1]
        ring = [(u, w) for u in range(-2, 3) for w in range(-2, 3) if 2 in (abs(u), abs(w))]; inner = [(u, w) for u in (-1, 0, 1) for w in (-1, 0, 1)]
        for u in range(-2, 3):
            for w in range(-2, 3): at(u, pit - 1, w, BRICK); at(u, top + 1, w, POST)
        for y in range(pit, top + 1):
            for u, w in ring:
                s = BRICK
                if self.glass(y): s = POST if 2 == abs(u) == abs(w) or self.band(y) else GLASS
                at(u, y, w, s)
            for u, w in inner: at(u, y, w, AIR)
        for y in range(F[0] + 1, last - 1, 4):
            for u, w in ((0, -2), (-2, 0), (0, 2)): at(u, y + (1 if u else 0), w, LAMP)
        for u, w in ((-2, 0), (0, -2), (0, 2)): at(u, last + 4, w, LAMP)
        at(0, top + 1, 0, LAMP)
        for i, (f, short, long, name) in enumerate(self.stops):
            wall = POST if self.glass(f) else BRICK
            for v in (0, 1, 2, 3):
                for w in (-1, 0, 1): at(2, f + v, w, wall)
            at(2, f, 0, SILL)
            for v, h in ((1, 'lower'), (2, 'upper')): at(2, f + v, 0, LANDING + '[facing=east,half=%s,hinge=left,open=false,powered=false]' % h, 'small')
            at(2, f + 2, 1, 'create:elevator_contact[calling=false,facing=west,powered=false,powering=false]', 'machine', '{ShortName:"%s",LongName:"%s",DoorControl:"ALL"}' % (short, long))
            at(2, f + 3, 1, 'minecraft:redstone_lamp[lit=false]', 'machine')
            at(3, f + 2, 1, 'minecraft:polished_blackstone_button[face=wall,facing=east,powered=false]', 'small')
            at(3, f + 2, -1, SIGN % 'east', 'small', sign('LIFT', name, 'Button on the', '%s calls it.' % ('left' if self.d > 0 else 'right')))
            at(3, f + 1, -1, SIGN % 'east', 'small', sign('Inside: look at', 'the small panel,', 'scroll to a', 'floor, click.'))
        for y in range(F[0] + 1, last): at(2, y, -2, 'minecraft:ladder[facing=east,waterlogged=false]', 'small')
        for y in range(F[0] + 4, last - 1):
            if not any(f - 1 <= y <= f + 3 for f in F): below = max(f for f in F if f < y); at(2, y, -1, (PANE % 'east').replace('half=bottom', 'half=' + ('bottom', 'top')[(y - below - 5) % 2]), 'small')
        at(2, last, -2, HATCH + '[facing=east,half=top,open=false,powered=false,waterlogged=false]', 'small')
        for v in (1, 2): at(2, last + v, -2, AIR)
        at(2, last + 3, -2, LAMP); at(3, last + 3, -2, SIGN % 'east', 'small', sign('LADDER', 'Open the hatch', 'in the floor', 'and climb down.'))
        # machine room, water, way out of the pit
        at(0, top, 0, 'create:elevator_pulley[facing=north]', 'machine'); at(1, top, 0, 'create:creative_motor[facing=west]', 'machine', '{ScrollValue:%d}' % self.rpm)
        for u, w in inner: at(u, pit, w, 'minecraft:water[level=0]', 'liquid')
        for q in self.extra(): self.put(*q)
        # cabin, at the highest stop
        cab = self.cab
        for u, w in inner: cab(u, 0, w, POST); cab(u, 4, w, POST)
        cab(0, 0, 0, 'minecraft:polished_andesite'); cab(0, 4, 0, LAMP)
        for v in (1, 2, 3):
            cab(-1, v, -1, PANE % 'south'); cab(0, v, -1, PANE % 'south'); cab(1, v, -1, PANE % 'west'); cab(-1, v, 0, PANE % 'east'); cab(-1, v, 1, PANE % 'north')
            if v > 1: cab(0, v, 1, PANE % 'north')
            cab(1, v, 1, POST)
        cab(0, 1, 1, 'create:contraption_controls[facing=north,open=false,virtual=false,waterlogged=false]'); cab(1, 2, 1, 'create:redstone_contact[facing=east,powered=false]')
        for v, h in ((1, 'lower'), (2, 'upper')): cab(1, v, 0, 'create:framed_glass_door[facing=west,half=%s,hinge=left,open=false,powered=false,visible=true]' % h)
        cab(1, 3, 0, PANE % 'west')
        return self
    def band(self, y): return any(y == f or y == f + 4 for f in self.F) or y == self.F[-1] + 6 or (self.glass(y) and (not self.glass(y + 1) or not self.glass(y - 1)))

def out(p, about, again, corner=None):
    """the block list, same keys as lift.py's"""
    C = p.C; pal, ix, rows = [], {}, []
    def num(s, t, st):
        k = (s, t, st)
        if k not in ix: ix[k] = len(pal); pal.append({'state': s, **({'nbt': t} if t else {}), 'step': st})
        return ix[k]
    for q in sorted(C, key=M.order(C)): s, t, st = C[q]; rows.append([*q, num(s, t, st)])
    cab = [[*q, num(p.cabin[q][0], p.cabin[q][1], 'cabin')] for q in sorted(p.cabin, key=lambda q: (q[1], q[2], q[0]))]
    lo = [min(q[i] for q in C) for i in range(3)]; hi = [max(q[i] for q in C) for i in range(3)]; cx, cz, d, F = p.cx, p.cz, p.d, p.F
    mid = '%.1f %%s %.1f' % (cx + .5, cz + .5); box = 'x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (cx - 2, p.pit - 2, cz - 2, 4, p.top - p.pit + 4, 4)
    pulley, motor = '%d %d %d' % (cx, p.top, cz), '%d %d %d' % (cx + d, p.top, cz); contact = lambda f: '%d %d %d' % (cx + 2 * d, f + 2, cz + 1); face = 'west' if d > 0 else 'east'
    ents = [{'what': 'glue that holds the cabin together', 'command': 'summon create:super_glue %s {From:[-1.5d,0.0d,-1.5d],To:[1.5d,5.0d,1.5d]}' % (mid % F[-1])},
            {'what': 'marker in the pulley: oil_start.js sees it and lets the cabin hang on the rope; it stays there. Its own tag, not the one of the main lift: factory:undo and factory:lift/again kill every marker with the tag usmb_lift. The second tag names the function that sets a new cabin when a power cut has eaten it', 'command': 'summon minecraft:marker %s {Tags:["usmb_lift_more","again %s"]}' % (mid % (p.top + .5), again)}]
    clear = ['kill @e[type=minecraft:marker,tag=usmb_lift_more,%s]' % box, 'setblock %s minecraft:air' % pulley]
    gone = ['kill @e[type=create:stationary_contraption,%s]' % box, 'kill @e[type=create:super_glue,%s]' % box, 'fill %d %d %d %d %d %d minecraft:air' % (cx - 1, p.pit + 1, cz - 1, cx + 1, p.top - 1, cz + 1)]
    loose = sorted({q['state'].split('[')[0] for q in pal if q['state'].split('[')[0] in (LANDING, HATCH, 'create:elevator_contact', 'minecraft:redstone_lamp', 'create:framed_glass_trapdoor', 'create:framed_glass_door', 'minecraft:polished_blackstone_button', 'minecraft:birch_button')})
    return {'about': about, 'box': [lo, hi], 'steps': STEPS, 'why': M.WHY, 'palette': pal, 'cells': rows, 'cabin': cab, 'entities': ents,
            'tags': {'data/minecolonies/tags/block/dangerousblocks.json': {'replace': False, 'values': [{'id': SILL, 'required': False}, {'id': HATCH, 'required': False}]}},
            'stops': [{'name': n, 'short': s, 'stand_y': f + 1, 'button': [cx + 3 * d, f + 2, cz + 1], 'door': [cx + 2 * d, f + 1, cz], 'contact': [cx + 2 * d, f + 2, cz + 1], 'lobby': [cx + .5 + 4 * d, f + 1, cz + .5]} for f, s, n, _ in p.stops],
            'pulley': [cx, p.top, cz], 'motor': [cx + d, p.top, cz], 'rpm': p.rpm, 'look': 'east' if d > 0 else 'west', 'again': again, 'compare_only_the_block_not_the_state': loose,
            'moving': 'cells x %d..%d, y %d..%d, z %d..%d: air when the lift runs (but for the rung and the button inside the lowest door); after a removed pulley the cabin stands there as blocks at the height it had' % (cx - 1, cx + 1, p.pit + 1, p.top - 1, cz - 1, cz + 1),
            'check': {'when': 'after `entities` ask `wait_for` every 20 ticks, at most 60 seconds (the script hangs the cabin on and makes the first ride past all stops); then all of `each_must_be_true`. The land must be loaded and ticking',
                      'wait_for': 'execute if entity @e[type=minecraft:marker,tag=usmb_lift_ok,%s]' % box, 'each_must_be_true': [
                'execute if data block %s {Running:1b}' % pulley, 'execute if entity @e[type=create:stationary_contraption,%s,limit=1]' % box] + ['execute if data block %s {ColumnActive:1b}' % contact(f) for f in F] + [
                'execute if block %s create:elevator_contact[powering=true]' % contact(F[-1]), 'execute if block %d %d %d %s[open=true]' % (cx + 2 * d, F[-1] + 1, cz, LANDING)],
                'count_must_be': [{'command': 'execute if entity @e[type=create:stationary_contraption,%s]' % box, 'is': 1}]},
            'repair': {'why': 'the check fails (power cut in the middle, cabin lost, cabin twice): these commands in ONE tick, then `cabin`, then `entities`, then `check`', 'commands': clear + gone + ['setblock %s create:creative_motor[facing=%s]{ScrollValue:%d}' % (motor, face, p.rpm), 'setblock %s create:elevator_pulley[facing=north]' % pulley] + ['setblock %d %d %d %s' % q[:4] for q in p.extra()]},
            'undo': {'why': 'first of all steps of the undo, in ONE tick; then every cell goes back as the pack remembers it (the water of the pit first). Nobody may be in the shaft: ask people to step out', 'commands': clear + gone + ['kill @e[type=minecraft:item,%s]' % box],
                     'people_in_the_shaft': 'execute if entity @e[%s,type=!create:stationary_contraption,type=!create:super_glue,type=!minecraft:marker,type=!minecraft:item]' % box}}

def power():
    """machine hall of the power station (stand y 69) to the turbine terrace (stand y 108); the passage to it belongs to station.py"""
    p = Lift(-1245, 4845, [(68, 'HALL', 'Machine hall', 'Machine hall'), (107, 'TURB', 'Turbines', 'Turbines')], 'east', lambda y: y >= 107); p.shaft()
    for f in p.F:
        for w in range(-2, 3):
            for v in (1, 2, 3):
                if not p.has(3, f + v, w): p.at(3, f + v, w, AIR)
    j = out(p, 'lift 3: machine hall to the turbine terrace, 39 blocks, doors EAST; world coordinates (overworld). cells = [x, y, z, number in palette], in the order to set them; they go OVER the cells of the power station', 'power:lift/again')
    j['test_ways'] = [['  through the passage past the door', [-1241, 69, 4847], [-1241, 69, 4843]], ['  over the terrace past the door', [-1240, 108, 4842], [-1240, 108, 4848]]]
    return j

def hill():
    """Great Hall (stand y 69) to the hilltop (stand y 100), doors WEST. In the hall it fills the corner between the stair tower and the south wall, flush with the east wall (one empty decoration barrel goes);
    above it a bridge of seven blocks to the hill path (x -1258..-1256)"""
    p = Lift(-1246, 4940, [(68, 'HALL', 'Great Hall', 'Great Hall'), (99, 'HILL', 'Hilltop', 'Hilltop')], 'west', lambda y: 68 <= y <= 86 or y >= 97); p.shaft()
    for f in p.F:
        for w in range(-1, 3):
            for v in (1, 2, 3):
                if not p.has(3, f + v, w): p.at(3, f + v, w, AIR)
        for v in (1, 2): p.at(3, f + v, -2, AIR)
    under = {3: 93, 6: 94, 9: 96}                            # piers go down into the ground here
    for u in range(3, 10):
        for w in range(-2, 3):
            p.at(u, 99, w, 'minecraft:polished_andesite' if abs(w) < 2 else BRICK)
            if abs(w) < 2: p.at(u, 98, w, 'minecraft:stone_brick_slab[type=top,waterlogged=false]')
            elif u in under:
                for y in range(under[u], 99): p.at(u, y, w, BRICK)
            for y in range(100, 104 if abs(w) < 2 else 101):
                if not p.has(u, y, w): p.at(u, y, w, AIR)
            if abs(w) == 2 and u > 3: p.at(u, 100, w, 'minecraft:stone_brick_wall[east=low,north=none,south=none,up=true,waterlogged=false,west=low]', 'small')
    for u in (4, 9):
        for w in (-2, 2): p.at(u, 101, w, 'minecraft:lantern[hanging=false,waterlogged=false]', 'small')
    j = out(p, 'lift 2: Great Hall to the hilltop, 31 blocks, doors WEST; world coordinates (overworld). cells = [x, y, z, number in palette], in the order to set them', 'power:lift/again_hill')
    j['test_ways'] = [['  in the hall round the lift they walk on', [-1252, 69, 4933], [-1252, 69, 4943]], ['  into the stair tower', [-1258, 69, 4923], [-1247, 69, 4932]], ['  on the hill over the bridge to the path', [-1251, 100, 4940], [-1257, 101, 4938]]]
    return j

def same():
    """the shaft of the main lift out of this builder against lift.py: only cells that lift.py adds for the factory and the gallery may be missing or different"""
    p = Lift(M.CX, M.CZ, M.STOPS, 'east', lambda y: y >= M.F3); p.shaft(); q = M.build(); X = range(M.CX - 2, M.CX + 3)
    bad = [(k, p.C.get(k), q.C.get(k)) for k in sorted(set(p.C) | set(q.C)) if k[0] in X and k[2] in range(M.CZ - 2, M.CZ + 3) and p.C.get(k) != q.C.get(k)]; bc = [k for k in set(p.cabin) | set(q.cabin) if p.cabin.get(k) != q.cabin.get(k)]
    print('cells of the ring and shaft that differ from lift.py: %d %s; cabin blocks that differ: %d' % (len(bad), bad[:6], len(bc)))

if __name__ == '__main__':
    if sys.argv[1] == 'same': same(); sys.exit()
    j = {'hill': hill, 'power': power}[sys.argv[1]](); o = os.path.abspath(sys.argv[2]); os.makedirs(o, exist_ok=True); b = json.dumps(j, separators=(',', ':')).encode(); f = o + '/lift_%s.json' % sys.argv[1]; pathlib.Path(f).write_bytes(b)
    c = collections.Counter(j['palette'][i]['step'] for *_, i in j['cells']); print('%s: cells %d %s, cabin %d, palette %d, box %s, sha256 %s, %d bytes' % (sys.argv[1], len(j['cells']), dict(c), len(j['cabin']), len(j['palette']), j['box'], hashlib.sha256(b).hexdigest(), len(b)))
