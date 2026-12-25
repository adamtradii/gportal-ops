"""gtest.py <scene>: my own driver for the lab farm (run_job.py gives it `farm` and `args`). Scenes:
  first   colonists, a cow, a zombie, a named cow and a second player stand in the work area when the player starts the garrison
  stay    three players walk in when the work begins and do not leave: they must be on top of the finished ground, alive
  cut     the world is saved in the middle of the work, then a power cut: the work must go on by itself after the start
  odd2    odd without its first part
  odd     a player who never leaves (stopped after 15 minutes), a parked Humvee, things of somebody in the way (left alone and named), then all of it taken away and a repair"""
import json
import re
import time

s = farm.srv                                                  # noqa: F821
P, scene = 'Tester', args[0]                                  # noqa: F821
START, DONE, ASK = 'function garrison:start', r'\[Garrison\] Done', r'standing in the work area'
BAD = r'\[Garrison\] (?:STOPPED|PROBLEM)|Unknown function|Unknown or incomplete|Incorrect argument'
OUT = '-1120.5 70 4958.5'                                     # the south road, west of the work


def pos(name):
    l = s.ask('data get entity %s Pos' % name, r'entity data: \[|No entity', 15) or ''
    q = re.findall(r'(-?[\d.]+)d', l)
    return [float(x) for x in q[:3]] if len(q) >= 3 else None


def health(name):
    q = re.search(r'entity data: ([\d.]+)f', s.ask('data get entity %s Health' % name, r'entity data: [\d.]+f|No entity', 15) or '')
    return float(q[1]) if q else None


def begin():
    farm.ticks()                                              # noqa: F821
    m = s.size()
    print('PLAYER TYPES  /' + START, flush=True)
    s.cmd('lab as %s %s' % (P, START))
    return m, time.time()


def end(m, t, name, seconds=240):
    l = s.wait('%s|%s' % (DONE, BAD), seconds, m)
    f = farm._typed(START, l, DONE, BAD, time.time() - t, m)  # noqa: F821
    f['command'] = '/%s (%s)' % (START, name)
    return l


def check(name, ok, text): return farm.check(name, ok, text)  # noqa: F821


def folk(tag):
    c = farm.colony(tag)                                      # noqa: F821
    return {q['name']: (q.get('at'), q.get('health'), q.get('saturation')) for q in c[0]['citizens']} if c else {}


BOX = [(-1109, 60, 4915, -1050, 90, 5014), (-1153, 60, 4720, -1132, 90, 4740), (-1154, 60, 4996, -1138, 90, 5014)]
inside = lambda p: p is not None and any(b[0] <= p[0] < b[3] + 1 and b[1] <= p[1] <= b[4] and b[2] <= p[2] < b[5] + 1 for b in BOX)

