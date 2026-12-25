"""sitetest.py <part> [<part> ...]: driver of the lab farm for oil_pack.zip (test only). It looks at every cell of the site and of the pipes' way in the running game (lab mod: dress cells) and compares.
parts: put build again twice undo stop:<s> crash:<s> undostop:<s> undocrash:<s> people vehicle things far nofile"""
import collections, glob, json, os, re, shutil, time

HERE = os.path.dirname(os.path.abspath(__file__)); S = farm.srv; ok = farm.check
C = json.load(open(HERE + '/site_cells.json')); NEW = {tuple(q[:3]): q[3] for q in C['new']}; OURS = {tuple(q) for q in C['touched']}
BOXES = [(-1133, 64, 4707, -1093, 89, 4746), (-1123, 64, 4747, -1085, 70, 4901)]
SOFT = ('minecraft:grass_block', 'minecraft:dirt', 'minecraft:short_grass'); FILE = '/decorations/oil/oil_station.blueprint'
START, UNDO = 'function oil:start', 'function oil:undo'
STATE = globals().setdefault('STATE', {})


def cells(boxes=BOXES):
    q, o = farm.r + '/q.txt', farm.r + '/a.txt'
    with open(q, 'w') as f:
        for b in boxes: f.write(''.join('%d %d %d\n' % (x, y, z) for y in range(b[1], b[4] + 1) for z in range(b[2], b[5] + 1) for x in range(b[0], b[3] + 1)))
    l = S.ask('dress cells %s %s' % (q, o), r'DRESS cells|failed', 200); assert l and 'failed' not in l, l
    out = {}
    for t in open(o): a = t.rstrip('\n').split('\t', 2); out[tuple(map(int, a[0].split()))] = a[1]
    os.remove(q); os.remove(o); return out


def differ(a, b): return {p: (a[p], b[p]) for p in a if a[p] != b[p]}
def bid(s): return s.split('[')[0]
def show(d): return '%d; %s' % (len(d), [(p, u, v) for p, (u, v) in sorted(d.items())[:4]])
def calm():
    t = time.time(); quiet = 0
    while time.time() - t < 60 and quiet < 3:
        a = farm.tick_now() if hasattr(farm, 'tick_now') else None; time.sleep(2); quiet += 1


def typed(cmd, done, seconds=300):
    f = farm.type(cmd, done, r'\] PROBLEM|Unknown function|Unknown or incomplete|Incorrect argument', seconds); t = f['tick'].get('longest_ms')
    ok('  ticks of /%s' % cmd, None, 'longest %s ms, over 250 ms: %s; %s' % (t, f['tick'].get('over_250'), f['tick'].get('long_ticks') or f.get('long_ticks'))); return [b for a, b in f['chat'] if '[Oil]' in b]


def stands(text):
    b = cells(); bad = {p: (bid(b[p]), NEW[p]) for p in NEW if p in b and bid(b[p]) != NEW[p]}; ok(text + ': every place as planned', not bad, show(bad)); return b


def away(text):
    b = cells(); d = differ(STATE['before'], b); own = {p: v for p, v in d.items() if p in OURS}; other = {p: v for p, v in d.items() if p not in OURS}
    ok(text + ': the land is as before, cell for cell', not {p: v for p, v in own.items() if not (bid(v[0]) in SOFT and bid(v[1]) in SOFT)}, 'my cells ' + show(own)); ok('  cells beside mine that differ', None, show(other)); left(); return b


def left():
    a = S.ask('forceload query', r'orce.?load', 15) or ''; m = S.size(); S.cmd('scoreboard objectives list'); time.sleep(.6); b = S.text(m); c = (S.ask('data get storage oil:base', r'torage|ontents', 10) or '') + (S.ask('data get storage oil:undo', r'torage|ontents', 10) or '')
    ok('  nothing left behind', 'No force loaded' in a and not re.search(r'\boil(_fl)?\b', b) and c.count('contents: {}') == 2, '%s | %s | %s' % (a.strip()[-70:], re.findall(r'\[oil\w*\]', b) or 'no objective', c.strip()[-120:]))


