#!/usr/bin/env python3
"""Tests for scripts/colony_addons.py and .github/workflows/colony-addons.yml. No download and no real mod file: small stand-ins in throw-away
folders. Most runs talk to the `Server` of test_base_kit.py, an FTP session played inside this process that can spoil a file or die at any
command; OverFtp goes through the real lftp to scripts/mini_ftp.py.   Needs lftp installed.   Run: python3 scripts/test_colony_addons.py"""
import contextlib
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
os.environ.pop('LFTP_CMD', None)
import colony_addons as A                                     # noqa: E402
from mini_ftp import MiniFTP                                  # noqa: E402
from test_base_kit import ADDRESS, LOG, PLAYER, STOP, Dead, Server, tree      # noqa: E402
from test_workflows import options, run_scripts, text_of      # noqa: E402

K = A.K
REAL_FILES, REAL_TESTED = A.FILES, A.TESTED_WITH
DATA = [b'PK tweaks ' * 90, b'PK compat ' * 170]
FILES = [dict(f, size=len(d), sha256=hashlib.sha256(d).hexdigest(), sha512=hashlib.sha512(d).hexdigest()) for f, d in zip(REAL_FILES, DATA)]
TWEAKS, COMPAT = ('mods/' + f['name'] for f in FILES)
SETTINGS = A.SETTINGS
GROWN = b'[researches]\n\tspeed = 1.0\n\n' + A.OURS.replace(b'\n\tdis', b'\n\t#Disables the leisure.\n\tdis')      # as the game leaves ours
TESTED = {n: 40 + len(n) for n in REAL_TESTED}
COLONY, STRUCT = ('mods/' + n for n in TESTED)


class Case(unittest.TestCase):
    def setUp(self):
        self.maxDiff = 3000
        self.w = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.w, True)
        self.repo, self.srv, self.tmp = (os.path.join(self.w, n) for n in ('repo', 'srv', 'tmp'))
        os.makedirs(self.repo)
        os.makedirs(self.tmp)
        for n, size in TESTED.items():
            self.there('mods/' + n, b'x' * size)
        for path, data in (('mods/refinedstorage-neoforge-2.0.9.jar', b'RS'), ('mods/a b [1.21].jar', b'odd'), ('world4/level.dat', b'LEVEL'),
                           ('mods/readme.txt', b'text'), ('config/minecolonies-server.toml', b'[gameplay]\n'), (K.LOG, (LOG + STOP).encode())):
            self.there(path, data)
        self.first = tree(self.srv)
        self.server = Server(self.srv)
        self.asked = []                                       # the addresses that were downloaded
        self.addCleanup(setattr, K.X, 'STARTED', K.X.STARTED)
        for target, name, value in ((A, 'FILES', FILES), (A, 'TESTED_WITH', TESTED), (A.C, 'download', self.download), (K.F, 'SLEEP', 0)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def download(self, url, dest, size, sha512):
        self.asked.append(url)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'wb') as f:
            f.write(next(d for d, x in zip(DATA, FILES) if x['name'] == url.split('/')[-1]))

    def there(self, path, data):
        p = os.path.join(self.srv, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)

    def run_tool(self, mode, what='run', rc=None, confirm='STOPPED', real=None, **more):
        """One run. real = HOST and PORT of an FTP server, reached through the real lftp; otherwise self.server plays it."""
        env = dict(MODE=mode, CONFIRM=confirm, GITHUB_RUN_ATTEMPT='1', HOST='ftp.secret.example', FUSER='gp_user_77', FPASS='ftp-secret-pw',
                   RUNNER_TEMP=self.tmp, GITHUB_STEP_SUMMARY=os.path.join(self.w, 'summary.md'), NOW_UTC='2026-12-24T18:30')
        env.update(real or {}, **more)
        out, cwd, self.rc = io.StringIO(), os.getcwd(), None
        with contextlib.suppress(FileNotFoundError):
            os.remove(env['GITHUB_STEP_SUMMARY'])
        K.X.STARTED = time.monotonic()
        os.chdir(self.repo)
        try:
            with mock.patch.dict(os.environ, env), mock.patch.object(sys, 'stdout', out), mock.patch.object(sys, 'stderr', out), (
                    contextlib.nullcontext() if real else mock.patch.object(K.F, 'run_lftp', self.server.run_lftp)):
                try:
                    self.rc = A.main([what])
                except Dead:
                    pass
        finally:
            os.chdir(cwd)
        out = out.getvalue()
        self.said = K.read(env['GITHUB_STEP_SUMMARY']).decode() if os.path.exists(env['GITHUB_STEP_SUMMARY']) else ''
        for word in ('ftp-secret-pw', 'gp_user_77', 'ftp.secret.example', ADDRESS, PLAYER):
            self.assertNotIn(word, out + self.said)
        self.assertEqual(os.listdir(self.tmp), [])
        if rc is not None:
            self.assertEqual(self.rc, rc, out)
        return out

    def writes(self):
        return [w for w in self.server.log if w[0] not in ('get', 'cd', 'ls')]

    def both(self):
        return {**self.first, TWEAKS: DATA[0], COMPAT: DATA[1], SETTINGS: A.OURS}

    def mods(self):
        """Everything on the server but the settings file."""
        return {k: v for k, v in tree(self.srv).items() if k != SETTINGS}

    def refused(self, *words, mode='upload'):
        """Stops red before the first write and says why."""
        before = tree(self.srv)
        out = self.run_tool(mode, rc=1)
        self.assertEqual((self.writes(), tree(self.srv)), ([], before))
        for w in words:
            self.assertIn(w, out)
            self.assertIn(w, self.said)
        return out


