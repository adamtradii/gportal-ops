#!/usr/bin/env python3
"""Failsafe tests (2026-11-29): backup -> failed install -> automatic rollback, post-install verify, stage check,
restart time guard, the marker parser of old_pack.py. Real lftp against a temp dir (scripts/fake_lftp.py).
Run: python3 scripts/test_failsafes.py"""
import datetime, json, os, shutil, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tfg_ftp  # noqa: E402
import old_pack  # noqa: E402
from test_tfg_ftp import Env  # noqa: E402

KP = dict(KEEP_FILES='mods/tfgcrew-1.20.1-0.2.0.jar config/tfgcrew-common.toml')


def old_pack_files():
    d = {'README.md': 'old readme', 'mods/TerraFirmaGreg-Core-Modern-0.9.31.jar': 'CORE31', 'config/a.toml': 'a=old',
         'kubejs/s.js': 'old script', 'tacz/LICENSE.txt': 'lic'}
    for i in range(5):
        d['mods/o%02d.jar' % i] = 'old%d' % i * 3
    return d


def new_pack_files():
    d = {'README.md': 'new readme', 'mods/TerraFirmaGreg-Core-Modern-0.9.40.jar': 'CORE40new', 'config/a.toml': 'a=new',
         'kubejs/s.js': 'new script', 'kubejs/n.js': 'n', 'tacz/LICENSE.txt': 'lic'}
    for i in range(6):
        d['mods/n%02d.jar' % i] = 'new%d' % i * 4
    return d


