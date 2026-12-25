#!/usr/bin/env python3
"""farm.py (called by farm.sh): sends one test to a GitHub machine, waits, brings the result to results/<name>/.

  farm.sh <name> [options] <file ...> -- <command> ["<command>" ...]          one test
  farm.sh --new-real <artifact number> [<artifact number> ...] [--colony <start world or test>]     for the lead: a newer copy of the real land ("Copy world regions") becomes the start world `real` (4 minutes).
                           The colony and the records of the packs come from phase1; as soon as more than phase 1 stands on the real land: --colony full
  farm.sh --keep <test> <name>     the finished world of a test becomes a start world with a name          farm.sh --renew <name>     a start world lives 3 days: a short job makes the next copy
  farm.sh --merge-main     what is new on main (building pack, kit) also counts in the farm
  farm.sh --collect        after a restart of this machine: waits for all tests that still run at GitHub and brings their results
  farm.sh --cancel <name> [<name> ...]     stops tests of your own that are not wanted any more
  farm.sh --fetch <name> [--world]        bring a result again (3 days long)        farm.sh --list        what runs, what is finished, which worlds one can start from

files     *.zip = data pack, *.js = KubeJS server script, everything else lies beside the job for your own checks and drivers
options   --base phase1 | real | full | before | <name of an earlier test>     the world it starts from (default phase1)
          --stand x,y,z     where the test player stands (default: the iron pad, -1180.5,69,4862.5)
          --check "<shell line>"   runs after the clean stop; $WORLD finished world, $BEFORE start world, $OUT result folder; exit code 0 = PASS (several allowed)
          --style <folder>  another version of the building pack (default: the one on main)      --file <file or folder>  one more file for the job (several allowed)
          --minutes 40      time for the test itself (at most 65)      --heap 7g      --no-world  do not keep the finished world on GitHub      --world  bring the whole finished world here too
          --no-wait         only send it; fetch it later with --fetch"""
import argparse
import calendar
import fcntl
import glob
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

S = '/tmp/claude-0/s/964308353904/scratchpad'
H = S + '/base/phases/labfarm'
WT = '/home/user/wt-labfarm'
R = 'repos/adamtradii/gportal-ops'
BRANCH = 'lab-farm'
SLOTS = 12
LAB_NAMES = {'Tester', 'Friend', 'Guest', 'Sleeper'}
TRAILER = '\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01CJBofUz3xke5oEGCS6rsLk\n'
BASES = H + '/bases.json'               # name -> {"world": artifact id, "land": artifact id, "until": utc, ...}


def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), *a, flush=True)


def gh(path, out=None, tries=5):
    """one read of the GitHub API; json, or a file"""
    for i in range(tries):
        if out:
            with open(out, 'wb') as f:
                p = subprocess.run(['gh', 'api', path], stdout=f, stderr=subprocess.PIPE)
            if p.returncode == 0:
                return out
            err = p.stderr
        else:
            p = subprocess.run(['gh', 'api', path], capture_output=True)
            err = p.stderr + p.stdout[-200:]
            if p.returncode == 0:
                try:
                    return json.loads(p.stdout)
                except ValueError:
                    err = b'no json'
        if b'HTTP 404' in err or b'HTTP 410' in err:
            raise SystemExit('GitHub: %s: %s' % (path, err.decode('utf-8', 'replace')[-200:].strip()))
        time.sleep(4 * (i + 1))
    raise SystemExit('GitHub does not answer: %s: %s' % (path, err.decode('utf-8', 'replace')[-300:].strip()))


def git(*a, check=True, limit=120):
    p = subprocess.run(['git', *a], cwd=WT, capture_output=True, text=True, timeout=limit)
    if check and p.returncode:
        raise RuntimeError('git %s: %s' % (' '.join(a)[:80], (p.stderr or p.stdout)[-400:]))
    return p


# ---------------------------------------------------------------- what may be public
def private_words():
    """player names and their numbers in the usercache/ops files of all copies here (never written anywhere)"""
    names = set()
    for d in ('*/', '*/*/', '*/*/*/'):
        for n in ('usercache.json', 'ops.json', 'whitelist.json', 'usernamecache.json', 'banned-players.json'):
            for f in glob.glob(S + '/' + d + n):
                try:
                    j = json.load(open(f))
                except (OSError, ValueError):
                    continue
                for k, v in (j.items() if isinstance(j, dict) else [(q.get('uuid'), q.get('name')) for q in j if isinstance(q, dict)]):
                    if v and v not in LAB_NAMES:
                        names |= {v, k}
    return {n for n in names if n}


ADDRESS = re.compile(rb'(?<![0-9.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9.])')
LAB_HOME = {b'127.0.0.1', b'0.0.0.0'}


