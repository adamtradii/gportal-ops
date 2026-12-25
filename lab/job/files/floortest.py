"""floortest.py <part> [<part> ...]: driver of the lab farm for airfield_floor.zip (test only). Every part looks at all cells of the box round the hole in the running game (lab mod: dress cells) and compares them."""
import collections, json, os, re, time

HERE = os.path.dirname(os.path.abspath(__file__)); S = farm.srv
WANT = {tuple(q[:3]): q[3] for q in json.load(open(HERE + '/floor_cells.json'))}
BOX = (-1080, 62, 4788, -1022, 76, 4852)                      # 59 x 15 x 65 = 57,525 cells
SOFT = ('minecraft:grass_block', 'minecraft:dirt', 'minecraft:short_grass')
START, NO = 'function floorfix:start', r'\] PROBLEM|Unknown function|Unknown or incomplete|Incorrect argument'
P = '[Airfield Floor]'
ok = farm.check


def cells(box=BOX):
    q, o = farm.r + '/q.txt', farm.r + '/a.txt'
    with open(q, 'w') as f:
        f.write(''.join('%d %d %d\n' % (x, y, z) for y in range(box[1], box[4] + 1) for z in range(box[2], box[5] + 1) for x in range(box[0], box[3] + 1)))
    l = S.ask('dress cells %s %s' % (q, o), r'DRESS cells|failed', 200); assert l and 'failed' not in l, l
    out = {}
    for t in open(o):
        a = t.split('\t', 2); out[tuple(map(int, a[0].split()))] = a[1]
    os.remove(q); os.remove(o)
    return out


def differ(a, b): return {p: (a[p], b[p]) for p in a if a[p] != b[p] and not (a[p].split('[')[0] in SOFT and b[p].split('[')[0] in SOFT)}


def kinds(d): return dict(collections.Counter('%s > %s' % (u.split('[')[0].split(':')[1], v.split('[')[0].split(':')[1]) for u, v in d.values()).most_common(8))


def typed(done, who='player', fail=NO, seconds=200):
    """types the one line; returns (answer lines of the pack, record)"""
    if who == 'player':
        f = farm.type(START, done, fail, seconds); t = f['tick'].get('longest_ms')
        ok('  longest tick', t is not None and t < 250, '%s ms, all in %s s; %s' % (t, f['seconds'], f['tick']))
        return [b for a, b in f['chat'] if P in b]
    m = S.size(); S.cmd(START); l = S.wait('%s.*?(?:%s|%s)' % (re.escape(P), done, fail), seconds, m); time.sleep(1.5)
    r = [re.sub(r'^.*?(?=\[Airfield Floor\])', '', q) for q in S.text(m).split('\n') if P in q]
    ok('console: ' + START, bool(l and re.search(done, l)), ' | '.join(r)); return r


def clean():
    """the pack leaves nothing behind"""
    a = S.ask('forceload query', r'orce.?load', 15) or ''; m = S.size(); S.cmd('scoreboard objectives list'); time.sleep(.6); b = S.text(m); c = S.ask('data get storage floorfix:base', r'torage|ontents', 10) or ''
    ok('  nothing left behind', 'No force loaded' in a and 'ffx' not in b and re.search(r'contents: \{\}', c) is not None, '%s | objectives of the pack: %s | %s' % (a.strip()[-70:], re.findall(r'ffx\w*', b) or 'none', c.strip()[-60:]))


def yes(command, seconds=8):
    """does this `execute if ...` line say yes"""
    w = 'YES%d' % (time.time() * 1000); m = S.size(); S.cmd('%s run say %s' % (command, w), 'say END' + w); S.wait('END' + w, seconds, m); return bool(re.search(r'(?<!END)' + w, S.text(m)))


def number(command):
    l = S.ask(command, r'has the following|Found no|No entity|ot a block entity|doesn.t|Unknown|has no', 10) or ''; return re.split(r'(?:entity|block) data: ', l.strip(), maxsplit=1)[-1] if 'following' in l else 'NONE'


