#!/usr/bin/env python3
"""Tests for scripts/base_kit.py and .github/workflows/base-kit.yml. All files are stand-ins in throw-away folders.
  * most runs talk to `Server` below, an FTP session played inside this process: it can refuse a login, spoil a file, or die at
    any single command, and it does the worst thing where the real server's behaviour is not known (rmdir of a full folder)
  * RealLftp goes through the real lftp (scripts/fake_lftp.py, a local folder), OverFtp through the real lftp over FTP
    (scripts/mini_ftp.py)
Whatever a test does, Env.run looks after every run that no password, address or player name was printed or kept.
Needs lftp installed.   Run: python3 scripts/test_base_kit.py"""
import contextlib
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOL = os.path.join(HERE, 'base_kit.py')
sys.path.insert(0, HERE)
os.environ.pop('LFTP_CMD', None)
import base_kit as B                 # noqa: E402
from mini_ftp import MiniFTP         # noqa: E402
from test_workflows import options, run_scripts, text_of      # noqa: E402  reads workflow files without a YAML library

OWN = 'blueprints/us-military-base'
STYLE = 'pack/us-military-base/dist/US Military Base'
HILL, COLONY, SCRIPT = 'world4/datapacks/hill_pack.zip', 'world4/datapacks/colony_pack.zip', B.SCRIPTS + '/colony_base.js'
STRUCT, COL = 'config/structurize-server.toml', 'config/minecolonies-server.toml'
MCMETA = json.dumps({'pack': {'pack_format': 48, 'description': 'test'}})
TOML1 = ('#All configuration items related to the core gameplay\r\n[gameplay]\r\n\t#Should the default schematics be ignored\r\n'
         '\tignoreSchematicsFromJar = false\r\n\t#Max world operations per tick. [Default: 1000, min: 0, max: 100000]\r\n'
         '\t# Default: 1000\r\n\t# Range: 0 ~ 100000\r\n\tmaxOperationsPerTick = 1000\r\n\titeratorType = "default"\r\n\r\n'
         '#Configuration related to scan tool teleportation\r\n[teleport]\r\n\tteleportAllowed = true\r\n').encode()
TOML2 = ('[gameplay]\n\t#Should workers work during the rain? [Default: false]\n\tworkersalwaysworkinrain = false\n\n[research]\n'
         '\tresearchresetcost = ["minecolonies:ancienttome:1"]\n').encode()
PASSWORD, ADDRESS, PLAYER = 'hunter2secret', '203.0.113.77', 'Notch_the_2nd'
PROPS = ('#Minecraft server properties\n#Thu Dec 24 05:00:00 PST 2026\nenable-rcon=true\nlevel-name=world4\nmotd=A \\u00A7aServer\n'
         'rcon.password=%s\nrcon.port=31337\nresource-pack=\nresource-pack-sha1=\nserver-ip=%s\n' % (PASSWORD, ADDRESS)).encode()
LOG = ('[24Dec2026 04:00:32.135] [main/INFO] [cpw.mods.modlauncher.Launcher/MODLAUNCHER]: ModLauncher running: args [--gameDir, .]\n'
       '[24Dec2026 10:39:59.001] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: %s[/%s:51234] logged in\n' % (PLAYER, ADDRESS))
STOP = ('[24Dec2026 10:41:03.176] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: Stopping server\n'
        '[24Dec2026 10:41:03.291] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: Saving worlds\n')
URL, SHA1 = 'https://github.com/x/y/releases/download/v1/uniforms.zip', hashlib.sha1(b'UNIFORMS').hexdigest()
OFFER = [{'kind': 'property', 'key': 'resource-pack', 'new': URL}, {'kind': 'property', 'key': 'resource-pack-sha1', 'new': SHA1}]


def zip_bytes(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        for name, text in {'pack.mcmeta': MCMETA, **files}.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 12, 24, 0, 0, 0)), text)
    return out.getvalue()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tree(root):
    """{relative name: bytes}, folders with a slash at the end. Without the backups the real lftp makes when it overwrites a file
    of a LOCAL folder (name~20261224120000~); over FTP it makes none (test_no_stray_files_and_no_odd_commands)."""
    out = {}
    for dp, dns, fns in os.walk(root):
        for d in dns:
            out[os.path.relpath(os.path.join(dp, d), root) + '/'] = b''
        for f in fns:
            if not re.search(r'~\d{14}~$', f):
                out[os.path.relpath(os.path.join(dp, f), root)] = B.read(os.path.join(dp, f))
    return out


class Dead(BaseException):
    """The runner is gone in the middle of a run."""


