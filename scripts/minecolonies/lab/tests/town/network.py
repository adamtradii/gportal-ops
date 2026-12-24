#!/usr/bin/env python3
"""A Refined Storage network behind the hatch in the Warehouse floor: do the couriers of the town use it?

  python3 network.py fetch      a builder is asked for a flagpole; half of its goods lie only in the network
  python3 network.py craft      the same, but three of them exist only as patterns in an Autocrafter, the raw goods lie in the network
  python3 network.py store      half a day with an empty chest behind the network: what do the couriers put into it?
  python3 network.py upgrade [n]   the Warehouse again from level 1, built up to 5 by the town's builders: does the network stay in the hatch?
                                n = go on with level n, after a stop
                                (the last one to run: the racks of the town are empty after it)
  python3 network.py late <folder> a new town WITHOUT the two addons, then the jars of that folder go into mods/: does the Warehouse that already stood
                                fetch and craft from the network? Then the same after the command that starts the request system again.

Needs a lab with a town in it (`town.py up 5`) whose server has Refined Storage 2, the Compatibility and the Tweaks addon for MineColonies (`late`: without
the two addons; it makes its own town and deletes the lab's world).
The link block stands ON the hatch, the cable comes up through the hatch in the floor: chest, external storage, creative controller, two cables.
Time is read from the game clock. Do not count with `lab ticks` here: the answer to an older one that still waits looks the same.
"""
import collections, json, os, re, shutil, sys, time
import town as T
from town import lab, load
import testtown as t
from mats import mats

PACK, PIECE = 'US Military Base', 'decorations/base/flagpole'
CRAFT = {'iron_bars': ('iron_ingot', 3, 2), 'glowstone': ('glowstone_dust', 2, 2), 'polished_deepslate': ('cobbled_deepslate', 2, 2)}  # made from, wide, high
def town():
    global P, W, RUNS
    P = load('plots'); W = next(q for q in P if '/warehouse' in q['path'])
    RUNS = json.load(open(T.RUN+'/network.json')) if os.path.exists(T.RUN+'/network.json') else {}


def raw(cmd, wait=.4): return ' '.join(str(x) for x in (T.raw(cmd, wait) or []))
def cell(dx, dy, dz=1):
    for _ in range(W['rot']): dx, dz = -dz, dx
    return '%d %d %d' % (W['hut'][0]+dx, W['hut'][1]+dy, W['hut'][2]+dz)
def at(dy): return cell(2, dy)                                            # the column of the hatch; 0 = where the link block stands
def clock():
    for _ in range(20):
        m = re.findall(r'The time is (\d+)', raw('time query gametime'))
        if m: return int(m[-1])
    sys.exit('the server does not tell the time')
def wait(ticks, rate=100):
    raw(f'tick rate {rate}'); end = clock()+ticks
    while clock() < end: time.sleep(min(10, max(.3, (end-clock())/rate)))
    raw('tick rate 20')
def chest():
    c = collections.Counter()
    for part in re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', raw(f'data get block {at(-5)} Items', .6)):
        k, n = re.search(r'id: "([\w:]+)"', part), re.search(r'count: (\d+)', part)
        if k and n: c[k[1].replace('minecraft:', '')] += int(n[1])
    return dict(c)


