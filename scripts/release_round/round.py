#!/usr/bin/env python3
"""A release round: everything that has to be tried on the lab farm before new packs go onto the real server, one line for each thing. Two folders outside of this repository come from the environment:
  export LAB_FARM=<folder of the farm's sender, with farm.sh and results/>  RELEASE_WORK=<folder for rounds/ and logs/>        (places.py; what the farm is: docs/minecolonies/LAB.md and lab/farm/sender/GUIDE.md on the branch lab-farm)

  python3 round.py base   <round>                                         once: freezes what the generators of this repository write now (power station, factory, turbolift), in the order in which the owner types the lines
  python3 round.py freeze <round> <file or folder> ... [key=value ...]    the same with files of your own: copies them into rounds/<round> and writes their sha256 down
  python3 round.py send   <round> <job> [cut=20] [base=real] [minutes=]   one run on the farm, in the background
  python3 round.py all    <round>                                         the four runs that count for an upload: a, k, e, u
  python3 round.py wait   <round>[,<round>]                               waits until a run of the round is finished and judges it (at most 9 minutes; again for the next one)
  python3 round.py judge  <round> <job>                                   the verdict of a finished run (also written into rounds/<round>/RESULTS.txt)
  python3 round.py same   <round> [kit folder]                            are the files of a kit (default: this repository) the tested bytes

<round>: small letters and digits, never used before (a frozen round is never changed: a changed file = a new round, the old results do not count).
What freeze takes: a folder that a generator has written with --ready (<name>_pack.zip, *.js, <name>_cells.json, levers.json, words.json, SHA256.txt is checked) | a data pack *.zip | a *.js server script | the folder of the building pack (with pack.json)
  | a <name>_cells.json (what the pack builds; format in land.py) | a builder's own list <name>.json (palette + cells, as scripts/factory and scripts/power write it; the later one is right where two name the same cell; blocks and machine data are checked)
  | the folder factory_lists/ with factory.json, link.json, lift.json (or these files beside factory_cells.json) when the factory's blocks change.
  keys: new="function power:start => \\[Power\\] Done; function factory:start"   lines typed after the upload, in this order; after => the words of the end (default: <name>:start of every pack given, end = Done / All is there)
        undo=turbolift,power/factory   the packs that job u takes away again, one after the other; after a / the ones for job u2 (default: all of the round that have an undo, the last one first)
        belongs=lift_hill:power,...    lists that belong to a pack of another name (default: to the first pack)
        lamps=x0,y0,z0,x1,y1,z1        a row of lamps whose light is counted now and then (the charge of a battery)
        stand=x,y,z           where the player stands while typing the new lines (default the Great Hall)
        closed.<room>=x0,y0,z0,x1,y1,z1   a room in which nobody may ever be;   open.<room>=...   a room for people, but not for monsters (the rooms of everything that stands already are there anyway: ROOMS in stand.py)
Jobs. Each one starts from the real server's files and land; first `ready` types the lines of everything that stands there (stand.py; where it stands already each just says so), then one stop, the new files in, start:
  a  an evening: vehicles weighed, new lines, 10 min, restart, 10 min, all levers on and off by hand, tick time at every step          about 40 min
  k  (k2, k3: the second, third new line) power cut `cut` seconds after the first new line, typed again, 4 min, second power cut, 4 min, everything typed once more          about 30 min
  e  a day of the colony before and a day after the new lines with all levers on, a look at everybody every 500 ticks                    about 30 min
  u  (u2: the second group of undo=) new lines, all levers on, undo while everything runs, 5 min                                                       about 20 min
  v  (v2) like u without the play; after the undo the other new lines are typed again: does each one mend what the undo took from it              about 12 min
     (v2 takes the factory away: then `planned, but not there: 113` of the turbolift is meant, its Factory cabin goes with the factory)
  p  all lines, old and new, typed one after the other without waiting                                                                about 20 min
  t  a quick trial of an unfinished pack: new lines, look, typed again, undo                                                           about 15 min
  With a b behind the job (ab, kb, eb, ub, u2b): the owner has not started the server since the last upload: the new files go up first, then the older lines and the new ones are typed on free land.
Proven on 25 Dec 2026 on the farm, sent with this program before it came into the repository: rounds z1 and z2, the round of the second upload (p2: factory 47d78d66, power station 8bffd740, turbolift b46a447b) and the
  round of the third one (p3: power station 06756584, turbolift cefa2bc0): a, kb and ub PASS, v2 as it is meant. Its verdicts on nine of those results are the same here, line for line. Since then no run has been sent with it: look at the first log before you send four.
A verdict LOOK AT n POINTS is not yet a fault: read the points. Known and wanted: chests with goods that an undo leaves and names; six chunks that the oil station keeps loaded (the farm itself then prints FAIL).
At most 4 runs at a time besides the other helpers. The farm clears saved worlds of old results after half an hour: judge soon (round.py wait does it at once).
Before the first round after an upload: farm.sh --merge-main (the farm then starts with the files of main = of the real server); newest land: farm.sh --new-real.
After an upload of a new pack: add it to STANDS, LINES and ROOMS in stand.py. Then the next round builds and checks it too."""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile
import places, stand
HERE = places.HERE; sys.dont_write_bytecode = True
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
OLD = [l for n in stand.STANDS for l in stand.LINES[n]]                  # what the owner has typed already
HALL = [-1309, 69, 4892, -1233, 94, 4967]
SIX = {(-71, 294), (-70, 294), (-69, 294), (-71, 295), (-70, 295), (-69, 295)}          # the oil station keeps these chunks loaded, on purpose

