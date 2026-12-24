#!/usr/bin/env python3
"""A whole colony lives in the pack: every building on its plot, people in every job, several days.

  python3 town.py up [level]              empty world to a full town: buildings, 151 people, animals, trees, full warehouse (a minute)
  python3 town.py routes <tag>            every way between the buildings and inside them, by the mod's own search, and whether a body fits
  python3 town.py days <n> <ticks/s>      half-day steps with a report after each (runs/h1.json, w1.json, o1.json, ...)
  python3 town.py look <n>                after `days`: what people miss, where they get stuck, what each trade got done in half day n
  python3 town.py busy [level]            `up` with endless supplies and three orders for every workshop
  python3 town.py calm [level]            `up`, `routes`, then how often somebody counts as stuck at 20 and at 400 ticks a second

Needs a lab (README.md, `setup.py`) with nothing else running on it: `up` deletes its world. The lab is $MC_LAB or ~/mc-lab, the pack is
$USMB_PACK or pack/us-military-base of this repository, built (`src/build.py`, `src/pack.py`) and with its requirements.txt installed.
Results go to <lab>/town/. The commands it uses are `lab town ...` (harness: TownCmds, WorkCmds, RouteCmds, StepFit).
"""
import collections, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.environ.get('MC_LAB', os.path.expanduser('~/mc-lab')))
PACK = os.path.abspath(os.environ.get('USMB_PACK') or HERE+'/../../../../../pack/us-military-base')
RUN = LAB+'/town'
sys.path[:0] = [LAB, PACK+'/src']
import labctl                                                             # noqa: E402
X, Y, Z = 8, 61, 8                                                        # where the commander stands: the middle of the town
PENS = (('cowboy', 'cow', 6), ('shepherd', 'sheep', 6), ('swineherder', 'pig', 6), ('chickenherder', 'chicken', 8), ('rabbithutch', 'rabbit', 6))
FOOD = dict(steak_dinner=256, schnitzel=256, hand_pie=128, muffin=128)

def lab(cmd, timeout=120):
    r = labctl.cmd('lab '+cmd, timeout=timeout); print(r[:400], flush=True); return r
def raw(cmd, wait=0.3):
    """a vanilla command has no answer line of its own, so show what the console printed"""
    o = labctl._size(); labctl.send(cmd); time.sleep(wait); return labctl._read_from(o)[0]
def load(name): return json.load(open(f'{RUN}/{name}.json'))
def run_as(function, wait=1.5): return raw('execute as Commander at Commander run function '+function, wait)