class Server:
    """What lftp and the FTP server do with the commands of base_kit.py, on a local folder."""
    def __init__(self, root):
        self.root, self.log, self.sessions = root, [], 0
        self.die_at = self.login_from = None               # the n-th command / session of the run
        self.unread, self.spoil, self.words = set(), {}, {}  # paths; {path: how often}; {path: answer to a get}

    def run_lftp(self, script, timeout=None):
        self.sessions += 1
        lines, rc, self.cwd = [], 0, ''
        for text in script.splitlines():
            w = shlex.split(text)
            if not w or w[0] in ('set', 'bye') or rc and 'set cmd:fail-exit yes' in script:
                continue
            then = w[w.index('&&') + 2] if '&&' in w else None
            w = w[:w.index('&&')] if then else w
            self.log.append(w)
            dying = self.die_at is not None and len(self.log) >= self.die_at
            if self.login_from and self.sessions >= self.login_from:
                said = ['%s: Login failed: 530 User not found' % w[0]]
            else:
                said = getattr(self, w[0])([x for x in w[1:] if x[0] != '-' or w[0] == 'put'], dying)
            if dying:
                raise Dead
            rc = 1 if said and w[0] != 'ls' else 0
            lines += said + ([then] if then and not rc else [])
        return rc, lines

    def at(self, path):
        return os.path.join(self.root, path)

    def no(self, cmd, path):
        return ['%s: Access failed: 550 path does not exists (%s)' % (cmd, path)]

    def get(self, w, dying):
        path, local = w[0], w[1]
        if path in self.unread:
            return ['get: Fatal error: max-retries exceeded']
        if path in self.words:
            return ['get: ' + self.words[path]]
        if not os.path.isfile(self.at(path)):
            return self.no('get', path)
        if not dying:
            shutil.copyfile(self.at(path), local)
        return []

    def put(self, w, dying):
        data, path = B.read(w[0]), w[2]
        if not os.path.isdir(os.path.dirname(self.at(path)) or '.'):
            return self.no('put', path)
        if self.spoil.get(path, 0) > 0:
            self.spoil[path] -= 1
            data = bytes(b ^ 0x55 for b in data)
        with open(self.at(path), 'wb') as f:                # a death in here leaves the first half
            f.write(data[:len(data) // 2] if dying else data)
        return []

    def rm(self, w, dying):
        if not os.path.isfile(self.at(w[0])):
            return self.no('rm', w[0]) if '-f' not in self.log[-1] else []
        if not dying:
            os.remove(self.at(w[0]))
        return []

    def mkdir(self, w, dying):
        if not dying:
            os.makedirs(self.at(w[0]), exist_ok=True)
        return []

    def rmdir(self, w, dying):
        if not dying:
            shutil.rmtree(self.at(w[0]))                    # the worst a server could do; base_kit must never let it come to that
        return []

    def cd(self, w, dying):
        self.cwd = w[0]
        return [] if os.path.isdir(self.at(w[0])) else self.no('cd', '/' + w[0])

    def ls(self, w, dying):
        top = self.at(self.cwd)
        return ['%s 1 none none %d Dec 24 04:05 %s' % ('drwxrwx---' if os.path.isdir(os.path.join(top, n)) else '-rw-rw----',
                os.path.getsize(os.path.join(top, n)), n) for n in sorted(os.listdir(top))]


class Env:
    """A stand-in repo and server."""
    def __init__(self, case, offer=False):
        self.w = tempfile.mkdtemp()
        case.addCleanup(shutil.rmtree, self.w, True)
        self.case, self.repo, self.srv, self.tmp = case, *(os.path.join(self.w, n) for n in ('repo', 'srv', 'tmp'))
        self.summary = os.path.join(self.w, 'summary.md')
        os.makedirs(self.tmp)
        self.kit = {'entries': [
            {'kind': 'blueprint', 'source': STYLE, 'destination': OWN},
            {'kind': 'datapack', 'source': 'pack/datapacks/hill_pack.zip', 'destination': HILL},
            {'kind': 'datapack', 'source': 'pack/datapacks/colony_pack.zip', 'destination': COLONY},
            {'kind': 'script', 'source': 'pack/basekit/colony_base.js', 'destination': SCRIPT},
            {'kind': 'setting', 'destination': STRUCT, 'section': 'gameplay', 'key': 'maxOperationsPerTick', 'old': 1000, 'new': 50},
            {'kind': 'setting', 'destination': COL, 'section': 'gameplay', 'key': 'workersalwaysworkinrain', 'old': False,
             'new': True}] + (OFFER if offer else [])}
        self.here(STYLE + '/pack.json', json.dumps({'name': 'US Military Base', 'version': '1', 'pack-format': '1',
                                                    'mods': ['structurize', 'minecolonies']}))
        for n, name in enumerate(('icon.png', 'military/barracks1.blueprint', 'military/barracks2.blueprint',
                                  'agriculture/fields/vines.blueprint')):
            self.here(STYLE + '/' + name, (b'\x1f\x8b' if n else b'\x89PNG') + bytes([31, 139, n]) * (300 + 100 * n))
        self.here('pack/datapacks/hill_pack.zip', zip_bytes({'data/hill/function/start.mcfunction': 'say hill'}))
        self.here('pack/datapacks/colony_pack.zip', zip_bytes({'data/colony/function/start.mcfunction': 'say colony'}))
        self.here('pack/basekit/colony_base.js', "ServerEvents.basicCommand('colony', event => {})\n")
        for path, data in ((STRUCT, TOML1), (COL, TOML2), ('server.properties', PROPS), ('world4/level.dat', b'LEVEL'),
                           ('world4/datapacks/airport_to_grassland.zip', zip_bytes({'data/grassland/function/start.mcfunction': 'x'})),
                           (B.SCRIPTS + '/main.js', b'console.info(1)\n'), ('mods/a.jar', b'JAR'),
                           ('world4/serverconfig/readme.txt', b'any server config put here wins'), (B.LOG, LOG + STOP)):
            self.there(path, data)
        self.manifest()
        self.first = tree(self.srv)
        self.server = Server(self.srv)

    def here(self, path, data):
        self.write(os.path.join(self.repo, path), data)

    def there(self, path, data):
        self.write(os.path.join(self.srv, path), data)

    def write(self, path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data if isinstance(data, bytes) else data.encode())

    def read(self, path):
        p = os.path.join(self.srv, path)
        return B.read(p) if os.path.isfile(p) else None

    def tree(self):
        return tree(self.srv)

    def manifest(self):
        """Write kit.json and manifest.json; the lines the tool printed."""
        self.here(B.KIT, json.dumps(self.kit))
        out = io.StringIO()
        with self.inside(out):
            rc = B.main(['manifest'])
        self.case.assertEqual(rc, 0, out.getvalue())
        return out.getvalue()

    def sha(self):
        return sha(B.read(os.path.join(self.repo, B.MANIFEST)))

    @contextlib.contextmanager
    def inside(self, out, **env):
        cwd = os.getcwd()
        os.chdir(self.repo)
        try:
            with mock.patch.dict(os.environ, env), mock.patch.object(sys, 'stdout', out), mock.patch.object(sys, 'stderr', out):
                yield
        finally:
            os.chdir(cwd)

    def env(self, mode, confirm='STOPPED', manifest_sha=None, **more):
        return dict(MODE=mode, CONFIRM=confirm, MANIFEST_SHA256=self.sha() if manifest_sha is None else manifest_sha,
                    GITHUB_RUN_ATTEMPT='1', HOST='ftp.secret.example', FUSER='gp_user_77', FPASS='ftp-secret-pw', SLEEP='0',
                    RUNNER_TEMP=self.tmp, GITHUB_STEP_SUMMARY=self.summary, NOW_UTC='2026-12-24T18:30', **more)

    def run(self, mode, what='run', rc=None, real=None, **more):
        """One run in this process against self.server, or as a program of its own (real = its extra environment). Returns the
        output; when `rc` is given the exit code must be that."""
        for name in ('summary.md', 'repo/' + B.KEPT):
            p = os.path.join(self.w, name)
            shutil.rmtree(p) if os.path.isdir(p) else os.path.exists(p) and os.remove(p)
        env = self.env(mode, **more)
        if real is not None:
            p = subprocess.run([sys.executable, TOOL, what], cwd=self.repo, env={**os.environ, **env, **real}, capture_output=True,
                               text=True)
            self.rc, out = p.returncode, p.stdout + p.stderr
        else:
            buf = io.StringIO()
            B.HIDE.clear()
            B.X.STARTED = time.monotonic()
            with mock.patch.object(B.F, 'SLEEP', 0), mock.patch.object(B.F, 'run_lftp', self.server.run_lftp):
                with self.inside(buf, **env):
                    self.rc = None
                    try:
                        self.rc = B.main([what])
                    except Dead:
                        pass
            out = buf.getvalue()
        self.keeps_secrets(out)
        if rc is not None:
            self.case.assertEqual(self.rc, rc, out)
        return out

    def keeps_secrets(self, out):
        said = out + (B.read(self.summary).decode() if os.path.exists(self.summary) else '')
        props = self.read('server.properties') or b'nothing'
        for word in (PASSWORD, ADDRESS, PLAYER, '31337', 'Server\n', 'ftp-secret-pw', 'gp_user_77', 'ftp.secret.example', sha(PROPS),
                     sha(props), '%d bytes, sha256 %s' % (len(props), sha(props))):
            self.case.assertNotIn(word, said)
        self.case.assertEqual(os.listdir(self.tmp), [], 'something of server.properties stayed on the runner')
        self.case.assertFalse([n for n in tree(os.path.join(self.repo, B.COPY)) if 'server.properties' in n])
        for name, data in tree(os.path.join(self.repo, B.KEPT)).items():            # this folder becomes a public artifact
            self.case.assertNotIn(PASSWORD.encode(), data, name)
            self.case.assertNotRegex(name, r'\.js$|\.toml$|properties')

    def said(self):
        return B.read(self.summary).decode()

    def writes(self):
        """Every command that could change the server, in order."""
        return [w for w in self.server.log if w[0] not in ('get', 'cd', 'ls')]

    def uploaded(self, offer=False):
        """What the server must hold after a good upload."""
        want = dict(self.first)
        for e in self.entries():
            if e['kind'] in B.FILES:
                want[e['destination']] = B.read(os.path.join(self.repo, e['source']))
                parts = e['destination'].split('/')
                want.update({'/'.join(parts[:n]) + '/': b'' for n in range(1, len(parts))})
        want[STRUCT] = TOML1.replace(b'maxOperationsPerTick = 1000', b'maxOperationsPerTick = 50')
        want[COL] = TOML2.replace(b'inrain = false', b'inrain = true')
        if offer:
            want['server.properties'] = PROPS.replace(b'resource-pack=\n', b'resource-pack=%s\n' % URL.encode()).replace(
                b'resource-pack-sha1=\n', b'resource-pack-sha1=%s\n' % SHA1.encode())
        return want

    def entries(self):
        return json.loads(B.read(os.path.join(self.repo, B.MANIFEST)))['entries']

    def gone(self):
        """What the server must hold after a good undo: everything as before, only an empty folder may stay."""
        return {**self.first, 'blueprints/': b''}


class Case(unittest.TestCase):
    def setUp(self):
        self.maxDiff = 3000
        self.addCleanup(setattr, B.X, 'STARTED', B.X.STARTED)
        self.e = Env(self)

    def same_tree(self, want):
        have = self.e.tree()
        self.assertEqual(sorted(have), sorted(want))
        self.assertEqual({n for n in want if have[n] != want[n]}, set())

    def refused(self, mode, *words, **kw):
        """The run stops red before the first write and says why."""
        before = self.e.tree()
        out = self.e.run(mode, rc=1, **kw)
        for w in words:
            self.assertIn(w, out)
        self.assertEqual(self.e.writes(), [])
        self.assertEqual(self.e.tree(), before)
        return out


# ================================================================ the kit in the repo
class Manifest(Case):
    def test_it_lists_every_file_with_size_and_sha256(self):
        entries = self.e.entries()
        files = {e['destination']: e for e in entries if 'source' in e}
        self.assertEqual(len(files), 5 + 2 + 1)
        for dst, e in files.items():
            data = B.read(os.path.join(self.e.repo, e['source']))
            self.assertEqual((e['size'], e['sha256']), (len(data), sha(data)), dst)
        self.assertEqual([e['kind'] for e in entries], ['blueprint'] * 5 + ['datapack'] * 2 + ['script'] + ['setting'] * 2)
        self.assertEqual(entries[4]['destination'], OWN + '/pack.json')             # the last of the style pack
        text = B.read(os.path.join(self.e.repo, B.MANIFEST)).decode()
        self.assertEqual(len(text.split('\n')), 3 + len(entries) + 3)               # one line for each entry
        before = self.e.sha()
        self.assertIn(before, self.e.manifest())                                   # the same files give the same manifest
        self.assertEqual(self.e.sha(), before)

    def test_the_review_says_what_is_in_it(self):
        out = self.e.manifest()
        for w in ('style pack "US Military Base", version 1: 5 files', 'starts with /function hill:start, does nothing by itself',
                  'maxOperationsPerTick: 1000 -> 50', 'workersalwaysworkinrain: false -> true'):
            self.assertIn(w, out)

    def test_a_changed_missing_or_new_file_is_refused_before_any_contact(self):
        path = os.path.join(self.e.repo, STYLE, 'military/barracks1.blueprint')
        old = B.read(path)
        for change in ('changed', 'gone', 'new'):
            if change == 'changed':
                self.e.write(path, old[:-1] + b'x')                                # same size, other content
            elif change == 'gone':
                os.remove(path)
            else:
                self.e.write(path, old)
                self.e.here(STYLE + '/military/barracks3.blueprint', b'new')
            for mode in B.MODES:
                for what in ('guard', 'run'):
                    out = self.e.run(mode, what, rc=1)
                    self.assertIn('REFUSED: pack/basekit/manifest.json does not fit the files of this commit: ' + OWN + '/military/'
                                  'barracks%s.blueprint' % ('3' if change == 'new' else '1'), out)
                    self.assertIn('nothing on the server was touched', self.e.said())
        self.assertEqual(self.e.server.log, [])

    def test_a_manifest_changed_by_hand_is_refused(self):
        path = os.path.join(self.e.repo, B.MANIFEST)
        good = B.read(path).decode()
        for bad in (good.replace('world4/datapacks/hill_pack.zip', 'mods/hill_pack.zip'), good.replace('"new": 50', '"new": 5'),
                    good + '\n', good.replace('"entries"', '"entrys"'), '', '[]', '{"entries": [1, 2]}', '{"entries": 5}', '{"entries": null}',
                    good.replace('\n', '\r\n')):
            self.e.write(path, bad)
            self.assertIn('REFUSED', self.e.run('upload', rc=1))
        os.remove(path)
        self.assertIn('there is no kit yet', self.e.run('check', rc=1, manifest_sha=''))
        self.assertEqual(self.e.server.log, [])

    def kit_refused(self, *words, **changes):
        """The same kit with one entry changed (n = its number), or another list of entries."""
        kit = json.loads(json.dumps(self.e.kit))
        n = changes.pop('n', None)
        if n is not None:
            kit['entries'][n].update(changes)
        else:
            kit['entries'] += changes['more']
        with self.assertRaises(B.Refused) as c:
            B.check_entries(B.expand(kit, self.e.repo), self.e.repo)
        for w in words:
            self.assertIn(w, str(c.exception))

    def test_closed_lists_of_places(self):
        self.e.here('pack/x.jar', b'x')
        self.e.here('pack/x.json', b'{}')
        for n, dst in ((0, 'blueprints/clients/abc'), (0, 'config'), (0, 'blueprints'), (0, '../blueprints/x'), (0, 'blueprints/a/../b'),
                       (0, 'blueprints/.x'), (1, 'mods/hill_pack.zip'), (1, 'world4/hill_pack.zip'), (1, 'world4/datapacks/a b.zip'),
                       (1, 'world4/datapacks/x.jar'), (1, 'world/datapacks/x.zip'), (3, 'kubejs/startup_scripts/x.js'),
                       (3, 'kubejs/server_scripts/sub/x.js'), (3, 'kubejs/server_scripts/x.sh'), (4, 'config/x.json'),
                       (4, 'server.properties'), (4, 'config/../server.toml'), (4, 'mods/x.toml')):
            self.kit_refused('may not go to', n=n, destination=dst)
        for src in ('scripts/base_kit.py', '../x', '/etc/passwd', 'pack/../x', 'pack', 'pack/.git'):
            self.kit_refused('must be a file or folder below pack/', n=1, source=src)
        self.kit_refused('not in this repo', n=1, source='pack/nothing.zip')
        self.kit_refused('the kind must be one of', n=1, kind='mod')
        self.kit_refused('needs', n=1, replce=True)                                 # a misspelt field is not ignored
        self.kit_refused('"replace" may only be true', n=1, replace='yes')
        self.kit_refused('"reviewed" only a list', n=1, reviewed='data/minecraft/tags/function/load.json')
        self.kit_refused('two entries', more=[dict(self.e.kit['entries'][1], source='pack/datapacks/colony_pack.zip')])
        self.kit_refused('more than 1', more=[{'kind': 'script', 'source': 'pack/basekit/colony_base.js', 'destination': B.SCRIPTS + '/b.js'}])
        self.kit_refused('more than 5', more=[dict(self.e.kit['entries'][4], key='k%d' % i) for i in range(4)])
        self.kit_refused('one style pack at most', more=[dict(self.e.kit['entries'][0], destination='blueprints/two')])
        for kit in ({}, [], {'entries': []}, {'entries': 'x'}, {'entries': [1]}):
            with self.assertRaises(B.Refused):
                B.expand(kit, self.e.repo)

    def test_a_folder_with_something_odd_in_it_is_refused_whole(self):
        for name in ('.DS_Store', 'notes.txt', 'military/a"b.blueprint', 'military/$(id).blueprint', 'a\nb.png'):
            self.e.here(STYLE + '/' + name, b'x')
            self.kit_refused('may not go to', n=0)
            os.remove(os.path.join(self.e.repo, STYLE, name))
        os.symlink('/etc/passwd', os.path.join(self.e.repo, STYLE, 'link.png'))
        self.kit_refused('not a plain file', n=0)

    def test_a_file_is_what_its_name_says(self):
        for name in ('military/barracks1.blueprint', 'icon.png'):
            path = os.path.join(self.e.repo, STYLE, name)
            old = B.read(path)
            self.e.write(path, b'version https://git-lfs.github.com/spec/v1\n')      # what a file is when its content was not fetched
            self.kit_refused('is not what its name says', n=0)
            self.e.write(path, b'')
            self.kit_refused('has 0 bytes', n=0)
            self.e.write(path, old)

    def test_the_style_pack_needs_a_pack_json_the_game_accepts(self):
        path = os.path.join(self.e.repo, STYLE, 'pack.json')
        good = json.loads(B.read(path))
        for bad in ('{', '{}', json.dumps(dict(good, **{'pack-format': 2})), json.dumps(dict(good, name='a\nb'))):
            self.e.write(path, bad)
            self.kit_refused('pack.json', n=0)
        os.remove(path)
        self.kit_refused('no pack.json directly in its folder', n=0)

    def test_data_packs_do_nothing_by_themselves(self):
        name = 'pack/datapacks/hill_pack.zip'
        load = 'data/minecraft/tags/function/load.json'
        self.e.here(name, zip_bytes({'data/hill/function/start.mcfunction': 'x', load: '{"values": ["hill:start"]}'}))
        self.kit_refused('could act without a typed command: ' + load, n=1)
        with self.assertRaises(B.Refused) as c:
            B.check_entries(B.expand(self.e.kit, self.e.repo), self.e.repo)
        self.e.kit['entries'][1] = json.loads(str(c.exception).split('run the same command again: ')[1])      # as it tells the lead
        self.assertEqual(self.e.kit['entries'][1]['reviewed'], [load])
        self.assertIn('acts by itself with: ' + load, self.e.manifest())
        for files, word in (({'data/colony/function/start.mcfunction': 'x'}, 'both define colony:start'),
                            ({'data/minecraft/function/start.mcfunction': 'x', load: '{}'}, 'one name space of its own'),
                            ({'data/hill/tags/block/a.json': '{}'}, 'one name space of its own'),
                            ({'pack.mcmeta': '{}'}, 'pack.mcmeta')):
            self.e.here(name, zip_bytes(files))
            self.kit_refused(word, n=1)
        self.e.here(name, b'PK but not a zip')
        self.kit_refused('not a readable zip', n=1)
        self.e.here(name, zip_bytes({'data/hill/function/start.mcfunction': 'x'}))
        self.kit_refused('is not uploaded any more', n=2, destination='world4/datapacks/airport_to_grassland.zip')

    def test_values_are_checked(self):
        for old, new in ((50, 50), (1000, True), (1000, '50'), (1000, None), (1000, [1]), ('a"b', 'c'), ('a\\', 'c'), ('a', 'b\nc')):
            self.kit_refused('two different values', n=4, old=old, new=new)
        for change in ({'section': 'a]b'}, {'key': 'a b'}, {'key': ''}, {'section': 'a..b'}):
            self.kit_refused('plain names', n=4, **change)
        for bad in ({'key': 'rcon.password', 'new': 'x'}, {'key': 'level-name', 'new': 'x'}, {'key': 'resource-pack', 'new': 'http://x/y'},
                    {'key': 'resource-pack', 'new': 'https://x/y\nlevel-name=world'}, {'key': 'resource-pack-sha1', 'new': 'x' * 40},
                    {'key': 'require-resource-pack', 'new': True}, {'key': 'require-resource-pack', 'new': 'false'}):
            self.kit_refused('can be set', more=[dict(bad, kind='property')])
        self.kit_refused('needs both', more=OFFER[:1])
        self.kit_refused('is not a text file' if self.e.here('pack/basekit/colony_base.js', b'\xff\xfe\x00') else 'text file', n=3)

    def test_the_manifest_in_this_repo_fits_its_files(self):
        """The real kit: somebody changed a file of it, or kit.json, and has not written the manifest again."""
        kit = B.load_kit(ROOT)
        self.assertEqual(kit['style']['name'], 'US Military Base')
        self.assertEqual(kit['folder'], OWN)


class Add(Case):
    """base_kit.py add: finished files come in with one command, from a path or from a commit."""
    def setUp(self):
        super().setUp()
        self.other = os.path.join(self.e.w, 'elsewhere')
        self.git('init', '-q', '-b', 'main')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'kit')

    def git(self, *args):
        return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', *args],
                              cwd=self.e.repo, check=True, capture_output=True, text=True).stdout.strip()

    def add(self, *names, rc=0):
        out = io.StringIO()
        with self.e.inside(out):
            got = B.main(['add', *names])
        self.assertEqual(got, rc, out.getvalue())
        return out.getvalue()

    def test_two_zips_and_a_script_from_disk_with_one_command(self):
        self.e.kit['entries'] = [e for e in self.e.kit['entries'] if e['kind'] in ('setting', 'blueprint')]
        self.e.kit['entries'][0]['replace'] = True
        self.e.manifest()
        files = {'hill_pack.zip': zip_bytes({'data/hill/function/start.mcfunction': 'new'}),
                 'colony_pack.zip': zip_bytes({'data/colony/function/start.mcfunction': 'new'}), 'colony_base.js': b'console.info(1)\n'}
        for n, data in files.items():
            self.e.write(os.path.join(self.other, n), data)
        out = self.add(*(os.path.join(self.other, n) for n in files))
        entries = {e['destination']: e for e in self.e.entries()}
        for dst, n, place in ((HILL, 'hill_pack.zip', 'pack/datapacks/'), (COLONY, 'colony_pack.zip', 'pack/datapacks/'),
                              (SCRIPT, 'colony_base.js', 'pack/basekit/')):
            self.assertEqual(entries[dst]['source'], place + n)
            self.assertEqual(entries[dst]['sha256'], sha(files[n]))
            self.assertEqual(B.read(os.path.join(self.e.repo, place + n)), files[n])
        self.assertIn('sha256 ' + self.e.sha(), out)
        kit = json.loads(B.read(os.path.join(self.e.repo, B.KIT)))['entries']
        self.assertEqual([e['kind'] for e in kit], ['blueprint', 'datapack', 'datapack', 'script', 'setting', 'setting'])
        self.assertTrue(kit[0]['replace'])                                          # what was there stays as it was
        self.assertEqual((kit[4]['old'], kit[5]['new']), (1000, True))
        self.e.write(os.path.join(self.other, 'hill_pack.zip'), zip_bytes({'data/hill/function/start.mcfunction': 'newer'}))
        self.add(os.path.join(self.other, 'hill_pack.zip'))                         # a second time: replaced, not doubled
        self.assertEqual(len(json.loads(B.read(os.path.join(self.e.repo, B.KIT)))['entries']), 6)
        self.e.run('upload', rc=0)

    def test_a_newer_build_after_the_upload(self):
        self.e.run('upload', rc=0)
        newer, path = zip_bytes({'data/hill/function/start.mcfunction': 'the mistake is gone'}), os.path.join(self.other, 'hill_pack.zip')
        self.e.write(path, newer)
        self.add(path)
        self.e.server.log.clear()
        self.assertIn('take the new files into the kit with `add --replace`', self.refused('upload', 'taken by files of another content: ' + HILL))
        self.assertIn('(may replace other content)', self.add('--replace', path))
        self.assertEqual([e['destination'] for e in self.e.entries() if e.get('replace')], [HILL])
        self.e.run('upload', rc=0)
        self.assertEqual(self.e.read(HILL), newer)
        self.same_tree(self.e.uploaded())

    def test_a_style_pack_exactly_as_it_was_committed(self):
        self.git('checkout', '-q', '-b', 'other')
        self.git('rm', '-q', STYLE + '/military/barracks2.blueprint')
        self.e.here(STYLE + '/military/barracks7.blueprint', b'\x1f\x8b\r\nno line ends are changed\r\n')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'version 2')
        commit = self.git('rev-parse', 'HEAD')
        self.git('checkout', '-q', 'main')
        self.e.here(STYLE + '/military/barracks8.blueprint', b'\x1f\x8bnever committed')
        for what in ('other:' + STYLE, commit[:9] + ':' + STYLE + '/'):
            self.assertIn('5 file(s) from commit %s, %s' % (commit, STYLE), self.add(what))
            self.git('add', '-A')
            self.assertEqual(self.git('write-tree', '--prefix=%s/' % STYLE), self.git('rev-parse', '%s:%s' % (commit, STYLE)))
        names = [e['destination'] for e in self.e.entries()]
        self.assertIn(OWN + '/military/barracks7.blueprint', names)
        for gone in ('2', '8'):
            self.assertNotIn(OWN + '/military/barracks%s.blueprint' % gone, names)

    def test_a_script_from_another_place_of_a_branch(self):
        self.git('checkout', '-q', '-b', 'other')
        self.e.here('scripts/colony/colony_base.js', 'console.info("proven")\n')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'script')
        self.git('checkout', '-q', 'main')
        self.add('other:scripts/colony/colony_base.js')
        self.assertEqual(B.read(os.path.join(self.e.repo, 'pack/basekit/colony_base.js')), b'console.info("proven")\n')

    def test_what_cannot_be_added(self):
        for name, data in (('x.jar', b'x'), ('folder/readme.txt', b'x'), ('bad.zip', b'PK no zip'), ('second.js', b'x'), ('Big Name.zip', b'PK')):
            self.e.write(os.path.join(self.other, name), data)
        good = os.path.join(self.other, 'hill_pack.zip')
        self.e.write(good, zip_bytes({'data/hill/function/start.mcfunction': 'a newer one'}))
        for what, word in (('nothing.zip', 'there is no file or folder'), ('nobranch:pack/x.zip', 'git rev-parse'), ('main:pack/x.zip', 'git cat-file'),
                           (self.other + '/x.jar', 'is neither a zip'), (self.other + '/folder', 'is neither a zip'), ('main:pack/basekit', 'is neither a zip'),
                           (self.other + '/bad.zip', 'not a readable zip'), (self.other + '/second.js', 'more than 1 entries of the kind script'),
                           (self.other + '/Big Name.zip', 'may not go to')):
            self.assertIn(word, self.add(good, what, rc=1))
            self.assertEqual(self.git('status', '--porcelain'), '')                 # not even the good one of the two was taken
        for nothing in ((), ('--replace',)):
            self.assertIn('base_kit.py add WHAT', self.add(*nothing, rc=2))
        for bad in ('[]', '{"entries": [1]}', '{"entries": {}}', '{', ''):
            self.e.here(B.KIT, bad)
            self.assertIn('REFUSED', self.add(good, rc=1))
            self.assertEqual(self.git('status', '--porcelain'), 'M ' + B.KIT)


