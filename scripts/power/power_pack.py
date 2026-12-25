#!/usr/bin/env python3
"""Writes pack/datapacks/power_pack.zip: the power station in the machine hall and on the hilltop, with its two lifts (machine hall to the turbines, Great Hall to the hilltop).

    python3 scripts/power/power_pack.py                        writes the zip into the kit's place and prints its sha256 (then: python3 scripts/base_kit.py add [--replace] pack/datapacks/power_pack.zip)
    python3 scripts/power/power_pack.py <file.zip>             the same, but somewhere else: to look at it or to test it
    python3 scripts/power/power_pack.py --ready <folder>       the zip and what the release test program wants beside it (list of blocks, levers, exact words, sha256)
    OLD_LAND=<folder> python3 scripts/power/power_pack.py <file.zip> --record      a new plan needs new land: reads it in a copy of the world and writes oldland.json anew
    POWER_NEXT=1 python3 scripts/power/power_pack.py <file.zip>     the repaired version for a later stop: the same station, block for block; only the two cables that the factory shares are treated better (search NEXT)

Same inputs -> the same file, byte for byte. The server script oil_start.js of the kit must go up with it: it hangs the cabins on their ropes. What the pack does, its messages and its tests: docs/airbase/POWER.md.
Never edit the zip. Tests: python3 scripts/test_power_pack.py

Where everything comes from:
  station.py                    the station itself: every block, its data, its step
  ../factory/lifts.py           the two lifts; where both name a place, the lift is right
  oldland.json                  the land before the work, as it was in the copy of the world of 2026-12-24, 10:12 PM Pacific: only the places that this program reads. The undo brings it back
  ../groundpack/creatures.json  kinds of colonists, animals, monsters, and of things that a player may have put up

How the pack works: one step every 2 ticks; every step can be done twice without harm, because a command only changes a place that holds what the plan expects there today (rock, earth, plants, air, or the very block
of the hall) or nothing. So a stop or a power cut in the middle needs no special care: the line is typed again and the same steps run once more."""
import collections, hashlib, io, itertools, json, os, pathlib, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..')); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'groundpack'), os.path.join(HERE, '..', 'factory')]
import lifts  # noqa: E402
import oldland  # noqa: E402
import station  # noqa: E402
ZIP = os.path.join(ROOT, 'pack', 'datapacks', 'power_pack.zip')
NS, OB, FL, P = 'power', 'power', 'power_fl', '[Power]'
M = 'minecraft:'; AIR = M + 'air'
bid = lambda s: s.split('[')[0].split('{')[0]
def props(s): return dict(q.split('=') for q in s[s.index('[') + 1:s.index(']')].split(',')) if '[' in s else {}
L = oldland.load(HERE + '/oldland.json')
HALL = (-1264, 69, 4783, -1241, 84, 4828); WAY = (-1246, 67, 4829, -1240, 111, 4848); HILL = (-1248, 103, 4837, -1236, 116, 4905)          # where people must not stand while blocks are set: x0 y0 z0 x1 y1 z1
BOXES = [HALL, WAY, HILL]
DROP = (-1268.5, 69.2, 4806.5)                                               # free place on the works street in front of the hall: colonists and loose things are put here
LAMP1, CELLAT, BINAT = (-1264, 70, 4815), (-1259, 73, 4814), (-1245, 69, 4802)

# ------------------------------------------------------------------------------------------------ the block list
J = station.block_list(L); CELL, DATA, CLS, WHAT = {}, {}, {}, {}
for x, y, z, k in J['cells']:
    q, c = J['palette'][k], (x, y, z); CELL[c], CLS[c], WHAT[c] = q['state'], q['step'], q.get('what', '')
    if q.get('nbt'): DATA[c] = q['nbt']
OVER, LIFTS, ROUGH = [], [], set()
for key, name, q in (('', 'lift_power', lifts.power()), ('_hill', 'lift_hill', lifts.hill())):          # machine hall to the turbines, Great Hall to the hilltop
    q = json.loads(json.dumps(q)); l = dict(key=key, name=name, J=q); LIFTS.append(l); assert q['again'] == 'power:lift/again' + key, q['again']; ROUGH |= set(q['compare_only_the_block_not_the_state'])
    for r in q['cells']:
        c, v = tuple(r[:3]), q['palette'][r[3]]
        if c in CELL and CELL[c] != v['state']: OVER.append((c, CELL[c], v['state']))
        CELL[c], CLS[c], WHAT[c] = v['state'], 'lift_' + v['step'], 'lift'; DATA.pop(c, None)
        if v.get('nbt'): DATA[c] = v['nbt']
    l['cabin'] = {tuple(r[:3]): (q['palette'][r[3]]['state'], q['palette'][r[3]].get('nbt', '')) for r in q['cabin']}
    (px, py, pz) = q['pulley']; l['air'] = {c for c in CELL if abs(c[0] - px) <= 1 and abs(c[2] - pz) <= 1 and c[1] < py and CELL[c] == AIR and CLS[c] == 'lift_dig'}; assert set(l['cabin']) <= l['air'], set(l['cabin']) - l['air']
    l['box'] = (px - 2, 65, pz - 2, px + 2, py + 2, pz + 2); BOXES = BOXES + [l['box']]
    l['tag'] = re.search(r'Tags:\[\\?"([a-z_]+)', next(v['command'] for v in q['entities'] if 'minecraft:marker' in v['command'])).group(1)                                  # the marker's own tag: usmb_lift_more (the factory pack kills everything called usmb_lift)
    assert l['tag'] == 'usmb_lift_more' and all('tag=usmb_lift,' not in str(q[k]) for k in ('check', 'repair', 'undo')), l['tag']
SHAFTAIR = set().union(*(l['air'] for l in LIFTS))
right = lambda cmd: cmd.replace('create:controlled_contraption', 'create:stationary_contraption')
OLD = {c: L.at(*c) for c in CELL}
JOIN = [((-1274, 67, 4876), 'mekanism:basic_universal_cable'), ((-1273, 68, 4876), 'refinedstorage:cable[waterlogged=false]')]          # the last pieces to the owner's energy cube and storage controller: the factory pack sets the same two. Only when they are not there I set them, and only then my undo takes them away
# NEXT = the version after 8dbda4b3b5 (docs/airbase/POWER.md, "Known and still open", point 1). Typed again, the two cables count as missing when their places are empty; a better or a coloured cable of the same net there is as good as mine;
# and the undo leaves them when the factory stands (BEHIND: its next cable on each side). When this version is on the server: make it the only one and take the switch out
NEXT = os.environ.get('POWER_NEXT') == '1'
JOINED = [['mekanism:%s_universal_cable' % q for q in ('basic', 'advanced', 'elite', 'ultimate')], ['refinedstorage:cable'] + ['refinedstorage:%s_cable' % q for q in 'white orange magenta light_blue yellow lime pink light_gray cyan purple blue brown green red black'.split()]]
BEHIND = [((-1275, 67, 4876), 'mekanism:basic_universal_cable'), ((-1273, 68, 4877), 'refinedstorage:cable')]

JSIGN = (-1274, 66, 4876)                                                     # the sign beside them, in the same chunk

