#!/usr/bin/env python3
"""Tests of the power station's pack (no server, no network, no copy of the world, about half a minute; needs numpy).   Run: python3 scripts/test_power_pack.py

  1. The generator writes exactly the pack that was tested on the lab farm: byte for byte, or, with another version of the compressor, text for text. Whoever changes the station on purpose puts the new numbers
     here, after the tests of docs/airbase/POWER.md ("How to change it").
  2. A part of the offline play: built, typed again, taken away, things of the owner in it, stopped, power cut, both lifts, the factory that comes and goes beside it. Everything: python3 scripts/power/play_power.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, 'power'), os.path.join(HERE, 'groundpack')]
import frozen  # noqa: E402

FILE = '0675658412404407d650f69d862f27389df5df9fabe0ed7ce610ab64e0e38ba7'             # power_pack.zip, frozen 2026-12-25, 15:18 UTC, "pack 9ea02a165c" in its messages
CONTENT = '7c4506ebbf7b9288282fbed4dfa8bbab367c4f7f145c21936793eacfa227aa78'
BESIDE = {'power_cells.json': '6a576cf3c110ee4b411634e45fe58d7648ecc29abf27b827c19304e5b0084327', 'levers.json': 'bc89d3cfea67f35b1069a92de9e738e70f5e348ba86146a7c46fde9ee074435d',
          'words.json': '837ef968afd9c200baf4d1ea943331a54a1fe332426f649cfa7ed42e59b37ac2', 'oil_start.js': 'aaa908ca42ea0a8ace3e200469762df71f411bc98df2cac6a751c945ed0bd11f'}
STATION = 'caa12efdc49ecb3ae777e37427c409140d14618a9a3d56f4af4c97fc44d89a2e'          # the block list that station.py writes
TMP = tempfile.TemporaryDirectory()


def run(*a, **env): return subprocess.run([sys.executable, '-B', os.path.join(HERE, 'power', a[0]), *a[1:]], capture_output=True, text=True, check=True, cwd=TMP.name, env={**os.environ, **env}).stdout


class Written(unittest.TestCase):
    def test_the_pack_is_the_tested_one(self):
        f = os.path.join(TMP.name, 'power_pack.zip'); out = run('power_pack.py', f); a, b = frozen.numbers(f)
        self.assertEqual(b, CONTENT, 'the pack is another one:\n' + out)
        if a != FILE: print('\nthe same texts, but another compressor: sha256 %s instead of %s' % (a, FILE))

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
