"""turbo_run.py <part> [<part> ...]: driver of the lab farm for the turbolift (test only; `farm` = the farm's program).
parts: nine (the oil station stands already) ways0 (before the start) build ways twice check door aims oil rides:<list|all|some> two busy leave cut pets seat colony guest creative carry broken things cost others undo undone installcut undocut look
next version (Factory cabin): snap swap rides:5 cut:<text|all>:<from>-<to> busy:5 leave:5 two:5 colony:5 animals:5 people break10 back tenthcut forder fnone"""
import json, math, os, random, re, time
HERE = os.path.dirname(os.path.abspath(__file__)); S = farm.srv; ok = farm.check
L = json.load(open(HERE + '/turbo.json')); PAL = L['palette']; ST = {s['n']: s for s in L['stations']}; SKIP = {10}; TOUCHED = {}; START = ('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200)
FAR = lambda n: -7.5 if n == 5 else -13                                        # a place from where the door is not opened yet (the room of the factory is small)
name = lambda n: ST[n]['name']
def cmd(c, w=.3): S.cmd(c); time.sleep(w)
def ask(c, r, t=20): return (S.ask(c, r, t) or 'NO ANSWER').strip()
def tt(what, t=20):
    k = what.split()[0]; l = ask('tt ' + what, r'TT (%s|FAILED|unknown)' % re.escape(k if k != 'walk' else 'walks'), t); return l.split('TT ', 1)[-1]
def js(what, t=20):
    l = tt(what, t); i = min([l.find(q) for q in '{[' if q in l] or [-1]); return json.loads(l[i:]) if i >= 0 and 'FAILED' not in l else {'text': l}
def lines(m, r): return [l for l in S.text(m).split('\n') if re.search(r, l)]
def state(*n): return js('state ' + ' '.join(map(str, n)))
def where(who): return js('at ' + who)
def until(f, sec, step=.15):
    t = time.time()
    while time.time() - t < sec:
        v = f()
        if v: return v, round(time.time() - t, 2)
        time.sleep(step)
    return None, round(time.time() - t, 2)
def isopen(n): return 'O' in state(n)['st'][str(n)]['door'][:1]
def shutdoor(n): return state(n)['st'][str(n)]['door'][:1] == 'S'
def cells(want):
    """{cell: state as the game has it}"""
    q, o = farm.r + '/q.txt', farm.r + '/a.txt'
    with open(q, 'w') as f: f.write(''.join('%d %d %d\n' % c for c in want))
    ask('dress cells %s %s' % (q, o), r'DRESS cells|failed', 200); out = {}
    for t in open(o): a = t.rstrip('\n').split('\t'); out[tuple(map(int, a[0].split()))] = a[1]
    return out
def cell(n, x, z): return [math.floor(v) for v in inside(n, x, z)]
AIR = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}
def same(a, b):
    if a == b or a in AIR and b in AIR: return True
    if a.split('[')[0] != b.split('[')[0]: return False
    p = lambda s: dict(q.split('=') for q in s[:-1].split('[')[1].split(',')) if '[' in s else {}
    u, v = p(a), p(b); return all(u.get(k) == v.get(k) for k in set(u) & set(v) if k not in ('open', 'locked', 'powered', 'snowy'))
def stand(text, stations, which):
    """which 4 = as built, 3 = as before"""
    q = {tuple(c[:3]): PAL[c[which]] for n in stations for c in ST[n]['cells']}; h = cells(sorted(q)); bad = [(c, h.get(c), q[c]) for c in q if not same(q[c], h.get(c, 'nothing'))]
    ok(text, not bad, '%d of %d blocks differ; %s' % (len(bad), len(q), bad[:4])); return not bad
def ring(text, stations):
    q = {tuple(c[:3]): PAL[c[3]] for n in stations for c in ST[n]['ring']}; h = cells(sorted(q)); bad = [(c, h.get(c), q[c]) for c in q if not same(q[c], h.get(c, 'nothing'))]
    ok(text, not bad, '%d of %d blocks differ; %s' % (len(bad), len(q), bad[:4]))
def say_(m): return [q[1] for q in farm.chat(m) if '[Turbolift]' in q[1]]
HELD = set()                                                                 # land that others hold (the oil station's own chunks)
def held(): l = ask('forceload query', r'force loaded chunks? (was|were) found|No force loaded', 20); return set(re.findall(r'\[(-?\d+, -?\d+)\]', l.split(' at: ')[-1])) if ' at: ' in l else set()
def forced(text='no land stays loaded'): a = held(); ok(text, a == HELD, 'held now: %s%s' % (sorted(a), '; held by others before: %s' % sorted(HELD) if HELD else ''))
def friend(mode='survival'):
    if not where('Friend').get('gone'): return True                          # joining twice would make two bodies with one name, which a real server never allows
    l = ask('lab join Friend ' + mode, r'LAB joined|LAB command failed', 60); time.sleep(1.5); cmd('effect give Friend minecraft:saturation infinite 0 true'); return 'joined' in l
def leave(who): return ask('lab leave ' + who, r'LAB (left|command failed)|left the game|lost connection', 20)
def calm(sec=12): return until(lambda: (lambda s: not s.get('run') and not s.get('watch'))(state()), sec, .4)[1]
def away(who='Tester'): cmd('tp %s -1180.5 69 4862.5' % who, .5)
# ---------------------------------------------------------------------------------------------------------------- the parts
def p_build():
    cmd('gamerule commandBlockOutput false'); m = S.size(); f = farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200); [print('     ', q) for q in say_(m)]
    k = [n for n in ST if n not in SKIP]; stand('built: every block of the %d cabins is as planned' % len(k), k, 4); s = state(); ok('  all %d are switched on%s' % (len(k), ', the oil station waits' if SKIP else ''), all(s['st'][str(n)].get('ok') == 1 for n in k) and not any(s['st'][str(n)].get('ok') for n in SKIP), json.dumps(s)[:900]); forced()
def p_nine(): SKIP.clear(); HELD.update(held()); print('      land that others hold:', sorted(HELD))
def p_twice():
    m = S.size(); farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200); stand('typed a second time: nothing changes', [n for n in ST if n not in SKIP], 4); t = say_(m); ok('  and it says so', any('All is there. Nothing to do.' in v for v in t) and not any('Done' in v or 'PROBLEM' in v for v in t), t); farm.type('function turbolift:check', r'\[Turbolift\] (Self-check|\d+ of)', r'\[Turbolift\] (PROBLEM|STOPPED)', 100)
