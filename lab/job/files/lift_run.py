"""lift_run.py <part> [<part> ...]: driver of the lab farm for the lift (test only; `farm` = the farm's program).
parts: build  rides:<list with commas>  restart  crash  mobs  path  motor  pit  twice  cost  look"""
import json, os, re, time
HERE = os.path.dirname(os.path.abspath(__file__)); S = farm.srv; ok = farm.check
LISTS = [q[5:] for q in args if q.startswith('list:')]; args = [q for q in args if not q.startswith('list:')]
def load(name):
    """the lift this driver works with from now on"""
    global L, P, ST, F, X, Z, D, N, FN
    L = json.load(open(HERE + '/' + name)); P = L['pulley']; ST = L['stops']; F = [s['stand_y'] - 1 for s in ST]; X, Z = P[0], P[2]; D = 1 if L.get('look', 'east') == 'east' else -1; N = len(ST); FN = L.get('test_pack', 'lift')
load(LISTS[0] if LISTS else 'lift.json'); at = lambda e: X + .5 + D * e; cell = lambda e: X + D * e          # e = blocks from the middle of the shaft towards the doors
cmd = lambda c, w=.4: (S.cmd(c), time.sleep(w))
def ask(c, r, t=20): return (S.ask(c, r, t) or 'NO ANSWER').strip()
def lt(what, r=r'LT (?!FAILED)\w+|LT FAILED', t=20): return ask('lt ' + what, r, t).split('LT ', 1)[-1]
def status():
    s = lt('status', r'LT status|LT FAILED'); i = s.find('{'); return json.loads(s[i:]) if i >= 0 else {'text': s}
def setup(): print('     ', lt('setup %d %d %d %d %s' % (*P, D, ' '.join(map(str, F)))), flush=True)
def lines(m, r): return [l for l in S.text(m).split('\n') if re.search(r, l)]
def cells(b):
    q, o = farm.r + '/q.txt', farm.r + '/a.txt'
    with open(q, 'w') as f: f.write(''.join('%d %d %d\n' % (x, y, z) for y in range(b[1], b[4] + 1) for z in range(b[2], b[5] + 1) for x in range(b[0], b[3] + 1)))
    ask('dress cells %s %s' % (q, o), r'DRESS cells|failed', 200); out = {}
    for t in open(o): a = t.rstrip('\n').split('\t'); out[tuple(map(int, a[0].split()))] = (a[1], a[2], int(a[3]), int(a[4]))
    return out
def p_build():
    cmd('gamerule commandBlockOutput false'); f = farm.type('function %s:start' % FN, r'\[Lift\] (Done|PROBLEM)', r'\[Lift\] PROBLEM', 200); setup(); s = status(); ok('assembled without a hand', s.get('running') and s.get('cabin') and len(s['stops']) == N, json.dumps(s))
    ok('  the script said', None, ' | '.join(l[-120:] for l in S.text().split('\n') if '[Lift] the lift' in l or 'does not start' in l)); right('built')
def right(text):
    b = cells(tuple(L['box'][0]) + tuple(L['box'][1])); pal = L['palette']; loose = set(L['compare_only_the_block_not_the_state']); bad = []
    for x, y, z, i in L['cells']:
        w, h = pal[i]['state'], b[x, y, z][0]
        if w.split('[')[0] != h.split('[')[0] or (h != w and '[' in w and w.split('[')[0] not in loose and not re.search('sign|water|ladder|trapdoor|door', w)): bad.append(((x, y, z), h, w))
    ok(text + ': every block of the list stands', not bad, '%d of %d differ; %s' % (len(bad), len(L['cells']), bad[:5])); mine = {tuple(q[:3]) for q in L['cells'] if pal[q[3]]['state'] != 'minecraft:air'}; hold = [k for k in b if X - 1 <= k[0] <= X + 1 and Z - 1 <= k[2] <= Z + 1 and F[0] <= k[1] < P[1] and b[k][0] != 'minecraft:air' and k not in mine]; ok('  the shaft is free, the cabin hangs on the rope', not hold, hold[:5])