def together(folder):                                                    # one number for all files of the building pack
    k = [sha(os.path.join(r, f))+'  '+os.path.relpath(os.path.join(r, f), folder) for r, _, fs in os.walk(folder) for f in fs]; return hashlib.sha256('\n'.join(sorted(k, key=lambda q: q.split('  ')[1])).encode()).hexdigest(), len(k)

def builder(f):
    """a builder's own list (palette + cells, as scripts/factory and scripts/power write it) in the form of land.py, with the data of every machine"""
    d = json.load(open(f))
    if not (isinstance(d, dict) and 'palette' in d and 'cells' in d): return None
    loose = set(d.get('compare_only_the_block_not_the_state', [])); P = d['palette']; new = {}
    for c in d['cells']: q = P[c[3]]; b = q['state'].split('[')[0]; new[tuple(c[:3])] = [*c[:3], b if b in loose else q['state'], q.get('nbt')]
    for q in d.get('liquids', []): new[tuple(q['at'])] = [*q['at'], 'minecraft:'+q['kind'].split(':')[-1], None]
    for q in d.get('cabin', []): new.pop(tuple(q[:3]), None)
    mov = {tuple(q[:3]) for q in d['moving']} if isinstance(d.get('moving'), list) else set()
    if isinstance(d.get('pulley'), list): x, y, z = d['pulley']; mov |= {(x+i, h, z+k) for i in (-1, 0, 1) for k in (-1, 0, 1) for h in range(min(c[1] for c in d['cells']), y)}          # the shaft in which the cabin rides
    return {'about': 'made from '+f, 'new': sorted(new.values(), key=lambda q: q[:3]), 'touched': [], 'moving': sorted(mov)}