# ------------------------------------------------------------------------------------------------ kinds of blocks
SOIL = [M + q for q in 'stone granite diorite andesite tuff deepslate dirt coarse_dirt rooted_dirt grass_block podzol mud gravel sand red_sand clay calcite dripstone_block smooth_basalt amethyst_block budding_amethyst raw_copper_block raw_iron_block infested_stone moss_block cobblestone cobbled_deepslate dirt_path'.split()]
ORE = sorted(set(L.ores) | {M + q + '_ore' for q in 'coal copper iron gold lapis redstone diamond emerald deepslate_coal deepslate_copper deepslate_iron deepslate_gold deepslate_lapis deepslate_redstone deepslate_diamond deepslate_emerald'.split()})
WILD = ['create:asurine', 'create:scoria', 'create:veridium', 'create:crimsite', 'create:ochrum', 'create:limestone', 'tfmg:lignite', 'tfmg:fireclay', 'tfmg:galena', 'tfmg:bauxite', 'tfmg:fossilstone', 'create_new_age:magnetite_block', 'mekanism:block_salt', 'cgs:guano_block']
GREEN = [M + q for q in 'short_grass fern tall_grass large_fern dead_bush dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip pink_tulip oxeye_daisy cornflower lily_of_the_valley sunflower lilac rose_bush peony brown_mushroom red_mushroom moss_carpet pink_petals snow oak_leaves oak_sapling spruce_leaves birch_leaves pumpkin carved_pumpkin jack_o_lantern vine glow_lichen sweet_berry_bush'.split()] + ['biomesoplenty:' + q for q in 'fir_leaves fir_sapling sprout toadstool clover huge_clover_petal bush'.split()]
VOID = [M + q for q in 'air cave_air void_air'.split()]
OPEN = VOID + [M + q for q in 'water lava fire bubble_column kelp kelp_plant seagrass tall_seagrass cobweb pointed_dripstone small_amethyst_bud medium_amethyst_bud large_amethyst_bud amethyst_cluster'.split()]
LOGS = sorted({bid(OLD[c]) for c in OLD if re.search(r'_log$|_wood$', bid(OLD[c]))})
SELF = [M + 'bamboo', M + 'bamboo_sapling', M + 'piston_head', M + 'moving_piston', M + 'piston', 'mekanism:bounding_block']          # what my own machines make or move
NATURE = set(SOIL + ORE + WILD + GREEN + OPEN); wild = lambda s: bid(s) in NATURE or bid(s) in LOGS
def zone(c):
    """hall = inside our own rooms, where nothing but the known block may stand; rock = rock, earth and the open hill"""
    o = OLD[c]
    if not wild(o): return 'hall'
    if bid(o) in VOID and WHAT[c] == 'lift' and c[2] > 4900 and c[1] < 90: return 'hall'                                                    # the Great Hall
    if bid(o) in VOID and (HALL[0] <= c[0] <= HALL[3] and HALL[1] <= c[1] <= HALL[4] and HALL[2] <= c[2] <= HALL[5] or c[1] < 70): return 'hall'
    return 'rock'
ZONE = {c: zone(c) for c in CELL}
FULL = {M + q for q in 'stone_bricks polished_andesite dirt stone smooth_stone polished_deepslate yellow_concrete black_concrete sea_lantern'.split()} | {'createdeco:industrial_iron_sheet_metal', 'create:industrial_iron_block'}
chunk = lambda c: (c[0] >> 4, c[2] >> 4)
def ring(cs, k): return {(x + i, z + j) for x, z in cs for i in range(-k, k + 1) for j in range(-k, k + 1)}
MINE = {chunk(c) for c in CELL}; CH = sorted(ring(MINE, 1), key=lambda c: (c[1], c[0]))
def near(c): return [(c[0] + 1, c[1], c[2]), (c[0] - 1, c[1], c[2]), (c[0], c[1] + 1, c[2]), (c[0], c[1] - 1, c[2]), (c[0], c[1], c[2] + 1), (c[0], c[1], c[2] - 1)]
FALLS = {M + q for q in 'gravel sand red_sand suspicious_gravel suspicious_sand'.split()}
LOOSE = {n: L.at(*n) for c in CELL for n in [(c[0], c[1] + 1, c[2])] if bid(CELL[c]) not in FULL and n not in CELL and bid(L.at(*n)) in FALLS}
GRASS = {n: L.at(*n) for c in CELL if CELL[c] != AIR for n in [(c[0], c[1] - 1, c[2])] if n not in CELL and bid(L.at(*n)) in (M + 'grass_block', M + 'podzol')}                    # grass under my blocks turns to dirt with time: the undo makes it green again
def leaves():
    """leaves outside my places that hang on a log which I take away: they decay by themselves; the undo puts them back"""
    log, leaf = (lambda c: re.search(r'_(log|wood|stem|hyphae)$', bid(L.at(*c)))), (lambda c: bid(L.at(*c)).endswith('_leaves') and 'persistent=false' in L.at(*c))
    def round_(start):
        """leaves within six steps of a place, from leaf to leaf, and the logs that touch them"""
        far, todo, logs = {start: 0}, collections.deque([start]), set()
        while todo:
            c = todo.popleft()
            for n in near(c) if far[c] < 6 else ():
                if n in far or n in logs: continue
                if log(n): logs.add(n)
                elif leaf(n): far[n] = far[c] + 1; todo.append(n)
        return set(far) - {start}, logs
    gone = {c for c in CELL if re.search(r'_(log|wood|stem|hyphae)$', bid(OLD[c])) and bid(CELL[c]) not in LOGS}
    return {c: L.at(*c) for c in sorted(set().union(*(round_(g)[0] for g in gone))) if c not in CELL and not round_(c)[1] - gone}
LEAVES = leaves()
WET = sorted({n for c in CELL for n in near(c) if n not in CELL and bid(L.at(*n)) in (M + 'water', M + 'lava')}); assert not WET, WET[:5]
def witnesses():
    """one solid block of mine in every chunk, set in the very tick in which the record begins: after a power cut that lost the record they say that this is my own work"""
    by = collections.defaultdict(list)
    for c in CELL:
        if bid(CELL[c]) in FULL and bid(OLD[c]) != bid(CELL[c]) and bid(CELL[c]) not in NATURE and CLS[c] == 'solid': by[chunk(c)].append(c)
    return [min(by[k], key=lambda c: (ZONE[c] != 'rock', c[1], c[2], c[0])) for k in sorted(by)]
WIT = witnesses()
ORDER = ['solid', 'dig', 'machine', 'bound', 'small', 'liquid', 'plant', 'last']; LORDER = ['lift_' + q for q in ('solid', 'dig', 'machine', 'small', 'liquid')] if LIFTS else []; assert set(CLS.values()) <= set(ORDER + LORDER), set(CLS.values()) - set(ORDER + LORDER)

# ------------------------------------------------------------------------------------------------ helpers for commands
def parts(l, n): return [l[i:i + n] for i in range(0, len(l), n)]
LONG = []
def say(t):
    full = re.sub(r'\$\(\w+\)', '-11065', '%s %s' % (P, t)); assert len(full) <= 256, (len(full), full); assert not re.search(r"['’]", t), t; LONG.append(len(full)); return 'say %s %s' % (P, t)
sc = lambda n, v: 'scoreboard players set %s %s %s' % (n, OB, v)
add = lambda n, k=1: 'scoreboard players add %s %s %d' % (n, OB, k)
fn = lambda n: 'function %s:%s' % (NS, n)
b3 = lambda c: '%d %d %d' % tuple(c)
at = lambda c: ' {x:%d,y:%d,z:%d}' % tuple(c)
G = lambda t: t.replace('BASE', 'storage %s:base' % NS).replace('UNDO', 'storage %s:undo' % NS)
RUN = G('execute unless data BASE {run:1b} run return fail'); WORK = G('execute unless data BASE {begun:1b} run return fail'); YES = 'execute unless score yes %s matches 1 run return fail' % OB
BEGUN, DONE = G('if data BASE {begun:1b}'), G('if data BASE {done:1b}')
def sel(b, m=0): return 'x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (b[0] - m, b[1], b[2] - m, b[3] - b[0] + 2 * m, b[4] - b[1], b[5] - b[2] + 2 * m)
def tag(v): return json.dumps({'replace': False, 'values': [q if q.startswith(('minecraft:', '#')) else {'id': q, 'required': False} for q in dict.fromkeys(v)]}, indent=0) + '\n'
FREE = {'waterlogged', 'fluid_logged', 'powered', 'lit', 'level', 'age', 'open', 'enabled', 'active', 'stage', 'leaves', 'distance', 'signal_fire', 'triggered', 'shape', 'top', 'bottom', 'north', 'south', 'east', 'west', 'up', 'down', 'power', 'extended', 'powering', 'calling', 'visible', 'snowy', 'locked'}
EARTH = {M + 'grass_block', M + 'dirt'}; kin = lambda b: '#power:earth' if b in EARTH else b                                                 # grass and dirt turn into each other by themselves (light, something on top): both are right
def firm(s):
    if bid(s) in EARTH: return '#power:earth'
    if bid(s) in ROUGH: return bid(s)
    p = {k: v for k, v in props(s).items() if k not in FREE or 'railing' in s and k in ('north', 'south', 'east', 'west')}; return bid(s) + ('[%s]' % ','.join('%s=%s' % q for q in sorted(p.items())) if p else '')
