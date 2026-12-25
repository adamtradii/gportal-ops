"""fueltest.py <part> [<part> ...]: driver of the lab farm for fuel_pack.zip (test only). Levers, valve, engine and keys are used as a player's hand does (lab mod "use", pressKey of the key board)."""
import json, os, re, time

HERE = os.path.dirname(os.path.abspath(__file__)); S = farm.srv; ok = farm.check; W = 'Tester'
T = lambda x, y, z: (20481000 + x, y, 20487100 + z)                     # a block of the truck in its own coordinates
P = lambda p: '%d %d %d' % tuple(p)
DOCK_LEVER, PUMP_LEVER, VALVE, VALVE2, ENGINE = (-1067, 72, 4894), T(27, 129, 83), T(26, 128, 82), T(25, 130, 81), (-1064, 72, 4891)
LINE = [(30, 128, 81), (30, 129, 81), (29, 129, 81), (28, 129, 81), (27, 129, 81), (26, 129, 81), (25, 129, 81), (24, 129, 81), (24, 130, 81)]
R, F = 82, 70
LOG = []


def lab(cmd, pat, seconds=15):
    l = S.ask('fuellab ' + cmd, r'FUELLAB (?:%s|failed)' % pat, seconds)
    return re.sub(r'^.*?FUELLAB ', '', l).strip() if l else 'NO ANSWER to ' + cmd


def state(tag='x'):
    l = lab('state ' + tag, 'state'); i = l.find('{')
    d = json.loads(l[i:]) if i >= 0 else {'bad': l}; d['tag'] = tag; LOG.append(d); return d


def short(s):
    if 'bad' in s: return s['bad']
    p, d, n = s['port'] or {}, s['dock'] or {}, s.get('pipe') or {}
    q = lambda c: '%s mB %s%s' % (c.get('mb'), c.get('state'), ' DOCKED' if c.get('docked') else '') if isinstance(c, dict) else str(c)
    return 'tick %s | truck %s | port %s | dock %s | small %s | towers %s | valve %s | pumps truck %s %s dock %s | engine %s | pipe at the port: %s' % (
        s['t'], s['truck'], q(p), q(d), s['small'], s['towers'], s['valve'], s['pump1'], s['pump2'], s.get('dpump'), s['engine'], json.dumps(n))


def show(tag): s = state(tag); farm_say('   [%s] %s' % (tag, short(s))); return s


def farm_say(t): print(time.strftime('%H:%M:%S', time.gmtime()), t, flush=True)


def nets(tag):
    for p in LINE: farm_say('      %s %s' % (tag, lab('truck %d %d %d' % p, 'truck')))


def use(p, what=''):
    l = S.ask('lab use %s %s' % (W, P(p)), r'LAB .* uses |LAB command failed', 15) or 'no answer'
    farm_say('   hand on %s: %s' % (what or P(p), l.split('LAB ')[-1][:200])); return l


def click(p, side, what=''):
    l = lab('hand %s %s' % (P(p), side), 'hand on'); farm_say('   click on %s: %s' % (what or P(p), l[:330])); return l


def hand(item, n=1): S.cmd('item replace entity %s weapon.mainhand with %s %d' % (W, item, n) if item else 'item replace entity %s weapon.mainhand with minecraft:air' % W); time.sleep(.3)


def coal(n=64):
    hand('minecraft:coal', n); click(ENGINE, 'north', 'red engine with %d coal' % n); hand(None)


def valve(on):
    """two red wheels turn the same valve: the one on the side, else the one on top"""
    for p, n in ((VALVE, 'side wheel'), (VALVE2, 'top wheel'), (VALVE, 'side wheel')):
        if state('valve')['valve'] == on: return True
        click(p, 'south' if p == VALVE else 'up', n); s = until(lambda s: s['valve'] == on, 8, 'valve'); farm_say('   %s: valve open: %s' % (n, state('valve')['valve']))
    return state('valve')['valve'] == on


def key(k): farm_say('   ' + lab('key %d' % k, 'key \\d+ pressed')); time.sleep(1)


def until(test, seconds, tag='wait', step=.5):
    t = time.time(); s = state(tag)
    while not test(s):
        if time.time() - t > seconds: return None
        time.sleep(step); s = state(tag)
    return s


def flow(seconds, tag):
    """mB that reached the truck's tank, and per tick"""
    a = state(tag + ' begin'); time.sleep(seconds); b = state(tag + ' end')
    n, t = b['truck'] - a['truck'], b['t'] - a['t']; farm_say('   [%s] %d mB in %d ticks = %.1f a tick | port %s | %s' % (tag, n, t, n / max(1, t), (b['port'] or {}).get('mb'), json.dumps((b.get('pipe') or {}).get('net')))); return n, t, b


def docked(s): return bool(s['port'] and s['port']['docked'] and s['dock'] and s['dock']['docked'] and s['port']['state'] == 'LOCKED')


def release(how='lever'):
    use(DOCK_LEVER, 'dock lever') if how == 'lever' else key(R)
    s = until(lambda s: not (s['port'] and s['port']['docked']), 20, 'release'); time.sleep(3); return s


def dock(how='lever'):
    use(DOCK_LEVER, 'dock lever') if how == 'lever' else key(R)
    t = time.time(); s = until(docked, 40, 'docking'); farm_say('   docked: %s after %.1f s' % (bool(s), time.time() - t)); return s


def fill_towers(mb=432000):
    for c in ((-1096, 70, 4889), (-1096, 70, 4899)): S.cmd('data merge block %s {TankContent:{Fluid:{id:"createdieselgenerators:diesel",amount:%d}}}' % (P(c), mb))
    time.sleep(1)


def calm(seconds=90, after=0):
    """waits until the server has nothing of its own start left to do: 5 seconds without a tick over 100 ms; after: at least so many seconds since the server was ready (at server tick 900 another script of ours loads its Java classes: 283 ms once)"""
    t = time.time(); m = re.findall(r'\[(\d\d):(\d\d):(\d\d)[^\]]*\] \[Server thread/INFO\] \[minecraft/DedicatedServer\]: Done \(', S.text()) if after else []
    if m: g = time.gmtime(); up = ((g.tm_hour - int(m[-1][0])) * 3600 + (g.tm_min - int(m[-1][1])) * 60 + g.tm_sec - int(m[-1][2])) % 86400; farm_say('   the server is up for %d s' % up); time.sleep(max(0, min(after, after - up)))
    while time.time() - t < seconds:
        farm.ticks(); time.sleep(5); k = farm.ticks()
        if k and k['longest_ms'] < 100: break
    farm_say('   calm after %.0f s: %s' % (time.time() - t, k))


def begin():
    """towers, diesel, dock; the truck stands in the way and is parked"""
    calm(); farm.type('function fuel:start'); fill_towers(); show('towers full')
    farm.type('function fuel:dock'); time.sleep(5); S.cmd('gamerule doDaylightCycle false', 'time set noon'); return show('dock built')


