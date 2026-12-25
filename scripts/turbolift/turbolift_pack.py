#!/usr/bin/env python3
"""Writes pack/datapacks/turbolift_pack.zip: ten cabins that all look the same; whoever chooses a place on the panel gets out there a few seconds later.

    python3 scripts/turbolift/turbolift_pack.py                       writes the zip into the kit's place and prints its sha256 (then: python3 scripts/base_kit.py add --replace pack/datapacks/turbolift_pack.zip)
    python3 scripts/turbolift/turbolift_pack.py <file.zip>            the same, but somewhere else: to look at it or to test it
    python3 scripts/turbolift/turbolift_pack.py --ready <folder>      the zip and what the release test program wants beside it (list of blocks, exact words, sha256)
    python3 scripts/turbolift/turbolift_pack.py --lite <file.zip>     for a small test server with a few mods only: it does not ask for vehicles and takes every place as built, only the factory it asks for (a little pack can play its part)
    OLD_LAND=<folder> python3 scripts/turbolift/turbolift_pack.py <file.zip> --record      a new place needs new land: reads it in a copy of the world and writes oldland.json anew

Same inputs -> the same file, byte for byte. A pure data pack, no server script. What it does, its messages and its tests: docs/airbase/TURBOLIFT.md. Never edit the zip. Tests: python3 scripts/test_turbolift_pack.py

  stations.py       the list of the places: one more place = one more line there
  cabin.py          the design of the cabin and the nine parts of its door
  oldland.json      the land before the work, as it was in the copy of the world of 2026-12-24, 10:12 PM Pacific: only the places that this program reads. The undo brings it back
  ../factory/factory_pack.py      the list of the finished factory: the Factory's cabin stands in the wall of its engine room, so there the undo brings back the factory's blocks, or the natural rock when the factory is gone

First half of this file: doors, panel, lights and the ride. Second half: the typed lines start, check, stop, undo. Local frame of a cabin: x right, z depth (door wall z -2, back wall z +2), y = height above the
cabin's floor; a passenger who looks at the panel has +x on the left.

The state of station n (scores of the objective turbolift):
  ok 1 = the cabin stands and works | d 0 asleep, 1 awake with shut doors, 2 open | c how long nobody is near | r 0 nothing, 1 the group waits for the other cabin, 2 it rides | to where | w how long it waits | t age of the ride
  a = the station a group comes from (0 = nobody comes) | p 0 not looked at, 1 the other cabin is ready, 3 it cannot be used | j jump now | u age of the arrival | q clock of the lights | g way of the lights | h copy of g | v way of the lights after the jump | e extra ticks after a far jump"""
import hashlib, io, json, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..')); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'groundpack'), os.path.join(HERE, '..', 'factory')]
import cabin as C  # noqa: E402
import factory_pack  # noqa: E402
import oldland  # noqa: E402
import stations as ST  # noqa: E402
ZIP = os.path.join(ROOT, 'pack', 'datapacks', 'turbolift_pack.zip')

LITE = '--lite' in sys.argv
NS, OB, P = 'turbolift', 'turbolift', '[Turbolift]'
AIR = 'minecraft:air'; DOOR = 'ad_astra:iron_sliding_door'; STEP = 'ad_astra:marked_iron_pillar'; SIGN = 'minecraft:spruce_wall_sign'; bid = lambda s: s.split('[')[0]
L = oldland.load(HERE + '/oldland.json'); FACTORY = factory_pack.CELL
# Lower than UNDER a cabin stands in the finished factory. Its old land = the natural rock of oldland.json (rock) and on top of it what the factory's pack has set there (at)
UNDER = 60; only = lambda s, y: s if not LITE or s.startswith('minecraft:') else AIR if y < UNDER else 'minecraft:short_grass'          # (a small test server does not know blocks of other mods)
def rock(x, y, z): return only(L.at(x, y, z), y)
def at(x, y, z): return only(FACTORY[x, y, z], y) if y < UNDER and (x, y, z) in FACTORY else rock(x, y, z)


