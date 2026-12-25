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
EARTH = ('minecraft:grass_block', 'minecraft:dirt')
def same(a, b): return bid(a) == bid(b) or bid(a) in EARTH and bid(b) in EARTH
def show(d): return '%d; %s' % (len(d), [(p, u, v) for p, (u, v) in sorted(d.items())[:4]])
def calm():
    t = time.time(); quiet = 0
    while time.time() - t < 60 and quiet < 3:
        a = farm.tick_now() if hasattr(farm, 'tick_now') else None; time.sleep(2); quiet += 1


def typed(cmd, done, seconds=300):
    f = farm.type(cmd, done, r'\] PROBLEM|Unknown function|Unknown or incomplete|Incorrect argument', seconds); t = f['tick'].get('longest_ms')
    ok('  ticks of /%s' % cmd, None, 'longest %s ms, over 250 ms: %s; %s' % (t, f['tick'].get('over_250'), f['tick'].get('long_ticks') or f.get('long_ticks'))); return [b for a, b in f['chat'] if '[Oil]' in b]


def stands(text):
    b = cells(); bad = {p: (bid(b[p]), NEW[p]) for p in NEW if p in b and not same(b[p], NEW[p])}; ok(text + ': every place as planned', not bad, show(bad)); return b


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
    r = typed(START, 'STOPPED|Now type /save-all|PROBLEM'); ok('no station in the building pack: stops', any('STOPPED, nothing was changed' in q for q in r), ' | '.join(r)); d = differ(STATE['before'], cells()); ok('  0 cells changed', not {p: v for p, v in d.items() if p in OURS}, show(d)); left(); p_put()
def tool_(n): h = os.environ.get('JAVA_HOME_21_X64') or os.environ.get('JAVA_HOME') or ''; return h + '/bin/' + n if os.path.exists(h + '/bin/' + n) else shutil.which(n) or n
def jfr(*a): q = __import__('subprocess').run([tool_('jcmd'), str(S.p.pid), *a], capture_output=True, text=True, timeout=120); print('      jfr:', (q.stdout + q.stderr).strip().replace(str(S.p.pid) + ':', '')[:300], flush=True)
def p_record():
    """what does the long tick do? (Java's own flight recorder)"""
    jfr('JFR.start', 'name=oil', 'settings=profile', 'jdk.ExecutionSample#period=2ms', 'jdk.ClassLoad#enabled=true', 'jdk.ClassLoad#threshold=0ns', 'jdk.ClassLoad#stackTrace=false'); time.sleep(3)