def freeze(rnd, items, keys):
    R = places.round_(rnd); assert re.fullmatch('[a-z0-9]+', rnd), 'small letters and digits only'; assert not os.path.exists(R), 'round %s is there already: take a new name' % rnd
    todo, lists, packs, levers, words = [], [], [], [], {}
    for it in items:
        it = os.path.abspath(it); assert os.path.exists(it), it
        if os.path.isdir(it) and os.path.exists(it+'/pack.json'): todo.append((it, 'style')); continue
        if os.path.isdir(it) and os.path.basename(it) == 'factory_lists': lists.append((it, 'factory_lists')); continue
        fs = sorted(glob.glob(it+'/*')) if os.path.isdir(it) else [it]; name = next((os.path.basename(f)[:-9] for f in fs if f.endswith('_pack.zip')), None)
        if os.path.isdir(it) and os.path.exists(it+'/SHA256.txt'):
            l = open(it+'/SHA256.txt').read()
            for f in fs:
                if os.path.basename(f) in l and sha(f) not in l: sys.exit('SHA256.txt in %s does not belong to %s' % (it, os.path.basename(f)))
        for f in fs:
            b = os.path.basename(f)
            if b.endswith('.zip'): todo.append((f, b))
            elif b.endswith('.js'): todo.append((f, b))
            elif b.endswith('_cells.json'): lists.append((f, b))
            elif b.endswith('.json') and b not in ('levers.json', 'words.json') and builder(f): lists.append((f, 'factory_lists/'+b if name == 'factory' and any(q.endswith('/factory_cells.json') for q in fs) else 'builder'))          # beside the factory's own list the lists that it was made of are for the machine data
            elif b == 'levers.json': levers += json.load(open(f))
            elif b == 'words.json' and name: words[name] = json.load(open(f))
    os.makedirs(R+'/up'); os.makedirs(R+'/lists'); stand.write(R+'/stand'); files = {}
    for f, n in todo:
        if n == 'style':
            with zipfile.ZipFile(R+'/up/style.zip', 'w', zipfile.ZIP_DEFLATED) as z:
                for r, _, fs in os.walk(f):
                    for q in sorted(fs): z.write(os.path.join(r, q), os.path.relpath(os.path.join(r, q), f))
            files['building pack'] = together(f)[0]; continue
        if files.get(n, sha(f)) != sha(f): sys.exit('two different files with the name %s' % n)
        shutil.copyfile(f, R+'/up/'+n); files[n] = sha(f)
        if n.endswith('.zip'):
            z = zipfile.ZipFile(f); ns = sorted({q.split('/')[1] for q in z.namelist() if re.match(r'data/[^/]+/function/start\.mcfunction', q)}); packs += [(q, any(w == 'data/%s/function/undo.mcfunction' % q for w in z.namelist())) for q in ns]
    seen = set()
    for f, n in reversed(lists):                                         # where two builders name the same cell, the list that was given later is right
        if n != 'builder': os.makedirs(os.path.dirname(R+'/lists/'+n), exist_ok=True); (shutil.copytree if os.path.isdir(f) else shutil.copyfile)(f, R+'/lists/'+n); continue
        d = builder(f); d['new'] = [q for q in d['new'] if tuple(q[:3]) not in seen]; seen |= {tuple(q[:3]) for q in d['new']}; json.dump(d, open('%s/lists/%s_cells.json' % (R, os.path.basename(f)[:-5]), 'w'))
    def line(n):
        w = words.get(n, {}); e = [v for k, v in w.items() if k.startswith(('the very last line', 'finished', 'again'))]; last = [v for k, v in w.items() if k.startswith('the very last line')]
        return 'function %s:start' % n + (' => (?:%s)' % '|'.join((last or [w.get('finished', r'\] Done')])+[v for k, v in w.items() if k.startswith('again')]) if e else '')
    known = {q.split(' => ')[0]: q for q in OLD}; new = [q.strip() for q in keys['new'].split(';')] if 'new' in keys else [line(n) if n in words else known.get('function %s:start' % n, line(n)) for n, _ in packs]; xyz = lambda v: [int(q) for q in v.split(',')]
    rooms = stand.load(R+'/stand', 'rooms.json'); lv = {(l['x'], l['y'], l['z']): l for l in stand.load(R+'/stand', 'levers.json')}; lv.update({(l['x'], l['y'], l['z']): l for l in levers})
    d = dict(round=rnd, frozen=time.strftime('%d %b %Y %H:%M UTC', time.gmtime()), files=files, old=OLD, new=new, undo=[g.split(',') for g in keys['undo'].split('/')] if 'undo' in keys else [[n for n, u in packs if u][::-1]], stand=xyz(keys.get('stand', '-1262,69,4921')), hall=HALL, levers=list(lv.values()),
             lamps=xyz(keys['lamps']) if 'lamps' in keys else rooms['lamps'], closed={**rooms['closed'], **{k[7:]: xyz(v) for k, v in keys.items() if k.startswith('closed.')}}, open={**rooms['open'], **{k[5:]: xyz(v) for k, v in keys.items() if k.startswith('open.')}})
    ln = [n[:-11] for n in os.listdir(R+'/lists') if n.endswith('_cells.json')]; own = [q for q, _ in packs]; more = dict(q.split(':') for q in keys['belongs'].split(',')) if 'belongs' in keys else {n: own[0] for n in ln if own and n not in own+stand.STANDS}; d['undolists'] = [[q for p in g for q in [p]+[n for n, o in more.items() if o == p]] for g in d['undo']]
    json.dump(d, open(R+'/round.json', 'w'), indent=1); print('round %s frozen:' % rnd); [print('  %s  %s' % (v, k)) for k, v in files.items()]; print('  typed after the upload:', new); print('  job u takes away:', d['undo'], 'with the lists', d['undolists'], '| levers:', len(d['levers']), '| lists of blocks:', sorted(os.listdir(R+'/lists')) or 'NONE: the judge will call the new blocks unexplained'); clash(rnd)