def vehicle_there(): return yes('execute centered_in_sub_level @e[x=-1055..-1046,y=68..76,z=4815..4824]')


def ents(box=(-1072, 60, 4795, -1030, 90, 4846)):
    o = farm.r + '/ents.txt'; S.ask('dress ents %d %d %d %d %d %d %s' % (*box, o), r'DRESS ents|failed', 30); r = [l.rstrip('\n').split('\t') for l in open(o)]; os.remove(o); return r


# ---------------------------------------------------------------- the parts
def p_vehicle():
    """1 the owner's vehicle stands in the hole: the pack stops and changes nothing"""
    ok('1 the vehicle stands in the hole at the start', vehicle_there(), 'middle in -1055..-1046 68..76 4815..4824')
    a = cells(); gone = [p for p in WANT if a[p] == 'minecraft:air']; ok('1 the hole is there', len(gone) == len(WANT), '%d of %d places are air' % (len(gone), len(WANT)))
    r = typed(r'STOPPED'); b = cells(); d = differ(a, b); ok('1 it stops because of the vehicle, 0 cells changed', not d and any('STOPPED' in q and 'vehicle' in q for q in r), '%d cells differ %s | %s' % (len(d), kinds(d), ' | '.join(r))); clean()
    ok('1 the vehicle still stands there', vehicle_there(), '')


def gone_far():
    t = time.time()
    while yes('execute if loaded -1050 69 4820') and time.time() - t < 120: time.sleep(3)
    ok('2 the land of the hole is not loaded', not yes('execute if loaded -1050 69 4820'), 'after %d s; the vehicle is only stored now: seen by a command: %s' % (time.time() - t, vehicle_there()))


def p_far():
    """2 nobody is near, the land is not loaded: the stored vehicle is found all the same; typed by the player 650 blocks away, then in the console"""
    S.cmd('tp Tester -1700 150 4820'); gone_far(); time.sleep(45)          # the land lies cold on the disk then, and nothing of it is being written any more
    for who in ('player', 'console'):
        gone_far(); r = typed(r'STOPPED', who); ok('2 it stops because of the vehicle (%s)' % who, any('STOPPED' in q and 'vehicle' in q for q in r), ' | '.join(r)); clean()
    gone_far(); S.cmd('forceload add -1136 4720 -976 4896'); t0, seen = time.time(), {}
    while time.time() - t0 < 60 and len(seen) < 2:
        if 'land' not in seen and yes('execute if loaded -1136 69 4720 if loaded -976 69 4720 if loaded -1136 69 4896 if loaded -976 69 4896 if loaded -1050 69 4820 if loaded -1100 69 4800 if loaded -1000 69 4840'): seen['land'] = round(time.time() - t0, 2)
        if 'vehicle' not in seen and vehicle_there(): seen['vehicle'] = round(time.time() - t0, 2)
    ok('2 how long a stored vehicle needs to come back', 'vehicle' in seen, 'seconds after forceload: %s (the pack waits 3 seconds after the land is loaded)' % seen); S.cmd('forceload remove -1136 4720 -976 4896'); time.sleep(1); gone_far()


def p_farwhole():
    """nobody is near, the vehicle is gone: the floor comes all the same"""
    S.cmd('tp Tester -1700 150 4820'); gone_far(); time.sleep(45); r = typed(r'Done\.'); ok('2 Done from far away', any('Done.' in q for q in r), ' | '.join(r)); gone_far(); p_back()
    b = cells(); bad = [p for p in WANT if b[p] != WANT[p]]; ok('2 the floor is whole', not bad, '%d of %d right' % (len(WANT) - len(bad), len(WANT))); clean()


def p_back(): S.cmd('lab as Tester tp @s -1080.5 70 4808.5'); time.sleep(8)


