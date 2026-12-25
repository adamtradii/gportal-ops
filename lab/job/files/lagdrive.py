"""lagdrive.py <plan> [words]: driver of the lag study for a lab farm machine (a line of the job: run lagdrive.py main BFTHS 90). Only test servers. Nothing of the profiler leaves the machine: its upload address is
closed first, it saves to a file here, laglib reads sums out of it (method names, milliseconds) and deletes it. Results: result/lag/."""
import os, re, subprocess, sys, threading, time
farm, args = globals()['farm'], list(globals()['args'])
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.path.dirname(sys.argv[0])
sys.path.insert(0, HERE)
import laglib
from server import say, mask

# the owner's assembled vehicles: letter -> (what, place of the middle)
V = {'B': ('big aircraft 1946 blocks', (-999.5, 75.1, 4881.5)), 'F': ('aircraft with the floor 2294 blocks', (-1050.5, 70.8, 4819.3)), 'T': ('truck 741 blocks', (-1059.2, 74.8, 4895.4)),
     'H': ('Humvee 206 blocks', (-1223.8, 71.7, 4840.8)), 'S': ('small one 146 blocks', (-1054.5, 72.3, 4763.1)), 'P': ('piece on the truck 24 blocks', (-1071.6, 74.0, 4893.8))}
PAD, FIELD, FAR = (-1180.5, 69, 4862.5), (-1046.5, 71, 4850.5), None


def close_spark():
    """the profiler could send a profile to its website: on this machine that address leads nowhere"""
    subprocess.run(['sudo', '-n', 'sh', '-c', 'echo "127.0.0.1 spark-usercontent.lucko.me spark-usersockets.lucko.me spark.lucko.me bytebin.lucko.me" >> /etc/hosts'], capture_output=True)
    import socket
    try: a = socket.gethostbyname('spark-usercontent.lucko.me')
    except OSError: a = 'no address'
    say('upload address of the profiler now leads to %s' % a)
    return a in ('127.0.0.1', 'no address')


class Study:
    def __init__(self):
        self.s = farm.srv; self.prof_ok = close_spark(); self.new_lag()

    def new_lag(self):
        n = getattr(self, 'n', 0) + 1; self.n = n
        self.L = laglib.Lag(self.s, self.s.p.pid, say, os.path.join(farm.d, 'config', 'spark'), os.path.join(farm.r, 'lag' + ('' if n == 1 else str(n))))
        self.s.cmd('gamerule doDaylightCycle false', 'time set 6000', 'gamerule doWeatherCycle false', 'weather clear', 'sable name clear @e')
        d = re.findall(r'Creating physics pipeline for ResourceKey\[minecraft:dimension / ([a-z0-9_:]+)\]', self.s.text()); self.dims = [x for x in dict.fromkeys(d) if x != 'minecraft:overworld']

    def at(self, where, settle=20):
        self.L.go(*{'pad': PAD, 'field': FIELD}[where], settle); self.where = where

    def m(self, label, sec, prof=False, **k): return self.L.measure(label, sec, prof and self.prof_ok, self.where, **k)

    def others(self, stop):
        for d in self.dims: self.s.cmd('execute in %s run sable paused %s' % (d, 'true' if stop else 'false'), gap=0.03)
        time.sleep(2)

    def over(self, stop): self.s.cmd('sable paused %s' % ('true' if stop else 'false')); time.sleep(2)

    def warm(self, sec=60):
        """the machine learns the code: nothing is measured before both places have been visited twice"""
        for w in ('pad', 'field', 'pad', 'field'): self.at(w, 5); self.m('warm-up', sec)

    def awake(self, k, sec, label=None, prof=False, imp=0.3, **n):
        """a tiny push once a second keeps this vehicle from falling asleep (as a block that changes beside it, a player who builds on it, a bump would)"""
        x, y, z = V[k][1]; end = threading.Event()
        def go():
            while not end.is_set(): self.s.cmd('execute positioned %s %s %s run sable physics impulse @n[distance=..8] linear 0 %s 0' % (x, y, z, imp), gap=0); end.wait(1.0)
        t = threading.Thread(target=go, daemon=True); t.start(); time.sleep(3); r = self.m(label or V[k][0] + ' kept awake', sec, prof, awake=k, **n); end.set(); t.join(); time.sleep(8); return r

    def steps(self, n, everywhere=False):
        """physics steps per tick: in the overworld only, or in every dimension (what the setting in the file does)"""
        for d in ['minecraft:overworld'] + (self.dims if everywhere else []): self.s.cmd('execute in %s run sable debug config substeps %d' % (d, n), gap=0.03)
        time.sleep(3)

    def drop(self, k):
        self.s.cmd('sable name clear @e'); ok = self.L.remove(V[k][1], 6 if k != 'P' else 2)
        if k == 'T': time.sleep(1); self.L.remove(V['P'][1], 12)                   # its hoses hang on it
        time.sleep(8); return ok


