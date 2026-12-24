#!/usr/bin/env python3
"""run_job.py: one test on GitHub's machine. Reads lab/job/job.json, builds the world folder, starts the server, a test player types the commands, stops the server, writes result/ and world-out/.

A line of "commands" is what the test player types (operator, survival, stands at "stand"). It begins with one of these words when it is something else:
  wait 60                      play on for 60 seconds                       day 24000            that many game ticks as fast as possible (the colony lives meanwhile)
  console <command>            typed into the server console                expect <regex>       the answers to the last command must hold this
  tp [NAME] <x> <y> <z>        the player goes there                        friend <NAME> [x y z]  a second player joins (no operator)
  restart                      clean stop, start again                      crash                power cut (nothing is saved), start again
  crash <s> <command>          types it, power cut after s seconds, starts again, then waits for the Done line        stop <s> <command>   the same with a clean stop
  colony                       the people and buildings of the colony are written down and compared with the start    snap <name>          the land as it is now is kept as result/snap-<name>/
  dress <word> <file> <file>   a question of the lab mod "dresslab" (sweep, cells, spawn, shapes, ents)               run <file.py> [...]  a driver of your own: it gets this program as `farm`
  sh <command>                 a shell line on the machine (OUT, WORLD, BEFORE, JOB are set)
A typed `function x:start` or `colony start` is waited for until "[Name] Done" (or STOPPED, PROBLEM ... = FAIL), at most 15 minutes.  "<command> => <regex>" waits for your own words instead.
THE LOG AND THE RESULT ARE PUBLIC: network addresses are hidden here, and no file of a player is ever kept."""
import glob
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import threading
import time
import traceback
import uuid
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from server import Gone, Server, available, mask, say, utc  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
JOB = os.path.join(REPO, 'lab', 'job')
FILES = os.path.join(JOB, 'files')
PLAYER = 'Tester'
DONE = r'\[[A-Z][A-Za-z ]{1,20}\] (?:Done\b|Already built)'
COLONY_DONE = r'people live here now|colonists? moved in|All \d+ buildings stand'
FAIL = (r'\] (?:STOPPED|PROBLEM|Not started)|The helper command|(?:are|is) not finished yet|was started by another|I wait: the record|Houses stand already'
        r'|Unknown function|Unknown or incomplete command|Incorrect argument')
DEAD = r'\bdied\b|was slain|was killed|was shot|starved|drowned|suffocated|blown up|has been killed|passed away|fell from|burned to death|went up in flames'
KEEP = ('region', 'entities', 'poi', 'sublevels', 'data', 'minecolonies', 'loconautics', 'serverconfig', 'level.dat', 'kubejs_persistent_data.nbt')       # of a finished world: nothing about players
PLAYERISH = re.compile(r'(?i)(player|usercache|usernamecache|whitelist|ops\.json|banned|advancements|stats|journeymap|JMPlayer|lootr|mezz_config|collective|ftb|WorldUUID)')
PROPERTIES = {
    'level-name': 'world4', 'server-ip': '127.0.0.1', 'server-port': '25621', 'online-mode': 'false', 'difficulty': 'easy', 'view-distance': '10', 'simulation-distance': '10', 'max-tick-time': '600000',
    'function-permission-level': '2', 'op-permission-level': '4', 'spawn-protection': '16', 'spawn-monsters': 'true', 'spawn-animals': 'true', 'spawn-npcs': 'true', 'sync-chunk-writes': 'true',
    'generate-structures': 'true', 'level-type': 'minecraft\\:normal', 'enable-query': 'false', 'enable-rcon': 'false', 'enable-command-block': 'false', 'gamemode': 'survival', 'max-players': '20'}


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def unzip(path, folder):
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            assert not i.filename.startswith('/') and '..' not in i.filename.split('/'), i.filename
        z.extractall(folder)


def artifact(number, dest):
    """an artifact of this repository (a region copy, or the world of an earlier job)"""
    if os.path.exists(str(number)):                                       # tests on another machine: a local zip
        return shutil.copy(str(number), dest)
    for i in range(5):
        with open(dest, 'wb') as f:
            p = subprocess.run(['gh', 'api', 'repos/%s/actions/artifacts/%d/zip' % (os.environ['GITHUB_REPOSITORY'], int(number))], stdout=f, stderr=subprocess.PIPE)
        if p.returncode == 0 and zipfile.is_zipfile(dest):
            return dest
        say('artifact %s, try %d: %s' % (number, i + 1, p.stderr.decode('utf-8', 'replace')[-300:]))
        time.sleep(6 * (i + 1))
    raise SystemExit('the world copy (artifact %s) could not be fetched: is it older than its retention?' % number)


def offline_uuid(name):
    u = bytearray(hashlib.md5(('OfflinePlayer:' + name).encode()).digest())
    u[6], u[8] = u[6] & 0x0f | 0x30, u[8] & 0x3f | 0x80
    return str(uuid.UUID(bytes=bytes(u)))