def ready():
    """port out, docked, valve open, coal"""
    key(R); s = until(lambda s: s['port'] and s['port']['out'], 15, 'port'); ok('key R brings the filling port out', bool(s), short(s or state('port')))
    s = dock(); ok('the lever docks the truck', bool(s), short(s or state('dock')))
    valve(True); s = state('valve'); ok('the red valve opens', s['valve'], short(s))
    coal(64); time.sleep(5)


def cause():
    begin(); farm_say('   ' + lab('watch %s' % P(T(30, 128, 82)), 'watching')); farm_say('   ' + lab('watch %s' % P(T(23, 130, 78)), 'watching')); nets('before')
    ready(); show('ready')
    n, t, s = flow(40, 'first filling'); ok('first filling runs', n > 2000, '%d mB in %d ticks' % (n, t)); nets('first filling')
    release(); show('released'); nets('released'); time.sleep(10); show('released 10 s')
    dock(); n, t, s = flow(30, 'second filling'); ok('FAULT: second filling stands still', n < 100, '%d mB in %d ticks; %s' % (n, t, short(s))); nets('second filling')
    time.sleep(1); farm_say('--- the lever "Switch power pump" off, 3 s, on'); use(PUMP_LEVER, 'pump lever'); time.sleep(3); show('pumps off'); use(PUMP_LEVER, 'pump lever'); time.sleep(2)
    n, t, s = flow(30, 'after pump lever'); ok('CURE: pump lever off and on', n > 1000, '%d mB in %d ticks; %s' % (n, t, short(s))); nets('after pump lever')
    m = S.size()
    for i in range(3):
        release(); dock(); n, t, s = flow(20, 'docking %d without the pump lever' % (i + 3)); ok('docking %d without the pump lever' % (i + 3), None, '%d mB in %d ticks; %s' % (n, t, short(s)))
        use(PUMP_LEVER, 'pump lever'); time.sleep(3); use(PUMP_LEVER, 'pump lever'); time.sleep(2)
        n, t, s = flow(20, 'docking %d with the pump lever' % (i + 3)); ok('docking %d with the pump lever' % (i + 3), n > 1000, '%d mB in %d ticks' % (n, t))
    release()


# ---------------------------------------------------------------- filling again and again
def port_out():
    if not (state('port?')['port'] or {}).get('out'): key(R)
    return until(lambda s: s['port'] and s['port']['out'], 15, 'port')


def flip(off=3.0):
    """the owner's step: pump lever down, wait, up"""
    use(PUMP_LEVER, 'pump lever'); time.sleep(off); use(PUMP_LEVER, 'pump lever'); time.sleep(1.5)


def pumps_run(): return bool(state('pumps')['pump1'])


def truck_mb(mb): S.cmd('data merge block %s {TankContent:{Fluid:{id:"createdieselgenerators:diesel",amount:%d}}}' % (P(T(23, 130, 78)), mb)); time.sleep(1); return state('truck set')['truck']


def total(s): return s['truck'] + (s['port'] or {}).get('mb', 0) + (s['dock'] or {}).get('mb', 0) + s['small'] + sum(s['towers'])


def one(i, off=3.0, need=400, seconds=10, name=''):
    """one docking with the owner's step; True when it flows"""
    d = dock(); q = state('q'); a = q['truck']; flip(off); n, t, s = flow(seconds, 'docking %s' % i)
    return ok('docking %s%s' % (i, name), bool(d) and n >= need, '%d mB in %d ticks after the step (%.1f a tick), truck %d; before the step it stood at %d' % (n, t, n / max(1, t), s['truck'], a))


def away_and_back():
    """drives off and comes back: port in, 20 blocks away, parked again by the command, port out"""
    key(R); S.cmd('execute centered_in_sub_level @e[name=EWMTT905,limit=1] out_sub_level @e[name=EWMTT905,limit=1] run sable teleport @e[volume=72,mass=18..20,distance=..12,sort=nearest,limit=1] ~ ~0.3 ~14')
    S.cmd('sable teleport @e[name=EWMTT905] -1059.23 75.2 4918.03 -180 0'); time.sleep(5)
    typed('park', 'is parked at the dock'); time.sleep(4); key(R); return until(lambda s: s['port'] and s['port']['out'], 15, 'port')


def ten():
    begin(); ready(); n, t, s = flow(15, 'docking 1'); ok('docking 1 (the first ever)', n > 300, '%d mB in %d ticks' % (n, t)); good = 0
    for i in range(2, 12):
        release()
        if i in (4, 7, 10): away_and_back()
        good += bool(one(i))
    ok('ten dockings in a row with the step', good == 10, '%d of 10' % good); release()


def restart():
    begin(); ready(); n, t, s = flow(15, 'docking 1'); ok('docking 1', n > 300, '%d mB' % n)
    farm.again('stop'); calm(); s = show('after a clean restart while docked'); ok('still docked after the restart', docked(s), short(s)); n, t, s = flow(15, 'goes on by itself'); ok('after the restart it goes on by itself', n > 300, '%d mB in %d ticks' % (n, t))
    release(); one('2 (after the restart)'); release(); show('released, pumps run, now a restart'); farm.again('stop'); calm(); show('started, not docked')
    d = dock(); n, t, s = flow(10, 'after a restart in between, without the step'); ok('restart between two dockings, without the step', None, '%d mB in %d ticks: %s' % (n, t, 'needs the step too' if n < 100 else 'flows'))
    flip(); n, t, s = flow(10, 'with the step'); ok('restart between two dockings, with the step', n > 400, '%d mB in %d ticks' % (n, t))
    for i in (4, 5): release(); one('%d (after two restarts)' % i)
    S.cmd('save-all flush'); S.wait('Saved the game', 120, S.size()); time.sleep(6); farm.again('crash'); calm(); s = show('after a power cut while docked'); n, t, s = flow(10, 'after the power cut'); ok('power cut while docked: goes on or needs the step', None, '%d mB in %d ticks, docked %s' % (n, t, docked(s)))
    if docked(s): release()
    one('6 (after the power cut)'); release(); one('7'); release()


