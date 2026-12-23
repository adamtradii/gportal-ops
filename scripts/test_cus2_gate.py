#!/usr/bin/env python3
"""Tests for the CUS2 install path: scripts/cus2_gate.py, the env settings of scripts/tfg_ftp.py, the TFG guard and the
workflow file. Real lftp against a temp dir (scripts/fake_lftp.py).   Run: python3 scripts/test_cus2_gate.py"""
import json, os, re, shutil, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cus2_gate as G  # noqa: E402
import tfg_ftp  # noqa: E402
from test_tfg_ftp import Env  # noqa: E402

# first lines of real logs (NeoForge 21.1.268 booted locally; the Forge one from a 1.20.1-47.4.13 server)
NEO = ('[23Dec2026 21:18:29.593] [main/INFO] [cpw.mods.modlauncher.Launcher/MODLAUNCHER]: ModLauncher running: args '
       '[--launchTarget, forgeserver, --fml.neoForgeVersion, %s, --fml.fmlVersion, 4.0.42, --fml.mcVersion, 1.21.1, '
       '--fml.neoFormVersion, 20240808.144430, nogui]\n')
FORGE = ('[01Sep2026 10:00:00.000] [main/INFO] [cpw.mods.modlauncher.Launcher/MODLAUNCHER]: ModLauncher running: args '
         '[--launchTarget, forgeserver, --fml.forgeVersion, 47.4.13, --fml.mcVersion, 1.20.1, --fml.forgeGroup, '
         'net.minecraftforge, --fml.mcpVersion, 20230612.114412]\n')
STOP = '[23Dec2026 21:30:00.000] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: Stopping server\n'
WF = os.path.join(HERE, '..', '.github', 'workflows')


def settings():
    """The env block of cus2-install.yml, so the tests run with what the workflow really uses."""
    import yaml
    env = yaml.safe_load(open(os.path.join(WF, 'cus2-install.yml')))['jobs']['cus2']['env']
    return {k: v for k, v in env.items() if '${{' not in v}


