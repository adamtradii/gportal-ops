#!/usr/bin/env python3
"""The power station, exact: every block, its data and the step in which it is set, in world coordinates. What stands where, numbers and tests: docs/airbase/POWER.md

    python3 scripts/power/station.py                 checks (no two parts at one place, the three nets of cables never touch) and numbers
    python3 scripts/power/station.py <file.json>     writes the block list too: box, palette [{state, nbt, step, what}], cells [x, y, z, number in the palette] in the order to set them

Plan.c = {(x, y, z): (state, step, nbt, what)}.  Steps in this order: dig, solid, machine, bound, small, liquid, plant, last (the battery's cell: with it the battery wakes up and every comparator hears of it).
Nets of power cables (never touch each other): SUPPLY = turbines, sun, gas generators, gas plant, battery IN; STORE = battery OUT south to the storage's energy cube; SOCKET = battery OUT north, breaker, socket wall.
power_pack.py makes the data pack out of this. [measured], [read in the code]: docs/airbase/POWER.md, "How it runs, and why"."""
import collections, hashlib, json, os, pathlib, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'groundpack')]
import oldland  # noqa: E402
M = 'minecraft:'; AIR = M + 'air'; DS = M + 'polished_deepslate'; SB = M + 'stone_bricks'; SS = M + 'smooth_stone'; YE = M + 'yellow_concrete'; BL = M + 'black_concrete'; SL = M + 'sea_lantern'; AN = M + 'polished_andesite'
GL = 'create:framed_glass'; FL = 'fluid_logged=empty'; SILL = 'createdeco:industrial_iron_sheet_metal'
CW = 'createdeco:industrial_iron_catwalk[bottom=false,waterlogged=false]'
SUP, STO, SOC = 'mekanism:ultimate_universal_cable', 'mekanism:basic_universal_cable', 'mekanism:advanced_universal_cable'
TUB, PIP, TRA, RSC = 'mekanism:ultimate_pressurized_tube', 'mekanism:elite_mechanical_pipe', 'mekanism:elite_logistical_transporter', 'refinedstorage:cable[waterlogged=false]'
STEPS = ['dig', 'solid', 'machine', 'bound', 'small', 'liquid', 'plant', 'last']
CHARGE = 2_000_000_000                                                                                          # J in the battery at the start: a quarter (8 GJ = 3.2 G FE is full); 0 for the black start test
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
def rail(s): return 'createdeco:industrial_iron_catwalk_railing[%s,waterlogged=false]' % ','.join('%s=%s' % (k, 'true' if k[0] in s else 'false') for k in ('east', 'north', 'south', 'west'))
def stair(up, l=False, r=False):
    """catwalk stairs that go up towards `up` (the block's own facing is the other way); l, r = railing on the left / right hand of somebody who climbs (read in the model)"""
    return 'createdeco:industrial_iron_catwalk_stairs[facing=%s,railing_left=%s,railing_right=%s,waterlogged=false]' % (OPP[up], str(l).lower(), str(r).lower())
def ladder(f): return 'createdeco:industrial_iron_ladder[facing=%s,waterlogged=false]' % f
NARROW = {**dict.fromkeys("i!.,:;|'", 2), 'l': 3, '`': 3, **dict.fromkeys('It[] "', 4), **dict.fromkeys('fk<>(){}*', 5), '@': 7, '~': 7}
def px(t): return sum(NARROW.get(c, 6) for c in t)                        # width of a line in the game's own letters; a sign shows 90
def sign(*l):
    q = [json.dumps({'text': t}, separators=(',', ':')) for t in (list(l) + [''] * 4)[:4]]; assert all(px(t) <= 90 for t in l), [(t, px(t)) for t in l]; assert not any("'" in t for t in q), q
    return "{front_text:{messages:[%s],color:\"white\",has_glowing_text:1b},is_waxed:1b}" % ','.join("'%s'" % t for t in q)
WALLSIGN = 'minecraft:dark_oak_wall_sign[facing=%s,waterlogged=false]'
def side(**k):
    """side settings of a machine. e.g. side(e3=1, c3=[..6]) -> component_config"""
    return 'component_config:{%s}' % ','.join('%s%s:%s' % ('eject' if a[0] == 'e' else 'config', a[1], ('%db' % v) if a[0] == 'e' else '[I;%s]' % ','.join(map(str, v))) for a, v in k.items())
def ups(**k):
    n = {'speed': 0, 'energy': 1, 'muffling': 4}; return 'component_upgrade:{upgrades:[%s]}' % ','.join('{type:%d,amount:%d}' % (n[a], v) for a, v in k.items())