class Request(Case):
    def test_what_is_refused_before_anything_happens(self):
        for mode, env, word in (('upload', dict(confirm=''), 'type STOPPED'), ('undo', dict(confirm='stopped'), 'type STOPPED'),
                                ('install', {}, 'mode must be one of'), ('', {}, 'mode must be one of'),
                                ('upload', dict(GITHUB_RUN_ATTEMPT='2'), 'Start a NEW run'),
                                ('upload', dict(NOW_UTC='2026-12-24T23:50'), 'restarts by itself'),
                                ('undo', dict(NOW_UTC='2026-12-25T12:05'), 'restarts by itself')):
            for what in ('guard', 'run'):
                out = self.run_tool(mode, what, 1, **env)
                self.assertIn(word, out)
                self.assertIn('Nothing on the server was touched', out)
        self.assertEqual((self.server.log, self.asked), ([], []))

    def test_looking_is_always_allowed(self):
        self.run_tool('check', rc=0, confirm='', GITHUB_RUN_ATTEMPT='3', NOW_UTC='2026-12-24T23:59')

    def test_the_guard_downloads_and_never_calls_the_server(self):
        for mode, n in (('check', 2), ('upload', 2), ('undo', 0)):
            self.asked.clear()
            self.assertIn('request OK: mode=' + mode, self.run_tool(mode, 'guard', 0))
            self.assertEqual(len(self.asked), n)
        self.assertEqual(self.server.log, [])

    def test_a_download_that_is_not_the_tested_file(self):
        with mock.patch.object(A.C, 'download', side_effect=A.C.BuildError('REFUSED: got 3 bytes')):
            for what in ('guard', 'run'):
                self.assertIn('could not be downloaded as the file that was tested', self.run_tool('upload', what, 1))
        self.assertEqual(self.server.log, [])

    def test_an_odd_call(self):
        self.assertEqual(self.run_tool('check', 'upload', 2).count('guard'), 1)


class Check(Case):
    def test_nothing_there(self):
        out = self.run_tool('check', rc=0)
        self.assertIn('none of the two mods is on the server, and they could go up', out)
        self.assertIn('mods/ holds 4 jar files', out)
        self.assertIn('was stopped at', out)
        self.assertEqual((self.writes(), tree(self.srv)), ([], self.first))

    def test_both_there_and_a_part(self):
        self.there(TWEAKS, DATA[0])
        self.assertIn('Do NOT start it', self.run_tool('check', rc=1))
        self.there(COMPAT, DATA[1][:50])
        self.assertIn('Compatibility-1.21.1-3.60.jar: cut off', self.run_tool('check', rc=1))
        self.there(TWEAKS, DATA[0][:50])
        self.assertIn('Do NOT start it', self.run_tool('check', rc=1))
        self.there(TWEAKS, DATA[0])
        self.there(COMPAT, DATA[1])
        self.assertIn('both mods are on the server, identical', self.run_tool('check', rc=0))


