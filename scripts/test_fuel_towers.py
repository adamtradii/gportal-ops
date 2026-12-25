#!/usr/bin/env python3
"""Tests of the fuel pack (no server, no network).   Run: python3 scripts/test_fuel_towers.py

The commands of the pack are carried out in a small model of the world: the airbase as its own blueprint has it, the earth the pipe goes through and
vehicles as points with a name, a size and a weight. So a wrong cell, a wrong order or something that undo forgets shows up here. How the real
truck, dock and pipes behave can only be seen on a test server: docs/airbase/FUEL.md."""
import gzip
import json
import os
import re
import struct
import sys
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'fuel')]
import datapack_guard as G  # noqa: E402
import fuel_towers as F  # noqa: E402

PACKS = os.path.join(HERE, '..', 'pack', 'datapacks')


def nbt(buf):
    """a structure file as plain Python values"""
    p = 0

    def u(f):
        nonlocal p
        v = struct.unpack_from('>' + f, buf, p)[0]; p += struct.calcsize(f); return v

    def text():
        nonlocal p
        n = u('H'); s = buf[p:p + n].decode('utf-8', 'replace'); p += n; return s

    def val(t):
        nonlocal p
        if t in (1, 2, 3, 4, 5, 6): return u('bhiqfd'[t - 1])
        if t == 8: return text()
        if t == 9:
            e, n = u('b'), u('i'); return [val(e) for _ in range(n)]
        if t == 10:
            o = {}
            while True:
                e = u('b')
                if not e: return o
                k = text(); o[k] = val(e)
        n = u('i'); f = {7: 'b', 11: 'i', 12: 'q'}[t]; v = struct.unpack_from('>%d%s' % (n, f), buf, p); p += struct.calcsize(f) * n; return list(v)
    t = u('b'); text(); return val(t)


def airbase():
    """{world cell: block} of the depot and the south edge of the helipad, from the owner's blueprint as it was placed on the server"""
    with zipfile.ZipFile(os.path.join(PACKS, 'airbase_terrain.zip')) as z: d = nbt(gzip.decompress(z.read('data/terra/structure/military_airbase_rot.nbt')))
    out = {}
    for b in d['blocks']:
        x, y, z = b['pos']
        if 28 <= x <= 92 and y <= 20 and 278 <= z <= 312: out[x + F.OX, y + F.OY, z + F.OZ] = d['palette'][b['state']]['Name']
    return out


def cells(b):
    v = [int(k) for k in b]; return [(x, y, z) for x in range(min(v[0], v[3]), max(v[0], v[3]) + 1) for y in range(min(v[1], v[4]), max(v[1], v[4]) + 1) for z in range(min(v[2], v[5]), max(v[2], v[5]) + 1)]


def inside(v, r):
    lo, _, hi = r.partition('..'); return float(lo or '-inf') <= v <= float(hi or 'inf') if '..' in r else v == float(r)


