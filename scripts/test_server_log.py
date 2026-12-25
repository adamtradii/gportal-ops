#!/usr/bin/env python3
"""Tests for scripts/server_log.py. The --fetch tests need lftp installed.   Run: python3 scripts/test_server_log.py"""
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'server_log.py')
sys.path.insert(0, HERE)
import server_log as L  # noqa: E402

# line shapes of the real log (2026-12-23); the addresses are documentation addresses
IP4, IP6, SHORT6 = '203.0.113.77', '2001:db8:0:0:0:0:0:1f', '2001:db8::1f'
START = '[23Dec2026 22:38:06.815] [main/INFO] [cpw.mods.modlauncher.Launcher/MODLAUNCHER]: ModLauncher running: args []'
FOUND = ('[23Dec2026 22:39:34.319] [main/INFO] [net.minecraft.server.MinecraftServer/]: Found new data pack '
         'file/airport_to_grassland.zip, loading it automatically')
TAG = ("[23Dec2026 22:40:43.716] [main/ERROR] [KubeJS/]: Couldn't load tag medieval_buildings:has_structure/tower as it is "
       'missing following references: ')
READ_TAG = ("[23Dec2026 22:40:43.720] [main/ERROR] [KubeJS/]: Couldn't read tag list terra:ab_old from "
            'terra:tags/block/ab_old.json in data pack file/airbase_terrain.zip')
NO_TAG = ('[23Dec2026 22:40:43.730] [main/WARN] [net.minecraft.core.MappedRegistry/]: Not all defined tags for registry '
          'ResourceKey[minecraft:root / minecraft:block] are present in data pack: terra:ab_old')
DONE = ('[23Dec2026 22:41:01.792] [Server thread/INFO] [net.minecraft.server.dedicated.DedicatedServer/]: Done (11.068s)! '
        'For help, type "help"')
JOIN = ('[23Dec2026 22:48:50.531] [Server thread/INFO] [net.minecraft.server.players.PlayerList/]: Steve01[/%s:51443] logged '
        'in with entity id 291 at (-1176.5, 70.8, 4856.5)')
SABLE = ('[23Dec2026 22:48:51.000] [Netty Epoll Server IO #0/INFO] [dev.ryanhcode.sable.Sable/]: UDP authentication complete '
         'with /%s:51443, UDP routing to /%s:51443')
UDP = '[23Dec2026 22:51:17.483] [Netty Epoll Server IO #%d/ERROR] [dev.ryanhcode.sable.Sable/]: Server UDP channel caught exception'
TYPED = ('[23Dec2026 23:11:56.164] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: [Steve01: Running function '
         'terra:start]')
SHOWN = TYPED.replace('Steve01', '<player>')            # the log of a run is public: no player names in it
LAG = ("[23Dec2026 23:12:53.996] [Server thread/WARN] [net.minecraft.server.MinecraftServer/]: Can't keep up! Is the server "
       'overloaded? Running 38769ms or 775 ticks behind')
SAID = '[23Dec2026 23:13:53.996] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: [Not Secure] [Server] [Airbase] Done.'
NEW_ERROR = '[23Dec2026 23:13:00.000] [Server thread/ERROR] [net.minecraft.server.MinecraftServer/]: Failed to execute function terra:ab_c%d'
REAL = '\n'.join([START, FOUND, TAG, READ_TAG, NO_TAG, DONE, JOIN % IP4, SABLE % (IP4, IP4), UDP % 0, UDP % 1, '\tat java.base/x.y(Z.java:1)', TYPED,
                  LAG, UDP % 2, NEW_ERROR % 3, NEW_ERROR % 4, SAID, ''])


class Mask(unittest.TestCase):
    def test_every_address_is_hidden(self):
        for a in (IP4, IP6, SHORT6, '::1', 'fe80:0:0:0:1:2:3:4%eth0'):
            for text in (JOIN % a, SABLE % (a, a), 'Steve01[/[%s]:51443] logged in' % a, a, '(%s)' % a, 'x=%s,' % a):
                out = L.mask(text)
                self.assertNotIn(a.split('%')[0], out, text)
                self.assertIn(L.HIDDEN, out, text)

    def test_the_rest_of_the_line_stays(self):
        self.assertEqual(L.mask(JOIN % IP4), JOIN % L.HIDDEN)
        for line in (START, FOUND, TAG, DONE, TYPED, LAG, SAID, 'at 22:41:01 -1159 72.9 4845.5', 'minecraft:stone', 'Foo::bar',
                     'create-1.21.1-6.0.10.jar', '[12:34:56] [12:34:57.123]', 'x::y::run'):
            self.assertEqual(L.mask(line), line)


