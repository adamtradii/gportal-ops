#!/usr/bin/env python3
"""mistakes2.py <n> <scenario> [options of rehearse2.py]: what goes wrong on the second evening, each thing once. Every scenario starts from the lab folder made by `rehearse2.py <n> --stages freeze,prep,upload`.
  wrong    typed by somebody without operator rights; the parts by hand in the wrong order; typed in the Nether; typed twice; a friend in the work area, on a building place; the owner leaves in the middle and comes back;
           a second player joins in the middle; a friend who had logged out in the work area comes back afterwards
  stops    a clean stop in the middle of the ground and in the middle of the houses of every phase of `--at 2,3` (default all), started again each time
  kills    the same with a power cut (no save)
  cuts     every ground pack by itself: the server goes off at six moments, each time from the same world; every planned cell is compared afterwards
  vehicle  the owner's Humvee stands in the way of the Great Hall, a small aircraft on the ground of the garrison
  disk     the disk is full in the middle (the world lies on a small disk of --room MB)
After it the world is copied to runs/<n>/world_<scenario>, for checks2.py --world."""
import json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rehearse2 as R
from rehearse2 import PH, PLAYER as T, FRIEND as U, PAD, FIELD, END_OK, END_BAD
R.P.add_argument('what'); R.P.add_argument('--at', default='2,3,4,5,6'); R.P.add_argument('--room', type=int, default=40, help='disk: free MB at the beginning')
NAME = {n: (k, t) for n, k, t in PH}
tail = lambda l: '"%s"' % re.split(r'CHAT to|Not Secure\]', str(l))[-1].strip()[:230] if l else 'no such line'


