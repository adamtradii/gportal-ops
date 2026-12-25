#!/usr/bin/env python3
"""A small interpreter for data packs (commands of Minecraft 1.21.1), written from the game's command rules, not from the packs' own code. It plays the functions of a zip on a box of blocks, with ticks, schedules, scores,
storage, loaded chunks, players and other entities, and writes down everything a function says or does. A command or a word that it does not understand is an error or lands in `unknown`, never ignored in silence.
Liquids do not flow, machines do not run, nothing falls and nobody walks: that is what the lab farm is for (docs/minecolonies/LAB.md).  Used by the tests of the factory and the power station; helpers for a test: play.py"""
import collections, copy, json, math, re, sys, zipfile
import numpy as np
sys.setrecursionlimit(1000000)
AIR = ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air')


class PackError(Exception): pass


class NotLoaded(Exception): pass


class Ret(Exception):
    def __init__(self, v, ok): self.v, self.ok = v, ok


# ======================================================================================================================== blocks
def base(s): return s.split('[', 1)[0]
def props(s): return dict(q.split('=', 1) for q in s[s.index('[') + 1:s.rindex(']')].split(',') if q) if '[' in s else {}
def mk(name, pr): return name + ('[' + ','.join(k + '=' + pr[k] for k in sorted(pr)) + ']' if pr else '')


class Pal:
    """block states as small numbers, shared by all boxes that are compared"""
    def __init__(self): self.names, self.ix = [], {}; self.get('minecraft:air')

    def get(self, s):
        i = self.ix.get(s)
        if i is None: i = self.ix[s] = len(self.names); self.names.append(s)
        return i


class Vol:
    """blocks of a box: ids[y, z, x]; data of the blocks be {(x, y, z): {...}}"""
    def __init__(self, pal, box):
        self.pal, self.box, self.be = pal, tuple(box), {}; self.x0, self.y0, self.z0, self.x1, self.y1, self.z1 = self.box
        self.shape = (self.y1 - self.y0 + 1, self.z1 - self.z0 + 1, self.x1 - self.x0 + 1); self.ids = np.zeros(self.shape, np.int32)

    def copy(self): v = Vol(self.pal, self.box); v.ids, v.be = self.ids.copy(), dict(self.be); return v
    def inside(self, x, y, z): return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1 and self.z0 <= z <= self.z1
    def at(self, x, y, z): return self.pal.names[self.ids[y - self.y0, z - self.z0, x - self.x0]] if self.inside(x, y, z) else 'outside'
    def put(self, c, s): self.ids[c[1] - self.y0, c[2] - self.z0, c[0] - self.x0] = self.pal.get(s)

    def cut(self, x0, y0, z0, x1, y1, z1):
        return slice(max(y0 - self.y0, 0), max(y1 - self.y0 + 1, 0)), slice(max(z0 - self.z0, 0), max(z1 - self.z0 + 1, 0)), slice(max(x0 - self.x0, 0), max(x1 - self.x0 + 1, 0))

    def pos(self, m): j, k, i = np.nonzero(m); return list(zip((i + self.x0).tolist(), (j + self.y0).tolist(), (k + self.z0).tolist()))


# ======================================================================================================================== words and data
def ns(i): return i if ':' in i else 'minecraft:' + i


def split_words(s):
    """splits a command at spaces outside of brackets and quotes"""
    if '"' not in s and "'" not in s:                                            # the short way for most lines
        out, depth = [], 0
        for w in s.split(' '):
            if depth: out[-1] += ' ' + w
            elif w: out.append(w)
            depth += w.count('[') + w.count('{') - w.count(']') - w.count('}')
        return out
    out, cur, depth, q, i, n = [], [], 0, None, 0, len(s)
    while i < n:
        c = s[i]
        if q:
            cur.append(c)
            if c == '\\' and i + 1 < n: i += 1; cur.append(s[i])
            elif c == q: q = None
        elif c == ' ' and depth == 0:
            if cur: out.append(''.join(cur))
            cur = []
        else:
            cur.append(c)
            if c in '"\'': q = c
            elif c in '[{': depth += 1
            elif c in ']}': depth -= 1
        i += 1
    if cur: out.append(''.join(cur))
    return out


class _Sn:
    def __init__(self, s): self.s, self.i = s, 0

    def ws(self):
        while self.i < len(self.s) and self.s[self.i].isspace(): self.i += 1

    def val(self):
        self.ws(); c = self.s[self.i]
        if c == '{':
            self.i += 1; d = {}
            while True:
                self.ws()
                if self.s[self.i] == '}': self.i += 1; return d
                k = self.key(); self.ws(); assert self.s[self.i] == ':', 'SNBT : expected in ' + self.s[:80]; self.i += 1; d[k] = self.val(); self.ws()
                if self.s[self.i] == ',': self.i += 1
        if c == '[':
            self.i += 1; self.ws(); a = []
            if self.s[self.i:self.i + 2] in ('I;', 'B;', 'L;'): self.i += 2
            while True:
                self.ws()
                if self.s[self.i] == ']': self.i += 1; return a
                a.append(self.val()); self.ws()
                if self.s[self.i] == ',': self.i += 1
        if c in '"\'': return self.quoted()
        j = self.i
        while self.i < len(self.s) and self.s[self.i] not in ',]}: \n': self.i += 1
        t = self.s[j:self.i]
        if t in ('true', 'false'): return int(t == 'true')
        m = re.fullmatch(r'([-+]?\d+)([bBsSlL]?)', t)
        if m: return int(m.group(1))
        m = re.fullmatch(r'([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)([fFdD]?)', t); return float(m.group(1)) if m else t

    def quoted(self):
        q, o = self.s[self.i], []; self.i += 1
        while self.s[self.i] != q:
            if self.s[self.i] == '\\': self.i += 1
            o.append(self.s[self.i]); self.i += 1
        self.i += 1; return ''.join(o)

    def key(self):
        self.ws()
        if self.s[self.i] in '"\'': return self.quoted()
        j = self.i
        while self.s[self.i] not in ': \n': self.i += 1
        return self.s[j:self.i]


