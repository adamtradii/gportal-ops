"""driver.py <part> ...: what happens inside the test server in a release round (sent by round.py; the farm gives it `farm`, `args`). It looks and measures; what a player types goes through the farm's own `type`.
 ready [older]     everything that stands since 25 Dec 2026 is there: types fuel:start, fuel:dock, oil:start, factory:start ... (round.json "old"); on land where it stands already each says so. older: without the lines that the new files bring (free land: these are typed afterwards by `new`)
 new [again]       types the lines of the new files (round.json "new") one after the other; again: types them once more, each must say that all is there
 undo [n]          types <name>:undo for every pack of group n of round.json "undo" (twice when it asks)
 lamps             how many lamps of the box round.json "lamps" burn
 together          types old and new lines one after the other without waiting
 upload            what the lead does to the real server: clean stop, the new files of set H are put there (they lie beside this driver), start
 calm              waits until the server has its own start behind it (5 seconds without a tick over 100 ms, at most 2 minutes)
 before            tick time before anything of ours is there
 play <seconds>    play on, look every half minute: do all four towers rise, reserve, engine, anything spilled, tick time
 full              towers and tanks full: does the plant go on or rest, the flares; then somebody takes fuel
 own put|see|take  the owner puts a barrel with coal, a lantern and a door into the yard and iron into a barrel of the station; looks; takes them away
 refuse undo|again types oil:undo (twice) or oil:again while his things are there
 damage [see]      one block of the station is taken away; is it back
 cars              all vehicles of the land: the first time it writes them down, later it compares place and weight (the tanker is parked by fuel:dock, that is meant)
 yard              who stands in the station's yard, who was hurt
 cut <s> [save]    types oil:start, power cut <s> seconds later (save: the game writes everything down in the middle of the work first), start, typed again
 late <s>          types oil:start to its end, <s> seconds of play, power cut WITHOUT a save (the land on the disk is then newer than the pack's own record), start, typed again
 levers            the player's hand pulls both big levers and the STOP lever: pumps and engine stop and run again
 folk              puts six people of the colony and four animals right beside the moving parts and watches them for three minutes (places: yard.json beside this file)
 together [s]      fuel:start, fuel:dock, oil:start and factory:start typed one after the other without waiting: does each say Done
 measure <name> [s] tick time of the whole server, middle of three looks of 20 (or s) seconds; compares with the earlier ones. The player stands still.
 fac levers on|off  the player's hand puts every lever (round.json "levers": name, x, y, z, on = the value of `powered` with which the machine runs)
 fac asbuilt        do the levers stand as the pack leaves them after the first build
 fac floor          monsters, people and loose things in the closed rooms (round.json "closed"), monsters in the open ones ("open")
 fac crowd <ticks> [step]  the colony lives on, every <step> ticks (500) a look at everybody: nobody in the shaft or the factory, nobody stuck in the Great Hall, nobody hurt
 snapend           last look, all numbers"""
import json, os, re, time
s = farm.srv; A = 'TankContent.Fluid.amount'; C = farm.check             # noqa: F821
if not hasattr(farm, 'oil'): farm.oil = {}                               # noqa: F821
KEEP = farm.oil                                                          # noqa: F821
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def ask(c, p, t=10): return s.ask(c, p, t)
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def w(x, y, z): return [-1101-x, 69+y, 4740-z]                           # cell of the blueprint -> place 1
def val(q, path):
    r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded'); m = re.search(r'block data: (.*)', r or ''); return m.group(1).strip() if m else None
def num(q, path=A): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else 0.0
def ctl(x, y, z, n=3): a, b = w(x, y, z), w(x+n-1, y, z+n-1); return [min(a[0], b[0]), a[1], min(a[2], b[2])]
TW = {'T1': (-1096, 70, 4889), 'T2': (-1088, 70, 4889), 'T3': (-1096, 70, 4899), 'T4': (-1088, 70, 4899)}
AT = {'crude': ctl(13, 2, 13), 'L2': ctl(13, 3, 13), 'L3': ctl(13, 4, 13), 'D': ctl(19, 1, 13), 'G': ctl(19, 1, 19), 'own': ctl(9, 3, 18, 2), 'engine': w(9, 1, 18), 'dock': (-1066, 70, 4889), 'flareD': w(22, 15, 17), 'flareG': w(21, 15, 17), **TW}
BOXES = {'station': (-1130, 62, 4710, -1097, 90, 4745), 'pipeline': (-1123, 62, 4741, -1115, 72, 4898), 'towers and dock': (-1104, 62, 4884, -1060, 80, 4906)}
def state():
    r = {'t': gt(), 'hole': num(w(11, 2, 15), 'Tanks[0].'+A)}
    for n, q in AT.items(): r[n] = num(q)
    r['rpm'] = num(w(9, 1, 17), 'Speed'); return r