class M(R.Run):
    def see(self, cmd, pat, seconds, who=T, note=''):
        s = self.srv; m = s.size(); self.log('%s TYPES  /%s   %s' % (who, cmd, note)); t = time.time(); s.cmd('lab as %s %s' % (who, cmd)); l = s.wait(pat, seconds, m); time.sleep(1.0)
        for x in [q for q in s.lines(m) if 'CHAT to ' + who in q or '[Not Secure]' in q][:12]: self.log('      %s' % re.sub(r'^.*?(CHAT to|\[Not Secure\])', r'\1', x)[:260])
        self.log('      -> %s after %.1f s' % ('came' if l else 'DID NOT COME: ' + pat, time.time() - t)); return l

    def forced(self, tag): l = self.srv.ask('forceload query', r'orce loaded', 15); self.check('no chunk stays forced ' + tag, bool(l) and 'No force loaded' in l, str(l)[-160:])

    def flags(self): l = self.srv.ask('data get storage hill:state', r'torage hill:state|No data|Found no', 10); return sorted(int(k) for k in re.findall(r'p(\d): 1b', str(l)))

    def state(self, tag):
        """which grounds are finished and which houses the colony knows"""
        c = self.colony_list(tag); n = len(c[0]['buildings']) if c else 0; f = self.flags(); self.log('      grounds finished %s, buildings %d, people %d' % (f, n, len(c[0]['citizens']) if c else 0)); return f, n

    def where(self, who):
        s = self.srv; h = s.ask('data get entity %s Health' % who, r'entity data|No entity', 10); f = self.r + '/ents_who.txt'; os.path.exists(f) and os.remove(f); s.ask('dress ents -1600 -60 4400 -700 250 5300 ' + f, r'DRESS ents|failed', 30); q = [l.rstrip('\n').split('\t') for l in open(f)] if os.path.exists(f) else []; q = [k for k in q if len(k) > 7 and k[7] == who]; return str(h).split(': ')[-1].strip()[:12], (q[0][1:4], q[0][6]) if q else ('not here', '')

    def shut(self, tag):
        self.close(tag); w = '%s/world_%s' % (self.r, self.a.what); shutil.rmtree(w, ignore_errors=True); shutil.copytree(self.lab + '/world4', w, ignore=shutil.ignore_patterns('session.lock')); self.log('the world after it: ' + w)

    # ------------------------------------------------------------------------------------------------
    def wrong(self):
        s = self.srv; self.lock.take(14400, self.log)
        try:
            self.opened(); s.cmd('effect give %s minecraft:resistance 1800 4 true' % T); have = [n for n, k, _ in PH if k in self.packs]; f0, n0 = self.state('m0')
            for c in ('colony start', 'function %s:start' % NAME[have[0]][0]): l = self.see(c, r'CHAT to %s: .*(nknown|ermission)' % U, 12, U, '(no operator)'); self.check('M1 without operator rights: /' + c, bool(l), tail(l))
            for n in [n for n in have if n > 3]: k, t = NAME[n]; l = self.see('function %s:start' % k, r'\[%s\] (STOPPED|Not started|Started|PROBLEM)' % t, 15, note='(too early)'); self.check('M2 wrong order: %s before the phase before it' % k, bool(l and re.search('STOPPED|Not started', l)), tail(l)); time.sleep(1)
            self.forced('after the wrong order'); self.goto(100, 70, 100, dim='minecraft:the_nether'); l = self.see('colony start', r'CHAT to %s: \[Base\]' % T, 15, note='(in the Nether)'); time.sleep(6); f, n = self.state('m1'); self.check('M3 typed in the Nether', bool(l) and f == f0 and n == n0, tail(l)); self.see('function colony:stop', r'\[Base\] Stopped', 8, note='(so that the next test begins at the beginning)'); self.goto(*PAD)
            W = 'Sleeper'; self.join(W); self.goto(-1185.5, 72, 4935.5, W); a = self.where(W); s.cmd('lab leave ' + W); self.log('a friend stood in the later camp and has logged out there: %s' % (a,)); self.goto(-1150.5, 72, 4935.5, U); N, t = NAME[have[0]]; got = {}
            def twice(): got['twice'] = self.see('colony start', r'CHAT to %s: \[Base\]' % T, 10, note='(typed a second time)')
            def byhand(): got['byhand'] = self.see('function %s:start' % N, r'\[%s\] ' % t, 10, note='(the part by hand while the line runs)')
            def away(): self.log('the friend goes away'); self.goto(*FIELD, who=U); got['away'] = 1
            def leaves(): s.cmd('lab leave ' + T); self.log('THE OWNER LEAVES THE GAME'); time.sleep(40); self.join(T); self.goto(*PAD); self.log('he is back'); got['left'] = 1
            def third(): self.join('Second'); got['third'] = self.where('Second'); self.log('a third player joins in the middle: %s' % (got['third'],))
            def lot(): self.goto(*self.lot(), who=U); got['lot'] = 1; self.log('the friend stands on a building place')
            on = [(r'\[%s\] Started' % t, 2, twice), (r'\[%s\] .*is standing in the work area' % t, 12, away), (r'\[%s\] Area loaded' % t, 3, byhand), (r'\[%s\] Area loaded' % t, 7, third)]
            if len(have) > 1: on += [(r'\[%s\] Area loaded' % NAME[have[1]][1], 4, leaves)]
            on += [(r'\[%s\] Done' % t, 1, lot), (r'(?:Please step off|has to wait)', 45, away)]; f = self.follow('colony start', END_OK, END_BAD, self.a.limit, note='(the one line; a friend stands in the work area)', on=on); f['parts'] = self.cut(f); self.fact('chain', f); self.tell('M4 the one line with everything that disturbs it', f)
            self.check('M5 typed twice', 'running already' in str(got.get('twice')), tail(got.get('twice'))); self.check('M6 the part by hand while it runs', bool(re.search('lready', str(got.get('byhand')))), tail(got.get('byhand'))); x = [q[1] for q in f['lines']]; self.check('M7 a friend in the work area is asked to go, and it goes on', any('standing in the work area' in q for q in x) and f['ok'], '%s' % [q[:170] for q in x if 'standing in' in q or 'Someone stands' in q][:4])
            self.check('M8 the owner leaves in the middle and comes back', f['ok'] and 'left' in got or None, 'left: %s, finished: %s' % ('left' in got, f['ok'])); w = self.where('Second'); self.check('M9 a third player joins in the middle', w[1][1] != 'in_wall' and w[0].startswith('20'), 'when he came %s, at the end %s' % (got.get('third'), w)); self.join(W); time.sleep(8); w = self.where(W); self.check('M10 a friend who had logged out in the work area', w[1][1] != 'in_wall', 'before %s, 8 s after he is back %s' % (a, w)); s.cmd('lab leave ' + W)
            f, n = self.state('m2'); self.check('M11 everything stands at the end', f == have, 'grounds %s of %s, buildings %d' % (f, have, n)); self.forced('at the end')
        finally: self.shut('wrong')

    def lot(self):
        """the middle of the first new building place"""
        f = next((q for q in (os.path.dirname(self.a.colony) + '/huts.json', R.H + '/huts.json') if os.path.exists(q)), None); b = [q for q in json.load(open(f))['buildings'] if (q.get('phase') or 1) > 1] if f else []; q = b[2]['box'] if len(b) > 2 else (-1153, 68, 4928, -1138, 85, 4951); return (q[0] + q[3]) / 2., q[1] + 2, (q[2] + q[5]) / 2.

    # ------------------------------------------------------------------------------------------------
    def broken(self, hard):
        """for every phase of --at: the server ends in the middle of its ground, then in the middle of its houses"""
        s = self.srv; self.lock.take(14400, self.log); at = [int(q) for q in self.a.at.split(',')]; have = [n for n, k, _ in PH if k in self.packs]; word = 'power cut' if hard else 'clean stop'
        try:
            self.opened(False); todo = [(n, w) for n in at if n in have for w in ('ground', 'houses')]; last_ = None; f = dict(ok=False)
            while True:
                on = []; hit = {}
                def end(n, w):
                    def go():
                        hit['at'] = (n, w); self.log('%s in the middle of phase %d, %s' % (word.upper(), n, w)); shutil.copy(s.out, '%s/console_%s_%d%s.txt' % (self.r, 'kill' if hard else 'stop', n, w)); s.kill() if hard else s.stop(); return 'cut'
                    return go
                for n, w in todo[:1]: on.append((r'\[%s\] Area loaded' % NAME[n][1], 7, end(n, w)) if w == 'ground' else (r'\[%s\] Done' % NAME[n][1], 14, end(n, w)))
                f = self.follow('colony start' if last_ is None else '', END_OK, END_BAD, self.a.limit, quiet=100 if last_ else 300, note='', on=on)
                if last_ is not None and f['why'].startswith('no new line') or last_ is not None and not f['ok'] and f['why'] == 'bad':
                    how = 'after the same line again'; f = self.follow('colony start', END_OK, END_BAD, self.a.limit, note='(the same line again after the %s)' % word, on=on)
                elif last_ is not None: how = 'by itself'
                if last_ is not None: self.check('X%d %s of phase %d, %s' % (last_[0], last_[1], last_[0], word), f['ok'] or f['why'] == 'cut', 'afterwards it goes on %s; %s; last line %s' % (how, f['why'], (f['lines'] or [[0, 'none']])[-1][1][:200]))
                if f['why'] != 'cut': break
                last_ = todo.pop(0)
                if time.time() - self.lock.t0 > (self.a.slot - 5) * 60: self.log('my lab time is used up; still to do: %s' % todo); break
                self.opened(False); self.state('after')
            g, n = (self.state('broken_end') if s.alive() else ([], 0)); self.check('X9 everything stands at the end (%s)' % word, f['ok'] and g == have, 'grounds %s of %s, buildings %d, %s' % (g, have, n, f['why'])); s.alive() and self.forced('at the end (%s)' % word)
        finally: self.shut('kills' if hard else 'stops')

    def stops(self): self.broken(False)

    def kills(self): self.broken(True)

    # ------------------------------------------------------------------------------------------------
    def fleet(self):
        """every assembled vehicle in the saved world: number -> (blocks, cells, devices)"""
        import glob, vehicles as V
        o = {}
        for f in sorted(glob.glob(self.lab + '/world4/sublevels/*.slvls')):
            for _, n in V.blobs(f): q = n['pose']['position']; o[V.ident(n)] = (*V.vehicle(n), (round(q['x'], 1), round(q['y'], 1), round(q['z'], 1)))
        return o

    def drive(self, a, b, what):
        """the vehicle whose middle is at `a` is put to `b` (that is what driving it there comes to for the packs: they look where the middle is)"""
        g = '@e[x=%.0f..%.0f,y=%.0f..%.0f,z=%.0f..%.0f]' % (a[0] - 5, a[0] + 5, a[1] - 6, a[1] + 6, a[2] - 5, a[2] + 5); l = self.srv.ask('sable teleport %s %.1f %.1f %.1f' % (g, *b), r'Teleported|[Nn]o sub-level|Unknown|Incorrect|Invalid|error', 12); self.log('%s: %s' % (what, tail(l) if l else 'no answer')); return bool(l and 'Teleported' in l)

    def vehicle(self):
        """the owner has left his Humvee in the west end of tunnel 3 (the Great Hall waits for it) and a small aircraft on the ground of the garrison (that pack stops): one line, he drives them away, the same line again"""
        s = self.srv; self.lock.take(14400, self.log); have = [n for n, k, _ in PH if k in self.packs]; HUM, BAY3, AIR, GAR = (-1223.8, 71.6, 4840.7), (-1258.5, 71.8, 4857.0), (-1054.5, 72.3, 4763.1), (-1070.5, 72.0, 4985.5); was = self.fleet(); self.log('vehicles in the world: %s' % [(sum(v[0].values()), v[3]) for v in was.values()])
        try:
            self.opened(); s.cmd('effect give %s minecraft:resistance 1800 4 true' % T); self.goto(-1056.5, 71, 4748.5, U); time.sleep(6); a = self.drive(HUM, BAY3, 'the Humvee stands in the west end of tunnel 3 now'); b = self.drive(AIR, GAR, 'the small aircraft stands on the ground of the garrison now'); time.sleep(8)
            if not (a and b): self.check('V0 the vehicles could be moved', None, 'Humvee %s, aircraft %s: this test needs the start world with the vehicles of 25 Dec' % (a, b)); return
            f = self.follow('colony start', END_OK, END_BAD, self.a.limit, note='(two vehicles stand in the way)', on=[(r'\[Great Hall\] An assembled vehicle', 40, lambda: self.drive(BAY3, HUM, 'he drives the Humvee back into its bay') and None)]); x = [q[1] for q in f['lines']]; i = next((k for k, q in enumerate(x) if '[Great Hall] An assembled vehicle' in q), None)
            self.check('V1 the Great Hall waits for a parked vehicle and goes on by itself', i is not None and any('[Great Hall] Done' in q for q in x[i:]), 'line: %s' % (x[i][:260] if i is not None else 'none'))
            y = [q for q in x if '[Garrison] STOPPED' in q]; self.check('V2 the garrison stops with a clear line and the evening ends in order', bool(y) and 'vehicle' in y[0] and not f['ok'] and not any('[Garrison] Area loaded' in q or '[Garrison] Done' in q for q in x), '%s; last lines: %s' % (y[:1], [q[:200] for q in x[-3:]])); time.sleep(25); g, n = self.state('v1'); self.forced('after the stop at the garrison')          # the base looks at everything once more after its last line, then it lets the chunks go
            self.drive(GAR, AIR, 'he drives the aircraft back to the airbase'); time.sleep(5); f = self.follow('colony start', END_OK, END_BAD, self.a.limit, note='(the same line again, the way is free)'); f['parts'] = self.cut(f); self.fact('chain', f); self.tell('V3 the same line when the vehicles are gone', f); g, n = self.state('v2'); self.check('V4 everything stands at the end', g == have, 'grounds %s of %s, buildings %d' % (g, have, n)); self.forced('at the end')
        finally:
            self.shut('vehicle'); now = self.fleet(); bad = [(sum(v[0].values()), v[3], 'gone' if k not in now else 'other blocks') for k, v in was.items() if k not in now or now[k][1] != v[1] or set(now[k][2]) != set(v[2])]; self.check('V5 every vehicle of the owner is whole', not bad, '%d vehicles, %s; places now %s' % (len(was), bad or 'every block as before', [v[3] for v in now.values()]))

    # ------------------------------------------------------------------------------------------------
    def cuts(self):
        """every ground pack by itself (typed), in order: one run without trouble, then the server goes off in the middle at several moments (power cut; the last one a clean stop): start again, does the work go on by itself, else type it again;
        then every planned cell is looked at. Each time from the same world. --at 2 = only the pack of phase 2 is cut, the packs before it are built without trouble first"""
        import landcheck as LC
        s = self.srv; self.lock.take(14400, self.log); at = [int(q) for q in self.a.at.split(',')]; w = self.lab + '/world4'; start = self.lab + '/world4_start'; ref = self.lab + '/world4_ref'
        def put(a, b): shutil.rmtree(b, ignore_errors=True); shutil.copytree(a, b, ignore=shutil.ignore_patterns('session.lock'))
        tgt = lambda k: next((q for q in ('%s/target.npz' % os.path.dirname(self.packs[k]), '%s/target_%s.npz' % (R.H, k)) if os.path.exists(q)), None)
        try:
            for n, k, t in PH:
                if k not in self.packs: continue
                ok, bad = r'\[%s\] Done\.' % t, r'\[%s\] (?:STOPPED|PROBLEM|Not started)|Unknown function' % t; line = 'function %s:start' % k
                if n in at: put(w, start)
                self.opened(False); f = self.follow(line, ok, bad, 900, note='(without any trouble)'); self.tell('Z%d %s without trouble' % (n, k), dict(f, parts=self.cut(f))); self.close('%s_plain' % k); T = f['lines']
                if tgt(k): L, m = LC.wrong(w, tgt(k)); self.check('Z%d %s, planned cells' % (n, k), not L, '%d cells of the plan, another block: %s' % (m, LC.top(L)))
                if not f['ok']: break
                if n not in at: continue
                put(w, ref); began, load, done = [next((q[0] for q in T if re.search(p, q[1])), 0) for p in (r'\] Started', r'\] Area loaded', ok)]; self.log('times of %s: started %.1f, area loaded %.1f, done %.1f s' % (k, began, load, done)); b = done - load
                for i, (at_, hard) in enumerate([(max(1., load / 2), True), (load + .15 * b, True), (load + .5 * b, True), (load + .85 * b, True), (load + .97 * b, True), (load + .5 * b, False)], 1):
                    if getattr(self, 'until', 1e18) - time.time() < 420: self.check('Z%d.%d %s cut' % (n, i, k), None, 'not done: the time of this job is over'); break
                    put(start, w); self.opened(False); m = s.size(); word = 'power cut' if hard else 'clean stop'
                    def end(): self.log('%s %.1f s after the command' % (word.upper(), at_)); s.kill() if hard else s.stop(); return 'cut'
                    f = self.follow(line, ok, bad, 900, note='(%s after %.1f s)' % (word, at_), on=[(r'\] Started', at_ - began, end)])
                    if f['why'] != 'cut': self.check('Z%d.%d %s, %s' % (n, i, k, word), None, 'nothing was cut: %s' % f['why']); s.alive() and s.stop(); continue
                    self.opened(False); f = self.follow('', ok, bad, 600, quiet=40, note='(only looking)'); how = 'by itself'
                    if not f['ok']: how = 'after the same line again'; f = self.follow(line, r'\[%s\] (?:Done\.|Already built)' % t, bad, 900, note='(the same line again after the %s)' % word)
                    l = self.see(line, r'\[%s\] ' % t, 12, note='(typed once more)'); q = self.srv.ask('forceload query', r'orce loaded', 15); self.close('%s_cut%d' % (k, i)); L, m = LC.wrong(w, tgt(k)) if tgt(k) else ([], 0); D = LC.differ(ref, w)
                    self.check('Z%d.%d %s, %s after %.0f s (%d %% of the work)' % (n, i, k, word, at_, max(0, round(100 * (at_ - load) / max(1, b)))), f['ok'] and not L and bool(l and 'Already built' in l) and 'No force loaded' in str(q), 'goes on %s; %s; last line %s; typed once more: %s; chunks forced: %s; planned cells with another block: %s; cells unlike the run without trouble: %s' % (
                        how, f['why'], (f['lines'] or [[0, 'none']])[-1][1][:150], tail(l), 'none' if 'No force' in str(q) else str(q)[-120:], LC.top(L), LC.top(D)))
                put(ref, w)
        finally:
            s.alive() and s.stop(); self.lock.release(self.log)
            for q in (start, ref): shutil.rmtree(q, ignore_errors=True)

    # ------------------------------------------------------------------------------------------------
    def disk(self):
        """the world lies on a small disk (tmpfs) with only --room MB free: what the game says when it is full, what is lost, and what helps"""
        s = self.srv; w = self.lab + '/world4'; keep = self.lab + '/world4_real'; self.lock.take(14400, self.log); size = sum(os.path.getsize(os.path.join(d, f)) for d, _, n in os.walk(w) for f in n) >> 20
        os.rename(w, keep); os.makedirs(w); root = [] if os.geteuid() == 0 else ['sudo']; subprocess.run([*root, 'mount', '-t', 'tmpfs', '-o', 'size=%dm' % (size + self.a.room), 'tmpfs', w], check=True); root and subprocess.run(['sudo', 'chmod', '777', w], check=True); subprocess.run(['cp', '-r', keep + '/.', w], check=True)
        try:
            self.opened(False); df = lambda: subprocess.run(['df', '-m', w], capture_output=True, text=True).stdout.split('\n')[1].split()[2:4]; self.log('world %d MB, used and free: %s' % (size, df()))
            on = [(r'\[%s\] Area loaded' % NAME[int(self.a.at.split(',')[0])][1], 5, lambda: self.fill(w))]; f = self.follow('colony start', END_OK, END_BAD, self.a.limit, on=on); f['parts'] = self.cut(f); self.fact('chain', f); self.tell('the one line while the disk is full', f); m = s.size(); self.save(' (disk full)'); e = [x.strip()[:220] for x in s.text().split('\n') if re.search(r'No space left|not enough space|Failed to (?:save|store|write)|IOException', x)]
            self.check('Y1 the log says that the disk is full', bool(e), '%d lines, first %s' % (len(e), e[:3])); self.log('used and free now: %s' % df()); x = s.stop(); self.check('Y2 the stop with a full disk', None, 'after %d s, "saved cleanly": %s' % x); os.path.exists(w + '/filler.bin') and os.remove(w + '/filler.bin'); s.start(self.a.need); s.boot(900); time.sleep(10); self.join(); self.goto(*PAD); self.state('disk')
            f = self.follow('colony start', END_OK, END_BAD, self.a.limit, note='(there is room again, the server was started again)'); f['parts'] = self.cut(f); self.tell('Y3 the same line when there is room again', f)
        finally:
            self.close('disk'); o = '%s/world_disk' % self.r; shutil.rmtree(o, ignore_errors=True); shutil.copytree(w, o, ignore=shutil.ignore_patterns('session.lock', 'filler.bin')); subprocess.run([*root, 'umount', w]); os.rmdir(w); os.rename(keep, w)

    def fill(self, w):
        """something eats the rest of the disk"""
        n = 0
        f = os.open(w + '/filler.bin', os.O_WRONLY | os.O_CREAT)
        try:
            for size in (1 << 20, 1 << 12):                                     # big pieces first, then the last kilobytes; written straight to the disk, so that closing the file has nothing left to do
                try:
                    while True: n += os.write(f, b'\0' * size)
                except OSError: pass
        finally: os.close(f)
        n >>= 20
        self.log('THE DISK IS FULL NOW (%d MB filler)' % n)


if __name__ == '__main__':
    a = R.P.parse_args(); r = M(a); r.log('=== mistakes %s: %s' % (a.n, a.what)); getattr(r, a.what)(); r.log('=== end: %d checks, %d FAIL' % (len(r.checks), sum(c[1] == 'FAIL' for c in r.checks)))
