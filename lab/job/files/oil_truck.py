"""oil_truck.py : release test (f): the tanker truck is filled at the dock while the oil station delivers into the same towers.
Uses the hands of the fuel team's driver fueltest.py (levers, valve, keys, coal), which lies beside this file. Before it: fuel:start, fuel:dock, oil:start."""
import json, os, re, time
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, 'fueltest.py')).read(); src = src[:src.index('\nPARTS = ')]
G = {'farm': farm, 'args': [], '__file__': os.path.join(HERE, 'fueltest.py'), '__name__': 'fueltest'}; exec(compile(src, 'fueltest.py', 'exec'), G)          # noqa: F821
s = farm.srv; C = farm.check                                             # noqa: F821
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
A = 'TankContent.Fluid.amount'
def num(q, path=A): l = s.ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded', 10) or ''; m = re.search(r'block data: (-?[\d.]+)', l); return float(m.group(1)) if m else 0.0
D, Gt, OWN, ENG = (-1122, 70, 4725), (-1122, 70, 4719), (-1111, 72, 4721), (-1110, 70, 4722)
def put(q, mb): s.ask('execute in minecraft:overworld run data modify block %d %d %d %s set value %d' % (*q, A, mb), 'Modified|not|rror', 10)
def plant(): return {'D': num(D), 'G': num(Gt), 'own': num(OWN), 'engine': num(ENG)}
def both(tag): q = G['state'](tag); p = plant(); say('[%s]' % tag, G['short'](q), '| station', p); return q, p
def cars():
    """every vehicle of the land: where it stands (fuellab: where ANY names the assemblers and the middle of their vehicles)"""
    l = G['lab']('where ANY', 'where'); return sorted({tuple(round(float(v), 1) for v in q) for q in re.findall(r'of the vehicle at (-?[\d.]+) (-?[\d.]+) (-?[\d.]+)', l)})
s.cmd('gamerule doDaylightCycle false', 'time set noon', 'execute in minecraft:overworld run tp Tester -1079.5 70 4890.5'); time.sleep(20); G['calm'](); V0 = cars(); say('vehicles at the start of this part:', V0)
both('start')
put(D, 250000); put(Gt, 200000); time.sleep(4)
for q in ((-1096, 70, 4889), (-1096, 70, 4899)):
    if num(q) < 1000: time.sleep(20)
    put(q, 150000)
time.sleep(3); q0, p0 = both('station full, 150 buckets in each diesel tower'); time.sleep(20); q1, p1 = both('20 s later, truck not docked')
n = q1['t']-q0['t']; C('the station delivers before the truck comes', all(b > a for a, b in zip(q0['towers'], q1['towers'])), 'in %d ticks towers %s -> %s' % (n, q0['towers'], q1['towers']))
G['ready']()
def run(sec, tag):
    a, pa = both(tag+' begin'); time.sleep(sec); b, pb = both(tag+' end'); n = max(1, b['t']-a['t']); d = [y-x for x, y in zip(a['towers'], b['towers'])]; tr = b['truck']-a['truck']; near = tr+d[0]+d[2]+(b['port'] or {}).get('mb', 0)-(a['port'] or {}).get('mb', 0)+(b['dock'] or {}).get('mb', 0)-(a['dock'] or {}).get('mb', 0)+b['small']-a['small']
    C(tag, tr > 10*n and near > 5*n and d[1] > 0 and d[3] > 0, 'in %d ticks the truck got %d mB (%.1f a tick), diesel towers %+d and %+d, gasoline towers %+d and %+d; so the station gave %.1f mB of diesel a tick meanwhile; station %s -> %s' % (n, tr, tr/n, d[0], d[2], d[1], d[3], near/n, pa, pb)); return b
b = run(60, 'the truck fills while the station delivers')
b = run(60, 'one minute more')
G['release'](); time.sleep(3); both('truck released')
d = G['dock'](); G['flip'](); time.sleep(3); b = run(40, 'second docking with the step, the station delivers')
G['release'](); put(D, 250000); a, pa = both('released again'); time.sleep(30); b, pb = both('30 s later'); C('the station goes on after the truck has gone', b['towers'][0]+b['towers'][2] > a['towers'][0]+a['towers'][2] and b['towers'][1] > a['towers'][1], 'towers %s -> %s' % (a['towers'], b['towers']))
V1 = cars(); far = [v for v in V0 if min([max(abs(a-b) for a, b in zip(v, w)) for w in V1] or [999]) > 1.5]; C('all vehicles stand where they stood', len(V0) == len(V1) and not far, 'before %s, after %s' % (V0, V1))
s.cmd('gamerule doDaylightCycle true')
