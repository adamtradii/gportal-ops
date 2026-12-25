#!/usr/bin/env python3
"""Tests of the underground factory's pack (no server, no network, no copy of the world, about a minute; needs numpy).   Run: python3 scripts/test_factory_pack.py

  1. The generator writes exactly the pack that was tested on the lab farm: byte for byte, or, with another version of the compressor, text for text. Whoever changes the factory on purpose puts the new numbers
     here, after the tests of docs/airbase/FACTORY.md ("How to change it").
  2. A part of the offline play: built, typed again, taken away, things of the owner in it, stopped, power cut, the lift, and a factory of the first version that the new pack brings up to date.
     Everything: python3 scripts/factory/play_factory.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, 'factory'), os.path.join(HERE, 'groundpack')]
import frozen  # noqa: E402

FILE = '47d78d66510a4e513a3cb58462a24517fccb9dd25bb4d46d8583a774c8e6455e'             # factory_pack.zip, frozen 2026-12-25, 13:38 UTC, "pack 13df5ef34f" in its messages
CONTENT = 'd7c5c6d4c2bcd4079d3b7377502dd4fd95b64465f9834f1c8e48878af3a5ea1d'
BESIDE = {'factory_cells.json': 'bd3b423121388a14ee4b55d5ccd813b14de0c6ec2bf885623d4139cb1a1fe51d', 'levers.json': '0ea96c4c6d15d908cb4f25718a1811b7bbbea21ce90d23f2f2175de920699226',
          'words.json': 'f8170098697dbf57233f561283a7b62f16c4df905b03c819d824d8d85c5e6e18', 'oil_start.js': 'aaa908ca42ea0a8ace3e200469762df71f411bc98df2cac6a751c945ed0bd11f'}
LISTS = {'factory': '9326165cbaba8898c015fa82bbd14d8c6855b265cfe7c2c9f6f7f963453a307a', 'link': '176bbf5fca31524ec629a7f770fc89403aed6bcbf1543552bc9bca0b6cd02637',
         'lift': '52a4561b57574f095b2b8eef6882c882ba9a807329ff4a02523d97a396b9c711', 'towers': 'ce7053244bdd07f1464c2f41ac57e5a2a592836dc7174fa0d7c09908ad41a721'}           # the block lists that the pack is made of
TMP = tempfile.TemporaryDirectory()


def run(*a): return subprocess.run([sys.executable, '-B', os.path.join(HERE, 'factory', a[0]), *a[1:]], capture_output=True, text=True, check=True, cwd=TMP.name).stdout


class Written(unittest.TestCase):
    def test_the_pack_is_the_tested_one(self):
        f = os.path.join(TMP.name, 'factory_pack.zip'); out = run('factory_pack.py', f); a, b = frozen.numbers(f)
        self.assertEqual(b, CONTENT, 'the pack is another one:\n' + out)
        if a != FILE: print('\nthe same texts, but another compressor: sha256 %s instead of %s' % (a, FILE))

    def test_the_files_beside_it(self):
        d = os.path.join(TMP.name, 'ready'); run('factory_pack.py', '--ready', d)
        self.assertEqual({n: frozen.sha(frozen.read(os.path.join(d, n))) for n in BESIDE}, BESIDE)

    def test_the_block_lists(self):
        import factory_pack
        self.assertEqual({n: frozen.sha(b) for n, b in factory_pack.BYTES.items()}, LISTS)

    def test_the_first_version_differs_only_in_looks(self):
        """nine blocks and the letters of 55 signs: that is all that the lines for an older factory have to change"""
        import factory_pack as B
        self.assertEqual((len(B.WAS), len(B.RENEW), len(B.BETTER)), (9, 55, 66))

    def test_no_copy_of_the_world(self):
        """oldland.json holds the places that the generator reads and no other: this repository is public"""
        code = '''import sys, json, os
sys.path[:0] = [%r, %r]
import oldland
asked, high, at, has, ground = set(), set(), oldland.Old.at, oldland.Old.has, oldland.Old.ground
oldland.Old.at = lambda s, x, y, z: (asked.add((x, y, z)), at(s, x, y, z))[1]
oldland.Old.has = lambda s, x, y, z: (asked.add((x, y, z)), has(s, x, y, z))[1]
oldland.Old.ground = lambda s, x, z: (high.add((x, z)), ground(s, x, z))[1]
import factory_pack
factory_pack.make(); print(json.dumps([len(set(factory_pack.L.cells) - asked), len(set(factory_pack.L.top) - high), len(factory_pack.L.cells)]))''' % (os.path.join(HERE, 'factory'), os.path.join(HERE, 'groundpack'))
        out = json.loads(subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True, check=True).stdout); self.assertEqual(out[:2], [0, 0]); self.assertGreater(out[2], 20000)


class Played(unittest.TestCase):
    def play(self, *parts):
        import play_factory
        f = os.path.join(TMP.name, 'played.zip')
        if not os.path.exists(f):
            with open(f, 'wb') as out: out.write(play_factory.B.make()[0])
        self.assertEqual(play_factory.main(f, parts, quiet=True), 0, 'see the lines BAD above')

    def test_build_again_and_back(self): self.play('build', 'typed', 'belt')
    def test_things_and_people(self): self.play('before', 'inside', 'arm')
    def test_stopped_and_power_cut(self): self.play('stop', 'powercut')
    def test_lift(self): self.play('lift')
    def test_a_factory_of_the_first_version(self): self.play('renew')


def tearDownModule(): TMP.cleanup()


if __name__ == '__main__': unittest.main()