def snbt(s):
    p = _Sn(s); v = p.val(); p.ws()
    if p.i != len(s): raise PackError('SNBT rest: ' + s[p.i:p.i + 40])
    return v


def nbt_match(want, have):
    """the game's NbtUtils.compareNbt(want, have, true): every key of want is in have; lists: each wanted element is somewhere in the list"""
    if isinstance(want, dict): return isinstance(have, dict) and all(k in have and nbt_match(v, have[k]) for k, v in want.items())
    if isinstance(want, list): return isinstance(have, list) and (all(any(nbt_match(a, b) for b in have) for a in want) if want else not have)
    return want == have


def path_parts(p):
    """path of data -> [('k', key) | ('i', index) | ('a',) all | ('f', filter) | ('m', match of the root)]"""
    out, i = [], 0
    while i < len(p):
        c = p[i]
        if c == '.': i += 1
        elif c in '[{':
            j = _close(p, i); q = p[i + 1:j]; out.append(('m', snbt(p[i:j + 1])) if c == '{' else ('a',) if q == '' else ('f', snbt(q)) if q.startswith('{') else ('i', int(q))); i = j + 1
        elif c in '"\'': j = p.index(c, i + 1); out.append(('k', p[i + 1:j])); i = j + 1
        else:
            j = i
            while j < len(p) and p[j] not in '.[{': j += 1
            out.append(('k', p[i:j])); i = j
    return out


def _close(p, i):
    d = 0
    for j in range(i, len(p)):
        d += (p[j] in '[{') - (p[j] in ']}')
        if p[j] in ']}' and d == 0: return j
    raise PackError('path ' + p)


def in_range(v, r):
    if '..' not in r: return v == float(r)
    lo, hi = r.split('..'); return (not lo or v >= float(lo)) and (not hi or v <= float(hi))


def fmt(v): return str(int(v)) if isinstance(v, (int, float)) and float(v).is_integer() else str(v)


def text_of(t):
    if isinstance(t, list): return ''.join(map(text_of, t))
    return str(t.get('text', '')) + ''.join(text_of(q) for q in t.get('extra', [])) if isinstance(t, dict) else str(t)


# ======================================================================================================================== the pack
COMMANDS = set('advancement attribute bossbar clear clone damage data datapack difficulty effect enchant execute experience fill fillbiome forceload function gamemode gamerule give item kill loot particle place playsound return ride '
               'rotate say schedule scoreboard setblock spawnpoint spreadplayers stopsound summon tag team teleport tell tellraw time title tp weather worldborder xp colony structurize minecolonies sable'.split())


def line_error(l):
    """does the game's reader get through this line? (quotes, brackets, ranges, numbers of words, names of commands); None = fine. Lines with $ are only read when they run"""
    l = l.strip()
    if not l or l[0] in '#$': return None
    if l[0] == '/': return 'starts with /'
    try: a = split_words(l)
    except Exception as e: return 'words: %s' % e
    talk = l if a[0] == 'say' else l[l.index(' run say '):] if ' run say ' in l else ''; body = l[:len(l) - len(talk)]; d, q, i = 0, None, 0
    while i < len(body):
        c = body[i]
        if q:
            if c == '\\': i += 1
            elif c == q: q = None
        elif c in '"\'': q = c
        else: d += (c in '[{') - (c in ']}')
        i += 1
    if q or d: return 'a quote is not closed' if q else 'brackets do not match'
    for m in re.finditer(r'(?:matches |distance=|level=|[A-Za-z0-9_.-]+=)(-?\d+(?:\.\d+)?)\.\.(-?\d+(?:\.\d+)?)', body):
        if float(m.group(1)) > float(m.group(2)): return 'Min cannot be bigger than max: ' + m.group(0)
    while a and a[0] in ('execute', 'return') and 'run' in a: a = a[a.index('run') + 1:]
    if not a: return 'nothing after run'
    if a[0] not in COMMANDS: return 'no such command: ' + a[0]
    try:
        if a[0] in ('fill', 'setblock'):
            j = 7 if a[0] == 'fill' else 4
            if len(a) <= j: return 'too few words'
            for t in a[1:j]:
                if not re.fullmatch(r'~?-?\d*(\.\d+)?', t): return 'not a number: ' + t
            if '{' in a[j]: snbt(a[j][a[j].index('{'):])
            if a[j + 1:] and a[j + 1] not in ('replace', 'keep', 'destroy', 'hollow', 'outline'): return 'odd word at the end: ' + a[j + 1]
        if a[0] == 'tellraw': json.loads(l[l.index('tellraw ' + a[1]) + len('tellraw ' + a[1]):].strip())
        if a[0] == 'title' and a[2] in ('title', 'subtitle', 'actionbar'): json.loads(' '.join(a[3:]))
        if a[0] == 'data' and 'value' in a: snbt(' '.join(a[a.index('value') + 1:]))
        if a[0] == 'summon' and len(a) > 5: snbt(' '.join(a[5:]))
        if a[0] == 'schedule' and a[1] == 'function' and not re.fullmatch(r'\d+(\.\d+)?[tsd]?', a[3]): return 'time ' + a[3]
    except Exception as e: return '%s: %s' % (type(e).__name__, e)
    return None