def network(goods, patterns=()):
    """builds it below the hatch, fills the chest, waits until a courier's search has found the link block"""
    put = [(k, min(64, n-i)) for k, n in goods.items() for i in range(0, n, 64)]; assert len(put) <= 27
    raw(f'setblock {at(-5)} minecraft:air')
    raw(f'setblock {at(-5)} minecraft:chest{{Items:[%s]}}' % ','.join('{Slot:%db,id:"minecraft:%s",count:%d}' % (i, k, n) for i, (k, n) in enumerate(put)))
    raw(f'setblock {at(-4)} refinedstorage:external_storage[direction=down]'); raw(f'setblock {at(-3)} refinedstorage:creative_controller')
    recipe = lambda i, a, w, h: ('i%d:{id:"refinedstorage:pattern",count:1,components:{"refinedstorage:pattern_state":{id:[I;1,2,3,%d],type:"crafting"},'
        '"refinedstorage:crafting_pattern_state":{fuzzyMode:0b,input:{left:0,top:0,input:{width:%d,height:%d,items:[%s]}}}}}'
        % (i, i+1, w, h, ','.join(['{id:"minecraft:%s",count:1}' % a]*(w*h))))
    raw(f'setblock {cell(3, -3)} minecraft:dirt')
    if patterns: raw(f'setblock {cell(3, -3)} refinedstorage:autocrafter[direction=down]{{patterns:{{%s}}}}' % ','.join(recipe(i, *CRAFT[k]) for i, k in enumerate(patterns)))
    for dy in (-2, -1): raw(f'setblock {at(dy)} refinedstorage:cable')
    raw(f'setblock {at(0)} minecolonies_compatibility:citizen_grid')
    lab('activate 1 on'); raw('time set 1000'); a = clock()                # by day: the search for link blocks starts where a courier stands, at night that is his bed
    while clock()-a < 12000:
        wait(200)
        if re.search(r'colonyId: [1-9]', raw(f'data get block {at(0)} link')): print('linked after', clock()-a, 'ticks'); return
    sys.exit('NOT LINKED in half a day')


def free_site(piece):
    """open ground near the Warehouse, away from plots, roads, trees and earlier pieces"""
    (w, h, d), a, g = t.info(piece)[:3]; old = RUNS.get('sites', []); used = set(); mark = lambda x0, z0, x1, z1: used.update((i, j) for i in range(x0, x1+1) for j in range(z0, z1+1))
    for q in P: mark(q['min'][0]-2, q['min'][2]-2, q['max'][0]+2, q['max'][2]+2)
    out, (LW, LD) = t.layout(5)
    for p, x, z, r in out:
        if p.startswith('infrastructure/roads'):
            rw, _, rd = t.info(p)[0]; rw, rd = (rw, rd) if r % 2 == 0 else (rd, rw); x, z = x-LW//2+T.X, z-LD//2+T.Z; mark(x-1, z-1, x+rw, z+rd)
    for x, z in T.tree_spots(P)[:40]: mark(x-3, z-3, x+3, z+3)
    for x, z in old: mark(x-1, z-1, x+w, z+d)
    for R in range(90):
        for x in range(W['hut'][0]-R, W['hut'][0]+R+1):
            for z in (W['hut'][2]-R, W['hut'][2]+R):
                if all((i, j) not in used for i in range(x-1, x+w+1) for j in range(z-1, z+d+1)):
                    RUNS['sites'] = old+[(x, z)]; json.dump(RUNS, open(T.RUN+'/network.json', 'w')); return x+a[0], T.Y-1+a[1]-g, z+a[2]
    sys.exit('no free ground')


def order(piece):
    pos = free_site(piece); lab('build "%s" "%s" %d %d %d NONE' % (PACK, piece, *pos)); return pos
def follow(piece, pos, limit=60000):
    a = clock(); seen = None; mine = True
    while mine and clock()-a < limit:
        raw('time set 1000'); wait(1000); lab(f'status 1 {T.RUN}/net_status.json'); st = load('net_status'); mine = [o for o in st['work_orders'] if o['location'] == list(pos)]
        b = mine[0]['claimed_by'] if mine else None; has = {q['item'].split(':')[1]: f'{q["available"]}/{q["amount"]}' for q in st['needed'] if b and q['builder'] == b}
        now = (chest(), has)
        if now != seen: print(f'{clock()-a:6} ticks | network {now[0]} | builder has/needs {has}', flush=True); seen = now
    r = lab('match "%s" "%s" %d %d %d NONE %s/net_match.json' % (PACK, piece, *pos, T.RUN))
    print('ORDER', 'NOT DONE' if mine else 'DONE', 'after', clock()-a, 'ticks; cells that differ:', re.search(r'not_matching=(\d+)', r)[1], flush=True); return not mine


