#!/usr/bin/env python3
"""rehearse.py <n> [--stages prep,upload,evening,morning] [--airbase zip] [--hill zip] [--colony zip] [--script js] [--style folder]
The owner's evening, literally, on a copy of the world (CARD.md):
  prep     lab server folder like the real one: world4 = newest copy (no airbase, no hill), the old airport_to_grassland.zip in it, the real server's settings
  upload   the lead's uploads with the real tools against a small FTP server: check, upload, check again
  evening  lab lock; start; load problems in the log; the player (operator, survival) goes to the pad and types the three commands, each only after the Done message of the one before;
           /save-all flush twice; clean stop; lock given back
  morning  lab lock; the restart of the real server: start again; colony, people, buildings still there; in-game looks (free space, shapes, spawning); clean stop
Everything measured goes to runs/<n>/facts.json, everything said to runs/<n>/rehearse.log."""
import argparse, glob, json, os, re, shutil, subprocess, sys, time, uuid, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from labsrv import S, Lock, Server, utc
import kit as K

H = S + '/dress'; LAB = S + '/lab-dress'; PLAYER = 'Tester'; PAD = (-1180.5, 69, 4862.5)
P = argparse.ArgumentParser(); P.add_argument('n'); P.add_argument('--stages', default='prep,upload,evening,morning'); P.add_argument('--airbase', default=S + '/runs/6/airbase_terrain.zip')
P.add_argument('--hill', default=S + '/runs_hill/5/hill_pack.zip'); P.add_argument('--colony', default=S + '/colony-cmd/out3/colony_pack.zip'); P.add_argument('--script', default=S + '/colony-cmd/kubejs/colony_base.js')
P.add_argument('--style', default=''); P.add_argument('--world', default=S + '/live/now0422'); P.add_argument('--heap', default='7g'); P.add_argument('--watch', type=int, default=150, help='seconds to watch the colony after the restart')
P.add_argument('--lab', default=LAB); P.add_argument('--time', default='', help='time of day when the player joins, for example 13500 = dusk'); P.add_argument('--quiet', type=int, default=0, help='seconds to play on after the last save, without a stop (disk recorder)'); P.add_argument('--walk', action='store_true', help='the player goes round the loop meanwhile'); P.add_argument('--two-runs', action='store_true', help='the airbase zip goes up with "World datapack" and not in the base kit'); P.add_argument('--nolock', action='store_true', help='small lab only'); P.add_argument('--need', type=int, default=9000); P.add_argument('--fake', action='store_true', help='driver test in the small lab: only the colony command'); P.add_argument('--level', default='', help='small lab only: another level.dat')


class NoLock:
    t0 = time.time()
    def take(self, *a): pass
    def release(self, *a): pass


