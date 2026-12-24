#!/usr/bin/env python3
"""Tests for scripts/props_keys.py. The fake server.properties below holds the things that must never be printed
(rcon.password, rcon.port, server-ip, query.port) and odd spacing. The --fetch tests need lftp installed.
Run: python3 scripts/test_props_keys.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'props_keys.py')
sys.path.insert(0, HERE)
import props_keys as P  # noqa: E402

SECRETS = ('S3cretRconPw!', '31337', '203.0.113.77', '41414', 'TopSecretMotd', 'seed-987654321')
FAKE = '''#Minecraft server properties
#Wed Dec 23 22:38:58 PST 2026
enable-jmx-monitoring=false
rcon.port=31337
level-seed=seed-987654321
gamemode=survival
enable-command-block=false
enable-query=false
level-name=world4
motd=TopSecretMotd
query.port=41414
   difficulty = easy
max-tick-time:60000
max-players=20
\tview-distance   10
server-ip=203.0.113.77
server-port=26305
enable-rcon=true
sync-chunk-writes\ttrue
op-permission-level=4
simulation-distance=8
rcon.password=S3cretRconPw!
function-permission-level=2\x20
level-type=minecraft\\:normal
spawn-protection=0
max-world-size=29999984
spawn-npcs=true
spawn-animals=true
spawn-monsters=false
'''
EXPECTED = ['max-tick-time: 60000',
            'function-permission-level: 2 (note: 1 white-space character(s) follow it in the file and the game does '
            'not remove them)',
            'op-permission-level: 4', 'view-distance: 10', 'simulation-distance: 8', 'spawn-protection: 0',
            'level-name: world4', 'difficulty: easy', 'enable-command-block: false', 'sync-chunk-writes: true',
            'max-world-size: 29999984', 'spawn-npcs: true', 'spawn-animals: true', 'spawn-monsters: false']


def lines_of(text, keys=None):
    return P.render(text.encode('utf-8'), keys)


def pairs(text):
    return [(k, v) for k, v, _ in P.entries(text)[0]]


class Filter(unittest.TestCase):
    def test_all_keys_in_a_fixed_order_and_nothing_else(self):
        self.assertEqual(lines_of(FAKE), EXPECTED)
        self.assertEqual([l.split(':')[0] for l in lines_of(FAKE)], list(P.ALLOWED))

    def test_the_allowlist_is_exactly_the_fourteen_keys(self):
        self.assertEqual(sorted(P.ALLOWED), sorted([
            'max-tick-time', 'function-permission-level', 'op-permission-level', 'view-distance',
            'simulation-distance', 'spawn-protection', 'level-name', 'difficulty', 'enable-command-block',
            'sync-chunk-writes', 'max-world-size', 'spawn-npcs', 'spawn-animals', 'spawn-monsters']))
        self.assertEqual(set(P.SHAPE), set(P.ALLOWED))
        for k in P.ALLOWED:
            self.assertNotRegex(k, r'(?i)rcon|password|secret|token|ip$|port')

    def test_no_secret_ever_leaves_the_filter(self):
        for keys in (None, ['level-name'], ['max-tick-time', 'difficulty']):
            out = '\n'.join(lines_of(FAKE, keys))
            for s in SECRETS:
                self.assertNotIn(s, out)
            for word in ('rcon', 'server-ip', 'query', 'motd', 'seed', 'server-port', '26305'):
                self.assertNotIn(word, out)

    def test_missing_key_prints_not_set(self):
        text = '\n'.join(l for l in FAKE.split('\n') if not l.startswith(('max-world-size', 'level-name')))
        got = lines_of(text)
        self.assertIn('max-world-size: not set', got)
        self.assertIn('level-name: not set', got)
        self.assertEqual(lines_of('', ['view-distance', 'difficulty']), ['view-distance: not set',
                                                                         'difficulty: not set'])
        self.assertEqual(lines_of('rcon.password=S3cretRconPw!\n'), ['%s: not set' % k for k in P.ALLOWED])

    def test_a_subset_can_be_asked_for(self):
        self.assertEqual(lines_of(FAKE, ['level-name', 'max-tick-time', 'level-name']),
                         ['level-name: world4', 'max-tick-time: 60000'])

    def test_keys_outside_the_allowlist_are_refused(self):
        for bad in ('rcon.password', 'rcon.port', 'server-ip', 'query.port', 'motd', 'level-seed', 'server-port',
                    'RCON.PASSWORD', 'Level-Name', 'level-name=', '*', '.', 'max-tick-time rcon.password'):
            with self.assertRaises(P.Refused):
                lines_of(FAKE, ['level-name', bad])
            with self.assertRaises(P.Refused):
                P.pick_keys([bad])

    def test_a_value_of_the_wrong_shape_is_never_shown(self):
        for line, key in (('difficulty=S3cretRconPw!', 'difficulty'),
                          ('max-tick-time=60000 rcon.password=S3cretRconPw!', 'max-tick-time'),
                          ('level-name=world4;rcon.password=S3cretRconPw!', 'level-name'),
                          ('level-name=world4\\\nrcon.password=S3cretRconPw!', 'level-name'),   # joined by the "\"
                          ('view-distance=203.0.113.77', 'view-distance'),
                          ('enable-command-block=S3cretRconPw!', 'enable-command-block'),
                          ('sync-chunk-writes=' + 'x' * 500, 'sync-chunk-writes'),
                          ('spawn-protection=1\\n2', 'spawn-protection')):
            got = lines_of(line + '\n', [key])
            self.assertEqual(len(got), 1)
            self.assertRegex(got[0], r'^%s: \(set, but not shown: it (is not|runs over) ' % key)
            self.assertNotRegex(got[0], r'\d')                     # not even its length
            for s in SECRETS + ('rcon', 'xxxx'):
                self.assertNotIn(s, got[0])

    def test_only_legal_values_are_shown(self):
        for key, good, bad in (('difficulty', ('peaceful', 'easy', 'normal', 'hard', '0', '3'), ('Easy1', '4', 'hunter2')),
                               ('enable-command-block', ('true', 'false', 'True'), ('yes', '1', 'hunter2')),
                               ('sync-chunk-writes', ('true', 'false'), ('hunter2', 'truetrue')),
                               ('level-name', ('world4', 'my.world-2'), ('my world', 'a/b', 'world4 hunter2')),
                               ('max-tick-time', ('-1', '60000'), ('6e4', '--1', '1234567890123'))):
            for v in good:
                self.assertEqual(lines_of('%s=%s\n' % (key, v), [key]), ['%s: %s' % (key, v)])
            for v in bad:
                self.assertIn('(set, but not shown: it is not ', lines_of('%s=%s\n' % (key, v), [key])[0], v)

    def test_a_damaged_file_does_not_leak_the_password(self):
        pw = 'Xq7Zk9Lm2Pw'
        for text in ('level-name=world4\\\nrcon.password %s\n' % pw,       # a back-slash joins the next line
                     'level-name=world4\\\nrcon.password=%s\n' % pw, 'level-name=world4\\\n   %s\n' % pw,
                     'difficulty=\\\n%s\n' % pw, 'difficulty=\\\r\n  %s\n' % pw, 'max-tick-time=\\\n12345\n',
                     'level-name\\\n=%s\nrcon.password=%s\n' % (pw, pw),
                     'level-name=%s\nrcon.password=%s\n' % (pw, pw),       # the same text twice: the last check
                     '#rcon.password=%s\nlevel-name=old-%s\n' % (pw, pw),
                     'rcon.password=Xq7Zk9\\\nLm2Pw\nlevel-name=%s\n' % pw):
            for out in (P.render(text.encode()), [P.level_name(text.encode())[1]]):
                for s in (pw, 'Xq7', '12345'):
                    self.assertNotIn(s, '\n'.join(out), text)
                self.assertNotRegex('\n'.join(out), r'character')

    def test_level_name(self):
        for text, want in (('level-name=world4\n', ('world4', 'level-name: world4')),
                           ('level-name=a\nlevel-name=b\n',
                            ('b', 'level-name: b (note: set 2 times in the file, the game uses the last one)')),
                           ('motd=x\n', ('world', 'level-name: not set (the game then loads "world")')),
                           ('level-name=my world\n',
                            ('my world', 'level-name: (set, but not shown: it is not a folder name without white space)')),
                           ('level-name=wor\\\nld4\n',
                            ('world4', 'level-name: (set, but not shown: it runs over more than one line of the file)'))):
            self.assertEqual(P.level_name(text.encode()), want)

    def test_last_of_several_equal_keys_wins(self):
        got = lines_of('view-distance=4\nview-distance=12\nrcon.password=S3cretRconPw!\nview-distance=7\n',
                       ['view-distance'])
        self.assertEqual(got, ['view-distance: 7 (note: set 3 times in the file, the game uses the last one)'])

    def test_comment_lines_do_not_count(self):
        got = lines_of('#max-tick-time=5\n!view-distance=3\n  # difficulty=hard\nmax-tick-time=-1\n',
                       ['max-tick-time', 'view-distance', 'difficulty'])
        self.assertEqual(got, ['max-tick-time: -1', 'view-distance: not set', 'difficulty: not set'])

    def test_empty_value(self):
        self.assertEqual(lines_of('level-name=\nmax-tick-time\n', ['level-name', 'max-tick-time']),
                         ['level-name: (set, but empty)', 'max-tick-time: (set, but empty)'])

    def test_windows_line_ends_old_mac_line_ends_and_no_final_newline(self):
        for nl in ('\r\n', '\r', '\n'):
            text = nl.join(['rcon.password=S3cretRconPw!', 'difficulty=hard', 'max-tick-time=120000'])
            self.assertEqual(lines_of(text, ['difficulty', 'max-tick-time']),
                             ['difficulty: hard', 'max-tick-time: 120000'])

    def test_bytes_that_are_not_utf8_fall_back_to_latin1(self):
        data = b'motd=caf\xe9 TopSecretMotd\nlevel-name=world4\n'
        self.assertEqual(P.render(data, ['level-name']), ['level-name: world4'])

    def test_broken_unicode_escape_is_counted_not_shown(self):
        got = lines_of('motd=\\uZZZZ TopSecretMotd\nlevel-name=world4\n', ['level-name'])
        self.assertEqual(got, ['level-name: world4',
                               'note: 1 line(s) of the file hold a broken \\u escape and were skipped'])

    # ---- the parser against the examples of the java.util.Properties.load documentation
    def test_java_properties_format(self):
        cases = {
            'Truth = Beauty': ('Truth', 'Beauty'), ' Truth:Beauty': ('Truth', 'Beauty'),
            'Truth                    :Beauty': ('Truth', 'Beauty'),
            'cheeses': ('cheeses', ''),
            'a b': ('a', 'b'), 'a\tb': ('a', 'b'), 'a==b': ('a', '=b'), 'a = = b': ('a', '= b'), 'a:=b': ('a', '=b'),
            'a\\=b=c': ('a=b', 'c'), 'a\\ b=c': ('a b', 'c'), 'a\\:b c': ('a:b', 'c'),
            'a=b  ': ('a', 'b  '), 'a=b\\\\': ('a', 'b\\'), 'a=\\u0041\\tz': ('a', 'A\tz'), 'a=\\q': ('a', 'q'),
            '\\#a=b': ('#a', 'b'),
        }
        for line, want in cases.items():
            self.assertEqual(pairs(line + '\n'), [want], line)
        text = ('fruits                           apple, banana, pear, \\\n'
                '                                  cantaloupe, watermelon, \\\n'
                '                                  kiwi, mango\n')
        self.assertEqual(pairs(text), [('fruits', 'apple, banana, pear, cantaloupe, watermelon, kiwi, mango')])
        self.assertEqual(pairs('a=1\\\n\nb=2\n'), [('a', '1'), ('b', '2')])       # a blank line ends the value
        self.assertEqual(pairs('a=1\\\n   #not a comment\n'), [('a', '1#not a comment')])
        self.assertEqual(pairs('\\\n#comment\nb=2\n'), [('b', '2')])
        self.assertEqual(pairs('a=1\\'), [('a', '1')])                            # a "\" at the very end


class Cli(unittest.TestCase):
    def setUp(self):
        self.w = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.w, True)
        self.file = os.path.join(self.w, 'server.properties')
        with open(self.file, 'w', newline='') as f:
            f.write(FAKE)

    def run_tool(self, *args, **env):
        e = dict(os.environ, **env)
        p = subprocess.run([sys.executable, TOOL] + list(args), capture_output=True, text=True, env=e, cwd=self.w)
        return p.returncode, p.stdout, p.stderr

    def clean(self, *texts):
        for t in texts:
            for s in SECRETS:
                self.assertNotIn(s, t)

    def test_prints_exactly_the_key_lines(self):
        rc, out, err = self.run_tool(self.file)
        self.assertEqual((rc, out.splitlines(), err), (0, EXPECTED, ''))

    def test_refuses_a_forbidden_key_before_it_opens_anything(self):
        for bad in ('rcon.password', 'server-ip', 'query.port', 'rcon.port', 'motd'):
            for path in (self.file, os.path.join(self.w, 'no such file')):       # refused even before the open
                rc, out, err = self.run_tool(path, 'level-name', bad)
                self.assertEqual(rc, 2, out + err)
                self.assertIn('is not an allowed key', out)
                self.assertNotIn('world4', out + err)                             # not even the allowed key is printed
                self.clean(out, err)

    def test_unreadable_file_names_the_problem_only(self):
        rc, out, err = self.run_tool(os.path.join(self.w, 'no such file'))
        self.assertEqual(rc, 1, out + err)
        self.assertIn('cannot read the file', out)

    def test_no_arguments_prints_usage(self):
        rc, out, err = self.run_tool()
        self.assertEqual(rc, 2)
        self.assertIn('usage', out)

    # ---- --fetch: what the workflow runs (real lftp against a throw-away folder)
    def fetch(self, *keys, **env):
        srv = os.path.join(self.w, 'srv')
        os.makedirs(srv, exist_ok=True)
        tmp = os.path.join(self.w, 'runner-temp')
        os.makedirs(tmp, exist_ok=True)
        log = os.path.join(self.w, 'lftp.log')
        e = dict(SLEEP='0', HOST='h', FPASS='secretpw', FUSER='u', RUNNER_TEMP=tmp, FAKE_LOG=log,
                 FAKE_STATE=os.path.join(self.w, 'state.json'),
                 LFTP_CMD=json.dumps([sys.executable, os.path.join(HERE, 'fake_lftp.py'), 'file://' + srv]))
        e.update(env)
        rc, out, err = self.run_tool('--fetch', *keys, **e)
        sent = []
        if os.path.exists(log):
            with open(log) as f:
                sent = [l.strip() for l in f if l.strip() and not l.startswith(('set ', '--- end', 'bye'))]
        return rc, out, err, sent, os.listdir(tmp)

    def put_on_server(self):
        os.makedirs(os.path.join(self.w, 'srv'), exist_ok=True)
        shutil.copyfile(self.file, os.path.join(self.w, 'srv', 'server.properties'))

    def test_fetch_prints_the_keys_and_deletes_the_copy(self):
        self.put_on_server()
        rc, out, err, sent, left = self.fetch()
        self.assertEqual(rc, 0, out + err)
        lines = out.splitlines()
        self.assertEqual(lines[1:-1], EXPECTED)
        self.assertIn('Nothing else of that file is printed', lines[0])
        self.assertIn('deleted from the runner', lines[-1])
        self.assertEqual(left, [])                                 # no copy stays on the runner
        self.assertEqual(len(sent), 1)
        self.assertTrue(sent[0].startswith('get "server.properties" -o '), sent)
        self.clean(out, err)
        self.assertNotIn('secretpw', out + err)
        with open(os.path.join(self.w, 'srv', 'server.properties')) as f:
            self.assertEqual(f.read(), FAKE)                       # read-only

    def test_fetch_takes_keys_from_the_command_line_or_from_KEYS(self):
        self.put_on_server()
        rc, out, err, _, _ = self.fetch('level-name', 'max-tick-time')
        self.assertEqual(out.splitlines()[1:-1], ['level-name: world4', 'max-tick-time: 60000'])
        rc, out, err, _, _ = self.fetch(KEYS='difficulty, view-distance')
        self.assertEqual(out.splitlines()[1:-1], ['difficulty: easy', 'view-distance: 10'])

    def test_fetch_refuses_a_forbidden_key_without_any_ftp_command(self):
        self.put_on_server()
        for kw in (dict(keys=('rcon.password',)), dict(env=dict(KEYS='level-name rcon.password'))):
            rc, out, err, sent, left = self.fetch(*kw.get('keys', ()), **kw.get('env', {}))
            self.assertEqual(rc, 2, out + err)
            self.assertEqual(sent, [])
            self.assertEqual(left, [])
            self.assertNotIn('world4', out + err)
            self.clean(out, err)

    def test_fetch_network_error_prints_nothing_of_the_file(self):
        self.put_on_server()
        rc, out, err, sent, left = self.fetch(FAKE_GETERR=json.dumps(['server.properties']))
        self.assertEqual(rc, 1, out + err)
        self.assertIn('could not be read (network)', out)
        self.assertNotIn('not set', out)                           # an unreadable file is not an empty file
        self.assertEqual(left, [])
        self.clean(out, err)

    def test_fetch_of_a_missing_file_is_an_error_not_fourteen_times_not_set(self):
        rc, out, err, sent, left = self.fetch()
        self.assertEqual(rc, 1, out + err)
        self.assertIn('is not on the server', out)
        self.assertNotIn('not set', out)
        self.assertEqual(left, [])


if __name__ == '__main__':
    unittest.main(verbosity=1)