def begin():
    if 'before' not in STATE: STATE['before'] = cells(); print('      cells looked at:', len(STATE['before']), flush=True)


def p_put():
    roots = [os.path.dirname(p) for p in glob.glob(os.path.join(farm.d, 'blueprints', '*', 'pack.json'))]; assert roots
    for r in roots: os.makedirs(r + '/decorations/oil', exist_ok=True); shutil.copy(HERE + '/oil_station.blueprint', r + FILE)
    ok('the station lies in the building pack', True, roots); begin()
def p_nofile():
    begin(); roots = [os.path.dirname(p) for p in glob.glob(os.path.join(farm.d, 'blueprints', '*', 'pack.json'))]; [os.remove(r + FILE) for r in roots if os.path.exists(r + FILE)]
    r = typed(START, 'STOPPED|Done'); ok('no station in the building pack: stops', any('STOPPED, nothing was changed' in q for q in r), ' | '.join(r)); d = differ(STATE['before'], cells()); ok('  0 cells changed', not {p: v for p, v in d.items() if p in OURS}, show(d)); left(); p_put()
def p_build(): r = typed(START, r'Now type /save-all|STOPPED'); ok('built', any('Done. The oil station stands' in q for q in r), ' | '.join(r)); stands('built'); forced()
def forced(): a = S.ask('forceload query', r'orce.?load', 15) or ''; ok('  only the six chunks of the station stay loaded', '6 force loaded' in a, a.strip()[-150:])
def p_again(): a = cells(); r = typed(START, 'All is there|places are not|PROBLEM'); d = differ(a, cells()); ok('typed again: nothing to do', any('All is there' in q for q in r), ' | '.join(r)); ok('  same blocks as before', not {p: v for p, v in d.items() if bid(v[0]) != bid(v[1]) and p in NEW}, show(d)); forced()
def p_twice():
    m = S.size(); S.cmd('lab as Tester ' + START); time.sleep(.4); S.cmd('lab as Tester ' + START); time.sleep(3); S.cmd('lab as Tester ' + START); l = S.wait(r'Now type /save-all|PROBLEM|STOPPED', 200, m); time.sleep(2); r = [b for a, b in farm.chat(m) if '[Oil]' in b]
    ok('typed three times in a row: built once', sum('Done. The oil' in q for q in r) == 1 and sum('Already running' in q for q in r) == 2, ' | '.join(q[:90] for q in r)); stands('typed three times'); forced()
def p_undo():
    r = typed(UNDO, 'Are you sure'); ok('undo asks first', any('Are you sure' in q for q in r), ' | '.join(r)); r = typed(UNDO, r'\[Oil\] Done|STOPPED|PROBLEM'); ok('undone', any('Done. The oil station and its pipes are gone' in q for q in r), ' | '.join(r)); away('undone')
def cut(how, line, sec, twice):
    S.ask('save-all flush', 'Saved the game', 200); time.sleep(4)
    if twice: S.cmd('lab as Tester ' + line); time.sleep(2)
    m = S.size(); S.cmd('lab as Tester ' + line); time.sleep(float(sec)); said = [b[:80] for a, b in farm.chat(m) if '[Oil]' in b]; farm.again(how); time.sleep(20); ok('%s %s s after /%s' % (how, sec, line), None, 'it had said: ' + ' | '.join(said))
def p_stop(s='6'): cut('stop', START, s, False); r = typed(START, r'Now type /save-all|All is there|PROBLEM|STOPPED'); ok('typed again after the stop', any('Done. The oil' in q or 'All is there' in q for q in r), ' | '.join(r)); stands('after a stop'); forced()
def p_crash(s='6'): cut('crash', START, s, False); r = typed(START, r'Now type /save-all|All is there|PROBLEM|STOPPED'); ok('typed again after the power cut', any('Done. The oil' in q or 'All is there' in q for q in r), ' | '.join(r)); stands('after a power cut'); forced()
def undoagain(how):
    r = typed(UNDO, r'Are you sure|\[Oil\] Done|nothing to take away|PROBLEM|STOPPED')
    if any('Are you sure' in q for q in r): r = typed(UNDO, r'\[Oil\] Done|PROBLEM|STOPPED')
    ok('undo typed again after the ' + how, any('are gone' in q or 'nothing to take away' in q for q in r), ' | '.join(r)); away('undo after the ' + how)