def p_remove():
    """the owner deletes the vehicle"""
    m = S.size(); S.cmd('lab as Tester sable remove @e[x=-1055..-1046,y=68..76,z=4815..4824]'); time.sleep(3)
    ok('3 /sable remove', not vehicle_there(), ' | '.join(b for a, b in farm.chat(m))[-200:])


def p_whole(note='4 the vehicle is gone'):
    a = cells(); r = typed(r'Done\.'); b = cells(); d = differ(a, b); bad = [p for p in WANT if b[p] != WANT[p]]
    ok(note + ': every place as before the accident', not bad, '%d of %d right; %s' % (len(WANT) - len(bad), len(WANT), ' | '.join(r)))
    ok(note + ': nothing else changed in the box', set(d) <= set(WANT) and all(a[p] in ('minecraft:air',) or a[p].startswith('minecraft:water') for p in d), '%d cells changed, others: %s' % (len(d), sorted(set(d) - set(WANT))[:5])); clean()


def p_again():
    a = cells(); r = typed(r'Nothing is missing'); d = differ(a, cells()); ok('5 typed again: nothing to do, 0 cells changed', not d and any('Nothing is missing, nothing to do' in q for q in r), ' | '.join(r)); clean()


def p_twice():
    """typed twice within half a second"""
    a = cells(); m = S.size(); S.cmd('lab as Tester ' + START); time.sleep(.5); S.cmd('lab as Tester ' + START); S.wait(r'Nothing is missing|Done\.|STOPPED|PROBLEM', 100, m); time.sleep(6)
    r = [b for _, b in farm.chat(m) if P in b]; n = sum(bool(re.search(r'Nothing is missing|Done\.|STOPPED|PROBLEM', q)) for q in r); bad = [p for p in WANT if cells()[p] != WANT[p]] if False else []
    c = cells(); bad = [p for p in WANT if c[p] != WANT[p]]; ok('typed twice in a row: one answer, floor whole', n == 1 and not bad, '%d answers, %d places wrong | %s' % (n, len(bad), ' | '.join(r))); clean()


PEOPLE = {'Friend': (-1050.5, 69, 4820.5), 'Guest': (-1039.5, 68, 4803.5), 'Sleeper': (-1067.7, 69, 4799.3)}          # in the hole, in the pit one deeper, in the corner at the wall
STILL = 'NoAI:1b,Silent:1b,'
MOBS = [('cow', -1060.2, 69, 4830.9, STILL), ('cow', -1035.5, 69, 4801.5, 'CustomName:\'"Bessie"\',' + STILL), ('chicken', -1055.01, 69, 4835.99, STILL), ('horse', -1045.5, 69, 4825.5, STILL), ('zombie', -1057.5, 69, 4817.5, 'ArmorItems:[{},{},{},{id:"minecraft:stone_button",count:1}],' + STILL), ('wolf', -1037.5, 69, 4838.5, STILL),
        ('iron_golem', -1043.5, 69, 4817.5, STILL), ('villager', -1047.5, 69, 4836.5, STILL), ('cow', -1062.5, 69, 4806.5, ''), ('pig', -1052.5, 69, 4810.5, ''), ('chicken', -1040.5, 69, 4812.5, ''), ('sheep', -1056.5, 69, 4808.5, ''), ('horse', -1048.5, 69, 4830.5, '')]


def alive():
    """how many of my animals live, wherever they walk"""
    l = S.ask('execute if entity @e[tag=ft]', r'Test (passed|failed)|Count', 10) or ''; m = re.search(r'ount: (\d+)', l); return int(m[1]) if m else 0


