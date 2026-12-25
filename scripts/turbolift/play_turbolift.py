#!/usr/bin/env python3
"""Plays the typed lines of the turbolift's pack offline, in the small model of the game (scripts/groundpack), on the old land that the pack has on record; no server. The factory's pack is loaded beside it and really
builds the factory (scripts/factory/play_factory.py), because one cabin stands in the factory, and the factory can be taken away.

    python3 scripts/turbolift/play_turbolift.py [file.zip] [part ...]      without a zip the pack is written fresh; without parts everything (about 4 minutes)
        parts, the factory stands: build changed way oil broken inside stop powercut typed      the factory comes and goes: later orders works gone gonecut
    OLDER=<older turbolift_pack.zip> python3 scripts/turbolift/play_turbolift.py older      the cabins of an older pack stand, then this pack comes (an older one: git show <commit>:pack/datapacks/turbolift_pack.zip > <file>)

The rides (players who walk, click, sneak, leave, stops and power cuts in the middle) have a model of their own: play_rides.py. How a door looks and what a player sees needs the real game: docs/airbase/TURBOLIFT.md,
"How to change it". scripts/test_turbolift_pack.py plays a part of both at every test."""
import atexit, os, pathlib, random, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'groundpack'), os.path.join(HERE, '..', 'factory')]
import mcf  # noqa: E402
import play  # noqa: E402
import play_factory as F  # noqa: E402
import turbolift_pack as B  # noqa: E402
from play import cut, diff, person, player, powercut, said, says, ticks, typed  # noqa: E402

START, UNDO, CHECK, STOP, LOAD, FINE, N, AIR = '/function turbolift:start', '/function turbolift:undo', '/function turbolift:check', '/function turbolift:stop', '/function turbolift:load', 'Self-check passed', len(B.ALL), B.AIR
DONE = 'Done. %d cabins stand and work' % N; THERE = 'All is there. Nothing to do. %d cabins' % N; LESS = 'Done. %d cabins stand and work' % (N - 1); GONE = 'Factory: that place is gone, so I take its cabin away'
BOX = (-1330, 36, 4700, -990, 126, 5045); LAND = play.land([B.L, F.B.L], BOX, 68); PUMP, BEARING = (-1106, 75, 4724), 'createdieselgenerators:pumpjack_bearing[facing=north]'
LAND.put(PUMP, BEARING); [LAND.put(c, F.TANK) for c in F.B.TANKS]             # the oil station and the four white fuel towers stand
NEW = {c: q for s in B.ALL for c, q in s.new.items()}; OF = {c: s for s in B.ALL for c in s.new}; CHUNKS = sorted({(c[0] >> 4, c[2] >> 4) for c in NEW}); BY = {s.name: s for s in B.ALL}; HALL, DEEP = BY['Great Hall'], BY['Factory']; PLACES = set(NEW) | {c for s in B.ALL for c in s.ring}
KINDS = dict(flowers='poppy dandelion', saplings='oak_sapling', leaves='oak_leaves', replaceable='air water lava short_grass', wool_carpets='white_carpet', buttons='stone_button', all_signs='oak_sign spruce_wall_sign', pressure_plates='oak_pressure_plate', banners='white_banner', rails='rail')          # lists of the game itself that the pack asks for: a few kinds are enough here
TMP = tempfile.TemporaryDirectory(); atexit.register(TMP.cleanup); _ready = {}


def packs(z):
    """the turbolift's pack and the factory's pack, as the game would load them"""
    f = os.path.join(TMP.name, 'factory.zip')
    if not os.path.exists(f): pathlib.Path(f).write_bytes(F.B.make()[0])
    p = play.pack(z, f); p.tags['block'].update({'minecraft:' + k: ['minecraft:' + q for q in v.split()] for k, v in KINDS.items()}); return p


class Server(F.Server):
    def __init__(s, z, near=True):
        mcf.Server.__init__(s, LAND.copy(), packs(z)); s.type(LOAD)
        if near: player(s, -1240.5, 69, 4917.5)