def look(name, data, words, bad, depth=0):
    """everything that goes out is read before: no names, no addresses, no program files or game files of others, no world files"""
    low = name.lower()
    if low.endswith(('.jar', '.class', '.mca', '.dat', '.dat_old')) and not re.search(r'lab/mods/(colonylab|dresslab)\.jar', name):
        bad.append('%s: this kind of file may not go into the public repository' % name)
    for w in words:
        if w.lower().encode() in data.lower():
            bad.append('%s: holds a player name or number' % name)
    if not low.endswith(('.npz', '.npy', '.png', '.blueprint', '.nbt')):
        a = {q for q in ADDRESS.findall(data)} - LAB_HOME
        if a and not low.endswith('.jar') and 'lab/mods/' not in low:        # the manifest of our two test mods names the Java version
            bad.append('%s: holds something like a network address: %s' % (name, sorted(a)[:3]))
    if re.search(rb'(?i)(rcon\.password=.|gh[pousr]_[A-Za-z0-9]{20}|discord(app)?\.com/api/webhooks|BEGIN [A-Z ]*PRIVATE KEY)', data):
        bad.append('%s: holds something like a password or a token' % name)
    if data[:2] == b'\x1f\x8b':
        import gzip
        try:
            look(name + '!', gzip.decompress(data), words, bad, depth + 1)
        except (OSError, EOFError):
            pass
    if low.endswith(('.zip', '.npz', '.jar')) and depth < 3:
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
            for i in z.infolist():
                look(name + '!' + i.filename, z.read(i), words, bad, depth + 1)
        except zipfile.BadZipFile:
            bad.append('%s: not a readable zip' % name)


def look_all(paths):
    words, bad = private_words(), []
    if not words:
        raise SystemExit('the list of names to look for is empty: nothing is sent')
    for p in paths:
        if os.path.isfile(p):
            look(os.path.relpath(p, WT), open(p, 'rb').read(), words, bad)
    return bad


def lint(path):
    """faults of a data pack that this farm has already paid for with a test; seen in a second, before anything is sent"""
    bad = []
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        return ['%s is no readable zip' % path]
    for i in z.namelist():
        if i.endswith('.json') and '/tags/' in i:
            t = z.read(i).decode('utf-8', 'replace')
            d = sorted(set(re.findall(r'"(diagonal[a-z]*:[^"]+)"', t)))
            if d:
                bad.append('%s names %s: with a block of the Diagonal mods in any block tag THE SERVER DOES NOT START AT ALL ("Target block tags ... not empty", colony-real-3)' % (i, ', '.join(d[:3])))
            try:
                json.loads(t)
            except ValueError as e:
                bad.append('%s is no valid json: %s' % (i, e))
        elif i.endswith('.mcfunction'):
            for n, l in enumerate(z.read(i).decode('utf-8', 'replace').split('\n'), 1):
                for a, b in re.findall(r'(?:matches |\bdistance=|=)(-?\d+(?:\.\d+)?)\.\.(-?\d+(?:\.\d+)?)(?![\d.])', l):
                    if float(a) > float(b):
                        bad.append('%s line %d: the range %s..%s goes backwards: the game does not load this function' % (i, n, a, b))
    return bad


# ---------------------------------------------------------------- the world to start from
def bases(): return json.load(open(BASES)) if os.path.exists(BASES) else {}


def base(name):
    b = bases()
    if name in b:
        return dict(b[name], name=name, **({'local': os.path.realpath(b[name]['local'])} if b[name].get('local') else {}))   # the version of today, also when a newer one comes while the test runs
    if name == 'empty':
        return {'name': 'empty'}
    j = os.path.join(H, 'results', name, 'farm.json')
    if os.path.exists(j):
        w = json.load(open(j)).get('world_artifact')
        if w:
            return {'name': name, 'world': w}
    raise SystemExit('no such world: %s. There are: %s' % (name, ', '.join(sorted(b)) or 'none yet'))


# ---------------------------------------------------------------- send
class Held:
    """a lock file that several programs of this machine share"""
    def __init__(self, path): self.path = path

    def __enter__(self):
        self.f = open(self.path, 'a')
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a): self.f.close()


def places():
    """how many tests may run at the same time: 12 (lead, 24 Dec 22:31 UTC); 8 as soon as a job had to wait for a machine, so that the lead's own workflows never wait behind ours"""
    try:
        return max(1, min(SLOTS, int(open(H + '/slots/limit').read())))
    except (OSError, ValueError):
        return SLOTS