def p_people():
    """6 people and animals stand in the hole"""
    if cells((-1051, 69, 4820, -1050, 69, 4821))[-1050, 69, 4820] != 'minecraft:air': p_dig()
    for n, at in PEOPLE.items(): farm.join(n, 'survival', at)
    S.cmd(*['summon minecraft:%s %s %s %s {%sTags:["ft"],PersistenceRequired:1b}' % (k, x, y, z, more) for k, x, y, z, more in MOBS], 'summon minecraft:item -1048.2 69.1 4806.2 {Item:{id:"minecraft:diamond",count:3},Tags:["ft"],Age:-32768}')
    time.sleep(2); h0 = {n: number('data get entity %s Health' % n) for n in PEOPLE}; n0 = alive()
    E = ents(); low = [e for e in E if float(e[2]) < 69.95 and -1068 <= float(e[1]) <= -1033 and 4799 <= float(e[3]) <= 4842]; ok('6 they stand in the hole', len(low) >= len(PEOPLE) + 8 and n0 == len(MOBS) + 1, '%d of them, %d bodies under the level of the floor: %s' % (n0, len(low), dict(collections.Counter(e[0].split(':')[1] for e in low))))
    hp = lambda: sorted(re.findall(r'has the following entity data: ([\d.]+)f', (S.cmd('execute as @e[tag=ft,type=!item] run data get entity @s Health'), time.sleep(1), S.text(m0))[2])); m0 = S.size(); H0 = hp()
    p_whole('6 people and animals in the hole'); E = ents(); inside = [e for e in E if -1068 <= float(e[1]) <= -1033 and 4799 <= float(e[3]) <= 4842]
    ok('6 nobody is inside a block', not [e for e in inside if float(e[2]) < 69.99 or e[6] == 'in_wall'], ', '.join('%s y %s%s' % (e[0].split(':')[1], e[2], ' ' + e[6] if e[6] != '-' else '') for e in inside))
    pos = {n: number('data get entity %s Pos' % n) for n in PEOPLE}; ok('6 the three players stand on the floor, each at his place', all(re.search(r', 70\.[0-3]\d*d', p) and p.startswith('[%sd' % PEOPLE[n][0]) for n, p in pos.items()), str(pos))
    time.sleep(10); h = {n: number('data get entity %s Health' % n) for n in PEOPLE}; E = ents(); m0 = S.size(); H1 = hp()
    ok('6 ten seconds later: nobody is hurt, nobody is gone, nobody is in a wall', h == h0 and alive() == n0 and H0 == H1 and not [e for e in E if e[6] == 'in_wall'], 'health of the players %s -> %s; animals and items %d -> %d, their health %s -> %s' % (h0, h, n0, alive(), H0, H1))
    S.cmd('tp @a[name=!Tester] -1090.5 70 4808.5', 'kill @e[tag=ft]'); time.sleep(1); S.cmd('kill @e[type=item,x=-1080,y=60,z=4790,dx=60,dy=30,dz=60]')


def p_dig():
    """the hole again, for the next question: the floor is taken out by command, as the accident did"""
    S.cmd('fill -1068 69 4799 -1034 69 4841 minecraft:air', 'setblock -1040 68 4803 minecraft:air'); time.sleep(1); a = cells(); ok('  the hole is open again', all(a[p] == 'minecraft:air' for p in WANT), '%d places' % len(WANT))


THINGS = {(-1050, 69, 4820): 'minecraft:chest[facing=north]{Items:[{Slot:0b,id:"minecraft:diamond",count:5},{Slot:13b,id:"minecraft:oak_log",count:64}]}', (-1049, 69, 4820): 'minecraft:crafting_table', (-1045, 69, 4830): 'minecraft:oak_sign[rotation=4]{front_text:{messages:[\'"mine"\',\'""\',\'""\',\'""\']}}',
          (-1036, 69, 4839): 'create:cogwheel[axis=y]', (-1060, 69, 4810): 'minecraft:oak_stairs[facing=east]', (-1040, 69, 4803): 'minecraft:barrel[facing=up]{Items:[{Slot:3b,id:"minecraft:bread",count:7}]}'}
