#!/usr/bin/env python3
"""Plays the factory's pack offline, in the small model of the game (scripts/groundpack), on the old land that the pack has on record; no server.

    python3 scripts/factory/play_factory.py [file.zip] [part ...]      without a zip the pack is written fresh; without parts everything (about 6 minutes)
        parts: build changed before inside stop powercut lift field arm belt renew typed        renew = a factory of the first version stands, then the new pack comes
    python3 scripts/factory/play_factory.py [file.zip] random <runs> <seed>      stops and power cuts at any moment, any part of the chunks saved, the record saved or lost, also in the undo and while the older pack works

Liquids do not flow and machines do not run here: that is what the lab farm is for (docs/airbase/FACTORY.md, "How to change it"). scripts/test_factory_pack.py plays a part of this at every test."""
import copy, os, random, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'groundpack')]
import mcf  # noqa: E402
import play  # noqa: E402
import factory_pack as B  # noqa: E402
from play import cut, diff, player, person, powercut, said, says, ticks, troubles, typed  # noqa: E402

START, UNDO, FINE, AIR, TANK = '/function factory:start', '/function factory:undo', 'Self-check passed', B.AIR, 'create:fluid_tank[bottom=false,light_level=0,shape=window,top=false]'
BOX = (-1300, 36, 4860, -1072, 112, 4990); LAND = play.land(B.L, BOX, 68); CHUNKS = sorted({B.chunk(c) for c in B.CELL}); PLACES = set(B.CELL) | set(B.SHELL) | set(B.HOLES) | set(B.LOOSE)
ARM = {c for c in B.MOVING if B.WHO[c] == 'factory'}; BEARING = next(c for c in sorted(B.CELL) if B.bid(B.CELL[c]) == 'create:mechanical_bearing'); ENGINES = [c for c in sorted(B.CELL) if B.CLS[c] == 'engine']
LEVERS = {tuple(l['at']): l['starts'] for l in B.LISTS['factory']['levers']}; ARM_LEVER = next(c for c, n in LEVERS.items() if 'arm' in n); PULLEY = tuple(B.LIFT['pulley']); BELTS = []; TMP = tempfile.TemporaryDirectory()
for c in sorted(B.CELL):                                                       # every belt from its start to its end
    if B.bid(B.CELL[c]) == 'create:belt' and 'part=start' in B.CELL[c]:
        q = [c]; dx, dz = {'south': (0, 1), 'north': (0, -1), 'east': (1, 0), 'west': (-1, 0)}[B.props(B.CELL[c])['facing']]
        while 'part=end' not in B.CELL[q[-1]]: q.append((q[-1][0] + dx, q[-1][1], q[-1][2] + dz)); assert B.bid(B.CELL[q[-1]]) == 'create:belt', q
        BELTS.append(q)


