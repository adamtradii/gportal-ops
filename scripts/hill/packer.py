#!/usr/bin/env python3
"""packer.py - from the finished world to the datapack: the difference as fill commands in a safe order, many small scheduled steps, and the run framework
(driver, loading, guards, self-check, release) taken over from the airbase pack's generator (terra/gen2.py), which is proven in six lab runs.

Order of the commands: first of all, in ONE step (one tick), every sand and gravel cell of the mask becomes stone: much of it hangs over natural caves and would fall as soon as
a neighbour changes. Then 0 the plants that stand in changed cells (a plant whose ground goes first would pop off and lie about as seeds), 1 everything that becomes solid where air, water, lava, sand, gravel or plants are today (so nothing can flow or fall later), 2 the digging from the top
down, 3 stone into finished blocks (floor, walls, roof), 4 the small things that need a neighbour (slabs, stairs, chains, lamps, doors, signs).
Water and lava that become a small thing (4, 5) are turned into stone in phase 1 already, or they would flow as soon as the rock beside them is dug away.
Every cell is written by exactly one final block (only plants are cleared before, and these soft cells filled) and every fill only replaces an explicit list of blocks (`replace #hill:nat` = natural blocks that stand in the changed cells,
`replace #hill:rub` = the cobblestone plugs and the ruined cellar), so a second pass over a half finished world gives the same result and nothing else is ever overwritten."""
from hilllib import *

NS = 'hill'; SAY = '[Hill]'
OBJ, OBJ_RUN, OBJ_FL = 'hil', 'hil_run', 'hil_fl'
STO = NS + ':base'
FLAG = NS + ':state'                                    # done = 1b: the hill is finished (read by the colony pack; set with the Done message, removed by reset)
F = lambda n: NS + ':' + n
GAP = 6                                                   # ticks between two steps
BUDGET = dict(cells=9000, volume=400000, cmds=420)
SMALL = re.compile(r'(_slab|_stairs|_wall|_bars|_pane|_fence|_fence_gate|_door|_trapdoor|chain|lantern|_button|lever|ladder|_sign|torch|_carpet|_rod|rail|candle|iron_bars|flower_pot|_pressure_plate|_banner|grass|fern)$')


def phase_of(v, T, B, ch):
    """number of the phase (1..5) of every changed cell"""
    k = v.cls(); name = [base(q).split(':')[1] for q in v.states]
    full_lamp = {'sea_lantern', 'jack_o_lantern'}
    small = np.array([bool(SMALL.search(n)) and n not in full_lamp and n not in ('grass_block',) and not n.endswith('concrete') for n in name]); isair = k == C_AIR
    soft_before = np.isin(k, [C_AIR, C_WATER, C_LAVA, C_OTHERFLUID, C_GRAV, C_PLANT])
    p = np.zeros(T.shape, np.uint8); t, b = T[ch], B[ch]
    late = np.array([n.endswith(('_door', '_sign', '_button', 'torch', '_carpet')) or n in ('lantern', 'lever', 'short_grass', 'fern') for n in name])
    q = np.where(isair[t], 2, np.where(late[t], 5, np.where(small[t], 4, np.where(soft_before[b], 1, 3)))); p[ch] = q
    return p


class Compiled:
    pass