class Request(Case):
    def test_writing_needs_the_word_the_sha_and_a_new_run(self):
        good = self.e.sha()
        for mode in B.WRITE_MODES:
            for kw, word in (({'confirm': ''}, 'type STOPPED'), ({'confirm': 'stopped'}, 'type STOPPED'),
                             ({'manifest_sha': ''}, 'manifest_sha256 is empty'), ({'manifest_sha': 'f' * 64}, 'is not the one you mean'),
                             ({'manifest_sha': good[:-1]}, 'is not the one you mean')):
                for what in ('guard', 'run'):
                    self.assertIn(word, self.e.run(mode, what, rc=1, **kw))
        env = self.e.env
        with mock.patch.object(self.e, 'env', lambda mode, **k: {**env(mode, **k), 'GITHUB_RUN_ATTEMPT': '2'}):
            self.assertIn('Start a NEW run', self.e.run('upload', rc=1))
        self.assertIn('mode must be one of', self.e.run('install', rc=1))
        self.assertEqual(self.e.server.log, [])
        self.assertIn('request OK: mode=upload', self.e.run('upload', 'guard', rc=0, manifest_sha=' %s ' % good.upper()))

    def test_nothing_is_written_around_the_restart_of_the_server(self):
        for now, near in (('2026-12-24T11:39', False), ('2026-12-24T11:41', True), ('2026-12-24T12:09', True), ('2026-12-24T12:11', False),
                          ('2026-12-24T18:30', False), ('2026-12-24T20:00', False), ('2026-12-24T23:50', True), ('2026-12-25T00:05', True),
                          ('2026-07-01T11:00', True), ('2026-07-01T12:00', False)):             # 4 o'clock in summer time
            env = {**self.e.env('upload'), 'NOW_UTC': now}
            with self.e.inside(io.StringIO(), **env):
                self.assertEqual(bool(B.near_restart()), near, now)
                if near:
                    for mode in B.WRITE_MODES:
                        with self.assertRaisesRegex(B.Refused, 'restarts by itself at'):
                            B.request({**env, 'MODE': mode})
                    B.request({**env, 'MODE': 'check'})

    def test_check_needs_neither_but_a_typed_sha_must_fit(self):
        self.e.run('check', rc=0, confirm='', manifest_sha='')
        self.assertIn('is not the one you mean', self.e.run('check', rc=1, confirm='', manifest_sha='f' * 64))

    def test_the_offered_resource_pack_is_downloaded_and_compared(self):
        self.e = Env(self, offer=True)
        for data, rc, word in ((b'UNIFORMS', 0, '8 bytes, its sha1 is the one the kit names'), (b'other', 1, 'the kit names ' + SHA1),
                               (OSError('HTTP Error 404: Not Found'), 1, 'cannot be downloaded without a login')):
            answer = {'side_effect': data} if isinstance(data, Exception) else {'return_value': io.BytesIO(data)}
            with mock.patch.object(B.urllib.request, 'urlopen', **answer) as m:
                self.assertIn(word, self.e.run('upload', 'guard', rc=rc))
                self.assertEqual(m.call_args[0][0], URL)
                self.assertIn('request OK', self.e.run('undo', 'guard', rc=0))      # an undo does not depend on it
        self.assertEqual(self.e.server.log, [])