class Server(mcf.Server):
    """what the machines do that matters to the pack: belts go as a whole, the farm arm becomes a moving thing as soon as it is driven, oil_start.js and the pulley hang the cabin on its rope and let it ride once"""
    script, stuck, turn, wait, ride = True, False, 0, None, 0

    def __init__(s, z, near=True):
        super().__init__(LAND.copy(), play.pack(z))
        if near: player(s, -1240.5, 69, 4920.5)

    def cabins(s): return [e for e in s.ents if e.alive and e.type == 'create:stationary_contraption' and e.what != 'arm']
    def gone(s, *e): s.ents = [q for q in s.ents if q.alive and q not in e]

    def belts(s):                                                              # one block of a belt goes = the whole belt goes, its ends turn into shafts; a belt that is not whole cannot stand
        for q in BELTS:
            n = [B.bid(s.v.at(*c)) == 'create:belt' for c in q]
            if any(n) and not all(n): [(s.v.put(c, AIR if 'part=middle' in B.CELL[c] else 'create:shaft[axis=x,waterlogged=false]'), s.v.be.pop(c, None)) for c, w in zip(q, n) if w]

    def c_setblock(s, c, a, line):
        r = super().c_setblock(c, a, line)
        if a[3].startswith(AIR): s.belts()                                     # taking away works at once; belts that are being set may be incomplete until the end of the tick
        return r

    def arm(s):                                                                # an engine and no lever that holds the clutch: the bearing puts the arm together, its blocks leave the world; a bearing that goes while the arm lives puts the blocks back
        a = [e for e in s.ents if e.alive and e.what == 'arm']; bearing = s.v.at(*BEARING) == B.CELL[BEARING]
        if a and not bearing: [s.v.put(c, q) for c, q in a[0].nbt['blocks'].items()]; s.gone(a[0])
        if a or not bearing: s.turn = 0; return
        s.turn = s.turn + 1 if any(B.bid(s.v.at(*c)) == B.bid(B.CELL[c]) for c in ENGINES) and 'powered=true' not in s.v.at(*ARM_LEVER) else 0
        if s.turn >= 3:
            q = {c: s.v.at(*c) for c in ARM if B.bid(s.v.at(*c)) == B.bid(B.CELL[c])}
            if q: [s.v.put(c, AIR) for c in q]; s.ents.append(mcf.Ent('create:stationary_contraption', BEARING[0] + .5, BEARING[1] + 1., BEARING[2] + .5, {'blocks': q}, 'arm', what='arm')); s.turn = 0

    def tick(s):
        super().tick(); s.arm(); s.belts(); m = [e for e in s.ents if e.alive and 'usmb_lift' in e.tags]
        if B.bid(s.v.at(*PULLEY)) != 'create:elevator_pulley': s.gone(*s.cabins()); s.v.be.pop(PULLEY, None); s.wait = None; return          # a cabin without its pulley goes by itself
        if not m or not s.script: s.wait = None; return
        if s.v.be.get(PULLEY, {}).get('Running'):
            s.ride -= 0 if s.stuck else 1
            if s.ride == 0: [e.tags.add('usmb_lift_ok') for e in m]
            return
        s.wait = 25 if s.wait is None else s.wait - 1                          # a second after the marker has appeared
        if s.wait <= 0 and all(B.bid(s.v.at(*c)) == B.bid(q[0]) for c, q in B.CABIN.items()):
            s.ride = 400; [(s.v.put(c, AIR), s.v.be.pop(c, None)) for c in B.CABIN]; s.ents.append(mcf.Ent('create:stationary_contraption', PULLEY[0] + .5, 68., PULLEY[2] + .5, {}, 'cabin')); s.v.be[PULLEY] = {'id': 'create:elevator_pulley', 'Running': 1}
            for t in B.LIFT['stops']: c = tuple(t['contact']); s.v.be[c] = dict(s.v.be.get(c, {}), ColumnActive=1)
            top = B.LIFT['stops'][-1]; c, d = tuple(top['contact']), tuple(top['door']); s.v.put(c, s.v.at(*c).replace('powering=false', 'powering=true')); s.v.put(d, s.v.at(*d).replace('open=false', 'open=true'))


def left(s): return play.left(s, ['factory_look'])
def wrong(s): turns = any(e.what == 'arm' for e in s.ents); return [(c, s.v.at(*c)) for c, q in B.CELL.items() if B.bid(s.v.at(*c)) != B.bid(q) and not (turns and c in ARM)] + ([] if len(s.cabins()) == 1 else ['cabins: %d' % len(s.cabins())])
def laid(s): return sum(B.bid(s.v.at(*c)) == B.bid(B.TOW[c]) for c in B.TOW)
def on(s): return sorted(LEVERS[c][:4] for c in LEVERS if 'powered=false' in s.v.at(*c))
def back(s, want=None, but=()): d = diff(s.v, want or LAND) ^ set(but); return not d and not left(s), (len(d), [(c, s.v.at(*c), (want or LAND).at(*c)) for c in sorted(d)[:4]], str(left(s))[:200])
def tanks(s, there=True): [s.v.put(c, TANK if there else LAND.at(*c)) for c in B.TANKS]
def undo(s): typed(s, UNDO); s.log.clear(); return typed(s, UNDO)


def older_zip():
    """a pack with the blocks and letters of the first version, out of the same generator (compared on 2026-12-25 with the real one: the same factory, block for block, and the same record)"""
    f = os.path.join(TMP.name, 'older.zip')
    if not os.path.exists(f): subprocess.run([sys.executable, '-B', os.path.join(HERE, 'factory_pack.py'), f], env={**os.environ, 'FACTORY_OLDER': '1'}, check=True, capture_output=True)
    return f


