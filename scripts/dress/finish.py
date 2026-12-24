#!/usr/bin/env python3
"""finish.py <n> [same options as rehearse.py]: ends a running evening early but properly (the lab may be held 15 minutes at most): takes over from the driver of rehearsal <n>, does the last steps
(boxes, forced chunks, vehicles, things, save twice, colony, shapes), stops the server cleanly, gives the lock back."""
import os, re, shutil, signal, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rehearse as R
a = R.P.parse_args(); me = os.getpid()
for p in subprocess.run(['pgrep', '-f', r'python3 rehearse.py %s ' % a.n], capture_output=True, text=True).stdout.split():
    if int(p) != me: os.kill(int(p), signal.SIGKILL)                 # my own driver only
r = R.Run(a); s = r.srv; r.lock.mine = True; r.lock.t0 = os.path.getmtime(R.Lock.__init__.__globals__['LOCK'] + '/owner'); r.log('--- finish.py takes over: the evening is ended early because of the 15 minutes')
try:
    c = r.colony_list('watch')
    if c:
        b, z = c[0]['buildings'], c[0]['citizens']; j = dict(buildings=sum(q['built'] for q in b), people=len(z), jobs=sum(q.get('job') is not None for q in z), homes=sum(q.get('home') is not None for q in z)); r.fact('colony_watch', [j]); r.check('colony lives', j['buildings'] == 13 and j['people'] >= 14 and j['jobs'] >= 5, 'short look: %s' % j)
        m = s.size(); s.cmd('lab as %s colony report' % R.PLAYER); time.sleep(2); [r.log('      sees %s  %s' % (x, y[:200])) for x, y, _ in r.chat(m)]; r.dumps()
    m = s.size(); s.ask('forceload query', r'orce loaded', 20); q = [x for x in s.lines(m) if 'orce load' in x]; r.check('no chunk stays forced', any('No force loaded' in x for x in q), (q or ['no answer'])[-1][-160:])
    m = s.size(); s.ask('sable info @e', r'sub-?levels?|Found|Unknown', 15); r.fact('sable_after', [x[-200:] for x in s.lines(m) if re.search('sub.?level', x, re.I)][-6:]); s.ask('dress ents -1320 30 4560 -950 130 5130 %s/ents_after.txt' % r.r, r'DRESS ents|failed', 30)
    r.save(); r.colony_list('evening'); r.ingame(); s.cmd('lab leave ' + R.PLAYER); time.sleep(2)
finally:
    if s.alive(): x = s.stop(); r.check('clean stop', x[1] is True, 'after %d s' % x[0])
    shutil.copy(s.out, r.r + '/console1.txt'); r.lock.release(r.log); r.log('=== end of rehearsal %s (early finish): %d checks, %d FAIL' % (a.n, len(r.checks), sum(c[1] == 'FAIL' for c in r.checks)))