# ================================================================ one value in a file
class Values(unittest.TestCase):
    E = {'kind': 'setting', 'destination': 'config/x.toml', 'section': 'gameplay', 'key': 'speed', 'old': 1, 'new': 2}

    def toml(self, text, **e):
        e = dict(self.E, **e)
        return B.set_toml(text.encode(), e, e['new']).decode()

    def test_only_the_value_changes(self):
        for before, after, e in (
                ('[gameplay]\r\n\tspeed = 1\r\nb = 2\r\n', '[gameplay]\r\n\tspeed = 2\r\nb = 2\r\n', {}),
                ('[gameplay]\nspeed=1', '[gameplay]\nspeed=2', {}),
                ('[gameplay]\nspeed   =   1   # as fast as 1\n', '[gameplay]\nspeed   =   2   # as fast as 1\n', {}),
                ('[a]\nspeed = 1\n[gameplay]\nspeed = 1\n[b]\nspeed = 1\n', '[a]\nspeed = 1\n[gameplay]\nspeed = 2\n[b]\nspeed = 1\n', {}),
                ('[gameplay]\n#speed = 1\nspeed = 1\nspeedy = 1\n', '[gameplay]\n#speed = 1\nspeed = 2\nspeedy = 1\n', {}),
                ('speed = 1\n[gameplay]\nx = 1\n', 'speed = 2\n[gameplay]\nx = 1\n', {'section': ''}),
                ('[a.gameplay]\n"speed" = 1\n', '[a.gameplay]\n"speed" = 2\n', {'section': 'a.gameplay'}),
                ('[gameplay]\nspeed = true\n', '[gameplay]\nspeed = false\n', {'new': False}),
                ('[gameplay]\nspeed = 0.5\n', '[gameplay]\nspeed = 1.0\n', {'new': 1.0}),
                ("[gameplay]\nspeed = 'old one'\n", '[gameplay]\nspeed = "new one"\n', {'new': 'new one'}),
                ('[gameplay]\nspeed = "a # b" # c\n', '[gameplay]\nspeed = "d" # c\n', {'new': 'd'}),
                ('[gameplay]\nspeed = 2\n', '[gameplay]\nspeed = 2\n', {}),
                ('[gameplay]\nnote = """\nspeed = 1\n"""\nspeed = 1\n', '[gameplay]\nnote = """\nspeed = 1\n"""\nspeed = 2\n', {})):
            self.assertEqual(self.toml(before, **e), after)

    def test_a_key_that_is_not_there_exactly_once_is_refused(self):
        for text in ('', '[gameplay]\n', '[gameplay]\n#speed = 1\n', '[gameplay]\nspeed = 1\nspeed = 1\n', '[other]\nspeed = 1\n',
                     '[gameplay]\nspeed = 1\n[gameplay]\n', '[gameplay]\nSpeed = 1\n', '[gameplay]\nspeed = [1]\n', '[gameplay]\nspeed = 1.0\n',
                     '[gameplay]\nspeed = "1"\n', '[gameplay]\nspeed = true\n', 'gameplay = {speed = 1}\n', '[gameplay.speed]\nx = 1\n',
                     '[gameplay]\nnote = """\nspeed = 1\n"""\n', '[gameplay]\nspeed = \n', '[gameplay\nspeed = 1\n', '\ufeff[gameplay]\nspeed = 1\n'):
            with self.assertRaises(B.Refused, msg=repr(text)):
                self.toml(text)
        with self.assertRaises(B.Refused):
            B.set_toml(b'[gameplay]\nspeed = 1\nx = "\xff"\n', self.E, 2)

    def prop(self, text, key, value):
        return B.set_prop(text.encode('latin-1'), {'key': key}, value).decode('latin-1')

    def test_server_properties_line_by_line(self):
        for before, after in (
                ('a=1\nresource-pack=\nb=2\n', 'a=1\nresource-pack=%s\nb=2\n'), ('a=1\r\nresource-pack=\r\nb=2\r\n', 'a=1\r\nresource-pack=%s\r\nb=2\r\n'),
                ('a=1\nb=2\n', 'a=1\nb=2\nresource-pack=%s\n'), ('a=1\r\nb=2', 'a=1\r\nb=2\r\nresource-pack=%s\r\n'), ('', 'resource-pack=%s\n'),
                ('resource-pack = https\\://old/x\n', 'resource-pack=%s\n'), ('#resource-pack=x\nresource-packs=y\n', '#resource-pack=x\nresource-packs=y\nresource-pack=%s\n'),
                ('m=\xa7a \\u00a7\nresource-pack\n', 'm=\xa7a \\u00a7\nresource-pack=%s\n')):
            self.assertEqual(self.prop(before, 'resource-pack', URL), after % URL)
            self.assertEqual(B.prop_value((after % URL).encode('latin-1'), 'resource-pack'), URL)
        escaped = 'resource-pack=%s\n' % URL.replace(':', '\\:')                    # as Java writes it back: the same value
        self.assertEqual(self.prop(escaped, 'resource-pack', URL), escaped)
        self.assertEqual(B.prop_value(b'x=1\n', 'require-resource-pack'), 'false')

    def test_server_properties_that_are_not_clear_are_refused(self):
        for text in ('resource-pack=\nresource-pack=\n', 'resource-pack=\\\n x\n', 'resource-pack=a\nresource-pack:b\n', 'motd=x\\'):
            with self.assertRaises(B.Refused, msg=repr(text)):
                self.prop(text, 'resource-pack', URL)


