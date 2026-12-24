"""farmdrive.py: the release tester's evening on a lab farm machine. A driver for lab/farm/run_job.py, as a line of the job:
     run rel/farmdrive.py evening,morning,day [options of rehearse2.py]        or    run rel/farmdrive.py wrong | stops | kills | cuts | disk [--at 2,3]
The farm has made the server folder (world, our packs, script, building pack) and started it once: that start shows that every file loads. Then this driver stops it and plays the evening with its own server object, the
same programs as here on our own machine. Everything it writes lies in result/rel (texts with addresses hidden), the land after a stage in result/snap-<stage>."""
import glob, json, os, shutil, sys, threading, time
farm, args = globals()['farm'], list(globals()['args'])
import server as FS                                                                                     # the farm's own module: mask, say, tool, utc
HERE = os.path.dirname(os.path.abspath(__file__)); FILES = os.path.dirname(HERE); R = '/tmp/claude-0/s/964308353904/scratchpad/base/phases/release'; OUT = farm.r + '/rel'
os.makedirs(R + '/runs', exist_ok=True); os.makedirs(OUT, exist_ok=True)
for f in os.listdir(HERE): shutil.copy(HERE + '/' + f, OUT if f.startswith('q_') else R) if os.path.isfile(HERE + '/' + f) else None
os.path.lexists(R + '/runs/farm') or os.symlink(OUT, R + '/runs/farm')
for k in [k for k in os.environ if k.endswith('_TOKEN')]: del os.environ[k]                             # nothing after this point needs one
java = FS.tool('java'); os.environ.update(REL_LAB=farm.d, DRESS_JAVA=java, PATH=os.path.dirname(java) + ':' + os.environ['PATH']); sys.path.insert(0, R)
import rehearse2 as RH                                                                                  # noqa: E402
what = args.pop(0); mistakes = what in ('wrong', 'stops', 'kills', 'disk', 'cuts'); argv = ['farm'] + ([what] if mistakes else ['--stages', what]) + ['--nolock']
for _, k, _ in RH.PH: argv += ['--' + k, '%s/%s_pack.zip' % (FILES, k)] if os.path.exists('%s/%s_pack.zip' % (FILES, k)) else []
for k, f in (('colony', 'colony_pack.zip'), ('script', 'colony_base.js')): argv += ['--' + k, FILES + '/' + f] if os.path.exists(FILES + '/' + f) else []
if mistakes: import mistakes2 as M2; Base = M2.M                                                        # noqa: E702
else: Base = RH.Run


class Farm(Base):
    known = True                                                                                        # the farm's own first start has taken the new packs in

    def log(self, t): t = FS.mask(str(t)); FS.say(t); self.logf.write('%s %s\n' % (FS.utc(), t)); self.logf.flush()

    def join(self, who=RH.PLAYER, mode='survival'):
        l = super().join(who, mode)
        if who == RH.PLAYER and not getattr(self, 'tagged', False): self.tagged = True; self.srv.cmd('tag %s add colony_owner' % who)      # on the real server he has it since the first evening; the farm's start world holds no player files
        return l

    def keep(self, stage):
        """the land as it is after this stage, vehicles and records too (nothing about players)"""
        o = '%s/snap-%s' % (farm.r, stage); farm.changed_land(o)
        for q in ('sublevels', 'data'): os.path.isdir(farm.w + '/' + q) and shutil.copytree(farm.w + '/' + q, o + '/' + q, dirs_exist_ok=True)
        os.path.exists(farm.w + '/level.dat') and shutil.copy(farm.w + '/level.dat', o)

    def shut(self, tag): self.close(tag); self.keep(self.a.what)


farm.srv.stop(); farm.keep_console(); a = RH.P.parse_args(argv + args); r = Farm(a); r.fact('world', 'farm base %s' % farm.spec['base'].get('name')); r.fact('machine', dict(cpus=os.cpu_count(), model=next((l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')), '')))
r.fact('parts', {k: dict(file=os.path.basename(f), sha256=RH.K.sha(f)) for k, f in [*r.packs.items(), ('colony', a.colony), ('script', a.script)] if os.path.exists(f)}); r.lock.t0 = time.time() + 1e6; r.until = farm.end          # no lab time to share here
guard = threading.Timer(max(5, farm.end - time.time() + 150), r.srv.kill); guard.daemon = True; guard.start()
try:
    for q in ([what] if mistakes else what.split(',')):
        if time.time() > farm.end - 120: r.check('time for ' + q, False, 'the time of this job is over'); break
        r.log('--- stage ' + q); getattr(r, q)(); mistakes or q != 'evening' or r.keep(q)
finally:
    guard.cancel()
    if r.srv.alive(): r.srv.stop()
    for n, w, t in r.checks: farm.check(n, {'PASS': True, 'FAIL': False}.get(w), t)
    for f in glob.glob(OUT + '/**', recursive=True):
        if os.path.isfile(f) and f.endswith(('.txt', '.json', '.log')):
            t = open(f, errors='replace').read(); m = FS.mask(t); m != t and open(f, 'w').write(m)