def p_reckon():
    f = os.path.abspath('oil.jfr'); jfr('JFR.dump', 'name=oil', 'filename=' + f); jfr('JFR.stop', 'name=oil'); run = __import__('subprocess').run
    q = run([tool_('jfr'), 'print', '--events', 'jdk.ExecutionSample,jdk.NativeMethodSample', '--stack-depth', '80', f], capture_output=True, text=True).stdout; ev = []
    for b in q.split('jdk.')[1:]:
        m = re.search(r'startTime = (\d\d):(\d\d):(\d\d[.,]\d+)', b)
        if m and '"Server thread"' in b: ev.append((int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3].replace(',', '.')), [re.sub(r'\(.*?\)', '', l.strip()).replace(' line:', ':') for l in b.split('stackTrace = [')[-1].split(']')[0].split('\n') if l.strip()]))
    ev.sort(key=lambda e: e[0]); paste = [e for e in ev if any('structurize.management.Manager' in l for l in e[1])]; print('      samples of the server thread', len(ev), 'in the building tool', len(paste), flush=True)
    c = run([tool_('jfr'), 'print', '--events', 'jdk.ClassLoad', f], capture_output=True, text=True).stdout; cl = []
    for b in c.split('jdk.ClassLoad')[1:]:
        m = re.search(r'startTime = (\d\d):(\d\d):(\d\d[.,]\d+)', b); d = re.search(r'duration = ([\d.,]+) (\w+)', b); n = re.search(r'loadedClass = ([\w.$/]+)', b)
        if m and d and n: cl.append((int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3].replace(',', '.')), float(d[1].replace(',', '')) * {'ns': 1e-6, 'us': 1e-3, 'ms': 1, 's': 1000}.get(d[2], 1), n[1], '"Server thread"' in b))
    def tell(name, e):
        if not e: return
        a, z = e[0][0], e[-1][0]; k = [q for q in cl if a - .002 <= q[0] <= z + .002]; print('--- %s: %.0f ms from first to last sample, %d samples; classes loaded in this time: %d, %.0f ms (server thread %d)' % (name, (z - a) * 1000, len(e), len(k), sum(q[1] for q in k), sum(q[3] for q in k)))
        load = sum(any(re.search(r'loadClass|defineClass|ClassTransform|mixin\.transformer|findClass', l) for l in s) for _, s in e); print('    samples inside class loading:', load)
        mod = collections.Counter(next((l for l in s if re.match(r'(com\.simibubi|com\.jesz|com\.drmangotea|mekanism|com\.minecolonies|com\.ldtteam|net\.createmod|dev\.|it\.|org\.|me\.)', l)), s[0] if s else '?') for _, s in e); print('    first line of a mod:'); [print('     %4d  %s' % (n, l)) for l, n in mod.most_common(22)]
        lib = collections.Counter(s[0] if s else '?' for _, s in e); print('    innermost line:'); [print('     %4d  %s' % (n, l)) for l, n in lib.most_common(12)]
        pk = collections.Counter('.'.join(re.sub('/', '.', q[2]).split('.')[:4]) for q in k); print('    classes:', pk.most_common(18)); print('    slowest classes:', [(q[2][-60:], round(q[1], 1)) for q in sorted(k, key=lambda q: -q[1])[:8]])
    groups = []
    for e in paste:
        if groups and e[0] - groups[-1][-1][0] < .03: groups[-1].append(e)
        else: groups.append([e])
    for g in sorted(groups, key=lambda g: g[0][0] - g[-1][0])[:3]: tell('building tool', g)
    f_ = [e for e in ev if any('net.minecraft.commands' in l and 'unction' in l for l in e[1])]; groups = []
    for e in f_:
        if groups and e[0] - groups[-1][-1][0] < .03: groups[-1].append(e)
        else: groups.append([e])
    for g in sorted(groups, key=lambda g: g[0][0] - g[-1][0])[:3]: tell('functions of the pack', g)
    os.remove(f)
def p_build(): r = typed(START, r'Now type /save-all|STOPPED'); ok('built', any('Done. The oil station stands' in q for q in r), ' | '.join(r)); stands('built'); forced()
def forced(): a = S.ask('forceload query', r'orce.?load', 15) or ''; ok('  only the six chunks of the station stay loaded', '6 force loaded' in a, a.strip()[-150:])
def p_again(): a = cells(); r = typed(START, 'All is there|places are not|PROBLEM'); d = differ(a, cells()); ok('typed again: nothing to do', any('All is there' in q for q in r), ' | '.join(r)); ok('  same blocks as before', not {p: v for p, v in d.items() if not same(*v) and p in NEW}, show(d)); forced()
def p_twice():
    m = S.size(); S.cmd('lab as Tester ' + START); time.sleep(.4); S.cmd('lab as Tester ' + START); time.sleep(3); S.cmd('lab as Tester ' + START); l = S.wait(r'Now type /save-all|PROBLEM|STOPPED', 200, m); time.sleep(2); r = [b for a, b in farm.chat(m) if '[Oil]' in b]
    ok('typed three times in a row: built once', sum('Done. The oil' in q for q in r) == 1 and sum('Already running' in q for q in r) == 2, ' | '.join(q[:90] for q in r)); stands('typed three times'); forced()
def p_undo():
    r = typed(UNDO, 'Are you sure'); ok('undo asks first', any('Are you sure' in q for q in r), ' | '.join(r)); r = typed(UNDO, r'\[Oil\] Done|STOPPED|PROBLEM'); ok('undone', any('Done. The oil station and its pipes are gone' in q for q in r), ' | '.join(r)); away('undone'); floor()
def cut(how, line, sec, twice):
    S.ask('save-all flush', 'Saved the game', 200); time.sleep(4)
    if twice: S.cmd('lab as Tester ' + line); time.sleep(2)
    m = S.size(); S.cmd('lab as Tester ' + line); time.sleep(float(sec)); said = [b[:80] for a, b in farm.chat(m) if '[Oil]' in b]; farm.again(how); time.sleep(20); ok('%s %s s after /%s' % (how, sec, line), None, 'it had said: ' + ' | '.join(said))
