#!/usr/bin/env python3
"""test_pack.py [out folder]: every path of the colony data pack, run by sim.py on the real blocks of the hill runs and of the world before them"""
import json, os, sys
import sim
S, C = sim.S, sim.C; OUT = C + '/' + (sys.argv[1] if len(sys.argv) > 1 else 'out7'); Z = OUT + '/colony_pack.zip'; H = json.load(open(OUT + '/huts.json'))['buildings']; N = len(H)
BEFORE = sys.argv[2] if len(sys.argv) > 2 else S + '/runs/8/world/region'; OLD = sim.Blocks(BEFORE); HILL = {k: sim.Blocks('%s/runs_hill/%s/world/region' % (S, k)) for k in ('5', '7', '8', '9', '10', '11', '12') if os.path.isdir('%s/runs_hill/%s/world/region' % (S, k))}; NEW = HILL[max(HILL, key=int)]; print('the hall world is hill run %s, the world before is %s' % (max(HILL, key=int), BEFORE))
REC = 'The record says the hill is finished, but it is not there. Send this line to Claude.'; bad = 0; ROCKS = {'minecraft:stone', 'minecraft:deepslate', 'minecraft:andesite', 'minecraft:diorite', 'minecraft:granite', 'minecraft:dirt', 'minecraft:tuff', 'minecraft:gravel', 'minecraft:grass_block', 'minecraft:coal_ore'}


def check(name, ok, more=''):
    global bad; bad += not ok; print('%-5s %s%s' % ('PASS' if ok else 'FAIL', name, '  | ' + more if more else ''), flush=True)
def game(blocks, **k): g = sim.Game(Z, blocks.copy(), H, **k); g.player('Owner'); return g
def clean(g): return not g.forced['minecraft:overworld'] and not g.forced['minecraft:the_nether']
def real(g): return [e for e in g.errors if e[3] not in ('exists', 'no schedule')]
def start(g, t=3000, who='Owner'): n = len(g.chat); g.type(who, 'function colony:start'); g.ticks(t); return [q[2] for q in g.chat[n:]]
def has(L, t): return any(t in q for q in L)


for k, w in HILL.items():
    g = game(w); L = start(g); check('normal evening on hill run %s, record set' % k, len(g.pastes) == N and has(L, 'All %d buildings stand.' % N) and clean(g) and not real(g) and not sum(q[3] for q in g.pastes) and [q[1] for q in g.saves] == ['', 'last'] and g.first == 1 and 'military/guardtower5' in [q[1] for q in g.pastes] and not any('guardtower4' in q[1] for q in g.pastes), '%d pastes, %d rock cells under them, all through after %.0f s' % (len(g.pastes), sum(q[3] for q in g.pastes), g.saves[-1][0] / 20))
g = game(OLD); L = start(g); check('record set, but no halls: refused, nothing built', not g.pastes and has(L, REC) and has(L, 'Nothing was built.') and clean(g) and not g.players[0]['tags'] and not g.score.get('#busy') and not g.setblocks and not g.sched, '%d sites named' % sum('Not ready' in q for q in L))
TODO = 'The hill is not finished yet.'
g = game(OLD, hill=False); L = start(g); check('no record, no halls: asked to run the hill first', not g.pastes and has(L, TODO) and has(L, '/function hill:start') and not has(L, REC) and clean(g) and not g.players[0]['tags'])
g = game(NEW, hill=False); L = start(g); a = not g.pastes and has(L, TODO); g.hill = True; L = start(g); check('halls look ready but the hill is still at work (no record): refused; after its Done: goes', a and len(g.pastes) == N and has(L, 'All %d' % N))
g = game(NEW); g.type('Owner', 'function colony:start'); g.ticks(260); g.hill = False; n = len(g.pastes); g.ticks(1000); a = len(g.pastes) == n and has(g.lines(), 'I wait: the record of the finished hill is gone') and sum('I wait' in q for q in g.lines()) <= 2; g.hill = True; g.ticks(2500); check('the record goes away while the chain runs: waits, goes on when it is back', a and len(g.pastes) == N)
g = game(NEW); g.players[0]['dim'] = 'minecraft:the_nether'; L = start(g, 600); a = not g.pastes and has(L, 'Your base is coming') and has(L, 'come back to the overworld') and not g.forced['minecraft:the_nether']; g.players[0]['dim'] = 'minecraft:overworld'; g.ticks(2000)
check('typed in the Nether: looks at the right world, waits, goes on when he is back', a and len(g.pastes) == N and clean(g))
g = game(OLD); g.players[0]['dim'] = 'minecraft:the_nether'; L = start(g, 600); check('typed in the Nether, no halls: refused', not g.pastes and has(L, REC) and clean(g))

