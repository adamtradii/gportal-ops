#!/usr/bin/env python3
"""Tests of the oil pack (no server, no network, no copy of the world, about a minute).   Run: python3 scripts/test_oil_pack.py

The commands of the pack are carried out in a small model of the game: the land is what the pack itself has on record, the building tool sets the station from its own file with the one habit that matters (it passes over a
block that stands there already and gives it none of its data), the game can stop or lose power at any moment. So a wrong place, a wrong order or something that the undo forgets shows up here. How pumps, engine and fuel
behave can only be seen on a test server: docs/airbase/OIL.md."""
import copy
import functools
import hashlib
import json
import os
import random
import re
import sys
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'oil')]
import datapack_guard as G  # noqa: E402
import oil_site as O  # noqa: E402

FIRST = '00ad917937d23efdaa68d4464d18ad6914fca129501606528b58a314196a4f10'          # the file of the kit since the night of 2026-12-24 to 25
NEXT = 'bb61b8086f9bf4162fcae862a77f9cef72d915d8f7195ff940e9e0aeadc50db8'           # what the generator writes now: takes its place at a later stop
AIR, PIPE, BEAM = O.AIR, O.PIPE, 'create:stationary_contraption'
TAGS = O.tags()


def functions(path):
    with zipfile.ZipFile(path) as z: return {n.split('/')[-1][:-11]: z.read(n).decode().rstrip('\n').split('\n') for n in z.namelist() if n.endswith('.mcfunction')}


FILES, KIT = O.files(), functions(O.ZIP)
CELLS = {**O.OLD, **O.SHELL, **O.LEAF}
TOWER = {(-1096, 70, 4891): 'minecraft:white_concrete', (-1088, 70, 4891): 'minecraft:white_concrete'}
WATCH = {**O.ALIEN, **{c: 'minecraft:spruce_log' for c in ((-1117, 70, 4747), (-1113, 70, 4743), (-1115, 81, 4745))}}                                    # blocks of the houses next door (the first version asked about the watchtower only)
MACHINES = {O.bid(s) for s in O.STN.values() if not O.bid(s).startswith('minecraft:')} | {'minecraft:spruce_wall_sign', 'minecraft:barrel'}
CORE = {c for c, s in O.STN.items() if O.bid(s) in ('createdieselgenerators:pumpjack_bearing_b', 'createdieselgenerators:pumpjack_head', 'create:linear_chassis', 'create:radial_chassis')}
MOVING = CORE | {c for c in O.BEAM if O.bid(O.STN[c]) in ('minecraft:yellow_concrete', 'minecraft:black_concrete')}                                        # goes with the beam when the pump runs
CHUNKS = sorted({O.chunk(c) for c in CELLS})
HALL = (-1103, 72, 4731)                                                               # an empty place inside the station


# ======================================================================================================================== what the commands write between { }
def snbt(t):
    i = 0

    def val():
        nonlocal i
        if t[i] == '{':
            i += 1; o = {}
            while t[i] != '}':
                k = re.compile(r'[\w.]+').match(t, i); i = k.end() + 1; o[k[0]] = val(); i += t[i] == ','
            i += 1; return o
        if t[i] == '[':
            i += 3 if t[i + 1:i + 3] == 'I;' else 1; o = []
            while t[i] != ']': o.append(val()); i += t[i] == ','
            i += 1; return o
        if t[i] in '"\'':
            q = t[i]; j = i + 1
            while t[j] != q: j += 2 if t[j] == '\\' else 1
            s = t[i + 1:j].replace('\\' + q, q); i = j + 1; return s
        m = re.compile(r'[^,}\]]+').match(t, i); i = m.end(); w = m[0]
        return float(re.sub('[bsldf]$', '', w)) if re.fullmatch(r'-?[\d.]+[bsldf]?', w) else w
    return val()


def fits(want, have):
    if isinstance(want, dict): return isinstance(have, dict) and all(k in have and fits(v, have[k]) for k, v in want.items())
    if isinstance(want, list): return isinstance(have, list) and all(any(fits(a, b) for b in have) for a in want)
    return want == have


def path_of(text):
    """a.b, a[0] or {a:1b} -> a function that finds this part of a record; None = nothing there"""
    if text.startswith('{'): want = snbt(text); return lambda root: root if root is not None and fits(want, root) else None
    keys = re.findall(r'([^.\[]+)(?:\[(\d+)\])?', text)

    def find(root):
        for k, n in keys:
            root = root.get(k) if isinstance(root, dict) else None
            if n and root is not None: root = root[int(n)] if int(n) < len(root) else None
            if root is None: return None
        return root
    return find


def file_data(c):
    """the data of a block as the building tool writes it from the station's file"""
    d = snbt(O.snbt({k: v for k, v in O.DATA[c].items() if k not in ('back_text', 'blueprintDataProvider', 'front_text')}))
    if 'front_text' in O.DATA[c]: d['front_text'] = {'messages': [json.dumps(json.loads(q)['text']) for q in O.DATA[c]['front_text']['messages']]}
    return d


