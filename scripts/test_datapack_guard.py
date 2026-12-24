#!/usr/bin/env python3
"""Tests for scripts/datapack_guard.py (no server, no network).   Run: python3 scripts/test_datapack_guard.py"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import datapack_guard as G  # noqa: E402

META = json.dumps({'pack': {'pack_format': 48, 'description': 'test pack'}})


def read(path):
    with open(path, 'rb') as f:
        return f.read()


def sha_of(path):
    return hashlib.sha256(read(path)).hexdigest()


def make_zip(path, files):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return sha_of(path)


def airbase_files():
    return {'pack.mcmeta': META, 'data/terra/function/start.mcfunction': 'say start\n',
            'data/terra/function/wait.mcfunction': 'say wait\n', 'data/terra/tags/block/old.json': '{"values": []}'}


class T(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.zip = os.path.join(self.repo, G.PACK_DIR, 'airbase_terrain.zip')
        self.sha = make_zip(self.zip, airbase_files())

    def ok(self, **kw):
        a = dict(mode='upload', zip_name='airbase_terrain.zip', confirm='STOPPED', expected_sha256=self.sha,
                 also_remove='none', repo=self.repo)
        a.update(kw)
        return G.validate(**a)

    def refused(self, word, **kw):
        with self.assertRaises(G.Refused) as c:
            self.ok(**kw)
        self.assertIn(word, str(c.exception))
        return str(c.exception)

    # ---- the good request
    def test_good_upload_gives_name_size_sha_and_functions(self):
        p = self.ok(also_remove='airport_to_grassland.zip')
        self.assertEqual((p['mode'], p['zip'], p['remote']), ('upload', 'airbase_terrain.zip',
                                                              'world4/datapacks/airbase_terrain.zip'))
        self.assertEqual(p['sha256'], self.sha)
        self.assertEqual(p['size'], os.path.getsize(self.zip))
        self.assertEqual(p['also_remove'], 'airport_to_grassland.zip')
        self.assertEqual(p['functions'], ['terra:start', 'terra:wait'])
        self.assertEqual(G.start_command(p['functions']), '/function terra:start')
        self.assertTrue(p['sha_checked'])

    def test_sha_may_be_upper_case_with_spaces_around(self):
        self.assertEqual(self.ok(expected_sha256='  ' + self.sha.upper() + '\n')['sha256'], self.sha)

    # ---- allowed names
    def test_modes(self):
        for m in ('', 'install', 'UPLOAD', 'delete', 'check; rm -rf /'):
            self.refused('mode must be', mode=m)

    def test_only_the_three_zip_names(self):
        for z in ('', 'other.zip', '../airbase_terrain.zip', 'world4/level.dat', 'airbase_terrain.zip ../x',
                  'AIRBASE_TERRAIN.ZIP', 'airbase_terrain', '*.zip', 'server.properties'):
            for m in G.MODES:
                self.refused('zip must be', mode=m, zip_name=z)

    def test_also_remove_names(self):
        for a in ('airbase_terrain.zip.bak', 'level.dat', '*', '../x.zip', 'all'):
            self.refused('also_remove must be', also_remove=a)
        self.assertNotIn('airbase_terrain.zip', G.ALSO_REMOVE)       # the new pack can never be the "old" one
        for a in G.ALSO_REMOVE:
            self.assertTrue(a == 'none' or a in G.ALLOWED_ZIPS)

    def test_also_remove_is_never_the_zip_being_uploaded(self):
        for z in ('airport_to_grassland.zip', 'natural_terrain.zip'):
            make_zip(os.path.join(self.repo, G.PACK_DIR, z), {'pack.mcmeta': META})
            self.refused('being uploaded', zip_name=z, also_remove=z, expected_sha256='')

    def test_also_remove_only_with_upload(self):
        self.refused('only works together with mode=upload', mode='remove', also_remove='natural_terrain.zip')
        p = self.ok(mode='check', confirm='', also_remove='natural_terrain.zip')      # read-only: ignored, said so
        self.assertIsNone(p['also_remove'])
        self.assertTrue(any('ignored' in n for n in p['notes']))

    # ---- confirm word
    def test_write_modes_need_the_confirm_word(self):
        for m in G.WRITE_MODES:
            for c in ('', 'stopped', 'Stopped', 'yes', 'STOPPED!', 'STOP', 'S T O P P E D'):
                self.refused('STOPPED', mode=m, confirm=c)
            self.assertEqual(self.ok(mode=m, confirm=' STOPPED \n')['mode'], m)   # a phone adds a space

    def test_check_needs_no_confirm_word_and_no_file(self):
        os.remove(self.zip)
        p = self.ok(mode='check', confirm='', expected_sha256='')
        self.assertEqual(p['mode'], 'check')
        self.assertIsNone(p['local'])

    def test_remove_needs_no_repo_file(self):
        os.remove(self.zip)
        p = self.ok(mode='remove', expected_sha256='')
        self.assertEqual((p['mode'], p['remote']), ('remove', 'world4/datapacks/airbase_terrain.zip'))

    # ---- sha256
    def test_airbase_upload_without_sha_is_refused(self):
        self.refused('expected_sha256 is empty', expected_sha256='')
        self.refused('expected_sha256 is empty', expected_sha256='   ')

    def test_wrong_sha_is_refused(self):
        other = hashlib.sha256(b'another build').hexdigest()
        msg = self.refused('not the expected build', expected_sha256=other)
        self.assertIn(self.sha, msg)                               # says what the repo file really is

    def test_stale_build_in_the_repo_is_refused(self):
        make_zip(self.zip, dict(airbase_files(), **{'data/terra/function/extra.mcfunction': 'say x\n'}))
        self.refused('not the expected build')                     # self.sha is the sha of the earlier build

    def test_malformed_sha_is_refused_for_an_upload(self):
        for s in ('abc', self.sha[:-1], self.sha + '0', 'g' * 64, self.sha[:32] + ' ' + self.sha[32:]):
            self.refused('64 letters and digits', expected_sha256=s)
            for m in ('check', 'remove'):                          # not used there: said, not refused
                p = self.ok(mode=m, expected_sha256=s)
                self.assertTrue(any('expected_sha256 is not used' in n for n in p['notes']))

    def test_old_zips_sha_is_optional_but_checked_when_given(self):
        z = os.path.join(self.repo, G.PACK_DIR, 'natural_terrain.zip')
        sha = make_zip(z, {'pack.mcmeta': META, 'data/terra/function/start.mcfunction': 'say hi\n'})
        self.assertFalse(self.ok(zip_name='natural_terrain.zip', expected_sha256='')['sha_checked'])
        self.assertTrue(self.ok(zip_name='natural_terrain.zip', expected_sha256=sha)['sha_checked'])
        self.refused('not the expected build', zip_name='natural_terrain.zip', expected_sha256=self.sha)

    # ---- the file itself
    def test_missing_repo_file(self):
        os.remove(self.zip)
        self.refused('is not in this repo')

    def test_not_a_zip(self):
        with open(self.zip, 'wb') as f:
            f.write(b'this is a text file, not a zip' * 10)
        self.refused('not a readable zip', expected_sha256=sha_of(self.zip))

    def test_what_stops_the_server_from_starting(self):
        """a block of the Diagonal mods in a tag: the server does not start (seen on a test server, 24 December)"""
        for name in ('diagonalwalls:minecraft/polished_deepslate_wall', '#diagonalfences:any'):
            make_zip(self.zip, dict(airbase_files(), **{'data/terra/tags/block/open.json': '{"values": ["minecraft:stone", "%s"]}' % name}))
            self.refused('THE SERVER DOES NOT START', expected_sha256=sha_of(self.zip))
        make_zip(self.zip, dict(airbase_files(), **{'data/terra/tags/block/open.json': '{"values": ["minecraft:polished_deepslate_wall"]}'}))
        self.assertTrue(G.inspect_zip(self.zip)['names'])

    def test_what_the_game_leaves_out(self):
        make_zip(self.zip, dict(airbase_files(), **{'data/terra/tags/block/open.json': '{"values": ["minecraft:stone",]}'}))
        self.refused('is no valid JSON', expected_sha256=sha_of(self.zip))
        for line in ('execute if score a b matches 5..3 run say x', 'say 1\nkill @e[type=item,distance=4..2.5]', 'execute if score a b matches -1..-4 run say x'):
            make_zip(self.zip, dict(airbase_files(), **{'data/terra/function/more.mcfunction': line}))
            self.refused('goes backwards', expected_sha256=sha_of(self.zip))
        for line in ('execute if score a b matches 3..5 run say x', 'execute if score a b matches ..5 run say x', 'execute if score a b matches 5.. run say x',
                     'execute if score a b matches -4..-1 run say x', 'say @e[x=-10,dx=3,distance=..2.5]', 'say 3..2 is only talk'):
            make_zip(self.zip, dict(airbase_files(), **{'data/terra/function/more.mcfunction': line}))
            self.assertTrue(G.inspect_zip(self.zip)['names'], line)

    def test_empty_file(self):
        open(self.zip, 'wb').close()
        self.refused('empty file')

    def test_truncated_zip(self):
        data = read(self.zip)
        with open(self.zip, 'wb') as f:
            f.write(data[:len(data) // 2])
        self.refused('not a readable zip', expected_sha256=hashlib.sha256(data[:len(data) // 2]).hexdigest())

    def test_damaged_member_is_caught_by_its_checksum(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as z:
            for name, data in airbase_files().items():
                z.writestr(name, data)
        raw = bytearray(buf.getvalue())
        i = raw.find(b'say start')
        raw[i:i + 3] = b'SAY'                                       # same size, other bytes
        with open(self.zip, 'wb') as f:
            f.write(raw)
        self.refused('damaged', expected_sha256=hashlib.sha256(bytes(raw)).hexdigest())

    def test_pack_mcmeta_must_be_at_the_top(self):
        sha = make_zip(self.zip, {'airbase_terrain/' + k: v for k, v in airbase_files().items()})
        msg = self.refused('no pack.mcmeta at its top level', expected_sha256=sha)
        self.assertIn('inside a folder', msg)

    def test_pack_mcmeta_must_be_what_the_game_needs(self):
        for meta in ('not json', '[]', '{}', '{"pack": {"description": "x"}}', '{"pack": {"pack_format": 48}}',
                     '{"pack": {"pack_format": "48", "description": "x"}}',
                     '{"pack": {"pack_format": true, "description": "x"}}'):
            sha = make_zip(self.zip, dict(airbase_files(), **{'pack.mcmeta': meta}))
            self.refused('pack.mcmeta', expected_sha256=sha)

    def test_airbase_needs_its_start_function(self):
        files = airbase_files()
        del files['data/terra/function/start.mcfunction']
        sha = make_zip(self.zip, files)
        self.refused('data/terra/function/start.mcfunction', expected_sha256=sha)
        files['data/terra/functions/start.mcfunction'] = 'say old folder name\n'     # pre-1.21 folder name
        sha = make_zip(self.zip, files)
        self.refused('data/terra/function/start.mcfunction', expected_sha256=sha)

    def test_a_pack_that_could_act_by_itself_is_refused(self):
        for name in ('data/minecraft/tags/function/load.json', 'data/minecraft/tags/function/tick.json',
                     'data/terra/advancement/join.json',            # its reward can be a function
                     'data/terra/recipe/x.json', 'data/terra/worldgen/structure_set/x.json', 'data/terra/x.json',
                     'data/minecraft/tags/block/dirt.json', 'data/minecraft/loot_table/blocks/stone.json',
                     'data/neoforge/loot_modifiers/global_loot_modifiers.json', 'data/create/function/x.mcfunction'):
            sha = make_zip(self.zip, dict(airbase_files(), **{name: '{"values": ["terra:start"]}'}))
            msg = self.refused('could act by itself', expected_sha256=sha)
            self.assertIn(name, msg)
        # its own functions, structures and tags wait until a command names them; files outside data/ are not data
        sha = make_zip(self.zip, dict(airbase_files(), **{'data/terra/tags/function/mine.json': '{"values": []}',
                                                          'data/terra/structure/base.nbt': 'x', 'data/': '',
                                                          'data/terra/function/': '', 'pack.png': 'x'}))
        self.assertEqual(self.ok(expected_sha256=sha)['sha256'], sha)

    def test_overlay_folders_are_refused(self):
        for key in ('overlays', 'neoforge:overlays'):
            meta = json.dumps({'pack': {'pack_format': 48, 'description': 'x'},
                               key: {'entries': [{'formats': [48, 48], 'directory': 'ov'}]}})
            sha = make_zip(self.zip, dict(airbase_files(), **{
                'pack.mcmeta': meta, 'ov/data/minecraft/tags/function/load.json': '{"values": ["terra:start"]}'}))
            self.assertIn(key, self.refused('overlay folders', expected_sha256=sha))

    def test_a_re_run_is_not_a_new_confirmation(self):
        for m in G.WRITE_MODES:
            for attempt in ('2', '17', ' 3\n'):
                self.refused('Start a NEW run', mode=m, attempt=attempt)
            for attempt in ('', '1', None):
                self.assertEqual(self.ok(mode=m, attempt=attempt)['mode'], m)
        self.assertEqual(self.ok(mode='check', attempt='2')['mode'], 'check')        # looking again is fine

    def test_the_old_pack_can_be_removed_but_not_uploaded_again(self):
        make_zip(os.path.join(self.repo, G.PACK_DIR, 'airport_to_grassland.zip'), {'pack.mcmeta': META})
        self.refused('is not uploaded any more', zip_name='airport_to_grassland.zip', expected_sha256='')
        for m in ('check', 'remove'):
            self.assertEqual(self.ok(mode=m, zip_name='airport_to_grassland.zip')['zip'], 'airport_to_grassland.zip')
        self.assertEqual(self.ok(also_remove='airport_to_grassland.zip')['also_remove'], 'airport_to_grassland.zip')

    def test_kinds(self):
        self.assertEqual(self.ok()['kinds'], {'function': 2, 'tags/block': 1})
        self.assertEqual(G.kinds(['pack.mcmeta', 'data/', 'data/a/', 'data/a/function/', 'data/a/function/x.mcfunction',
                                  'data/a/structure/s.nbt', 'data/a/tags/block/t.json', 'data/b/function/y/z.mcfunction']),
                         {'function': 2, 'structure': 1, 'tags/block': 1})

    def test_function_ids(self):
        self.assertEqual(G.function_ids(['data/a/function/x.mcfunction', 'data/a/function/sub/y.mcfunction',
                                         'data/a/functions/old.mcfunction', 'data/a/tags/block/t.json',
                                         'data/b/function/start.mcfunction', 'pack.mcmeta']),
                         ['a:sub/y', 'a:x', 'b:start'])
        self.assertIsNone(G.start_command(['a:start', 'b:start']))
        self.assertIsNone(G.start_command([]))

    # ---- the real zips of this repo still pass
    def test_repo_zips_are_loadable_packs(self):
        root = os.path.dirname(HERE)
        for n, fn in (('airport_to_grassland.zip', 'grassland:start'), ('natural_terrain.zip', 'terra:start')):
            p = os.path.join(root, G.PACK_DIR, n)
            if not os.path.exists(p):
                self.skipTest(n + ' not in this checkout')
            info = G.inspect_zip(p)
            self.assertIn(fn, info['functions'])
            self.assertEqual(G.acts_by_itself(info['names'], G.OWN[n]), [])

    # ---- command line: what the workflow step runs
    def cli(self, **env):
        e = dict(os.environ, REPO=self.repo, MODE='upload', ZIP='airbase_terrain.zip', CONFIRM='STOPPED',
                 EXPECTED_SHA256=self.sha, ALSO_REMOVE='none')
        e.pop('GITHUB_STEP_SUMMARY', None)
        e.update(env)
        p = subprocess.run([sys.executable, os.path.join(HERE, 'datapack_guard.py')], env=e, capture_output=True,
                           text=True)
        return p.returncode, p.stdout + p.stderr

    def test_cli_prints_name_size_sha(self):
        rc, out = self.cli()
        self.assertEqual(rc, 0, out)
        self.assertIn('airbase_terrain.zip, %d bytes, sha256 %s' % (os.path.getsize(self.zip), self.sha), out)
        self.assertIn('it holds: 2 function, 1 tags/block', out)
        self.assertIn('it starts with: /function terra:start', out)
        self.assertIn('inputs OK', out)

    def test_cli_refusal_is_exit_1_with_a_summary(self):
        s = os.path.join(self.repo, 'summary.md')
        rc, out = self.cli(EXPECTED_SHA256='0' * 64, GITHUB_STEP_SUMMARY=s)
        self.assertEqual(rc, 1, out)
        self.assertIn('::error::REFUSED', out)
        self.assertIn('Nothing on the server was touched', out)
        self.assertIn('nothing on the server was touched', read(s).decode())
        self.assertNotIn('inputs OK', out)

    def test_cli_refuses_a_re_run(self):
        rc, out = self.cli(GITHUB_RUN_ATTEMPT='2')
        self.assertEqual(rc, 1, out)
        self.assertIn('this is a re-run (attempt 2)', out)
        self.assertEqual(self.cli(GITHUB_RUN_ATTEMPT='1')[0], 0)

    def test_cli_without_inputs_is_refused(self):
        rc, out = self.cli(MODE='', ZIP='')
        self.assertEqual(rc, 1, out)


if __name__ == '__main__':
    unittest.main(verbosity=1)
