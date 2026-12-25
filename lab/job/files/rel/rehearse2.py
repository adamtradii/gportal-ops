#!/usr/bin/env python3
"""rehearse2.py <n> [--stages prep,upload,evening,morning,day] [--camp zip] [--greathall zip] [--works zip] [--garrison zip] [--hilltop zip] [--colony zip] [--script js] [--style folder] [--world folder]
The owner's second evening (CARD2.md) on a copy of the world where phase 1 stands and people live there (startworld.py):
  prep     my own lab server folder as the real server is NOW: that world, the three data packs, the script and the style pack of phase 1, the real settings, the two storage mods
  upload   the lead's upload with the real tool against a small FTP server: check, upload, check again
  evening  lab lock; start; the owner (operator, survival) goes to his pad, a friend stays on the airfield; optional --people 20; one quiet minute as the measure to compare with;
           ONE typed line /colony start (or --typed: every ground pack and the buildings by hand); every line he reads, every second of tick time; save, clean stop; lock given back
  morning  the restart: colony, people, buildings still there; commands typed again; questions of checks2.py to the living world; clean stop
  day      one game day faster than real time (one lab slot each)
Everything measured goes to runs/<n>/facts.json, everything said to runs/<n>/rehearse.log."""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, threading, time, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from labsrv import S, Lock, Server, utc
import kit2 as K

H = S + '/base/phases/release'; LAB = os.environ.get('REL_LAB', S + '/lab-release'); PLAYER = 'Tester'; FRIEND = 'Friend'; PAD = (-1180.5, 69, 4862.5); FIELD = (-1047.5, 70, 4720.5)
PH = [(2, 'camp', 'Camp'), (3, 'greathall', 'Great Hall'), (4, 'works', 'Works'), (5, 'garrison', 'Garrison'), (6, 'hilltop', 'Hilltop')]
NOW = {'airbase_terrain.zip': S + '/final-B/airbase_terrain.zip', 'hill_pack.zip': S + '/final-B/hill_pack.zip', 'colony_pack.zip': S + '/final-B/colony_pack.zip'}; NOW_JS = S + '/final-B/colony_base.js'; STYLE = S + '/base/phases/stylepack-v3/US Military Base'

P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument('n'); P.add_argument('--stages', default='prep,upload,evening,morning')
for _, k, _ in PH: P.add_argument('--' + k, default='')
P.add_argument('--colony', default=NOW['colony_pack.zip']); P.add_argument('--script', default=NOW_JS); P.add_argument('--style', default='', help='a newer style pack (default: the one that is on the server)')
P.add_argument('--world', default=H + '/w0'); P.add_argument('--heap', default='7g'); P.add_argument('--need', type=int, default=9000); P.add_argument('--people', type=int, default=20); P.add_argument('--typed', action='store_true', help='every command by hand instead of the one line'); P.add_argument('--time', default='')
P.add_argument('--limit', type=int, default=1500, help='seconds for the whole chain'); P.add_argument('--watch', type=int, default=90); P.add_argument('--nolock', action='store_true'); P.add_argument('--no-upload', action='store_true', help='the files are laid into the folder without the upload tool (quick tests)'); P.add_argument('--quick', action='store_true', help='the owner stops the server ten seconds after the last line, without typing any save (is the one line really enough?)'); P.add_argument('--slot', type=float, default=19, help='minutes of lab time at a time')

SEE = re.compile(r'\[(\d\d:\d\d:\d\d)\] \[[^\]]*\] \[[^\]]*\]: (?:LAB )?(?:CHAT to %s( \(bar\))?: |\[Not Secure\] (?=\[))(.*)' % PLAYER)
END_OK = r'Make your base safe tonight|\[Base\] All \d+ buildings stand\.'                                     # the last line of the chain (colony pack 11); the old pack's last line
END_BAD = r'(?:\[Base\] (?:.*Not started|Nothing was built|.*was started by another|I stopped|.*is not finished\. The \[|I wait: the record|Not complete yet)|The helper command|Unknown function|Unknown or incomplete command|Incorrect argument)'          # a PROBLEM or STOPPED of one ground is not the end: the chain tries it once more after a minute (colony pack 5)
HITCH = r'\] (?:STOPPED|PROBLEM|check failed)|takes longer than|Send th(?:is|ese) line|Something is built here|stays as it is'          # lines that frighten; there should be none


class NoLock:
    t0 = time.time()
    def take(self, *a, **k): pass
    def release(self, *a): pass