if scene == 'first':
    places = [(-1079.5, 69, 4958.5), (-1094.5, 69, 4958.5), (-1059.5, 69, 4972.5), (-1089.5, 69, 4980.5), (-1099.5, 71, 4940.5), (-1061.5, 70, 4940.5), (-1064.5, 70, 5006.5), (-1141.5, 70, 4730.5)]
    s.cmd('summon minecraft:cow -1070.5 70 4940.5 {CustomName:\'"Berta"\'}')
    time.sleep(2)
    m, t = begin()
    l = s.wait(r'\[Garrison\] STOPPED[^\n]*named or tame|%s' % DONE, 60, m)
    check('a named cow stands there: nothing is started', bool(l) and 'STOPPED' in l and 'Berta at' in s.text(m), (l or 'no line')[-200:])
    for a, b in farm.chat(m): print('      ', a, b[:300], flush=True)        # noqa: F821
    s.cmd('kill @e[type=minecraft:cow,name=Berta]')
    time.sleep(1)
    farm.join('Friend', 'survival', ('-1069.5', '68', '4958.5'))             # noqa: F821
    s.cmd('effect give Friend minecraft:resistance infinite 4 true')         # the zombie of this scene killed him once
    a0 = folk('before-garrison')
    for i, p in enumerate(places): s.cmd('tp @e[type=minecolonies:citizen,limit=1,sort=random] %s %s %s' % p)
    s.cmd('summon minecraft:cow -1062.5 70 4940.5', 'summon minecraft:cow -1100.5 71 4940.5', 'summon minecraft:zombie -1090.5 70 4958.5 {ArmorItems:[{},{},{},{id:"minecraft:iron_helmet",count:1}]}')
    time.sleep(1)
    m, t = begin()
    l = s.wait(ASK, 60, m)
    check('a player stands there: he is asked to leave', bool(l), (l or 'no line')[-160:])
    time.sleep(20)
    n = s.ask('execute if block -1071 69 4958 minecraft:gray_concrete run say STREETTHERE', r'STREETTHERE', 3)
    check('nothing is built while he stands there', n is None, 'street block at -1071 69 4958: %s' % ('there' if n else 'not there'))
    for i, p in enumerate(places): s.cmd('tp @e[type=minecolonies:citizen,limit=1,sort=random] %s %s %s' % p)            # colonists come back while we wait
    m1 = s.size()
    s.cmd('tp Friend ' + OUT)
    l = s.wait(r'\[Garrison\] Area loaded', 60, m1)
    check('he leaves: the work starts by itself', bool(l), (l or 'no line')[-120:])
    time.sleep(1.5)
    m2 = s.size()
    s.cmd('tp Friend -1075.5 70 4958.5')
    l = s.wait(r'Please step out; I go on when it is empty|%s' % DONE, 20, m2)
    check('he walks in again in the middle: the work waits', bool(l) and 'step out' in l, (l or 'no line')[-140:])
    time.sleep(5)
    s.cmd('tp Friend ' + OUT)
    end(m, t, 'colonists, cows, a zombie and a second player there')
    b0 = folk('after-garrison')
    check('colonists: all there, none in the work area or inside a block', set(b0) == set(a0) and not [k for k, q in b0.items() if q[1] is not None and q[1] < 10],
          '%d before, %d after; lowest health %s; still in the area: %s' % (len(a0), len(b0), min([q[1] for q in b0.values() if q[1] is not None] or [None]), [q[0] for q in b0.values() if q[0] and inside(q[0] if isinstance(q[0], list) else [float(x) for x in re.findall(r'-?[\d.]+', str(q[0]))[:3]])]))
    check('the second player lives', (health('Friend') or 0) >= 18, 'health %s at %s' % (health('Friend'), pos('Friend')))
    l = s.ask('execute as @e[type=minecraft:cow,x=-1300,dx=300,y=-64,dy=300,z=4700,dz=400] run data get entity @s Pos', r'entity data', 5)
    print('       a cow is at', (l or 'nowhere')[-90:], flush=True)

if scene == 'stay':
    who = {'Friend': (-1086.5, 68, 4971.5, 'a hollow that is filled over his head'), 'Guest': (-1052.5, 70, 5003.5, 'the place of a tree trunk'), 'Sleeper': (-1088.5, 70, 4921.5, 'the place of the climbing wall')}
    for n in who: farm.join(n, 'survival', tuple(OUT.split()))                # noqa: F821
    m, t = begin()
    l = s.wait(r'\[Garrison\] Area loaded', 90, m)
    for n, p in who.items(): s.cmd('tp %s %s %s %s' % (n, *p[:3]))
    low, last = {n: 99 for n in who}, 0
    while time.time() - t < 400:
        if s.wait('%s|%s' % (DONE, BAD), 0.7, m): break
        for n in who:
            h = health(n)
            if h is not None: low[n] = min(low[n], h)
        if time.time() - last > 20: last = time.time(); print('       %4.0f s  %s' % (time.time() - t, {n: pos(n) for n in who}), flush=True)
    end(m, t, 'three players stay in the work area')
    time.sleep(12)
    for n, p in who.items():
        q, h = pos(n), health(n)
        clear = s.ask('execute at %s if block ~ ~0.1 ~ #garrison:air if block ~ ~1.62 ~ #garrison:air run say CLEAR%s' % (n, n), 'CLEAR' + n, 4)
        check('%s stood on %s' % (n, p[3]), bool(q) and q[1] >= 69.9 and bool(clear) and (h or 0) >= 16 and low[n] >= 10, 'now at %s, health %s (lowest %s), head and feet free: %s' % (q, h, low[n], bool(clear)))

