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


PLANS = {'main': main, 'settings': settings}
if args: PLANS[args[0]](*args[1:])