def base(rnd, keys):
    """power station, factory, turbolift as the generators write them now. The turbolift comes last: two of its cabins wait for the finished oil station and the finished factory"""
    with tempfile.TemporaryDirectory() as d:
        for n in ('power', 'factory', 'turbolift'): subprocess.run([sys.executable, '-B', os.path.join(places.ROOT, 'scripts', n, n+'_pack.py'), '--ready', os.path.join(d, n)], check=True, stdout=subprocess.DEVNULL)
        freeze(rnd, [d+'/power', d+'/factory', d+'/turbolift'], {'undo': 'turbolift,power/factory', **keys})

def clash(rnd):
    """does a pack of this round want another block than somebody else at the same place (what stands already included)"""
    import land
    P, seen, out = land.load(rnd), {}, {}; mine = {f[:-len('_cells.json')] for f in os.listdir(places.round_(rnd, 'lists')) if f.endswith('_cells.json')}
    for n, p in P.items():
        for c, w in p['new'].items():
            for m, v in seen.get(c, []):
                if {n, m} & mine and land.one(v) != land.one(w) and c not in p['moving'] and c not in P[m]['moving']: out.setdefault((m, n), []).append((c, v.split('[')[0], w.split('[')[0]))
            seen.setdefault(c, []).append((n, w))
    for k in [k for k, q in out.items() if stand.MEANT.get(tuple(sorted(k))) == len(q)]: print('  meant: %s and %s want different blocks at %d places (stand.py, MEANT)' % (*sorted(k), len(out.pop(k))))
    for (m, n), q in out.items(): x = list(zip(*[c for c, _, _ in q])); print('  !! CLASH: %s and %s want different blocks at %d places, x %d..%d y %d..%d z %d..%d, e.g. %s' % (m, n, len(q), min(x[0]), max(x[0]), min(x[1]), max(x[1]), min(x[2]), max(x[2]), q[:3]))
    if not out: print('  no other two lists want different blocks at one place')

def steps(rnd, job, cut):
    d = stand.load(places.round_(rnd), 'round.json'); free = job.endswith('b'); job = job.rstrip('b'); num = int(job[1:] or 1); job = job[0]; LP = ['run driver.py lamps'] if d.get('lamps') else []; X = 'run driver.py '; HP = 'tp -1079.5 70 4890.5'; ST = 'tp %d %d %d' % tuple(d['stand']); SV = 'console save-all flush => Saved the game'; first = d['new'][num-1 if job == 'k' else 0]
    pre = [X+'cars', X+'calm', HP, X+'ready', SV]; up = [X+'upload', X+'calm', HP]; end = [HP, X+'cars', X+'snapend', 'colony']
    old = pre; pre, up = ([X+'cars']+up+[X+'ready older', SV], []) if free else (pre, up)          # ...b = the owner starts the server only after the upload: free land, the old lines and the new ones are typed with the new files
    return {'a': (110, (pre if free else pre+[X+'measure before_the_new_files']+up)+[X+'measure the_older_things_stand', ST, X+'new', SV, X+'measure new_things_built', X+'fac floor', *LP, X+'play 600', *LP, HP, X+'cars', 'restart', X+'play 600', *LP, X+'new again', ST, X+'fac levers on', 'wait 60', X+'measure all_levers_on', X+'fac floor', X+'fac levers off', 'wait 20', X+'measure all_levers_off']+end),
            'k': (90, pre+up+[ST, *d['new'][:num-1], 'crash %s %s' % (cut, first), X+'new', SV, X+'play 240', 'crash', X+'play 240', X+'fac floor', X+'new again', X+'ready']+end),
            'e': (100, pre+up+[X+'fac crowd 24000 500', ST, X+'new', X+'fac levers on', 'wait 30', X+'fac crowd 24000 500', X+'fac floor', X+'measure all_levers_on', X+'fac levers off', 'wait 20', X+'measure all_levers_off']+end),
            'u': (70, pre+up+[ST, X+'new', X+'fac levers on', 'wait 120', X+'undo %d' % num, SV, X+'play 300', X+'fac floor']+end),
            'v': (50, pre+up+[ST, X+'new', X+'undo %d' % num]+[q for q in d['new'] if not any(' %s:start' % n in q for g in d['undo'][num-1:num] for n in g)]+[X+'fac floor', HP, X+'cars', 'colony']),
            'p': (70, [X+'cars', X+'upload', X+'calm', HP]+[X+'together', SV, X+'play 300', 'restart', X+'play 120', X+'new again', X+'fac floor']+end),
            't': (50, pre+up+[ST, X+'new', X+'fac floor', X+'new again', X+'undo %d' % num, HP, X+'cars', 'colony'])}[job]