def rides(text, plan, t=900):
    m = S.size(); setup(); S.cmd('lt rides ' + ' '.join(plan)); l = S.wait(r'LT all rides done|LT FAILED', farm.left(t), m); time.sleep(1); R = [json.loads(q[q.index('{'):]) for q in lines(m, r'LT ride \d+ \{')]; rep = lt('report', r'LT report')
    calls = sorted(r['call_ticks'] for r in R if 'call_ticks' in r); by = {}
    for r in R:
        if 'ride_ticks' in r: by.setdefault(tuple(sorted((r['from'], r['to']))), []).append(r['ride_ticks'])
    bad = [r for r in R if not r.get('ok')]; moved = len(lines(m, r'moved wrongly|moved too quickly|KICK of|Flying is not'))
    ok(text, bool(l) and 'done' in l and len(R) == len(plan) and not bad and not moved, '%d rides, %d bad, server complained %d times; %s; ticks of a ride %s; the way from the button until the door is open: %s; body above the floor %s..%s; first bad: %s' % (
        len(R), len(bad), moved, rep, {'%s-%s' % (ST[int(a)]['short'], ST[int(b)]['short']): '%d to %d (%d)' % (min(v), max(v), len(v)) for (a, b), v in by.items()}, (calls[0], calls[-1], len(calls)) if calls else None,
        min([r['above_floor'][0] for r in R if 'above_floor' in r] or [0]), max([r['above_floor'][1] for r in R if 'above_floor' in r] or [0]), json.dumps(bad[:2])))
def p_rides(plan): rides('rides ' + plan, plan.split(','))
def there(i, t=20):
    """the cabin goes to stop i and stands"""
    cmd('tp Tester %.1f %d %.1f' % (at(4), ST[i]['stand_y'], Z + .5), 1); s = status(); cmd('lt go %d' % i); t0 = time.time()      # the game takes the panel's word only from somebody within 50 blocks
    while time.time() - t0 < t:
        s = status()
        if s.get('cabin') and abs(s['cabin'][1] - F[i] - 4) < .01 and s['stops'][i]['door']: return s
        time.sleep(.5)
    return s
def after(how):
    setup(); time.sleep(6); s = status(); return s
def cut(how, i, moving=None):
    s = there(i); a = s.get('cabin')
    if moving is not None: cmd('lt go %d' % moving, 1.6); a = status().get('cabin')
    if how == 'crash': S.ask('save-all flush', 'Saved the game', 200); time.sleep(2)
    farm.again(how); s = after(how); want = F[i if moving is None else moving] + 4; c = s.get('cabin')
    ok('%s with the cabin at %s%s: it hangs there again' % (how, ST[i]['name'], '' if moving is None else ' on its way to ' + ST[moving]['name']), bool(c) and abs(c[1] - want) < .01, 'before %s, after %s' % (a, json.dumps(s))); print('     ', ' | '.join(l[-110:] for l in S.text().split('\n') if '[Lift]' in l), flush=True)
def p_restart():
    for i in range(N): cut('stop', i)
    cut('stop', 0, N - 1); rides('rides after the restarts', ['0-2', '2-1', '1-0', '0-1', '1-2', '2-0'] if N == 3 else ['0-1', '0-1', '1-0', '1-0'])
def p_crash():
    cut('crash', N - 2); cut('crash', N - 1, 0); rides('rides after the power cuts', ['0-2', '2-0', '1-2'] if N == 3 else ['0-1', '0-1', '1-0'])