CW = {'n': (1, 0), 'e': (0, 1), 's': (-1, 0), 'w': (0, -1)}
def p_door():
    """the door itself: nine parts as the mod places them, all of them free when it is open and solid when it is shut, a click on each of them does no harm, a broken part takes the door with it and nothing else"""
    away(); time.sleep(1); p = js('placed Tester'); print('     ', json.dumps(p)[:400])
    for f in 'nesw':
        n = [q for q in ST if ST[q]['face'] == f and q not in SKIP]; want = sorted(map(tuple, p[dict(n='north', e='east', s='south', w='west')[f]]))
        for k in n: d = ST[k]['door']; mine = sorted((c[0] - d[0][0], c[1] - d[0][1], c[2] - d[0][2], next(PAL[v[4]] for v in ST[k]['cells'] if v[:3] == c).split('part=')[1].split(',')[0]) for c in d); ok('the nine parts of the door stand as the mod itself places them: ' + name(k), mine == want and len(mine) == 9, '%s, the mod %s' % (mine, want))
    for n in [q for q in ST if q not in SKIP]:
        away(); calm(); a = json.loads(tt('solid %d' % n).split(' ', 1)[1]); cmd('tt place Tester %d 0 -5' % n, .1); until(lambda: isopen(n), 6); b = json.loads(tt('solid %d' % n).split(' ', 1)[1]); ok('door %s: shut = all nine parts stop a body, open = none of them' % name(n), sum(a) == 9 and sum(b) == 0, 'shut %s open %s' % (a, b))
    m = S.size(); o = []; away(); calm(); cmd('tt place Tester 6 0 -5', .1); until(lambda: isopen(6), 6); time.sleep(.3)
    for k in range(9): o.append(tt('part Tester 6 %d' % k)); time.sleep(.5); o[-1] += ' then ' + state(6)['st']['6']['door']
    bad = [l for l in S.text(m).split('\n') if re.search(r'Cannot get property|IllegalArgument|Failed to handle packet|suppressing error|TT FAILED|KICK of', l)]; ok('a click on each of the nine parts: no error, the door is open again half a second later', not bad and all(q.endswith('then OOOOOOOOO') for q in o), '%s | %s' % (o[:3], bad[:2]))
    q = {tuple(c[:3]) for c in ST[6]['cells']}; x0, y0, z0 = (min(c[i] for c in q) - 2 for i in range(3)); x1, y1, z1 = (max(c[i] for c in q) + 2 for i in range(3)); box = [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]
    for k in (0, 1, 8): a = cells(box); r = tt('part Tester 6 %d break' % k); time.sleep(.6); b = cells(box); diff = sorted(c for c in box if not same(a[c], b[c]) and c not in {tuple(v[:3]) for v in ST[6]['ring']}); ok('he breaks part %d: the whole door goes, and nothing else' % k, diff == sorted(map(tuple, ST[6]['door'])), '%s; changed %s' % (r, diff)); cmd('kill @e[type=item,x=%d,y=%d,z=%d,distance=..12]' % tuple(ST[6]['at'])); farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200); away(); calm(); cmd('tt place Tester 6 0 -5', .1); until(lambda: isopen(6), 6)
    stand('start put the door back', [6], 4); away(); calm()
WAYS = {}
def ways(n): d = js('ways %d' % n, 90); return {(int(a), int(b)): int(c) for a, b, c in d.get('ways', [])}, d.get('points', d)
def p_ways0(one=None):
    for n in [int(one)] if one else ST: cmd('tp Tester %.1f %d %.1f' % (ST[n]['at'][0], ST[n]['at'][1] + 12, ST[n]['at'][2]), .2); cmd('gamemode spectator Tester', 2.5); WAYS[n] = ways(n)[0]; print('     ', name(n), 'ways', WAYS[n]); json.dump([[n, [[*k, v] for k, v in w.items()]] for n, w in WAYS.items()], open(farm.r + '/ways.json', 'w'))
    cmd('gamemode survival Tester', .2); away()
def p_ways(one=None):
    """a colonist's ways round every cabin, before and after: a cabin may not close a way"""
    for q in (HERE + '/ways.json', farm.r + '/ways.json'): WAYS.update({n: {(a, b): v for a, b, v in w} for n, w in json.load(open(q))} if not WAYS and os.path.exists(q) else {})
    for n in [int(one)] if one else [q for q in ST if q not in SKIP]:
        cmd('gamemode spectator Tester', .1); cmd('tp Tester %.1f %d %.1f' % (ST[n]['at'][0], ST[n]['at'][1] + 12, ST[n]['at'][2]), 2.5); b, p = ways(n); a = WAYS.get(n, {}); worse = {k: (a[k], b.get(k)) for k in a if 0 <= a[k] <= 120 and (b.get(k, -1) < 0 or b[k] > a[k] + 20)}          # longer ways are at the end of what the search looks at
        ok('the ways of the colony past the cabin stay open: ' + name(n), len(a) > 0 and not worse, '%d ways between places round it, none much longer (longest detour %s steps); worse: %s; places %s' % (len(a), max([b.get(k, 0) - a[k] for k in a if a[k] >= 0 and b.get(k, -1) >= 0] or [0]), worse, p))
    cmd('gamemode survival Tester', .2); away()
def p_aims():
    for n in [q for q in ST if q not in SKIP]: away(); calm(); cmd('tt place Tester %d 0 -2.9' % n, .1); until(lambda: isopen(n), 6); time.sleep(.3); a = js('aims Tester %d' % n, 60); ok('30 places in the cabin %s, a look at every name: the right touch field, for a click and for look and sneak' % name(n), a.get('looks', 0) >= 30 * (len(ST) - len(SKIP)) and a.get('bad') == 0, a)
    away(); calm()
def p_check(): farm.type('function turbolift:check', r'\[Turbolift\] (Self-check|\d+ of)', r'\[Turbolift\] (PROBLEM|STOPPED)', 100)
def p_oil():
    """the oil station is not on this land: its pump is set by hand, then the tenth cabin has to come"""
    q = (-1106, 75, 4724); cmd('forceload add -1106 4724', 2); a = cells([q])[q]; cmd('setblock -1106 75 4724 createdieselgenerators:pumpjack_bearing[facing=south]', 1); cmd('forceload remove -1106 4724', 1); farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200)
    SKIP.discard(10); stand('the tenth cabin stands once the oil station is there', [10], 4); s = state(10); ok('  and is switched on', s['st']['10'].get('ok') == 1, json.dumps(s)); cmd('forceload add -1106 4724', 2); cmd('setblock -1106 75 4724 ' + a, 1); cmd('forceload remove -1106 4724', 1); print('      the pump place was', a)
def rides(text, plan, who='Tester', t=900):
    tt('zero'); cmd('tt rec ' + who); farm.ticks(); m = S.size(); S.cmd('tt rides %s %s' % (who, ' '.join(plan))); l = S.wait(r'TT all rides done ' + who + r'|TT FAILED|TT rides \w+ stopped', farm.left(t), m); time.sleep(.5); k = farm.ticks()
    R = [json.loads(q[q.index('{'):]) for q in lines(m, r'TT ride \d+ \{')]; R = [r for r in R if r['who'] == who]; bad = [r for r in R if not r.get('ok')]; alarm = lines(m, r'TT ALARM'); srv = lines(m, r'moved wrongly|moved too quickly|KICK of|Flying is not'); g = lambda q: (min([r[q] for r in R if q in r] or [0]), max([r[q] for r in R if q in r] or [0]))
    ok(text, bool(l) and 'done' in l and len(R) == len(plan) and not bad and not alarm and not srv, '%d rides, %d bad; ticks from the click to the jump %d..%d, to the open door %d..%d; the door opened %d..%d ticks after he came; place after the jump differs by at most %s blocks; alarms %s; the server complained %s; longest tick %s ms, mean %s ms; first bad %s' % (
        len(R), len(bad), *g('jump'), *g('open'), *g('door_ticks'), g('off')[1], alarm[:2], srv[:2], k.get('longest_ms'), k.get('mean_ms'), json.dumps(bad[:2])))
def p_rides(plan='some'):
    n = [q for q in ST if q not in SKIP]
    if plan == 'all': p = ['%d-%d' % (a, b) for a in n for b in n if a != b]; random.Random(3).shuffle(p)
    elif plan.isdigit(): k = int(plan); p = ['%d-%d' % q for m in n if m != k for q in ((k, m), (m, k))]
    elif plan == 'some': p = ['%d-%d' % q for q in [(1, 6), (6, 4), (4, 7), (7, 2), (2, 9), (9, 1), (1, 4), (4, 3), (3, 8)]]
    else: p = plan.split(',')
    rides('rides ' + (plan if plan != 'all' else 'from every cabin to every other one'), p, t=2400)