class World:
    """understands exactly the commands the pack uses; everything else is an error. A vehicle is a middle, a weight and boxes of blocks round its middle."""
    def __init__(self, blocks, *vehicles):
        self.b = dict(blocks); self.s = {}; self.fuel = {}; self.kind = {}; self.told = []; self.F = F.files(); self.data = {}; self.holds = set(); self.people = []; self.folk = []
        self.v = [dict(v) for v in vehicles]; self.moved = []; self.store = {}; self.loaded = True; self.asked = 0; self.later = []; self.tags = set(); self.depth = 0; self.ticks = 0; self.power = 99

    def get(self, p): return self.b.get(p, 'minecraft:air')

    def set(self, p, what):
        m = re.fullmatch(r'([a-z0-9_:]+)(\[[^\]]*\])?(\{.*\})?', what, re.S); name = m[1]; same = self.get(p) == name
        if not same: self.data.pop(p, None); self.fuel.pop(p, None)
        if m[3] and not same: self.data[p] = m[3]                                # the game: no new data for a block that stands there already
        self.b[p] = name

    def pick(self, sel):
        """vehicles a selector means: name, volume, mass, x and z of the middle"""
        want = dict(k.split('=') for k in re.fullmatch(r'@e\[(.*)\]', sel)[1].split(',')); n = int(want.pop('limit', 99)); want.pop('sort', 0); want.pop('distance', 0); out = []
        for v in self.v:
            if all(v['name'] == r if k == 'name' else inside(v[k], r) for k, r in want.items()): out.append(v)
        return out[:n]

    def someone(self, sel, who):
        """people and animals in a box of the game: from x to x + dx + 1; people in a vehicle only when they are asked for"""
        want = dict(k.split('=', 1) for k in re.findall(r'[a-z]+=(?:!?\{[^}]*\{\}\}|[^,\]]+)', sel)); lo = [int(want[k]) for k in 'xyz']; hi = [int(want[k]) + int(want['d' + k]) + 1 for k in 'xyz']
        return any(all(a < q + (1.8 if i == 1 else .3) and q - (0 if i == 1 else .3) < b for i, (a, q, b) in enumerate(zip(lo, p[:3], hi))) and not ('nbt' in want and p[3:] == ('seated',)) for p in who)

    def cond(self, a, v):
        """one condition of execute, returns (true?, rest)"""
        if a[0] == 'entity':
            if a[1].startswith('@s'): return True, a[2:]
            return self.someone(a[1], self.people if a[1].startswith('@a') else self.folk), a[2:]
        if a[0] == 'dimension': return True, a[2:]
        if a[0] == 'loaded': return self.loaded, a[4:]
        if a[0] == 'block':
            assert '[' not in a[4], a; have = self.get(tuple(int(k) for k in a[1:4])); return (have in F.PIPES if a[4] == '#fuel:pipe' else have == a[4]), a[5:]
        if a[0] == 'blocks':
            r, to = cells(a[1:7]), [int(k) for k in a[7:10]]; o = r[0]; return all(self.get(p) == self.get(tuple(t + i - j for t, i, j in zip(to, p, o))) for p in r), a[11:]
        if a[0] == 'data':
            assert a[1] == 'block', a
            if a[2][0] == '~': return bool(v and v.get('docked')), a[6:]
            p = tuple(int(k) for k in a[2:5]); m = re.fullmatch(r'TankContent\.Fluid\{id:"createdieselgenerators:([a-z]+)"\}', a[5])
            if m: return bool(self.fuel.get(p)) and self.kind.get(p, 'diesel') == m[1], a[6:]
            return ((p, a[5]) in self.holds or a[5] == 'TankContent.Fluid' and bool(self.fuel.get(p))), a[6:]
        if a[0] == 'score': assert a[2:4] == ['fuel', 'matches'], a; return inside(self.s.get(a[1], 0), a[4]), a[5:]
        raise AssertionError(a)

    def run(self, name):
        """a function; typed by a player: with everything it leaves for later ticks. self.power: the server goes out after so many of them"""
        self.depth += 1
        for l in self.F[name]:
            if self.do(l.split(' ')) == 'return': break
        self.depth -= 1
        while self.depth == 0 and self.later and self.power > 0: self.power -= 1; self.ticks += 1; self.run(self.later.pop(0))

    def do(self, a, v=None):
        if a[0] == 'execute':
            a = a[1:]
            while a[0] != 'run':
                if a[0] == 'store':
                    assert a[1] == 'result' and a[2] in ('score', 'storage'), a
                    if a[2] == 'storage': return
                    assert a[1:8] == ['result', 'score', '#mb', 'fuel', 'run', 'data', 'get'] and a[8] == 'block', a
                    p = tuple(int(k) for k in a[a.index('block') + 1:a.index('block') + 4]); self.s['#mb'] = int(self.fuel.get(p, 0) * (float(a[-1]) if a[-1].startswith('0.') else 1)); return
                if a[0] == 'positioned' and a[4] == 'in_sub_level':              # "has a vehicle a block here?"
                    assert a[6:12] == ['unless', 'block', '~', '~', '~', 'minecraft:air'] and a[12] == 'run', a; q = [float(k) for k in a[1:4]]; self.asked += 1
                    for one in self.pick(a[5]):
                        if any(all(m + lo <= k < m + hi for k, m, (lo, hi) in zip(q, (one['x'], one.get('y', 70.0), one['z']), bx)) for bx in one.get('boxes', ())): self.do(a[13:])
                    return
                if a[0] == 'centered_in_sub_level':
                    for one in self.pick(a[1]): self.do(['execute'] + a[2:], one)
                    return
                if a[0] == 'out_sub_level': a = a[2:]; continue
                if a[0] == 'positioned': a = a[4:]; continue
                yes, rest = self.cond(a[1:], v)
                if yes != (a[0] == 'if'): return
                a = rest
            return self.do(a[1:], v)
        if a[0] == 'return':
            if a[1] == 'run': self.do(a[2:], v)
            return 'return'
        if a[0] == 'function':
            if len(a) > 2: assert a[2:5] == ['with', 'storage', 'fuel:dock'], a; return
            return self.run(a[1].split(':')[1])
        if a[0] == 'scoreboard':
            if a[1] == 'objectives': assert a[2] in ('add', 'remove') and a[3] == 'fuel', a; self.s = {} if a[2] == 'remove' else self.s; return
            if a[2] == 'operation': assert a[5] == '-=', a; self.s[a[3]] = self.s.get(a[3], 0) - self.s.get(a[6], 0); return
            self.s[a[3]] = int(a[5]) + (0 if a[2] == 'set' else self.s.get(a[3], 0)); return
        if a[0] == 'schedule':
            if a[1] == 'clear': self.later = [n for n in self.later if n != a[2].split(':')[1]]; return
            assert a[1] == 'function' and len(a) == 4, a; n = a[2].split(':')[1]; self.later = [k for k in self.later if k != n] + [n]; return
        if a[0] == 'tag': assert (a[1], a[2]) in (('@s', 'add'), ('@a', 'remove')), a; (self.tags.add if a[2] == 'add' else self.tags.discard)(a[3]); return
        if a[0] == 'tellraw':
            assert a[1] == '@s' or a[1][len('@a[tag='):-1] in self.tags, 'nobody hears this: ' + ' '.join(a)[:200]
            self.told.append(''.join(x if isinstance(x, str) else x.get('text', '') for x in json.loads(' '.join(a[2:])))); return
        if a[0] == 'say': return
        if a[0] == 'data': assert a[1:4] == ['remove', 'storage', 'fuel:dock'], a; return
        if a[0] == 'sable':
            assert a[1] == 'teleport' and len(a) == 8, a
            for one in self.pick(a[2]): one['x'], one['y'], one['z'] = (float(k) for k in a[3:6]); one['boxes'] = PARKED[one['name'] or 'arm']; self.moved.append(one['name'] or 'arm')
            return
        if a[0] == 'setblock': return self.set(tuple(int(k) for k in a[1:4]), ' '.join(a[4:]))
        if a[0] == 'fill':
            c = cells(a[1:7]); assert len(c) <= 32768 and len(a) == 10 and a[8] == 'replace', a
            for p in c:
                if self.get(p) == a[9]: self.set(p, a[7])
            return
        raise AssertionError('unknown command ' + ' '.join(a))