class Report(unittest.TestCase):
    def test_it_holds_the_lines_of_the_run_book_in_order_and_no_address(self):
        out = L.report(REAL)
        text = '\n'.join(out)
        self.assertIn('log lines from 23Dec2026 22:38:06.815 to 23Dec2026 23:13:53.996 (server time)', out[0])
        self.assertEqual(out[1], 'it begins with a server start')
        want = [FOUND, TAG, READ_TAG, NO_TAG, DONE, SHOWN, LAG, NEW_ERROR % 3, NEW_ERROR % 4, SAID]
        at = out.index('--- %d line(s) of interest' % len(want))
        self.assertEqual(out[at + 1:at + 1 + len(want)], want)
        for a in (IP4, 'logged in', 'at java.base', 'Steve01'):
            self.assertNotIn(a, text)

    def test_errors_that_came_only_after_the_command(self):
        out = L.report(REAL)
        at = out.index('--- 1 kind(s) of ERROR only after the last "Running function" line')
        self.assertIn('2 x net.minecraft.server.MinecraftServer Failed to execute function terra:ab_c#', out[at + 1])
        self.assertNotIn('UDP channel', out[at + 1])               # it was there before the command as well
        self.assertIn('     3 x dev.ryanhcode.sable.Sable Server UDP channel caught exception', out)
        self.assertNotIn('only after', '\n'.join(L.report('\n'.join([START, UDP % 1]))))

    def test_a_log_that_begins_later_says_so(self):
        out = '\n'.join(L.report('\n'.join([UDP % 0, '\0' * 500 + DONE, LAG])))
        self.assertIn('NOTE: it does not begin with a server start', out)
        self.assertIn('500 zero bytes', out)
        self.assertIn(DONE, out)
        self.assertEqual(L.report('\n\n'), ['no log line found in 3 line(s)'])

    def test_an_address_in_an_error_is_hidden_too(self):
        bad = '[23Dec2026 23:13:00.000] [Netty/ERROR] [x.Y/]: Failed to execute function for /%s:1' % IP6
        out = '\n'.join(L.report('\n'.join([START, bad])))
        self.assertNotIn('db8', out)                               # not even with its digits replaced
        self.assertIn('Failed to execute function for /%s' % L.HIDDEN, out)

    def test_a_very_long_log_is_cut_in_the_middle(self):
        out = L.report('\n'.join([START, TYPED] + [LAG] * 1000 + [SAID]))
        self.assertLess(len(out), L.MOST + 20)
        self.assertIn(SHOWN, out)
        self.assertIn(SAID, out)
        self.assertIn('... 602 line(s) left out ...', out)


