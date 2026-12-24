#!/usr/bin/env python3
"""Tests for scripts/datapack_ftp.py: the real lftp against a throw-away folder (file:// backend), FTP failures
injected by scripts/fake_lftp.py; the last class goes over real FTP to the tiny server of scripts/mini_ftp.py.
Needs lftp installed.   Run: python3 scripts/test_datapack_ftp.py"""
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'datapack_ftp.py')
sys.path.insert(0, HERE)
import datapack_ftp as D           # noqa: E402
from mini_ftp import MiniFTP       # noqa: E402

META = json.dumps({'pack': {'pack_format': 48, 'description': 'test pack'}})
NEW, OLD, NAT = 'airbase_terrain.zip', 'airport_to_grassland.zip', 'natural_terrain.zip'
DIR = 'world4/datapacks'


def zip_bytes(functions, extra=b''):
    """A small datapack with the given function names ('terra:start', ...)."""
    path = os.path.join(tempfile.mkdtemp(), 'z.zip')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('pack.mcmeta', META)
        for f in functions:
            ns, name = f.split(':')
            z.writestr('data/%s/function/%s.mcfunction' % (ns, name), 'say %s\n' % f)
        if extra:
            z.writestr('data/%s/structure/extra.nbt' % ns, extra)
    with open(path, 'rb') as f:
        data = f.read()
    shutil.rmtree(os.path.dirname(path))
    return data


AIRBASE = zip_bytes(['terra:start', 'terra:wait', 'terra:p0'])
AIRBASE_OLD_BUILD = zip_bytes(['terra:start', 'terra:wait'], extra=b'an earlier build')
GRASS = zip_bytes(['grassland:start', 'grassland:s0'])
NATURAL = zip_bytes(['terra:start', 'terra:wait', 'terra:p1'], extra=b'natural')


PROPS = b'#Minecraft server properties\nmotd=x\nlevel-name=world4\nrcon.port=31337\nrcon.password=hunter2\n'


def sha(b):
    return hashlib.sha256(b).hexdigest()


class Env:
    def __init__(self):
        self.w = tempfile.mkdtemp()
        self.srv = os.path.join(self.w, 'srv')
        self.cwd = os.path.join(self.w, 'run')
        self.log = os.path.join(self.w, 'lftp.log')
        self.summary = os.path.join(self.w, 'summary.md')
        self.tmp = os.path.join(self.w, 'runner-temp')
        os.makedirs(self.tmp)
        os.makedirs(os.path.join(self.srv, DIR))
        os.makedirs(os.path.join(self.cwd, 'pack', 'datapacks'))
        for name, data in ((NEW, AIRBASE), (OLD, GRASS), (NAT, NATURAL)):
            self.repo(name, data)
        self.server('world4/level.dat', b'LEVEL')                  # things that must never change
        self.server('world4/region/r.0.0.mca', b'REGION')
        self.server('server.properties', PROPS)

    def repo(self, name, data):
        with open(os.path.join(self.cwd, 'pack', 'datapacks', name), 'wb') as f:
            f.write(data)

    def server(self, rel, data):
        p = os.path.join(self.srv, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)

    def read(self, rel):
        p = os.path.join(self.srv, rel)
        if not os.path.exists(p):
            return None
        with open(p, 'rb') as f:
            return f.read()

    def tree(self):
        out = {}
        for dp, _, fns in os.walk(self.srv):
            for fn in fns:
                rel = os.path.relpath(os.path.join(dp, fn), self.srv).replace(os.sep, '/')
                out[rel] = self.read(rel)
        return out

    def run(self, mode='upload', zip_name=NEW, confirm='STOPPED', expected=None, also='none', **extra):
        env = dict(os.environ, SLEEP='0', HOST='h', FPASS='secretpw', FUSER='u', MODE=mode, ZIP=zip_name,
                   CONFIRM=confirm, ALSO_REMOVE=also, EXPECTED_SHA256=sha(AIRBASE) if expected is None else expected,
                   LFTP_CMD=json.dumps([sys.executable, os.path.join(HERE, 'fake_lftp.py'), 'file://' + self.srv]),
                   FAKE_STATE=os.path.join(self.w, 'state.json'), FAKE_LOG=self.log, RUNNER_TEMP=self.tmp,
                   GITHUB_STEP_SUMMARY=self.summary)
        env.update(extra)
        p = subprocess.run([sys.executable, TOOL], cwd=self.cwd, env=env, capture_output=True, text=True)
        out = p.stdout + p.stderr
        for secret in ('hunter2', '31337', 'secretpw'):            # in every run of every test
            assert secret not in out and secret not in self.summary_text(), 'a secret was printed: ' + out
        assert os.listdir(self.tmp) == [], 'a copy of server.properties stayed on the runner'
        return p.returncode, out

    def sent(self):
        """Every command line that reached lftp, without settings and 'bye'."""
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            lines = [l.strip() for l in f]
        return [l for l in lines if l and not l.startswith(('set ', '--- end', 'bye'))]

    def words(self, cmd):
        return [shlex.split(l) for l in self.sent() if shlex.split(l)[0] == cmd]

    def summary_text(self):
        if not os.path.exists(self.summary):
            return ''
        with open(self.summary) as f:
            return f.read()


