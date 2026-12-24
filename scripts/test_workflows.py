#!/usr/bin/env python3
"""Tests for the workflow files of the small server tools: they stay thin and cannot drift from the Python they call, no
two runs that write to the server overlap, the scripts end before their jobs do, and nothing is printed that a public job
log must not hold. What the scripts do is tested in their own test files.
Run: python3 scripts/test_workflows.py"""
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
        for name in sorted(os.listdir(WF)):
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
                 for n in ('grassland-datapack.yml', 'server-settings.yml', 'server-file.yml', 'server-log.yml')}
        self.assertGreaterEqual(limit['grassland-datapack.yml'], X.BUDGET_S + 10 * X.SESSION_S + 600)
        self.assertGreaterEqual(limit['server-file.yml'], X.BUDGET_S + 240 + 4 * X.SESSION_S + 600)
        self.assertGreaterEqual(limit['server-settings.yml'], 3 * (X.SESSION_S + 10) + 120)      # one file, three tries
        self.assertGreaterEqual(limit['server-log.yml'], 2 * (240 + 10) + X.SESSION_S + 120)     # one file, two tries

    def test_no_two_runs_that_write_to_the_server_overlap(self):
        """One concurrency group for every workflow with the FTP secrets, except the two that only read a log."""
        for name in sorted(os.listdir(WF)):
            t = text_of(name)
            if 'secrets.GPORTAL_FTP' in t and name not in ('fetch-logs.yml', 'server-log.yml'):
                self.assertRegex(t, r'(?m)^concurrency:\n  group: tfg-update\b.*\n  cancel-in-progress: false\b', name)

    def test_the_file_and_log_tools_are_thin_and_ordered(self):
        t = text_of('server-file.yml')
        self.assertEqual([r.strip() for r in run_scripts(t)], ['python3 scripts/server_file.py --check',
                                                              'sudo apt-get update -qq && sudo apt-get install -y -qq lftp',
                                                              'python3 scripts/server_file.py'])
        self.assertLess(t.index('server_file.py --check'), t.index('secrets.'))
        self.assertEqual([r.strip() for r in run_scripts(text_of('server-log.yml'))],
                         ['sudo apt-get update -qq && sudo apt-get install -y -qq lftp',
                          'python3 scripts/server_log.py --fetch'])
        for name in ('server-file.yml', 'server-log.yml', 'fetch-logs.yml'):
            self.assertRegex(text_of(name), r'(?m)^permissions:\n  contents: read$', name)
            self.assertNotIn('upload-artifact', text_of(name))

    def test_inputs_and_secrets_reach_scripts_only_through_env(self):
        for name in ('grassland-datapack.yml', 'server-settings.yml', 'server-file.yml', 'server-log.yml'):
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
        self.assertEqual(len(P.ALLOWED), 14)


class PublicLog(unittest.TestCase):
    """This repository is public: every signed-in GitHub account can read its job logs."""
    ADDRESS = '203.0.113.77'

    def test_fetch_logs_hides_addresses(self):
        w = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, w, True)
        os.makedirs(os.path.join(w, 'crash'))
        for name in ('latest.log', 'crash/crash-1-server.txt'):
            with open(os.path.join(w, name), 'w') as f:
                f.write('Steve01[/%s:51443] logged in\nlast line of %s\n' % (self.ADDRESS, name))
        runs = [r for r in run_scripts(text_of('fetch-logs.yml')) if '=====' in r]
        self.assertEqual(len(runs), 2)
        for r, name in zip(runs, ('latest.log', 'crash/crash-1-server.txt')):
            for folder, there in ((w, True), (os.path.join(w, 'nothing here'), False)):
                p = subprocess.run(['bash', '-e', '-c', r.replace('/tmp/srv', folder)], cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertNotIn(self.ADDRESS, p.stdout)
                self.assertIn('last line of ' + name if there else 'found', p.stdout)
        for name in sorted(os.listdir(WF)):                        # nobody prints a downloaded server file as it is
            for r in run_scripts(text_of(name)):
                self.assertNotRegex(r, r'(?m)^\s*(cat|tail|head)\b[^|]*(latest\.log|local\.file|crash|"\$new")[^|]*$', name)

    def test_nothing_calls_this_repository_private(self):
        files = [os.path.join(WF, n) for n in os.listdir(WF)] + [os.path.join(ROOT, n) for n in ('README.md', 'CLAUDE.md')]
        for path in files:
            with open(path) as f:
                self.assertNotRegex(f.read(), r'(?i)repo(sitory)? is private|\(private\) repo|THIS private repo', path)

    def test_the_toolbox_says_that_the_typed_text_is_public(self):
        t = text_of('server-file.yml')
        self.assertRegex(t, r'(?m)^        description: .*Everybody can read this in the job log: never type a password')


if __name__ == '__main__':
    unittest.main(verbosity=1)