def f(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.'); return '0' if s in ('-0', '') else s


def g(v):                                                                    # a number inside entity data
    s = f(v); return (s if '.' in s else s + '.0') + 'f'


class Station:
    def __init__(s, row):
        s.n, s.name, s.cx, s.fy, s.cz, s.face, s.col, s.row, s.need = row; s.need = () if LITE and s.n not in ST.GONE else s.need; s.gone, s.work = ST.GONE.get(s.n, (None, None)); s.there = ' ' + s.gone.replace('unless ', 'if ', 1) if s.gone else ''; s.t = C.TURN[s.face]; s.at = (s.cx, s.fy, s.cz)
        s.new = dict(C.place(C.cells(), s.at, s.face)); s.sign = s.cell(0, 4, -3); s.new[s.sign] = '%s[facing=%s,waterlogged=false]' % (SIGN, C.LETTER[s.face])
        s.old = {c: at(*c) for c in s.new}; s.rock = {c: rock(*c) for c in s.new} if s.gone else None; s.ctl = s.cell(0, 1, -2); s.way = [s.cell(0, y, z) for z in (-3, -4) for y in (1, 2)]
        dr = {c: q for c, q in s.new.items() if bid(q) == DOOR}; assert len(dr) == 9 and all(C.controller(q, c) == s.ctl for c, q in dr.items()), 'the parts of the door do not find their controller: ' + s.name
        s.ring = [c for x in range(-2, 3) for z in range(-2, 3) for c in [s.cell(x, 0, z)] if c not in s.new]          # the ground under the walls: grass turns to earth there
        s.inner = [s.cell(x, y, z) for y in (1, 2) for x in (-1, 0, 1) for z in (-1, 0, 1)]              # where people stand (a lamp under the ceiling does no harm)
        s.floor = [s.cell(x, 0, z) for x in (-1, 0, 1) for z in (-1, 0, 1)]
        s.chunks = sorted({(c[0] >> 4, c[2] >> 4) for c in s.new if c != s.sign})

    def cell(s, x, y, z):                                                    # local block -> world block (y 0 = floor block)
        a, b = C.turn(x, z, s.t); return (s.cx + a, s.fy + y, s.cz + b)

    def pt(s, x, y, z):                                                      # local point -> world point (y 0 = where the feet stand)
        a, b = C.turn(x, z, s.t); return (s.cx + .5 + a, s.fy + 1 + y, s.cz + .5 + b)

    def vol(s, x0, x1, y0, y1, z0, z1):                                      # selector: everything whose body touches this local box
        a, b = s.pt(x0, y0, z0), s.pt(x1, y1, z1); lo = [min(p, q) for p, q in zip(a, b)]; hi = [max(p, q) for p, q in zip(a, b)]
        assert all(h - l >= 1 - 1e-9 for l, h in zip(lo, hi)), (lo, hi)
        return 'x=%s,y=%s,z=%s,dx=%s,dy=%s,dz=%s' % (*map(f, lo), *(f(max(0, h - l - 1)) for l, h in zip(lo, hi)))

    ins = property(lambda s: s.vol(-1.4, 1.4, .05, 2.9, -2.2, 1.4))          # who is in the cabin when the door is shut
    leaf = property(lambda s: s.vol(-1.4, 1.4, .05, 2.9, -3.2, -2.2))        # with ins: who stands where the door shuts
    occ = property(lambda s: s.vol(-1.4, 1.4, .05, 2.9, -2.45, 1.4))         # cabin and doorway: this has to be free for a group that comes
    near = property(lambda s: s.vol(-2.4, 2.4, -.4, 2.9, -7.9, 1.4))         # here the doors open (a leaf needs 1.35 s, a walker 1.3 s from here to the door)
    far = property(lambda s: s.vol(-9, 9, -2, 5, -15, 3))                    # here the station wakes up
    wall = property(lambda s: s.vol(-2.2, 2.2, .05, 3.9, -2.2, 2.2))         # with NOT ins: somebody is in the wall of the cabin (they left the game here before it was built)
    body = property(lambda s: s.vol(-2.5, 2.5, -1, 4, -2.5, 2.5))            # the cabin with its walls (for panel and lights)
    out = property(lambda s: s.pt(0, .05, -3.6))                             # in front of the door
    yaw = property(lambda s: {'n': 180, 'e': 270, 's': 0, 'w': 90}[s.face])  # a text on the back wall looks to the door


ALL = [Station(r) for r in ST.STATIONS if r[0] not in ST.LATER]; NUM = [s.n for s in ALL]

# ------------------------------------------------------------------------------------------------ helpers for commands
b3 = lambda c: '%d %d %d' % tuple(c)
p3 = lambda c: ' '.join(f(v) for v in c)
fn = lambda n: 'function %s:%s' % (NS, n)
sc = lambda n, v: 'scoreboard players set #%s %s %d' % (n, OB, v)
op = lambda a, o, b: 'scoreboard players operation #%s %s %s #%s %s' % (a, OB, o, b, OB)
cp = lambda a, b: op(a, '=', b)
add = lambda n, k=1: 'scoreboard players %s #%s %s %d' % ('add' if k >= 0 else 'remove', n, OB, abs(k))
iff = lambda n, r: 'if score #%s %s matches %s' % (n, OB, r)
unl = lambda n, r: 'unless score #%s %s matches %s' % (n, OB, r)
same = lambda a, b: 'if score #%s %s = #%s %s' % (a, OB, b, OB)
ex = lambda *a: 'execute ' + ' '.join(a[:-1]) + ' run ' + a[-1]
now = lambda n: 'execute store result score #%s %s run time query gametime' % (n, OB)
LONG = []
def say(t):
    full = re.sub(r'\$\(\w+\)', '-11065', '%s %s' % (P, t)); assert len(full) <= 256, (len(full), full); assert not re.search(r"['’]", t), t; LONG.append(len(full)); return 'say %s %s' % (P, t)
def js(t, c=None, **k): return json.dumps({'text': t, **({'color': c} if c else {}), **k})
def bar(where, t, c='aqua'): return 'title @a[%s,gamemode=!spectator] actionbar %s' % (where, js(t, c))
def tag(v): return json.dumps({'replace': False, 'values': [q if q.startswith(('minecraft:', '#minecraft:')) else {'id': q, 'required': False} for q in v]}, indent=0) + '\n'
def sound(who, s, name, vol, pitch): return 'playsound minecraft:%s block @a[%s] %s %s %s' % (name, who, p3(s.pt(0, 1.5, 0)), vol, pitch)

# ------------------------------------------------------------------------------------------------ what is drawn: panel, lights, window plates
COLX = {0: .775, 1: -.775}; ROWY = [2.36, 2.08, 1.80, 1.52, 1.24]; PW, PH = 1.37, .235; BTN = 1.55      # the touch field is wider than 1.5: such a thing cannot be picked up by hand (Carry On, maxEntityWidth)
CY, OLIVE, YEL, GRAY, BLACK = ('minecraft:%s_concrete' % q for q in ('light_blue', 'green', 'yellow', 'gray', 'black'))
KINDS = ('block_display', 'text_display', 'interaction')
TAGS = lambda s, *t: '["tl","tl_s%d"%s]' % (s.n, ''.join(',"%s"' % q for q in t))
def trans(scale, move=None): return '{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],scale:[%s],translation:[%s]}' % (','.join(g(v) for v in scale), ','.join(g(v) for v in (move or [-v / 2 for v in scale])))
def plate(s, x, y, z, w, h, d, block, tags, still=False):                     # a flat box: w along the wall with the panel, h high, d deep; still = no size yet
    sz = (w, h, d) if s.t % 2 == 0 else (d, h, w)
    return 'summon minecraft:block_display %s {Tags:%s,block_state:{Name:"%s"},brightness:{sky:15,block:15},view_range:0.4f,shadow_strength:0f,transformation:%s}' % (p3(s.pt(x, y, z)), TAGS(s, *tags), block, trans((0, 0, 0), (0, 0, 0)) if still else trans(sz))
def text(s, x, y, z, k, t, c, tags, bold=False):                              # y = middle of the letters
    return "summon minecraft:text_display %s {Tags:%s,Rotation:[%s,0f],text:'%s',background:0,brightness:{sky:15,block:15},view_range:0.4f,line_width:400,alignment:center,transformation:%s}" % (p3(s.pt(x, y - .125 * k, z)), TAGS(s, *tags), g(s.yaw), js(t, c, **({'bold': True} if bold else {})), trans((k, k, k), (0, 0, 0)))
def paint(s, m, block): return 'execute as @e[type=minecraft:block_display,tag=tl_plate,tag=tl_to%d,%s] run data merge entity @s {block_state:{Name:"%s"}}' % (m.n, s.body, block)
def label(s, t, txt, c): return "execute as @e[type=minecraft:text_display,tag=%s,%s] run data merge entity @s {text:'%s'}" % (t, s.body, js(txt, c))
HINT = 'Click a place, or look at it and sneak.'
rest = lambda s: 'You are at: %s' % s.name
def here(s, m): return [paint(s, m, GRAY), label(s, 'tl_name%d' % m.n, m.name, 'gray')]        # in cabin s: the ride starts (or started) at m
def goes(s, m): return [paint(s, m, YEL), label(s, 'tl_name%d' % m.n, m.name, 'black'), label(s, 'tl_sub', 'Going to ' + m.name, 'yellow'), label(s, 'tl_hint', '', 'gray')]

def panel(s):
    """title, a line under it, and a plate with a name for every station that stands"""
    o = ['# panel, lights (still without size) and touch fields of ' + s.name] + ['kill @e[type=minecraft:%s,tag=tl_s%d]' % (q, s.n) for q in KINDS]
    o += [text(s, 0, 2.83, 1.46, .8, 'TURBOLIFT', 'aqua', ('tl_head',), True), text(s, 0, 2.61, 1.46, .5, rest(s), 'white', ('tl_sub',)), text(s, 0, 1.055, 1.46, .4, HINT, 'gray', ('tl_hint',))]
    for m in ALL:
        x, y = COLX[m.col], ROWY[m.row]; q = 'execute %s%s run ' % (iff('ok%d' % m.n, 1), m.there)
        o += [q + plate(s, x, y, 1.488, PW, PH, .02, OLIVE, ('tl_plate', 'tl_to%d' % m.n)), q + plate(s, x + PW / 2 - .02, y, 1.484, .035, PH, .024, CY, ('tl_edge',)), q + text(s, x - .01, y - .012, 1.468, .62, m.name, 'white', ('tl_name', 'tl_name%d' % m.n)),
              q + 'summon minecraft:interaction %s {Tags:%s,width:%s,height:%s,response:1b}' % (p3(s.pt(x, y - .135, 1.5 + BTN / 2 - .06)), TAGS(s, 'tl_btn', 'tl_go%d' % m.n), g(BTN), g(.27))]
    return o + [plate(s, x, 1.5, 0, 0, 0, 0, 'minecraft:white_concrete' if k % 2 else CY, ('tl_bar', 'tl_b%d' % k), True) for k in range(4) for x in (-1.492, 1.492)]

TH, BW, BH = .02, .30, .84; GAP, CYC = 8, 32                                  # light bar: thickness, length along the wall, height; one light every 8 ticks (2.5 a second, no fast flicker), four lights
MODES = {1: ('z', 1), 2: ('z', -1), 3: ('y', 1), 4: ('y', -1)}               # which way the light runs: 1 to the panel, 2 to the door, 3 up, 4 down
def bars(s, mode):
    """three commands for one light: back to the start (no size), grow and run to the middle, run to the end and vanish; the players' games draw the way between"""
    ax, sg = MODES[mode]; o = [cp('ph', 'q%d' % s.n), op('ph', '%=', 'cyc')]
    def tr(pos, on):
        if ax == 'z': L, H, dz, dy = BW * on, BH * (1 if on else .3), pos * 1.33 * sg, 0
        else: L, H, dz, dy = 2.86 * (1 if on else .3), .16 * on, 0, pos * .40 * sg
        a, b = C.turn(0, dz, s.t); w = (TH, H, L) if s.t % 2 == 0 else (L, H, TH); return trans(w, (a - w[0] / 2, dy - w[1] / 2, b - w[2] / 2))
    for k in range(4):
        for ph, dur, pos, on in ((0, 0, -1, 0), (1, 5, 0, 1), (6, 5, 1, 0)):
            o.append('execute %s as @e[type=minecraft:block_display,tag=tl_b%d,%s] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (iff('ph', (ph + GAP * k) % CYC), k, s.body, dur, tr(pos, on)))
    for i in (0, 1):                                                         # a small light passes behind the window slits of the door
        for ph, dur, pos, wd in ((2, 0, -1, 0), (3, 4, 0, .09), (7, 4, 1, 0), (18, 0, -1, 0), (19, 4, 0, .09), (23, 4, 1, 0)):
            a, b = C.turn(pos * .27 * (sg if ax == 'z' else 1), 0, s.t); w = (wd, .42, .012) if s.t % 2 == 0 else (.012, .42, wd)
            o.append('execute %s as @e[type=minecraft:block_display,tag=tl_w%d,%s] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (iff('ph', ph), i, s.body, dur, trans(w, (a - w[0] / 2, -.21, b - w[2] / 2))))
    return o
def plates(s):
    """dark plates in the two window slits of the shut door: nobody sees through them that the world outside changes"""
    o = ['kill @e[type=minecraft:block_display,tag=tl_win,%s]' % s.body]
    for x, i in ((-.78, 0), (.78, 1)): o += [plate(s, x, 1.594, -2.345, 1.0, .74, .02, BLACK, ('tl_win',)), plate(s, x, 1.594, -2.300, 0, 0, 0, CY, ('tl_win', 'tl_w%d' % i), True)]
    return o


def door(s, open_, locked):
    """all nine parts, and only where a part of the door stands: a broken door does not come back by itself"""
    o = []
    for (px, py), part in sorted(C.PART.items(), key=lambda q: q[1] != 'bottom'): c = b3(s.cell(px, 1 + py, -2)); o.append('execute if block %s %s run setblock %s %s' % (c, DOOR, c, C.door_state(C.LETTER[s.face], part, open_, locked)))
    return o


def way(a, b):
    """how the lights run on the way from a to b: against the way of travel; and what they do after the jump when it goes up or down"""
    x, z = C.turn(b.cx - a.cx, b.cz - a.cz, (4 - a.t) % 4); dy = b.fy - a.fy
    return ((2 if z > 0 else 1) if abs(z) >= abs(x) else (2 if x > 0 else 1)), (4 if dy >= 8 else 3 if dy <= -8 else 0)


FAR = 7                                                                      # chunks: over this distance a player's game does not know the land there yet. Measured with a real game client: an empty blue moment; so it is dark for a moment (blindness), and the ride lasts longer
far_ = lambda a, b: max(abs((a.cx >> 4) - (b.cx >> 4)), abs((a.cz >> 4) - (b.cz >> 4))) > FAR
T_SHUT, T_HUM, T_LIGHT, T_WIN, T_JUMP, T_PUSH, T_BACK = 12, 38, 40, 47, 72, 200, 300; U_DARK, U_OPEN, U_FAR = 30, 34, 30; W_PUSH, W_MAX = 300, 600       # ticks
FN, TG, ADV, PRED = {}, {}, {}, {}
KEYS = ('d', 'c', 'r', 'to', 'w', 't', 'a', 'p', 'j', 'u', 'q', 'g', 'h', 'v', 'e')
SIT = 'execute as %s run ride @s dismount'


def front(s): return fn('front/%d' % s.n) if s.gone else 'tp @s ' + p3(s.out)           # @s comes in front of the door


def rides():
    F = FN; K = lambda k, n: '%s%d' % (k, n)
    PRED['sneak'] = {'condition': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'flags': {'is_sneaking': True}}}
    ADV['root'] = {'criteria': {'never': {'trigger': 'minecraft:impossible'}}}
    F['load'] = ['# runs when the server starts and after /reload', 'scoreboard objectives add %s dummy' % OB, sc('cyc', CYC), '# every score that is asked for exists (0 as long as nothing happened)'] + [add(k, 0) for k in ('run', 'watch', 'ask')] + [add(K(k, n), 0) for n in NUM for k in ('ok',) + KEYS] + ['schedule function turbolift:tidy 10s replace']
    F['tidy'] = ['# after a start of the server: a ride that was cut off ends here, and no land stays loaded for it; a start or an undo that was cut off goes on', fn('i/again'), fn('alive'), ex(iff('run', 1), 'return 0')] + [fn('let/%d' % n) for n in NUM]
    # ================================================================ 1. somebody comes near: the game itself asks every player once a second where they are
    F['alive'] = ['# is a loop dead although it should run (a power cut, a stop that did not write everything)? Then all doors go back to normal', now('now'), sc('dead', 0)] + [
        l for k, b in (('watch', 'bw'), ('run', 'br')) for l in (cp('x', 'now'), op('x', '-=', b), ex(iff(k, 1), unl('x', '0..60'), sc('dead', 1)))] + [ex(iff('dead', 1), fn('reset'))]
    F['begin'] = ['# the loop that looks who is near', sc('watch', 1), now('bw'), 'schedule function turbolift:watch 1t replace']
    F['watch'] = ['# every 4 ticks, only while somebody is near a cabin', sc('any', 0), now('bw')] + [ex(iff(K('d', n), '1..'), fn('watch/%d' % n)) for n in NUM] + [cp('watch', 'any'), ex(iff('any', 1), 'schedule function turbolift:watch 4t replace')]
    for s in ALL:
        n = s.n; a, b = s.pt(-9, -2, -15), s.pt(9, 5, 3)
        ADV['near/%d' % n] = {'parent': NS + ':root', 'criteria': {'near': {'trigger': 'minecraft:location', 'conditions': {'player': [{'condition': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {
            'location': {'dimension': 'minecraft:overworld', 'position': {k: {'min': round(min(p, q), 3), 'max': round(max(p, q), 3)} for k, p, q in zip('xyz', a, b)}}}}]}}}, 'rewards': {'function': '%s:near/%d' % (NS, n)}}
        F['near/%d' % n] = ['# the player @s is near: ' + s.name, 'advancement revoke @s from turbolift:root', ex('if entity @s[gamemode=spectator]', 'return 0'), ex('unless loaded ' + b3(s.at), 'return 0'), ex(unl(K('ok', n), 1), 'return run ' + fn('off/%d' % n)),
                            ex('unless block %s %s' % (b3(s.ctl), DOOR), 'return run ' + fn('gone/%d' % n)), ex('if entity @s[%s]' % s.wall, 'unless entity @s[%s]' % s.ins, front(s)), fn('alive'), ex(iff(K('d', n), 0), iff(K('a', n), 0), fn('up/%d' % n))]
        F['off/%d' % n] = ['# this cabin is switched off or gone. Nobody stays locked in or in a block: whoever is inside a standing cabin gets an open door, whoever comes back into the game where the ground is filled again comes to the front',
                           ex('unless entity @s[%s]' % s.wall, 'return 0'), ex('if block %s %s' % (b3(s.ctl), DOOR), 'if entity @s[%s]' % s.ins, 'return run ' + fn(('out_of/%d' if s.gone else 'door/%d_open') % n)), 'execute at @s if block ~ ~1.6 ~ #turbolift:free run return 0', front(s)]
        if s.gone: F['front/%d' % n] = ['# in front of the door; where that place is gone (rock) into the Great Hall'] + [ex('unless block %s #turbolift:free' % b3(c), 'return run tp @s ' + p3(ALL[0].out)) for c in s.way] + ['tp @s ' + p3(s.out)]
        F['up/%d' % n] = [sc(K('d', n), 1), sc(K('c', n), 0), '# a power cut can leave the door of a sleeping cabin open or locked', ex('unless block %s %s[open=false,locked=false]' % (b3(s.ctl), DOOR), fn('door/%d_shut' % n)), fn('begin')]
        if s.gone: F['out_of/%d' % n] = ['# switched off, and @s is in the cabin: the door opens; is there rock behind it, he is brought out', fn('door/%d_open' % n)] + [ex('unless block %s #turbolift:free' % b3(c), 'return run ' + fn('front/%d' % n)) for c in s.way]
        F['gone/%d' % n] = ['# the door of this cabin is broken: out of order until /function turbolift:start', sc(K('ok', n), 0), sc(K('d', n), 0), fn('dark/%d' % n), 'title @s actionbar ' + js('The turbolift here is out of order.', 'yellow')]
        F['watch/%d' % n] = [sc('any', 1), '# during a ride the ride decides about the doors', ex(iff(K('r', n), 2), 'return 0'), ex(iff(K('a', n), '1..'), 'return 0'),
                             ex('if entity @a[%s,gamemode=!spectator]' % s.near, 'return run ' + fn('here/%d' % n)), ex(iff(K('d', n), 2), add(K('c', n))), ex(iff(K('d', n), 2), iff(K('c', n), '5..'), 'return run ' + fn('shut/%d' % n)),
                             ex(iff(K('d', n), 1), 'unless entity @a[%s,gamemode=!spectator]' % s.far, sc(K('d', n), 0))]
        F['here/%d' % n] = [sc(K('c', n), 0), ex(iff(K('d', n), 1), 'return run ' + fn('open/%d' % n)), '# is the door really open? (a power cut can bring an older door back)', ex('unless block %s %s[open=true,locked=false]' % (b3(s.ctl), DOOR), fn('door/%d_open' % n)),
                            ex(iff(K('r', n), 0), fn('sneak/%d' % n))]
        F['sneak/%d' % n] = ['# only a fresh press of the sneak key inside the cabin counts: the mark tl_up = he stood upright in here a moment ago', 'execute as @a[%s,gamemode=!spectator,tag=tl_up,predicate=turbolift:sneak,limit=1] run %s' % (s.ins, fn('look/%d' % n)), 'tag @a[%s,tag=tl_up] remove tl_up' % s.far, 'tag @a[%s,gamemode=!spectator,predicate=!turbolift:sneak] add tl_up' % s.ins]
        F['open/%d' % n] = [sc(K('d', n), 2), sc(K('c', n), 0), fn('door/%d_open' % n), fn('panel/%d' % n), fn('style/%d' % n)]
        F['shut/%d' % n] = ['# nobody is near any more', sc(K('d', n), 1), sc(K('c', n), 0), sc(K('r', n), 0), fn('out/%d' % n), fn('door/%d_shut' % n), fn('dark/%d' % n)]
        F['dark/%d' % n] = ['kill @e[type=minecraft:%s,tag=tl_s%d]' % (q, n) for q in KINDS]
        F['door/%d_open' % n], F['door/%d_shut' % n], F['door/%d_lock' % n] = door(s, True, False), door(s, False, False), door(s, False, True)
        F['panel/%d' % n] = panel(s); F['plates/%d' % n] = plates(s)
        F['style/%d' % n] = ['# all plates as usual, this place grey'] + ['execute as @e[type=minecraft:block_display,tag=tl_plate,%s] run data merge entity @s {block_state:{Name:"%s"}}' % (s.body, OLIVE)] + [label(s, 'tl_name%d' % m.n, m.name, 'white') for m in ALL if m is not s] + here(s, s) + [label(s, 'tl_sub', rest(s), 'white'), label(s, 'tl_hint', HINT, 'gray')]
        # who does not travel steps out: everything alive but players, and boats and carts. A player who sits on something gets off first
        F['down/%d' % n] = ['# whoever sits on a horse, in a boat or on another player gets off and stays in the cabin', 'tag @a[%s,gamemode=!spectator] add tl_in' % s.ins, SIT % '@a[tag=tl_in]', 'execute as @a[tag=tl_in] unless entity @s[%s] run tp @s %s' % (s.ins, p3(s.pt(0, .05, .2))), 'tag @a remove tl_in']
        F['out/%d' % n] = ['execute as @e[type=!#turbolift:stays,%s] run %s' % (s.occ, fn('out/%d_one' % n))]
        F['out/%d_one' % n] = ['execute unless entity @s[type=#turbolift:cart] unless data entity @s Health run return 0', sc('put', 1), '# only where it has room; otherwise it stays in the cabin'] + [ex('unless block %s #turbolift:free' % b3(s.cell(0, y, -4)), 'return 0') for y in (1, 2)] + ['tp @s ' + p3(s.out)]
        # ================================================================ 2. somebody chooses a place: a click on its name (right or left), or a look at it and sneaking (the colony and land claims stop clicks of guests, a look they cannot stop)
        F['look/%d' % n] = ['# @s has just begun to sneak in this cabin: at which name does he look?', sc('m', 0), sc('ray', 0), '# he looked at it before he bent down: from the height of the eyes of somebody who stands', 'execute at @s positioned ~ ~1.62 ~ run ' + fn('ray'), ex(iff('m', '1..'), fn('ask/%d' % n))]
        F['ask/%d' % n] = ['# the player @s in this cabin chose place number m', ex(iff('m', n), 'return run title @s actionbar ' + js('You are at this place already: ' + s.name, 'aqua'))] + [ex(iff('m', m.n), m.gone, 'return run title @s actionbar ' + js('That place is not there any more.', 'yellow')) for m in ALL if m.gone and m is not s] + [ex(iff(K('r', n), 2), 'return 0'), ex(iff(K('a', n), '1..'), 'return 0')] + [
            ex(iff('m', m.n), unl(K('ok', m.n), 1), 'return 0') for m in ALL if m is not s] + [cp(K('to', n), 'm'), sc(K('w', n), 0), sc(K('r', n), 1), fn('style/%d' % n)] + [ex(iff('m', m.n), fn('mark/%d_%d' % (n, m.n))) for m in ALL if m is not s] + [
            sound(s.occ, s, 'block.note_block.bit', 0.7, 1.6), ex(unl('run', 1), 'schedule function turbolift:run 1t replace'), sc('run', 1), now('br')]
        for m in ALL:
            if m is not s: F['mark/%d_%d' % (n, m.n)] = ['# in cabin %d: the ride goes to %s' % (n, m.name)] + goes(s, m)
    for m in ALL:
        q = [{'condition': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'type': 'minecraft:interaction', 'nbt': '{Tags:["tl_go%d"]}' % m.n}}]
        ADV['go/%d' % m.n] = {'parent': NS + ':root', 'criteria': {'right': {'trigger': 'minecraft:player_interacted_with_entity', 'conditions': {'entity': q}}, 'left': {'trigger': 'minecraft:player_hurt_entity', 'conditions': {'entity': q}}}, 'requirements': [['right', 'left']], 'rewards': {'function': '%s:go/%d' % (NS, m.n)}}
        F['go/%d' % m.n] = ['# @s clicked the name: ' + m.name, 'advancement revoke @s from turbolift:root', ex('if entity @s[gamemode=spectator]', 'return 0'), sc('m', m.n)] + [ex(iff(K('d', s.n), 2), 'if entity @s[%s]' % s.ins, 'return run ' + fn('ask/%d' % s.n)) for s in ALL]
    F['ray'] = ['# one step along the view, 10 cm: is there a touch field?', add('ray'), 'execute as @e[type=minecraft:interaction,tag=tl_btn,dx=0,dy=0,dz=0] positioned ~-1 ~-1 ~-1 if entity @s[dx=0,dy=0,dz=0] run return run ' + fn('seen'), ex(iff('ray', '..45'), 'positioned ^ ^ ^0.1', fn('ray'))]
    F['seen'] = [ex('if entity @s[tag=tl_go%d]' % m.n, sc('m', m.n)) for m in ALL]
    # ================================================================ 3. the rides
    F['run'] = ['# every tick, only while somebody rides or waits', sc('more', 0), now('br')] + [ex(iff(K('r', n), 1), fn('wait/%d' % n)) for n in NUM] + [ex(iff(K('r', n), 2), fn('ride/%d' % n)) for n in NUM] + [
        '# everybody who jumps in this tick is marked now'] + [ex(iff(K('j', n), 1), fn('jump/%d' % n)) for n in NUM] + [ex(iff(K('u', n), '1..'), fn('land/%d' % n)) for n in NUM] + [cp('run', 'more'), ex(iff('more', 1), 'schedule function turbolift:run 1t replace')]
    for s in ALL:
        n = s.n; others = [m for m in ALL if m is not s]; nobody = 'unless entity @a[%s,gamemode=!spectator]'
        to = lambda m: iff(K('to', n), m.n)
        # -------- the other cabin has to be free first
        F['wait/%d' % n] = [sc('more', 1), add(K('w', n)), ex(nobody % s.ins, 'return run ' + fn('drop/%d' % n)), sc('free', 0), sc('n', n)] + [ex(to(m), 'return run ' + fn('wait/%d_%d' % (n, m.n))) for m in others]
        for m in others:
            F['wait/%d_%d' % (n, m.n)] = [fn('free/%d' % m.n), ex(iff('free', '1..'), 'return run ' + fn('take/%d_%d' % (n, m.n))), ex(iff(K('w', n), 1), bar(s.ins, 'Somebody is in the cabin there. One moment, please.', 'yellow')), ex(iff(K('w', n), 1), bar(m.occ, 'Somebody wants to come here. Please step out of the cabin.', 'yellow')),
                                          ex(iff(K('w', n), W_PUSH), unl(K('r', m.n), '1..'), iff(K('a', m.n), 0), fn('push/%d' % m.n)), ex(iff(K('w', n), '%d..' % W_MAX), fn('sorry/%d' % n))]
        F['drop/%d' % n] = ['# all have left the cabin before the doors shut', sc(K('r', n), 0), ex(iff(K('d', n), 2), fn('style/%d' % n))]
        F['sorry/%d' % n] = [sc(K('r', n), 0), bar(s.ins, 'The cabin there is still busy. Please try again in a moment.', 'yellow'), fn('style/%d' % n)]
        F['push/%d' % n] = ['# somebody stands in this cabin and does not move, others wait for it: he comes to the front of the door (when there is room)'] + ([] if s.gone else [ex('unless block %s #turbolift:free' % b3(c), 'return 0') for c in s.way]) + [bar(s.occ, 'Others want to come here, so you stand in front of the door now.', 'yellow'), SIT % ('@a[%s,gamemode=!spectator]' % s.occ), 'execute as @a[%s,gamemode=!spectator] run %s' % (s.occ, front(s)) if s.gone else 'tp @a[%s,gamemode=!spectator] %s' % (s.occ, p3(s.out))]
        F['free/%d' % n] = ['# may the group in cabin number n come to %s? 1 = yes, 2 = yes, and the people here want to go there: both groups change places' % s.name, ex(iff(K('r', n), 2), 'return 0'), ex(iff(K('a', n), '1..'), 'return 0'), ex(iff(K('r', n), 1), same(K('to', n), 'n'), 'return run ' + sc('free', 2)), ex('if entity @a[%s,gamemode=!spectator]' % s.occ, 'return 0'), sc('free', 1)]
        # -------- the start
        F['go_/%d' % n] = ['# the doors of this cabin shut in a moment'] + [sc(K('r', n), 2)] + [sc(K(k, n), 0) for k in 'tjq'] + [bar(s.ins, 'The doors are closing.'), sound(s.occ, s, 'block.note_block.chime', 0.8, 1)]
        for m in others:
            mine = [sc(K('a', m.n), n), sc(K('p', m.n), 0), sc(K('g', n), way(s, m)[0]), sc(K('v', n), way(s, m)[1]), fn('go_/%d' % n)]
            F['take/%d_%d' % (n, m.n)] = ['# %s -> %s: both cabins belong to this ride now' % (s.name, m.name)] + mine + [ex(iff('free', 2), 'return run ' + fn('swap/%d_%d' % (m.n, n))), sc(K('g', m.n), way(s, m)[0]), '# if its doors stand open they shut now', ex(iff(K('d', m.n), 2), fn('door/%d_lock' % m.n)), ex(iff(K('d', m.n), 2), sc(K('d', m.n), 1))]
            F['swap/%d_%d' % (n, m.n)] = ['# the people here leave for %s in the same tick' % m.name] + mine
        F['hold/%d' % n] = ['# the land here has to be awake for a ride to this place; one chunk a tick, and only what nobody else holds is mine'] + [ex(iff('t', i + 1), unl('f%d_%d' % (n, i), 1), 'store success score #f%d_%d %s' % (n, i, OB), 'forceload add %d %d' % (cx * 16, cz * 16)) for i, (cx, cz) in enumerate(s.chunks)]
        F['let/%d' % n] = [l for i, (cx, cz) in enumerate(s.chunks) for l in (ex(iff('f%d_%d' % (n, i), 1), 'forceload remove %d %d' % (cx * 16, cz * 16)), sc('f%d_%d' % (n, i), 0))]
        F['ready/%d' % n] = ['# is the cabin at %s awake? Is its door whole, its floor there, and nothing in it?' % s.name] + ['execute unless loaded %d %d %d run return 0' % (cx * 16 + 8, s.fy, cz * 16 + 8) for cx, cz in s.chunks] + [sc(K('p', n), 3), ex('unless block %s %s' % (b3(s.ctl), DOOR), 'return 0')] + [
            ex('if block %s #turbolift:hole' % b3(c), 'return 0') for c in s.floor] + [ex('unless block %s #turbolift:free' % b3(c), 'return 0') for c in s.inner] + [sc(K('p', n), 1), '# the people here ride too: their own ride looks after this cabin', ex(iff(K('r', n), 2), 'return 0'),
            fn('out/%d' % n), fn('door/%d_lock' % n), fn('panel/%d' % n), '# the panel looks like the one in the other cabin'] + [ex(iff(K('a', n), m.n), fn('like/%d_%d' % (n, m.n))) for m in others]
        for m in others: F['like/%d_%d' % (n, m.n)] = here(s, m) + goes(s, s) + [ex(iff(K('t', m.n), '%d..' % T_WIN), fn('plates/%d' % n))]
        # -------- every tick of the ride
        F['ride/%d' % n] = [sc('more', 1), add(K('t', n)), cp('t', K('t', n))] + [ex(to(m), 'return run ' + fn('trip/%d_%d' % (n, m.n))) for m in others] + ['# no such place: should never happen', fn('stay/%d' % n)]
        for m in others:
            both = [iff(K('p', m.n), 1), unl(K('r', m.n), 2)]
            F['trip/%d_%d' % (n, m.n)] = ['# %s -> %s, once a tick; t = age of the ride' % (s.name, m.name)] + ([ex(m.gone, 'return run ' + fn('no/%d' % n))] if m.gone else []) + [ex(iff('t', '..%d' % len(m.chunks)), fn('hold/%d' % m.n)), ex(iff(K('p', m.n), 0), fn('ready/%d' % m.n)), ex(iff(K('p', m.n), 3), 'return run ' + fn('no/%d' % n)),
                ex(iff('t', T_SHUT), fn('close/%d' % n)), ex(iff(K('r', n), 0), 'return 0'), ex(iff('t', '%d..' % T_LIGHT), add(K('q', n))), ex(iff('t', T_HUM), fn('hum/%d' % n)), ex(iff('t', '%d..' % T_LIGHT), fn('lights/%d' % n)), '# the same light at the same moment in the other cabin',
                ex(iff('t', '%d..' % T_LIGHT), *both, cp(K('q', m.n), K('q', n))), ex(iff('t', '%d..' % T_LIGHT), *both, fn('lights/%d' % m.n)), ex(iff('t', T_WIN), fn('plates/%d' % n)), ex(iff('t', T_WIN), *both, fn('plates/%d' % m.n)), ex(iff('t', '%d..' % T_JUMP), fn('gate/%d_%d' % (n, m.n)))]
            F['gate/%d_%d' % (n, m.n)] = ['# is somebody in here, and is the other cabin awake and empty? Then the jump', ex(nobody % s.ins, 'return run ' + fn('empty/%d' % n)), sc('go', 0), sc('n', n), ex(iff(K('p', m.n), 1), fn('clear/%d' % m.n)), ex(iff('go', 1), 'return run ' + fn('ticket/%d' % n)), ex(iff('t', '%d..' % (T_JUMP + 30)), bar(s.ins, 'Somebody is in the cabin there. One moment, please.', 'yellow')), ex(iff('t', '%d..' % T_BACK), fn('back/%d' % n))]
        F['lights/%d' % n] = [ex(iff(K('g', n), k), 'return run ' + fn('bars/%d_%d' % (n, k))) for k in MODES]
        for k in MODES: F['bars/%d_%d' % (n, k)] = bars(s, k)
        F['hum/%d' % n] = [sound(s.ins, s, 'block.beacon.activate', 0.6, 1.3), sound(s.ins, s, 'block.beacon.ambient', 1, 1.5)]
        i = 2 if s.t % 2 == 0 else 0; step = ['~', '~', '~']; step[i] = f(s.pt(0, 0, -1.9)[i])
        F['close/%d' % n] = ['# is nobody in the cabin any more? Then no ride', ex(nobody % s.ins, 'return run ' + fn('cancel/%d' % n)), sc('put', 0), fn('down/%d' % n), '# who stands where the door shuts comes in, who may not travel goes out', 'execute as @a[%s,gamemode=!spectator] if entity @s[%s] at @s run tp @s %s' % (s.ins, s.leaf, ' '.join(step)), fn('out/%d' % n),
                             ex(iff('put', 1), bar(s.ins, 'Only players ride along. All others wait here.', 'yellow')), fn('door/%d_lock' % n), sc(K('d', n), 1)]
        # -------- the jump
        F['clear/%d' % n] = [ex(iff(K('r', n), 2), same(K('to', n), 'n'), 'return run ' + sc('go', 1)), ex('if entity @a[%s,gamemode=!spectator]' % s.occ, 'return run ' + fn('busy/%d' % n)), ex(iff(K('d', n), 2), fn('out/%d' % n)), ex(iff(K('d', n), 2), fn('door/%d_lock' % n)), sc(K('d', n), 1), sc('go', 1)]
        F['busy/%d' % n] = ['# somebody appeared in there (he came back into the game, for example): the door opens for him first', ex(iff(K('d', n), '..1'), fn('door/%d_open' % n)), sc(K('d', n), 2), bar(s.occ, 'Somebody wants to come here. Please step out of the cabin.', 'yellow'), ex(iff('t', '%d..' % T_PUSH), fn('push/%d' % n))]
        F['ticket/%d' % n] = ['tag @a[%s,gamemode=!spectator] add tl_g%d' % (s.ins, n), 'tag @e[type=#turbolift:thing,%s] add tl_g%d' % (s.ins, n), cp(K('h', n), K('g', n)), sc(K('j', n), 1)]
        F['jump/%d' % n] = [sc(K('j', n), 0), sc(K('r', n), 0)] + [ex(to(m), fn('jump/%d_%d' % (n, m.n))) for m in others] + ['tag @a remove tl_g%d' % n, 'tag @e[type=#turbolift:thing] remove tl_g%d' % n, '# others arrive here in the same tick', ex(iff(K('a', n), '1..'), 'return 0'), fn('left/%d' % n)]
        F['left/%d' % n] = ['# nobody is in here now: the cabin goes to sleep', fn('dark/%d' % n), fn('door/%d_shut' % n), sc(K('d', n), 0)]
        for m in others:
            r = (m.t - s.t) % 4; who = ['execute as @a[tag=tl_g%d] at @s run ' % n, 'execute as @e[type=#turbolift:thing,tag=tl_g%d] at @s run ' % n]
            if r == 0: d = 'tp @s ' + ' '.join('~' + (f(b - a) if b != a else '') for a, b in zip(s.at, m.at)); o = [w + d for w in who]
            else: o = [sc(k, round(v * 1000)) for k, v in zip(('ax', 'ay', 'az', 'bx', 'by', 'bz'), (*s.pt(0, 0, 0), *m.pt(0, 0, 0)))] + [w + fn('turn/%d' % r) for w in who]
            F['jump/%d_%d' % (n, m.n)] = ['# %s -> %s: only the difference is sent, so the way of walking and the view stay as they are' % (s.name, m.name), 'effect give @a[tag=tl_g%d] minecraft:blindness %d 0 true' % (n, 3 if far_(s, m) else 1)] + o + [sc(K('e', m.n), U_FAR if far_(s, m) else 0)] + [cp(K('g', m.n), K('h', n)), ex(iff(K('v', n), '1..'), cp(K('g', m.n), K('v', n))), sc(K('u', m.n), 1), cp(K('q', m.n), K('q', n)), sound(m.ins, m, 'block.beacon.ambient', 1, 1.5)]
        # -------- the end of the ride
        F['land/%d' % n] = [sc('more', 1), '# a far ride goes on a little longer', ex(iff(K('e', n), '1..'), 'return run ' + fn('on/%d' % n)), add(K('u', n)), ex(iff(K('u', n), '3..%d' % U_DARK), add(K('q', n))), ex(iff(K('u', n), '3..%d' % U_DARK), fn('lights/%d' % n)), ex(iff(K('u', n), U_DARK), fn('still/%d' % n)), ex(iff(K('u', n), '%d..' % U_OPEN), fn('arrive/%d' % n))]
        F['on/%d' % n] = [add(K('e', n), -1), add(K('q', n)), fn('lights/%d' % n)]
        F['still/%d' % n] = ['# lights off, the window plates go', 'kill @e[type=minecraft:block_display,tag=tl_win,%s]' % s.body, 'execute as @e[type=minecraft:block_display,tag=tl_bar,%s] run data merge entity @s {start_interpolation:0,interpolation_duration:2,transformation:%s}' % (s.body, trans((0, 0, 0), (0, 0, 0))), sound(s.ins, s, 'block.beacon.deactivate', 0.5, 1.5)]
        F['arrive/%d' % n] = [sc(K('u', n), 0), sc(K('a', n), 0), sc(K('p', n), 0), sc(K('d', n), 2), sc(K('c', n), 0), fn('door/%d_open' % n), fn('style/%d' % n), bar(s.occ, s.name), sound(s.near, s, 'block.note_block.chime', 0.8, 1.5), fn('let/%d' % n), fn('begin')]
        # -------- a ride that does not take place
        F['leave/%d' % n] = ['# the other cabin is not needed any more'] + [ex(to(m), iff(K('a', m.n), n), fn('sleep/%d' % m.n)) for m in others]
        F['sleep/%d' % n] = [sc(K('a', n), 0), sc(K('p', n), 0), sc(K('u', n), 0), fn('let/%d' % n), '# its own people ride somewhere: that ride goes on', ex(iff(K('r', n), 2), 'return 0'), fn('left/%d' % n)]
        F['empty/%d' % n] = ['# nobody is in this cabin (they left the game, or stepped out): no ride', fn('leave/%d' % n), sc(K('r', n), 0), '# a group is on its way to here: the door shuts, the cabin stays awake for them', ex(iff(K('a', n), '1..'), fn('door/%d_lock' % n)), ex(iff(K('a', n), '1..'), 'return run ' + sc(K('d', n), 1)), fn('left/%d' % n)]
        F['cancel/%d' % n] = ['# all stepped out before the doors shut: they stay open, unless others are on their way to here', ex(iff(K('a', n), '1..'), 'return run ' + fn('empty/%d' % n)), fn('leave/%d' % n), sc(K('r', n), 0), fn('style/%d' % n)]
        F['stay/%d' % n] = ['# the doors open here again', fn('leave/%d' % n), sc(K('r', n), 0), fn('still/%d' % n), sc(K('d', n), 2), sc(K('c', n), 0), fn('door/%d_open' % n), fn('style/%d' % n), fn('begin')]
        F['back/%d' % n] = [fn('stay/%d' % n), bar(s.occ, 'That place does not answer. Please try again.', 'yellow')]
        F['no/%d' % n] = [fn('stay/%d' % n), bar(s.occ, 'The cabin there cannot be used now: something stands in it, or it is broken.', 'yellow')]
    for r, (x, z) in {1: ('nz', 'x'), 2: ('nx', 'nz'), 3: ('z', 'nx')}.items():
        F['turn/%d' % r] = ['# @s goes to the same spot of a cabin that looks another way: place and view turn with it'] + ['execute store result score #%s %s run data get entity @s Pos[%d] 1000' % (k, OB, i) for i, k in enumerate('xyz')] + [cp('p' + k, k) for k in 'xyz'] + [op(k, '-=', 'a' + k) for k in 'xyz'] + [
            sc('nx', 0), op('nx', '-=', 'x'), sc('nz', 0), op('nz', '-=', 'z'), cp('ox', x), cp('oz', z), op('ox', '+=', 'bx'), op('y', '+=', 'by'), op('oz', '+=', 'bz'), op('ox', '-=', 'px'), op('y', '-=', 'py'), op('oz', '-=', 'pz')] + [
            'execute store result storage turbolift:tp %s double 0.001 run scoreboard players get #%s %s' % (k, v, OB) for k, v in (('x', 'ox'), ('y', 'y'), ('z', 'oz'))] + [fn('turn/%d_tp' % r) + ' with storage turbolift:tp']
        F['turn/%d_tp' % r] = ['$tp @s ~$(x) ~$(y) ~$(z) ~%d ~' % (90 * r if r < 3 else -90)]
    F['reset'] = ['# every ride ends where it is, every door is shut and not locked, no land stays loaded. Whoever stands in a cabin: its door opens within a second (near/)'] + ['schedule clear turbolift:run', 'schedule clear turbolift:watch'] + [sc(k, 0) for k in ('run', 'watch', 'more', 'any', 'dead')] + [sc(K(k, n), 0) for n in NUM for k in KEYS] + [
        fn('door/%d_shut' % n) for n in NUM] + ['kill @e[type=minecraft:%s,tag=tl]' % q for q in KINDS] + ['tag @a remove tl_g%d' % n for n in NUM] + [fn('let/%d' % n) for n in NUM]


# ====================================================================================================================================================== the typed lines: start (looks at every place, builds what is missing, checks itself), check (only looks), stop (switches it off), undo (brings the old land back).
# Every step looks at the land itself, not at a record: a run that was cut off by a power cut just goes on when the line is typed again. One station is one unit: if something stands in the way of one cabin, the others are built all the same.
RUN = 'execute unless data storage turbolift:base {run:1b} run return fail'
SOIL = ['grass_block', 'dirt', 'coarse_dirt', 'podzol', 'rooted_dirt', 'mud', 'dirt_path', 'farmland', 'moss_block']
GREEN = ['short_grass', 'tall_grass', 'fern', 'large_fern', 'dead_bush', 'vine', 'brown_mushroom', 'red_mushroom', 'snow', 'sweet_berry_bush', 'moss_carpet', 'glow_lichen', 'fire']
BOP = ['biomesoplenty:' + q for q in 'sprout clover huge_clover_petal bush high_grass high_grass_plant tundra_shrub toadstool yellow_maple_leaf_pile orange_maple_leaf_pile red_maple_leaf_pile'.split()]
AIRS = ['minecraft:air', 'minecraft:cave_air', 'minecraft:void_air']
NOTE = [q for q in ['minecraft:' + q for q in ['grass_block', 'dirt', 'short_grass', 'fern', 'tall_grass[half=lower]', 'tall_grass[half=upper]', 'large_fern[half=lower]', 'large_fern[half=upper]', 'snow[layers=1]'] + SOIL[2:] + ['dead_bush', 'brown_mushroom', 'red_mushroom', 'moss_carpet'] + 'dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip pink_tulip oxeye_daisy cornflower lily_of_the_valley torchflower'.split()] + BOP if not LITE or q.startswith('minecraft:')]
KEEP = 'armor_stand item_frame glow_item_frame painting leash_knot end_crystal boat chest_boat minecart chest_minecart furnace_minecart hopper_minecart tnt_minecart command_block_minecart spawner_minecart'.split()
CARTS = ['minecraft:' + q for q in KEEP if 'boat' in q or 'minecart' in q] + ['blueprint:boat', 'blueprint:chest_boat', 'biomesoplenty:boat', 'biomesoplenty:chest_boat', 'garnished:nut_boat', 'garnished:nut_chest_boat', 'securitycraft:security_sea_boat', 'railways:benchcart', 'railways:jukeboxcart',
         'sophisticatedstorageinmotion:storage_boat', 'sophisticatedstorageinmotion:storage_minecart', 'sophisticatedstorageinmotion:storage_raft']
THINGS = ['minecraft:' + q for q in KEEP] + CARTS[9:] + ['corpse:corpse', 'create:contraption', 'create:stationary_contraption', 'create:gantry_contraption', 'create:carriage_contraption', 'create:package', 'create:crafting_blueprint', 'simulated:honey_glue', 'simulated:contraption_diagram', 'createbigcannons:cannon_carriage',
          'createbigcannons:pitch_orient_contraption', 'aeronautics:propeller_bearing_contraption', 'bits_n_bobs:inert_stationary_contraption', 'securitycraft:sentry', 'handcrafted:fancy_painting', 'dummmmmmy:target_dummy', 'ad_astra:lander', 'ad_astra:tier_1_rover', 'creatingspace:rocket_contraption', 'offroad:borehead_contraption_entity'] + [
          'immersive_aircraft:' + q for q in 'airship cargo_airship biplane gyrodyne quadrocopter warship bamboo_hopper'.split()] + ['ad_astra:tier_%d_rocket' % q for q in (1, 2, 3, 4)]
STAYS = ['minecraft:' + q for q in 'player block_display text_display item_display interaction marker item experience_orb item_frame glow_item_frame painting leash_knot armor_stand lightning_bolt area_effect_cloud falling_block tnt arrow spectral_arrow trident snowball egg ender_pearl eye_of_ender potion experience_bottle firework_rocket fishing_bobber fireball small_fireball wind_charge end_crystal evoker_fangs'.split()]
name_ = lambda s: s.replace('minecraft:', '')
soft = lambda s: name_(bid(s)) in SOIL + GREEN + ['air', 'cave_air'] or bid(s) in BOP or bid(s).endswith('_leaves')
plant = lambda s: name_(bid(s)) in GREEN or bid(s) in BOP
isair = lambda s: bid(s) in AIRS
SIGN_DATA = lambda s: "{is_waxed:1b,front_text:{has_glowing_text:1b,color:\"light_blue\",messages:['\"\"','%s','%s','\"\"']}}" % (js('TURBOLIFT', None, bold=True), js(s.name))
S_WHOLE, S_BUILD, S_FOREIGN, S_VEHICLE, S_THING, S_PEOPLE, S_NOTYET, S_BAD, S_NONE, S_TAKE, S_WORK = range(1, 12)


def typed():
    F = FN; K = lambda k, n: '%s%d' % (k, n); mac = lambda n, d: fn(n) + ' {%s}' % ','.join('%s:%s' % (k, v if isinstance(v, int) else json.dumps(v)) for k, v in d.items())
    TG.update({'minecraft/tags/function/load': json.dumps({'values': ['turbolift:load']}) + '\n',
               '%s/tags/block/air' % NS: tag(AIRS), '%s/tags/block/nature' % NS: tag(AIRS + ['minecraft:' + q for q in SOIL + GREEN] + ['#minecraft:flowers', '#minecraft:saplings', '#minecraft:leaves'] + BOP),
               '%s/tags/block/hole' % NS: tag(['#minecraft:replaceable']),
               '%s/tags/block/free' % NS: tag(AIRS + ['minecraft:' + q for q in 'light torch wall_torch soul_torch soul_wall_torch redstone_torch redstone_wall_torch redstone_wire tripwire lever snow structure_void'.split()] + ['minecraft:' + q for q in GREEN[:9] + GREEN[10:12]] + ['#minecraft:wool_carpets', '#minecraft:buttons', '#minecraft:all_signs', '#minecraft:pressure_plates', '#minecraft:banners', '#minecraft:flowers', '#minecraft:saplings', '#minecraft:rails'] + BOP),
               '%s/tags/entity_type/stays' % NS: tag(STAYS), '%s/tags/entity_type/cart' % NS: tag(CARTS), '%s/tags/entity_type/thing' % NS: tag(['minecraft:item', 'minecraft:experience_orb']), '%s/tags/entity_type/keep' % NS: tag(THINGS),
               # colonists walk up to this block and never onto it (measured on the lab farm); no other place in the base has it
               'minecolonies/tags/block/dangerousblocks': tag([STEP]),
               # nobody can carry the door or a touch field away with empty hands (Carry On)
               'carryon/tags/block/block_blacklist': tag([DOOR]), 'carryon/tags/entity_type/entity_blacklist': tag(['minecraft:interaction'])})
    # ================================================================ the typed lines
    here_ = 'execute unless dimension minecraft:overworld run return run ' + say('Nothing was changed: this works in the normal world only. Go there and type it again.')
    busy = ['execute if data storage turbolift:base {run:1b} run ' + fn('i/live'), 'execute if data storage turbolift:base {run:1b} if score #live turbolift matches 1 run return run ' + say('Already running. Please wait for the next message.')]
    F['start'] = [here_, 'scoreboard objectives add %s dummy' % OB] + busy + ['data modify storage turbolift:base job set value "start"', fn('i/go'), say('Started (pack @VERSION@). I look at the places of the cabins first; this takes a few seconds. Please do not stand in them.')]
    F['check'] = [here_, 'scoreboard objectives add %s dummy' % OB] + busy + ['data modify storage turbolift:base job set value "check"', fn('i/go'), say('I look at every cabin (pack @VERSION@) and change nothing.')]
    F['stop'] = ['# switches the turbolift off; nothing is taken away', here_, 'execute unless data storage turbolift:base {begun:1b} run return run ' + say('There is no turbolift here.'), 'scoreboard objectives add %s dummy' % OB] + busy + [sc(K('ok', n), 0) for n in NUM] + [fn('reset'), '# whoever is in a cabin now gets out'] + [ex('if entity @a[%s,gamemode=!spectator]' % s.ins, fn('door/%d_open' % s.n)) for s in ALL] + [say('The turbolift is switched off. All cabins stay, and their doors open by hand (right-click). To switch it on again: /function turbolift:start')]
    F['undo'] = [here_, 'scoreboard objectives add %s dummy' % OB] + busy + [now('now'), op('now', '-=', 'ask'), ex(iff('ask', '1..'), iff('now', '0..1200'), 'return run ' + fn('i/undo_go')), now('ask'),
                 say('This takes all cabins of the turbolift away and brings the old land back. Are you sure? Then type /function turbolift:undo again within a minute.')]
    F['i/undo_go'] = [sc('ask', 0), 'data modify storage turbolift:base job set value "undo"', fn('i/go'), say('Taking the turbolift away (pack @VERSION@). Please step out of the cabins.')]
    F['i/live'] = ['# is a run going on right now, or was it cut off by a stop of the server?', sc('live', 0), now('now'), op('now', '-=', 'beat'), ex(iff('now', '0..100'), sc('live', 1))]
    # own chunks of a run: only those that nobody else holds are mine, and only those are let go
    CH = sorted({c for s in ALL for c in s.chunks} | {(int(q[0]) >> 4, int(q[2]) >> 4) for s in ALL for v in s.need for q in re.findall(r'block (-?\d+) (-?\d+) (-?\d+)', v)}); ck = lambda c: 'c%d_%d' % c
    F['i/again'] = [RUN, '# a start, a check or an undo was cut off by a stop of the server, and the game does not go on with it: it begins again (every step looks at the land itself)', fn('i/live'), ex(iff('live', 1), 'return 0'), say('The server was stopped in the middle of my work. I go on with it now.'), fn('i/go')]
    F['i/go'] = ['schedule clear turbolift:i/hold', 'schedule clear turbolift:i/tick'] + [sc(k, 0) for k in ('step', 'calm', 'pst', 'hs', 'good', 'sum', 'gone', 'left', 'notes', 'built', 'later')] + [sc(K('S', n), 0) for n in NUM] + [now('beat'), 'data modify storage turbolift:base run set value 1b', 'schedule function turbolift:i/hold 1t replace']
    F['i/hold'] = [RUN, '# one chunk a tick', add('hs'), now('beat')] + [ex(iff('hs', i + 1), unl(ck(c), 1), 'store success score #%s %s' % (ck(c), OB), 'forceload add %d %d' % (c[0] * 16, c[1] * 16)) for i, c in enumerate(CH)] + [ex(iff('hs', '..%d' % len(CH)), 'return run schedule function turbolift:i/hold 1t replace'), 'schedule function turbolift:i/tick 1t replace']
    F['i/away'] = [RUN, sc('away', 0)] + ['execute unless loaded %d %d %d run %s' % (cx * 16 + 8, 68, cz * 16 + 8, add('away')) for cx, cz in CH]
    F['i/end'] = [RUN, 'schedule clear turbolift:i/tick', 'schedule clear turbolift:i/hold'] + [l for c in CH for l in (ex(iff(ck(c), 1), 'forceload remove %d %d' % (c[0] * 16, c[1] * 16)), sc(ck(c), 0))] + ['data remove storage turbolift:base run', 'data remove storage turbolift:base job', 'data remove storage turbolift:base at', 'data remove storage turbolift:undo new']
    F['i/tick'] = [RUN, 'schedule function turbolift:i/tick 2t replace', now('beat'), fn('i/away'), ex(iff('step', 0), 'return run ' + fn('i/waiting')), ex(iff('away', '1..'), 'return run ' + fn('i/late')), add('step')] + ['execute if data storage turbolift:base {job:"%s"} run return run %s' % (j, fn('i/' + j)) for j in ('start', 'check', 'undo')]
    F['i/waiting'] = [RUN, ex(iff('away', '1..'), 'return run ' + fn('i/late')), add('calm'), '# all is loaded: a second more, so that parked vehicles are there too', ex(iff('calm', '10..'), sc('step', 1))]
    F['i/late'] = [RUN, add('gone'), ex(iff('gone', '600..'), say('STOPPED: the land does not load. Please type the line again, it goes on from here.')), ex(iff('gone', '600..'), fn('i/end'))]
    # ================================================================ things that all stations share
    F['i/foreign'] = [RUN, '# rep 1 = a cabin was built here before: an empty place in it is a block of mine that somebody has broken. Start puts it back', '$' + ex(iff('rep', 1), 'if block $(x) $(y) $(z) #turbolift:air', 'return 0'), add('foreign'), '$execute if score #foreign turbolift matches ..3 run ' + say('$(name): something that is not from me is at $(x) $(y) $(z).')]
    F['i/odd'] = [RUN, '# not what my copy of the land says: is it only nature?', '$execute unless block $(x) $(y) $(z) #turbolift:nature run return run function turbolift:i/foreign {name:"$(name)",x:$(x),y:$(y),z:$(z)}', add('nat'), '# remember it for the undo, but only before the first build: later it is not the old land any more', ex(iff('rep', 1), 'return 0')] + [
        '$execute if block $(x) $(y) $(z) %s run return run data modify storage turbolift:undo new append value {x:$(x),y:$(y),z:$(z),b:"%s"}' % (q, q) for q in NOTE] + ['$data modify storage turbolift:undo new append value {x:$(x),y:$(y),z:$(z),b:"minecraft:air"}']
    F['i/thing'] = [RUN, add('things'), '$execute if score #things turbolift matches ..3 run ' + say('$(name): this is in the place of the cabin: @s.')]
    F['i/note'] = [RUN, '$execute unless data storage turbolift:undo s$(n)[0] run return 0', '$data modify storage turbolift:base at set from storage turbolift:undo s$(n)[0]', fn('i/note2') + ' with storage turbolift:base at', '$data remove storage turbolift:undo s$(n)[0]', add('notes'), '$execute if score #notes turbolift matches ..500 run function turbolift:i/note {n:$(n)}']
    F['i/note2'] = [RUN, '$setblock $(x) $(y) $(z) $(b)']
    F['i/miss'] = [RUN, add('bad'), '$execute if score #bad turbolift matches ..3 run ' + say('$(name): the block at $(x) $(y) $(z) is not as planned.')]
    start, check, undo = [], [], [('i/ureset', None)]
    F['i/ureset'] = [RUN, sc('sum', 0)] + [sc(K('ok', n), 0) for n in NUM] + [fn('reset')]
    for s in ALL:
        n = s.n; at_ = lambda c: dict(name=s.name, x=c[0], y=c[1], z=c[2]); box = s.vol(-2.7, 2.7, -1, 4.2, -2.7, 2.7); inbox = s.vol(-2.5, 2.5, -.9, 4, -2.5, 2.5); cells = sorted(s.new, key=lambda c: (c[1], c[2], c[0]))
        full = lambda c: '%s[facing=%s,part=%s]' % (DOOR, C.LETTER[s.face], s.new[c].split('part=')[1].split(',')[0]) if bid(s.new[c]) == DOOR else '#turbolift:air' if s.new[c] == AIR else s.new[c]
        any_ = lambda c: '#turbolift:air' if isair(s.new[c]) else bid(s.new[c])
        old = lambda c: '#turbolift:air' if isair(s.old[c]) else s.old[c]
        ends = lambda c, *q: ' '.join('unless block %s %s' % (b3(c), v) for v in dict.fromkeys(q))
        # -------- look: 113 cells, vehicles, things, people
        lk = [RUN, sc('foreign', 0), sc('nat', 0), sc('miss', 0), sc('veh', 0), sc('things', 0), sc(K('S', n), 0), 'data remove storage turbolift:undo new', sc('rep', 0), 'execute if data storage turbolift:base st.s%d run %s' % (n, sc('rep', 1))]
        if s.gone: lk[1:1] = ['# that place was taken away: its cabin goes too', ex(s.gone, 'return run ' + fn('s/%d/gone' % n))]
        if s.need: lk += [sc('need', 0), 'execute %s run %s' % (' '.join(s.need), sc('need', 1))]
        lk += ['execute %s run %s' % (ends(c, full(c)), add('miss')) for c in cells] + [ex(iff('miss', 0), 'return run ' + sc(K('S', n), S_WHOLE))]
        if s.need: lk += ['# this place waits for something else', ex(iff('need', 0), 'return run ' + sc(K('S', n), S_NOTYET))]
        lk += ['execute %s run %s' % (ends(c, any_(c), old(c)), mac('i/odd' if soft(s.old[c]) else 'i/foreign', at_(c))) for c in cells]
        front = [s.cell(x, y, -3) for x in (-1, 0, 1) for y in (1, 2, 3)] + [s.cell(0, y, -4) for y in (1, 2)]
        lk += ['# the way to the door'] + ['execute unless block %s #turbolift:nature run %s' % (b3(c), mac('i/foreign', at_(c))) for c in front]
        if not LITE: lk += ['# has a vehicle a block here?'] + ['execute positioned %s in_sub_level @e[distance=..150] unless block ~ ~ ~ minecraft:air run %s' % (p3((c[0] + .5, c[1] + .5, c[2] + .5)), add('veh')) for c in sorted({s.cell(x, y, z) for x in range(-2, 3) for y in range(1, 5) for z in range(-2, 3)} | set(front))]
        lk += ['execute as @e[type=#turbolift:keep,tag=!tl,%s] run %s' % (box, mac('i/thing', dict(name=s.name))), ex(iff('foreign', '1..'), 'return run ' + sc(K('S', n), S_FOREIGN)), ex(iff('veh', '1..'), 'return run ' + sc(K('S', n), S_VEHICLE)), ex(iff('things', '1..'), 'return run ' + sc(K('S', n), S_THING)), sc(K('S', n), S_BUILD)]
        F['s/%d/look' % n] = lk
        hall = p3(ALL[0].out); outall = 'execute as @a[%s,gamemode=!spectator] run ' % inbox
        if s.gone:
            F['s/%d/gone' % n] = [RUN, '# does its cabin still stand, or a part of it?', fn('s/%d/ulook' % n), ex(iff(K('S', n), S_NONE), 'return run ' + sc(K('S', n), S_NOTYET)), sc(K('S', n), S_TAKE), '# somebody builds or clears that place right now: not in the middle of that', ex(s.work, sc(K('S', n), S_WORK))]
            F['s/%d/leave' % n] = [RUN, say('%s: that place is gone, so I take its cabin away.' % s.name), '# whoever is in there comes to the Great Hall', outall + 'ride @s dismount', outall + fn('front/%d' % n)]
            F['s/%d/take' % n] = [RUN, add('built'), '# a ride from or to this cabin ends', ex(iff(K('ok', n), 1), fn('reset')), sc(K('ok', n), 0), outall + 'ride @s dismount', outall + fn('front/%d' % n), sc(K('S', n), S_BUILD), fn('s/%d/uback' % n), sc(K('S', n), S_TAKE)]
            F['s/%d/took' % n] = [RUN, fn('s/%d/after' % n), add('later')]
        takes = lambda f_: [ex(iff(K('S', n), S_TAKE), 'return run ' + fn('s/%d/%s' % (n, f_)))] if s.gone else []
        # -------- judge: what to say, and wait for people
        F['s/%d/judge' % n] = [RUN] + takes('leave') + ([ex(iff(K('S', n), S_WORK), 'return run ' + say('%s: somebody builds or clears that place right now, so I leave its cabin as it is. Type /function turbolift:start again when that is finished.' % s.name))] if s.gone else []) + [ex(iff(K('S', n), S_FOREIGN), 'return run ' + say('%s: not built. Please take these things away, then type the line again.' % s.name)), ex(iff(K('S', n), S_VEHICLE), 'return run ' + say('%s: not built, a vehicle stands in the place of the cabin (x %d, z %d). Drive it away, then type the line again.' % (s.name, s.cx, s.cz))),
                               ex(iff(K('S', n), S_THING), 'return run ' + say('%s: not built. Please take these things away, then type the line again.' % s.name)), ex(iff(K('S', n), S_NOTYET), add('later')), ex(iff(K('S', n), S_NOTYET), 'return run ' + say('%s: no cabin yet, because that place is not finished. Type /function turbolift:start again when it is.' % s.name)),
                               ex(unl(K('S', n), S_BUILD), 'return 0'), ex('unless entity @a[%s,gamemode=!spectator]' % inbox, 'return 0'), '# somebody stands there: wait, do not count this step', add('pst'), ex(iff('pst', 1), say('%s: somebody stands in the place of the cabin (x %d, z %d). Please step aside, I wait.' % (s.name, s.cx, s.cz))),
                               ex(iff('pst', '600..'), 'return run ' + fn('s/%d/people' % n)), add('step', -1)]
        F['s/%d/people' % n] = [sc('pst', 0), sc(K('S', n), S_PEOPLE), say('%s: not built, somebody stood there all the time. Please type the line again.' % s.name)]
        # -------- build, all in one tick
        order = sorted((c for c in cells), key=lambda c: (bid(s.new[c]) == SIGN, bid(s.new[c]) == DOOR, isair(s.new[c]), -c[1], c)); put = []
        for c in order:
            if bid(s.new[c]) == DOOR: continue
            put.append('execute unless block %s %s run setblock %s %s%s' % (b3(c), full(c), b3(c), s.new[c], SIGN_DATA(s) if bid(s.new[c]) == SIGN else ''))
        dr = [(px, py, part) for (px, py), part in sorted(C.PART.items(), key=lambda q: q[1] != 'bottom')]
        put[-1:-1] = ['execute unless block %s %s run setblock %s %s' % (b3(s.cell(px, 1 + py, -2)), full(s.cell(px, 1 + py, -2)), b3(s.cell(px, 1 + py, -2)), C.door_state(C.LETTER[s.face], part, False, False)) for px, py, part in dr]
        F['s/%d/build' % n] = [RUN] + takes('take') + [ex(unl(K('S', n), S_BUILD), 'return 0'), sc('pst', 0), add('built'), '# the record first: the old land (only before the first build), then the mark that a cabin was built here', 'data modify storage turbolift:base begun set value 1b', 'execute unless data storage turbolift:base st.s%d run data modify storage turbolift:undo s%d set value []' % (n, n),
                               'execute unless data storage turbolift:base st.s%d if data storage turbolift:undo new run data modify storage turbolift:undo s%d set from storage turbolift:undo new' % (n, n), 'data modify storage turbolift:base st.s%d set value 1b' % n, '# a cabin that was broken: no ride while it is repaired', ex(iff(K('ok', n), 1), fn('reset')), sc(K('ok', n), 0),
                               '# whoever lives and stands there steps in front of the door', 'execute as @e[type=!#turbolift:stays,%s] if data entity @s Health run tp @s %s' % (inbox, p3(s.out))] + put
        # -------- check: every cell, and the door opens and shuts once
        F['s/%d/see' % n] = [RUN, sc('bad', 0)] + ['execute %s run %s' % (ends(c, full(c)), mac('i/miss', at_(c))) for c in cells]
        F['s/%d/check' % n] = [RUN] + takes('took') + [ex(unl(K('S', n), '1..2'), 'return 0'), fn('s/%d/see' % n), ex(iff('bad', '1..'), 'return run ' + fn('s/%d/bad' % n)), '# in use right now: then the doors work', ex(unl(K('d', n), 0), 'return run ' + fn('s/%d/good' % n)), ex(unl(K('a', n), 0), 'return run ' + fn('s/%d/good' % n)), sc('dt', 0),
                               fn('door/%d_open' % n), 'execute if block %s %s[open=true,locked=false] run %s' % (b3(s.ctl), DOOR, add('dt')), fn('door/%d_shut' % n), 'execute if block %s %s[open=false,locked=false] run %s' % (b3(s.ctl), DOOR, add('dt')), ex(iff('dt', 2), 'return run ' + fn('s/%d/good' % n)), say('%s: the door does not move.' % s.name), fn('s/%d/bad' % n)]
        F['s/%d/good' % n] = [add('good'), sc(K('ok', n), 1), 'data modify storage turbolift:base begun set value 1b', 'data modify storage turbolift:base st.s%d set value 1b' % n]
        F['s/%d/bad' % n] = [sc(K('S', n), S_BAD), sc(K('ok', n), 0), say('PROBLEM: the cabin at %s is not complete. Type /function turbolift:start again. If this line comes a second time, send it to Claude.' % s.name)]
        start += [('s/%d/look' % n, s), ('s/%d/judge' % n, s), ('s/%d/build' % n, s), ('s/%d/check' % n, s)]
        # -------- check only
        F['s/%d/tell' % n] = [RUN, sc('mine', 0)] + ['execute if block %s %s run %s' % (b3(c), any_(c), add('mine')) for c in [s.ctl, s.cell(0, 0, -2), s.cell(-2, 1, -2), s.cell(2, 1, -2)]] + [ex(iff('mine', '..1'), 'return run ' + say('%s: there is no cabin.' % s.name))] + ([ex(s.gone, 'return run ' + say('%s: that place is gone, but its cabin still stands there. /function turbolift:start takes it away.' % s.name))] if s.gone else []) + [fn('s/%d/see' % n), ex(iff('bad', '1..'), 'return run ' + say('%s: not complete. /function turbolift:start repairs it.' % s.name)), add('good'),
                              ex(iff(K('ok', n), 1), 'return 0'), say('%s: complete, but switched off. /function turbolift:start switches it on.' % s.name), add('left')]
        check.append(('s/%d/tell' % n, s))
        # -------- undo
        for ch in {(c[0] >> 4, c[2] >> 4) for c in cells}:                    # the part of the cabin in every single chunk is big enough to be recognised
            k = [c for c in cells if (c[0] >> 4, c[2] >> 4) == ch]; assert s.sign in k or any(bid(s.new[c]) in (DOOR, STEP) or 'glowing' in s.new[c] for c in k) or sum(not isair(s.new[c]) and bid(s.new[c]) != bid(s.old[c]) for c in k) >= 8, (s.name, ch)
        F['s/%d/piece' % n] = [RUN, '# no record and neither door nor step nor pillar: does a piece of my cabin stand here all the same? (a power cut in the undo can bring one back: the record was saved, that land was not)', sc('piece', 0)] + [
            'execute if block %s %s run %s' % (b3(c), bid(s.new[c]), add('piece')) for c in cells if not isair(s.new[c]) and bid(s.new[c]) not in (SIGN, bid(s.old[c]))] + ['execute if block %s %s[facing=%s]{is_waxed:1b,front_text:{has_glowing_text:1b,color:"light_blue"}} run %s' % (b3(s.sign), SIGN, C.LETTER[s.face], add('piece', 8)), ex(iff('piece', '8..'), sc('mine', 1))]
        F['s/%d/ulook' % n] = [RUN, sc('foreign', 0), sc('things', 0), sc('mine', 0), sc(K('S', n), 0)] + ['execute if block %s %s run %s' % (b3(c), any_(c), add('mine')) for c in cells if bid(s.new[c]) in (DOOR, STEP) or 'glowing' in s.new[c]] + ['execute unless data storage turbolift:base st.s%d %s run %s' % (n, iff('mine', 0), fn('s/%d/piece' % n)), 'execute unless data storage turbolift:base st.s%d %s run return run %s' % (n, iff('mine', 0), sc(K('S', n), S_NONE))] + [
            'execute %s run %s' % (ends(c, any_(c), old(c), *([s.rock[c]] if s.gone else []), '#turbolift:nature' if soft(s.old[c]) or isair(s.new[c]) else '#turbolift:air'), mac('i/foreign', at_(c))) for c in cells] + ['execute as @e[type=#turbolift:keep,tag=!tl,%s] run %s' % (inbox, mac('i/thing', dict(name=s.name)))] + ([ex(s.gone, 'return run ' + fn('s/%d/ugone' % n))] if s.gone else []) + [ex(iff('foreign', '1..'), 'return run ' + sc(K('S', n), S_FOREIGN)), ex(iff('things', '1..'), 'return run ' + sc(K('S', n), S_THING)), sc(K('S', n), S_BUILD)]
        if s.gone: F['s/%d/ugone' % n] = [RUN, '# there nothing stands in the way: urock looks after things and blocks that are not mine', sc(K('S', n), S_BUILD)]
        F['s/%d/ujudge' % n] = [RUN] + ([ex(iff(K('S', n), S_BUILD), s.gone, outall + 'ride @s dismount'), ex(iff(K('S', n), S_BUILD), s.gone, outall + fn('front/%d' % n))] if s.gone else []) + [ex(iff(K('S', n), '%d..%d' % (S_FOREIGN, S_THING)), add('sum')), ex(iff(K('S', n), '%d..%d' % (S_FOREIGN, S_THING)), 'return run ' + say('%s: this cabin stays. Please take these things away, then type the line again.' % s.name)), ex(unl(K('S', n), S_BUILD), 'return 0'), ex('unless entity @a[%s,gamemode=!spectator]' % inbox, 'return 0'),
                                add('pst'), '# the door stands open for him', fn('door/%d_open' % n), ex(iff('pst', 1), say('%s: somebody is in the cabin. Please step out, I wait.' % s.name)), ex(iff('pst', '600..'), 'return run ' + fn('s/%d/upeople' % n)), add('step', -1)]
        F['s/%d/upeople' % n] = [sc('pst', 0), sc(K('S', n), S_PEOPLE), add('sum'), say('%s: this cabin stays, somebody was in it all the time. Please type the line again.' % s.name)]
        back = sorted((c for c in cells if isair(s.old[c]) or plant(s.old[c]) or bid(s.new[c]) in (SIGN, DOOR)), key=lambda c: (bid(s.new[c]) != SIGN, bid(s.new[c]) != DOOR, -c[1], c)); clear = ['setblock %s %s' % (b3(c), s.old[c] if isair(s.old[c]) else AIR) for c in back]
        solid = ['setblock %s %s' % (b3(c), s.old[c]) for c in sorted((c for c in cells if not isair(s.old[c]) and not plant(s.old[c])), key=lambda c: (bid(s.old[c]).endswith('_leaves'), c[1], c))]; green = ['setblock %s %s' % (b3(c), s.old[c]) for c in sorted((c for c in cells if plant(s.old[c])), key=lambda c: (c[1], c))]
        F['s/%d/uback' % n] = [RUN, ex(unl(K('S', n), S_BUILD), 'return 0'), sc('pst', 0), 'kill @e[type=minecraft:block_display,tag=tl_s%d]' % n, 'kill @e[type=minecraft:text_display,tag=tl_s%d]' % n, 'kill @e[type=minecraft:interaction,tag=tl_s%d]' % n, 'execute as @e[type=!#turbolift:stays,%s] if data entity @s Health run tp @s %s' % (inbox, p3(s.out)), 'tp @e[type=#turbolift:thing,%s] %s' % (inbox, p3(s.out))] + clear + solid + green + [
                               '# earth that was grass before the walls stood on it'] + ['execute if block %s minecraft:dirt run setblock %s %s' % (b3(c), b3(c), at(*c)) for c in s.ring if bid(at(*c)) == 'minecraft:grass_block']
        if s.gone:                                                           # the same with the old rock, only where a block of mine stands (or none)
            mine = lambda c: ['if block %s %s' % (b3(c), any_(c))] + ([] if isair(s.new[c]) else ['if block %s #turbolift:nature' % b3(c)]); F['s/%d/uback' % n].insert(3, ex(s.gone, 'return run ' + fn('s/%d/urock' % n))); F['s/%d/uback' % n].insert(3, sc('rk', 0))
            F['s/%d/urock' % n] = [RUN, sc('rk', 1), '# that place is gone: everything of mine becomes the old rock. Blocks that are not mine stay, things come up', ex(iff('foreign', '1..'), say('%s: what is not from me stays where it is, inside the rock.' % s.name)), ex(iff('things', '1..'), say('%s: things that stood in its cabin are in the Great Hall now, in front of the cabin there.' % s.name))] + ['kill @e[type=minecraft:%s,tag=tl_s%d]' % (q, n) for q in KINDS] + ['execute as @e[type=!#turbolift:stays,%s] if data entity @s Health run tp @s %s' % (inbox, hall), 'tp @e[type=#turbolift:keep,tag=!tl,%s] %s' % (inbox, hall), 'tp @e[type=#turbolift:thing,%s] %s' % (inbox, hall)] + [
                'execute if block %s %s run setblock %s %s' % (b3(c), bid(s.new[c]), b3(c), AIR) for c in cells if bid(s.new[c]) in (SIGN, DOOR)] + ['execute %s run setblock %s %s' % (q, b3(c), s.rock[c]) for c in cells for q in mine(c)]
            F['s/%d/rchk' % n] = [RUN] + ['execute unless block %s %s %s run %s' % (b3(c), s.rock[c], q, mac('i/miss', at_(c))) for c in cells for q in mine(c)[:1]] + ['data remove storage turbolift:undo s%d' % n]
        F['s/%d/ucheck' % n] = [RUN, ex(unl(K('S', n), S_BUILD), 'return 0'), sc('bad', 0)] + ['execute %s run %s' % (ends(c, s.old[c]), mac('i/miss', at_(c))) for c in cells] + ['# what was different from my copy on the day of the start', sc('notes', 0), 'execute if data storage turbolift:undo s%d[0] run %s' % (n, mac('i/note', dict(n=n))), ex(iff('bad', '1..'), add('left')),
                                'data remove storage turbolift:undo s%d' % n, 'data remove storage turbolift:base st.s%d' % n, add('good')]
        if s.gone: q = F['s/%d/ucheck' % n]; body = q[2:-1]; F['s/%d/after' % n] = [RUN, sc('bad', 0), ex(iff('rk', 1), fn('s/%d/rchk' % n))] + [l if not l.startswith('execute unless block') else l.replace('execute ', 'execute if score #rk turbolift matches 0 ', 1) for l in body[1:]]; q[2:-1] = [fn('s/%d/after' % n)]
        undo += [('s/%d/ulook' % n, s), ('s/%d/ujudge' % n, s), ('s/%d/uback' % n, s), ('s/%d/ucheck' % n, s)]
    # ================================================================ the ends
    ncell = len(ALL[0].new); give = lambda k, j: 'execute store result storage turbolift:base at.%s int 1 run scoreboard players get #%s turbolift' % (k, j)
    F['i/fin'] = [RUN, give('n', 'good'), ex(iff('good', 0), say('No cabin works. Please read the lines above.')), ex(iff('good', '1..'), fn('i/fin2')), fn('i/end')]
    F['i/fin2'] = [RUN, cp('sum', 'good'), sc('each', ncell), op('sum', '*=', 'each'), give('c', 'sum'), '# rest 0 = nothing was built and nothing is in the way', sc('rest', len(ALL)), op('rest', '-=', 'good'), op('rest', '-=', 'later'), op('rest', '+=', 'built'), 'data modify storage turbolift:base done set value 1b', 'data modify storage turbolift:base pack set value "@VERSION@"', ex(iff('built', '1..'), fn('i/signs')), fn('i/fin3') + ' with storage turbolift:base at']
    F['i/signs'] = [RUN, '# where a cabin stands open right now its panel shows the new list of places'] + [ex(iff(K('d', n), 2), iff(K('r', n), 0), iff(K('a', n), 0), fn('anew/%d' % n)) for n in NUM]; F.update({'anew/%d' % n: [fn('panel/%d' % n), fn('style/%d' % n)] for n in NUM})
    F['i/fin3'] = [RUN, '$' + ex(iff('rest', 0), 'return run ' + say('All is there. Nothing to do. $(n) cabins stand and work: all $(c) blocks are as planned, and every door opened and shut.')), '$' + say('Done. $(n) cabins stand and work. Walk up to a door and it opens. In the cabin click a place on the panel, or look at it and sneak.'), '$' + say('Self-check passed: all $(c) blocks of $(n) cabins are as planned, and every door opened and shut.'), say('Now type /save-all flush and wait for "Saved the game". If you want the old land back: /function turbolift:undo')]
    F['i/told'] = [RUN, give('n', 'good'), fn('i/told2') + ' with storage turbolift:base at', fn('i/end')]
    F['i/told2'] = [RUN, '$' + ex(iff('good', len(ALL)), iff('left', 0), 'return run ' + say('Self-check passed: all $(n) cabins are complete and switched on.')), '$' + say('$(n) of %d cabins are complete. See the lines above for the others.' % len(ALL))]
    F['i/ufin'] = [RUN, ex(iff('sum', '1..'), 'return run ' + fn('i/ufin2')), ex(iff('left', '1..'), say('Done, but some places are not as they were before (see the lines above). Send this line to Claude.')), ex(iff('left', 0), say('Done. The turbolift is gone, the old land is back.')), say('Now type /save-all flush and wait for "Saved the game".'), '# the record goes last',
                   'data remove storage turbolift:undo new'] + ['data remove storage turbolift:base ' + k for k in ('begun', 'done', 'pack', 'st')] + [fn('i/end')]
    F['i/ufin2'] = [RUN, '# some cabins had to stay: they go on working', say('Not finished: some cabins are still there (see the lines above). They are switched off. Type /function turbolift:undo again, or /function turbolift:start to keep them.'), fn('i/end')]
    def program(p, last): return [RUN] + [ex(iff('step', i), 'return run ' + fn(q)) for i, (q, _) in enumerate(p, 2)] + [fn(last)]
    F['i/start'], F['i/check'], F['i/undo'] = program(start, 'i/fin'), program(check, 'i/told'), program(undo, 'i/ufin')


# ======================================================================================================================================================= the zip and the files beside it
def pack(version):
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED, compresslevel=9)

    def put(n, t): i = zipfile.ZipInfo(n, (2026, 12, 25, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, t)
    put('pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'Turbolift: /function turbolift:start (%s)' % version}}) + '\n')
    for k in sorted(TG): put('data/%s.json' % k, TG[k])
    for k in sorted(ADV): put('data/%s/advancement/%s.json' % (NS, k), json.dumps(ADV[k], indent=1) + '\n')
    for k in sorted(PRED): put('data/%s/predicate/%s.json' % (NS, k), json.dumps(PRED[k], indent=1) + '\n')
    for k in sorted(FN): put('data/%s/function/%s.mcfunction' % (NS, k), '\n'.join(FN[k]).replace('@VERSION@', version) + '\n')
    z.close(); return b.getvalue()


def make():
    """the zip and its mark"""
    [q.clear() for q in (FN, TG, ADV, PRED, LONG)]; rides(); typed(); version = hashlib.sha256(json.dumps([FN, TG, ADV, PRED], sort_keys=True).encode()).hexdigest()[:10]; return pack(version), version


def touched(s):
    """places round a cabin that may look different when it stands: the grass under its walls, and a fence or a pane that leans on it"""
    return set(s.new) | set(s.ring) | {(c[0] + a, c[1], c[2] + b) for c in s.new for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if bid(at(c[0] + a, c[1], c[2] + b)).endswith(('_bars', '_fence', '_wall', '_pane'))}


def beside(out):
    """what the release test program (scripts/release_round) wants beside the zip: turbolift_cells.json (new = every block of the cabins, signs with their data; touched = see touched()),
    words.json (exact messages, each one looked up in the pack), SHA256.txt"""
    os.makedirs(out, exist_ok=True); data, V = make(); z = zipfile.ZipFile(io.BytesIO(data)); said = [m for k in z.namelist() if k.endswith('.mcfunction') for m in re.findall(r'(?:^\$?|run )say (\[Turbolift\] .*)$', z.read(k).decode(), re.M)]; new = []; near = sorted({c for s in ALL for c in touched(s)})
    for s in ALL:
        for c in sorted(s.new): st = s.new[c]; new.append([*c, st] + ([SIGN_DATA(s)] if bid(st) == SIGN else []))
    n, c, Q = len(ALL), len(new), '\\[Turbolift\\] '

    def line(t):
        """the sentence as the game shows it, looked up in the pack"""
        q = re.escape(t).replace(re.escape(str(c)), r'(?:%d|\$\(c\))' % c).replace(re.escape(' %d ' % n), r'(?: %d | \$\(n\) )' % n); assert any(re.fullmatch(q, v) for v in said), t; return t
    first = line('[Turbolift] Started (pack %s). I look at the places of the cabins first; this takes a few seconds. Please do not stand in them.' % V); corner = lambda k: ','.join(map(str, [min(q[i] for q in k) for i in range(3)] + [max(q[i] for q in k) for i in range(3)]))
    words = {'start': '/function turbolift:start', 'finished': Q + 'Done\\. \\d+ cabins stand and work', 'the very last line, in the same moment': Q + 'Now type /save-all flush', 'again, all there': Q + 'All is there\\. Nothing to do\\.', 'trouble': Q + '(STOPPED|PROBLEM|No cabin works)',
             'a place that is not free or not finished (the other cabins are built all the same)': Q + '[A-Z][a-z ]+: (not built|no cabin yet|this cabin stays)', 'undo': '/function turbolift:undo (twice within a minute)', 'undo asks first': 'Are you sure\\? Then type /function turbolift:undo again within a minute',
             'undo finished': Q + 'Done\\. The turbolift is gone, the old land is back', 'undo finished, but': Q + '(Done, but|Not finished)', 'look only': '/function turbolift:check', 'switch off (the cabins stay)': '/function turbolift:stop',
             'player': 'anywhere in the normal world; if he stands in the place of a cabin, start and undo say so and wait for him', 'chunks that stay loaded': [], 'what /function turbolift:start says, word for word, in this order': [first,
                 line('[Turbolift] Done. %d cabins stand and work. Walk up to a door and it opens. In the cabin click a place on the panel, or look at it and sneak.' % n), line('[Turbolift] Self-check passed: all %d blocks of %d cabins are as planned, and every door opened and shut.' % (c, n)),
                 line('[Turbolift] Now type /save-all flush and wait for "Saved the game". If you want the old land back: /function turbolift:undo')],
             'typed again when all is there': [first, line('[Turbolift] All is there. Nothing to do. %d cabins stand and work: all %d blocks are as planned, and every door opened and shut.' % (n, c))],
             'typed again after a stop or a power cut': ['the same words as the first time; every step looks at the land itself, so it just goes on (or says that all is there)'],
             'where the oil station does not stand': [line('[Turbolift] Oil station: no cabin yet, because that place is not finished. Type /function turbolift:start again when it is.')],
             'where the factory does not stand, or is not finished': [line('[Turbolift] Factory: no cabin yet, because that place is not finished. Type /function turbolift:start again when it is.')],
             'over the version with nine cabins (f7aec15095)': ['exchange the zip while the server is stopped, start, type /function turbolift:start once: the words of the first time with 10 cabins, no word about the nine old ones; only the cabin in the factory is built'],
             'after /function factory:undo, when the cabin still stands there': [line('[Turbolift] Factory: that place is gone, so I take its cabin away.'), '[Turbolift] Done. 9 cabins stand and work. ... (then as above)'],
             'while somebody builds or clears the factory at that moment': [line('[Turbolift] Factory: somebody builds or clears that place right now, so I leave its cabin as it is. Type /function turbolift:start again when that is finished.')],
             'the order of the two undo lines does not matter': 'turbolift:undo, then factory:undo, or the other way round: the old rock is back. After factory:undo alone its cabin stands closed in the rock until /function turbolift:start (or turbolift:undo) is typed; factory:start says STOPPED until then, because blocks that are not from it stand in its wall',
             'for round.py freeze (nobody of the colony, no animal, no monster may ever be in a cabin)': ' '.join('closed.cabin_%s=%s' % (s.name.lower().replace(' ', '_'), corner([s.cell(x, y, w) for x in (-1, 1) for y in (1, 3) for w in (-1, 1)])) for s in ALL),
             'for round.py send (the start line is done after about 5 seconds, so the power cut has to come early)': 'cut=2'}
    files = {'turbolift_pack.zip': data, 'turbolift_cells.json': json.dumps(dict(pack=V, new=new, touched=[list(q) for q in near], moving=[]), separators=(',', ':')).encode(), 'words.json': json.dumps(words, indent=1).encode()}
    files['SHA256.txt'] = (''.join('%s  %s\n' % (hashlib.sha256(b).hexdigest(), k) for k, b in files.items()) + 'pack %s, %d cabins, %d blocks\n' % (V, n, c)).encode()
    for k, b in files.items():
        with open(os.path.join(out, k), 'wb') as h: h.write(b)
    print(files['SHA256.txt'].decode() + '%d places touched' % len(near))


def main(args):
    names = [a for a in args if not a.startswith('--')]
    if '--ready' in args: beside(names[0]); data, version = make()
    else:
        data, version = make(); out = names[0] if names else ZIP
        if LITE and not names: sys.exit('--lite needs a file name: this pack is only for a small test server')
        with open(out + '.new', 'wb') as h: h.write(data)
        os.replace(out + '.new', out); print('%s: pack %s, %d bytes, sha256 %s' % (out, version, len(data), hashlib.sha256(data).hexdigest()))
    print('%d functions, %d lines, longest chat line %d signs, places: %s%s' % (len(FN), sum(map(len, FN.values())), max(LONG or [0]), ', '.join('%d %s' % (s.n, s.name) for s in ALL), ' (for a small test server)' if LITE else ''))
    if '--record' in args: [touched(s) for s in ALL]; L.save(HERE + '/oldland.json', 'the land before the turbolift, copy of the world of 2026-12-24, 10:12 PM Pacific; only what scripts/turbolift/turbolift_pack.py reads. '
                                         'The places lower than y 60 are those of the Factory\'s cabin: here stands the natural rock. What the finished factory has there is not in this file, it comes from the factory\'s own list (scripts/factory/factory_pack.py)')


if __name__ == '__main__': main(sys.argv[1:])