def main(order='BFTHS', sec='90', *_):
    st, sec = Study(), float(sec); st.warm(min(60, sec)); left = list(order)
    st.at('field'); st.m('all six vehicles', sec, True, there=''.join(left)); st.at('pad'); st.m('all six vehicles', sec, True, there=''.join(left))
    st.awake('F', 60, there=''.join(left)); st.at('field'); st.awake('F', 60, None, True, there=''.join(left))
    for k in order:
        st.at('field'); ok = st.drop(k); farm.check('taken away: ' + V[k][0], ok, 'left: %s' % st.L.vehicles()); left.remove(k)
        p = len(left) in (len(order) - 1, 0)
        st.m('without ' + V[k][0], sec, p, there=''.join(left)); st.at('pad'); st.m('without ' + V[k][0], sec, p, there=''.join(left))
    for i in (1, 2):
        st.others(True); st.m('no vehicle, other dimensions paused %d' % i, 60, i == 1, there='', others='paused')
        st.others(False); st.m('no vehicle, other dimensions run %d' % i, 60, False, there='')
    st.s.cmd('fill -1196 76 4813 -1177 85 4813 air replace create:mechanical_drill'); time.sleep(5); st.m('no vehicle, 200 drills gone', 60, False, there='')
    st.at('field'); st.m('no vehicle, before the plain aircraft goes', 60, False, there='')
    st.s.cmd('fill -1078 70 4850 -1050 79 4894 air'); time.sleep(3); st.s.cmd('kill @e[type=item]'); time.sleep(10); st.m('no vehicle, plain aircraft gone', 60, True, there='')


def settings(sec='60', *_):
    """what the switches of the owner bring, with all vehicles there: steps per tick, physics of the empty dimensions, physics off"""
    st, sec = Study(), float(sec); st.warm(60)
    for w in ('field', 'pad'):
        st.at(w)
        for i in (1, 2):
            p = i == 1
            st.m('2 steps %d' % i, sec, p, set='2'); st.steps(1); st.m('1 step in the overworld %d' % i, sec, p, set='1')
            st.steps(1, True); st.m('1 step in every dimension %d' % i, sec, p, set='1all'); st.steps(2, True)
            st.others(True); st.m('other dimensions paused %d' % i, sec, p, set='others'); st.over(True); st.m('all physics paused %d' % i, sec, p, set='none'); st.others(False); st.over(False); time.sleep(5)
        if w == 'field':
            st.awake('F', sec, 'floor aircraft kept awake, 2 steps', set='2F'); st.steps(1, True); st.awake('F', sec, 'floor aircraft kept awake, 1 step in every dimension', set='1F'); st.steps(2, True); st.m('2 steps 3', sec, set='2')


# ---------------------------------------------------------------- second set of plans: what in a vehicle costs, settings by file, nobody near
WHEELS = {'B': [(20481030, 127, 20491270), (20481028, 127, 20491270), (20481025, 127, 20491284), (20481033, 127, 20491284), (20481025, 127, 20491281), (20481033, 127, 20491281)],
          'T': [(20481030, 126, 20487178), (20481033, 126, 20487178), (20481027, 126, 20487178), (20481033, 126, 20487181), (20481027, 126, 20487181), (20481030, 126, 20487181), (20481020, 126, 20487178), (20481017, 126, 20487178), (20481020, 126, 20487181), (20481017, 126, 20487181)],
          'H': [(20481029, 128, 20481034), (20481036, 128, 20481034), (20481029, 128, 20481036), (20481036, 128, 20481036)]}
ASM = {'B': '20481029 130 20491270', 'T': '20481016 127 20487183', 'H': '20481033 129 20481035', 'F': '20481025 131 20489224', 'S': '20481031 128 20483087'}      # the lever of each vehicle, in its own coordinates