def health(tag): l = ask('execute as @e[tag=%s] run data get entity @s Health' % tag, r'entity data|No entity', 5); return l[-60:]
def p_mobs():
    """living things and an item in the cabin, half in the door and in the door while the cabin leaves: up and down, from each floor"""
    lt('watch on')
    for n, (a, b) in enumerate([(2, 0), (0, 2), (1, 0), (1, 2), (2, 1), (0, 1)] if N == 3 else [(1, 0), (0, 1)]):
        there(a); y = F[a] + 1
        for k, (x, z) in enumerate([(at(0), Z + .5), (at(1.5), Z + .5), (at(2), Z + .5), (at(-.9), Z - .4)]):
            cmd('summon minecraft:%s %.2f %d %.2f {Tags:["lt_m%d_%d"],PersistenceRequired:1b,Silent:1b,Rotation:[%d.0f,0.0f]}' % (['pig', 'villager', 'villager', 'sheep'][k], x, y, z, n, k, 90 * D), .1)
        cmd('summon minecraft:item %.2f %d %.2f {Tags:["lt_i%d"],Item:{id:"minecraft:cobblestone",count:1}}' % (at(0), y, Z - .5, n), .1); cmd('summon minecraft:item %.2f %d %.2f {Tags:["lt_j%d"],Item:{id:"minecraft:cobblestone",count:1}}' % (at(1.7), y, Z + .4, n), 1.2)
        s = there(b); time.sleep(2); m = S.size(); cmd('lt watched', 1.5); W = [q.split('watched ', 1)[1] for q in lines(m, r'LT watched \w') if 'watched end' not in q]; cmd('lt watch on'); res = []
        for q in W:
            name, j = q[:q.index('{')].strip(), json.loads(q[q.index('{'):])
            if re.search(r'lt_[mij]%d\b|lt_m%d_' % (n, n), j.get('tag', '')): res.append((re.search(r'lt_\w+', j['tag'])[0], j['hp0'], j['hp'], j['at'], j['min']))
        hurt = [r for r in res if r[1] is not None and r[2] != r[1]]; ok('leaving %s for %s with creatures in the cabin, on the edge and in the door' % (ST[a]['name'], ST[b]['name']), not hurt and bool(res), 'hurt: %s; places: %s; cabin %s' % (hurt, [(r[0], r[3]) for r in res], s.get('cabin')))
        cmd('tp @e[tag=lt_m%d_0] 0 -100 0' % n, .1); [cmd('kill @e[tag=lt_%s%d%s]' % (q, n, r), .1) for q, r in (('m', '_0'), ('m', '_1'), ('m', '_2'), ('m', '_3'), ('i', ''), ('j', ''))]; time.sleep(1)
    lt('watch off')
def p_path():
    """a colonist's own path search: into the doors, into the shaft, onto the hatch; round the tower and into the stair tower he must still walk. Proof that the sill does it: the same search with a plain sill."""
    way = lambda a, b: lt('path %d %d %d %d %d %d' % (*a, *b), r'LT path|LT FAILED', 30); none = lambda t: 'ladder 0' in t and 'nodes 0,' not in t and 'FAILED' not in t
    for i in range(N - 1, -1, -1):
        a = (cell(5), F[i] + 1, Z)
        for text, b in (('into the lift door', (cell(2), F[i] + 1, Z)), ('into the shaft', (X, F[i] + 1, Z))): t = way(a, b); ok('colonists: no way %s, %s' % (text, ST[i]['name']), none(t), t)
    a = (cell(5), F[-1] + 1, Z); t = way(a, (cell(2), F[-1] + 1, Z - 2)); ok('  nor onto the hatch of the ladder', none(t), t)
    for text, a, b in L.get('test_ways', [['  round the tower they walk on', [X + 7, F[-1] + 1, Z + 1], [X - 5, F[-1] + 1, Z]], ['  into the stair tower', [X - 5, F[-1] + 1, Z - 5], [X + 6, F[-1] + 1, Z + 4]]]):
        t = way(a, b); ok(text, 'reaches true' in t and 'ladder 0' in t, t)