GROW = {c for c in CELL if CLS[c] == 'plant' and c[1] > 71} | {(c[0], y, c[2]) for c in CELL if CLS[c] == 'plant' for y in (74, 75)}                         # the stalks: cut every five minutes
MOVING = SHAFTAIR | GROW
INFO = {}; WANT_ = {}
def build():
    F, T = {}, {}
    T['block/void'] = tag(VOID); T.update({'block/joined%d' % i: tag(q) for i, q in enumerate(JOINED) if NEXT}); T['block/open'] = tag(OPEN); T['block/free'] = tag(['#power:open'] + SOIL + ORE + WILD + GREEN); T['block/self'] = tag(SELF); T['block/green'] = tag(['#power:open'] + GREEN); T['block/wood'] = tag(['#power:free'] + LOGS)
    E = oldland.load_json(HERE + '/../groundpack/creatures.json'); T.update({'entity_type/' + k: tag(v) for k, v in E.items()})
    where = 'the machine hall (x -1264 to -1241, z 4783 to 4828), the way behind it and the hilltop (x -1248 to -1236, z 4837 to 4905)' + (' and the lift place in the Great Hall' if any(l['key'] == '_hill' for l in LIFTS) else '')
    # ================================================================ the typed lines
    other = 'execute unless dimension minecraft:overworld run return run '
    busy = [G('execute if data BASE {run:1b} run ') + fn('alive'), G('execute if data BASE {run:1b} if score alive power matches 1 run return run ') + say('Already at work. Please wait for the next message.')]
    F['start'] = [other + say('Not started, nothing was changed: this works in the normal world only. Go there and type it again.')] + busy + [
        G('data modify BASE job set value "start"'), G('execute %s run data modify BASE job set value "again"' % DONE), fn('go'),
        'execute %s run return run %s' % (DONE, say('The power station is built. I look at every block once more; this takes some seconds.')),
        say('Started (pack @VERSION@). I load the land and look at it first; nothing is changed until I have seen everything.')]
    F['undo'] = [other + say('Nothing was changed: this works in the normal world only. Go there and type it again.')] + busy + [
        G('execute unless data BASE {begun:1b} run return run ') + say('I have no record of a power station, so there is nothing to take away. If it stands here all the same (a power cut can lose the record): type /function power:start first, then this line again.'),
        'scoreboard objectives add power dummy', 'execute store result score now power run time query gametime', 'execute if score ask power matches 1.. run scoreboard players operation now power -= ask power',
        'execute if score ask power matches 1.. if score now power matches 0..1200 run return run ' + fn('undo_go'), 'execute store result score ask power run time query gametime',
        say('This takes the whole power station away and puts back what was there before. Blocks and machines that you added stay where they are.'),
        say('The energy in the battery, the bamboo, the gas and the by-product are lost. Are you sure? Then type /function power:undo again within a minute.')]
    F['undo_go'] = [G('execute unless data BASE {begun:1b} run return fail'), G('data modify BASE job set value "undo"'), fn('go'), say('Taking the power station away (pack @VERSION@). Please stay out of it until I say Done.')]
    F['stop'] = ['# only for emergencies: ends a run at once and lets the land go', G('execute unless data BASE {run:1b} run return run ') + say('Nothing is running.'), fn('end'), say('Stopped. /function power:start goes on from here, /function power:undo puts back what was there before.')]
    F['alive'] = ['# is a run going on right now, or was it cut off by a stop of the server?', 'scoreboard objectives add power dummy', sc('alive', 0), 'execute store result score now power run time query gametime', 'scoreboard players operation now power -= beat power', 'execute if score now power matches 0..60 run ' + sc('alive', 1)]
    ZERO = 'twait lwait step calm wait gone odd foreign things veh vrows looks ppl pst bad miss yes eyes test again gap nat notes left dat items lost works'.split()
    F['go'] = [G('execute unless data BASE job run return fail'), 'scoreboard objectives add power dummy', 'scoreboard objectives add power_fl dummy'] + [sc(q, 0) for q in ZERO + ['ask']] + [sc('lift', 1),
        'execute store result score beat power run time query gametime', G('data remove UNDO new'), G('data modify BASE run set value 1b'), 'schedule function power:hold_1 1t replace']
    # ================================================================ own chunks: only those that nobody else holds are mine, and only those are let go
    HD = parts(CH, 8)
    for i, q in enumerate(HD):
        F['hold_%d' % (i + 1)] = [RUN] + ['execute unless score c_%d_%d power_fl matches 1 store success score c_%d_%d power_fl run forceload add %d %d' % (cx, cz, cx, cz, cx * 16, cz * 16) for cx, cz in q] + ['schedule function power:%s 1t replace' % ('hold_%d' % (i + 2) if i + 1 < len(HD) else 'tick')]
    F['release'] = [RUN] + ['execute if score c_%d_%d power_fl matches 1 run forceload remove %d %d' % (cx, cz, cx * 16, cz * 16) for cx, cz in CH]
    F['loaded'] = [RUN, sc('away', 0)] + ['execute unless loaded %d %d %d run %s' % (cx * 16, 70, cz * 16, add('away')) for cx, cz in CH]
    # ================================================================ the loop
    F['tick'] = [RUN, 'schedule function power:tick 2t replace', 'execute store result score beat power run time query gametime', 'execute if score step power matches 0 run return run ' + fn('waiting'), fn('loaded'), 'execute if score away power matches 1.. run return run ' + fn('gone'), sc('gone', 0), add('step'),
                 '@FOLK@', 'execute if score ppl power matches 1.. run return run ' + fn('people'), G('execute if data BASE {job:"undo"} run return run ') + fn('steps_undo'), G('execute if data BASE {job:"again"} run return run ') + fn('steps_again'), fn('steps_start')]
    F['waiting'] = [RUN, add('wait'), fn('loaded'), 'execute if score wait power matches 1200.. run return run ' + fn('late'), 'execute if score away power matches 1.. run return run ' + sc('calm', 0), add('calm'), '# all loaded: 2 seconds more, so that parked vehicles are there too', 'execute if score calm power matches 20.. run ' + sc('step', 1)]
    F['late'] = [RUN, say('STOPPED, nothing was changed: the land did not load within two minutes. Please type the line again.'), fn('end')]
    F['gone'] = [RUN, '# a part of my land is not loaded any more: wait for it', add('gone'), 'execute if score gone power matches 600.. run ' + say('STOPPED: the land does not load. Please type the line again, it goes on from here.'), 'execute if score gone power matches 600.. run ' + fn('end')]
    F['end'] = [RUN, 'schedule clear power:tick', fn('release')] + [G('data remove BASE ' + q) for q in ('run', 'job', 'at')] + [G('data remove UNDO new'), 'scoreboard objectives remove power_fl', 'scoreboard objectives remove power']
    # ================================================================ people, colonists, things
    F['folk'] = [RUN, sc('ppl', 0)] + ['execute if entity @a[%s,gamemode=!spectator] run %s' % (sel(b), sc('ppl', 1)) for b in BOXES] + [q for b in BOXES for q in ('tp @e[type=#power:folk,%s] %.1f %.1f %.1f' % ((sel(b),) + DROP), 'tp @e[type=#power:mobs,%s] %.1f %.1f %.1f' % ((sel(b),) + DROP), 'tp @e[type=#power:monsters,%s] %d -200 %d' % (sel(b), HALL[0], HALL[2]))]
    F['people'] = [RUN, '# somebody is on the place: wait, do not count this step', 'scoreboard players remove step power 1', add('pst'),
                   'execute if score pst power matches 1 run ' + say('Somebody stands where I work. Please leave %s. I go on as soon as nobody is there.' % where),
                   'execute if score pst power matches 3000.. run ' + say('STOPPED: somebody stood where I work for five minutes. Please type the line again, it goes on from here.'), 'execute if score pst power matches 3000.. run ' + fn('end')]
    # ================================================================ start: looks. Every place that the work touches
    look = []
    for c in sorted(CELL, key=lambda c: (c[1], c[2], c[0])):
        o, n = bid(OLD[c]), bid(CELL[c]); pre = 'unless data storage power:base {begun:1b} unless score again power matches 1.. ' if c in SHAFTAIR else ''
        look.append('execute %sunless block %s %s %srun %s' % (pre, b3(c), '#power:void' if o in VOID else o, '' if n in (o, AIR) else 'unless block %s %s ' % (b3(c), n), fn('odd' if ZONE[c] == 'rock' else 'oddh') + at(c)))
    LK = parts(look, 1100)
    for i, q in enumerate(LK): F['look_%d' % (i + 1)] = [RUN] + q + [add('looks')]
    ALIEN = [(-1264, 68, 4790), (-1240, 70, 4800), (-1240, 72, 4790), (-1265, 70, 4805), (-1239, 71, 4835)]; assert all(not wild(L.at(*c)) and c not in CELL for c in ALIEN), [L.at(*c) for c in ALIEN]
    F['eyes'] = [RUN, '# a trial question first: blocks of our own hall are certainly not free places; only when they are recognised may the judge say yes (a function that did not load would see nothing)', sc('foreign', 0), sc('test', 1)] + [fn('odd') + at(c) for c in ALIEN] + [
        sc('test', 0), 'execute if score foreign power matches %d run ' % len(ALIEN) + sc('eyes', 1), sc('foreign', 0), sc('odd', 0), '# is work of mine here although I have no record of it?'] + [G('execute unless data BASE {begun:1b} if block %s %s run %s' % (b3(c), CELL[c], add('again'))) for c in WIT]
    F['odd'] = [RUN, add('odd'), sc('kind', 3), '$execute positioned $(x) $(y) $(z) run ' + fn('kind'), 'execute if score kind power matches 2 run return 0', '$execute if score kind power matches 3 run return run function power:foreign {x:$(x),y:$(y),z:$(z)}',
                'execute %s run return 0' % BEGUN, 'execute if score again power matches 1.. run return 0', '# wild, but not what my copy of the land says: remember it for the undo', add('nat'), G('$data modify BASE at set value {x:$(x),y:$(y),z:$(z),b:"minecraft:air"}'), '$execute positioned $(x) $(y) $(z) run ' + fn('what'), G('data modify UNDO new append from BASE at')]
    F['oddh'] = [RUN, sc('kind', 3), '$execute positioned $(x) $(y) $(z) run ' + fn('kindh'), 'execute if score kind power matches 2 run return 0', '$function power:foreign {x:$(x),y:$(y),z:$(z)}']
    mine = lambda t: ['execute %s if block ~ ~ ~ %s run %s' % (BEGUN, t, sc('kind', 2)), 'execute if score again power matches 1.. if block ~ ~ ~ %s run %s' % (t, sc('kind', 2))]
    F['kind'] = [RUN, 'execute if block ~ ~ ~ #power:free run ' + sc('kind', 1)] + mine('#power:self'); F['kindh'] = [RUN] + mine('#power:self') + mine('#power:void')
    F['what'] = [RUN] + ['execute if block ~ ~ ~ %s run return run data modify storage power:base at.b set value "%s"' % (q, q) for q in ['minecraft:air', 'minecraft:cave_air', 'minecraft:water[level=0]', 'minecraft:lava[level=0]'] + SOIL + ORE + WILD + GREEN if q != 'cgs:guano_block']
    F['foreign'] = [RUN, add('foreign'), 'execute if score test power matches 1 run return 0', '$execute if score foreign power matches ..6 run ' + say('Something that is not from me stands at $(x) $(y) $(z).')]
    # vehicles: the exact question "has a vehicle a block here?" for every free place that I need
    V = sorted((c[0] + .5, c[1] + .5, c[2] + .5) for c in CELL if bid(OLD[c]) in VOID or bid(OLD[c]) in GREEN); VP = parts(V, 620)
    for i, q in enumerate(VP): F['veh_%d' % (i + 1)] = [RUN] + ['execute positioned %.1f %.1f %.1f in_sub_level @e[distance=..150] unless block ~ ~ ~ minecraft:air run %s' % (*c, add('veh')) for c in q] + [add('vrows')]
    F['things'] = [RUN, sc('things', 0)] + ['execute as @e[type=#power:keep,%s] at @s run %s' % (sel(b), fn('thing')) for b in BOXES]
    LOW = [(x, z) for x, z in {(c[0], c[2]) for c in CELL}]
    F['thing'] = [RUN, 'execute if entity @s[type=#power:moves] run return 0', '# only when it stands on a place that I use', sc('hit', 0), fn('spot'), 'execute if score hit power matches 0 run return 0', add('things'), 'execute if score things power matches ..5 run ' + say('Here stands something of yours: @s.')]
    use = collections.defaultdict(set)
    for c in CELL: use[c[2]].add(c)
    boxes2 = [(-1264, 69, 4801, -1255, 77, 4818), (-1252, 69, 4801, -1249, 83, 4820), (-1248, 71, 4801, -1246, 77, 4825), (-1246, 69, 4801, -1241, 78, 4825), (-1242, 69, 4794, -1241, 78, 4802), (-1256, 69, 4783, -1242, 71, 4784), (-1251, 72, 4825, -1241, 72, 4828), WAY, HILL, (-1274, 66, 4826, -1261, 67, 4877)] + [l['box'] for l in LIFTS]
    F['spot'] = [RUN] + ['execute if entity @s[%s] run %s' % (sel(b), sc('hit', 1)) for b in boxes2]
    # the one gate: only when everything was looked at and nothing is in the way
    stop = lambda t: [RUN, G('execute unless data BASE {begun:1b} run ') + say('STOPPED, nothing was changed: ' + t), 'execute %s run %s' % (BEGUN, say('STOPPED: ' + t)), fn('end')]
    F['judge'] = [RUN, 'execute if score veh power matches 1.. run return run ' + fn('no_vehicle'), G('execute unless data BASE {begun:1b} if score foreign power matches 1.. run return run ') + fn('no_foreign'), 'execute if score things power matches 1.. run return run ' + fn('no_things'),
                  'execute unless score looks power matches %d run return run %s' % (len(LK), fn('no_look')), 'execute unless score vrows power matches %d run return run %s' % (len(VP), fn('no_look')), 'execute unless score eyes power matches 1 run return run ' + fn('no_look'), sc('yes', 1)]
    F['no_vehicle'] = stop('a vehicle stands in the machine hall or on the hilltop where I build (x -1264 to -1236). Drive it away, then type the line again.')
    F['no_foreign'] = stop('something that is not from me is where the power station comes (see the lines above). Take it away, then type the line again.')
    F['no_things'] = stop('something stands where I work (see the lines above). Take it away, then type the line again.')
    F['no_look'] = stop('I could not look at everything. Send this line to Claude.')
    def pred(c): o = bid(OLD[c]); return '#power:wood' if o in LOGS else '#power:free' if ZONE[c] == 'rock' else '#power:void' if o in VOID else o
    F['begin'] = [RUN, YES, G('execute if data BASE {begun:1b} run return run ') + say('I go on with the work that was cut off.'), G('data modify BASE begun set value 1b'), G('data modify BASE pack set value "@VERSION@"'), G('data modify UNDO odd set value []'), G('execute if data UNDO new run data modify UNDO odd set from UNDO new'), G('data remove UNDO new'),
                  '# one block of mine in every chunk before anything else changes there'] + ['execute if block %s %s run setblock %s %s' % (b3(c), pred(c), b3(c), CELL[c]) for c in WIT] + ['execute if score again power matches 1.. run return run ' + say('I find work of mine from before, but no record of it (was there a power cut?). I go on with it.'), say('The place is free. Now I build: the hall first, then the ladder way and the hilltop. This takes about half a minute. If the server stops meanwhile, type the line again: it goes on.')]
    prog = ['eyes'] + ['look_%d' % (i + 1) for i in range(len(LK))] + ['veh_%d' % (i + 1) for i in range(len(VP))] + ['things', 'judge', 'begin', 'seal']
    F['seal'] = [RUN, WORK, '# gravel right above something that is not a full block would fall in: it becomes stone, the undo puts it back'] + ['execute if block %s %s run setblock %s minecraft:stone' % (b3(c), bid(s), b3(c)) for c, s in sorted(LOOSE.items())]
    # ================================================================ start: the work
    def steps(name, lines):
        for i, q in enumerate(lines): F['%s_%d' % (name, i + 1)] = [RUN, WORK] + q
        return ['%s_%d' % (name, i + 1) for i in range(len(lines))]
    def putter(c, only=None): return 'execute if block %s %s run setblock %s %s%s' % (b3(c), only or pred(c), b3(c), CELL[c], '' if only and CLS[c] == 'last' else DATA.get(c, ''))          # a cell that is put back later comes empty
    HARD = {'machine', 'bound', 'lift_machine'}; group = collections.defaultdict(list); again = []
    for c in CELL: group[CLS[c]].append(c)
    for k in ORDER + LORDER:
        g = group.get(k, [])
        if not g: continue
        sg = -1 if k.endswith('dig') else 1; key = (lambda c: (bid(CELL[c]), c[1], c[2], c[0])) if k in HARD else (lambda c: (sg * c[1], c[2], c[0])); g = sorted(g, key=key); size = 60 if k in HARD else 130
        lines = []; mend = []
        cut = parts(g, size) if k not in ('machine', 'lift_machine') else [r for _, q in itertools.groupby(g, key=lambda c: bid(CELL[c])) for r in parts(list(q), size)]                    # one kind of machine at a time: the game loads each kind when it is set for the first time, all together was one tick of half a second
        for q in cut: lines.append([putter(c) for c in q]); mend.append([putter(c, '#power:open') for c in q])
        s = steps(k, lines); prog += s
        if not k.endswith('dig') and k not in ('plant',): again += steps('mend_' + k, mend)
        if k in ('solid', 'machine', 'liquid', 'plant'): prog += ['rest'] * 3
    F['rest'] = [RUN]
    mark = 'block %s components."minecraft:custom_data".power_join%%d' % b3(JSIGN); assert bid(CELL[JSIGN]).endswith('_wall_sign') and all(chunk(c) == chunk(JSIGN) for c, q in JOIN)
    F['join'] = [RUN, WORK] + ['execute if block %s #power:void run data modify storage power:base join%d set value 1b' % (b3(c), i) for i, (c, q) in enumerate(JOIN)] + ['# the same note lies in the sign beside them: land and sign are saved together, so after a power cut I still know whether I set them']
    F['join'] += ['execute if block %s #power:void run data modify %s set value 1b' % (b3(c), mark % i) for i, (c, q) in enumerate(JOIN)] + ['execute if block %s #power:void run setblock %s %s' % (b3(c), b3(c), q) for c, q in JOIN] + ['execute if data %s run data modify storage power:base join%d set value 1b' % (mark % i, i) for i in range(len(JOIN))]; prog.append('join'); again.append('join')
    if LIFTS:
        F['lift/look'] = ['# do the cabins hang on their ropes? (at which floor they stand does not matter: somebody may be riding)', sc('lift', 1)] + [fn('lift/look' + l['key'] if l['key'] else 'lift/look_hall') for l in LIFTS]; F['lift4'] = [RUN, '# the server script hangs each cabin on its rope and lets it ride once past all stops; then its marker gets the second tag. Wait for all of them, 75 seconds at most', add('lwait'), fn('lift/look')]
        for l in LIFTS:
            k, q, box = l['key'], l['J'], l['box']; own = 'cabin%s' % k; me = k or '_hall'; good = 'lift%s' % me; ok = G('execute unless data BASE {%s:1b} run return fail' % own)
            cond = [right(v) for v in q['check']['each_must_be_true'] if 'powering=' not in v and 'open=' not in v]; cnt = [(right(v['command']), v['is']) for v in q['check'].get('count_must_be', [])]; mark = 'execute unless entity @e[type=minecraft:marker,tag=%s,' + sel(box) + '] run ' + sc(good, 0)
            F['lift/look' + me] = [sc(good, 1), mark % l['tag']] + [v.replace('execute if ', 'execute unless ', 1) + ' run ' + sc(good, 0) for v in cond] + [t for v, n in cnt for t in ('execute store result score cabins power run ' + v, 'execute unless score cabins power matches %d run %s' % (n, sc(good, 0)))] + ['execute if score %s power matches 0 run %s' % (good, sc('lift', 0))]
            F['lift/clear' + me] = [ok] + [right(v) for v in q['repair']['commands']]; F['lift/cabin' + me] = [ok] + ['setblock %s %s%s' % (b3(c), *l['cabin'][c]) for c in (tuple(r[:3]) for r in q['cabin'])]; F['lift/hang' + me] = [ok] + [right(v['command']) for v in q['entities']] + [G('data remove BASE ' + own)]
            F['lift/again' + k] = ['# typed by the server script when a power cut has eaten the cabin', G('execute unless data BASE {done:1b} run return fail'), G('execute if data BASE {run:1b} run return fail'), G('data modify BASE %s set value 1b' % own), fn('lift/clear' + me), 'schedule function power:lift/two%s 2t replace' % me]; F['lift/two' + me] = [ok, fn('lift/cabin' + me), 'schedule function power:lift/hang%s 2t replace' % me]
            there = 'execute if score %s power matches 1 run return 0' % good
            F['lift1' + me] = [RUN, WORK, sc('lwait', 0), sc('lift', 1), fn('lift/look' + me), there, G('data modify BASE %s set value 1b' % own), fn('lift/clear' + me)]; F['lift2' + me] = [RUN, WORK, there, fn('lift/cabin' + me)]; F['lift3' + me] = [RUN, WORK, there, fn('lift/hang' + me)]
            F['lift4'] += [(mark % 'usmb_lift_ok').replace(sc(good, 0), sc('lift', 0)), 'execute if score lwait power matches 30 if score lift power matches 0 if entity @e[type=create:stationary_contraption,%s] run ' % sel(box) + say('The lift %s makes its first ride past both stops, all by itself. This takes about half a minute.' % ('from the Great Hall to the hilltop' if k else 'from the machine hall to the turbines'))]
        F['lift4'] += ['execute if score lift power matches 0 if score lwait power matches ..750 run scoreboard players remove step power 1']
        up = ['lift%d%s' % (n, l['key'] or '_hall') for n in (1, 2, 3) for l in LIFTS] + ['rest', 'lift4']; prog += up; again += up
    F['no_lift'] = [RUN, say('PROBLEM: a lift does not hang on its rope. The file oil_start.js on the server is missing or older than this pack, or the start was too slow. Type /function power:start again. If this line comes a second time, tell Claude.')]
    # ================================================================ start: look at everything again, then: does it run?
    def ask(c):
        s = CELL[c]
        if CLS[c].endswith('dig'): return 'execute unless block %s #power:void unless block %s #power:self run %s' % (b3(c), b3(c), fn('miss') + at(c))
        return 'execute unless block %s %s run %s' % (b3(c), firm(s), fn('miss') + at(c))
    CK = parts([ask(c) for c in sorted(CELL, key=lambda c: (c[1], c[2], c[0])) if c not in MOVING] + ['execute unless block %s %s run %s' % (b3(c), '#power:joined%d' % i if NEXT else bid(q), fn('miss') + at(c)) for i, (c, q) in enumerate(JOIN)], 1100)
    for i, q in enumerate(CK): F['chk_%d' % (i + 1)] = [RUN] + q + [add('looks')]
    F['count'] = [RUN, sc('miss', 0), sc('looks', 0), sc('dat', 0), sc('works', 0), sc('twait', 0)]; F['miss'] = [RUN, add('miss'), '$execute if score miss power matches ..5 run ' + say('This place is not as planned: $(x) $(y) $(z).')]
    WANT = {c: DATA[c] for c in DATA if WHAT[c] in ('crusher', 'gas maker', 'water splitter', 'gas tank', 'breaker', 'gas switch', 'bamboo way', 'battery port store', 'battery port socket')}
    WANT = {c: '{%s}' % ','.join(re.findall(r'component_config:\{[^{}]*\}|dump_right:2|active_state:1b|redstone:1b|connection:\[[^\]]*\]', v)) for c, v in WANT.items()}
    WANT_.update(WANT); F['data'] = [RUN] + ['execute if block %s %s unless data block %s %s run %s' % (b3(c), bid(CELL[c]), b3(c), WANT[c], fn('nodata') + at(c)) for c in sorted(WANT)]
    F['nodata'] = [RUN, add('dat'), '$execute if score dat power matches ..3 run ' + say('The machine at $(x) $(y) $(z) has not the settings that I gave it.')]
    F['try'] = [RUN, '# the first lamp of the charge row burns = the battery is one piece, holds energy and is read. At most 20 seconds', add('twait'), 'execute if block %s minecraft:redstone_lamp[lit=true] run %s' % (b3(LAMP1), sc('works', 1)), 'execute if score works power matches 0 if score twait power matches ..200 run scoreboard players remove step power 1']
    prog += ['rest'] * 5 + ['count'] + ['chk_%d' % (i + 1) for i in range(len(CK))] + ['data', 'try', 'fin']
    ok3 = 'if score miss power matches 0 if score dat power matches 0 if score lift power matches 1 if score works power matches 1'
    F['fin'] = [RUN, 'execute unless score looks power matches %d run return run %s' % (len(CK), fn('no_look')), 'execute if score miss power matches 1.. run ' + fn('problem'), 'execute if score dat power matches 1.. run ' + fn('no_data'), 'execute if score lift power matches 0 run ' + fn('no_lift'), 'execute if score works power matches 0 run ' + fn('no_work'), 'execute %s run return run %s' % (ok3, fn('good')), fn('end')]
    F['problem'] = [RUN, G('execute store result BASE at.n int 1 run scoreboard players get miss power'), fn('problem2') + G(' with BASE at')]; F['problem2'] = [RUN, '$' + say('PROBLEM: $(n) places are not as planned. Type /function power:start again. If this line comes a second time, send it to Claude.')]
    F['no_data'] = [RUN, G('execute store result BASE at.n int 1 run scoreboard players get dat power'), fn('no_data2') + G(' with BASE at')]; F['no_data2'] = [RUN, '$' + say('PROBLEM: machines that have not got their settings: $(n). Type /function power:start again. If this line comes a second time, send it to Claude.')]
    F['no_work'] = [RUN, say('PROBLEM: the battery does not answer (its first lamp is dark). Type /function power:start again. If this line comes a second time, send it to Claude.')]
    F['good'] = [RUN, G('data modify BASE done set value 1b'), say('Done. The power station runs. Self-check passed: all %d places are as planned, the battery answers.' % len(CELL)), say('To look at it: /function power:look. To take it away again: /function power:undo.'), say('Now type /save-all flush and wait for "Saved the game".'), fn('end')]
    # ================================================================ typed again on the finished station: what is missing comes back, what you changed stays
    calm = [c for c in CELL if not CLS[c].endswith('dig') and CLS[c] != 'plant' and c not in MOVING and bid(CELL[c]) not in OPEN]
    GP = parts(['execute if block %s #power:open run %s' % (b3(c), fn('hole') + at(c)) for c in sorted(calm, key=lambda c: (c[1], c[2], c[0]))] + ['execute if block %s #power:void run %s' % (b3(c), fn('hole') + at(c)) for c, q in JOIN if NEXT], 1300)
    for i, q in enumerate(GP): F['gap_%d' % (i + 1)] = [RUN] + q
    F['hole'] = [RUN, add('gap'), '$execute if score gap power matches ..5 if score yes power matches 0 run ' + say('A block of the power station is missing at $(x) $(y) $(z).')]
    by = collections.defaultdict(list)                                       # the record can be saved while a part of the land is not (power cut): twelve places in every chunk that all hold the very block of the old land = this chunk was never saved
    for c in CELL:
        if kin(bid(OLD[c])) != kin(bid(CELL[c])) and bid(OLD[c]) not in OPEN and bid(OLD[c]) not in GREEN and c not in SHAFTAIR: by[chunk(c)].append(c)
    F['lost'] = [RUN, sc('lost', 0)]
    for k in sorted(MINE):
        q = sorted(by.get(k, []), key=lambda c: (hashlib.md5(('%d %d %d' % c).encode()).hexdigest())); kinds = {}
        if not q: q = sorted([c for c in CELL if chunk(c) == k and bid(OLD[c]) != bid(CELL[c]) and not CLS[c].endswith('dig')], key=lambda c: (hashlib.md5(('%d %d %d' % c).encode()).hexdigest()))
        if not q: continue
        for c in q: kinds.setdefault(bid(OLD[c]), c)
        q = list(dict.fromkeys(list(kinds.values()) + q))[:12]; F['lost'] += [sc('same', 0)] + ['execute if block %s %s run %s' % (b3(c), kin(bid(OLD[c])), add('same')) for c in q] + ['execute if score same power matches %d run %s' % (len(q), add('lost'))]
    F['lost'] += ['execute if score lost power matches 0 run return 0', G('data remove BASE done'), G('data modify BASE job set value "start"'), sc('step', 1), say('A part of the power station is not there: it was never saved (was there a power cut?). I go on with the work.')]
    if LIFTS: F['lift0'] = [RUN, fn('lift/look'), 'execute if score lift power matches 0 run ' + say('The cabin of a lift is not in its place. I set it anew.')]
    F['holes'] = [RUN, 'execute if score gap power matches 0 if score lift power matches 1 run return run ' + fn('whole'), 'execute if score gap power matches 0 run return run ' + sc('yes', 1), G('execute store result BASE at.n int 1 run scoreboard players get gap power'), fn('holes2') + G(' with BASE at'), sc('yes', 1), sc('gap', 0)]
    F['holes2'] = [RUN, '$' + say('Blocks of the power station that are missing: $(n). I put them back now. Everything else stays as it is, also what you have changed.')]; F['whole'] = [RUN, say('All is there. Nothing to do.'), fn('end')]
    F['healed'] = [RUN, 'execute if score lift power matches 0 run return run ' + fn('unhealed'), 'execute if score gap power matches 0 run ' + say('Done. The power station is whole again.'), 'execute if score gap power matches 1.. run ' + say('PROBLEM: some blocks do not stay in their places. Type /function power:start again. If this line comes a second time, send it to Claude.'), fn('end')]
    F['unhealed'] = [RUN, fn('no_lift'), fn('end')]
    pa = ['rest', 'lost'] + ['gap_%d' % (i + 1) for i in range(len(GP))] + (['lift0'] if LIFTS else []) + ['holes'] + again + ['rest'] * 5 + ['gap_%d' % (i + 1) for i in range(len(GP))] + ['healed']
    # ================================================================ undo
    ul = []
    for c in sorted(CELL, key=lambda c: (c[1], c[2], c[0])):
        if c in SHAFTAIR: continue
        n, o = bid(CELL[c]), bid(OLD[c]); mine_ = '' if n == AIR else 'unless block %s %s ' % (b3(c), kin(n))
        if (ZONE[c] == 'hall' or o not in NATURE) and o not in VOID and o != n: mine_ += 'unless block %s %s ' % (b3(c), kin(o))                                                    # the old block is there again already (an undo that was cut off): that is not a thing of yours
        ul.append('execute %sunless block %s %s unless block %s #power:self run %s' % (mine_, b3(c), '#power:void' if ZONE[c] == 'hall' else '#power:free', b3(c), fn('uodd') + at(c)))
    UL = parts(ul, 1100); pu = ['ueyes']
    F['ueyes'] = [RUN, sc('foreign', 0), sc('test', 1)] + [fn('uodd') + at(c) for c in ALIEN] + [sc('test', 0), 'execute if score foreign power matches %d run ' % len(ALIEN) + sc('eyes', 1), sc('foreign', 0)]
    for i, q in enumerate(UL): F['ulook_%d' % (i + 1)] = [RUN] + q + [add('looks')]; pu.append('ulook_%d' % (i + 1))
    F['uodd'] = [RUN, add('foreign'), 'execute if score test power matches 1 run return 0', '$execute if score foreign power matches ..6 run ' + say('This block is yours, I leave it where it is: $(x) $(y) $(z).')]
    pu += ['veh_%d' % (i + 1) for i in range(len(VP))] + ['things', 'ujudge']
    F['ujudge'] = [RUN, 'execute if score veh power matches 1.. run return run ' + fn('no_vehicle'), 'execute if score things power matches 1.. run return run ' + fn('no_things'), 'execute unless score looks power matches %d run return run %s' % (len(UL), fn('no_look')),
                   'execute unless score vrows power matches %d run return run %s' % (len(VP), fn('no_look')), 'execute unless score eyes power matches 1 run return run ' + fn('no_look'), sc('yes', 1), G('data remove BASE done')]
    def usteps(name, lines):
        for i, q in enumerate(lines): F['%s_%d' % (name, i + 1)] = [RUN, WORK, YES] + q
        return ['%s_%d' % (name, i + 1) for i in range(len(lines))]
    F['udrive'] = [RUN, WORK, YES] + ['execute if data storage power:base {join%d:1b} if block %s %s %srun setblock %s minecraft:air' % (i, b3(c), bid(q), 'unless block %s %s ' % (b3(BEHIND[i][0]), BEHIND[i][1]) if NEXT else '', b3(c)) for i, (c, q) in enumerate(JOIN)] + ['data remove storage power:base join%d' % i for i in range(len(JOIN))] + ['# things that lie there go out to the street; what is in my hoppers is not dropped'] + ['tp @e[type=minecraft:item,%s] %.1f %.1f %.1f' % ((sel(b),) + DROP) for b in BOXES] + ['execute if block %s minecraft:hopper run data modify block %s Items set value []' % (b3(c), b3(c)) for c in sorted(CELL) if bid(CELL[c]) == M + 'hopper'] + [right(v) for l in LIFTS for v in l['J']['undo']['commands']]; pu.append('udrive')
    # what stands on or hangs on something goes first, then machines, then everything else turns straight into what was there. A place whose old block was a plant, a leaf or a log comes last, from below
    soft = lambda c: bid(OLD[c]) in GREEN or bid(OLD[c]) in LOGS; rank = {'small': 0, 'lift_small': 0, 'liquid': 0, 'lift_liquid': 0, 'plant': 0, 'bound': 1, 'machine': 1, 'lift_machine': 1}
    to = lambda c: AIR if soft(c) else OLD[c]
    un = lambda c: 'execute if block %s %s run setblock %s %s' % (b3(c), kin(bid(CELL[c])), b3(c), to(c))
    lines = []
    for k in (0, 1, 2):
        g = sorted((c for c in CELL if rank.get(CLS[c], 2) == k and not CLS[c].endswith('dig')), key=lambda c: (k == 1 and bid(CELL[c]), -c[1] if k < 2 else c[1], c[2], c[0])); lines += [[un(c) for c in q] for q in parts(g, 60 if k == 1 else 130)]
    self_ = sorted({c for c in CELL if CLS[c].endswith('dig') or CLS[c] in ('plant', 'bound')} | GROW); lines += [['# what my machines made or moved'] + ['execute if block %s #power:self run setblock %s minecraft:air' % (b3(c), b3(c)) for c in q] for q in parts(self_, 400)]
    pu += usteps('utake', lines)
    fillup = [c for c in sorted(CELL, key=lambda c: (soft(c), c[1], c[2], c[0])) if bid(OLD[c]) not in VOID]
    pu += usteps('uback', [['execute if block %s #power:%s run setblock %s %s' % (b3(c), 'open' if ZONE[c] == 'hall' else 'green', b3(c), OLD[c]) for c in q] for q in parts(fillup, 220)])
    if LOOSE: pu += usteps('uopen', [['# the gravel that I held'] + ['execute if block %s minecraft:stone run setblock %s %s' % (b3(c), b3(c), s) for c, s in sorted(LOOSE.items())]])
    if LEAVES: pu += usteps('uleaves', [['# leaves of the bushes whose logs I had taken: they had decayed'] + ['execute if block %s #power:void run setblock %s %s' % (b3(c), b3(c), q) for c, q in sorted(LEAVES.items(), key=lambda t: (int(props(t[1])['distance']), t[0]))]])
    if GRASS: pu += usteps('ugrass', [['execute if block %s minecraft:dirt run setblock %s %s' % (b3(c), b3(c), s) for c, s in sorted(GRASS.items())]])
    F['uitems'] = [RUN, YES, '# what fell out goes to the street', 'execute store result score items power if entity @e[type=minecraft:item,%s]' % sel(HALL)] + ['tp @e[type=minecraft:item,%s] %.1f %.1f %.1f' % ((sel(b),) + DROP) for b in BOXES]
    pu += ['uitems']
    F['unote'] = [RUN, YES, '# what was different from my copy on the day of the work', G('execute unless data UNDO odd[0] run return 0'), add('notes'), G('data modify BASE at set from UNDO odd[0]'), fn('unote2') + G(' with BASE at'), G('data remove UNDO odd[0]'), 'execute if score notes power matches ..4000 run ' + fn('unote')]
    F['unote2'] = [RUN, YES, '$execute if block $(x) $(y) $(z) #power:wood run setblock $(x) $(y) $(z) $(b)']
    T['block/earth'] = tag([M + 'grass_block', M + 'dirt'])
    UC = parts(['execute unless block %s %s run %s' % (b3(c), '#power:void' if bid(OLD[c]) in VOID else '#power:green' if soft(c) and bid(OLD[c]) in GREEN else '#power:earth' if bid(OLD[c]) in (M + 'grass_block', M + 'dirt') else bid(OLD[c]), add('left')) for c in sorted(CELL, key=lambda c: (c[1], c[2], c[0]))], 1300)
    F['ucount'] = [RUN, sc('left', 0), sc('looks', 0)]; pu.append('ucount')
    for i, q in enumerate(UC): F['uchk_%d' % (i + 1)] = [RUN] + q + [add('looks')]; pu.append('uchk_%d' % (i + 1))
    pu += ['unote', 'ufin']
    F['ufin'] = [RUN, YES, 'execute unless score looks power matches %d run return run %s' % (len(UC), fn('no_look')), 'scoreboard players operation bad power = foreign power', 'scoreboard players operation left power -= bad power', G('execute store result BASE at.n int 1 run scoreboard players get left power'), G('execute store result BASE at.k int 1 run scoreboard players get bad power'), G('execute store result BASE at.i int 1 run scoreboard players get items power'),
                 'execute if score left power matches 1.. run ' + fn('ubad') + G(' with BASE at'), 'execute unless score left power matches 1.. if score bad power matches 0 run ' + say('Done. The power station is gone. Hall and hill are as they were before, block for block.'), 'execute unless score left power matches 1.. if score bad power matches 1.. run ' + say('Done. The power station is gone. Everything else is as it was before, block for block.'),
                 'execute if score bad power matches 1.. run ' + fn('ukept') + G(' with BASE at'), 'execute if score items power matches 1.. run ' + fn('ulay') + G(' with BASE at'), say('Now type /save-all flush and wait for "Saved the game".'), '# the record goes last', G('data remove UNDO odd')] + [G('data remove BASE ' + k) for k in ('begun', 'done', 'pack')] + [fn('end')]
    F['ubad'] = [RUN, '$' + say('Done, but $(n) places are not as they were before. Send this line to Claude.')]; F['ukept'] = [RUN, '$' + say('Places with something of yours that I left alone: $(k). They are named above.')]
    F['ulay'] = [RUN, '$' + say('$(i) things that lay there lie now on the works street in front of the hall (%d %d %d).' % (DROP[0] - .5, DROP[1], DROP[2] - .5))]
    # ================================================================ look
    LOOKS = [(-1267.5, 69, 4797.5, -40, 5, 'the machine hall with the power station'), (-1253.5, 69, 4803.5, 0, 5, 'the gas maker and the generators'), (-1257.5, 69, 4804.5, 0, 10, 'the main switch'), (-1249.5, 69, 4788.5, 180, 10, 'the sockets for your machines'), (-1244.5, 77, 4806.5, 60, 25, 'the upper walkway'), (-1241.5, 108, 4847.5, 0, 0, 'the wind turbines and the sun panels')]
    keys = [l['key'] for l in LIFTS]
    if '' in keys: LOOKS.insert(5, (-1240.5, 69, 4842.5, 35, 5, 'the lift up to the wind turbines'))
    if '_hill' in keys: LOOKS.append((-1252.5, 69, 4940.5, -90, 5, 'the lift from the Great Hall up to the hilltop'))
    for x, y, z, *_ in LOOKS:
        for d in (0, 1): c = (int(x // 1), y + d, int(z // 1)); assert bid(CELL.get(c, L.at(*c))) in VOID, ('no free place to stand', c, CELL.get(c))
        c = (int(x // 1), y - 1, int(z // 1)); assert bid(CELL.get(c, L.at(*c))) not in OPEN, ('no floor', c)
    F['look'] = [other + say('This works in the normal world only.'), 'execute unless entity @s[type=minecraft:player] run return run ' + say('A player has to type this in the game.'), G('execute unless data BASE {done:1b} run return run ') + say('There is no finished power station yet. Type /function power:start first.'),
                 'scoreboard objectives add power_look dummy', 'scoreboard players add @s power_look 1', 'execute if score @s power_look matches %d.. run scoreboard players set @s power_look 1' % (len(LOOKS) + 1)]
    for i, (x, y, z, r, p, t) in enumerate(LOOKS): F['look'] += ['execute if score @s power_look matches %d run tp @s %.1f %d %.1f %d %d' % (i + 1, x, y, z, r, p), 'execute if score @s power_look matches %d run tellraw @s "%s %s"' % (i + 1, P, 'Place %d of %d: %s. Type the line again for the next place.' % (i + 1, len(LOOKS), t))]
    # ================================================================ the three programs
    def program(p): return [RUN] + ['execute if score step power matches %d run return run %s' % (i, fn(q)) for i, q in enumerate(p, 2)] + ['# further than the last step: should never happen', fn('end')]
    F['steps_start'], F['steps_again'], F['steps_undo'] = program(prog), program(pa), program(pu)
    last = 2 + (max(prog.index('lift3' + (l['key'] or '_hall')) for l in LIFTS) if LIFTS else prog.index('count')); i = F['tick'].index('@FOLK@')
    F['tick'][i:i + 1] = [G('execute if data BASE {job:"undo"} if score step power matches 3.. run ') + fn('folk'), G('execute if data BASE {job:"start"} if score step power matches 3..%d run %s' % (last, fn('folk')))]
    INFO.update(grass=len(GRASS), cells=len(CELL), by=dict(collections.Counter(CLS.values())), zones=dict(collections.Counter(ZONE.values())), loose=len(LOOSE), chunks=len(CH), steps=(len(prog), len(pa), len(pu)), look=len(look), veh=len(V), data=len(WANT), witnesses=len(WIT), over=len(OVER), logs=LOGS)
    return F, T

def pack(F, T, version):
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
    def put(n, t): i = zipfile.ZipInfo(n, (2026, 12, 25, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, t)
    put('pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'Power station: /function power:start (%s)' % version}}) + '\n')
    for k in sorted(T): put('data/%s/tags/%s.json' % (NS, k), T[k])
    dang = ['createdeco:industrial_iron_sheet_metal', 'createdeco:industrial_iron_trapdoor']                                                      # colonists never step on these: the same list as in the factory pack (the two are merged by the game)
    put('data/minecolonies/tags/block/dangerousblocks.json', json.dumps({'replace': False, 'values': [{'id': q, 'required': False} for q in dang]}, indent=0) + '\n')
    for k in sorted(F): put('data/%s/function/%s.mcfunction' % (NS, k), '\n'.join(F[k]).replace('@VERSION@', version) + '\n')
    z.close(); return b.getvalue()
WORDS = {'start': '/function power:start', 'finished': r'\[Power\] Done\. The power station runs', 'the very last line': r'\[Power\] Now type /save-all flush', 'again, all there': r'\[Power\] All is there\. Nothing to do\.', 'again, something was missing': r'\[Power\] Done\. The power station is whole again\.', 'trouble': r'\[Power\] (STOPPED|PROBLEM|Not started)',
         'undo': '/function power:undo (twice within a minute)', 'undo asks first': 'Are you sure\\? Then type /function power:undo again', 'undo finished': r'\[Power\] Done\. The power station is gone', 'undo finished, but': r'\[Power\] Done, but', 'look': '/function power:look (each time the next place)',
         'player': 'anywhere in the normal world, but not in the machine hall (x -1264..-1241, z 4783..4828), not in the ladder way (x -1246..-1240, z 4829..4848) and not on the hilltop at x -1248..-1236, z 4837..4905; in the Great Hall not on the place of the lift, x -1255..-1244, z 4938..4942', 'chunks that stay loaded': [],
         'files that must go up together with it': ['oil_start.js (LIFT, it hangs the two cabins on their ropes; with the older file this pack says PROBLEM: a lift does not hang)'],
         'what /function power:start says, word for word, in this order': ['Started (pack @VERSION@). I load the land and look at it first; nothing is changed until I have seen everything.', 'The place is free. Now I build: the hall first, then the ladder way and the hilltop. This takes about half a minute. If the server stops meanwhile, type the line again: it goes on.',
             'The lift from the machine hall to the turbines makes its first ride past both stops, all by itself. This takes about half a minute.', 'The lift from the Great Hall to the hilltop makes its first ride past both stops, all by itself. This takes about half a minute.',
             'Done. The power station runs. Self-check passed: all %d places are as planned, the battery answers.' % len(CELL), 'To look at it: /function power:look. To take it away again: /function power:undo.', 'Now type /save-all flush and wait for "Saved the game".'],
         'typed again when all is there': ['The power station is built. I look at every block once more; this takes some seconds.', 'All is there. Nothing to do.'],
         **({'typed again after /function factory:undo (the two cables that join the station to the storage were the factory\'s and went with it)': ['The power station is built. I look at every block once more; this takes some seconds.'] + ['A block of the power station is missing at %d %d %d.' % c for c, q in JOIN] + ['Blocks of the power station that are missing: 2. I put them back now. Everything else stays as it is, also what you have changed.', 'Done. The power station is whole again.']} if NEXT else {}),
         'typed again after a stop or a power cut': ['Started (pack @VERSION@). I load the land and look at it first; nothing is changed until I have seen everything.', 'I go on with the work that was cut off.   (or: I find work of mine from before, but no record of it (was there a power cut?). I go on with it.)', 'then as above from the lifts on'],
         'the undo': ['This takes the whole power station away and puts back what was there before. Blocks and machines that you added stay where they are.', 'The energy in the battery, the bamboo, the gas and the by-product are lost. Are you sure? Then type /function power:undo again within a minute.', 'Taking the power station away (pack @VERSION@). Please stay out of it until I say Done.', 'Done. The power station is gone. Hall and hill are as they were before, block for block.', 'Now type /save-all flush and wait for "Saved the game".']}
def make():
    """(the zip, its mark, the functions)"""
    F, T = build(); version = hashlib.sha256(json.dumps([F, T], sort_keys=True).encode()).hexdigest()[:10]; return pack(F, T, version), version, F


def beside(out, version, data):
    """the pack and what the release test program (scripts/release_round) wants beside it, always written together"""
    os.makedirs(out, exist_ok=True); sha = lambda b: hashlib.sha256(b).hexdigest(); flat = lambda v: json.dumps(v, separators=(',', ':')).encode()
    lev = [{'name': 'main switch of the sockets (handle down = no power in the socket wall)', 'x': -1257, 'y': 71, 'z': 4809, 'on': 'false', 'after the first build': 'on'}, {'name': 'gas stop (handle down = the generators get no gas)', 'x': -1251, 'y': 72, 'z': 4811, 'on': 'false', 'after the first build': 'on'}]; assert all(bid(CELL[q['x'], q['y'], q['z']]) == M + 'lever' for q in lev)
    words = json.loads(json.dumps(WORDS).replace('@VERSION@', version)); chat = lambda t: t if t.startswith('then as') else P + ' ' + t; words.update({k: [chat(t) for t in v] for k, v in words.items() if isinstance(v, list) and v and k.startswith(('what /', 'typed again', 'the undo'))})
    fix = lambda c: DATA[c] if '_sign' in CELL[c] else WANT_.get(c)                # what never changes by itself: signs, and the side settings of the machines
    row = lambda c, q: [*c, bid(q)] + ([fix(c)] if fix(c) else [])
    files = {'power_pack.zip': data,
             'power_cells.json': flat({'pack': version, 'new': [row(c, s) for c, s in sorted(CELL.items())] + [[*c, bid(s)] for c, s in JOIN], 'touched': [list(c) for c in sorted(set(CELL) | set(LOOSE) | set(GRASS) | set(LEAVES) | {c for c, s in JOIN})], 'moving': [list(c) for c in sorted(MOVING)]}),
             'levers.json': json.dumps(lev, indent=0).encode(), 'words.json': json.dumps(words, indent=1).encode(), 'oil_start.js': pathlib.Path(HERE, '..', 'factory', 'oil_start.js').read_bytes()}
    files['SHA256.txt'] = ''.join('%s  %s\n' % (sha(b), n) for n, b in files.items()).encode() + ('pack %s, inputs: %s\n' % (version, ', '.join('%s %s' % (n, sha(flat(q))[:12]) for n, q in [('power', J)] + [(l['name'], l['J']) for l in LIFTS]))).encode()
    for n, b in files.items(): pathlib.Path(out, n).write_bytes(b)


def main(args):
    data, version, F = make()
    if '--ready' in args: beside(args[args.index('--ready') + 1], version, data)
    else:
        out = next((a for a in args if not a.startswith('--')), ZIP)
        with open(out + '.new', 'wb') as f: f.write(data)
        os.replace(out + '.new', out); print(out)
    if '--record' in args: L.save(HERE + '/oldland.json', 'the land before the power station and its two lifts, copy of the world of 2026-12-24, 10:12 PM Pacific; only what scripts/power reads; made by power_pack.py --record')
    print('pack %s, %d bytes, sha256 %s' % (version, len(data), hashlib.sha256(data).hexdigest())); print(INFO); print('functions %d, lines %d, longest line in the chat %d' % (len(F), sum(map(len, F.values())), max(LONG)))
    print('places where a lift takes the place of something else: %d' % len(OVER))


if __name__ == '__main__': main(sys.argv[1:])