def p_stop(s='6'): cut('stop', START, s, False); r = typed(START, r'Now type /save-all|All is there|PROBLEM|STOPPED'); ok('typed again after the stop', any('Done. The oil' in q or 'All is there' in q for q in r), ' | '.join(r)); stands('after a stop'); forced(); moves()
def p_crash(s='6'): cut('crash', START, s, False); r = typed(START, r'Now type /save-all|All is there|PROBLEM|STOPPED'); ok('typed again after the power cut', any('Done. The oil' in q or 'All is there' in q for q in r), ' | '.join(r)); stands('after a power cut'); forced(); moves()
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
    for name, at in (('on the site', '-1112.5 76 4725.5'), ('half over the east edge, its middle outside', '-1088.5 76 4725.5'), ('in the fence opening', '-1121.5 72 4741.5')):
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
def beam():
    m = S.size(); w = 'BEAM%d' % (time.time() * 1000); S.cmd('execute as @e[type=create:stationary_contraption,x=-1124,y=70,z=4717,dx=23,dy=17,dz=23] run data get entity @s Angle', 'say ' + w); S.wait(w, 8, m); return re.findall(r'has the following entity data: (-?[\d.]+)', S.text(m))
def moves(text='the pumpjack moves'):
    if not SCRIPT: return
    time.sleep(8); a = beam(); time.sleep(1.3); b = beam(); time.sleep(1.3); c = beam(); r = number('data get block -1106 75 4724 Running'); ok(text, len(a) == 1 and len({*a, *b, *c}) > 1 and r.startswith('1'), 'running %s, angles %s %s %s' % (r, a, b, c))
SCRIPT = bool(glob.glob(os.path.join(farm.d, 'kubejs', 'server_scripts', '**', 'oil_start.js'), recursive=True))
def p_pump(): moves()
def p_flow(s='60'):
    a = p_levels('before'); time.sleep(float(s)); b = p_levels('%s s later' % s); n = lambda q: int(q.split()[0]) if q[0].isdigit() else 0
    ok('fuel arrives in the towers', sum(n(b['tower %d' % i]) for i in (1, 3)) + n(b['dock']) > 0 and sum(n(b['tower %d' % i]) for i in (2, 4)) > 0, ' | '.join('%d: %s > %s' % (i, a['tower %d' % i], b['tower %d' % i]) for i in (1, 2, 3, 4)))
    ok('diesel only in 1 and 3, gasoline only in 2 and 4', all('gasoline' not in b['tower %d' % i] for i in (1, 3)) and all('diesel' not in b['tower %d' % i] for i in (2, 4)), '')
def p_data(text='after the work'):
    """every machine's data, read with the game's own command and compared with the blueprint (not with the pack's own check)"""
    bad, moved = [], 0
    for i in range(0, len(C['data']), 12):
        q = C['data'][i:i + 12]; m = S.size(); w = 'DATA%d' % (time.time() * 1000); S.cmd(*['data get block %d %d %d' % tuple(e[:3]) for e in q], 'say ' + w); S.wait(w, 15, m); t = S.text(m)
        for x, y, z, k, l in q:
            a = re.search(r'%d, %d, %d has the following block data: (.*)' % (x, y, z), t)
            if not a: moved += 1; bad += [] if k == 'create:linear_chassis' else [(x, y, z, k, 'no data')]; continue
            miss = [f for f in l if f not in a[1]]
            if miss: bad.append((x, y, z, k, miss, a[1][:160]))
    ok('%s: all %d machines have the data of the blueprint' % (text, len(C['data'])), not bad, '%d; %s' % (len(bad), bad[:4])); a = number('data get block %d %d %d' % tuple(C['warm'])); ok('  the place of the warm-up holds my pipe', 'basic_mechanical_pipe' in a or 'mekanism' in a, a[:120])
def p_settings():
    """the owner sets a switch differently; oil:start says so and leaves it, oil:again sets it anew. Then a machine that lost all its data in an unfinished run"""
    S.cmd('data merge block -1121 70 4728 {OnAboveAmount:128f,OffBelowAmount:64f,Inverted:0b}'); time.sleep(1.5); r = typed(START, r'other settings|PROBLEM|STOPPED|All is there'); ok('a switch is set differently: says it, leaves it', any('other settings than I gave them: 1.' in q for q in r) and '128' in number('data get block -1121 70 4728 OnAboveAmount'), ' | '.join(r))
    time.sleep(1); r = typed('function oil:again', r'Now type /save-all|PROBLEM|STOPPED'); ok('oil:again sets it anew', any('Done. The oil' in q for q in r), ' | '.join(r)); p_data('after oil:again'); moves('the pumpjack moves again')
    S.cmd('data merge block -1121 70 4728 {OnAboveAmount:128f,OffBelowAmount:64f,Inverted:0b}', 'data merge block -1116 70 4725 {isCreative:0b}', 'data remove storage oil:base done'); time.sleep(1.5); r = typed(START, r'Now type /save-all|PROBLEM|STOPPED|All is there'); ok('an unfinished run left two machines without their data: typed again it repairs them', any('Done. The oil' in q for q in r), ' | '.join(r)); p_data('after the repair'); moves('the pumpjack moves still')
