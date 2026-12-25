#!/usr/bin/env python3
"""What the offline plays of the ground packs share: the old land as a box of blocks, a server with one player beside it, and the questions that every play asks.
The box holds the places that the pack's old-land file knows; every other place is plain stone up to the height `ground` and air above. That is enough: a pack only asks about places that its generator has read."""
import copy, functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mcf
PAL = mcf.Pal(); bid = mcf.base


@functools.lru_cache(None)
def pack(*paths): p = mcf.Pack(*paths); assert not p.broken, 'the game would not load: %s' % p.broken; return p


def land(old, box, ground):
    """old = oldland.Old or several of them; box x0, y0, z0, x1, y1, z1"""
    v = mcf.Vol(PAL, box); v.ids[:max(0, ground - v.y0 + 1)] = PAL.get('minecraft:stone')
    for o in old if isinstance(old, (list, tuple)) else [old]:
        for c, s in o.cells.items():
            if v.inside(*c): v.put(c, s)
    return v


def player(s, x, y, z, name='Tester'): e = mcf.Ent('minecraft:player', x, y, z, {'Health': 20.0}, name, player=True); s.ents.append(e); return e
def person(s, x, y, z): e = mcf.Ent('minecolonies:citizen', x, y, z, {'Health': 20.0}, 'colonist'); s.ents.append(e); return e
def says(s): return [q[2] for q in s.log if q[1] == 'say']
def said(s, *words): return all(any(w in q for q in says(s)) for w in words)
def diff(a, b): return {p for p in a.pos(a.ids != b.ids)}
def troubles(s): return {**s.err, **s.unknown}
def typed(s, line, limit=9000): p = s.players(); s.type(line, p[0] if p else None); return s.settle(limit)
def ticks(s, n): [s.tick() for _ in range(n)]


def left(s, but=()):
    """what the pack has left behind; {} = nothing"""
    q = dict(forced=sorted(s.forced), objectives=sorted(s.obj - set(but)), storage={k: v for k, v in s.store.items() if v}, scheduled=len(s.sched)); return {k: v for k, v in q.items() if v}


def cut(s):
    """a clean stop in the middle: blocks and record are saved, what was booked is lost; then the server starts again"""
    s.sched = []; s.forced = {q: s.t for q in s.forced}; ticks(s, 80); s.log.clear()


def state(s): return dict(v=s.v.copy(), store=copy.deepcopy(s.store), obj=set(s.obj), scores=dict(s.scores), forced=list(s.forced))


def powercut(s, disk, places, saved):
    """a power cut: `disk` = the state that was saved last; of the chunks only those in `saved` were written since, the record of the pack was not"""
    for c in places:
        if (c[0] >> 4, c[2] >> 4) not in saved:
            s.v.put(c, disk['v'].at(*c)); s.v.be.pop(c, None)
            if c in disk['v'].be: s.v.be[c] = copy.deepcopy(disk['v'].be[c])
    s.store, s.obj, s.scores = copy.deepcopy(disk['store']), set(disk['obj']), dict(disk['scores']); s.forced = {q: s.t for q in disk['forced']}; s.sched = []; s.log.clear()


class Look:
    """prints one line for each question; bad = how many were wrong"""
    def __init__(self, quiet=False): self.bad, self.quiet = 0, quiet

    def __call__(self, name, ok, text=''):
        self.bad += not ok
        if not ok or not self.quiet: print('%s  %s%s' % ('ok  ' if ok else 'BAD ', name, ': ' + str(text)[:900] if text != '' and (not ok or not self.quiet) else ''), flush=True)
        return ok
