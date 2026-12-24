#!/usr/bin/env python3
"""watch.py: the farm's own look-out; one line for everything the LAB FARM team should act on (every 45 s)"""
import glob, json, os, shutil, subprocess, sys, time
H = '/tmp/claude-0/s/964308353904/scratchpad/base/phases/labfarm'
seen, size = set(), {}; LOUD = '--all' in sys.argv          # without --all only what the LAB FARM team has to act on
def out(*a): print(time.strftime('%H:%M:%S', time.gmtime()), *a, flush=True)
def grown(f):
    p = H + '/' + f; n = os.path.getsize(p) if os.path.exists(p) else 0; o = size.get(f, n); size[f] = n
    return open(p).read()[o:] if n > o else ''
for f in ('trouble.md', 'slots/waiting.tsv'): grown(f)
for d in glob.glob(H + '/results/*/farm.json'): seen.add((os.path.dirname(d) + '/', os.path.getmtime(d)))
low = main = 0; told = ''
while True:
    for f in ('trouble.md', 'slots/waiting.tsv'):
        t = grown(f)
        if t.strip() and 'LAB FARM:' not in t[:60]: out('%s: %s' % (f, t.strip()[:700].replace('\n', ' / ')))
    for d in glob.glob(H + '/results/*/'):
        try:
            k = (d, os.path.getmtime(d + 'farm.json'))
            if k in seen: continue
            seen.add(k); n = os.path.basename(d.rstrip('/')); j = json.load(open(d + 'farm.json'))
            if not os.path.exists(d + 'result.json'): out('%s: NO RESULT, conclusion %s, steps %s' % (n, j['conclusion'], {a: b for a, b in j['steps'].items() if b not in ('success', 'skipped')})); continue
            r = json.load(open(d + 'result.json')); bad = [c for c in r['checks'] if c[1] == 'FAIL' and (c[0] in ('the server', 'the test program', 'the end of the test program', 'time', 'the end', 'the land', 'the copy of the land is whole') or 'clean stop' in c[0])]
            if bad: out('%s: %s' % (n, ' / '.join('%s: %s' % (c[0], c[2][:260].replace('\n', ' ')) for c in bad)))
            elif LOUD: out('%s: %s, %s min, %d FAIL' % (n, r['verdict'], r['minutes'], sum(c[1] == 'FAIL' for c in r['checks'])))
        except (OSError, ValueError, KeyError) as e: pass
    if time.time() - main > 300:
        main = time.time()
        try:
            subprocess.run(['git', 'fetch', '-q', 'origin', 'main'], cwd='/home/user/wt-labfarm', timeout=100, capture_output=True)
            c = subprocess.run(['git', 'diff', '--stat', 'HEAD...origin/main', '--', 'pack', 'scripts'], cwd='/home/user/wt-labfarm', timeout=60, capture_output=True, text=True).stdout.strip()
            if c and c != told: told = c; out('NEW ON MAIN (farm.sh --merge-main): ' + c.split('\n')[-1])
        except subprocess.SubprocessError: pass
    free = shutil.disk_usage(H).free / 1e9
    if free < 1.0 and time.time() - low > 900: low = time.time(); out('DISK: only %.1f GB free' % free)
    time.sleep(45)