FRAME, PAINT = (-1064, 69, 4799), (-1059, 69, 4799)            # hanging things become BLOCKS in this modpack (fastitemframes, fast paintings)
KINDS = ('armor_stand', 'chest_minecart')


def p_things():
    """7 things of the owner stand in the hole"""
    S.cmd(*['setblock %d %d %d %s' % (*p, b) for p, b in THINGS.items()], 'summon minecraft:armor_stand -1055.5 69 4825.5 {Tags:["ft"],ArmorItems:[{},{},{},{id:"minecraft:iron_helmet",count:1}]}', 'summon minecraft:item_frame -1064 69 4799 {Tags:["ft"],Facing:3b,Item:{id:"minecraft:clock",count:1}}', 'summon minecraft:painting -1058.5 69.5 4799.03 {Tags:["ft"],facing:0b,variant:"minecraft:kebab"}',
          'summon minecraft:chest_minecart -1042.5 69 4822.5 {Tags:["ft"],Items:[{Slot:0b,id:"minecraft:emerald",count:9}]}', 'setblock -1058 69 4838 minecraft:water', 'setblock -1057 69 4839 minecraft:water')
    time.sleep(3); a = cells(); wet = [p for p in WANT if a[p].startswith('minecraft:water')]; E0 = {e[4]: e for e in ents() if e[0].split(':')[1] in KINDS}; box0 = number('data get block -1050 69 4820 Items'), number('data get block -1040 69 4803 Items')
    ok('7 the things stand there', len(E0) == 2 and all(a[p] != 'minecraft:air' for p in THINGS) and 'diamond' in box0[0] and len(wet) > 2, 'blocks %s; things %s; %d places with water; the item frame is %s, the painting %s' % ([a[p].split('[')[0] for p in THINGS], sorted(e[0] for e in E0.values()), len(wet), a[FRAME].split('[')[0], a[PAINT].split('[')[0]))
    r = typed(r'Done\.'); b = cells(); d = differ(a, b); E1 = {e[4]: e for e in ents() if e[4] in E0}; box1 = number('data get block -1050 69 4820 Items'), number('data get block -1040 69 4803 Items')
    ok('7 blocks of the owner stay, with what is in them', all(b[p] == a[p] for p in THINGS) and box0 == box1, box1[0][:150])
    ok('7 stand and cart stay where they are', {k: v[:4] for k, v in E0.items()} == {k: v[:4] for k, v in E1.items()}, str([(e[0], e[1], e[2], e[3]) for e in E1.values()]))
    time.sleep(6); c = cells(); ok('7 item frame and painting are as before after 6 seconds', c[FRAME] == a[FRAME] and c[PAINT] == a[PAINT], '%s, %s' % (c[FRAME], c[PAINT]))
    open_ = sorted(p for p in WANT if b[p] != WANT[p] and not (p[1] == 68 and b[p[0], 69, p[2]] != WANT[p[0], 69, p[2]])); far = [p for p in open_ if p not in THINGS and p not in (FRAME, PAINT) and min(max(abs(p[0] + .5 - float(e[1])), abs(p[2] + .5 - float(e[3]))) for e in E0.values()) > 1.3]
    ok('7 everything else is whole, water is gone', not far and set(d) <= set(WANT) and not [p for p in b if b[p].startswith('minecraft:water') and p[1] == 69 and p in WANT], '%d places not filled: %s | %s' % (len(open_), open_, ' | '.join(r)))
    n = re.search(r'in (\d+) stands', ' '.join(r)); ok('7 the last lines count them', bool(n) and int(n[1]) == len(open_), 'counted %s, really %d' % (n and n[1], len(open_))); clean()
    S.cmd('kill @e[tag=ft]', *['setblock %d %d %d minecraft:air' % p for p in (*THINGS, FRAME, PAINT)]); time.sleep(1); S.cmd('kill @e[type=item,x=-1080,y=60,z=4790,dx=60,dy=30,dz=60]'); time.sleep(1); p_whole('7 the things are taken out, typed again')


