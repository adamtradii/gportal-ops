"""oil_pipes1.py: driver for the farm: a pipeline of 190 blocks, Mekanism or Create, all mods: what gets through, how far apart may the pumps be, what does it cost"""
import re, time
s = farm.srv; A = 'TankContent.Fluid.amount'; X, Y, Z = -1160, 150, 4590             # noqa: F821
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def gt(): return int(re.search(r'The time is (\d+)', s.ask('time query gametime', r'The time is', 10)).group(1))
def val(q, path): m = re.search(r'block data: (.*)', s.ask('data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded', 10) or ''); return m.group(1).strip() if m else None
def num(q, path): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else 0.0
def paste(f, z): r = s.ask('structurize paste %d %d %d "US Military Base" "decorations.oiltest.%s" NONE true Tester' % (X, Y, z, f), 'uccess|FAIL|no such|rror|ncorrect', 60); say('paste', f, (r or 'no answer')[-40:])
def tick(sec, n=4):
    farm.ticks(); out = []                                               # noqa: F821
    for _ in range(n): time.sleep(sec); out.append(farm.ticks().get('mean_ms', 0))         # noqa: F821
    return sorted(out)[len(out)//2], out
def away(z0, z1):
    for a in range(X-2, X+194, 40): s.cmd('fill %d %d %d %d %d %d minecraft:air' % (a, Y-1, z0, min(a+39, X+194), Y+9, z1))
s.cmd('execute in minecraft:overworld run tp Tester %d %d %d' % (X+95, Y+12, Z+20), 'gamemode creative Tester', 'effect give Tester minecraft:slow_falling infinite 0 true'); s.cmd('lab as Tester setblock ~ ~-1 ~ minecraft:glass'); time.sleep(45)
base, x = tick(20); say('nothing: %.2f ms' % base, x)
L = ['mek1', 'cr15', 'cr24', 'cr31', 'cr33', 'cr16s', 'cr30f']; g0 = {}
for i, f in enumerate(L): paste(f, Z+6*i); g0[f] = gt()
last = {f: 0 for f in L}; first = {}
for k in range(24):
    time.sleep(4); t = gt(); a = {f: num((X+190, Y, Z+6*i), A) for i, f in enumerate(L)}
    for f in L:
        if a[f] > 0 and f not in first: first[f] = (t, a[f])
        elif f in first and a[f] < 71000: last[f] = (a[f]-first[f][1])/max(1, t-first[f][0])
    if k in (2, 6, 12, 23): say('tick', t-g0['mek1'], a, 'mB a tick', {f: round(v, 1) for f, v in last.items()})
farm.check('pipelines of 190 blocks', None, 'mB a tick: '+', '.join('%s %.1f' % (f, last[f]) for f in L)+'  (mek1 = Mekanism basic pipe; crN = Create pipes with a pump every N+1 blocks at 96 turns; cr30f = every 30, 256 turns; cr16s = one shaft line, every 16)')          # noqa: F821
say('network of the shaft line (cr16s):', val((X, Y-1, Z+30), 'Network'))
away(Z-1, Z+40); time.sleep(15); b2, x = tick(20); say('nothing again: %.2f ms' % b2, x); res = {}
for f in ('mek6e', 'cr30m6', 'cr30e6'):
    paste(f, Z); time.sleep(25); res[f], x = tick(20); say('six lines', f, 'flowing: %.2f ms' % res[f], x); away(Z-1, Z+20); time.sleep(12)
b3, x = tick(20); say('nothing at the end: %.2f ms' % b3, x); b = (base+b2+b3)/3
farm.check('cost of ONE line of 190 blocks while it flows', None, 'Mekanism %.3f ms, Create pipes with a pump every 30 and a motor each %.3f ms, with a shaft line of 190 beside it %.3f ms (without anything %.2f %.2f %.2f)' % (*((res[f]-b)/6 for f in ('mek6e', 'cr30m6', 'cr30e6')), base, b2, b3))          # noqa: F821