def world(z, kind='factory', near=True):
    """a server in a ready state: rock = without the factory | factory = the factory stands | all = the factory and all cabins"""
    if (z, kind) not in _ready:
        s = Server(z) if kind == 'rock' else world(z, dict(factory='rock', all='factory')[kind])
        if kind == 'factory': typed(s, F.START); assert said(s, F.FINE) and not F.wrong(s), says(s)
        if kind == 'all': typed(s, START)
        s.log.clear(); _ready[z, kind] = s
    s = _ready[z, kind].clone(); s.ents = [e for e in s.ents if near or not e.player]; return s


def troubles(s): return {k: v for k, v in play.troubles(s).items() if not ('not loaded' in k and 'turbolift:door/' in k)}          # `stop` shuts every door, also where no land is awake: the game skips these, and nobody is near such a cabin
def wrong(s, *but): return [(OF[c].name, c, s.v.at(*c), q) for c, q in NEW.items() if OF[c].name not in but and B.bid(s.v.at(*c)) != B.bid(q)]
def odd(s, want): return [(c, s.v.at(*c), want.at(*c)) for c in sorted(diff(s.v, want))[:4]]
def twice(s, line): typed(s, line); s.log.clear(); return typed(s, line)
def undo(s): return twice(s, UNDO)
def again(s, line=START): s.log.clear(); return typed(s, line)
def restart(s): cut(s); s.type(LOAD); s.settle(3000)                          # after a stop the pack goes on by itself, 10 seconds after the server is up
def rock(s): return all(s.v.at(*c) == LAND.at(*c) for c in DEEP.new)          # where the Factory's cabin was, there is the old rock


def left(s):
    """what the turbolift has left behind (and the factory, when it was taken away)"""
    q = play.left(s, ['turbolift', 'factory', 'factory_look']); q['storage'] = {k: v for k, v in q.get('storage', {}).items() if k in ('turbolift:base', 'turbolift:undo') or k in ('factory:base', 'factory:undo') and not s.store.get('factory:base', {}).get('done')}; return {k: v for k, v in q.items() if v}


def back(s, want): return not diff(s.v, want) and not left(s), (len(diff(s.v, want)), odd(s, want), str(left(s))[:200])


def broken_after(s, disk, keep, record):
    """a power cut: of the chunks only those in `keep` were saved since `disk`; the record of the pack was saved too, or not"""
    now = play.state(s); powercut(s, disk, PLACES, keep)
    if record: s.store, s.obj, s.scores = now['store'], now['obj'], now['scores']
    s.type(LOAD); s.settle(3000)


