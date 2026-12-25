#!/usr/bin/env python3
"""Tests of storage_facts.py: the numbers are right, and nothing else that lies in the storage, no id, no writing on an item and
no name of a player can come out.  python3 scripts/test_storage_facts.py"""
import gzip
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import storage_facts as S  # noqa: E402

IDS = ('0f0e0d0c-1111-2222-3333-444455556666', '1f0e0d0c-1111-2222-3333-444455556666', '2f0e0d0c-1111-2222-3333-444455556666')
SECRETS = IDS + ('Steve01', 'my secret name', 'diamond', 'netherite', 'lava', 'enchant', 'custom_name', 'changed', 'othermod')


class Long(int):
    """a number that the game writes as a long"""


def tag(v):
    if isinstance(v, Long):
        return 4, struct.pack('>q', v)
    if isinstance(v, int):
        return 3, struct.pack('>i', v)
    if isinstance(v, str):
        b = v.encode()
        return 8, struct.pack('>H', len(b)) + b
    if isinstance(v, list):
        parts = [tag(x) for x in v]
        return 9, struct.pack('>bi', parts[0][0] if parts else 0, len(parts)) + b''.join(p[1] for p in parts)
    out = b''
    for k, x in v.items():
        t, b = tag(x)
        out += struct.pack('>bH', t, len(k)) + k.encode() + b
    return 10, out + b'\0'


def nbt(v, zipped=True):
    b = b'\x0a\0\0' + tag(v)[1]
    return gzip.compress(b) if zipped else b


def res(name, n, kind='item', components=None, by=None):
    r = {'resource': {kind: name, 'components': components or {}}, 'amount': Long(n)}
    if by:
        r['changed'] = {'changedBy': by, 'changedAt': Long(1766600000000)}
    return r


def disk(resources, capacity=65536, kind='refinedstorage:item'):
    return {'type': kind, 'capacity': Long(capacity), 'resources': resources}


def world(**more):
    d = {IDS[0]: disk([res('minecraft:gravel', 5000, by='Steve01'), res('minecraft:diamond', 77, by='Steve01'), res('minecraft:iron_ingot', 100)]),
         IDS[1]: disk([res('minecraft:iron_ingot', 23), res('minecraft:gravel', 64, components={'minecraft:custom_name': '"my secret name"'}),
                       res('minecraft:netherite_sword', 1, components={'minecraft:enchantments': {'levels': {'minecraft:sharpness': 5}}})]),
         IDS[2]: disk([res('minecraft:lava', 7000, 'fluid')], 4096000, 'refinedstorage:fluid')}
    d.update(more)
    return {'data': d, 'DataVersion': 3955}