# ------------------------------------------------------------------ places
WIND = [(x, z) for z in (4852, 4858, 4864, 4870, 4876) for x in (-1245, -1239)]; YW = 107                      # ground; a turbine's own block stands at 108
SUN_HI = [(-1245, z) for z in (4886, 4890, 4894, 4898, 4902)]; YH = 106; SUN_LO = [(-1240, z) for z in (4886, 4890, 4894, 4898, 4902)]; YL = 103
GEN = (4812, 4814, 4816, 4818); GX, GY = -1250, 70                                                             # gas generators in the machine line
STALK = [z for z in range(4803, 4824) if z != 4813]; ROWS = (-1245, -1241)
SOCKETS = [-1256, -1253, -1250, -1247, -1244]
PORT = {'in': (-1256, 73, 4814), 'store': (-1261, 71, 4817), 'socket': (-1258, 71, 4811), 'level': (-1261, 71, 4811), 'bar': (-1262, 71, 4816)}
CELLAT = (-1259, 73, 4814)
BREAK, GASBREAK = (-1258, 71, 4810), (-1250, 71, 4811)

class Plan:
    def __init__(p, land): p.c, p.L, p.over = {}, land, []
    def put(p, x, y, z, s, step=None, nbt=None, what=''):
        s = s if ':' in s else M + s; k = (x, y, z)
        if k in p.c and p.c[k][0] != s: p.over.append((k, p.c[k][0], s))
        p.c[k] = (s, step or ('dig' if s == AIR else 'solid'), nbt, what)
    def box(p, x0, x1, y0, y1, z0, z1, s, **k):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                for x in range(min(x0, x1), max(x0, x1) + 1): p.put(x, y, z, s, **k)
    def line(p, *pts, s, step='machine', **k):
        """straight pieces from point to point, both ends included"""
        for a, b in zip(pts, pts[1:]):
            n = max(abs(u - v) for u, v in zip(a, b)); assert sum(u != v for u, v in zip(a, b)) <= 1, (a, b)
            for i in range(n + 1): p.put(*(u + ((v > u) - (v < u)) * i for u, v in zip(a, b)), s, step=step, **k)
    def sign(p, x, y, z, f, *l): p.put(x, y, z, WALLSIGN % f, 'small', sign(*l), 'sign')

    # ================================================================== hilltop
    def terrace(p, x0, x1, z0, z1, y, up=9, wall='', keep=lambda x, y, z: False, top='grass_block[snowy=false]'):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                g = p.L.ground(x, z)
                for yy in range(y + 1, max(g, y) + up + 1):
                    if not p.L.isair(x, yy, z) and not keep(x, yy, z): p.put(x, yy, z, AIR)
                for yy in range(min(g, y - 1), y): p.put(x, yy, z, 'dirt')
                p.put(x, y, z, top)
                if (x == x0 and 'w' in wall) or (x == x1 and 'e' in wall) or (z == z0 and 'n' in wall) or (z == z1 and 's' in wall):
                    for yy in range(min(g, y) - 1, y + 1): p.put(x, yy, z, SB)
    def lamp(p, x, y, z):
        w = 'polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none]'
        p.put(x, y + 1, z, w); p.put(x, y + 2, z, w); p.put(x, y + 3, z, SL)
    def hill(p):
        # ---- place in front of the ladder way (and of the lift): flat, paved; the two big firs beside it stay
        p.terrace(-1242, -1237, 4838, 4848, YW, up=4, wall='ne', top=AN)
        for z in range(4843, 4849): p.terrace(-1236, -1236, z, z, YW, up=4, wall='e', top=AN)
        # ---- wind terrace: two rows of five, a paved way between them
        x0, x1, z0, z1 = -1247, -1236, 4849, 4879; p.terrace(x0, x1, z0, z1, YW, wall='es')
        p.box(-1243, -1241, YW, YW, z0, z1, AN); [p.put(-1242, YW, z, SL) for z in range(z0 + 3, z1, 6)]
        p.box(-1247, -1236, YW, YW, 4849, 4850, AN); p.put(-1238, YW, 4849, SL); p.put(-1246, YW, 4850, SL)
        for z in (4849, 4850): p.put(-1248, YW, z, 'stone_brick_stairs[facing=east,half=bottom,shape=straight,waterlogged=false]', 'solid')      # from the old hill path
        for z in (4849, 4850):
            for y in range(YW + 1, YW + 5):
                if not p.L.isair(-1248, y, z): p.put(-1248, y, z, AIR)
        for x, z in WIND:
            p.box(x - 1, x + 1, YW, YW, z - 1, z + 1, SS); p.put(x, YW + 1, z, 'mekanismgenerators:wind_generator[facing=east,%s]' % FL, 'machine', None, 'wind turbine')
            for k in range(1, 5): p.put(x, YW + 1 + k, z, 'mekanism:bounding_block[%s]' % FL, 'bound', '{main:[I;%d,%d,%d]}' % (x, YW + 1, z), 'wind turbine')
        def channel(x, y, a, b, step=1):                             # cable one block down, a grate over it
            for z in range(a, b + 1): p.put(x, y - 1, z, SUP, 'machine', None, 'supply'); p.put(x, y, z, CW, 'solid')
        channel(-1244, YW, 4851, 4879); channel(-1240, YW, 4839, 4876)
        for x in (-1243, -1242, -1241): p.put(x, YW - 1, 4851, SUP, 'machine', None, 'supply'); p.put(x, YW, 4851, CW)
        for x, z in WIND: p.put(x, YW, z, SUP, 'machine', None, 'supply'); p.put(x, YW - 1, z, SUP, 'machine', None, 'supply')
        # ---- sun terraces: the upper row beside the hill path, the lower row three blocks down
        s0, s1 = 4881, 4905; p.terrace(-1246, -1243, s0, s1, YH, wall='s'); p.terrace(-1242, -1238, s0, s1, YL, up=7, wall='es')
        for z in range(s0, s1 + 1):
            for y in range(YL - 1, YH + 1): p.put(-1243, y, z, SB)
            p.put(-1242, YL, z, AN); p.put(-1243, YH, z, AN)
        channel(-1244, YH, 4881, 4902); channel(-1241, YL, 4884, 4902)
        p.line((-1244, YW - 1, 4880), (-1244, YH - 1, 4880), (-1244, YH - 1, 4881), s=SUP, what='supply')
        p.line((-1244, YH - 1, 4884), (-1243, YH - 1, 4884), (-1243, YL - 1, 4884), (-1241, YL - 1, 4884), s=SUP, what='supply')
        for (x, z), y in [(q, YH) for q in SUN_HI] + [(q, YL) for q in SUN_LO]:
            p.put(x, y + 1, z, 'mekanismgenerators:advanced_solar_generator[facing=west,%s]' % FL, 'machine', None, 'sun panel'); b = '{main:[I;%d,%d,%d]}' % (x, y + 1, z)
            p.put(x, y + 2, z, 'mekanism:bounding_block[%s]' % FL, 'bound', b, 'sun panel')
            for i in (-1, 0, 1):
                for k in (-1, 0, 1): p.put(x + i, y + 3, z + k, 'mekanism:bounding_block[%s]' % FL, 'bound', b, 'sun panel')
            p.put(x, y, z, SUP, 'machine', None, 'supply'); p.put(x, y - 1, z, SUP, 'machine', None, 'supply')
        # ---- steps from the wind terrace down to both sun terraces (row z 4880 is a wall), railings
        for x in range(-1247, -1237):
            g = p.L.ground(x, 4880)
            for y in range(min(g, YL) - 1, YW + 1):
                if (x, y, 4880) not in p.c: p.put(x, y, 4880, SB)
            for y in range(YW + 1, YW + 5):
                if not p.L.isair(x, y, 4880): p.put(x, y, 4880, AIR)
        st = 'stone_brick_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]'
        for x in (-1246, -1245, -1244): p.put(x, YW, 4880, st)
        for x in (-1242, -1241):                                     # 107 -> 103
            for i, z in enumerate((4880, 4881, 4882, 4883)):
                y = YW - i
                if y > YL + 0: p.put(x, y, z, st)
                for yy in range(YL, y): p.put(x, yy, z, SB)
                for yy in range(y + 1, y + 5): p.put(x, yy, z, AIR)
            p.put(x, YL, 4884, AN) if x == -1242 else None
        for x in (-1243, -1240, -1239, -1238): p.put(x, YW + 1, 4880, rail('s' if x != -1238 else 'se'), 'small')
        for z in range(s0, s1 + 1): p.put(-1243, YH + 1, z, rail('e' if z < s1 else 'es'), 'small'); p.put(-1238, YL + 1, z, rail('e' if z < s1 else 'es'), 'small')
        for x in range(-1242, -1238): p.put(x, YL + 1, s1, rail('s'), 'small')
        for x in range(-1246, -1243): p.put(x, YH + 1, s1, rail('s'), 'small')
        for z in range(4843, 4880): p.put(-1236, YW + 1, z, rail('e'), 'small')
        for z in range(4838, 4843): p.put(-1237, YW + 1, z, rail('e' if z > 4838 else 'ne'), 'small')
        p.put(-1236, YW + 1, 4843, rail('ne'), 'small'); p.put(-1236, YW + 1, 4879, rail('es'), 'small')
        for x in range(-1242, -1237): p.put(x, YW + 1, 4838, rail('n'), 'small')
        for z in (4847, 4855, 4861, 4867, 4873): p.lamp(-1236, YW, z)
        for z in (4884, 4892, 4900): p.lamp(-1238, YL, z)
        for z in (4884, 4892, 4900): p.lamp(-1246, YH, z)
        p.lamp(-1246, YW, 4855); p.lamp(-1246, YW, 4867)

    # ================================================================== closed ladder way between the hall and the hilltop, with the cable beside the ladder
    FLOORS = [68, 76, 84, 92, 100, 107]
    def way(p):
        p.box(-1246, -1243, 67, 111, 4837, 4841, SB)
        p.box(-1246, -1243, 107, 110, 4837, 4841, DS); p.box(-1246, -1243, 111, 111, 4837, 4841, SS)
        p.box(-1245, -1244, 69, 110, 4838, 4840, AIR)
        for i, f in enumerate(p.FLOORS):
            for x in (-1245, -1244):
                for z in (4838, 4839, 4840): p.put(x, f, z, CW if f > 68 else AN)
            p.put(-1246, f + 2 if f < 107 else 110, 4839, SL)
        p.put(-1245, 68, 4839, SL); p.put(-1245, 111, 4839, SL)
        for i, (a, b) in enumerate(zip(p.FLOORS, p.FLOORS[1:])):
            for y in range(a + 1, b + 1): p.put(-1245, y, 4838 if i % 2 == 0 else 4840, ladder('east'), 'small', None, 'ladder')
        p.line((-1244, 72, 4839), (-1244, 107, 4839), s=SUP, what='supply'); p.put(-1243, 107, 4839, SUP, 'machine', None, 'supply'); p.put(-1242, 107, 4839, SUP, 'machine', None, 'supply'); p.put(-1241, 107, 4839, SUP, 'machine', None, 'supply')
        p.put(-1240, 107, 4839, SUP, 'machine', None, 'supply')
        # hut on top
        for x in range(-1246, -1242):
            for z in (4837, 4841): p.put(x, 110, z, YE if x % 2 else BL)
        for z in range(4837, 4842):
            for x in (-1246, -1243): p.put(x, 110, z, YE if z % 2 else BL)
        p.put(-1246, 109, 4839, GL); p.put(-1243, 109, 4840, GL); p.put(-1246, 110, 4839, SL)
        def door(x, y, z, f):
            for h, k in (('lower', 0), ('upper', 1)): p.put(x, y + k, z, 'createdeco:industrial_iron_door[facing=%s,half=%s,hinge=left,open=false,powered=false]' % (f, h), 'small', None, 'door')
        p.put(-1243, 107, 4838, SILL); door(-1243, 108, 4838, 'east')
        # passage at the foot: from the hall's south wall to the place of the lift; two wide. x -1239 and z 4848 are the walls of the corridors next door: they stay as they are
        for z in range(4830, 4848):
            for x in range(-1243, -1239):
                for y in range(67, 74):
                    if x == -1243 and 4837 <= z <= 4841: continue
                    in_ = x in (-1242, -1241)
                    if y == 68 and in_: p.put(x, y, z, SL if x == -1241 and z % 4 == 2 else AN)
                    elif 69 <= y <= 71 and in_: p.put(x, y, z, AIR)
                    else: p.put(x, y, z, SB)
        for z in range(4832, 4848, 5): p.put(-1240, 71, z, SL)
        p.box(-1242, -1241, 69, 71, 4829, 4829, AIR); p.put(-1243, 72, 4829, YE); p.put(-1242, 72, 4829, BL)
        p.put(-1243, 68, 4838, SILL); p.box(-1243, -1243, 69, 70, 4838, 4838, AIR)
        p.line((-1244, 72, 4839), (-1241, 72, 4839), (-1241, 72, 4825), (-1251, 72, 4825), (-1251, 72, 4819), (-1251, 70, 4819), s=SUP, what='supply')
        # the small dry cave that the way cuts: closed behind the walls
        p.cave = [(x, y, z) for x in range(-1250, -1239) for y in range(65, 74) for z in range(4835, 4850) if (x, y, z) not in p.c and p.L.isair(x, y, z)]
        for c in p.cave: p.put(*c, 'stone')
        p.sign(-1242, 70, 4837, 'east', 'LADDER WAY', 'up to the', 'wind turbines', 'and sun panels')
        p.sign(-1242, 109, 4839, 'east', 'LADDER WAY', 'down to the', 'machine hall', '')

    # ================================================================== machine hall
    def house(p):
        """bamboo house: x -1246..-1241, z 4802..4824; two rows of 20 stalks; pistons cut them every five minutes; hoppers bring the bamboo to the bin at the north end"""
        z0, z1 = 4802, 4824
        p.box(-1246, -1241, 69, 75, z0, z1, DS); p.box(-1246, -1241, 76, 76, z0, z1, SS)
        for z in range(z0, z1 + 1): p.put(-1246, 70, z, YE if z % 2 else BL)
        for x, px, f in ((-1245, -1244, 'west'), (-1241, -1242, 'east')):
            for z in range(z0 + 1, z1): p.put(x, 69, z, 'hopper[enabled=true,facing=north]', 'machine', None, 'bamboo hopper')
            for z in STALK:
                p.put(x, 70, z, 'mud'); p.put(px, 72, z, 'piston[extended=false,facing=%s]' % f, 'machine', None, 'piston')
                for y in range(71, 76): p.put(x, y, z, 'bamboo[age=1,leaves=%s,stage=0]' % ('large' if y == 73 else 'small' if y == 72 else 'none') if y <= 73 else AIR, 'plant' if y <= 73 else 'dig')
                p.put(px, 73, z, SL if (z - 4804) % 3 == 0 else DS); p.put(px, 74, z, GL); p.put(px, 75, z, GL)
            p.put(x, 73, 4813, SL)
        for z in range(z0 + 1, z1):
            p.put(-1243, 73, z, 'redstone_wire[east=none,north=side,power=0,south=side,west=none]' if z != 4813 else 'repeater[delay=1,facing=north,locked=false,powered=false]', 'small', None, 'harvest line')
            p.put(-1243, 74, z, AIR); p.put(-1243, 75, z, AIR); p.put(-1243, 76, z, GL)
        for z in range(z0 + 1, z1):
            if z not in (4808, 4813, 4818): p.box(-1246, -1246, 71, 75, z, z, GL)
        for z in range(z0 + 2, z1, 4): p.put(-1245, 76, z, SL); p.put(-1242, 76, z, SL)
        p.put(-1243, 73, z0, 'create:pulse_timer[facing=north,inverted=false,powered=false,powering=false]', 'small', '{ScrollValue:6000,State:5700}', 'harvest timer'); p.put(-1243, 74, z0, GL); p.put(-1243, 75, z0, GL)
        for x in (-1241, -1242, -1243, -1244): p.put(x, 69, z0, 'hopper[enabled=true,facing=west]', 'machine', None, 'bamboo hopper')
        p.put(-1245, 69, z0, 'mekanism:elite_bin[active=false,facing=north]', 'machine', None, 'bamboo store')
        # bamboo to the crusher: out of the bin, up the corner, over the walkway, down into the crusher
        p.put(-1246, 69, z0, TRA, 'machine', '{connection:[I;0,0,0,0,0,2]}', 'bamboo way')
        p.line((-1246, 70, z0), (-1246, 72, z0), (-1250, 72, z0), (-1250, 72, 4804), (-1250, 71, 4804), s=TRA, what='bamboo way')
        p.sign(-1245, 71, 4801, 'north', 'BAMBOO STORE', 'fuel for the', 'gas maker', ''); p.sign(-1244, 71, 4801, 'north', 'Above: timer', 'for the cut,', 'every 5 minutes', '')
        p.sign(-1247, 71, 4808, 'west', 'BAMBOO HOUSE', 'It grows and is', 'cut by itself.', '')
    def gas(p):
        """machine line on a base of its own; order from the north: crusher, gas maker, water splitter, pump, tank, four generators. All look west (to the aisle)."""
        p.box(-1251, -1249, 69, 69, 4803, 4820, DS)
        for z in range(4803, 4821): p.put(-1251, 69, z, YE if (z // 2) % 2 else BL)
        a = 'active=false'; W = 'facing=west'; FAST = ups(speed=8, energy=8, muffling=1)
        p.put(GX, GY, 4804, 'mekanism:crusher[%s,%s]' % (a, W), 'machine', '{%s,%s}' % (side(c3=[0, 1, 4, 0, 1, 0], e3=1, c0=[1, 1, 1, 1, 1, 1]), FAST), 'crusher')
        p.put(GX, GY, 4805, 'mekanism:pressurized_reaction_chamber[%s,%s,%s]' % (a, W, FL), 'machine', '{%s,%s}' % (side(c0=[1, 0, 0, 0, 0, 0], c1=[0, 0, 0, 0, 1, 0], c2=[0, 0, 1, 4, 0, 0], e2=1, c3=[0, 1, 0, 0, 0, 4], e3=1), FAST), 'gas maker')
        p.put(GX, GY, 4806, 'mekanism:electrolytic_separator[%s,%s,%s]' % (a, W, FL), 'machine', '{%s,%s,dump_right:2}' % (side(c0=[1, 0, 0, 0, 0, 0], c1=[0, 0, 0, 0, 1, 0], c2=[0, 5, 0, 0, 0, 0], e2=1, c3=[0, 0, 0, 0, 0, 0]), ups(speed=4, energy=8, muffling=1)), 'water splitter')
        p.put(GX, GY, 4808, 'mekanism:electric_pump[%s,facing=east,%s]' % (a, FL), 'machine', None, 'pump'); p.put(GX, 69, 4808, 'water[level=0]', 'liquid', None, 'pump water'); p.put(-1251, 69, 4808, GL); p.put(-1249, 69, 4808, GL)
        p.line((GX, 71, 4808), (GX, 71, 4805), s=PIP, what='water')
        p.put(GX, GY, 4807, DS)
        # by-product: a drawer under the gas maker keeps 2,048 and throws the rest away; the storage network can take from it
        p.put(-1251, 69, 4805, AIR); p.put(GX, 69, 4805, 'storagedrawers:dark_oak_full_drawers_1[facing=west]', 'machine', '{Drawers:[{Missing:0b,Item:{id:"mekanism:substrate",count:1},Count:0}],Upgrades:[{Slot:0b,id:"storagedrawers:void_upgrade",count:1}],Lock:3b}', 'by-product drawer')
        p.put(-1249, 69, 4805, 'refinedstorage:external_storage[direction=west,waterlogged=false]', 'machine', '{am:2,fim:0,fm:0b,pri:0,epri:0,ve:0b,rm:0}', 'by-product in the storage')
        p.line((-1249, 68, 4805), (-1249, 67, 4805), (-1247, 67, 4805), s=RSC, what='storage')
        # gas: out of the gas maker's back, along the back to the tank, over the switch to the generators
        p.line((-1249, 70, 4805), (-1249, 70, 4810), s=TUB, what='gas')
        p.put(GX, GY, 4810, 'mekanism:elite_chemical_tank[%s,%s]' % (W, FL), 'machine', '{%s}' % side(c2=[0, 0, 0, 1, 4, 0], e2=1), 'gas tank')
        p.line((GX, 71, 4810), (GX, 71, 4818), s=TUB, what='gas'); p.put(*GASBREAK, TUB, 'machine', '{redstone:1b}', 'gas switch')
        p.put(GX, 70, 4811, DS); p.put(GX, 72, 4811, DS); p.put(-1251, 72, 4811, 'lever[face=wall,facing=west,powered=false]', 'small', None, 'gas lever')
        p.put(GX, 72, 4810, DS); p.sign(-1251, 72, 4810, 'west', 'GAS STOP', 'Lever down:', 'the generators', 'get no gas.')
        for z in GEN: p.put(GX, GY, z, 'mekanismgenerators:gas_burning_generator[active=false,%s,%s]' % (W, FL), 'machine', '{%s}' % ups(muffling=1), 'gas generator')
        # front cable and the bus to the battery
        p.line((-1251, 70, 4804), (-1251, 70, 4819), s=SUP, what='supply'); p.line((-1251, 70, 4814), (-1251, 73, 4814), (-1255, 73, 4814), s=SUP, what='supply')
        # exhaust pipes (looks only): from the back of every generator to a beam, one pipe through the hall's height
        for z in GEN: p.box(-1249, -1249, 70, 74, z, z, 'tfmg:industrial_pipe[concretelogged=false]')
        p.box(-1249, -1249, 75, 75, 4811, 4819, 'create:industrial_iron_block'); p.box(-1249, -1249, 76, 83, 4818, 4818, 'tfmg:industrial_pipe[concretelogged=false]')
        for z, l in ((4804, ('CRUSHER', 'bamboo becomes', 'bio fuel', '')), (4806, ('WATER SPLITTER', 'water becomes', 'hydrogen', '')), (4810, ('GAS TANK', 'a reserve for', 'many hours', '')), (4812, ('GAS GENERATORS', 'They burn gas', 'only when the', 'battery has room')), (4818, ('GAS GENERATORS', 'They start and', 'stop alone.', ''))):
            p.sign(-1252, 69, z, 'west', *l)
        p.sign(-1252, 69, 4807, 'west', 'GAS MAKER', 'bio fuel, water', 'and hydrogen', 'become gas')
    def battery(p):
        x0, x1, y0, y1, z0, z1 = -1262, -1256, 70, 76, 4811, 4817; IC = 'mekanism:induction_casing'; SG = 'mekanism:structural_glass'; PR = 'mekanism:basic_induction_provider'
        p.box(x0 - 1, x1 + 1, 69, 69, z0 - 1, z1 + 1, DS)
        for x in range(x0 - 1, x1 + 2):
            for z in (z0 - 1, z1 + 1): p.put(x, 69, z, YE if x % 2 else BL)
        for z in range(z0 - 1, z1 + 2):
            for x in (x0 - 1, x1 + 1): p.put(x, 69, z, YE if z % 2 else BL)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    n = (x in (x0, x1)) + (y in (y0, y1)) + (z in (z0, z1))
                    if n >= 2 or (n == 1 and y == y0): p.put(x, y, z, IC, 'machine', None, 'battery')
                    elif n == 1: p.put(x, y, z, SG, 'machine', None, 'battery')
                    else: p.put(x, y, z, AIR)
        cx, cy, cz = CELLAT
        for i in (-1, 0, 1):
            for k in (-1, 0, 1):
                for y in (71, 75): p.put(cx + i, y, cz + k, PR, 'machine', None, 'battery')
                if abs(i) + abs(k) <= 1:
                    for y in (72, 74): p.put(cx + i, y, cz + k, PR, 'machine', None, 'battery')
                if abs(i) + abs(k) == 1: p.put(cx + i, 73, cz + k, PR, 'machine', None, 'battery')
        p.put(*CELLAT, 'mekanism:basic_induction_cell', 'last', '{energy_containers:[{container:0b,stored:%dL}]}' % CHARGE if CHARGE else None, 'battery cell')
        for n, q in PORT.items(): o = n in ('store', 'socket'); p.put(*q, 'mekanism:induction_port[active=%s]' % str(o).lower(), 'machine', '{active_state:1b}' if o else None, 'battery port ' + n)
    def bar(p):
        """15 lamps along the street: as many burn as the battery is full (one lamp = 7 percent)"""
        for z in range(4801, 4817):                                 # the first piece of the red line (z 4816) lies on a plain block: a lamp also burns beside a powered block, so the number of burning lamps is exactly the level
            p.put(-1264, 69, z, YE if z % 2 else BL); p.put(-1264, 72, z, GL)
            p.put(-1264, 70, z, DS) if z == 4816 else p.put(-1264, 70, z, 'redstone_lamp[lit=false]', 'solid', None, 'charge lamp')
            if z > 4801: p.put(-1264, 71, z, 'redstone_wire[east=none,north=side,power=0,south=side,west=none]', 'small', None, 'charge line')
        p.put(-1264, 71, 4801, DS)
        for z in (4800, 4817): p.box(-1264, -1264, 69, 72, z, z, DS)
        p.put(-1263, 70, 4816, DS); p.put(-1263, 71, 4816, 'comparator[facing=east,mode=compare,powered=false]', 'small', None, 'charge reader')
        p.sign(-1264, 71, 4799, 'north', 'BATTERY', 'The more lamps', 'burn, the', 'fuller it is.')
    def console(p):
        """north side of the battery: breaker, STOP lever, cut-off below 7 percent, two warning lamps"""
        p.box(-1262, -1256, 69, 70, 4808, 4810, DS)
        for x in range(-1262, -1255): p.put(x, 69, 4808, YE if x % 2 else BL)
        p.put(-1261, 71, 4810, 'comparator[facing=south,mode=compare,powered=false]', 'small', None, 'low charge reader')
        p.put(-1261, 71, 4809, 'redstone_wire[east=side,north=none,power=0,south=side,west=none]', 'small', None, 'low charge line'); p.put(-1260, 71, 4809, 'redstone_wire[east=side,north=none,power=0,south=none,west=side]', 'small', None, 'low charge line')
        p.put(-1259, 71, 4809, DS); p.put(-1259, 71, 4810, 'redstone_wall_torch[facing=south,lit=false]', 'small', None, 'low charge torch')
        p.put(*BREAK, SOC, 'machine', '{redstone:1b}', 'breaker'); p.put(-1257, 71, 4810, DS); p.put(-1257, 71, 4809, 'lever[face=wall,facing=north,powered=false]', 'small', None, 'main switch')
        p.line((-1258, 71, 4809), (-1258, 67, 4809), (-1254, 67, 4809), (-1254, 67, 4783), (-1254, 69, 4783), s=SOC, what='socket')
        p.put(-1256, 71, 4810, DS); p.put(-1256, 71, 4809, DS); p.put(-1256, 71, 4808, DS); p.put(-1262, 71, 4810, DS); p.put(-1262, 71, 4809, DS); p.put(-1262, 71, 4808, DS); p.put(-1260, 71, 4810, GL)
        for x in (-1261, -1260, -1259): p.put(x, 71, 4808, GL)
        p.put(-1258, 71, 4808, GL)
        for x in range(-1262, -1255): p.put(x, 72, 4810, GL); p.put(x, 72, 4809, GL); p.put(x, 72, 4808, 'polished_deepslate_slab[type=bottom,waterlogged=false]')
        p.put(-1259, 72, 4810, 'redstone_lamp[lit=false]', 'solid', None, 'lamp battery low'); p.put(-1257, 72, 4810, 'redstone_lamp[lit=false]', 'solid', None, 'lamp sockets off')
        for x in (-1259, -1257): p.put(x, 72, 4809, AIR); p.put(x, 72, 4808, AIR)
        p.put(-1258, 72, 4808, 'polished_deepslate_slab[type=bottom,waterlogged=false]')
        p.sign(-1257, 70, 4807, 'north', 'SOCKETS STOP', 'Lever down:', 'no power in the', 'socket wall'); p.sign(-1259, 70, 4807, 'north', 'Lamp on: the', 'battery is low.', 'Sockets wait,', 'storage runs on.')
    def deck(p):
        """upper walkway: roof of the bamboo house, stairs at its north end, bridge to the top of the battery; railings all round"""
        for i, z in enumerate(range(4794, 4802)):
            for x in (-1242, -1241): p.put(x, 69 + i, z, stair('south', r=(x == -1242)), 'solid', None, 'stairs')
        for z in range(4802, 4825):
            if z not in (4814, 4815): p.put(-1246, 77, z, rail('w' if 4802 < z < 4824 else 'nw' if z == 4802 else 'sw'), 'small')
        for x in range(-1245, -1240): p.put(x, 77, 4824, rail('s'), 'small')
        for x in (-1245, -1244, -1243): p.put(x, 77, 4802, rail('n'), 'small')
        p.box(-1255, -1247, 76, 76, 4814, 4815, CW)
        for x in range(-1255, -1246): p.put(x, 77, 4814, rail('n'), 'small'); p.put(x, 77, 4815, rail('s'), 'small')
        for x in range(-1262, -1255):
            for z, s in ((4811, 'n'), (4817, 's')): p.put(x, 77, z, rail(s + ('w' if x == -1262 else 'e' if x == -1256 else '')), 'small')
        for z in range(4812, 4817):
            p.put(-1262, 77, z, rail('w'), 'small')
            if z not in (4814, 4815): p.put(-1256, 77, z, rail('e'), 'small')
    def store(p):
        """battery -> energy cube of the storage (along the ceiling of the cable passage), storage network -> hall"""
        p.line((-1261, 71, 4818), (-1261, 69, 4818), s=STO, what='store'); p.line((-1261, 69, 4818), (-1261, 67, 4818), (-1263, 67, 4818), (-1263, 67, 4827), (-1274, 67, 4827), (-1274, 67, 4875), s=STO, what='store')
        p.line((-1273, 67, 4876), (-1273, 67, 4828), (-1260, 67, 4828), (-1260, 67, 4826), (-1247, 67, 4826), (-1247, 67, 4782), (-1247, 70, 4782), (-1247, 70, 4783), s=RSC, what='storage')
        for z in range(4818, 4826): p.put(-1263, 68, z, CW)
        p.sign(-1274, 66, 4876, 'north', 'Lava 5 blocks', 'below this end.', 'Do not dig', 'here.')
        p.put(-1261, 68, 4818, STO, 'machine', None, 'store'); p.put(-1262, 68, 4818, CW)
        for x in range(-1260, -1247): p.put(x, 68, 4826, CW)
        for z in range(4784, 4827): p.put(-1247, 68, z, CW)
        for z in range(4784, 4809): p.put(-1254, 68, z, CW)
        for x in range(-1257, -1253): p.put(x, 68, 4809, CW)
    def sockets(p):
        """five places for machines at the north wall: power behind, storage above and beside"""
        p.line((-1256, 69, 4783), (-1242, 69, 4783), s=SOC, what='socket'); p.line((-1256, 70, 4783), (-1243, 70, 4783), s=RSC, what='storage')
        for i, x in enumerate(SOCKETS):
            p.put(x, 68, 4784, YE); p.put(x, 70, 4784, 'refinedstorage:exporter[direction=down,waterlogged=false]', 'machine', None, 'socket out'); p.put(x + 1, 70, 4784, RSC, 'machine', None, 'storage'); p.put(x + 1, 69, 4784, 'refinedstorage:importer[direction=west,waterlogged=false]', 'machine', None, 'socket in')
            p.sign(x, 71, 4783, 'south', 'SOCKET %d' % (i + 1), 'Machine on the', 'yellow block,', 'front to you.')
            p.sign(x + 1, 71, 4783, 'south', 'Box on top:', 'choose what it', 'gets from your', 'storage.')
        p.put(-1242, 69, 4784, 'mekanism:chargepad[active=false,facing=south,%s]' % FL, 'machine', None, 'charge pad'); p.sign(-1242, 71, 4783, 'south', 'CHARGE PAD', 'Stand here: it', 'charges what', 'you carry.')
    def build(p):
        p.hill(); p.way(); p.house(); p.gas(); p.battery(); p.bar(); p.console(); p.deck(); p.store(); p.sockets()
        for c, (s, st, n, w) in list(p.c.items()):               # what stands there already, exactly the same: not ours
            if n is None and s == p.L.at(*c) and w == '': del p.c[c]
        return p


def order(c): return lambda q: (STEPS.index(c[q][1]), q[1], q[2], q[0])


def block_list(land):
    """what power_pack.py and the release test program read"""
    c = Plan(land).build().c; pal, ix, rows = [], {}, []
    for q in sorted(c, key=order(c)):
        s, st, n, w = c[q]; k = (s, n, st, w)
        if k not in ix: ix[k] = len(pal); pal.append({'state': s, 'step': st, **({'nbt': n} if n else {}), **({'what': w} if w else {})})
        rows.append([*q, ix[k]])
    lo = [min(q[i] for q in c) for i in range(3)]; hi = [max(q[i] for q in c) for i in range(3)]
    return {'about': 'power station; world coordinates (overworld); cells = [x, y, z, number in palette] in the order to set them', 'box': [lo, hi], 'steps': STEPS, 'palette': pal, 'cells': rows}


def nets(c, test):
    """groups of places that touch each other and hold a block that the question likes, the biggest first"""
    S = {q for q, v in c.items() if test(v[0])}; out = []
    while S:
        a = [S.pop()]; g = set(a)
        while a:
            x, y, z = a.pop()
            for n in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if n in S: S.remove(n); g.add(n); a.append(n)
        out.append(g)
    return sorted(out, key=len, reverse=True)


def main(out=None):
    land = oldland.load(HERE + '/oldland.json'); p = Plan(land).build(); c = p.c; print('places', len(c), dict(collections.Counter(v[1] for v in c.values())), '| kinds of blocks', len({v[0].split('[')[0] for v in c.values()}))
    power = nets(c, lambda s: 'universal_cable' in s)
    for g in power: print('power net of', len(g), dict(collections.Counter(c[q][3] for q in g)), {c[q][0].split(':')[1] for q in g})
    assert all(len({c[q][0] for q in g}) == 1 for g in power), 'two nets of cables touch each other'
    print('storage nets', [len(g) for g in nets(c, lambda s: s.startswith('refinedstorage'))], '|', ', '.join('%s %s' % (k.split(':')[1], [len(g) for g in nets(c, lambda s: s == k)]) for k in (TUB, PIP, TRA))); print('put twice with another block (the later one counts):', len(p.over))
    b = json.dumps(block_list(land), separators=(',', ':')).encode(); print('block list: %d bytes, sha256 %s' % (len(b), hashlib.sha256(b).hexdigest()))
    if out: pathlib.Path(out).write_bytes(b)


if __name__ == '__main__': main(*sys.argv[1:2])