def main(z, parts=(), quiet=False):
    L = play.Look(quiet); part = lambda n: (not parts or n in parts) and (quiet or print('\n' + n) or True); W = lambda kind='factory', near=True: world(z, kind, near); base = W().v
    if part('build'):
        s = W(); most = [0]; s.on_step = lambda q: most.__setitem__(0, max(most[0], q.tick_cmds)); t = typed(s, START); L('built in %d ticks, busiest tick %d commands' % (t, most[0]), said(s, DONE, FINE), says(s)); d = diff(s.v, base) - set(NEW); L('only the places of the cabins changed, all as planned', not wrong(s) and not d, (wrong(s)[:4], sorted(d)[:4]))
        L('no trouble', not troubles(s), troubles(s)); L('no land stays loaded, nothing booked', not s.forced and not s.sched, left(s)); b = s.v.copy(); again(s); L('typed again: nothing changes', said(s, THERE) and not diff(s.v, b), says(s)); again(s, CHECK); L('check: all complete', said(s, 'Self-check passed: all %d cabins are complete and switched on' % N), says(s))
        again(s, STOP); L('stop', said(s, 'is switched off') and not diff(s.v, b), says(s)); again(s, CHECK); L('check: complete, but switched off', said(s, 'complete, but switched off'), says(s)[:3]); again(s); L('start switches it on', said(s, THERE), says(s)); again(s, F.START); L('factory:start typed again while the cabin stands in its wall: nothing changes', said(s, '[Factory] All is there. Nothing to do') and not diff(s.v, b), says(s))
        again(s, UNDO); L('the undo asks first', said(s, 'Are you sure') and not diff(s.v, b), says(s)); s.log.clear(); t = typed(s, UNDO); L('taken away in %d ticks: the old land is back, block for block, nothing left behind' % t, said(s, 'Done. The turbolift is gone, the old land is back') and back(s, base)[0], (back(s, base), says(s))); L('no trouble', not troubles(s), troubles(s))
    if part('changed'):                                                        # the land has changed a little since the copy: a flower, a path, grass that turned to earth
        s = W(); rnd = random.Random(3); own = {}
        for b in B.ALL:
            if b is DEEP: continue
            g = [c for c in b.new if B.bid(b.old[c]) == 'minecraft:grass_block']
            for c in rnd.sample(g, min(3, len(g))): own[c] = rnd.choice(['minecraft:dirt', 'minecraft:dirt_path', 'minecraft:coarse_dirt'])
            for c in [c for c in b.new if c[1] == b.fy + 1 and B.bid(b.old[c]) == AIR][:2]: own[c] = rnd.choice(['minecraft:poppy', 'minecraft:short_grass'])
        [s.v.put(c, q) for c, q in own.items()]; b = s.v.copy(); typed(s, START); L('%d places are different from my copy, all nature: built' % len(own), said(s, DONE, FINE) and not wrong(s), (says(s), wrong(s)[:4])); [s.v.put(c, AIR) for q in B.ALL for c in (q.cell(1, 0, 0), q.cell(0, 4, 0))]; again(s)
        L('   a floor block and a lamp of every cabin broken: repaired', said(s, DONE) and not wrong(s), (says(s), wrong(s)[:4])); undo(s); L('the undo brings back exactly that land', *back(s, b))
    if part('way'):                                                            # something is in the way of one cabin: the others are built all the same
        for name, how in (('a chest in the place', lambda s, c: s.v.put(c, 'minecraft:chest[facing=north,type=single,waterlogged=false]')), ('planks in front of the door', lambda s, c: s.v.put(HALL.cell(0, 1, -3), 'minecraft:oak_planks')), ('a vehicle in the place', lambda s, c: s.veh.append(mcf.Vehicle([c])))):
            s = W(); c = HALL.cell(0, 2, 0); how(s, c); typed(s, START); L('%s: this cabin not, the other %d yes' % (name, N - 1), said(s, 'Great Hall: not built', LESS) and not wrong(s, 'Great Hall') and all(B.bid(s.v.at(*q)) != B.DOOR for q in HALL.new), says(s))
            s.v.put(c, LAND.at(*c)); s.v.put(HALL.cell(0, 1, -3), AIR); s.veh = []; again(s); L('   taken away and typed again: all stand', said(s, DONE) and not wrong(s), says(s)); undo(s); L('   and back', *back(s, base))
        s = W(); p = player(s, *HALL.pt(0, 0, 0), 'Friend'); s.type(START, s.players()[0]); ticks(s, 400); L('somebody stands there: waits', said(s, 'somebody stands in the place of the cabin') and not diff(s.v, base), says(s)); p.x += 20; s.settle(3000); L('   goes on when they are gone', said(s, DONE) and not wrong(s), says(s)[-2:])
        s = W(); e = person(s, *HALL.pt(0, 0, 0)); q = [player(s, *DEEP.pt(0, 0, -5), 'Friend'), person(s, *DEEP.pt(1, 0, -4))]; a = [(k.x, k.y, k.z) for k in q]; typed(s, START); L('a colonist stands there: steps in front of the door; people in the factory in front of the new cabin keep their places', said(s, DONE) and abs(e.z - HALL.pt(0, 0, -3.6)[2]) < .1 and not wrong(s) and a == [(k.x, k.y, k.z) for k in q], (e.x, e.y, e.z))
        s = W(near=False); s.type(START); s.settle(3000); L('typed in the console, nobody there', said(s, DONE), says(s)[-2:]); s = W(); s.players()[0].dim = 'minecraft:the_nether'; typed(s, START); L('typed in the nether: refuses', said(s, 'normal world only') and not s.sched, says(s))
    if part('oil'):                                                            # the oil station is not there yet
        s = W(); s.v.put(PUMP, AIR); typed(s, START); L('without the oil station: %d cabins, and it says so' % (N - 1), said(s, 'Oil station: no cabin yet', LESS) and not wrong(s, 'Oil station'), says(s)); again(s); L('   again: still says so', said(s, 'Oil station: no cabin yet', 'All is there'), says(s))
        s.v.put(PUMP, BEARING); again(s); L('   then it stands: the last cabin comes', said(s, DONE) and not wrong(s), says(s)); s.v.put(PUMP, AIR); again(s); L('   it is taken away again: its cabin stays', said(s, THERE), says(s)); undo(s); s.v.put(PUMP, BEARING); L('   and back', *back(s, base))
    if part('broken'):                                                         # a player breaks a part of a cabin: check names it, start puts it back, and the undo still knows the old land
        for b in B.ALL if not quiet else [HALL, DEEP]:
            door = [b.cell(x, 1 + y, -2) for x, y in B.C.PART]; H = {'door': door, 'floor block': [b.cell(1, 0, 0)], 'whole floor': b.floor, 'step': [b.cell(0, 0, -2)], 'lamp': [b.cell(0, 4, 0)], 'lamp in the floor': [b.cell(0, 0, 0)], 'wall': [b.cell(2, 2, 1), b.cell(2, 1, 0), b.cell(0, 2, 2)], 'pillar': [b.cell(-2, y, -2) for y in (1, 2, 3)], 'sign': [b.sign],
                                                                  'door, floor and lamp': door + [b.cell(1, 0, 0), b.cell(0, 4, 0)], 'everything': sorted(b.new)}; bad = []
            for what in H if not quiet else ('door', 'whole floor', 'everything'):
                s = W('all'); [(s.v.put(c, AIR), s.v.be.pop(c, None)) for c in H[what]]; typed(s, CHECK); seen = said(s, b.name + (': there is no cabin' if what == 'everything' else ': not complete'), '%d of %d cabins are complete' % (N - 1, N)); again(s); whole = said(s, DONE) and not wrong(s); undo(s)
                if not (seen and whole and back(s, base)[0]): bad.append((what, 'seen', seen, 'repaired', whole, 'land', odd(s, base)))
            L('%s: %s broken, one after the other: check sees it, start repairs it, the undo is exact' % (b.name, ', '.join(H) if not quiet else 'door, floor, everything'), not bad, bad or '')
            s = W('all'); wall = b.cell(2, 2, 1); s.v.put(wall, 'minecraft:oak_planks'); [s.v.put(c, 'minecraft:dirt') for c in b.floor[:3]]; typed(s, START); a = said(s, b.name + ': not built. Please take these things away'); [s.v.put(c, AIR) for c in [wall] + b.floor[:3]]; again(s); ok = said(s, DONE) and not wrong(s); undo(s); L('   planks in its wall and earth in its floor: named; taken out: repaired, the undo is exact', a and ok and back(s, base)[0], (a, ok, back(s, base), says(s)))
    if part('inside'):                                                         # the owner's own things in the finished cabins, then the undo
        s = W('all'); c = HALL.cell(1, 1, 0); s.v.put(c, 'minecraft:chest[facing=north,type=single,waterlogged=false]'); undo(s); L('a chest in a cabin: this cabin stays, the others go', said(s, 'Great Hall: this cabin stays', 'Not finished') and s.v.at(*c).startswith('minecraft:chest') and all(q in HALL.new or q == c for q in diff(s.v, base)), says(s)); s.v.put(c, AIR); undo(s); L('   taken out, undo again: all gone', *back(s, base))
        for b in (HALL, DEEP): s = W('all'); p = player(s, *b.pt(0, 0, 0), 'Friend'); typed(s, UNDO); s.log.clear(); s.type(UNDO, s.players()[0]); ticks(s, 700); L('somebody is in the cabin %s: waits, the door stands open' % b.name, said(s, 'Please step out, I wait') and 'open=true' in s.v.at(*b.ctl), says(s)); p.x, p.y, p.z = b.pt(0, 0, -5); s.settle(3000); L('   they step out: goes on, and leaves them where they are', back(s, base)[0] and (p.x, p.z) == b.pt(0, 0, -5)[::2], (back(s, base), p))
    if part('stop'):
        n = typed(W(), START)
        for k in range(4, n, 9) if not quiet else (60, 120): s = W(); s.type(START, s.players()[0]); ticks(s, k); restart(s); a = says(s); again(s); ok = (said(s, THERE) or said(s, DONE)) and not wrong(s) and not s.forced; b = says(s); undo(s); L('stopped after %d ticks: goes on by itself, typed again: all is there; the undo is exact' % k, ok and back(s, base)[0], (a, b, wrong(s)[:3], back(s, base)) if not ok or not back(s, base)[0] else '')
        for k in (4, 40, 60, 80, 100, 140) if not quiet else (80,): s = W('all'); typed(s, UNDO); s.type(UNDO, s.players()[0]); ticks(s, k); restart(s); undo(s); L('undo stopped after %d ticks, undo again: back' % k, *back(s, base))
    if part('powercut'):                                                       # the land is saved chunk by chunk, the record of the pack is saved or not
        rnd = random.Random(8); n = typed(W(), START); s = W('all'); typed(s, UNDO); m = typed(s, UNDO)
        for kind, line, most, runs in ('factory', START, n, 60 if not quiet else 4), ('all', UNDO, m, 80 if not quiet else 4):
            bad = []
            for i in range(runs):
                k, share, record = rnd.randrange(2, most + 4), rnd.choice((0, .3, .6, 1)), rnd.random() < .6; s = W(kind); line == UNDO and typed(s, UNDO); disk = play.state(s); s.type(line, s.players()[0]); ticks(s, k); keep = {c for c in CHUNKS if rnd.random() < share}; broken_after(s, disk, keep, record)
                if line == START: again(s); a = (said(s, THERE) or said(s, DONE)) and not wrong(s)
                undo(s)
                if not back(s, base)[0] or line == START and not a: bad.append((k, len(keep), record, says(s)[-2:], back(s, base)))
            L('%d power cuts in the %s, any part of the land saved, the record saved or not: typed again it goes on, the undo is exact' % (runs, line.split(':')[1]), not bad, bad or '')
    if part('typed'):                                                          # inner functions of start and undo typed by hand
        for kind in ('rock', 'factory', 'all') if not quiet else ('factory',):
            s = W(kind); b = s.v.copy(); f = [f for f in s.p.fn if f.startswith('turbolift:') and f.split(':')[1].split('/')[0] in ('i', 's') and not f.endswith(('i/go', 'i/undo_go')) and not any(l.startswith('$') for l in s.p.fn[f])]; [s.type('/function ' + q, s.players()[0]) for q in f]; s.settle(3000)
            L('%d inner functions typed by hand (%s): nothing changes, no land stays loaded' % (len(f), kind), not diff(s.v, b) and not s.forced and not s.sched, (sorted(diff(s.v, b))[:3], s.forced))
    if part('later'):                                                          # the factory does not stand yet
        s = W('rock'); typed(s, START); L('no factory: %d cabins, it says so and does not touch the place' % (N - 1), said(s, 'Factory: no cabin yet', LESS) and not wrong(s, 'Factory') and rock(s), says(s)); again(s); L('   again: nothing to do, says it again', said(s, 'Factory: no cabin yet', 'All is there. Nothing to do. %d cabins' % (N - 1)), says(s)); again(s, CHECK); L('   check', said(s, 'Factory: there is no cabin', '%d of %d cabins are complete' % (N - 1, N)), says(s))
        again(s, F.START); b = s.v.copy(); a = said(s, 'Done. The factory stands'); again(s); L('   the factory comes, typed again: its cabin comes, nothing else changes', a and said(s, DONE) and not wrong(s) and not diff(s.v, b) - set(DEEP.new), (says(s), sorted(diff(s.v, b) - set(DEEP.new))[:4])); n = typed(W('rock'), F.START)
        for k in (30, 120, 200, 300, n - 30, n - 4) if not quiet else (120,): s = W('rock'); s.type(F.START, s.players()[0]); ticks(s, k); s.type(START, s.players()[0]); s.settle(9000); a = said(s, 'Done. The factory stands') and (not F.wrong(s) or B.bid(s.v.at(*DEEP.ctl)) == B.DOOR); b = says(s); again(s); L('turbolift:start %d ticks after factory:start (%d): no cabin into the building site; typed again: ten' % (k, n), a and (said(s, DONE) or said(s, THERE)) and not wrong(s), (b, says(s)))
    if part('orders'):                                                         # the two undo lines in every order
        s = W('all'); undo(s); twice(s, F.UNDO); L('turbolift:undo, then factory:undo: the old land', back(s, LAND)[0] and said(s, 'the old rock is back, block for block') and not said(s, 'yours'), (back(s, LAND), says(s))); s = W('all'); b = s.v.copy(); twice(s, F.UNDO)
        L('factory:undo while the cabin stands: every block of the cabin stays, the factory is gone', not [c for c in NEW if s.v.at(*c) != b.at(*c)] and said(s, 'the old rock is back', 'Places with something of yours that I left alone: 24') and not diff(s.v, LAND) - set(NEW), says(s)); alone = s.clone(); again(s, CHECK); L('   check says that the place is gone', said(s, 'Factory: that place is gone, but its cabin still stands there'), says(s)); again(s, F.START); L('   factory:start now: stops, changes nothing', said(s, 'STOPPED, nothing was changed'), says(s))
        again(s); L('   turbolift:start: takes the cabin away, the old rock is back, nothing of it stays in the record', said(s, GONE, LESS) and not wrong(s, 'Factory') and rock(s) and not diff(s.v, LAND) - set(NEW) and 's5' not in s.store['turbolift:base'].get('st', {}) and 's5' not in s.store.get('turbolift:undo', {}), says(s)); again(s); L('   typed again: no cabin yet, nothing to do', said(s, 'Factory: no cabin yet', 'All is there. Nothing to do. %d cabins' % (N - 1)), says(s))
        again(s, F.START); a = said(s, 'Done. The factory stands') and not F.wrong(s); again(s); L('   the factory comes again, then its cabin', a and said(s, DONE) and not wrong(s), says(s)); undo(s); twice(s, F.UNDO); L('   both undone: the old land', *back(s, LAND))
        s = alone.clone(); undo(s); L('factory:undo, then turbolift:undo: the old land, nothing left', back(s, LAND)[0] and said(s, 'Done. The turbolift is gone, the old land is back') and not troubles(s), (back(s, LAND), says(s), troubles(s))); s = alone.clone(); s.store.pop('factory:base', None); typed(s, START); L('the record of the factory is lost, the cabin stands in the rock: start takes it away', said(s, 'so I take its cabin away') and rock(s), says(s))
    if part('works'):                                                          # both packs work at the same time
        s = W('all'); typed(s, F.UNDO); m = typed(s, F.UNDO); inside, waits = set(DEEP.new), []; s = W('all'); s.type(F.START, s.players()[0]); ticks(s, 60); s.type(START, s.players()[0]); s.settle(9000); L('both starts at once, all is there: nothing changes', not wrong(s) and not [q for q in F.wrong(s) if q[0] not in NEW], says(s))
        for k in (10, 40, 60, 66, 72, 80, 90, 100, 120, 150, m - 10, m - 2) if not quiet else (66,):
            s = W('all'); typed(s, F.UNDO); s.log.clear(); s.type(F.UNDO, s.players()[0]); ticks(s, k); s.type(START, s.players()[0]); s.settle(9000); a = says(s); waits += [k] if said(s, 'Factory: somebody builds or clears that place right now') else []; again(s); d = diff(s.v, LAND) - (set(NEW) - inside); ok = not wrong(s, 'Factory') and not d; L('turbolift:start %d ticks into factory:undo (%d), then once more: %d cabins, below only the old rock' % (k, m, N - 1), ok, '' if ok else (a, says(s), sorted(d)[:4]))
            s = W('all'); typed(s, F.UNDO); typed(s, UNDO); s.log.clear(); s.type(F.UNDO, s.players()[0]); ticks(s, k); s.type(UNDO, s.players()[0]); s.settle(9000); ok = back(s, LAND)[0]; L('turbolift:undo %d ticks into factory:undo: the old land' % k, ok, '' if ok else (back(s, LAND), says(s)))
            s = W('all'); typed(s, UNDO); typed(s, F.UNDO); s.log.clear(); s.type(UNDO, s.players()[0]); ticks(s, k); s.type(F.UNDO, s.players()[0]); s.settle(9000); q = back(s, LAND)[0] or twice(s, F.UNDO); ok = back(s, LAND)[0]; L('factory:undo %d ticks into turbolift:undo%s: the old land' % (k, '' if q is True else ', once more'), ok, '' if ok else (back(s, LAND), says(s)))
        L('in the middle of the work the start said that it waits for the factory', waits, 'after %s ticks' % waits)
    if part('gone'):                                                           # people, animals and things in the Factory's cabin when the factory goes
        near = lambda p, b: abs(p.x - b.out[0]) < .01 and abs(p.z - b.out[2]) < .01; own = DEEP.pt(0, 0, 0); s = W('all'); p = player(s, *own, 'Friend'); twice(s, F.UNDO); L('somebody stands in the cabin while the factory goes: they stay where they are, unhurt', (p.x, p.y, p.z) == own and s.v.at(*DEEP.cell(0, 1, 0)) == AIR and s.v.at(*DEEP.cell(0, 2, 0)) == AIR, p); q = s.clone()
        s.type('/function turbolift:near/5', p); ticks(s, 10); L('   the cabin works on: its door opens for them', 'open=true' in s.v.at(*DEEP.ctl), s.v.at(*DEEP.ctl)); typed(s, START); L('   turbolift:start: they come up to the Great Hall, then the cabin goes', near(p, HALL) and p.y < 70 and rock(s), (p, says(s)))
        undo(q); r = [e for e in q.ents if e.name == 'Friend'][0]; L('   or turbolift:undo: the same, without waiting', near(r, HALL) and back(q, LAND)[0] and not said(q, 'Please step out, I wait'), (r, back(q, LAND), says(q)))
        s = W('all'); s.type(STOP); p = player(s, *own, 'Friend'); s.type('/function turbolift:near/5', p); L('switched off, somebody in the cabin, the factory stands: the door opens, they stay', 'open=true' in s.v.at(*DEEP.ctl) and (p.x, p.y, p.z) == own, (p, s.v.at(*DEEP.ctl))); s = W('all'); twice(s, F.UNDO); s.type(STOP); p = player(s, *own, 'Friend'); s.type('/function turbolift:near/5', p); L('   the factory is gone: they come up to the Great Hall', near(p, HALL), p)
        s = W('all'); twice(s, F.UNDO); typed(s, START); p = player(s, *own, 'Friend'); s.type('/function turbolift:near/5', p); L('somebody comes back into the game where the cabin was, now rock: they come up to the Great Hall', near(p, HALL), p); p = player(s, *DEEP.pt(0, 0, -6), 'Friend2'); s.type('/function turbolift:near/5', p); L('   somebody in a tunnel of their own beside that place is left alone', (p.x, p.y, p.z) == DEEP.pt(0, 0, -6), p)
        for gone in (False, True):
            s = W('all'); chest, plank = DEEP.cell(1, 1, 1), DEEP.cell(-2, 2, 0); s.v.put(chest, 'minecraft:chest[facing=north,type=single,waterlogged=false]'); s.v.be[chest] = {'id': 'minecraft:chest', 'Items': [{'id': 'minecraft:coal', 'count': 5}]}; s.v.put(plank, 'minecraft:oak_planks')
            e = {n: mcf.Ent('minecraft:' + n, *DEEP.pt(*c), {'Health': 10.} if n != 'item' else {}, n) for n, c in (('armor_stand', (-1, 0, 1)), ('item', (0, 0, 1)), ('pig', (0, 0, 0)))}; s.ents += e.values()
            if gone: twice(s, F.UNDO); e['item'].x, e['item'].y, e['item'].z = DEEP.pt(0, 0, 1)          # (the factory's undo has carried it up already: one more thing falls down)
            q = s.clone(); undo(q); again(s)
            if not gone: L('a chest and planks in the cabin, the factory stands: undo leaves this cabin, start names them', said(q, 'Factory: this cabin stays', 'Not finished') and said(s, 'Factory: something that is not from me') and s.v.at(*chest).startswith('minecraft:chest'), (says(q), says(s))); continue
            for k, line in ((s, 'start'), (q, 'undo')):
                bad = [(c, k.v.at(*c)) for c in DEEP.new if c not in (chest, plank) and k.v.at(*c) != LAND.at(*c)]; L('the same, the factory is gone, %s: chest and planks stay in the rock with what is in them, everything else is the old rock' % line, not bad and k.v.at(*chest).startswith('minecraft:chest') and k.v.be[chest]['Items'] and k.v.at(*plank) == 'minecraft:oak_planks' and said(k, 'what is not from me stays where it is'), (bad[:4], says(k)))
                L('   armor stand, thing on the floor and pig are in front of the cabin in the Great Hall', all(near(v, HALL) for v in k.ents if v.name in e), [v for v in k.ents if v.name in e])
    if part('gonecut'):                                                        # stops and power cuts while the cabin is taken away because the factory is gone
        g = W('all'); twice(g, F.UNDO); g.log.clear(); n = typed(g.clone(), START); h = g.clone(); typed(h, UNDO); m = typed(h.clone(), UNDO); rnd = random.Random(11)
        for k in range(4, n, 5) if not quiet else (60,): s = g.clone(); s.type(START, s.players()[0]); ticks(s, k); restart(s); again(s); ok = not wrong(s, 'Factory') and rock(s); undo(s); ok = ok and back(s, LAND)[0]; L('taking away stopped after %d ticks: goes on, the undo is exact' % k, ok, '' if ok else (says(s), back(s, LAND)))
        for k in range(4, m, 11) if not quiet else (60,): s = h.clone(); s.type(UNDO, s.players()[0]); ticks(s, k); restart(s); undo(s); L('undo stopped after %d ticks, undo again: exact' % k, *back(s, LAND))
        for start, line, most, runs in (g, START, n, 60 if not quiet else 3), (h, UNDO, m, 80 if not quiet else 3):
            bad = []
            for i in range(runs):
                k, share, record = rnd.randrange(2, most + 4), rnd.choice((0, .3, .6, 1)), rnd.random() < .6; s = start.clone(); disk = play.state(s); s.type(line, s.players()[0]); ticks(s, k); keep = {c for c in CHUNKS if rnd.random() < share}; broken_after(s, disk, keep, record)
                if line == START: again(s); a = not wrong(s, 'Factory') and rock(s)
                undo(s)
                if not back(s, LAND)[0] or line == START and not a: bad.append((k, len(keep), record, says(s)[-2:], back(s, LAND)))
            L('%d power cuts in the %s with the factory gone: typed again it goes on, the undo is exact' % (runs, line.split(':')[1]), not bad, bad or '')
    if parts and 'older' in parts:                                             # the pack is exchanged while the cabins of an older version stand
        s = W(); s.exchange(packs(os.environ['OLDER'])); s.type(LOAD); s.settle(400); typed(s, START); n = [q.name for q in B.ALL if B.bid(s.v.at(*q.ctl)) == B.DOOR]; b = s.v.copy(); a = said(s, 'Done. %d cabins stand and work' % len(n)); s.exchange(packs(z)); s.type(LOAD); s.settle(400); again(s); new = {c for q in B.ALL if q.name not in n for c in q.new}; d = diff(s.v, b)
        L('%d cabins of the older pack, then this one, start once: %s, only new cabins were built' % (len(n), DONE if new else THERE), a and said(s, DONE if new else THERE) and not wrong(s) and not d - new, (says(s), sorted(d - new)[:5])); L('   no word about the older cabins', not [q for q in says(s) if any('] %s:' % k in q for k in n)], says(s)); undo(s); L('   undo of both versions: the old land', *back(s, base))
    if not quiet: print('\n' + ('ALL GOOD' if not L.bad else '%d BAD' % L.bad))
    return L.bad


if __name__ == '__main__':
    a = sys.argv[1:]; f = a.pop(0) if a and a[0].endswith('.zip') else None
    if not f: f = os.path.join(TMP.name, 'turbolift_pack.zip'); pathlib.Path(f).write_bytes(B.make()[0])
    sys.exit(1 if main(f, a) else 0)
