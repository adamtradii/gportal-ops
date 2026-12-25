#!/usr/bin/env python3
"""Plays the power station's pack offline, in the small model of the game (scripts/groundpack), on the old land that the pack has on record: 2 to 3 minutes for everything, no server.

    python3 scripts/power/play_power.py [file.zip] [part ...]        without a zip the pack is written fresh; parts: build changed before inside stop powercut lifts typed factory
    OLDER=<older power_pack.zip> python3 scripts/power/play_power.py older        the station of an older pack stands, then the new pack comes (an older one: git show <commit>:pack/datapacks/power_pack.zip > <file>)

Liquids do not flow and machines do not run here: that is what the lab farm is for (docs/airbase/POWER.md, "How to change it"). scripts/test_power_pack.py plays a part of this at every test."""
import os, pathlib, random, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'groundpack'), os.path.join(HERE, '..', 'factory')]
import mcf  # noqa: E402
import play  # noqa: E402
import power_pack as B  # noqa: E402
from play import cut, diff, player, person, powercut, said, says, ticks, troubles, typed  # noqa: E402

START, UNDO, FINE, AIR = '/function power:start', '/function power:undo', 'Self-check passed', B.AIR
BOX = (-1310, 40, 4750, -1200, 130, 4970); LAND = play.land(B.L, BOX, 68)
BATTERY = [c for c in B.CELL if B.WHAT[c].startswith(('battery', 'charge reader'))]; CHUNKS = sorted({B.chunk(c) for c in B.CELL}); PLACES = set(B.CELL) | B.MOVING | {c for c, q in B.JOIN}


class Server(mcf.Server):
    """what the machines do that the pack waits for: the battery lights the first lamp when it is whole; oil_start.js and the pulleys hang the cabins on their ropes and let them ride once"""
    works = script = True

    def __init__(s, z): super().__init__(LAND.copy(), play.pack(z)); s.wait, s.ride = {}, {}
    def cabins(s): return [e for e in s.ents if e.alive and e.type == 'create:stationary_contraption']

    def tick(s):
        super().tick(); whole = s.works and all(B.bid(s.v.at(*c)) == B.bid(B.CELL[c]) for c in BATTERY)
        if B.bid(s.v.at(*B.LAMP1)) == 'minecraft:redstone_lamp': s.v.put(B.LAMP1, 'minecraft:redstone_lamp[lit=%s]' % str(whole).lower())
        for l in B.LIFTS: s.hang(l)

    def hang(s, l):
        J, k, (x0, y0, z0, x1, y1, z1) = l['J'], l['key'], l['box']; p = tuple(J['pulley']); here = lambda e: x0 <= e.x <= x1 + 1 and y0 <= e.y <= y1 + 1 and z0 <= e.z <= z1 + 1; marker = [e for e in s.ents if e.alive and l['tag'] in e.tags and here(e)]
        if B.bid(s.v.at(*p)) != 'create:elevator_pulley':                       # a cabin without its pulley goes by itself
            for e in s.cabins(): e.alive = not here(e)
            s.ents = [e for e in s.ents if e.alive]; s.v.be.pop(p, None); s.wait[k] = None; return
        if not marker or not s.script: s.wait[k] = None; return
        if s.v.be.get(p, {}).get('Running'):
            s.ride[k] = s.ride.get(k, 0) - 1
            if s.ride[k] == 0: [e.tags.add('usmb_lift_ok') for e in marker]
            return
        s.wait[k] = 25 if s.wait.get(k) is None else s.wait[k] - 1              # a second after the marker has appeared
        if s.wait[k] <= 0 and all(B.bid(s.v.at(*c)) == B.bid(q[0]) for c, q in l['cabin'].items()):
            s.ride[k] = 400; [(s.v.put(c, AIR), s.v.be.pop(c, None)) for c in l['cabin']]
            s.ents.append(mcf.Ent('create:stationary_contraption', p[0] + .5, J['stops'][0]['stand_y'] - 1., p[2] + .5, {}, 'cabin')); s.v.be[p] = {'id': 'create:elevator_pulley', 'Running': 1}
            for t in J['stops']: c = tuple(t['contact']); s.v.be[c] = dict(s.v.be.get(c, {}), ColumnActive=1)


def left(s): return play.left(s, ['power_look'])
def wrong(s): return [(c, s.v.at(*c)) for c, q in B.CELL.items() if c not in B.MOVING and B.bid(s.v.at(*c)) != B.bid(q)] + ([] if len(s.cabins()) == len(B.LIFTS) else ['cabins: %d' % len(s.cabins())])
def back(s, want=None): d = diff(s.v, want or LAND); return not d and not left(s), (len(d), [(c, s.v.at(*c), (want or LAND).at(*c)) for c in sorted(d)[:4]], str(left(s))[:200])
def joined(s): return all(B.bid(s.v.at(*c)) == B.bid(q) for c, q in B.JOIN)


