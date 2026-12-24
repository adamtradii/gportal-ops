#!/usr/bin/env python3
"""scenarios for simpack.py:   python3 scen.py <pack zip> <region dir>"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/964308353904/scratchpad/terra/sim')
from simpack import *
HUM = [(-1178.2, 4856.5), (-1199.4, 4858.8)]
ok = bad = 0
R = Sim(veh=HUM).start().tick(); GOOD = R.w
def wrong(s): lut = np.array([s.w.nid(n) for n in GOOD.names]); return int(((lut[GOOD.A] != s.w.A) & (GOOD.A >= 0)).sum())
def changed(s): return int((s.w.A != np.asarray(B0)).sum())
def t(name, cond, s, more=''):
    global ok, bad
    ok += bool(cond); bad += not cond
    print('%-5s %-86s -> %s %s| forced left %d, still running %s' % ('ok' if cond else 'WRONG', name, s.last(110), more, len(s.forced), bool(s.sched))); sys.stdout.flush()
done = lambda s: any('Done. Self-check passed' in q[1] for q in s.log) and not s.forced and not s.sched
stopped = lambda s, w='STOPPED': any(w in q[1] for q in s.log) and not s.forced and not s.sched
print('\n'.join('      SAY %5d %s' % q for q in R.log)); t('normal run (two Humvees on the pad)', done(R) and R.placed == 1, R, 'ticks %d ' % R.t)
s = R; s.start(); t('typed again after Done', 'Already built' in s.last(), s)
s.call('terra:reset'); s.start().tick(); t('reset and start: only checks', done(s) and wrong(s) == 0 and s.placed == 1, s)
# things in the work area
for nm, v in (('Humvee on the slab', (-1100.0, 4800.0)), ('Humvee on the pad with its front on the road line', (-1173.4, 4855.0)), ('aircraft on the runway', (-1000.0, 4900.0))):
    s = Sim(veh=HUM + [v]).start().tick(); t(nm, stopped(s) and not changed(s), s)
for nm, e in (('tame wolf', dict(type='minecraft:wolf', pos=(-1080.5, 71., 4900.5), name='Rex', data={'Owner': '[I;1]'})), ('named axolotl', dict(type='minecraft:axolotl', pos=(-1100.5, 60., 4580.5), name='Lotti', data={'CustomName': 'Lotti'})),
              ('fish from a bucket', dict(type='minecraft:cod', pos=(-950.5, 58., 4700.5), data={'FromBucket': '1b'})), ('fish mount', dict(type='aquaculture:oak_fish_mount', pos=(-1100.5, 72., 4700.5))),
              ('rock-cutting wheel over the road', dict(type='offroad:borehead_contraption_entity', pos=(-1159.5, 80., 4850.5))), ('item display', dict(type='minecraft:item_display', pos=(-1000.5, 72., 4700.5)))):
    s = Sim(ents=[e]).start().tick(); t(nm + ' in the work area', stopped(s) and not changed(s), s, 'listed %d ' % sum('In the work area' in q[1] for q in s.log))
s = Sim(ents=[dict(type='offroad:borehead_contraption_entity', pos=(-1195.5, 80., 4850.5)), dict(type='minecraft:cow', pos=(-1100.5, 71., 4700.5)), dict(type='minecraft:cod', pos=(-950.5, 58., 4700.5), data={'FromBucket': '0b'})]).start().tick(); t('a wheel on his own pad, a wild cow, a wild fish: goes on, wheel untouched', done(s) and len(s.ents) == 3 and s.ents[0]['pos'][0] == -1195.5, s)
# blocks
w = World(); w.A[72 - YA, 4797 - Z0, -1118 - X0] = w.nid('minecraft:chest[facing=north,type=single,waterlogged=false]'); s = Sim(w).start().tick(); a = s.w.names[s.w.A[72 - YA, 4797 - Z0, -1118 - X0]]
t('a chest in the place of a hangar', stopped(s, 'STOPPED: the land is finished, the airbase is NOT placed') and s.placed == 0 and 'chest' in a, s, [q[1][10:90] for q in s.log if 'Something stands' in q[1]]); s.w.A[72 - YA, 4797 - Z0, -1118 - X0] = 0; s.start().tick(); t('   taken away, start again', done(s) and wrong(s) == 0 and s.placed == 1, s)
w = World(); w.A[71 - YA:75 - YA, 4800 - Z0, -1100 - X0] = w.nid('minecraft:oak_leaves[distance=1,persistent=false,waterlogged=false]'); s = Sim(w).start().tick(); t('leaves (not in any list) in the place of the airbase', stopped(s) and s.placed == 0, s)
w = World(); w.A[71 - YA, 4760 - Z0:4900 - Z0:3, -1100 - X0] = w.nid('minecraft:poppy'); w.A[71 - YA, 4640 - Z0:4900 - Z0, -1010 - X0] = w.nid('minecraft:snow[layers=1]'); w.A[71 - YA:80 - YA, 4760 - Z0, -1060 - X0] = w.nid('minecraft:gravel'); s = Sim(w).start().tick()
t('flowers, snow and a gravel heap that came after the copy', done(s) and wrong(s) == 0, s)
w = World(); w.A[62 - YA:71 - YA, 4840 - Z0:4870 - Z0, -1150 - X0:-1140 - X0] = 0; w.A[64 - YA:71 - YA, 4780 - Z0:4790 - Z0, -1110 - X0:-1100 - X0] = 0; s = Sim(w).start().tick()
PL = np.load(sys.argv[1].replace('airbase_terrain.zip', 'plan2.npz')); fin_ = np.where(PL['F'], 68, PL['H']); op = 0
for z_ in range(4780, 4870):
    for x_ in range(-1150, -1100):
        h_ = int(fin_[z_ - 4570, x_ + 1232]); a_ = s.w.A[h_ - 3 - YA:h_ - YA, z_ - Z0, x_ - X0]; g_ = GOOD.A[h_ - 3 - YA:h_ - YA, z_ - Z0, x_ - X0]; op += int(((a_ == 0) & (g_ != 0)).sum())
t('two holes dug after the copy: 10 x 30 at the road, 10 x 10 under a hangar', done(s) and op == 0, s, 'open cells in the 3 blocks under the finished surface: %d ' % op)
# crash: data files newer than the blocks
for k in ('b3', 'b20', 'c5', 'c40', 'road', 'tdone', 'free', 'tpl', 'post', 'v3', 'settle'):
    q = Sim(veh=HUM).start().to(STEP[k]).snap(); s = Sim(veh=HUM).restore(q).tick(); d = wrong(s)
    t('crash: scores of step %d (%s), all blocks of the run lost, goes on by itself' % (STEP[k], k), done(s) and d < 60 or stopped(s, 'PROBLEM') or stopped(s), s, 'cells other than planned %d ' % d)
q = Sim(veh=HUM).start().tick().snap(); s = Sim(veh=HUM).restore(q); s.forced = {(x, z) for x in range(-80, -55) for z in range(280, 325)}; s.start(); t('crash after Done, blocks lost, start typed', 'PROBLEM' in s.last() and not s.sched, s)
s = Sim(World(GOOD.A, GOOD.names)).start().tick(); t('finished world, the record lost, start typed', stopped(s) and wrong(s) == 0, s)
# functions that did not load / were cut off
wolf = dict(type='minecraft:wolf', pos=(-1080.5, 71., 4900.5), name='Rex', data={'Owner': '[I;1]'})
for f in ('ab_guard', 'ab_people', 'ab_go', 'ab_own', 'ab_ownsay', 'ab_ownline', 'ab_ownstop', 'ab_veh', 'ab_stop', 'ab_wait'):
    s = Sim(ents=[wolf], missing=[f]).start().tick(3000); t('%s did not load, a tame wolf stands there' % f, not changed(s), s)
for f in ('ab_b10', 'ab_c30', 'ab_road', 'ab_v5', 'ab_g4', 'ab_free', 'ab_tpl', 'ab_post', 'ab_bio2'):
    s = Sim(missing=[f]).start().tick(6000); t('%s did not load' % f, not done(s), s)
for f in ('ab_a0', 'ab_b10', 'ab_b30', 'ab_c6', 'ab_c40', 'ab_road', 'ab_v3', 'ab_v19', 'ab_g0', 'ab_g7', 'ab_post', 'ab_free', 'ab_tdone', 'ab_guard', 'ab_vdone'):
    s = Sim(); s.cut = f; s.start().tick(); d = wrong(s); t('an error ends %s half way, once' % f, done(s) and d < 60 or stopped(s, 'PROBLEM') or stopped(s), s, 'cells other than planned %d ' % d)
# typed alone
s = Sim(); s.forced = {(x, z) for x in range(-80, -55) for z in range(280, 325)}; names = [f for f in FN if f not in ('start', 'reset')]
for f in names:
    try: s.call('terra:' + f)
    except (Err, KeyError, TypeError, AttributeError): pass
t('every one of the %d helper functions typed alone' % len(names), not changed(s) and not s.sched, s)
# chunks, refusal, players
s = Sim(); s.never = {(-70, 300)}; s.start().tick(); t('one chunk never loads', stopped(s) and not changed(s), s)
s = Sim(); s.place_ok = False; s.start().tick(); t('the airbase is refused for ever', stopped(s, 'PROBLEM'), s); s.place_ok = True; s.start().tick(); t('   ... then start again', done(s) and wrong(s) == 0, s)
s = Sim().start().to(STEP['c5']); s.never = {(-66, 300)}; s.tick(); t('a chunk goes away in the land work for good', stopped(s, 'PROBLEM'), s); s.never = set(); s.start().tick(); t('   ... then start again', done(s) and wrong(s) == 0, s)
P = lambda g, x, z: dict(type='minecraft:player', name='Guest', gm=g, pos=(x, 71., z))
s = Sim(players=[P('survival', -1040.5, 4800.5)]).start().tick(); t('a survival player stands there and does not move', stopped(s) and not changed(s), s, 'asked %d times ' % sum('is standing' in q[1] for q in s.log))
s = Sim(players=[P('survival', -1040.5, 4800.5)]).start(); s.tick(1200); s.players[0]['pos'] = (-1180.5, 69., 4862.5); s.tick(); t('   ... he walks out after a while', done(s) and wrong(s) == 0, s)
s = Sim(players=[P('survival', -1180.5, 4862.5)]).start().to(STEP['c5']); s.players[0]['pos'] = (-1156.5, 71., 4718.5); s.tick(); t('he walks in during the land work', done(s), s, 'told %d times, shield until tick %s of %d ' % (sum('while it is being built' in q[1] for q in s.log), s.players[0].get('shield'), s.t))
for k in ('l3', 'wait', 'b10', 'c30', 'free', 'tpl', 'v5', 'settle'):
    s = Sim(); s.start().to(STEP[k]); s.call('terra:reset'); f = len(s.forced); s.start().tick(); t('reset at step %s, start again' % k, f == 0 and done(s) and wrong(s) == 0, s)
print('RESULT: %d ok, %d WRONG' % (ok, bad))