@functools.lru_cache(None)
def of_tag(kind, tag):
    """does the game's or the pack's list hold this block?"""
    if tag.startswith('oil:'): return any(of_tag(kind, v[1:]) if v[0] == '#' else kind == v for v in (q if isinstance(q, str) else q['id'] for q in json.loads(TAGS['block/' + tag[4:]])['values']))
    n = tag[10:]
    return kind.endswith({'leaves': '_leaves', 'saplings': '_sapling'}.get(n, '_ore')) if n != 'flowers' else kind[10:] in ('dandelion', 'poppy', 'azure_bluet', 'oxeye_daisy', 'cornflower') or kind.endswith('_tulip')


# ======================================================================================================================== each command is read once and becomes a function of (game, who, where). An unknown one is an error
class Back(Exception):
    pass


@functools.lru_cache(None)
def line(text):
    w = re.findall(r'(?:"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|[^\s"\'])+', text); k = w.pop(0)
    if k == 'execute': return execute(w)
    if k == 'say': return lambda g, me, at: g.told.append(text[4:].replace('@s', me['name'] if me else '@s'))
    if k == 'function':
        n = w[0][4:]
        if w[1:2] == ['with']: find = path_of(w[4]); return lambda g, me, at: g.run(n, me, at, find(g.store.get(w[3], {})))
        fixed = snbt(w[1]) if len(w) == 2 else None; return lambda g, me, at: g.run(n, me, at, fixed)
    if k == 'return':
        go = line(' '.join(w[1:])) if w[0] == 'run' else lambda g, me, at: 0

        def back(g, me, at): raise Back(go(g, me, at))
        return back
    if k == 'setblock': c = tuple(map(int, w[:3])); return lambda g, me, at: g.set(c, w[3])
    if k == 'fill':
        a, b = [int(q) for q in w[:3]], [int(q) for q in w[3:6]]; assert all(p <= q for p, q in zip(a, b)); cells = [(x, y, z) for y in range(a[1], b[1] + 1) for z in range(a[2], b[2] + 1) for x in range(a[0], b[0] + 1)]; assert len(cells) <= 32768
        what, only = w[6], w[8] if len(w) > 7 else None; assert len(w) == 7 or w[7] == 'replace'

        def fill(g, me, at):
            for c in cells:
                if only is None or g.test(c, only): g.set(c, what)
        return fill
    if k == 'scoreboard': return score(w)
    if k == 'data': return record(w)
    if k == 'schedule':
        if w[0] == 'clear': return lambda g, me, at: g.later.pop(w[1], None)
        assert w[3] == 'replace'; return lambda g, me, at: g.later.__setitem__(w[1], g.t + int(w[2][:-1]))
    if k == 'forceload':
        c = int(w[1]) >> 4, int(w[2]) >> 4
        if w[0] == 'remove': return lambda g, me, at: g.forced.pop(c, None)

        def hold(g, me, at): new = c not in g.forced; g.forced.setdefault(c, g.t); return int(new)
        return hold
    if k == 'time': return lambda g, me, at: g.t
    if k == 'tag': return lambda g, me, at: [getattr(e['tags'], 'add' if w[1] == 'add' else 'discard')(w[2]) for e in g.who(w[0], me)] and None
    if k == 'kill': return lambda g, me, at: [g.live.remove(e) for e in g.who(w[0], me)] and None
    if k == 'tp': return lambda g, me, at: [e.__setitem__('at', [float(q) for q in w[1:4]]) for e in g.who(w[0], me)] and None
    assert k == 'structurize' and w[0] == 'paste' and w[4:8] == [O.PACK, O.FILE, 'R180', 'true'] and (int(w[1]), int(w[3])) == (O.ANCHOR[0], O.ANCHOR[2]) and int(w[2]) in (1000, O.ANCHOR[1]), text

    def paste(g, me, at):
        if not g.file or not g.who(w[8], me): return 0
        if w[2] != '1000': g.tool = g.t + 3
        return 1
    return paste


def question(w):
    """one question after if or unless, from the front of the list of words"""
    k = w.pop(0)
    if k == 'block':
        x, y, z, want = [w.pop(0) for _ in range(4)]
        if x == '~': return lambda g, me, at: g.test(at, want)
        c = int(x), int(y), int(z); return lambda g, me, at: g.test(c, want)
    if k == 'data' and w[0] == 'storage': _, n, path = [w.pop(0) for _ in range(3)]; find = path_of(path); return lambda g, me, at: find(g.store.get(n, {})) is not None
    if k == 'data': _, x, y, z, path = [w.pop(0) for _ in range(5)]; c = int(x), int(y), int(z); find = path_of(path); return lambda g, me, at: find(g.data.get(c)) is not None
    if k == 'score':
        n, o, _, r = [w.pop(0) for _ in range(4)]; a, _, z = r.partition('..'); lo, hi = (float(a or '-inf'), float(z or 'inf')) if '..' in r else (float(r), float(r))
        return lambda g, me, at: n in g.s.get(o, {}) and lo <= g.s[o][n] <= hi
    if k == 'entity': sel = w.pop(0); return lambda g, me, at: bool(g.who(sel, me))
    if k == 'loaded': c = tuple(int(w.pop(0)) for _ in range(3)); return lambda g, me, at: g.loaded(c)
    assert k == 'dimension', k; d = w.pop(0); return lambda g, me, at: g.world == d


