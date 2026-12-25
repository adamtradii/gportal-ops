#!/usr/bin/env python3
"""Plays the typed lines of the turbolift's pack offline, in the small model of the game (scripts/groundpack), on the old land that the pack has on record; no server.

    python3 scripts/turbolift/play_turbolift.py [file.zip] [part ...]      without a zip the pack is written fresh; without parts everything (about a minute)
        parts: build changed way oil broken inside stop powercut typed

The rides (players who walk, click, sneak, leave, stops and power cuts in the middle) have a model of their own: play_rides.py. How a door looks and what a player sees needs the real game: docs/airbase/TURBOLIFT.md,
"How to change it". scripts/test_turbolift_pack.py plays a part of both at every test."""
import os, pathlib, random, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'groundpack')]
import mcf  # noqa: E402
import play  # noqa: E402
import turbolift_pack as B  # noqa: E402
from play import cut, diff, person, player, powercut, said, says, ticks, typed  # noqa: E402

START, UNDO, FINE, N, AIR = '/function turbolift:start', '/function turbolift:undo', 'Self-check passed', len(B.ALL), B.AIR; DONE = 'Done. %d cabins stand and work' % N; THERE = 'All is there. Nothing to do. %d cabins' % N
BOX = (-1330, 60, 4700, -990, 126, 5045); LAND = play.land(B.L, BOX, 68); PUMP, BEARING = (-1106, 75, 4724), 'createdieselgenerators:pumpjack_bearing[facing=north]'; LAND.put(PUMP, BEARING)          # the oil station stands
NEW = {c: q for s in B.ALL for c, q in s.new.items()}; OF = {c: s for s in B.ALL for c in s.new}; CHUNKS = sorted({(c[0] >> 4, c[2] >> 4) for c in NEW}); BY = {s.name: s for s in B.ALL}
KINDS = dict(flowers='poppy dandelion', saplings='oak_sapling', leaves='oak_leaves', replaceable='air water lava short_grass', wool_carpets='white_carpet', buttons='stone_button', all_signs='oak_sign', pressure_plates='oak_pressure_plate', banners='white_banner', rails='rail')          # lists of the game itself that the pack asks for: a few kinds are enough here

KNOWN = {('Great Hall', 'door'), ('Great Hall', 'floor'), ('Machine hall', 'door'), ('Machine hall', 'floor'), ('Hilltop', 'door'), ('Supply depot', 'floor')}          # broken here, where solid blocks were before: start says that something foreign is in the way


def Server(z, near=True):
    p = play.pack(z); p.tags['block'].update({'minecraft:' + k: ['minecraft:' + q for q in v.split()] for k, v in KINDS.items()}); s = mcf.Server(LAND.copy(), p); s.type('/function turbolift:load')
    if near: player(s, -1240, 69, 4915)
    return s


def troubles(s): return {k: v for k, v in play.troubles(s).items() if not ('not loaded' in k and 'turbolift:door/' in k)}          # `stop` shuts every door, also where no land is awake: the game skips these, and nobody is near such a cabin
def wrong(s, but=()): return [(c, s.v.at(*c), q) for c, q in NEW.items() if OF[c].name not in but and B.bid(s.v.at(*c)) != B.bid(q)]
def left(s): q = play.left(s, ['turbolift']); q['storage'] = {k: v for k, v in q.get('storage', {}).items() if k.endswith((':base', ':undo'))}; return {k: v for k, v in q.items() if v}
def back(s, want=None, but=()): d = diff(s.v, want or LAND) ^ set(but); return not d and not left(s), (len(d), [(c, s.v.at(*c), (want or LAND).at(*c)) for c in sorted(d)[:4]], str(left(s))[:200])
def undo(s): typed(s, UNDO); s.log.clear(); return typed(s, UNDO)
def restart(s): cut(s); s.type('/function turbolift:load'); s.settle(3000)        # after a stop the pack goes on by itself, 10 seconds after the server is up