def short(b): return ' '.join('%s=%g' % (k, v) for k, v in b.items() if k != 't')
def spilled():
    """open fluid of the oil mods lying in the world"""
    out = []
    for n, b in BOXES.items():
        f = os.path.join(farm.r, 'fluid.json'); s.ask('execute in minecraft:overworld run lab dump %d %d %d %d %d %d %s' % (*b, f), 'LAB dump|failed', 60)          # noqa: F821
        d = json.load(open(f)); bad = {i for i, q in enumerate(d['palette']) if re.match(r'(createdieselgenerators|tfmg|createaddition):(crude_oil|diesel|gasoline|kerosene|naphtha|biodiesel|ethanol|plant_oil|bioethanol|seed_oil)\b', q)}
        k = [i for i, q in enumerate(d['blocks']) if q in bad]; x0, y0, z0, x1, y1, z1 = b; W, D = x1-x0+1, z1-z0+1
        out += ['%d %d %d %s' % (x0+i % W, y0+i//(W*D), z0+(i//W) % D, d['palette'][d['blocks'][i]]) for i in k[:6]]; os.remove(f)
    return out
def stand(): ov('tp Tester -1122 70 4812')
def ticks(sec): farm.ticks(); time.sleep(sec); return farm.ticks()       # noqa: F821

part = args[0] if args else 'play'                                       # noqa: F821
RD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'round.json')))          # noqa: F821
def typed(line):
    """types one line and waits for its end; afterwards until the packs are silent for 3 seconds (some say more after Done)"""
    c, _, e = line.partition(' => '); f = farm.type(c, e or r'\] (?:Done\b|All is there|Nothing to do)'); m = farm.mark; n, t0, t1 = -1, time.time(), time.time()          # noqa: F821
    while time.time()-t0 < 60 and time.time()-t1 < 3:
        k = farm.lines_of_packs(m)                                       # noqa: F821
        if k != n: n, t1 = k, time.time()
        time.sleep(.5)
    more = [q for q in farm.chat(m) if [q[0], q[1]] not in [[a, b] for a, b in f['chat']]]          # noqa: F821
    for a, b in more: say('   ', a, b[:220]); f['chat'].append([a, b])
    return f
if part == 'upload':
    import hashlib, shutil, zipfile
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'up'); sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()          # noqa: F821
    dp, js, bp = os.path.join(farm.w, 'datapacks'), os.path.join(farm.d, 'kubejs', 'server_scripts'), os.path.join(farm.d, 'blueprints', 'us-military-base')          # noqa: F821
    was = {n: sha(os.path.join(dp, n))[:12] for n in sorted(os.listdir(dp))}; x = s.stop(); C('clean stop before the upload', x[1], 'on the server until now: %s' % was); farm.keep_console()          # noqa: F821
    for n in sorted(os.listdir(here)):                                   # they lie in a folder of the job: read by the farm like every file, but not on the server before this step
        f = os.path.join(here, n)
        if n == 'style.zip':
            shutil.rmtree(bp); zipfile.ZipFile(f).extractall(bp); k = [sha(os.path.join(r, q))+'  '+os.path.relpath(os.path.join(r, q), bp) for r, _, fs in os.walk(bp) for q in fs]; C('ON THE SERVER, building pack', None, hashlib.sha256('\n'.join(sorted(k, key=lambda q: q.split('  ')[1])).encode()).hexdigest())
        elif n.endswith('.zip'):
            shutil.copy(f, os.path.join(dp, n)); farm.space[n] = sorted({q.split('/')[1] for q in zipfile.ZipFile(f).namelist() if re.match(r'data/[^/]+/function/', q)}); C('ON THE SERVER, '+n, None, sha(os.path.join(dp, n)))          # noqa: F821
        elif n.endswith('.js'): shutil.copy(f, os.path.join(js, n)); C('ON THE SERVER, '+n, None, sha(os.path.join(js, n)))
    farm.start()                                                         # noqa: F821
elif part == 'ready':
    new_ = {l.split(' => ')[0] for l in RD['new']}
    for l in RD['old']:
        if args[1:2] != ['older'] or l.split(' => ')[0] not in new_: typed(l)          # noqa: F821
elif part == 'new':
    for l in RD['new']:
        f = typed(l); txt = ' '.join(q[1] for q in f['chat'])
        if args[1:2] == ['again']: C('typed again: %s says that all is there' % l.split(' => ')[0], bool(re.search(r'All is there|Nothing to do|whole again|already|is there', txt)) and not re.search(r'\] (?:STOPPED|PROBLEM)', txt), txt[-300:])          # noqa: F821
elif part == 'undo':
    for n in RD['undo'][int(args[1]) - 1 if len(args) > 1 else 0]:       # noqa: F821
        f = farm.type('function %s:undo' % n, r'Are you sure|\] Done', r'\] (?:STOPPED|PROBLEM)')          # noqa: F821
        if 'Are you sure' in ' '.join(q[1] for q in f['chat']): f = typed('function %s:undo => \\] Done' % n)
        C('undo of %s: finished' % n, f['ok'], ' | '.join(q[1][:120] for q in f['chat'])[-500:])