# ================================================================ whole runs
class Check(Case):
    def test_an_empty_server(self):
        out = self.e.run('check', rc=0, confirm='', manifest_sha='')
        self.assertEqual(self.e.tree(), self.e.first)
        self.assertEqual(self.e.writes(), [])
        for e in self.e.entries():
            if 'source' in e:
                self.assertRegex(out, r'(?m)^missing +%s$' % re.escape(e['destination']))
        for w in ('as before %s [gameplay] maxOperationsPerTick: 1000 (the kit: 1000 -> 50)' % STRUCT, 'level-name: world4',
                  'blueprints: this folder is not on the server yet', 'besides the kit there is airport_to_grassland.zip', 'main.js (16 bytes)',
                  'Check: nothing of the kit is on the server, and it could go up', 'manifest sha256 ' + self.e.sha()):
            self.assertIn(w, out)
        self.assertIn('Nothing was changed', self.e.said())
        self.assertNotIn('motd', out + self.e.said())

    def test_missing_same_different_and_cut_off(self):
        self.e.there(OWN + '/icon.png', B.read(os.path.join(self.e.repo, STYLE, 'icon.png')))
        half = B.read(os.path.join(self.e.repo, STYLE, 'military/barracks2.blueprint'))[:100]
        self.e.there(OWN + '/military/barracks2.blueprint', half)
        self.e.there(OWN + '/pack.json', b'')
        for mark, word in ((None, 'different'), (self.e.sha()[:30], 'different'), ('f' * 64, 'different'), (self.e.sha() + '\n', 'cut off')):
            if mark:                                                                # an upload that is not finished
                self.e.there(B.MARK, mark)
            if word == 'different':
                out = self.refused('check', 'WOULD STOP AN UPLOAD: 2 name(s) of the kit are taken by files of another content: ' + OWN)
            else:
                out = self.e.run('check', rc=0)
                self.assertIn('Check: a part of the kit is on the server', out)
            self.assertEqual('is NOT finished' in out, len(mark or '') > 60)
            for s, name, tail in (('same', 'icon.png', ''), (word, 'military/barracks2.blueprint', ' (100 bytes, sha256 %s)' % sha(half)),
                                  (word, 'pack.json', ' (0 bytes, sha256 %s)' % sha(b'')), ('missing', 'agriculture/fields/vines.blueprint', '')):
                self.assertRegex(out, r'(?m)^%s +%s$' % (s, re.escape(OWN + '/' + name + tail)))

    def test_a_text_value_is_only_shown_when_the_kit_names_it(self):
        self.e.kit['entries'][4].update(key='iteratorType', old='default', new='hilbert')
        self.e.manifest()
        self.assertIn('iteratorType: "default" (the kit: "default" -> "hilbert")', self.e.run('check', rc=0))
        self.e.there(STRUCT, TOML1.replace(b'"default"', b'"token-%s"' % PASSWORD.encode()))
        out = self.refused('check', 'is another text (not shown) now')
        self.assertNotIn('token-', out)