def choose(who, a, b):
    """Tester clicks. Friend is a guest of the colony (no rank): his clicks are refused by the colony mod, so he looks at the name and sneaks"""
    if who == 'Tester': return tt('click %s %d %d' % (who, a, b))
    tt('look %s %d %d' % (who, a, b)); time.sleep(.3); r = tt('sneak %s 1' % who); time.sleep(.45); tt('sneak %s 0' % who); return r
def go(who, a, b, x=0, z=.5, left=False):
    """who stands in cabin a and chooses b"""
    cmd('tt place %s %d %s %s' % (who, a, x, z), .1); r = until(lambda: isopen(a), 6); time.sleep(.5); return choose(who, a, b), r
def jumps(m, who, to=None): return [j for j in (json.loads(q[q.index('{'):]) for q in lines(m, r'TT jump %s ' % who)) if to is None or j['to'] == to]
def bars(m): return [re.split(r'BAR to ', q)[1] for q in lines(m, r'BAR to ')]
def rode(j): return bool(j) and j['off'] is not None and j['off'] < .05 and abs((j['turned'] - j['should'] + 180) % 360 - 180) < .1
def p_two(to=None):
    if to: return two5(int(to))
    ok('a second player joins', friend(), where('Friend')); cmd('tt rec Tester Friend'); tt('zero')
    # both in one cabin
    cmd('tt place Friend 1 -0.8 -0.5', .2); m = S.size(); print('     ', go('Tester', 1, 6, .7, .6)); l = S.wait(r'TT jump Tester.*"to":6', 12, m); time.sleep(4.6); a, b = [[q for q in jumps(m, w) if q['to'] == 6] for w in ('Tester', 'Friend')]
    ok('two players in one cabin travel together, each on his own spot', bool(a and b) and rode(a[0]) and rode(b[0]) and a[0]['t'] == b[0]['t'], '%s | %s | now %s, %s' % (a[:1], b[:1], where('Tester')['station'], where('Friend')['station']))
    # change places
    cmd('tt place Tester 4 0.5 0.8', .1); cmd('tt place Friend 7 -0.5 0', .1); until(lambda: isopen(4) and isopen(7), 8); time.sleep(.5); m = S.size(); choose('Tester', 4, 7); choose('Friend', 7, 4); S.wait(r'TT jump Friend', 12, m); time.sleep(4.6); a, b = jumps(m, 'Tester'), jumps(m, 'Friend')
    ok('two groups that want each other\'s place change places in the same tick', bool(a and b) and rode(a[0]) and rode(b[0]) and a[0]['t'] == b[0]['t'] and a[0]['to'] == 7 and b[0]['to'] == 4, '%s | %s' % (a[:1], b[:1])); s = state(4, 7); ok('  and both doors open', all(s['st'][q]['door'][0] == 'O' for q in ('4', '7')), json.dumps(s))
    # two different rides at the same time
    cmd('tt place Tester 2 0 0', .1); cmd('tt place Friend 9 0 0', .1); until(lambda: isopen(2) and isopen(9), 8); time.sleep(.5); m = S.size(); choose('Tester', 2, 3); time.sleep(.5); choose('Friend', 9, 8); S.wait(r'TT jump Friend', 12, m); time.sleep(4.6); a, b = jumps(m, 'Tester'), jumps(m, 'Friend')
    ok('two rides at the same time in four cabins', bool(a and b) and rode(a[0]) and rode(b[0]) and a[0]['to'] == 3 and b[0]['to'] == 8, '%s | %s' % (a[:1], b[:1]))
    # both to the same place: one after the other
    cmd('tt place Tester 1 0 0', .1); cmd('tt place Friend 9 0 0', .1); until(lambda: isopen(1) and isopen(9), 8); time.sleep(.5); m = S.size(); choose('Tester', 1, 6); choose('Friend', 9, 6); S.wait(r'TT jump Tester', 12, m); time.sleep(4); x = where('Friend')['station']; tt('walk Tester 6 0 -5'); S.wait(r'TT jump Friend', 20, m); time.sleep(4.6); a, b = jumps(m, 'Tester'), jumps(m, 'Friend')
    ok('two groups want the same place: the second waits until the cabin there is empty, then it comes too', bool(a and b) and rode(a[0]) and rode(b[0]) and b[0]['t'] > a[0]['t'] + 60 and x and x['n'] == 9, 'Friend waited at %s; %s | %s' % (x, a[:1], b[:1])); r = js('report'); ok('  nobody was in a block, fell or was hurt', r.get('alarms') == 0, r)
def p_busy(to='8'):
    to = int(to); friend(); cmd('tt rec Tester Friend'); tt('zero'); away('Friend'); cmd('tt place Friend %d 0.4 0.6' % to, 2.5); m = S.size(); print('     ', go('Tester', 2, to)); time.sleep(4); a = jumps(m, 'Tester', to); s = where('Tester')['station']; told = bars(m); m2 = S.size()
    ok('somebody stands in the cabin there: the ride waits, doors open, both are told', not a and s and s['n'] == 2 and isopen(2) and isopen(to) and any('Tester: Somebody is in the cabin there' in v for v in told) and any('Friend: Somebody wants to come here' in v for v in told), 'he stands at %s; %s' % (s, told[-4:])); tt('walk Friend %d 0 -4.4' % to); S.wait(r'TT jump Tester', 10, m2); a = jumps(m2, 'Tester'); ok('  he steps out: the ride begins', bool(a) and rode(a[0]), a[:1]); time.sleep(4.6)
    away(); away('Friend'); calm(); cmd('tt place Friend %d 0.4 0.6' % to, 2.5); m = S.size(); go('Tester', 2, to); l = S.wait(r'TT jump Tester.*"to":%d' % to, 40, m); time.sleep(.5); f = where('Friend'); a, b = jumps(m, 'Tester', to), jumps(m, 'Friend'); time.sleep(4.6)
    ok('he does not move for 15 seconds: he comes to the front of the door, unhurt, then the ride begins', bool(a) and rode(a[-1]) and f['station'] and f['station']['n'] == to and f['station']['l'][2] < -3 and f['hp'] == 20, 'Friend %s; %s; %s' % (f, a[-1:], bars(m)[-5:])); r = js('report'); ok('  nobody was in a block, fell or was hurt', r.get('alarms') == 0, r)
def getsout(who, n, text, sec=6):
    """who is in the closed cabin n: the door opens and he walks out"""
    d = until(lambda: isopen(n), sec); w0 = where(who); m = S.size(); tt('walk %s %d 0 -5' % (who, n)); l = S.wait(r'TT walked ' + who, 10, m); j = json.loads(l[l.index('{'):]) if l else {}; w = where(who)
    ok(text, d[0] is not None and j.get('there') and not j.get('refused') and w['hp'] == 20 and not w['wall'], 'the door opened after %s s; he was at %s; walked %s; now %s hp %s' % (d[1], w0.get('station'), j, w.get('station'), w.get('hp')))
