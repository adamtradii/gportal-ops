#!/usr/bin/env python3
"""Writes pack/datapacks/factory_pack.zip: the underground factory below the Great Hall and the camp, its lift, its storage line and the line to the four white fuel towers.

    python3 scripts/factory/factory_pack.py                        writes the zip into the kit's place and prints its sha256 (then: python3 scripts/base_kit.py add --replace pack/datapacks/factory_pack.zip)
    python3 scripts/factory/factory_pack.py <file.zip>             the same, but somewhere else: to look at it or to test it
    python3 scripts/factory/factory_pack.py --ready <folder>       the zip and what the release test program wants beside it (lists of blocks, levers, exact words, sha256)
    OLD_LAND=<folder> python3 scripts/factory/factory_pack.py <file.zip> --record      a new plan needs new land: reads it in a copy of the world and writes oldland.json anew

Same inputs -> the same file, byte for byte. The server script oil_start.js of the kit must go up with it: it hangs the cabin on its rope. What the pack does, its messages and its tests: docs/airbase/FACTORY.md.
Never edit the zip. Tests: python3 scripts/test_factory_pack.py

Where everything comes from (where two name the same place, the later one is right):
  factory.json                  the machines, halls, field, walkways and signs: a finished list, and the source from now on. It was made and tested outside of this repository; change it with a program that reads and writes this list
  link.py                       storage parts, limits, buried cables, power source; the line to the fuel towers
  lift.py                       the lift with three stops and the gallery to the farm
  oldland.json                  the land before the work, as it was in the copy of the world of 2026-12-24, 10:12 PM Pacific: only the places that these programs read. The undo brings it back
  ../groundpack/creatures.json  kinds of colonists, animals, monsters, and of things that a player may have put up

How the pack works: one step every 2 ticks. Every step can be done twice without harm: a command only ever changes a place that holds natural rock, air or a liquid (or one of our own blocks in the undo).
So a stop or a power cut in the middle needs no special care: the line is typed again and the same steps run once more."""
import collections, hashlib, io, json, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..')); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'groundpack')]
import lift as lift_  # noqa: E402
import link  # noqa: E402
import oldland  # noqa: E402
ZIP = os.path.join(ROOT, 'pack', 'datapacks', 'factory_pack.zip')
OLDER = os.environ.get('FACTORY_OLDER') == '1'                                # writes the blocks and letters of the version that went up first, without the line to the towers: play_factory.py needs such a factory to renew it

NS, OB, FL, P = 'factory', 'factory', 'factory_fl', '[Factory]'
AIR = 'minecraft:air'; M = 'minecraft:'
bid = lambda s: s.split('[')[0].split('{')[0]
def props(s): return dict(q.split('=') for q in s[s.index('[') + 1:s.index(']')].split(',')) if '[' in s else {}
L = oldland.load(HERE + '/oldland.json')
WEST = -1250                                                                 # the engine room's west wall; what the schematic holds west of it (hut, ladder tower, passage) is not built
BODY = (-1250, 42, 4920, -1189, 57, 4944)                                    # x0 y0 z0 x1 y1 z1 of the halls
SHAFT = (-1255, 42, 4926, -1251, 88, 4930)                                   # the lift, 5 x 5 outside
HALL = 68                                                                    # floor block of the Great Hall
DROP = (-1247.5, 69.2, 4927.5)                                               # free floor of the Great Hall between the lift and the stair tower: things and colonists are put here

# ------------------------------------------------------------------------------------------------ the block lists
LAMPS = [(-1243, 50, 4926), (-1243, 50, 4939), (-1206, 50, 4921), (-1203, 50, 4943), (-1249, 50, 4932)]                                        # a few lanterns more under the ceilings: the floor below them had block light 1 to 3 (measured), 0 would let monsters appear
with open(HERE + '/factory.json', 'rb') as f_: BYTES = {'factory': f_.read()}
BYTES.update({n: json.dumps(j, separators=(',', ':')).encode() for n, j in (('link', link.link_list(L)), ('lift', lift_.out()), ('towers', link.towers_list(L)))}); LISTS = {n: json.loads(BYTES[n]) for n in ('factory', 'link', 'lift')}
# the version that went up first (2026-12-25, 12:35 UTC, pack d393a7d070) had other blocks at these nine places and black letters without glow on the 55 signs that are white and glow now
FIRST_ = {(-1243, 48, 4929): AIR, (-1242, 49, 4928): M + 'stone_bricks', (-1242, 49, 4930): M + 'stone_bricks', **{(-1201, 51, z): 'create:shaft[axis=z,waterlogged=false]' for z in range(4934, 4940)}}
BLACK = lambda q: q.replace('color: "white"', 'color: "black"', 1).replace('has_glowing_text: 1b', 'has_glowing_text: 0b', 1)


def assemble(older=False):
    """the lists on top of each other: {place: block}, its data, its step, whose it is; overlaps; places where a list saw other land than oldland.json"""
    CELL, DATA, STEP, WHO, OVER, BEFORE = {}, {}, {}, {}, [], []
    for team, J in LISTS.items():
        pal = J['palette']
        for r in J['cells']:
            c, k = tuple(r[:3]), r[3]
            if team == 'factory' and c[0] < WEST: continue
            if len(r) > 4 and bid(L.at(*c)) != bid(J['before'][r[4]]): BEFORE.append((c, team, J['before'][r[4]], L.at(*c)))
            if c in CELL: OVER.append((c, WHO[c], CELL[c], team, pal[k]['state']))
            CELL[c], STEP[c], WHO[c] = pal[k]['state'], pal[k]['step'], team; DATA.pop(c, None)
            if pal[k].get('nbt'): DATA[c] = pal[k]['nbt']
            if older and team == 'factory' and c in FIRST_: CELL[c], STEP[c] = FIRST_[c], 'dig' if FIRST_[c] == AIR else 'solid' if FIRST_[c] == M + 'stone_bricks' else 'machine'; DATA.pop(c, None)
            elif older and team == 'factory' and bid(CELL[c]).endswith('_sign') and c in DATA: DATA[c] = BLACK(DATA[c])
        for l in J.get('liquids', []) + J.get('optional_liquids', []): c = tuple(l['at']); CELL[c], STEP[c], WHO[c] = l['kind'] if ':' in l['kind'] else M + l['kind'], 'liquid', team; DATA.pop(c, None)
    for y in (44, 45):                                                       # the old door hole in the west wall, as long as factory.json still has it
        if CELL.get((WEST, y, 4922)) == AIR: CELL[WEST, y, 4922], STEP[WEST, y, 4922] = M + 'stone_bricks', 'solid'
    assert LISTS['lift']['corner'] == [-1257, 42, 4920]; g = LISTS['lift']['glass_roof']
    for c in map(tuple, g['cells']):                                         # glass instead of stone in the foundry's roof, under the glass strip of the gallery
        if CELL.get(c) == M + 'stone_bricks': CELL[c], STEP[c], WHO[c] = g['state'], 'solid', 'lift'
    for c in LAMPS:
        if CELL.get(c) == AIR and CELL.get((c[0], c[1] + 1, c[2])) == M + 'stone_bricks': CELL[c], STEP[c], WHO[c] = M + 'lantern[hanging=true,waterlogged=false]', 'small', 'ground'
    return CELL, DATA, STEP, WHO, OVER, BEFORE


CELL, DATA, STEP, WHO, OVER, BEFORE = assemble(OLDER)
LIFT = LISTS.get('lift'); CABIN, SHAFTAIR = {}, set()
if LIFT:
    CABIN = {tuple(r[:3]): (LIFT['palette'][r[3]]['state'], LIFT['palette'][r[3]].get('nbt', '')) for r in LIFT['cabin']}
    (px, py, pz) = LIFT['pulley']; SHAFTAIR = {c for c in CELL if abs(c[0] - px) <= 1 and abs(c[2] - pz) <= 1 and 43 <= c[1] < py and CELL[c] == AIR}; assert set(CABIN) <= SHAFTAIR, set(CABIN) - SHAFTAIR
    SHAFT = (px - 2, 41, pz - 2, px + 2, py + 2, pz + 2)
def right(cmd): return cmd.replace('create:controlled_contraption', 'create:stationary_contraption').replace('kill @e[type=minecraft:marker,tag=usmb_lift]', 'kill @e[type=minecraft:marker,tag=usmb_lift,x=-1255,y=40,z=4926,dx=4,dy=38,dz=4]')               # the name of a cabin on its rope (read in the mod: AllEntityTypes); LIFT, 25 Dec 11:56: only the marker of THIS lift, others have markers of their own
OLD = {c: L.at(*c) for c in CELL}
WAS, RENEW, BETTER = {}, [], []                                              # WAS = {place: block of the first version}, RENEW = signs with new letters, BETTER = the lines that make this version out of the first one, wherever the old block or the old letters still are


def better():
    """from the first version to this one: only looks. Can run again and again; what the owner has changed stays"""
    short = lambda s: s.replace(',waterlogged=false', '').replace('[waterlogged=false]', ''); red = (-1243, 49, 4929); new = sorted(WAS); of = lambda w: [c for c in new if w in CELL[c]]          # red = the small red lamp over the door to the corridor
    return ['execute if block %s %s run setblock %s %s' % (b3(c), short(WAS[c]), b3(c), CELL[c]) for c in of('encased_shaft')] + [l for c in of('redstone_lamp') for l in (
        'execute if block %s %s if block %s createdeco:red_industrial_iron_lamp[lit=true] run setblock %s minecraft:redstone_lamp[lit=true]' % (b3(c), WAS[c], b3(red), b3(c)), 'execute if block %s %s run setblock %s %s' % (b3(c), WAS[c], b3(c), CELL[c]))] + [
        'execute if block %s minecraft:air run setblock %s %s%s' % (b3(c), b3(c), short(CELL[c]), DATA[c]) for c in of('_sign')] + ['execute if data block %s front_text{color:"black",has_glowing_text:0b} run data merge block %s {front_text:{color:"white",has_glowing_text:1b}}' % (b3(c), b3(c)) for c in RENEW]


b3 = lambda c: '%d %d %d' % tuple(c)
if not OLDER:
    C1, D1 = assemble(True)[:2]; assert set(C1) == set(CELL), 'the first version has other places: that needs a step of its own'
    WAS = {c: C1[c] for c in CELL if C1[c] != CELL[c]}; RENEW = sorted(c for c in CELL if C1[c] == CELL[c] and D1.get(c) != DATA.get(c)); assert set(WAS) == set(FIRST_) and all(bid(CELL[c]).endswith('_sign') for c in RENEW), RENEW; BETTER = better()
MOVING = {tuple(c) for J in LISTS.values() if not isinstance(J.get('moving', []), str) for c in J.get('moving', [])} | SHAFTAIR     # belongs to something that moves (farm arm, cabin): its places can be empty in the world
assert all(CELL.get(c, AIR) == AIR or c in SHAFTAIR or STEP[c] == 'machine' for c in MOVING), 'an arm of something else than machines?'