class Facts(unittest.TestCase):
    def test_the_numbers(self):
        out = '\n'.join(S.report(nbt(world())))
        for want in ('3 storages', 'items   2 storages, 131,072 places, used 5,265, free 125,807, full ones 0',
                     'fluids  1 storages, 4,096 places (buckets), used 7, free 4,089'):
            self.assertIn(want, out)
        self.assertRegex(out, r'minecraft:gravel +5,000 +4,096 +over the limit')              # the one with a name does not count
        self.assertRegex(out, r'(?m)minecraft:iron_ingot +123 +4,096$')
        self.assertRegex(out, r'(?m)create:zinc_ingot +0 +2,048$')
        need = sum(n for _, n in S.GOODS) - 4096 - 123
        self.assertIn('at most %s items, then %s places are left' % (format(need, ','), format(125807 - need, ',')), out)

    def test_full_disks_and_too_little_room(self):
        out = '\n'.join(S.report(nbt({'data': {IDS[0]: disk([res('minecraft:diamond', 65536)])}})))
        self.assertIn('used 65,536, free 0, full ones 1', out)
        self.assertRegex(out, r'then 0 places are left: TOO LITTLE ROOM, [0-9,]+ are missing')

    def test_nothing_else_comes_out(self):
        out = '\n'.join(S.report(nbt(world(**{'other': disk([res('othermod:gas', 5, 'chemical')], 100, 'othermod:gas')}))))
        self.assertIn('1 storages of another kind', out)
        for s in SECRETS:
            self.assertNotIn(s, out)
        names = set(re.findall(r'[a-z_]+:[a-z_]+', out)) - {g for g, _ in S.GOODS}
        self.assertEqual(names, set())
        self.assertLess(len(out.split('\n')), 30)

    def test_the_words_do_not_depend_on_the_file(self):
        """Apart from numbers the report of a full storage and of an empty one hold the same words, but for the two warnings."""
        def words(d):
            text = ' '.join(re.sub(r'[\d,]+', '', '\n'.join(S.report(nbt(d)))).split())
            return text.replace(' over the limit: this line stands still from the start', '').replace(': TOO LITTLE ROOM are missing', '')
        self.assertEqual(words(world()), words({'data': {}}))

    def test_empty_plain_and_broken_files(self):
        self.assertIn('0 storages', S.report(nbt({'data': {}}, zipped=False))[0])
        self.assertIn('1 storages', S.report(nbt({'data': {IDS[0]: disk([])}}))[0])
        for bad in (b'', b'no nbt', nbt(world())[:200], nbt(world(), zipped=False)[:300]):
            with self.assertRaises(Exception):
                S.report(bad)

    def test_the_list_of_goods_is_closed(self):
        self.assertEqual(len(S.GOODS), 16)
        self.assertEqual(len({g for g, _ in S.GOODS}), 16)
        with open(os.path.join(HERE, 'storage_facts.py')) as f:
            src = f.read()
        for bad in ('changedBy', "get('changed')", 'print(data', 'upload', 'debug', 'sys.stderr'):
            self.assertNotIn(bad, src)

    def test_the_workflow_only_reads(self):
        with open(os.path.join(HERE, '..', '.github', 'workflows', 'storage-facts.yml')) as f:
            t = f.read()
        self.assertEqual(re.findall(r'(?m)^        run: (.*)$', t), ['sudo apt-get update -qq && sudo apt-get install -y -qq lftp',
                                                                     'python3 scripts/storage_facts.py --fetch'])
        for bad in ('upload-artifact', 'cache', 'GITHUB_OUTPUT', 'GITHUB_ENV', 'inputs.'):
            self.assertNotIn(bad, t)
        self.assertRegex(t, r'(?m)^permissions:\n  contents: read$')


class Fetch(unittest.TestCase):
    """--fetch against the repo's stand-in for lftp: it only reads and leaves nothing behind."""

    def run_tool(self, files):
        w = tempfile.mkdtemp()
        srv = os.path.join(w, 'srv')
        for p, b in files.items():
            os.makedirs(os.path.dirname(os.path.join(srv, p)), exist_ok=True)
            with open(os.path.join(srv, p), 'wb') as f:
                f.write(b)
        tmp = os.path.join(w, 'tmp')
        os.makedirs(tmp)
        env = dict(os.environ, HOST='h', PORT='21', FUSER='u', FPASS='p', SLEEP='0', RUNNER_TEMP=tmp,
                   LFTP_CMD=json.dumps([sys.executable, os.path.join(HERE, 'fake_lftp.py'), 'file://' + srv]),
                   FAKE_STATE=os.path.join(w, 'state.json'), FAKE_LOG=os.path.join(w, 'lftp.log'))
        p = subprocess.run([sys.executable, os.path.join(HERE, 'storage_facts.py'), '--fetch'], env=env, capture_output=True, text=True)
        self.assertEqual(os.listdir(tmp), [])                                                   # the copy is gone
        with open(env['FAKE_LOG']) as f:
            self.assertNotRegex(f.read(), r'(?m)^\s*(put|mput|rm|mrm|mv|mkdir|rmdir|chmod|mirror)\b')   # nothing but reading
        for q, b in files.items():
            with open(os.path.join(srv, q), 'rb') as f:
                self.assertEqual(f.read(), b)
        return p.returncode, p.stdout + p.stderr

    def test_fetch(self):
        rc, out = self.run_tool({S.PATH: nbt(world()), 'server.properties': b'x'})
        self.assertEqual(rc, 0, out)
        self.assertIn('3 storages', out)
        for s in SECRETS:
            self.assertNotIn(s, out)

    def test_not_there_or_broken(self):
        rc, out = self.run_tool({'world4/data/other.dat': b'x'})
        self.assertEqual(rc, 1, out)
        rc, out = self.run_tool({S.PATH: nbt(world())[:150]})
        self.assertEqual(rc, 1, out)
        self.assertIn('three copies in a row', out)


if __name__ == '__main__':
    unittest.main(verbosity=1)