class Job:
    def __init__(self, spec, server, result, world_out):
        self.spec, self.d, self.r, self.wo = spec, os.path.abspath(server), os.path.abspath(result), os.path.abspath(world_out)
        self.w = os.path.join(self.d, 'world4')
        self.before = os.path.join(os.path.dirname(self.r), 'before')
        self.srv = Server(self.d, spec.get('heap', '7g'))
        self.checks, self.typed, self.t0, self.mark, self.facts = [], [], time.time(), 0, {}
        self.end = self.t0 + 60 * spec.get('minutes', 40)
        self.console, self.stand, self.first = [], spec.get('stand') or [-1180.5, 69, 4862.5], None
        for q in (self.r, self.wo):
            shutil.rmtree(q, ignore_errors=True)
            os.makedirs(q)

    # ---------------------------------------------------------------- the report
    def check(self, name, ok, text):
        """ok: True, False or None (only told)"""
        w = 'PASS' if ok is True else 'FAIL' if ok is False else 'INFO'
        self.checks.append([name, w, mask(str(text))])
        say('%s  %s: %s' % (w, name, str(text)[:600]))
        return ok

    def left(self, seconds):
        """no wait is longer than the time this job has"""
        return max(1, min(seconds, self.end - time.time()))

    # ---------------------------------------------------------------- 1 the folder of the server
    def prepare(self):
        d, w, base = self.d, self.w, self.spec['base']
        for q in ('world', 'world4', 'blueprints', 'logs', 'crash-reports'):
            shutil.rmtree(os.path.join(d, q), ignore_errors=True)
        shutil.rmtree(self.before, ignore_errors=True)
        os.makedirs(self.before)
        os.makedirs(os.path.join(w, 'datapacks'))
        tmp = os.path.join(self.before, 'base')
        many = lambda v: v if isinstance(v, list) else [v] if v else []
        for part, number in [('world', n) for n in many(base.get('world'))] + [('land', n) for n in many(base.get('land'))]:
            # world = a whole world folder of an earlier job; land = a region copy (region, entities, sable, level.dat); a second land copy only replaces the files it has
            z = artifact(number, os.path.join(self.before, part + '.zip'))
            shutil.rmtree(tmp, ignore_errors=True)
            unzip(z, tmp)
            os.remove(z)
            if part == 'world':
                shutil.copytree(tmp, w, dirs_exist_ok=True)
                continue
            for q in ('region', 'entities'):
                if number == many(base['land'])[0]:
                    shutil.rmtree(os.path.join(w, q), ignore_errors=True)
                if os.path.isdir(os.path.join(tmp, q)):
                    shutil.copytree(os.path.join(tmp, q), os.path.join(w, q), dirs_exist_ok=True)
            if os.path.isdir(os.path.join(tmp, 'sable', 'sublevels')):
                shutil.rmtree(os.path.join(w, 'sublevels'), ignore_errors=True)
                shutil.copytree(os.path.join(tmp, 'sable', 'sublevels'), os.path.join(w, 'sublevels'))
            if not os.path.exists(os.path.join(w, 'level.dat')):
                shutil.copy(next(p for p in (os.path.join(tmp, n) for n in ('level.dat', 'level.dat_old')) if os.path.exists(p)), os.path.join(w, 'level.dat'))
        shutil.rmtree(tmp, ignore_errors=True)
        if not base.get('world') and not base.get('land'):
            say('no world given: the game makes a new one')
        for q in ('region', 'entities', 'data', 'serverconfig'):
            os.makedirs(os.path.join(w, q), exist_ok=True)
        if base.get('land'):
            bad = self.torn()
            self.check('the copy of the land is whole', not bad, 'every chunk lies in its place' if not bad else 'TORN, the server was running when it was copied: %d chunks in a wrong place, for example %s. Tell the lab farm team.' % (len(bad), bad[:3]))
        for q in ('region', 'entities'):
            shutil.copytree(os.path.join(w, q), os.path.join(self.before, q))
        self.hash0 = {p: sha(p) for q in ('region', 'entities') for p in glob.glob(os.path.join(w, q, '*.mca'))}
        self.kit()
        zips = []
        for f in self.spec.get('files', []):
            p = os.path.join(FILES, f)
            if f.endswith('.zip'):
                shutil.copy(p, os.path.join(w, 'datapacks', f))
                zips.append(f)
            elif f.endswith('.js'):
                shutil.copy(p, os.path.join(d, 'kubejs', 'server_scripts', f))
        self.zips = zips
        for p in glob.glob(os.path.join(REPO, 'lab', 'mods', '*.jar')):
            shutil.copy(p, os.path.join(d, 'mods'))
        with open(os.path.join(d, 'server.properties'), 'w') as f:
            f.write(''.join('%s=%s\n' % kv for kv in {**PROPERTIES, **self.spec.get('properties', {})}.items()))
        json.dump([{'uuid': offline_uuid(PLAYER), 'name': PLAYER, 'level': 4, 'bypassesPlayerLimit': False}], open(os.path.join(d, 'ops.json'), 'w'))
        self.space = {n: re.findall(r'data/([a-z0-9_.-]+)/', '\n'.join(zipfile.ZipFile(os.path.join(w, 'datapacks', n)).namelist())) for n in os.listdir(os.path.join(w, 'datapacks'))}
        self.space = {k: sorted(set(v) - {'minecraft'}) for k, v in self.space.items()}
        say('world: %d region files, %d entity files; data packs %s; %d jars; %.1f GB of disk free' % (
            len(os.listdir(os.path.join(w, 'region'))), len(os.listdir(os.path.join(w, 'entities'))), sorted(os.listdir(os.path.join(w, 'datapacks'))),
            len(glob.glob(os.path.join(d, 'mods', '*.jar'))), shutil.disk_usage(d).free / 1e9))

    def torn(self):
        """chunks that do not lie where the table of their region file says (xPos and zPos are written in every chunk)"""
        bad = []
        for p in sorted(glob.glob(os.path.join(self.w, 'region', '*.mca'))):
            rx, rz = map(int, os.path.basename(p).split('.')[1:3])
            b = open(p, 'rb').read()
            for i in range(1024 if len(b) >= 8192 else 0):
                o = int.from_bytes(b[4 * i:4 * i + 3], 'big') * 4096
                if not o:
                    continue
                want = (rx * 32 + (i & 31), rz * 32 + (i >> 5))
                try:
                    d = zlib.decompress(b[o + 5:o + 4 + int.from_bytes(b[o:o + 4], 'big')])
                    x, z = (d.index(b'\x03\x00\x04' + k) + 7 for k in (b'xPos', b'zPos'))
                    have = tuple(int.from_bytes(d[q:q + 4], 'big', signed=True) for q in (x, z))
                except (ValueError, zlib.error) as e:
                    have = str(e)[:40]
                if have != want:
                    bad.append((want, 'holds', have))
        return bad

    def kit(self):
        """what the base kit of this repository puts on the real server: building pack, three data packs, script, two settings"""
        n = 0
        for e in json.load(open(os.path.join(REPO, 'pack', 'basekit', 'manifest.json')))['entries']:
            dst = os.path.join(self.d, e['destination'])
            if e['kind'] == 'setting':
                self.setting(dst, e['section'], e['key'], e['new'])
            elif e.get('source') and not e['destination'].startswith('server.properties'):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(os.path.join(REPO, e['source']), dst)
                n += 1
        style = os.path.join(FILES, 'style')                              # another version of the building pack
        if os.path.isdir(style):
            shutil.rmtree(os.path.join(self.d, 'blueprints'))
            shutil.copytree(style, os.path.join(self.d, 'blueprints', 'us-military-base'))
        say('base kit: %d files%s' % (n, ', building pack of this job instead of the one in the kit' if os.path.isdir(style) else ''))

    @staticmethod
    def setting(path, section, key, value):
        """one value in a TOML file; the game adds everything else at its first start"""
        v, t = ('true' if value is True else 'false' if value is False else str(value)), open(path).read() if os.path.exists(path) else ''
        if re.search(r'(?m)^\s*%s\s*=' % re.escape(key), t):
            t = re.sub(r'(?m)^(\s*%s\s*=\s*).*$' % re.escape(key), lambda m: m.group(1) + v, t)
        elif '[%s]' % section in t:
            t = t.replace('[%s]' % section, '[%s]\n\t%s = %s' % (section, key, v), 1)
        else:
            t += '[%s]\n\t%s = %s\n' % (section, key, v)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w').write(t)

    # ---------------------------------------------------------------- 2 start, player, colony
    def start(self):
        s = self.srv
        s.start()
        s.boot(self.left(900))
        self.facts.setdefault('boots_s', []).append(round(s.boot_s))
        time.sleep(12)                                                    # a command sent right after "Done" can be lost
        self.load_problems()
        self.join(PLAYER, 'survival', self.stand)
        if not self.spec.get('mortal'):
            s.cmd('effect give %s minecraft:resistance infinite 4 true' % PLAYER, 'effect give %s minecraft:saturation infinite 0 true' % PLAYER)
        if self.spec['base'].get('world') and s.n == 1:                   # he started the colony of this world; his mark lay in his player file, and that is never kept
            s.cmd('execute if score #owned colony matches 1 run tag %s add colony_owner' % PLAYER)
        c = self.colony('start %d' % s.n)
        if self.first is None:
            self.first = c

    def join(self, name, mode, at):
        l = self.srv.ask('lab join %s %s' % (name, mode), r'LAB joined|LAB command failed', 90)
        if not l or 'joined' not in l:
            raise Gone('the test player could not join: %s' % l)
        if at:
            self.srv.cmd('lab as %s tp @s %s %s %s' % (name, *at) if name == PLAYER else 'tp %s %s %s %s' % (name, *at))
            time.sleep(8)
        say('player %s stands at %s' % (name, str(self.srv.ask('data get entity %s Pos' % name, r'entity data', 15)).strip().split('data: ')[-1]))

    def load_problems(self):
        """did the game take our files"""
        t = self.srv.text().split('\n')
        ns = sorted({q for v in self.space.values() for q in v})
        ours = re.compile(r'(?i)(%s)' % '|'.join([re.escape(z[:-4]) for z in self.space] + [re.escape(n) + r':' for n in ns] + ['US Military Base', 'us-military-base', 'server_scripts:colony_base']))
        bad = [l.strip()[:300] for l in t if re.search(r'ERROR|WARN|Failed|Couldn.t|Exception|rror in|Unknown', l) and ours.search(l) and 'Missing data pack' not in l]
        why = {l.strip()[:300]: next((q.split('Exception: ')[-1].strip() for q in t[i + 1:i + 6] if 'parsing' in q or 'Exception' in q), '') for i, l in enumerate(t) if 'Failed to load function' in l}
        bad = [b + (': ' + why[b][:400] if why.get(b) else '') for b in bad]          # the game's reason stands in the next line
        js = next((l.strip()[-90:].split(']: ')[-1] for l in t if re.search(r'KubeJS server scripts', l)), 'NO LINE ABOUT KUBEJS')
        style = any('Registered structure pack: US Military Base' in l for l in t)
        self.check('start %d: our files load' % self.srv.n, not bad and style and 'with 0 errors' in js,
                   'after %d s; building pack %s; %s; lines of trouble about our files: %d%s' % (self.srv.boot_s, 'registered' if style else 'NOT registered', js, len(bad), ''.join('\n      ' + b for b in bad[:8])))

    def colony(self, tag):
        """[{name, buildings, citizens ...}] as the game has it now; written to result/colony-<tag>.json"""
        p = os.path.join(self.r, 'colony-%s.json' % tag.replace(' ', '-'))
        self.srv.ask('lab list ' + p, r'LAB list|LAB command failed', 60)
        c = json.load(open(p)) if os.path.exists(p) else []
        if c:
            b, z = c[0]['buildings'], c[0]['citizens']
            say('      colony: %d buildings (%d built), %d people, %d with a job, %d orders' % (len(b), sum(bool(q['built']) for q in b), len(z), sum(q.get('job') is not None for q in z), len(c[0].get('orders', []))))
        return c

    def judge_colony(self, name, old, new):
        """nobody and nothing may be missing"""
        if not old:
            return self.check(name, None, 'there was no colony before' + (', now there is one' if new else ''))
        if not new:
            return self.check(name, False, 'the colony is GONE')
        a, b = old[0], new[0]
        gone = sorted({q['pos'] + ' ' + q['type'].split(':')[-1] for q in a['buildings']} - {q['pos'] + ' ' + q['type'].split(':')[-1] for q in b['buildings']})
        lost = sorted({q['name'] for q in a['citizens']} - {q['name'] for q in b['citizens']})
        return self.check(name, not gone and not lost, '%d buildings (before %d), %d people (before %d); gone: %s; missing people: %d; open orders: %s' % (
            len(b['buildings']), len(a['buildings']), len(b['citizens']), len(a['citizens']), gone or 'nothing', len(lost), [q.get('path', '')[-40:] for q in b.get('orders', [])][:6] or 'none'))

    # ---------------------------------------------------------------- 3 the commands
    def chat(self, since):
        """what a player reads: [(time, text)]"""
        out = []
        for m in re.finditer(r'\[(\d\d:\d\d:\d\d)\] \[[^\]]*\] \[[^\]]*\]: (?:LAB )?(?:CHAT to (\w+)(?: \(bar\))?: |\[Not Secure\] (?=\[))([^\n]*(?:\n(?!\[\d\d:)[^\n]*)*)', self.srv.text(since)):
            if 'Running function' not in m.group(3):
                out.append((m.group(1), ('' if m.group(2) in (None, PLAYER) else 'to %s: ' % m.group(2)) + m.group(3).strip()))
        return out

    def ticks(self):
        """(ticks, longest ms, how many over 250 ms) since the last look"""
        q = re.search(r'ticks (\d+) in ([\d.]+) s, mean ([\d.]+) ms, max ([\d.]+) ms, over 50 ms (\d+), over 250 ms (\d+)', self.srv.ask('lab tick', r'LAB ticks', 90) or '')
        return dict(ticks=int(q[1]), seconds=float(q[2]), mean_ms=float(q[3]), longest_ms=float(q[4]), over_50=int(q[5]), over_250=int(q[6])) if q else {}

    def type(self, text, done=None, fail=FAIL, seconds=900, who=PLAYER, quiet=300):
        """the player types it and waits for the line that says it is finished; a pack that says nothing at all for 5 minutes hangs (not looked at when the job has its own end words)"""
        s, text = self.srv, text.lstrip('/')
        quiet = 10 ** 6 if done and done not in (DONE, COLONY_DONE) else quiet
        done = done or (COLONY_DONE if text.startswith('colony') else DONE)
        self.ticks()
        self.mark = m = s.size()
        t = time.time()
        say('PLAYER TYPES  /' + text)
        s.cmd('lab as %s %s' % (who, text))
        l, r, heap = None, r'(?:CHAT to \w+[^:]*: |\[Not Secure\] \[|LAB ).*?(?:%s|%s)' % (done, fail), 0
        said, heard = t, 0
        while time.time() - t < self.left(seconds) and time.time() < self.end:
            l = s.wait(r, 2, m)
            if l or not s.alive():
                break
            heap = max(heap, s.heap_used() or 0)
            n = self.lines_of_packs(m)
            if n != heard:
                said, heard = time.time(), n
            elif time.time() - said > quiet:
                say('      nothing was said for %d s: it hangs' % quiet)
                break
        dt = time.time() - t
        return self._typed(text, l, done, fail, dt, m, heap)

    def lines_of_packs(self, since): return len(re.findall(r'(?:CHAT to \w+[^:\n]*: |\[Not Secure\] )[^\n]*\[[A-Z][A-Za-z ]{1,20}\] ', self.srv.text(since)))

    def _typed(self, text, l, done, fail, dt, m, heap=0):
        s = self.srv
        if not s.alive():
            raise Gone('the server died %d s after /%s; the last lines:\n%s' % (dt, text, '\n'.join(s.text(m).split('\n')[-30:])))
        time.sleep(1.5)
        k, txt, ch = self.ticks(), s.text(m), self.chat(m)
        ok = bool(l and re.search(done, l) and not re.search(fail, l))
        long = sorted((int(x) for x in re.findall(r'LONGTICK (\d+) ms', txt)), reverse=True)
        for a, b in ch[:120]:
            say('      %s  %s' % (a, b[:400].replace('\n', ' | ')))
        f = dict(command='/' + text, ok=ok, seconds=round(dt, 1), line=mask((l or 'no such line').strip())[-300:], tick=k, long_ticks=long[:10], memory_mb=s.rss_max, heap_mb=heap, chat=[[a, mask(b)] for a, b in ch])
        self.typed.append(f)
        self.check('/' + text, ok, '%s after %.1f s; longest tick %s ms, %s ticks over 250 ms; "%s"' % ('finished' if ok else 'NOT finished', dt, k.get('longest_ms'), k.get('over_250'), re.split(r'CHAT to|Not Secure\]', f['line'])[-1][-200:]))
        return f

    def interrupted(self, how, after, text):
        """type, wait, cut the server off, start it again: the work must go on by itself"""
        s, (cmd, done) = self.srv, self.own_words(text)
        self.mark = m = s.size()
        say('PLAYER TYPES  /%s   (and %d s later: %s)' % (cmd, after, how))
        s.cmd('lab as %s %s' % (PLAYER, cmd.lstrip('/')))
        time.sleep(after)
        done = done or (COLONY_DONE if cmd.lstrip('/').startswith('colony') else DONE)
        r = r'(?:CHAT to \w+[^:]*: |\[Not Secure\] \[).*?(?:%s|%s)' % (done, FAIL)
        early = s.wait(r, 0, m)
        for a, b in self.chat(m):
            say('      %s  %s' % (a, b[:300]))
        self.again(how)
        if early:                                                         # nothing was interrupted: the player asks again what the pack says now
            self.check('%s %d s after /%s' % (how, after, cmd.lstrip('/')), None, 'it had finished already before the %s: choose a shorter time. It said: %s' % (how, early.strip()[-160:]))
            return self.type(cmd, done)
        t, l, ns, hangs = time.time(), None, re.match(r'/?function ([a-z0-9_.-]+):', cmd), False
        said, heard = t, 0
        while time.time() - t < self.left(900) and s.alive():
            l = s.wait(r, 5, 0)
            if l or ns and not self.record(ns[1], 'run'):                 # finished, or the pack knows of no work any more
                break
            n = self.lines_of_packs(0)
            if n != heard:
                said, heard = time.time(), n
            elif ns and time.time() - said > 150:
                hangs = True
                break
        l = l or s.wait(r, 3, 0)
        if hangs and not l:                                               # level.dat holds the booked functions, and a stop does not always write it (fault G1)
            self.check('%s %d s after /%s: the work goes on by itself' % (how, after, cmd.lstrip('/')), False, 'the pack still says that it is running (storage %s:base run), but nothing happened for 150 s after the start' % ns[1])
            return self.type(cmd, done)
        if not l and ns:
            text = 'after the %s the pack knew of no unfinished work (storage %s:base has no run)' % (how, ns[1])
            self.check('%s %d s after /%s' % (how, after, cmd.lstrip('/')), None if how == 'crash' else False,
                       text + (': the game had not saved it yet, so the player types the command again' if how == 'crash' else ', although everything was saved'))
            return self.type(cmd, done)
        return self._typed(cmd.lstrip('/') + ' (after the %s)' % how, l, done, FAIL, time.time() - t, 0)

    def record(self, name, key):
        """what a pack has written down for itself: storage <name>:base {run:1b} from the first tick to the end of its work, {done:1b} when it stands"""
        l = self.srv.ask('data get storage %s:base %s' % (name, key), r'following contents|Found no elements|Can.t get value|No such', 10)
        return bool(l and re.search(r'contents: 1b', l))

    def again(self, how):
        """crash or stop, then the next start"""
        s = self.srv
        if how == 'crash':
            s.kill()
            say('POWER CUT: the server was ended without a save')
        else:
            x = s.stop()
            self.check('clean stop %d' % s.n, x[1], 'after %d s' % x[0])
        self.keep_console()
        self.start()

    def day(self, ticks, step=3000):
        s, rows, done, m0 = self.srv, [], 0, self.srv.size()
        while True:
            p = os.path.join(self.r, 'colony-day.json')
            m = s.size()
            s.ask('lab list ' + p, r'LAB list|LAB command failed', 60)
            c = json.load(open(p)) if os.path.exists(p) else []
            if c:
                c, txt = c[0], s.text(m0)
                m0, q = m, c['citizens']
                sat = [z['saturation'] for z in q] or [0]
                rows.append(dict(ticks=done, day=c['day'], time=c['time'] % 24000, people=c['people'], jobs=sum(z.get('job') is not None for z in q), asleep=sum(bool(z.get('asleep')) for z in q), orders=len(c['orders']),
                                 food=[min(sat), max(sat)], happy=round(c['happiness'], 2), dead=[mask(x.strip())[-170:] for x in txt.split('\n') if re.search(r'CHAT to|minecolonies', x) and re.search(DEAD, x)],
                                 folk={z['name']: [z.get('at'), z.get('saturation'), str(z.get('job') or '')[13:], z.get('health')] for z in q}))
                r = rows[-1]
                say('      day %(day)s, time %(time)5d: %(people)d people, %(jobs)d jobs, %(asleep)d asleep, %(orders)d orders, food %(food)s, happy %(happy)s, dead %(dead)s' % r)
            if done >= ticks or time.time() > self.end - 60:
                break
            m, n = s.size(), min(step, ticks - done)
            s.cmd('tick sprint %d' % n)
            l = s.wait(r'[Ss]print completed|Unknown or incomplete|not sprinting', self.left(400), m)
            if not l:
                self.check('day %d' % ticks, False, 'the game did not finish %d ticks in time' % n)
                break
            done += n
        json.dump(rows, open(os.path.join(self.r, 'days-%d.json' % len(glob.glob(os.path.join(self.r, 'days-*.json')))), 'w'))
        if rows:
            a, b, dead = rows[0], rows[-1], [x for r in rows for x in r['dead']]
            gone = sorted(set(a['folk']) - set(b['folk']))
            self.check('%d ticks of life' % done, not dead and not gone, '%d people at first, %d at the end; missing: %s; lines about deaths: %s; lowest food %s, orders at the end %d' % (
                a['people'], b['people'], gone or 'nobody', dead[:4] or 'none', min(r['food'][0] for r in rows), b['orders']))

    @staticmethod
    def own_words(text):
        a, sep, b = text.partition(' => ')
        return a.strip(), b.strip() if sep else None

    def step(self, line):
        """one line of the job"""
        s, w = self.srv, line.split()
        v, rest = w[0].lstrip('/') if w else '', line.split(None, 1)[1] if len(w) > 1 else ''
        if v == 'wait':
            time.sleep(self.left(float(w[1])))
        elif v == 'console':
            self.mark = s.size()
            cmd, want = self.own_words(rest)
            s.cmd(cmd)
            l = s.wait(want, self.left(900), self.mark) if want else None
            time.sleep(2)
            for q in s.text(self.mark).split('\n')[:40]:
                if q.strip():
                    say('      ' + q[:400])
            if want:
                self.check('console ' + cmd, l is not None, (l or 'no line with "%s"' % want).strip()[-300:])
        elif v == 'expect':
            l = [q for q in s.text(self.mark).split('\n') if re.search(rest, q)]
            self.check('expect ' + rest, bool(l), l[0].strip()[-300:] if l else 'not found in the answers to the last command')
        elif v == 'tp' and len(w) in (4, 5):
            who, at = (w[1], w[2:]) if len(w) == 5 else (PLAYER, w[1:])
            s.cmd('tp %s %s %s %s' % (who, *at))
            time.sleep(5)
        elif v == 'friend':
            self.join(w[1], 'survival', w[2:5] if len(w) >= 5 else None)
        elif v == 'restart':
            old = self.colony('before-stop-%d' % s.n)
            self.again('stop')
            self.judge_colony('restart: the colony is still there', old, self.colony('after-start-%d' % s.n))
        elif v in ('crash', 'stop') and len(w) > 2:
            self.interrupted(v, float(w[1]), line.split(None, 2)[2])
        elif v == 'crash':
            self.again('crash')
        elif v == 'colony' and len(w) == 1:
            self.judge_colony('the colony lives', self.first, self.colony('now-%d' % len(self.typed)))
        elif v == 'day':
            self.day(int(w[1]))
        elif v == 'snap':
            self.snap(w[1])
        elif v == 'dress':
            a = w[1:]
            if a[0] in ('sweep', 'cells', 'spawn', 'shapes', 'ents'):     # questions with an answer file; the others (dig, put, use, hunger) name a player and a place
                a = [a[0]] + [os.path.join(FILES, q) if os.path.exists(os.path.join(FILES, q)) else q for q in a[1:-1]] + [os.path.join(self.r, os.path.basename(a[-1]))]
            l = s.ask('dress ' + ' '.join(a), r'DRESS |LAB|Unknown', self.left(600))
            self.check(line, bool(l) and 'failed' not in l and 'Unknown' not in l, str(l).strip()[-300:])
        elif v == 'run':
            runpy.run_path(os.path.join(FILES, w[1]), {'farm': self, 'args': w[2:], '__name__': 'driver'})
        elif v == 'sh':
            self.shell(rest)
        else:
            cmd, want = self.own_words(line)
            if want or re.match(r'/?(function \S+:start|colony (start|people \d+))\b', cmd):
                self.type(cmd, want)
            else:
                self.mark = s.size()
                say('PLAYER TYPES  /' + cmd.lstrip('/'))
                s.cmd('lab as %s %s' % (PLAYER, cmd.lstrip('/')))
                time.sleep(4)
                for a, b in self.chat(self.mark)[:40]:
                    say('      %s  %s' % (a, b[:400]))

    def shell(self, line):
        env = {k: v for k, v in os.environ.items() if not k.endswith('_TOKEN')}
        env.update(OUT=self.r, WORLD=self.w, BEFORE=self.before, JOB=FILES, REPO=REPO)
        r = subprocess.run(['bash', '-c', line], cwd=FILES if os.path.isdir(FILES) else self.r, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', timeout=self.left(1500))
        n = 1 + len(glob.glob(os.path.join(self.r, 'check-*.txt')))
        open(os.path.join(self.r, 'check-%d.txt' % n), 'w').write('$ %s\n%s\nexit %d\n' % (line, mask(r.stdout), r.returncode))
        for q in r.stdout.split('\n')[-60:]:
            say('      ' + q[:400])
        last = next((q for q in reversed(r.stdout.split('\n')) if q.strip()), '')
        self.check('check %d: %s' % (n, line[:120]), r.returncode == 0, 'exit %d; %s (check-%d.txt)' % (r.returncode, last[:300], n))

    def snap(self, name):
        s, o = self.srv, os.path.join(self.r, 'snap-' + re.sub(r'\W', '_', name))
        m = s.size()
        s.cmd('save-all flush')
        l = s.wait('Saved the game', self.left(300), m)
        self.changed_land(o)
        say('      the land was kept as %s (saved: %s)' % (os.path.basename(o), bool(l)))

    def changed_land(self, out, tell=False):
        """only the files whose blocks differ from the start (the game writes every chunk again that was loaded), and the entity files"""
        names, d = [], None
        try:
            import landdiff
            d = landdiff.diff(os.path.join(self.before, 'region'), os.path.join(self.w, 'region'))
        except Exception as e:                                            # then all files that were written
            traceback.print_exc()
            say('the land could not be compared: %s' % e)
        for q in ('region', 'entities'):
            os.makedirs(os.path.join(out, q), exist_ok=True)
            for p in sorted(glob.glob(os.path.join(self.w, q, '*.mca'))):
                f = os.path.basename(p)
                same = q == 'region' and d is not None and f in d and not (d[f]['cells'] or d[f]['soft'] or d[f]['fresh'] or d[f]['lost'])
                if os.path.getsize(p) and self.hash0.get(p) != sha(p) and not same:
                    shutil.copy(p, os.path.join(out, q))
                    names.append('%s/%s' % (q, f))
        if tell and d is not None:
            landdiff.save(d, os.path.join(self.r, 'changes.npz'))
            some = {f: v for f, v in d.items() if v['cells'] or v['soft'] or v['lost']}
            text = ['%s: %d cells are another block than at the start%s, %d more among air, grass, dirt, water, plants and leaves%s%s' % (
                f, v['cells'], ', x %d..%d y %d..%d z %d..%d' % tuple(v['box']) if v['box'] else '', v['soft'], ', %d chunks LOST' % v['lost'] if v['lost'] else '',
                ''.join('\n      %6d  %s -> %s' % (n, a, b) for a, b, n in v['kinds'][:40])) for f, v in some.items()]
            open(os.path.join(self.r, 'changes.txt'), 'w').write('\n'.join(text) + '\n')
            lost = sum(v['lost'] for v in d.values())
            self.check('the land', False if lost else None, '; '.join(l.split('\n')[0] for l in text) + '; no block differs in the other %d region files (list: changes.txt, every cell: changes.npz with xyz, old, new, table)' % (len(d) - len(some)))
            self.facts['land'] = {f: dict(cells=v['cells'], soft=v['soft'], box=v['box'], kinds=v['kinds'][:12]) for f, v in some.items()}
        return names

    # ---------------------------------------------------------------- 4 the end
    def keep_console(self):
        self.console.append('===== start %d =====\n' % self.srv.n + mask(self.srv.text()))

    def errors(self):
        """kinds of ERROR lines that came only after the first typed command"""
        t, r = self.console[0] if self.console else '', re.compile(r'\] \[[^\]]*/(?:ERROR|FATAL)\] \[([^\]]*)\]: (.*)')
        i = t.find(' AS %s ' % PLAYER)
        kind = lambda x: {re.sub(r'[0-9]+', '#', '%s %s' % q)[:160] for q in r.findall(x)}
        return sorted(kind(t[i:]) - kind(t[:i])) if i > 0 else []

    def finish(self):
        s = self.srv
        if s.alive():
            try:
                m = s.size()
                s.ask('forceload query', r'orce.?loaded|orce load', 15)
                q = [x for x in s.text(m).split('\n') if re.search(r'orce.?load', x)]
                self.check('no chunk stays forced', any('No force loaded' in x for x in q), (q or ['no answer'])[-1].strip()[-200:])
                if self.first:
                    self.judge_colony('at the end: the colony lives', self.first, self.colony('end'))
                self.facts['heap_after_gc_mb'] = s.heap_used(gc=True)
                if self.spec.get('save_world', True):                     # a stop alone does not always write level.dat (fault G1): the kept world gets the right clock and booked functions
                    s.ask('save-all flush', 'Saved the game', 200)
                    time.sleep(10)
            except Gone as e:
                self.check('the end', False, e)
            x = s.stop()
            self.check('clean stop %d' % s.n, x[1], 'after %d s' % x[0])
        if s.n:
            self.keep_console()
        self.checks_after()
        e = self.errors()
        known = [q for q in e if 'Error loading blueprint: US Military Base:' in q]          # the colony mod asks for a level above the highest one: the same in every rehearsal
        e = [q for q in e if q not in known]
        self.check('new kinds of ERROR lines after the first command', None, '%d%s%s' % (len(e), ' (and %d times the known "Error loading blueprint" for a level that does not exist)' % len(known) if known else '', ''.join('\n      ' + q for q in e[:25])))
        names = self.changed_land(os.path.join(self.r, 'world'), True) if s.n else []
        os.makedirs(os.path.join(self.r, 'world'), exist_ok=True)
        if os.path.exists(os.path.join(self.w, 'level.dat')):
            shutil.copy(os.path.join(self.w, 'level.dat'), os.path.join(self.r, 'world'))
        self.facts['changed_files'] = names
        if self.spec.get('save_world', True):
            for q in KEEP:
                p = os.path.join(self.w, q)
                if os.path.isdir(p):
                    shutil.copytree(p, os.path.join(self.wo, q), ignore=lambda d, n: [x for x in n if PLAYERISH.search(x)])
                elif os.path.exists(p):
                    shutil.copy(p, self.wo)

    def checks_after(self):
        for line in self.spec.get('checks', []):
            try:
                self.shell(line)
            except Exception as e:
                self.check('check: ' + line[:100], False, e)

    def write(self):
        s, bad = self.srv, [c for c in self.checks if c[1] == 'FAIL']
        verdict = 'PASS' if self.checks and not bad else 'FAIL'
        self.facts.update(name=self.spec['name'], verdict=verdict, base=self.spec['base'], commands=self.spec['commands'], files={f: sha(os.path.join(FILES, f)) for f in self.spec.get('files', []) if os.path.isfile(os.path.join(FILES, f))},
                          checks=self.checks, typed=self.typed, memory_max_mb=s.rss_max, heap_max_mb=s.heap_max, minutes=round((time.time() - self.t0) / 60, 1), machine='%d x %s' % (os.cpu_count(), next((l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')), '?')),
                          commit=os.environ.get('GITHUB_SHA', ''), run=os.environ.get('GITHUB_RUN_ID', ''))
        json.dump(self.facts, open(os.path.join(self.r, 'result.json'), 'w'), indent=1)
        with open(os.path.join(self.r, 'console.txt'), 'w') as f:
            f.write('\n'.join(self.console))
        md = ['# %s: %s' % (self.spec['name'], verdict), '', '%s minutes, %d server start(s) (%s s), memory at most %d MB, machine %s, base "%s", files %s' % (
            self.facts['minutes'], s.n, ', '.join(map(str, self.facts.get('boots_s', []))), s.rss_max, self.facts['machine'], self.spec['base'].get('name'), ', '.join('%s %s' % (k, v[:12]) for k, v in self.facts['files'].items()) or 'none'), '']
        md += ['- **%s** %s: %s' % (w, n, t.replace('\n', '\n  ')) for n, w, t in self.checks]
        for t in self.typed:
            md += ['', '### %s' % t['command'], '```'] + ['%s  %s' % (a, b[:500]) for a, b in t['chat'][:200]] + ['```']
        text = '\n'.join(md) + '\n'
        open(os.path.join(self.r, 'report.md'), 'w').write(text)
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write(text[:200000])
        say('=== %s: %s (%d checks, %d FAIL), %s minutes' % (self.spec['name'], verdict, len(self.checks), len(bad), self.facts['minutes']))
        return 0 if verdict == 'PASS' else 1

    def run(self):
        guard = threading.Timer(max(1, self.end + 420 - time.time()), self.srv.kill)          # whatever hangs: the result comes back
        guard.daemon = True
        guard.start()
        try:
            self.prepare()
            self.start()
            for line in self.spec['commands']:
                if time.time() > self.end:
                    self.check('time', False, 'the %d minutes of this job were over before: %s' % (self.spec.get('minutes', 40), line))
                    break
                say('--- ' + line)
                self.step(line)
        except Gone as e:
            self.check('the server', False, e)
        except (Exception, SystemExit) as e:
            traceback.print_exc()
            self.check('the test program', False, '%s: %s' % (type(e).__name__, e))
        try:
            self.finish()
        except Exception as e:
            traceback.print_exc()
            self.check('the end of the test program', False, '%s: %s' % (type(e).__name__, e))
        return self.write()


if __name__ == '__main__':
    spec = json.load(open(os.path.join(JOB, 'job.json')))
    say('job %s: base %s, files %s, %d command(s), %d MB of memory free, %d processors' % (spec['name'], spec['base'], spec.get('files', []), len(spec['commands']), available(), os.cpu_count()))
    sys.exit(Job(spec, *(sys.argv[1:4] or ['server', 'result', 'world-out'])).run())