class Upload(Case):
    def test_everything_arrives_and_nothing_else_changes(self):
        out = self.e.run('upload', rc=0)
        self.same_tree(self.e.uploaded())
        n = len(self.e.entries())
        self.assertIn('Upload done and verified', out)
        self.assertIn('ALL %d entries of the manifest are on the server and identical' % n, out)
        table = [l for l in out.split('=== every entry')[1].split('\n')[1:] if re.match(r'(same|set) ', l)]
        self.assertEqual(len(table), n)
        self.assertIn('Check: the whole kit is on the server, identical', self.e.run('check', rc=0))

    def test_the_order(self):
        self.e = Env(self, offer=True)
        self.e.run('upload', rc=0)
        self.same_tree(self.e.uploaded(offer=True))
        puts = [w[w.index('-o') + 1] for w in self.e.writes() if w[0] == 'put']
        self.assertEqual(len(puts), 1 + 5 + 2 + 1 + 2 * 3)                          # each existing file: its copy, then the file
        self.assertEqual(puts[0], B.MARK)
        self.assertEqual(self.e.writes()[-1], ['rm', B.MARK])
        self.assertTrue(all(p.startswith(OWN) for p in puts[1:6]))
        self.assertEqual(puts[5:], [OWN + '/pack.json', HILL, COLONY, SCRIPT, STRUCT + B.SAFE, STRUCT, COL + B.SAFE, COL,
                                    'server.properties' + B.SAFE, 'server.properties'])
        self.assertEqual([w for w in self.e.server.log if 'put' == w[0] and '-c' in w or w[0] in ('mirror', 'mv')], [])

    def test_the_folder_may_be_there_already(self):
        os.makedirs(self.e.server.at('blueprints/clients/0f4b7a52-1b1f-4c3a-9a55-0123456789ab'))
        os.makedirs(self.e.server.at(OWN + '/military'))
        want = {**self.e.uploaded(), 'blueprints/clients/': b'', 'blueprints/clients/0f4b7a52-1b1f-4c3a-9a55-0123456789ab/': b''}
        self.e.run('upload', rc=0)
        self.same_tree(want)

    def test_a_second_upload_writes_nothing(self):
        self.e.run('upload', rc=0)
        self.e.server.log.clear()
        out = self.e.run('upload', rc=0)
        self.assertEqual(self.e.writes(), [])
        self.assertIn('Upload done and verified', out)
        self.assertNotIn('Writing to the server has begun', out)

    def test_the_next_steps_name_what_the_log_must_show(self):
        self.e.run('upload', rc=0)
        nxt = self.e.said().split('### What happens next\n')[1]
        for w in ('Registered structure pack: US Military Base', 'Found new data pack file/hill_pack.zip', 'Found new data pack file/colony_pack.zip',
                  'Loaded script server_scripts:colony_base.js', '`Done (`', '/function hill:start', '/function colony:start'):
            self.assertIn(w, nxt)
        self.assertLess(nxt.index('Do not type any command yet'), nxt.index('/function'))
        first = self.e.said().index('If NO result follows')
        self.assertLess(first, self.e.said().index('## Upload done'))

    def test_a_foreign_file_in_the_way_stops_it(self):
        for path in (OWN + '/military/barracks1.blueprint', HILL, SCRIPT):
            self.e = Env(self)
            self.e.there(path, b'not ours')
            self.refused('upload', 'Upload refused, nothing was changed', 'taken by files of another content: ' + path, '"replace": true')

    def test_replace_when_the_kit_says_so(self):
        for n in (0, 1, 3):
            self.e.kit['entries'][n]['replace'] = True
        self.e.manifest()
        self.e.there(OWN + '/pack.json', b'{"name": "old"}')
        self.e.there(OWN + '/walls/old wall.blueprint', b'gone in the new version')
        self.e.there(HILL, b'an older build')
        self.e.there(SCRIPT, b'const webhook = "https://x/%s"\n' % PASSWORD.encode())
        out = self.e.run('upload', rc=0)
        have = self.e.tree()
        self.assertEqual(have.pop(OWN + '/walls/'), b'')
        self.assertEqual(have, self.e.uploaded())
        kept = tree(os.path.join(self.e.repo, B.KEPT))
        self.assertEqual({n for n in kept if n[-1] != '/'}, {OWN + '/pack.json', OWN + '/walls/old wall.blueprint', HILL})
        self.assertEqual(kept[HILL], b'an older build')
        script = b'const webhook = "https://x/%s"\n' % PASSWORD.encode()
        self.assertIn('%s is replaced (it had %d bytes, sha256 %s)\n' % (SCRIPT, len(script), sha(script)), out)
        self.assertIn('old wall.blueprint is not part of the kit and goes', out)

    def test_a_stranger_in_the_folder_of_the_style_pack(self):
        self.e.there(OWN + '/military/barracks9.blueprint', b'from an older version')
        self.refused('upload', '1 file(s) in %s are not part of the kit' % OWN, 'barracks9.blueprint', '"replace": true')

    def test_another_style_pack_of_the_same_name(self):
        for folder, shown in (('US Military Base', 'US Military Base'), (PLAYER, 'could be a player\'s')):
            self.e = Env(self)
            self.e.there('blueprints/%s/pack.json' % folder, json.dumps({'name': 'US Military Base'}))
            self.assertIn(shown, self.refused('upload', 'another style pack with the name "US Military Base" is in blueprints/'))
        self.e.there('blueprints/%s/pack.json' % PLAYER, json.dumps({'name': 'other'}))
        self.e.there('blueprints/Notes/readme.txt', b'x')
        out = self.e.run('check', rc=0)
        self.assertEqual(out.count('a folder whose name could be a player\'s (not shown) (a folder)'), 2)

    def test_another_data_pack_with_the_same_functions(self):
        self.e.there('world4/datapacks/old_hill.zip', zip_bytes({'data/hill/function/start.mcfunction': 'x'}))
        self.refused('upload', 'old_hill.zip and hill_pack.zip both define hill:start')

    def test_settings_that_are_not_as_expected(self):
        for path, data, words in (
                (STRUCT, TOML1.replace(b'= 1000', b'= 200'), ('is 200 now, but the kit knows only 1000 (before) and 50 (after)', 'write "old": 200 into')),
                (STRUCT, TOML1.replace(b'maxOperationsPerTick =', b'maxOps ='), ('has no single value maxOperationsPerTick in the section [gameplay]',)),
                (STRUCT, TOML1.replace(b'\titerator', b'\tmaxOperationsPerTick = 1000\r\n\titerator'), ('is not a readable TOML file',)),
                (STRUCT, TOML1.replace(b'= 1000', b'= "1000"'), ('is of another kind in the file',)),
                (COL, None, (COL + ' is not on the server',)),
                ('world4/serverconfig/minecolonies-server.toml', b'x = 1\n', ('the game takes the values of that file instead', 'no effect'))):
            self.e = Env(self)
            self.e.there(path, data) if data is not None else os.remove(self.e.server.at(path))
            self.refused('upload', *words)
            self.refused('check', *words)

    def test_the_game_loads_another_world(self):
        for data, word in ((PROPS.replace(b'world4', b'world5'), 'the game loads another world than world4 (level-name: world5)'),
                           (PROPS.replace(b'level-name', b'levelname'), 'another world than world4'), (None, 'server.properties is not on the server')):
            self.e.there('server.properties', data or b'')
            if data is None:
                os.remove(self.e.server.at('server.properties'))
            for mode in ('upload', 'undo', 'check'):
                self.refused(mode, word)

    def test_a_folder_that_must_exist(self):
        shutil.rmtree(self.e.server.at('kubejs'))
        self.refused('upload', 'the folder kubejs/server_scripts is not on the server')
        self.e = Env(self)
        shutil.rmtree(self.e.server.at('world4/datapacks'))
        self.refused('upload', 'the folder world4/datapacks could not be listed')

    def test_one_file_that_cannot_be_read_stops_it(self):
        for path in (B.MARK, OWN + '/icon.png', HILL, STRUCT, STRUCT + B.SAFE, 'world4/serverconfig/structurize-server.toml', 'server.properties',
                     'server.properties' + B.SAFE, 'world4/datapacks/airport_to_grassland.zip'):
            for trouble in ('unread', 'words'):
                self.e = Env(self)
                if trouble == 'unread':
                    self.e.server.unread.add(path)
                else:                                                               # sounds like "not there", but is not the server's answer
                    self.e.server.words[path] = 'Access failed: 550 file not found (%s)' % path
                out = self.refused('upload', 'could not be')
                self.assertNotRegex(out, r'(?m)^missing +%s$' % re.escape(path))

    def test_a_file_that_arrives_damaged_is_sent_again(self):
        self.e = Env(self, offer=True)
        paths = [B.MARK, OWN + '/military/barracks1.blueprint', OWN + '/pack.json', HILL, SCRIPT, STRUCT, STRUCT + B.SAFE, 'server.properties']
        self.e.server.spoil = dict.fromkeys(paths, 2)
        self.e.run('upload', rc=0)
        self.same_tree(self.e.uploaded(offer=True))

    def test_a_file_that_never_arrives(self):
        for path in (B.MARK, OWN + '/icon.png', OWN + '/pack.json', COLONY, SCRIPT, STRUCT + B.SAFE, STRUCT, 'server.properties'):
            self.e = Env(self, offer=True)
            self.e.server.spoil = {path: 3}                                         # the first three tries; then the line is good again
            out = self.e.run('upload', rc=1)
            self.assertIn('Upload NOT complete', out)
            self.assertIn('do NOT start the server yet', self.e.said().split('### What happens next')[1])
            have = self.e.tree()
            for name in (STRUCT, 'server.properties'):                              # an existing file is as it was or as it should be
                self.assertIn(have[name], (self.e.first[name], self.e.uploaded(offer=True)[name]))
            if path.startswith(OWN):                                                # nothing later was begun, the pack is not visible
                self.assertNotIn(HILL, have)
                self.assertNotIn(OWN + '/pack.json' if 'icon' in path else 'x', have)
            self.e.run('upload', rc=0)
            self.same_tree(self.e.uploaded(offer=True))

    def test_an_existing_file_that_can_neither_be_written_nor_put_back(self):
        self.e = Env(self, offer=True)
        self.e.server.spoil = {'server.properties': 6}
        out = self.e.run('upload', rc=1)
        self.assertIn('server.properties could neither be written nor put back: it may be DAMAGED', out)
        self.assertEqual(self.e.read('server.properties' + B.SAFE), PROPS)
        self.assertIn('a run that was cut off left server.properties' + B.SAFE, self.e.run('check', rc=0))
        self.e.run('upload', rc=0)
        self.same_tree(self.e.uploaded(offer=True))

    def test_a_login_that_stops_working_never_gives_a_green_run(self):
        self.e.run('upload', rc=0)
        total, green = self.e.server.sessions, 0
        for n in range(1, total + 1):
            self.e = Env(self)
            self.e.server.login_from = n
            out = self.e.run('upload')
            self.assertIn('What happens next', out)
            self.assertEqual('ALL 10 entries' in out, self.e.rc == 0)
            if self.e.rc == 0:                                                      # all was proven before: only helpers are left
                green += 1
                have = self.e.tree()
                left = {p for p in have if p == B.MARK or p.endswith(B.SAFE)}
                self.assertEqual({p: d for p, d in have.items() if p not in left}, self.e.uploaded())
                for p in left:
                    self.assertIn('::warning::%s may still be on the server' % p, out)
            self.e.server.login_from = None
            if self.e.rc == 0 and left:
                out = self.e.run('check', rc=0)
                self.assertIn('Check: the whole kit is on the server, identical', out)
                self.assertNotIn('is NOT finished', out)
                self.assertIn(B.MARK + ' could not be removed', out)
            self.e.run('upload', rc=0)
            self.same_tree(self.e.uploaded())
        self.assertGreater(green, 0)
        self.assertLess(green, 7)

    def test_the_log_of_the_server_tells_whether_it_was_stopped(self):
        for log, words in ((LOG + STOP, ('shows that it was stopped at 24Dec2026 10:41:03.176 (server time)',)),
                           (LOG, ('shows no stop; its last line is from 24Dec2026 10:39:59.001 (server time)',)),
                           (LOG + STOP.replace('Stopping server', 'Stopping server thread pool'), ('shows no stop',)),
                           ('', ('shows no stop',)), (None, ('logs/latest.log is not on the server',)), ('unread', ('logs/latest.log could not be read',))):
            self.e = Env(self)
            self.e.there(B.LOG, log or '')
            if log is None:
                os.remove(self.e.server.at(B.LOG))
            if log == 'unread':
                self.e.server.unread.add(B.LOG)
            for mode in B.MODES:                                                    # it only tells: nobody is stopped by it
                out = self.e.run(mode, rc=0)
                for w in words:
                    self.assertIn(w, self.e.said())
                sure = log == LOG + STOP or mode == 'check'
                self.assertEqual('::warning::STOPPED was typed, but ' in out, not sure)