BASE = airbase()
PARKED = {F.TRUCK: [((-13.6, 12.6), (-4.8, 12.2), (-4.5, 4.0))], 'arm': [((-3, 3), (-2, 2), (-1.5, 1.5))]}
TRUCK = {'name': F.TRUCK, 'x': -1059.18, 'y': 74.83, 'z': 4895.41, 'volume': 2000, 'mass': 511.25, 'boxes': [((-13.6, 12.6), (-4.8, 12.2), (-6.5, 5.4))]}      # where it stands on the server: right where the dock comes
ARM = {'name': '', 'x': -1071.72, 'y': 74.0, 'z': 4893.87, 'volume': 72, 'mass': 19.0, 'boxes': PARKED['arm']}
far = lambda v: {**v, 'x': v['x'] + 300}


def plane(x, z, *boxes, y=70.0): return {'name': 'plane', 'x': x, 'y': y, 'z': z, 'volume': 18000, 'mass': 900.0, 'boxes': list(boxes)}


def world(*vehicles):
    b = dict(BASE)
    b.update({**F.ground(F.GROUND_WAS), **F.ground(F.UNDER_WAS)})
    return World(b, *vehicles)


def docked_not(): w = world(); w.run('start'); return w


def docked(*vehicles): w = world(*vehicles); w.run('start'); w.run('dock'); return w


def same(a, b): return {p: (a.get(p, 'minecraft:air'), b.get(p, 'minecraft:air')) for p in set(a) | set(b) if a.get(p, 'minecraft:air') != b.get(p, 'minecraft:air')}