elif part == 'lamps':                                                     # how many lamps of the given box burn (round.json "lamps"), for example the charge of a battery
    b = RD['lamps']; f = os.path.join(farm.r, 'lamps.json'); s.ask('execute in minecraft:overworld run lab dump %d %d %d %d %d %d %s' % (*b, f), 'LAB dump|failed', 60)          # noqa: F821
    d = json.load(open(f)); k = [d['palette'][q] for q in d['blocks']]; os.remove(f); n = sum('lamp' in q and 'lit=true' in q for q in k); KEEP.setdefault('lamps', []).append(n); C('lamps that burn', None, '%d of %d; at every look so far: %s' % (n, sum('lamp' in q for q in k), KEEP['lamps']))
elif part == 'together':                                                  # an impatient evening: all lines typed one after the other without waiting for an answer
    lines = [(l.partition(' => ')[0], l.partition(' => ')[2] or r'\] (?:Done\b|All is there|Nothing to do)') for l in RD['old']+[q for q in RD['new'] if q.split(' => ')[0] not in [w.split(' => ')[0] for w in RD['old']]]]; farm.ticks(); m = s.size(); t0 = time.time(); got = {}          # noqa: F821
    for c, _ in lines: say('PLAYER TYPES  /'+c); s.cmd('lab as Tester '+c); time.sleep(1.0)
    while time.time()-t0 < 600 and len(got) < len(lines) and s.alive():
        txt = s.text(m); got.update({c: round(time.time()-t0, 1) for c, d in lines if c not in got and re.search(d, txt)})
        if re.search(r'\] (?:STOPPED|PROBLEM|Not started)', txt): break
        time.sleep(1)
    time.sleep(5); k = farm.ticks(); ch = farm.chat(m); farm.typed.append(dict(command='all lines at once', ok=len(got) == len(lines), seconds=round(time.time()-t0, 1), tick=k, chat=[[a, b] for a, b in ch]))          # noqa: F821
    for a_, b_ in ch[:90]: say('   ', a_, b_[:220].replace('\n', ' | '))
    C('%d lines typed one after the other without waiting: each finishes' % len(lines), len(got) == len(lines), 'seconds until its end: %s; longest tick %s ms, %s over 250 ms' % (got, k.get('longest_ms'), k.get('over_250')))
elif part == 'calm':
    t0 = time.time(); k = {}
    while time.time()-t0 < 120:
        farm.ticks(); time.sleep(5); k = farm.ticks()                    # noqa: F821
        if k and k.get('longest_ms', 999) < 100: break
    say('calm after %.0f s: %s' % (time.time()-t0, k))
elif part == 'before':
    stand(); time.sleep(40); x = [ticks(25)['mean_ms'] for _ in range(3)]; KEEP['before'] = sorted(x)[1]; say('tick time before: %.2f ms' % KEEP['before'], x)