class Cli(unittest.TestCase):
    def setUp(self):
        self.w = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.w, True)
        self.srv, self.tmp = os.path.join(self.w, 'srv'), os.path.join(self.w, 'tmp')
        os.makedirs(os.path.join(self.srv, 'logs'))
        os.makedirs(self.tmp)
        with open(os.path.join(self.srv, 'logs', 'latest.log'), 'w') as f:
            f.write(REAL)
        with gzip.open(os.path.join(self.srv, 'logs', '2026-12-23-1.log.gz'), 'wt') as f:
            f.write(REAL.replace('Done.', 'Done yesterday.'))

    def run_tool(self, *args, stdin=None, **env):
        e = dict(os.environ, SLEEP='0', HOST='h', FPASS='secretpw', FUSER='u', RUNNER_TEMP=self.tmp,
                 LFTP_CMD=json.dumps([sys.executable, os.path.join(HERE, 'fake_lftp.py'), 'file://' + self.srv]),
                 FAKE_STATE=os.path.join(self.w, 'state.json'), FAKE_LOG=os.path.join(self.w, 'lftp.log'))
        e.update(env)
        p = subprocess.run([sys.executable, TOOL] + list(args), capture_output=True, env=e, cwd=self.w, input=stdin)
        out = (p.stdout + p.stderr).decode('utf-8')
        self.assertNotIn(IP4, out)
        self.assertNotIn('secretpw', out)
        self.assertEqual(os.listdir(self.tmp), [])                 # no copy stays on the runner
        return p.returncode, out

    def test_mask_is_a_filter(self):
        rc, out = self.run_tool('--mask', stdin=(JOIN % IP4 + '\nplain caf').encode() + b'\xe9\n')
        self.assertEqual((rc, out.splitlines()[0]), (0, JOIN % L.HIDDEN))
        self.assertIn('plain caf', out)

    def test_fetch_prints_the_report_and_names_the_older_logs(self):
        rc, out = self.run_tool('--fetch')
        self.assertEqual(rc, 0, out)
        self.assertIn(SAID, out)
        self.assertIn('--- logs on the server: 2026-12-23-1.log.gz (', out)
        with open(os.path.join(self.w, 'lftp.log')) as f:
            sent = [l.split()[0] for l in f if l.strip() and not l.startswith('---')]
        self.assertLessEqual(set(sent), {'set', 'get', 'cd', 'ls', 'bye'})        # read-only

    def test_fetch_reads_an_older_log(self):
        rc, out = self.run_tool('--fetch', LOGFILE='2026-12-23-1.log.gz')
        self.assertEqual(rc, 0, out)
        self.assertIn('Done yesterday.', out)

    def test_only_log_names_are_read(self):
        for name in ('../server.properties', 'latest.log/../../server.properties', 'debug.log', 'x.log.gz', 'latest.log"'):
            rc, out = self.run_tool('--fetch', LOGFILE=name)
            self.assertEqual(rc, 2, out)
        self.assertFalse(os.path.exists(os.path.join(self.w, 'lftp.log')))

    def test_a_log_that_cannot_be_read(self):
        rc, out = self.run_tool('--fetch', LOGFILE='2026-12-24-1.log.gz')
        self.assertEqual(rc, 1, out)
        self.assertIn('is not on the server', out)
        self.assertIn('latest.log (', out)                         # what is there instead
        rc, out = self.run_tool('--fetch', FAKE_GETERR=json.dumps(['logs/latest.log']))
        self.assertEqual(rc, 1, out)
        self.assertIn('could not be read (network)', out)



class Loops(unittest.TestCase):
    def test_places_and_reasons(self):
        a = '[24Dec2026 14:20:0%d.000] [Server thread/ERROR] [net.minecraft.world.level.redstone.CollectingNeighborUpdater/]: Too many chained neighbor updates. Skipping the rest. First skipped position: %s'
        text = '\n'.join([a % (1, '-10, 70, 5'), a % (2, '-10, 70, 5'), a % (3, '7, 8, -9'),
                          '[24Dec2026 14:21:00.000] [Server thread/ERROR] [x/]: Failed to handle packet P@1, suppressing error',
                          'java.lang.NullPointerException: no level', '\tat a.b.c(D.java:1)'])
        out = '\n'.join(L.report(text))
        self.assertIn('3 time(s) "Too many chained neighbor updates" at 2 place(s)', out)
        self.assertLess(out.index('2 x -10 70 5   24Dec2026 14:20:01 .. 24Dec2026 14:20:02'), out.index('1 x 7 8 -9'))
        self.assertIn('because of: java.lang.NullPointerException: no level', out)


class Phases(unittest.TestCase):
    def test_every_ground_pack_is_shown(self):
        a = '[24Dec2026 18:11:%02d.000] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: [Not Secure] [Server] [%s] Done. Self-check passed'
        names = ('Camp', 'Great Hall', 'Works', 'Garrison', 'Hilltop', 'Oil', 'Fuel', 'Factory', 'Power', 'Turbolift')
        out = '\n'.join(L.report('\n'.join([a % (i, n) for i, n in enumerate(names)] + [a % (59, 'Other mod')])))
        for n in names:
            self.assertIn('[%s] Done.' % n, out)
        self.assertNotIn('[Other mod] Done.', out)

    def test_who_typed_the_line_of_a_pack_is_hidden(self):
        """The first message of a pack is said by the player who typed the command; a log that begins at midnight may hold no other line with the name."""
        said = '[25Dec2026 18:11:30.000] [Server thread/INFO] [net.minecraft.server.MinecraftServer/]: %s[%s] [Turbolift] Started'
        for first in ('[Not Secure] ', ''):
            out = '\n'.join(L.report('\n'.join([said % (first, 'Steve01'), said % (first, 'Server'), DONE])))
            self.assertNotIn('Steve01', out)
            self.assertIn('[<player>] [Turbolift] Started', out)
            self.assertIn('[Server] [Turbolift] Started', out)
            self.assertIn('[Server thread/INFO]', out)


if __name__ == '__main__':
    unittest.main(verbosity=1)