class Pack:
    """fn = {name: lines}, tags = {kind: {name: ids}}, broken = functions that the game would not load"""
    def __init__(self, *zips):
        self.fn, self.tags, self.files, self._ct, self.broken, self.words = {}, collections.defaultdict(dict), {}, {}, {}, {}
        for path in zips:
            with zipfile.ZipFile(path) as z:
                for n in z.namelist():
                    b = self.files[n] = z.read(n); m = re.fullmatch(r'data/([^/]+)/function/(.+)\.mcfunction', n)
                    if m: self.fn[m.group(1) + ':' + m.group(2)] = b.decode('utf-8').replace('\r', '').split('\n')
                    m = re.fullmatch(r'data/([^/]+)/tags/(block|entity_type|function|item|fluid)/(.+)\.json', n)
                    if m: self.tags[m.group(2)].setdefault(m.group(1) + ':' + m.group(3), []).extend(v if isinstance(v, str) else v['id'] for v in json.loads(b)['values'])
        for f in list(self.fn):
            for i, l in enumerate(self.fn[f]):
                e = line_error(l)
                if e: self.broken[f] = (i + 1, e, l.strip()[:200]); break
        for f in self.broken: del self.fn[f]

    def tag(self, kind, name):
        """all ids of a tag, tags inside of tags are followed"""
        k = kind, name
        if k not in self._ct:
            out, seen, todo = set(), set(), [name]
            while todo:
                t = todo.pop()
                if t in seen: continue
                seen.add(t)
                if t not in self.tags[kind]: raise PackError('tag #%s (%s) is not in the pack' % (t, kind))
                for q in self.tags[kind][t]: todo.append(ns(q[1:])) if q.startswith('#') else out.add(ns(q))
            self._ct[k] = out
        return self._ct[k]


# ======================================================================================================================== the game
SIZE = {'minecraft:chicken': (.4, .7), 'minecraft:cow': (.9, 1.4), 'minecraft:sheep': (.9, 1.3), 'minecraft:pig': (.9, .9), 'minecraft:zombie': (.6, 1.95), 'minecraft:item': (.25, .25)}
WORDS_OF_IF = {'block': 4, 'entity': 1, 'loaded': 3, 'dimension': 1, 'function': 1}


class Ent:
    n = 0

    def __init__(self, type_, x, y, z, nbt=None, name=None, tags=(), player=False, gamemode='survival', dim='minecraft:overworld', what=''):
        Ent.n += 1; self.id, self.type, self.x, self.y, self.z, self.nbt, self.name, self.player, self.gamemode, self.dim, self.what = Ent.n, type_, float(x), float(y), float(z), nbt or {}, name or '#%d' % Ent.n, player, gamemode, dim, what
        self.tags = set(tags) | set(self.nbt.get('Tags', ())); self.alive = True; self.w, self.h = SIZE.get(type_, (.6, 1.8))

    def __repr__(self): return '%s %s (%.1f %.1f %.1f)' % (self.type, self.name, self.x, self.y, self.z)


class Vehicle:
    """an assembled vehicle of the mod Sable, standing straight: the places in the world that its blocks fill"""
    def __init__(self, cells): self.cells = set(cells); a = np.array(sorted(self.cells), float); self.pos = tuple((a.min(0) + a.max(0) + 1) / 2)


class Ctx:
    """who and where a command runs; veh = inside this vehicle's own blocks"""
    __slots__ = ('ent', 'x', 'y', 'z', 'dim', 'depth', 'veh')

    def __init__(self, ent=None, x=0., y=0., z=0., dim='minecraft:overworld', depth=0, veh=None): self.ent, self.x, self.y, self.z, self.dim, self.depth, self.veh = ent, x, y, z, dim, depth, veh

    def but(self, **k):
        c = Ctx(self.ent, self.x, self.y, self.z, self.dim, self.depth, self.veh)
        for a, v in k.items(): setattr(c, a, v)
        return c


