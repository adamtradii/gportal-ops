#!/usr/bin/env python3
"""Tests of the release test program (no server, no farm run, a few seconds; needs numpy).   Run: python3 scripts/test_release_round.py

It freezes a round out of this repository into a temporary folder. What the program does with a finished farm run (round.py judge) needs such a run: see docs/airbase/FACTORY.md, "How to change it"."""
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.TemporaryDirectory()
os.environ.update(LAB_FARM=os.path.join(TMP.name, 'farm'), RELEASE_WORK=os.path.join(TMP.name, 'work'))
sys.path[:0] = [os.path.join(HERE, 'release_round'), os.path.join(HERE, 'groundpack')]
import frozen  # noqa: E402
import test_factory_pack, test_power_pack, test_turbolift_pack  # noqa: E402,E401
R = importlib.import_module('round')
[m.TMP.cleanup() for m in (test_factory_pack, test_power_pack, test_turbolift_pack)]          # only their numbers are wanted


def run(*a, **env): return subprocess.run([sys.executable, '-B', os.path.join(HERE, 'release_round', 'round.py'), *a], capture_output=True, text=True, env={**os.environ, **env})


class Round(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = run('base', 'x1')
        with open(os.path.join(TMP.name, 'work', 'rounds', 'x1', 'round.json')) as f: cls.d = json.load(f)

    def test_the_frozen_files_are_the_tested_ones(self):
        self.assertEqual(self.out.returncode, 0, self.out.stderr[-800:]); up = os.path.join(TMP.name, 'work', 'rounds', 'x1', 'up')
        self.assertEqual({n: frozen.content(os.path.join(up, n + '_pack.zip')) for n in ('factory', 'power', 'turbolift')}, {'factory': test_factory_pack.CONTENT, 'power': test_power_pack.CONTENT, 'turbolift': test_turbolift_pack.CONTENT})
        self.assertEqual(self.d['files'], {n: frozen.sha(frozen.read(os.path.join(up, n))) for n in os.listdir(up)})

    def test_no_two_packs_want_the_same_place(self): self.assertIn('meant: factory and turbolift want different blocks at 24 places', self.out.stdout); self.assertIn('no other two lists want different blocks at one place', self.out.stdout)          # the Factory's cabin stands in the factory's wall

    def test_lines_rooms_levers(self):
        self.assertEqual([re.match(r'function (\w+):start', q)[1] for q in self.d['new']], ['power', 'factory', 'turbolift'], 'the turbolift comes last'); self.assertEqual(len(self.d['closed']), 14); self.assertIn('cabin_factory', self.d['closed']); self.assertEqual((sorted(self.d['open']), len(self.d['lamps'])), (['hall', 'hill', 'way'], 6)); self.assertGreater(len(self.d['levers']), 12)
        self.assertEqual(self.d['old'], R.OLD)

    def test_every_job_has_its_steps(self):
        for j in 'a k e u v p t ab kb eb ub u2 u2b k2 k3'.split(): m, s = R.steps('x1', j, '20'); self.assertTrue(20 < m < 120 and len(s) > 5 and all(isinstance(q, str) for q in s), j)

    def test_a_round_is_never_changed(self): p = run('base', 'x1'); self.assertNotEqual(p.returncode, 0); self.assertIn('take a new name', p.stderr)
    def test_nothing_is_written_into_the_repository(self): p = run('same', 'x1', RELEASE_WORK=os.path.join(HERE, 'x')); self.assertIn('inside the repository', p.stderr)


def tearDownModule(): TMP.cleanup()


if __name__ == '__main__': unittest.main()