def p_swap():
    """the server is stopped, the next version of the pack takes the place of the one that has built the station, the server starts"""
    x = S.stop(); ok('clean stop before the new file', x[1], 'after %d s' % x[0]); farm.keep_console(); f = farm.w + '/datapacks/oil_pack.zip'; assert os.path.exists(f), os.listdir(farm.w + '/datapacks'); shutil.copy(HERE + '/oil_next.zip', f); farm.start(); time.sleep(20)
def p_fewer():
    """one lantern of the finished station is taken away: said, left; oil:again brings it back"""
    c = next(q for q in C['new'] if q[3] == 'minecraft:lantern'); S.cmd('setblock %d %d %d minecraft:air' % tuple(c[:3])); time.sleep(1.5); a = cells(); r = typed(START, r'places are not as I built|STOPPED|PROBLEM|All is there'); d = {q: v for q, v in differ(a, cells()).items() if not same(*v) and q in NEW}
    ok('one lantern is gone: it says so and changes nothing', any('I looked at everything: 1 places are not as I built them' in q for q in r) and not d, ' | '.join(r) + ' ' + show(d)); time.sleep(1); r = typed('function oil:again', r'Now type /save-all|PROBLEM|STOPPED'); ok('oil:again brings it back', any('Done. The oil' in q for q in r), ' | '.join(r)); stands('with its lantern'); forced()
def p_undoends():
    """the station came first and laid the last pieces under the towers, then the towers got their tanks: oil:undo leaves these pieces to the towers"""
    typed(UNDO, 'Are you sure'); r = typed(UNDO, r'\[Oil\] Done|STOPPED|PROBLEM'); ok('undone', any('are gone' in q for q in r), ' | '.join(r)); b = cells(); e = {tuple(q) for q in C['ends']}; gone = [c for c in e if 'basic_mechanical_pipe' not in b[c]]; d = {p: v for p, v in differ(STATE['before'], b).items() if p in OURS and p not in e and not (bid(v[0]) in SOFT and bid(v[1]) in SOFT)}
    ok('the 47 pieces under the towers are still there', not gone, str(gone[:4])); ok('all other places are as before', not d, show(d)); r = farm.type('function fuel:start'); ok('fuel:start afterwards', not any('PROBLEM' in q for a, q in r['chat']), ' | '.join(q for a, q in r['chat'])[:300]); floor()
def floor():
    m = S.size(); w = 'FLOOR%d' % (time.time() * 1000); S.cmd('execute as @e[type=minecraft:item,x=-1135,y=60,z=4705,dx=45,dy=40,dz=45] run data get entity @s Item', 'say ' + w); S.wait(w, 8, m); l = re.findall(r'has the following entity data: (.*)', S.text(m)); ok('  nothing lies on the floor', not l, str(l[:4]))
