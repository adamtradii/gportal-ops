#!/usr/bin/env python3
"""Tests of the power station's pack (no server, no network, no copy of the world, about half a minute; needs numpy).   Run: python3 scripts/test_power_pack.py

  1. The generator writes exactly the pack that was tested on the lab farm: byte for byte, or, with another version of the compressor, text for text. Whoever changes the station on purpose puts the new numbers
     here, after the tests of docs/airbase/POWER.md ("How to change it").
  2. A part of the offline play: built, typed again, taken away, things of the owner in it, stopped, power cut, both lifts. Everything: python3 scripts/power/play_power.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, 'power'), os.path.join(HERE, 'groundpack')]
import frozen  # noqa: E402

FILE = '8bffd740892a97a1688cca76d007443ac910f9dfd4fb3eaf2bd5552c1ae93afa'             # power_pack.zip, frozen 2026-12-25, 13:20 UTC, "pack 8dbda4b3b5" in its messages
CONTENT = '7158888a8877d0955f713af3762e7846e1c52f084ee646e19037f9065dd9f9de'
BESIDE = {'power_cells.json': 'b61365b70983f222a1d0b7e1519cfe66b22f19741edb7fe9975e6b724b435714', 'levers.json': 'bc89d3cfea67f35b1069a92de9e738e70f5e348ba86146a7c46fde9ee074435d',
          'words.json': 'f8c2b4da40c0e30f9d1bffbfa831383aee4452ee69a170aebcffaf08cfbb22d7', 'oil_start.js': 'aaa908ca42ea0a8ace3e200469762df71f411bc98df2cac6a751c945ed0bd11f'}
STATION = 'caa12efdc49ecb3ae777e37427c409140d14618a9a3d56f4af4c97fc44d89a2e'          # the block list that station.py writes
NEXT_CONTENT = '7c4506ebbf7b9288282fbed4dfa8bbab367c4f7f145c21936793eacfa227aa78'          # the repaired version, POWER_NEXT=1, "pack 9ea02a165c", sha256 0675658412404407..., for a later stop: docs/airbase/POWER.md, "Known and still open", point 1
TMP = tempfile.TemporaryDirectory()


def run(*a, **env): return subprocess.run([sys.executable, '-B', os.path.join(HERE, 'power', a[0]), *a[1:]], capture_output=True, text=True, check=True, cwd=TMP.name, env={**os.environ, **env}).stdout


class Written(unittest.TestCase):
    def test_the_pack_is_the_tested_one(self):
        f = os.path.join(TMP.name, 'power_pack.zip'); out = run('power_pack.py', f); a, b = frozen.numbers(f)
        self.assertEqual(b, CONTENT, 'the pack is another one:\n' + out)
        if a != FILE: print('\nthe same texts, but another compressor: sha256 %s instead of %s' % (a, FILE))

    def test_the_repaired_version(self):
        """the same station; it sets the two cables again that factory:undo takes away while the station stands"""
        f = os.path.join(TMP.name, 'next.zip'); run('power_pack.py', f, POWER_NEXT='1'); self.assertEqual(frozen.content(f), NEXT_CONTENT)
        import play_power
        s = play_power.Server(f); play_power.player(s, -1275, 69, 4806); self.assertTrue(play_power.cables_again(s), 'the two cables are not set again')

    def test_the_files_beside_it(self):
        d = os.path.join(TMP.name, 'ready'); run('power_pack.py', '--ready', d)
        self.assertEqual({n: frozen.sha(frozen.read(os.path.join(d, n))) for n in BESIDE}, BESIDE)

    def test_the_block_list(self):
        f = os.path.join(TMP.name, 'power.json'); out = run('station.py', f); self.assertEqual(frozen.sha(frozen.read(f)), STATION); self.assertEqual(out.count('power net of'), 3, out)

    def test_no_copy_of_the_world(self):
        """oldland.json holds the places that the generator reads and no other: this repository is public"""
        code = '''import sys, json, os
sys.path[:0] = [%r, %r]
import oldland
asked, high, at, ground = set(), set(), oldland.Old.at, oldland.Old.ground
oldland.Old.at = lambda s, x, y, z: (asked.add((x, y, z)), at(s, x, y, z))[1]
oldland.Old.ground = lambda s, x, z: (high.add((x, z)), ground(s, x, z))[1]
import power_pack
power_pack.make(); print(json.dumps([len(asked ^ set(power_pack.L.cells)), len(high ^ set(power_pack.L.top)), len(asked)]))''' % (os.path.join(HERE, 'power'), os.path.join(HERE, 'groundpack'))
        out = json.loads(subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True, check=True).stdout); self.assertEqual(out[:2], [0, 0]); self.assertGreater(out[2], 20000)


class Played(unittest.TestCase):
    def play(self, *parts):
        import play_power
        f = os.path.join(TMP.name, 'played.zip')
        if not os.path.exists(f):
            with open(f, 'wb') as out: out.write(play_power.B.make()[0])
        self.assertEqual(play_power.main(f, parts, quiet=True), 0, 'see the lines BAD above')

    def test_build_again_and_back(self): self.play('build', 'typed')
    def test_things_and_people(self): self.play('before', 'inside')
    def test_stopped_and_power_cut(self): self.play('stop', 'powercut')
    def test_lifts(self): self.play('lifts')
    def test_beside_the_factory(self): self.play('factory')


def tearDownModule(): TMP.cleanup()


if __name__ == '__main__': unittest.main()