class Doubts(Case):
    def test_another_minecolonies(self):
        os.rename(os.path.join(self.srv, COLONY), os.path.join(self.srv, 'mods/minecolonies-1.1.1446-1.21.1.jar'))
        self.refused('tested with minecolonies-1.1.1368-1.21.1.jar', 'in mods/ is minecolonies-1.1.1446-1.21.1.jar')
        self.assertIn('an upload would be refused', self.refused(mode='check'))

    def test_the_same_name_with_another_size_and_none_at_all(self):
        self.there(STRUCT, b'other')
        os.remove(os.path.join(self.srv, COLONY))
        self.refused('a file of that name with 5 bytes', 'none like it')

    def test_another_version_of_one_of_the_two(self):
        for name in ('MineColonies_Tweaks-1.21.1-3.37.jar', 'minecolonies-compatibility-3.63.jar', 'MineColonies_Compatibility-1.21.1-3.60.jar.old'):
            self.there('mods/' + name, b'other')
            self.refused('another version of one of them: ' + name)
            os.remove(os.path.join(self.srv, 'mods', name))
        self.run_tool('upload', rc=0)

    def test_what_cannot_be_read_is_never_guessed(self):
        self.server.unread = {COMPAT}
        self.refused('could not be read')
        self.server.unread = set()
        with mock.patch.object(self.server, 'ls', lambda w, dying: ['this is no listing']):
            self.refused('could not be listed')
        self.server.login_from = self.server.sessions + 1
        self.refused('could not be listed')


class Upload(Case):
    def test_both_arrive_and_nothing_else_changes(self):
        out = self.run_tool('upload', rc=0)
        self.assertEqual(tree(self.srv), self.both())
        self.assertEqual([w[-1] for w in self.writes() if w[0] == 'put'], [SETTINGS, TWEAKS, COMPAT])        # what works alone goes first
        for w in ('keep their breaks', 'both mods are on the server, read back and identical', 'Every player', 'requestsystem-reset', 'NO result follows'):
            self.assertIn(w, out)
            self.assertIn(w, self.said)
        self.assertEqual(self.asked, ['https://mediafilez.forgecdn.net/files/8600/87/MineColonies_Tweaks-1.21.1-3.33.jar',
                                      'https://mediafilez.forgecdn.net/files/9255/68/MineColonies_Compatibility-1.21.1-3.60.jar'])

    def test_a_second_upload_writes_nothing(self):
        self.run_tool('upload', rc=0)
        self.server.log.clear()
        self.assertIn('were there already', self.run_tool('upload', rc=0))
        self.assertEqual(self.writes(), [])

    def test_a_file_that_arrives_damaged_is_sent_again(self):
        self.server.spoil = {COMPAT: 2}
        self.run_tool('upload', rc=0)
        self.assertEqual(tree(self.srv), self.both())

    def test_one_that_never_arrives_takes_the_other_with_it(self):
        self.server.spoil = {COMPAT: 99}
        out = self.run_tool('upload', rc=1)
        self.assertIn('both files were taken away again', out)
        self.assertIn('can be started as before', out)
        self.assertEqual(tree(self.srv), self.first)

    def test_a_line_that_goes_dead_never_ends_green(self):
        self.run_tool('upload', rc=0)
        whole, n = self.server.sessions, 0
        self.run_tool('undo', rc=0)
        for n in range(1, whole + 1):
            self.server.sessions, self.server.login_from = 0, n
            out = self.run_tool('upload', rc=1)
            if self.writes()[2:]:
                self.assertTrue('do NOT start the server' in out or 'was changed' in out, out)
            self.server.login_from = None
            self.run_tool('undo', rc=0)
            self.assertEqual(tree(self.srv), self.first)