def p_own():
    """the owner's own things in the finished station: a barrel with coal, a chest, an armor stand, a vehicle at the pumps, himself in the yard. oil:start only looks. oil:again and oil:undo name them and change nothing"""
    hall, yard = '-1103 72 4731', '@e[x=-1124..-1100,y=68..80,z=4717..4741]'; b0 = cells()
    S.cmd('tp Tester -1104 70 4738', 'setblock %s minecraft:barrel{Items:[{Slot:0b,id:"minecraft:coal",count:5}]}' % hall, 'setblock -1103 70 4731 minecraft:chest', 'summon minecraft:armor_stand -1104.5 70 4734.5 {Tags:["oilown"]}'); time.sleep(1.5)
    S.cmd('fill -1090 76 4720 -1086 77 4722 minecraft:oak_planks'); time.sleep(1); S.cmd('sable assemble area -1090 76 4720 -1086 77 4722'); time.sleep(5); S.cmd('sable teleport @e[x=-1130..-1055,y=55..95,z=4700..4760,limit=1] -1111.5 71.5 4737.5'); time.sleep(3)
    ok('a vehicle stands at the pumps', yes('execute centered_in_sub_level ' + yard), ''); coal = lambda: '5' in number('data get block %s Items[0].count' % hall); ok('  his barrel holds coal', coal(), number('data get block %s Items' % hall)); a = cells()
    def quiet(text, r, *words):
        d = {q: v for q, v in differ(a, cells()).items() if not same(*v) and q in NEW}; ok(text, all(any(w in q for q in r) for w in words) and not d and coal() and yes('execute if entity @e[type=minecraft:armor_stand,tag=oilown]'), ' | '.join(q[:170] for q in r) + ' ' + show(d))
    quiet('typed again: all is there, his things do not matter', typed(START, r'All is there|places are not|PROBLEM|STOPPED'), 'All is there')
    S.cmd('tp Tester -1122 70 4765'); time.sleep(2); quiet('oil:again with a vehicle there: stops, changes nothing', typed('function oil:again', r'Now type /save-all|PROBLEM|STOPPED'), 'a vehicle stands on or over the site'); S.cmd('sable remove @e[x=-1130..-1055,y=55..95,z=4700..4760,limit=1]'); time.sleep(3)
    quiet('oil:again with his things there: names them, changes nothing', typed('function oil:again', r'Now type /save-all|PROBLEM|STOPPED'), 'Something of yours stands at -1103 72 4731.', 'Something of yours stands at -1103 70 4731.', 'On the site stands', 'STOPPED: something that is not from me')
    quiet('  and the station still counts as finished', typed(START, r'All is there|places are not|PROBLEM|STOPPED'), 'All is there')
    typed(UNDO, 'Are you sure|STOPPED'); quiet('oil:undo names them too, changes nothing', typed(UNDO, r'\[Oil\] Done|STOPPED|PROBLEM'), 'Something of yours stands at -1103 72 4731.', 'STOPPED: something that is not from me')
    quiet('  and the station still counts as finished', typed(START, r'All is there|places are not|PROBLEM|STOPPED'), 'All is there')
    S.cmd('setblock %s minecraft:air' % hall, 'setblock -1103 70 4731 minecraft:air', 'kill @e[type=minecraft:armor_stand,tag=oilown]', 'kill @e[type=minecraft:item,x=-1135,y=60,z=4705,dx=45,dy=40,dz=45]'); time.sleep(2); d = {q: v for q, v in differ(b0, cells()).items() if not same(*v) and q in NEW}; ok('his things are away again', not d, show(d)); forced()
def p_taken():
    """the first file (00ad9179): what happens to the owner's own barrel and chest in the finished station when oil:undo is typed?"""
    S.cmd('setblock -1103 72 4731 minecraft:barrel{Items:[{Slot:0b,id:"minecraft:coal",count:5}]}'); time.sleep(1.5); ok('his barrel stands there with coal', '5' in number('data get block -1103 72 4731 Items[0].count'), ''); r = typed(START, r'All is there|places are not|PROBLEM|STOPPED'); ok('typed again', None, ' | '.join(r))
    S.cmd('setblock -1103 70 4731 minecraft:chest'); time.sleep(1); typed(UNDO, 'Are you sure|STOPPED'); r = typed(UNDO, r'\[Oil\] Done|STOPPED|PROBLEM'); ok('with a chest beside it: stops and names the chest', any('yours stands at -1103 70 4731' in q for q in r), ' | '.join(r)); S.cmd('setblock -1103 70 4731 minecraft:air'); time.sleep(1)
    typed(UNDO, 'Are you sure|STOPPED'); r = typed(UNDO, r'\[Oil\] Done|STOPPED|PROBLEM'); ok('with the barrel alone', None, ' | '.join(r)); ok('what stands at the place of the barrel now', None, bid(cells([(-1103, 72, 4731, -1103, 72, 4731)])[-1103, 72, 4731])); floor()
def p_grown():
    """much has grown on the site since the copy of the land: 576 places are different, all natural. No tick may get long, and the undo brings exactly that back"""
    S.cmd('forceload add -1124 4717 -1101 4740'); time.sleep(3); S.cmd('fill -1124 76 4717 -1101 76 4740 minecraft:cobweb replace minecraft:air'); time.sleep(1); S.cmd('forceload remove -1124 4717 -1101 4740'); time.sleep(1); b = cells(); n = sum('cobweb' in v for v in b.values()); ok('cobwebs hang over the whole site', n > 400, n); STATE['before'] = b