# ------------------------------------------------------------------------------------------------ kinds of blocks
SOIL = [M + q for q in 'stone granite diorite andesite tuff deepslate dirt coarse_dirt rooted_dirt grass_block podzol mud gravel sand red_sand clay calcite dripstone_block smooth_basalt amethyst_block budding_amethyst raw_copper_block raw_iron_block infested_stone moss_block cobblestone cobbled_deepslate'.split()]
ORE = sorted(set(L.ores) | {M + q + '_ore' for q in 'coal copper iron gold lapis redstone diamond emerald deepslate_coal deepslate_copper deepslate_iron deepslate_gold deepslate_lapis deepslate_redstone deepslate_diamond deepslate_emerald'.split()})
WILD = ['create:asurine', 'create:scoria', 'create:veridium', 'create:crimsite', 'create:ochrum', 'create:limestone', 'tfmg:lignite', 'tfmg:fireclay', 'tfmg:galena', 'tfmg:bauxite', 'tfmg:fossilstone', 'create_new_age:magnetite_block', 'mekanism:block_salt', 'cgs:guano_block']
OPEN = [M + q for q in 'air cave_air void_air water lava fire bubble_column kelp kelp_plant seagrass tall_seagrass glow_lichen cobweb short_grass vine pointed_dripstone small_amethyst_bud medium_amethyst_bud large_amethyst_bud amethyst_cluster'.split()]
# what my own machines make or move: such a block in an empty place of the plan is mine, not the owner's
SELF = ['create:crushing_wheel_controller', 'createdieselgenerators:powered_engine_shaft', 'minecraft:bamboo', 'minecraft:bamboo_sapling', 'minecraft:farmland', 'minecraft:dirt', 'minecraft:wheat', 'minecraft:potatoes', 'minecraft:soul_fire'] + [q for J in LISTS.values() for q in J.get('makes', [])]
natural = lambda s: bid(s) in NATURE
NATURE = set(SOIL + ORE + WILD + OPEN)
FULL = {M + 'stone_bricks', M + 'polished_andesite', M + 'dirt'}              # full blocks that take the place of rock at once: walls, floors and ceilings stand before anything is dug out
HOLD = ('minecraft:chest', 'minecraft:barrel', 'create:item_vault')           # what the owner may have put things into
FIRST = [M + 'lantern', M + 'sea_lantern', M + 'glowstone', M + 'soul_lantern', M + 'shroomlight', M + 'ochre_froglight']                                # light comes first
def cls(c):
    s = bid(CELL[c])
    if s == AIR: return 'dig'
    if s in FULL: return 'wall'
    if s in FIRST and (props(CELL[c]).get('hanging') != 'true' or bid(CELL.get((c[0], c[1] + 1, c[2]), AIR)) in FULL): return 'lamp'
    if s == M + 'farmland': return 'field'
    if s in (M + 'lava', M + 'water') or STEP[c] == 'liquid': return 'liquid'
    if WHO[c] == 'link' and STEP[c] == 'machine': return 'link'               # the limit switches come after the clutches and levers
    return STEP[c] if STEP[c] != 'solid' else 'plain'
ORDER = ['wall', 'dig', 'lamp', 'plain', 'loose', 'machine', 'small', 'link', 'liquid', 'field', 'plant', 'power', 'engine', 'last']
CLS = {c: cls(c) for c in CELL}; assert set(CLS.values()) <= set(ORDER), set(CLS.values()) - set(ORDER)

# ------------------------------------------------------------------------------------------------ the layer of rock right behind the walls: it has to be closed
def near(c): return [(c[0] + 1, c[1], c[2]), (c[0] - 1, c[1], c[2]), (c[0], c[1] + 1, c[2]), (c[0], c[1] - 1, c[2]), (c[0], c[1], c[2] + 1), (c[0], c[1], c[2] - 1)]
SHELL = {}
for c in CELL:
    if WHO[c] == 'link' and CLS[c] != 'liquid': continue                      # the storage line passes our own cable passage under the depot: LINK's list closes what has to be closed there; round his lava everything must be closed
    for n in near(c):
        if n not in CELL and n[1] < HALL and L.has(*n) and natural(L.at(*n)): SHELL[n] = L.at(*n)
HOLES = {c: s for c, s in SHELL.items() if bid(s) in OPEN}                    # places that are open today (caves): they are closed with stone, the undo opens them again

FALLS = {M + 'gravel', M + 'sand', M + 'red_sand', M + 'suspicious_gravel', M + 'suspicious_sand'}
LOOSE = {n: L.at(*n) for c in CELL for n in [(c[0], c[1] + 1, c[2])] if CLS[c] != 'wall' and n not in CELL and L.has(*n) and bid(L.at(*n)) in FALLS}                    # gravel right above something that is not a full block would fall in (measured: fac-g2): it becomes stone, the undo puts it back
chunk = lambda c: (c[0] >> 4, c[2] >> 4)
def ring(cs, k): return {(x + i, z + j) for x, z in cs for i in range(-k, k + 1) for j in range(-k, k + 1)}
MINE = {chunk(c) for c in CELL}; CH = sorted(ring(MINE, 1), key=lambda c: (c[1], c[0]))
def witnesses():
    """one block of the walls in every chunk that the work touches, set in the very tick in which the record begins: after a power cut that lost the record they say that the bare place is my own work"""
    by = collections.defaultdict(list)
    for c in CELL:
        if natural(OLD[c]) and not natural(CELL[c]) and CLS[c] == 'wall': by[chunk(c)].append(c)
    return [min(by[k], key=lambda c: (c[1], c[2], c[0])) for k in sorted(by)]                # (the storage line needs none: its blocks take the place of the rock at once, no bare place in between)
WIT = witnesses()

# ------------------------------------------------------------------------------------------------ LINK's line to the four white fuel towers: a part of its own. It is laid only when the tanks of the fuel pack stand
TOW, TDATA, TOLD, TANKS, TWAY, TBELOW = {}, {}, {}, [], [], {}
if not OLDER:
    J = json.loads(BYTES['towers'])
    for r in J['cells']:
        c, k = tuple(r[:3]), J['palette'][r[3]]; TOW[c] = k['state']; TOLD[c] = L.at(*c); assert bid(TOLD[c]) == bid(J['before'][r[4]]), (c, TOLD[c], J['before'][r[4]])
        if k.get('nbt'): TDATA[c] = k['nbt']
    assert not set(TOW) & (set(CELL) | set(HOLES) | set(LOOSE)); TEXT = sorted(c for c in TOW if bid(TOW[c]) == 'refinedstorage:external_storage'); TANKS = [(x, y + 1, z) for x, y, z in TEXT]; assert len(TANKS) == 4
    assert all(natural(TOLD[c]) and bid(TOLD[c]) not in OPEN for c in TOW if c not in TEXT) and all(bid(TOLD[c]) == M + 'smooth_stone' for c in TEXT)
    TWAY = sorted(TOW, key=lambda c: (-c[1], c[0] == -1187 or c[1] < 67, -c[0], c[2]))                # from the towers to the factory: the cable that joins the storage comes last
    TBELOW = {(x, y - 1, z): 1 for x, y, z in TOW if (x, y - 1, z) not in TOW and L.has(x, y - 1, z) and bid(L.at(x, y - 1, z)) == M + 'dirt'}          # earth right below a line can turn to grass (measured by FUEL under the pipe of the dock): the undo makes it earth again
    CH = sorted(set(CH) | ring({chunk(c) for c in TOW}, 1), key=lambda c: (c[1], c[0]))

# ------------------------------------------------------------------------------------------------ helpers for commands
def rows(cells):
    """{cell: anything} -> straight runs of the same thing along x: (x0, x1, y, z, thing)"""
    by = collections.defaultdict(dict); out = []
    for (x, y, z), s in cells.items(): by[y, z][x] = s
    for (y, z), r in sorted(by.items()):
        k = sorted(r); i = 0
        while i < len(k):
            j = i
            while j + 1 < len(k) and k[j + 1] == k[j] + 1 and r[k[j + 1]] == r[k[i]]: j += 1
            out.append((k[i], k[j], y, z, r[k[i]])); i = j + 1
    return out
def fill(a, b, y, z, s, only): return 'fill %d %d %d %d %d %d %s replace %s' % (a, y, z, b, y, z, s, only)
def parts(l, n): return [l[i:i + n] for i in range(0, len(l), n)]
def packed(rs, n, first=()):
    """runs -> groups of at most n cells (a run is never cut); `first` = smaller sizes of the first groups: the game is slow at the first use of a command"""
    out, k = [[]], 0
    for r in rs:
        m = r[1] - r[0] + 1
        if out[-1] and k + m > (first[len(out) - 1] if len(out) <= len(first) else n): out.append([]); k = 0
        out[-1].append(r); k += m
    return [g for g in out if g]
LONG = []
def say(t):
    full = re.sub(r'\$\(\w+\)', '-11065', '%s %s' % (P, t)); assert len(full) <= 256, (len(full), full); assert not re.search(r"['’]", t), t; LONG.append(len(full)); return 'say %s %s' % (P, t)
sc = lambda n, v: 'scoreboard players set %s %s %s' % (n, OB, v)
add = lambda n, k=1: 'scoreboard players add %s %s %d' % (n, OB, k)
fn = lambda n: 'function %s:%s' % (NS, n)
at = lambda c: ' {x:%d,y:%d,z:%d}' % tuple(c)
RUN = 'execute unless data storage factory:base {run:1b} run return fail'
WORK = 'execute unless data storage factory:base {begun:1b} run return fail'          # no step touches the land before the start is on record
YES = 'execute unless score yes factory matches 1 run return fail'
BEGUN, DONE = 'if data storage factory:base {begun:1b}', 'if data storage factory:base {done:1b}'
def sel(b, m=0): return 'x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (b[0] - m, b[1], b[2] - m, b[3] - b[0] + 2 * m, b[4] - b[1], b[5] - b[2] + 2 * m)
def tag(v): return json.dumps({'replace': False, 'values': [q if q.startswith(('minecraft:', '#')) else {'id': q, 'required': False} for q in dict.fromkeys(v)]}, indent=0) + '\n'

# what a block must still show after the build: everything but what changes by itself
FREE = {'waterlogged', 'fluid_logged', 'powered', 'lit', 'level', 'age', 'moisture', 'open', 'enabled', 'active', 'stage', 'leaves', 'distance', 'signal_fire', 'triggered', 'occupied', 'shape', 'top', 'bottom', 'north', 'south', 'east', 'west', 'up', 'down', 'casing', 'part', 'calling', 'powering', 'visible'}      # tanks find their windows, pipes and bars their neighbours by themselves
ALSO = {'create:shaft': 'createdieselgenerators:powered_engine_shaft'}       # the shaft beside a running engine turns into the engine's own shaft
def firm(s):
    p = {k: v for k, v in props(s).items() if k not in FREE}; return bid(s) + ('[%s]' % ','.join('%s=%s' % q for q in sorted(p.items())) if p else '')
EXTRA_DATA = {tuple(q[:3]): q[3] for J in LISTS.values() for q in J.get('check', [])}     # [x, y, z, data]: what a machine must have when everything stands