def older(z, tank=True):
    """a factory that the first version has built, now with the new pack"""
    s = Server(older_zip()); tanks(s, tank); typed(s, START); assert said(s, FINE), says(s)[-3:]; ticks(s, 20); s.exchange(play.pack(z)); s.log.clear(); return s


def main(z, parts=(), quiet=False):
    L = play.Look(quiet); part = lambda n: (not parts or n in parts) and (quiet or print('\n' + n) or True); FOUR = ['biod', 'bone', 'farm', 'food']
    if part('build'):                                                          # build, type again, take away
        s = Server(z); most = [0]; s.on_step = lambda q: most.__setitem__(0, max(most[0], q.tick_cmds)); t = typed(s, START); L('built in %d ticks, busiest tick %d commands' % (t, most[0]), said(s, 'Done. The factory stands', FINE), says(s)); d = diff(s.v, LAND)
        L('only planned places changed', not d - set(B.CELL) - set(B.HOLES) - set(B.LOOSE), sorted(d - PLACES)[:5]); L('every place as planned, one cabin', not wrong(s), wrong(s)[:5]); L('no trouble', not troubles(s), troubles(s)); L('no land stays loaded, nothing booked', not s.forced and not s.sched, left(s)); L('four levers on, everything else off', on(s) == FOUR, on(s))
        q = next(c for c in LEVERS if LEVERS[c].startswith('food')); s.v.put(q, s.v.at(*q).replace('powered=false', 'powered=true')); q = next(c for c in LEVERS if LEVERS[c] == 'iron'); s.v.put(q, s.v.at(*q).replace('powered=true', 'powered=false')); b = s.v.copy(); s.log.clear(); typed(s, START)
        L('two levers changed by hand, typed again: nothing changes', not diff(s.v, b) and said(s, 'Nothing to do'), says(s)); s.log.clear(); typed(s, UNDO); L('the undo asks first', said(s, 'Are you sure') and not diff(s.v, b), says(s)); s.log.clear(); t = typed(s, UNDO)
        L('taken away in %d ticks: the old rock is back, block for block, nothing left behind' % t, *back(s)); L('no trouble', not troubles(s), troubles(s))
    if part('changed'):                                                        # the land has changed a little since the copy: a tunnel, water, an ore dug out
        s = Server(z); rnd = random.Random(5); own = {c: rnd.choice(['minecraft:air', 'minecraft:cave_air', 'minecraft:water[level=0]', 'minecraft:gravel', 'minecraft:dirt', 'minecraft:lava[level=0]']) for c in rnd.sample(sorted(B.CELL), 60) + rnd.sample(sorted(B.SHELL), 40)}
        own.update({(x, 46, 4926): AIR for x in range(-1245, -1235)}); [s.v.put(c, q) for c, q in own.items()]; b = s.v.copy(); typed(s, START); L('done, as planned', said(s, FINE) and not wrong(s), (says(s), wrong(s)[:4])); o = [c for c in B.SHELL if B.bid(s.v.at(*c)) in B.OPEN]; L('the rock behind the walls is closed', not o, o[:5])
        undo(s); L('the undo brings back exactly that land', *back(s, b))
    if part('before'):                                                         # things and people in the way of the start
        for c, q in (((-1240, 46, 4930), 'minecraft:chest[facing=north,type=single,waterlogged=false]'), ((-1200, 55, 4931), 'minecraft:oak_planks'), ((-1250, 44, 4928), 'create:brass_casing')):
            s = Server(z); s.v.put(c, q); b = s.v.copy(); typed(s, START); L('%s in the way: stops, nothing changed' % B.bid(q), said(s, 'STOPPED, nothing was changed') and back(s, b)[0], says(s))
        s = Server(z); p = player(s, -1230.5, 46, 4932.5, 'Friend'); s.type(START, s.players()[0]); ticks(s, 400); L('somebody in the place: waits', not diff(s.v, LAND) and said(s, 'Please leave'), says(s)); p.y = 69; s.settle(6000); L('goes on when they are gone', said(s, FINE), says(s)[-3:])
        s = Server(z, near=False); s.type(START); s.settle(6000); L('typed in the console, nobody there', said(s, FINE), says(s)[-3:]); s = Server(z); s.players()[0].dim = 'minecraft:the_nether'; typed(s, START); L('typed in the nether: refuses', said(s, 'normal world only') and not s.sched, says(s))
    if part('inside'):                                                         # the owner's own things in the finished factory, holes, then the undo
        s = Server(z); typed(s, START); own = {(-1233, 44, 4932): 'minecraft:crafting_table', (-1232, 44, 4932): 'minecraft:lantern[hanging=false,waterlogged=false]', (-1240, 48, 4932): 'minecraft:barrel[facing=up,open=false]', (-1231, 44, 4932): 'minecraft:oak_door[facing=east,half=lower,hinge=left,open=false,powered=false]'}
        assert all(B.CELL[c] == AIR for c in own); [s.v.put(c, q) for c, q in own.items()]; chest = next(c for c in sorted(B.CELL) if B.bid(B.CELL[c]) == 'minecraft:chest'); s.v.be[chest] = {'id': 'minecraft:chest', 'Items': [{'id': 'minecraft:iron_ingot', 'count': 5}]}; s.v.be[-1240, 48, 4932] = {'id': 'minecraft:barrel', 'Items': [{'id': 'minecraft:coal', 'count': 5}]}
        holes = [(-1233, 43, 4932), (-1250, 46, 4940), (-1220, 51, 4930)]; [s.v.put(c, AIR) for c in holes]; s.log.clear(); typed(s, START); L('typed again: the holes are closed, their things stay', said(s, 'whole again') and all(B.bid(s.v.at(*c)) == B.bid(B.CELL[c]) for c in holes) and all(s.v.at(*c) == q for c, q in own.items()), says(s))
        undo(s); L('the undo leaves exactly their things and the chest that holds goods', *back(s, None, set(own) | {chest})); L('as they were, with what is in them', all(s.v.at(*c) == q for c, q in own.items()) and s.v.be.get(chest, {}).get('Items'), s.v.at(*chest)); L('and names them', said(s, 'yours, I leave') or said(s, 'holds things'), says(s))
    if part('stop'):                                                           # the server is stopped in the middle, the record is saved
        n = typed(Server(z), START)
        for k in (30, 80, 100, 110, 125, 140, 170, 200, 240, 280, n - 60, n - 20, n - 4) if not quiet else (150,):
            s = Server(z); s.type(START, s.players()[0]); ticks(s, k); cut(s); typed(s, START); L('stopped after %d ticks, typed again: finished' % k, (said(s, 'Done. The factory') or said(s, 'All is there')) and not wrong(s) and not s.forced, (says(s)[-2:], wrong(s)[:3])); undo(s); L('   and back', *back(s))
        for k in (52, 60, 70, 80, 90, 110, 150, 200) if not quiet else (90,):   # the undo is cut off, then START is typed; and the undo once more
            s = Server(z); typed(s, START); typed(s, UNDO); s.type(UNDO, s.players()[0]); ticks(s, k); cut(s); typed(s, START); L('undo stopped after %d ticks, then start: as planned' % k, (said(s, FINE) or said(s, 'Nothing to do')) and not wrong(s) and not said(s, 'not from me'), (wrong(s)[:3], says(s)[-4:]))
            s.log.clear(); typed(s, UNDO); s.type(UNDO, s.players()[0]); ticks(s, k); cut(s); typed(s, UNDO); typed(s, UNDO); L('   undo stopped, undo again: back, nothing named', back(s)[0] and not said(s, 'yours, I'), (back(s)[1], says(s)))
    if part('powercut'):                                                       # the land is saved chunk by chunk, the record of the pack is not
        rnd = random.Random(8); n = typed(Server(z), START)
        for k in (80, 100, 112, 125, 140, 170, 200, 240, 300, n - 30, n - 4, n) if not quiet else (170,):
            for share in (1., .5) if not quiet else (.5,):
                s = Server(z); disk = play.state(s); s.type(START, s.players()[0]); ticks(s, k); keep = {c for c in CHUNKS if rnd.random() < share}; powercut(s, disk, PLACES, keep); typed(s, START)
                L('power cut after %d ticks, %d of %d chunks saved, typed again: finished' % (k, len(keep), len(CHUNKS)), said(s, 'Done. The factory') and not wrong(s), (says(s)[-3:], wrong(s)[:3])); undo(s); L('   and back', *back(s))
        s = Server(z); typed(s, START); typed(s, UNDO); disk = play.state(s); n = typed(s, UNDO)
        for k in (60, 80, 100, 120, 140, 160, n - 20, n - 4, n) if not quiet else (100,):
            s = Server(z); typed(s, START); typed(s, UNDO); s.type(UNDO, s.players()[0]); ticks(s, k); keep = {c for c in CHUNKS if rnd.random() < (.5 if k % 40 else 1.)}; powercut(s, disk, PLACES, keep); undo(s); L('power cut in the undo after %d ticks, %d chunks saved, typed again: back' % (k, len(keep)), *back(s))
    if part('lift'):
        s = Server(z); s.script = False; typed(s, START); L('without oil_start.js: PROBLEM, not Done', said(s, 'does not hang') and not said(s, FINE), says(s)[-2:]); s.script = True; s.log.clear(); typed(s, START); L('   with it, typed again: Done', said(s, FINE) and not wrong(s), (says(s)[-3:], wrong(s)[:3]))
        s.gone(*s.cabins()); s.log.clear(); typed(s, START); L('the cabin is lost: typed again, a new one', not wrong(s) and said(s, 'whole again'), (says(s), wrong(s)[:3])); s.gone(*s.cabins()); s.log.clear(); s.type('/function factory:lift/again'); ticks(s, 120); L('the script asks for a new cabin', not wrong(s) and not says(s), (wrong(s)[:3], says(s)))
        undo(s); L('and back, no cabin, no marker, no glue', back(s)[0] and all(e.player for e in s.ents), (back(s), s.ents)); s = Server(z); typed(s, START); s.store.clear(); s.ents = [e for e in s.ents if e.player]; s.v.be.pop(PULLEY, None); [s.v.put(c, q[0]) for c, q in B.CABIN.items()]; s.log.clear(); typed(s, START)
        L('record lost and the cabin stands as blocks: typed again, Done', said(s, FINE) and not wrong(s), (says(s)[-3:], wrong(s)[:3])); s = Server(z); s.stuck = True; typed(s, START); a = said(s, 'does not hang'); s.stuck = False; s.log.clear(); typed(s, START); L('the first ride does not end: PROBLEM; typed again: a new cabin, Done', a and said(s, FINE) and not wrong(s), (says(s)[-4:], wrong(s)[:3]))
        undo(s); L('   and back', *back(s))
        for name, dx in (('a vehicle on the place of the lift: stops, nothing changed', 0), ('a vehicle 40 blocks away: does not matter', 40)):
            s = Server(z); s.veh = [mcf.Vehicle((x + dx, y, k) for x in range(-1256, -1248) for y in (69, 70, 71) for k in range(4926, 4931))]; typed(s, START); L(name, said(s, 'a vehicle stands') == (dx == 0) and (said(s, FINE) if dx else back(s)[0]), says(s))
        s = Server(z); e = person(s, -1253.2, 69, 4928.4); typed(s, START); L('a colonist on the place of the lift steps aside', said(s, FINE) and not (-1255 <= e.x <= -1250 and 4926 <= e.z <= 4931), (says(s)[-1:], e))
    if part('field'):                                                          # the saws of the farm arm are not switched on while somebody stands in the field
        s = Server(z); s.type(START, s.players()[0]); ticks(s, 700); p = player(s, -1195.5, 53, 4926.5, 'Friend'); ticks(s, 700); a = on(s); p.x, p.y, p.z = -1240.5, 69., 4920.5; s.settle(9000); L('somebody in the field: the arm waits for them', 'farm' not in a and on(s) == FOUR and said(s, 'stands in the field'), (a, on(s), says(s)[-5:]))
        s = Server(z); s.type(START, s.players()[0]); ticks(s, 700); player(s, -1195.5, 53, 4926.5, 'Friend'); s.settle(9000); L('they do not go: everything but the farm', on(s) == ['biod', 'bone', 'food'] and said(s, 'The farm is switched off'), (on(s), says(s)[-4:]))
    if part('arm'):
        for name, kill in (('the arm of the farm is lost (power cut)', True), ('its bearing taken out by hand, the arm lies there as blocks', False)):
            s = Server(z); typed(s, START); ticks(s, 20); a = [e for e in s.ents if e.what == 'arm']; assert len(a) == 1; s.gone(a[0]) if kill else (s.v.put(BEARING, AIR), ticks(s, 2)); p = player(s, -1195.5, 53, 4926.5, 'Friend'); s.log.clear(); s.type(START, s.players()[0]); ticks(s, 300)
            L('%s: waits while somebody stands in the field' % name, not any(e.what == 'arm' for e in s.ents) and s.sched, says(s)); p.x, p.y, p.z = -1240.5, 69., 4920.5; s.settle(9000); ticks(s, 20); L('   then sets it anew', said(s, 'whole again') and not wrong(s) and sum(e.what == 'arm' for e in s.ents) == 1, (wrong(s)[:3], says(s)[-2:]))
            s.log.clear(); typed(s, START); L('   and again: nothing to do', said(s, 'Nothing to do'), says(s)); undo(s); L('   and back', *back(s))
    if part('belt'): s = Server(z); typed(s, START); s.v.put(BELTS[0][1], AIR); s.belts(); s.log.clear(); typed(s, START); L('a belt broken by hand: whole again', said(s, 'whole again') and not wrong(s), (says(s)[-2:], wrong(s)[:4]))
    if part('renew'):                                                          # a factory that the first version has built, now with the new pack
        glow = lambda s, c: s.v.be.get(c, {}).get('front_text', {}).get('color') == 'white' and bool(s.v.be[c]['front_text'].get('has_glowing_text')); every = lambda s: all(glow(s, c) for c in B.RENEW); T = set(B.TANKS); WAS = set(B.WAS)
        s = older(z); L('before: exactly the 9 places are of the older version', {q[0] for q in wrong(s)} == WAS, wrong(s)[:12]); own = {(-1201, 51, 4936): 'minecraft:glass', (-1233, 44, 4932): 'minecraft:crafting_table'}; [s.v.put(c, q) for c, q in own.items()]
        sign = B.RENEW[5]; s.v.be[sign] = {**s.v.be.get(sign, {}), 'front_text': {'color': 'red', 'has_glowing_text': 0, 'messages': ['"MINE"'] * 4}}; b = s.v.copy(); typed(s, START); want = (WAS - set(own)) | set(B.TOW)
        L('typed again: only the old places and the line to the towers change', diff(s.v, b) == want, (says(s), sorted(diff(s.v, b) ^ want)[:6])); L('their things stay, the rest is as planned', {q[0] for q in wrong(s)} == set(own), wrong(s)[:6]); L('the letters are white and glow, their own sign stays red', all(glow(s, c) for c in B.RENEW if c != sign) and s.v.be[sign]['front_text']['color'] == 'red')
        L('it says so', said(s, 'newer than your factory', 'is laid', 'up to date'), says(s)); L('no trouble', not troubles(s), troubles(s)); b = s.v.copy(); s.log.clear(); typed(s, START); L('once more: nothing to do', not diff(s.v, b) and says(s)[-1:] == ['[Factory] All is there. Nothing to do.'], says(s))
        undo(s); L('undo: only their two things are left (and the tanks)', *back(s, None, set(own) | T)); s = older(z); undo(s); L('undo with the new pack before any start: the land is back', back(s, None, T)[0] and not said(s, 'yours, I'), (back(s, None, T), says(s)))
        s = older(z); s.store.clear(); typed(s, START); L('the record is lost: finds its work, calls nothing foreign, all as planned', said(s, 'I find work of mine') and not wrong(s) and not said(s, 'not from me') and laid(s) == 199, (wrong(s)[:5], says(s)[-3:])); undo(s); L('   and back', *back(s, None, T))
        s = older(z, False); typed(s, START); L('the tanks of the towers are not there: it says so, everything else is done', said(s, 'not laid yet', 'up to date') and not laid(s) and not wrong(s), says(s)); s.log.clear(); typed(s, START); L('   again: still says so', says(s)[2:] == ['[Factory] Everything else is there. Nothing to do.'] and said(s, 'not laid yet'), says(s))
        tanks(s); odd = {(-1150, 67, 4927): 'minecraft:gravel', (-1160, 67, 4927): 'minecraft:grass_block[snowy=false]'}; [s.v.put(c, q) for c, q in odd.items()]; s.log.clear(); typed(s, START); L('   then the tanks come: the line is laid', laid(s) == 199 and said(s, 'is laid'), says(s))
        tanks(s, False); b = s.v.copy(); s.log.clear(); typed(s, START); L('the fuel pack is taken back while the line lies: nothing changes', not diff(s.v, b) and said(s, 'Nothing to do') and not said(s, 'not laid'), says(s)); tanks(s); s.v.put((-1120, 67, 4927), AIR); s.log.clear(); typed(s, START); L('somebody has dug through the line: laid again', laid(s) == 199 and said(s, 'up to date'), says(s))
        undo(s); L('undo: the line goes too, two places as they were on that day', back(s, None, set(odd) | T)[0] and all(B.bid(s.v.at(*c)) == B.bid(q) for c, q in odd.items()), back(s, None, set(odd) | T)); s = older(z); s.v.put((-1130, 67, 4927), 'minecraft:oak_planks'); typed(s, START)
        L('something of theirs in the way: named, no line, no half line, the rest is done', not laid(s) and said(s, '-1130 67 4927', 'is not laid: something') and not wrong(s), (laid(s), says(s))); s = Server(z); tanks(s); typed(s, START); L('first build with the new pack, tanks there', not wrong(s) and laid(s) == 199 and said(s, 'is laid') and every(s), (wrong(s)[:4], says(s))); undo(s); L('   and back', *back(s, None, T))
        for k in (100, 104, 108, 112, 116, 120, 124, 130, 136, 142) if not quiet else (116, 130):          # cut off while the older factory is renewed and the line is laid
            for how in ('stop', 'power cut'):
                s = older(z); disk = play.state(s); s.type(START, s.players()[0]); ticks(s, k); n = laid(s); rnd = random.Random(k); PL = set(B.TOW) | WAS | set(B.RENEW); cut(s) if how == 'stop' else powercut(s, disk, PL, {c for c in sorted({B.chunk(q) for q in PL}) if rnd.random() < .5}); typed(s, START)
                L('%s after %d ticks (%d of 199 laid), typed again: all as planned' % (how, k, n), not wrong(s) and laid(s) == 199 and every(s) and (says(s)[-1:] == ['[Factory] All is there. Nothing to do.'] or said(s, 'up to date')), (wrong(s)[:4], laid(s), says(s)[-3:])); undo(s); L('   and back', *back(s, None, T))
    if part('typed'):                                                          # inner functions typed by hand; the tour
        s = Server(z); s.obj |= {'factory', 'factory_fl'}; [s.type('/function ' + f, s.players()[0]) for f in s.p.fn if f.split(':')[1] not in ('start', 'undo', 'look', 'stop')]; s.settle(3000); L('inner functions typed by hand: nothing happens', not diff(s.v, LAND) and not says(s) and not s.forced, says(s)[:3])
        typed(s, '/function factory:look'); L('look without a factory', said(s, 'no finished factory'), says(s)); s = Server(z); typed(s, START); p = s.players()[0]; seen = [typed(s, '/function factory:look') or (p.x, p.y, p.z) for _ in range(7)]; L('the tour: 6 places, then the first again', len(set(seen)) == 6 and seen[6] == seen[0], seen)
    if not quiet: print('\n' + ('ALL GOOD' if not L.bad else '%d BAD' % L.bad))
    return L.bad