def p_putdown():
    """the bearing goes while the pump runs: where does the game put the beam down? Then oil:again"""
    S.cmd('setblock -1106 75 4724 minecraft:air'); time.sleep(2); b = cells(); bad = [(q, bid(b[tuple(q[:3])])) for q in C['beam'] if tuple(q[:3]) in b and bid(b[tuple(q[:3])]) != q[3]]; ok('the bearing goes: the beam comes down at its own places', not bad, '%d of %d; %s' % (len(bad), len(C['beam']), bad[:5]))
    r = typed(START, r'places are not|PROBLEM|STOPPED|All is there'); ok('  oil:start says that something is missing', any('1 places are not as I built them' in q for q in r), ' | '.join(r)); r = typed('function oil:again', r'Now type /save-all|PROBLEM|STOPPED'); ok('  oil:again repairs it', any('Done. The oil' in q for q in r), ' | '.join(r)); stands('with its bearing'); moves('the pumpjack moves again')
def p_gap():
    """a power cut that kept the first of the last pieces under the towers, lost 12 others, and lost my record"""
    S.cmd(*['data remove storage oil:base ' + k for k in ('begun', 'done', 'ends', 'keep', 'pack')], 'data remove storage oil:undo odd', 'forceload remove -1136 4704 -1089 4735', *['setblock %d %d %d minecraft:dirt' % tuple(c) for c in C['ends'][-12:]]); time.sleep(1); a = S.ask('forceload query', r'orce.?load', 15) or ''; ok('no chunk is forced any more', 'No force' in a, a.strip()[-90:]); r = typed(START, r'Now type /save-all|PROBLEM|STOPPED')
    ok('a gap under the towers and no record: typed again it is filled', any('Done. The oil' in q for q in r) and any('no record of it' in q for q in r), ' | '.join(r)); stands('without a gap')
def p_fuel(): S.cmd('tp Tester -1091 70 4895'); time.sleep(4); r = farm.type('function fuel:start'); ok('fuel:start', True, ' | '.join(b for a, b in r['chat'])[:300])
def p_dock(): S.cmd('tp Tester -1091 70 4895'); time.sleep(4); r = farm.type('function fuel:dock', r'The diesel towers 1 and 3 feed|\] Done'); ok('fuel:dock', True, ' | '.join(b for a, b in r['chat'])[:300])
def p_rebase(): STATE['before'] = {**STATE['before'], **{p: v for p, v in cells().items() if p not in OURS}}; print('      the cells beside mine are taken anew', flush=True)
def p_damage():
    S.cmd('fill -1112 70 4719 -1105 74 4724 minecraft:air'); time.sleep(3); r = typed(START, r'PROBLEM|All is there|STOPPED|Now type'); ok('a hole in the finished station: it says so and changes nothing', any('PROBLEM' in q and 'oil:again' in q for q in r), ' | '.join(r))
    r = typed('function oil:again', r'Now type /save-all|PROBLEM|STOPPED'); ok('oil:again puts it down once more', any('Done. The oil' in q for q in r), ' | '.join(r)); stands('once more'); forced(); moves('the pumpjack moves again'); p_levels('after oil:again')
def p_beamlost():
    S.cmd('kill @e[type=create:stationary_contraption,x=-1124,y=70,z=4717,dx=23,dy=17,dz=23]'); time.sleep(3); r = typed(START, r'PROBLEM|All is there|STOPPED|Now type'); ok('the beam is gone: it says so', any('beam of the pump is gone' in q for q in r), ' | '.join(r)); r = typed('function oil:again', r'Now type /save-all|PROBLEM|STOPPED'); ok('oil:again brings it back', any('Done. The oil' in q for q in r), ' | '.join(r)); stands('with a new beam'); moves('the pumpjack moves again')
def p_wet():
    b = cells(); w = {p: v for p, v in b.items() if any(k in v for k in ('crude_oil', 'diesel[', 'gasoline[', 'minecraft:water['))and p[1] >= 69}; ok('no fuel lies about', not w, str(list(w.items())[:5]))


print('parts:', *args, flush=True)
for part in args:
    n, _, v = part.partition(':'); t = time.time(); print('=== part', part, flush=True); globals()['p_' + n](*([v] if v else [])); print('=== part %s: %.0f s' % (part, time.time() - t), flush=True)