def p_motor():
    """no drive while it rides: it must stand, nobody is hurt, and go on when the drive is back"""
    there(N - 1); cmd('summon minecraft:villager %.2f %d %.2f {Tags:["lt_motor"],NoAI:0b,PersistenceRequired:1b,Silent:1b}' % (at(0), F[-1] + 1, Z + .5), 1); cmd('lt go 0', 1.6); m = L['motor']; cell = [q for q in L['cells'] if tuple(q[:3]) == tuple(m)][0]; pal = L['palette'][cell[3]]
    cmd('setblock %d %d %d minecraft:air' % tuple(m), 2); a = status().get('cabin'); time.sleep(6); b = status().get('cabin'); hp = health('lt_motor'); cmd('setblock %d %d %d %s%s' % (*m, pal['state'], pal.get('nbt') or ''), 1); t = time.time(); c = None
    while time.time() - t < 20 and not (c and abs(c[1] - F[0] - 4) < .01): c = status().get('cabin'); time.sleep(.4)
    ok('the motor taken away in mid-ride: the cabin stands where it is, goes on when the motor is back', bool(a) and a == b and F[0] + 5 < a[1] < F[-1] + 3 and bool(c) and abs(c[1] - F[0] - 4) < .01, 'stood at %s, 6 s later %s, at last %s after %.0f s; the passenger %s then %s' % (a, b, c, time.time() - t, hp, health('lt_motor'))); cmd('kill @e[tag=lt_motor]')
def p_pit():
    """somebody stands in the water of the pit while the cabin comes down on him"""
    there(N - 1); cmd('summon minecraft:villager %.2f %d %.2f {Tags:["lt_pit"],PersistenceRequired:1b,Silent:1b}' % (X + .5, F[0] - 1, Z + .5), 1.5); a = health('lt_pit'); p0 = ask('data get entity @e[tag=lt_pit,limit=1] Pos', 'entity data|No entity', 5)[-60:]; s = there(0); time.sleep(20); b = health('lt_pit'); p1 = ask('data get entity @e[tag=lt_pit,limit=1] Pos', 'entity data|No entity', 5)[-60:]; there(N - 1); time.sleep(2)
    ok('somebody in the pit under the cabin is not hurt', '20.0f' in b, 'before %s %s; 20 s under the cabin %s %s; after %s; cabin %s' % (a, p0, b, p1, health('lt_pit'), s.get('cabin'))); cmd('kill @e[tag=lt_pit]')
def p_twice():
    s0 = status(); m = S.size(); S.cmd('function %s:start' % FN); l = S.wait(r'\[Lift\] (Done|PROBLEM|All)', farm.left(120), m); time.sleep(3); s = status(); n = [q for q in ask('execute if entity @e[type=create:stationary_contraption,x=%d,y=%d,z=%d,dx=4,dy=60,dz=4]' % (X - 2, F[0], Z - 2), 'Test (passed|failed)', 5).split('\n') if 'Test' in q]
    ok('typed a second time: one cabin, the lift runs', bool(l) and 'PROBLEM' not in l and s.get('running') and bool(s.get('cabin')) and bool(n) and n[-1].rstrip().endswith(('passed, count: 1', 'count: 1')), '%s | %s | %s' % ((l or 'no answer')[-90:], n[-1:] , json.dumps(s)[:200]))
def p_cost():
    """standing and riding against no lift at all, in turns, so that a server that is still warming up does not count for one of them"""
    def mean(sec): farm.ticks(); time.sleep(sec); return farm.ticks().get('mean_ms')
    def again(): m = S.size(); cmd('function %s:again' % FN, 1); l = S.wait(r'\[Lift\] (Done|PROBLEM)', 80, m); return bool(l) and 'Done' in l
    time.sleep(60); T = {'no lift': [], 'standing': [], 'riding': []}; good = True
    for n in range(3):
        cmd('function %s:off' % FN, 5); s = status(); good &= not s.get('running') and not s.get('cabin'); T['no lift'].append(mean(30)); good &= again(); time.sleep(3); T['standing'].append(mean(30))
        m = S.size(); S.cmd('lt rides ' + ' '.join(['0-%d' % (N - 1), '%d-0' % (N - 1)] * 3)); time.sleep(6); T['riding'].append(mean(30)); S.wait('LT all rides done', 200, m)
    ok('cost', None, 'mean ms a tick, three rounds: ' + '; '.join('%s %s' % (k, v) for k, v in T.items())); ok('off leaves nothing, again sets a new cabin (3 times)', good, json.dumps(status())[:300])