# ---- where everything stands
def plots(level):
    """[{path, rot, hut, min, max, pens}] in world coordinates; pens = fenced open ground, for the animals"""
    import testtown as t
    from bp import load as read
    from paths import OUT
    out, (W, D) = t.layout(level); cx, cz = W//2, D//2; res = []
    fence = lambda k: k.endswith(('_fence', '_wall', '_fence_gate', '_bars', '_pane'))
    soil = ('grass_block', 'dirt', 'coarse_dirt', 'sand', 'moss_block', 'podzol', 'hay_block')
    for p, x, z, r in out:
        if p.startswith('infrastructure/roads'): continue
        ax, ay, az = t.anchor(p, x, z, r); hut = [X+ax-cx, Y+ay-1, Z+az-cz]
        n, (w, h, d), b = read(f'{OUT}/{p}.blueprint'); a, g = t.info(p)[1:3]; pal = [str(q['Name']).split(':')[1] for q in n['palette']]
        def world(c):
            dx, dy, dz = (c[i]-a[i] for i in range(3))
            for _ in range(r): dx, dz = -dz, dx
            return [hut[0]+dx, hut[1]+dy, hut[2]+dz]
        y = g+1; at = lambda x, yy, z: pal[int(b[yy, z, x])]; seen = set(); pens = []
        free = lambda x, z: at(x, y, z) in ('air', 'blocksubstitution', 'short_grass') or at(x, y, z).endswith(('carpet', 'torch'))
        for s in ((i, j) for i in range(w) for j in range(d)):
            if s in seen or not free(*s): continue
            cells = []; todo = [s]; seen.add(s); edge = False; fences = 0
            while todo:
                i, j = todo.pop(); cells.append((i, j))
                for e in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                    if not (0 <= e[0] < w and 0 <= e[1] < d): edge = True
                    elif e not in seen and free(*e): seen.add(e); todo.append(e)
                    elif e not in seen and fence(at(e[0], y, e[1])): fences += 1
            if not edge and len(cells) >= 9 and fences >= 6:
                pens.append((len(cells), sum(at(i, y-1, j) in soil for i, j in cells), [world((i, y, j)) for i, j in sorted(cells)[len(cells)//4::max(1, len(cells)//4)]][:4]))
        ends = [world((0, 0, 0)), world((w-1, h-1, d-1))]
        res.append(dict(path=p, rot=r, hut=hut, min=[min(i) for i in zip(*ends)], max=[max(i) for i in zip(*ends)], pens=sorted(pens, reverse=True)))
    return res
def tree_spots(P, near=(-29, 33)):
    """free ground for the forester, 6 apart and 3 away from every lot"""
    used = {(i, j) for q in P for i in range(q['min'][0]-3, q['max'][0]+4) for j in range(q['min'][2]-3, q['max'][2]+4)}; out = []
    import testtown as t
    for p, x, z, r in t.layout(5)[0]:
        if not p.startswith('infrastructure/roads'): continue
        (w, _, d), _, _ = t.info(p); w, d = (w, d) if r % 2 == 0 else (d, w); W, D = t.layout(5)[1]
        used |= {(i, j) for i in range(x-W//2+X-3, x-W//2+X+w+3) for j in range(z-D//2+Z-3, z-D//2+Z+d+3)}
    for i in range(near[0]-45, near[0]+46):
        for j in range(near[1]-45, near[1]+46):
            if (i, j) not in used and all(abs(i-a) >= 6 or abs(j-b) >= 6 for a, b in out): out.append((i, j))
    return out

# ---- from nothing to a living town
def prepare():
    if labctl.running(): labctl.stop()
    for d in ('world', 'blueprints'): shutil.rmtree(f'{labctl.SRV}/{d}', ignore_errors=True)
    dist = PACK+'/dist/US Military Base'; shutil.copytree(dist, labctl.SRV+'/blueprints/US Military Base'); os.makedirs(labctl.SRV+'/world/datapacks')
    subprocess.run([sys.executable, 'src/testtown.py', labctl.SRV+'/world/datapacks/usmb-test-town.zip'], cwd=PACK, check=True, stdout=subprocess.DEVNULL)
    print('boot', round(labctl.start()), 's')
def up(level='5', supplied=False):
    t0 = time.time(); prepare()
    for g in ('doDaylightCycle true', f'randomTickSpeed {30 if supplied else 3}', 'doWeatherCycle false', 'doMobSpawning true', 'commandModificationBlockLimit 1000000'): raw('gamerule '+g, .1)
    for a, b in ((-116, -1), (0, 116)): raw(f'forceload add {X-150} {Z+a} {X+150} {Z+b}', 1.5)
    lab(f'town player Commander {X} {Y} {Z}'); run_as('usmb:1_start', 1); lab('wait'); lab('ticks 20')
    P = plots(int(level)); json.dump(P, open(RUN+'/plots.json', 'w')); H = collections.defaultdict(list)
    for q in P: H[q['path'].split('/')[-1].rstrip('0123456789')].append(q)
    import testtown as t
    first = t.commands(5, only=('townhall',))[0][0].split()[2:5]; hall = [o+int(a[1:] or 0) for o, a in zip((X, Y, Z), first)]
    lab('town found %d %d %d' % tuple(hall)); run_as('usmb:2_claim {id:1}'); run_as('usmb:3_town'+level, 1); lab('wait', 300); lab('ticks 40')
    lab('town paths'); lab('town research')
    if not supplied:
        shutil.copyfile(HERE+'/goods.txt', RUN+'/goods.txt'); lab('town stock %d %d %d %s/goods.txt' % (*H['warehouse'][0]['hut'], RUN))
    open(RUN+'/food.txt', 'w').write('\n'.join(f'minecolonies:{k} {n}' for k, n in FOOD.items())+'\nminecraft:bread 128\nminecraft:coal 128')
    lab('town stock %d %d %d %s/food.txt' % (*H['cook'][0]['hut'], RUN)); lab('town seeds minecraft:wheat_seeds minecraft:carrot minecraft:potato minecraft:beetroot_seeds')
    beasts = []
    for hut, mob, k in PENS:
        for q in H[hut]:
            cells = [c for pen in q['pens'][:3 if hut == 'rabbithutch' else 1] for c in pen[2]]
            beasts += [(mob, cells[i % len(cells)], '') for i in range(k if cells else 0)]
    for q in H['beekeeper']:
        cells = q['pens'][0][2] if q['pens'] else [q['hut']]; beasts += [('bee', [c[0], c[1]+3, c[2]], '') for c in (cells[i % len(cells)] for i in range(6))]
    for q in H['stable']: beasts += [('horse', [q['hut'][0]-6+i, q['hut'][1], q['hut'][2]-8], ' {Tame:1b}') for i in range(4)]
    for mob, (x, y, z), tag in beasts: labctl.send(f'summon minecraft:{mob} {x+.5} {y} {z+.5}{tag}')
    trees = tree_spots(P)[:40]
    for i, (x, z) in enumerate(trees): labctl.send(f'place feature minecraft:{("oak", "spruce", "birch")[i % 3]} {x} {Y} {z}')
    for i in range(6): run_as('usmb:4_people {id:1}', .4)
    lab('town children 8'); lab(f'town player Commander {X+20} {Y+20} {Z+20}'); lab('town watch start'); lab('ticks 100'); lab(f'town people {RUN}/up.json')
    print(f'level {level}: {len(P)} buildings, {len(beasts)} animals, {len(trees)} trees, up in {time.time()-t0:.0f} s')

# ---- time goes by
def step(ticks, rate, tag):
    raw(f'tick rate {rate}'); t = time.time(); lab(f'ticks {ticks}', 900); dt = time.time()-t; raw('tick rate 20'); lab(f'town people {RUN}/{tag}.json')
    p = load(tag); C = p['citizens']; count = lambda f: dict(collections.Counter(f(q) for q in C).most_common(30))
    print(f'{ticks/dt:.0f} ticks a second | day {p["colony_day"]} time {p["day_time"]} happiness {p["happiness"]:.1f} | homes {sum(q["home"] is not None for q in C)} of {len(C)}',
          f'| sick {sum(q["sick"] for q in C)} | hungry {sum(q["saturation"] < 5 for q in C)}')
    print('jobs', count(lambda q: q['job'])); print('doing', count(lambda q: q.get('ai')))
    print('stuck now', [(q['id'], q['job'], q['pos'], q['going_to'], q['stuck']) for q in C if q.get('stuck', -5) >= 1])
def days(n, rate):
    for i in range(1, int(float(n)*2)+1):
        print(f'--- half day {i}'); step(12000, rate, f'h{i}'); lab(f'town watched {RUN}/w{i}.json'); lab(f'town orderstate {RUN}/o{i}.json')
def busy(level='5'):
    up(level, True); step(1500, 100, 's0'); lab('town prep 8'); lab('town supply on'); lab('town orders 3'); lab('ticks 100'); lab(f'town orderstate {RUN}/o0.json')

# ---- questions
def routes(tag):
    lab(f'town player Commander {X+20} {Y+20} {Z+20}'); lab('ticks 60'); lab(f'town routes 1 {RUN}/routes_{tag}.json', 300); lab(f'town spots {RUN}/spots_{tag}.json', 300)
    for w in ('routes', 'spots'):
        r = load(f'{w}_{tag}'); bad = [q for q in r['rows'] if q['result'] != 'ok']; tight = [q for q in r['tight'] if not (q['why'].startswith('no room') and 'blockhut' in q['why'])]
        print('==', w, {k: v for k, v in r.items() if k not in ('rows', 'tight', 'kinds')}, '| not reached', len(bad), '(fires on chimneys are normal) | too tight for a body', len(tight))
        for q in bad[:40]: print('  ', q['from'], '->', q['to'], q['result'], q['ends'][-2:])
        for q in sorted(tight, key=lambda q: -q['uses'])[:40]: print('  ', q['uses'], q['step'], q['why'][:300])
def calm(level='5'):
    up(level); routes('calm'+level); step(4000, 400, 'warm')
    for tag, rate in (('slow', 20), ('fast', 400)):
        lab('town watch start'); step(6000, rate, 'c_'+tag); lab(f'town watched {RUN}/calm_{tag}.json'); r = load('calm_'+tag); by = collections.Counter()
        for q in r['stuck']: by[q['max_level']] += q['times']
        print('==', tag, 'counted as stuck', sum(by.values()), 'times, by highest level', dict(sorted(by.items())), '| teleported', len(r['teleports']), '| hurt', len(r['hurt']))
        for q in sorted(r['stuck'], key=lambda q: -q['max_level'])[:8]+r['teleports'][:6]: print('  ', q)
def look(n):
    p, w, P = load(f'h{n}'), load(f'w{n}'), load('plots'); C = p['citizens']; wants, says, done = (collections.defaultdict(collections.Counter) for _ in range(3)); st = collections.Counter()
    def where(x, y, z):
        return next((q['path'].split('/')[-1] for q in P if q['min'][0] <= x <= q['max'][0] and q['min'][2] <= z <= q['max'][2]), 'street')
    for q in C:
        for t in q.get('wants') or []: wants[str(q['job'])][str(t)[:90]] += 1
        for t in q.get('says') or []: says[str(t)[:110]][q['job']] += 1
    for q in w['stuck']: st[where(*q['pos'])] += q.get('times', 1)
    for b in p['buildings']:
        for k, v in (b.get('done') or {}).items(): done[b['at'][3]][re.sub(r'com\.minecolonies\.core(mod)?\.gui\.townhall\.stats\.', '', k)[:60]] += v
    print('WAITING FOR'); [print('  ', j, dict(c.most_common(6))) for j, c in sorted(wants.items())]
    print('SAYING'); [print('  ', sum(c.values()), t, dict(c.most_common(5))) for t, c in sorted(says.items(), key=lambda i: -sum(i[1].values()))[:25]]
    print('COUNTED AS STUCK AT', dict(st.most_common(20)), '| hurt', w['hurt'][:12], '| teleported', w['teleports'][:5])
    print('FREE TIME (looks at all people, twice a second)', w.get('free_time'))
    print('DONE'); [print('  ', b, dict(c.most_common(7))) for b, c in sorted(done.items())]
    print('   nothing yet:', sorted({b['at'][3] for b in p['buildings']}-set(done)))

if __name__ == '__main__':
    todo = dict(up=up, routes=routes, days=days, look=look, busy=busy, calm=calm)
    if len(sys.argv) < 2 or sys.argv[1] not in todo: sys.exit(__doc__)
    os.makedirs(RUN, exist_ok=True); todo[sys.argv[1]](*sys.argv[2:])