def p_leave(to='7'):
    X = int(to)
    friend(); cmd('tt rec Tester Friend'); tt('zero'); away('Friend'); away(); calm()
    for wait, text in ((1.6, 'before the jump'), (4.4, 'after the jump, before the doors open')):
        go('Friend', 1, X); time.sleep(wait); s = state(1, X); w = where('Friend'); leave('Friend'); t = calm(20); s2 = state(); Q = ('1', to); ok('a player leaves the game during the ride, %s: everything goes to sleep' % text, not s2.get('run') and not s2.get('watch') and all('l' not in s2['st'][q]['door'] for q in Q) and not any(s2['st'][q].get(k) for q in Q for k in 'dra'), 'he was at %s; doors then %s; after %s s %s' % (w.get('station'), {q: v['door'] for q, v in s['st'].items()}, t, json.dumps({q: s2['st'][q] for q in Q}))); forced('  and no land stays loaded')
        friend(); w = where('Friend')['station']; getsout('Friend', int(w['n']) if w else 1, '  he comes back into the closed cabin: the door opens, he walks out'); away('Friend'); calm()
    # one of two leaves
    cmd('tt place Friend 1 -0.8 -0.5', .2); m = S.size(); go('Tester', 1, 6, .7, .6); time.sleep(1.5); leave('Friend'); S.wait(r'TT jump Tester.*"to":6', 12, m); time.sleep(4.6); a = jumps(m, 'Tester', 6); ok('one of two leaves: the other one arrives', bool(a) and rode(a[-1]) and isopen(6), a[-1:]); friend(); getsout('Friend', 1, '  and he comes back in the first cabin and walks out'); away('Friend'); away(); calm()
    # he comes back into a cabin that others are riding to
    go('Friend', X, 1); time.sleep(1.2); leave('Friend'); calm(15); m = S.size(); go('Tester', 2, X); time.sleep(1.4); friend(); w = where('Friend'); l = S.wait(r'TT jump Tester.*"to":%d' % X, 30, m); time.sleep(4.6); a = jumps(m, 'Tester', X); f = where('Friend')
    ok('somebody comes back into the game in the very cabin others are riding to: he gets out first', bool(a) and rode(a[-1]) and f['hp'] == 20 and f['station'] and f['station']['l'][2] < -2.6, 'he woke up at %s; now %s; %s; %s' % (w.get('station'), f.get('station'), a[-1:], bars(m)[-5:])); r = js('report'); ok('  nobody was in a block, fell or was hurt', r.get('alarms') == 0, r)
def p_cut(which='all', pair='1-9'):
    A, B = map(int, pair.split('-'))
    """the server stops or loses its power in the middle of a ride"""
    for how, wait, flush, text in [('stop', 2.0, 0, 'clean stop before the jump'), ('stop', 4.4, 0, 'clean stop after the jump'), ('crash', 1.6, 1, 'power cut before the jump, all saved a moment before'), ('crash', 4.3, 1, 'power cut after the jump, all saved a moment before'), ('crash', 2.4, 0, 'power cut in the ride, nothing saved')]:
        if which != 'all' and which not in text.replace(' ', '_'): continue
        friend(); away(); away('Friend'); calm(); cmd('save-all flush', 6) if how == 'crash' and not flush else None; go('Friend', A, B, .5, .6); time.sleep(wait); s = state(A, B); text = '%s -> %s, %s' % (name(A), name(B), text)
        if flush: S.ask('save-all flush', 'Saved the game', 200)
        w = where('Friend'); farm.again(how); s2 = state(A, B); friend(); f = where('Friend'); n = int(f['station']['n']) if f.get('station') else None; print('      before: Friend at', w.get('station'), json.dumps(s['st']), '| after the start:', json.dumps(s2['st']), 'run', s2.get('run'), 'watch', s2.get('watch'), '| Friend', f)
        inside = n is not None and f['station']['l'][2] > -2.6
        ok('%s: he comes back unhurt, not in a block, on firm ground' % text, f['hp'] == 20 and not f['wall'] and f['fall'] < .5, f)
        if inside: getsout('Friend', n, '  the door opens for him within seconds and he walks out', 8)
        away('Friend'); [cmd('tt place Tester %d 0 %s' % (q, FAR(q)), 2.5) for q in (A, B)]; away(); t = calm(25); s3 = state(A, B); ok('  after that everything sleeps, and as soon as somebody came by both doors are shut and not locked', not s3.get('run') and not s3.get('watch') and all(s3['st'][str(q)]['door'] == 'S' * 9 for q in (A, B)), 'after %s s %s' % (t, json.dumps({q: s3['st'][str(q)] for q in (A, B)}))); forced('  no land stays loaded')
        rides('  rides go on', ['%d-%d' % (A, B), '%d-%d' % (B, A)])
def p_pets():
    cmd('tt rec Tester'); tt('zero'); away(); calm(); cmd('tt place Tester 6 0.6 0.6', 2); print('     ', tt('lead Tester pig')); time.sleep(.6); a = js('pets'); m = S.size(); print('     ', tt('click Tester 6 8')); l = S.wait(r'TT jump Tester', 12, m); time.sleep(3); b = js('pets'); j = jumps(m, 'Tester')
    ok('a player with a pig on a lead: he travels, the pig waits unhurt in front of the door', bool(j) and rode(j[-1]) and a[0].get('lead') == 'Tester' and len(b) == 1 and b[0]['hp'] == a[0]['hp'] and not b[0]['wall'] and abs(b[0]['at'][0] - ST[6]['at'][0]) < 8, 'before %s; after %s; %s; %s' % (a, b, j[-1:], bars(m)[-4:])); d = ask('execute at @e[tag=tt_pet,limit=1] run data get entity @e[type=item,limit=1,sort=nearest,distance=..9] Item.id', r'entity data|No entity', 5); ok('  the lead is not lost: it lies beside the pig', 'minecraft:lead' in d, d[-90:]); cmd('kill @e[tag=tt_pet]'); cmd('kill @e[type=item,distance=..400]')
def inside(n, x, z):
    s = ST[n]; a, b = x, z
    for _ in range(s['t']): a, b = -b, a
    return [s['at'][0] + .5 + a, s['at'][1] + 1, s['at'][2] + .5 + b]
def p_seat():
    for kind, extra in (('horse', ',Tame:1b'), ('boat', ''), ('minecart', '')):
        cmd('tt rec Tester'); tt('zero'); away(); calm(); q = ' '.join('%.2f' % v for v in inside(6, 0, .2)); cmd('tt place Tester 6 0 0.2', 1.5); cmd('summon minecraft:%s %s {Tags:["tt_pet"]%s}' % (kind, q, extra), .4); cmd('ride Tester mount @e[tag=tt_pet,limit=1]', .6); w = where('Tester'); m = S.size(); print('     ', w, tt('click Tester 6 8')); l = S.wait(r'TT jump Tester.*"to":8', 12, m); time.sleep(3); b = js('pets'); j = [v for v in jumps(m, 'Tester') if v['to'] == 8]; v = where('Tester')
        ok('a player who sits in a %s: he gets off and travels, the %s waits in front of the door' % (kind, kind), w.get('riding') and bool(j) and v['station'] and v['station']['n'] == 8 and not v['riding'] and v['hp'] == 20 and len(b) == 1 and not b[0]['wall'] and abs(b[0]['at'][0] - ST[6]['at'][0]) < 8, 'before %s; after %s; %s; %s' % (w, v, j[-1:], b)); cmd('kill @e[tag=tt_pet]')
    r = js('report'); ok('  nobody was in a block, fell or was hurt', r.get('alarms') == 0, r)