def late(folder):
    jars = [j for j in os.listdir(folder) if j.endswith('.jar')]; mods = T.labctl.SRV+'/mods/'
    assert jars and not set(jars) & set(os.listdir(mods)), 'the addons belong into the folder, not into mods/ yet'
    T.up('5'); T.step(4000, 100, 'before'); T.labctl.stop(); [shutil.copy(os.path.join(folder, j), mods) for j in jars]
    print('town stands; start with', jars, round(T.labctl.start()), 's', flush=True)
    town(); RUNS.clear(); network(goods(CRAFT), list(CRAFT)); pos = order(PIECE)
    if follow(PIECE, pos, 16000): return print('fetches AND crafts without any help')
    print(raw('minecolonies colony requestsystem-reset 1', 3)); follow(PIECE, pos, 16000)


def upgrade(first=2, limit=150000):
    hut, turn, base = '%d %d %d' % tuple(W['hut']), ('NONE', 'R90', 'R180', 'R270')[W['rot']], W['path'].rstrip('0123456789')
    if first == 2:
        box = [W['min'], W['max']]; lab('clear %d %d %d %d %d %d' % (*box[0], *box[1])); lab('flat %d %d %d %d' % (box[0][0], box[0][2], box[1][0], box[1][2]))
        lab(f'place "{PACK}" "{base}1" {hut} {turn} 1 Commander'); lab('town supply on'); lab('wait'); network({'stone': 1})
    for level in range(first, 6):
        a = clock(); lab(f'upgrade {hut}'); now = 0
        while now < level:
            if clock()-a > limit: sys.exit(f'level {level} NOT DONE after {limit} ticks')
            raw('time set 1000'); wait(500, 200)                                       # always day: builders sleep at night
            lab(f'building {hut} {T.RUN}/net_building.json'); now = load('net_building')['level']
        stands = [re.search(r'id: "([\w:]+)"', raw(f'data get block {at(dy)}')) for dy in (-2, -1, 0)]
        print(f'level {now} after {clock()-a} ticks | in the hatch', [m and m[1] for m in stands], '| linked', bool(re.search(r'colonyId: [1-9]', raw(f'data get block {at(0)} link'))), flush=True)


def goods(crafted=()):
    """what the piece needs and the racks of the town do not have, twice over; raw goods in place of what the network has to make"""
    racks = {l.split()[0].split(':')[1] for l in open(T.HERE+'/goods.txt') if l.strip()}; need = {k: v for k, v in mats(PIECE).items() if k not in racks}
    print('the racks do not have', need); assert set(crafted) <= set(need), 'the piece no longer needs what is to be crafted'
    return {**{k: 2*v+4 for k, v in need.items() if k not in crafted}, **{CRAFT[k][0]: 64 for k in crafted}}


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    if what not in ('fetch', 'craft', 'store', 'upgrade', 'late') or (what == 'late' and len(sys.argv) < 3): sys.exit(__doc__)
    folder = os.path.abspath(sys.argv[2]) if what == 'late' else ''; os.chdir(T.PACK)
    if what == 'late': late(folder); sys.exit()
    town()
    if what == 'fetch': network(goods()); follow(PIECE, order(PIECE))
    if what == 'craft': network(goods(CRAFT), list(CRAFT)); follow(PIECE, order(PIECE))
    if what == 'upgrade': upgrade(int((sys.argv+[2])[2]))
    if what == 'store':
        network({}); a, seen = clock(), None
        while clock()-a < 12000:
            wait(1000, 200); now = chest()
            if now != seen: print(f'{clock()-a:6} ticks | network {now or "nothing"}', flush=True); seen = now