def slot(name):
    """one of the places; waits for a free one, first come first served, but a rehearsal of the release tester (rel-...) goes before single tests. The open file is the place."""
    os.makedirs(H + '/queue', exist_ok=True)
    me = '%s/queue/%d_%015d_%d' % (H, 0 if name.startswith(('rel-', 'base-real')) else 2 if name.startswith('lab-') else 1, time.time() * 1000, os.getpid())
    open(me, 'w').write(name)
    told = 0
    try:
        while True:
            line = []
            for q in sorted(glob.glob(H + '/queue/*_*_*')):
                if os.path.exists('/proc/' + q.rsplit('_', 1)[1]):
                    line.append(q)
                else:
                    try:
                        os.remove(q)
                    except OSError:
                        pass
            if not line or line[0] == me:
                for i in range(1, places() + 1):
                    f = open('%s/slots/%d' % (H, i), 'a')
                    try:
                        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        return f
                    except OSError:
                        f.close()
            if time.time() - told > 120:
                told = time.time()
                say('all %d places are taken, %s is number %d in the line' % (places(), name, line.index(me) + 1 if me in line else 1))
            time.sleep(4)
    finally:
        try:
            os.remove(me)
        except OSError:
            pass


def waited(name, seconds):
    """a job had to wait for a machine: when that was not because of our own number, we make room for the lead's workflows"""
    with open(H + '/slots/waiting.tsv', 'a') as f:
        n = len(gh('%s/actions/runs?branch=%s&status=in_progress&per_page=30' % (R, BRANCH))['workflow_runs'])
        f.write('%s\t%s\t%d s\t%d running\n' % (time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), name, seconds, n))
    if n < SLOTS and places() > 8:
        open(H + '/slots/limit', 'w').write('8')
        with open(H + '/trouble.md', 'a') as f:
            f.write('- %s UTC farm.py: %s waited %d s for a machine while only %d of our jobs ran: back to 8 places (slots/limit). LAB FARM has to tell the lead.\n' % (time.strftime('%d %b %H:%M', time.gmtime()), name, seconds, n))


def send(spec, files, style):
    """one commit = one test: lab/job/ holds exactly this job. Returns the commit."""
    with Held(H + '/git.lock'):
        for f in ('index.lock',):
            p = git('rev-parse', '--git-path', f).stdout.strip()
            if os.path.exists(os.path.join(WT, p)):
                time.sleep(15)
        if git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip() != BRANCH:
            raise SystemExit('%s is not on the branch %s: nothing was sent' % (WT, BRANCH))
        job = WT + '/lab/job'
        shutil.rmtree(job, ignore_errors=True)
        os.makedirs(job + '/files')
        names = []
        for f in files:
            n = os.path.basename(f.rstrip('/'))
            if n in names:
                raise SystemExit('two files with the name ' + n)
            (shutil.copytree if os.path.isdir(f) else shutil.copy)(f, job + '/files/' + n)
            names.append(n)
        if style:
            shutil.copytree(style, job + '/files/style')
        spec['files'] = [n for n in names if os.path.isfile(job + '/files/' + n)]
        spec['sent'] = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())
        json.dump(spec, open(job + '/job.json', 'w'), indent=1)
        size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(job) for f in fs)
        if size > 60e6:
            raise SystemExit('%.0f MB for one job is too much (at most 60)' % (size / 1e6))
        git('add', '-A', 'lab/job')
        changed = [WT + '/' + p for p in git('diff', '--cached', '--name-only', '--diff-filter=d').stdout.split('\n') if p]
        bad = look_all(changed)
        if bad:
            git('reset', '-q', check=False)
            raise SystemExit('NOT SENT, the repository is public:\n  ' + '\n  '.join(bad[:20]))
        git('commit', '-q', '-m', 'farm: %s' % spec['name'] + TRAILER)
        c = git('rev-parse', 'HEAD').stdout.strip()
        for i in range(5):
            p = git('push', 'origin', '%s:refs/heads/%s' % (BRANCH, BRANCH), check=False, limit=300)
            if p.returncode == 0:
                break
            say('push, try %d: %s' % (i + 1, p.stderr[-300:].strip()))
            time.sleep(5 * (i + 1))
        else:
            raise SystemExit('the push did not work')
    return c


def follow(commit, name, minutes):
    """waits for the run of this commit; returns it"""
    t, run, told, late = time.time(), None, '', False
    while time.time() - t < 60 * (minutes + 45):
        if not run:
            l = [q for q in gh('%s/actions/runs?head_sha=%s&per_page=10' % (R, commit))['workflow_runs'] if q['name'] == 'Lab farm' or q['path'].endswith('lab-farm.yml')]
            run = l[0] if l else None
            if run:
                say('runs: %s' % run['html_url'])
        else:
            run = gh('%s/actions/runs/%d' % (R, run['id']))
        st = run and '%s %s' % (run['status'], run['conclusion'] or '')
        if run and run['status'] in ('queued', 'waiting', 'pending', 'requested') and time.time() - t > 130 and not late:
            late = True
            waited(name, time.time() - t)
        if st and st != told:
            told = st
            say('%s: %s' % (name, st))
        if run and run['status'] == 'completed':
            return run
        if not run and time.time() - t > 300:
            raise SystemExit('GitHub did not start a run for commit %s' % commit)
        time.sleep(8 if not run else 20)
    raise SystemExit('the run did not end in time: %s' % (run or {}).get('html_url'))