class T(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.addCleanup(shutil.rmtree, self.e.w, True)

    def gate(self, cmd='check', **extra):
        env = dict(os.environ, SLEEP='0', HOST='h', FPASS='secretpw', FUSER='u', FAKE_STATE=os.path.join(self.e.w, 's.json'),
                   LFTP_CMD=json.dumps([sys.executable, os.path.join(HERE, 'fake_lftp.py'), 'file://' + self.e.srv]), **extra)
        p = subprocess.run([sys.executable, os.path.join(HERE, 'cus2_gate.py'), cmd], cwd=self.e.cwd, env=env,
                           capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def switched(self, ver='21.1.268', **more):
        self.e.remote(dict({'logs/latest.log': NEO % ver + STOP, 'server.properties': 'level-name=world\n'}, **more))

    def test_ready(self):
        self.switched()
        rc, out = self.gate()
        self.assertEqual(rc, 0, out)
        self.assertIn('READY for Create Ultimate Selection 2 13.9.0', out)

    def test_refused_without_proof(self):
        for log, text in ((None, 'there is no logs/latest.log'), (FORGE + STOP, 'it is Forge 47.4.13'),
                          ('garbage\n', 'no loader version line'), (NEO % '21.1.234' + STOP, 'need 21.1.248'),
                          (NEO.replace('1.21.1', '1.21.4') % '21.4.10' + STOP, 'Minecraft 1.21.4')):
            shutil.rmtree(self.e.srv)
            os.makedirs(self.e.srv)
            self.e.remote({'server.properties': 'x=1\n'})
            if log:
                self.e.remote({'logs/latest.log': log})
            rc, out = self.gate()
            self.assertEqual(rc, 1, out)
            self.assertIn(text, out)
            self.assertIn('NOT READY; nothing was changed', out)

    def test_network_errors_are_not_absence(self):
        self.switched()
        for f, text in (('logs/latest.log', 'could not be read over FTP'), ('.tfg-version', '.tfg-version could not')):
            rc, out = self.gate(FAKE_GETERR=json.dumps([f]))
            self.assertEqual(rc, 1, out)
            self.assertIn(text, out)

    def test_other_build_is_a_warning(self):
        self.switched('21.1.260')
        rc, out = self.gate()
        self.assertEqual(rc, 0, out)
        self.assertIn('the pack names 21.1.268', out)

    def test_running_server_and_leftover_tfg(self):
        self.e.remote({'logs/latest.log': NEO % '21.1.268', 'server.properties': ''})
        self.assertEqual(self.gate()[0], 1)
        self.assertEqual(self.gate(SERVER_STOPPED='true')[0], 0)
        self.e.remote({'.tfg-version': '0.13.19'})
        rc, out = self.gate(SERVER_STOPPED='true')
        self.assertEqual(rc, 1)
        self.assertIn('did not empty it', out)

    def test_world_rules(self):
        self.switched(**{'world/level.dat': 'w'})
        rc, out = self.gate()
        self.assertEqual(rc, 0, out)
        self.assertIn('install with wipe_world=true', out)
        self.e.remote({'server.properties': 'level-name=galaxy\n'})
        self.assertEqual(self.gate(WIPE_WORLD='true')[0], 1)
        self.assertEqual(self.gate(WIPE_WORLD='true', WORLD_NAME='other')[0], 1)
        self.assertEqual(self.gate(WIPE_WORLD='true', WORLD_NAME='galaxy')[0], 1)   # right name, but not made by that start
        self.e.remote({'logs/latest.log': self.e.read('logs/latest.log') + '\nNo existing world data, creating new world\n'})
        rc, out = self.gate(WIPE_WORLD='true', WORLD_NAME='galaxy')
        self.assertEqual(rc, 0, out)

    def test_whole_install_with_the_workflows_settings(self):
        s = dict(settings(), MIN_STAGED_FILES='3')
        self.switched(**{'world/level.dat': 'W', 'mods/old.jar': 'o', 'config/neoforge-common.toml': 'n',
                         'tacz/keep.txt': 'k', 'server.properties': 'motd=hi\nenable-query=true\n'})
        self.e.stage({'mods/create-1.21.1-6.0.10.jar': 'c', 'config/a.toml': 'a', 'kubejs/m.js': 'm'})
        self.assertEqual(self.gate()[0], 0)
        self.assertEqual(self.gate('begin')[0], 0)
        self.assertEqual(self.e.read('.cus2-version'), '13.9.0 INSTALLING')
        for cmd in ('stagemanifest', 'stagecheck', 'wipe', 'upload', 'fixes', 'verify', 'marker'):
            rc, out = self.e.run(cmd, LATEST='13.9.0', **s)
            self.assertEqual(rc, 0, cmd + out)
        self.assertEqual(self.e.read('.cus2-version'), '13.9.0')
        self.assertIsNone(self.e.read('mods/old.jar'))
        self.assertEqual(self.e.read('world/level.dat'), 'W')                 # no wipe_world: the world stays
        self.assertEqual(self.e.read('tacz/keep.txt'), 'k')                   # a TFG folder, not this pack's
        self.assertEqual(self.e.read('eula.txt'), 'eula=true\n')
        p = self.e.read('server.properties').split('\n')
        self.assertIn('enable-query=false', p)
        self.assertIn('motd=hi', p)
        self.assertNotIn('tfc', self.e.read('server.properties'))
        self.assertIsNone(self.e.read('config/modernfix-mixins.properties'))
        self.assertIsNone(self.e.read('.tfg-version'))
        self.assertEqual(self.e.run('wipe', WIPE_WORLD='true', **s)[0], 0)
        self.assertIsNone(self.e.read('world/level.dat'))

    def test_incomplete_wipe_stops_and_protected_names_are_refused(self):
        s = settings()
        self.e.remote({'mods/a.jar': 'a', 'world/level.dat': 'W', 'config/c': 'c'})
        self.assertEqual(self.e.run('wipe', FAKE_NOWIPE='["mods"]', **s)[0], 1)
        self.e.remote({'config/c': 'c'})
        self.assertEqual(self.e.run('wipe', **dict(s, WIPE_DIRS='config world'))[0], 1)
        self.assertEqual(self.e.read('config/c'), 'c')

    def test_tfg_guard(self):
        self.assertEqual(self.e.run('cus2guard')[0], 0)
        self.assertEqual(self.e.run('cus2guard', FAKE_GETERR='[".cus2-version"]')[0], 1)
        for v in ('13.9.0', '13.9.0 INSTALLING'):
            self.e.remote({'.cus2-version': v})
            rc, out = self.e.run('cus2guard')
            self.assertEqual(rc, 1)
            self.assertIn(v, out)
        self.assertEqual(self.e.run('cus2guard', REPLACE_CUS2='true')[0], 0)
        self.assertEqual(self.e.run('marker', REPLACE_CUS2='true', LATEST='0.13.19')[0], 0)
        self.assertIsNone(self.e.read('.cus2-version'))

    def test_tfg_defaults_are_unchanged(self):
        self.assertEqual(tfg_ftp.WIPE_DIRS, ['mods', 'config', 'kubejs', 'defaultconfigs', 'scripts', 'tacz', 'patchouli_books'])
        self.assertEqual(tfg_ftp.MARKER, '.tfg-version')
        self.assertIn(('server.properties', 'level-type=tfc:overworld'), tfg_ftp.FIXES)
        self.assertEqual(len(tfg_ftp.FIXES), 6)

    def test_workflows(self):
        import yaml
        w = yaml.safe_load(open(os.path.join(WF, 'cus2-install.yml')))
        self.assertEqual(list(w[True]), ['workflow_dispatch'])               # 'on' parses as True; no schedule
        inputs = w[True]['workflow_dispatch']['inputs']
        self.assertEqual((inputs['mode']['default'], inputs['source']['default'], inputs['wipe_world']['default']),
                         ('build_only', 'serverpack', 'false'))
        self.assertEqual(w['concurrency'], yaml.safe_load(open(os.path.join(WF, 'tfg-update.yml')))['concurrency'])
        job = w['jobs']['cus2']
        self.assertNotIn('secrets.', json.dumps(job['env']))
        ftp = [s for s in job['steps'] if 'secrets.' in json.dumps(s)]
        self.assertEqual(len(ftp), 8)
        for s in job['steps']:
            offline = 'build_only' in s.get('if', '') or 'if' not in s
            if s in ftp:                                                      # never in build_only
                self.assertIn(s['if'], ("inputs.mode == 'install'", "inputs.mode == 'check' || inputs.mode == 'install'"))
            if offline:
                self.assertNotIn('cus2_gate', s.get('run', ''))
                self.assertLessEqual(set(re.findall(r'tfg_ftp\.py (\w+)', s.get('run', ''))), {'stagemanifest', 'stagecheck'})
            if re.search(r'gate.py begin|tfg_ftp.py (wipe|upload|fixes|marker)', s.get('run', '')):
                self.assertEqual(s['if'], "inputs.mode == 'install'")
        t = open(os.path.join(WF, 'tfg-update.yml')).read()
        self.assertLess(t.index('tfg_ftp.py cus2guard'), t.index('tfg_ftp.py release '))


if __name__ == '__main__':
    unittest.main()