class T(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.addCleanup(shutil.rmtree, self.e.w, True)

    def stage_at(self, sub, files):
        for rel, data in files.items():
            p = os.path.join(self.e.cwd, sub, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w').write(data)

    def installed_server(self):
        """The server as a good old install left it: the old pack, the crew jar + config, a runtime-edited config."""
        srv = dict(old_pack_files())
        srv['config/a.toml'] = 'a=EDITED-on-server'
        srv['config/runtime.toml'] = 'made by a mod at boot'
        srv.update({'mods/tfgcrew-1.20.1-0.2.0.jar': 'CREWJAR', 'config/tfgcrew-common.toml': 'secret=1',
                    '.tfg-version': '0.13.17', 'world/level.dat': 'W'})
        self.e.remote(srv)
        self.stage_at('old/stage', old_pack_files())
        open(os.path.join(self.e.cwd, 'old/version.txt'), 'w').write('0.13.17\n')
        open(os.path.join(self.e.cwd, 'current.txt'), 'w').write('0.13.17')
        self.e.stage(new_pack_files())

    def test_failed_upload_rolls_back_exactly(self):
        self.installed_server()
        self.assertEqual(self.e.run('save', **KP)[0], 0)
        rc, out = self.e.run('backup', **KP)
        self.assertEqual(rc, 0, out)
        plan = json.load(open(os.path.join(self.e.cwd, 'rollback.json')))
        self.assertTrue(plan['ready'], plan)
        self.assertIn('server copy', plan['config'])
        self.assertEqual(self.e.run('wipe')[0], 0)
        rc, out = self.e.run('upload', FAKE_FAIL=json.dumps({'mods/n03.jar': 99}))
        self.assertEqual(rc, 1, out)
        rc, out = self.e.run('rollback', **KP)
        self.assertEqual(rc, 0, out)
        for rel, data in old_pack_files().items():
            if rel != 'config/a.toml':
                self.assertEqual(self.e.read(rel), data, rel)
        self.assertEqual(self.e.read('config/a.toml'), 'a=EDITED-on-server')      # the server's own config came back
        self.assertEqual(self.e.read('config/runtime.toml'), 'made by a mod at boot')
        self.assertEqual(self.e.read('mods/tfgcrew-1.20.1-0.2.0.jar'), 'CREWJAR')
        self.assertEqual(self.e.read('config/tfgcrew-common.toml'), 'secret=1')
        self.assertIsNone(self.e.read('mods/n00.jar'))                            # no new jar left beside the old ones
        self.assertEqual(self.e.read('.tfg-version'), '0.13.17')
        self.assertEqual(self.e.read('world/level.dat'), 'W')
        self.assertTrue(open(os.path.join(self.e.cwd, 'rollback-result.txt')).read().startswith('OK'))

    def test_server_mod_not_in_rebuilt_pack_is_copied_for_the_rollback(self):
        self.installed_server()
        self.e.remote({'mods/handadded.jar': 'HAND'})
        self.e.run('save', **KP)
        self.assertEqual(self.e.run('backup', **KP)[0], 0)
        self.assertEqual(open(os.path.join(self.e.cwd, 'rollback-stage/mods/handadded.jar')).read(), 'HAND')
        self.assertFalse(json.load(open(os.path.join(self.e.cwd, 'rollback.json')))['exact_old_pack'])

    def test_no_old_pack_means_no_rollback(self):
        self.installed_server()
        shutil.rmtree(os.path.join(self.e.cwd, 'old'))
        self.e.run('save', **KP)
        self.e.run('backup', **KP)
        plan = json.load(open(os.path.join(self.e.cwd, 'rollback.json')))
        self.assertFalse(plan['ready'])
        rc, out = self.e.run('rollback', **KP)
        self.assertEqual(rc, 1, out)
        self.assertIn('NO ROLLBACK POSSIBLE', out)

    def test_verify_good_install_and_catches_missing_wrong_and_crew_jar(self):
        self.installed_server()
        self.e.run('save', **KP)
        self.e.run('wipe')
        self.assertEqual(self.e.run('upload')[0], 0)
        self.e.run('restore', **KP)
        rc, out = self.e.run('verify', **KP)
        self.assertEqual(rc, 0, out)
        # crew jar gone (the incident) -> verify fails
        os.remove(os.path.join(self.e.srv, 'mods/tfgcrew-1.20.1-0.2.0.jar'))
        rc, out = self.e.run('verify', **KP)
        self.assertEqual(rc, 1, out)
        self.assertIn('tfgcrew-1.20.1-0.2.0.jar', out)
        self.e.remote({'mods/tfgcrew-1.20.1-0.2.0.jar': 'CREWJAR', 'mods/n01.jar': 'truncated'})
        rc, out = self.e.run('verify', **KP)
        self.assertEqual(rc, 1, out)
        self.assertIn('wrong size', out)
        self.e.remote({'mods/n01.jar': new_pack_files()['mods/n01.jar']})
        os.remove(os.path.join(self.e.srv, 'kubejs/n.js'))
        rc, out = self.e.run('verify', **KP)
        self.assertEqual(rc, 1, out)
        self.assertIn('kubejs/', out)

    def test_verify_deletes_a_stray_old_jar(self):
        self.installed_server()
        self.e.run('save', **KP)
        self.e.run('wipe', FAKE_NOWIPE=json.dumps(['mods']))      # the old jars survive the wipe
        self.e.run('upload')
        self.e.run('restore', **KP)
        rc, out = self.e.run('verify', **KP)
        self.assertEqual(rc, 0, out)
        self.assertIsNone(self.e.read('mods/o01.jar'))
        self.assertEqual(self.e.read('mods/tfgcrew-1.20.1-0.2.0.jar'), 'CREWJAR')

    def test_dry_run_backup_and_verify_change_nothing(self):
        self.installed_server()
        self.e.run('save', DRY_RUN='true', **KP)
        rc, out = self.e.run('backup', DRY_RUN='true', **KP)
        self.assertEqual(rc, 0, out)
        rc, out = self.e.run('verify', DRY_RUN='true', **KP)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.e.read('mods/o01.jar'), old_pack_files()['mods/o01.jar'])

    def test_stagecheck(self):
        self.e.stage(dict(new_pack_files()))
        self.assertEqual(self.e.run('stagemanifest')[0], 0)
        self.assertEqual(self.e.run('stagecheck', MIN_STAGED_FILES='5')[0], 0)
        open(os.path.join(self.e.cwd, 'stage/mods/n02.jar'), 'w').write('changed')
        rc, out = self.e.run('stagecheck', MIN_STAGED_FILES='5')
        self.assertEqual(rc, 1, out)
        self.assertIn('Nothing was deleted', out)

    def test_compare_files(self):
        self.assertEqual(tfg_ftp.compare_files({'a': 1, 'b': 2, 'x': 9}, {'a': 1, 'b': 3, 'c': 4}),
                         (['c'], [('b', 2, 3)], ['x']))

    def test_time_guard(self):
        u = lambda *a: datetime.datetime(*a, tzinfo=datetime.timezone.utc)
        # PST (winter): restarts 12:00 and 00:00 UTC
        self.assertTrue(tfg_ftp.time_guard(u(2026, 11, 29, 9, 17), 'start')[0])
        self.assertTrue(tfg_ftp.time_guard(u(2026, 11, 29, 9, 20), 'prewipe')[0])      # 160 min left
        self.assertFalse(tfg_ftp.time_guard(u(2026, 11, 29, 10, 45), 'start')[0])      # 75 min before 12:00
        self.assertFalse(tfg_ftp.time_guard(u(2026, 11, 29, 10, 15), 'prewipe')[0])    # 105 < 120
        self.assertFalse(tfg_ftp.time_guard(u(2026, 11, 29, 12, 10), 'start')[0])      # 10 min after a restart
        self.assertFalse(tfg_ftp.time_guard(u(2026, 11, 29, 23, 0), 'start')[0])
        self.assertTrue(tfg_ftp.time_guard(u(2026, 11, 29, 19, 0), 'prewipe')[0])
        # PDT (summer): restarts 11:00 and 23:00 UTC
        self.assertFalse(tfg_ftp.time_guard(u(2026, 7, 1, 9, 20), 'prewipe')[0])       # 100 min before 11:00
        self.assertTrue(tfg_ftp.time_guard(u(2026, 7, 1, 9, 20), 'start')[0])

    def test_parse_marker(self):
        self.assertEqual(old_pack.parse_marker('0.13.17'), ('0.13.17', None))
        self.assertEqual(old_pack.parse_marker('0.13.19+cf2\n'), ('0.13.19', '2'))
        self.assertIsNone(old_pack.parse_marker('none'))
        self.assertIsNone(old_pack.parse_marker(''))

    def test_lock_commit_finds_additions_version_in_history(self):
        self.assertIsNotNone(old_pack.lock_commit('2', os.path.dirname(HERE)))
        self.assertIsNone(old_pack.lock_commit('999', os.path.dirname(HERE)))


if __name__ == '__main__':
    unittest.main(verbosity=1)