class Undo(Case):
    def test_everything_is_as_before(self):
        self.e.run('upload', rc=0)
        self.e.server.log.clear()
        out = self.e.run('undo', rc=0)
        self.assertIn('Undo done and verified', out)
        self.same_tree(self.e.gone())
        for w in self.e.writes():
            self.assertNotIn('-r', w)
        rms = [w[-1] for w in self.e.writes() if w[0] == 'rm' and not w[-1].endswith(B.SAFE)]
        self.assertEqual(sorted(rms), sorted(e['destination'] for e in self.e.entries() if 'source' in e))
        self.assertEqual([p for p in rms if p.startswith(OWN)][0], OWN + '/pack.json')     # first of the style pack

    def test_with_a_resource_pack_offer(self):
        self.e = Env(self, offer=True)
        self.e.run('upload', rc=0)
        self.e.run('undo', rc=0)
        self.same_tree(self.e.gone())

    def test_keys_that_were_not_in_the_file_stay_with_the_games_default(self):
        self.e = Env(self, offer=True)
        self.e.kit['entries'].append({'kind': 'property', 'key': 'require-resource-pack', 'new': 'true'})
        self.e.manifest()
        self.e.run('upload', rc=0)
        self.assertEqual(self.e.read('server.properties').count(b'require-resource-pack=true\n'), 1)
        self.e.run('undo', rc=0)
        self.assertEqual(self.e.read('server.properties'), PROPS + b'require-resource-pack=false\n')

    def test_nothing_there(self):
        self.assertIn('Undo done and verified', self.e.run('undo', rc=0))
        self.assertEqual(self.e.writes(), [])
        self.same_tree(self.e.first)

    def test_a_half_upload_is_taken_away_too(self):
        self.e.there(B.MARK, self.e.sha() + '\n')
        self.e.there(OWN + '/icon.png', b'the tail of it, or whatever')
        self.e.there(OWN + '/military/barracks1.blueprint', B.read(os.path.join(self.e.repo, STYLE, 'military/barracks1.blueprint')))
        self.e.run('undo', rc=0)
        self.same_tree(self.e.gone())

    def test_what_is_not_the_kits_is_left_alone(self):
        self.e.run('upload', rc=0)
        self.e.there(OWN + '/military/mine.blueprint', b'not in the kit')
        self.e.there(HILL, b'somebody has replaced it')
        self.e.there(STRUCT, TOML1.replace(b'= 1000', b'= 77'))
        self.e.there(COL, b'broken [')
        out = self.e.run('undo', rc=1)
        for w in ('Undo done, but something was left alone', 'LEFT ALONE: %s: a value is neither' % STRUCT, 'LEFT ALONE: %s: %s is not a readable' % (COL, COL),
                  'LEFT ALONE: data packs: another content than the kit\'s: ' + HILL, 'folders of the style pack that are still there'):
            self.assertIn(w, out)
        have = self.e.tree()
        self.assertEqual(have[OWN + '/military/mine.blueprint'], b'not in the kit')          # its folder was not removed with it
        self.assertEqual((have[HILL], have[STRUCT], have[COL]), (b'somebody has replaced it', TOML1.replace(b'= 1000', b'= 77'), b'broken ['))
        self.assertEqual([n for n in have if n.startswith(OWN)], [OWN + '/', OWN + '/military/', OWN + '/military/mine.blueprint'])
        self.assertNotIn(COLONY, have)
        self.assertNotIn(SCRIPT, have)

    def test_an_unfinished_upload_of_another_kit(self):
        self.e.run('upload', rc=0)
        self.e.there(B.MARK, 'f' * 64 + '\n')
        self.assertIn('LEFT ALONE: %s: the upload of another manifest is not finished' % B.MARK, self.e.run('undo', rc=1))
        self.e.run('upload', rc=0)                                                  # this kit goes up all the same, and ends it
        self.assertIsNone(self.e.read(B.MARK))

    def test_an_override_does_not_stop_an_undo(self):
        self.e.run('upload', rc=0)
        self.e.there('world4/serverconfig/structurize-server.toml', b'x = 1\n')
        self.e.run('undo', rc=0)
        self.assertEqual(self.e.read(STRUCT), TOML1)

    def test_unreadable_stops_it_before_the_first_delete(self):
        self.e.run('upload', rc=0)
        self.e.server.log.clear()
        self.e.server.unread.add(SCRIPT)
        self.refused('undo', 'Undo refused, nothing was changed', '1 file(s) could not be read (network): ' + SCRIPT)

    def test_a_delete_that_does_not_work(self):
        self.e.run('upload', rc=0)
        with mock.patch.object(Server, 'rm', lambda s, w, d: ['rm: Access failed: 550 Permission denied (%s)' % w[0]]):
            out = self.e.run('undo', rc=1)
        self.assertIn('Undo NOT complete', out)
        self.assertNotIn('do not exist', out.split('=== Undo NOT complete')[1])
        self.e.run('undo', rc=0)
        self.same_tree(self.e.gone())


class CutOff(Case):
    """The runner dies at the n-th FTP command, for every n: a put leaves half a file, nothing after it is sent. A new run with the
    same inputs must end in the state of a run that was never disturbed."""
    def whole(self, e):
        """At no moment may an existing file of the server be lost: it is whole, or its copy beside it is."""
        for name, before in ((STRUCT, TOML1), (COL, TOML2), ('server.properties', PROPS)):
            after = e.uploaded(offer=True)[name]
            if e.read(name) not in (before, after):
                self.assertIn(e.read(name + B.SAFE), (before, after), name)

    def count(self, *modes):
        e = Env(self, offer=True)
        for m in modes:
            e.server.log.clear()
            e.run(m, rc=0)
        return len(e.server.log), e.tree()

    def every(self, first, broken, then, step=1):
        """`first` runs whole, `broken` dies at command n, `then` must bring the server to the state of [first..., then]."""
        n, _ = self.count(*first, broken)
        _, want = self.count(*first, then) if then == broken else (0, None)
        for k in range(1, n + 1, step):
            e = Env(self, offer=True)
            for m in first:
                e.run(m, rc=0)
            e.server.log.clear()
            e.server.die_at = k
            e.run(broken)
            self.assertIsNone(e.rc, k)
            self.whole(e)
            e.server.die_at = None
            e.run(then, rc=0)
            self.e = e
            if want is None and not os.path.isdir(e.server.at('blueprints')):           # it died before it made the folder
                self.same_tree(e.first)
            else:
                self.same_tree(want or e.gone())
        return n

    def test_upload_again_after_every_command(self):
        self.assertGreater(self.every([], 'upload', 'upload'), 60)

    def test_undo_again_after_every_command(self):
        self.assertGreater(self.every(['upload'], 'undo', 'undo'), 60)

    def test_undo_after_an_upload_that_died(self):
        self.every([], 'upload', 'undo')

    def test_the_run_after_it_says_so(self):
        self.e = Env(self, offer=True)
        self.e.there('server.properties', PROPS[:40])
        self.e.there('server.properties' + B.SAFE, PROPS)
        self.e.there(STRUCT, b'')
        self.e.there(STRUCT + B.SAFE, TOML1)
        out = self.e.run('check', rc=0)
        self.assertIn('a run that was cut off left %s, server.properties' % (STRUCT + B.SAFE), out)
        self.assertIn('level-name: world4', out)
        out = self.e.run('upload', rc=0)
        self.assertEqual(out.count('A run that was cut off had damaged this file; it is whole again'), 2)
        self.same_tree(self.e.uploaded(offer=True))

    def test_a_copy_left_by_another_kit_is_not_overlooked(self):
        self.e.there('server.properties', PROPS[:40])
        self.e.there('server.properties' + B.SAFE, PROPS)
        self.refused('upload', 'Run that kit again first')                          # this kit does not touch server.properties
        self.refused('undo', 'Run that kit again first')

    def test_a_file_changed_after_the_cut_wins_over_the_old_copy(self):
        newer = TOML1.replace(b'teleportAllowed = true', b'teleportAllowed = false')
        self.e.there(STRUCT, newer)
        self.e.there(STRUCT + B.SAFE, TOML1)
        self.e.run('upload', rc=0)
        self.assertEqual(self.e.read(STRUCT), newer.replace(b'= 1000', b'= 50'))
        self.assertIsNone(self.e.read(STRUCT + B.SAFE))


class Time(Case):
    def test_the_program_ends_by_itself(self):
        """Every session takes 40 seconds on a clock of its own: the run stops in time and tells what to do."""
        clock = [0.0]
        real = self.e.server.run_lftp

        def slow(script, timeout=None):
            clock[0] += 40
            return real(script) if timeout >= 40 else (124, ['lftp: session timed out'])
        for limit, title in ((200, 'Upload refused, nothing was changed'), (900, 'Upload NOT complete')):
            clock[0] = 0.0
            with mock.patch.object(B, 'LIMIT_S', limit), mock.patch.object(B.X, 'BUDGET_S', limit * 0.8), mock.patch.object(
                    B.time, 'monotonic', lambda: clock[0]), mock.patch.object(self.e.server, 'run_lftp', slow):
                out = self.e.run('upload', rc=1)
            self.assertLessEqual(clock[0], limit + 40)
            self.assertIn(title, out)
        self.assertIn('the time of this run was used up', out)
        self.e.run('upload', rc=0)
        self.same_tree(self.e.uploaded())