class Setting(Case):
    """The one setting that goes up with the mods."""
    def test_what_it_says(self):
        self.assertEqual(A.tomllib.loads(A.OURS.decode()), {'jobs': {'disableLeisure': False, 'crafing': {'decideDelay': 400}}})
        for data, word in ((A.OURS, 'take breaks, as in'), (GROWN, 'take breaks, as in'),
                           (GROWN.replace(b'false', b'true'), 'NOT take breaks as in MineColonies itself: disableLeisure = true (false), '),
                           (GROWN.replace(b'400', b'0'), 'itself: disableLeisure = false (false), decideDelay = 0 (400)'),
                           (b'[jobs]\n', 'not readable'), (b'jobs = 3', 'not readable'), (GROWN.replace(b'false', b'"secret"'), 'not readable'),
                           (GROWN.replace(b'400', b'true'), 'not readable'), (b'[jobs\n', 'not readable'), (b'\xff\xfe', 'not readable')):
            self.assertIn(word, A.breaks(data))
            self.assertNotIn('secret', A.breaks(data))

    def test_a_file_that_is_there_is_told_and_never_changed(self):
        for data, word in ((GROWN, 'take breaks, as in'), (GROWN.replace(b'400', b'0'), 'do NOT take breaks'), (b'no toml', 'are not readable')):
            self.there(SETTINGS, data)
            for mode in ('check', 'upload', 'check', 'upload', 'undo'):
                self.assertIn(word, self.run_tool(mode, rc=0))
                self.assertEqual(tree(self.srv)[SETTINGS], data)
            self.assertEqual(self.mods(), self.first)
        self.assertNotIn(SETTINGS, [w[-1] for w in self.writes()])

    def test_one_that_was_cut_off_is_sent_again(self):
        for n in (0, 9, len(A.OURS) - 1):
            self.there(SETTINGS, A.OURS[:n])
            self.run_tool('upload', rc=0)
            self.assertEqual(tree(self.srv), self.both())
            self.run_tool('undo', rc=0)
            self.assertEqual(tree(self.srv), self.first)

    def test_the_mods_are_there_but_the_setting_is_not(self):
        self.there(TWEAKS, DATA[0])
        self.there(COMPAT, DATA[1])
        self.run_tool('upload', rc=0)
        self.assertEqual(([w[-1] for w in self.writes() if w[0] == 'put'], tree(self.srv)), ([SETTINGS], self.both()))

    def test_one_that_never_arrives_or_cannot_be_read(self):
        self.server.spoil = {SETTINGS: 99}
        self.assertIn('both files were taken away again', self.run_tool('upload', rc=1))
        self.assertEqual(tree(self.srv), self.first)
        self.server.spoil, self.server.unread = {}, {SETTINGS}
        self.server.log.clear()
        self.refused('could not be read')


class Undo(Case):
    def test_everything_is_as_before(self):
        self.run_tool('upload', rc=0)
        self.asked.clear()
        self.assertIn('both mods are gone', self.run_tool('undo', rc=0))
        self.assertEqual((tree(self.srv), self.asked), (self.first, []))

    def test_nothing_there(self):
        self.assertIn('Nothing was changed', self.run_tool('undo', rc=0))
        self.assertEqual(self.writes(), [])

    def test_a_delete_that_does_not_work(self):
        self.run_tool('upload', rc=0)
        with mock.patch.object(self.server, 'rm', lambda w, dying: ['rm: Access failed: 550 Permission denied (%s)' % w[0]]):
            self.assertIn('do NOT start the server', self.run_tool('undo', rc=1))

    def test_other_files_are_never_deleted(self):
        self.there('mods/MineColonies_Tweaks-1.21.1-3.37.jar', b'other')
        self.there(TWEAKS, DATA[0])
        self.run_tool('undo', rc=0)
        self.assertEqual(tree(self.srv), {**self.first, 'mods/MineColonies_Tweaks-1.21.1-3.37.jar': b'other'})


class CutOff(Case):
    def test_a_run_that_dies_at_any_command(self):
        self.run_tool('upload', rc=0)
        n = len(self.server.log)
        self.run_tool('undo', rc=0)
        for then in ('upload', 'undo'):
            for i in range(1, n + 1):
                self.server.log.clear()
                self.server.die_at = i
                self.run_tool('upload')
                self.assertIsNone(self.rc)
                self.server.die_at = None
                part = self.mods() not in (self.first, {**self.first, TWEAKS: DATA[0], COMPAT: DATA[1]})
                self.assertEqual(self.run_tool('check', rc=int(part)).count('Do NOT start it'), int(part))
                self.run_tool(then, rc=0)
                self.assertEqual(tree(self.srv), self.both() if then == 'upload' else self.first)
                self.run_tool('undo', rc=0)

    def test_an_error_of_the_program_itself(self):
        with mock.patch.object(K, 'transfer', side_effect=RuntimeError('boom')):
            out = self.run_tool('upload', rc=1)
        self.assertIn('do NOT start the server yet', out.split('broke off')[1])
        with mock.patch.object(K, 'inside', side_effect=RuntimeError('boom')):
            self.assertIn('Nothing was changed on the server', self.run_tool('upload', rc=1))