def execute(w):
    k = w.pop(0)
    if k == 'run': return line(' '.join(w))
    if k in ('if', 'unless'): ask = question(w); go = execute(w); yes = k == 'if'; return lambda g, me, at: go(g, me, at) if ask(g, me, at) == yes else 0
    if k == 'store':
        how, kind = w.pop(0), w.pop(0)
        if kind == 'score':
            n, o = w.pop(0), w.pop(0); go = execute(w)

            def put(g, me, at): v = go(g, me, at) or 0; g.s[o][n] = int(v > 0) if how == 'success' else v
            return put
        n, path, _, _ = [w.pop(0) for _ in range(4)]; go = execute(w); a, b = path.split('.')

        def keep(g, me, at): v = go(g, me, at); g.store.setdefault(n, {}).setdefault(a, {})[b] = v
        return keep
    if k == 'as': sel = w.pop(0); go = execute(w); return lambda g, me, at: [go(g, e, at) for e in g.who(sel, me)] and None
    if k == 'positioned':
        p = [float(w.pop(0)) for _ in range(3)]; c = tuple(int(q // 1) for q in p)
        if w[0] != 'in_sub_level': go = execute(w); return lambda g, me, at: go(g, me, c)
        assert w[:8] == ['in_sub_level', '@e[distance=..150]', 'unless', 'block', '~', '~', '~', AIR], w; go = execute(w[8:])
        return lambda g, me, at: [go(g, me, c) for v in g.vehicles if c in v['blocks'] and sum((a - b) ** 2 for a, b in zip(v['middle'], p)) <= 22500] and None
    assert k == 'centered_in_sub_level', k; r = {a: [float(q) for q in b.split('..')] for a, b in (q.split('=') for q in w.pop(0)[3:-1].split(','))}; go = execute(w)
    return lambda g, me, at: [go(g, me, at) for v in g.vehicles if all(r[k][0] <= q <= r[k][1] for k, q in zip('xyz', v['middle']))] and None


def score(w):
    if w[0] == 'objectives': return (lambda g, me, at: g.s.setdefault(w[2], {})) if w[1] == 'add' else (lambda g, me, at: g.s.pop(w[2], None))
    op, n, o = w[1:4]
    if op == 'get': return lambda g, me, at: g.s[o].get(n, 0)
    if op == 'operation':
        f = {'=': lambda a, b: b, '-=': lambda a, b: a - b, '+=': lambda a, b: a + b, '%=': lambda a, b: a % b}[w[4]]
        return lambda g, me, at: g.s[o].__setitem__(n, f(g.s[o].get(n, 0), g.s[o].get(w[5], 0)))
    v = int(w[4]) * (-1 if op == 'remove' else 1)
    if op == 'set': return lambda g, me, at: g.s[o].__setitem__(n, v) if o in g.s else None
    return lambda g, me, at: g.s[o].__setitem__(n, g.s[o].get(n, 0) + v) if o in g.s else None


def record(w):
    if w[:2] == ['remove', 'block']: c = tuple(map(int, w[2:5])); return lambda g, me, at: g.data.get(c, {}).pop(w[5], None)
    op, _, n, path = w[:4]
    if op == 'remove':
        if path.endswith('[0]'): return lambda g, me, at: g.store.get(n, {}).get(path[:-3], [0]).pop(0)
        return lambda g, me, at: g.store.get(n, {}).pop(path, None)
    assert op == 'modify'; keys = path.split('.'); what = snbt(w[6]) if w[5] == 'value' else None; find = None if w[5] == 'value' else path_of(w[8])

    def new(g, me, at):
        v = copy.deepcopy(find(g.store.get(w[7], {})) if find else what); d = g.store.setdefault(n, {})
        for k in keys[:-1]: d = d.setdefault(k, {})
        if w[4] == 'append': d.setdefault(keys[-1], []).append(v)
        else: d[keys[-1]] = v
    return new


@functools.lru_cache(None)
def chosen(sel):
    """a selector -> (its letter, its questions about one living thing)"""
    a, _, r = sel.partition('['); q = [tuple(k.split('=', 1)) for k in r.rstrip(']').split(',') if k]; box = {k: float(v) for k, v in q if k in ('x', 'y', 'z', 'dx', 'dy', 'dz')}; ask = []
    for k, v in q:
        if k == 'type':
            no, v = v[0] == '!', v.lstrip('!'); kinds = {z if isinstance(z, str) else z['id'] for z in json.loads(TAGS['entity_type/' + v[5:]])['values']} if v[0] == '#' else {v}; ask.append(lambda e, no=no, kinds=kinds: (e['type'] in kinds) != no)
        elif k == 'tag': ask.append(lambda e, v=v: v in e['tags'])
        elif k == 'gamemode': ask.append(lambda e, v=v: e.get('mode') != v.lstrip('!'))
        else: assert k == 'limit' or k in box, sel
    if box: ask.append(lambda e: all(box[k] <= p < box[k] + box['d' + k] + 1 for k, p in zip('xyz', e['at'])))
    return a, ask


# ======================================================================================================================== the model of the game
class Game:
    script = True                                                                      # oil_start.js is on the server: the pump starts by itself
    file = True                                                                        # the building pack has the station
    world = 'minecraft:overworld'
    spoil = frozenset()                                                                # places where the building tool forgets the data

    def __init__(self, files=None):
        self.F = files or FILES; self.b = {**CELLS, **TOWER, **WATCH}; self.data = {}; self.store = {}; self.s = {}; self.forced = {}; self.later = {}; self.told = []; self.t = 100; self.tool = None
        self.player = {'type': 'minecraft:player', 'at': [-1122.5, 70., 4760.5], 'tags': set(), 'name': 'Tester', 'mode': 'survival'}; self.live = [self.player]; self.vehicles = []

    def twin(self): g = copy.copy(self); g.__dict__.update({k: copy.deepcopy(v) for k, v in self.__dict__.items() if k not in ('F', 'player', 'live')}); g.live, g.player = copy.deepcopy((self.live, self.player)); return g
    def loaded(self, c): return self.t - self.forced.get((c[0] >> 4, c[2] >> 4), 10 ** 9) >= 1
    def kind(self, c): return O.bid(self.b.get(c, 'minecraft:stone'))
    def test(self, c, want): have = self.kind(c); return of_tag(have, want[1:]) if want[0] == '#' else have == O.bid(want)
    def who(self, sel, me): a, ask = chosen(sel); return [e for e in ([me] if a == '@s' else list(self.live)) if e is not None and (a != '@a' or e['type'] == 'minecraft:player') and all(q(e) for q in ask)]

    def set(self, c, what):
        m = re.fullmatch(r'([^\[{]+(?:\[[^\]]*\])?)(\{.*\})?', what); assert self.loaded(c), ('the land is not loaded', c, what)
        if self.b.get(c) != m[1]:
            if c == O.BEARING and self.kind(c).endswith('pumpjack_bearing'):                 # a bearing that goes puts its beam back as blocks
                for e in [e for e in self.live if e['type'] == BEAM]: self.live.remove(e); self.b.update({q: O.STN[q] for q in MOVING})
            self.b[c] = m[1]; self.data.pop(c, None)
            if O.bid(m[1]) in MACHINES: self.data[c] = {}
        if m[2]: self.data[c] = snbt(m[2])

    def paste(self):
        for c, s in O.STN.items():
            if self.b.get(c) == s: continue                                            # the habit of the building tool
            self.b[c] = s; self.data.pop(c, None)
            if O.bid(s) in MACHINES or c in O.DATA: self.data[c] = file_data(c) if c in O.DATA and c not in self.spoil else {}
        if self.script and not any(e['type'] == BEAM for e in self.live):              # the pump starts: its beam is one moving thing now
            self.live.append({'type': BEAM, 'at': [q + .5 for q in O.BEARING], 'tags': set(), 'name': 'Stationary Contraption'}); self.data[O.BEARING] = {'Running': 1.}
            for c in MOVING: self.b[c] = AIR; self.data.pop(c, None)

    def run(self, n, me=None, at=None, args=None):
        if n not in self.F: return 0                                                   # a function that did not load does nothing
        try:
            for l in self.F[n]:
                if not l or l[0] == '#': continue
                if l[0] == '$': l = re.sub(r'\$\((\w+)\)', lambda m: '%d' % args[m[1]] if isinstance(args[m[1]], (int, float)) else args[m[1]], l[1:])
                line(l)(self, me, at)
        except Back as e: return e.args[0]
        return 0

    def tick(self, n=1):
        for _ in range(n):
            self.t += 1
            for k in [k for k, t in self.later.items() if t <= self.t]: del self.later[k]; self.run(k[4:])
            if self.tool and self.t >= self.tool: self.tool = None; self.paste()

    def types(self, what, ticks=6000):
        """the player types it, then the game goes on until nothing is left to do. What was said"""
        n = len(self.told); self.run(what[4:], self.player if self.player in self.live else None, (-1122, 70, 4760))
        while ticks and (self.later or self.tool): self.tick(); ticks -= 1
        return self.told[n:]

    def begins(self, what, ticks): self.run(what[4:], self.player, (-1122, 70, 4760)); self.tick(ticks)
    def off(self):
        self.later = {}; self.tool = None; self.t += 100; self.forced = {c: 0 for c in self.forced}
        if not self.kind(O.BEARING).endswith('pumpjack_bearing'): self.live = [e for e in self.live if e['type'] != BEAM]                 # a beam without its bearing goes by itself (Create, ControlledContraptionEntity)
    def twice(self): self.types('oil:undo'); return self.types('oil:undo')
    def disk(self): return copy.deepcopy((self.b, self.data, self.store, self.s, self.forced))


DONE, NOTHING, GONE, STOP = 'Done. The oil station stands', 'All is there and as planned. Nothing to do.', 'are as they were', 'STOPPED, nothing was changed'


class T(unittest.TestCase):
    def stands(self, g, but=()):
        bad = [(c, g.b.get(c), s) for c, s in O.NEW.items() if c not in O.BEAM and c not in but and O.bid(g.b[c]) != O.bid(s)]; self.assertEqual(bad[:4], [])
        self.assertEqual([c for c, w in O.WANT.items() if g.kind(c) == O.bid(O.STN[c]) and not fits(snbt(w), g.data.get(c, {}))], []); self.assertEqual(sorted(g.forced), O.RUNS)
        self.assertEqual(sum(e['type'] == BEAM for e in g.live), 1); self.assertEqual(g.s, {})

    def bare(self, g, but=()):
        self.assertEqual([(c, s, g.b[c]) for c, s in {**CELLS, **WATCH}.items() if g.b[c] != s and c not in but][:4], []); self.assertEqual(set(g.b) - set(CELLS) - set(WATCH) - set(TOWER), set())
        self.assertEqual((g.forced, g.s, {k: v for k, v in g.store.items() if v}, g.later, [e['type'] for e in g.live if e['type'] == BEAM]), ({}, {}, {}, {}, []))

    def says(self, lines, *want):
        for w in want: self.assertTrue(any(w in l for l in lines), (w, lines))

    def built(self, files=None): g = Game(files); self.says(g.types('oil:start'), DONE); return g

    def refuses(self, g, what, *words):
        """the line is typed: it says these words, and not one block and nothing on record is different"""
        a = copy.deepcopy((g.b, g.data, {k: v for k, v in g.store.items() if v})); self.says(g.types(what), *words); self.assertEqual((g.b, g.data, {k: v for k, v in g.store.items() if v}), a); self.assertEqual((g.s, g.later), ({}, {}))

    # ---- the file
    def test_the_generator_writes_the_file(self):
        P = O.pack(); have = hashlib.sha256(O.zipped(P)).hexdigest()
        with zipfile.ZipFile(O.ZIP) as z: kit = {n: z.read(n).decode() for n in z.namelist()}
        with open(O.ZIP, 'rb') as f: raw = f.read()
        self.assertIn(hashlib.sha256(raw).hexdigest(), (FIRST, NEXT))
        if have != NEXT: self.assertNotEqual(O.zipped(kit), raw, 'the generator writes another pack than the one that was tested: %s' % have)     # or this machine packs the same texts into other bytes: then it cannot pack the kit's file again either
        if hashlib.sha256(raw).hexdigest() == NEXT: self.assertEqual(P, kit)

    def test_the_guard_takes_it_and_it_does_nothing_by_itself(self):
        with zipfile.ZipFile(O.ZIP) as z: self.assertFalse([n for n in z.namelist() if '/tags/function/' in n])
        self.assertFalse([n for n in O.pack() if '/tags/function/' in n]); i = G.inspect_zip(O.ZIP, 'oil_pack.zip'); self.assertEqual(G.start_command(i['functions']), '/function oil:start'); self.assertFalse(G.acts_by_itself(i['names'], 'oil'))

    def test_every_line_of_chat_is_short_enough(self):                                 # one of more than 256 characters makes the game leave out the whole function
        for F in (FILES, KIT):
            for n, ls in F.items():
                for m in filter(None, (re.search(r'(?:^\$?|run )say (.*)$', l) for l in ls)): self.assertLessEqual(len(re.sub(r'\$\(\w+\)', '-11065', m[1])), 256, n)
            self.assertEqual({q for ls in F.values() for l in ls for q in re.findall(r'function oil:(\w+)', l)} - set(F), set())

    def test_the_pipes(self):
        self.assertEqual((len(O.WAY['diesel'][0]), len(O.WAY['gasoline'][0]), len(O.ENDS)), (176, 177, 47)); self.assertEqual([w[0][-1] for w in O.WAY.values()], [(-1100, 67, 4895), (-1100, 65, 4895)])
        self.assertTrue(all(O.natural(O.OLD[c]) for c in O.MINE)); self.assertTrue(all(c[1] in (65, 66, 67) for c in O.MINE))

    def test_the_undo_takes_no_place_away_that_it_has_not_looked_at(self):
        looked = {tuple(map(int, m)) for n, ls in FILES.items() if n.startswith('ulook') for l in ls for m in re.findall(r'unless block (-?\d+) (\d+) (-?\d+) ', l)}; taken = set()
        for n, ls in FILES.items():
            for m in (re.match(r'(?:setblock|fill) (-?\d+) (\d+) (-?\d+) (?:(-?\d+) (\d+) (-?\d+) )?(?!.* replace )', l) for l in ls if n.startswith(('uclear', 'uwet', 'udrive', 'uback'))):
                if m: a = [int(q) for q in m.groups()[:3]]; b = [int(q) for q in m.groups()[3:]] if m[4] else a; taken |= {(x, y, z) for x in range(a[0], b[0] + 1) for y in range(a[1], b[1] + 1) for z in range(a[2], b[2] + 1)}
        self.assertGreater(len(taken), 10000); self.assertEqual(sorted(taken - looked), [])

    # ---- there and back
    def test_build_type_again_and_take_away(self):
        g = Game(); r = g.types('oil:start'); self.says(r, DONE, 'Self-check passed: 1776 blocks', '/function fuel:start', '/save-all flush'); self.stands(g); self.assertEqual(g.b[O.WARM], PIPE); self.refuses(g, 'oil:start', NOTHING); self.stands(g)
        b = dict(g.b); self.says(g.types('oil:undo'), 'Are you sure?'); self.assertEqual(g.b, b); self.says(g.types('oil:undo'), GONE); self.bare(g); self.says(g.types('oil:undo'), 'nothing to take away')

    def test_the_file_of_the_kit_and_the_change_to_the_next_one(self):
        g = self.built(KIT); self.stands(g); self.says(g.types('oil:start'), NOTHING); a = g.twin(); self.says(a.twice(), GONE); self.bare(a)
        g.F = FILES; g.off(); self.refuses(g, 'oil:start', NOTHING); self.says(g.types('oil:again'), DONE); self.stands(g); self.says(g.twice(), GONE); self.bare(g)

    def test_the_pump_does_not_start_by_itself(self):
        g = Game(); g.script = False; self.says(g.types('oil:start'), 'right-click the big bearing at -1106 75 4724'); self.says(g.types('oil:start'), NOTHING); g.twice(); self.bare(g)

    def test_the_meadow_has_changed_a_little_since(self):
        g = Game(); rnd = random.Random(5); own = {c: AIR for c in rnd.sample([c for c, s in O.OLD.items() if c[1] > 69 and O.short(s) in ('short_grass', 'fern', 'fir_leaves', 'biomesoplenty:fir_leaves')], 40)}
        own.update({c: 'minecraft:poppy' for c in [c for c, s in O.OLD.items() if s == AIR and O.short(O.OLD.get((c[0], c[1] - 1, c[2]), '')) == 'grass_block'][:12]})
        g.b.update(own); b = dict(g.b); self.says(g.types('oil:start'), DONE); g.twice(); self.assertEqual([(c, b[c], g.b[c]) for c in b if g.b[c] != b[c]][:4], [])

    # ---- what stops it before the first block
    def test_something_of_the_owner_stands_there(self):
        for c, s in (((-1110, 73, 4725), 'minecraft:chest'), ((-1119, 67, 4800), 'minecraft:stone_bricks'), ((-1126, 69, 4738), 'create:brass_casing'), ((-1098, 67, 4895), 'minecraft:oak_planks'), ((-1123, 73, 4728), 'minecraft:barrel')):
            g = Game(); g.b[c] = s; self.refuses(g, 'oil:start', 'Something of yours stands at %d %d %d.' % c, STOP); self.assertEqual(g.forced, {})
        g = Game(); g.live.append({'type': 'minecraft:item_frame', 'at': [-1110.5, 74., 4725.5], 'tags': set(), 'name': 'Item Frame'}); self.refuses(g, 'oil:start', 'On the site stands: Item Frame.', STOP)
        g = Game(); g.b.update({(x, 73, 4722): 'minecraft:oak_planks' for x in range(-1112, -1104)}); r = g.types('oil:start'); self.assertEqual(sum('Something of yours' in l for l in r), 6); self.says(r, 'more such places than the six', STOP)

    def test_a_vehicle_is_seen_by_its_blocks(self):
        def cuboid(x, y, z): return {(i, j, k) for i in range(x[0], x[1] + 1) for j in range(y[0], y[1] + 1) for k in range(z[0], z[1] + 1)}
        for name, blocks in (('a car on the meadow', cuboid((-1113, -1111), (74, 76), (4720, 4725))), ('a lorry with its middle outside', cuboid((-1102, -1080), (77, 79), (4724, 4726))), ('one in the way through the fence', cuboid((-1123, -1120), (70, 72), (4739, 4745))),
                             ('one in the air', cuboid((-1112, -1108), (80, 82), (4722, 4730)))):
            middle = tuple((min(c[i] for c in blocks) + max(c[i] for c in blocks) + 1) / 2 for i in range(3)); g = Game(); g.vehicles.append({'middle': middle, 'blocks': blocks})
            with self.subTest(name): self.refuses(g, 'oil:start', 'a vehicle stands on or over the site')
        g = Game(); g.vehicles.append({'middle': (-1085., 72., 4725.), 'blocks': cuboid((-1090, -1080), (71, 73), (4722, 4728))}); self.says(g.types('oil:start'), DONE)

    def test_the_houses_next_door_are_gone(self):
        for left in (1, 0):                                                            # one block of them is enough for the trial question; without any the pack does not trust its own eyes
            g = Game(); g.b.update({c: AIR for c in list(WATCH)[left:]}); b = dict(g.b); r = g.types('oil:start'); self.says(r, DONE if left else 'I could not look at everything. Send this line to Claude.')
            if left: self.stands(g); g.b[list(WATCH)[1]] = 'minecraft:chest'; b[list(WATCH)[1]] = 'minecraft:chest'; self.says(g.twice(), GONE)
            self.assertEqual(g.b, b)

    def test_somebody_stands_on_the_site(self):
        g = Game(); m = {'type': 'minecraft:player', 'at': [-1112.5, 74., 4725.5], 'tags': set(), 'name': 'Friend', 'mode': 'survival'}; cow = {'type': 'minecraft:cow', 'at': [-1105.5, 74., 4722.5], 'tags': set(), 'name': 'Cow'}; g.live += [m, cow]
        b = dict(g.b); self.says(g.types('oil:start', 600), 'Please step off the site'); self.assertEqual(g.b, b); m['at'][0] = -1140.; g.tick(3000); self.says(g.told, DONE); self.stands(g); self.assertLess(cow['at'][2], 4705)

    def test_wrong_place_nobody_no_station_in_the_building_pack(self):
        g = Game(); g.file = False; self.refuses(g, 'oil:start', 'the building pack on this server has no oil station yet'); self.bare(g)
        g = Game(); g.live = []; self.refuses(g, 'oil:start', 'a player has to type this in the game'); g = Game(); g.world = 'minecraft:the_nether'; self.refuses(g, 'oil:start', 'works in the normal world only')

    def test_typed_three_times_and_inner_functions(self):
        g = Game(); g.begins('oil:start', 9); g.begins('oil:start', 0); self.says(g.told, 'Already running.'); self.says(g.types('oil:start'), DONE); self.assertEqual(sum('Done. The' in l for l in g.told), 1)
        class Any(dict):
            def __missing__(self, k): return 0
        g = Game(); b = dict(g.b); g.s = {'oil': {}, 'oil_fl': {}}; [g.run(n, g.player, (0, 0, 0), Any()) for n in FILES if n not in ('start', 'undo', 'again', 'stop')]; self.assertEqual((g.b, g.told, g.forced), (b, [], {}))

    def test_a_function_that_did_not_load(self):
        """then nothing may happen as long as something of the owner stands there: once in the meadow, once in the finished station"""
        first = [n for n in FILES if re.fullmatch(r'eyes|look_\d+|veh_\d+|things|judge|trial|isthere|begin|odd|bare|kind|foreign|no_foreign|no_look', n)]; self.assertGreater(len(first), 30)
        for n in first: g = Game({k: v for k, v in FILES.items() if k != n}); g.b[-1110, 73, 4725] = 'minecraft:chest'; b = dict(g.b); g.types('oil:start', 900); self.assertEqual(g.b, b, n)
        full = self.built(); full.b[HALL] = 'minecraft:lantern'
        for n in [n for n in FILES if re.fullmatch(r'ueyes|ulook_\d+|ufull|veh_1|things|ujudge|uodd|ubare|kind|foreign|no_foreign|no_look', n)]:
            g = full.twin(); g.F = {k: v for k, v in FILES.items() if k != n}; b = dict(g.b); g.types('oil:undo', 900); g.types('oil:undo', 900); self.assertEqual(g.b, b, n)

    # ---- the finished station belongs to the owner: his things in it are his
    def test_typed_again_only_looks(self):
        """whatever stands in the finished station: the line says what is missing and changes nothing. A car at the pumps, somebody in the yard, a chest and a picture do not matter"""
        g = self.built(); g.b[HALL] = 'minecraft:barrel'; g.b[-1103, 70, 4731] = 'minecraft:chest'; g.player['at'] = [-1110.5, 70., 4735.5]; g.vehicles.append({'middle': (-1112., 71., 4736.), 'blocks': {(-1112, 71, 4736), (-1113, 71, 4736)}})
        g.live.append({'type': 'minecraft:item_frame', 'at': [-1105.5, 72., 4731.5], 'tags': set(), 'name': 'Item Frame'}); self.refuses(g, 'oil:start', NOTHING); self.assertFalse(any('Please step off' in l or 'yours' in l for l in g.told)); self.assertEqual(g.player['at'][0], -1110.5)
        for c in (O.WAY['diesel'][0][60], next(c for c, s in O.LAY.items() if O.bid(s) == 'minecraft:polished_deepslate_wall')): g.b[c] = AIR
        self.refuses(g, 'oil:start', 'I looked at everything: 2 places are not as I built them. I leave them as they are.'); c = next(c for c, s in O.LAY.items() if s == O.GRASS); g.b[c] = 'minecraft:dirt'; self.refuses(g, 'oil:start', ': 2 places')          # a sheep makes earth out of grass

    def test_undo_and_again_leave_the_owner_s_things_alone(self):
        full = self.built(); n = full.t
        for what in ('oil:again', 'oil:undo'):
            for c, s in ((HALL, 'minecraft:barrel'), (HALL, 'minecraft:lantern'), (HALL, 'minecraft:chest'), (HALL, PIPE), ((-1123, 73, 4728), 'minecraft:barrel'), ((-1119, 74, 4728), 'minecraft:chest'), ((-1122, 71, 4741), 'minecraft:spruce_door'),
                         (next(c for c, s in O.STN.items() if s == 'minecraft:white_concrete'), 'minecraft:barrel'), (O.WAY['gasoline'][0][50], 'minecraft:barrel')):
                g = full.twin(); g.b[c] = s; g.data[c] = {'Items': [{'id': 'minecraft:coal'}]}
                with self.subTest(what, place=c, block=s):
                    if what == 'oil:undo': g.types(what)
                    a = dict(g.b), copy.deepcopy(g.store); self.says(g.types(what), 'Something of yours stands at %d %d %d.' % c, 'STOPPED: something that is not from me'); self.assertEqual((g.b, g.store), a); self.assertEqual(g.data[c]['Items'][0]['id'], 'minecraft:coal')
        g = full.twin(); c = next(c for c, s in O.STN.items() if O.bid(s) == 'minecraft:barrel'); g.data[c] = {'Items': [{'id': 'minecraft:coal'}]}; self.says(g.twice(), 'There are things in the barrel at %d %d %d. Take them out first.' % c, 'STOPPED'); self.stands(g); self.assertGreater(g.t, n)

    def test_fuel_that_lies_about_stops_nothing(self):
        g = self.built(); g.b[HALL] = 'createdieselgenerators:diesel'; self.says(g.types('oil:again'), DONE); self.says(g.twice(), GONE); self.bare(g)

    def test_a_finished_station_with_something_missing(self):
        g = self.built(); lamp = next(c for c, s in O.STN.items() if O.bid(s) == 'minecraft:lantern'); g.b[lamp] = AIR
        self.refuses(g, 'oil:start', 'I looked at everything: 1 places are not as I built them. I leave them as they are. To put them back type /function oil:again.'); self.says(g.types('oil:again'), DONE); self.stands(g)
        for c in [c for c, s in O.STN.items() if s == 'minecraft:polished_deepslate' and c not in O.BEAM][:50]: g.b[c] = AIR
        self.refuses(g, 'oil:start', 'PROBLEM: 50 blocks of the finished station are missing', '/function oil:again'); self.says(g.types('oil:again'), DONE); self.stands(g)
        g.live = [g.player]; self.refuses(g, 'oil:start', 'the moving beam of the pump is gone'); self.says(g.types('oil:again'), DONE); self.stands(g); g.twice(); self.bare(g)

    # ---- the machines and their data
    def test_a_machine_without_its_data_is_set_anew(self):
        some = {next(c for c in O.WANT if k in O.STN[c]) for k in ('stockpile_switch', 'large_diesel_engine', 'brass_pipe', 'blaze_burner')}; g = Game(); g.spoil = some; r = g.types('oil:start'); self.says(r, 'machines that have not got their settings: 4.', 'has not the settings I gave it')
        self.assertFalse(any('Done. The' in l for l in r)); g.spoil = set(); self.says(g.types('oil:start'), DONE); self.stands(g); g.twice(); self.bare(g)
        g = Game(); g.spoil = set(O.START); self.says(g.types('oil:start'), 'have not got their settings: 1.'); g.spoil = set(); self.says(g.types('oil:start'), DONE); self.stands(g)

    def test_the_owner_sets_a_switch_differently(self):
        g = self.built(); c = next(c for c in O.WANT if 'stockpile_switch' in O.STN[c]); g.data[c]['OnAboveAmount'] = 128.; self.refuses(g, 'oil:start', 'Machines with other settings than I gave them: 1. I leave them as they are.'); self.says(g.types('oil:again'), DONE); self.stands(g)

    # ---- the server stops in the middle
    def test_stopped_anywhere_and_typed_again(self):
        n = self.built().t - 100
        for k in sorted({40, 100, 130, 146, 158, 170, 190, 210, 216, 226, n - 12, n - 6, n - 2}):
            g = Game(); g.begins('oil:start', k); g.off(); r = g.types('oil:start')
            with self.subTest(ticks=k): self.assertTrue(any(DONE in l or NOTHING in l for l in r), r[-1:]); self.stands(g); g.twice(); self.bare(g)

    def test_undo_stopped_anywhere_and_typed_again(self):
        full = self.built(); full.types('oil:undo'); g = full.twin(); g.types('oil:undo'); n = g.t - full.t
        for k in (40, 110, 124, 130, 136, 144, 150, 156, 160, 170, n - 20, n - 4):
            g = full.twin(); g.begins('oil:undo', k); g.off()
            with self.subTest(ticks=k): g.twice(); g.types('oil:undo'); self.bare(g)

    def test_a_power_cut_saves_the_land_in_part_and_loses_the_record(self):
        rnd = random.Random(8)

        def cut(g, before, part):                                                      # chunk by chunk the land as it is now or as it was; record, scores and forced chunks as they were; the beam may be lost
            keep = {c for c in CHUNKS if rnd.random() < part}; b, data, store, s, forced = copy.deepcopy(before)
            for c in b:
                if O.chunk(c) in keep: b[c] = g.b[c]; data.pop(c, None); data.update({c: g.data[c]} if c in g.data else {})
            lost = rnd.random() < .5; g.live = [e for e in g.live if e is g.player or not lost]; g.b, g.data, g.store, g.s, g.forced = b, data, store, s, forced; g.off()
        for k in (120, 134, 146, 160, 180, 200, 214, 220, 236, 400):
            g = Game(); d = g.disk(); g.begins('oil:start', k); cut(g, d, rnd.choice((1, .5))); r = g.types('oil:start')
            with self.subTest(start=k): self.says(r, DONE); self.stands(g); g.twice(); self.bare(g, O.ENDS)                                                                         # who laid the last pieces under the towers nobody knows any more: they stay
        full = self.built()
        for k in (120, 134, 144, 156, 170, 400):
            g = full.twin(); d = g.disk(); g.types('oil:undo'); g.begins('oil:undo', k); cut(g, d, .5)
            with self.subTest(undo=k): g.twice(); self.bare(g)

    # ---- the other side of the pipes
    def test_the_last_pieces_under_the_towers(self):
        g = Game(); g.b.update({c: PIPE for c in O.ENDS}); self.says(g.types('oil:start'), DONE); g.twice(); self.assertTrue(all(g.b[c] == PIPE for c in O.ENDS)); self.bare(g, O.ENDS)            # the fuel pack came first
        full = self.built(); g = full.twin(); g.b.update({c: 'create:fluid_tank' for c in TOWER}); g.twice(); self.assertTrue(all(g.b[c] == PIPE for c in O.ENDS)); self.bare(g, O.ENDS)       # the station came first, then the tanks


if __name__ == '__main__':
    unittest.main(verbosity=1)
