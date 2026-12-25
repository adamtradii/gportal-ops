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


def calm(seconds=90):
    """waits until the server has nothing of its own start left to do: 5 seconds without a tick over 100 ms"""
    t = time.time()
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


PARTS = {k: v for k, v in list(globals().items()) if callable(v) and not k.startswith('_')}
try:
    for a in args: farm_say('=== ' + a); PARTS[a]()
finally:
    json.dump(LOG, open(farm.r + '/fuel-log.json', 'w'))
    inv = [re.sub(r'^.*?FUELLAB ', '', l) for l in S.text().split('\n') if 'FUELLAB invalidated' in l]
    open(farm.r + '/invalidated.txt', 'w').write('\n'.join(inv)); farm_say('invalidated %d times' % len(inv)); [farm_say('   ' + l[:900]) for l in inv[:12]]