def half():
    begin(); truck_mb(432000); ready(); n, t, s = flow(10, 'half full, first docking'); ok('half full truck, first docking', n > 200, '%d mB in %d ticks, truck %d' % (n, t, s['truck']))
    for i in (2, 3, 4): release(); one('%d (half full)' % i)
    release(); truck_mb(863000); dock(); flip(); a = state('almost full'); s = until(lambda s: s['truck'] >= 864000, 60, 'almost full') or state('full?'); time.sleep(8); z = state('full')
    ok('almost full truck: filled up, stops at exactly 864,000, nothing lost', z['truck'] == 864000 and abs(total(z) - total(a)) < 100001, 'truck %d, all tanks together %d before, %d after (the pipe itself holds the rest)' % (z['truck'], total(a), total(z)))
    release(); s = show('full truck released'); truck_mb(100000); time.sleep(5); show('emptied to 100 buckets')
    dock(); n, t, s = flow(10, 'full - released - emptied - docked, without the step'); ok('full, emptied, docked again: without the step', None, '%d mB in %d ticks' % (n, t)); flip(); n, t, s = flow(10, 'with the step'); ok('full, emptied, docked again: with the step', n > 400, '%d mB in %d ticks' % (n, t))
    for i, off in ((5, 0.15), (6, 0.5), (7, 1.0), (8, 0.15), (9, 0.5)): release(); one(i, off, 300, 10, ' (lever down only %.2f s)' % off)
    release(); farm_say('--- pumps off while docking: only one move of the lever'); good = 0
    for i in range(10, 14):
        if pumps_run(): use(PUMP_LEVER, 'pump lever'); time.sleep(1)
        dock(); use(PUMP_LEVER, 'pump lever'); time.sleep(1.5); n, t, s = flow(10, 'docking %d, pumps only on while filling' % i); good += n > 300; ok('docking %d, pumps off before, on after docking' % i, n > 300, '%d mB in %d ticks' % (n, t)); use(PUMP_LEVER, 'pump lever'); time.sleep(1); release()
    ok('pumps on only while filling', good == 4, '%d of 4' % good)


def whole():
    """from empty to full in one go, with exactly the coal the owner is told"""
    begin(); key(R); until(lambda s: s['port'] and s['port']['out'], 15, 'port'); dock(); valve(True); a = show('empty'); coal(21); t0 = a['t']; last = a
    while time.time() < farm.end - 150:
        m = S.size(); S.cmd('tick sprint 1200'); S.wait(r'[Ss]print completed|not sprinting', 200, m); s = state('whole'); farm_say('   tick %d: truck %d, port %s, towers %s, engine %s' % (s['t'] - t0, s['truck'], (s['port'] or {}).get('mb'), s['towers'], s['engine']))
        if s['truck'] >= 864000 or s['truck'] == last['truck'] and s['t'] - t0 > 4000: break
        last = s
    ok('an empty truck gets full with 21 pieces of coal', s['truck'] == 864000, 'truck %d after %d ticks (%.1f minutes), engine %s, towers %s' % (s['truck'], s['t'] - t0, (s['t'] - t0) / 1200, s['engine'], s['towers']))
    time.sleep(5); z = state('full'); ok('nothing lost', z['truck'] == 864000, 'before %d, after %d mB in all tanks' % (total(a), total(z))); release(); show('released full')
    fill_towers(); truck_mb(200000); coal(3); time.sleep(6); dock(); n, t, s = flow(10, 'without the step'); flip(); n2, t2, s = flow(10, 'with the step'); ok('the next filling after a full one', n2 > 300, 'without the step %d mB, with the step %d mB in %d ticks' % (n, n2, t2)); release()


def rate():
    """how fast, and what makes it faster"""
    begin(); ready(); n, t, s = flow(30, 'as it is'); base = n / t
    use(T(32, 128, 80), 'rear lever low'); use(T(32, 129, 80), 'rear lever high'); time.sleep(3); nets('rear in'); n, t, s = flow(30, 'rear connectors in'); r1 = n / t
    key(67); time.sleep(3); nets('all in'); n, t, s = flow(30, 'rear and top connector in'); r2 = n / t
    use(T(32, 128, 80), 'rear lever low'); use(T(32, 129, 80), 'rear lever high'); time.sleep(3); n, t, s = flow(30, 'only the top connector in'); r3 = n / t
    ok('speed of filling', None, 'as it is %.1f, rear connectors in %.1f, rear and top in %.1f, only top in %.1f mB a tick' % (base, r1, r2, r3)); release()


# ---------------------------------------------------------------- the commands themselves
CELLS = json.load(open(HERE + '/fuel_cells.json'))


def names(places):
    q, o = farm.r + '/q.txt', farm.r + '/a.txt'; open(q, 'w').write(''.join('%d %d %d\n' % tuple(p[:3]) for p in places)); l = S.ask('dress cells %s %s' % (q, o), r'DRESS cells|failed', 60)
    out = [x.split('\t')[1].split('[')[0] for x in open(o)] if l and 'failed' not in l else []; [os.remove(f) for f in (q, o) if os.path.exists(f)]; return out


def land(stage, tag=''):
    """0 = the base as it was, 1 = towers with tanks and the pieces of pipe under them, 2 = dock and its pipe too, 'old' = what the first pack (6bcf330b) builds: no pieces of pipe under the towers"""
    n = 0; odd = []; old = stage == 'old'; stage = 2 if old else stage
    for part, new in (('tower', stage >= 1), ('feed', stage >= 1 and not old), ('dock', stage >= 2)):
        for c, have in zip(CELLS[part], names(CELLS[part])):
            if have != (c[4] if new else c[3]): n += 1; odd.append('%d %d %d is %s' % (*c[:3], have))
    return ok('   the land: %s%s' % ('tanks and dock of the first pack' if old else ('as before', 'tanks', 'tanks and dock')[stage], tag), n == 0, '%d of %d places wrong %s' % (n, sum(map(len, CELLS.values())), odd[:4]))


def typed(cmd, want, who=W, limit=250, seconds=20):
    """types it and reads what the pack says"""
    farm.ticks(); m = S.size(); S.cmd('lab as %s function fuel:%s' % (who, cmd)); l = S.wait(r'CHAT to %s: \[Fuel\] .*(?:%s)|Unknown function|Unknown or incomplete' % (who, want), seconds, m); time.sleep(1.5); k = farm.ticks(); txt = S.text(m)
    said = [x.split('CHAT to %s: ' % who)[1] for x in txt.split('\n') if 'CHAT to %s: [Fuel]' % who in x]
    ok('/function fuel:%s -> %s' % (cmd, want[:60]), bool(l) and 'Unknown' not in l and k['longest_ms'] < limit, 'longest tick %s ms | %s' % (k['longest_ms'], ' | '.join(q[:230] for q in said))); return said


def empty_towers():
    for c in ((-1096, 70, 4889), (-1096, 70, 4899), (-1088, 70, 4889), (-1088, 70, 4899)): S.cmd('data modify block %s TankContent set value {}' % P(c))
    time.sleep(1); return state('towers empty')['towers']


def objective(): m = S.size(); S.cmd('scoreboard objectives list'); time.sleep(.8); return ' [fuel]' in S.text(m) or '[fuel]' in S.text(m)