def p_colony(at='6'):
    """the colony's people: no way onto the threshold, unhurt in a door that shuts, never on a ride"""
    away(); calm(); cmd('tt rec Tester'); at = int(at)
    for n in [q for q in ST if q not in SKIP] if at == 6 else [at]:
        c = cell(n, 0, 0); a = cell(n, 0, -4); cmd('tt place Tester %d 0 -5' % n, .1); until(lambda: isopen(n), 6); time.sleep(.3); p = js('path %d %d %d %d %d %d' % (*a, *c)); step = [q for q in p.get('nodes', []) if max(abs(q[0] - ST[n]['at'][0]), abs(q[2] - ST[n]['at'][2])) <= 2 and 0 <= q[1] - ST[n]['at'][1] <= 3]
        ok('colonists have no way into the open cabin: ' + name(n), 'nodes' in p and not step, 'path %s, in the cabin %s' % (p.get('nodes', p), step))
    for x, z, text in ((0, .3, 'in the cabin'), (0, -2, 'in the doorway'), (.8, -2.5, 'on the edge of the door')):
        away(); calm(); cmd('tt place Tester %d 0.8 0.9' % at, .1); until(lambda: isopen(at), 6); print('     ', tt('citizen %d %s %s' % (at, x, z))); time.sleep(.5); a = js('citizen?'); m = S.size(); S.cmd('tt click Tester %d 9' % at); S.wait(r'TT jump Tester', 12, m); time.sleep(3); b = js('citizen?'); j = jumps(m, 'Tester')
        ok('a colonist stands %s (%s) when the doors shut: he does not travel, is unhurt and free' % (text, name(at)), bool(j) and rode(j[-1]) and a.get('station') and a['station']['n'] == at and a['station']['l'][2] > -3 and b.get('alive') and b['hp'] == a['hp'] and not b['wall'] and (not b['station'] or b['station']['n'] == at and not (abs(b['station']['l'][0]) < 1.5 and b['station']['l'][2] > -2.2)), 'before %s; after %s' % (a, b)); tt('citizen home')
def p_guest():
    """a player without any rank in the colony, no operator: clicks are refused by the colony, a look and sneaking work"""
    friend(); cmd('tt rec Friend'); tt('zero'); away(); away('Friend'); calm(); m = S.size(); cmd('tt place Friend 6 0 .5', .1); until(lambda: isopen(6), 6); time.sleep(.5); print('     ', tt('click Friend 6 9')); S.wait(r'TT jump Friend', 8, m); a = jumps(m, 'Friend', 9); ok('(a guest clicks: does the colony allow it?)', None, 'rode: %s; chat %s' % (bool(a), bars(m)[-4:])); time.sleep(3)
    cmd('tt place Friend 6 0.3 0.4', .1); until(lambda: isopen(6), 6); time.sleep(.5); m = S.size(); tt('look Friend 6 9'); time.sleep(.5); x = state(6)['st']['6'].get('r'); tt('sneak Friend 1'); l = S.wait(r'TT jump Friend', 10, m); tt('sneak Friend 0'); a = jumps(m, 'Friend'); time.sleep(3)
    ok('a guest looks at a name and sneaks: he rides there', not x and bool(a) and rode(a[-1]) and a[-1]['to'] == 9, '%s; %s' % (a[-1:], bars(m)[-4:]))
    cmd('tt place Friend 9 0.3 0.4', .1); time.sleep(1); m = S.size(); tt('sneak Friend 1'); cmd('tt walk Friend 9 0 0.4', 1.5); tt('sneak Friend 0'); ok('  sneaking without a look at a name does nothing', not state(9)['st']['9'].get('r'), json.dumps(state(9)))
def p_creative():
    cmd('gamemode creative Tester', .3); rides('a player in creative mode', ['3-6', '6-3']); cmd('gamemode survival Tester', .3)
    cmd('gamemode spectator Tester', .3); cmd('tt place Tester 6 0 0', 3); s = state(6); ok('a spectator does not wake a cabin', not s['st']['6'].get('d'), json.dumps(s)); cmd('gamemode survival Tester', .3); away()
def p_carry():
    away(); calm(); cmd('tt place Tester 6 0.2 0.7', .1); until(lambda: isopen(6), 6); time.sleep(.5); cmd('clear Tester', .3); c = js('carry Tester 6 4'); ok('nobody can carry a touch field or the door away (Carry On)', c.get('took_field') is False and c.get('field_there') and c.get('took_door') is False and '-' not in c.get('door', '-'), c); time.sleep(8); away(); calm()
def p_broken():
    """the door is broken, something stands in a cabin: nobody is sent there; start repairs"""
    away(); calm(); c = ST[8]['cells']; cmd('tt place Tester 8 0 -5', 1.5); d = ST[8]['door'][0]; cmd('setblock %d %d %d minecraft:chest' % tuple(cell(8, 0, 0)), .3); away(); calm(); m = S.size(); go('Tester', 6, 8); time.sleep(3.2); j = jumps(m, 'Tester', 8); s = where('Tester'); ok('a chest stands in the cabin there: no ride, the doors open again, he is told', not j and s['station']['n'] == 6 and isopen(6), '%s; %s' % (s['station'], bars(m)[-3:]))
    cmd('tt place Tester 8 0 -5', 1.5); q = cell(8, 0, 0); cmd('setblock %d %d %d minecraft:air' % tuple(q), .3); [cmd('setblock %d %d %d minecraft:air' % tuple(v), .02) for v in ST[8]['door']]; time.sleep(2.5); s = state(8); ok('a broken door: the cabin is out of order and does not get a new door by itself', not s['st']['8'].get('ok') and set(s['st']['8']['door']) == {'-'}, json.dumps(s)); away(); calm(); cmd('tt place Tester 6 0 0', 2); t = js('texts 6'); ok('  its name is gone from the panels', name(8) not in t and name(9) in t, t); away(); calm()
    farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200); stand('start repairs it', [8], 4); rides('  and rides go there again', ['6-8', '8-6']); cmd('kill @e[type=item,x=%d,y=%d,z=%d,distance=..12]' % tuple(ST[8]['at']))
def p_cost():
    away(); calm(); time.sleep(3); farm.ticks(); time.sleep(40); a = farm.ticks(); cmd('tt place Tester 6 0 0', 2); farm.ticks(); time.sleep(40); b = farm.ticks(); away(); calm(); farm.ticks(); m = S.size(); S.cmd('tt rides Tester ' + ' '.join(['6-9', '9-6'] * 4)); S.wait(r'TT all rides done', 200, m); c = farm.ticks(); ok('cost', None, 'mean ms a tick: asleep %s, somebody in a cabin %s, riding %s; longest tick %s / %s / %s ms' % (a.get('mean_ms'), b.get('mean_ms'), c.get('mean_ms'), a.get('longest_ms'), b.get('longest_ms'), c.get('longest_ms')))
def p_others(more=''):
    """the start lines of the other packs are typed once more: four cabins stand in walls that those packs built. Does one of them change a cabin?"""
    k = [n for n in ST if n not in SKIP]
    for c in ('terra', 'hill', 'camp', 'works', 'garrison', 'greathall', 'hilltop') + tuple(q for q in more.split(',') if q):
        m = S.size(); S.cmd('lab as Tester function %s:start' % c); t0 = time.time(); old = -1; quiet = time.time()
        while time.time() - t0 < 240 and time.time() - quiet < 12:
            n = len(farm.chat(m)); quiet = time.time() if n != old else quiet; old = n; time.sleep(1)
        print('      /function %s:start' % c); [print('         ', a, b[:230].replace('\n', ' | ')) for a, b in farm.chat(m)[-6:]]
        q = {tuple(v[:3]): PAL[v[4]] for n in k for v in ST[n]['cells']}; h = cells(sorted(q)); bad = [(v, h[v], q[v]) for v in q if not same(q[v], h[v])]; ok('/function %s:start typed again: the cabins stay as they are' % c, not bad, '%d of %d blocks differ; %s' % (len(bad), len(q), bad[:4]))
        if bad: farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200); stand('  the turbolift start line repairs them', k, 4)