def compile_commands(v, rubble, log=print, inside=None):
    """v.B -> v.T as [(phase, command, cells changed, volume, box)]. rubble = mask of cells that hold cobblestone or old planks and may be replaced"""
    T, B = v.T, v.B; ch = T != B; names = [base(q) for q in v.states]; k = v.cls()
    built = np.isin(k[B], [C_BUILT, C_SOFT]) & ch; bad = built & ~rubble
    if bad.any(): raise SystemExit('a changed cell holds something built: %s' % [(p_, v.was(*p_)) for p_ in v.pos(bad)[:10]])
    ph = phase_of(v, T, B, ch); out = []; flt = np.where(built, 1, 0).astype(np.uint8)
    # block ids whose tag they belong to
    nat = sorted({names[i] for i in np.unique(B[ch & ~built])} | {'minecraft:air', 'minecraft:cave_air', 'minecraft:stone', 'minecraft:dirt', 'minecraft:grass_block', 'minecraft:water'})
    # the live world may have moved on a little since the copy (grass that spread, a fallen leaf): natural blocks that stand close to the work are on the list too
    wild = np.isin(k, [C_AIR, C_WATER, C_GROUND, C_GRAV, C_PLANT, C_LEAF, C_LOG]); extra = sorted({names[i] for i in np.unique(B[grow(ch, 3)]) if wild[i]} - set(nat)); nat = sorted(set(nat) | set(extra)); log('natural blocks near the work, also replaced: %s' % ' '.join(extra))
    rub = sorted({names[i] for i in np.unique(B[ch & built])})
    be = getattr(v, 'nbt', {}); single = np.zeros(T.shape, bool)
    for (x, y, z), nb in sorted(be.items()):                 # signs: one command each, with the text
        q = (y - v.y0, z - v.z0, x - v.x0)
        if ch[q]: single[q] = True; out.append((5, 'fill %d %d %d %d %d %d %s%s replace #%s' % (x, y, z, x, y, z, v.states[T[q]], nb, F('rub' if flt[q] else 'nat')), 1, 1, [x, y, z, x, y, z]))
    def exact(need, ph_, st_, tag_):
        """boxes that cover exactly the cells of need"""
        if not need.any(): return 0
        yy, zz, xx = np.nonzero(need); y0, z0, x0 = yy.min(), zz.min(), xx.min(); sl = (slice(y0, yy.max() + 1), slice(z0, zz.max() + 1), slice(x0, xx.max() + 1))
        for a in boxes_for(need[sl], need[sl]):
            c = [int(q_) for q_ in (a[2] + x0 + v.x0, a[0] + y0 + v.y0, a[1] + z0 + v.z0, a[5] + x0 + v.x0, a[3] + y0 + v.y0, a[4] + z0 + v.z0)]; n = (a[3] - a[0] + 1) * (a[4] - a[1] + 1) * (a[5] - a[2] + 1)
            out.append((ph_, 'fill %d %d %d %d %d %d %s replace #%s' % (*c, st_, F(tag_)), n, n, c))
        return int(need.sum())
    # sand and gravel: all of it at once, before anything else is touched
    loose = exact(ch & (k[B] == C_GRAV), -1, 'minecraft:stone', 'gra');      # only where sand or gravel really is: on a finished hill this step does nothing
    log('sand and gravel in the mask, turned to stone in the first step: %d cells, %d commands' % (loose, len([1 for q in out if q[0] == -1])))
    # plants next
    solidpl = np.isin(np.array([n.split(':')[1] for n in names]), ['pumpkin', 'carved_pumpkin', 'jack_o_lantern', 'melon'])      # whole blocks: nothing pops there
    plb, plt_ = (k[B] == C_PLANT) & ~solidpl[B], (k[T] == C_PLANT) & ~solidpl[T]; need = ch & plb; pla = sorted({names[i] for i in np.unique(B[need])}); air = v.states[v.id(AIR)]
    exact(need, 0, air, 'pla')
    # water and lava whose final block comes late: stone until then
    exact(ch & np.isin(k[B], [C_WATER, C_LAVA, C_OTHERFLUID]) & np.isin(ph, [4, 5]), 1, 'minecraft:stone', 'wet')
    for p_ in (1, 2, 3, 4, 5):
        for f_ in (0, 1):
            m = ch & (ph == p_) & (flt == f_) & ~single
            if not m.any(): continue
            yy, zz, xx = np.nonzero(m); sts = T[yy, zz, xx]
            for st in np.unique(sts):
                q = sts == st; y0, z0, x0 = yy[q].min(), zz[q].min(), xx[q].min(); y1, z1, x1 = yy[q].max(), zz[q].max(), xx[q].max(); sl = (slice(y0, y1 + 1), slice(z0, z1 + 1), slice(x0, x1 + 1))
                need = m[sl] & (T[sl] == st); stn = v.states[st]
                for a in boxes_for(need, need):                              # only cells of the mask: a fill never even covers a cell that is not ours
                    c = [a[2] + x0 + v.x0, a[0] + y0 + v.y0, a[1] + z0 + v.z0, a[5] + x0 + v.x0, a[3] + y0 + v.y0, a[4] + z0 + v.z0]; n = int(need[a[0]:a[3] + 1, a[1]:a[4] + 1, a[2]:a[5] + 1].sum())
                    vol = (a[3] - a[0] + 1) * (a[4] - a[1] + 1) * (a[5] - a[2] + 1); nb = ''
                    out.append((p_, 'fill %d %d %d %d %d %d %s%s replace #%s' % (*c, stn, nb, F('rub' if f_ else 'nat')), n, vol, c))
    # the broom: sand or gravel that lies in the free space of the finished halls at the end, whatever brought it there (these cells may lie beside the mask, so only loose blocks are taken)
    if inside is not None: exact(inside & (T == v.id(AIR)), 6, air, 'loo'); log('broom over the halls: %d commands' % len([1 for q in out if q[0] == 6]))
    log('commands: %s; cells changed %d' % ({p_: sum(1 for q in out if q[0] == p_) for p_ in (-1, 0, 1, 2, 3, 4, 5)}, int(ch.sum())))
    C = Compiled(); C.cmds = out; C.nat = nat; C.rub = rub; C.pla = pla; C.changed = ch; C.phase = ph
    return C