def send(rnd, job, keys):
    m, st = steps(rnd, job, keys.get('cut', '20')); n = 'rel-%s-%s' % (rnd, job); R = places.round_(rnd); os.makedirs(places.work('logs'), exist_ok=True); log = open(places.work('logs', n+'.log'), 'w')
    a = [places.farm('farm.sh'), n, '--base', keys.get('base', 'real'), '--stand=-1079.5,70,4890.5', '--file', HERE+'/driver.py', '--file', R+'/round.json', '--file', HERE+'/yard.json', '--file', R+'/up', '--minutes', str(keys.get('minutes', m)), '--', *st]
    subprocess.Popen(a, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True); print('sent %s; log %s' % (n, log.name))

def judge(rnd, job):
    import data, land
    n = 'rel-%s-%s' % (rnd, job); d = json.load(open(places.round_(rnd, 'round.json'))); F = places.result(n); r = json.load(open(F+'/result.json')); con = open(F+'/console.txt', errors='replace').read(); bad, note = [], []; g = d['undolists']; gone = [] if job[0] not in 'utv' or not g else g if isinstance(g[0], str) else g[int(job[1:].rstrip('b') or 1)-1]
    print('=== %s: %s min on %s; start land %s' % (n, r.get('minutes'), r.get('machine'), (r.get('base') or {}).get('name'))); have = {}
    for q, w, t in r['checks']:
        if q.startswith('ON THE SERVER, '): have[q[15:]] = t.strip(); continue
        if q == 'no chunk stays forced':
            c = {tuple(map(int, v)) for v in re.findall(r'\[(-?\d+), (-?\d+)\]', t)}; (note if c in (set(), SIX) else bad).append('chunks kept loaded: %s' % ('exactly the six of the oil station' if c == SIX else sorted(c) or 'none')); continue
        if w == 'FAIL': bad.append('%s: %s' % (q, t[:400]))
        if re.search(r'play:|reserve|lever|vehicle|closed|room|monster|stuck|tick time|ticks of the colony|lowest|undo|typed again|each finishes|last look', q): print('  %s %s: %s' % (w, q, t[:300]))
    bad += ['CHECKSUM of %s on the server: %s, frozen %s' % (k, have.get(k), v) for k, v in d['files'].items() if have.get(k) != v]; note.append('files on the server = round %s: %s' % (rnd, not any('CHECKSUM' in q for q in bad))); sec = lambda q: sum(int(v)*f for v, f in zip(q.split(':'), (3600, 60, 1)))
    for t in r.get('typed', []):
        k = t.get('tick') or {}; ch = t.get('chat') or []; l = '%s: %.1f s, longest tick %s ms' % (t['command'], t['seconds'], k.get('longest_ms')); note.append(l); said = ' '.join(q[1] for q in ch)
        q = re.findall(r'\[[A-Z][a-z]+\] [^\[]*(?:not laid|not built|no cabin yet|not complete|Not finished)[^\[]*', said); bad += ['%s said: %s' % (t['command'], w[:260]) for w in q]
        if re.search(r'\] (?:PROBLEM|STOPPED)', said): bad.append('%s said: %s' % (t['command'], said[-300:]))
        if (k.get('longest_ms') or 0) > 250:                              # the game saves everything at every 6000th tick; colony_base.js looks at everything at tick 900
            w = [(int(m), int(q)) for h, m, q in re.findall(r'\[(\d\d:\d\d:\d\d)\][^\n]*LONGTICK (\d+) ms \(server tick (\d+)\)', con) if ch and sec(ch[0][0])-1 <= sec(h) <= sec(ch[0][0])+t['seconds']+3 and int(m) > 250]
            (note if w and all(q % 6000 == 0 or q == 900 for _, q in w) else bad).append('tick over 250 ms in %s: %s' % (t['command'], ['%d ms at server tick %d' % q for q in w] or k.get('longest_ms')))
    f, P = land.check(n, rnd, gone); bad += f; bad += data.check(n, rnd, P, gone); p = re.split(r'===== start (\d+) =====\n', con); s = {int(p[i]): p[i+1] for i in range(1, len(p)-1, 2)}
    kind = lambda q: re.sub(r'[0-9a-f]{8,}|[0-9]+', '#', '%s %s' % q)[:170]; E = re.compile(r'\] \[[^\]]*/(?:ERROR|FATAL)\] \[([^\]]*)\]: (.*)'); first = {kind(q) for q in E.findall(s.get(1, ''))}; more = sorted({kind(q) for k, v in s.items() if k > 1 for q in E.findall(v)}-first)
    note.append('new kinds of ERROR lines after the first start: %s' % (more[:6] or 'none')); print('NOTES'); [print('  ', q) for q in note]; v = 'PASS' if not bad else 'LOOK AT %d POINTS' % len(bad); print('VERDICT %s: %s' % (n, v)); [print('  !!', q[:600]) for q in bad]
    open(places.round_(rnd, 'RESULTS.txt'), 'a').write('%s  %s: %s%s\n' % (time.strftime('%d %b %H:%M', time.gmtime()), n, v, ''.join('\n     !! '+q[:300] for q in bad)))