class Server:
    """the box of blocks, the pack and the rest of the game that the commands can see. log = [(tick, kind, text)], err = what the game would complain about, unknown = what this program does not know"""
    def __init__(self, vol, pack, load_delay=20, view=10):
        self.v, self.p, self.pal, self.t, self.load_delay, self.view = vol, pack, vol.pal, 0, load_delay, view
        self.scores, self.obj, self.store, self.sched, self.forced, self.ents, self.veh, self.log = {}, set(), {}, [], {}, [], [], []          # sched = [(tick, order, function)], forced = {(cx, cz): tick when added}
        self.unknown, self.err, self.ncmd, self.tick_cmds, self.tick_cells, self.order = collections.Counter(), collections.Counter(), 0, 0, 0, 0
        self.on_step, self.fnstack, self._mask, self._npal, self._sel = None, [], {}, 0, {}

    def exchange(self, pack): self.p = pack; self._mask, self._npal, self._sel = {}, 0, {}          # another version of the pack, or one more

    def clone(self):
        """a second server in the same state, with an empty log"""
        q = copy.copy(self); q.v = self.v.copy(); q.v.be, q.store, q.ents = copy.deepcopy(self.v.be), copy.deepcopy(self.store), copy.deepcopy(self.ents); q.obj, q.scores, q.sched, q.forced, q.veh = set(self.obj), dict(self.scores), list(self.sched), dict(self.forced), list(self.veh)
        q.unknown, q.err, q.log, q.fnstack, q.on_step, q._mask, q._npal, q._sel = collections.Counter(), collections.Counter(), [], [], None, {}, 0, {}; return q

    def out(self, kind, text): self.log.append((self.t, kind, text))
    def here(self): return self.fnstack[-1] if self.fnstack else ''

    # ---------------------------------------------------------------- blocks
    def pred(self, f):
        """which kinds of the palette fit a question such as #hill:nat or minecraft:stone[axis=x]; data in { } is returned beside it"""
        if self._npal != len(self.pal.names): self._mask, self._npal = {}, len(self.pal.names)
        if f not in self._mask:
            s, nb = (f[:f.index('{')], snbt(f[f.index('{'):])) if '{' in f else (f, None); pr, b = props(s), base(s); ids = self.p.tag('block', ns(b[1:])) if b.startswith('#') else {ns(b)}
            self._mask[f] = np.array([base(n) in ids and all(props(n).get(k) == v for k, v in pr.items()) for n in self.pal.names], bool), nb
        return self._mask[f]

    def num(self, t, o): return o + (float(t[1:]) if len(t) > 1 else 0.) if t[0] == '~' else float(t)
    def bpos(self, c, a): return tuple(math.floor(self.num(t, o) + 1e-9) for t, o in zip(a, (c.x, c.y, c.z)))
    def vpos(self, c, a): return tuple(self.num(t, o) + (.5 if mid and t[0] != '~' and '.' not in t else 0.) for t, o, mid in zip(a, (c.x, c.y, c.z), (True, False, True)))          # whole numbers get .5 in x and z (the game's rule)
    def players(self): return [e for e in self.ents if e.player and e.alive]

    def loaded(self, x, z):
        c = (math.floor(x) >> 4, math.floor(z) >> 4)
        if c in self.forced and self.t - self.forced[c] >= self.load_delay: return True
        return any(e.dim == 'minecraft:overworld' and max(abs((math.floor(e.x) >> 4) - c[0]), abs((math.floor(e.z) >> 4) - c[1])) <= self.view for e in self.players())

    # ---------------------------------------------------------------- who is meant
    def parse_sel(self, s):
        args, cur, d, qt = [], '', 0, None
        for ch in s[3:-1]:
            if qt: qt = None if ch == qt else qt
            elif ch in '"\'': qt = ch
            else: d += (ch in '[{') - (ch in ']}')
            if ch == ',' and d == 0 and not qt: args.append(cur); cur = ''
            else: cur += ch
        opt = [tuple(q.strip() for q in a.split('=', 1)) for a in args + [cur] if a.strip()]; types = None
        for a, v in opt:
            if a == 'type' and v[0] != '!': t = self.p.tag('entity_type', ns(v[1:])) if v[0] == '#' else {ns(v)}; types = t if types is None else types & t
        return s[1], opt, dict(opt), types

    def select(self, c, s):
        if s[0] != '@': return [e for e in self.players() if e.name == s]
        if s not in self._sel: self._sel[s] = self.parse_sel(s)
        k, opt, o, types = self._sel[s]; E = ([c.ent] if c.ent and c.ent.alive else []) if k == 's' else self.players() if k in 'apr' else [e for e in self.ents if e.alive]
        if types is not None: E = [e for e in E if e.type in types]
        if not E: return []
        X, Y, Z = (float(o[a]) if a in o else v for a, v in (('x', c.x), ('y', c.y), ('z', c.z)))
        if any(a in o for a in ('dx', 'dy', 'dz')):                              # everything whose body touches the box
            v = [float(o.get(a, 0)) for a in ('dx', 'dy', 'dz')]; lo = [p + min(u, 0) for p, u in zip((X, Y, Z), v)]; hi = [p + max(u, 0) + 1 for p, u in zip((X, Y, Z), v)]
            E = [e for e in E if e.x - e.w / 2 < hi[0] and e.x + e.w / 2 > lo[0] and e.y < hi[1] and e.y + e.h > lo[1] and e.z - e.w / 2 < hi[2] and e.z + e.w / 2 > lo[2]]
        near = [a for a in ('dx', 'dy', 'dz', 'distance') if a in o] + ([a for a in 'xyz' if a in o] if k != 's' else []); E = [e for e in E if (e.dim == c.dim or not near) and (e.player or self.loaded(e.x, e.z))]; r = []          # who is no player is only found in loaded chunks
        for e in E:
            for a, v in opt:
                neg = v[:1] == '!'; u = v[1:] if neg else v
                if a in ('x', 'y', 'z', 'dx', 'dy', 'dz', 'limit', 'sort'): continue
                if a == 'type': t = e.type in self.p.tag('entity_type', ns(u[1:])) if u[0] == '#' else e.type == ns(u)
                elif a == 'tag': t = u in e.tags if u else not e.tags
                elif a == 'gamemode': t = e.player and e.gamemode == u
                elif a == 'name': t = e.name == u.strip('"\'')
                elif a == 'distance': t = in_range(math.dist((e.x, e.y, e.z), (X, Y, Z)), u)
                elif a == 'nbt': t = nbt_match(snbt(u), e.nbt)
                elif a == 'scores': t = all(sv is not None and in_range(sv, b.strip()) for q in u.strip('{}').split(',') for a_, b in [q.split('=')] for sv in [self.scores.get(('@%d' % e.id, a_.strip()))])
                elif a == 'predicate': t = False                                 # the packs only ask whether somebody sneaks: nobody does here (the rides have a model of their own, scripts/turbolift/play_rides.py)
                else: raise PackError('selector option ' + a)
                if t == neg: break
            else: r.append(e)
        so = o.get('sort', 'nearest' if k in 'pn' else '')
        if so in ('nearest', 'furthest'): r.sort(key=lambda e: math.dist((e.x, e.y, e.z), (X, Y, Z)), reverse=so == 'furthest')
        lim = int(o['limit']) if 'limit' in o else 1 if k in 'pnr' else None; return r[:lim]

    def holders(self, c, s): return sorted({k[0] for k in self.scores}) if s == '*' else ['@%d' % e.id for e in self.select(c, s)] if s[0] == '@' else [s]

    # ---------------------------------------------------------------- vehicles: `positioned x y z in_sub_level @e[distance=..150] unless block ~ ~ ~ minecraft:air` = has a vehicle a block here
    def awake(self, v): a = np.array(list(v.cells)); lo, hi = a.min(0) - 1, a.max(0) + 2; return all(self.loaded(x * 16, z * 16) for x in range(int(lo[0]) >> 4, (int(hi[0]) >> 4) + 1) for z in range(int(lo[2]) >> 4, (int(hi[2]) >> 4) + 1))          # it is in the world only when every chunk of its box is loaded

    def near_vehicles(self, c, sel):
        o = dict(q.split('=', 1) for q in sel[3:-1].split(',')) if '[' in sel else {}
        return [v for v in self.veh if self.awake(v) and all(in_range(math.dist(v.pos, (c.x, c.y, c.z)) if k == 'distance' else v.pos['xyz'.index(k)], g) for k, g in o.items())]

    # ---------------------------------------------------------------- storage
    def dget(self, root, path):
        cur = [root]
        for p in path_parts(path):
            if p[0] == 'k': cur = [q[p[1]] for q in cur if isinstance(q, dict) and p[1] in q]
            elif p[0] == 'm': cur = [q for q in cur if nbt_match(p[1], q)]
            elif p[0] == 'i': cur = [q[p[1]] for q in cur if isinstance(q, list) and -len(q) <= p[1] < len(q)]
            else: cur = [z for q in cur if isinstance(q, list) for z in q if p[0] == 'a' or nbt_match(p[1], z)]
        return cur

    def dset(self, root, path, v):
        P = [p for p in path_parts(path) if p[0] != 'm']; cur = root
        for i, p in enumerate(P):
            if p[0] not in 'ki': raise PackError('storage path to write: ' + path)
            if i == len(P) - 1: cur[p[1]] = v
            else: cur = cur.setdefault(p[1], {} if P[i + 1][0] == 'k' else []) if p[0] == 'k' else cur[p[1]]

    def dtarget(self, c, a):
        """(root, rest of the words) for data ... storage | entity | block"""
        if a[0] == 'storage': return self.store.setdefault(ns(a[1]), {}), a[2:]
        if a[0] == 'block': return self.v.be.get(self.bpos(c, a[1:4])), a[4:]
        if a[0] != 'entity': raise PackError('data target ' + a[0])
        e = self.select(c, a[1])
        if e: e[0].nbt['Pos'] = [e[0].x, e[0].y, e[0].z]
        return (e[0].nbt if e else None), a[2:]

    # ---------------------------------------------------------------- running
    def call(self, name, c=None, args=None):
        """runs a function; (value, success)"""
        name = ns(name); L = self.p.fn.get(name)
        if L is None: self.err['function %s is missing' % name] += 1; return 0, False
        c = (c or Ctx()).but(depth=(c.depth if c else 0) + 1); self.fnstack.append(name)

        def rep(m):
            if args is None or m.group(1) not in args: raise PackError('macro %s without a value in %s' % (m.group(1), name))
            v = args[m.group(1)]; return v if isinstance(v, str) else fmt(v)
        try:
            for l in L:
                l = l.strip()
                if l and l[0] != '#': self.run(re.sub(r'\$\(([A-Za-z0-9_]+)\)', rep, l[1:]) if l[0] == '$' else l, c)
        except Ret as r: return r.v, r.ok
        finally: self.fnstack.pop()
        return 0, True

    def run(self, line, c):
        """one command: (value, success)"""
        self.ncmd += 1; self.tick_cmds += 1
        if self.tick_cmds > 65536: self.err['more than 65,536 commands in one tick (the game stops the function there)'] += 1
        a = self.p.words.get(line)
        if a is None: a = self.p.words[line] = split_words(line)
        f = getattr(self, 'c_' + a[0], None)
        if f is None: self.unknown[a[0]] += 1; self.out('unknown', line[:200]); return 0, False
        r = f(c, a[1:], line); return r if r is not None else (1, True)

    def tick(self):
        """one tick of the server: everything that is due"""
        self.t += 1; self.tick_cmds = self.tick_cells = 0; due = sorted(q for q in self.sched if q[0] <= self.t); self.sched = [q for q in self.sched if q[0] > self.t]
        for q in due: self.call(q[2])
        if self.on_step: self.on_step(self)

    def type(self, line, who=None):
        """a player (or the console) types a command"""
        self.tick_cmds = 0
        try: return self.run(line.lstrip('/'), Ctx(who, who.x, who.y, who.z, who.dim) if who else Ctx())
        except Ret as r: return r.v, r.ok

    def settle(self, limit=20000):
        """ticks until nothing is booked any more; returns their number"""
        t0 = self.t
        while self.sched and self.t - t0 < limit: self.tick()
        return self.t - t0

    # ---------------------------------------------------------------- commands
    def c_say(self, c, a, line): self.out('say', line[4:])
    def c_tellraw(self, c, a, line): E = self.select(c, a[0]); self.out('tellraw', '[to %d] %s' % (len(E), text_of(json.loads(line[line.index(a[0]) + len(a[0]):].strip())))); return len(E), bool(E)

    def c_return(self, c, a, line):
        if a[0] == 'fail': raise Ret(0, False)
        raise Ret(*self.run(' '.join(a[1:]), c)) if a[0] == 'run' else Ret(int(a[0]), True)

    def c_function(self, c, a, line):
        if len(a) == 1: return self.call(a[0], c)
        if a[1] != 'with': return self.call(a[0], c, snbt(' '.join(a[1:])))
        root, rest = self.dtarget(c, a[2:]); q = self.dget(root, rest[0]) if rest else [root]
        if not q or q[0] is None: self.err['function %s with nothing' % a[0]] += 1; return 0, False
        return self.call(a[0], c, q[0])

    def c_schedule(self, c, a, line):
        f = ns(a[1]); rest = [q for q in self.sched if q[2] != f]
        if a[0] == 'clear': n = len(self.sched) - len(rest); self.sched = rest; return n, n > 0
        k = {'t': 1, 's': 20, 'd': 24000}.get(a[2][-1]); n = int(float(a[2][:-1]) * k) if k else int(a[2])
        if n < 1: self.err['schedule with 0 ticks'] += 1
        if a[3:4] != ['append']: self.sched = rest
        self.order += 1; self.sched.append((self.t + n, self.order, f)); return n, True

    def c_scoreboard(self, c, a, line):
        if a[0] == 'objectives':
            if a[1] == 'add':
                if a[2] in self.obj: return 0, False
                self.obj.add(a[2])
            elif a[1] == 'remove':
                if a[2] not in self.obj: return 0, False
                self.obj.discard(a[2]); self.scores = {k: v for k, v in self.scores.items() if k[1] != a[2]}
            else: raise PackError(line)
            return 1, True
        op, H, o = a[1], self.holders(c, a[2]), a[3] if len(a) > 3 else None; r = 0
        for q in {o, a[6] if op == 'operation' else o} - self.obj - {None}: self.err['score %s: the objective %s does not exist (%s)' % (op, q, self.here())] += 1; return 0, False
        if op == 'reset': self.scores = {k: v for k, v in self.scores.items() if k[0] not in H or o and k[1] != o}; return 1, True
        if op == 'get': v = self.scores.get((H[0], o)) if H else None; return (v, True) if v is not None else (0, False)
        if op in ('set', 'add', 'remove'):
            for h in H: v = int(a[4]); r = self.scores[h, o] = v if op == 'set' else self.scores.get((h, o), 0) + (v if op == 'add' else -v)
            return r, bool(H)
        if op != 'operation': raise PackError(line)
        for t in H:
            for q in self.holders(c, a[5]):
                u, v, sign = self.scores.get((t, o), 0), self.scores.get((q, a[6]), 0), a[4]
                if sign in ('/=', '%=') and v == 0: continue
                r = self.scores[t, o] = v if sign == '=' else u + v if sign == '+=' else u - v if sign == '-=' else u * v if sign == '*=' else math.floor(u / v) if sign == '/=' else u - v * math.floor(u / v) if sign == '%=' else min(u, v) if sign == '<' else max(u, v) if sign == '>' else 1 / 0
        return r, True

    def c_data(self, c, a, line):
        op = a[0]; root, rest = self.dtarget(c, a[1:])
        if root is None: return 0, False
        if op == 'get':
            q = self.dget(root, rest[0]) if rest else [root]
            return (math.floor(len(q[0]) if isinstance(q[0], (str, list, dict)) else q[0] * (float(rest[1]) if len(rest) > 1 else 1)), True) if q else (0, False)
        if op == 'remove':
            P = path_parts(rest[0]); par, ok = [root], False
            for p in P[:-1]: par = [z for q in par for z in ([q[p[1]]] if p[0] == 'k' and isinstance(q, dict) and p[1] in q else [q[p[1]]] if p[0] == 'i' and isinstance(q, list) and -len(q) <= p[1] < len(q) else [])]
            for q in par:
                if P[-1][0] == 'k' and isinstance(q, dict) and P[-1][1] in q or P[-1][0] == 'i' and isinstance(q, list) and -len(q) <= P[-1][1] < len(q): del q[P[-1][1]]; ok = True
            return int(ok), ok
        if op == 'merge':
            def mg(d, e):
                for q, v in e.items(): mg(d[q], v) if isinstance(v, dict) and isinstance(d.get(q), dict) else d.__setitem__(q, v)
            mg(root, snbt(' '.join(rest))); return 1, True
        path, op = rest[:2]; r2 = rest[3:] if op == 'insert' else rest[2:]
        if r2[0] == 'value': v = [snbt(' '.join(r2[1:]))]
        elif r2[0] == 'from': src, q = self.dtarget(c, r2[1:]); v = copy.deepcopy((self.dget(src, q[0]) if q else [src]) if src is not None else [])
        else: raise PackError('data modify: ' + line)
        if not v: return 0, False
        q = self.dget(root, path)
        if op == 'set': self.dset(root, path, v[-1]); return 1, not q or q[0] != v[-1]
        if not q: self.dset(root, path, {} if op == 'merge' else []); q = self.dget(root, path)
        for z in v: q[0].update(z) if op == 'merge' else q[0].insert({'append': len(q[0]), 'prepend': 0}.get(op) if op != 'insert' else int(rest[2]), z)
        return len(v), True

    def c_fill(self, c, a, line): p, q = self.bpos(c, a[:3]), self.bpos(c, a[3:6]); return self.put(tuple(map(min, p, q)), tuple(map(max, p, q)), a[6], a[7] if len(a) > 7 else 'replace', a[8] if len(a) > 8 else None, line, c)
    def c_setblock(self, c, a, line): p = self.bpos(c, a[:3]); return self.put(p, p, a[3], a[4] if len(a) > 4 else 'replace', None, line, c)

    def put(self, lo, hi, what, mode, only, line, c):
        st, nb = (what[:what.index('{')], snbt(what[what.index('{'):])) if '{' in what else (what, None); st = mk(ns(base(st)), props(st)); v = self.v
        bad = 'block command in %s' % c.dim if c.dim != 'minecraft:overworld' else 'fill over 32,768 cells: ' + line[:90] if math.prod(h - l + 1 for l, h in zip(lo, hi)) > 32768 else 'block command outside of the box: ' + line[:90] if not (v.inside(*lo) and v.inside(*hi)) else \
            'block command in a chunk that is not loaded: %s' % (self.here() or line[:60]) if not all(self.loaded(x * 16, z * 16) for x in range(lo[0] >> 4, (hi[0] >> 4) + 1) for z in range(lo[2] >> 4, (hi[2] >> 4) + 1)) else None
        if bad: self.err[bad] += 1; return 0, False
        s = v.cut(*lo, *hi); cur = v.ids[s]; i = self.pal.get(st)
        if only:
            pm, pn = self.pred(only); m = pm[cur]
            if pn is not None:
                for j, k, l in zip(*np.nonzero(m)): m[j, k, l] = nbt_match(pn, v.be.get((int(l) + lo[0], int(j) + lo[1], int(k) + lo[2]), {}))
        elif mode == 'keep': m = np.isin(cur, [k for k, n in enumerate(self.pal.names) if base(n) in AIR])
        elif mode in ('replace', 'destroy'): m = np.ones(cur.shape, bool)
        else: raise PackError('mode ' + mode)
        ch = m & (cur != i); n = int(ch.sum()); self.tick_cells += n
        if n or nb is not None:
            v.ids[s] = np.where(m, i, cur)
            if v.be or nb is not None:
                for j, k, l in zip(*np.nonzero(m)):
                    p = (int(l) + lo[0], int(j) + lo[1], int(k) + lo[2])
                    if ch[j, k, l]: v.be.pop(p, None)
                    if nb is not None: v.be[p] = dict(copy.deepcopy(nb), id=base(st), x=p[0], y=p[1], z=p[2])
        return n, n > 0 or nb is not None and bool(m.any())

    def c_tp(self, c, a, line):
        own = len(a) == 1 or len(a) in (3, 5) and a[0][0] != '@' and bool(re.match(r'[~\d-]', a[0])); who, to = ([c.ent] if c.ent else [], a) if own else (self.select(c, a[0]), a[1:])
        if len(to) == 1:
            t = self.select(c, to[0])
            if not t: return 0, False
            p = t[0].x, t[0].y, t[0].z
        else: p = self.vpos(c, to[:3])
        for e in who: self.out('tp', '%s -> %.1f %.1f %.1f' % (e, *p)); (e.x, e.y, e.z), e.dim = p, c.dim
        return len(who), bool(who)
    c_teleport = c_tp

    def c_kill(self, c, a, line):
        E = self.select(c, a[0]) if a else [c.ent]
        for e in E: self.out('kill', repr(e)); e.alive = False
        return len(E), bool(E)

    def c_summon(self, c, a, line): e = Ent(ns(a[0]), *(self.vpos(c, a[1:4]) if len(a) > 3 else (c.x, c.y, c.z)), snbt(' '.join(a[4:])) if len(a) > 4 else {}, what='summoned'); self.ents.append(e); self.out('summon', repr(e)); return 1, True

    def c_tag(self, c, a, line):
        n = 0
        for e in self.select(c, a[0]):
            if (a[1] == 'add') != (a[2] in e.tags): n += 1; e.tags ^= {a[2]}
        return n, n > 0

    def c_time(self, c, a, line):
        if a != ['query', 'gametime']: raise PackError(line)
        return self.t, True

    def _note(self, c, a, line): self.out('note', line[:300]); return 1, True
    c_playsound = c_title = c_particle = c_effect = c_stopsound = _note                 # seen and heard only: written down

    def c_forceload(self, c, a, line):
        q = [int(math.floor(self.num(t, o))) >> 4 for t, o in zip(a[1:], (c.x, c.z, c.x, c.z))] if a[1] != 'all' else 1 / 0; q = q + q if len(q) == 2 else q; n = 0
        if a[0] == 'query': return int(tuple(q[:2]) in self.forced), tuple(q[:2]) in self.forced
        for k in ((x, z) for x in range(min(q[0], q[2]), max(q[0], q[2]) + 1) for z in range(min(q[1], q[3]), max(q[1], q[3]) + 1)):
            if (a[0] == 'add') != (k in self.forced): n += 1; self.forced.__setitem__(k, self.t) if a[0] == 'add' else self.forced.pop(k)
        return n, n > 0

    # ---------------------------------------------------------------- execute
    def c_execute(self, c, a, line):
        C, i, stores = [c], 0, []
        while i < len(a):
            k = a[i]
            if k == 'run':
                r, any_ok, cmd = 0, False, ' '.join(a[i + 1:])
                for c in C:
                    try: v, ok = self.run(cmd, c)
                    except Ret as e:
                        for s in stores: self.do_store(c, s, e.v, e.ok)
                        if a[i + 1] == 'return': raise
                        v, ok = e.v, e.ok
                    else:
                        for s in stores: self.do_store(c, s, v, ok)
                    r += int(v) if ok else 0; any_ok |= bool(ok)
                return r, any_ok
            if k == 'as': C = [c.but(ent=e) for c in C for e in self.select(c, a[i + 1])]; i += 2
            elif k == 'at': C = [c.but(x=e.x, y=e.y, z=e.z, dim=e.dim) for c in C for e in self.select(c, a[i + 1])]; i += 2
            elif k == 'positioned' and a[i + 1] == 'as': C = [c.but(x=e.x, y=e.y, z=e.z) for c in C for e in self.select(c, a[i + 2])]; i += 3
            elif k == 'positioned' and a[i + 1] != 'over': C = [c.but(**dict(zip('xyz', self.vpos(c, a[i + 1:i + 4])))) for c in C]; i += 4
            elif k == 'in': C = [c.but(dim=ns(a[i + 1])) for c in C]; i += 2
            elif k == 'align': C = [c.but(**{q: float(math.floor(getattr(c, q))) for q in a[i + 1]}) for c in C]; i += 2
            elif k == 'in_sub_level': C = [c.but(veh=v) for c in C for v in self.near_vehicles(c, a[i + 1])]; i += 2
            elif k == 'store': n = {'score': 2, 'storage': 4}[a[i + 2]]; stores = stores + [(a[i + 1], a[i + 2], a[i + 3:i + 3 + n])]; i += 3 + n
            elif k in ('if', 'unless'):
                t = a[i + 1]; n = (4 if a[i + 4] == 'matches' else 5) if t == 'score' else {'storage': 3, 'entity': 3, 'block': 5}[a[i + 2]] if t == 'data' else WORDS_OF_IF.get(t)
                if n is None: raise PackError('execute if ' + t)
                w = a[i + 2:i + 2 + n]; i += 2 + n; N, cnt = [], 0
                for c in C:
                    try: q = self.cond(c, t, w)
                    except NotLoaded: self.err['looks at a block in a chunk that is not loaded (%s)' % self.here()] += 1; continue
                    if (q > 0) == (k == 'if'): N.append(c); cnt += q if k == 'if' else 1
                if i >= len(a):
                    for c in C:
                        for s in stores: self.do_store(c, s, cnt, bool(N))
                    return cnt, bool(N)
                C = N
            else: raise PackError('execute ' + k)
        return 0, bool(C)

    def do_store(self, c, s, v, ok):
        kind, t, w = s; n = (1 if ok else 0) if kind == 'success' else int(v) if ok or v else 0
        if t == 'storage': self.dset(self.store.setdefault(ns(w[0]), {}), w[1], n * float(w[3]) if w[2] in ('float', 'double') else int(n * float(w[3])))
        elif w[1] not in self.obj: self.err['store: the objective %s does not exist' % w[1]] += 1
        else: self.scores.update({(h, w[1]): n for h in self.holders(c, w[0])})

    def cond(self, c, t, w):
        if t == 'block':
            x, y, z = self.bpos(c, w[:3])
            if c.dim != 'minecraft:overworld': return 0
            if not self.loaded(x, z): raise NotLoaded()                      # the game: "That position is not loaded", the whole command fails, for if and for unless
            if c.veh: return int(((x, y, z) not in c.veh.cells) == (w[3] == 'minecraft:air'))
            if not self.v.inside(x, y, z): self.err['if block outside of the box: %d %d %d' % (x, y, z)] += 1; return 0
            m, nb = self.pred(w[3]); return int(m[self.v.ids[y - self.v.y0, z - self.v.z0, x - self.v.x0]] and (nb is None or nbt_match(nb, self.v.be.get((x, y, z), {}))))
        if t == 'entity': return len(self.select(c, w[0]))
        if t == 'loaded': x, y, z = self.bpos(c, w); return int(c.dim == 'minecraft:overworld' and self.loaded(x, z))
        if t == 'dimension': return int(c.dim == ns(w[0]))
        if t == 'data': root, rest = self.dtarget(c, w); return len(self.dget(root, rest[0])) if root is not None else 0
        if t == 'function': v, ok = self.call(w[0], c); return int(ok and v != 0)
        def of(h, o): H = self.holders(c, h); return self.scores.get((H[0], o)) if H else None
        if w[1] not in self.obj: self.err['if score: the objective %s does not exist (%s)' % (w[1], self.here())] += 1
        u = of(w[0], w[1])
        if u is None: return 0
        if w[2] == 'matches': return int(in_range(u, w[3]))
        v = of(w[3], w[4]); return 0 if v is None else int({'=': u == v, '<': u < v, '<=': u <= v, '>': u > v, '>=': u >= v}[w[2]])