MID = (-1259.5, 104, 4900.5)                                                                           # between lifts 2 and 3, near enough to all of them
def goto(): cmd('tp Tester %.1f %d %.1f' % MID, 4)
def p_factory():
    """the REAL factory pack (its file must be in the test)"""
    goto(); farm.type('function factory:start', r'\[Factory\] (Done\. The factory|All is there|PROBLEM|STOPPED|Not started)', r'\[Factory\] (PROBLEM|STOPPED|Not started)', 900); time.sleep(30)
def p_facagain():
    """the factory's own repair of the main lift: takes away every marker with the tag usmb_lift"""
    goto(); m = S.size(); cmd('function factory:lift/again', 1); l = S.wait(r'\[Lift\] the lift at -1253 75 4928 (runs, 3 stops|does not)', 90, m); ok('factory:lift/again sets a new cabin for the main lift', bool(l) and '3 stops' in l, l)
def p_facundo():
    goto(); m = S.size(); cmd('function factory:undo', 1); S.wait(r'Are you sure', 20, m); farm.type('function factory:undo', r'\[Factory\] (Done\. The factory is gone|Done, but|PROBLEM|STOPPED)', r'\[Factory\] (Done, but|PROBLEM|STOPPED)', 900); time.sleep(5)
def p_alive(text):
    """both further lifts: pulley runs, one cabin, its marker is there, all blocks stand"""
    goto()
    for n in LISTS:
        load(n); setup(); s = status(); box = L['check']['wait_for'].split('tag=usmb_lift_ok,')[1].rstrip(']'); one = lambda q: ask('execute if entity @e[%s,%s]' % (q, box), 'Test (passed|failed)', 5).rstrip().endswith('count: 1')
        ok('%s: %s to %s runs, one cabin, its marker is there' % (text.replace('_', ' '), ST[0]['name'], ST[-1]['name']), s.get('running') and bool(s.get('cabin')) and one('type=minecraft:marker,tag=usmb_lift_more') and one('type=create:stationary_contraption'), json.dumps(s)[:260])
def p_again(how):
    """the whole server: a clean stop or a power cut, then start again"""
    goto()
    if how == 'crash': S.ask('save-all flush', 'Saved the game', 200); time.sleep(2)
    farm.again(how); time.sleep(10); print('     ', ' | '.join(l[-110:] for l in S.text().split('\n') if '[Lift]' in l), flush=True)
def p_main():
    """the main lift stands and runs (after the others were taken away)"""
    s = ask('data get block -1253 75 4928 Running', 'block data|not a block|no block', 5); n = ask('execute if entity @e[type=create:stationary_contraption,x=-1255,y=40,z=4926,dx=4,dy=38,dz=4]', 'Test (passed|failed)', 5); ok('the main lift stands and runs', '1b' in s and n.rstrip().endswith('count: 1'), s[-60:] + ' | ' + n[-40:])
def p_off(): cmd('function %s:off' % FN, 3); s = status(); ok('%s: taken away' % FN, not s.get('running') and not s.get('cabin'), json.dumps(s)[:200])
def p_newscript():
    """what upload 2 does: the newer kit script takes the place of the one that built the main lift; it counts from the next start"""
    import shutil
    src = HERE + '/oil_new.txt'; dst = next((os.path.join(d, 'oil_start.js') for d, _, f in os.walk(farm.r + '/kubejs') if 'oil_start.js' in f), farm.r + '/kubejs/server_scripts/oil_start.js'); print('     ', os.path.exists(src), dst, flush=True); old = open(dst).read() if os.path.exists(dst) else ''; shutil.copy(src, dst); ok('the new script takes the place of the old one', bool(old) and 'usmb_lift_more' not in old and 'usmb_lift_more' in open(dst).read(), dst[-50:])
def p_use(name): load(name); setup(); goto()                                                      # the next parts are for another lift
def p_look(): print('     ', json.dumps(status()), flush=True)
for a in args:
    k, _, v = a.partition(':'); print('===', a, flush=True)
    try: (globals()['p_' + k])(*([v] if v else []))
    except Exception as e:
        import traceback; traceback.print_exc(); ok('driver part ' + a, False, repr(e))