INFO = {}
def build():
    F, T = {}, {}
    T['block/open'] = tag(OPEN); T['block/free'] = tag(['#factory:open'] + SOIL + ORE + WILD); T['block/self'] = tag(SELF)
    E = oldland.load_json(HERE + '/../groundpack/creatures.json'); T.update({'entity_type/' + k: tag(v) for k, v in E.items()})
    place = '(x %d to %d, y %d to %d, z %d to %d)' % (BODY[0], BODY[3], BODY[1], BODY[4], BODY[2], BODY[5])
    lift = any(w == 'lift' for w in WHO.values())
    # ================================================================ the typed lines
    other = 'execute unless dimension minecraft:overworld run return run '
    busy = ['execute if data storage factory:base {run:1b} run ' + fn('alive'), 'execute if data storage factory:base {run:1b} if score alive factory matches 1 run return run ' + say('Already at work. Please wait for the next message.')]
    F['start'] = [other + say('Not started, nothing was changed: this works in the normal world only. Go there and type it again.')] + busy + [
        'data modify storage factory:base job set value "start"', 'execute %s run data modify storage factory:base job set value "again"' % DONE, fn('go'),
        'execute %s run return run %s' % (DONE, say('The factory is built. I look at every block once more; this takes some seconds.')),
        say('Started (pack @VERSION@). I load the land and look at it first; nothing is changed until I have seen everything.')]
    F['undo'] = [other + say('Nothing was changed: this works in the normal world only. Go there and type it again.')] + busy + [
        'execute unless data storage factory:base {begun:1b} run return run ' + say('I have no record of a factory, so there is nothing to take away. If it stands here all the same (a power cut can lose the record): type /function factory:start first, then this line again.'),
        'scoreboard objectives add factory dummy', 'execute store result score now factory run time query gametime',
        'execute if score ask factory matches 1.. run scoreboard players operation now factory -= ask factory',
        'execute if score ask factory matches 1.. if score now factory matches 0..1200 run return run ' + fn('undo_go'),
        'execute store result score ask factory run time query gametime',
        say('This takes the whole factory away and fills the place with the old rock. Chests, barrels and vaults that hold things and blocks that you added stay where they are, inside the rock.'),
        say('So take out first what you want to keep. Are you sure? Then type /function factory:undo again within a minute.')]
    F['undo_go'] = ['execute unless data storage factory:base {begun:1b} run return fail', 'data modify storage factory:base job set value "undo"', fn('go'), say('Taking the factory away (pack @VERSION@). Please stay out of it until I say Done.')]
    F['stop'] = ['# only for emergencies: ends a run at once and lets the land go', 'execute unless data storage factory:base {run:1b} run return run ' + say('Nothing is running.'), fn('end'), say('Stopped. /function factory:start goes on from here, /function factory:undo brings the old rock back.')]
    F['alive'] = ['# is a run going on right now, or was it cut off by a stop of the server?', 'scoreboard objectives add factory dummy', sc('alive', 0), 'execute store result score now factory run time query gametime', 'scoreboard players operation now factory -= beat factory', 'execute if score now factory matches 0..60 run ' + sc('alive', 1)]
    ZERO = 'renew mended tow tanks towfor towgap towmiss tkind fwait lwait step calm wait gone odd foreign things veh vrows looks ppl pst bad miss yes eyes test again leaks gap nat notes left dat items hold mobs'.split()
    F['go'] = ['execute unless data storage factory:base job run return fail', 'scoreboard objectives add factory dummy', 'scoreboard objectives add factory_fl dummy'] + [sc(q, 0) for q in ZERO + ['ask']] + [sc('lift', 1), 
        'execute store result score beat factory run time query gametime', 'data remove storage factory:undo new', 'data remove storage factory:base keep', 'data modify storage factory:base run set value 1b', 'schedule function factory:hold_1 1t replace']
    # ================================================================ own chunks: only those that nobody else holds are mine, and only those are let go
    HD = parts(CH, 2)                                                        # the game reads a chunk at once when it is held: eight in one tick took 542 ms right after a server start (measured, fac-w3)
    for i, q in enumerate(HD):
        F['hold_%d' % (i + 1)] = [RUN] + ['execute unless score c_%d_%d factory_fl matches 1 store success score c_%d_%d factory_fl run forceload add %d %d' % (cx, cz, cx, cz, cx * 16, cz * 16) for cx, cz in q] + [
            'schedule function factory:%s 1t replace' % ('hold_%d' % (i + 2) if i + 1 < len(HD) else 'tick')]
    F['release'] = [RUN] + ['execute if score c_%d_%d factory_fl matches 1 run forceload remove %d %d' % (cx, cz, cx * 16, cz * 16) for cx, cz in CH]
    F['loaded'] = [RUN, sc('away', 0)] + ['execute unless loaded %d %d %d run %s' % (cx * 16, 44, cz * 16, add('away')) for cx, cz in CH]
    # ================================================================ the loop
    F['tick'] = [RUN, 'schedule function factory:tick 2t replace', 'execute store result score beat factory run time query gametime',
                 'execute if score step factory matches 0 run return run ' + fn('waiting'), fn('loaded'), 'execute if score away factory matches 1.. run return run ' + fn('gone'), sc('gone', 0), add('step'),
                 '@FOLK@', 'execute if score ppl factory matches 1.. run return run ' + fn('people'),
                 'execute if data storage factory:base {job:"undo"} run return run ' + fn('steps_undo'), 'execute if data storage factory:base {job:"again"} run return run ' + fn('steps_again'), fn('steps_start')]
    F['waiting'] = [RUN, add('wait'), fn('loaded'), 'execute if score wait factory matches 1200.. run return run ' + fn('late'), 'execute if score away factory matches 1.. run return run ' + sc('calm', 0), add('calm'), '# all loaded: 2 seconds more, so that parked vehicles are there too', 'execute if score calm factory matches 20.. run ' + sc('step', 1)]
    F['late'] = [RUN, say('STOPPED, nothing was changed: the land did not load within two minutes. Please type the line again.'), fn('end')]
    F['gone'] = [RUN, '# a part of my land is not loaded any more: wait for it', add('gone'), 'execute if score gone factory matches 600.. run ' + say('STOPPED: the land does not load. Please type the line again, it goes on from here.'), 'execute if score gone factory matches 600.. run ' + fn('end')]
    F['end'] = [RUN, 'schedule clear factory:tick', fn('release')] + ['data remove storage factory:base ' + q for q in ('run', 'job', 'at', 'keep')] + ['data remove storage factory:undo new', 'scoreboard objectives remove factory_fl', 'scoreboard objectives remove factory']
    # ================================================================ people, colonists, things
    boxes = [BODY] + ([SHAFT] if lift else [])
    F['folk'] = [RUN, sc('ppl', 0)] + ['execute if entity @a[%s,gamemode=!spectator] run %s' % (sel(b), sc('ppl', 1)) for b in boxes] + [q for b in boxes for q in ('tp @e[type=#factory:folk,%s] %.1f %.1f %.1f' % ((sel(b),) + DROP), 'tp @e[type=#factory:mobs,%s] %.1f %.1f %.1f' % ((sel(b),) + DROP), 'tp @e[type=#factory:monsters,%s] %d -200 %d' % (sel(b), BODY[0] + 20, BODY[2] + 10))]
    F['people'] = [RUN, '# somebody is on the place: wait, do not count this step', 'scoreboard players remove step factory 1', add('pst'),
                   'execute if score pst factory matches 1 run ' + say('Somebody stands where I work. Please leave the factory%s. I go on as soon as nobody is there.' % (' and the place of the lift in the Great Hall (x %d to %d, z %d to %d)' % (SHAFT[0], SHAFT[3], SHAFT[2], SHAFT[5]) if lift else '')),
                   'execute if score pst factory matches 3000.. run ' + say('STOPPED: somebody stood where I work for five minutes. Please type the line again, it goes on from here.'), 'execute if score pst factory matches 3000.. run ' + fn('end')]
    # ================================================================ start: looks. Every cell that the work touches
    was = lambda c: 'create:shaft' if bid(CELL[c]) == 'create:belt' else bid(WAS[c]) if c in WAS and WAS[c] != AIR else ''          # another block of mine that may stand here: what a belt leaves behind, or the block of the version before
    odd = lambda c: fn('oddwas') + ' {x:%d,y:%d,z:%d,w:"%s"}' % (*c, was(c)) if was(c) else fn('odd') + at(c)
    look = []
    for c in sorted(CELL, key=lambda c: (c[1], c[2], c[0])):
        o, n = bid(OLD[c]), bid(CELL[c]); look.append('execute %sunless block %s %s %srun %s' % ('unless data storage factory:base {begun:1b} unless score again factory matches 1.. ' if c in SHAFTAIR else '', b3(c), o, '' if n in (o, AIR) else 'unless block %s %s ' % (b3(c), n), odd(c)))
    LK = parts(look, 1100)
    for i, q in enumerate(LK): F['look_%d' % (i + 1)] = [RUN] + q + [add('looks')]
    ALIEN = [(-1250, 70, 4931), (-1244, 70, 4931), (-1243, 70, 4929), (-1259, 70, 4933), (-1249, 70, 4943)]; assert all(not natural(L.at(*c)) for c in ALIEN)
    F['eyes'] = [RUN, '# a trial question first: blocks of the Great Hall are certainly not mine; only when they are recognised as foreign may the judge say yes (a function that did not load would see nothing)', sc('foreign', 0), sc('test', 1)] + [fn('odd') + at(c) for c in ALIEN] + [
        sc('test', 0), 'execute if score foreign factory matches 1.. run ' + sc('eyes', 1), sc('foreign', 0), sc('odd', 0), '# is work of mine here although I have no record of it?'] + ['execute unless data storage factory:base {begun:1b} if block %s %s run %s' % (b3(c), CELL[c], add('again')) for c in WIT]
    F['odd'] = [RUN, add('odd'), sc('kind', 3), '$execute positioned $(x) $(y) $(z) run ' + fn('kind'), 'execute if score kind factory matches 2 run return 0',
                '$execute if score kind factory matches 3 run return run function factory:foreign {x:$(x),y:$(y),z:$(z)}', 'execute %s run return 0' % BEGUN, 'execute if score again factory matches 1.. run return 0',
                '# natural, but not what my copy of the land says: remember it for the undo', add('nat'), '$data modify storage factory:base at set value {x:$(x),y:$(y),z:$(z),b:"minecraft:air"}', '$execute positioned $(x) $(y) $(z) run ' + fn('what'), 'data modify storage factory:undo new append from storage factory:base at']
    F['oddwas'] = [RUN, '# here another block can be mine too: the shaft that a belt left behind, or the block of an older version', '$execute %s if block $(x) $(y) $(z) $(w) run return 0' % BEGUN, '$execute if score again factory matches 1.. if block $(x) $(y) $(z) $(w) run return 0', '$' + fn('odd') + ' {x:$(x),y:$(y),z:$(z)}']
    F['kind'] = [RUN, 'execute if block ~ ~ ~ #factory:free run ' + sc('kind', 1), 'execute %s if block ~ ~ ~ #factory:self run %s' % (BEGUN, sc('kind', 2)), 'execute if score again factory matches 1.. if block ~ ~ ~ #factory:self run ' + sc('kind', 2)]
    F['what'] = [RUN] + ['execute if block ~ ~ ~ %s run return run data modify storage factory:base at.b set value "%s"' % (q, q) for q in ['minecraft:air', 'minecraft:cave_air', 'minecraft:water[level=0]', 'minecraft:lava[level=0]'] + SOIL + ORE + WILD if q != 'cgs:guano_block']
    F['foreign'] = [RUN, add('foreign'), 'execute if score test factory matches 1 run return 0', '$execute if score foreign factory matches ..6 run ' + say('Something that is not from me stands at $(x) $(y) $(z).')]
    # the rock right behind the walls
    leak = ['execute if block %s #factory:open run %s' % (b3(c), fn('leak') + at(c)) for c in sorted(SHELL, key=lambda c: (c[1], c[2], c[0])) if c not in HOLES]; LE = parts(leak, 1400)
    for i, q in enumerate(LE): F['rock_%d' % (i + 1)] = [RUN] + q + [add('looks')]
    F['leak'] = [RUN, add('leaks'), 'execute %s run return 0' % BEGUN, 'execute if score again factory matches 1.. run return 0', '$data modify storage factory:base at set value {x:$(x),y:$(y),z:$(z),b:"minecraft:air"}', '$execute positioned $(x) $(y) $(z) run ' + fn('what'), 'data modify storage factory:undo new append from storage factory:base at']
    F['seal'] = [RUN, WORK, '# holes in the rock right behind the walls are closed with stone: those that I know (caves) and those that are new (somebody dug, water, lava)'] + [fill(a, b, y, z, M + 'stone', '#factory:open') for a, b, y, z, s in rows({c: 1 for c in HOLES})] + ['fill %d %d %d %d %d %d minecraft:stone replace %s' % (a, y, z, b, y, z, bid(s)) for a, b, y, z, s in rows(LOOSE)] + [
        'execute if score leaks factory matches 0 run return 0', 'execute store result storage factory:base at.n int 1 run scoreboard players get leaks factory', fn('seal2') + ' with storage factory:base at'] + [fill(a, b, y, z, M + 'stone', '#factory:open') for a, b, y, z, s in rows({c: 1 for c in SHELL if c not in HOLES})]
    F['seal2'] = [RUN, '$' + say('The rock behind the walls has new holes in $(n) places. I close them with stone.')]
    # vehicles over the place of the lift: the exact question "has a vehicle a block here?" for every place of the shaft and one block round it
    V = sorted({(x + .5, y + .5, z + .5) for (cx, cy, cz) in CELL if cy > HALL and WHO[cx, cy, cz] == 'lift' for x in (cx - 1, cx, cx + 1) for z in (cz - 1, cz, cz + 1) for y in (cy,)}); VP = parts(V, 620)
    for i, q in enumerate(VP): F['veh_%d' % (i + 1)] = [RUN] + ['execute positioned %.1f %.1f %.1f in_sub_level @e[distance=..150] unless block ~ ~ ~ minecraft:air run %s' % (*c, add('veh')) for c in q] + [add('vrows')]
    F['things'] = [RUN, sc('things', 0)] + ['execute as @e[type=#factory:keep,%s] run %s' % (sel(b), fn('thing')) for b in boxes]
    F['thing'] = [RUN, 'execute %s if entity @s[type=#factory:moves] run return 0' % BEGUN, 'execute if score again factory matches 1.. if entity @s[type=#factory:moves] run return 0', add('things'), 'execute if score things factory matches ..5 run ' + say('Here stands something of yours: @s.')]
    # the one gate: only when everything was looked at and nothing is in the way
    stop = lambda t: [RUN, 'execute unless data storage factory:base {begun:1b} run ' + say('STOPPED, nothing was changed: ' + t), 'execute %s run %s' % (BEGUN, say('STOPPED: ' + t)), fn('end')]
    F['judge'] = [RUN, 'execute if score veh factory matches 1.. run return run ' + fn('no_vehicle'), 'execute unless data storage factory:base {begun:1b} if score foreign factory matches 1.. run return run ' + fn('no_foreign'), 'execute if score things factory matches 1.. run return run ' + fn('no_things'),
                  'execute unless score looks factory matches %d run return run %s' % (len(LK) + len(LE), fn('no_look')), 'execute unless score vrows factory matches %d run return run %s' % (len(VP), fn('no_look')), 'execute unless score eyes factory matches 1 run return run ' + fn('no_look'), sc('yes', 1)]
    F['no_vehicle'] = stop('a vehicle stands on the place of the lift in the Great Hall (x %d to %d, z %d to %d). Drive it away, then type the line again.' % (SHAFT[0], SHAFT[3], SHAFT[2], SHAFT[5]))
    F['no_foreign'] = stop('something that is not from me is where the factory or its lines are (see the lines above). Take it away, then type the line again.')
    F['no_things'] = stop('something stands where I work (see the lines above). Take it away, then type the line again.')
    F['no_look'] = stop('I could not look at everything. Send this line to Claude.')
    F['begin'] = [RUN, YES, 'execute if data storage factory:base {begun:1b} run return run ' + say('I go on with the work that was cut off.'), 'data modify storage factory:base begun set value 1b', 'data modify storage factory:base pack set value "@VERSION@"', 'data modify storage factory:undo odd set value []', 'execute if data storage factory:undo new run data modify storage factory:undo odd set from storage factory:undo new', 'data remove storage factory:undo new',
                  'execute if score again factory matches 1.. run return run ' + say('I find work of mine from before, but no record of it (was there a power cut?). I go on with it.'), say('The place is free: only rock. Now I build the walls, then I dig out the halls behind them. This takes about a minute. If the server stops meanwhile, type the line again: it goes on.'), '# one block of mine in every chunk before anything else changes there'] + ['execute if block %s #factory:free run setblock %s %s' % (b3(c), b3(c), CELL[c]) for c in WIT]
    # work that was cut off: a power cut can bring back an engine without its lever, so that the farm arm turns. Before anything is set: engines and bearings stand still, what they moved goes; all of it is set anew later
    ENG = [c for c in sorted(CELL) if CLS[c] == 'engine']; BEAR = [c for c in sorted(CELL) if re.search(r'_bearing$|:rope_pulley$|_piston$|:gantry_carriage$', bid(CELL[c]))]
    BELT = {c for c in CELL if bid(CELL[c]) == 'create:belt'}; ends = ['execute if block %s create:shaft run setblock %s minecraft:air' % (b3(c), b3(c)) for c in sorted(BELT)]          # one block of a belt goes = the whole belt goes and leaves its shafts at the ends (measured: fac-g3, fac-v3)
    calm_down = ['kill @e[type=#factory:moves,%s]' % sel(BODY)] + ['execute if block %s %s run setblock %s minecraft:air' % (b3(c), bid(CELL[c]), b3(c)) for c in BEAR + ENG]
    ARM = {c for c in MOVING if WHO[c] == 'factory'}; T['block/arm'] = tag(sorted({bid(CELL[c]) for c in ARM} - set(HOLD)))
    broom = 'fill %d %d %d %d %d %d minecraft:air replace #factory:arm' % (BODY[3] - 23, BEAR[0][1] + 1, BODY[2] + 1, BODY[3] - 1, BEAR[0][1] + 2, BODY[5] - 1)          # blocks of the arm in any position: where it can stand, two layers high
    F['quiet'] = [RUN, WORK] + calm_down + [broom] + ends
    prog = ['eyes'] + ['look_%d' % (i + 1) for i in range(len(LK))] + ['rock_%d' % (i + 1) for i in range(len(LE))] + ['veh_%d' % (i + 1) for i in range(len(VP))] + ['things', 'judge', 'begin', 'quiet', 'seal']
    # ================================================================ start: the work
    group = collections.defaultdict(dict)
    for c in CELL: group[CLS[c]][c] = CELL[c]
    def steps(name, lines):
        for i, q in enumerate(lines): F['%s_%d' % (name, i + 1)] = [RUN, WORK] + q
        return ['%s_%d' % (name, i + 1) for i in range(len(lines))]
    # 1. walls, floors, ceilings: in place of the rock, before anything is open. 2. the halls behind them, from above
    prog += steps('wall', [[fill(a, b, y, z, s, '#factory:free') for a, b, y, z, s in g] for g in packed(sorted(rows(group['wall']), key=lambda r: (r[2], r[3], r[0])), 420, (60, 120, 240))])
    floor = {c: 1 for c in CELL if not natural(OLD[c])}
    dug = {c: 1 for c in CELL if CLS[c] != 'wall' and WHO[c] != 'link'}; soft = {c: 1 for c in dug if natural(OLD[c])}
    prog += steps('dig', [[fill(a, b, y, z, AIR, '#factory:free') for a, b, y, z, s in g] for g in packed(sorted(rows(soft), key=lambda r: (-r[2], r[3], r[0])), 420, (60, 120, 240))])
    INFO['floor of the hall'] = len(floor)
    def swap(c): return 'execute if block %s %s run setblock %s %s%s' % (b3(c), bid(OLD[c]), b3(c), CELL[c], DATA.get(c, ''))       # a block of the base (floor of the hall) gives way to the new one, and only that very block
    late = [c for c in floor if CLS[c] == 'dig']; early = {k: [c for c in floor if CLS[c] == k and bid(OLD[c]) != bid(CELL[c])] for k in ORDER if k != 'dig'}
    if early['wall']: prog += steps('floor', [[swap(c) for c in sorted(early['wall'], key=lambda c: (c[1], c[2], c[0]))]])
    # 3. light, 4. everything else, one kind a step: the game needs long for the first machine of a kind
    def putter(c): return 'execute ' + ('unless entity @e[type=create:stationary_contraption,%s] ' % sel(BODY) if c in ARM else '') + 'if block %s #factory:%s run setblock %s %s%s' % (b3(c), 'free' if WHO[c] == 'link' else 'open', b3(c), CELL[c], DATA.get(c, ''))
    reach = lambda c: int(props(CELL[c]).get('distance', 0)) if bid(CELL[c]).endswith('scaffolding') else 0          # scaffolding holds on to its neighbour: the pieces next to a post come first, in the undo they go last
    again = []
    for k in ORDER[2:]:
        g = group.get(k)
        if not g: continue
        plain = {c: s for c, s in g.items() if c not in DATA and WHO[c] != 'link' and s.startswith('minecraft:') and '[' not in s and bid(s) not in HOLD and k in ('plain', 'lamp', 'loose', 'field')}
        rest = [c for c in g if c not in plain]; kinds = collections.defaultdict(list); lines = []
        for r in packed(sorted(rows(plain), key=lambda r: (r[4], r[2], r[3], r[0])), 260): lines.append([fill(a, b, y, z, s, '#factory:open') for a, b, y, z, s in r])
        for c in rest: kinds[bid(CELL[c])].append(c)
        for b in sorted(kinds, key=lambda b: (b.startswith('minecraft:'), b)):
            l = sorted(kinds[b], key=lambda c: (c[1], reach(c), c[2], c[0])); h = (8, 24, 45) if k == 'link' else ()          # the first cables of a kind cost the game most (measured: 32 Mekanism cables at once = one tick of 320 ms)
            for n in h: l, q = l[n:], l[:n]; q and lines.append([putter(c) for c in q])
            for q in parts(l, 90): lines.append([putter(c) for c in q])
        if early[k]: lines.append([swap(c) for c in sorted(early[k], key=lambda c: (c[1], c[2], c[0]))])
        s = steps(k, lines); prog += s; again += s
        if k in ('lamp', 'liquid', 'machine', 'plant'): prog += ['rest'] * 5; again += ['rest'] * 2
    F['rest'] = [RUN]
    if late: prog += steps('open', [['# the floor of the hall inside the shaft opens only now: doors and walls stand, nobody can fall in'] + [swap(c) for c in sorted(late, key=lambda c: (-c[1], c[2], c[0]))]])
    if BETTER:
        F['better'] = [RUN, WORK, '# from the version before to this one (made by MACHINE): only where the old block or the old letters still are'] + BETTER; prog.append('better')
        F['better0'] = [RUN] + ['execute if block %s %s run %s' % (b3(c), firm(WAS[c]), sc('renew', 1)) for c in sorted(WAS) if WAS[c] != AIR] + ['execute if data block %s front_text{color:"black",has_glowing_text:0b} run %s' % (b3(c), sc('renew', 1)) for c in RENEW] + [
            'execute if score renew factory matches 1 run ' + say('This pack is newer than your factory. I give it the better look now: bright letters on the signs, two more lamps, a closed ceiling in the kitchen. What you have changed yourself stays.')]
    if LIFT:
        ok = 'execute unless data storage factory:base {cabin:1b} run return fail'
        cond = [right(q) for q in LIFT['check']['each_must_be_true'] if 'powering=' not in q and 'open=' not in q]; cnt = [(right(q['command']), q['is']) for q in LIFT['check'].get('count_must_be', [])]
        mark = 'execute unless entity @e[type=minecraft:marker,tag=%s,' + sel((SHAFT[0], 40, SHAFT[2], SHAFT[3], SHAFT[4] + 1, SHAFT[5])) + '] run ' + sc('lift', 0)
        F['lift/look'] = ['# does the cabin hang on its rope? (at which floor it stands does not matter: somebody may be riding)', sc('lift', 1), mark % 'usmb_lift'] + [q.replace('execute if ', 'execute unless ', 1) + ' run ' + sc('lift', 0) for q in cond] + [l for q, n in cnt for l in ('execute store result score cabins factory run ' + q, 'execute unless score cabins factory matches %d run %s' % (n, sc('lift', 0)))]
        F['lift/clear'] = [ok] + [right(q) for q in LIFT['repair']['commands']]
        F['lift/cabin'] = [ok] + ['setblock %s %s%s' % (b3(c), *CABIN[c]) for c in (tuple(r[:3]) for r in LIFT['cabin'])]
        F['lift/hang'] = [ok] + [right(q['command']) for q in LIFT['entities']] + ['data remove storage factory:base cabin']
        F['lift/again'] = ['# typed by the server script when a power cut has eaten the cabin', 'execute unless data storage factory:base {done:1b} run return fail', 'execute if data storage factory:base {run:1b} run return fail', 'data modify storage factory:base cabin set value 1b', fn('lift/clear'), 'schedule function factory:lift/two 2t replace']
        F['lift/two'] = [ok, fn('lift/cabin'), 'schedule function factory:lift/hang 2t replace']
        there = 'execute if score lift factory matches 1 run return 0'
        F['lift1'] = [RUN, WORK, sc('lwait', 0), fn('lift/look'), '# last time the cabin hung there but did not finish its first ride: it is set anew', 'execute if data storage factory:base {relift:1b} run ' + sc('lift', 0), 'data remove storage factory:base relift', there, 'data modify storage factory:base cabin set value 1b', fn('lift/clear')]; F['lift2'] = [RUN, WORK, there, fn('lift/cabin')]; F['lift3'] = [RUN, WORK, there, fn('lift/hang')]
        F['lift4'] = [RUN, '# the server script hangs the cabin on the rope and lets it ride once past all stops (before that its door does not open); then the marker gets the second tag. Wait for it, 75 seconds at most', add('lwait'), fn('lift/look'), mark % 'usmb_lift_ok',
                      'execute if score lwait factory matches 30 if score lift factory matches 0 if entity @e[type=create:stationary_contraption,%s] run ' % sel(SHAFT) + say('The lift makes its first ride past all three stops, all by itself. This takes about half a minute.'), 'execute if score lift factory matches 0 if score lwait factory matches ..750 run scoreboard players remove step factory 1']
        up = ['lift1', 'lift2', 'lift3', 'rest', 'lift4']; prog += up; again += up
    F['no_lift'] = [RUN, 'data modify storage factory:base relift set value 1b', say('PROBLEM: the lift does not hang on its rope. The file oil_start.js on the server is missing or older than this pack, or the start was too slow. Type /function factory:start again. If this line comes a second time, tell Claude.')]
    # ================================================================ start: look at everything again
    def ask(c):
        s = CELL[c]; n = '%s:%s' % ('', '')
        if CLS[c] == 'dig': return 'execute unless block %s #factory:void unless block %s #factory:self run %s' % (b3(c), b3(c), fn('miss') + at(c))
        if CLS[c] in ('plant', 'field'): return 'execute if block %s #factory:void run %s' % (b3(c), fn('miss') + at(c))
        return 'execute unless block %s %s %srun %s' % (b3(c), firm(s), 'unless block %s %s ' % (b3(c), ALSO[bid(s)]) if bid(s) in ALSO else '', fn('miss') + at(c))
    T['block/void'] = tag(['minecraft:air', 'minecraft:cave_air', 'minecraft:void_air', 'minecraft:water', 'minecraft:lava'])
    CK = parts([ask(c) for c in sorted(CELL, key=lambda c: (c[1], c[2], c[0])) if c not in MOVING], 1100)
    for i, q in enumerate(CK): F['chk_%d' % (i + 1)] = [RUN] + q + [add('looks')]
    F['count'] = [RUN, sc('miss', 0), sc('looks', 0), sc('dat', 0)]
    F['miss'] = [RUN, add('miss'), '$execute if score miss factory matches ..5 run ' + say('This place is not as planned: $(x) $(y) $(z).')]
    WANT = {c: v for c, v in EXTRA_DATA.items() if c in CELL}
    F['data'] = [RUN] + ['execute if block %s %s unless data block %s %s run %s' % (b3(c), bid(CELL[c]), b3(c), WANT[c], fn('nodata') + at(c)) for c in sorted(WANT)]
    F['nodata'] = [RUN, add('dat'), '$execute if score dat factory matches ..3 run ' + say('The machine at $(x) $(y) $(z) has not the settings that I gave it.')]
    prog += ['rest'] * 5 + ['count'] + ['chk_%d' % (i + 1) for i in range(len(CK))] + ['data', 'fin']
    lev = [(tuple(l['at']), l['state']) for l in LISTS['factory']['start_on']]; lev.sort(key=lambda q: q[0] == tuple(next(l['at'] for l in LISTS['factory']['levers'] if l['starts'].startswith('farm arm')))); assert len(lev) == 4, lev          # MACHINE's list `start_on`; the farm arm last
    FI = [c for c in CELL if CLS[c] in ('plant', 'field')]; field = tuple(min(c[i] for c in FI) for i in range(3)) + (max(c[0] for c in FI), max(c[1] for c in FI) + 3, max(c[2] for c in FI)); lev_arm = next(tuple(l['at']) for l in LISTS['factory']['levers'] if l['starts'].startswith('farm arm'))
    for i, (c, s) in enumerate(lev):                                         # wish of the lead: the farm and the fuel line run from the first minute. Only at the end of the first build, never again
        assert 'face=floor' in s and bid(CELL[c[0], c[1] - 1, c[2]]) == 'create:clutch' and 'powered=false' in s and CELL[c] == s.replace('powered=false', 'powered=true'), (c, s, CELL[c])           # the lever sits right on its clutch, so the clutch is told
        F['on_%d' % (i + 1)] = [RUN, WORK] + (['execute if entity @a[%s,gamemode=!spectator] if score fwait factory matches ..1500 run return run %s' % (sel(field), fn('infield')), 'execute if entity @a[%s,gamemode=!spectator] run return 0' % sel(field)] if c == lev_arm else []) + [
            'execute if block %s minecraft:lever[powered=true] run setblock %s %s' % (b3(c), b3(c), s)]
    F['infield'] = [RUN, '# the arm of the farm has saws: it never starts while somebody stands in the field', 'scoreboard players remove step factory 1', add('fwait'), 'execute if score fwait factory matches 1 run ' + say('Somebody stands in the field of the farm. Please leave it: the arm with the saws starts as soon as nobody is there.')]
    prog += [q for i in range(len(lev)) for q in ('on_%d' % (i + 1), 'rest', 'rest')]
    TOWP = []
    if TOW:
        new = {c: firm(TOW[c]) for c in TOW}; one = 'execute unless score tow factory matches 1 run return 0'
        F['tow0'] = [RUN, '# the line to the four white fuel towers: is it there, and do the tanks of the fuel pack stand?'] + ['execute if block %s create:fluid_tank run %s' % (b3(c), add('tanks')) for c in TANKS] + ['execute unless block %s %s run %s' % (b3(c), new[c], add('towgap')) for c in TWAY]
        F['tow_look'] = [RUN, 'execute unless score tanks factory matches 4 run return 0', 'execute if score towgap factory matches 0 run return 0'] + ['execute unless block %s %s unless block %s %s run %s' % (b3(c), new[c], b3(c), bid(TOLD[c]), fn('towodd') + at(c)) for c in TWAY]
        F['towodd'] = [RUN, sc('tkind', 0), '$execute if block $(x) $(y) $(z) #factory:free run ' + sc('tkind', 1), 'execute if score tkind factory matches 0 run ' + add('towfor'), '$execute if score tkind factory matches 0 if score towfor factory matches ..5 run ' + say('Something that is not from me lies in the way of the line to the white fuel towers: $(x) $(y) $(z).'), 'execute if score tkind factory matches 0 run return 0',
                       'execute if data storage factory:base {towers:1b} run return 0', '# natural, but not what my copy of the land says: remember it for the undo', '$data modify storage factory:base at set value {x:$(x),y:$(y),z:$(z),b:"minecraft:air"}', '$execute positioned $(x) $(y) $(z) run ' + fn('what'), 'data modify storage factory:undo townew append from storage factory:base at']
        F['tow_judge'] = [RUN, WORK, 'execute if score towgap factory matches 0 run return 0', 'execute unless score tanks factory matches 4 run return run ' + fn('tow_wait'), 'execute if score towfor factory matches 1.. run return run ' + fn('tow_no'), sc('tow', 1),
                          'execute unless data storage factory:base {towers:1b} run data remove storage factory:undo tow', 'execute unless data storage factory:base {towers:1b} if data storage factory:undo townew run data modify storage factory:undo tow set from storage factory:undo townew', 'data remove storage factory:undo townew', 'data modify storage factory:base towers set value 1b']
        F['tow_wait'] = [RUN, sc('tow', 2), say('The line to the four white fuel towers is not laid yet: their tanks are not there. Type /function fuel:start at the towers and wait for its Done. Then type /function factory:start once more, and I lay the line.')]
        F['tow_no'] = [RUN, sc('tow', 3), say('The line to the white fuel towers is not laid: something that is not from me lies in its way (see the lines above). Take it away, then type /function factory:start again. Everything else is in order.')]
        lay = lambda c: ['execute if block %s %s run setblock %s %s%s' % (b3(c), q, b3(c), TOW[c], TDATA.get(c, '')) for q in (['minecraft:smooth_stone'] if c in TEXT else []) + ['#factory:free']]
        l, h = list(TWAY), []
        for n in (8, 24, 45, 60, 62): h.append(l[:n]); l = l[n:]
        assert not l and all(h); TL = ['tow_lay_%d' % (i + 1) for i in range(len(h))]
        for q, cs in zip(TL, h): F[q] = [RUN, WORK, one] + [x for c in cs for x in lay(c)]
        F['tow_chk'] = [RUN, one] + ['execute unless block %s %s run %s' % (b3(c), new[c], add('towmiss')) for c in TWAY] + ['execute if block %s %s unless data block %s %s run %s' % (b3(c), bid(TOW[c]), b3(c), TDATA[c], add('towmiss')) for c in TEXT]
        F['tow_fin'] = [RUN, one, 'execute if score towmiss factory matches 0 run ' + say('The line to the four white fuel towers is laid: their diesel and gasoline are in your storage network now. You can take fuel out there, nothing can be put in.'),
                        'execute if score towmiss factory matches 1.. run ' + say('PROBLEM: the line to the white fuel towers is not complete. Type /function factory:start again. If this line comes a second time, send it to Claude.')]
        TOWP = ['tow0', 'tow_look', 'tow_judge'] + TL + ['rest'] * 3 + ['tow_chk', 'tow_fin']
    prog += TOWP + ['bye']
    F['bye'] = [RUN, 'data modify storage factory:base done set value 1b', 'execute if score fwait factory matches ..1500 run ' + say('The farm and the fuel line are running already. The eight bays are switched off: switch on the ones you want, one lever each.'), 'execute if score fwait factory matches 1501.. run ' + say('The fuel line is running already. The farm is switched off, because somebody stands in the field: its lever is at %d %d %d. The eight bays are switched off too, one lever each.' % lev_arm), say('To look at it: /function factory:look. To take it away again: /function factory:undo.'), say('Now type /save-all flush and wait for "Saved the game".'), fn('end')]
    F['fin'] = [RUN, 'execute unless score looks factory matches %d run return run %s' % (len(CK), fn('no_look')), 'execute if score miss factory matches 1.. run ' + fn('problem'), 'execute if score dat factory matches 1.. run ' + fn('no_data'), 'execute if score lift factory matches 0 run ' + fn('no_lift'), 'execute if score miss factory matches 0 if score dat factory matches 0 if score lift factory matches 1 run return run ' + fn('good'), fn('end')]
    F['problem'] = [RUN, 'execute store result storage factory:base at.n int 1 run scoreboard players get miss factory', fn('problem2') + ' with storage factory:base at']
    F['problem2'] = [RUN, '$' + say('PROBLEM: $(n) places are not as planned. Type /function factory:start again. If this line comes a second time, send it to Claude.')]
    F['no_data'] = [RUN, 'execute store result storage factory:base at.n int 1 run scoreboard players get dat factory', fn('no_data2') + ' with storage factory:base at']
    F['no_data2'] = [RUN, '$' + say('PROBLEM: machines that have not got their settings: $(n). Type /function factory:start again. If this line comes a second time, send it to Claude.')]
    F['good'] = [RUN, '# (the record says finished only after the four levers, in `bye`)', say('Done. The factory stands under the Great Hall and the camp. Self-check passed: all %d places are as planned.' % len(CELL))]
    # ================================================================ typed again on the finished factory: what is missing comes back, what you changed stays
    calm = [c for c in CELL if CLS[c] not in ('dig', 'plant', 'field') and c not in MOVING]
    GP = parts(['execute if block %s #factory:open run %s' % (b3(c), fn('hole') + at(c)) for c in sorted(calm, key=lambda c: (c[1], c[2], c[0])) if CLS[c] != 'liquid'] + ['execute if block %s create:shaft run %s' % (b3(c), fn('hole') + at(c)) for c in sorted(BELT)] + ['execute unless block %s %s if block %s #factory:void run %s' % (b3(c), bid(CELL[c]), b3(c), fn('hole') + at(c)) for c in sorted(calm) if CLS[c] == 'liquid'], 1300)
    for i, q in enumerate(GP): F['gap_%d' % (i + 1)] = [RUN] + q
    F['hole'] = [RUN, add('gap'), '$execute if score gap factory matches ..5 if score yes factory matches 0 run ' + say('A block of the factory is missing at $(x) $(y) $(z).')]
    # the record can be saved while a part of the land is not (power cut): twelve places in every chunk that all hold the very block of the old land = this chunk was never saved. Then the factory is not finished
    by = collections.defaultdict(list)
    for c in CELL:
        if natural(OLD[c]) and bid(OLD[c]) not in OPEN and bid(OLD[c]) != bid(CELL[c]) and c not in SHAFTAIR: by[chunk(c)].append(c)
    F['lost'] = [RUN, sc('lost', 0)]
    for k in sorted(by):
        q = sorted(by[k], key=lambda c: (hashlib.md5(('%d %d %d' % c).encode()).hexdigest())); kinds = {}
        for c in q: kinds.setdefault(bid(OLD[c]), c)                         # as many kinds of rock and ore as there are, then others
        q = list(dict.fromkeys(list(kinds.values()) + q))[:12]; F['lost'] += [sc('same', 0)] + ['execute if block %s %s run %s' % (b3(c), bid(OLD[c]), add('same')) for c in q] + ['execute if score same factory matches %d run %s' % (len(q), add('lost'))]
    F['lost'] += ['execute if score lost factory matches 0 run return 0', 'data remove storage factory:base done', 'data modify storage factory:base job set value "start"', sc('step', 1), say('A part of the factory is not there: it was never saved (was there a power cut?). I go on with the work.')]
    if LIFT: F['lift0'] = [RUN, fn('lift/look'), 'execute if score lift factory matches 0 run ' + say('The cabin of the lift is not in its place. I set it anew.')]
    # the arm of the farm is one moving entity as soon as its lever is on. A power cut can save the empty places and lose the entity: then there is neither arm nor blocks. The block right above the bearing tells (it stays there in every position)
    F['ends'] = [RUN, WORK, YES] + ends
    TOP = tuple(BEAR[0][i] + (0, 1, 0)[i] for i in range(3)); assert len(BEAR) == 1 and TOP in ARM, BEAR
    turning = '@e[type=create:stationary_contraption,%s]' % sel(BODY)
    F['arm0'] = [RUN, 'execute if block %s %s unless entity %s if block %s #factory:open run %s' % (b3(BEAR[0]), bid(CELL[BEAR[0]]), turning, b3(TOP), fn('hole') + at(TOP))]
    F['arm'] = [RUN, WORK, YES, 'execute if block %s %s if entity %s run return 0' % (b3(BEAR[0]), bid(CELL[BEAR[0]]), turning), 'execute if block %s %s unless block %s #factory:open run return 0' % (b3(BEAR[0]), bid(CELL[BEAR[0]]), b3(TOP)),
                '# the arm is lost or its bearing was taken out: what is left of it goes, the steps after this one set it anew (never while somebody stands in the field)', 'execute if entity @a[%s,gamemode=!spectator] if score fwait factory matches ..1500 run return run %s' % (sel(field), fn('infield')), 'execute if entity @a[%s,gamemode=!spectator] run return 0' % sel(field)] + calm_down + [broom]
    F['holes'] = [RUN, 'execute if score gap factory matches 0 if score lift factory matches 1 run return run ' + fn('whole'), 'execute if score gap factory matches 0 run return run ' + sc('yes', 1), 'execute store result storage factory:base at.n int 1 run scoreboard players get gap factory', fn('holes2') + ' with storage factory:base at', sc('yes', 1), sc('gap', 0)]
    F['holes2'] = [RUN, '$' + say('Blocks of the factory that are missing: $(n). I put them back now. Everything else stays as it is, also what you have changed.')]
    F['whole'] = [RUN, '# nothing is missing: straight on to the last part', '@JUMP@']
    MD = steps('mend', [[fill(a, b, y, z, s, '#factory:open') for a, b, y, z, s in g] for g in packed(sorted(rows(group['wall']), key=lambda r: (r[2], r[3], r[0])), 1500)])
    F['healed'] = [RUN, 'execute if score lift factory matches 0 run return run ' + fn('unhealed'), 'execute if score gap factory matches 1.. run return run ' + fn('sick'), sc('mended', 1)]
    F['sick'] = [RUN, say('PROBLEM: some blocks do not stay in their places. Type /function factory:start again. If this line comes a second time, send it to Claude.'), fn('end')]
    F['close'] = [RUN, 'data modify storage factory:base pack set value "@VERSION@"', 'execute if score towmiss factory matches 1.. run return run ' + fn('end'), 'execute if score mended factory matches 1 run ' + say('Done. The factory is whole again.'), 'execute if score mended factory matches 0 if score renew factory matches 1 run ' + say('Done. The factory is up to date.'), 'execute if score mended factory matches 0 if score renew factory matches 0 if score tow factory matches 1 run ' + say('Done. The factory is up to date.'),
                  'execute if score mended factory matches 0 if score renew factory matches 0 if score tow factory matches 0 run ' + say('All is there. Nothing to do.'), 'execute if score mended factory matches 0 if score renew factory matches 0 if score tow factory matches 2.. run ' + say('Everything else is there. Nothing to do.'), 'execute if score mended factory matches 1 run ' + sc('renew', 1), 'execute if score tow factory matches 1 run ' + sc('renew', 1), 'execute if score renew factory matches 1 run ' + say('Now type /save-all flush and wait for "Saved the game".'), fn('end')]
    F['unhealed'] = [RUN, fn('no_lift'), fn('end')]
    pa = ['rest', 'lost'] + (['better0', 'better'] if BETTER else []) + ['gap_%d' % (i + 1) for i in range(len(GP))] + (['lift0'] if LIFT else []) + ['arm0', 'holes', 'arm', 'ends'] + MD + [s for s in again if not s.startswith(('plant', 'field'))] + ['rest'] * 5 + ['gap_%d' % (i + 1) for i in range(len(GP))] + ['arm0', 'healed'] + TOWP + ['close']
    F['whole'][-1] = 'scoreboard players set step factory %d' % (pa.index(TOWP[0] if TOWP else 'close') + 1)          # the next step is the first of the last part (the loop counts one on; step 2 is the first of the list)
    # ================================================================ undo
    ul = []
    for c in sorted(CELL, key=lambda c: (c[1], c[2], c[0])):
        if c in SHAFTAIR: continue
        n = bid(CELL[c]); ul.append('execute %sunless block %s #factory:free unless block %s #factory:self %srun %s' % ('' if n == AIR else 'unless block %s %s ' % (b3(c), n), b3(c), b3(c), 'unless block %s %s ' % (b3(c), was(c)) if was(c) else '', fn('uodd') + at(c)))
    for c in TWAY: ul.append('execute if data storage factory:base {towers:1b} unless block %s %s unless block %s %s unless block %s #factory:free run %s' % (b3(c), bid(TOW[c]), b3(c), bid(TOLD[c]), b3(c), fn('uodd') + at(c)))
    UL = parts(ul, 1100); pu = ['ueyes']
    F['ueyes'] = [RUN, sc('foreign', 0), sc('test', 1)] + [fn('uodd') + at(c) for c in ALIEN] + [sc('test', 0), 'execute if score foreign factory matches 1.. run ' + sc('eyes', 1), sc('foreign', 0)]
    for i, q in enumerate(UL): F['ulook_%d' % (i + 1)] = [RUN] + q + [add('looks')]; pu.append('ulook_%d' % (i + 1))
    F['uodd'] = [RUN, '$execute if block $(x) $(y) $(z) #factory:free run return 0', add('foreign'), 'execute if score test factory matches 1 run return 0', '$execute if score foreign factory matches ..6 run ' + say('This block is yours, I leave it where it is: $(x) $(y) $(z).')]
    HB = sorted(c for c in CELL if bid(CELL[c]) in HOLD); key = {c: 'k%d' % i for i, c in enumerate(HB)}
    F['uhold'] = [RUN, sc('hold', 0)] + ['execute if data block %s %s run %s' % (b3(c), 'Inventory.Items[0]' if bid(CELL[c]) == 'create:item_vault' else 'Items[0]', 'function factory:ukeep {x:%d,y:%d,z:%d,k:"%s"}' % (*c, key[c])) for c in HB]
    F['ukeep'] = [RUN, add('hold'), '$data modify storage factory:base keep.$(k) set value 1b', '$execute if score hold factory matches ..12 run ' + say('This one holds things, I leave it where it is: $(x) $(y) $(z).')]
    pu += ['uhold'] + ['veh_%d' % (i + 1) for i in range(len(VP))] + ['things', 'ujudge']
    F['ujudge'] = [RUN, 'execute if score veh factory matches 1.. run return run ' + fn('no_vehicle'), 'execute if score things factory matches 1.. run return run ' + fn('no_things'), 'execute unless score looks factory matches %d run return run %s' % (len(UL), fn('no_look')),
                   'execute unless score vrows factory matches %d run return run %s' % (len(VP), fn('no_look')), 'execute unless score eyes factory matches 1 run return run ' + fn('no_look'), sc('yes', 1), 'data remove storage factory:base done']
    def usteps(name, lines):
        for i, q in enumerate(lines): F['%s_%d' % (name, i + 1)] = [RUN, WORK, YES] + q
        return ['%s_%d' % (name, i + 1) for i in range(len(lines))]
    # first what drives and what moves, then small things, machines, the rest; everything only when it is still mine
    allb = (min(BODY[0], SHAFT[0]) if lift else BODY[0], BODY[1], BODY[2], BODY[3], SHAFT[4] if lift else BODY[4], BODY[5])
    un = lambda c: ([] if c not in WAS or WAS[c] == AIR else ['execute if block %s %s run setblock %s minecraft:air' % (b3(c), bid(WAS[c]), b3(c))]) + ['execute %sif block %s %s run setblock %s %s' % ('unless data storage factory:base keep.%s ' % key[c] if c in key else '', b3(c), bid(CELL[c]) if bid(CELL[c]) not in ALSO else '#factory:shaft', b3(c), OLD[c] if WHO[c] == 'link' else AIR)]          # the storage line turns into rock again at once; where the version before had another block of mine, that one goes too
    T['block/shaft'] = tag([q for v in ALSO.items() for q in v])
    take = [c for c in CELL if CLS[c] not in ('wall', 'dig')]
    if TOW:                                                                  # the line to the towers goes first, beginning at the factory: the storage network lets go of it at once
        back = ['execute if block %s %s run setblock %s %s' % (b3(c), bid(TOW[c]), b3(c), TOLD[c]) for c in reversed(TWAY)]
        pu += usteps('tund', parts(back, 40) + [['# earth under the line that has turned to grass'] + [fill(a, b, y, z, M + 'dirt', M + 'grass_block') for a, b, y, z, s in rows(TBELOW)]])
    rank = {'engine': 0, 'liquid': 1, 'last': 2, 'power': 3, 'link': 3, 'small': 4, 'plant': 5, 'machine': 6, 'field': 7, 'loose': 7, 'plain': 8, 'lamp': 9}
    F['udrive'] = [RUN, WORK, YES, '# things that lie there go up into the hall, then what moves is taken away'] + ['tp @e[type=minecraft:item,%s] %.1f %.1f %.1f' % ((sel(b),) + DROP) for b in boxes] + ([right(q) for q in LIFT['undo']['commands']] if LIFT else []) + ['kill @e[type=#factory:moves,%s]' % sel(b) for b in boxes] + ['# the bearings and the engines in the same moment: a bearing that still gets rotation would put its blocks together again and drop them later (measured: fac-c2)'] + calm_down[1:]; pu.append('udrive')
    lines = []
    for k in sorted(set(rank.values())):
        g = sorted((c for c in take if rank[CLS[c]] == k), key=lambda c: (bid(CELL[c]) in HOLD, bid(CELL[c]), -reach(c), -c[1], c[2], c[0])); lines += [[x for c in q for x in un(c)] for q in parts(g, {0: 60, 3: 30, 6: 60}.get(k, 130))]           # storage cables and machines work out their network anew each time one goes
    m = sorted((c for c in take if CLS[c] in ('machine', 'link') and WHO[c] != 'link'), key=lambda c: (c[1], c[2], c[0])); lines += [['# once more: nothing may have come back'] + [x for c in q for x in un(c)] for q in parts(m, 700)]
    lines.append(['# a belt that goes leaves its shafts behind (measured: fac-g3)'] + ends)
    lines.append(['# what my machines made in the empty places'] + [fill(a, b, y, z, AIR, '#factory:self') for a, b, y, z, s in rows({c: 1 for c in CELL if CLS[c] == 'dig'})])
    F['udrive2'] = [RUN, WORK, YES] + ['kill @e[type=#factory:moves,%s]' % sel(b) for b in boxes]
    pu += usteps('utake', lines) + ['udrive2', 'uitems']
    F['uitems'] = [RUN, YES, '# what lay on the floor or fell out of the machines goes up into the hall', 'execute store result score items factory if entity @e[type=minecraft:item,%s]' % sel(allb), 'tp @e[type=minecraft:item,%s] %.1f %.1f %.1f' % ((sel(allb),) + DROP)]
    # the old rock, from below. Walls: only where my wall still stands (or nothing); everything else: only where it is open or earth
    UB = []
    for a, b, y, z, s in sorted(rows({c: (OLD[c], bid(CELL[c]) if CLS[c] == 'wall' else '') for c in CELL}), key=lambda r: (r[2], r[3], r[0])):
        if s[1]: UB.append((a, b, y, z, (s[0], s[1])))
        UB.append((a, b, y, z, (s[0], '#factory:free')))
    pu += usteps('uback', [[fill(a, b, y, z, s[0], s[1]) for a, b, y, z, s in g] for g in packed(UB, 700)]) + ['uitems']
    if HOLES or LOOSE: pu += usteps('uopen', [['# the caves that I closed and the gravel that I held'] + [fill(a, b, y, z, s, M + 'stone') for a, b, y, z, s in rows({**HOLES, **LOOSE})]])
    F['unote'] = [RUN, YES, '# what was different from my copy on the day of the work', 'execute unless data storage factory:undo odd[0] run return 0', add('notes'), 'data modify storage factory:base at set from storage factory:undo odd[0]', fn('unote2') + ' with storage factory:base at', 'data remove storage factory:undo odd[0]', 'execute if score notes factory matches ..4000 run ' + fn('unote')]
    F['unote2'] = [RUN, YES, '$setblock $(x) $(y) $(z) $(b)']
    UC = parts(['execute unless block %s %s run %s' % (b3(c), bid(OLD[c]) if bid(OLD[c]) != M + 'grass_block' else '#factory:earth', add('left')) for c in sorted(CELL, key=lambda c: (c[1], c[2], c[0]))] + ['execute if data storage factory:base {towers:1b} unless block %s %s run %s' % (b3(c), bid(TOLD[c]), add('left')) for c in TWAY], 1300)
    T['block/earth'] = tag([M + 'grass_block', M + 'dirt'])
    F['ucount'] = [RUN, sc('left', 0), sc('looks', 0)]; pu.append('ucount')
    for i, q in enumerate(UC): F['uchk_%d' % (i + 1)] = [RUN] + q + [add('looks')]; pu.append('uchk_%d' % (i + 1))
    if TOW: F['tnote'] = [RUN, YES, '# the same for the line to the towers', 'execute unless data storage factory:undo tow[0] run return 0', 'data modify storage factory:base at set from storage factory:undo tow[0]', fn('unote2') + ' with storage factory:base at', 'data remove storage factory:undo tow[0]', fn('tnote')]
    pu += ['unote'] + (['tnote'] if TOW else []) + ['ufin']
    F['ufin'] = [RUN, YES, 'execute unless score looks factory matches %d run return run %s' % (len(UC), fn('no_look')), 'scoreboard players operation bad factory = foreign factory', 'scoreboard players operation bad factory += hold factory', 'scoreboard players operation left factory -= bad factory', 'execute store result storage factory:base at.n int 1 run scoreboard players get left factory', 'execute store result storage factory:base at.k int 1 run scoreboard players get bad factory', 'execute store result storage factory:base at.i int 1 run scoreboard players get items factory',
                 'execute if score left factory matches 1.. run ' + fn('ubad') + ' with storage factory:base at', 'execute unless score left factory matches 1.. run ' + say('Done. The factory is gone and the old rock is back, block for block.'),
                 'execute if score bad factory matches 1.. run ' + fn('ukept') + ' with storage factory:base at', 'execute if score items factory matches 1.. run ' + fn('ulay') + ' with storage factory:base at', say('Now type /save-all flush and wait for "Saved the game".'), '# the record goes last', 'data remove storage factory:undo odd', 'data remove storage factory:undo tow', 'data remove storage factory:undo townew'] + ['data remove storage factory:base ' + k for k in ('begun', 'done', 'pack', 'relift', 'towers')] + [fn('end')]
    F['ubad'] = [RUN, '$' + say('Done, but $(n) places are not as they were before. Send this line to Claude.')]
    F['ukept'] = [RUN, '$' + say('Places with something of yours that I left alone: $(k). They are named above.')]
    F['ulay'] = [RUN, '$' + say('$(i) things that lay in the factory or in its machines lie now in the Great Hall in front of the stair tower (%d %d %d).' % (DROP[0] - .5, DROP[1], DROP[2] - .5))]
    # ================================================================ look
    LOOKS = [(-1234.5, 44, 4932.5, -90, 0, 'the foundry, four bays on each side'), (-1246.5, 44, 4937.5, -150, 5, 'the engine room'), (-1211.5, 53, 4926.5, -60, 5, 'the farm'), (-1207.5, 44, 4932.5, -60, 0, 'the kitchen and the fuel plant')] + ([(-1248.5, 53, 4928.5, -90, 15, 'the gallery from the lift to the farm'), (-1247.5, 69, 4928.5, 90, 0, 'the lift in the Great Hall')] if LIFT else [])
    for x, y, z, *_ in LOOKS:
        for d in (0, 1): c = (int(x // 1), y + d, int(z // 1)); assert CELL.get(c, OLD.get(c) or L.at(*c)) == AIR, ('no free place to stand', c, CELL.get(c))
        c = (int(x // 1), y - 1, int(z // 1)); assert bid(CELL.get(c, L.at(*c))) not in (AIR, M + 'water', M + 'lava'), ('no floor', c)
    F['look'] = [other + say('This works in the normal world only.'), 'execute unless entity @s[type=minecraft:player] run return run ' + say('A player has to type this in the game.'), 'execute unless data storage factory:base {done:1b} run return run ' + say('There is no finished factory yet. Type /function factory:start first.'),
                 'scoreboard objectives add factory_look dummy', 'scoreboard players add @s factory_look 1', 'execute if score @s factory_look matches %d.. run scoreboard players set @s factory_look 1' % (len(LOOKS) + 1)]
    for i, (x, y, z, r, p, t) in enumerate(LOOKS): F['look'] += ['execute if score @s factory_look matches %d run tp @s %.1f %d %.1f %d %d' % (i + 1, x, y, z, r, p), 'execute if score @s factory_look matches %d run tellraw @s "%s %s"' % (i + 1, P, 'Place %d of %d: %s. Type the line again for the next place.' % (i + 1, len(LOOKS), t))]
    # ================================================================ the three programs
    def program(p): return [RUN] + ['execute if score step factory matches %d run return run %s' % (i, fn(q)) for i, q in enumerate(p, 2)] + ['# further than the last step: should never happen', fn('end')]
    F['steps_start'], F['steps_again'], F['steps_undo'] = program(prog), program(pa), program(pu)
    last = 2 + (prog.index('lift3') if LIFT else len(prog))                  # nobody may stand in the way as long as blocks are set; while the lift makes its first ride and while I check, people may come
    i = F['tick'].index('@FOLK@'); F['tick'][i:i + 1] = ['execute if data storage factory:base {job:"undo"} if score step factory matches 3.. run ' + fn('folk'), 'execute if data storage factory:base {job:"start"} if score step factory matches 3..%d run %s' % (last, fn('folk'))]
    INFO.update(cells=len(CELL), by=dict(collections.Counter(CLS.values())), shell=len(SHELL), holes=len(HOLES), loose=len(LOOSE), chunks=len(CH), steps=(len(prog), len(pa), len(pu)), look=len(look), veh=len(V), data=len(WANT), witnesses=len(WIT), hold=len(HB), over=len(OVER), was=len(WAS), renew=len(RENEW), towers=len(TOW))
    return F, T

def pack(F, T, version, more=()):
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
    def put(n, t):
        i = zipfile.ZipInfo(n, (2026, 12, 25, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, t)
    put('pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'Underground factory: /function factory:start (%s)' % version}}) + '\n')
    for k in sorted(T): put('data/%s/tags/%s.json' % (NS, k), T[k])
    for k, v in sorted((LIFT or {}).get('tags', {}).items()): assert not k.startswith('data/factory/'); put(k, json.dumps(v, indent=0) + '\n')
    for k in sorted(F): put('data/%s/function/%s.mcfunction' % (NS, k), '\n'.join(F[k]).replace('@VERSION@', version) + '\n')
    z.close(); return b.getvalue()

def beside(out, version, data):
    """the pack and what the release test program (scripts/release_round) wants beside it, always written together"""
    os.makedirs(out, exist_ok=True)
    new = {**CELL, **{c: M + 'stone' for c in {**HOLES, **LOOSE}}}
    dig = {c for c in CELL if CLS[c] == 'dig'}; wheels = {c for c, s in CELL.items() if bid(s) == 'create:crushing_wheel'}; water = {c for c in CELL if bid(CELL[c]) in (M + 'water', M + 'lava')}
    self_ = set(MOVING) | {c for c in CELL if CLS[c] in ('plant', 'field', 'liquid')} | {c for c in dig if (c[0] - 1, c[1], c[2]) in wheels and (c[0] + 1, c[1], c[2]) in wheels or (c[0], c[1], c[2] - 1) in wheels and (c[0], c[1], c[2] + 1) in wheels}
    self_ |= {c for c in dig if any(bid(CELL.get((c[0], y, c[2]), AIR)) == M + 'bamboo' for y in range(c[1] - 16, c[1]))} | {n for c in water for n in near(c) if n in dig} | {c for c, s in CELL.items() if bid(s) in ALSO and any(bid(CELL.get(n, AIR)).endswith('diesel_engine') for q in near(c) for n in [q] + near(q))}
    for _ in range(7): self_ |= {n for c in self_ & dig for n in near(c) if n in dig and n[1] <= c[1] and any(bid(CELL.get(w, AIR)) == M + 'water' or w in water for w in near(c))} if _ < 2 else set()
    files = {'factory_pack.zip': data,
             'factory_cells.json': json.dumps({'pack': version, 'new': [[*c, bid(s)] for c, s in sorted(new.items())], 'touched': [list(c) for c in sorted(set(new) | set(SHELL) | set(TOW) | set(TBELOW))], 'line to the towers, only when the four tanks stand': [[*c, bid(s)] for c, s in sorted(TOW.items())], 'moving': [list(c) for c in sorted(self_)]}, separators=(',', ':')).encode(),
             'levers.json': json.dumps([{'name': l['starts'], 'x': l['at'][0], 'y': l['at'][1], 'z': l['at'][2], 'on': 'false', 'after the first build': l.get('start', 'off')} for J in LISTS.values() for l in J.get('levers', [])], indent=0).encode(),
             'words.json': json.dumps(WORDS, indent=1).encode()}
    with open(HERE + '/oil_start.js', 'rb') as f: files['oil_start.js'] = f.read()          # it hangs the cabin on its rope: its copy in pack/basekit goes onto the server
    files.update({n + '.json': b for n, b in BYTES.items()}); sha = lambda b: hashlib.sha256(b).hexdigest()
    files['SHA256.txt'] = ''.join('%s  %s\n' % (sha(b), n) for n, b in files.items()).encode() + ('pack %s, inputs: %s\n' % (version, ', '.join('%s %s' % (n, sha(BYTES[n])[:12]) for n in LISTS))).encode()
    for n, b in files.items():
        with open(os.path.join(out, n), 'wb') as f: f.write(b)


WORDS = {'start': '/function factory:start', 'finished': r'\[Factory\] Done\. The factory stands', 'the very last line, about one second later (then four levers are on: farm arm, biodiesel, bone meal, food and engine fuel)': r'\[Factory\] Now type /save-all flush', 'again, all there': r'\[Factory\] All is there\. Nothing to do\.', 'again, all there but the line to the towers (their tanks are not there yet, or something is in the way)': r'\[Factory\] Everything else is there\. Nothing to do\.', 'again, something was missing': r'\[Factory\] Done\. The factory is whole again\.', 'again, the pack is newer or the line to the towers was laid': r'\[Factory\] Done\. The factory is up to date\.', 'trouble': r'\[Factory\] (STOPPED|PROBLEM|Not started)',
         'undo': '/function factory:undo (twice within a minute)', 'undo asks first': 'Are you sure\\? Then type /function factory:undo again', 'undo finished': r'\[Factory\] Done\. The factory is gone', 'undo finished, but': r'\[Factory\] Done, but', 'look': '/function factory:look (each time the next place)',
         'player': 'anywhere in the normal world, but not in x -1255..-1189, y 42..57, z 4920..4944 and not on the place of the lift in the Great Hall (x -1255..-1251, z 4926..4930)', 'chunks that stay loaded': []}

def exact(F, version):
    """words.json: the very lines of the first build, in their order, taken out of the finished functions"""
    t = lambda n, w: next(re.search(r'say (.*)', l).group(1) for l in F[n] if 'say ' in l and w in l).replace('@VERSION@', version)
    WORDS['what /function factory:start says, word for word, in this order'] = [t('start', 'Started'), t('begin', 'The place is free'), t('lift4', 'first ride'), t('good', 'Self-check passed'), t('bye', 'are running already'), t('bye', 'To look at it'), t('bye', 'save-all')]
    WORDS['typed again when all is there'] = [t('start', 'The factory is built'), t('close', 'All is there')]
    if 'better0' in F: WORDS['typed again on a factory that an older pack has built'] = [t('start', 'The factory is built'), t('better0', 'newer than'), t('close', 'up to date'), t('close', 'save-all')]
    if TOW: WORDS['the line to the four white fuel towers: one of these comes before the last words, when there is something to say'] = {'laid': t('tow_fin', 'is laid'), 'tanks not there yet': t('tow_wait', 'not laid yet'), 'something in the way': t('tow_no', 'is not laid'), 'trouble': t('tow_fin', 'PROBLEM')}
    WORDS['typed again after a stop or a power cut'] = [t('start', 'Started'), t('begin', 'I go on with') + '   (or: ' + t('begin', 'I find work') + ')', 'then as above from the lift on']


def make():
    """(the zip, its mark, the functions)"""
    F, T = build(); version = hashlib.sha256(json.dumps([F, T], sort_keys=True).encode()).hexdigest()[:10]; data = pack(F, T, version)
    if not OLDER: exact(F, version)
    return data, version, F


def main(args):
    data, version, F = make()
    if '--ready' in args: beside(args[args.index('--ready') + 1], version, data)
    else:
        out = next((a for a in args if not a.startswith('--')), ZIP)
        if OLDER and out == ZIP: sys.exit('FACTORY_OLDER=1 is for the offline play only: name a file')
        with open(out + '.new', 'wb') as f: f.write(data)
        os.replace(out + '.new', out); print(out)
    if '--record' in args: L.save(HERE + '/oldland.json', 'the land before the factory, its lift, its storage line and the line to the fuel towers, copy of the world of 2026-12-24, 10:12 PM Pacific; only what scripts/factory reads; made by factory_pack.py --record')
    print('pack %s, %d bytes, sha256 %s' % (version, len(data), hashlib.sha256(data).hexdigest())); print(INFO); print('functions %d, lines %d, longest line in the chat %d' % (len(F), sum(map(len, F.values())), max(LONG)))
    print('places where a later list takes the place of an earlier one: %d; places where a list saw other land: %s' % (len(OVER), BEFORE[:5] or 'none'))


if __name__ == '__main__': main(sys.argv[1:])
