#!/usr/bin/env python3
"""Tests of the turbolift's pack (no server, no network, no copy of the world, about a minute; needs numpy).   Run: python3 scripts/test_turbolift_pack.py

  1. The generator writes exactly the pack that was tested on the lab farm: byte for byte, or, with another version of the compressor, text for text. Whoever changes the turbolift on purpose puts the new numbers
     here, after the tests of docs/airbase/TURBOLIFT.md ("How to change it").
  2. A part of the offline plays: the typed lines (built, typed again, taken away, things in the way, broken cabins, stopped, power cut, the factory that comes and goes under its cabin) and a few minutes of rides with players who come and go.
     Everything: python3 scripts/turbolift/play_turbolift.py and python3 scripts/turbolift/play_rides.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, 'turbolift'), os.path.join(HERE, 'groundpack')]
import frozen  # noqa: E402

FILE = 'cefa2bc0791e2faa3b656c3f791aca0fb0e6fa876cc5cf59c52fafc44ed16d09'             # turbolift_pack.zip, frozen 2026-12-25, 15:37 UTC, "pack c55bcdd385" in its messages
CONTENT = '388483ac0a141c837bcd16cec7db67d6c26da3ae3c88d974b166cfb0b167b5bf'
BESIDE = {'turbolift_cells.json': '04e0988e9fcfd6b545050bbbf0ddf8b337b5a729b3e5c83ecd1a9de0deda731b', 'words.json': '9eac2c7936eb5690c3968d25cb3cd94d46eca8bf71b1b83132d429ec77815570'}
SMALL = '962d62f449436062a42c0d8916398e6cd73787689f531a21d59952efe76c1d0d'            # the content of the pack for a small test server (--lite)
TMP = tempfile.TemporaryDirectory()


def run(*a): return subprocess.run([sys.executable, '-B', os.path.join(HERE, 'turbolift', a[0]), *a[1:]], capture_output=True, text=True, check=True, cwd=TMP.name).stdout


class Written(unittest.TestCase):
    def test_the_pack_is_the_tested_one(self):
        f = os.path.join(TMP.name, 'turbolift_pack.zip'); out = run('turbolift_pack.py', f); a, b = frozen.numbers(f)
        self.assertEqual(b, CONTENT, 'the pack is another one:\n' + out)
        if a != FILE: print('\nthe same texts, but another compressor: sha256 %s instead of %s' % (a, FILE))

    def test_the_files_beside_it(self):
        d = os.path.join(TMP.name, 'ready'); run('turbolift_pack.py', '--ready', d)
        self.assertEqual({n: frozen.sha(frozen.read(os.path.join(d, n))) for n in BESIDE}, BESIDE)

    def test_the_pack_for_a_small_test_server(self):
        f = os.path.join(TMP.name, 'small.zip'); run('turbolift_pack.py', '--lite', f); self.assertEqual(frozen.content(f), SMALL)

    def test_every_part_of_a_door_finds_its_middle(self):
        """the mod's own formula: mirrored parts look right, but stay solid when the door is open"""
        import turbolift_pack as B
        for s in B.ALL: self.assertEqual({B.C.controller(q, c) for c, q in s.new.items() if B.bid(q) == B.DOOR}, {s.ctl}, s.name)

    def test_no_copy_of_the_world(self):
        """oldland.json holds the places that the generator reads and no other: this repository is public"""
        code = '''import sys, json, tempfile
sys.path[:0] = [%r, %r]
import oldland
asked, at = set(), oldland.Old.at
oldland.Old.at = lambda s, x, y, z: (s.path.endswith('turbolift/oldland.json') and asked.add((x, y, z)), at(s, x, y, z))[1]
import turbolift_pack as B
B.make(); [B.touched(s) for s in B.ALL]; print(json.dumps([len(asked ^ set(B.L.cells)), len(B.L.top), len(asked)]))''' % (os.path.join(HERE, 'turbolift'), os.path.join(HERE, 'groundpack'))
        out = json.loads(subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True, check=True).stdout); self.assertEqual(out[:2], [0, 0]); self.assertGreater(out[2], 1500)

    def test_what_is_on_record_is_not_read_again(self):
        """a new place is recorded out of a copy of today's world, in which the old cabins stand: their land must come from oldland.json all the same"""
        code = '''import sys, hashlib
sys.path[:0] = [%r, %r]
import oldland
def no(s, *c): raise SystemExit('the copy of the world was asked for %%s' %% (c,))
oldland.World.read, oldland.World.chunk = no, lambda s, x, z: {}               # (chunks: only the factory asks, for its kinds of ore)
import turbolift_pack as B
print(type(B.L).__name__, hashlib.sha256(B.make()[0]).hexdigest() == B.hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest())''' % (os.path.join(HERE, 'turbolift'), os.path.join(HERE, 'groundpack'))
        f = os.path.join(TMP.name, 'fresh.zip'); run('turbolift_pack.py', f); out = subprocess.run([sys.executable, '-B', '-c', code, f], capture_output=True, text=True, env={**os.environ, 'OLD_LAND': TMP.name}); self.assertEqual((out.stdout.split(), out.stderr), (['World', 'True'], ''))


class Played(unittest.TestCase):
    def pack(self):
        import turbolift_pack
        f = os.path.join(TMP.name, 'played.zip')
        if not os.path.exists(f):
            with open(f, 'wb') as out: out.write(turbolift_pack.make()[0])
        return f

    def play(self, *parts):
        import play_turbolift
        self.assertEqual(play_turbolift.main(self.pack(), parts, quiet=True), 0, 'see the lines BAD above')

    def test_build_again_and_back(self): self.play('build', 'changed', 'oil', 'typed')
    def test_things_and_people(self): self.play('way', 'inside')
    def test_broken(self): self.play('broken')
    def test_stopped_and_power_cut(self): self.play('stop', 'powercut')
    def test_the_factory_comes_and_goes(self): self.play('later', 'orders', 'works')
    def test_somebody_is_in_the_cabin_when_the_factory_goes(self): self.play('gone', 'gonecut')

    def test_rides(self):
        import play_rides
        play_rides.load(self.pack()); self.assertEqual(play_rides.plays(1, 6, 6, quiet=True), 0, 'see the lines above')


def tearDownModule(): TMP.cleanup()


if __name__ == '__main__': unittest.main()
