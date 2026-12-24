#!/usr/bin/env python3
"""mistakes.py <n> <scenario>: what an owner does wrong, each once, on the same copy of the world (part D).  Every scenario starts from the uploaded server of `rehearse.py <n> --stages prep,upload`.
  order    airbase and hill: hill before airbase, buildings before the hill, typed in the Nether, standing in the way, typed twice, a second player joining in the middle
  order2   (goes on from order) the rest of the hill if the time ran out, then the buildings: somebody on the site, typed twice, by a second player, owner in the Nether; order3 = only the buildings
  stop1    the server is stopped in the middle of the airbase, started again; stopped in the middle of the hill, started again
  stop2    (goes on from stop1) stopped in the middle of the buildings, started again; the base must be complete
  kill     the server is cut off (no save) in the middle of the airbase, then of the hill, then of the buildings"""
import json, os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rehearse as R
from labsrv import S

T = R.PLAYER; U = 'Friend'


class M(R.Run):
    def see(self, cmd, pat, seconds, who=T, note=''):
        """types a command, waits for the line; returns (line or None, everything read meanwhile)"""
        s = self.srv; m = s.size(); self.log('%s TYPES  /%s   %s' % (who, cmd, note)); t = time.time(); s.cmd('lab as %s %s' % (who, cmd)); l = s.wait(pat, seconds, m); time.sleep(1.2); c = self.chat(m)
        for a, b, k in c[:14]: self.log('      %s %s%s' % (a, k, b[:260]))
        self.log('      -> %s after %.1f s' % ('came' if l else 'DID NOT COME: ' + pat, time.time() - t)); return l, c

    def goto(self, x, y, z, who=T, dim='minecraft:overworld'): self.srv.cmd('execute in %s run tp %s %.1f %.1f %.1f' % (dim, who, x, y, z)); time.sleep(4)

    def forced(self, tag):
        l = self.srv.ask('forceload query', r'orce loaded', 15); self.check('no chunk stays forced ' + tag, bool(l) and 'No force loaded' in l, str(l)[-120:])

    def stored(self, tag): l = self.srv.ask('data get storage %s' % tag, r'Storage|storage|No data', 10); return str(l)[-300:]

    def alive_well(self, who):
        s = self.srv; h = s.ask('data get entity %s Health' % who, r'entity data|No entity', 10); p = s.ask('data get entity %s Pos' % who, r'entity data|No entity', 10); return str(h)[-30:].strip(), str(p)[-60:].strip()

    def opened(self):
        s = self.srv; self.lock.take(7200, self.log); s.start(self.a.need); s.boot(900); time.sleep(10); self.join(); self.goto(*R.PAD)
        if self.a.time: self.log('time of day set: ' + str(s.ask('time set ' + self.a.time, r'Set the time', 10))[-60:])

    def safe(self, who):
        """the Nether is no healthy place: nothing can hurt the test player there (the friend gets this never, he is the test for people who are hurt)"""
        self.srv.cmd('effect give %s minecraft:resistance 900 4 true' % who, 'effect give %s minecraft:fire_resistance 900 0 true' % who)

    def time_left(self, need):
        """the lab is lent for 15 minutes: seconds that are left, and whether `need` fits in before the stop"""
        left = 13.5 * 60 - (time.time() - self.lock.t0)
        if left < need: self.log('only %d s of my 15 minutes are left, %d needed: the rest goes into another slot' % (left, need))
        return left >= need

    def order(self):
        try:
            self.opened(); self.air_mistakes()
            if self.time_left(300): self.hill_mistakes()
        finally: self.end('order')

    def order2(self):
        """goes on from the world that `order` left behind (airbase stands)"""
        try:
            self.opened(); st = self.stored('hill:state')
            if 'done' not in st: self.hill_mistakes()
            if self.time_left(200): self.colony_mistakes()
        finally: self.end('order2')

    def order3(self):
        """goes on from the world with the airbase and the hill"""
        try: self.opened(); self.colony_mistakes()
        finally: self.end('order3')

    def air_mistakes(self):
        s = self.srv; self.safe(T)
        l, _ = self.see('function hill:start', r'\[Hill\] (STOPPED|Done|PROBLEM)', 120, note='(airbase not built yet)'); self.check('D1 hill before airbase', bool(l and 'STOPPED, nothing was changed' in l), tail(l)); self.forced('after D1')
        m2 = s.size(); l, _ = self.see('colony start', r'CHAT to %s: \[Base\]' % T, 30, note='(nothing built yet)'); time.sleep(8); st = self.colony_list('order0'); q = [b for a, b, k in self.chat(m2) if '[Base]' in b]; self.check('D2 buildings before the hill', any('not finished yet' in b for b in q) and not any('Building 1' in b for b in q) and not st, '%d lines, the last: "%s"; colonies: %d' % (len(q), q[-1][:200] if q else 'none', len(st))); self.forced('after D2')
        self.goto(100, 70, 100, dim='minecraft:the_nether')
        for n, c, w in (('D3 airbase typed in the Nether', 'function terra:start', 'Airbase'), ('D4 hill typed in the Nether', 'function hill:start', 'Hill')):
            l, _ = self.see(c, r'\[%s\] (Not started|Started|STOPPED)' % w, 20, note='(in the Nether)'); self.check(n, bool(l and 'Not started' in l), tail(l))
        W = 'Sleeper'; s.ask('lab join %s survival' % W, r'LAB joined', 60); self.goto(-1161.5, 71, 4761.5, W); time.sleep(2); w0 = self.alive_well(W); s.cmd('lab leave ' + W); time.sleep(3); self.log('a friend stood on the old grassland and has logged out there: health, place %s' % (w0,))
        self.goto(-1050.5, 72, 4800.5); l, c = self.see('function terra:start', r'standing in the work area|\[Airbase\] (Done|STOPPED|PROBLEM)', 150, note='(standing on the airfield)'); self.check('D5 standing on the airfield', bool(l and 'standing in the work area' in l), tail(l)); b = self.see('function terra:start', r'\[Airbase\] ', 15, note='(typed a second time)'); self.check('D6 airbase typed twice', bool(b[0] and 'lready running' in b[0]), tail(b[0]))
        time.sleep(3); m = s.size(); self.goto(*R.PAD); self.log('the player walks to the pad'); l = s.wait(r'\[Airbase\] Area loaded|\[Airbase\] The land is finished', 60, m); self.check('D5 goes on when he has left', bool(l), tail(l))
        time.sleep(6); s.ask('lab join %s survival' % U, r'LAB joined', 60); self.log('a second player joins in the middle of the work: health, place %s' % (self.alive_well(U),)); l = s.wait(r'\[Airbase\] (Done\. Self-check|PROBLEM|STOPPED)', 420, m); time.sleep(3); h = self.alive_well(U); self.check('D7 a second player joins during the airbase', bool(l and 'Done. Self-check' in l) and '20.0f' in h[0], '%s; the second player afterwards: health %s, place %s' % (tail(l), *h)); self.forced('after the airbase'); self.stuck(U)
        s.ask('lab join %s survival' % W, r'LAB joined', 60); time.sleep(8); w1 = self.alive_well(W); self.stuck(W, 'D17 the friend who had logged out on the old grassland (finding F8)', '; health and place 8 s after he is back: %s, before %s' % (w1, w0)); s.cmd('lab leave ' + W)
        l, _ = self.see('function terra:start', r'\[Airbase\] ', 15, note='(typed again when finished)'); self.check('D8 airbase typed again when finished', bool(l and 'Already built' in l), tail(l))

    def hill_mistakes(self):
        s = self.srv; s.ask('execute if entity %s' % U, r'Test (passed|failed)', 5); m0 = s.size()
        if 'failed' in str(s.ask('execute if entity %s' % U, r'Test (passed|failed)', 5)): s.ask('lab join %s survival' % U, r'LAB joined', 60)
        self.goto(-1206.5, 69, 4800.5, U); l, c = self.see('function hill:start', r'standing in the work area|\[Hill\] (Done|STOPPED|PROBLEM)', 120, note='(the friend stands in the tunnel)'); self.check('D9 somebody in the tunnel', bool(l and 'standing in the work area' in l), tail(l)); b = self.see('function hill:start', r'\[Hill\] ', 15, note='(typed a second time)'); self.check('D10 hill typed twice', bool(b[0] and 'lready running' in b[0]), tail(b[0]))
        m = s.size(); self.goto(-1172.5, 69, 4866.5, U); l = s.wait(r'\[Hill\] (Done\. Self-check|PROBLEM|STOPPED)', 400, m); self.check('D9 goes on when he has left', bool(l and 'Done. Self-check' in l), tail(l)); self.forced('after the hill'); time.sleep(3)
        l, _ = self.see('function hill:start', r'\[Hill\] ', 15, note='(typed again when finished)'); self.check('D11 hill typed again when finished', bool(l and 'Already built' in l), tail(l))

    def colony_mistakes(self):
        s = self.srv; self.safe(T)
        if 'failed' in str(s.ask('execute if entity %s' % U, r'Test (passed|failed)', 5)): s.ask('lab join %s survival' % U, r'LAB joined', 60)
        self.goto(-1155.5, 71, 4900.5, U); m0 = s.size(); l, c = self.see('colony start', r'(?:step off|Someone stands|stands where)', 90, note='(the friend stands on the site of the clinic)'); self.check('D12 somebody on a building site', bool(l), tail(l)); b = self.see('colony start', r'CHAT to %s: \[Base\]' % T, 15, note='(typed a second time)'); self.check('D13 buildings typed twice', bool(b[0] and 'running already' in b[0]), tail(b[0]))
        b = self.see('colony start', r'CHAT to %s: ' % U, 15, U, '(the friend, no operator, types it)'); self.check('D14 a second player types it', not b[0] or 'another player' in b[0] or 'nknown' in b[0] or 'ncorrect' in b[0], tail(b[0])); self.goto(-1172.5, 69, 4866.5, U); time.sleep(10)
        m = s.size(); self.goto(100, 70, 100, dim='minecraft:the_nether'); l = s.wait(r'come back to the overworld', 40, m); self.check('D15 owner in the Nether during the buildings', bool(l), tail(l)); self.goto(*R.PAD); l = s.wait(r'people live here now', 240, m); time.sleep(3); st = self.colony_list('order'); n = len(st[0]['buildings']) if st else 0; self.check('D15 goes on when he is back', bool(l) and n == 13, '%s; buildings %d' % (tail(l), n))
        l, _ = self.see('colony start', r'CHAT to %s: \[Base\]' % T, 20, note='(typed again when finished)'); time.sleep(12); st = self.colony_list('order'); self.check('D16 buildings typed again when finished', bool(st) and len(st[0]['buildings']) == 13 and len(st) == 1, '%s; colonies %d, buildings %d, people %d' % (tail(l), len(st), len(st[0]['buildings']) if st else 0, len(st[0]['citizens']) if st else 0)); self.forced('at the end')

    def stuck(self, who, name='D7 the second player is not buried', more=''):
        """is somebody buried after the work? the game's own word: does his body touch a block"""
        f = self.r + '/ents_stuck.txt'; os.path.exists(f) and os.remove(f); self.srv.ask('dress ents -1320 -60 4560 -950 200 5130 ' + f, r'DRESS ents|failed', 30); q = [l.rstrip('\n').split('\t') for l in open(f)] if os.path.exists(f) else []; q = [k for k in q if len(k) > 7 and k[7] == who]
        self.check(name, bool(q) and q[0][6] != 'in_wall', 'the game says: %s%s' % (q[0][1:4] + [q[0][6]] if q else 'he is not in the area any more', more))

    def end(self, tag):
        s = self.srv
        if s.alive(): x = s.stop(); self.check('clean stop ' + tag, x[1] is True, 'after %d s' % x[0])
        if os.path.exists(s.out): shutil.copy(s.out, '%s/console_%s.txt' % (self.r, tag))
        self.lock.release(self.log)

    def cut(self, cmd, begun, wait_s, hard, label, done, fail, seconds=600, after=None):
        """starts the work, ends the server `wait_s` seconds after the line `begun`, starts it again, and looks whether it finishes by itself (or after the same command)"""
        s = self.srv; m = s.size(); self.log('PLAYER TYPES  /' + cmd); s.cmd('lab as %s %s' % (T, cmd)); l = s.wait(begun, 180, m); time.sleep(wait_s); before = self.chat(m)[-1:]; self.log('last line before the end: %s' % before)
        if hard: s.kill(); self.log('the server is cut off without a save')
        else: s.stop()
        shutil.copy(s.out, '%s/console_%s_a.txt' % (self.r, label)); s.start(self.a.need); s.boot(900); m2 = 0; time.sleep(5); self.join(); self.goto(*R.PAD); l = s.wait(done + '|' + fail, 150 if after else seconds, m2); how = 'by itself'
        if not (l and re.search(done, l)):
            how = 'after typing the command again' ; l, _ = self.see(cmd, done + '|' + fail + r'|Already|already', seconds, note='(again after the restart)')
        for a, b, k in self.chat(m2)[:30]: self.log('      %s %s' % (a, b[:240]))
        ok = bool(l and re.search(done, l)); self.check('D %s, server %s in the middle' % (label, 'cut off' if hard else 'stopped'), ok, 'ended %d s after "%s"; after the restart it %s %s: %s' % (wait_s, re.sub(r'\\', '', begun)[:40], 'finished' if ok else 'did NOT finish', how, tail(l))); return ok

    AIR = ('function terra:start', r'\[Airbase\] Area loaded', r'\[Airbase\] Done\. Self-check passed', r'\[Airbase\] (?:PROBLEM|STOPPED)')
    HILL = ('function hill:start', r'\[Hill\] Area loaded', r'\[Hill\] Done\. Self-check passed', r'\[Hill\] (?:PROBLEM|STOPPED)')
    COL = ('colony start', r'Building 4 of 13', r'people live here now', r'The helper command')

    def stop1(self, hard=False):
        try:
            self.opened(); c, b, d, f = self.AIR; ok = self.cut(c, b, 15, hard, 'airbase', d, f); self.forced('after the interrupted airbase')
            if ok and self.time_left(330): c, b, d, f = self.HILL; ok = self.cut(c, b, 6, hard, 'hill', d, f); self.forced('after the interrupted hill')
        finally: self.end('stop1')

    def stop2(self, hard=False):
        try:
            self.opened(); c, b, d, f = self.COL; self.cut(c, b, 3, hard, 'buildings', d, f, 300); time.sleep(5); st = self.colony_list('stop2'); self.check('D buildings after the interruption', bool(st) and len(st) == 1 and len(st[0]['buildings']) == 13 and all(q['built'] for q in st[0]['buildings']), 'colonies %d, buildings %d, people %d' % (len(st), len(st[0]['buildings']) if st else 0, len(st[0]['citizens']) if st else 0)); self.forced('after the interrupted buildings')
        finally: self.end('stop2')

    def kill1(self): self.stop1(True)

    def kill2(self): self.stop2(True)


def tail(l): return '"%s"' % re.split(r'CHAT to|Not Secure\]', l)[-1].strip()[:230] if l else 'no such line'


if __name__ == '__main__':
    R.P.add_argument('what'); a = R.P.parse_args(); r = M(a); r.log('=== mistakes %s: %s' % (a.n, a.what)); getattr(r, a.what)(); r.log('=== end: %d checks, %d FAIL' % (len(r.checks), sum(c[1] == 'FAIL' for c in r.checks)))
