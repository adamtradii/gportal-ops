"""oil_run1.py: driver for the farm (all 364 mods, finished base): the machine core of FACTS (pumpjack + refinery + tanks + engine) pasted by command, does it start by itself, what does it make, what does it cost,
does it go on after a clean stop and after a power cut, does a pipe down to the real bedrock work. Six plants stand in the sky over the meadow north of the airfield, so nothing of the base is touched."""
import re, time
s = farm.srv                                                             # noqa: F821
P, A, Y, X0, Z0 = 'US Military Base', 'TankContent.Fluid.amount', 150, -1112, 4600
ALL = ['NONE', 'R90', 'R180', 'R270', 'MIR_NONE', 'MIR_R90']
SITE = [(X0+48*(i % 3), Y, Z0+48*(i//3), rm) for i, rm in enumerate(ALL)]
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def ask(c, p, t=10): return s.ask(c, p, t)
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def turn(rm, q):
    x, y, z = q
    if rm.startswith('MIR_'): x = -x; rm = rm[4:]
    return {'NONE': (x, y, z), 'R90': (-z, y, x), 'R180': (-x, y, -z), 'R270': (z, y, -x)}[rm]
def at(p, q): t = turn(p[3], q); return [p[k]+t[k] for k in range(3)]
def val(q, path):
    r = ask('data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block'); m = re.search(r'block data: (.*)', r or ''); return m.group(1).strip() if m else None
def num(q, path): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else 0.0
def ctl(p, l, w=3): g = [at(p, (l[0]+i, l[1], l[2]+j)) for i in (0, w-1) for j in (0, w-1)]; return [min(q[0] for q in g), g[0][1], min(q[2] for q in g)]
def state(p):
    r = {'t': gt(), 'hole': num(at(p, (0, 0, 4)), 'Tanks[0].'+A)}
    for n, l in (('crude', (0, 0, 6)), ('L2', (0, 1, 6)), ('L3', (0, 2, 6)), ('D', (4, 0, 0)), ('G', (4, 0, 4))): r[n] = num(ctl(p, l), A)
    r['flare'] = num(at(p, (5, 7, 8)), A); r['engine'] = num(at(p, (0, 0, -6)), A); r['rpm'] = num(at(p, (0, 0, -5)), 'Speed'); return r
def rates(sites, sec):
    a = [state(p) for p in sites]; time.sleep(sec); b = [state(p) for p in sites]; out = []
    for p, x, y in zip(sites, a, b):
        n = max(1, y['t']-x['t']); d, g = (y['D']+y['L2']-x['D']-x['L2'])/n, (y['G']+y['L3']-x['G']-x['L3'])/n; out.append((d, g))
        say('%-9s %d ticks: diesel %+.2f, gasoline %+.2f mB a tick | now %s' % (p[3], n, d, g, ' '.join('%s=%g' % (k, v) for k, v in y.items() if k != 't')))
    return out
def tick(sec, n=3):
    farm.ticks(); out = []                                               # noqa: F821
    for _ in range(n): time.sleep(sec); k = farm.ticks(); out.append(k.get('mean_ms', 0)); say('   ', k)         # noqa: F821
    return sorted(out)[len(out)//2], out
def paste(p, f): return ask('structurize paste %d %d %d "%s" "decorations.oiltest.%s" %s true Tester' % (p[0], p[1], p[2], P, f, p[3]), r'uccess|FAIL|no such|nknown|rror|ncorrect', 60)
def here(): s.cmd('execute in minecraft:overworld run tp Tester %d %d %d' % (X0+48, Y+20, Z0+24)); s.cmd('effect give Tester minecraft:slow_falling infinite 0 true', 'gamemode creative Tester'); s.cmd('lab as Tester setblock ~ ~-1 ~ minecraft:glass')
def log(): return [l.split(']: ')[-1][:160] for l in s.text().split('\n') if '[Oil]' in l]

here(); time.sleep(60)
base1, _ = tick(30); say('A no plant: %.2f ms' % base1)
for p in SITE:
    for q in ((0, 0, 4),): w = at(p, q); s.cmd('execute in minecraft:overworld positioned %d %d %d run cdg oil set infinity' % tuple(w)); s.cmd('execute in minecraft:overworld positioned %d %d %d run cdg oil set infinity' % (w[0]-1, w[1], w[2]))
m = s.size(); t = time.time()
for p in SITE: say('paste', p[3], (paste(p, 's3') or 'no answer').strip()[-100:])
time.sleep(20); say('the script:', log())
runs = sum('pumpjack' in l and 'runs' in l for l in log())
farm.check('six plants pasted in six directions start by themselves', runs >= 6, '%d of 6 run after %d s; %s' % (runs, time.time()-t, log()))          # noqa: F821
time.sleep(40); r = rates(SITE, 60)
farm.check('all six make diesel and gasoline', all(d > 9 and g > 9 for d, g in r), 'mB a tick: '+', '.join('%.1f/%.1f' % q for q in r))          # noqa: F821
with6, _ = tick(30); say('B six plants run: %.2f ms' % with6)
s.cmd('save-all flush'); s.wait('Saved the game', 200, s.size()-200); time.sleep(5)
farm.again('stop'); here(); time.sleep(45); r = rates(SITE, 40)          # noqa: F821
farm.check('after a clean stop all six go on', all(d > 9 and g > 9 for d, g in r), 'mB a tick: '+', '.join('%.1f/%.1f' % q for q in r))          # noqa: F821
s.cmd('save-all flush'); s.wait('Saved the game', 200, s.size()-200); time.sleep(20)
farm.again('crash'); here(); time.sleep(45); r = rates(SITE, 40)          # noqa: F821
farm.check('after a power cut all six go on', all(d > 9 and g > 9 for d, g in r), 'mB a tick: '+', '.join('%.1f/%.1f' % q for q in r))          # noqa: F821
with6b, _ = tick(30); say('B2 six plants run: %.2f ms' % with6b)
# one of them loses its engine fuel and its diesel: does it start again when diesel comes
p = SITE[0]
for q in (ctl(p, (4, 0, 0)), at(p, (0, 0, -6))): s.cmd('data modify block %d %d %d %s set value 1' % (*q, A))
for z in range(-6, 0): q = at(p, (4, 0, z)); s.cmd('data remove block %d %d %d fluid' % tuple(q))
time.sleep(30); say('dry:', state(p))
# tower looks
for l in ((0, 0, 6), (1, 1, 7), (2, 2, 8)): q = at(p, l); say('tower', l, [st for st in ('bottom=true,top=false', 'bottom=false,top=false', 'bottom=false,top=true', 'bottom=true,top=true') if ask('execute if block %d %d %d createdieselgenerators:distillation_tank[%s] run time query daytime' % (*q, st), 'The time is', 1)])
# all six away: the time without them again
for p in SITE:
    a, b = at(p, (-1, -2, -6)), at(p, (6, 7, 8)); s.cmd('fill %d %d %d %d %d %d minecraft:air' % (*[min(a[i], b[i]) for i in range(3)], *[max(a[i], b[i]) for i in range(3)]))
s.cmd('kill @e[type=create:stationary_contraption,x=%d,y=%d,z=%d,distance=..200]' % (X0+48, Y, Z0+24)); s.cmd('kill @e[type=item]'); time.sleep(20)
base2, _ = tick(30); say('A2 no plant: %.2f ms' % base2)
cost = ((with6+with6b)/2-(base1+base2)/2)/6
farm.check('cost of one running plant', cost < 1, '%.2f ms a tick each (without %.2f and %.2f, with six %.2f and %.2f)' % (cost, base1, base2, with6, with6b))          # noqa: F821
# a pumpjack on the meadow with a pipe down to the real bedrock, laid by command
x, z = -1112, 4728
s.cmd('execute in minecraft:overworld run tp Tester %d 90 %d' % (x-6, z)); time.sleep(10)
floor = next((y for y in range(-55, -65, -1) if ask('execute in minecraft:overworld if block %d %d %d minecraft:bedrock run time query daytime' % (x, y, z), 'The time is', .6)), None)
say('highest bedrock under the well: y', floor)
q = (x, 73, z-4, 'NONE'); say(paste(q, 'jdeep'))
s.cmd('execute in minecraft:overworld run fill %d %d %d %d %d %d create:encased_fluid_pipe[down=true,up=true,north=false,south=false,east=false,west=false]' % (x, 72, z, x, floor+1, z)); time.sleep(15)
h = num((x, 73, z), 'Tanks[0].'+A); farm.check('a pipe down to the real bedrock (y %s), laid by one fill command' % floor, h > 0, '%d mB in the hole after 15 s' % h)          # noqa: F821