def p_undostop(s='6'): cut('stop', UNDO, s, True); undoagain('stop')
def p_undocrash(s='6'): cut('crash', UNDO, s, True); undoagain('power cut')
def p_people():
    farm.join('Friend', 'survival', ('-1112', '75', '4725')); time.sleep(3); m = S.size(); S.cmd('lab as Tester ' + START); l = S.wait('Please step off', 60, m); time.sleep(6); a = cells(); d = {p: v for p, v in differ(STATE['before'], a).items() if p in OURS}
    ok('somebody stands on the site: it waits, nothing changed', bool(l) and not d, (l or 'no line')[-150:] + ' ' + show(d)); S.cmd('tp Friend -1122 70 4775'); l = S.wait(r'Now type /save-all|PROBLEM|STOPPED', 200, m); ok('he steps off: it goes on', bool(l) and 'save-all' in l, (l or '')[-120:]); time.sleep(2); stands('with somebody beside'); forced()
def yes(command, seconds=8): w = 'YES%d' % (time.time() * 1000); m = S.size(); S.cmd('%s run say %s' % (command, w), 'say END' + w); S.wait('END' + w, seconds, m); return bool(re.search(r'(?<!END)' + w, S.text(m)))
def p_vehicle():
    """a vehicle of planks: on the meadow, then half over the edge with its middle outside, then away"""
    S.cmd('fill -1090 76 4720 -1070 76 4722 minecraft:oak_planks', 'fill -1090 77 4720 -1088 77 4722 minecraft:oak_planks'); time.sleep(1); S.cmd('sable assemble area -1090 76 4720 -1070 77 4722'); time.sleep(6); far = '@e[x=-1095..-1060,y=60..95,z=4710..4735]'
    ok('test vehicle is there', yes('execute centered_in_sub_level ' + far), '')
    for name, at in (('on the site', '-1112.5 76 4725.5'), ('half over the east edge, its middle outside', '-1088.5 76 4725.5'), ('on the way through the fence', '-1119.5 72 4745.5')):
        S.cmd('sable teleport @e[x=-1130..-1055,y=55..95,z=4700..4760,limit=1] ' + at); time.sleep(2); r = typed(START, r'STOPPED|Now type /save-all|PROBLEM'); d = {p: v for p, v in differ(STATE['before'], cells()).items() if p in OURS}; ok('vehicle %s: stops, 0 cells changed' % name, any('a vehicle stands' in q for q in r) and not d, ' | '.join(q[:110] for q in r) + ' ' + show(d))
    S.cmd('sable remove @e[x=-1130..-1055,y=55..95,z=4700..4760,limit=1]'); time.sleep(3); ok('test vehicle removed', not yes('execute centered_in_sub_level @e[x=-1130..-1055,y=55..95,z=4700..4760]'), '')
def p_things():
    for p, b in (((-1110, 73, 4725), 'minecraft:chest'), ((-1119, 67, 4800), 'minecraft:stone_bricks')):
        was = STATE['before'][p]; S.cmd('setblock %d %d %d %s' % (*p, b)); time.sleep(1); r = typed(START, r'STOPPED|Now type /save-all|PROBLEM'); d = {q: v for q, v in differ(STATE['before'], cells()).items() if q in OURS and q != p}; ok('a %s of the owner at %s: stops, 0 cells changed' % (b, p), any('STOPPED, nothing was changed' in q for q in r) and not d, ' | '.join(r) + show(d)); S.cmd('setblock %d %d %d %s' % (*p, was)); time.sleep(.5)
def p_far(): S.cmd('tp Tester 3000 200 3000'); time.sleep(45); p_build(); S.cmd('tp Tester -1122 70 4765'); time.sleep(5)