def undo():
    if not where('Friend').get('gone'): away('Friend')
    S.ask('lab as Tester function turbolift:undo', r'\[Turbolift\] This takes', 20); time.sleep(1); return farm.type('function turbolift:undo', r'\[Turbolift\] (Now type|Not finished)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200)
def p_undo():
    away(); cmd('tt place Tester 6 0 0', 2); undo_in(); undo(); n = list(ST); stand('undo: every block of all places is as before', n, 3); ring('  also the ground under the walls', n); forced(); s = state(); ok('  nothing is drawn, nothing runs', not s.get('run') and not s.get('watch') and not any('drawn' in v for v in s['st'].values()), json.dumps(s)[:500])
def undo_in():
    if not where('Friend').get('gone'): away('Friend')
    """somebody is in a cabin when undo comes: it waits for him"""
    S.ask('lab as Tester function turbolift:undo', r'\[Turbolift\] This takes', 20); time.sleep(1); m = S.size(); S.cmd('lab as Tester function turbolift:undo'); l = S.wait(r'\[Turbolift\] Headquarters: somebody', 60, m); time.sleep(3); a = cells([tuple(c[:3]) for c in ST[6]['cells']]); whole = all(same(PAL[c[4]], a[tuple(c[:3])]) for c in ST[6]['cells']); ok('undo waits while somebody is in a cabin', bool(l) and whole, l and l[-120:]); m = S.size(); away(); l = S.wait(r'\[Turbolift\] (Now type|Not finished|PROBLEM)', 60, m); ok('  he steps out: it goes on to the end', bool(l) and 'Now type' in l, [q for q in say_(m)])
def p_undone():
    undo(); n = list(ST); stand('undo: every block of all places is as before', n, 3); ring('  also the ground under the walls', n)
# ---------------------------------------------------------------------------------------------------------------- the version with the Factory cabin
SNAP = HERE + '/snap.json' if os.path.exists(HERE + '/snap.json') else farm.r + '/snap.json'; BOX5 = [(x, y, z) for x in range(-1257, -1246) for y in range(41, 50) for z in range(4917, 4928)] if 5 in ST else []
def places(n=None): return {tuple(c[:3]) for k in (n or ST) for q in ('cells', 'ring') for c in ST[k][q]}
def snap(): return {tuple(c[:3]): c[3] for c in json.load(open(SNAP))}
def p_snap():
    """the land of this world before anything is built: the undo has to bring exactly this back"""
    h = cells(sorted(places() | set(BOX5))); json.dump([[*c, q] for c, q in h.items()], open(SNAP, 'w')); o = {tuple(c[:3]): PAL[c[3]] for k in ST for q in ('cells', 'ring') for c in ST[k][q]}; d = [(c, h[c], o[c]) for c in o if not same(o[c], h[c]) and c not in set(BOX5)]; print('      %d places written down; %d of them are not as in my copy: %s' % (len(h), len(d), d[:6]))
def back(text, want):
    s = snap(); h = cells(sorted(want)); bad = [(c, h[c], s[c]) for c in want if not same(s[c], h[c]) and not {h[c].split('[')[0], s[c].split('[')[0]} == {'minecraft:grass_block', 'minecraft:dirt'}]; ok(text, not bad, '%d of %d blocks differ; %s' % (len(bad), len(want), bad[:4])); soil = [c for c in want if not same(s[c], h[c])]; print('      grass that is earth now or the other way round:', len(soil) - len(bad)); return not bad
def p_back(): back('every place is exactly as it was in this world before the first cabin was built', places([n for n in ST if n != 5])); ring('  also the ground under the walls', [n for n in ST if n != 5])
def quiet_line(line, end, bad, t=400): m = S.size(); farm.type('function ' + line, end, bad, t); return [q[1] for q in farm.chat(m)]
FEND, FBAD = r'\[Factory\] (Now type|All is there|Everything else is there)', r'\[Factory\] (PROBLEM|STOPPED|Not started)'
def fundo():
    S.ask('lab as Tester function factory:undo', r'\[Factory\] .*Are you sure', 30); time.sleep(1); return quiet_line('factory:undo', r'\[Factory\] (Now type|Done, but)', FBAD, 600)
def p_swap():
    """the new zip lies over the old one, the server was stopped for it; the line is typed once"""
    SKIP.clear(); HELD.update(held()); old = [n for n in ST if n != 5]; stand('the zip is exchanged, nothing typed yet: the nine cabins stand', old, 4); s = state(); ok('  and are switched on, the tenth is not there', all(s['st'][str(n)].get('ok') == 1 for n in old) and not s['st']['5'].get('ok') and '-' in s['st']['5']['door'], json.dumps(s)[:600]); rides('  rides go on before the line is typed', ['1-6', '6-9', '9-1'])
    friend(); cmd('tt rec Tester Friend'); tt('zero'); cmd('tt place Friend 5 1 -4.2', 1); f0 = where('Friend'); cmd('tt place Tester 1 0 0.3', .1); until(lambda: isopen(1), 6); time.sleep(.6); t0 = js('texts 1'); want = sorted(places(old)); a = cells(want); m = S.size(); farm.type(*START); t = say_(m); b = cells(want); d = [c for c in want if a[c] != b[c] and 'sliding_door' not in a[c]]; [print('     ', q) for q in t]
    ok('/function turbolift:start typed once: ten cabins, no word about the other nine', any('Done. 10 cabins stand and work' in q for q in t) and not [q for q in t if any(name(n) + ':' in q for n in ST)], t); ok('  not one block of the nine old cabins or under their walls was touched', not d, d[:5]); stand('  the new cabin stands, block for block', [5], 4); s = state(); ok('  all ten are switched on', all(s['st'][str(n)].get('ok') == 1 for n in ST), json.dumps(s)[:900]); t1 = js('texts 1'); ok('  the panel of the cabin he stands in shows the new name at once', 'Factory' not in t0 and 'Factory' in t1 and len(t1) == len(t0) + 1, t1)
    f1 = where('Friend'); ok('  somebody who stood in the factory, in front of the place, stands there still, unhurt', f1['pos'] == f0['pos'] and f1['hp'] == 20 and not f1['wall'], '%s -> %s' % (f0, f1)); forced(); r = js('report'); ok('  nobody was in a block, fell or was hurt', r.get('alarms') == 0, r); away(); away('Friend'); calm()
def two5(n):
    friend(); cmd('tt rec Tester Friend'); tt('zero')
    def pair(text, a, b, together=False):
        cmd('tt place Friend %d -0.8 -0.5' % (a if together else b), .2); cmd('tt place Tester %d 0.7 0.6' % a, .2); until(lambda: isopen(a) and isopen(a if together else b), 8); time.sleep(.6); m = S.size(); choose('Tester', a, b); None if together else choose('Friend', b, a); S.wait(r'TT jump Friend', 14, m); time.sleep(5.6); p, q = jumps(m, 'Tester'), jumps(m, 'Friend')
        ok(text, bool(p and q) and rode(p[0]) and rode(q[0]) and p[0]['t'] == q[0]['t'] and p[0]['to'] == b and q[0]['to'] == (b if together else a) and isopen(b), '%s | %s' % (p[:1], q[:1]))
    pair('two players travel together from %s to %s' % (name(1), name(n)), 1, n, True); pair('  and together on to %s' % name(9), n, 9, True); pair('two groups change places: %s and %s' % (name(n), name(4)), n, 4); r = js('report'); ok('  nobody was in a block, fell or was hurt', r.get('alarms') == 0, r); away(); away('Friend'); calm()
def p_animals(n='5'):
    """animals of the farm hall: one in the cabin, one in the doorway, one in front when the doors shut"""
    n = int(n); away(); calm(); cmd('tt rec Tester'); tt('zero')
    for kind in ('cow', 'chicken', 'pig'):
        cmd('tt place Tester %d 0.9 0.9' % n, .1); until(lambda: isopen(n), 6); [cmd('summon minecraft:%s %.2f %.2f %.2f {Tags:["tt_pet"],NoAI:%db,PersistenceRequired:1b}' % ((kind,) + tuple(inside(n, x, z)) + (1,)), .1) for x, z in ((-.5, .3), (0, -2), (.4, -4.2))]; time.sleep(.4); a = js('pets'); m = S.size(); S.cmd('tt click Tester %d 6' % n); S.wait(r'TT jump Tester', 12, m); time.sleep(3.4); b = js('pets'); j = jumps(m, 'Tester')
        lo = [ttl(n, q['at']) for q in b]; ok('%s: a %s in the cabin, one in the doorway, one in front: none of them travels, none is hurt or in a block' % (name(n), kind), bool(j) and rode(j[-1]) and len(b) == 3 and all(q['hp'] == a[0]['hp'] and not q['wall'] for q in b) and all(abs(v[0]) < 6 and -8 < v[2] < -2.3 for v in lo), 'before %s; after %s = %s; %s' % (a, b, lo, j[-1:])); cmd('kill @e[tag=tt_pet]', .3); cmd('kill @e[type=item,x=%d,y=%d,z=%d,distance=..12]' % tuple(ST[n]['at']))
    away(); calm()
def ttl(n, p):
    s = ST[n]; x, z = p[0] - s['at'][0] - .5, p[2] - s['at'][2] - .5
    for _ in range((4 - s['t']) % 4): x, z = -z, x
    return [round(x, 2), round(p[1] - s['at'][1] - 1, 2), round(z, 2)]
def p_people():
    """the factory's own ways past the new door: a player walks along it and to the elevator, a colonist finds his way, the elevator's door stands free, the factory itself says that all is there"""
    friend(); cmd('tt rec Friend'); tt('zero'); away(); calm()
    for text, a, b in (('along the front of the door (x -1248)', (3, -3.4), (-1.1, -3.4)), ('and back', (-1.1, -3.4), (3, -3.4)), ('two steps in front of it (x -1247)', (3, -4.6), (-1.1, -4.6)), ('from the door along the wall to the elevator', (0, -3.4), (6, -3.4)), ('into the passage to the door of the elevator (x -1250, z 4928)', (6, -3.4), (6, -2.4)), ('and out again', (6, -2.4), (6, -3.4)), ('from there back along the cabin', (6, -3.4), (3, -3.4)), ('and into the room', (3, -3.4), (0, -6.5))):
        cmd('tt place Friend 5 %s %s' % a, 1.2); m = S.size(); tt('walk Friend 5 %s %s' % b); l = S.wait(r'TT walked Friend', 10, m); j = json.loads(l[l.index('{'):]) if l else {}; ok('a player in the factory walks ' + text, j.get('there') and not j.get('refused'), j)
    q = cells([(-1251, y, z) for y in (44, 45) for z in range(4927, 4930)] + [(x, y, z) for x in (-1250, -1249) for y in (44, 45, 46) for z in (4927, 4928, 4929)]); print('      at the elevator:', {k: v.split('[')[0] for k, v in q.items() if v not in AIR})
    for a, b in (((-1247, 44, 4921), (-1247, 44, 4928)), ((-1249, 44, 4922), (-1249, 44, 4928)), ((-1245, 44, 4925), (-1249, 44, 4923))): p = js('path %d %d %d %d %d %d' % (*a, *b)); ok('a colonist finds the way %s -> %s' % (a, b), p.get('reaches') and len(p.get('nodes', [])) <= 14, str(p)[:300])
    t = quiet_line('factory:start', FEND, FBAD); ok('the factory looks at itself: all is there', any('[Factory] All is there. Nothing to do' in v or 'Everything else is there. Nothing to do' in v for v in t) and not any('missing' in v for v in t), t[-3:]); stand('  and the cabin stands as before', [5], 4); r = js('report'); ok('  nobody was in a block, fell or was hurt', r.get('alarms') == 0, r); away('Friend')
def p_break10():
    """every cabin: a player breaks the door, a block of the floor and the lamp in the ceiling; the line is typed once"""
    k = [n for n in ST if n not in SKIP]; gone = 0
    for n in k:
        cmd('tt place Tester %d 0 -4' % n, 1.2)
        for c in (ST[n]['door'][0], cell(n, 1, 0), cell(n, 0, 0)): c = list(c); c[1] = c[1] if c == list(ST[n]['door'][0]) else ST[n]['at'][1] + (4 if c == cell(n, 0, 0) else 0); r = tt('dig Tester %d %d %d' % tuple(c)); gone += 'true' in r
        cmd('kill @e[type=item,x=%d,y=%d,z=%d,distance=..12]' % tuple(ST[n]['at']))
    away(); calm(); q = {tuple(c[:3]): PAL[c[4]] for n in k for c in ST[n]['cells']}; h = cells(sorted(q)); bad = [c for c in q if not same(q[c], h[c])]; ok('in each of the %d cabins the door (nine parts), a block of the floor and the lamp are broken' % len(k), len(bad) == 11 * len(k) and gone == 3 * len(k), '%d places are empty, he broke %d times' % (len(bad), gone))
    m = S.size(); farm.type('function turbolift:check', r'\[Turbolift\] (Self-check|\d+ of)', r'\[Turbolift\] (PROBLEM|STOPPED)', 100); t = say_(m); ok('  check names all of them', sum('not complete' in v for v in t) == len(k), t); m = S.size(); farm.type(*START); t = say_(m); stand('  start typed once: every cabin is whole again', k, 4); ok('  and it says so, without a word of something in the way', any('Done. %d cabins' % len(k) in v for v in t) and not any('something' in v or 'not built' in v for v in t), t); rides('  rides go through all of them', ['%d-%d' % (a, b) for a, b in zip(k, k[1:] + k[:1])])
def p_tenthcut():
    """nine cabins stand; power cut and stop while the tenth is being built"""
    SKIP.clear(); HELD.update(held())
    for how, sec in (('crash', 4.6), ('stop', 4.2), ('crash', 5.0)):
        if state(5)['st']['5'].get('ok'):                                     # by hand back to nine (test only): the blocks of the factory, no record, switched off
            cmd('forceload add -1252 4922', 2); [cmd('setblock %d %d %d %s' % (*c[:3], PAL[c[3]]), .01) for c in sorted(ST[5]['cells'], key=lambda c: (PAL[c[4]] != 'minecraft:spruce_wall_sign[facing=east,waterlogged=false]', 'sliding' not in PAL[c[4]], c[1]))]; cmd('forceload remove -1252 4922', .3); cmd('data remove storage turbolift:base st.s5'); cmd('data remove storage turbolift:undo s5'); cmd('scoreboard players set #ok5 turbolift 0'); cmd('kill @e[type=item,x=-1252,y=44,z=4922,distance=..12]'); stand('nine again', [5], 3); S.ask('save-all flush', 'Saved the game', 200)
        farm.step('%s %s function turbolift:start => \\[Turbolift\\] (Now type|No cabin|All is there)' % (how, sec)); stand('nine stand, %s %s s after the start was typed: at the end all ten stand' % (how, sec), list(ST), 4); s = state(); ok('  and are switched on', all(s['st'][str(n)].get('ok') == 1 for n in ST), json.dumps(s)[:500]); forced()
def rock5(text): s = snap(); h = cells(BOX5); bad = [(c, h[c], s[c]) for c in BOX5 if not same(s[c], h[c])]; ok(text, not bad, '%d of %d blocks round the place differ; %s' % (len(bad), len(BOX5), bad[:5]))
def p_forder():
    """the factory goes and comes, the cabin stands: with GROUND's own pack"""
    friend(); cmd('tt rec Tester Friend'); tt('zero'); away(); calm(); cmd('tt place Friend 5 0.6 0.6', 2); q = {tuple(c[:3]): PAL[c[4]] for c in ST[5]['cells']}; t = fundo(); [print('     ', v[:200]) for v in t[-7:]]; h = cells(sorted(q)); bad = [(c, h[c]) for c in q if not same(q[c], h[c])]; f = where('Friend')
    ok('factory:undo while the cabin stands and somebody is in it: the factory goes, every block of the cabin stays, he stands there unhurt', any('Done. The factory is gone' in v for v in t) and not bad and f['station'] and f['station']['n'] == 5 and f['hp'] == 20 and not f['wall'], '%s; %s' % (bad[:3], f)); time.sleep(1.5); s = state(5); t = js('texts 5'); ok('  the door is open, his panel works, the name of the factory is on no other panel', 'O' in s['st']['5']['door'], '%s; %s' % (json.dumps(s), t))
    cmd('tt place Tester 1 0 0.3', 1.6); t = js('texts 1'); ok('  no panel shows the Factory any more', 'Factory' not in t and 'Hilltop' in t, t); away(); calm(); m = S.size(); choose('Friend', 5, 9); S.wait(r'TT jump Friend', 14, m); time.sleep(5); j = jumps(m, 'Friend'); ok('  he rides away from there: nobody is locked in', bool(j) and rode(j[-1]) and j[-1]['to'] == 9 and isopen(9), j[-1:])
    m = S.size(); farm.type('function turbolift:check', r'\[Turbolift\] (Self-check|\d+ of)', r'\[Turbolift\] (PROBLEM|STOPPED)', 100); ok('  check says what to do', any('Factory: that place is gone, but its cabin still stands there. /function turbolift:start takes it away' in v for v in say_(m)), say_(m))
    cmd('tt place Friend 5 0.6 0.6', 2.5); m = S.size(); farm.type(*START); t = say_(m); f = where('Friend'); [print('     ', v) for v in t]; ok('turbolift:start: it takes the cabin away; whoever is in it stands in front of the cabin in the Great Hall, unhurt', any('Factory: that place is gone, so I take its cabin away' in v for v in t) and any('Done. 9 cabins' in v for v in t) and f['station'] and f['station']['n'] == 1 and abs(f['station']['l'][2] + 3.6) < .3 and f['hp'] == 20 and not f['wall'], f); rock5('  its place is the old rock again, block for block'); stand('  the other nine stand', [n for n in ST if n != 5], 4); forced()
    away('Friend'); m = S.size(); farm.type(*START); ok('  typed again: no cabin yet, nothing to do', any('Factory: no cabin yet' in v for v in say_(m)) and any('All is there. Nothing to do. 9 cabins' in v for v in say_(m)), say_(m))
    t = quiet_line('factory:start', FEND, FBAD, 900); ok('the factory is built again', any('Done. The factory stands' in v for v in t), t[-4:]); m = S.size(); farm.type(*START); stand('  and its cabin with it: all ten stand', list(ST), 4); rides('  rides go there again', ['1-5', '5-6', '6-5', '5-1']); r = js('report'); ok('  nobody was in a block, fell or was hurt', r.get('alarms') == 0, r)
    undo(); stand('turbolift undo first: the wall of the factory is closed again, everything else as before', list(ST), 3); back('  the other nine places exactly as this world was', places([n for n in ST if n != 5])); t = fundo(); ok('  then the factory undo: gone, nothing named', any('the old rock is back, block for block' in v for v in t) and not any('yours' in v for v in t), t[-4:]); rock5('  there is the old rock, block for block')
def p_fnone():
    """no factory, half a factory: nine cabins, and the tenth when it is finished"""
    away(); calm(); k = [n for n in ST if n != 5]
    def nine(text): m = S.size(); farm.type(*START); t = say_(m); ok(text, any('Factory: no cabin yet, because that place is not finished' in v for v in t) and any('9 cabins stand and work' in v for v in t), t); stand('  nine stand', k, 4); s = state(5); ok('  the tenth is not switched on', not s['st']['5'].get('ok') and set(s['st']['5']['door']) == {'-'}, json.dumps(s))
    nine('the factory is not there: nine cabins, and it says why'); rock5('  its place is untouched'); rides('  rides work', ['1-9', '9-4'])
    S.ask('save-all flush', 'Saved the game', 200); m = S.size(); S.cmd('lab as Tester function factory:start'); S.wait(r'\[Factory\] The place is free', 60, m); time.sleep(12); nine('while the factory is being built: the same'); farm.again('crash'); nine('after a power cut in the middle of the building of the factory: the same'); t = quiet_line('factory:start', FEND, FBAD, 900); ok('the factory is finished', any('Done. The factory' in v or 'All is there' in v for v in t), t[-4:]); m = S.size(); farm.type(*START); stand('typed again: all ten stand', list(ST), 4); rides('  rides go to the Factory', ['4-5', '5-10', '10-5', '5-3'])
def p_installcut():
    """power cut and stop in the middle of the start, at different moments; typed again it goes on"""
    for how, sec in (('crash', 1.5), ('crash', 2.6), ('stop', 2.2)): farm.step('%s %s function turbolift:start => \\[Turbolift\\] (Now type|No cabin|All is there)' % (how, sec)); stand('%s %s s after the start was typed: at the end all cabins stand' % (how, sec), [n for n in ST if n not in SKIP], 4); forced(); undo(); stand('  and undo brings everything back', [n for n in ST if n not in SKIP], 3); ring('  also the ground', [n for n in ST if n not in SKIP])
def p_undocut():
    for sec in (1.6, 2.4):
        farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200); S.ask('save-all flush', 'Saved the game', 200); S.ask('lab as Tester function turbolift:undo', r'\[Turbolift\] This takes', 20); time.sleep(1); S.cmd('lab as Tester function turbolift:undo'); time.sleep(sec); farm.again('crash'); s = state(); print('      after the cut:', json.dumps(s)[:600]); n = [q for q in ST if q not in SKIP]
        cmd('tt place Tester 1 0 -5', 3); cmd('tt place Tester 6 0 -5', 3); away(); undo(); stand('power cut %s s after undo was typed; typed again: everything is as before' % sec, n, 3); ring('  also the ground', n)
