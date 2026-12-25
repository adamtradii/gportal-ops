"""laglib.py: measuring on a running TEST server (here or on a farm machine). srv needs: cmd, ask, wait, size, text, alive, pid_()"""
import collections, glob, json, os, re, statistics, time
import sparkread as SR

LAGT = re.compile(r'LAGT (\d+) ([\d. ]+)')
PLAYER = 'Tester'


def pct(v, q):
    v = sorted(v); return v[min(len(v) - 1, int(round(q * (len(v) - 1))))] if v else None


class Lag:
    def __init__(self, srv, pid, say, spark_dir, outdir):
        self.s, self.pid, self.say, self.sd, self.out = srv, pid, say, spark_dir, outdir
        self.rows, self.tid, self.t0 = [], None, time.time()
        os.makedirs(outdir, exist_ok=True)

    # ---- the server thread's own clock (nanoseconds of processor time, waiting time for a processor)
    def thread(self):
        if self.tid is None or not os.path.exists('/proc/%d/task/%s' % (self.pid, self.tid)):
            best = -1                                                            # the helpers of the physics library carry the same name: the busiest one is the real one
            for t in os.listdir('/proc/%d/task' % self.pid):
                try:
                    if open('/proc/%d/task/%s/comm' % (self.pid, t)).read().strip() == 'Server thread':
                        q = int(open('/proc/%d/task/%s/schedstat' % (self.pid, t)).read().split()[0])
                        if q > best: best, self.tid = q, t
                except OSError: pass
        a = open('/proc/%d/task/%s/schedstat' % (self.pid, self.tid)).read().split()
        p = open('/proc/%d/stat' % self.pid).read().rsplit(')', 1)[1].split()
        return int(a[0]) / 1e6, int(a[1]) / 1e6, (int(p[11]) + int(p[12])) * 1000.0 / os.sysconf('SC_CLK_TCK')

    def ticks_since(self, mark):
        """the blocks of 100 tick times written after byte `mark`"""
        return [(int(m.group(1)), [float(x) for x in m.group(2).split()]) for m in LAGT.finditer(self.s.text(mark))]

    # ---- what stands there now
    def vehicles(self):
        """[(x, y, z, mass, speed, turning)] of all loaded vehicles; no names"""
        m = self.s.size(); self.s.cmd('sable info @e'); time.sleep(1.2); t = self.s.text(m)
        t = '\n'.join(l for l in t.split('\n') if 'CHAT to' not in l); num = r'(-?[\d.]+(?:E-?\d+)?)'
        P = re.findall(r'Position: %s %s %s' % (num, num, num), t); M = re.findall(r'Mass: %s' % num, t)
        V = re.findall(r'Linear Velocity: %s %s %s' % (num, num, num), t); A = re.findall(r'Angular Velocity: %s %s %s' % (num, num, num), t)
        n = lambda q: sum(float(x) ** 2 for x in q) ** .5
        return [(round(float(p[0]), 2), round(float(p[1]), 3), round(float(p[2]), 2), float(m_), round(n(v), 5), round(n(a), 5)) for p, m_, v, a in zip(P, M, V, A)]

    def entities(self):
        l = self.s.ask('execute if entity @e', r'Test passed|Test failed', 10); q = re.search(r'count: (\d+)', l or ''); return int(q[1]) if q else 0

    # ---- one measurement
    def measure(self, label, seconds, profile=False, where='', **note):
        """the server is left alone for `seconds`; every tick is counted; at the same time the profiler of the pack can look at the server thread"""
        v0, e0 = self.vehicles(), self.entities()
        if profile:
            old = set(glob.glob(self.sd + '/*.sparkprofile'))
            self.s.ask('spark profiler start --interval 4', r'is now running|already running|rror', 30)
        m = self.s.size(); c0 = self.thread(); t0 = time.time(); n0 = self.tick_no()
        time.sleep(seconds)
        c1 = self.thread(); t1 = time.time(); n1 = self.tick_no()
        prof = None
        if profile:
            k = self.s.size(); self.s.cmd('spark profiler stop --save-to-file'); self.s.wait(r'Data has been written|error occurred|isn.t an active', 60, k); time.sleep(0.5)
            new = sorted(set(glob.glob(self.sd + '/*.sparkprofile')) - old); prof = new[-1] if new else None
        self.s.wait(r'LAGT', 9, self.s.size()) if self.s.alive() else None
        B = self.ticks_since(m); lo, hi = n0, n1; T = []
        for last, a in B:                                                       # block of the ticks last-99 .. last; a[i] belongs to the tick with number % 100 == i
            for i, x in enumerate(a):
                n = last - ((last - i) % 100)
                if lo < n <= hi: T.append(x)
        n = max(1, n1 - n0); r = dict(label=label, where=where, at=round(t0 - self.t0), seconds=round(t1 - t0, 1), ticks=n, tps=round(n / (t1 - t0), 2), counted=len(T))
        if T: r.update(mean=round(statistics.fmean(T), 2), median=round(statistics.median(T), 2), p95=round(pct(T, .95), 2), p5=round(pct(T, .05), 2), max=round(max(T), 1), over50=sum(x > 50 for x in T))
        r.update(thread_ms=round((c1[0] - c0[0]) / n, 2), waited_ms=round((c1[1] - c0[1]) / n, 2), all_threads_ms=round((c1[2] - c0[2]) / n, 2), entities=[e0, self.entities()], vehicles=v0, **note)
        if prof:
            try: r['profile'] = self.read_profile(prof, 1000.0 * (t1 - t0) / n, label)
            except Exception as e: r['profile'] = 'could not be read: %s: %s' % (type(e).__name__, e)
            os.remove(prof)
        self.rows.append(r); json.dump(self.rows, open(self.out + '/lag.json', 'w'), indent=1)
        self.say('MEASURE %-34s %-8s %5d ticks %5.1f/s | mean %6.2f median %6.2f p95 %6.2f max %7.1f ms, over 50: %d | thread %6.2f, waited %5.2f, all threads %6.2f | vehicles %d, entities %s' % (
            label, where, n, r['tps'], r.get('mean', -1), r.get('median', -1), r.get('p95', -1), r.get('max', -1), r.get('over50', -1), r['thread_ms'], r['waited_ms'], r['all_threads_ms'], len(v0), r['entities']))
        return r

    def tick_no(self):
        l = self.s.ask('execute store result score #t lagt run time query gametime', r'The time is|Set score|\[#t\]|gametime', 1) if False else None
        m = self.s.size(); self.s.cmd('lagtick'); l = self.s.wait(r'LAGN (\d+)', 20, m, 0.02); q = re.search(r'LAGN (\d+)', l or '')
        if not q: raise RuntimeError('no tick number')
        return int(q[1])

    # ---- the profile: sums only, then the file is deleted
    def read_profile(self, path, per_tick, label):
        T = SR.load(path); r = T.get('Server thread') or max(T.values(), key=lambda q: q.time)
        k = per_tick / r.time if r.time else 0                                   # the profiler counts clock time, waiting too: all samples together = the clock time of one tick (50 ms at 20 ticks a second)
        G = {}
        for name, end in (('physics whole (SubLevelPhysicsSystem.tick)', 'SubLevelPhysicsSystem.tick'), ('  native step (Rapier3D.step)', 'Rapier3D.step'), ('  native tick (Rapier3D.tick)', 'Rapier3D.tick'), ('  chunk tickets', 'PhysicsChunkTicketManager.update'),
                          ('  forces of the parts (ServerSubLevel.prePhysicsTick)', 'ServerSubLevel.prePhysicsTick'), ('  mass', 'ServerSubLevel.updateMergedMassData'), ('  poses', 'SubLevelPhysicsSystem.updateAllPoses'), ('  collision effects', 'RapierPhysicsPipeline.processCollisionEffects'),
                          ('vehicle bookkeeping (ServerSubLevel.tick)', 'ServerSubLevel.tick'), ('vehicle tracking for players', 'SubLevelTrackingSystem.tick'),
                          ('all block entities (Level.tickBlockEntities)', 'Level.tickBlockEntities'), ('all entities', 'ServerLevel.tickNonPassenger'), ('chunks and spawning', 'ServerChunkCache.tick'), ('one tick (MinecraftServer.tickServer)', 'MinecraftServer.tickServer'), ('  sable part before the level', 'SubLevelContainer.tick')):
            G[name] = round(SR.find(r, end) * k, 3)
        be = SR.first(r, lambda n: n.split('.')[-2] if n.endswith('.tick') and re.search(r'BlockEntity$|BlockEntity\$', n.rsplit('.', 1)[0]) and not re.search(r'LevelChunk|Level\$', n) else None)
        en = SR.first(r, lambda n: n.split('.')[-2] if n.endswith('.tick') and ('.entity.' in n or 'Entity' in n) and 'BlockEntity' not in n and not re.search(r'EntityTick|Level|Manager', n.split('.')[-2]) else None)
        sf = SR.self_times(r); tr = SR.tree(r, k, 0.12)
        lines = ['# %s: ms per tick on the server thread (clock time, waiting too; one tick = %.2f ms)' % (label, per_tick)]
        lines += ['%8.3f  %s' % (v, n) for n, v in G.items()]
        lines += ['', '## block entities by kind'] + ['%8.3f  %s' % (v * k, n) for n, v in be.most_common(30) if v * k > .004]
        lines += ['', '## creatures and things by kind'] + ['%8.3f  %s' % (v * k, n) for n, v in en.most_common(30) if v * k > .004]
        lines += ['', '## methods themselves'] + ['%8.3f  %s' % (v * k, n) for n, v in sf.most_common(45) if v * k > .02]
        lines += ['', '## calls'] + tr
        f = '%s/profile-%02d-%s.txt' % (self.out, len(self.rows), re.sub(r'\W+', '_', label)[:40]); open(f, 'w').write('\n'.join(lines) + '\n')
        return dict(G, file=os.path.basename(f))

    # ---- moves
    def go(self, x, y, z, settle):
        self.s.cmd('execute in minecraft:overworld run tp %s %s %s %s' % (PLAYER, x, y, z)); time.sleep(settle)

    def remove(self, at, r=6):
        """takes away the vehicle whose middle lies within r blocks of this place"""
        x, y, z = at; m = self.s.size()
        self.s.cmd('execute positioned %s %s %s run sable remove @n[distance=..%s]' % (x, y, z, r)); l = self.s.wait(r'Removed|No sub-levels|rror|Unknown|Incorrect', 15, m)
        self.say('remove the vehicle at %s: %s' % (at, (l or 'no answer').strip()[-120:])); return bool(l and 'Removed' in l)