def steps_of(cmds):
    """packs the commands into steps: phase by phase, digging from the top down, everything else area by area"""
    steps = []
    for p_ in (-1, 0, 1, 2, 3, 4, 5, 6):
        q = [c for c in cmds if c[0] == p_]
        if p_ == 2: q.sort(key=lambda c: (-c[4][4], c[4][2] >> 5, c[4][0] >> 5, c[4][2], c[4][0]))
        elif p_ == 5: q.sort(key=lambda c: (0 if 'half=lower' in c[1] else 1, c[4][1], c[4][2], c[4][0]))
        else: q.sort(key=lambda c: (c[4][2] >> 5, c[4][0] >> 5, c[4][1], c[4][2], c[4][0]))
        cur, n, vol = [], 0, 0; i = 0
        def flush():
            nonlocal cur, n, vol, i
            if cur: steps.append(('%s%d' % ('gpabcdew'[p_ + 1], i), cur, n, vol)); i += 1
            cur, n, vol = [], 0, 0
        for c in q:
            if cur and p_ not in (-1, 6) and (n + c[2] > BUDGET['cells'] or vol + c[3] > BUDGET['volume'] or len(cur) >= BUDGET['cmds']): flush()
            cur.append(c[1]); n += c[2]; vol += c[3]
        flush()
    return steps


# ------------------------------------------------------------------ entities: lists taken over from the airbase pack
ANIMALS = ['minecraft:' + k_ for k_ in ('allay armadillo bee camel cat chicken cow donkey fox frog goat horse llama mooshroom mule ocelot panda parrot pig polar_bear rabbit sheep '
           'skeleton_horse sniffer trader_llama turtle wandering_trader wolf zombie_horse bat').split()] + ['goblintraders:goblin_trader', 'goblintraders:vein_goblin_trader'] + ['livingthings:' + k_ for k_ in ('crab elephant flamingo giraffe koala lion monkey '
           'ostrich owl peacock penguin raccoon snail shroomie baby_ender_dragon').split()] + ['aquaculture:arrau_turtle', 'aquaculture:box_turtle',
           'aquaculture:starshell_turtle', 'ars_nouveau:starbuncle', 'ars_nouveau:drygmy', 'ars_nouveau:whirlisprig', 'ars_nouveau:alakarkinos', 'ars_nouveau:gift_starby',
           'ars_nouveau:blazing_weald_walker', 'ars_nouveau:cascading_weald_walker', 'ars_nouveau:flourishing_weald_walker', 'ars_nouveau:vexing_weald_walker',
           'ars_elemental:flashing_weald_walker', 'ars_elemental:flashjack_entity', 'waddles:adelie_penguin']
KEEP = ['minecraft:' + k_ for k_ in ('villager iron_golem snow_golem armor_stand item_frame glow_item_frame painting leash_knot end_crystal boat chest_boat minecart chest_minecart '
        'furnace_minecart hopper_minecart tnt_minecart command_block_minecart spawner_minecart').split()] + ['minecolonies:citizen', 'minecolonies:visitor', 'minecolonies:cavalry_horse',
        'guardvillagers:guard', 'railways:conductor', 'corpse:corpse', 'create:contraption', 'create:stationary_contraption', 'create:gantry_contraption', 'create:carriage_contraption',
        'create:package', 'create:crafting_blueprint', 'simulated:honey_glue', 'simulated:contraption_diagram', 'createbigcannons:cannon_carriage',
        'createbigcannons:pitch_orient_contraption', 'createbigcannons:pitch_contraption', 'aeronautics:propeller_bearing_contraption', 'bits_n_bobs:inert_stationary_contraption',
        'securitycraft:sentry', 'securitycraft:security_sea_boat', 'immersive_aircraft:airship', 'immersive_aircraft:cargo_airship', 'immersive_aircraft:biplane',
        'immersive_aircraft:gyrodyne', 'immersive_aircraft:quadrocopter', 'immersive_aircraft:warship', 'immersive_aircraft:bamboo_hopper', 'blueprint:boat', 'blueprint:chest_boat',
        'biomesoplenty:boat', 'biomesoplenty:chest_boat', 'garnished:nut_boat', 'garnished:nut_chest_boat', 'handcrafted:fancy_painting', 'dummmmmmy:target_dummy', 'mekanism:robit',
        'railways:benchcart', 'railways:jukeboxcart', 'sophisticatedstorageinmotion:storage_boat', 'sophisticatedstorageinmotion:storage_minecart',
        'sophisticatedstorageinmotion:storage_raft', 'sophisticatedstorageinmotion:chested_horse_with_storage', 'ad_astra:lander', 'ad_astra:tier_1_rover', 'ad_astra:tier_1_rocket',
        'ad_astra:tier_2_rocket', 'ad_astra:tier_3_rocket', 'ad_astra:tier_4_rocket', 'creatingspace:rocket_contraption', 'create_sa:brass_drone', 'offroad:borehead_contraption_entity']
