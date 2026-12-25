#!/usr/bin/env python3
"""Tests of colony_facts.py: the facts are right, and no name, id or typed text can come out.  python3 scripts/test_colony_facts.py"""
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
import colony_facts as C  # noqa: E402

SECRETS = ('Steve01', 'steve_lower', 'Maria K. Example', '0f0e0d0c-1111-2222-3333-444455556666', 'my secret note', 'Fort Private')


def tag(v):
    if isinstance(v, bool) or isinstance(v, int):
        return 3, struct.pack('>i', int(v))
    if isinstance(v, float):
        return 6, struct.pack('>d', v)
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


def pos(x, y, z):
    return {'x': x, 'y': y, 'z': z}


def nbt(v, zipped=True):
    b = b'\x0a\0\0' + tag(v)[1]
    return gzip.compress(b) if zipped else b


def world(**more):
    c = {'id': 1, 'name': 'Fort Private', 'pack': 'US Military Base', 'owner': 'Steve01', 'ownerid': SECRETS[3], 'center': pos(-1184, 70, 4904),
         'raidable': 0, 'colonyday': 3, 'abandoned': 0, 'owners': [{'name': 'Steve01', 'id': SECRETS[3], 'rank': 0}], 'colonyclaimdata': [1, 2, 3],
         'buildingManager': {'buildings': [
             {'type': 'minecolonies:cook', 'location': pos(1, 2, 3), 'level': 5, 'isBuilt': 1, 'pack': 'US Military Base', 'customName': 'my secret note',
              'building_modules': {'cook_work': {'workers': [4], 'buildingHiringMode': 2}}},
             {'type': 'steve_lower and more', 'location': pos(4, 5, 6), 'level': 0, 'isBuilt': 0, 'pack': 'steve_lower', 'customName': '', 'building_modules': {}}]},
         'citizenManager': {'citizens': [
             {'name': 'Maria K. Example', 'child': 0, 'saturation': 12.0, 'job': {'type': 'minecolonies:cook'}, 'beds': pos(9, 9, 9)},
             {'name': 'steve_lower', 'child': 1, 'saturation': 30.0, 'beds': pos(0, 0, 0)}]},
         'work': {'workOrders': [{'type': 'minecolonies:build', 'path': 'military/barracks1.blueprint', 'customName': 'my secret note', 'claimedBy': pos(7, 8, 9)}]},
         'research': {'researchTree': [{'Data': {'id': 'minecolonies:civilian/keen', 'state': 1, 'progress': 11}, 'NType': 29}]},
         'townhall_settings': {'settingslist': [{'key': 'minecolonies:autohiring', 'value': {'Data': {'value': 1}, 'NType': 43}}]},
         'visitManager': {'visitors': [{'name': 'Maria K. Example'}]}, 'graveManager': {'graves': []},
         'event_desc_manager': {'event_descs_list': [{'citizenName': 'Maria K. Example', 'name': 'citizen_spawn'}]}}
    c.update(more)
    return {'data': {'minecolonies': {'colonies': [c]}}, 'DataVersion': 3955}


class Facts(unittest.TestCase):
    def test_the_facts(self):
        out = '\n'.join(C.report(nbt(world())))
        for want in ('1 colony(s)', 'building pack is ours: yes', 'no, somebody has given it another one', '2 buildings', 'minecolonies:cook', '1 2 3',
                     'level 5 stands people 1 hiring mode [2]', 'has a name of its own', 'NOT BUILT', 'OTHER BUILDING PACK', '2 people, 1 children, beds 1',
                     'food lowest 12', 'visitors 1', 'minecolonies:cook 1', 'no job 1', '1 open work orders', 'path military/barracks1.blueprint', 'claimedby 7 8 9',
                     'minecolonies:civilian/keen state 1 progress 11', 'minecolonies:autohiring=1', 'events running: none'):
            self.assertIn(want, out)

    def test_no_name_comes_out(self):
        out = '\n'.join(C.report(nbt(world())))
        for s in SECRETS:
            self.assertNotIn(s, out)

    def test_only_words_of_the_game_pass(self):
        for good in ('minecolonies:townhall', 'fundamentals/townhall5.blueprint', 'patrol', 'civilian/keen'):
            self.assertEqual(C.word(good), good)
        for bad in ('Steve01', 'two words', 'a@b.c', 'ü', '', 'x' * 91, 'a\nb', '::error::x', '../x'):
            self.assertEqual(C.word(bad), '(hidden)')

    def test_empty_plain_and_broken_files(self):
        self.assertIn('0 colony(s)', C.report(nbt({'data': {}}, zipped=False))[0])
        for bad in (b'', b'no nbt', nbt(world())[:200], nbt(world(), zipped=False)[:500]):
            with self.assertRaises(Exception):
                C.report(bad)

    def test_the_report_names_no_field_that_holds_people(self):
        with open(os.path.join(HERE, 'colony_facts.py')) as f:
            src = f.read()
        for bad in ("get('owner')", "get('ownerid')", "['name']", "citizenName", 'print(data', 'upload'):
            self.assertNotIn(bad, src)

    def test_the_workflow_only_reads(self):
        with open(os.path.join(HERE, '..', '.github', 'workflows', 'colony-facts.yml')) as f:
            t = f.read()
        self.assertEqual(re.findall(r'(?m)^        run: (.*)$', t), ['sudo apt-get update -qq && sudo apt-get install -y -qq lftp',
                                                                     'python3 scripts/colony_facts.py --fetch'])
        self.assertNotIn('upload-artifact', t)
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
        p = subprocess.run([sys.executable, os.path.join(HERE, 'colony_facts.py'), '--fetch'], env=env, capture_output=True, text=True)
        self.assertEqual(os.listdir(tmp), [])
        return p.returncode, p.stdout + p.stderr

    def test_fetch(self):
        rc, out = self.run_tool({C.PATH: nbt(world()), 'server.properties': b'x'})
        self.assertEqual(rc, 0, out)
        self.assertIn('2 buildings', out)
        for s in SECRETS:
            self.assertNotIn(s, out)

    def test_not_there_or_broken(self):
        rc, out = self.run_tool({'world4/data/other.dat': b'x'})
        self.assertEqual(rc, 1, out)
        rc, out = self.run_tool({C.PATH: nbt(world())[:150]})
        self.assertEqual(rc, 1, out)
        self.assertIn('three copies in a row', out)


if __name__ == '__main__':
    unittest.main(verbosity=1)