def cycle():
    calm(); land(0); typed('dock', 'fuel:start first'); typed('park', 'no dock yet'); typed('dock_off', 'There is no dock'); typed('undo', 'has no tank'); land(0)
    typed('start', 'Done'); land(1); typed('start', 'have their tanks and pipes already'); land(1); typed('look', 'Tank 4')
    a = place('EWMTT905'); typed('dock', 'Done'); land(2); time.sleep(3); b = place('EWMTT905'); ok('the truck stands in its bay', b is not None and abs(b[0] + 1059.23) < .2 and abs(b[2] - 4900.03) < .2, '%s -> %s' % (a, b))
    typed('dock', 'there already'); typed('undo', 'still hangs on the towers'); typed('look', 'not docked'); typed('how', 'sixth|coal'); typed('park', 'is parked'); land(2)
    fill_towers(); key(R); until(lambda s: s['port'] and s['port']['out'], 15, 'port'); dock(); typed('look', 'Camelus, docked'); typed('dock_off', 'A truck is docked'); typed('park', 'A truck is docked'); land(2); release(); key(R); time.sleep(3); use(DOCK_LEVER, 'dock lever'); time.sleep(3); typed('park', 'lever at the dock is on'); use(DOCK_LEVER, 'dock lever'); time.sleep(3)
    typed('undo', 'still hangs'); coal(5); typed('dock_off', 'coal in the red engine'); hand(None); click(ENGINE, 'north', 'red engine, empty hand'); hand(None); time.sleep(1); typed('dock_off', 'are gone'); land(1); typed('dock_off', 'There is no dock')
    typed('undo', 'still holds fuel'); farm_say('   towers now %s' % empty_towers()); typed('undo', 'is as before'); land(0); ok('no score stays', not objective(), 'objective fuel: %s' % objective())
    typed('start', 'Done'); typed('dock', 'Done'); land(2); typed('dock_off', 'are gone'); typed('undo', 'is as before'); land(0)


def middle(sel):
    """where the middle of a vehicle is (the vehicle mod's own answer)"""
    l = S.ask('sable info %s' % sel, r'Position: -?[\d.]|No |not found|rror', 10) or ''; m = re.search(r'Position: (-?[\d.]+(?:E-?\d+)?) (-?[\d.]+(?:E-?\d+)?) (-?[\d.]+(?:E-?\d+)?)', l); return tuple(round(float(v), 3) for v in m.groups()) if m else None


def place(name): return middle('@e[name=%s,limit=1]' % name)


def crowd():
    """two players type at the same moment"""
    calm(after=80); farm.join('Friend', 'survival', [-1079.5, 70, 4888.5]); S.cmd('op Friend', 'effect give Friend minecraft:resistance infinite 4 true'); time.sleep(1)
    for cmds, stage in ((('start', 'start'), 1), (('dock', 'dock'), 2), (('dock', 'look'), 2), (('dock_off', 'dock_off'), 1), (('start', 'dock'), 2), (('dock_off', 'undo'), None), (('undo', 'start'), None), (('undo', 'undo'), 0), (('start', 'undo'), 0)):
        farm.ticks(); m = S.size(); S.cmd('lab as Tester function fuel:%s' % cmds[0], 'lab as Friend function fuel:%s' % cmds[1], gap=0); time.sleep(4); k = farm.ticks(); txt = S.text(m).split('\n')
        say = lambda who: ' / '.join(x.split('CHAT to %s: ' % who)[1][:110] for x in txt if 'CHAT to %s: [Fuel]' % who in x)
        ok('at the same moment: %s' % ' + '.join(cmds), k['longest_ms'] < 250, 'longest tick %s ms | Tester reads: %s | Friend reads: %s' % (k['longest_ms'], say('Tester'), say('Friend')))
        if stage is not None: land(stage)
        else: farm_say('   wrong places against tanks only / nothing: %s' % [sum(h != c[3 + v] for c, h in zip(CELLS['tower'], names(CELLS['tower']))) for v in (1, 0)])
    typed('undo', 'is as before|has no tank'); typed('undo', 'has no tank'); land(0)


def way():
    """vehicles, people and animals in the way"""
    calm(); typed('start', 'Done'); small = '@e[x=-1060..-1050,z=4758..4768,mass=..400,limit=1]'; S.cmd('sable sub_level name set %s Kite' % small, 'sable name set %s Kite' % small); time.sleep(1); ok('the small aircraft has a name for this test', place('Kite') is not None, str(place('Kite')))
    truck_away = 'sable teleport @e[name=EWMTT905] -1000.0 75.2 4930.0 -180 0'
    def kite(x, y, z, yaw=0): S.cmd('sable teleport @e[name=Kite] %s %s %s %s 0' % (x, y, z, yaw)); time.sleep(.25); return place('Kite')
    def hold(on): S.cmd('execute in minecraft:overworld run sable paused %s' % ('true' if on else 'false')); time.sleep(.3)
    hold(True)
    p = kite(-1066.0, 73.0, 4886.0); typed('dock', 'Another vehicle stands where the dock comes'); farm_say('   aircraft at %s (its middle is north of the dock, 4 blocks of it are in the dock)' % (p,)); land(1)
    p = kite(-1091.0, 73.0, 4895.0); typed('dock_off', 'There is no dock'); typed('undo', 'A vehicle stands in the window'); farm_say('   aircraft at %s' % (p,)); land(1)
    kite(-1054.5, 72.6, 4763.1); typed('dock', 'Done'); land(2); hold(False); time.sleep(3); hold(True)
    S.cmd('execute centered_in_sub_level @e[name=EWMTT905,limit=1] out_sub_level @e[name=EWMTT905,limit=1] run sable teleport @e[volume=72,mass=18..20,distance=..12,sort=nearest,limit=1] -1012.6 74.4 4930.0 -270 0', truck_away); time.sleep(1); farm_say('   truck now %s' % (place('EWMTT905'),))
    for q in ((-1060.0, 73.0, 4911.0), (-1081.0, 73.0, 4900.0), (-1060.0, 88.0, 4900.0)):
        p = kite(*q); typed('park', 'Another vehicle stands where the truck comes'); farm_say('   aircraft at %s' % (p,))
    p = kite(-1060.0, 73.0, 4913.4); a = place('EWMTT905'); farm_say('   aircraft at %s: beside the bay, no block in it' % (p,))
    farm.join('Guest', 'survival', [-1050.5, 70, 4902.5]); S.cmd('tp Guest -1050.5 70 4902.5'); time.sleep(1); typed('park', 'Somebody stands where the truck comes'); S.cmd('tp Guest -1079.5 70 4888.5'); time.sleep(1)
    S.cmd('summon minecraft:cow -1060.5 70 4900.5 {NoAI:1b,Tags:["fueltest"]}'); time.sleep(.7); typed('park', 'Somebody stands where the truck comes'); S.cmd('kill @e[tag=fueltest]'); time.sleep(1)
    hold(False); typed('park', 'is parked at the dock'); time.sleep(3); farm_say('   truck %s -> %s' % (a, place('EWMTT905')))
    farm_say('   ' + lab('hand %s up .5 .5' % P(T(15, 127, 81)), 'hand on')); time.sleep(1); l = S.ask('data get entity Tester RootVehicle', r'has the following|Found no|No entity', 8); farm_say('   sits: %s' % str(l)[-160:]); typed('park', 'is parked at the dock'); time.sleep(2); l = S.ask('data get entity Tester Pos', r'has the following', 8); farm_say('   the driver is at %s, health %s' % (str(l)[-70:], str(S.ask('data get entity Tester Health', r'has the following', 8))[-12:]))
    S.cmd('lab as Tester tp @s -1079.5 70 4890.5'); time.sleep(3); typed('dock_off', 'are gone'); land(1)
    S.cmd('tp Guest -1060.5 70 4894.5'); time.sleep(1); typed('dock', 'Somebody stands where the dock comes'); S.cmd('tp Guest -1079.5 70 4888.5'); time.sleep(1)
    S.cmd('setblock -1060 71 4900 minecraft:chest'); typed('dock', 'Something is built where the truck'); S.cmd('setblock -1060 71 4900 minecraft:air', 'setblock -1060 70 4894 minecraft:chest'); typed('dock', 'at -1060 70 4894'); S.cmd('setblock -1060 70 4894 minecraft:air', 'setblock -1080 67 4889 minecraft:stone'); typed('dock', 'way of the pipe \\(at -1080 67 4889'); S.cmd('setblock -1080 67 4889 minecraft:dirt'); land(1)
    typed('undo', 'is as before'); land(0)