MONSTERS = ['minecraft:' + k_ for k_ in 'zombie zombie_villager husk drowned skeleton stray bogged creeper spider cave_spider witch slime silverfish enderman pillager vindicator phantom'.split()] + [
    'zombie_variants:%s_zombie' % k_ for k_ in 'badlands bamboo cave cherry deep_dark desert dripstone frozen jungle lush mangrove pale_garden savanna swamp mushroom'.split()] + [
    'creeperoverhaul:%s_creeper' % k_ for k_ in 'jungle bamboo desert badlands hills savannah mushroom swamp dripstone cave dark_oak spruce beach snowy ocean birch'.split()] + [
    'irons_spellbooks:' + k_ for k_ in 'necromancer catacombs_zombie cultist ice_spider'.split()]          # a necromancer stood in tunnel 3 in the release tester's world


def write_pack(out, v, steps, C, boxes, spots, probes, pre, plan_key, texts, log=print, marks=(), parked=(), may_park=None, record=()):
    """boxes = [(x0, y0, z0, x1, y1, z1)] where people and animals may be; spots = safe places for animals; probes = [((x, y, z), block, words)] for the self-check;
    pre = [((x, y, z), block, words)] that must be there before anything is changed (the finished airbase road)"""
    fn = {}; seq = []; sayl = lambda t: 'say %s %s' % (SAY, t)
    chunks = set()
    for _, cmds, _, _ in steps:
        for q in cmds: a = [int(p_) for p_ in q.split()[1:7]]; chunks |= {(cx, cz) for cx in range(a[0] >> 4, (a[3] >> 4) + 1) for cz in range(a[2] >> 4, (a[5] >> 4) + 1)}
    chunks |= {(x >> 4, z >> 4) for (x, y, z), _, _ in list(probes) + list(pre)} | {(x >> 4, z >> 4) for x, y, z in spots}
    chunks = sorted(chunks); holder = lambda c: 'c_%d_%d' % c
    sel = ['x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (b[0], b[1], b[2], b[3] - b[0], b[4] - b[1], b[5] - b[2]) for b in boxes]
    VER = '@VER@'; LEAD = ' Send this line to Claude. Do not type anything else yet.'; LEADS = LEAD.replace('this line', 'these lines')
    # ---- animals out of the way, monsters away without drops
    fn['move'] = ['execute %s run return 0' % ' '.join('unless entity @e[type=#%s,%s]' % (F('animals'), b) for b in sel)]
    for b in sel:
        for x, y, z in spots: fn['move'].append('execute if block %d %d %d #%s if block %d %d %d #%s run tp @e[type=#%s,%s,limit=2] %.1f %d %.1f' % (x, y, z, F('free'), x, y + 1, z, F('free'), F('animals'), b, x + .5, y, z + .5))
    fn['mobs'] = ['execute as @e[type=#%s,%s] at @s unless data entity @s CustomName run function %s' % (F('monsters'), b, F('mobout')) for b in sel]
    fn['mobout'] = ['data merge entity @s {DeathLootTable:"minecraft:empty"}', 'tp @s ~ -400 ~']
    fn['own'] = ['execute if data entity @s Owner run return run function ' + F('ownsay'), 'execute if entity @s[type=!minecraft:camel] if data entity @s {Tame:1b} run return run function ' + F('ownsay'),
                 'execute if data entity @s {tamed:1b} run return run function ' + F('ownsay'), 'execute if data entity @s Trusted[0] run return run function ' + F('ownsay'),
                 'execute if data entity @s SaddleItem run return run function ' + F('ownsay'), 'execute if data entity @s {Saddle:1b} run return run function ' + F('ownsay'),
                 'execute if entity @s[type=!minecraft:trader_llama] if data entity @s leash run return run function ' + F('ownsay'),
                 'execute if entity @s[type=!#%s,tag=!villagernames.named] if data entity @s CustomName run return run function %s' % (F('selfnamed'), F('ownsay'))]
    fn['ownsay'] = ['execute if score @s %s matches 1 run return 0' % OBJ, 'scoreboard players set @s %s 1' % OBJ, 'scoreboard players add own %s 1' % OBJ] + ['execute store result storage %s at.%s int 1 run data get entity @s Pos[%d]' % (STO, 'xyz'[i], i) for i in range(3)] + ['function %s with storage %s at' % (F('ownline'), STO)]
    # a selector box also catches a big contraption whose body only reaches into the box (the drill on its cart beside tunnel 2 is 20 wide): here the place it stands at counts
    fn['keepat'] = ['execute store result score p%s %s run data get entity @s Pos[%d]' % ('xyz'[i], OBJ, i) for i in range(3)] + [
        'execute if score px %s matches %d..%d if score py %s matches %d..%d if score pz %s matches %d..%d run return run function %s' % (OBJ, b[0], b[3], OBJ, b[1], b[4], OBJ, b[2], b[5], F('ownsay')) for b in boxes]
    fn['ownline'] = ['$say %s In the work area: @s at $(x) $(y) $(z)' % SAY]
    # ---- entry points
    OVER = ['data remove storage %s run' % STO, 'schedule clear ' + F('tick'), 'scoreboard objectives remove ' + OBJ, 'scoreboard objectives remove ' + OBJ_RUN]
    fn['release'] = ['execute if score %s %s matches 1 run forceload remove %d %d' % (holder(c), OBJ_FL, c[0] * 16, c[1] * 16) for c in chunks] + ['scoreboard objectives remove ' + OBJ_FL]
    fn['stop'] = ['function ' + F('release')] + OVER
    fn['start'] = [
        'execute unless dimension minecraft:overworld run return run ' + sayl('Not started: this only works in the normal world. Go to the overworld and run it again.'),
        'execute if data storage %s {done:1b} run return run function %s' % (STO, F('already')),
        'execute if score busy %s matches 1 run return run %s' % (OBJ_RUN, sayl('Already running. Wait for the Done message. (No message for 5 minutes? Run /function hill:reset, then start again.)')),
        'scoreboard objectives add %s dummy' % OBJ_RUN, 'scoreboard players set busy %s 1' % OBJ_RUN, 'scoreboard objectives remove ' + OBJ, 'scoreboard objectives add %s dummy' % OBJ, 'scoreboard objectives add %s dummy' % OBJ_FL] + [
        'scoreboard players set %s %s 0' % (q, OBJ) for q in ('step', 'tries', 'late', 'ptries', 'fix', 'full')] + [
        sayl('Started (pack %s). Loading the area; this takes a few seconds. Please stay out of the tunnels and away from the building sites until the Done message.' % VER),
        'data modify storage %s run set value 1b' % STO, 'schedule function %s 1t replace' % F('tick')]
    # a record that says "finished" is only believed when the hill is really there (the server writes chunks to the disk minutes later than the records: after a crash the hill may be gone and the record not)
    fn['already'] = ['scoreboard objectives add hil_chk dummy', 'scoreboard players set miss hil_chk 0'] + ['execute unless block %d %d %d %s run scoreboard players add miss hil_chk 1' % (*k_, n_) for k_, n_ in record] + [
        'execute store result storage %s miss int 1 run scoreboard players get miss hil_chk' % STO, 'scoreboard objectives remove hil_chk', 'execute unless data storage %s {miss:0} run return run function %s' % (STO, F('lost')), sayl('Already built. Nothing to do.')]
    fn['lost'] = ['data remove storage %s done' % FLAG, sayl('PROBLEM: my record says the hill is finished, but parts of it are not there. The server may have lost them in a crash.' + LEAD)]
    fn['reset'] = ['execute in minecraft:overworld run function ' + F('stop'), 'data remove storage %s done' % STO, 'data remove storage %s done' % FLAG, sayl('Reset. /function hill:start checks and repairs everything again.')]
    # ---- loading
    cx0 = sorted(c[0] for c in chunks)[len(chunks) // 2]; cz0 = sorted(c[1] for c in chunks)[len(chunks) // 2]
    order = sorted(chunks, key=lambda c: (max(abs(c[0] - cx0), abs(c[1] - cz0)), c)); LB = 16
    for i in range(0, len(order), LB):
        k = 'l%d' % (i // LB); fn[k] = ['execute unless score %s %s matches 1 store success score %s %s run forceload add %d %d' % (holder(c), OBJ_FL, holder(c), OBJ_FL, c[0] * 16, c[1] * 16) for c in order[i:i + LB]]; seq.append((k, 8))
    AGAIN = 'scoreboard players remove step %s 1' % OBJ
    fn['wait'] = ['scoreboard players set miss %s 0' % OBJ] + ['execute unless loaded %d 70 %d run scoreboard players add miss %s 1' % (a * 16, b * 16, OBJ) for a, b in chunks] + [
        'execute if score miss %s matches 0 run return 0' % OBJ, 'scoreboard players add tries %s 1' % OBJ, 'execute if score tries %s matches 180.. run return run function %s' % (OBJ, F('giveup')), AGAIN]
    fn['giveup'] = [sayl('STOPPED, nothing was changed: the area did not finish loading after 3 minutes. Run /function hill:start again; if it happens twice, send this line to Claude.'), 'function ' + F('stop')]
    seq.append(('wait', 20))
    # ---- guard: nothing has been changed up to here
    nat_probe = next(((x, y, z), n) for (x, y, z), n in [(v.pos(C.changed & (v.B == v.id('minecraft:stone')))[0], 'minecraft:stone')])
    # a repair run digs the halls free again and would take stone, logs and leaves out of houses that stand there: it is refused as soon as something built stands where a yellow mark was
    # (natural ground or air there means that the server lost the work in a crash: then a repair is right)
    fn['again'] = ['scoreboard players set gone %s 0' % OBJ] + ['execute unless block %d %d %d minecraft:yellow_concrete unless block %d %d %d #%s run scoreboard players add gone %s 1' % (*m_, *m_, F('nat'), OBJ) for m_ in marks] + [
        'execute if score gone %s matches 1.. run return run function %s' % (OBJ, F('houses')), sayl('Area loaded. Everything is built already; checking and repairing.')]
    fn['houses'] = ['data modify storage %s done set value 1b' % STO, 'data modify storage %s done set value 1b' % FLAG, sayl('STOPPED, nothing was changed: houses stand on the building places already, a repair run would damage them. The hill still counts as finished.'), 'function ' + F('stop')]
    # the same look without a record (a crash can lose it): only with HILL_12=1 in the environment, not part of version 11
    houses12 = (['scoreboard players set gone %s 0' % OBJ] + ['execute unless block %d %d %d minecraft:yellow_concrete unless block %d %d %d #%s run scoreboard players add gone %s 1' % (*m_, *m_, F('nat'), OBJ) for m_ in marks] + [
        'execute if score gone %s matches 1.. run return run function %s' % (OBJ, F('houses2'))]) if os.environ.get('HILL_12') else []
    if houses12: fn['houses2'] = [sayl('STOPPED, nothing was changed: something built stands on the building places already, this run would damage it.' + LEAD), 'function ' + F('stop')]
    fn['guard'] = ['execute if data storage %s {built:1b} run return run function %s' % (STO, F('again'))] + [
        'execute unless block %d %d %d %s run return run function %s' % (*p_, n, F('noair')) for p_, n, _ in pre] + [
        'execute unless block %d %d %d #%s unless block %d %d %d %s run return run function %s' % (*nat_probe[0], F('nat'), *nat_probe[0], v.get(*nat_probe[0]), F('nolist')),
        *houses12, 'scoreboard players set own %s 0' % OBJ] + ['execute as @e[type=#%s,%s] run function %s' % (F('animals'), b, F('own')) for b in sel] + ['execute as @e[type=#%s,%s] run function %s' % (F('keep'), b, F('keepat')) for b in sel] + [
        'execute if score own %s matches 1.. run return run function %s' % (OBJ, F('ownstop')),
        'scoreboard players set veh %s -1' % OBJ, 'function ' + F('veh'), 'execute if score veh %s matches -1 run return run function %s' % (OBJ, F('noveh')),
        'execute if score veh %s matches 1.. run return run function %s' % (OBJ, F('vehstop')),
        # once in a run: the guard looks again every second while somebody stands in the work area, and this line must not push "please step away" out of the chat
        'execute if score vok %s matches 1.. unless score vsaid %s matches 1 run %s' % (OBJ, OBJ, sayl('A vehicle stands in the opening of the main gate. Nothing is built into it there; leave it where it is until the Done line.')),
        'execute if score vok %s matches 1.. run scoreboard players set vsaid %s 1' % (OBJ, OBJ), 'function ' + F('people')]
    fn['noveh'] = [sayl('STOPPED, nothing was changed: the check for assembled vehicles did not run.' + LEAD), 'function ' + F('stop')]
    # an assembled vehicle is no entity but a "sub-level" of the mod Sable; its own part of /execute finds it by the place of its middle (read in the Sable jar by the airbase engineer and me: x, y, z are ranges).
    # a function of its own: if the line cannot be read, only this function is missing, and the guard stops the run
    fn['veh'] = ['scoreboard players set veh %s 0' % OBJ, 'scoreboard players set vok %s 0' % OBJ, 'execute centered_in_sub_level @e[x=%d..%d,y=64..86,z=%d..%d] run scoreboard players add vok %s 1' % (may_park[0], may_park[2] + 1, may_park[1], may_park[3] + 1, OBJ)] + ['execute centered_in_sub_level @e[x=%d..%d,y=64..86,z=%d..%d] run scoreboard players add veh %s 1' % (q_[0], q_[2] + 1, q_[1], q_[3] + 1, OBJ) for q_ in parked]
    fn['vehstop'] = [sayl('STOPPED, nothing was changed: an assembled vehicle (Humvee, aircraft) is parked where pillars, walls or barrels will be built. Drive it onto the yard or to the airbase, then run /function hill:start again.'), 'function ' + F('stop')]
    PL_ = ['@a[gamemode=!creative,gamemode=!spectator,%s]' % b for b in sel]
    # said at the first look and then at every 15th (about 15 seconds)
    fn['people'] = ['execute %s run return run function %s' % (' '.join('unless entity ' + p_ for p_ in PL_), F('go'))] + [
        'scoreboard players set c15 %s 15' % OBJ, 'scoreboard players operation pmod %s = ptries %s' % (OBJ, OBJ), 'scoreboard players operation pmod %s %%= c15 %s' % (OBJ, OBJ)] + [
        'execute if score pmod %s matches 0 as %s run say %s @s is standing in the work area. Please step onto your iron pad or go to the airbase; the work starts by itself when the area is empty.' % (OBJ, p_, SAY) for p_ in PL_] + [
        'scoreboard players add ptries %s 1' % OBJ, 'execute if score ptries %s matches 120.. run return run function %s' % (OBJ, F('peoplestop')), AGAIN, 'schedule function %s 20t replace' % F('tick')]
    fn['peoplestop'] = [sayl('STOPPED, nothing was changed: somebody stood in the work area for 2 minutes. Leave it, then run /function hill:start again.'), 'function ' + F('stop')]
    fn['go'] = ['scoreboard players set full %s 1' % OBJ, sayl('Area loaded. Building; this takes a minute or two.')] + ['function ' + F('mobs')] + ['function ' + F('move')] * 4
    fn['nolist'] = [sayl('STOPPED, nothing was changed: the pack did not load completely (its block lists are missing, or the hill is not as expected).' + LEAD), 'function ' + F('stop')]
    fn['noair'] = [sayl('STOPPED, nothing was changed: the road behind the hangars is not there. Run /function terra:start (the airbase) first, then this one.'), 'function ' + F('stop')]
    fn['ownstop'] = [sayl('STOPPED, nothing was changed: the named or tame animals, people, vehicles or placed things listed above are in the work area. Take them out, then run /function hill:start again.'), 'function ' + F('stop')]
    seq.append(('guard', GAP))
    # ---- the steps
    def need_loaded(cmds_):
        cs = set()
        for q in cmds_: a = [int(p_) for p_ in q.split()[1:7]]; cs |= {(p_, r_) for p_ in range(a[0] >> 4, (a[3] >> 4) + 1) for r_ in range(a[2] >> 4, (a[5] >> 4) + 1)}
        return ['execute unless loaded %d 70 %d run return run function %s' % (p_ * 16, r_ * 16, F('notloaded')) for p_, r_ in sorted(cs)]
    fn['notloaded'] = [AGAIN, 'scoreboard players add late %s 1' % OBJ, 'execute if score late %s matches 400.. run function %s' % (OBJ, F('latestop'))]
    fn['latestop'] = [sayl('PROBLEM: part of the area is no longer loaded; the work stopped halfway. Run /function hill:start again. If it stops again, send this line to Claude. Do not type anything else then.'), 'function ' + F('stop')]
    first = len(seq) + 1
    broom = [q for q in steps if q[0].startswith('w')]; steps = [q for q in steps if not q[0].startswith('w')]
    for nm, cmds, n, vol in steps: fn['s_' + nm] = need_loaded(cmds) + cmds + ['scoreboard players set m_%s %s 1' % (nm, OBJ)]; seq.append(('s_' + nm, GAP))
    last = len(seq)
    fn['tdone'] = ['execute unless score m_%s %s matches 1 run function %s' % (nm, OBJ, F('s_' + nm)) for nm, _, _, _ in steps] + ['scoreboard players set miss %s 0' % OBJ] + [
        'execute unless score m_%s %s matches 1 run scoreboard players add miss %s 1' % (nm, OBJ, OBJ) for nm, _, _, _ in steps] + [
        'execute if score miss %s matches 0 run return 0' % OBJ, 'scoreboard players add fix %s 1' % OBJ, 'execute if score fix %s matches 3.. run return run function %s' % (OBJ, F('steplist')), AGAIN]
    fn['steplist'] = ['execute unless score m_%s %s matches 1 run %s' % (nm, OBJ, sayl('step %s did not finish' % nm)) for nm, _, _, _ in steps] + [sayl('PROBLEM: the work is not complete (steps above).' + LEADS), 'function ' + F('stop')]
    seq.append(('tdone', 10)); fn['settle'] = ['return 0']; seq.append(('settle', 100))
    # the digging once more: whatever fell or flowed into the finished halls while the work ran (also when the server was stopped in the middle) goes; everything else is right already
    for nm, cmds, _, _ in broom: fn['s_' + nm] = need_loaded(cmds) + cmds; seq.append(('s_' + nm, GAP))
    for nm, _, _, _ in steps:
        if nm.startswith('b'): seq.append(('s_' + nm, GAP))
    fn['settle2'] = ['return 0']; seq.append(('settle2', 40)); last = len(seq)
    # ---- the self-check
    chk = lambda k, n, what: ['execute unless block %d %d %d %s run scoreboard players add bad %s 1' % (*k, n, OBJ), 'execute unless block %d %d %d %s if score bad %s matches ..12 run %s' % (*k, n, OBJ, sayl('check failed: %s at %d %d %d' % (what, *k)))]
    fn['fin'] = ['scoreboard players set bad %s 0' % OBJ] + [q for k, n, what in probes for q in chk(k, n, what)] + [
        'execute if score bad %s matches 0 run data modify storage %s done set value 1b' % (OBJ, STO), 'execute if score bad %s matches 0 run data modify storage %s done set value 1b' % (OBJ, FLAG), 'execute if score bad %s matches 0 run data modify storage %s built set value 1b' % (OBJ, STO),
        'execute if score bad %s matches 0 run data modify storage %s version set value "%s"' % (OBJ, STO, VER), 'execute if score bad %s matches 0 run %s' % (OBJ, sayl(texts['done'])),
        'execute if score bad %s matches 0 run tellraw @a {"text":"%s Done.","color":"green"}' % (OBJ, SAY),
        'execute if score bad %s matches 0 run %s' % (OBJ, sayl('Now type /save-all flush and wait for "Saved the game".')), 'execute unless score bad %s matches 0 run %s' % (OBJ, sayl('PROBLEM: the self-check failed (see the lines above).' + LEADS)),
        'function ' + F('stop')]
    seq.append(('fin', GAP))
    # ---- the driver: books its own next call first, then does one step
    fn['shield'] = ['effect give @a[%s] minecraft:resistance 5 4 true' % b for b in sel]
    fn['noyes'] = [sayl('STOPPED before the first block: the check of the work area did not say yes.' + LEAD), 'function ' + F('stop')]
    fn['tick'] = ['schedule function %s %dt replace' % (F('tick'), GAP), 'scoreboard players add step %s 1' % OBJ,
                  'execute if score step %s matches %d.. unless score full %s matches 1 unless data storage %s {built:1b} run return run function %s' % (OBJ, first, OBJ, STO, F('noyes')),
                  'execute if score full %s matches 1 if score step %s matches %d..%d run function %s' % (OBJ, OBJ, first, last, F('move')), 'execute if score full %s matches 1 if score step %s matches %d..%d run function %s' % (OBJ, OBJ, first, last, F('shield'))]
    for i, (nm, gap) in enumerate(seq, 1):
        if gap != GAP: fn['tick'].append('execute if score step %s matches %d run schedule function %s %dt replace' % (OBJ, i, F('tick'), gap))
        fn['tick'].append('execute if score step %s matches %d run return run function %s' % (OBJ, i, F(nm)))
    fn['tick'].append('execute if score step %s matches %d.. run function %s' % (OBJ, len(seq) + 1, F('stop')))
    HEAD = 'execute unless data storage %s {run:1b} run return fail' % STO      # typed by hand, or left over from a run that has stopped: does nothing
    for k in fn:
        if k not in ('start', 'reset', 'stop', 'release', 'already', 'lost'): fn[k] = [HEAD] + fn[k]
    tags_b = {'nat': C.nat, 'rub': sorted(set(C.rub) | set(C.nat)), 'pla': C.pla, 'loo': sorted(GRAV), 'gra': sorted(GRAV), 'wet': ['minecraft:water', 'minecraft:lava'], 'free': ['minecraft:air', 'minecraft:cave_air', 'minecraft:short_grass', 'minecraft:fern', 'minecraft:tall_grass', 'biomesoplenty:sprout', 'minecraft:dandelion', 'minecraft:poppy']}
    tags_e = {'animals': ANIMALS, 'keep': KEEP, 'monsters': MONSTERS, 'selfnamed': ['ars_nouveau:starbuncle']}
    ver = hashlib.sha1(json.dumps([sorted(fn.items()), tags_b, tags_e]).encode()).hexdigest()[:10]
    fn = {k: [q.replace(VER, ver) for q in q_] for k, q_ in fn.items()}
    for k, q_ in fn.items():
        for q in q_:
            assert '\n' not in q and not q.startswith('/') and q.strip() == q, (k, q)
            if q.startswith('say') or ' run say ' in q: continue
            for m_ in re.finditer(r'function %s:([a-z0-9_]+)' % NS, q): assert m_.group(1) in fn, (k, q)
    assert max(len(q) for q in fn.values()) < 60000
    zp = os.path.join(out, 'hill_pack.zip'); z = zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED)
    def w(nm, data): zi = zipfile.ZipInfo(nm, (2026, 12, 24, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o644 << 16; z.writestr(zi, data)
    tagj = lambda q: json.dumps({'replace': True, 'values': [{'id': k, 'required': False} for k in q]})
    w('pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'The base inside the hill (%s, %s)' % (plan_key, ver)}}))
    for nm, q in tags_b.items(): w('data/%s/tags/block/%s.json' % (NS, nm), tagj(q))
    for nm, q in tags_e.items(): w('data/%s/tags/entity_type/%s.json' % (NS, nm), tagj(q))
    for k, q in fn.items(): w('data/%s/function/%s.mcfunction' % (NS, k), '\n'.join(q) + '\n')
    z.close(); n = sum(len(q) for q in fn.values())
    log('pack %s: %d commands in %d functions, %d build steps, %d chunks forced, planned run %.0f s, %d bytes' % (ver, n, len(fn), len(steps), len(chunks), sum(g for _, g in seq) / 20, os.path.getsize(zp)))
    return dict(version=ver, zip=zp, commands=n, functions=len(fn), steps=[(nm, len(c), n_, vol) for nm, c, n_, vol in steps], sequence=[list(q) for q in seq], chunks=[list(c) for c in chunks], boxes=[list(b) for b in boxes], spots=[list(q) for q in spots])