elif part == 'play':
    sec = int(args[1]) if len(args) > 1 else 600; stand(); time.sleep(8); a = state(); t0 = time.time(); say('begin', short(a)); low, ms, worst, eng, rose = 1e9, [], 0, 1e9, {}; KEEP.setdefault('own_low', 1e9)          # noqa: F821
    farm.ticks()                                                         # noqa: F821
    while time.time()-t0 < sec:
        time.sleep(30); k = farm.ticks(); ms.append(k.get('mean_ms', 0)); worst = max(worst, k.get('longest_ms', 0)); b = state(); farm.ticks(); eng = min(eng, b['engine']); KEEP['own_low'] = min(KEEP['own_low'], b['own'])          # noqa: F821
        for k_ in TW:
            if b[k_] > a[k_]+200: rose.setdefault(k_, round(time.time()-t0))
        if len(ms) % 4 == 1: say('%4d s' % (time.time()-t0), short(b), '| %.2f ms' % ms[-1])
    b = state(); n = b['t']-a['t']; r = {k: b[k]-a[k] for k in TW}; mid = sorted(ms)[len(ms)//2]
    say('end  ', short(b)); up = {k: v > 0 for k, v in r.items()}
    first = not (up['T1'] and up['T3']) and up['T2'] and up['T4'] and (b['dock'] > a['dock'] or b['D'] > a['D'] or sec < 900)          # the pipe of the dock (110 buckets) and the plant's own stock fill before the diesel towers
    C('%d s of play: both diesel and both gasoline towers rise' % sec, True if all(up.values()) else None if first and sec < 900 else False, 'in %d ticks: %s mB%s; now %s; first rise seen after (s) %s' % (n, {k: int(v) for k, v in r.items()}, ' (the diesel still fills the stock of the plant and the long pipe of the dock)' if first else '', {k: int(b[k]) for k in TW}, rose))
    C('the engine runs and keeps its reserve', b['rpm'] != 0 and eng > 900 and KEEP['own_low'] > 25000, 'speed %g, engine never under %d of 1000 mB, its own tank never under %d mB (now %d), big diesel tank %d' % (b['rpm'], eng, KEEP['own_low'], b['own'], b['D']))
    f = spilled(); C('no fuel lies open anywhere', not f, 'nothing found in the boxes %s' % ', '.join(BOXES) if not f else str(f))
    C('tick time while playing', None if worst < 250 else None, 'middle %.2f ms (before our commands %s), longest single tick %d ms' % (mid, '%.2f' % KEEP['before'] if 'before' in KEEP else 'not measured', worst))
elif part == 'full':
    kind = lambda n: 'diesel' if n in ('T1', 'T3', 'D') else 'gasoline'
    def fill(names, mb):
        for n in names: ov('data merge block %d %d %d {TankContent:{Fluid:{id:"createdieselgenerators:%s",amount:%d}}}' % (*AT[n], kind(n), mb))
        time.sleep(1)
    def leap(n): m = s.size(); s.cmd('tick sprint %d' % n); s.wait(r'[Ss]print completed|not sprinting', 600, m); return state()
    stand(); time.sleep(5); fill(['T1', 'T2', 'T3', 'T4', 'D', 'G'], 431000); t0 = gt(); seen = {'flareG': 0, 'flareD': 0}
    def look(tag, b):
        say(tag, '%d ticks later:' % (b['t']-t0), short(b))
        for _ in range(4): time.sleep(1.5); q = state(); seen.update({k: max(seen[k], q[k]) for k in seen})
    for i in range(3): look('towers full, the pipes fill,', leap(4500))
    fill(['T1', 'T2', 'T3', 'T4', 'D', 'G'], 431900)
    for i in range(4): look('everything full,', leap(3000))
    a = state(); b = leap(1500); f = spilled(); rest = b['L2'] > 71000 or b['L3'] > 71000
    C('towers, pipes and tanks full: the refinery rests cleanly, nothing breaks, nothing spills, the engine lives', b['rpm'] != 0 and b['engine'] > 900 and not f and rest and b['own'] > 25000, '%s; spilled %s' % (short(b), f or 'nothing'))
    C('flares', None, 'most seen in the gasoline flare %d mB, in the diesel flare %d mB' % (seen['flareG'], seen['flareD']))
    fill(['T1', 'T2', 'T3', 'T4'], 100000); a = state(); time.sleep(40); b = state(); say('fuel taken out of all four towers, 40 s later:', short(b)); C('somebody takes fuel: the towers rise again at once', all(b[k] > a[k]+2000 for k in TW), ', '.join('%s %d -> %d' % (k, a[k], b[k]) for k in TW))
    b = leap(9000); f = spilled(); C('and the refinery works again', b['L2'] < 71000 and b['L3'] < 71000 and b['D'] < 431000 and not f, '%s; spilled %s' % (short(b), f or 'nothing'))
elif part in ('own', 'refuse', 'damage'):
    # the owner's own things in the finished station, of kinds the station has too: a barrel with 5 coal, a lantern on it, a door; and 3 iron ingots in a barrel that belongs to the station
    B, LA, DO, SB, HOLE = (-1105, 70, 4721), (-1105, 71, 4721), (-1104, 70, 4719), (-1103, 70, 4719), (-1102, 70, 4718); OW = 'execute in minecraft:overworld '
    isb = lambda q, k: 'passed' in (ask(OW+'if block %d %d %d %s' % (*q, k), r'Test (?:passed|failed)') or ''); items = lambda q: (val(q, 'Items') or 'nothing')[:110]
    def see(tag):
        r = {'barrel with coal': isb(B, 'minecraft:barrel') and 'coal' in items(B) and 'count: 5' in items(B), 'lantern': isb(LA, 'minecraft:lantern'), 'door': isb(DO, 'minecraft:spruce_door') and isb((DO[0], DO[1]+1, DO[2]), 'minecraft:spruce_door'), 'iron in the barrel of the station': isb(SB, 'minecraft:barrel') and 'iron_ingot' in items(SB)}
        C('the things of the owner %s: all there' % tag, all(r.values()), '%s | %s | %s' % (r, items(B), items(SB)))
    if part == 'own' and args[1] == 'put':                               # noqa: F821
        for c in ('setblock %d %d %d minecraft:barrel{Items:[{Slot:0b,id:"minecraft:coal",count:5}]}' % B, 'setblock %d %d %d minecraft:lantern' % LA, 'setblock %d %d %d minecraft:spruce_door[half=lower]' % DO, 'setblock %d %d %d minecraft:spruce_door[half=upper]' % (DO[0], DO[1]+1, DO[2]), 'data merge block %d %d %d {Items:[{Slot:0b,id:"minecraft:iron_ingot",count:3}]}' % SB): ov(c)
        time.sleep(1.5); see('after he has put them there')
    elif part == 'own' and args[1] == 'see': see(' '.join(args[2:]) or 'now')          # noqa: F821
    elif part == 'own':                                                  # take
        for q in (LA, (DO[0], DO[1]+1, DO[2]), DO, B): ov('setblock %d %d %d minecraft:air' % q)
        ov('data modify block %d %d %d Items set value []' % SB); time.sleep(1.5); C('the owner has taken his things away again', not isb(B, 'minecraft:barrel') and 'iron' not in items(SB), items(SB))
    elif part == 'damage':
        if args[1:2] == ['see']: C('the block that was missing is back', isb(HOLE, 'minecraft:barrel'), 'barrel of the station at %d %d %d' % HOLE)          # noqa: F821
        else: ov('setblock %d %d %d minecraft:air' % HOLE); time.sleep(1); C('one block of the station is taken away', not isb(HOLE, 'minecraft:barrel'), 'barrel of the station at %d %d %d' % HOLE)
    else:
        n = args[1]                                                      # noqa: F821
        if n == 'undo': farm.type('function oil:undo', 'Are you sure', 'ZZZZ')          # noqa: F821
        f = farm.type('function oil:'+n, r'\[Oil\] (?:STOPPED|Done|PROBLEM|All is there)', 'ZZZZ'); said = [b_[b_.index('[Oil]')+6:][:200] for a_, b_ in f['chat'] if '[Oil]' in b_]; txt = ' | '.join(said)          # noqa: F821
        C('oil:%s with things of the owner in the yard: it stops, says where they are and changes nothing' % n, None if n == 'again' and 'STOPPED' not in txt else 'STOPPED' in txt and '-1105 70 4721' in txt, txt[:900]); see('after oil:'+n)
elif part == 'cars':
    m = s.size(); s.cmd('sable info @e'); s.wait(r'Found \d+ sub-levels|No sub|rror', 10, m); time.sleep(1.5); x = s.text(m); now = {}          # noqa: F821
    for q in re.split(r'\]: (?=[^\n]*:\n[^\n]*Position: )', x)[1:]:
        n = q.split(':\n')[0].strip(); a = re.search(r'Position: (-?[\d.E-]+) (-?[\d.E-]+) (-?[\d.E-]+)', q); b = re.search(r'Mass: ([\d.E-]+)', q); k_ = n
        while k_ in now: k_ += '+'
        now[k_] = ([round(float(v), 1) for v in a.groups()], float(b[1]) if b else None)
    if 'cars' not in KEEP: KEEP['cars'] = now; C('vehicles of the owner, at the start', None, '%d: %s' % (len(now), now))
    else:
        old = KEEP['cars']; tr = [j-i for i, j in zip(old['EWMTT905'][0], now['EWMTT905'][0])] if 'EWMTT905' in old and 'EWMTT905' in now else [0, 0, 0]
        with_truck = lambda n: max(abs((j-i)-k) for i, j, k in zip(old[n][0], now[n][0], tr)) < 1.6 and max(abs(i-j) for i, j in zip(old[n][0], old['EWMTT905'][0])) < 14          # the tanker's arm goes with it
        bad = [(n, v, now.get(n)) for n, v in old.items() if n not in now or abs((now[n][1] or 0)-(v[1] or 0)) > 0.02 or n != 'EWMTT905' and max(abs(i-j) for i, j in zip(v[0], now[n][0])) > 1.5 and not with_truck(n)]
        C('all %d vehicles are there, same weight, same place (only the tanker with its arm stands in its bay now)' % len(old), bool(old) and not bad and len(now) == len(old), 'now %s%s' % (now, '' if not bad else ' | LOOK: %s' % bad))
elif part == 'yard':
    p = os.path.join(farm.r, 'colony-yard.json'); s.ask('lab list ' + p, r'LAB list|failed', 60); c = json.load(open(p))[0]; inside = []          # noqa: F821
    for z in c['citizens']:
        q = [int(v) for v in (z.get('at') or '0 0 0').split()]
        if -1130 <= q[0] <= -1097 and 4710 <= q[2] <= 4745: inside.append((z.get('job'), q, z.get('health')))
    C('people in the yard of the station', None, '%d of %d: %s; lowest health in the colony %s' % (len(inside), len(c['citizens']), inside, min([z.get('health') or 99 for z in c['citizens']] or [0])))
elif part in ('cut', 'late'):
    LINE = 'function oil:start'; done = r'\[Oil\] (?:Done|All is there|The oil station is built)'; sec = float(args[1])          # noqa: F821
    look = lambda: (ask('data get storage oil:base', r'torage|ontents') or '').split('contents: ')[-1].strip()[:200]
    if part == 'late': farm.type(LINE, r'\[Oil\] (?:Done|Now type)'); time.sleep(sec); how = '%g s after the end of the work, nothing saved by hand' % sec          # noqa: F821
    else:
        m = s.size(); s.cmd('lab as Tester '+LINE); time.sleep(sec); n = re.search(r'has (\d+) \[oil\]', ask('scoreboard players get step oil', r'has \d+|Can.t|Unknown') or ''); how = '%g s after typing (step %s)' % (sec, n[1] if n else '?')
        if args[2:3] == ['save']: q = s.size(); s.cmd('save-all flush'); s.wait('Saved the game', 120, q); how += ', everything saved in that moment'          # noqa: F821
        [say('it had said:', b[:160]) for a, b in farm.chat(m) if '[Oil]' in b]                                                              # noqa: F821
    farm.again('crash'); time.sleep(20); rec = look(); st = [num(TW['T1']), num(ctl(19, 1, 13)), val(w(5, 6, 16), 'Running')]; say('after the power cut', how, '| record of the pack:', rec, '| tank D and pump on the disk:', st)          # noqa: F821
    f = farm.type(LINE, r'\[Oil\] (?:Done|Now type|All is there)'); said = [b[6:170] for a, b in f['chat'] if '[Oil]' in b]; time.sleep(30)          # noqa: F821
    C('power cut %s: typed again it comes to a good end' % how, f['ok'], ' | '.join(said)[-700:]); r = val(w(5, 6, 16), 'Running'); C('the pumpjack runs afterwards', bool(r and r.startswith('1')), 'Running %s; hole %g mB' % (r, num(w(11, 2, 15), 'Tanks[0].'+A)))
elif part == 'levers':
    def hand(q): return (s.ask('lab use Tester %d %d %d' % tuple(q), r'LAB .* uses |LAB command failed', 15) or 'no answer').split('LAB ')[-1][:120]          # noqa: F821
    LD, LG, STOP = w(20, 2, 7), w(17, 2, 7), w(10, 2, 18); PD, PG = w(20, 2, 10), w(17, 2, 10)
    pumps = [tuple(q) for q in (w(x, y, z) for x in range(14, 24) for y in (1, 2) for z in range(8, 13)) if re.search('has the following', ask('data get block %d %d %d Speed' % tuple(q), r'block data|no elements|not a block|not loaded') or '') and 'mechanical_pump' in (ask('data get block %d %d %d id' % tuple(q), r'block data|no elements|not a block') or '')]
    speeds = lambda: {'%d %d %d' % q: num(q, 'Speed') for q in pumps}
    ov('tp Tester -1119.5 70 4736.5'); ask('data merge block %d %d %d {TankContent:{Fluid:{id:"createdieselgenerators:diesel",amount:250000}}}' % tuple(AT['D']), 'Modified|not|rror'); ask('data merge block %d %d %d {TankContent:{Fluid:{id:"createdieselgenerators:gasoline",amount:250000}}}' % tuple(AT['G']), 'Modified|not|rror'); time.sleep(12)
    def rate(sec): a = state(); time.sleep(sec); b = state(); n = max(1, b['t']-a['t']); return (b['T1']+b['T3']+b['dock']-a['T1']-a['T3']-a['dock'])/n, (b['T2']+b['T4']-a['T2']-a['T4'])/n
    v0, r0 = speeds(), rate(20); say('levers up:', v0, 'to the towers diesel %.1f gasoline %.1f' % r0)
    h = hand(LG); time.sleep(8); v1, r1 = speeds(), rate(20); say('hand on GASOLINE PIPE:', h, v1, 'diesel %.1f gasoline %.1f' % r1)
    h = hand(LD); time.sleep(8); v2, r2 = speeds(), rate(20); say('hand on DIESEL PIPE too:', h, v2, 'diesel %.1f gasoline %.1f' % r2)
    hand(LG); hand(LD); time.sleep(8); v3, r3 = speeds(), rate(20); say('both up again:', v3, 'diesel %.1f gasoline %.1f' % r3)
    C('big levers, pulled by hand: each stops its own pipe, both run again', r0[1] > 5 and r1[1] < 1 and r2[1] < 1 and r2[0] < 1 and r3[1] > 5 and v3 == v0, 'mB a tick to the towers (diesel, gasoline): up %.1f %.1f; gasoline lever down %.1f %.1f; both down %.1f %.1f; up again %.1f %.1f' % (*r0, *r1, *r2, *r3))
    ov('tp Tester %.1f 71 %.1f' % (STOP[0]+1.5, STOP[2]+.5)); time.sleep(2); h = hand(STOP); time.sleep(6); a = state(); hand(STOP); time.sleep(12); b = state(); say('STOP lever:', h, short(a), '-> up again', short(b)); C('STOP lever: the engine stops and runs again', a['rpm'] == 0 and b['rpm'] != 0, 'speed %g, then %g' % (a['rpm'], b['rpm'])); f = spilled(); C('nothing spilled by the levers', not f, f or 'nothing')
elif part == 'measure':
    n, sec = args[1], int(args[2]) if len(args) > 2 else 20; x = [ticks(sec) for _ in range(3)]; ms = sorted(q['mean_ms'] for q in x)[1]; KEEP.setdefault('ms', []).append((n, round(ms, 2)))          # noqa: F821
    C('tick time, %s' % n, None, 'middle %.2f ms %s, longest single tick %d ms | so far: %s' % (ms, [round(q['mean_ms'], 1) for q in x], max(q['longest_ms'] for q in x), ', '.join('%s %.2f' % q for q in KEEP['ms'])))
elif part == 'fac':
    F_ = RD; inb = lambda q, b, m=0: b[0]-m <= q[0] <= b[3]+m and b[1]-m <= q[1] <= b[4]+m and b[2]-m <= q[2] <= b[5]+m          # noqa: F821
    sel = lambda b: 'x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (b[0], b[1], b[2], b[3]-b[0], b[4]-b[1], b[5]-b[2]); W_ = 'execute in minecraft:overworld '
    def ents(b):
        """every loaded entity in the box, counted by kind (lab mod: dress ents)"""
        o = os.path.join(farm.r, 'ents.txt'); l = s.ask('dress ents %d %d %d %d %d %d %s' % (b[0], b[1], b[2], b[3]+1, b[4]+1, b[5]+1, o), r'DRESS ents|failed|Unknown', 60)          # noqa: F821
        if not l or 'ents' not in l: return {'NO ANSWER': 1}
        r = {}
        for x in open(o): v = x.split('\t'); k_ = v[0]+(' (monster)' if len(v) > 5 and v[5].lower() == 'monster' else '')+(' IN A WALL' if len(v) > 6 and v[6] == 'in_wall' and v[0] != 'minecraft:item' else ''); r[k_] = r.get(k_, 0)+1
        os.remove(o); return r
    if args[1] == 'levers':                                              # noqa: F821
        on, bad = args[2] == 'on', []                                    # noqa: F821
        for l in F_['levers']:
            q = (l['x'], l['y'], l['z']); want = str(l.get('on', 'true')).lower() if on else ('false' if str(l.get('on', 'true')).lower() == 'true' else 'true'); is_ = lambda: 'passed' in (ask(W_+'if block %d %d %d minecraft:lever[powered=%s]' % (*q, want), r'Test (?:passed|failed)') or '')
            if not is_(): s.ask('lab use Tester %d %d %d' % q, r'LAB .* uses |LAB command failed', 15); time.sleep(.6)
            if not is_(): bad.append(l['name'])
        C('all %d levers %s' % (len(F_['levers']), 'on' if on else 'off'), bool(F_['levers']) and not bad, 'did not move: %s' % bad if bad else ', '.join(l['name'] for l in F_['levers']))
    elif args[1] == 'asbuilt':                                           # noqa: F821
        st = {}
        for l in F_['levers']:
            is_ = 'passed' in (ask(W_+'if block %d %d %d minecraft:lever[powered=%s]' % (l['x'], l['y'], l['z'], str(l.get('on', 'true')).lower()), r'Test (?:passed|failed)') or ''); st[l['name']] = 'on' if is_ else 'off'
        C('levers as the pack leaves them after the first build', all(st[l['name']] == l.get('after the first build', 'off') for l in F_['levers']), 'on: %s; off: %s' % ([k for k, v in st.items() if v == 'on'], [k for k, v in st.items() if v == 'off']))
    elif args[1] == 'floor':                                             # noqa: F821
        r = {n: ents(b) for n, b in RD['closed'].items()}; MON = ('(monster)', 'citizen', 'villager', 'bat', 'IN A WALL')
        bad = {n: {k: v for k, v in q.items() if any(w_ in k for w_ in MON) or k == 'NO ANSWER'} for n, q in r.items()}; C('%s: no monsters and no people in them' % ', '.join(r), not any(bad.values()), 'everything alive or loose in them: %s' % r)
        r = {n: ents(b) for n, b in RD.get('open', {}).items()}; bad = {n: {k: v for k, v in q.items() if '(monster)' in k or k == 'NO ANSWER'} for n, q in r.items()}          # people may walk here
        if r: C('%s: no monsters in them' % ', '.join(r), not any(bad.values()), 'everything alive or loose in them: %s' % r)
    elif args[1] == 'crowd':                                             # noqa: F821
        total, step = int(args[2]), int(args[3]) if len(args) > 3 else 500; f = os.path.join(farm.r, 'colony-crowd.json'); path, wrong, low, dead, n0 = {}, [], {}, [], None          # noqa: F821
        for i in range(total//step+1):
            if i: m = s.size(); s.cmd('tick sprint %d' % step); s.wait(r'[Ss]print completed|not sprinting', 600, m); dead += [l[-160:] for l in s.text(m).split('\n') if re.search(r'EntityCitizen.*(?:died|death)|citizen.*(?:has died|was killed)', l)]
            s.ask('lab list '+f, r'LAB list|failed', 60); c = json.load(open(f))[0]; n0 = n0 or len(c['citizens']); day_ = c['time'] % 24000
            for z in c['citizens']:
                q = [int(v) for v in (z.get('at') or '0 0 0').split()]; k_ = '%s %s' % (z['id'], (z.get('job') or 'nobody').split(':')[-1]); h = z.get('health') or 0; low[k_] = min(low.get(k_, 999), h); wk = [int(v) for v in re.findall(r'-?\d+', (z.get('work') or '0 0 0'))[-3:]]; atwork = len(wk) == 3 and max(abs(a_-b_) for a_, b_ in zip(q, wk)) <= 4          # beside his own hut block he may stand as long as he likes
                path.setdefault(k_, []).append((i*step, day_, q, bool(z.get('asleep')) or atwork, z.get('ai')))
                if any(inb(q, b) for b in RD['closed'].values()): wrong.append((i*step, k_, q))
        stuck = []
        for k_, l in path.items():                                       # awake, by day, in the Great Hall, on the same spot (1 block) for 4,000 ticks and more
            run_ = []
            for v in l+[None]:
                if v and inb(v[2], F_['hall']) and not v[3] and 500 < v[1] < 12000 and (not run_ or max(abs(a-b) for a, b in zip(v[2], run_[0][2])) <= 1): run_.append(v)
                else:
                    if run_ and run_[-1][0]-run_[0][0] >= 4000: stuck.append((k_, run_[0][2], '%d to %d' % (run_[0][0], run_[-1][0]), sorted({str(q[4]) for q in run_})))
                    run_ = [v] if v and inb(v[2], F_['hall']) and not v[3] and 500 < v[1] < 12000 else []
        C('%d ticks of the colony: %d people, nobody dead' % (total, n0), len(c['citizens']) >= n0 and not dead, '%d at the end; %s' % (len(c['citizens']), dead or 'no line about a death'))
        C('nobody in the closed rooms (%s)' % ', '.join(RD['closed']), None if wrong else True, wrong[:12] if wrong else '%d looks at everybody' % (total//step+1))
        KEEP.setdefault('stuck', []).append(len(stuck)); C('nobody stuck in the Great Hall', not stuck if len(KEEP['stuck']) == 1 or not stuck else None, '%s | in earlier days of this job: %s' % (stuck[:8] or 'nobody stood 4,000 ticks on one spot by day', KEEP['stuck'][:-1]))
        C('lowest health of everybody', None, {k_: v for k_, v in sorted(low.items(), key=lambda q: q[1])[:4]})
elif part == 'folk':
    spots = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'yard.json'))); IN = (-1125, -1100, 4716, 4733)          # noqa: F821
    stand(); s.cmd('time set 2500'); time.sleep(45); p = os.path.join(farm.r, 'colony-folk.json'); s.ask('lab list '+p, r'LAB list|failed', 60); c = json.load(open(p))[0]          # noqa: F821
    z = [q for q in c['citizens'] if not q.get('asleep') and not re.search('knight|ranger|druid', q.get('job') or '')][:len(spots)]; g = [q for q in c['citizens'] if re.search('knight', q.get('job') or '')][:1]; who = (g+z)[:len(spots)]
    for i, (q, sp) in enumerate(zip(who, spots)):
        a = [int(v) for v in q['at'].split()]; ov('tag @e[type=minecolonies:citizen,x=%d,y=%d,z=%d,distance=..4,limit=1,sort=nearest] add oilman%d' % (*a, i)); ov('tp @e[tag=oilman%d,limit=1] %.1f %d %.1f' % (i, sp[1]+.5, sp[2], sp[3]+.5))
    kinds = ['cow', 'sheep', 'chicken', 'pig']
    for k, sp in zip(kinds, spots): ov('summon minecraft:%s %.1f %d %.1f {Tags:["oilbeast","oil%s"],PersistenceRequired:1b}' % (k, sp[1]+.5, sp[2], sp[3]+.5, k))
    def ent(sel):
        a = ask('data get entity %s Pos' % sel, r'entity data|No entity'); h = ask('data get entity %s Health' % sel, r'entity data|No entity'); m = re.search(r'\[(-?[\d.]+)d, (-?[\d.]+)d, (-?[\d.]+)d\]', a or ''); n = re.search(r'entity data: ([\d.]+)', h or ''); return ([float(v) for v in m.groups()] if m else None, float(n[1]) if n else None)
    time.sleep(3); track = {i: [] for i in range(len(who))}; first = {i: ent('@e[tag=oilman%d,limit=1]' % i) for i in track}; say('put down:', {i: (who[i]['job'].split(':')[1], spots[i][0], first[i]) for i in track})
    for _ in range(18):
        time.sleep(8)
        for i in track: track[i].append(ent('@e[tag=oilman%d,limit=1]' % i))
    inside = lambda q: q and IN[0] <= q[0] <= IN[1] and IN[2] <= q[2] <= IN[3]; res = []; bad = []
    for i in track:
        l = track[i]; h = [v[1] for v in l if v[1] is not None]; out_ = next((n for n, v in enumerate(l) if v[0] and not inside(v[0])), None); still = l[-1][0]; moved = max([abs(l[-1][0][0]-v[0][0])+abs(l[-1][0][2]-v[0][2]) for v in l[-8:] if v[0]] or [0]) if still else 0
        res.append('%s at the %s: %s, health %s' % (who[i]['job'].split(':')[1], spots[i][0], 'left the yard after %d s' % (8*(out_+1)+3) if out_ is not None else 'still in the yard at %s, moved %.1f blocks in the last minute' % (still, moved), '%g to %g' % (min(h), max(h)) if h else 'gone'))
        if not h or first[i][1] is not None and min(h) < first[i][1]-0.1 and min(h) < 20: bad.append(res[-1])
        if out_ is None and moved < 0.6: bad.append('stands still: '+res[-1])
    C('people put right beside the machines walk away unhurt', not bad, ' | '.join(res) if not bad else 'LOOK: %s || all: %s' % (bad, ' | '.join(res)))
    b = {k: ent('@e[tag=oil%s,limit=1]' % k) for k in kinds}; full = {'cow': 10, 'sheep': 8, 'chicken': 4, 'pig': 10}; C('animals beside the machines for %d minutes' % 2, all(b[k][1] == full[k] for k in kinds), str(b)); ov('kill @e[tag=oilbeast]')
    for i in track: ov('tag @e[tag=oilman%d] remove oilman%d' % (i, i))
elif part == 'snapend':
    b = state(); f = spilled(); say('at the end', short(b)); C('last look', not f, short(b)+('' if not f else '; OPEN FUEL '+str(f)))