def bring(name, run_id, world=False):
    """result of a run -> results/<name>/ (a result of the same name that was there is replaced)"""
    arts = {a['name']: a for a in gh('%s/actions/runs/%d/artifacts?per_page=50' % (R, run_id))['artifacts'] if not a['expired']}
    new, dst = '%s/results/.%s.new' % (H, name), '%s/results/%s' % (H, name)
    shutil.rmtree(new, ignore_errors=True)
    os.makedirs(new)
    j = gh('%s/actions/runs/%d/jobs' % (R, run_id))['jobs'][0]
    info = {'name': name, 'run': run_id, 'url': 'https://github.com/adamtradii/gportal-ops/actions/runs/%d' % run_id, 'conclusion': j['conclusion'],
            'result_artifact': arts.get('result-' + name, {}).get('id'), 'world_artifact': arts.get('world-' + name, {}).get('id'), 'until': arts.get('world-' + name, {}).get('expires_at'),
            'steps': {s['name']: s['conclusion'] for s in j['steps']}, 'started': j['started_at'], 'completed': j['completed_at']}
    if info['result_artifact']:
        z = gh('%s/actions/artifacts/%d/zip' % (R, info['result_artifact']), new + '/result.zip')
        zipfile.ZipFile(z).extractall(new)
        os.remove(z)
    else:
        say('there is no result; the log of the run follows')
        gh('%s/actions/jobs/%d/logs' % (R, j['id']), new + '/log.txt')
        print('\n'.join(re.sub(r'^\S+Z ', '', l) for l in open(new + '/log.txt', errors='replace').read().split('\n')[-60:]))
    if world and info['world_artifact']:
        if shutil.disk_usage(H).free < 700e6:
            say('less than 700 MB of disk are free: the whole world stays on GitHub')
        else:
            z = gh('%s/actions/artifacts/%d/zip' % (R, info['world_artifact']), new + '/world.zip')
            zipfile.ZipFile(z).extractall(new + '/fullworld')
            os.remove(z)
    info['verdict'] = json.load(open(new + '/result.json'))['verdict'] if os.path.exists(new + '/result.json') else 'NO RESULT'
    if os.path.exists(new + '/result.json') and os.path.isdir(new + '/world'):
        info['base'] = json.load(open(new + '/result.json'))['base']
        info['linked'] = complete(new, info['base'])
    json.dump(info, open(new + '/farm.json', 'w'), indent=1)
    shutil.rmtree(dst, ignore_errors=True)
    os.replace(new, dst)
    book(name, info, dst)
    return info, dst


def book(name, info, dst):
    """one line for every test in all-tests.tsv: when, name, verdict, minutes, start world, files, what failed"""
    try:
        r = json.load(open(dst + '/result.json')) if os.path.exists(dst + '/result.json') else {}
        line = [str(info.get('completed'))[5:16].replace('T', ' '), name, r.get('verdict', 'NO RESULT'), '%s min' % r.get('minutes', '?'), (r.get('base') or {}).get('name', '?'),
                ' '.join('%s:%s' % (k.replace('_pack.zip', ''), v[:8]) for k, v in r.get('files', {}).items() if k.endswith(('.zip', '.js'))) or '-',
                ' | '.join(c[0][:70] for c in r.get('checks', []) if c[1] == 'FAIL')[:400] or '-', info['url']]
        with open(H + '/all-tests.tsv', 'a+') as f:                       # brought twice (--fetch, --collect): one line all the same
            f.seek(0)
            if info['url'] not in f.read():
                f.write('\t'.join(line) + '\n')
    except (OSError, ValueError, KeyError) as e:
        say('all-tests.tsv: %s' % e)


def complete(dst, spec_base):
    """the job sends only the land files that changed; the others are the start world's: they are linked in, so that a checker finds a whole region folder"""
    src = spec_base.get('local') or (bases().get(spec_base.get('name'), {}) or {}).get('local') or '%s/results/%s/world' % (H, spec_base.get('name'))
    n = 0
    for q in ('region', 'entities'):
        for p in glob.glob('%s/%s/*.mca' % (src, q)):
            t = '%s/world/%s/%s' % (dst, q, os.path.basename(p))
            if os.path.isdir(os.path.dirname(t)) and not os.path.exists(t):
                os.link(os.path.realpath(p), t)
                n += 1
    return n