def flip(x, y, z):
    m = S.size(); S.cmd('floorlab %d %d %d' % (x, y, z)); l = S.wait(r'FLOORLAB', 20, m); return (l or 'no answer').strip().split('FLOORLAB')[-1]


def p_apart():
    """8 the vehicle is taken apart like a player does it (the lever of its physics assembler), then put together again"""
    a = cells(); t = flip(-1051 + 20482076, 72 + 59, 4809 + 20484415); t0 = time.time()
    while vehicle_there() and time.time() - t0 < 60: time.sleep(1)
    time.sleep(3); b = cells(); right = sum(b[p] == WANT[p] for p in WANT); ok('8 taken apart: its blocks stand in the world again', not vehicle_there() and right == 1495, '%s; after %d s; %d of %d places of the floor right, the others %s' % (t, time.time() - t0, right, len(WANT), dict(collections.Counter(b[p].split('[')[0] for p in WANT if b[p] != WANT[p]))))
    g = [e for e in ents() if 'glue' in e[0]]; ok('8 glue boxes that came back', None, str([(e[0], e[1], e[2], e[3]) for e in g])); m = S.size(); S.cmd('execute as @e[type=simulated:honey_glue,x=-1072,y=60,z=4795,dx=42,dy=30,dz=51] run data get entity @s'); time.sleep(1); ok('8 the glue as the game stores it', None, ' / '.join(q.strip()[-420:] for q in S.text(m).split('\n') if 'following' in q)[:900])
    r = typed(r'Nothing is missing|Done\.'); c = cells(); d = differ(b, c); ok('8 the pack finds nothing to do, 0 cells changed', not d and any('Nothing is missing' in q for q in r), ' | '.join(r)); clean()


BIG = '@e[x=-1055..-1046,y=68..80,z=4806..4824]'


def lever():
    """the lever of the assembler on the assembled vehicle, wherever its own grid is"""
    m = S.size(); S.cmd('execute positioned -1050.5 72.5 4809.5 in_sub_level %s run floorlab here' % BIG); l = S.wait(r'FLOORLAB', 20, m); return (l or 'no answer').strip().split('FLOORLAB')[-1]


def glue(y0): S.cmd('kill @e[type=simulated:honey_glue,x=-1072,y=60,z=4795,dx=42,dy=30,dz=51]'); time.sleep(1); S.cmd('summon simulated:honey_glue -1050.5 %d 4820.5 {From:[-17.5d,0d,-21.5d],To:[17.5d,%dd,21.5d]}' % (y0, 81 - y0)); time.sleep(1); return [(e[0], e[1], e[2], e[3]) for e in ents() if 'glue' in e[0]]