def foreign():
    """another vehicle at the dock, and the owner's helicopter of blocks put together and taken apart beside it"""
    calm(); typed('start', 'Done'); typed('dock', 'Done'); land(2); S.cmd('execute centered_in_sub_level @e[name=EWMTT905,limit=1] out_sub_level @e[name=EWMTT905,limit=1] run sable teleport @e[volume=72,mass=18..20,distance=..12,sort=nearest,limit=1] -1012.6 74.4 4930.0 -270 0', 'sable teleport @e[name=EWMTT905] -1000.0 75.2 4930.0 -180 0'); time.sleep(4)
    S.cmd('fill -1068 70 4897 -1064 70 4901 minecraft:smooth_stone', 'fill -1066 71 4898 -1066 73 4898 minecraft:smooth_stone', 'setblock -1066 73 4898 minecraft:redstone_block', 'setblock -1066 73 4897 simulated:docking_connector[facing=north]'); time.sleep(2)
    l = S.ask('sable assemble area -1068 70 4897 -1064 73 4901', r'ssembl|rror|nknown', 15); farm_say('   ' + str(l)[-200:]); time.sleep(3); use(DOCK_LEVER, 'dock lever'); s = until(lambda s: s['dock'] and s['dock']['docked'], 20, 'foreign'); ok('a foreign vehicle docks', bool(s), short(s or state('foreign')))
    typed('look', 'It is not the Camelus'); typed('dock_off', 'A truck is docked'); typed('park', 'A truck is docked'); coal(3); time.sleep(8); s = show('foreign vehicle, engine runs'); typed('look', 'It is not the Camelus'); use(DOCK_LEVER, 'dock lever'); time.sleep(3); typed('look', 'not docked'); typed('park', 'Another vehicle stands where the truck comes'); land(2)
    S.cmd('sable remove @e[x=-1067..-1065,z=4897..4901,volume=..200,limit=1]'); time.sleep(2)
    m = [(-1066, 70, 4889), (-1066, 71, 4889), (-1065, 71, 4889)]; box = [(x, y, z) for y in range(70, 82) for z in range(4850, 4896) for x in range(-1080, -1048)]; a = names(box); l = lab('asm -1063 73 4877', 'asm'); time.sleep(3); b = names(box); gone = [(p, u) for p, u, v in zip(box, a, b) if u != v]
    ok("the helicopter's lever takes no block of the dock", land(2, ' (helicopter put together)'), '%s; %d blocks went with it, of the dock: %s' % (l, len(gone), [p for p, _ in gone if p in m]))
    heli = '@e[x=-1072..-1054,z=4855..4888,limit=1]'; w = middle(heli); q = re.findall(r'-?[\d.]+', (S.ask('execute centered_in_sub_level %s run fuellab here h' % heli, r'FUELLAB here|rror|not', 10) or '').split('here h')[-1]); farm_say('   helicopter: middle %s, in its own blocks %s' % (w, q))
    if w and len(q) >= 3:
        o = [int(float(v) // 1) for v in q]; near = [(o[0] + i, o[1] + j, o[2] + k) for j in range(-10, 11) for i in range(-18, 19) for k in range(-26, 27)]; found = [p for p, u in zip(near, names(near)) if u == 'simulated:physics_assembler']; farm_say('   its assembler: %s' % found)
        l = lab('asm %d %d %d' % found[0], 'asm') if found else 'no assembler found'; time.sleep(4); c = names(box); ok('taken apart again: every block is back', c == a, '%s at %s; %d places differ' % (l, found, sum(u != v for u, v in zip(a, c)))); land(2)
    else: ok('taken apart again', None, 'the helicopter was not found')


# ---------------------------------------------------------------- clean stop and power cut
def region_file(): return os.path.join(farm.w, 'region', 'r.-3.9.mca')


def graft(src, dst, chunks):
    """puts single chunks of an older region file into a newer one: land that was saved only in part"""
    a, b = open(src, 'rb').read(), bytearray(open(dst, 'rb').read())
    for cx, cz in chunks:
        i = 4 * ((cx & 31) + 32 * (cz & 31)); o = int.from_bytes(a[i:i + 3], 'big') * 4096; n = a[i + 3] * 4096; assert o and n
        while len(b) % 4096: b += b'\0'
        k = len(b) // 4096; b += a[o:o + n]; b[i:i + 3] = k.to_bytes(3, 'big'); b[i + 3] = n // 4096
    open(dst, 'wb').write(bytes(b))


CH = [(-69, 305), (-68, 305), (-67, 305), (-66, 305), (-69, 306), (-68, 306)]


def saved():
    m = S.size(); S.cmd('save-all flush'); S.wait('Saved the game', 200, m); time.sleep(8)


def cut():
    """the server ends in the same moment, by a clean stop or a power cut; then the same line again"""
    import shutil
    calm(); stage = {'start': (0, 1), 'dock': (1, 2), 'dock_off': (2, 1), 'undo': (1, 0)}
    for how in args[1:2] or ['stop']:
        for cmd, done in (('start', 'Done|have their tanks and pipes'), ('dock', 'Done|there already'), ('dock_off', 'are gone|There is no dock'), ('undo', 'is as before|has no tank')):
            saved(); m = S.size(); S.cmd('lab as Tester function fuel:%s' % cmd, gap=0)
            if how == 'crash': S.wait(r'CHAT to Tester: \[Fuel\]', 10, m, .02)
            farm.again(how); calm(); have = [sum(h != c[3 + v] for part in ('tower', 'feed', 'dock') for c, h in zip(CELLS[part], names(CELLS[part]))) for v in (0, 1)]
            ok('%s in the moment of fuel:%s: after the start' % (how, cmd), None, 'places that are not as before the pack: %d, not as with everything built: %d; truck at %s' % (have[0], have[1], place('EWMTT905')))
            typed(cmd, done); land(stage[cmd][1])


def torn():
    """a power cut when only a part of the 6 chunks was written, and the truck not: made by hand from two saved states"""
    import shutil
    calm(); keep = farm.r + '/../torn'; shutil.rmtree(keep, ignore_errors=True); os.makedirs(keep); sub = os.path.join(farm.w, 'sublevels')
    def snap(n): shutil.copy(region_file(), '%s/%s.mca' % (keep, n)); shutil.copytree(sub, '%s/%s' % (keep, n))
    def again(old, new, chunks, truck_old):
        """the state <new> with the chunks (and the vehicles) of <old>"""
        farm.srv.stop(); farm.keep_console(); shutil.copy('%s/%s.mca' % (keep, new), region_file()); graft('%s/%s.mca' % (keep, old), region_file(), chunks); shutil.rmtree(sub); shutil.copytree('%s/%s' % (keep, old if truck_old else new), sub); farm.start(); calm()
    farm.srv.stop(); farm.keep_console(); snap('0'); farm.start(); calm(); typed('start', 'Done'); saved(); farm.srv.stop(); farm.keep_console(); snap('1'); farm.start(); calm(); typed('dock', 'Done'); time.sleep(4); saved(); farm.srv.stop(); farm.keep_console(); snap('2'); farm.start(); calm()
    again('0', '1', [CH[1], CH[4]], False); farm_say('--- tanks of tower 2 and 3 not saved'); typed('start', 'Done'); land(1)
    again('1', '2', [], True); farm_say('--- dock saved, truck not: it stands in the dock'); farm_say('   truck %s' % (place('EWMTT905'),)); land(2, ' (truck stands in it)'); typed('park', 'is parked at the dock'); time.sleep(4); farm_say('   truck %s' % (place('EWMTT905'),)); land(2)
    key(R); until(lambda s: s['port'] and s['port']['out'], 15, 'port'); fill_towers(); dock(); valve(True); coal(3); time.sleep(3); n, t, s = flow(10, 'filling after all that'); ok('the truck can be filled after that', n > 200, '%d mB in %d ticks' % (n, t)); release()
    again('1', '2', [CH[2], CH[5]], True); farm_say('--- middle of the dock not saved, truck not'); typed('dock', 'Done'); time.sleep(3); land(2); farm_say('   truck %s' % (place('EWMTT905'),)); typed('dock_off', 'are gone|coal'); land(1)
    again('2', '1', [CH[2], CH[0]], False); farm_say('--- taken away, but one half of it is still there'); typed('dock_off', 'are gone'); land(1); typed('undo', 'is as before'); land(0)


def look():
    """what fuel:look says in each state on the way to a full truck"""
    begin(); typed('look', 'not docked'); key(R); until(lambda s: s['port'] and s['port']['out'], 15, 'port'); dock()
    def says(want, why):
        m = S.size(); typed('look', 'Camelus, docked'); l = S.wait(r'CHAT to Tester: \[Fuel\] (?:Nothing flows|It is filling|The truck is full).*', 8, m); time.sleep(.5); ok('fuel:look when %s' % why, bool(l) and re.search(want, l) is not None, str(l).split('[Fuel] ')[-1][:200])
    says('red engine at the dock is cold', 'no coal was put in'); coal(20); time.sleep(3)
    says("valve is shut", 'the valve is shut'); valve(True); time.sleep(3)
    says('It is filling. Minutes left.*about (2[5-9]|3[0-9])\\.', 'it fills'); use(PUMP_LEVER, 'pump lever'); time.sleep(3)
    says('"Switch power pump" is off', 'the pump lever is off'); use(PUMP_LEVER, 'pump lever'); time.sleep(3); says('It is filling', 'the lever is up again')
    release(); typed('look', 'not docked'); dock(); time.sleep(2); says('Turn the truck.s lever "Switch power pump" off .down., wait a second', 'docked for the second time'); flip(); says('It is filling', 'the step was done')
    truck_mb(856000); time.sleep(1); says('It is filling. Minutes left.*about [12]\\.', 'almost full'); until(lambda s: s['truck'] >= 864000, 60, 'full'); time.sleep(3); says('The truck is full', 'full')
    release(); truck_mb(300000); empty_towers(); S.cmd('data modify block -1066 70 4889 TankContent set value {}'); time.sleep(1); dock(); flip(); time.sleep(25); says('no diesel at the dock|It is filling', 'the towers are empty (the rest of the pipe may still come)'); show('towers empty')
    fill_towers(); time.sleep(25); farm_say('--- a creative blaze cake instead of coal'); hand('create:creative_blaze_cake', 1); click(ENGINE, 'north', 'red engine with a creative blaze cake'); hand(None); time.sleep(4); show('cake'); n, t, s = flow(15, 'with the cake'); ok('a creative blaze cake in the red engine', None, '%d mB in %d ticks, engine %s' % (n, t, s['engine'])); typed('dock_off', 'A truck is docked'); release(); typed('dock_off', 'are gone|coal in the red engine')


# ---------------------------------------------------------------- the pipeline from the oil station: here a stand-in for the oil station's own pack
MP, GT = 'mekanism:basic_mechanical_pipe', 'create:fluid_tank'
LINE_D = ['-1119 67 4732 -1119 68 4732', '-1119 67 4733 -1119 67 4895', '-1118 67 4895 -1100 67 4895']
LINE_G = ['-1115 65 4732 -1115 68 4732', '-1119 65 4732 -1116 65 4732', '-1119 65 4733 -1119 65 4895', '-1118 65 4895 -1100 65 4895']
SRC = {'diesel': (-1120, 70, 4731), 'gasoline': (-1116, 70, 4731)}; PULLS = {'diesel': (-1119, 69, 4732), 'gasoline': (-1115, 69, 4732)}
CORNER = {1: (-1096, 70, 4889), 2: (-1088, 70, 4889), 3: (-1096, 70, 4899), 4: (-1088, 70, 4899)}


def held(p):
    l = S.ask('data get block %s TankContent.Fluid.amount' % P(p), r'has the following block data: \d+|Found no elements|not a block entity', 8) or ''; q = re.search(r'block data: (\d+)', l); return int(q[1]) if q else 0


def liquids():
    out = {}
    for n, p in CORNER.items(): l = S.ask('data get block %s TankContent.Fluid.id' % P(p), r'has the following block data|Found no elements|not a block entity', 8) or ''; q = re.search(r'createdieselgenerators:(\w+)', l); out[n] = q[1] if q else 'empty'
    return out


def put(k, mb, p=None): S.cmd('data merge block %s {TankContent:{Fluid:{id:"createdieselgenerators:%s",amount:%d}}}' % (P(p or SRC[k]), k, mb))


def lay():
    """tanks at place 1 and two buried pipes up to the block west of each inlet"""
    S.cmd('fill -1122 70 4728 -1112 80 4736 minecraft:air', 'fill -1120 70 4731 -1118 72 4733 ' + GT, 'fill -1116 70 4731 -1114 72 4733 ' + GT); time.sleep(2)
    for r in LINE_D + LINE_G: S.cmd('fill %s %s' % (r, MP))
    for p in PULLS.values(): S.cmd('setblock %s %s{connection:[I;0,2,0,0,0,0]}' % (P(p), MP))
    time.sleep(3)


def unlay():
    for r in LINE_D + LINE_G: S.cmd('fill %s minecraft:dirt' % r)
    S.cmd('fill -1120 69 4731 -1114 72 4733 minecraft:air'); time.sleep(2)


def arrive(k, mb, towers):
    """seconds until the liquid is in both towers"""
    a = state('before ' + k); t = time.time(); put(k, mb); s = until(lambda s: all(s['towers'][n - 1] > a['towers'][n - 1] + 500 for n in towers), 60, k); q = s or state(k); return s, 'after %.1f s, %d ticks: towers %s, small tank %s, source %d' % (time.time() - t, q['t'] - a['t'], q['towers'], q['small'], held(SRC[k]))


def line():
    """the pipeline and the towers in both orders"""
    calm()
    for order in ('towers first', 'pipe first'):
        farm_say('--- ' + order)
        if order == 'towers first': typed('start', 'Done'); typed('look', 'Pipeline from the oil station: not there yet'); lay()
        else: lay(); typed('look', 'pipes under the towers are missing'); typed('start', 'Done')
        land(1); typed('look', 'diesel and gasoline are joined')
        s, t = arrive('gasoline', 100000, (2, 4)); ok('%s: gasoline comes into towers 2 and 4' % order, bool(s) and s['towers'][0] == s['towers'][2] == 0, t)
        s, t = arrive('diesel', 100000, (1, 3)); ok('%s: diesel comes into towers 1 and 3' % order, bool(s), t); time.sleep(8); l = liquids(); ok('%s: each tower holds only its own liquid' % order, l == {1: 'diesel', 2: 'gasoline', 3: 'diesel', 4: 'gasoline'}, str(l))
        typed('dock', 'Done'); land(2); put('diesel', 216000); time.sleep(2); port_out(); dock(); valve(True); flip(); coal(5); time.sleep(20); a = state('a'); n, t, s = flow(20, 'truck fills while diesel comes'); ok('%s: the truck fills while the station sends diesel' % order, n > 5000, '%d mB in %d ticks, towers %s -> %s, source %d' % (n, t, a['towers'], s['towers'], held(SRC['diesel'])))
        S.cmd('data merge block %s {TankContent:{Fluid:{id:"createdieselgenerators:diesel",amount:300000}}}' % P(CORNER[1]), 'data modify block %s TankContent set value {}' % P(CORNER[3])); put('diesel', 1); time.sleep(1)
        release(); hand(None); click(ENGINE, 'north', 'red engine, empty hand'); hand(None)
        if order == 'towers first': farm.again('stop'); calm(); s, t = arrive('gasoline', 60000, (2, 4)); ok('after a restart gasoline goes on', bool(s), t); put('diesel', 60000); time.sleep(6); farm_say('   diesel after the restart: %s' % state('d')['towers'])
        typed('dock_off', 'are gone|coal in the red'); hand(None); click(ENGINE, 'north', 'red engine, empty hand'); hand(None); typed('dock_off', 'are gone|There is no dock'); typed('undo', 'still holds fuel')
        a = state('full')['towers']; typed('undo_full', 'is as before'); farm_say('   towers before undo_full: %s' % a); land(0); x = names([(-1100, 67, 4895), (-1100, 65, 4895)]); ok('%s: undo leaves the pipe of the oil station alone' % order, x == [MP, MP], str(x))
        typed('undo', 'has no tank'); land(0); unlay()
    # Create's pump needs a tank between itself and the pipe (FACTS): pump -> tank -> pipe set to pull -> inlet
    typed('start', 'Done'); S.cmd('setblock -1104 65 4895 ' + GT, 'setblock -1103 65 4895 create:mechanical_pump[facing=east]', 'setblock -1103 66 4895 create:cogwheel[axis=x]', 'setblock -1104 66 4895 create:creative_motor[facing=east]{ScrollValue:96}', 'setblock -1102 65 4895 ' + GT, 'setblock -1101 65 4895 %s{connection:[I;0,0,0,0,2,0]}' % MP, 'setblock -1100 65 4895 ' + MP); time.sleep(2); put('gasoline', 8000, (-1104, 65, 4895)); time.sleep(12)
    s = state('pump'); ok('Create pump, tank, pipe, inlet: gasoline comes into towers 2 and 4', s['towers'][1] + s['towers'][3] > 4000, 'towers %s, left before the pump %d' % (s['towers'], held((-1104, 65, 4895)))); typed('look', 'Pipeline from the oil station')


def oil(cmd, want, seconds=600):
    """a line of the oil station's pack"""
    farm.ticks(); m = S.size(); S.cmd('lab as Tester function oil:%s' % cmd); l = S.wait(r'\[Oil\] .*(?:%s|PROBLEM|Not started|STOPPED|Nothing was changed)' % want, seconds, m); time.sleep(3); k = farm.ticks(); said = list(dict.fromkeys(x.split('[Oil] ')[1][:170] for x in S.text(m).split('\n') if '[Oil] ' in x))
    return ok('/function oil:%s -> %s' % (cmd, want), bool(l) and not re.search('PROBLEM|Not started|STOPPED', l), 'longest tick %s ms | %s' % (k['longest_ms'], ' | '.join(said)[:900]))


STATION = {'diesel': (-1122, 70, 4725), 'gasoline': (-1122, 70, 4719)}             # corners of its two big product tanks


def station_sends(tag, seconds=150):
    """fuel into the station's big tanks, then: does it arrive in all four towers?"""
    for k, p in STATION.items(): put(k, 260000, p)
    a = state(tag); s = until(lambda s: all(q > p + 1500 or q >= 432000 for p, q in zip(a['towers'], s['towers'])), seconds, tag); q = s or state(tag)
    return ok('%s: diesel and gasoline of the station arrive in all four towers' % tag, bool(s) and liquids() == {1: 'diesel', 2: 'gasoline', 3: 'diesel', 4: 'gasoline'}, 'after %d ticks: %s -> %s, %s; left in the station %s' % (q['t'] - a['t'], a['towers'], q['towers'], liquids(), [held(p) for p in STATION.values()]))


def both():
    """fuel_pack and oil_pack in both orders, and each taken away while the other stays"""
    calm(); land(0); farm_say('--- towers and dock first'); typed('start', 'Done'); typed('dock', 'Done'); oil('start', 'Done\\. The oil station'); land(2); typed('look', 'diesel and gasoline are joined'); station_sends('towers first')
    typed('start', 'have their tanks and pipes already'); oil('undo', 'Are you sure'); oil('undo', 'Done\\. The oil station'); land(2, ' after oil:undo'); typed('look', 'Pipeline from the oil station: not there yet'); typed('dock_off', 'are gone'); typed('undo', 'still holds fuel'); typed('undo_full', 'is as before'); land(0)
    farm_say('--- oil station first'); oil('start', 'Done\\. The oil station'); typed('start', 'Done'); typed('dock', 'Done'); land(2); typed('look', 'diesel and gasoline are joined'); station_sends('oil station first')
    typed('dock_off', 'are gone'); typed('undo_full', 'is as before'); land(0, ' after undo_full, the station stands'); typed('look', 'pipes under the towers are missing'); typed('start', 'Done'); land(1); station_sends('towers again'); oil('undo', 'Are you sure'); oil('undo', 'Done\\. The oil station')
    x = [n for n in names([c[:3] for c in CELLS['feed']])]; farm_say('   my pieces after oil:undo: %d of 47 stand' % x.count(MP)); typed('start', 'Done|have their tanks and pipes already'); land(1); typed('undo_full', 'is as before'); land(0)


def real():
    """the order of the real server: the first pack built towers and dock, then the new fuel pack and the oil pack come in one stop"""
    import shutil
    new = os.path.join(farm.r, '..', 'fuel_new.zip'); shutil.copy(os.path.join(farm.w, 'datapacks', 'fuel_pack.zip'), new); swap(HERE + '/fuel_old.zip'); typed('start', 'Done. Every tower', limit=400); typed('dock', 'Done'); land('old'); saved(); swap(new)
    oil('start', 'Done\\. The oil station'); land(2, ' (oil:start laid my pieces too)'); typed('start', 'Done|have their tanks and pipes already'); land(2); typed('look', 'diesel and gasoline are joined'); station_sends('real order')
    port_out(); dock(); valve(True); flip(); coal(10); time.sleep(5); n, t, s = flow(20, 'truck fills'); ok('the truck fills from the station', n > 5000, '%d mB in %d ticks, towers %s' % (n, t, s['towers'])); release()
    farm.again('stop'); calm(); station_sends('after a restart'); one('2 (after a restart)'); release(); typed('look', 'diesel and gasoline are joined')


def swap(src):
    """another file as fuel_pack.zip while the server is stopped, as on the real server"""
    import shutil
    farm.srv.stop(); farm.keep_console(); shutil.copy(src, os.path.join(farm.w, 'datapacks', 'fuel_pack.zip')); farm.start(); calm()


def upgrade():
    """towers and dock stand from the first pack (6bcf330b), the truck is docked and filling; then the new file"""
    import shutil
    new = os.path.join(farm.r, '..', 'fuel_new.zip'); shutil.copy(os.path.join(farm.w, 'datapacks', 'fuel_pack.zip'), new); swap(HERE + '/fuel_old.zip')
    typed('start', 'Done. Every tower', limit=400); typed('dock', 'Done'); land('old')
    for n, k, mb in ((1, 'diesel', 300000), (3, 'diesel', 250000), (2, 'gasoline', 100000)): put(k, mb, CORNER[n])
    time.sleep(12); ready(); n, t, s = flow(15, 'first pack: filling'); ok('first pack: the truck fills', n > 300, '%d mB in %d ticks' % (n, t))
    S.cmd('save-all flush'); S.wait('Saved the game', 120, S.size()); time.sleep(4); swap(new); show('new file, truck still docked'); typed('look', 'Type /function fuel:start'); typed('look', 'Camelus, docked'); typed('dock', 'there already'); typed('dock_off', 'A truck is docked'); land('old')
    a = state('before start'); typed('start', 'Done'); land(2); b_ = state('after start'); ok('the tanks keep what is in them', abs(sum(a['towers']) + a['truck'] + a['small'] - sum(b_['towers']) - b_['truck'] - b_['small']) < 6000 and b_['towers'][1] == 100000, 'towers %s truck %d -> towers %s truck %d' % (a['towers'], a['truck'], b_['towers'], b_['truck']))
    n, t, s = flow(15, 'goes on filling'); ok('the truck goes on filling', n > 300, '%d mB in %d ticks' % (n, t)); typed('start', 'have their tanks and pipes already'); release(); one('2 (after the new file)'); release()
    typed('look', 'not docked'); typed('park', 'is parked'); hand(None); click(ENGINE, 'north', 'red engine, empty hand'); hand(None); typed('dock_off', 'are gone'); land(1); typed('undo', 'still holds fuel'); empty_towers(); time.sleep(1); typed('undo', 'is as before'); land(0)


def cost():
    """the longest tick of every function by itself, three times"""
    calm(); out = []
    def one_(f, n=3, wait=1.5):
        k = []
        for _ in range(n): farm.ticks(); S.cmd(f); time.sleep(wait); k.append(farm.ticks()['longest_ms'])
        out.append('%s %s' % (f.replace('execute as Tester at @s run ', '').replace('function fuel:', ''), '/'.join('%.0f' % v for v in k))); farm_say('   ' + out[-1])
    run = lambda f: 'execute as Tester at @s run function fuel:' + f
    S.cmd('scoreboard objectives add fuel dummy'); one_('seed', 4); one_(run('tower/1'), 1); one_('seed', 1); one_(run('tower/2'), 1); one_('seed', 1); one_(run('back/1'), 1); one_(run('back/2'), 1); one_('seed', 2)
    for f in ('cars/dock', 'cars/bay', 'cars/bay_own', 'truck/count', 'truck/check'): one_(run(f))
    one_(run('start'), 1, 3); one_(run('dock'), 1, 3); one_(run('dock'), 1); one_(run('truck/move')); one_(run('park')); one_(run('look'), 3, 3); one_(run('dock_off'), 1); one_(run('dock'), 1, 3); one_(run('dock_off'), 1); one_(run('undo'), 1); one_(run('start'), 1, 3); one_(run('undo'), 1); one_('seed', 3)
    ok('longest tick of each function in ms', None, ' | '.join(out))


PARTS = {k: v for k, v in list(globals().items()) if callable(v) and not k.startswith('_')}
try:
    for a in (args[:1] if args[0] == 'cut' else args): farm_say('=== ' + a); PARTS[a]()
finally:
    json.dump(LOG, open(farm.r + '/fuel-log.json', 'w'))
    inv = [re.sub(r'^.*?FUELLAB ', '', l) for l in S.text().split('\n') if 'FUELLAB invalidated' in l]
    open(farm.r + '/invalidated.txt', 'w').write('\n'.join(inv)); farm_say('invalidated %d times' % len(inv)); [farm_say('   ' + l[:900]) for l in inv[:12]]