def tires(st, k, on):
    m = st.s.size()
    for p in WHEELS[k]: st.s.cmd('data merge block %d %d %d {CurrentStack:{count:1,id:"offroad:large_tire"}}' % p if on else 'data remove block %d %d %d CurrentStack' % p, gap=.05)
    time.sleep(10); n = len(re.findall('Modified block data', st.s.text(m))); v = st.L.vehicles(); x, y, z = V[k][1]
    q = min(v, key=lambda a: abs(a[0] - x) + abs(a[2] - z)) if v else None; farm.check('%s: tires %s' % (V[k][0], 'on' if on else 'off'), n == len(WHEELS[k]), '%d of %d changed; the vehicle now: %s' % (n, len(WHEELS[k]), q)); return q


def press(st, at, label):
    """pulls the lever of a Physics Assembler; the longest ticks of the next 100"""
    m = st.s.size(); st.s.cmd('lagasm ' + at); st.s.wait(r'LAGA ', 60, m); st.s.wait(r'LAGT', 30, st.s.size()); time.sleep(1.5); st.s.wait(r'LAGT', 30, st.s.size())
    a = sorted((x for _, b in st.L.ticks_since(m) for x in b), reverse=True)[:4]; say('%s: longest ticks %s ms; lines "Too many chained": %d; %s' % (label, [round(x) for x in a], st.s.text(m).count('Too many chained'), [l[-120:] for l in st.s.text(m).split('\n') if 'LAGA' in l and 'CHAT' not in l]))
    st.L.rows.append(dict(label=label, longest=a)); return a