def tidy(keep=10, hours=8):
    """the land files of older results go: more than 10 newer ones, or 8 hours old (they can be brought again for 3 days with --fetch)"""
    def age(d):
        for p in (d + 'farm.json', d):
            try:
                return time.time() - os.path.getmtime(p)
            except OSError:
                pass
        return 0
    if shutil.disk_usage(H).free < 1.3e9:
        keep = 5
    used = {os.path.realpath(p) for p in glob.glob(H + '/base/*') if os.path.islink(p)}
    for d in glob.glob(H + '/base/*-[0-9]*'):                             # older versions of a start world
        if not os.path.islink(d) and os.path.realpath(d) not in used and time.time() - os.path.getmtime(d) > hours * 3600:
            shutil.rmtree(d, ignore_errors=True)
    for i, d in enumerate(sorted(glob.glob(H + '/results/*/'), key=age)):
        if i >= keep and age(d) > 1800 or age(d) > hours * 3600:
            for q in ['world', 'fullworld'] + [os.path.basename(p) for p in glob.glob(d + 'snap-*')]:
                if os.path.isdir(d + q):
                    shutil.rmtree(d + q, ignore_errors=True)               # another test may be clearing up at the same moment


def tell(dst):
    p = dst + '/report.md'
    if os.path.exists(p):
        t = open(p).read()
        print('\n'.join(l[:420] for l in t.split('\n###')[0].split('\n')))
    print('files: %s: %s' % (dst, ', '.join(sorted(os.listdir(dst)))))