if scene == 'cut':
    m, t = begin()
    l = s.wait(r'\[Garrison\] Area loaded', 90, m)
    time.sleep(2.5)
    m1 = s.size()
    s.cmd('save-all flush')
    l = s.wait(r'Saved the game', 60, m1)
    done = re.search(DONE, s.text(m))
    check('the world is saved in the middle of the work', bool(l) and not done, 'saved: %s, finished already: %s' % (bool(l), bool(done)))
    farm.again('crash')                                                        # noqa: F821
    l = s.wait('%s|%s' % (DONE, BAD), 90, 0)
    check('after the power cut the work goes on by itself', bool(l) and bool(re.search(DONE, l)), (l or 'no line within 90 s')[-200:])
    if not l:
        m, t = begin()
        end(m, t, 'typed again after the power cut')
    # a clean stop in the middle of a repair run
    farm.step('function garrison:reset')                                       # noqa: F821
    m, t = begin()
    s.wait(r'\[Garrison\] Area loaded', 90, m)
    time.sleep(2)
    farm.again('stop')                                                         # noqa: F821
    l = s.wait('%s|%s' % (DONE, BAD), 90, 0)
    check('after a clean stop in the middle the work goes on by itself', bool(l) and bool(re.search(DONE, l)), (l or 'no line within 90 s')[-200:])

if scene == 'why':                                                              # what is saved, and what happens after the start
    import gzip
    import os

    def level(tag):
        b = gzip.decompress(open(os.path.join(farm.w, 'level.dat'), 'rb').read())   # noqa: F821
        i = b.find(b'ScheduledEvents'); seg = b[i:i + 6000]; names = re.findall(rb'[a-z_0-9.]+:[a-z_0-9./]+', seg)
        print('       %s: scheduled in level.dat: %s' % (tag, sorted({q.decode() for q in names if b'minecraft:function' not in q})), flush=True)
        return b'garrison:tick' in b

    def look(tag):
        m = s.size()
        s.cmd('scoreboard players list step', 'scoreboard players list late', 'data get storage garrison:base', 'time query gametime', 'forceload query',
              'execute unless loaded -1104 70 4912 run say UNLOADED A', 'execute unless loaded -1056 70 5008 run say UNLOADED B', 'execute unless loaded -1136 70 4720 run say UNLOADED C', 'execute unless loaded -1184 70 4896 run say UNLOADED D')
        time.sleep(1.5)
        t = [q.split(']: ')[-1][:260] for q in s.text(m).split('\n') if q.strip() and 'CHAT to' not in q]
        print('       %s | %s' % (tag, ' | '.join(t)[:1500]), flush=True)
    for how in ('crash', 'stop'):
        m, t = begin()
        s.wait(r'\[Garrison\] Area loaded', 90, m)
        time.sleep(2)
        look('in the middle')
        m1 = s.size(); s.cmd('save-all flush'); s.wait(r'Saved the game', 60, m1)
        a = level('after save-all')
        if how == 'stop':
            s.stop(); farm.keep_console(); a = level('after the clean stop'); farm.start()      # noqa: F821
        else:
            farm.again('crash')                                                 # noqa: F821
        check('%s: the next step is in the saved level file' % how, a, a)
        for i in range(6):
            look('%d s after the start' % (15 + 6 * i)); time.sleep(4.5)
            if re.search(DONE, s.text(0)): break
        level('now on disk')
        l = s.wait('%s|%s' % (DONE, BAD), 200, 0)
        check('%s: the work goes on by itself' % how, bool(l) and bool(re.search(DONE, l)), (l or 'no line within 200 s')[-200:])
        look('at the end')
        if not l:
            m, t = begin(); end(m, t, 'typed again')
        farm.step('function garrison:reset')                                    # noqa: F821