def main(z, parts=(), quiet=False):
    L = play.Look(quiet); part = lambda n: (not parts or n in parts) and (quiet or print('\n' + n) or True); hall = BY['Great Hall']
    if part('build'):
        s = Server(z); t = typed(s, START); L('built in %d ticks' % t, said(s, DONE, FINE), says(s)); L('only the places of the cabins changed, all as planned', not wrong(s) and not diff(s.v, LAND) - set(NEW), (wrong(s)[:4], sorted(diff(s.v, LAND) - set(NEW))[:4])); L('no trouble', not troubles(s), troubles(s)); L('no land stays loaded, nothing booked', not s.forced and not s.sched, left(s))
        b = s.v.copy(); s.log.clear(); typed(s, START); L('typed again: nothing changes', said(s, THERE) and not diff(s.v, b), says(s)); s.log.clear(); typed(s, '/function turbolift:check'); L('check: all complete', said(s, 'Self-check passed: all %d cabins are complete and switched on' % N), says(s)); s.log.clear(); typed(s, '/function turbolift:stop'); L('stop', said(s, 'is switched off') and not diff(s.v, b), says(s))
        s.log.clear(); typed(s, '/function turbolift:check'); L('check: complete, but switched off', said(s, 'complete, but switched off'), says(s)[:3]); s.log.clear(); typed(s, START); L('start switches it on', said(s, THERE), says(s)); s.log.clear(); typed(s, UNDO); L('the undo asks first', said(s, 'Are you sure') and not diff(s.v, b), says(s)); s.log.clear(); t = typed(s, UNDO)
        L('taken away in %d ticks: the old land is back, block for block, nothing left behind' % t, said(s, 'Done. The turbolift is gone, the old land is back') and back(s)[0], (back(s), says(s))); L('no trouble', not troubles(s), troubles(s))
    if part('changed'):                                                        # the land has changed a little since the copy: a flower, a path, grass that turned to earth
        s = Server(z); rnd = random.Random(3); own = {}
        for b in B.ALL:
            g = [c for c in b.new if B.bid(b.old[c]) == 'minecraft:grass_block']
            for c in rnd.sample(g, min(3, len(g))): own[c] = rnd.choice(['minecraft:dirt', 'minecraft:dirt_path', 'minecraft:coarse_dirt'])
            for c in [c for c in b.new if c[1] == b.fy + 1 and B.bid(b.old[c]) == AIR][:2]: own[c] = rnd.choice(['minecraft:poppy', 'minecraft:short_grass'])
        [s.v.put(c, q) for c, q in own.items()]; b = s.v.copy(); typed(s, START); L('%d places are different from my copy, all nature: built' % len(own), said(s, DONE, FINE) and not wrong(s), (says(s), wrong(s)[:4])); undo(s); L('the undo brings back exactly that land', *back(s, b))
    if part('way'):                                                            # something is in the way of one cabin: the others are built all the same
        for name, how in (('a chest in the place', lambda s, c: s.v.put(c, 'minecraft:chest[facing=north,type=single,waterlogged=false]')), ('planks in front of the door', lambda s, c: s.v.put(hall.cell(0, 1, -3), 'minecraft:oak_planks')), ('a vehicle in the place', lambda s, c: s.veh.append(mcf.Vehicle([c])))):
            s = Server(z); c = hall.cell(0, 2, 0); how(s, c); typed(s, START); L('%s: this cabin not, the other %d yes' % (name, N - 1), said(s, 'Great Hall: not built', '%d cabins stand and work' % (N - 1)) and not wrong(s, ['Great Hall']) and all(B.bid(s.v.at(*q)) != B.DOOR for q in hall.new), says(s))
            s.v.put(c, LAND.at(*c)); s.v.put(hall.cell(0, 1, -3), AIR); s.veh = []; s.log.clear(); typed(s, START); L('   taken away and typed again: all stand', said(s, DONE) and not wrong(s), says(s)); undo(s); L('   and back', *back(s))
        s = Server(z); p = player(s, *hall.pt(0, 0, 0), 'Friend'); s.type(START, s.players()[0]); ticks(s, 400); L('somebody stands there: waits', said(s, 'somebody stands in the place of the cabin') and not diff(s.v, LAND), says(s)); p.x += 20; s.settle(3000); L('   goes on when they are gone', said(s, DONE) and not wrong(s), says(s)[-2:])
        s = Server(z); e = person(s, *hall.pt(0, 0, 0)); typed(s, START); L('a colonist stands there: steps in front of the door', said(s, DONE) and abs(e.z - hall.pt(0, 0, -3.6)[2]) < .1 and not wrong(s), (e.x, e.y, e.z)); s = Server(z, near=False); s.type(START); s.settle(3000); L('typed in the console, nobody there', said(s, DONE), says(s)[-2:])
        s = Server(z); s.players()[0].dim = 'minecraft:the_nether'; typed(s, START); L('typed in the nether: refuses', said(s, 'normal world only') and not s.sched, says(s))
    if part('oil'):                                                            # the oil station is not there yet
        s = Server(z); s.v.put(PUMP, AIR); typed(s, START); L('without the oil station: %d cabins, and it says so' % (N - 1), said(s, 'Oil station: no cabin yet', '%d cabins stand and work' % (N - 1)) and not wrong(s, ['Oil station']), says(s)); s.log.clear(); typed(s, START); L('   again: still says so', said(s, 'Oil station: no cabin yet', 'All is there'), says(s))
        s.v.put(PUMP, BEARING); s.log.clear(); typed(s, START); L('   then it stands: the last cabin comes', said(s, DONE) and not wrong(s), says(s)); s.v.put(PUMP, AIR); s.log.clear(); typed(s, START); L('   it is taken away again: its cabin stays', said(s, THERE), says(s)); undo(s); s.v.put(PUMP, BEARING); L('   and back', *back(s))
    if part('broken'):                                                         # KNOWN lists what this version does not do right yet (docs/airbase/TURBOLIFT.md, "Known and still open"): whoever cures it takes the names out
        s = Server(z); typed(s, START); b = BY['Headquarters']; holes = [b.cell(2, 2, 1), b.cell(0, 4, 0), *(b.cell(x, 1 + y, -2) for x, y in B.C.PART), b.sign]; [s.v.put(c, AIR) for c in holes]; s.log.clear(); typed(s, '/function turbolift:check'); L('door, wall, lamp and sign broken: check says so and changes nothing', said(s, 'Headquarters: not complete', '%d of %d cabins are complete' % (N - 1, N)) and len(wrong(s)) == len(holes), says(s))
        s.log.clear(); typed(s, START); L('   start repairs it', said(s, DONE) and not wrong(s), (says(s), wrong(s)[:3])); undo(s); L('   and back', *back(s))
        for b in B.ALL if not quiet else [BY['Great Hall'], BY['South gate']]:
            for what, holes in (('door', [b.cell(x, 1 + y, -2) for x, y in B.C.PART]), ('floor', [b.cell(1, 0, 0)])):
                s = Server(z); typed(s, START); [s.v.put(c, AIR) for c in holes]; s.log.clear(); typed(s, START); a = not wrong(s); L('%s, %s broken: start %s' % (b.name, what, 'repairs it' if a else 'does NOT repair it (known)'), a or (b.name, what) in KNOWN, says(s)[-4:])
                if not a: undo(s); L('   undo: the land is back', *back(s)); typed(s, START); L('   then start: whole again', said(s, DONE) and not wrong(s), says(s)[-3:]); continue
                undo(s); o, text = back(s); L('   undo: %s' % ('the land is back' if o else 'the land is back but for the block that was broken (known)'), o or what == 'floor' and diff(s.v, LAND) == set(holes), text)
    if part('inside'):                                                         # the owner's own things in the finished cabins, then the undo
        s = Server(z); typed(s, START); c = hall.cell(1, 1, 0); s.v.put(c, 'minecraft:chest[facing=north,type=single,waterlogged=false]'); undo(s); L('a chest in a cabin: this cabin stays, the others go', said(s, 'Great Hall: this cabin stays', 'Not finished') and s.v.at(*c).startswith('minecraft:chest') and all(q in hall.new or q == c for q in diff(s.v, LAND)), says(s))
        s.v.put(c, AIR); undo(s); L('   taken out, undo again: all gone', *back(s)); s = Server(z); typed(s, START); p = player(s, *hall.pt(0, 0, 0), 'Friend'); typed(s, UNDO); s.log.clear(); s.type(UNDO, s.players()[0]); ticks(s, 300); L('somebody is in a cabin: waits, the door stands open', said(s, 'Please step out, I wait') and 'open=true' in s.v.at(*hall.ctl), says(s)); p.x += 20; s.settle(3000); L('   then goes on', *back(s))
    if part('stop'):
        n = typed(Server(z), START)
        for k in (4, 12, 40, 60, 80, 100, 120, 160, n - 2) if not quiet else (60, 120):
            s = Server(z); s.type(START, s.players()[0]); ticks(s, k); restart(s); a = says(s); s.log.clear(); typed(s, START); L('stopped after %d ticks: goes on by itself, typed again: all is there' % k, (said(s, THERE) or said(s, DONE)) and not wrong(s) and not s.forced, (a, says(s), wrong(s)[:3])); undo(s); L('   and back', *back(s))
        for k in (4, 40, 60, 80, 100, 140) if not quiet else (80,):
            s = Server(z); typed(s, START); typed(s, UNDO); s.type(UNDO, s.players()[0]); ticks(s, k); restart(s); undo(s); L('undo stopped after %d ticks, undo again: back' % k, *back(s))
    if part('powercut'):                                                       # the land is saved chunk by chunk, the record of the pack is not
        rnd = random.Random(8); n = typed(Server(z), START)
        for k in (12, 40, 60, 80, 100, 120, 160, n) if not quiet else (100,):
            for share in (1., .5, 0.):
                s = Server(z); disk = play.state(s); s.type(START, s.players()[0]); ticks(s, k); keep = {c for c in CHUNKS if rnd.random() < share}; powercut(s, disk, set(NEW), keep); s.type('/function turbolift:load'); s.settle(3000); typed(s, START)
                L('power cut after %d ticks, %d of %d chunks saved, typed again: all stand' % (k, len(keep), len(CHUNKS)), (said(s, DONE) or said(s, THERE)) and not wrong(s), (says(s)[-3:], wrong(s)[:3])); undo(s); L('   and back', *back(s))
        s = Server(z); typed(s, START); typed(s, UNDO); disk = play.state(s); n = typed(s, UNDO)
        for k in (40, 60, 80, 100, 140, n) if not quiet else (80,): s = Server(z); typed(s, START); typed(s, UNDO); s.type(UNDO, s.players()[0]); ticks(s, k); keep = {c for c in CHUNKS if rnd.random() < .5}; powercut(s, disk, set(NEW), keep); s.type('/function turbolift:load'); s.settle(3000); undo(s); L('power cut in the undo after %d ticks, %d chunks saved, typed again: back' % (k, len(keep)), *back(s))
    if part('typed'):                                                          # inner functions of start and undo typed by hand
        s = Server(z); [s.type('/function ' + f, s.players()[0]) for f in s.p.fn if f.split(':')[1].split('/')[0] in ('i', 's') and not f.endswith(('i/go', 'i/undo_go')) and not any(l.startswith('$') for l in s.p.fn[f])]; s.settle(3000); L('inner functions typed by hand: nothing is built, no land stays loaded', not diff(s.v, LAND) and not s.forced and not s.sched, (sorted(diff(s.v, LAND))[:3], s.forced))
    if not quiet: print('\n' + ('ALL GOOD' if not L.bad else '%d BAD' % L.bad))
    return L.bad


if __name__ == '__main__':
    a = sys.argv[1:]; f = a.pop(0) if a and a[0].endswith('.zip') else None
    with tempfile.TemporaryDirectory() as d:
        if not f: f = os.path.join(d, 'turbolift_pack.zip'); pathlib.Path(f).write_bytes(B.make()[0])
        bad = main(f, a)
    sys.exit(1 if bad else 0)
