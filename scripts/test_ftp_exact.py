#!/usr/bin/env python3
"""Tests for scripts/ftp_exact.py: the real lftp, over FTP, against the tiny server of scripts/mini_ftp.py.
Needs lftp installed.   Run: python3 scripts/test_ftp_exact.py"""
import os
import shutil
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.pop('LFTP_CMD', None)
import ftp_exact as X            # noqa: E402
from mini_ftp import MiniFTP     # noqa: E402

DIR = 'world4/datapacks'
A, B = DIR + '/a.zip', DIR + '/b.zip'


@unittest.skipUnless(shutil.which('lftp'), 'needs lftp')
class T(unittest.TestCase):
    def setUp(self):
        self.w = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.w, True)
        self.root = os.path.join(self.w, 'srv')
        os.makedirs(os.path.join(self.root, DIR))
        self.write(A, b'A' * 1000)
        self.local = os.path.join(self.w, 'here')
        for k in ('SESSION_S', 'BUDGET_S', 'STARTED'):
            self.addCleanup(setattr, X, k, getattr(X, k))
        X.STARTED = time.monotonic()
        self.addCleanup(setattr, X.F, 'SLEEP', X.F.SLEEP)
        X.F.SLEEP = 0
        self.addCleanup(setattr, X, 'say', X.say)
        X.say = lambda *a: None                                    # the helper's own log lines are not looked at here

    def write(self, rel, data):
        with open(os.path.join(self.root, rel), 'wb') as f:
            f.write(data)

    def server(self, rules=(), login='230 ok'):
        s = MiniFTP(self.root, rules, login)
        self.addCleanup(s.close)
        os.environ.update(HOST='127.0.0.1', PORT=str(s.port), FUSER='u', FPASS='secretpw')
        return s

    def test_a_file_that_is_there_is_read(self):
        s = self.server()
        for folder in (None, DIR):
            self.assertEqual(X.get(A, self.local, folder=folder)[0], 'ok')
            with open(self.local, 'rb') as f:
                self.assertEqual(f.read(), b'A' * 1000)
        self.assertNotIn('NLST', [c for c, _ in s.log])            # this server does not know it

    def test_absent_is_the_servers_own_answer_about_this_path(self):
        self.server()
        for folder in (None, DIR):
            st, out = X.get(B, self.local, folder=folder)
            self.assertEqual(st, 'absent', out)
            # word for word the shape of the real server's answer (workflow run 51539833280, 2026-12-24)
            self.assertIn('get: Access failed: 550 path does not exists (%s)' % B, out)
        self.assertFalse(os.path.exists(self.local))

    def test_no_other_answer_is_taken_for_absent(self):
        for rules, login in (([], '530 User not found'), ([], '530 account does not exist'),
                             ([('RETR', '.', '550 Permission denied')], '230 ok'),
                             ([('RETR', '.', '550 backend not found')], '230 ok'),
                             ([('RETR', '.', '530 User not found')], '230 ok'),
                             ([('RETR', '.', '553 path does not exists')], '230 ok'),
                             ([('RETR', '.', '451 path does not exists')], '230 ok')):
            self.server(rules, login)
            for folder in (None, DIR):
                st, out = X.get(A, self.local, tries=1, folder=folder)
                self.assertEqual(st, 'error', (rules, login, folder, out))

    def test_absent_needs_a_folder_that_still_opens(self):
        self.server([('RETR', '.', '550 path does not exists'), ('CWD', '.', '550 busy')])
        self.assertEqual(X.get(A, self.local, tries=1, folder=DIR)[0], 'error')
        self.server([('RETR', '.', '550 path does not exists')])
        self.assertEqual(X.get(A, self.local, tries=1, folder=DIR)[0], 'absent')

    def test_says_no_such_reads_the_path_and_every_line(self):
        yes = 'get: Access failed: 550 path does not exists (world4/x.zip)'
        self.assertTrue(X.says_no_such([yes], 'world4/x.zip'))
        self.assertFalse(X.says_no_such([yes], 'world4/y.zip'))
        self.assertFalse(X.says_no_such([yes, 'cd: Login failed: 530 Login incorrect'], 'world4/x.zip'))
        self.assertFalse(X.says_no_such([yes, 'cd: Fatal error: max-retries exceeded'], 'world4/x.zip'))
        self.assertFalse(X.says_no_such([], 'world4/x.zip'))
        self.assertFalse(X.says_no_such(['cat: world4/x.zip: No such file or directory'], 'world4/x.zip'))

    def test_put_and_remove_over_ftp(self):
        new = os.path.join(self.w, 'new.zip')
        with open(new, 'wb') as f:
            f.write(b'N' * 70000)
        s = self.server()
        self.assertTrue(X.put(new, B, os.path.join(self.w, 'back'), folder=DIR))
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, DIR))), ['a.zip', 'b.zip'])
        self.assertEqual(X.remove(B, os.path.join(self.w, 'gone'), folder=DIR), 'removed')
        self.assertEqual(os.listdir(os.path.join(self.root, DIR)), ['a.zip'])
        self.assertEqual([a for c, a in s.log if c == 'STOR'], [B])
        self.assertEqual({a for c, a in s.log if c == 'DELE'}, {B})
        self.assertFalse({c for c, _ in s.log} & {'REST', 'APPE', 'MKD', 'RMD', 'RNFR', 'NLST'})

    def test_a_delete_the_server_refuses_is_not_believed(self):
        self.server([('DELE', '.', '550 Permission denied')])
        self.assertEqual(X.remove(A, os.path.join(self.w, 'gone'), tries=2, folder=DIR), 'still-there')
        self.server([('DELE', '.', '550 Permission denied'), ('RETR', '.', '550 User not found')])
        self.assertEqual(X.remove(A, os.path.join(self.w, 'gone'), tries=2, folder=DIR), 'unknown')

    def test_a_server_that_hangs_ends_the_try_and_not_the_run(self):
        self.server([('RETR', '.', 'HANG')])
        X.SESSION_S, X.BUDGET_S = 2, 0                             # time is up after the first try
        t = time.monotonic()
        st, out = X.get(A, self.local, tries=3, folder=DIR)
        self.assertEqual(st, 'error')
        self.assertIn('timed out', ' '.join(out))
        self.assertLess(time.monotonic() - t, 5)
        self.assertFalse(X.put(self.root + '/' + A, B, os.path.join(self.w, 'back'), folder=DIR))
        self.assertEqual(X.remove(A, os.path.join(self.w, 'gone'), folder=DIR), 'unknown')
        self.assertLess(time.monotonic() - t, 15)

    def test_same_reads_the_disk_again(self):
        x, y = os.path.join(self.w, 'x'), os.path.join(self.w, 'y')
        for data, want in ((b'1234', False), (b'abcd', True)):     # same names, sizes and times, other bytes
            for p, d in ((x, b'abcd'), (y, data)):
                with open(p, 'wb') as f:
                    f.write(d)
                os.utime(p, (1000, 1000))
            self.assertEqual(X.same(x, y), want)

    def test_the_password_is_never_in_the_lines(self):
        self.server([], '530 secretpw is wrong')
        self.assertNotIn('secretpw', ' '.join(X.get(A, self.local, tries=1)[1]))


if __name__ == '__main__':
    unittest.main(verbosity=1)