def wait(rnd):
    t = time.time()
    while time.time()-t < 540:
        for f in [q for r in rnd.split(',') for q in sorted(glob.glob(places.work('logs', 'rel-%s-*.log' % r)))]:
            x = open(f).read()
            if not os.path.exists(f+'.judged') and re.search(r'(?m)^files: |refused|cancelled|no result|timed out', x):
                open(f+'.judged', 'w').close(); time.sleep(2); print('FINISHED', f)
                if re.search(r'(?m)^files: ', x) and os.path.exists(places.result(os.path.basename(f)[:-4], 'result.json')): judge(*f[:-4].split('-')[-2:])
                else: print(x[-800:])
                return
        time.sleep(5)
    print('nothing new after 9 minutes; the last lines:'); [print('  ', open(f).read().strip().split('\n')[-1][:110]) for r in rnd.split(',') for f in sorted(glob.glob(places.work('logs', 'rel-%s-*.log' % r))) if not os.path.exists(f+'.judged')]

def same(rnd, kit=places.ROOT):
    d = json.load(open(places.round_(rnd, 'round.json')))
    for n, v in d['files'].items():
        h = together(kit+'/pack/us-military-base/dist/US Military Base')[0] if n == 'building pack' else next((sha(kit+p+n) for p in ('/pack/datapacks/', '/pack/basekit/') if os.path.exists(kit+p+n)), None); print('%-22s %s' % (n, 'the tested bytes' if h == v else 'DIFFERENT: %s, tested %s' % (h, v)))

if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if not re.match(r'[a-z][\w. ]*=', q)]; keys = dict(q.split('=', 1) for q in sys.argv[1:] if re.match(r'[a-z][\w. ]*=', q))
    if len(a) < 2: print(__doc__)
    elif a[0] == 'base': base(a[1], keys)
    elif a[0] == 'freeze': freeze(a[1], a[2:], keys)
    elif a[0] == 'send': [send(a[1], j, keys) or time.sleep(3) for j in a[2:]]
    elif a[0] == 'all': [send(a[1], j, keys) or time.sleep(3) for j in 'akeu']          # k2, u2 ...: with `send`
    elif a[0] == 'judge': judge(a[1], a[2])
    elif a[0] == 'wait': wait(a[1])
    elif a[0] == 'same': same(*a[1:3])
    else: print(__doc__)