def glue(st, x0, y0, z0, x1, y1, z1):
    """a box of honey glue round the blocks x0..x1, y0..y1, z0..z1, as the owner makes it with two clicks"""
    cx, cz = (x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2
    return st.s.ask('summon simulated:honey_glue %s %s %s {From:[%sd,0d,%sd],To:[%sd,%sd,%sd]}' % (cx, y0, cz, x0 - cx, z0 - cz, x1 + 1 - cx, y1 + 1 - y0, z1 + 1 - cz), r'Summoned|Unable|rror|Invalid|Expected|Unknown', 10)


def parts(sec='60', *_):
    """what in a vehicle costs the time: its wheels on the ground (tires off and on again), the floor under the floor aircraft (asleep, awake, apart, together again without the floor)"""
    st, sec = Study(), float(sec); st.warm(60); st.at('field')
    st.m('all six 1', sec, True, state='all')
    for i, k in enumerate('BTH'):
        tires(st, k, False); st.m(V[k][0] + ' without tires', sec, k == 'B', state='-' + k); tires(st, k, True); st.m('all six %d' % (i + 2), sec, state='all')
    for k in 'BTH': tires(st, k, False)
    st.m('no vehicle on tires: all asleep', sec, True, state='asleep')
    st.awake('F', sec, 'only the floor aircraft awake', state='asleep, F awake'); st.awake('S', sec, 'only the small one awake', state='asleep, S awake')
    for k in 'BTH': tires(st, k, True)
    st.m('all six 5', sec, state='all'); st.awake('F', sec, 'floor aircraft kept awake', True, state='F awake')
    press(st, ASM['F'], 'floor aircraft taken apart by its lever'); time.sleep(8); st.m('floor aircraft taken apart', sec, state='F apart')
    farm.check('glue boxes above the floor', True, '%s / %s' % (glue(st, -1068, 70, 4799, -1033, 81, 4841), glue(st, -1052, 69, 4804, -1050, 70, 4807)))
    press(st, '-1051 72 4809', 'floor aircraft together again without the floor'); time.sleep(12); v = st.L.vehicles(); q = min(v, key=lambda a: abs(a[0] + 1051) + abs(a[2] - 4819)); farm.check('it is a vehicle again', abs(q[2] - 4819) < 12, str(q))
    st.m('floor aircraft without the floor', sec, True, state='F new'); V['F'] = (V['F'][0], q[:3]); st.awake('F', sec, 'floor aircraft without the floor, kept awake', imp=0.1, state='F new, awake')
    press(st, ASM['B'], 'big aircraft taken apart by its lever'); time.sleep(8); st.m('big aircraft taken apart', sec, state='F new, B apart')
    st.s.cmd('sable name clear @e', 'sable remove @e'); time.sleep(10); st.m('no vehicle, B lies there as blocks', sec, True, state='none, B apart')
    st.s.cmd('fill -1034 70 4864 -1000 86 4905 air', 'fill -999 70 4864 -965 86 4905 air'); time.sleep(4); st.s.cmd('kill @e[type=item]'); time.sleep(10); st.m('no vehicle, B gone too', sec, state='none')


def files(sec='60', *_):
    """the settings in the files, each with a real restart: steps per tick (config/sable-server.toml), simulation distance (server.properties)"""
    sec = float(sec); st = None; prop, tom = os.path.join(farm.d, 'server.properties'), os.path.join(farm.d, 'config', 'sable-server.toml')
    def put(path, key, val):
        t = open(path).read(); t2, n = re.subn(r'(?m)^(\s*%s\s*=\s*).*$' % re.escape(key), lambda m: m.group(1) + str(val), t); open(path, 'w').write(t2); return n
    for i, (label, sub, sim) in enumerate([('as it is', 2, 10), ('1 step', 1, 10), ('simulation 8', 2, 8), ('simulation 6', 2, 6), ('as it is', 2, 10), ('1 step', 1, 10), ('1 step, simulation 6', 1, 6)]):
        if farm.end - time.time() < 480: say('no time for ' + label); break
        n = put(tom, 'sub_level_substeps_per_tick', sub), put(prop, 'simulation-distance', sim)
        if i: farm.again('stop'); st.new_lag()
        else: st = Study()
        farm.check('setting ' + label, n == (1, 1), 'steps %d, simulation distance %d, lines changed %s' % (sub, sim, n)); time.sleep(20)
        for w in ('field', 'pad', 'field', 'pad'): st.at(w, 12); st.m('warm-up ' + label, 40, sub=sub, sim=sim)
        for w in ('field', 'pad'): st.at(w, 12); st.m(label, sec, i < 4, sub=sub, sim=sim, round=i)


def far(sec='60', *_):
    """what do vehicles cost while nobody is near: player far away, nobody online; with the vehicles and after they were removed"""
    st, sec = Study(), float(sec); st.warm(45); s = st.s
    def away(x, z, label, prof=False, **n):
        s.cmd('execute in minecraft:overworld run tp Tester %d 150 %d' % (x, z)); time.sleep(4); s.cmd('execute positioned %d 0 %d positioned over motion_blocking run tp Tester ~ ~ ~' % (x, z)); time.sleep(45); return st.m(label, sec, prof, **n)
    def nobody(label, **n):
        s.cmd('lab leave Tester'); time.sleep(60); r = st.m(label, sec, True, **n); farm.join('Tester', 'survival', PAD); s.cmd('effect give Tester minecraft:resistance infinite 4 true', 'effect give Tester minecraft:saturation infinite 0 true'); return r
    st.at('field'); st.m('all six, beside them', sec, state='all, near')
    for i in (1, 2): away(-1440, 4862, 'all six, player 215 blocks from the nearest %d' % i, i == 1, state='all, far')
    nobody('all six, nobody online', state='all, nobody')
    st.at('field', 40); st.m('all six, beside them 2', sec, state='all, near'); s.cmd('sable name clear @e', 'sable remove @e'); time.sleep(10); farm.check('no vehicle left', not st.L.vehicles(), str(st.L.vehicles()))
    st.m('no vehicle, same place', sec, True, state='none, near')
    for i in (1, 2): away(-1440, 4862, 'no vehicle, player at the far place %d' % i, i == 1, state='none, far')
    nobody('no vehicle, nobody online', state='none, nobody'); st.at('field', 40); st.m('no vehicle, same place 2', sec, state='none, near')


def threads(sec='60', *_):
    """the physics library uses one helper thread per processor (4 here, 64 on the owner's machine): the same server started with other numbers of helpers"""
    sec = float(sec); st = None
    for i, n in enumerate(['', '64', '1', '', '64']):
        if farm.end - time.time() < 420: say('no time for ' + n); break
        os.environ.pop('RAYON_NUM_THREADS', None)
        if n: os.environ['RAYON_NUM_THREADS'] = n
        if i: farm.again('stop'); st.new_lag()
        else: st = Study()
        k = len([1 for t in os.listdir('/proc/%d/task' % st.s.p.pid)]); farm.check('helpers %s' % (n or 'as it is'), True, 'threads of the server: %d' % k); time.sleep(20)
        for w in ('field', 'pad', 'field'): st.at(w, 12); st.m('warm-up helpers %s' % (n or 'as it is'), 40, helpers=n)
        st.m('helpers %s' % (n or 'as it is'), sec, i < 3, helpers=n); st.others(True); st.m('helpers %s, other dimensions paused' % (n or 'as it is'), sec, helpers=n, others='paused'); st.others(False); st.awake('F', sec, 'helpers %s, floor aircraft awake' % (n or 'as it is'), helpers=n)


def shapes(sec='40', *_):
    """is it the number of blocks or the touching? bodies of smooth stone on a stone platform high over the airfield, asleep and kept awake; everything else stays as it is"""
    st, sec = Study(), float(sec); st.warm(45); s = st.s; X, Z, Y = -1130, 4785, 111
    s.cmd('fill %d %d %d %d %d %d minecraft:stone' % (X - 4, Y - 1, Z - 4, X + 40, Y - 1, Z + 48)); st.at('field', 15); st.m('nothing on the platform 1', sec, shape='none')
    def one(name, fills, box, n):
        for a in fills: s.cmd('fill %d %d %d %d %d %d minecraft:smooth_stone' % (X + a[0], Y + a[1], Z + a[2], X + a[3], Y + a[4], Z + a[5]))
        time.sleep(3); m = s.size(); s.cmd('sable assemble area %d %d %d %d %d %d' % (X, Y, Z, X + box[0] - 1, Y + box[1] - 1, Z + box[2] - 1)); time.sleep(12); c = (X + box[0] / 2, Y + .5, Z + box[2] / 2)
        v = st.L.vehicles(); q = min(v, key=lambda a: abs(a[0] - c[0]) + abs(a[1] - c[1]) + abs(a[2] - c[2])) if v else None; ok = bool(q) and abs(q[1] - Y) < 8 and abs(q[0] - c[0]) < 6; farm.check('test body ' + name, ok, '%s; %s' % (q, [l[-110:] for l in s.text(m).split('\n') if 'ssembled' in l and 'CHAT' not in l][:1]))
        if not ok: return
        V['X'] = (name, tuple(q[:3])); st.m(name + ', asleep', sec * .75, shape=name, blocks=n, state='asleep'); st.awake('X', sec, name + ', awake', True, shape=name, blocks=n, state='awake')
        V['X'] = (name, tuple(min(st.L.vehicles(), key=lambda a: abs(a[0] - q[0]) + abs(a[1] - q[1]) + abs(a[2] - q[2]))[:3])); st.L.remove(V['X'][1], 9); time.sleep(4); s.cmd('fill %d %d %d %d %d %d air' % (X - 4, Y, Z - 4, X + 40, Y + 16, Z + 48))
    one('plate 35 x 43 lying flat', [(0, 0, 0, 34, 0, 42)], (35, 1, 43), 1505)
    one('the same plate on four legs', [(0, 1, 0, 34, 1, 42), (0, 0, 0, 0, 0, 0), (34, 0, 0, 34, 0, 0), (0, 0, 42, 0, 0, 42), (34, 0, 42, 34, 0, 42)], (35, 2, 43), 1509)
    one('block 11 x 12 x 11', [(0, 0, 0, 10, 11, 10)], (11, 12, 11), 1452)
    one('plate 17 x 22 lying flat', [(0, 0, 0, 16, 0, 21)], (17, 1, 22), 374)
    one('plate 35 x 43, two thick', [(0, 0, 0, 34, 1, 42)], (35, 2, 43), 3010)
    st.m('nothing on the platform 2', sec, shape='none')
    one('plate 35 x 43 lying flat, again', [(0, 0, 0, 34, 0, 42)], (35, 1, 43), 1505)
    st.m('nothing on the platform 3', sec, shape='none')


def people(st):
    m = st.s.size(); st.s.cmd('lab list ' + os.path.join(farm.r, 'lag', 'folk.json')); st.s.wait(r'LAB list|LAB command failed', 60, m)
    try: import json; c = json.load(open(os.path.join(farm.r, 'lag', 'folk.json')))[0]; return c['people'], sum(z.get('job') is not None for z in c['citizens']), len(c['buildings'])
    except Exception as e: return ('?', type(e).__name__, 0)


def evening(sec='90', *_):
    """the finished base (start world full) with the owner's vehicles: 25 people, then 50; the floor aircraft asleep and awake; at the end without vehicles"""
    st, sec = Study(), float(sec); st.warm(60); farm.check('people, with work, buildings', True, str(people(st)))
    def round_(who, prof):
        for w in ('field', 'pad'): st.at(w); st.m('all vehicles, %s people' % who, sec, prof, people=who, state='all')
        for w in ('pad', 'field'): st.at(w, 10); st.awake('F', 60, 'floor aircraft awake, %s people' % who, people=who, state='F awake')
    round_(25, True)
    for i in range(25): st.s.cmd('minecolonies citizens spawnNew 1', gap=.4)
    time.sleep(5); st.s.cmd('lab as Tester colony jobs'); time.sleep(75); farm.check('people, with work, buildings', True, str(people(st))); round_(50, True)
    farm.check('people, with work, buildings', True, str(people(st))); st.at('field'); st.s.cmd('sable name clear @e', 'sable remove @e'); time.sleep(10); farm.check('no vehicle left', not st.L.vehicles(), str(st.L.vehicles()))
    for w in ('field', 'pad'): st.at(w); st.m('no vehicle, 50 people', sec, w == 'pad', people=50, state='none')
    st.at('field'); st.m('no vehicle, 50 people, again', 60, people=50, state='none')


def hole(sec='40', *_):
    """why does the aircraft with the floor cost ten times as much as a plate of the same size: the plate on open ground, the plate stuck in its own hole (as the airbase floor), the hole one block wider, the aircraft itself"""
    st, sec = Study(), float(sec); st.warm(30); s = st.s; X, Z, Y = -1130, 4785, 111; W = (X - 4, Z - 4, X + 40, Z + 48)
    s.cmd('fill %d %d %d %d %d %d minecraft:stone' % (W[0], Y - 1, W[1], W[2], Y - 1, W[3])); st.at('field', 15)
    def one(name, rim):
        """rim: None = no wall round the plate, 0 = the wall touches it on all sides, 1 = one block of air between"""
        s.cmd('fill %d %d %d %d %d %d air' % (W[0], Y, W[1], W[2], Y + 6, W[3]))
        if rim is not None: s.cmd('fill %d %d %d %d %d %d minecraft:stone' % (W[0], Y, W[1], W[2], Y, W[3])); s.cmd('fill %d %d %d %d %d %d air' % (X - rim, Y, Z - rim, X + 34 + rim, Y, Z + 42 + rim))
        s.cmd('fill %d %d %d %d %d %d minecraft:smooth_stone' % (X, Y, Z, X + 34, Y, Z + 42)); time.sleep(3); s.cmd('sable assemble area %d %d %d %d %d %d' % (X, Y, Z, X + 34, Y, Z + 42)); time.sleep(12)
        near = lambda: min(st.L.vehicles(), key=lambda a: abs(a[0] - X - 17.5) + abs(a[1] - Y) + abs(a[2] - Z - 21.5)); q = near(); farm.check('test body ' + name, abs(q[1] - Y) < 3 and q[3] == 1505, str(q))
        V['X'] = (name, tuple(q[:3])); st.m(name + ', asleep', sec * .75, shape=name, state='asleep'); st.awake('X', sec, name + ', awake', True, shape=name, state='awake'); say('it lies now at %s' % (near(),)); V['X'] = (name, tuple(near()[:3])); st.L.remove(V['X'][1], 9); time.sleep(4)
    st.m('nothing 1', sec, shape='none'); one('plate on open ground', None); one('plate in its own hole', 0); one('plate in a wider hole', 1); st.m('nothing 2', sec, shape='none'); st.awake('F', sec, 'floor aircraft awake', True, shape='F', state='awake'); one('plate in its own hole, again', 0); st.m('nothing 3', sec, shape='none')


PLANS = {'main': main, 'settings': settings, 'parts': parts, 'files': files, 'far': far, 'threads': threads, 'shapes': shapes, 'evening': evening, 'hole': hole}
if args: PLANS[args[0]](*args[1:])