# ---- one single chunk of one lot is as before the hill run
quiet = []; worst = []; seen = 0
for i, b in enumerate(H, 1):
    for ch, (a0, a1, c0, c1) in sim.H.chunks_of(b['box']):
        w = NEW.copy(); w.chunk_from(OLD, *ch); g = sim.Game(Z, w, H); g.player('Owner'); L = start(g, 5); seen += 1
        rock = sum(w.get((x, y, z)) in ROCKS for x in range(a0, a1 + 1) for z in range(c0, c1 + 1) for y in range(b['floor'] + 1, b['box'][4] + 1))
        if g.players[0]['tags']: quiet.append((b['name'], ch, rock))
        elif not has(L, REC) or not clean(g): worst.append((b['name'], ch))
check('one lost chunk under a lot (%d cases): refused whenever rock is left in it' % seen, not worst and all(r < 12 for _, _, r in quiet), 'not noticed: %d chunks with at most %d ground cells above the floor %s' % (len(quiet), max([r for _, _, r in quiet] or [0]), [q for q in quiet if q[2]]))

# ---- crash in the middle of the chain
g = game(NEW); g.type('Owner', 'function colony:start'); g.ticks(560); a = len(g.pastes); w = H[6]; ch = (w['hut'][0] >> 4, w['hut'][2] >> 4); g.b.chunk_from(OLD, *ch); g.score['#step'] = 7; n = len(g.chat); g.ticks(400); L = [q[2] for q in g.chat[n:]]
check('crash after building %d, the hall of the mess hall is rock again: the chain stops by itself' % a, len(g.pastes) == a and has(L, 'I stopped before the mess hall') and has(L, REC) and clean(g) and not g.score['#busy'] and 'colony:loop' not in g.sched)
L = start(g, 100); check('  then /colony start: refused with the same line, nobody is sent to the hill command (it refuses when houses stand)', len(g.pastes) == a and has(L, REC) and has(L, 'the hill command cannot repair it') and not has(L, '/function hill:start'))
g.b.chunk_from(NEW, *ch); L = start(g); check('  the hall is there again (world put right by hand), /colony start: the rest comes', len(g.pastes) == N and has(L, 'All %d' % N) and clean(g))
g = game(NEW); g.type('Owner', 'function colony:start'); g.ticks(560); g.players[0]['on'] = False; n = len(g.pastes); g.ticks(1000); a = len(g.pastes) == n; g.players[0]['on'] = True; g.ticks(2000); check('owner gone in the middle and back: waits, then goes on', a and len(g.pastes) == N)
g = game(NEW); start(g); n = len(g.pastes); g.colony = False; g.reg.clear(); L = start(g); check('the colony is lost, the headquarters stands: founded again, nothing pasted twice', has(L, '(script) founded') and len(g.pastes) == n and sum('the colony does not know it' in q for q in L) == N - 1, '%d lines "the colony does not know it"' % sum('does not know' in q for q in L))
g = game(NEW); start(g); b = H[3]; g.reg.discard(tuple(b['hut'])); g.type('Owner', 'function colony:status'); L = g.lines()[-N - 1:]; check('the colony does not know courier 1: the list says so', has(L, '! the colony does not know it: Courier 1') and not has(L, 'All %d' % N))
g.type('Owner', 'function colony:again/04'); g.ticks(3); n = len(g.pastes); g.type('Owner', 'function colony:status'); L = g.lines()[-N - 1:]; check('  /function colony:again/04 repairs it', n == N + 1 and has(L, 'All %d' % N)); g.ticks(1300); check('  and gives its chunks free after a minute', clean(g))
miss = 0; tot = 0; lost = []
for i, b in enumerate(H, 1):
    for q in b['whole']:
        if tuple(q['chunk']) == (b['hut'][0] >> 4, b['hut'][2] >> 4): continue
        tot += 1; h = sim.Game(Z, g.b.copy(), H); h.te = dict(g.te); h.reg = set(g.reg); h.colony = True; h.player('Owner')['tags'].add('colony_owner'); h.obj = True; h.b.chunk_from(NEW, *q['chunk'])
        for m in H: h.forced['minecraft:overworld'] |= {c for c, _ in sim.H.chunks_of(m['box'])}
        h.type('Owner', 'function colony:status'); L = h.lines(); ok = has(L, '! a part of it is missing: ' + b['name']) and not has(L, 'All %d' % N); miss += not ok
        if not ok: lost.append((b['name'], q['chunk']))