if scene in ('odd', 'odd2'):                                                     # odd2 = without the player who never leaves (that part takes 5 minutes)
    PAD, HERE = '@e[x=-1215..-1160,z=4840..4875,limit=1,sort=nearest]', '@e[x=-1105..-1080,z=4990..5014,limit=1,sort=nearest]'      # the Humvee of the real land stands at -1199.4 71.6 4857.4
    SPOTS = {(-1095, 69, 4957): ('minecraft:chest[facing=north]{Items:[{Slot:0b,id:"minecraft:diamond",count:3}]}', 'minecraft:chest', 'minecraft:gray_concrete'),
             (-1088, 70, 4921): ('minecraft:crafting_table', 'minecraft:crafting_table', 'minecraft:ladder'),
             (-1154, 70, 5005): ('create:mechanical_drill[facing=up]', 'create:mechanical_drill', 'minecraft:iron_bars')}
    OVER = (-1065, 74, 5006)
    there = lambda c, b, w: s.ask('execute if block %d %d %d %s run say YES%s' % (*c, b, w), 'YES%s' % w, 4) is not None
    untouched = lambda w: not there((-1071, 69, 4958), 'minecraft:gray_concrete', w + 'a') and not there((-1060, 69, 5008), 'minecraft:dirt', w + 'b') and not there((-1140, 69, 4738), 'minecraft:smooth_stone', w + 'c')
    noforce = lambda: bool(s.ask('forceload query', r'No force loaded chunks', 10))

    def tell(m):
        for a, b in farm.chat(m): print('      ', a, b[:260], flush=True)                     # noqa: F821

    def car(sel, to):
        l = s.ask('sable teleport %s %s' % (sel, to), r'eleport|rror|ncorrect|nknown|No sub|not found', 20)
        time.sleep(4)
        i = s.ask('sable info %s' % (HERE if sel == PAD else PAD), r'Position|No sub|not found|rror', 20)
        print('       vehicle: %s | %s' % (str(l)[-110:].strip(), str(i)[-110:].strip()), flush=True)
        return 'Position' in str(i)

    # 1. a player who never leaves
    if scene == 'odd':
        farm.join('Friend', 'survival', ('-1083.5', '69', '4958.5'))                                # noqa: F821
        s.cmd('effect give Friend minecraft:resistance infinite 4 true', 'effect give Friend minecraft:saturation infinite 0 true')
        m, t = begin()
        l = s.wait(ASK, 60, m)
        check('a player stands there: he is asked to leave', bool(l), (l or 'no line')[-160:])
        s.cmd('tick sprint 18400')
        l = s.wait(r'\[Garrison\] STOPPED[^\n]*|%s' % DONE, 600, m)
        s.wait(r'[Ss]print completed', 300, m)
        tell(m)
        check('he never leaves: it stops by itself and says so', bool(l) and 'STOPPED, nothing was changed' in l, (l or 'no line')[-260:])
        check('nothing was changed and no chunk stays forced', untouched('one') and noforce(), 'street, building place and lane still as before')
        s.cmd('tp Friend ' + OUT)
    # 2. a parked Humvee
    ok = car(PAD, '-1092.5 71.65 5003.5')
    m, t = begin()
    l = s.wait(r'\[Garrison\] STOPPED[^\n]*|%s' % DONE, 90, m)
    tell(m)
    check('a Humvee stands on the ground: it stops and says so', ok and bool(l) and 'an assembled vehicle' in l, 'vehicle there: %s; %s' % (ok, (l or 'no line')[-240:]))
    check('nothing was changed for the Humvee, no chunk stays forced', untouched('two') and noforce(), 'as before')
    check('the Humvee is back at its place', car(HERE, '-1199.38 71.65 4857.43'), 'by the command of the vehicle mod')
    # 3. things of somebody in the way
    s.cmd(*['setblock %d %d %d %s' % (*c, q[0]) for c, q in SPOTS.items()], 'setblock %d %d %d minecraft:oak_planks' % OVER)
    time.sleep(1)
    m, t = begin()
    l = end(m, t, 'a chest, a table, a drill and planks of somebody in the way')
    x = s.text(m)
    for c in SPOTS: check('named in the chat: %d %d %d' % c, 'Something else stands at %d %d %d. I leave it alone.' % c in x, SPOTS[c][1])
    check('planks over the building place are named', 'Something stands over the building place "Courier 4"' in x, 'Courier 4')
    check('it says how many it left alone', 'Blocks left alone because something else stands there: 3.' in x, '3')
    l = s.ask('data get block -1095 69 4957 Items', r'has the following|not a block entity|no elements', 10)
    check('the things stand untouched, the diamonds are in the chest', all(there(c, q[1], 'k%d' % i) for i, (c, q) in enumerate(SPOTS.items())) and there(OVER, 'minecraft:oak_planks', 'kp') and 'diamond' in str(l) and 'count: 3' in str(l), str(l)[-120:])
    # 4. taken away, checked again
    s.cmd(*['setblock %d %d %d minecraft:air' % c for c in [*SPOTS, OVER]])
    m, t = begin()
    l = s.wait('%s|%s|Already built' % (DONE, BAD), 60, m)
    check('typed again: nothing to do', bool(l) and 'Already built' in l, (l or 'no line')[-140:])
    farm.step('function garrison:reset')                                                         # noqa: F821
    m, t = begin()
    end(m, t, 'the things are gone: a repair')
    x = s.text(m)
    check('the empty places are filled', all(there(c, q[2], 'r%d' % i) for i, (c, q) in enumerate(SPOTS.items())) and 'Something' not in x and 'left alone' not in x, 'street, ladder and rail are there now, nothing is named any more')