def p_glue():
    """9 the accident played again and what the owner was told to do: (a) a glue box that reaches into the floor, lever: the floor goes along, the pack stops; (b) lever again: everything stands again; (c) a glue box that ends above the floor: the floor stays"""
    a = cells(); ok('g the vehicle stands taken apart, its floor is there', sum(a[p] == WANT[p] for p in WANT) == 1495, '')
    g = glue(69); t = flip(-1051, 72, 4809); time.sleep(6); b = cells(); n = sum(b[p] == 'minecraft:air' for p in WANT); there = yes('execute centered_in_sub_level ' + BIG)
    ok('g (a) glue from y 69: the floor goes along with the vehicle, as in the accident', there and n > 1400, '%s; glue %s; vehicle there: %s; %d of %d places of the floor are air' % (t, g, there, n, len(WANT)))
    r = typed(r'STOPPED|Nothing is missing|Done\.'); d = differ(b, cells()); ok('g (a) the pack stops, 0 cells changed', any('STOPPED' in q and 'vehicle' in q for q in r) and not d, ' | '.join(r)); clean()
    t = lever(); t0 = time.time()
    while yes('execute centered_in_sub_level ' + BIG) and time.time() - t0 < 60: time.sleep(1)
    time.sleep(3); c = cells(); d = differ(a, c); ok('g (b) taken apart: every cell of the box as before', not d, '%s; %d s; differ %d %s' % (t, time.time() - t0, len(d), kinds(d))); ok('g (b) glue boxes now', None, str([(e[0], e[1], e[2], e[3]) for e in ents() if 'glue' in e[0]]))
    r = typed(r'STOPPED|Nothing is missing|Done\.'); ok('g (b) the pack finds nothing to do', any('Nothing is missing' in q for q in r) and not differ(c, cells()), ' | '.join(r))
    g = glue(70); t = flip(-1051, 72, 4809); time.sleep(6); e = cells(); n = sum(e[p] == 'minecraft:air' for p in WANT); there = yes('execute centered_in_sub_level ' + BIG); keep = sum(e[p] == WANT[p] for p in WANT); up = [p for p in a if p[1] > 69 and a[p] != 'minecraft:air' and e[p] == 'minecraft:air']
    ok('g (c) glue from y 70 up: the vehicle is there, the floor stays', there and keep == 1495 and len(up) > 600, '%s; glue %s; vehicle there: %s; floor right %d, air %d; other blocks in the floor %s; blocks above the floor that went into the vehicle: %d' % (
        t, g, there, keep, n, dict(collections.Counter(e[p].split('[')[0] for p in WANT if e[p] != WANT[p])), len(up)))
    r = typed(r'STOPPED|Nothing is missing|Done\.'); ok('g (c) the pack finds nothing to do', any('Nothing is missing' in q for q in r) and not differ(e, cells()), ' | '.join(r)); clean()
    t = lever(); time.sleep(6); f = cells(); d = differ(a, f); ok('g (c) taken apart once more: as before', not d, '%s; differ %d %s' % (t, len(d), kinds(d))); glue(70); S.cmd('kill @e[type=simulated:honey_glue,x=-1072,y=60,z=4795,dx=42,dy=30,dz=51]')


def p_edge():
    """9 a long vehicle stands beside the hole, only its end reaches in: its middle is far away from the hole"""
    a = cells(); ok('9 the hole is open', all(a[p] == 'minecraft:air' for p in WANT), '%d places are air' % sum(a[p] == 'minecraft:air' for p in WANT))
    S.cmd('fill -1036 73 4820 -1003 73 4822 minecraft:oak_planks', 'fill -1036 72 4820 -1035 72 4822 minecraft:oak_planks'); time.sleep(1); n = sum('oak_planks' in v for v in cells((-1040, 69, 4815, -1000, 75, 4826)).values())
    m = S.size(); S.cmd('sable assemble area -1036 72 4820 -1003 73 4822'); time.sleep(6); left = sum('oak_planks' in v for v in cells((-1040, 69, 4815, -1000, 75, 4826)).values())
    ok('9 a vehicle of planks lies beside the hole, its end in the hole', n == 108 and left == 0, '%d planks, now %d in the world | %s' % (n, left, S.text(m).strip()[-160:]))
    m = S.size(); S.cmd('sable info @e[x=-1032..-1005,z=4815..4827]'); time.sleep(1); print('      ' + S.text(m).strip().replace('\n', '\n      ')[:900], flush=True)
    ok('9 its middle is NOT over the hole', not yes('execute centered_in_sub_level @e[x=-1068..-1033,z=4799..4842]') and yes('execute centered_in_sub_level @e[x=-1032..-1005,z=4815..4827]'), 'the middle lies in x -1032..-1005')
    a = cells(); r = typed(r'STOPPED|Done\.'); d = differ(a, cells()); ok('9 the pack sees it and stops, 0 cells changed', not d and any('STOPPED' in q for q in r), ' | '.join(r)); clean()
    S.cmd('sable teleport @e[x=-1032..-1005,z=4815..4827] -1010 74 4850'); time.sleep(5); ok('9 driven away', not yes('execute centered_in_sub_level @e[x=-1032..-1005,z=4815..4827]'), '')
    here, there = '@e[x=-1057..-1052,y=70..75,z=4760..4766]', '@e[x=-1062..-1046,y=69..75,z=4785..4798.9]'                       # a small aircraft of the owner (146 blocks) stands 27 blocks north of the hole
    was = yes('execute centered_in_sub_level ' + here); S.cmd('sable teleport %s -1054.5 72.4 4794.5' % here); time.sleep(5); m = S.size(); S.cmd('sable info ' + there); time.sleep(1); print('      ' + S.text(m).strip().replace('\n', '\n      ')[:900], flush=True)
    ok('9 the small aircraft stands half over the north edge, its middle beside the hole', was and yes('execute centered_in_sub_level ' + there) and not yes('execute centered_in_sub_level @e[x=-1068..-1033,z=4799..4842]'), '')
    a = cells(); r = typed(r'STOPPED|Done\.'); d = differ(a, cells()); ok('9 the pack sees it and stops, 0 cells changed (2)', not d and any('STOPPED' in q for q in r), ' | '.join(r)); clean()
    S.cmd('sable teleport %s -1054.5 72.4 4763.1' % there); time.sleep(5); p_whole('9 the way is free')