@unittest.skipUnless(shutil.which('lftp'), 'needs lftp')
class RealLftp(Case):
    """The same through the real lftp and a program of its own; failures injected by scripts/fake_lftp.py."""
    def real(self, **more):
        return dict(LFTP_CMD=json.dumps([sys.executable, os.path.join(HERE, 'fake_lftp.py'), 'file://' + self.e.srv]),
                    FAKE_STATE=os.path.join(self.e.w, 'state.json'), FAKE_LOG=os.path.join(self.e.w, 'lftp.log'), **more)

    def test_check_upload_check_undo(self):
        self.e = Env(self, offer=True)
        self.assertIn('nothing of the kit is on the server', self.e.run('check', rc=0, real=self.real()))
        self.assertEqual(self.e.tree(), self.e.first)
        self.e.run('upload', rc=0, real=self.real())
        self.same_tree(self.e.uploaded(offer=True))
        self.assertIn('the whole kit is on the server', self.e.run('check', rc=0, real=self.real()))
        self.e.run('undo', rc=0, real=self.real())
        self.same_tree(self.e.gone())
        sent = B.read(os.path.join(self.e.w, 'lftp.log')).decode()
        for bad in ('put -c', 'rm -r', 'mirror', 'mrm', '*'):
            self.assertNotIn(bad, sent)

    def test_a_put_that_fails_and_a_file_that_arrives_damaged(self):
        self.e.run('upload', rc=0, real=self.real(FAKE_FAIL=json.dumps({OWN + '/icon.png': 1, HILL: 2}), FAKE_CORRUPT=json.dumps({SCRIPT: 1, STRUCT: 1})))
        self.same_tree(self.e.uploaded())

    def test_a_network_error_is_not_taken_for_a_missing_file(self):
        out = self.e.run('upload', rc=1, real=self.real(FAKE_GETERR=json.dumps([HILL])))
        self.assertIn('1 file(s) could not be read (network): ' + HILL, out)
        self.assertEqual(self.e.tree(), self.e.first)

    def test_a_cut_in_the_middle_and_the_same_run_again(self):
        self.e.run('upload', rc=0, real=self.real())
        total = json.loads(B.read(os.path.join(self.e.w, 'state.json')))['sessions']
        for n in (total // 2, total * 2 // 3, total - 4):
            self.e = Env(self)
            self.e.run('upload', rc=1, real=self.real(FAKE_LOGIN_FROM=str(n)))
            self.e.run('upload', rc=0, real=self.real())
            self.same_tree(self.e.uploaded())


class FolderFTP(MiniFTP):
    """mini_ftp's server, which can also make and remove folders, and hang up after so many uploads."""
    hang_up = ()                                             # the numbers of the STOR commands at which the line goes dead
    stored = 0

    def client(self, c):
        outer = self

        class Line:
            """The socket, with a look at every command before the server sees it."""
            def __getattr__(self, name):
                return getattr(c, name)

            def makefile(self, mode):
                for raw in c.makefile(mode):
                    cmd, _, arg = raw.decode().rstrip('\r\n').partition(' ')
                    if cmd in ('MKD', 'RMD'):
                        outer.log.append((cmd, arg))
                        try:
                            (os.mkdir if cmd == 'MKD' else os.rmdir)(os.path.join(outer.root, arg.lstrip('/')))
                            c.sendall(b'250 ok\r\n')
                        except OSError:
                            c.sendall(b'550 no\r\n')
                        continue
                    outer.stored += cmd == 'STOR'
                    if cmd == 'STOR' and outer.stored in outer.hang_up:
                        with open(os.path.join(outer.root, arg), 'wb') as f:
                            f.write(b'')                     # the name is there, the content is not
                        return
                    yield raw
        try:
            super().client(Line())
        except OSError:                                      # lftp has gone
            pass


@unittest.skipUnless(shutil.which('lftp'), 'needs lftp')
class OverFtp(Case):
    """Through the real lftp over FTP, to a server that speaks like G-Portal's as far as that is known."""
    def serve(self, e, rules=(), hang_up=()):
        s = FolderFTP(e.srv, rules)
        s.hang_up = hang_up
        self.addCleanup(s.close)
        return s, {'HOST': '127.0.0.1', 'PORT': str(s.port)}

    def run_over(self, mode, rc, real, **more):
        """Env.run, but without the look for the host name: 127.0.0.1 is masked as an address."""
        return self.e.run(mode, rc=rc, real={**real, **more})

    def test_no_stray_files_and_no_odd_commands(self):
        self.e = Env(self, offer=True)
        s, real = self.serve(self.e)
        self.run_over('check', 0, real)
        self.assertEqual({c for c, _ in s.log} & {'STOR', 'DELE', 'MKD', 'RMD', 'APPE', 'RNFR', 'SITE'}, set())
        self.run_over('upload', 0, real)
        self.assertEqual(sorted(os.listdir(e_dir(self.e, 'config'))), ['minecolonies-server.toml', 'structurize-server.toml'])
        self.same_tree(self.e.uploaded(offer=True))
        self.run_over('undo', 0, real)
        self.same_tree(self.e.gone())
        self.assertEqual({c for c, _ in s.log} & {'APPE', 'REST', 'RNFR', 'NLST'}, set())
        kit = {e['destination'] for e in self.e.entries()}
        self.assertLessEqual({a for c, a in s.log if c == 'DELE'}, kit | {k + B.SAFE for k in kit} | {B.MARK})

    def test_the_line_goes_dead_during_an_upload(self):
        s, real = self.serve(self.e, hang_up=(3, 6, 9))
        self.run_over('upload', None, real)
        self.run_over('upload', 0, real)
        self.same_tree(self.e.uploaded())

    def test_a_server_that_says_nothing_more(self):
        for rules in ([('RETR', 'level|properties', 'HANG')], [('STOR', 'pack.json', 'HANG')]):
            self.e = Env(self)
            s, real = self.serve(self.e, rules)
            t = time.monotonic()
            out = self.run_over('upload', 1, real, LIMIT_S='12', BUDGET_S='8', SESSION_S='4', STEP_S='1')
            self.assertLess(time.monotonic() - t, 25)
            self.assertIn('What happens next', out)
            self.assertIn('Upload refused, nothing was changed' if rules[0][0] == 'RETR' else 'Upload NOT complete', out)
            self.assertIsNone(self.e.read(HILL))


def e_dir(e, name):
    return os.path.join(e.srv, name)


class AfterTheStart(unittest.TestCase):
    def test_the_safe_log_reader_shows_the_lines_the_lead_needs(self):
        """Lines of the lab servers of 2026-12-24."""
        lines = ['[24Dec2026 12:21:51.100] [Structurize IO Worker #0/INFO] [structurize/]: Registered structure pack: US Military Base',
                 '[24Dec2026 12:21:51.100] [Structurize IO Worker #0/WARN] [structurize/]: Wrong Pack Format: US Military Base',
                 '[24Dec2026 12:21:53.100] [main/INFO] [KubeJS Server/]: Loaded script server_scripts:colony_base.js in 0.094 s',
                 '[24Dec2026 12:21:53.200] [main/INFO] [KubeJS Server/]: Loaded 2/2 KubeJS server scripts in 0.204 s with 0 errors and 0 warnings',
                 '[24Dec2026 12:21:54.100] [main/INFO] [net.minecraft.server.MinecraftServer/]: Found new data pack file/hill_pack.zip, loading it automatically',
                 '[24Dec2026 12:22:54.100] [Server thread/INFO] [net.minecraft.server.dedicated.DedicatedServer/]: Done (11.068s)! For help, type "help"']
        out = B.L.report('\n'.join(lines + ['[24Dec2026 12:22:55.100] [Server thread/INFO] [x/]: something else']))
        for l in lines:
            self.assertIn(l, out)
        self.assertIn('--- 6 line(s) of interest', out)


class Workflow(unittest.TestCase):
    def test_it_is_thin_ordered_and_cannot_drift(self):
        t = text_of('base-kit.yml')
        self.assertEqual([r.strip() for r in run_scripts(t)], ['python3 scripts/base_kit.py guard',
                                                              'sudo apt-get update -qq && sudo apt-get install -y -qq lftp',
                                                              'python3 scripts/base_kit.py run'])
        self.assertEqual(options(t, 'mode'), list(B.MODES))
        self.assertRegex(t, r'(?m)^      mode:\n(        .*\n)*?        default: check$')
        self.assertLess(t.index('base_kit.py guard'), t.index('secrets.'))
        self.assertRegex(t, r'(?m)^concurrency:\n  group: tfg-update\n  cancel-in-progress: false$')
        self.assertRegex(t, r'(?m)^permissions:\n  contents: read$')
        self.assertIn(B.CONFIRM_WORD, t)
        self.assertRegex(t, r'(?m)^          path: %s$' % B.KEPT)
        for r in run_scripts(t):
            self.assertNotIn('${{', r)
        for line in t.split('\n'):
            if '${{' in line and not line.lstrip().startswith('#'):
                self.assertRegex(line, r'^\s+[A-Z_0-9]+: \$\{\{ (inputs|secrets)\.[A-Za-z_0-9]+ \}\}$|^run-name: ')

    def test_the_time_limits(self):
        t = text_of('base-kit.yml')
        limit = 60 * int(re.search(r'(?m)^    timeout-minutes: (\d+)$', t).group(1))
        self.assertLessEqual(B.LIMIT_S, 13 * 60)                                    # with a minute or two before it: within 15
        self.assertGreaterEqual(limit, B.LIMIT_S + 600)                             # GitHub kills a job at its limit without a word

    def test_the_document_knows_every_result(self):
        doc = B.read(os.path.join(ROOT, 'docs', 'airbase', 'BASE-KIT.md')).decode()
        src = B.read(TOOL).decode()
        titles = set(re.findall(r"finish\(kit, st, '([^'%]+)'", src))
        self.assertGreaterEqual(len(titles), 8)
        for title in titles | {'Upload refused, nothing was changed', 'Undo refused, nothing was changed', 'The program broke off'}:
            self.assertIn(title, doc)


if __name__ == '__main__':
    unittest.main(verbosity=1)