@unittest.skipUnless(shutil.which('lftp'), 'needs lftp')
class OverFtp(Case):
    def serve(self, rules=()):
        s = MiniFTP(self.srv, rules)
        self.addCleanup(s.close)
        return s, {'HOST': '127.0.0.1', 'PORT': str(s.port)}

    def test_check_upload_check_undo(self):
        s, real = self.serve()
        self.run_tool('check', rc=0, real=real)
        self.assertEqual({c for c, _ in s.log} & {'STOR', 'DELE', 'MKD', 'RMD', 'APPE', 'RNFR', 'SITE'}, set())
        self.run_tool('upload', rc=0, real=real)
        self.assertEqual(tree(self.srv), self.both())
        self.assertIn('identical to the tested files', self.run_tool('check', rc=0, real=real))
        self.run_tool('undo', rc=0, real=real)
        self.assertEqual(tree(self.srv), self.first)
        self.assertEqual({c for c, _ in s.log} & {'APPE', 'REST', 'RNFR', 'NLST', 'MKD', 'RMD'}, set())
        self.assertEqual({a.lstrip('/') for c, a in s.log if c in ('STOR', 'DELE')}, {TWEAKS, COMPAT, SETTINGS})

    def test_a_server_that_takes_no_file(self):
        _, real = self.serve([('STOR', 'Compat', '553 no')])
        self.assertIn('taken away again', self.run_tool('upload', rc=1, real=real))
        self.assertEqual(tree(self.srv), self.first)


class Files(unittest.TestCase):
    """The real list, the workflow and the page for the players belong together."""
    def test_the_workflow_is_thin_ordered_and_cannot_drift(self):
        t = text_of('colony-addons.yml')
        self.assertEqual([r.strip() for r in run_scripts(t)], ['python3 scripts/colony_addons.py guard',
                                                              'sudo apt-get update -qq && sudo apt-get install -y -qq lftp',
                                                              'python3 scripts/colony_addons.py run'])
        self.assertEqual(options(t, 'mode'), list(K.MODES))
        self.assertRegex(t, r'(?m)^      mode:\n(        .*\n)*?        default: check$')
        self.assertLess(t.index('colony_addons.py guard'), t.index('secrets.'))
        self.assertRegex(t, r'(?m)^concurrency:\n  group: tfg-update\n  cancel-in-progress: false$')
        self.assertRegex(t, r'(?m)^permissions:\n  contents: read$')
        self.assertNotIn('upload-artifact', t)
        limit = 60 * int(re.search(r'(?m)^    timeout-minutes: (\d+)$', t).group(1))
        self.assertGreaterEqual(limit, K.LIMIT_S + 600)       # GitHub kills a job at its limit without a word
        for line in t.split('\n'):
            if '${{' in line and not line.lstrip().startswith('#'):
                self.assertRegex(line, r'^\s+[A-Z_0-9]+: \$\{\{ (inputs|secrets)\.[A-Za-z_0-9]+ \}\}$|^run-name: ')

    def test_the_page_for_the_players_names_the_same_files(self):
        with open(os.path.join(ROOT, 'docs', 'minecolonies', 'ADDONS.md')) as f:
            doc = f.read()
        for f in REAL_FILES:
            self.assertIn(f['name'], doc)
            self.assertRegex(doc, r'https://www\.curseforge\.com/minecraft/mc-mods/minecolonies-(tweaks|compatibility)/files/%d\b' % f['id'])
            self.assertIn('{:,}'.format(f['size']), doc)
        self.assertEqual(len(set(re.findall(r'MineColonies_\w+-1\.21\.1-[\d.]+\d\.jar', doc))), 2)      # and no other version
        for word in (SETTINGS.split('/')[1], 'disableLeisure = false', 'decideDelay = 400'):
            self.assertIn(word, doc)

    def test_no_mod_file_is_kept_in_this_public_repo(self):
        for dp, dns, fns in os.walk(ROOT):
            dns[:] = [d for d in dns if d != '.git']
            self.assertEqual([n for n in fns if A.RELATED.search(n) and n.endswith('.jar')], [], dp)


if __name__ == '__main__':
    unittest.main(verbosity=1)
