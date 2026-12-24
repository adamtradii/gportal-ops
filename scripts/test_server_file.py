#!/usr/bin/env python3
"""Tests for scripts/server_file.py (the "Server file toolbox"): the real lftp against a throw-away folder, FTP failures
injected by scripts/fake_lftp.py. Needs lftp installed.   Run: python3 scripts/test_server_file.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'server_file.py')
sys.path.insert(0, HERE)
import server_file as S  # noqa: E402

PW = 'S3cretRconPw!'
PROPS = (b'#Minecraft server properties\nmotd=\xa7a caf\xe9\nlevel-name=world4\nmax-tick-time=60000\nrcon.port=31337\n'
         b'rcon.password=S3cretRconPw!\nview-distance=10\n')      # the motd is ISO-8859-1, which the game accepts
SPELLINGS = ('server.properties', 'SERVER.PROPERTIES', './server.properties', 'old/server.properties', 'server.properties.bak',
             'server.properties/', 'server.properties/.', 'server.p"r"operties', 'server.prop\\erties', 'server.propertie?',
             'server.propertie[s]', 'server.*', 'server.properties\nx', '../x/server.properties', '/server.properties')


class Rules(unittest.TestCase):
    def test_server_properties_can_only_be_appended_to(self):
        for path in SPELLINGS:
            for action in ('get', 'put', 'delete'):
                self.assertIsNotNone(S.refusal(action, path, 'a=b'), (action, path))
        self.assertIn('Server settings (safe read)', S.refusal('get', 'server.properties', ''))
        self.assertIsNone(S.refusal('append', 'server.properties', 'max-tick-time=-1'))

    def test_paths_that_are_not_one_plain_file(self):
        for path in ('', '/etc/passwd', '../etc/passwd', 'a/../b', 'config/', 'config/.', 'a"b', 'a\\b', 'a\nb', 'a\x00b', 'mods/*.jar'):
            for action in S.ACTIONS:
                self.assertIn('the path must be', S.refusal(action, path, 'x'), path)
        for path in ('logs/latest.log', 'mods/[1.21.1] SecurityCraft v1.10.2.jar', 'config/a b+c(1).toml', 'eula.txt', '.keep-files'):
            self.assertIsNone(S.refusal('get', path, ''))

    def test_a_typed_password_is_refused_and_called_published(self):
        for content in ('rcon.password=abc', 'view-distance=8\\nrcon.password=abc', 'RCON.PASSWORD : abc', 'bot_token = "abc"',
                        '"clientSecret": "abc"', 'webhook_url=https://x', 'api-key=1'):
            for action, path in (('append', 'server.properties'), ('append', 'config/x.toml'), ('put', 'config/x.toml')):
                self.assertIn('treat that value as published', S.refusal(action, path, content), content)
        for content in ('enable-rcon=true', 'tokenLimit=5', 'rcon.password=', 'token = ""', 'max-tick-time=-1'):
            self.assertIsNone(S.refusal('append', 'config/x.toml', content), content)

    def test_a_re_run_never_writes(self):
        for action in ('append', 'put', 'delete'):
            self.assertIn('start a new run', S.refusal(action, 'eula.txt', 'eula=true', '2'))
            self.assertIsNone(S.refusal(action, 'eula.txt', 'eula=true', '1'))
        self.assertIsNone(S.refusal('get', 'eula.txt', '', '2'))
        self.assertIn('the action must be', S.refusal('GET', 'eula.txt', ''))

    def test_set_lines_touches_nothing_else(self):
        new, said = S.set_lines(PROPS, 'max-tick-time=-1\\nfunction-permission-level=2')
        old = PROPS.split(b'\n')[:-1]
        old.remove(b'max-tick-time=60000')
        self.assertEqual(new.split(b'\n')[:-1], old + [b'max-tick-time=-1', b'function-permission-level=2'])
        self.assertEqual(said, ['replaced: max-tick-time -> max-tick-time=-1', 'appended: function-permission-level=2'])
        self.assertIn(b'motd=\xa7a caf\xe9\n', new)

    def test_set_lines_cases(self):
        for data, content, want in ((b'', 'a=1', b'a=1\n'), (b'a=1', 'a=1', b'a=1\n'), (b'a=0', 'a=1', b'a=1\n'),
                                    (b'a=1\na=2\nb=3\n', 'a=1', b'b=3\na=1\n'),            # the last of two equal keys would win
                                    (b'a.b=1\naxb=2\n', 'a.b=3', b'axb=2\na.b=3\n'),        # the key is no pattern
                                    (b'x\n\ny\n', 'z', b'x\n\ny\nz\n'), (b'x\n', 'x', b'x\n'), (b'x\n', '\\n\\n', b'x\n'),
                                    (b'k=1\r\nm=2\r\n', 'k=3', b'm=2\r\nk=3\n'), (b'x\n', 'p=C:\\\\t', b'x\np=C:\\t\n')):
            self.assertEqual(S.set_lines(data, content)[0], want, (data, content))

    def test_hide(self):
        out = S.hide('a=1\nbotToken = "abc"\n  password: abc\n{"x": 1, "secret": "abc"}\nuser=/203.0.113.7:1\ntokenLimit=5\n')
        self.assertNotIn('abc', out)
        self.assertNotIn('203.0.113.7', out)
        self.assertIn('a=1\n', out)
        self.assertIn('tokenLimit=5', out)


@unittest.skipUnless(shutil.which('lftp'), 'needs lftp')
class Tool(unittest.TestCase):
    def setUp(self):
        self.w = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.w, True)
        self.srv, self.tmp, self.log = (os.path.join(self.w, n) for n in ('srv', 'tmp', 'lftp.log'))
        os.makedirs(self.srv)
        os.makedirs(self.tmp)
        self.put('server.properties', PROPS)
        self.put('logs/latest.log', b'Steve01[/203.0.113.77:5] logged in\nDone (11.068s)! For help, type "help"\n')

    def put(self, rel, data):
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

    def step(self, action, path, content='', *args, **extra):
        env = dict(os.environ, ACTION=action, FPATH=path, CONTENT=content, HOST='h', FUSER='u', FPASS='secretpw', SLEEP='0',
                   LFTP_CMD=json.dumps([sys.executable, os.path.join(HERE, 'fake_lftp.py'), 'file://' + self.srv]),
                   FAKE_STATE=os.path.join(self.w, 'state.json'), FAKE_LOG=self.log, RUNNER_TEMP=self.tmp, **extra)
        p = subprocess.run([sys.executable, TOOL] + list(args), cwd=self.w, env=env, capture_output=True, text=True)
        out = p.stdout + p.stderr
        for secret in (PW, '31337', '203.0.113.77', 'secretpw'):   # in every run of every test
            self.assertNotIn(secret, out)
        self.assertEqual(os.listdir(self.tmp), [])
        return p.returncode, out

    def test_get_prints_the_file_without_addresses(self):
        rc, out = self.step('get', 'logs/latest.log')
        self.assertEqual(rc, 0, out)
        self.assertIn('Steve01[/<address>:5] logged in', out)
        self.assertIn('Done (11.068s)!', out)

    def test_server_properties_is_never_printed_and_never_reached_by_other_spellings(self):
        for path in SPELLINGS:
            for action in ('get', 'put', 'delete'):
                rc, out = self.step(action, path, 'x=1')
                self.assertEqual(rc, 1, out)
                self.assertIn('REFUSED', out)
        self.assertFalse(os.path.exists(self.log), 'an lftp session was started for a refused request')
        self.assertEqual(self.read('server.properties'), PROPS)

    def test_append_to_server_properties(self):
        rc, out = self.step('append', 'server.properties', 'max-tick-time=-1')
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.read('server.properties'), PROPS.replace(b'max-tick-time=60000\n', b'') + b'max-tick-time=-1\n')
        self.assertIn('replaced: max-tick-time -> max-tick-time=-1', out)
        self.assertIn('read back: the server copy is what was sent', out)
        for word in ('motd', 'world4', 'view-distance'):
            self.assertNotIn(word, out)
        rc, out = self.step('append', 'server.properties', 'max-tick-time=-1')        # a second time: nothing to send
        self.assertIn('is as asked already', out)

    def test_append_never_takes_a_failed_read_for_an_empty_file(self):
        for path in ('server.properties', 'config/some.toml'):
            self.put(path, PROPS)
            for extra in (dict(FAKE_GETERR=json.dumps([path])), dict(FAKE_LOGIN_FROM='1'),
                          dict(FAKE_SAY=json.dumps({path: 'Access failed: 550 backend not found (%s)' % path}))):
                rc, out = self.step('append', path, 'max-tick-time=-1', **extra)
                self.assertEqual(rc, 1, out)
                self.assertIn('Nothing was changed', out)
                self.assertEqual(self.read(path), PROPS)           # not replaced by the one new line

    def test_a_missing_server_properties_is_not_made_up(self):
        os.remove(os.path.join(self.srv, 'server.properties'))
        rc, out = self.step('append', 'server.properties', 'max-tick-time=-1')
        self.assertEqual(rc, 1, out)
        self.assertIsNone(self.read('server.properties'))

    def test_a_write_that_does_not_arrive_is_undone_and_said(self):
        rc, out = self.step('append', 'server.properties', 'max-tick-time=-1', FAKE_CORRUPT=json.dumps({'server.properties': 3}))
        self.assertEqual(rc, 1, out)
        self.assertIn('The earlier file is back in place', out)
        self.assertEqual(self.read('server.properties'), PROPS)
        rc, out = self.step('append', 'server.properties', 'max-tick-time=-1', FAKE_FAIL=json.dumps({'server.properties': 99}))
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.read('server.properties'), PROPS)    # refused by the server: nothing changed

    def test_append_and_put_for_other_files(self):
        rc, out = self.step('append', 'eula.txt', 'eula=true')
        self.assertEqual((rc, self.read('eula.txt')), (0, b'eula=true\n'), out)
        self.assertIn('is not on the server yet', out)
        self.put('config/voice.properties', b'port=24454\nother=1\n')
        rc, out = self.step('append', 'config/voice.properties', 'port=-1')
        self.assertEqual((rc, self.read('config/voice.properties')), (0, b'other=1\nport=-1\n'), out)
        self.assertIn('other=1', out)
        rc, out = self.step('put', 'config/new.txt', 'line one\\nline two')
        self.assertEqual((rc, self.read('config/new.txt')), (0 if os.path.isdir(os.path.join(self.srv, 'config')) else 1,
                                                             b'line one\nline two\n'), out)

    def test_delete_is_proven(self):
        self.put('mods/[1.21.1] a b.jar', b'x')
        rc, out = self.step('delete', 'mods/[1.21.1] a b.jar')
        self.assertEqual((rc, self.read('mods/[1.21.1] a b.jar')), (0, None), out)
        rc, out = self.step('delete', 'mods/no such.jar')
        self.assertEqual(rc, 1, out)
        self.assertIn('is not on the server: nothing was deleted', out)
        self.put('eula.txt', b'x')
        rc, out = self.step('delete', 'eula.txt', FAKE_NORM=json.dumps(['eula.txt']))
        self.assertEqual(rc, 1, out)
        self.assertIn('the delete is not confirmed', out)

    def test_check_needs_no_server(self):
        rc, out = self.step('append', 'server.properties', 'max-tick-time=-1', '--check')
        self.assertEqual((rc, 'request OK' in out), (0, True), out)
        rc, out = self.step('append', 'server.properties', 'rcon.password=abc', '--check')
        self.assertEqual(rc, 1, out)
        self.assertFalse(os.path.exists(self.log))


if __name__ == '__main__':
    unittest.main(verbosity=1)