check('one chunk of a finished building lost (%d cases): the list says which one' % tot, not miss, str(lost[:5]))
no = [(b['name'], c) for b in H for c, _ in sim.H.chunks_of(b['box']) if list(c) not in [q['chunk'] for q in b['whole']] and tuple(c) not in [tuple(q['chunk']) for q in b['whole']]]; print('      chunks without a test (almost nothing stands there): %d %s' % (len(no), no[:6]))

# ---- other paths
g = game(NEW); start(g); n = len(g.pastes); s = len(g.saves); L = start(g); check('typed again when everything stands: nothing happens twice', len(g.pastes) == n and has(L, 'All %d' % N) and clean(g))
g = game(NEW); g.type('Owner', 'function colony:start'); g.ticks(260); n = len(g.chat); g.type('Owner', 'function colony:start'); g.ticks(3000); check('typed twice while it runs', has([q[2] for q in g.chat[n:]], 'It is running already') and len(g.pastes) == N)
g = game(NEW); g.player('Second', (-1190, 70, 4872)); g.type('Owner', 'function colony:start'); g.ticks(260); g.type('Second', 'function colony:start'); check('a second operator', has(g.lines('Second'), 'started by another player')); g.type('Second', 'function colony:status'); check('  his /colony status answers him, not the owner', has(g.lines('Second'), 'Base headquarters')); g.ticks(2500); check('  the chain is not disturbed', len(g.pastes) == N)
g = game(NEW); g.type('Owner', 'function colony:status'); check('status before the start', has(g.lines(), 'Nothing was started yet'))
g = game(NEW); g.type('Owner', 'function colony:start'); g.ticks(260); g.players[0]['dim'] = 'minecraft:the_nether'; g.type('Owner', 'function colony:stop'); a = clean(g); g.ticks(600); n = len(g.pastes); g.type('Owner', 'function colony:status'); b = has(g.lines(), '+ Base headquarters'); g.players[0]['dim'] = 'minecraft:overworld'; g.type('Owner', 'function colony:go'); g.ticks(2500)
check('stop typed in the Nether frees the chunks, list works there, go on later', a and n == 3 and len(g.pastes) == N, 'stopped after %d' % n)
g = game(NEW); g.players[0]['pos'] = (-1225, 69, 4815); L = start(g, 2000); a = has(L, 'Someone stands where the mess hall goes') and has(L, 'The mess hall has to wait') and len(g.pastes) == N - 1; g.players[0]['pos'] = (-1180, 69, 4862); g.ticks(2000); check('someone stands in the mess hall for a long time: the rest comes, the mess hall at the end', a and len(g.pastes) == N and has(g.lines(), 'All %d' % N))
g = game(NEW); g.look = 2; start(g, 1000); a = not g.pastes; g.look = 1; g.ticks(3000); check('something on the headquarters lot: waits for it, then goes on', a and len(g.pastes) == N)
g = game(NEW); g.accept = False; L = start(g, 1500); check('the game refuses the headquarters (no style pack): says so, builds nothing', has(L, 'did not accept the headquarters') and not g.pastes)
g = game(NEW, script=False); L = start(g, 1500); a = has(L, 'Now found the colony') and len(g.pastes) == 1; g.colony = True; g.te[tuple(H[0]['hut'])] = 1; g.reg.add(tuple(H[0]['hut'])); g.ticks(4000); L = g.lines(); check('without the helper script: founding by hand, then the rest', a and len(g.pastes) == N and has(L, 'Now by hand') and has(L, 'All %d' % N) and not g.saves, '%d functions are left out by the game' % (len(sim.Game(Z, NEW, H).F) - len(g.F)))
g = game(OLD, script=False); L = start(g); check('without the helper script, record set, no halls: refused', not g.pastes and has(L, REC))
g = game(NEW, lazy=True); g.players[0]['pos'] = (3000, 70, 3000); L = start(g, 5); a = has(L, 'I cannot look at the building sites yet') and not g.players[0]['tags']; L = start(g); check('chunks that load one tick later: asks for a second try, then works', a and len(g.pastes) == N and clean(g))
g = game(NEW); g.type('Owner', 'function colony:start'); g.type('Owner', 'function colony:again/07'); check('again/NN while the chain runs, or by somebody else: refused', has(g.lines(), 'still coming') and not g.pastes)
g = game(NEW); start(g); g.type('Owner', 'function colony:reset'); check('reset: forgets the owner, leaves the buildings', not g.obj and not g.players[0]['tags'] and len(g.te) == N); L = start(g); check('  start after it: all skipped', len(g.pastes) == N and has(L, 'All %d' % N))
# ---- the reviewer's points
CREW = H[N - 1]; TAV = next(b for b in H if b['name'] == 'Tavern'); K2 = tuple(TAV['box'])
g = game(NEW); g.look = lambda box: 2 if box == K2 else 1; L = start(g, 6000); end = g.saves[-1][0] / 20 if len(g.saves) > 1 else None
check('something lies in the tavern lot for ever: everything else comes, also people and food', len(g.pastes) == N - 1 and g.first == 1 and has(L, 'The tavern has to wait') and has(L, '- missing: Tavern') and has(L, 'Try the missing') and end and end < 240 and clean(g), 'all through after %s s; the script got the name "%s"' % (end, g.looked[-1][1]))
g.look = 1; L = start(g); check('  taken away, click: the tavern comes, first goods asked for again', len(g.pastes) == N and g.first == 2 and has(L, 'All %d' % N))
g = game(NEW); start(g); garage = []
x0, y0, z0, x1, y1, z1 = CREW['box']; g.te.pop(tuple(CREW['hut']))
for x in range(x0, x1 + 1):
    for z in range(z0, z1 + 1):
        for y in range(CREW['floor'] + 1, y1 + 1): g.b.over[(x, y, z)] = 'minecraft:oak_planks' if y == CREW['floor'] + 3 or x in (x0, x1) else 'minecraft:air'; garage.append((x, y, z))