class Run:
    def __init__(self, a):
        self.a = a; self.r = '%s/runs/%s' % (H, a.n); os.makedirs(self.r, exist_ok=True); self.logf = open(self.r + '/rehearse.log', 'a'); self.fp = self.r + '/facts.json'; self.facts = json.load(open(self.fp)) if os.path.exists(self.fp) else {}
        self.lab = a.lab; self.srv = Server(self.lab, a.heap, log=self.log); self.lock = NoLock() if a.nolock else Lock('dress'); self.checks = self.facts.setdefault('checks', [])

    def log(self, t): print(utc(), t, flush=True); self.logf.write('%s %s\n' % (utc(), t)); self.logf.flush()

    def fact(self, k, v): self.facts[k] = v; json.dump(self.facts, open(self.fp, 'w'), indent=1); return v

    def check(self, name, ok, text):
        """one line of the report"""
        self.checks[:] = [c for c in self.checks if c[0] != name] + [[name, 'PASS' if ok else 'FAIL', text]]; self.log('%s  %s: %s' % ('PASS' if ok else 'FAIL', name, text)); self.fact('checks', self.checks); return ok

    # ---------------------------------------------------------------- 1 the lab folder
    def prep(self):
        d, w = self.lab, self.lab + '/world4'; a = self.a
        if self.srv.pid(): raise SystemExit('the server is running')
        for q in ('world', 'world4', 'blueprints', 'logs', 'crash-reports'): shutil.rmtree(d + '/' + q, ignore_errors=True)
        for q in ('region', 'entities', 'datapacks', 'data', 'serverconfig'): os.makedirs(w + '/' + q)
        for q in ('region', 'entities'):
            for f in glob.glob('%s/%s/*.mca' % (a.world, q)): shutil.copy(f, '%s/%s/' % (w, q))
        shutil.copytree(a.world + '/sable/sublevels', w + '/sublevels'); shutil.copy(a.level or (a.world if os.path.exists(a.world + '/level.dat') else S + '/fresh') + '/level.dat', w + '/level.dat')
        shutil.copy(K.WT + '/pack/datapacks/airport_to_grassland.zip', w + '/datapacks/')
        for f in glob.glob(d + '/kubejs/server_scripts/*.js'):
            if os.path.basename(f) != 'main.js': os.remove(f)
        for f in glob.glob(d + '/mods/colonylab.jar') + glob.glob(d + '/mods/dresslab.jar'): os.remove(f)
        shutil.copy(S + '/colony-cmd/labmod/colonylab.jar', d + '/mods/'); shutil.copy(H + '/labmod/dresslab.jar', d + '/mods/')
        for n in ('structurize-server.toml', 'minecolonies-server.toml'): shutil.copy('%s/labsrv/config/%s' % (S, n), d + '/config/' + n)          # the values before the kit
        p = open(S + '/labsrv/server.properties').read()
        for k, v in {'level-name': 'world4', 'server-port': '25621', 'server-ip': '127.0.0.1', 'online-mode': 'false', 'difficulty': 'easy', 'view-distance': '10', 'simulation-distance': '10', 'max-tick-time': '600000', 'function-permission-level': '2',
                     'op-permission-level': '4', 'spawn-protection': '16', 'spawn-monsters': 'true', 'sync-chunk-writes': 'true', 'generate-structures': 'true', 'level-type': 'minecraft\\:normal'}.items(): p = re.sub(r'(?m)^%s=.*$' % re.escape(k), lambda m: '%s=%s' % (k, v), p)
        open(d + '/server.properties', 'w').write(p)
        u = bytearray(hashlib.md5(('OfflinePlayer:' + PLAYER).encode()).digest()); u[6] = u[6] & 0x0f | 0x30; u[8] = u[8] & 0x3f | 0x80
        json.dump([{'uuid': str(uuid.UUID(bytes=bytes(u))), 'name': PLAYER, 'level': 4, 'bypassesPlayerLimit': False}], open(d + '/ops.json', 'w'))
        self.log('lab folder ready: world4 from %s (%d region files), %d jars, blueprints folder %s' % (a.world, len(os.listdir(w + '/region')), sum(q.endswith('.jar') for q in os.listdir(d + '/mods')), os.path.exists(d + '/blueprints')))
        self.fact('parts', {k: dict(file=getattr(a, k), sha256=K.sha(getattr(a, k))) for k in ('airbase', 'hill', 'colony', 'script')}); self.fact('world', a.world)

    # ---------------------------------------------------------------- 2 the uploads
    def upload(self):
        a = self.a; k = self.kit = K.Kit(self.r + '/kitrepo', self.log); one = not a.two_runs; m = k.make({q: getattr(a, q) for q in ('airbase', 'hill', 'colony', 'script', 'style')}, one); self.log('manifest sha256 ' + m); self.fact('manifest', m); k.ftp(self.lab); t = time.time(); S_ = 'STOPPED'
        dp = lambda: sorted(os.listdir(self.lab + '/world4/datapacks')); zips = sorted(['airbase_terrain.zip', os.path.basename(a.hill), os.path.basename(a.colony)]); old = 'airport_to_grassland.zip'
        if not one: c1, o1, _ = k.world_datapack('check'); self.check('upload 1, airbase check', c1 == 0 and 'airbase_terrain.zip: not on the server' in o1 and old + ': on the server' in o1 and 'world4' in o1, 'exit %d; the old zip is seen, the new one is not there yet' % c1)
        c2, o2, s2 = k.base_kit('check'); self.check('upload 2, base kit check', c2 == 0 and 'could go up' in o2 + s2, 'exit %d; %s' % (c2, last(o2, 'Check:')))
        if not one: c3, o3, _ = k.world_datapack('upload', old, S_); self.check('upload 3, airbase zip up, old zip away', c3 == 0 and dp() == ['airbase_terrain.zip'], 'exit %d; world4/datapacks now holds %s' % (c3, dp()))
        c4, o4, s4 = k.base_kit('upload', S_); self.check('upload 4, base kit up', c4 == 0 and 'Upload done and verified' in o4 + s4 and dp() == sorted(zips + [old] * one), 'exit %d; %s; world4/datapacks now holds %s' % (c4, last(o4 + '\n' + s4, 'Upload'), dp()))
        c6, o6, s6 = k.base_kit('check'); c5, o5, _ = k.world_datapack('check') if not one else (0, '', ''); self.check('upload 5, check again', c5 == 0 and c6 == 0 and 'identical' in o6 + s6, 'exit %d and %d; %s' % (c5, c6, last(o6, 'Check:')))
        self.fact('upload_s', round(time.time() - t)); self.fact('upload_steps', k.steps); self.log('all uploads took %d s here (local disk; the real FTP is slower)' % (time.time() - t))
        L = self.lab; want = {L + '/world4/datapacks/airbase_terrain.zip': a.airbase, L + '/world4/datapacks/' + os.path.basename(a.hill): a.hill, L + '/world4/datapacks/' + os.path.basename(a.colony): a.colony, L + '/kubejs/server_scripts/' + os.path.basename(a.script): a.script}
        bad = [p for p, q in want.items() if not os.path.exists(p) or K.sha(p) != K.sha(q)]; bp = [q for q in glob.glob(L + '/blueprints/*') if os.path.isdir(q)]; same = len(bp) == 1 and K.tree_sha(bp[0]) == K.tree_sha(self.r + '/kitrepo/pack/us-military-base/dist/US Military Base')
        toml = {n: open(L + '/config/%s-server.toml' % n).read() for n in ('structurize', 'minecolonies')}; v = [re.search(r'maxOperationsPerTick = (\S+)', toml['structurize']).group(1), re.search(r'workersalwaysworkinrain = (\S+)', toml['minecolonies']).group(1)]
        self.check('files as the server has them', not bad and same, 'my own look at the folder: 4 files equal to what was handed in%s; style pack folder %s, %d files, %s; maxOperationsPerTick %s, workersalwaysworkinrain %s; left over in the root: %s' % (
            '' if not bad else ' EXCEPT %s' % bad, [os.path.basename(q) for q in bp], sum(len(f) for q in bp for _, _, f in os.walk(q)), 'equal to the repo' if same else 'NOT equal', *v, [q for q in os.listdir(L) if 'base-kit' in q] or 'nothing'))
        k.close(); shutil.rmtree(self.r + '/kitrepo/.github', ignore_errors=True)

    # ---------------------------------------------------------------- 3 the start
    def load_problems(self, tag, hello=True):
        t = self.srv.text(); L = t.split('\n'); ours = re.compile(r'(airbase_terrain|hill_pack|colony_pack|colony_base|terra:|hill:|colony:|US Military Base|usmilitarybase|us-military-base)', re.I); bad = re.compile(r'ERROR|WARN|Failed|Couldn.t|Exception|rror in|Unknown', re.I)
        hits = [l for l in L if ours.search(l) and bad.search(l)]; need = {'style pack': r'Registered structure pack: US Military Base', 'KubeJS': r'KubeJS server scripts.*with 0 errors', 'script': r'Loaded script server_scripts:colony_base\.js'}
        for z in ('airbase_terrain', 'hill_pack', 'colony_pack'): need[z] = r'Found new data pack file/%s\.zip' % z
        got = {k: next((l.strip()[:170] for l in L if re.search(p, l)), None) for k, p in need.items()}; exc = [l for l in L if re.search(r'encountered an unexpected exception|crash report|A single server tick took', l, re.I)]
        if hello: self.check('start, packs loaded', all(got.values()) and not hits and not exc, 'found in the log: %s; lines of trouble about our files: %d %s' % (', '.join('%s %s' % (k, 'yes' if v else 'NO') for k, v in got.items()), len(hits), [h.strip()[:200] for h in hits[:6]]))
        else: self.check('restart, no trouble in the log', not hits and not exc, 'lines of trouble about our files: %d %s; crash lines: %d' % (len(hits), [h.strip()[:200] for h in hits[:6]], len(exc)))
        miss = [l.strip()[:200] for l in L if 'Missing data pack' in l or 'airport_to_grassland' in l]; self.log('about the old zip: %s' % miss); self.fact('load_' + tag, dict(found=got, trouble=[h.strip()[:300] for h in hits], old=miss)); return got

    def functions_there(self):
        """the three commands can be typed: the game completes them"""
        out = {}
        for f in ('terra:start', 'hill:start', 'colony:start'):
            l = self.srv.ask('execute if function %s' % 'nothing:here', r'.', 1); out[f] = None
        return out

    # ---------------------------------------------------------------- the player
    def chat(self, since):
        """what the player reads: messages to him and what is said to everybody: [(time, text, kind)]"""
        out = []
        for m in re.finditer(r'\[(\d\d:\d\d:\d\d)\] \[[^\]]*\] \[[^\]]*\]: (?:LAB )?(?:CHAT to %s( \(bar\))?: |\[Not Secure\] (?=\[))([^\n]*(?:\n(?!\[\d\d:)[^\n]*)*)' % PLAYER, self.srv.text(since)):
            if 'Running function' not in m.group(3): out.append((m.group(1), m.group(3).strip(), m.group(2) or ''))
        return out

    def join(self, mode='survival'):
        l = self.srv.ask('lab join %s %s' % (PLAYER, mode), r'LAB joined|LAB command failed', 60); self.log(str(l)[:200]); return l

    def type(self, text, done, fail, seconds, label):
        """the player types a command and waits for the line that says it is finished; tick times, memory and every chat line are written down"""
        s = self.srv; s.ask('lab tick', r'LAB ticks', 20); m = s.size(); t = time.time(); self.log('PLAYER TYPES  /' + text); s.cmd('lab as %s %s' % (PLAYER, text)); mem = []; l = None; fail = r'(?:%s|Unknown function|Unknown or incomplete command|Incorrect argument)' % fail; r = re.compile(r'(?:CHAT to %s[^:]*: |\[Not Secure\] \[).*(%s|%s)' % (PLAYER, done, fail))
        while time.time() - t < seconds:
            l = s.wait(r.pattern, 1.0, m, 0.1)
            if l or not s.alive(): break
            mem.append((s.memory() or 0, s.heap_used() or 0))
        dt = time.time() - t; time.sleep(1.5); tick = s.ask('lab tick', r'LAB ticks', 60) or ''; txt = s.text(m); q = re.search(r'ticks (\d+) in ([\d.]+) s, mean ([\d.]+) ms, max ([\d.]+) ms, over 50 ms (\d+), over 250 ms (\d+)', tick); long = [int(x) for x in re.findall(r'LONGTICK (\d+) ms', txt)]
        ch = self.chat(m); ok = bool(l and re.search(done, l) and not re.search(fail, l)); lag = [x.strip()[:160] for x in txt.split('\n') if "Can't keep up" in x]
        f = dict(command='/' + text, seconds=round(dt, 1), ok=ok, line=(l or '')[-300:], ticks=int(q.group(1)) if q else None, longest_tick_ms=float(q.group(4)) if q else None, mean_tick_ms=float(q.group(3)) if q else None, over_250_ms=int(q.group(6)) if q else None, long_ticks=sorted(long)[-8:], lag_lines=lag, rss_max_mb=max([x[0] for x in mem] or [0]), heap_max_mb=max([x[1] for x in mem] or [0]), chat=ch,
                 trouble=sorted({x.strip()[:260] for x in txt.split('\n') if re.search(r'/ERROR\]|/FATAL\]|Exception|stopped due to', x)})[:15])
        self.fact(label, f); self.log('%s after %.1f s; longest tick %s ms; memory %d MB (heap %d MB)' % ('DONE' if ok else 'NOT DONE', dt, f['longest_tick_ms'], f['rss_max_mb'], f['heap_max_mb']))
        for a_, b_, c_ in ch: self.log('      sees %s%s  %s' % (a_, c_, b_[:300]))
        if f['trouble']: self.log('      errors in the log meanwhile: %s' % f['trouble'][:5])
        return f

    def colony_list(self, tag):
        p = '%s/colony_%s.json' % (self.r, tag); os.path.exists(p) and os.remove(p); self.srv.ask('lab list ' + p, r'LAB list|LAB command failed', 60); return json.load(open(p)) if os.path.exists(p) else []

    # ---------------------------------------------------------------- 4 the evening
    def evening(self):
        s = self.srv; self.lock.take(7200, self.log)
        try:
            s.start(self.a.need); s.boot(900); self.fact('boot1_s', round(s.boot_s)); self.recorder(True); time.sleep(12); self.load_problems('1'); self.join(); m = s.size(); time.sleep(3)
            if self.a.time: self.log('time of day set: ' + str(s.ask('time set ' + self.a.time, r'Set the time', 10))[-60:])
            s.cmd('lab as %s tp @s %.1f %.1f %.1f' % (PLAYER, *PAD)); time.sleep(8); l = s.ask('data get entity %s Pos' % PLAYER, r'entity data', 10); self.log('the player stands at ' + str(l)[-70:]); s.ask('sable info @e', r'sub-?levels?|Found|Unknown', 10); self.fact('sable_before', [x[-200:] for x in s.lines(m) if re.search('sub.?level', x, re.I)][-6:])
            s.ask('dress ents -1320 30 4560 -950 130 5130 %s/ents_before.txt' % self.r, r'DRESS ents|failed', 30); s.ask('forceload query', r'orce loaded', 10); self.fact('forced_before', s.lines(m)[-2][-160:])
            if self.a.fake:
                s.cmd('data modify storage hill:state done set value 1b'); time.sleep(1); c = self.type('colony start', r'(?:people live here now|colonists? moved in)', r'(?:The helper command|are not finished yet|was started by another)', 300, 'colony'); self.check('command 3, buildings and people', c['ok'], self.words(c)); self.watch(); self.save(); self.colony_list('evening'); return
            a = self.type('function terra:start', r'\[Airbase\] Done\. Self-check passed', r'\[Airbase\] (?:STOPPED|PROBLEM|Not started)', 900, 'terra')
            self.check('command 1, airbase', a['ok'], self.words(a))
            if a['ok']:
                self.t_air = time.time() - 1.5; self.event('terra done', self.t_air); time.sleep(1)
                if 'save-all flush' in str(a['chat']): self.save('after the airbase, because the game asks for it')
                self.snap('terra')                                                          # hill side of the world before the hill; the far side of the airbase may still be on its way to the disk (F4)
                b = self.type('function hill:start', r'\[Hill\] Done\.', r'\[Hill\] (?:STOPPED|PROBLEM|Not started)', 900, 'hill'); self.check('command 2, hill', b['ok'], self.words(b)); self.event('hill done')
                if b['ok']:
                    time.sleep(3)
                    if 'save-all flush' in str(b['chat']): self.save('after the hill, because the game asks for it')
                    self.snap('hill'); c = self.type('colony start', r'(?:people live here now|colonists? moved in|All 13 buildings stand)', r'(?:The helper command|(?:are|is) not finished yet|was started by another|I wait: the record|Houses stand already)', 900, 'colony'); self.check('command 3, buildings and people', c['ok'], self.words(c)); self.event('colony done'); time.sleep(2); self.dumps()
            self.log('health and food of the player at the end: %s | %s' % tuple(str(s.ask('data get entity %s %s' % (PLAYER, k), r'entity data', 10))[-25:] for k in ('Health', 'foodLevel')))
            m = s.size(); s.ask('forceload query', r'orce loaded', 10); q = [x for x in s.lines(m) if 'orce loaded' in x or 'orce load' in x]; self.check('no chunk stays forced', any('No force loaded' in x for x in q), (q or ['no answer'])[-1][-160:]); s.ask('sable info @e', r'sub-?levels?|Found|Unknown', 10); self.fact('sable_after', [x[-200:] for x in s.lines(m) if re.search('sub.?level', x, re.I)][-6:])
            s.ask('dress ents -1320 30 4560 -950 130 5130 %s/ents_after.txt' % self.r, r'DRESS ents|failed', 30); self.save(); self.colony_list('evening'); self.fact('heap_after_gc_mb', s.heap_used(gc=True)); self.event('last command done'); self.quiet(); self.ingame(); s.cmd('lab leave ' + PLAYER); time.sleep(3)
        finally:
            if s.alive(): self.event('stop'); x = s.stop(); self.check('clean stop', x[1] is True, 'after %d s' % x[0]); self.event('stopped')
            self.recorder(False)
            shutil.copy(s.out, self.r + '/console1.txt'); self.lock.release(self.log)

    def words(self, f): return '%s s from typing to the last message; longest tick %s ms, %s ticks over 250 ms; memory %s MB; "%s"' % (f['seconds'], f['longest_tick_ms'], f['over_250_ms'], f['rss_max_mb'], re.split(r'CHAT to|Not Secure\]', f['line'])[-1][-150:])

    def snap(self, tag):
        """the world between two commands, for the teams' own checkers: the game writes everything, then the files are copied"""
        s = self.srv; m = s.size(); t = time.time(); s.cmd('save-all flush'); l = s.wait('Saved the game', 200, m); w = s.d + '/world4'; o = '%s/after_%s' % (self.r, tag); shutil.rmtree(o, ignore_errors=True)
        for q in ('region', 'entities'):
            os.makedirs(o + '/' + q)
            for r in ('-3.9',) if tag == 'hill' else ('-3.9', '-2.9', '-3.8', '-2.8', '-4.9'):
                f = '%s/%s/r.%s.mca' % (w, q, r); os.path.exists(f) and shutil.copy(f, o + '/' + q)
        if tag == 'terra':
            for q in ('data', 'sublevels'): shutil.copytree(w + '/' + q, o + '/' + q)
        self.log('      copy of the world after %s: saved %s, %.1f s' % (tag, bool(l), time.time() - t))

    def dumps(self):
        """the 13 boxes as the living world has them, for the colony team's own comparison"""
        f = os.path.dirname(self.a.colony) + '/huts.json'
        if not os.path.exists(f): return
        d = self.r + '/dumps'; os.makedirs(d, exist_ok=True); B = json.load(open(f))['buildings']; m = self.srv.size()
        for b in B: self.srv.cmd('lab dump %d %d %d %d %d %d %s/%s.json' % (*b['box'], d, b['id']))
        time.sleep(3); shutil.copy(f, self.r + '/huts.json'); self.log('      %d building boxes written down' % len(os.listdir(d)))

    def save(self, why=''):
        """what the card says: /save-all flush, wait for "Saved the game", ten seconds, once more"""
        s = self.srv
        for i in (1, 2):
            m = s.size(); t = time.time(); s.cmd('lab as %s save-all flush' % PLAYER); l = s.wait(r'Saved the game', 300, m); self.event('save %d %s' % (i, why)); self.check('save %d%s' % (i, why and ', ' + why), bool(l), '"Saved the game" after %.1f s' % (time.time() - t)); time.sleep(10)

    # ---------------------------------------------------------------- the disk (finding F4)
    def event(self, name, t=None): self.facts.setdefault('events', []).append([name, t or time.time()]); self.fact('events', self.facts['events'])

    def recorder(self, on):
        """a second, low-priority process writes down every version of every chunk that reaches the disk (diskwatch.py)"""
        f = self.r + '/watch.pkl'
        if on:
            for q in (f, f + '.stop'): os.path.exists(q) and os.remove(q)
            self.rec = subprocess.Popen(['nice', '-n', '19', sys.executable, H + '/diskwatch.py', 'record', self.lab + '/world4', f, '5'], stdout=subprocess.DEVNULL)
        elif getattr(self, 'rec', None):
            open(f + '.stop', 'w').write('')
            try: self.rec.wait(60)
            except subprocess.TimeoutExpired: self.log('the disk recorder did not end by itself'); self.rec.terminate()

    def quiet(self):
        """--quiet s: the owner plays on without a stop, so that the recorder can show when everything lies on the disk"""
        t = time.time(); s = self.srv
        while time.time() - t < self.a.quiet and s.alive(): self.drive(20) if self.a.walk else time.sleep(5)

    def drive(self, seconds):
        """the player goes round the loop at 7 blocks a second: pad, gate, hill, airbase, runway and back"""
        if not hasattr(self, 'loop'):
            r = [q[:2] for q in json.load(open(H + '/runs/1/route.json'))][::-1] + [[-1100, 4842], [-1040, 4842], [-1040, 4600], [-960, 4600], [-960, 5080], [-1040, 5080], [-1040, 4842], [-1100, 4842]]; self.loop = r + r[:59][::-1]; self.at = 0.0
        t = time.time(); t0 = t
        while time.time() - t0 < seconds:
            time.sleep(0.2); self.at += 7 * (time.time() - t); t = time.time(); d = self.at
            for (ax, az), (bx, bz) in zip(self.loop, self.loop[1:]):
                q = max(0.01, ((bx - ax) ** 2 + (bz - az) ** 2) ** .5)
                if d <= q: self.srv.cmd('tp %s %.1f 70.5 %.1f' % (PLAYER, ax + (bx - ax) * d / q, az + (bz - az) * d / q), gap=0); break
                d -= q
            else: self.at = 0.0

    def watch(self):
        """the first minutes of the colony"""
        s = self.srv; t = time.time(); rows = []; m0 = s.size()
        while time.time() - t < self.a.watch:
            self.drive(30) if self.a.walk else time.sleep(30); c = self.colony_list('watch'); mem = s.memory()
            if c: b = c[0]['buildings']; z = c[0]['citizens']; rows.append(dict(at=round(time.time() - t), buildings=sum(q['built'] for q in b), people=len(z), jobs=sum(q.get('job') is not None for q in z), homes=sum(q.get('home') is not None for q in z), rss=mem)); self.log('      colony after %(at)d s: %(buildings)d buildings, %(people)d people, %(jobs)d with a job, %(homes)d with a home; %(rss)s MB' % rows[-1])
        k = s.ask('lab tick', r'LAB ticks', 20) or ''; self.fact('colony_watch', rows); self.fact('colony_tick', k[-140:]); self.log('      ' + k[-140:]); m = s.size(); s.cmd('lab as %s colony report' % PLAYER); time.sleep(2)
        for a_, b_, _ in self.chat(m): self.log('      sees %s  %s' % (a_, b_[:200]))
        self.fact('colony_chat', self.chat(m0)); j = rows[-1] if rows else {}; self.check('colony lives', j.get('buildings') == 13 and j.get('people', 0) >= 14 and j.get('jobs', 0) >= 5, '%s' % j)

    # ---------------------------------------------------------------- 5 the restart
    def second_stop(self):
        """card line 10: the server is stopped, the owner makes his second backup; the lead takes the old zip away (one short run) and checks the kit once more"""
        d = self.lab + '/world4/datapacks/'
        if not os.path.exists(d + 'airport_to_grassland.zip') or not os.path.exists(self.r + '/kitrepo/scripts'): return
        k = K.Kit(self.r + '/kitrepo', self.log); k.airbase = self.a.airbase; k.sha = K.sha(k.repo + '/pack/basekit/manifest.json'); k.ftp(self.lab); c, o, s_ = k.old_zip_away(); c2, o2, s2 = k.base_kit('check'); k.close()
        self.check('second stop, old zip away', c == 0 and c2 == 0 and 'identical' in o2 + s2 and not os.path.exists(d + 'airport_to_grassland.zip'), 'exit %d and %d after %s s; world4/datapacks now holds %s; the kit is still identical: %s' % (c, c2, sum(q['seconds'] for q in k.steps), sorted(os.listdir(d)), last(o2, 'Check:')))

    def morning(self):
        s = self.srv; self.second_stop(); self.lock.take(7200, self.log)
        try:
            s.start(self.a.need); s.boot(900); self.fact('boot2_s', round(s.boot_s)); time.sleep(12); self.load_problems('2', False); self.join(); time.sleep(15); c = self.colony_list('morning'); e = json.load(open(self.r + '/colony_evening.json')) if os.path.exists(self.r + '/colony_evening.json') else []
            f = lambda c: (sorted((b['type'], b['pos'], b['level'], b['built']) for b in c[0]['buildings']), sorted(q['name'] for q in c[0]['citizens']), c[0]['name'], c[0]['owner']) if c else None
            same = f(c) == f(e) and bool(c); self.check('restart, colony still there', same, 'after the restart: %s' % ('colony "%s" of %s, %d buildings, %d people, the same as before the stop' % (c[0]['name'], c[0]['owner'], len(c[0]['buildings']), len(c[0]['citizens'])) if same else 'NOT the same: before %s, now %s' % (str(f(e))[:600], str(f(c))[:600])))
            m = s.size(); s.cmd('lab as %s colony report' % PLAYER); time.sleep(2); self.fact('report_morning', self.chat(m)); [self.log('      sees %s  %s' % (a_, b_[:200])) for a_, b_, _ in self.chat(m)]
            for f_, pat in (('function terra:start', r'\[Airbase\] Already built'), ('function hill:start', r'\[Hill\] Already built'), ('colony start', r'CHAT to')):
                m = s.size(); s.cmd('lab as %s %s' % (PLAYER, f_)); l = s.wait(pat, 20, m); time.sleep(1); self.log('typed again after the restart: /%s -> %s' % (f_, [q[1][:160] for q in self.chat(m)][:4])); self.fact('again ' + f_, [q[1] for q in self.chat(m)][:8])
            self.watch(); self.dumps(); s.cmd('tp %s %.1f %.1f %.1f' % (PLAYER, *PAD)); time.sleep(5); s.ask('dress ents -1320 30 4560 -950 130 5130 %s/ents_morning.txt' % self.r, r'DRESS ents|failed', 30); self.ingame(); s.cmd('lab leave ' + PLAYER); time.sleep(2)
        finally:
            if s.alive(): x = s.stop(); self.check('second clean stop', x[1] is True, 'after %d s' % x[0])
            shutil.copy(s.out, self.r + '/console2.txt'); self.lock.release(self.log)

    # ---------------------------------------------------------------- 6 two game days
    def day(self, step=3000, length=24000):
        """one game day of the living base, faster than real time (the game's own /tick sprint); the player stands on the pad. One lab slot; `--stages day,day` = two days with a real stop and start between them"""
        s = self.srv; self.lock.take(7200, self.log); D = self.facts.setdefault('days', []); nr = 1 + max([d['slot'] for d in D] or [0]); done = 0
        try:
            s.start(self.a.need); s.boot(900); time.sleep(10); self.join(); s.cmd('tp %s %.1f %.1f %.1f' % (PLAYER, *PAD), 'effect give %s minecraft:resistance infinite 4 true' % PLAYER, 'effect give %s minecraft:saturation infinite 0 true' % PLAYER); time.sleep(8); m0 = s.size()
            while True:
                c = self.colony_list('day'); m = s.size()
                if not c: self.check('k0 colony there on day slot %d' % nr, False, 'the game lists no colony'); break
                c = c[0]; txt = s.text(m0); m0 = s.size(); dead = [x.strip()[-170:] for x in txt.split('\n') if re.search(r'CHAT to|minecolonies', x) and re.search(r'\bdied\b|was slain|was killed|was shot|starved|drowned|suffocated|blown up|has been killed|passed away|fell from', x)]
                q = c['citizens']; D.append(dict(slot=nr, ticks=done, day=c['day'], time=c['time'] % 24000, people=c['people'], max=c['max'], happy=round(c['happiness'], 2), jobs=sum(z.get('job') is not None for z in q), homes=sum(z.get('home') is not None for z in q), asleep=sum(bool(z.get('asleep')) for z in q), orders=c['orders'], dead=dead, tps=getattr(self, 'tps', None),
                    requests=[(b['type'].split(':')[1], r) for b in c['buildings'] for r in b['requests']], folk={z['name']: [z.get('at'), z.get('saturation'), z.get('ai'), z.get('work_ai'), str(z.get('job') or '')[13:], z.get('health'), z.get('status', '').split('.')[-1], bool(z.get('child'))] for z in q}, levels={b['pos']: [b['type'].split(':')[1], b['level'], b['built']] for b in c['buildings']})); self.fact('days', D); d = D[-1]; sat = [v[1] for v in d['folk'].values()]
                self.log('      day %(day)d, time %(time)5d: %(people)d people of %(max)d, happy %(happy).1f, %(jobs)d jobs, %(asleep)d asleep, orders ' % d + '%d, requests %d, food in the body %.0f to %.0f (mean %.0f)%s%s' % (len(d['orders']), len(d['requests']), min(sat), max(sat), sum(sat) / len(sat), '' if not d['tps'] else ', %s' % d['tps'], ', DEAD: %s' % dead if dead else ''))
                if done >= length: break
                if time.time() - self.lock.t0 > 13.3 * 60: self.log('my lab time is used up after %d of %d ticks' % (done, length)); break
                m = s.size(); s.cmd('tick sprint %d' % step); l = s.wait(r'[Ss]print completed|Unknown or incomplete|not sprinting', 240, m); r = re.search(r'([\d.,]+) ticks per second', str(l)); self.tps = r and r.group(0)
                if not l: self.log('the sprint did not end within 240 s'); break
                done += step
            m = s.size(); s.cmd('lab as %s colony report' % PLAYER); time.sleep(2); [self.log('      sees %s  %s' % (a_, b_[:200])) for a_, b_, _ in self.chat(m)]; s.ask('dress ents -1320 30 4560 -950 130 5130 %s/ents_day%d.txt' % (self.r, nr), r'DRESS ents|failed', 30); s.cmd('lab leave ' + PLAYER); time.sleep(2)
        finally:
            if s.alive(): x = s.stop(); self.check('clean stop after day slot %d' % nr, x[1] is True, 'after %d s' % x[0])
            shutil.copy(s.out, self.r + '/console_day%d.txt' % nr); self.lock.release(self.log); self.judge_days()

    def judge_days(self):
        """what the lead asked: the engineer is free, people eat, nobody is stuck, nobody dies"""
        D = self.facts.get('days', []); 
        if len(D) < 2: return
        n = sum(max([d['ticks'] for d in D if d['slot'] == k] or [0]) for k in {d['slot'] for d in D}); folk = {}
        for d in D:
            for k, v in d['folk'].items(): folk.setdefault(k, []).append((d['time'], *v))
        gone = [k for k in D[0]['folk'] if k not in D[-1]['folk']]; dead = [x for d in D for x in d['dead']]; self.check('k1 nobody dies or vanishes', not gone and not dead, '%d ticks (%.1f game days): %d people at first, %d at the end; gone: %s; lines about deaths: %s' % (n, n / 24000, D[0]['people'], D[-1]['people'], gone or 'nobody', dead[:4] or 'none'))
        ate = [k for k, v in folk.items() if any(b[2] > a[2] + 1 for a, b in zip(v, v[1:]))]; low = {k: min(x[2] for x in v) for k, v in folk.items()}; last = {k: v[-1][2] for k, v in folk.items()}; hungry = [k for k in last if last[k] < 8]
        self.check('k2 people eat', len(ate) >= .5 * len(folk) and not hungry, '%d of %d ate at least once; lowest food in a body in all this time %.0f (0 = starving, 60 = full); at the end %.0f to %.0f; under 8 at the end: %s' % (len(ate), len(folk), min(low.values()), min(last.values()), max(last.values()), hungry or 'nobody'))
        stuck = []
        for k, v in folk.items():
            run = best = 1; w = [x for x in v if 1000 < x[0] < 11500]                                                                 # by day only: at night everybody lies in bed
            for a, b in zip(w, w[1:]):
                pa, pb = [[int(i) for i in str(q[1]).split()] for q in (a, b)]; run = run + 1 if max(abs(i - j) for i, j in zip(pa, pb)) <= 1 else 1; best = max(best, run)
            if best >= 5: stuck.append('%s (%s) at %s for %d looks in a row' % (k, v[-1][5] or 'no job', w[-1][1], best))
        self.check('k3 nobody is stuck', not stuck, 'looked every 3,000 ticks by day; on the same spot five times in a row: %s' % (stuck or 'nobody')); o = D[-1]['orders']; b = [v for v in D[-1]['folk'].values() if v[4] == 'builder']
        self.check('k4 the engineer is free', not o, 'open building orders at the end: %d %s; the engineer: %s' % (len(o), [(q['type'], q['path'], q['at'], 'target %s' % q['target']) for q in o][:3] or '', [q[2:4] for q in b])); r = D[-1]['requests']; self.check('k5 open requests', len(r) <= 12, '%d at the end: %s' % (len(r), r[:8]))

    def ingame(self):
        """questions of checks.py to the living world: files q_* in the run folder"""
        s = self.srv; night = bool(glob.glob(self.r + '/q_spawn*.txt')); was = None
        if night: was = re.search(r'time is (\d+)', str(s.ask('time query daytime', r'time is \d+', 10)) or ''); s.ask('time set 18000', r'Set the time', 10); time.sleep(3)          # monsters are asked about at midnight
        for q in sorted(glob.glob(self.r + '/q_*.txt')) + sorted(glob.glob(H + '/q_*.txt')):
            k = os.path.basename(q)[2:-4]; what = k.split('_')[0]
            if what in ('shapes', 'sweep', 'cells', 'spawn'): l = s.ask('dress %s %s %s/a_%s.txt' % (what, q, self.r, k), r'DRESS %s|DRESS .* failed|LAB|Unknown' % what, 300); self.log('in the game: %s' % str(l)[-160:])
        if night and was: s.ask('time set ' + was.group(1), r'Set the time', 10)


def last(t, w): x = [l.strip() for l in t.split('\n') if w in l]; return x[-1][:200] if x else 'no line with "%s"' % w


if __name__ == '__main__':
    a = P.parse_args(); r = Run(a); r.log('=== rehearsal %s, stages %s' % (a.n, a.stages))
    for q in a.stages.split(','): r.log('--- stage ' + q); getattr(r, q)()
    r.log('=== end of rehearsal %s: %d checks, %d FAIL' % (a.n, len(r.checks), sum(c[1] == 'FAIL' for c in r.checks)))