def p_wait(s): time.sleep(float(s))
def p_restart(): farm.again('stop'); time.sleep(20)
def number(cmd): l = S.ask(cmd, r'has the following|Found no|No entity|ot a block entity|doesn.t|Unknown|has no|not loaded', 10) or ''; return re.split(r'(?:entity|block) data: ', l.strip(), maxsplit=1)[-1] if 'following' in l else 'none'
def tank(x, y, z): q = number('data get block %d %d %d TankContent' % (x, y, z)); a = re.search(r'amount: (\d+)', q); i = re.search(r'id: "[a-z_]+:(\w+)"', q); return '%s %s' % (a[1], i[1]) if a and i else 'empty' if q != 'none' else 'no tank'
def p_levels(text='now'):
    r = {'tower %d' % (i + 1): tank(x, 70, z) for i, (x, z) in enumerate([(-1096, 4889), (-1088, 4889), (-1096, 4899), (-1088, 4899)])}; r['pump runs'] = number('data get block -1106 75 4724 Running'); r['dock'] = tank(-1066, 70, 4889)
    for p in sorted({tuple(q[:3]) for q in C['tanks']}): r['station %d %d %d' % p] = tank(*p)
    ok('levels ' + text, None, {k: v for k, v in r.items() if v not in ('no tank',)}); return r
def p_pump(): r = number('data get block -1106 75 4724 Running'); ok('the pumpjack moves', r.startswith('1'), r)
def p_flow(s='60'):
    a = p_levels('before'); time.sleep(float(s)); b = p_levels('%s s later' % s); n = lambda q: int(q.split()[0]) if q[0].isdigit() else 0
    ok('fuel arrives in the towers', sum(n(b['tower %d' % i]) for i in (1, 3)) + n(b['dock']) > 0 and sum(n(b['tower %d' % i]) for i in (2, 4)) > 0, ' | '.join('%d: %s > %s' % (i, a['tower %d' % i], b['tower %d' % i]) for i in (1, 2, 3, 4)))
    ok('diesel only in 1 and 3, gasoline only in 2 and 4', all('gasoline' not in b['tower %d' % i] for i in (1, 3)) and all('diesel' not in b['tower %d' % i] for i in (2, 4)), '')
def p_fuel(): S.cmd('tp Tester -1091 70 4895'); time.sleep(4); r = farm.type('function fuel:start'); ok('fuel:start', True, ' | '.join(b for a, b in r['chat'])[:300])
def p_dock(): S.cmd('tp Tester -1091 70 4895'); time.sleep(4); r = farm.type('function fuel:dock', r'The diesel towers 1 and 3 feed|\] Done'); ok('fuel:dock', True, ' | '.join(b for a, b in r['chat'])[:300])
def p_rebase(): STATE['before'] = {**STATE['before'], **{p: v for p, v in cells().items() if p not in OURS}}; print('      the cells beside mine are taken anew', flush=True)
def p_damage():
    S.cmd('fill -1112 70 4719 -1105 74 4724 minecraft:air'); time.sleep(3); r = typed(START, r'PROBLEM|All is there|STOPPED|Now type'); ok('a hole in the finished station: it says so and changes nothing', any('PROBLEM' in q and 'oil:again' in q for q in r), ' | '.join(r))
    r = typed('function oil:again', r'Now type /save-all|PROBLEM|STOPPED'); ok('oil:again puts it down once more', any('Done. The oil' in q for q in r), ' | '.join(r)); stands('once more'); forced()
def p_wet():
    b = cells(); w = {p: v for p, v in b.items() if any(k in v for k in ('crude_oil', 'diesel[', 'gasoline[', 'minecraft:water['))and p[1] >= 69}; ok('no fuel lies about', not w, str(list(w.items())[:5]))


for part in args:
    n, _, v = part.partition(':'); t = time.time(); print('=== part', part, flush=True); globals()['p_' + n](*([v] if v else [])); print('=== part %s: %.0f s' % (part, time.time() - t), flush=True)