was = {p: g.b.over[p] for p in garage}; n = len(g.pastes); g.type('Owner', 'function colony:status'); L = g.lines()[-N - 1:]; a = has(L, 'taken away: Crew quarters 3') and has(L, 'Everything else stands.') and not has(L, 'Try the missing')
check('he took crew quarters 3 away and built a garage: the list says "taken away", offers no click', a); L = start(g); check('  /colony start all the same: not built again, the garage is untouched', len(g.pastes) == n and all(g.b.over[p] == v for p, v in was.items()) and sum('was built before and is gone' in q for q in L) == 1 and has(L, 'Everything else stands.') and clean(g))
g.type('Owner', 'function colony:again/%02d' % N); g.ticks(3); check('  only colony:again/%02d (Claude) builds it again' % N, len(g.pastes) == n + 1 and has(g.lines()[-1:], 'Once more: crew quarters 3'))
g = game(NEW); start(g); g.te.pop(tuple(CREW['hut'])); g.b.over[tuple(CREW['hut'])] = 'minecraft:air'; g.type('Owner', 'function colony:reset'); g.b.over.update({(x, y, z): 'minecraft:air' for x, y, z in garage}); n = len(g.pastes); start(g); check('  after colony:reset it comes again on an empty lot', len(g.pastes) == n + 1)
g = game(NEW); g.forced['minecraft:overworld'] = {(-78, 300), (-77, 301)}; g.type('Owner', 'function colony:stop'); g.type('Owner', 'function colony:status'); check('stop and status before any start: chunks another pack holds stay loaded', g.forced['minecraft:overworld'] == {(-78, 300), (-77, 301)})
worst = 0
for sec in (3, 8, 12, 17, 22, 28, 45, 100):
    g = game(NEW); g.players[0]['pos'] = (-1184, 70, 4890); g.type('Owner', 'function colony:start'); g.ticks(20 * sec); a = len(g.pastes); g.players[0]['pos'] = (-1180, 69, 4862); g.ticks(5000); t = [q[0] for q in g.chat if 'Building 1 of' in q[2] or 'Building 2 of' in q[2]]; worst = max(worst, (t[1] - t[0]) / 20 if a == 0 and len(t) == 2 else 999)
