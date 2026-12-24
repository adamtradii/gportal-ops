#!/usr/bin/env python3
"""Tests for the workflow files around the datapack upload and the safe settings read:
  * grassland-datapack.yml and server-settings.yml stay thin and cannot drift from the Python they call;
  * server-file.yml never prints server.properties. Its shell script is run here for real, with `sudo` stubbed out and
    `lftp` replaced by scripts/fake_lftp.py (the real lftp against a throw-away folder; needs lftp and bash).
Run: python3 scripts/test_workflows.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WF = os.path.join(ROOT, '.github', 'workflows')
sys.path.insert(0, HERE)
import datapack_guard as G  # noqa: E402
import ftp_exact as X       # noqa: E402
import props_keys as P      # noqa: E402

try:
    import yaml
except ImportError:                                            # the checks below do not need it
    yaml = None


def text_of(name):
    with open(os.path.join(WF, name)) as f:
        return f.read()


def run_scripts(text):
    """The `run:` scripts of a workflow file, in order, without a YAML library."""
    out, lines, i = [], text.split('\n'), 0
    while i < len(lines):
        block = re.match(r'^(\s*)(- )?run: \|\s*$', lines[i])
        single = re.match(r'^\s*(- )?run: (?!\|)(.+)$', lines[i])
        i += 1
        if single:
            out.append(single.group(2).strip())
        if not block:
            continue
        base = len(block.group(1)) + (2 if block.group(2) else 0)
        body = []
        while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > base):
            body.append(lines[i])
            i += 1
        indent = min(len(l) - len(l.lstrip()) for l in body if l.strip())
        out.append('\n'.join(l[indent:] for l in body).rstrip('\n') + '\n')
    return out


def options(text, key):
    m = re.search(r'^      %s:\n(?:        .*\n)*?        options: \[([^\]]*)\]' % re.escape(key), text, re.M)
    return [o.strip() for o in m.group(1).split(',')] if m else None


class Static(unittest.TestCase):
    def test_every_workflow_file_is_valid_yaml(self):
        if yaml is None:
            self.skipTest('PyYAML not installed')
        for name in sorted(os.listdir(WF)):
            doc = yaml.safe_load(text_of(name))
            self.assertIn('jobs', doc, name)
            self.assertTrue(doc.get('name'), name)

    def test_run_script_reader_agrees_with_yaml(self):
        if yaml is None:
            self.skipTest('PyYAML not installed')
        for name in ('grassland-datapack.yml', 'server-settings.yml', 'server-file.yml'):
            doc = yaml.safe_load(text_of(name))
            want = [s['run'] for j in doc['jobs'].values() for s in j['steps'] if 'run' in s]
            self.assertEqual([r.strip() for r in run_scripts(text_of(name))], [w.strip() for w in want], name)

    # ---- the datapack workflow
    def test_datapack_choices_are_the_guards_lists(self):
        t = text_of('grassland-datapack.yml')
        self.assertEqual(options(t, 'mode'), list(G.MODES))
        self.assertEqual(options(t, 'zip'), list(G.ALLOWED_ZIPS))
        self.assertEqual(options(t, 'also_remove'), list(G.ALSO_REMOVE))
        for key in ('expected_sha256', 'confirm'):
            self.assertRegex(t, r'(?m)^      %s:$' % key)
        self.assertRegex(t, r'(?m)^      mode:\n(        .*\n)*?        default: check$')      # read-only by default
        self.assertRegex(t, r'(?m)^      also_remove:\n(        .*\n)*?        default: none$')
        self.assertIn(G.CONFIRM_WORD, t)

    def test_datapack_workflow_is_thin_and_ordered(self):
        t = text_of('grassland-datapack.yml')
        runs = run_scripts(t)
        self.assertEqual([r.strip() for r in runs], ['python3 scripts/datapack_guard.py',
                                                     'sudo apt-get update -qq && sudo apt-get install -y -qq lftp',
                                                     'python3 scripts/datapack_ftp.py'])
        # the request is checked before lftp is installed and before any step that is given the FTP secrets
        self.assertLess(t.index('scripts/datapack_guard.py'), t.index('apt-get install'))
        self.assertLess(t.index('scripts/datapack_guard.py'), t.index('secrets.'))
        self.assertRegex(t, r'(?m)^concurrency:\n  group: tfg-update\n  cancel-in-progress: false$')
        self.assertRegex(t, r'(?m)^permissions:\n  contents: read$')
        self.assertIn('if-no-files-found: ignore', t)

    def test_the_scripts_end_before_the_job_does(self):
        """GitHub kills a job at its limit without a word. The script's own time is: the budget for new tries, then at
        most 10 more sessions (upload, undo or delete, last look), each with a hard limit; plus 10 minutes for the runner."""
        limit = {n: 60 * int(re.search(r'(?m)^    timeout-minutes: (\d+)$', text_of(n)).group(1))
                 for n in ('grassland-datapack.yml', 'server-settings.yml')}
        self.assertGreaterEqual(limit['grassland-datapack.yml'], X.BUDGET_S + 10 * X.SESSION_S + 600)
        self.assertGreaterEqual(limit['server-settings.yml'], 3 * (X.SESSION_S + 10) + 120)      # one file, three tries

    def test_inputs_and_secrets_reach_scripts_only_through_env(self):
        for name in ('grassland-datapack.yml', 'server-settings.yml'):
            t = text_of(name)
            for r in run_scripts(t):
                self.assertNotIn('${{', r, name)
            for line in t.split('\n'):
                if '${{' in line and not line.lstrip().startswith('#'):
                    self.assertRegex(line, r'^\s+[A-Z_0-9]+: \$\{\{ (inputs|secrets)\.[A-Za-z_0-9]+ \}\}$|^run-name: ',
                                     name)

    # ---- the settings reader
    def test_settings_reader_cannot_show_or_keep_the_file(self):
        t = text_of('server-settings.yml')
        self.assertEqual([r.strip() for r in run_scripts(t)],
                         ['sudo apt-get update -qq && sudo apt-get install -y -qq lftp',
                          'python3 scripts/props_keys.py --fetch'])
        code = '\n'.join(l for l in t.split('\n') if not l.lstrip().startswith('#'))
        for bad in ('upload-artifact', 'set -x', 'xtrace', 'debug', 'cat ', 'tee ', 'cache', 'ACTIONS_STEP_DEBUG',
                    'server-file', 'GITHUB_OUTPUT', 'GITHUB_ENV'):
            self.assertNotIn(bad, code)
        self.assertRegex(t, r'(?m)^permissions:\n  contents: read$')
        with open(os.path.join(HERE, 'props_keys.py')) as f:
            src = f.read()
        for bad in ('debug', 'set -x', 'cmd:trace', 'print(data', 'print(pairs', 'sys.stderr'):
            self.assertNotIn(bad, src)
        self.assertEqual(len(P.ALLOWED), 11)


def lftp_installed():
    return shutil.which('lftp') is not None and shutil.which('bash') is not None


@unittest.skipUnless(lftp_installed(), 'needs lftp and bash')
class ServerFile(unittest.TestCase):
    """server-file.yml's own shell script, run against a throw-away folder."""
    SECRET = 'S3cretRconPw!'
    PROPS = 'motd=hi\nlevel-name=world4\nmax-tick-time=60000\nrcon.port=31337\nrcon.password=S3cretRconPw!\nview-distance=10\n'

    def setUp(self):
        self.w = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.w, True)
        self.srv = os.path.join(self.w, 'srv')
        self.cwd = os.path.join(self.w, 'run')
        self.bin = os.path.join(self.w, 'bin')
        for d in (self.srv, self.cwd, self.bin):
            os.makedirs(d)
        scripts = run_scripts(text_of('server-file.yml'))
        self.assertEqual(len(scripts), 1)
        self.script = os.path.join(self.w, 'step.sh')
        with open(self.script, 'w') as f:
            f.write(scripts[0])
        self.stub('sudo', '#!/bin/sh\nexit 0\n')
        self.stub('lftp', '#!/bin/sh\nPATH="$REAL_PATH" exec "%s" "%s" "file://%s"\n'
                  % (sys.executable, os.path.join(HERE, 'fake_lftp.py'), self.srv))
        self.put('server.properties', self.PROPS)
        self.put('logs/latest.log', 'line one\nDone (11.068s)! For help, type "help"\n')

    def stub(self, name, body):
        p = os.path.join(self.bin, name)
        with open(p, 'w') as f:
            f.write(body)
        os.chmod(p, 0o755)

    def put(self, rel, data):
        p = os.path.join(self.srv, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w') as f:
            f.write(data)

    def read(self, rel):
        p = os.path.join(self.srv, rel)
        if not os.path.exists(p):
            return None
        with open(p) as f:
            return f.read()

    def step(self, action, path, content='', **extra):
        env = dict(os.environ, ACTION=action, FPATH=path, CONTENT=content, HOST='h', PORT='21', FUSER='u',
                   FPASS='secretpw', REAL_PATH=os.environ['PATH'], PATH=self.bin + os.pathsep + os.environ['PATH'],
                   FAKE_STATE=os.path.join(self.w, 'state.json'), **extra)
        p = subprocess.run(['bash', '-e', self.script], cwd=self.cwd, env=env, capture_output=True, text=True)
        for f in os.listdir(self.cwd):                             # each workflow run starts on a fresh runner
            os.remove(os.path.join(self.cwd, f))
        return p.returncode, p.stdout + p.stderr

    def test_get_is_refused_for_server_properties(self):
        for path in ('server.properties', 'SERVER.PROPERTIES', 'old/server.properties', 'server.properties.bak'):
            self.put(path, self.PROPS)
            rc, out = self.step('get', path)
            self.assertEqual(rc, 1, out)
            self.assertIn('get is refused', out)
            self.assertIn('Server settings (safe read)', out)
            self.assertNotIn(self.SECRET, out)
            self.assertNotIn('31337', out)

    def test_get_still_prints_other_files(self):
        rc, out = self.step('get', 'logs/latest.log')
        self.assertEqual(rc, 0, out)
        self.assertIn('Done (11.068s)!', out)

    def test_append_to_server_properties_sets_the_key_and_prints_nothing_of_the_file(self):
        rc, out = self.step('append', 'server.properties', 'max-tick-time=-1\\nfunction-permission-level=2')
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.read('server.properties'),
                         'motd=hi\nlevel-name=world4\nrcon.port=31337\nrcon.password=S3cretRconPw!\n'
                         'view-distance=10\nmax-tick-time=-1\nfunction-permission-level=2\n')
        self.assertIn('replaced: max-tick-time -> max-tick-time=-1', out)
        self.assertIn('read back: the server copy is what was sent', out)
        self.assertNotIn(self.SECRET, out)
        self.assertNotIn('31337', out)
        self.assertNotIn('world4', out)

    def test_append_never_takes_a_failed_read_for_an_empty_file(self):
        for path in ('server.properties', 'config/some.toml'):
            self.put(path, self.PROPS)
            rc, out = self.step('append', path, 'max-tick-time=-1', FAKE_GETERR=json.dumps([path]))
            self.assertEqual(rc, 1, out)
            self.assertIn('Nothing was changed', out)
            self.assertEqual(self.read(path), self.PROPS)          # not replaced by the one new line
            self.assertNotIn(self.SECRET, out)

    def test_append_creates_a_file_that_is_not_there(self):
        rc, out = self.step('append', 'eula.txt', 'eula=true')
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.read('eula.txt'), 'eula=true\n')
        self.assertIn('is not on the server yet', out)

    def test_append_to_another_file_still_shows_its_tail(self):
        self.put('config/voice.properties', 'port=24454\nother=1\n')
        rc, out = self.step('append', 'config/voice.properties', 'port=-1')
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.read('config/voice.properties'), 'other=1\nport=-1\n')
        self.assertIn('(after)', out)
        self.assertIn('other=1', out)

    def test_put_and_delete_are_unchanged(self):
        rc, out = self.step('put', 'eula.txt', 'eula=true')
        self.assertEqual((rc, self.read('eula.txt')), (0, 'eula=true\n'), out)
        rc, out = self.step('delete', 'eula.txt')
        self.assertEqual((rc, self.read('eula.txt')), (0, None), out)
        rc, out = self.step('get', '../etc/passwd')
        self.assertEqual(rc, 1, out)
        self.assertIn('refusing path', out)


if __name__ == '__main__':
    unittest.main(verbosity=1)