def p_things():
    """something stands in a place: that cabin is not built, the others are"""
    a = cell(9, 1, 1); b = inside(7, 0, 0); cmd('setblock %d %d %d minecraft:oak_planks' % tuple(a), .3); cmd('summon minecraft:boat %.2f %.2f %.2f {Tags:["tt_boat"]}' % tuple(b), .5); m = S.size(); farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200); t = say_(m); stand('6 cabins stand', [n for n in ST if n not in SKIP | {7, 9}], 4)
    q = {tuple(c[:3]): PAL[c[3]] for n in (7, 9) for c in ST[n]['cells']}; h = cells(sorted(q)); diff = [c for c in q if not same(q[c], h[c])]; ok('the two places with something in them are not touched, and he is told', len(diff) == 1 and any('South gate: something' in v for v in t) and any('Hangars: this is in the place' in v for v in t), '%s | %s' % (diff, t)); cmd('setblock %d %d %d minecraft:air' % tuple(a), .3); cmd('kill @e[tag=tt_boat]', .3); farm.type('function turbolift:start', r'\[Turbolift\] (Now type|No cabin|All is there)', r'\[Turbolift\] (PROBLEM|STOPPED)', 200); stand('typed again after both are gone: all 8 stand', [n for n in ST if n not in SKIP], 4)
def p_look(): print('     ', json.dumps(state()), flush=True)
def p_rec(): cmd('tt rec Tester Friend')
for a in args:
    k, _, v = a.partition(':'); print('===', a, flush=True); t0 = time.time()
    try: (globals()['p_' + k])(*(v.split(':') if v else []))
    except Exception as e:
        import traceback; traceback.print_exc(); ok('driver part ' + a, False, repr(e))
    print('=== %s took %.0f s' % (a, time.time() - t0), flush=True)