class T(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.addCleanup(shutil.rmtree, self.e.w, True)

    def assert_writes_only(self, names):
        """Whatever happened: every rm and put named an allowed zip of world4/datapacks from `names`, nothing else;
        no recursive delete, no resume, no folder was created."""
        ok = {'%s/%s' % (DIR, n) for n in names}
        for w in self.e.words('rm'):
            self.assertTrue(all(x in ('-f',) or x in ok for x in w[1:]), w)
            self.assertEqual(len([x for x in w[1:] if not x.startswith('-')]), 1, w)
        for w in self.e.words('put'):
            self.assertNotIn('-c', w)
            self.assertIn(w[w.index('-o') + 1], ok, w)
        for cmd in ('mkdir', 'mirror', 'mv', 'rmdir', 'chmod', 'mrm', 'glob'):
            self.assertEqual(self.e.words(cmd), [], cmd)
        for l in self.e.sent():
            self.assertNotIn('*', l)

    # ---------------------------------------------------------------- check
    def test_check_lists_names_and_sizes_and_changes_nothing(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        self.e.server(DIR + '/someone elses pack.zip', b'x' * 77)
        os.makedirs(os.path.join(self.e.srv, DIR, 'folderpack'))
        before = self.e.tree()
        rc, out = self.e.run(mode='check', confirm='')
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.e.tree(), before)
        self.assertEqual(self.e.words('rm') + self.e.words('put'), [])
        self.assertIn('%s: on the server, %d bytes, sha256 %s, the same file as in this repo'
                      % (OLD, len(GRASS), sha(GRASS)), out)
        self.assertIn('%s: not on the server' % NEW, out)
        self.assertIn('someone elses pack.zip (77 bytes)', out)
        self.assertIn('folderpack (a folder)', out)
        self.assertIn('Nothing was changed', self.e.summary_text())
        self.assertIn('the world the game loads (server.properties): level-name: world4', out)
        self.assertNotIn('motd', out)

    def test_check_of_an_empty_folder(self):
        rc, out = self.e.run(mode='check', confirm='')
        self.assertEqual(rc, 0, out)
        for n in (NEW, OLD, NAT):
            self.assertIn('%s: not on the server' % n, out)
        self.assertIn('nothing else is in the folder', out)

    def test_check_says_when_the_server_copy_is_another_build(self):
        self.e.server(DIR + '/' + NEW, AIRBASE_OLD_BUILD)
        rc, out = self.e.run(mode='check', confirm='')
        self.assertEqual(rc, 0, out)
        self.assertIn('sha256 %s, NOT the file this repo holds' % sha(AIRBASE_OLD_BUILD), out)

    def test_check_names_two_packs_with_the_same_functions(self):
        self.e.server(DIR + '/' + NEW, AIRBASE)
        self.e.server(DIR + '/' + NAT, NATURAL)
        rc, out = self.e.run(mode='check', confirm='')
        self.assertEqual(rc, 0, out)
        self.assertIn('both define 2 function name(s) (terra:start, terra:wait)', out)

    def test_check_with_a_network_error_is_not_read_as_absent(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run(mode='check', confirm='', FAKE_GETERR=json.dumps([DIR + '/' + OLD]))
        self.assertEqual(rc, 1, out)
        self.assertIn('%s: could not be read' % OLD, out)
        self.assertNotIn('%s: not on the server' % OLD, out)

    def test_absent_is_the_servers_own_wording(self):
        # the answer G-Portal gave to a get of a missing world4 file (workflow run 51539833280, 2026-12-24)
        path = 'world4/region/r.40002.40002.mca'
        self.assertTrue(D.X.says_no_such(['get: Access failed: 550 path does not exists (%s)' % path], path))
        for other in ('get: Fatal error: max-retries exceeded', 'get: Login failed: 530 User not found',
                      'get: %s: Login failed: 530 path does not exists' % path, 'Not connected',
                      'get: Access failed: 550 Permission denied (%s)' % path,
                      'get: Access failed: 550 backend not found (%s)' % path,
                      'get: Access failed: 550 path does not exists (world4/region/r.1.1.mca)'):
            self.assertFalse(D.X.says_no_such([other], path), other)

    def test_only_the_servers_own_words_count_as_not_there(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        for text in ('Login failed: 530 User not found', 'Access failed: 550 backend not found (%s/%s)' % (DIR, OLD),
                     'Access failed: 550 path does not exists (somewhere/else.zip)',
                     'Access failed: 451 path does not exists (%s/%s)' % (DIR, OLD)):
            say = json.dumps({DIR + '/' + OLD: text})
            rc, out = self.e.run(mode='check', confirm='', FAKE_SAY=say)
            self.assertEqual(rc, 1, out)
            self.assertIn('%s: could not be read' % OLD, out)
            rc, out = self.e.run(mode='remove', zip_name=OLD, FAKE_SAY=say)
            self.assertEqual(rc, 1, out)
            self.assertNotIn('Nothing to remove', out)
        self.assertEqual(self.e.read(DIR + '/' + OLD), GRASS)

    def test_a_server_that_stops_answering_never_gives_a_green_run(self):
        # from session n on every command is refused with words that sound like "not found". Reading takes 6 sessions
        # (folder, server.properties, three zips, listing), the rest is writing and proving. `proof` = the last session
        # that the result rests on; after it come only the third zip and the listing, which are printed for information
        for mode, proof in (('check', 5), ('remove', 10), ('upload', 12)):
            for n in range(1, proof + 1):
                e = Env()
                self.addCleanup(shutil.rmtree, e.w, True)
                e.server(DIR + '/' + OLD, GRASS)
                rc, out = e.run(mode=mode, zip_name=NEW if mode == 'upload' else OLD,
                                also=OLD if mode == 'upload' else 'none', FAKE_LOGIN_FROM=str(n))
                self.assertEqual(rc, 1, (mode, n, out))
                if e.read(DIR + '/' + OLD) is not None:
                    for claim in ('it does not exist (try', 'Nothing to remove', '%s: not on the server' % OLD):
                        self.assertNotIn(claim, out, (mode, n))
                self.assertIn('What happens next' if n > 1 else 'could not be opened', out)
            e = Env()
            self.addCleanup(shutil.rmtree, e.w, True)
            e.server(DIR + '/' + OLD, GRASS)
            rc, out = e.run(mode=mode, zip_name=NEW if mode == 'upload' else OLD,
                            also=OLD if mode == 'upload' else 'none', FAKE_LOGIN_FROM=str(proof + 1))
            self.assertEqual(rc, 0, (mode, out))                   # so the loop above really went up to the last proof

    def test_parse_listing_reads_the_servers_own_format(self):
        # lines as G-Portal printed them for world4 (workflow run 51536430271, 2026-12-24)
        lines = ['drwxrwxrwx 2 none none 4096 Dec 23 22:35 datapacks',
                 '-rw-rw-rw- 1 none none 708 Dec 23 13:49 mfix_stronghold_cache_v2.nbt',
                 '-rw------- 1 none none 8035 Dec 23 23:26 level.dat',
                 'drwxrwxrwx 18 none none 4096 Dec 23 23:26 lootr',
                 '-rw-rw-rw- 1 none none 21325 Dec 23 22:35 airport_to_grassland.zip',
                 '-rw-rw-rw- 1 none none 12 Jan  5  2026 name with spaces.zip',
                 'total 12', '', 'something else']
        entries, other = D.X.parse_listing(lines)
        self.assertEqual(entries, [('dir', 'datapacks', 4096), ('file', 'mfix_stronghold_cache_v2.nbt', 708),
                                   ('file', 'level.dat', 8035), ('dir', 'lootr', 4096),
                                   ('file', 'airport_to_grassland.zip', 21325), ('file', 'name with spaces.zip', 12)])
        self.assertEqual(other, ['something else'])

    # ---------------------------------------------------------------- upload
    def test_upload_then_remove_the_old_zip(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        self.e.server(DIR + '/keep me.zip', b'KEEP')
        rc, out = self.e.run(also=OLD)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)
        self.assertIsNone(self.e.read(DIR + '/' + OLD))
        self.assertEqual(self.e.read(DIR + '/keep me.zip'), b'KEEP')
        self.assertEqual(self.e.read('world4/level.dat'), b'LEVEL')
        self.assertEqual(self.e.read('server.properties'), PROPS)
        self.assert_writes_only([NEW, OLD])
        self.assertIn('%d bytes, sha256 %s, identical' % (len(AIRBASE), sha(AIRBASE)), out)
        s = self.e.summary_text()
        self.assertIn('Upload done and verified', s)
        self.assertIn('/function terra:start', s)
        self.assertIn('Found new data pack file/%s' % NEW, s)
        self.assertNotIn('secretpw', out)
        sent = self.e.sent()                                       # the old zip goes only AFTER the new one is up
        put_at = max(i for i, l in enumerate(sent) if l.startswith('put '))
        rm_old = [i for i, l in enumerate(sent) if l.startswith('rm ') and OLD in l]
        self.assertTrue(rm_old and min(rm_old) > put_at, sent)

    def test_the_log_is_read_before_the_command_is_typed(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run(also=OLD)
        self.assertEqual(rc, 0, out)
        steps = self.e.summary_text().split('### What happens next\n')[1].strip().split('\n')
        self.assertEqual([l.split(':')[0] for l in steps], ['1. Owner', '2. Lead', '3. Owner'])
        self.assertIn('Do not type any command yet', steps[0])
        for word in ('Found new data pack file/%s' % NEW, 'Failed to load function', "Couldn't load tag", '`terra:`',
                     'pack is loaded'):
            self.assertIn(word, steps[1])
        self.assertNotIn('/function', steps[0] + steps[1])
        self.assertIn('/function terra:start', steps[2])

    def test_before_the_first_write_the_summary_says_what_a_cut_off_run_means(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        self.assertEqual(self.e.run(also=OLD)[0], 0)
        s = self.e.summary_text()
        self.assertEqual(s.count('If NO result follows'), 1)
        self.assertLess(s.index('If NO result follows'), s.index('## Upload done and verified'))
        self.assertIn('do NOT start the server yet', s.split('## Upload done')[0])
        os.remove(self.e.summary)
        self.assertEqual(self.e.run(mode='check', confirm='')[0], 0)              # a run that writes nothing
        self.assertEqual(self.e.run(also=OLD)[0], 0)                              # nothing left to do: writes nothing
        self.assertNotIn('If NO result follows', self.e.summary_text())

    def test_when_the_time_is_up_it_stops_trying_and_still_tells(self):
        # the server answers all reads and is gone from the first write on
        self.e.server(DIR + '/' + NEW, AIRBASE_OLD_BUILD)
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run(also=OLD, FAKE_LOGIN_FROM='7', BUDGET_S='3')         # 6 sessions read, then nothing works
        self.assertEqual(rc, 1, out)
        s = self.e.summary_text()
        self.assertIn('## Upload FAILED', s)
        self.assertIn('do NOT start the server yet', s.split('### What happens next')[1])
        self.assertIn('could not be read', s)
        self.assertEqual(self.e.words('rm')[-1][-1], '%s/%s' % (DIR, NEW))        # the old zip was never touched
        self.assertEqual(self.e.read(DIR + '/' + OLD), GRASS)

    def test_a_slow_server_is_not_written_to_when_the_time_is_up(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        before = self.e.tree()
        for kw in (dict(also=OLD), dict(mode='remove', zip_name=OLD)):
            rc, out = self.e.run(BUDGET_S='0.001', **kw)
            self.assertEqual(rc, 1, out)
            self.assertIn('the time for this run was used up before anything was written', out)
        self.assertEqual(self.e.tree(), before)
        self.assertEqual(self.e.words('rm') + self.e.words('put'), [])

    def test_upload_without_also_remove_deletes_nothing(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.e.read(DIR + '/' + OLD), GRASS)
        self.assert_writes_only([NEW])

    def test_upload_when_the_old_zip_is_not_there(self):
        rc, out = self.e.run(also=OLD)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)
        self.assertIn('was not on the server: nothing to delete', out)
        self.assert_writes_only([NEW])

    def test_upload_is_safe_to_repeat(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        self.assertEqual(self.e.run(also=OLD)[0], 0)
        os.remove(self.e.log)
        rc, out = self.e.run(also=OLD)
        self.assertEqual(rc, 0, out)
        self.assertIn('Not uploaded again', out)
        self.assertEqual(self.e.words('put') + self.e.words('rm'), [])      # the second run changed nothing
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)

    def test_upload_replaces_an_earlier_build_and_keeps_a_copy_of_it(self):
        self.e.server(DIR + '/' + NEW, AIRBASE_OLD_BUILD)
        rc, out = self.e.run()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)
        with open(os.path.join(self.e.cwd, 'removed', 'previous-' + NEW), 'rb') as f:
            self.assertEqual(f.read(), AIRBASE_OLD_BUILD)

    def test_a_failed_put_is_retried(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run(also=OLD, FAKE_FAIL=json.dumps({DIR + '/' + NEW: 1}))
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)
        self.assertIsNone(self.e.read(DIR + '/' + OLD))

    def test_a_silently_wrong_upload_is_caught_by_the_read_back_and_retried(self):
        rc, out = self.e.run(FAKE_CORRUPT=json.dumps({DIR + '/' + NEW: 2}))
        self.assertEqual(rc, 0, out)
        self.assertIn('the size is right but the content differs', out)
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)

    def test_upload_that_never_works_deletes_nothing_and_leaves_no_partial_file(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        before = self.e.tree()
        rc, out = self.e.run(also=OLD, FAKE_FAIL=json.dumps({DIR + '/' + NEW: 99}))
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.e.tree(), before)                    # old zip still there, no new zip
        self.assertEqual([w for w in self.e.words('rm') if OLD in ' '.join(w)], [])
        self.assertIn('Nothing else was deleted', out)
        self.assertIn('%s was not touched' % OLD, out)
        self.assertIn('Upload FAILED', self.e.summary_text())
        self.assertNotIn('/function', self.e.summary_text())       # nobody is told to run anything
        self.assert_writes_only([NEW])

    def test_upload_that_always_arrives_wrong_is_cleaned_up_and_the_old_zip_stays(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        before = self.e.tree()
        rc, out = self.e.run(also=OLD, FAKE_CORRUPT=json.dumps({DIR + '/' + NEW: 99}))
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.e.tree(), before)
        self.assertIn('No part of the failed upload is left on the server', out)

    def test_failed_replacement_puts_the_earlier_file_back(self):
        self.e.server(DIR + '/' + NEW, AIRBASE_OLD_BUILD)
        self.e.server(DIR + '/' + OLD, GRASS)
        before = self.e.tree()
        rc, out = self.e.run(also=OLD, FAKE_CORRUPT=json.dumps({DIR + '/' + NEW: 3}))    # 3 tries fail, then it works
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.e.tree(), before)
        self.assertIn('is back in place', out)

    def test_unreadable_state_changes_nothing(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        before = self.e.tree()
        for bad in (NEW, OLD, NAT):
            rc, out = self.e.run(also=OLD, FAKE_GETERR=json.dumps([DIR + '/' + bad]))
            self.assertEqual(rc, 1, out)
            self.assertIn('Nothing was changed', out)
        self.assertEqual(self.e.tree(), before)
        self.assertEqual(self.e.words('rm') + self.e.words('put'), [])

    def test_old_zip_that_will_not_go_is_reported_and_the_new_zip_stays(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run(also=OLD, FAKE_NORM=json.dumps([DIR + '/' + OLD]))
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)
        self.assertEqual(self.e.read(DIR + '/' + OLD), GRASS)
        self.assertIn('could NOT be deleted: it is still there', out)
        self.assertIn('do NOT start the server yet', self.e.summary_text())

    def test_refused_when_another_pack_with_the_same_functions_stays(self):
        self.e.server(DIR + '/' + NAT, NATURAL)
        before = self.e.tree()
        for also in ('none', OLD):
            rc, out = self.e.run(also=also)
            self.assertEqual(rc, 1, out)
            self.assertIn('defines 2 of the same function name(s) (terra:start, terra:wait)', out)
        self.assertEqual(self.e.tree(), before)
        self.assertEqual(self.e.words('rm') + self.e.words('put'), [])
        rc, out = self.e.run(also=NAT)                             # removing that pack in the same run is fine
        self.assertEqual(rc, 0, out)
        self.assertIsNone(self.e.read(DIR + '/' + NAT))
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)

    def test_a_pack_with_other_function_names_may_stay(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run()
        self.assertEqual(rc, 0, out)

    def test_missing_folder_stops_the_run_and_nothing_is_created(self):
        shutil.rmtree(os.path.join(self.e.srv, 'world4', 'datapacks'))
        before = self.e.tree()
        for mode in ('check', 'upload', 'remove'):
            rc, out = self.e.run(mode=mode)
            self.assertEqual(rc, 1, out)
            self.assertIn('does not exist on the server', out)
        self.assertEqual(self.e.tree(), before)
        self.assertFalse(os.path.exists(os.path.join(self.e.srv, 'world4', 'datapacks')))
        self.assertEqual(self.e.words('rm') + self.e.words('put') + self.e.words('mkdir'), [])

    # ---------------------------------------------------------------- the world the game loads
    def test_upload_is_refused_when_the_game_loads_another_world(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        for props, shown in ((b'level-name=world\nrcon.password=hunter2\n', 'level-name: world'),
                             (b'rcon.password=hunter2\n', 'level-name: not set'),
                             (b'level-name=world4 \nrcon.password=hunter2\n', 'level-name: world4 (note: 1 white-space'),
                             (b'level-name=world4\nlevel-name=other\n', 'level-name: other (note: set 2 times')):
            self.e.server('server.properties', props)
            before = self.e.tree()
            rc, out = self.e.run(also=OLD)
            self.assertEqual(rc, 1, out)
            self.assertIn('The game loads another world than world4', out)
            self.assertIn(shown, out)
            self.assertEqual(self.e.tree(), before)
            self.assertEqual(self.e.words('rm') + self.e.words('put'), [])
            rc, out = self.e.run(mode='check', confirm='')         # the check says the same and is red
            self.assertEqual(rc, 1, out)
            self.assertIn(shown, out)

    def test_upload_is_refused_when_server_properties_cannot_be_read(self):
        before = self.e.tree()
        rc, out = self.e.run(FAKE_GETERR=json.dumps(['server.properties']))
        self.assertEqual(rc, 1, out)
        self.assertIn('Could not find out which world the game loads', out)
        self.assertEqual(self.e.tree(), before)
        self.assertEqual(self.e.words('rm') + self.e.words('put'), [])
        os.remove(os.path.join(self.e.srv, 'server.properties'))
        rc, out = self.e.run()
        self.assertEqual(rc, 1, out)
        self.assertIn('server.properties is not on the server', out)

    def test_remove_does_not_depend_on_the_level_name(self):
        self.e.server('server.properties', b'level-name=world\n')
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run(mode='remove', zip_name=OLD)
        self.assertEqual(rc, 0, out)
        self.assertIsNone(self.e.read(DIR + '/' + OLD))

    def test_server_properties_is_only_read(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        self.e.run(also=OLD)
        for w in self.e.words('put') + self.e.words('rm'):
            self.assertNotIn('server.properties', ' '.join(w))
        self.assertEqual(self.e.read('server.properties'), PROPS)

    # ---------------------------------------------------------------- refused before any FTP command
    def test_refused_requests_never_reach_the_server(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        before = self.e.tree()
        for kw in (dict(expected='0' * 64), dict(expected=''), dict(confirm=''), dict(confirm='stopped'),
                   dict(also=NEW), dict(zip_name='level.dat'), dict(mode='remove', also=OLD),
                   dict(mode='remove', confirm='yes'), dict(mode='wipe'), dict(also='everything'),
                   dict(also=OLD, GITHUB_RUN_ATTEMPT='2'), dict(mode='remove', zip_name=OLD, GITHUB_RUN_ATTEMPT='3'),
                   dict(zip_name=OLD, expected='')):
            rc, out = self.e.run(**kw)
            self.assertEqual(rc, 1, (kw, out))
            self.assertIn('REFUSED', out)
        self.assertFalse(os.path.exists(self.e.log), 'an lftp session was started for a refused request')
        self.assertEqual(self.e.tree(), before)

    def test_stale_repo_build_is_refused_before_any_ftp(self):
        self.e.repo(NEW, AIRBASE_OLD_BUILD)                        # the repo holds another build than the proven one
        rc, out = self.e.run(expected=sha(AIRBASE))
        self.assertEqual(rc, 1, out)
        self.assertIn('not the expected build', out)
        self.assertFalse(os.path.exists(self.e.log))

    # ---------------------------------------------------------------- remove
    def test_remove_deletes_exactly_that_zip(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        self.e.server(DIR + '/' + NEW, AIRBASE)
        self.e.server(DIR + '/keep me.zip', b'KEEP')
        rc, out = self.e.run(mode='remove', zip_name=OLD)
        self.assertEqual(rc, 0, out)
        self.assertIsNone(self.e.read(DIR + '/' + OLD))
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)
        self.assertEqual(self.e.read(DIR + '/keep me.zip'), b'KEEP')
        self.assert_writes_only([OLD])
        self.assertEqual(self.e.words('put'), [])
        self.assertFalse(os.path.exists(os.path.join(self.e.cwd, 'removed')))      # the repo holds that exact file

    def test_remove_of_a_zip_the_repo_does_not_hold_keeps_a_copy(self):
        self.e.server(DIR + '/' + NEW, AIRBASE_OLD_BUILD)
        rc, out = self.e.run(mode='remove')
        self.assertEqual(rc, 0, out)
        self.assertIsNone(self.e.read(DIR + '/' + NEW))
        with open(os.path.join(self.e.cwd, 'removed', NEW), 'rb') as f:
            self.assertEqual(f.read(), AIRBASE_OLD_BUILD)

    def test_remove_of_a_zip_that_is_not_there_is_fine(self):
        rc, out = self.e.run(mode='remove', zip_name=NAT)
        self.assertEqual(rc, 0, out)
        self.assertIn('is not on the server. Nothing was changed', out)
        self.assertEqual(self.e.words('rm'), [])

    def test_remove_that_does_not_happen_is_a_failure(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run(mode='remove', zip_name=OLD, FAKE_NORM=json.dumps([DIR + '/' + OLD]))
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.e.read(DIR + '/' + OLD), GRASS)
        self.assertIn('Remove FAILED', self.e.summary_text())
        self.assertIn('is not confirmed: the file is still there', out)

    def test_remove_with_unreadable_state_changes_nothing(self):
        self.e.server(DIR + '/' + OLD, GRASS)
        rc, out = self.e.run(mode='remove', zip_name=OLD, FAKE_GETERR=json.dumps([DIR + '/' + OLD]))
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.e.read(DIR + '/' + OLD), GRASS)
        self.assertEqual(self.e.words('rm'), [])


class OverFtp(unittest.TestCase):
    """The same script and the real lftp, over a real FTP connection."""
    def setUp(self):
        self.e = Env()
        self.addCleanup(shutil.rmtree, self.e.w, True)
        self.e.server(DIR + '/' + OLD, GRASS)

    def run_ftp(self, rules=(), **kw):
        s = MiniFTP(self.e.srv, rules)
        self.addCleanup(s.close)
        rc, out = self.e.run(LFTP_CMD='', HOST='127.0.0.1', PORT=str(s.port), **kw)
        return rc, out, s.log

    def test_check_upload_and_remove(self):
        rc, out, log = self.run_ftp(mode='check', confirm='')
        self.assertEqual(rc, 0, out)
        self.assertIn('%s: not on the server' % NEW, out)
        self.assertIn('the same file as in this repo', out)
        self.assertIn('nothing else is in the folder', out)
        self.assertFalse({c for c, _ in log} & {'STOR', 'DELE', 'NLST', 'MKD'})
        rc, out, log = self.run_ftp(also=OLD)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.e.read(DIR + '/' + NEW), AIRBASE)
        self.assertIsNone(self.e.read(DIR + '/' + OLD))
        self.assertEqual([a for c, a in log if c == 'STOR'], ['%s/%s' % (DIR, NEW)])
        self.assertEqual([a for c, a in log if c == 'DELE'], ['%s/%s' % (DIR, NEW), '%s/%s' % (DIR, OLD)])
        rc, out, log = self.run_ftp(mode='remove')
        self.assertEqual(rc, 0, out)
        self.assertIsNone(self.e.read(DIR + '/' + NEW))
        self.assertEqual(self.e.read('world4/level.dat'), b'LEVEL')

    def test_a_server_that_hangs_during_the_upload_does_not_hang_the_run(self):
        t = time.monotonic()
        rc, out, log = self.run_ftp([('STOR', '.', 'HANG'), ('DELE', '.', 'HANG')], also=OLD, SESSION_S='2', BUDGET_S='2')
        self.assertEqual(rc, 1, out)
        self.assertLess(time.monotonic() - t, 30)
        self.assertIn('## Upload FAILED', self.e.summary_text())
        self.assertIn('session timed out', out)
        self.assertEqual(self.e.read(DIR + '/' + OLD), GRASS)


if __name__ == '__main__':
    unittest.main(verbosity=1)