check('he stands on the headquarters lot for 3 to 100 s: building 2 comes at once after building 1', worst <= 6, 'longest gap %.0f s' % worst)
g = game(NEW); g.alien = 'tavern'; L = start(g, 4000); check('a hut that belongs to no colony after the paste: pasted once, said, the rest comes', len(g.pastes) == N and g.first == 1 and sum('does not belong to the colony' in q for q in L) == 1 and has(L, '! the colony does not know it: Tavern') and not has(L, 'I stopped')); n = len(g.pastes); L = start(g); check('  typed again: not pasted again', len(g.pastes) == n and g.score['#busy'] == 0 and clean(g))
g = game(NEW); g.may = 2; L = start(g); check('he owns a colony already: refused before anything is placed', not g.pastes and has(L, 'already own') and clean(g) and not g.players[0]['tags'] and not g.sched and not g.setblocks)
if os.path.exists(C + '/out_ph2x/colony_pack.zip'):
    g = game(NEW); start(g); H2 = json.load(open(C + '/out_ph2x/huts.json'))['buildings']; h = sim.Game(C + '/out_ph2x/colony_pack.zip', g.b, H2); h.te, h.reg, h.colony, h.obj, h.score, h.players = g.te, g.reg, True, True, dict(g.score), g.players
    for m in H2:
        for x, y, z, k in [c for q in m.get('site', []) for c in q['cells']]:
            if m['id'] == 'A1': h.b.over[(x, y, z)] = 'minecraft:air' if k == 'free' else 'minecraft:stone'
    L = start(h); check('a later pack with one more lot, same world and marks: only the new one comes', [q[1] for q in h.pastes] == ['craftsmanship/metallurgy/blacksmith5'] and has(L, 'All %d' % len(H2)))
g = game(NEW); g.type('Owner', 'function colony:start'); n = g.cmds; g.ticks(1); print('      commands in the tick of the start: %d (the game allows 65,536)' % n)
print('RESULT', 'all good' if not bad else '%d FAILED' % bad); sys.exit(bad > 0)