class Run:
    def __init__(self, a):
        self.a = a; self.r = '%s/runs/%s' % (H, a.n); os.makedirs(self.r, exist_ok=True); self.logf = open(self.r + '/rehearse.log', 'a'); self.fp = self.r + '/facts.json'; self.facts = json.load(open(self.fp)) if os.path.exists(self.fp) else {}
        self.lab = LAB; self.srv = Server(self.lab, a.heap, name='release', log=self.log); self.lock = NoLock() if a.nolock else Lock('release'); self.checks = self.facts.setdefault('checks', [])
        def ice(k, f): g = '%s/parts/%s/%s' % (self.r, k, os.path.basename(f)); return g if f and os.path.exists(g) and 'freeze' not in a.stages.split(',') else f          # frozen once: only that copy is used
        for _, k, _ in PH: setattr(a, k, ice(k, getattr(a, k)))
        a.colony, a.script = ice('colony', a.colony), ice('script', a.script); self.packs = {k: getattr(a, k) for _, k, _ in PH if getattr(a, k)}

    def log(self, t): print(utc(), t, flush=True); self.logf.write('%s %s\n' % (utc(), t)); self.logf.flush()

    def fact(self, k, v): self.facts[k] = v; json.dump(self.facts, open(self.fp, 'w'), indent=1); return v

    def check(self, name, ok, text):
        self.checks[:] = [c for c in self.checks if c[0] != name] + [[name, 'PASS' if ok else 'FAIL' if ok is not None else 'INFO', text]]; self.log('%s  %s: %s' % (self.checks[-1][1], name, text)); self.fact('checks', self.checks); return ok

    # ---------------------------------------------------------------- 0 the files are frozen first: what is rehearsed is what stands in the report, whatever the teams do meanwhile
    def freeze(self):
        p = self.r + '/parts'; shutil.rmtree(p, ignore_errors=True); os.makedirs(p)
        for k, f in [*self.packs.items(), ('colony', self.a.colony), ('script', self.a.script)]:
            os.makedirs('%s/%s' % (p, k)); shutil.copy(f, '%s/%s/' % (p, k))
            for q in ('target.npz', 'report.json', 'huts.json'):
                g = os.path.join(os.path.dirname(f), q); os.path.exists(g) and k != 'script' and shutil.copy(g, '%s/%s/' % (p, k))
            setattr(self.a, k, '%s/%s/%s' % (p, k, os.path.basename(f))); self.log('frozen: %s  sha256 %s  (%s)' % (os.path.relpath('%s/%s/%s' % (p, k, os.path.basename(f)), H), K.sha(f), ', '.join(sorted(os.listdir('%s/%s' % (p, k))))))
        self.packs = {k: getattr(self.a, k) for _, k, _ in PH if getattr(self.a, k)}

    # ---------------------------------------------------------------- 1 the lab folder: the real server as it is today
    def prep(self):
        d, w, a = self.lab, self.lab + '/world4', self.a
        if self.srv.pid(): raise SystemExit('the server is running')
        for q in ('world4', 'blueprints', 'logs', 'crash-reports'): shutil.rmtree(d + '/' + q, ignore_errors=True)
        shutil.copytree(a.world, w, ignore=shutil.ignore_patterns('datapacks', 'session.lock')); os.makedirs(w + '/datapacks')
        for k, f in NOW.items(): shutil.copy(f, w + '/datapacks/' + k)
        for f in glob.glob(d + '/kubejs/server_scripts/*.js'):
            if os.path.basename(f) != 'main.js': os.remove(f)
        shutil.copy(NOW_JS, d + '/kubejs/server_scripts/colony_base.js'); shutil.copytree(STYLE, d + '/blueprints/us-military-base')
        for f in ('colonylab.jar', 'dresslab.jar', 'releaselab.jar'):
            p = d + '/mods/' + f; os.path.exists(p) and os.remove(p)                                   # hard links are never written into
        shutil.copy(S + '/colony-cmd/labmod/colonylab.jar', d + '/mods/'); shutil.copy(S + '/dress/labmod/dresslab.jar', d + '/mods/')
        for n, k, v in (('structurize-server.toml', 'maxOperationsPerTick', '50'), ('minecolonies-server.toml', 'workersalwaysworkinrain', 'true'), ('minecolonies_tweaks-server.toml', 'disableLeisure', 'false'), ('minecolonies_tweaks-server.toml', 'decideDelay', '400')):
            f = '%s/config/%s' % (d, n); t = open(f).read(); t2 = re.sub(r'(?m)^(\s*%s = )\S+' % k, r'\g<1>' + v, t); assert re.search(r'(?m)^\s*%s = %s$' % (k, v), t2), (n, k); t2 != t and open(f, 'w').write(t2)
        p = open(S + '/labsrv/server.properties').read()
        for k, v in {'level-name': 'world4', 'server-port': '25631', 'server-ip': '127.0.0.1', 'online-mode': 'false', 'difficulty': 'easy', 'view-distance': '10', 'simulation-distance': '10', 'max-tick-time': '600000', 'function-permission-level': '2',
                     'op-permission-level': '4', 'spawn-protection': '16', 'spawn-monsters': 'true', 'sync-chunk-writes': 'true', 'generate-structures': 'true', 'level-type': 'minecraft\\:normal'}.items(): p = re.sub(r'(?m)^%s=.*$' % re.escape(k), lambda m: '%s=%s' % (k, v), p)
        open(d + '/server.properties', 'w').write(p); u = bytearray(hashlib.md5(('OfflinePlayer:' + PLAYER).encode()).digest()); u[6] = u[6] & 0x0f | 0x30; u[8] = u[8] & 0x3f | 0x80
        json.dump([{'uuid': str(uuid.UUID(bytes=bytes(u))), 'name': PLAYER, 'level': 4, 'bypassesPlayerLimit': False}], open(d + '/ops.json', 'w'))
        self.log('lab folder ready: world4 from %s, data packs %s, %d jars' % (a.world, sorted(os.listdir(w + '/datapacks')), sum(q.endswith('.jar') for q in os.listdir(d + '/mods')))); self.fact('world', a.world)
        self.fact('parts', {k: dict(file=f, sha256=K.sha(f)) for k, f in [*self.packs.items(), ('colony', a.colony), ('script', a.script)]})

    # ---------------------------------------------------------------- 2 the upload
    def upload(self):
        a, d = self.a, self.lab
        if a.no_upload:
            for k, f in self.packs.items(): shutil.copy(f, '%s/world4/datapacks/%s' % (d, os.path.basename(f)))
            shutil.copy(a.colony, d + '/world4/datapacks/colony_pack.zip'); shutil.copy(a.script, d + '/kubejs/server_scripts/colony_base.js'); self.log('files laid in by hand: %s' % sorted(os.listdir(d + '/world4/datapacks'))); return
        k = K.Kit(self.r + '/kitrepo', self.log); m = k.make(self.packs, a.colony, a.script, a.style); self.log('manifest sha256 ' + m); self.fact('manifest', m); self.fact('reviewed', getattr(k, 'reviewed', [])); k.ftp(d); t = time.time(); dp = lambda: sorted(os.listdir(d + '/world4/datapacks')); want = sorted([*NOW, *(os.path.basename(f) for f in self.packs.values())])
        c2, o2, s2 = k.base_kit('check'); self.check('upload 1, check before the stop', c2 == 0 and 'would complete it' in o2 + s2, 'exit %d; %s' % (c2, last(o2, 'Check:')))
        c4, o4, s4 = k.base_kit('upload', 'STOPPED'); self.check('upload 2, everything up', c4 == 0 and 'Upload done and verified' in o4 + s4 and dp() == want, 'exit %d; %s; world4/datapacks now holds %s' % (c4, last(o4 + '\n' + s4, 'Upload'), dp()))
        c6, o6, s6 = k.base_kit('check'); self.check('upload 3, check again', c6 == 0 and 'identical' in o6 + s6, 'exit %d; %s' % (c6, last(o6, 'Check:'))); self.fact('upload_s', round(time.time() - t)); self.fact('upload_steps', k.steps)
        bad = [f for f in [*self.packs.values(), a.colony] if K.sha(f) != K.sha('%s/world4/datapacks/%s' % (d, 'colony_pack.zip' if f == a.colony else os.path.basename(f)))]; js = K.sha(a.script) == K.sha(d + '/kubejs/server_scripts/colony_base.js')
        old = [q for q, f in NOW.items() if q != 'colony_pack.zip' and K.sha(f) != K.sha('%s/world4/datapacks/%s' % (d, q))]; left = [q for q in os.listdir(d) if 'base-kit' in q]
        self.check('files as the server has them', not bad and js and not old and not left, 'my own look at the folder: new files %s, script %s, the two old packs %s, left over in the root: %s' % ('equal to what was handed in' if not bad else 'WRONG %s' % bad, 'equal' if js else 'NOT equal', 'untouched' if not old else 'CHANGED %s' % old, left or 'nothing')); k.close(); shutil.rmtree(self.r + '/kitrepo', ignore_errors=True)

    # ---------------------------------------------------------------- the start
    def load_problems(self, tag):
        L = self.srv.text().split('\n'); names = [os.path.basename(f)[:-4] for f in self.packs.values()]; ours = re.compile(r'(airbase_terrain|hill_pack|colony_pack|colony_base|terra:|hill:|colony:|US Military Base|usmilitarybase|us-military-base%s)' % ''.join('|%s|%s:' % (n, k) for n, k in zip(names, self.packs)), re.I); bad = re.compile(r'ERROR|WARN|Failed|Couldn.t|Exception|rror in|Unknown', re.I)
        hits = [l for l in L if ours.search(l) and bad.search(l)]; need = {'style pack': r'Registered structure pack: US Military Base', 'KubeJS': r'KubeJS server scripts.*with 0 errors', 'script': r'Loaded script server_scripts:colony_base\.js', **({z: r'Found new data pack file/%s\.zip' % z for z in names} if tag == '1' and not getattr(self, 'known', False) else {})}
        got = {k: any(re.search(p, l) for l in L) for k, p in need.items()}; exc = [l for l in L if re.search(r'encountered an unexpected exception|crash report|A single server tick took', l, re.I)]
        self.check('start %s, packs loaded' % tag, all(got.values()) and not hits and not exc, 'found in the log: %s; lines of trouble about our files: %d %s; crash lines %d' % (', '.join('%s %s' % (k, 'yes' if v else 'NO') for k, v in got.items()), len(hits), [h.strip()[:200] for h in hits[:6]], len(exc))); self.fact('load_' + tag, [h.strip()[:300] for h in hits])

    # ---------------------------------------------------------------- the players
    def said(self, since):
        """what the player reads since that byte: [(clock of the log, text)]"""
        return [(m.group(1), m.group(3).strip()) for l in self.srv.lines(since) for m in [SEE.search(l)] if m and 'Running function' not in l]

    def join(self, who=PLAYER, mode='survival'): l = self.srv.ask('lab join %s %s' % (who, mode), r'LAB joined|LAB command failed', 90); self.log(str(l)[-120:]); return l

    def goto(self, x, y, z, who=PLAYER, dim='minecraft:overworld'): self.srv.cmd('execute in %s run tp %s %.1f %.1f %.1f' % (dim, who, x, y, z)); time.sleep(3)

    def colony_list(self, tag):
        p = '%s/colony_%s.json' % (self.r, tag); os.path.exists(p) and os.remove(p); self.srv.ask('lab list ' + p, r'LAB list|LAB command failed', 90); return json.load(open(p)) if os.path.exists(p) else []

    def head(self, tag):
        """the colony in one line"""
        c = self.colony_list(tag)
        if not c: return self.log('      no colony in the list') or {}
        c = c[0]; z = c['citizens']; d = dict(buildings=len(c['buildings']), built=sum(q['built'] for q in c['buildings']), people=len(z), max=c['max'], jobs=sum(q.get('job') is not None for q in z), homes=sum(q.get('home') is not None for q in z), bodies=sum('at' in q for q in z), asleep=sum(bool(q.get('asleep')) for q in z), happy=round(c['happiness'], 1), orders=len(c['orders']), time=c['time'] % 24000)
        self.log('      colony: %s' % d); return d

    # ---------------------------------------------------------------- one typed line, and everything that follows from it
    def follow(self, text, ok, bad, seconds, quiet=300, note='', on=()):
        """the player types a line; everything he reads is written down with my clock until `ok` or `bad` or the time is over or nothing new came for `quiet` seconds. Returns dict(ok, why, seconds, lines=[[s, text]])
        on = [(pattern, seconds later, what to do)]: each once, for the tests of mistakes; when it returns a text the following ends with it. An empty `text`: only watch"""
        s = self.srv; m = s.size(); t0 = time.time(); on = [[re.compile(q[0]), *q[1:]] for q in on]; due = []
        if text: self.log('PLAYER TYPES  /%s   %s' % (text, note)); s.cmd('lab as %s %s' % (PLAYER, text))
        pos = m; rest = b''; lines = []; mem = []; why = None; new = t0; ok_, bad_ = re.compile(ok), re.compile(bad)
        while why is None:
            with open(s.out, 'rb') as f: f.seek(pos); b = f.read()
            pos += len(b); b = rest + b; k = b.rfind(b'\n') + 1; rest = b[k:]
            for l in b[:k].decode('utf-8', 'replace').split('\n'):
                q = SEE.search(l)
                if not q or 'Running function' in l: continue
                x = q.group(3).strip(); new = time.time(); lines.append([round(new - t0, 1), x]); self.log('      sees +%5.1f s  %s' % (new - t0, x[:260]))
                for q in [q for q in on if q[0].search(x)]: on.remove(q); due.append((new + q[1], q[2]))
                if ok_.search(x): why = 'ok'; break
                if bad_.search(x): why = 'bad'; break
            for q in [q for q in due if q[0] <= time.time()]: due.remove(q); why = q[1]() or why; new = time.time()
            if why: break
            if not s.alive(): why = 'the server is gone'
            elif time.time() - t0 > seconds: why = 'not finished after %d s' % seconds
            elif time.time() - new > quiet: why = 'no new line for %d s' % quiet
            if not mem or time.time() - mem[-1][0] > 2: mem.append((time.time(), s.memory() or 0, s.heap_used() or 0))
            time.sleep(0.1)
        dt = time.time() - t0; time.sleep(2); txt = s.text(m); err = sorted({x.strip()[:260] for x in txt.split('\n') if re.search(r'/ERROR\]|/FATAL\]|Exception|stopped due to', x)})[:25]; lines += [[round(time.time() - t0, 1), x] for _, x in self.said(m)[len(lines):]]
        return dict(command='/' + text, ok=why == 'ok', why=why, began=t0, seconds=round(dt, 1), lines=lines, rss_max_mb=max(q[1] for q in mem), heap_max_mb=max(q[2] for q in mem), errors=err, lag=[x.strip()[:160] for x in txt.split('\n') if "Can't keep up" in x])

    def sample(self, on):
        """a second thread asks the lab mod once a second how the last ticks were: rows (my clock, seconds covered, ticks, mean ms, longest ms, over 50 ms, over 250 ms)"""
        if on:
            self.rows = getattr(self, 'rows', []); self.sampling = True; r = re.compile(r'LAB ticks (\d+) in ([\d.]+) s, mean ([\d.]+) ms, max ([\d.]+) ms, over 50 ms (\d+), over 250 ms (\d+)')
            def go():
                while self.sampling and self.srv.alive():
                    try: m = self.srv.size(); self.srv.cmd('lab tick', gap=0); l = self.srv.wait(r.pattern, 120, m, 0.05)
                    except Exception: break
                    q = r.search(l or '')
                    if q: self.rows.append([round(time.time(), 2), float(q[2]), int(q[1]), float(q[3]), float(q[4]), int(q[5]), int(q[6])])
                    time.sleep(1.0)
            self.th = threading.Thread(target=go, daemon=True); self.th.start()
        else: self.sampling = False; self.th.join(130) if getattr(self, 'th', None) else None; json.dump(getattr(self, 'rows', []), open(self.r + '/series.json', 'w'))

    def load(self, a, b):
        """tick time between two moments of my clock"""
        R = [r for r in getattr(self, 'rows', []) if r[0] - r[1] >= a - 1.2 and r[0] <= b + 1.2]
        if not R: return {}
        n = sum(r[2] for r in R); span = sum(r[1] for r in R); worst = min((sum(r[2] for r in R[i:i + 4]) / max(.1, sum(r[1] for r in R[i:i + 4])) for i in range(max(1, len(R) - 3))), default=0)
        return dict(seconds=round(span), ticks=int(n), mean_ms=round(sum(r[2] * r[3] for r in R) / max(1, n), 1), longest_ms=round(max(r[4] for r in R)), tps=round(n / max(.1, span), 1), worst_5s_tps=round(worst, 1), seconds_under_15=round(sum(r[1] for r in R if r[2] / max(.1, r[1]) < 15)), over_50=int(sum(r[5] for r in R)), over_250=int(sum(r[6] for r in R)))

    def cut(self, f):
        """the chain in pieces: for every phase ground (Started .. Done) and buildings (first .. last line before the next ground); works for typed commands as well"""
        tag = {t: k for _, k, t in PH}; seg = []; T0 = f['began']; now = None
        for t, x in f['lines']:
            m = re.search(r'\[(%s)\] (.*)' % '|'.join(tag), x)
            if m and re.match(r'(?:Started|Loading)', m.group(2)): now = dict(part=tag[m.group(1)] + ' ground', a=t, b=t); seg.append(now)
            elif m and now and now['part'].startswith(tag[m.group(1)]): now['b'] = t
            elif '[Base]' in x and re.search(r'Part \d+ of \d+: ', x):                                  # comes in the same tick as "Started", before or after it
                k = {'the camp': 'camp', 'the Great Hall': 'greathall', 'the works street': 'works', 'the garrison': 'garrison', 'the hilltop': 'hilltop'}.get(x.split(': ')[1].split('.')[0], '?')
                if not now or now['part'] != k + ' ground': now = dict(part=k + ' waits', a=t, b=t)
            elif '[Base]' in x and re.search(r'Building \d+ of', x):
                p = (now or {}).get('part', 'phase 1 ground').split(' ')[0] + ' buildings'
                if not now or now['part'] != p: now = dict(part=p, a=t, b=t); seg.append(now)
                now['b'] = t; now['n'] = now.get('n', 0) + 1
            elif now and now['part'].endswith('buildings'): now['b'] = t                              # the list, first goods, new people, the save after the last building of a part
        for q in seg: q.update(self.load(T0 + q['a'], T0 + q['b'])); q['seconds'] = round(q['b'] - q['a'], 1); del q['a'], q['b']
        return seg

    # ---------------------------------------------------------------- 3 the evening
    def opened(self, friend=True):
        """start, both players, people as the real colony has them"""
        s = self.srv; s.start(self.a.need); s.boot(900); time.sleep(12); self.sample(True); self.join(); self.goto(*PAD)
        if friend: self.join(FRIEND); self.goto(*FIELD, who=FRIEND)
        if self.a.time: self.log('time of day set: ' + str(s.ask('time set ' + self.a.time, r'Set the time', 10))[-60:])

    def evening(self):
        s = self.srv; self.lock.take(14400, self.log)
        try:
            self.opened(); self.fact('boot1_s', round(s.boot_s)); self.load_problems('1'); time.sleep(8); self.head('begin')
            if self.a.people: m = s.size(); s.cmd('lab as %s colony people %d' % (PLAYER, self.a.people)); time.sleep(6); self.log('people for the lab colony: %s' % [x[1][:120] for x in self.said(m)][:3])
            b0 = self.head('before'); s.ask('dress ents -1420 30 4560 -930 200 5140 %s/ents_before.txt' % self.r, r'DRESS ents|failed', 30); t = time.time(); time.sleep(45); q = self.load(t, time.time()); q['rss'] = s.memory(); q['heap_mb'] = s.heap_used(); q['machine_load'] = os.getloadavg()[0]; self.fact('quiet_before', q); self.log('      before anything is typed: %s' % q); self.work()
            m = s.size(); s.ask('forceload query', r'orce loaded', 10); q = [x for x in s.lines(m) if 'orce loaded' in x]; self.check('no chunk stays forced', any('No force loaded' in x for x in q), (q or ['no answer'])[-1][-200:])
            if self.a.quick: self.head('after'); self.head('evening'); time.sleep(8); s.cmd('lab leave ' + FRIEND, 'lab leave ' + PLAYER); time.sleep(1); return
            self.save()
            b1 = self.head('after'); self.check('people after the work', b1.get('people', 0) >= b0.get('people', 1) and b1.get('bodies') == b1.get('people'), 'before %s, after %s' % (b0, b1)); s.ask('dress ents -1420 30 4560 -930 200 5140 %s/ents_after.txt' % self.r, r'DRESS ents|failed', 30)
            self.watch(); self.head('evening'); t = time.time(); time.sleep(40); q = self.load(t, time.time()); q['rss'] = s.memory(); q['heap_mb'] = s.heap_used(); q['machine_load'] = os.getloadavg()[0]; self.fact('quiet_after', q); self.fact('heap_after_gc_mb', s.heap_used(gc=True)); self.log('      a quiet half minute in the bigger base: %s' % q)
            self.ingame('shapes'); s.cmd('lab leave ' + FRIEND, 'lab leave ' + PLAYER); time.sleep(3)
        finally: self.close('1')

    def close(self, tag):
        s = self.srv; self.sample(False)
        if s.alive(): x = s.stop(); self.check('clean stop %s' % tag, x[1] is True, 'after %d s' % x[0])
        if os.path.exists(s.out): shutil.copy(s.out, '%s/console_%s.txt' % (self.r, tag))
        self.lock.release(self.log)

    def work(self):
        """the owner's part: one line, or every command by hand"""
        if not self.a.typed:
            f = self.follow('colony start', END_OK, END_BAD, self.a.limit); f['parts'] = self.cut(f); self.fact('chain', f); self.tell('the one line /colony start', f); return f['ok']
        for n, k, t in PH:
            if k not in self.packs: continue
            f = self.follow('function %s:start' % k, r'\[%s\] Done\.' % t, r'\[%s\] (?:STOPPED|PROBLEM|Not started)|Unknown function' % t, 900); f['parts'] = self.cut(f); self.fact('chain_' + k, f); self.tell('ground of phase %d, typed' % n, f)
            if not f['ok']: return False
        if self.a.colony != NOW['colony_pack.zip']: f = self.follow('colony start', END_OK, END_BAD, 900); f['parts'] = self.cut(f); self.fact('chain_colony', f); self.tell('the buildings, typed', f); return f['ok']
        return True

    def tell(self, name, f):
        h = [x[:170] for _, x in f['lines'] if re.search(HITCH, x)]; self.check(name + ', without a hitch', not h, '%d lines about trouble: %s' % (len(h), h[:5] or 'none'))
        self.check(name, f['ok'], '%s after %.0f s (%d lines); memory %d MB, heap %d MB; last line "%s"%s' % ('done' if f['ok'] else 'NOT DONE (%s)' % f['why'], f['seconds'], len(f['lines']), f['rss_max_mb'], f['heap_max_mb'], (f['lines'] or [[0, 'none']])[-1][1][-170:], '; errors in the log %s' % f['errors'][:3] if f['errors'] else ''))
        for q in f['parts']: self.log('      %-22s %5.1f s, mean tick %s ms, longest %s ms, %s ticks a second (worst five seconds %s), %s seconds under 15 ticks' % (q['part'], q['seconds'], q.get('mean_ms'), q.get('longest_ms'), q.get('tps'), q.get('worst_5s_tps'), q.get('seconds_under_15')))

    def save(self, why=''):
        s = self.srv
        for i in (1, 2): m = s.size(); t = time.time(); s.cmd('lab as %s save-all flush' % PLAYER); l = s.wait(r'Saved the game', 300, m); self.check('save %d%s' % (i, why), bool(l), '"Saved the game" after %.1f s' % (time.time() - t)); time.sleep(6)

    def watch(self):
        """the first minutes of the bigger colony"""
        t = time.time(); rows = []
        while time.time() - t < self.a.watch: time.sleep(30); rows.append(dict(at=round(time.time() - t), **self.head('watch'), rss=self.srv.memory()))
        self.fact('colony_watch', rows); j = rows[-1] if rows else {}; self.check('colony lives', bool(j) and j.get('built') == j.get('buildings') and j.get('bodies') == j.get('people'), '%s' % j)

    # ---------------------------------------------------------------- 3b the same evening again and again, against faults that come only now and then
    def many(self):
        """until the time is over: the start world back, start, the one line at 50 ticks a second (the game's own /tick rate), look for PROBLEM lines, power off. Every time another moment of the day and another seed of chance"""
        s = self.srv; w, start = self.lab + '/world4', self.lab + '/world4_start'; self.lock.take(14400, self.log); os.path.isdir(start) and shutil.rmtree(start); shutil.copytree(w, start, ignore=shutil.ignore_patterns('session.lock')); R = self.facts.setdefault('many', []); i = 0
        try:
            while time.time() < getattr(self, 'until', time.time() + 1e9) - 480 and (i < 1 or time.time() - self.lock.t0 < (self.a.slot - 8) * 60 or self.lock.t0 > time.time()):
                i += 1
                if i > 1: shutil.rmtree(w); shutil.copytree(start, w)
                self.a.time = str((1000 + 2900 * i) % 24000); self.opened(i % 2 == 0); s.cmd('tick rate 50'); f = self.follow('colony start', END_OK, END_BAD, 900, quiet=240, note='(evening %d at 50 ticks a second)' % i); h = [x[:200] for _, x in f['lines'] if re.search(HITCH, x)]; full = any(re.search(r'All \d+ buildings', x) for _, x in f['lines'])
                R.append(dict(nr=i, ok=f['ok'], full=full, seconds=f['seconds'], hitch=h, last=(f['lines'] or [[0, 'none']])[-1][1][:200], errors=f['errors'][:4])); self.fact('many', R); self.log('EVENING %d: %s, all buildings %s, %.0f s, lines about trouble %d %s' % (i, 'done' if f['ok'] else 'NOT DONE (%s)' % f['why'], 'yes' if full else 'NO', f['seconds'], len(h), h[:3])); self.sample(False); s.kill(); time.sleep(3)
                os.path.exists(s.out) and (h or not f['ok'] or not full) and shutil.copy(s.out, '%s/console_many%d.txt' % (self.r, i))
        finally:
            s.alive() and s.kill(); self.lock.release(self.log); shutil.rmtree(start, ignore_errors=True); bad = [q for q in R if not (q['ok'] and q['full']) or q['hitch']]; self.check('the same evening %d times' % len(R), bool(R) and not bad, 'complete without a line about trouble: %d of %d; the others: %s' % (len(R) - len(bad), len(R), [(q['nr'], q['last'][:120], q['hitch'][:2]) for q in bad][:6] or 'none'))

    # ---------------------------------------------------------------- 4 the restart
    def morning(self):
        s = self.srv; self.lock.take(14400, self.log)
        try:
            self.opened(); self.fact('boot2_s', round(s.boot_s)); self.load_problems('2'); time.sleep(10); c = self.colony_list('morning'); f = self.r + '/colony_evening.json'; e = json.load(open(f)) if os.path.exists(f) else []
            k = lambda c: (sorted((b['type'], b['pos'], b['level'], b['built']) for b in c[0]['buildings']), sorted(q['name'] for q in c[0]['citizens']), c[0]['name'], c[0]['owner']) if c else None
            same = bool(c) and bool(e) and k(c)[0] == k(e)[0] and set(k(e)[1]) <= set(k(c)[1]) and k(c)[2:] == k(e)[2:]; self.check('restart, colony still there', same, 'colony "%s" of %s, %d buildings, %d people (%d before the stop)' % (c[0]['name'], c[0]['owner'], len(c[0]['buildings']), len(c[0]['citizens']), len(e[0]['citizens']) if e else 0) if c else 'NO COLONY')
            for g, pat in [('function %s:start' % q, r'Already built') for q in self.packs]: m = s.size(); s.cmd('lab as %s %s' % (PLAYER, g)); l = s.wait(pat, 40, m); time.sleep(1); self.check('typed again, /' + g, bool(l), '%s' % [x[:150] for _, x in self.said(m)][:3])
            f = self.follow('colony start', r'\[Base\] All \d+ buildings|The next part begins with|Make your base safe', END_BAD, 180, quiet=60, note='(typed again after the restart)'); n = [x for _, x in f['lines'] if re.search(r'Building \d+ of|\] Started', x)]; self.check('typed again, /colony start', f['ok'] and not n, 'after %.0f s: "%s"; built a second time: %s' % (f['seconds'], (f['lines'] or [[0, 'no line']])[-1][1][:170], n[:4] or 'nothing'))
            time.sleep(20); self.head('morning2'); s.ask('dress ents -1420 30 4560 -930 200 5140 %s/ents_morning.txt' % self.r, r'DRESS ents|failed', 30); self.ingame(); s.cmd('lab leave ' + FRIEND, 'lab leave ' + PLAYER); time.sleep(2)
        finally: self.close('2')

    def ingame(self, only=''):
        """questions of checks2.py to the living world: files q_* -> a_*; monsters are asked about at midnight"""
        s = self.srv; night = not only and bool(glob.glob(self.r + '/q_spawn*.txt')); was = None
        for q in sorted(glob.glob(self.r + '/q_*.txt'), key=lambda f: 'spawn' in f):
            k = os.path.basename(q)[2:-4]; what = k.split('_')[0]
            if only and what != only: continue
            if what == 'spawn' and was is None: was = re.search(r'time is (\d+)', str(s.ask('time query daytime', r'time is \d+', 10)) or ''); s.ask('time set 18000', r'Set the time', 10); time.sleep(3)
            if what in ('shapes', 'sweep', 'cells', 'spawn'): l = s.ask('dress %s %s %s/a_%s.txt' % (what, q, self.r, k), r'DRESS %s|DRESS .* failed|LAB|Unknown' % what, 400); self.log('in the game: %s' % str(l)[-160:])
        if night and was: s.ask('time set ' + was.group(1), r'Set the time', 10)

    # ---------------------------------------------------------------- 5 game days
    def day(self, step=3000, length=24000):
        """one game day of the living base with the game's own /tick sprint; one lab slot each"""
        s = self.srv; self.lock.take(14400, self.log); D = self.facts.setdefault('days', []); nr = 1 + max([d['slot'] for d in D] or [0]); done = 0
        try:
            self.opened(False); s.cmd('effect give %s minecraft:resistance infinite 4 true' % PLAYER, 'effect give %s minecraft:saturation infinite 0 true' % PLAYER); time.sleep(6); m0 = s.size()
            while True:
                c = self.colony_list('day'); txt = s.text(m0); m0 = s.size()
                if not c: self.check('k0 colony there on day slot %d' % nr, False, 'the game lists no colony'); break
                c = c[0]; q = c['citizens']; dead = [x.strip()[-170:] for x in txt.split('\n') if re.search(r'CHAT to|minecolonies', x) and re.search(r'\bdied\b|was slain|was killed|was shot|starved|drowned|suffocated|blown up|has been killed|passed away|fell from', x)]
                D.append(dict(slot=nr, ticks=done, day=c['day'], time=c['time'] % 24000, people=c['people'], max=c['max'], happy=round(c['happiness'], 2), jobs=sum(z.get('job') is not None for z in q), homes=sum(z.get('home') is not None for z in q), asleep=sum(bool(z.get('asleep')) for z in q), orders=c['orders'], dead=dead, tps=getattr(self, 'tps', None), rss=s.memory(),
                              requests=[(b['type'].split(':')[1], r) for b in c['buildings'] for r in b['requests']], folk={z['name']: [z.get('at'), z.get('saturation'), z.get('ai'), z.get('work_ai'), str(z.get('job') or '')[13:], z.get('health'), z.get('status', '').split('.')[-1], bool(z.get('child')), z.get('work'), z.get('home')] for z in q}, levels={b['pos']: [b['type'].split(':')[1], b['level'], b['built']] for b in c['buildings']})); self.fact('days', D); d = D[-1]; sat = [v[1] for v in d['folk'].values()] or [0]
                self.log('      day %(day)d, time %(time)5d: %(people)d people of %(max)d, happy %(happy).1f, %(jobs)d jobs, %(homes)d homes, %(asleep)d asleep, ' % d + 'orders %d, requests %d, food in the body %.0f to %.0f (mean %.0f), %s MB%s%s' % (len(d['orders']), len(d['requests']), min(sat), max(sat), sum(sat) / len(sat), d['rss'], '' if not d['tps'] else ', %s' % d['tps'], ', DEAD: %s' % dead if dead else ''))
                if done >= length: break
                if time.time() - self.lock.t0 > (self.a.slot - 2.5) * 60: self.log('my lab time is used up after %d of %d ticks' % (done, length)); break
                m = s.size(); s.cmd('tick sprint %d' % step); l = s.wait(r'[Ss]print completed|Unknown or incomplete|not sprinting', 400, m); r = re.search(r'([\d.,]+) ticks per second', str(l)); self.tps = r and r.group(0)
                if not l: self.log('the sprint did not end within 400 s'); break
                done += step
            m = s.size(); s.cmd('lab as %s colony report' % PLAYER); time.sleep(2); [self.log('      sees %s' % b[:200]) for _, b in self.said(m)]; s.ask('dress ents -1420 30 4560 -930 200 5140 %s/ents_day%d.txt' % (self.r, nr), r'DRESS ents|failed', 30); s.cmd('lab leave ' + PLAYER); time.sleep(2)
        finally: self.close('day%d' % nr); self.judge_days()

    def judge_days(self):
        """nobody dies, people eat, nobody is stuck, engineers free"""
        D = self.facts.get('days', [])
        if len(D) < 2: return
        n = sum(max([d['ticks'] for d in D if d['slot'] == k] or [0]) for k in {d['slot'] for d in D}); folk = {}
        for d in D:
            for k, v in d['folk'].items(): folk.setdefault(k, []).append((d['time'], *v))
        gone = [k for k in D[0]['folk'] if k not in D[-1]['folk']]; dead = [x for d in D for x in d['dead']]; self.check('k1 nobody dies or vanishes', not gone and not dead, '%d ticks (%.1f game days): %d people at first, %d at the end; gone: %s; lines about deaths: %s' % (n, n / 24000, D[0]['people'], D[-1]['people'], gone or 'nobody', dead[:4] or 'none'))
        ate = [k for k, v in folk.items() if any(b[2] > a[2] + 1 for a, b in zip(v, v[1:]))]; last_ = {k: v[-1][2] for k, v in folk.items()}; hungry = []
        for k, v in folk.items():
            run = best = 0
            for x in v:
                if 1000 < x[0] < 11500 and x[2] is not None: run = run + 1 if x[2] <= 1 else 0; best = max(best, run)         # by day only: at night everybody sleeps, hungry or not
            if best >= 4: hungry.append('%s for %d looks by day' % (k, best))
        self.check('k2 people eat', not hungry, '%d of %d ate at least once; food in the body at the end %.0f to %.0f points, mean %.0f; without food for half a day or more: %s' % (len(ate), len(folk), min(last_.values()), max(last_.values()), sum(last_.values()) / max(1, len(last_)), hungry or 'nobody'))
        stuck = []
        for k, v in folk.items():
            run = best = 1; w = [x for x in v if 1000 < x[0] < 11500 and x[1]]
            spot = w[-1][1] if w else None
            for a, b in zip(w, w[1:]):
                pa, pb = [[int(i) for i in str(q[1]).split()] for q in (a, b)]; run = run + 1 if max(abs(i - j) for i, j in zip(pa, pb)) <= 1 else 1
                if run > best: best, spot = run, b[1]                                                              # where the longest standing still was, not where the person is at the end
            at = lambda q: [int(i) for i in str(q).split()[-3:]] if q and len(str(q).split()) >= 3 else None; here, work = at(spot), at(v[-1][9])
            if here and work and max(abs(i - j) for i, j in zip(here, work)) <= 14: continue                         # a cook at his counter, a guard on his post: standing still is the work
            if best >= 5: stuck.append('%s (%s) at %s for %d looks in a row' % (k, v[-1][5] or 'no job', spot, best))
        self.check('k3 nobody is stuck', not stuck, 'looked every 3,000 ticks by day; on the same spot five times in a row: %s' % (stuck or 'nobody')); d = D[-1]; self.check('k4 jobs and homes', None, '%d of %d people have a job, %d a home; orders open %d; requests open %d' % (d['jobs'], d['people'], d['homes'], len(d['orders']), len(d['requests'])))


def last(t, w): x = [l.strip() for l in t.split('\n') if w in l]; return x[-1][:200] if x else 'no line with "%s"' % w


if __name__ == '__main__':
    a = P.parse_args(); r = Run(a); r.log('=== rehearsal %s, stages %s' % (a.n, a.stages))
    for q in a.stages.split(','): r.log('--- stage ' + q); getattr(r, q)()
    r.log('=== end of rehearsal %s: %d checks, %d FAIL' % (a.n, len(r.checks), sum(c[1] == 'FAIL' for c in r.checks)))