def p_restart(how='stop', wait=.8):
    """10 cut off after typing"""
    a = cells(); ok('10 the hole is open', all(a[p] == 'minecraft:air' for p in WANT), ''); S.ask('save-all flush', 'Saved the game', 200); time.sleep(4); S.cmd('lab as Tester ' + START); time.sleep(wait); m = S.size(); said = [b for _, b in farm.chat(0) if P in b][-3:]; farm.again(how)
    t = time.time(); l = S.wait(re.escape(P) + '.*?(?:Done\\.|Nothing is missing|STOPPED)', 25, 0); own = [re.sub(r'^.*?(?=\[Airfield Floor\])', '', q) for q in S.text().split('\n') if P in q]
    ok('10 %s %.1f s after typing: does it go on by itself' % (how, wait), None, 'said before %s; after the start by itself: %s; forced chunks: %s' % (said, own or 'nothing', (S.ask('forceload query', r'orce.?load', 15) or '').strip()[-60:]))
    if not l: p_whole('10 typed again after the ' + how)
    b = cells(); bad = [p for p in WANT if b[p] != WANT[p]]; ok('10 the floor is whole', not bad, '%d wrong' % len(bad)); clean()


def p_crash(): p_restart('crash')


def p_crashdone():
    """11 power cut right after Done, nothing was saved"""
    S.ask('save-all flush', 'Saved the game', 200); time.sleep(4); r = typed(r'Done\.'); time.sleep(2.5); farm.again('crash'); a = cells(); n = sum(a[p] != WANT[p] for p in WANT); ok('11 power cut after Done: what is left of the floor', None, '%d places are open again; forced: %s' % (n, (S.ask('forceload query', r'orce.?load', 15) or '').strip()[-60:]))
    if n: p_whole('11 typed again')
    p_again()


def calm():
    """right after a start (and after a long way) the server has ticks of its own of 200 to 400 ms: wait until 5 seconds without one over 100 ms, so that the pack's own ticks are measured"""
    t = time.time(); farm.ticks()
    while time.time() - t < 120:
        time.sleep(5); k = farm.ticks()
        if k and k['longest_ms'] < 100: break
    print('      the server is calm after %d s: %s' % (time.time() - t, k), flush=True)


for part in args:
    calm(); t = time.time(); print('=== part', part, flush=True); globals()['p_' + part](); print('=== part %s: %.0f s' % (part, time.time() - t), flush=True)