def factory(s, stands):
    """the finished factory is laid as blocks, or the old land comes back in its places. The two shared cables come and go with it, as in the real packs"""
    import factory_pack as F
    [s.v.put(c, q if stands else LAND.at(*c)) for c, q in list(F.CELL.items()) + B.JOIN if s.v.inside(*c)]


def main(z, parts=(), quiet=False):
    L = play.Look(quiet); part = lambda n: (not parts or n in parts) and (quiet or print('\n' + n) or True)

    def server(near=True):
        s = Server(z)
        if near: player(s, -1270.5, 69, 4800.5)
        return s
    def undo(s): typed(s, UNDO); s.log.clear(); return typed(s, UNDO)
    if part('build'):                                                          # build, type again, take away
        s = server(); most = [0]; s.on_step = lambda q: most.__setitem__(0, max(most[0], q.tick_cmds)); t = typed(s, START); L('built in %d ticks, busiest tick %d commands' % (t, most[0]), said(s, 'Done. The power station runs', FINE), says(s)); d = diff(s.v, LAND)
        L('only planned places changed', not d - PLACES - set(B.LOOSE) - set(B.GRASS), sorted(d - PLACES)[:5]); L('every place as planned', not wrong(s), wrong(s)[:5]); L('no trouble', not troubles(s), troubles(s)); L('no land stays loaded, nothing booked', not s.forced and not s.sched, left(s))
        b = s.v.copy(); s.log.clear(); typed(s, START); L('typed again: nothing to do', said(s, 'All is there. Nothing to do.') and not diff(s.v, b), says(s)); s.log.clear(); typed(s, UNDO); L('the undo asks first', said(s, 'Are you sure') and not diff(s.v, b), says(s))
        s.log.clear(); t = typed(s, UNDO); L('taken away in %d ticks: the land is back, block for block, nothing left behind' % t, *back(s)); L('it says so', said(s, 'block for block'), says(s)); L('no trouble', not troubles(s), troubles(s))
    if part('changed'):                                                        # the land has changed a little since the copy
        s = server(); rnd = random.Random(5); rock = [c for c in sorted(B.CELL) if B.ZONE[c] == 'rock']; [s.v.put(c, rnd.choice(['minecraft:air', 'minecraft:cave_air', 'minecraft:gravel', 'minecraft:dirt', 'minecraft:short_grass', 'minecraft:snow[layers=1]'])) for c in rnd.sample(rock, 90)]
        b = s.v.copy(); typed(s, START); L('done, as planned', said(s, FINE) and not wrong(s), (says(s), wrong(s)[:4])); undo(s); same = lambda x, y: B.bid(x) == B.bid(y) or {B.bid(x), B.bid(y)} <= set(B.VOID); d = [c for c in diff(s.v, b) if not same(s.v.at(*c), b.at(*c))]
        L('the undo brings back that land, not the copy', not d, [(c, s.v.at(*c), b.at(*c)) for c in d][:6])
    if part('before'):                                                         # things and people in the way of the start
        for want, q in (((-1259, 72, 4814), 'minecraft:chest[facing=north,type=single,waterlogged=false]'), ((-1244, 110, 4857), 'minecraft:oak_planks'), ((-1256, 69, 4783), 'create:brass_casing'), ((-1245, 69, 4810), 'minecraft:stone')):
            c = min((k for k in B.CELL if B.bid(B.OLD[k]) in B.VOID or k == want), key=lambda k: sum(abs(a - b) for a, b in zip(k, want))); s = server(); s.v.put(c, q); b = s.v.copy(); typed(s, START); L('%s in the way: stops, nothing changed' % B.bid(q), said(s, 'STOPPED, nothing was changed') and back(s, b)[0], says(s))
        s = server(); s.veh = [mcf.Vehicle((x, y, k) for x in range(-1262, -1258) for y in (69, 70) for k in range(4808, 4814))]; typed(s, START); L('a vehicle in the hall: stops, nothing changed', said(s, 'a vehicle stands') and back(s)[0], says(s))
        s = server(); s.veh = [mcf.Vehicle((x, y, k) for x in range(-1290, -1286) for y in (69, 70) for k in range(4808, 4814))]; typed(s, START); L('a vehicle beside it: does not matter', said(s, FINE), says(s))
        s = server(); p = player(s, -1252.5, 69, 4806.5, 'Friend'); s.type(START, s.players()[0]); ticks(s, 500); L('somebody in the hall: waits', not diff(s.v, LAND) and said(s, 'Please leave'), says(s)); p.x = -1290.; s.settle(9000); L('goes on when they are gone', said(s, FINE), says(s)[-3:])
        s = server(near=False); s.type(START); s.settle(6000); L('typed in the console, nobody there', said(s, FINE), says(s)[-3:]); s = server(); s.players()[0].dim = 'minecraft:the_nether'; typed(s, START); L('typed in the nether: refuses', said(s, 'normal world only') and not s.sched, says(s))
        s = server(); s.works = False; typed(s, START); L('the battery does not answer: PROBLEM, not Done', said(s, 'does not answer') and not said(s, FINE), says(s)[-2:]); s.works = True; s.log.clear(); typed(s, START); L('   typed again: Done', said(s, FINE), says(s)[-4:])
    if part('inside'):                                                         # the owner's own things in the finished station, holes, then the undo
        s = server(); typed(s, START); free = [c for c in sorted(B.CELL) if B.bid(B.CELL[c]) == AIR and c not in B.MOVING]
        own = {free[3]: 'minecraft:crafting_table', free[len(free) // 2]: 'minecraft:barrel[facing=up,open=false]', B.CELLAT: 'mekanism:advanced_induction_cell', (-1256, 69, 4784): 'mekanism:energized_smelter[active=false,facing=south]', (-1250, 69, 4790): 'minecraft:chest[facing=north,type=single,waterlogged=false]'}
        holes = [(-1246, 72, 4805), (-1251, 70, 4808), (-1240, 106, 4860)]; [s.v.put(c, q) for c, q in own.items()]; [s.v.put(c, AIR) for c in holes]; s.log.clear(); typed(s, START)
        L('typed again: the holes are closed, their things stay', said(s, 'whole again') and all(B.bid(s.v.at(*c)) == B.bid(B.CELL[c]) for c in holes) and all(s.v.at(*c) == q for c, q in own.items()), says(s))
        undo(s); d = diff(s.v, LAND); L('the undo leaves exactly their things, as they were', d == set(own) and all(s.v.at(*c) == q for c, q in own.items()), sorted(d ^ set(own))[:6]); L('and names them', said(s, 'This block is yours'), says(s))
    if part('stop'):                                                           # the server is stopped in the middle, the record is saved
        n = typed(server(), START)
        for k in (30, 70, 90, 96, 100, 110, 125, 140, 160, 180, 200, 220, n - 30, n - 8, n - 3) if not quiet else (100, 160):
            s = server(); s.type(START, s.players()[0]); ticks(s, k); cut(s); typed(s, START); L('stopped after %d ticks, typed again: finished' % k, (said(s, 'Done. The power') or said(s, 'All is there')) and not wrong(s), (says(s)[-2:], wrong(s)[:3])); undo(s); L('   and back', *back(s))
    if part('powercut'):                                                       # the land is saved chunk by chunk, the record of the pack is not
        rnd = random.Random(8); n = typed(server(), START)
        for k in (70, 90, 96, 100, 110, 125, 140, 160, 180, 200, n - 30, n - 4, n) if not quiet else (125, n - 4):
            for share in (1., .5) if not quiet else (.5,):
                s = server(); disk = play.state(s); s.type(START, s.players()[0]); ticks(s, k); keep = {c for c in CHUNKS if rnd.random() < share}; powercut(s, disk, PLACES, keep); typed(s, START)
                L('power cut after %d ticks, %d of %d chunks saved, typed again: finished' % (k, len(keep), len(CHUNKS)), said(s, 'Done. The power') and not wrong(s), (says(s)[-3:], wrong(s)[:3])); undo(s); L('   and back', *back(s))
        s = server(); typed(s, START); typed(s, UNDO); disk = play.state(s); n = typed(s, UNDO)
        for k in (60, 80, 90, 100, 120, 140, 160, n - 20, n - 4, n) if not quiet else (100,):
            s = server(); typed(s, START); typed(s, UNDO); s.type(UNDO, s.players()[0]); ticks(s, k); keep = {c for c in CHUNKS if rnd.random() < (.5 if k % 40 else 1.)}; powercut(s, disk, PLACES, keep); undo(s); L('power cut in the undo after %d ticks, %d chunks saved, typed again: back' % (k, len(keep)), *back(s))
    if part('lifts'):
        s = server(); s.script = False; typed(s, START); L('without the new oil_start.js: PROBLEM, not Done', said(s, 'does not hang') and not said(s, FINE), says(s)[-2:]); s.script = True; s.log.clear(); typed(s, START); L('with it, typed again: Done', said(s, FINE) and not wrong(s), (says(s)[-3:], wrong(s)[:3]))
        s.cabins()[0].alive = False; s.ents = [e for e in s.ents if e.alive]; s.log.clear(); typed(s, START); L('a cabin is lost: typed again, a new one', not wrong(s) and said(s, 'whole again'), (says(s), wrong(s)[:3]))
        for l in B.LIFTS: s.ents = [e for e in s.ents if not (e in s.cabins() and l['box'][0] <= e.x <= l['box'][3] + 1 and l['box'][2] <= e.z <= l['box'][5] + 1)]; s.log.clear(); s.type('/function ' + l['J']['again']); ticks(s, 120); L('the script asks for a new cabin: %s' % l['name'], not wrong(s) and not says(s), (wrong(s)[:3], says(s)))
        undo(s); L('and back, no cabin, no marker, no glue', back(s)[0] and all(e.player for e in s.ents), (back(s), s.ents)); s = server(); p = B.LIFTS[-1]['J']['pulley']; e = person(s, p[0] + .3, 69, p[2] + .4); typed(s, START); L('a colonist on the place of a lift steps aside', said(s, FINE) and e.x < -1260, (says(s)[-1:], e))
    if part('typed'):                                                          # inner functions typed by hand; the tour
        s = server(); s.obj |= {'power', 'power_fl'}; [s.type('/function ' + f, s.players()[0]) for f in s.p.fn if f.split(':')[1] not in ('start', 'undo', 'look', 'stop')]; s.settle(3000); L('inner functions typed by hand: nothing happens', not diff(s.v, LAND) and not says(s) and not s.forced, says(s)[:3])
        typed(s, '/function power:look'); L('look without a station', said(s, 'no finished power station'), says(s)); s = server(); typed(s, START); p = s.players()[0]; seen = [typed(s, '/function power:look') or (p.x, p.y, p.z) for _ in range(9)]; L('the tour: 8 places, then the first again', len(set(seen)) == 8 and seen[8] == seen[0], seen)
    if part('factory'):                                                        # the underground factory comes and goes while the station stands; both packs set the same two cables
        import factory_pack as F
        both = set(F.CELL) & PLACES - {c for c, q in B.JOIN}; L('no place is used by both packs', not both, sorted(both)[:5]); s = server(); factory(s, True); withf = s.v.copy(); mine = {c for c, q in B.JOIN} | {B.JSIGN}
        for order in ('FPfPp FPfPFPp FPfPFpf FPfPFfp PFPp PFpf PFfPp FPfp FPp FPpf' if not quiet else 'FPfPFPp PFfPp').split():          # F f = the factory and its undo, P p = the station and its undo
            s, stands, built, bad = server(), False, False, []
            for k in order:
                b, was = s.v.copy(), joined(s); s.log.clear()
                if k in 'Ff': stands = k == 'F'; factory(s, stands)
                elif k == 'p': undo(s); built = False
                else:
                    typed(s, START); d = diff(s.v, b); want, may = (FINE, PLACES | mine | set(B.LOOSE) | set(B.GRASS)) if not built else ('Nothing to do', set()) if was else ('whole again', mine); built = True
                    if not said(s, want) or not joined(s) or d - may: bad.append((want, says(s)[-2:], sorted(d - may)[:3]))
            ok, why = back(s, withf if stands else None); L('%-8s every start line says and does the right thing, the two cables are there after it; at the end the land %s' % (order, 'with the factory, its two cables stay' if stands else 'as at the beginning'), ok and not bad, (bad, why) if bad or not ok else '')
        s = server(); factory(s, True); better = [(B.JOIN[0][0], 'mekanism:ultimate_universal_cable'), (B.JOIN[1][0], 'refinedstorage:red_cable')]; [s.v.put(c, q) for c, q in better]; typed(s, START); a = said(s, FINE); s.log.clear(); typed(s, START); a = a and said(s, 'Nothing to do'); undo(s)
        L('a better and a coloured cable of a player there: right too, and they stay', a and all(s.v.at(*c) == q for c, q in better), says(s)[-2:])
    if parts and 'older' in parts:                                             # the pack is exchanged while the station of an older version stands
        s = Server(os.environ['OLDER']); player(s, -1270.5, 69, 4800.5); typed(s, START); a = said(s, FINE); s.exchange(play.pack(z)); b = s.v.copy(); s.log.clear(); typed(s, START); d = diff(s.v, b); L('the station of the older pack, then this one: nothing to do, not one block changes', a and said(s, 'Nothing to do') and not d, (says(s)[-2:], sorted(d)[:5]))
        undo(s); L('   undo with this one: the land is back', *back(s))
    if not quiet: print('\n' + ('ALL GOOD' if not L.bad else '%d BAD' % L.bad))
    return L.bad


if __name__ == '__main__':
    a = sys.argv[1:]; f = a.pop(0) if a and a[0].endswith('.zip') else None
    with tempfile.TemporaryDirectory() as d:
        if not f: f = os.path.join(d, 'power_pack.zip'); pathlib.Path(f).write_bytes(B.make()[0])
        bad = main(f, a)
    sys.exit(1 if bad else 0)