class T(unittest.TestCase):
    def refused(self, w, cmd, text):
        b = dict(w.b); w.moved.clear(); w.told.clear(); w.run(cmd); self.assertEqual(same(b, w.b), {}); self.assertEqual(w.moved, []); self.assertTrue(any(text in t for t in w.told), w.told)

    def test_towers_are_as_the_blueprint_has_them(self):
        for n in F.TOWERS:
            for p, (old, _) in F.plan(n).items(): self.assertEqual(BASE.get(p, 'minecraft:air'), old, (n, p))
            self.assertEqual(BASE.get(F.sign(n)[0], 'minecraft:air'), 'minecraft:air')

    def test_start_builds_four_joined_tanks_and_a_window(self):
        w = world(); w.run('start')
        for n in F.TOWERS:
            c = cells(F.tank_box(n).split(' ')); self.assertEqual(len(c), 54); self.assertTrue(all(w.get(p) == F.TANK for p in c)); self.assertEqual(c[0], F.corner(n))
            self.assertEqual([w.get(p) for p in cells(F.slot_box(n).split(' '))], [F.AIR] + 4 * [F.GLASS]); self.assertIn('432', w.data[F.sign(n)[0]])
        self.assertEqual(len(same(w.b, world().b)), 4 * (54 + 5 + 1) + 47); self.assertTrue(any('/save-all flush' in t for t in w.told))

    def test_start_twice_changes_nothing(self):
        w = world(); w.run('start'); self.assertEqual((w.ticks, w.tags), (5, set())); self.refused(w, 'start', 'have their tanks and pipes already')
        w.set((-1093, 70, 4890), F.PIPE); self.refused(w, 'start', 'have their tanks and pipes already')      # the owner's own pipe in the window

    def test_the_server_stops_between_two_towers(self):
        for n in range(5):
            w = world(); before = dict(w.b); w.power = n; w.run('start'); self.assertEqual([w.get(F.corner(k)) == F.TANK for k in F.TOWERS], [k <= n + 1 for k in F.TOWERS])
            z = World(w.b); z.run('start'); self.assertEqual(same(z.b, {**docked_not().b}), {}); self.assertTrue(any('Done.' in t or 'have their tanks and pipes already' in t for t in z.told))
            z = World(w.b); z.run('undo'); self.assertEqual(same(z.b, before), {})
            z = World(w.b); z.later = ['start/%d' % (n + 2)]; z.tags = {'fuel.start'}; z.run('undo'); self.assertEqual((same(z.b, before), z.later), ({}, []))      # what was left for later does not come after undo

    def test_a_tower_with_something_inside_is_left_alone(self):
        w = world(); w.set((-1095, 71, 4900), 'minecraft:chest'); w.run('start')
        self.assertEqual([w.get(F.corner(n)) for n in F.TOWERS], [F.TANK, F.TANK, F.WALL, F.TANK]); self.assertEqual(w.get((-1095, 71, 4900)), 'minecraft:chest'); self.assertTrue(any('south-west tower does not look' in t and '-1095 71 4900' in t for t in w.told))
        self.refused(w, 'dock', 'fuel:start first')                              # tower 3 is a diesel tower
        w = world(); w.people = [(-1095.5, 70, 4890.5)]; w.run('start'); self.assertEqual([w.get(F.corner(n)) for n in F.TOWERS], [F.WALL, F.TANK, F.TANK, F.TANK]); self.assertTrue(any('Somebody is inside' in t for t in w.told))

    def test_way_there_and_back_leaves_no_trace(self):
        w = world(); before = dict(w.b); w.run('start'); w.run('dock'); self.assertEqual(sum(v == F.PIPE for v in w.b.values()), 47 + 47)
        for p, s in F.DOCK: self.assertEqual(w.get(F.at(*p)), F.one(s), p)
        self.refused(w, 'dock', 'there already'); self.refused(w, 'undo', 'fuel:dock_off first'); w.run('dock_off'); self.refused(w, 'dock_off', 'There is no dock')
        w.fuel[F.corner(2)] = 5000; w.run('undo'); self.assertEqual([w.get(F.corner(n)) == F.TANK for n in F.TOWERS], [False, True, False, False]); self.assertTrue(any('still holds fuel' in t for t in w.told))
        w.fuel.clear(); w.run('undo'); self.assertEqual(same(w.b, before), {}); self.refused(w, 'undo', 'has no tank'); self.assertEqual(w.s, {})

    def test_half_saved_land_is_finished_by_typing_the_command_again(self):
        """a power cut: the game has written some of the 6 chunks and not the others. The same command (or the way back) then has to end as if nothing had happened, in all 64 cases"""
        a = world(); s0 = dict(a.b); a.run('start'); s1 = dict(a.b); a.run('dock'); s2 = dict(a.b)
        chunks = sorted({(p[0] >> 4, p[2] >> 4) for p in same(s0, s2)}); self.assertEqual(len(chunks), 6)
        for old, new, cmd, back in ((s0, s1, ['start'], ['undo']), (s1, s2, ['dock'], ['dock_off']), (s2, s1, ['dock_off'], ['dock']), (s1, s0, ['undo'], ['start'])):
            for m in range(64):
                saved = {c for i, c in enumerate(chunks) if m >> i & 1}
                torn = {p: q for p in set(old) | set(new) for q in [(new if (p[0] >> 4, p[2] >> 4) in saved else old).get(p, 'minecraft:air')]}
                for todo, end in ((cmd, new), (back, old)):
                    w = World(torn)
                    for c in todo: w.run(c)
                    self.assertEqual(same(w.b, end), {}, (cmd, todo, sorted(saved), w.told))

    def test_pipe_pulls_under_the_diesel_towers_and_ends_under_the_small_tank(self):
        w = docked(); P = F.way(); near = lambda a, b: sum(abs(i - j) for i, j in zip(a, b)) == 1; self.assertEqual({F.FUEL[n] for n in F.PULL}, {'Diesel'})
        for n, p in F.PULL.items(): self.assertIn('connection:[I;0,2,0,0,0,0]', w.data[p]); self.assertIn((p[0], 70, p[2]), cells(F.tank_box(n).split(' ')))
        self.assertEqual(w.get((F.END[0], 70, F.END[2])), F.TANK); self.assertEqual(F.SMALL, (F.END[0], 70, F.END[2]))
        seen, todo = set(), [F.END]
        while todo:
            p = todo.pop()
            if p not in seen: seen.add(p); todo += [q for q in P if near(p, q)]
        self.assertEqual(seen, set(P)); self.assertEqual(len(P), len(set(P)))

    def test_the_pipes_of_the_oil_station_reach_all_four_tanks_and_touch_nothing_else(self):
        w = docked(); near = lambda p: [tuple(a + b for a, b in zip(p, d)) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        self.assertEqual(set(F.feed()), set(F.ground(F.UNDER_WAS))); self.assertEqual(len(F.feed()), 47); parts = {}
        for k, first in F.INLET.items():
            seen, todo = set(), [first]
            while todo:
                p = todo.pop()
                if p not in seen: seen.add(p); todo += [q for q in near(p) if w.get(q) == F.PIPE]
            parts[k] = seen; tanks = {n for n in F.TOWERS for q in cells(F.tank_box(n).split(' ')) for p in seen if q in near(p)}; self.assertEqual(tanks, {n for n in F.TOWERS if F.FUEL[n] == k})
        self.assertEqual(parts['Diesel'] | parts['Gasoline'], set(F.feed())); self.assertFalse(parts['Diesel'] & parts['Gasoline']); self.assertFalse((parts['Diesel'] | parts['Gasoline']) & set(F.way()))
        self.assertTrue(all(p[0] >= -1099 for p in F.feed()))                    # the block west of an inlet belongs to the oil station

    def test_towers_and_dock_of_the_first_pack_get_only_what_is_missing(self):
        """the pack of 2026-12-24 (without the pipes of the oil station) is on the server, tanks half full, truck docked or not"""
        full = dict(docked().b); first = {**full, **F.ground(F.UNDER_WAS)}; before = dict(world().b)
        for held in (False, True):
            w = World(first); w.fuel = {F.corner(n): 200000 for n in F.TOWERS}; w.kind = {F.corner(n): F.FUEL[n].lower() for n in F.TOWERS}
            if held: w.holds.add((F.CONNECTOR, 'OtherConnector'))
            w.run('start'); self.assertEqual(same(w.b, full), {}); self.assertTrue(any('Done.' in t for t in w.told)); self.assertFalse(any('Next:' in t for t in w.told)); self.assertEqual(len(w.fuel), 4); self.refused(w, 'dock', 'there already')
            w.told.clear(); w.run('look'); self.assertFalse(any('Careful' in t for t in w.told)); self.assertTrue(any('not there yet' in t for t in w.told))
        w.holds.clear(); w.run('dock_off'); self.refused(w, 'undo', 'still holds fuel'); w.fuel.clear(); w.run('undo'); self.assertEqual(same(w.b, before), {})
        w = World(first); w.run('dock_off'); w.run('undo'); self.assertEqual(same(w.b, before), {})      # and the way back without having typed fuel:start again

    def test_undo_full_throws_the_fuel_away_and_undo_never_does(self):
        w = docked(); before = dict(world().b); w.fuel = {F.corner(n): 400000 for n in F.TOWERS}; self.refused(w, 'undo_full', 'fuel:dock_off first'); w.run('dock_off')
        for _ in range(3): self.refused(w, 'undo', 'still holds fuel')           # typed again and again: nothing is lost
        w.run('undo_full'); self.assertEqual(same(w.b, before), {}); self.assertEqual(w.s, {}); w.run('start'); w.fuel = {F.corner(1): 5};
        w.told.clear(); w.run('undo'); self.assertEqual([w.get(F.corner(n)) == F.TANK for n in F.TOWERS], [True, False, False, False]); self.assertTrue(any('fuel:undo_full' in t for t in w.told))

    def test_the_other_side_of_the_pipe_may_come_first_or_last(self):
        west = [(x - 1, y, z) for x, y, z in F.INLET.values()]
        w = world(); [w.set(p, F.PIPES[1]) for p in west]; w.run('start'); w.told.clear(); w.run('look'); self.assertTrue(any('diesel and gasoline are joined' in t for t in w.told)); w.run('undo'); self.assertEqual(same(w.b, world().b), {p: (F.PIPES[1], 'minecraft:air') for p in west})
        w = world(); w.run('look'); self.assertTrue(any('pipes under the towers are missing' in t for t in w.told)); w.run('start'); w.kind[F.corner(1)] = 'gasoline'; w.fuel[F.corner(1)] = 5000; w.told.clear(); w.run('look'); self.assertTrue(any('Careful: tank 1 is meant for diesel' in t for t in w.told))

    def test_something_in_the_ground_under_the_towers(self):
        w = world(); w.set((-1092, 65, 4895), 'minecraft:chest'); w.run('start'); self.assertEqual([w.get(F.corner(n)) for n in F.TOWERS], 4 * [F.TANK]); self.assertFalse(any(w.get(p) == F.PIPE for p in F.feed()))
        self.assertTrue(any('at -1092 65 4895' in t for t in w.told)); self.assertTrue(any('Not everything is there yet' in t for t in w.told)); w.run('undo'); self.assertEqual(same(w.b, world().b), {(-1092, 65, 4895): ('minecraft:chest', 'minecraft:dirt')})

    def test_the_dock_is_the_drawing_and_one_small_tank(self):
        self.assertEqual(len(F.DOCK) - len(F.INLET), 74); self.assertEqual(len({p for p, _ in F.DOCK}), len(F.DOCK))
        for p, _ in F.DOCK: self.assertEqual(BASE.get(F.at(*p), 'minecraft:air'), 'minecraft:air', p)
        self.assertEqual((F.CONNECTOR, F.ENGINE, F.BARREL, F.SMALL), ((-1066, 73, 4894), (-1064, 72, 4891), (-1052, 71, 4893), (-1066, 70, 4889)))

    def test_every_cell_of_the_pipe_is_known_for_the_way_back(self):
        known = {p for _, r in F.GROUND_WAS for p in cells(r.split(' '))}; ends = {F.END, *F.PULL.values()}; self.assertEqual(known | ends, set(F.way())); self.assertFalse(known & ends)
        self.assertEqual([BASE[p] for p in F.PULL.values()] + [BASE[F.END]], [F.FLOOR, F.FLOOR, F.GRAY])

    def test_what_stops_the_dock(self):
        w = world(); w.run('start'); w.set((-1080, 67, 4889), 'minecraft:chest'); self.refused(w, 'dock', 'on the way of the pipe (at -1080 67 4889)')
        w = world(); w.run('start'); w.set((-1080, 67, 4889), 'minecraft:stone'); self.refused(w, 'dock', 'on the way of the pipe')      # other ground than on the server: the way back would not be true
        w = world(); w.run('start'); w.set(F.at(0, 0, 3), 'minecraft:chest'); self.refused(w, 'dock', 'where the dock comes (at -1069 70 4894')
        w = world({**TRUCK, 'docked': True}, ARM); w.run('start'); self.refused(w, 'dock', 'docked to something else')
        w = world(TRUCK); w.run('start'); self.refused(w, 'dock', 'cannot find the rear arm')
        for who in ((-1050.5, 70, 4890.5, 'seated'), (-1060.5, 70, 4894.5)): w = world(); w.run('start'); w.people = [who]; self.refused(w, 'dock', 'Somebody stands where the dock comes')
        w = world(); w.run('start'); w.folk = [(-1060.5, 70, 4892.5)]; self.refused(w, 'dock', 'Somebody stands where the dock comes')
        w = world(TRUCK, ARM); w.run('start'); w.people = [(-1050, 70, 4903)]; self.refused(w, 'dock', 'Somebody stands where the truck comes')
        w = world(TRUCK, ARM); w.run('start'); w.set((-1050, 71, 4903), 'minecraft:chest'); self.refused(w, 'dock', 'Something is built')
        w = world(); w.loaded = False; [self.refused(w, c, 'Stand on the helipad') for c in ('start', 'dock', 'park', 'look', 'dock_off', 'undo')]

    def test_a_vehicle_is_seen_by_its_blocks_not_by_its_middle(self):
        wing = plane(-1066.0, 4850.0, ((-1, 1), (3, 4), (0, 43.6)))              # the middle is far away: only the end of a wing is in the dock's pipe
        w = world(wing); w.run('start'); self.refused(w, 'dock', 'Another vehicle stands where the dock comes')
        w = world(plane(-1066.0, 4850.0, ((-1, 1), (4.1, 5), (0, 44.6)))); w.run('start'); w.run('dock'); self.assertEqual(w.get(F.CONNECTOR), F.PLATE)      # the same wing one block higher: free
        w = world(plane(-1061.0, 4885.0, ((-1, 1), (0, 2), (-3, 3)))); w.run('start'); w.run('dock'); self.assertEqual(w.get(F.CONNECTOR), F.PLATE)          # beside the dock: free, although near
        w = docked(far(TRUCK), far(ARM), plane(-1100.0, 4899.0, ((0, 25.5), (1, 2), (-1, 1)))); self.refused(w, 'park', 'Another vehicle stands where the truck comes')
        w = docked(far(TRUCK), far(ARM), plane(-1060.0, 4930.0, ((-1, 1), (12, 13), (-27, 2)))); self.refused(w, 'park', 'Another vehicle stands where the truck comes')      # high up, where the raised tank comes
        w = world(plane(-1090.5, 4893.0, ((-1, 1), (0, 4), (-4, 1)))); w.run('start'); self.assertEqual([w.get(F.corner(n)) for n in F.TOWERS], [F.WALL, F.WALL, F.TANK, F.TANK]); self.assertTrue(any('A vehicle stands in the window' in t for t in w.told))

    def test_the_bay_is_asked_like_a_chess_board(self):
        P = {tuple(int(v // 1) for v in p) for p in F.bay_places()}; self.assertLess(len(P), 1500)
        for x0, y0, z0, x1, y1, z1 in F.BODY:
            for x in range(x0, x1):
                for y in range(y0, y1):
                    for z in range(z0, z1):
                        for q in ((x + 1, y, z), (x, y + 1, z), (x, y, z + 1)): self.assertTrue(((x, y, z) in P) != (q in P))
        r = F.ROOM; self.assertTrue(all(r[0] <= p[0] <= r[3] and r[1] <= p[1] <= r[4] and r[2] <= p[2] <= r[5] for p in P))

    def test_the_truck_is_moved_with_its_arm_and_only_when_it_is_in_the_way(self):
        w = docked(TRUCK, ARM); self.assertEqual(w.moved, ['arm', F.TRUCK]); self.assertEqual([(v['x'], v['z']) for v in w.v], [(F.BAY[0], F.BAY[2]), (F.BAY_ARM[0], F.BAY_ARM[2])]); self.assertEqual(w.get(F.CONNECTOR), F.PLATE)
        w.moved.clear(); w.run('park'); self.assertEqual(w.moved, ['arm', F.TRUCK])      # its own place is no hindrance
        w = docked(far(TRUCK), far(ARM)); self.assertEqual(w.moved, []); self.assertEqual(w.get(F.CONNECTOR), F.PLATE); w.run('park'); self.assertEqual(w.moved, ['arm', F.TRUCK])

    def test_what_stops_parking(self):
        w = world(TRUCK, ARM); w.run('start'); self.refused(w, 'park', 'no dock yet')
        self.refused(docked(), 'park', 'cannot find the Camelus'); self.refused(docked(far(TRUCK), far(ARM), far(TRUCK)), 'park', 'two trucks'); self.refused(docked(far(TRUCK)), 'park', 'cannot find the rear arm')
        w = docked(far(TRUCK), far(ARM)); w.holds.add((F.CONNECTOR, 'OtherConnector')); self.refused(w, 'park', 'A truck is docked')
        w = docked(far(TRUCK), far(ARM)); w.set((F.CONNECTOR[0], F.CONNECTOR[1], F.CONNECTOR[2] + 1), 'simulated:paired_docking_connector'); self.refused(w, 'park', 'lever at the dock is on')
        w = docked(far(TRUCK), far(ARM)); w.folk = [(-1050, 70, 4900)]; self.refused(w, 'park', 'Somebody stands'); w.folk = []; w.people = [(-1050, 71, 4900, 'seated')]; w.run('park'); self.assertEqual(w.moved, ['arm', F.TRUCK])

    def test_what_stops_taking_the_dock_away(self):
        for p, k, t in ((F.CONNECTOR, 'OtherConnector', 'A truck is docked'), (F.ENGINE, 'Inventory.item', 'coal in the red engine'), (F.BARREL, 'Items[0]', 'barrel')):
            w = docked(); w.holds.add((p, k)); self.refused(w, 'dock_off', t)

    def test_grass_that_crept_under_the_pipe_becomes_earth_again(self):
        w = docked(); [w.set((x, 66, 4889), 'minecraft:grass_block' if x > -1082 else 'minecraft:stone') for x in range(-1095, -1065)]; w.run('dock_off'); self.assertEqual({w.get((x, 66, 4889)) for x in range(-1081, -1065)}, {'minecraft:dirt'}); self.assertEqual({w.get((x, 66, 4889)) for x in range(-1095, -1081)}, {'minecraft:stone'})

    def test_the_owners_own_blocks_stay(self):
        w = docked(); mine = [(-1097, 70, 4890), (-1096, 67, 4889), (-1070, 71, 4893)]; [w.set(p, F.PIPE) for p in mine]; w.set((-1089, 70, 4890), F.PIPE); w.run('dock_off'); self.assertEqual([w.get(p) for p in mine], 3 * [F.PIPE])
        w.told.clear(); w.run('undo'); self.assertTrue(any('Something of yours is in the window of the north-east tower (at -1089 70 4890)' in t for t in w.told)); self.assertEqual([w.get(F.corner(n)) == F.TANK for n in F.TOWERS], [False, True, False, False])
        self.assertEqual(w.get((-1089, 70, 4890)), F.PIPE)

    def test_zip_is_what_the_generator_writes(self):
        with zipfile.ZipFile(F.ZIP) as z: self.assertEqual({n: z.read(n).decode() for n in z.namelist()}, F.pack())

    def test_pack_is_quiet_until_a_command_is_typed(self):
        for n in F.pack():
            if n != 'pack.mcmeta': p = n.split('/'); self.assertEqual(p[:2], ['data', 'fuel']); self.assertIn(p[2], G.QUIET)
        for name, l in F.files().items():
            for c in l:
                self.assertNotRegex(c, r'\b(forceload|summon|give|op|kill|datapack|reload)\b', name)
                if 'schedule' in c: self.assertRegex(c, r'^schedule (function fuel:(start/[2-6] 4t|level/again 2s)|clear fuel:start/[2-6])$')      # nothing of it goes on for longer than two seconds
                if ' say ' in ' ' + c: self.assertLessEqual(len(c.split('say ', 1)[1]), 256, name)      # the game leaves out the whole function when a /say is longer
                for q in re.findall(r'function fuel:([a-z0-9_/]+)', c): self.assertTrue(q in F.files() or 'tellraw' in c, (name, q))

    def test_every_message_names_a_command_that_exists(self):
        for t in {q for l in F.files().values() for c in l for q in re.findall(r'/function fuel:([a-z_]+)', c)}: self.assertIn(t, F.files())


if __name__ == '__main__': unittest.main()