def search(z, runs, seed, quiet=False):
    """random stops and power cuts, typed again until it says that it is finished: the factory must stand with nothing wrong, the undo must bring the land back"""
    rnd = random.Random(seed); bad, first = 0, None; ALL = sorted(PLACES | set(B.TOW)); CK = sorted({B.chunk(c) for c in ALL}); TK = {c: TANK for c in B.TANKS}; END = ('The factory stands', 'whole again', 'All is there', 'up to date'); keepsake = lambda s: {**play.state(s), 'ents': copy.deepcopy(s.ents), 'be': copy.deepcopy(s.v.be)}

    def broken(s, disk, how):
        """stop = everything is saved, only what was booked may be lost; power cut = the land of `disk` in the chunks that were not saved, the record of `disk` or the newest one; creatures are saved in files of their own"""
        if how == 'stop': s.sched = [] if rnd.random() < .5 else s.sched; s.forced = {q: s.t for q in s.forced}; return 'stop'
        share = rnd.choice((0., .3, .6, 1.)); saved = {c for c in CK if rnd.random() < share}; record = rnd.random() < .3; now = play.state(s); powercut(s, {**disk, **({k: now[k] for k in ('store', 'obj', 'scores', 'forced')} if record else {})}, ALL, saved); s.wait = None
        if rnd.random() >= .5: s.ents = [e for e in s.ents if e.player] + [copy.deepcopy(e) for e in disk['ents'] if not e.player]
        if s.cabins(): s.ride = 400                                            # after a start of the server the script lets a cabin without the second tag ride once more
        return 'power cut (%d of %d chunks, record %s)' % (len(saved), len(CK), 'saved' if record else 'lost')

    def again(s, line, done):
        for _ in range(3):
            s.log.clear(); typed(s, line, 12000)
            if any(said(s, w) for w in done): return True
        return False
    for r in range(runs):
        was = rnd.random() < .5; tale = ['older factory'] if was else []; s = Server(z); tanks(s)
        if was:
            if first is None: first = keepsake(older(z))
            s.v, s.v.be, s.store, s.obj, s.scores, s.ride = first['v'].copy(), copy.deepcopy(first['be']), copy.deepcopy(first['store']), set(first['obj']), dict(first['scores']), 0; s.ents += [copy.deepcopy(e) for e in first['ents'] if not e.player]
        disk = keepsake(s)
        if rnd.random() < .45:                                                 # the older pack is cut off in the middle of its work, then the new one takes its place
            s.exchange(play.pack(older_zip())); line, most = (UNDO, 260) if was else (START, 900); was and typed(s, UNDO); s.type(line, s.players()[0]); m = rnd.randint(5, most); ticks(s, m); tale += ['%s with the older pack %d ticks' % (line.split(':')[1], m), broken(s, disk, rnd.choice(('stop', 'power')))]; s.sched = []; s.exchange(play.pack(z)); disk = keepsake(s)
        for _ in range(rnd.choice((1, 1, 2))): s.type(START, s.players()[0]); m = rnd.randint(5, 170 if was else 900); ticks(s, m); tale += ['start %d ticks' % m, broken(s, disk, rnd.choice(('stop', 'power', 'power')))]; disk = keepsake(s) if rnd.random() < .5 else disk; ticks(s, 80)
        ok = again(s, START, END); w = wrong(s) + [c for c in B.TOW if B.bid(s.v.at(*c)) != B.bid(B.TOW[c])]
        if not ok or w: bad += 1; print('BAD  run', r, tale, says(s)[-3:], len(w), w[:4], flush=True); continue
        if rnd.random() < .6: disk = keepsake(s); typed(s, UNDO); s.type(UNDO, s.players()[0]); m = rnd.randint(5, 260); ticks(s, m); tale += ['undo %d ticks' % m, broken(s, disk, rnd.choice(('stop', 'power', 'power')))]; ticks(s, 80)
        for _ in range(4):
            undo(s)
            if said(s, 'The factory is gone') or said(s, 'no record of a factory'): break
            typed(s, START, 12000)
        d = diff(s.v, LAND) - set(TK)
        if d or left(s): bad += 1; print('BAD  run', r, tale, says(s)[-3:], len(d), [(c, s.v.at(*c), LAND.at(*c)) for c in sorted(d)[:4]], str(left(s))[:200], flush=True)
        elif not quiet: print('ok   run', r, tale, flush=True)
    if not quiet: print('%d runs with seed %d, %d BAD' % (runs, seed, bad))
    return bad


if __name__ == '__main__':
    a = sys.argv[1:]; f = a.pop(0) if a and a[0].endswith('.zip') else None
    if not f:
        f = os.path.join(TMP.name, 'factory_pack.zip')
        with open(f, 'wb') as out: out.write(B.make()[0])
    sys.exit(1 if (search(f, int(a[1]), int(a[2])) if a[:1] == ['random'] else main(f, a)) else 0)