def collect(hours=4):
    """after a restart of this machine: the tests go on at GitHub, but the programs that waited for them are gone. This one waits for all of them, holds their places and brings every result as usual."""
    mine = {}
    def followed():
        out = set()
        for p in os.listdir('/proc'):
            if p.isdigit() and int(p) != os.getpid():
                try:
                    c = open('/proc/%s/cmdline' % p).read().split('\0')
                except OSError:
                    continue
                if len(c) > 3 and c[2].endswith('labfarm/farm.py') or len(c) > 2 and c[1].endswith('labfarm/farm.py'):
                    out |= set(c)
        return out
    while True:
        runs = [r for r in gh('%s/actions/runs?branch=%s&per_page=100' % (R, BRANCH))['workflow_runs'] if r['display_title'].startswith('farm: ')
                and time.time() - calendar.timegm(time.strptime(r['run_started_at'], '%Y-%m-%dT%H:%M:%SZ')) < hours * 3600]
        alive, latest, wait = followed(), {}, 0
        for r in runs:
            latest.setdefault(r['display_title'][6:], r)                  # the newest run of a name counts
        for n, r in latest.items():
            j = '%s/results/%s/farm.json' % (H, n)
            have = json.load(open(j)).get('run') if os.path.exists(j) else None
            if have == r['id'] or n in alive:
                if n in mine:
                    mine.pop(n).close()
                continue
            if r['status'] != 'completed':
                wait += 1
                if n not in mine:                                         # its place stays taken, so that never more than 12 run
                    for i in range(1, places() + 1):
                        f = open('%s/slots/%d' % (H, i), 'a')
                        try:
                            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                            mine[n] = f
                            break
                        except OSError:
                            f.close()
                    say('waiting for %s: %s' % (n, r['html_url']))
                continue
            try:
                info, dst = bring(n, r['id'])
                say('%s: %s -> %s' % (n, info['verdict'], dst))
            except (SystemExit, OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
                say('%s: %s' % (n, e))
            if n in mine:
                mine.pop(n).close()
        if not wait:
            say('nothing left to collect')
            return 0
        time.sleep(20)


def cancel(names):
    """stops tests of one's own that are not wanted any more; their places become free within half a minute"""
    rc = 0
    for n in names:
        l = [r for r in gh('%s/actions/runs?branch=%s&per_page=100' % (R, BRANCH))['workflow_runs'] if r['display_title'] == 'farm: ' + n and r['status'] != 'completed']
        for r in l:
            p = subprocess.run(['gh', 'api', '-X', 'POST', '%s/actions/runs/%d/cancel' % (R, r['id'])], capture_output=True, text=True)
            print('%s: %s' % (n, 'is being stopped' if p.returncode == 0 else p.stderr.strip()[-200:]))
        if not l:
            q = [f for f in glob.glob(H + '/queue/*_*_*') if open(f).read() == n]
            print('%s: %s' % (n, 'waits in the line here: end its farm.sh (process %s)' % q[0].rsplit('_', 1)[1] if q else 'does not run'))
            rc = 1
    return rc


def merge_main():
    """what the lead has put on main (building pack, kit) also counts in the farm"""
    with Held(H + '/git.lock'):
        if git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip() != BRANCH:
            raise SystemExit('not on the branch ' + BRANCH)
        git('fetch', '-q', 'origin', 'main', limit=200)
        new = git('log', '--oneline', 'HEAD..origin/main').stdout.strip()
        if not new:
            print('nothing new on main')
            return 0
        p = git('merge', '-q', '--no-edit', '-m', 'Lab farm: what is new on main' + TRAILER, 'origin/main', check=False)
        if p.returncode:
            git('merge', '--abort', check=False)
            raise SystemExit('the merge did not work, nothing was changed: ' + (p.stderr or p.stdout)[-300:])
        p = git('push', 'origin', '%s:refs/heads/%s' % (BRANCH, BRANCH), check=False, limit=300)
        print(new + '\n' + p.stderr.strip()[-200:])
        return p.returncode


def remove_everything(word):
    """the end of the farm: its runs (with their logs and artifacts) and the branch go from GitHub. Only for the lead: farm.sh --remove-everything YES. Local results stay."""
    runs = []
    for n in range(1, 11):
        l = gh('%s/actions/runs?branch=%s&per_page=100&page=%d' % (R, BRANCH, n))['workflow_runs']
        runs += [r for r in l if r['path'].endswith('lab-farm.yml') and r['head_branch'] == BRANCH]
        if len(l) < 100:
            break
    open_ = [r for r in runs if r['status'] != 'completed']
    print('%d runs of the farm, %d still working; the branch %s' % (len(runs), len(open_), BRANCH))
    if word != 'YES' or open_:
        print('nothing was removed' + ('' if open_ else ': say --remove-everything YES'))
        return 1
    for r in runs:
        p = subprocess.run(['gh', 'api', '-X', 'DELETE', '%s/actions/runs/%d' % (R, r['id'])], capture_output=True, text=True)
        if p.returncode:
            print('run %d stays: %s' % (r['id'], p.stderr.strip()[-160:]))
    p = subprocess.run(['gh', 'api', '-X', 'DELETE', '%s/git/refs/heads/%s' % (R, BRANCH)], capture_output=True, text=True)
    print('branch: ' + (p.stderr.strip()[-200:] or 'gone') + '\nThe stored server folder (Actions, Caches, farm-server-...) cannot be deleted from here; GitHub deletes it 7 days after its last use, or the owner does it by hand.')
    return p.returncode


def take(name, world, until, folder, about):
    """a whole world (artifact number, folder here) becomes the start world <name>. Every version has a folder of its own and base/<name> points to the newest: a test that still runs is compared with the land it really started from"""
    d, link = '%s-%d' % (name, world), '%s/base/%s' % (H, name)
    local = '%s/base/%s' % (H, d)
    if not os.path.isdir(folder + '/region') or not os.path.exists(folder + '/level.dat'):
        raise SystemExit('this is no whole world: the start world `%s` stays as it was' % name)
    if os.path.realpath(folder) != os.path.realpath(local):
        shutil.rmtree(local, ignore_errors=True)
        os.replace(folder, local)
    with Held(H + '/bases.lock'):
        b = bases()
        if os.path.isdir(link) and not os.path.islink(link):              # as it was before the versions
            os.replace(link, '%s-%d' % (link, (b.get(name) or {}).get('world') or 0))
        if os.path.lexists(link + '.new'):
            os.remove(link + '.new')
        os.symlink(d, link + '.new')
        os.replace(link + '.new', link)
        b[name] = {'world': world, 'local': link, 'until': until, 'about': about}
        json.dump(b, open(BASES + '.new', 'w'), indent=1)
        os.replace(BASES + '.new', BASES)
    say('start world `%s`: %s, on GitHub until %s' % (name, about, until))


def keep(test, name):
    """the finished world of an earlier test gets a name as a start world; it stays as long as GitHub keeps it, 3 days after that test"""
    j = '%s/results/%s/farm.json' % (H, test)
    if not re.fullmatch(r'[a-z][a-z0-9]{0,19}', name) or name == 'empty':
        raise SystemExit('a start world has a name of small letters and digits')
    if not os.path.exists(j):
        raise SystemExit('there is no result of a test ' + test)
    j = json.load(open(j))
    if not j.get('world_artifact') or j['verdict'] != 'PASS':
        raise SystemExit('%s: %s, finished world: %s. Nothing was changed' % (test, j['verdict'], j.get('world_artifact')))
    tmp = '%s/base/.%s.%d' % (H, name, os.getpid())
    os.makedirs(tmp)
    try:
        z = gh('%s/actions/artifacts/%d/zip' % (R, j['world_artifact']), tmp + '/world.zip')
        zipfile.ZipFile(z).extractall(tmp)
        os.remove(z)
        r = json.load(open('%s/results/%s/result.json' % (H, test)))
        take(name, j['world_artifact'], j['until'], tmp, 'finished world of the test %s of %s UTC: started from `%s`, files %s' % (test, j['completed'][:16].replace('T', ' '), r['base'].get('name'), ' '.join('%s:%s' % (k.replace('_pack.zip', ''), v[:8]) for k, v in r.get('files', {}).items() if k.endswith(('.zip', '.js'))) or 'of main'))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


def make(name, spec, about):
    """one job makes the next version of a start world"""
    place = slot(spec['name'])                                            # noqa: F841
    c = send(spec, [], '')
    info, dst = bring(spec['name'], follow(c, spec['name'], spec['minutes'])['id'], True)
    tell(dst)
    if info['verdict'] != 'PASS' or not info['world_artifact']:
        raise SystemExit('the start world `%s` stays as it was' % name)
    take(name, info['world_artifact'], info['until'], dst + '/fullworld', about)
    shutil.rmtree(dst + '/world', ignore_errors=True)
    return 0


def renew(name):
    """GitHub keeps a world for 3 days. A short job on it (start, 5 seconds, stop) makes the next copy"""
    b = bases().get(name) or {}
    if not b.get('world'):
        raise SystemExit('no start world of a job: %s (a region copy is made again with "Copy world regions")' % name)
    return make(name, {'name': 'keep-' + name, 'base': base(name), 'commands': ['wait 5'], 'checks': [], 'heap': '7g', 'minutes': 20, 'save_world': True}, re.sub(r'; renewed .*', '', b['about']) + '; renewed ' + time.strftime('%d %b %H:%M UTC', time.gmtime()))


def new_real(argv):
    """a newer copy of the real land becomes the start world `real`: the region copy(ies) with the colony and the records of the packs of another start world (phase1, or --colony full when the whole base stands there); the job looks whether the copy is whole and whether the colony lives on it"""
    donor = argv[argv.index('--colony') + 1] if '--colony' in argv else 'phase1'
    numbers = [int(n) for n in (argv[:argv.index('--colony')] + argv[argv.index('--colony') + 2:] if '--colony' in argv else argv)]
    spec = {'name': 'base-real', 'base': {'name': 'real-new', 'world': base(donor)['world'], 'land': numbers}, 'commands': ['function terra:start', 'function hill:start'] + (['colony start => All [0-9]+ buildings of the base stand'] if donor != 'phase1' else []) + ['wait 30', 'colony'], 'checks': [], 'heap': '7g', 'minutes': 30, 'save_world': True}
    if not numbers:
        raise SystemExit('which region copy? The number of its artifact is needed')
    for n in numbers:
        i = gh('%s/actions/artifacts/%d' % (R, n))
        say('artifact %d: %s, %.1f MB, made %s, run %s, expired: %s' % (n, i['name'], i['size_in_bytes'] / 1e6, i['created_at'], i['workflow_run']['id'], i['expired']))
        if i['name'] != 'regions' or i['expired']:
            raise SystemExit('artifact %d is no region copy that still exists' % n)
        made = i['created_at']
    return make('real', spec, 'the REAL land as copied %s UTC (region copy %s) with everything the owner has changed, on it the living colony of the test player and the records of the packs of the start world `%s` (test base-real)' % (made, numbers, donor))


def lines(argv):
    """everything after -- is one command each; a single command typed without quotes is put together"""
    if len(argv) > 1 and not any(' ' in q for q in argv) and argv[0].lstrip('/') in ('function', 'colony', 'wait', 'day', 'console', 'tp', 'friend', 'crash', 'stop', 'expect', 'snap', 'dress', 'run', 'sh', 'say', 'execute'):
        return [' '.join(argv)]
    return argv


def push_code(message):
    """the farm's own programs (nothing in lab/job, so no test starts)"""
    with Held(H + '/git.lock'):
        if git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip() != BRANCH:
            raise SystemExit('not on the branch ' + BRANCH)
        git('add', '-A', 'lab', '.github/workflows/lab-farm.yml')
        git('reset', '-q', '--', 'lab/job', check=False)
        changed = [WT + '/' + p for p in git('diff', '--cached', '--name-only', '--diff-filter=d').stdout.split('\n') if p]
        bad = look_all(changed)
        if bad:
            raise SystemExit('NOT SENT:\n  ' + '\n  '.join(bad[:20]))
        git('commit', '-q', '-m', message + TRAILER)
        p = git('push', 'origin', '%s:refs/heads/%s' % (BRANCH, BRANCH), check=False, limit=300)
        print(p.stderr.strip()[-300:], git('log', '--oneline', '-1').stdout)
        return p.returncode


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 2
    os.makedirs(H + '/results', exist_ok=True)
    if argv[0] == '--list':
        for n, b in sorted(bases().items()):
            print('world  %-14s %s' % (n, b.get('about', '')))
        for r in gh('%s/actions/runs?branch=%s&per_page=30' % (R, BRANCH))['workflow_runs']:
            n = r['display_title'].replace('farm: ', '')[:40]
            j = '%s/results/%s/farm.json' % (H, n)
            v = json.load(open(j)) if os.path.exists(j) else {}
            print('test   %-14s %-12s %-10s %s  %s' % (n, r['status'], (v.get('verdict') or v.get('conclusion') if v.get('run') == r['id'] else r['conclusion'] and 'not fetched') or '', r['created_at'], r['html_url']))
        return 0
    if argv[0] == '--fetch':
        n, i = argv[1], None
        if re.fullmatch(r'[a-z0-9][a-z0-9-]{0,39}', n) is None:
            raise SystemExit('a name has small letters, digits and - only')
        l = [r for r in gh('%s/actions/runs?branch=%s&per_page=100' % (R, BRANCH))['workflow_runs'] if r['display_title'] == 'farm: ' + n]
        if not l:
            raise SystemExit('no run with this name')
        if l[0]['status'] != 'completed':
            print('still %s: %s' % (l[0]['status'], l[0]['html_url']))
            return 3
        info, dst = bring(n, l[0]['id'], '--world' in argv)
        tell(dst)
        return 0 if info['verdict'] == 'PASS' else 1
    if argv[0] == '--remove-everything':
        return remove_everything(argv[1] if len(argv) > 1 else '')
    if argv[0] == '--collect':
        return collect()
    if argv[0] == '--cancel':
        return cancel(argv[1:])
    if argv[0] == '--merge-main':
        return merge_main()
    if argv[0] == '--new-real':
        return new_real(argv[1:])
    if argv[0] == '--keep':
        return keep(argv[1], argv[2])
    if argv[0] == '--renew':
        return renew(argv[1])
    if argv[0] == '--push-code':
        return push_code(argv[1])
    head, cmds = (argv[:argv.index('--')], lines(argv[argv.index('--') + 1:])) if '--' in argv else (argv, [])
    p = argparse.ArgumentParser(prog='farm.sh', usage=__doc__)
    p.add_argument('name')
    p.add_argument('files', nargs='*')
    p.add_argument('--base', default='phase1')
    p.add_argument('--stand', default='')
    p.add_argument('--check', action='append', default=[])
    p.add_argument('--file', action='append', default=[])
    p.add_argument('--style', default='')
    p.add_argument('--heap', default='7g')
    p.add_argument('--minutes', type=int, default=40)
    p.add_argument('--no-world', action='store_true')
    p.add_argument('--world', action='store_true')
    p.add_argument('--no-wait', action='store_true')
    p.add_argument('--anyway', action='store_true')
    a = p.parse_intermixed_args(head)
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,39}', a.name):
        raise SystemExit('the name of a test has small letters, digits and - only (at most 40)')
    for f in a.files + a.file + ([a.style] if a.style else []):
        if not os.path.exists(f):
            raise SystemExit('there is no file ' + f)
    if not cmds:
        raise SystemExit('no command after --')
    bad = ['%s: %s' % (os.path.basename(f), q) for f in a.files + a.file if f.endswith('.zip') for q in lint(f)]
    if bad:
        print('NOT SENT, the game would refuse this (send it all the same with --anyway):\n  ' + '\n  '.join(bad[:20]))
        if not a.anyway:
            return 5
    spec = {'name': a.name, 'base': base(a.base), 'commands': cmds, 'checks': a.check, 'heap': a.heap, 'minutes': max(5, min(65, a.minutes)), 'save_world': not a.no_world}
    if a.stand:
        spec['stand'] = [float(q) for q in re.split(r'[ ,]+', a.stand.strip())]
        assert len(spec['stand']) == 3, '--stand x,y,z'
    place = slot(a.name)                                                  # noqa: F841  held until this program ends
    try:
        tidy()
    except OSError as e:                                                  # clearing up never stops a test
        say('clearing up: %s' % e)
    c = send(spec, a.files + a.file, a.style)
    say('sent: %s, commit %s' % (a.name, c[:10]))
    if a.no_wait:
        return 0
    try:
        info, dst = bring(a.name, follow(c, a.name, spec['minutes'])['id'], a.world)
    except (SystemExit, OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        say('%s\nThe test itself goes on at GitHub. Later: farm.sh --fetch %s' % (e, a.name))
        return 4
    tell(dst)
    return 0 if info['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
