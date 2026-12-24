"""Test town as a Minecraft data pack: every building type once (homes and couriers several times) along streets, laid out by a few commands.
usage: python src/testtown.py [out.zip]        needs build/blueprints (python src/build.py)
In a CREATIVE COPY of a world: put the zip into <world>/datapacks/, open the world with cheats, stand on flat land or fly to an empty height, then
  /function usmb:1_start            grass plate + Town Hall level 5; right-click the Town Hall block and found the colony
  /function usmb:2_claim {id:1}     claims all chunks of the town for colony 1 (stand where you ran 1_start)
  /function usmb:3_town5            every building at level 5 with its roads (usmb:3_town1 ... 3_town4 lay the lower levels on the same plots)
  /function usmb:4_people {id:1}    25 colonists; run it again until the houses are full
Run every command from the same spot: the town is laid out around you (about 270 x 200 blocks)."""
import io, json, os, sys, zipfile
from paths import OUT, DIST
from bp import load
PACK = 'US.Military.Base'; ROT = ('NONE', 'R90', 'R180', 'R270')
F, CR, A, E, ML, MY = 'fundamentals/', 'craftsmanship/', 'agriculture/', 'education/', 'military/', 'mystic/'
AH, AF, ST, MT, MS, CP, LX = A+'husbandry/', A+'horticulture/', CR+'storage/', CR+'metallurgy/', CR+'masonry/', CR+'carpentry/', CR+'luxury/'
R1, R2 = F+'residence', F+'residencealt'
# streets run west-east. (buildings north of the street, buildings south of it); None = cross street, a number = free blocks
STREETS = [
    ([ML+'barracks', R1, R2, F+'cook', None, F+'townhall', F+'hospital', R1, R2, None, E+'university', E+'library', E+'school'],
     [ST+'warehouse', ST+'deliveryman', ST+'deliveryman', F+'tavern', None, F+'builder', F+'builder', R1, R2, ST+'deliveryman', 8, None, MS+'stonemason', MS+'crusher', MS+'sifter', MS+'stonesmeltery']),
    ([ML+'archery', ML+'combatacademy', ML+'guardtower', R1, ST+'deliveryman', None, CP+'sawmill', CP+'fletcher', MT+'blacksmith', MT+'smeltery', R2, 8, None, LX+'alchemist', LX+'glassblower', LX+'concretemixer', MY+'enchanter', R1],
     [MT+'mechanic', LX+'baker', LX+'kitchen', LX+'dyer', R2, None, F+'lumberjack', F+'miner', MY+'netherworker', MY+'graveyard', ST+'deliveryman', None, MY+'mysticalsite', R1, R2, R1]),
    ([AF+'farmer', AF+'composter', AF+'florist', AF+'plantation', ST+'deliveryman', None, AH+'cowboy', AH+'shepherd', AH+'swineherder', AH+'chickenherder', AH+'rabbithutch', 8, None, AH+'beekeeper', AH+'fisherman', AH+'stable', ML+'guardtower'],
     ['infrastructure/fields/field_large', 'infrastructure/fields/field_small', R1, R2, ST+'deliveryman', None, R1, R2, R1, R2, ST+'deliveryman', 8, None, ML+'gatehouse', R1, R2])]
INFO = {}
def info(p):
    if p not in INFO:
        n, s, _ = load(f'{OUT}/{p}.blueprint'); o = n['optional_data']['structurize']['primary_offset']; a = tuple(int(o[k]) for k in 'xyz'); g = a[1]-1
        for t in n['tile_entities']:
            if (int(t['x']), int(t['y']), int(t['z'])) == a and t.get('blueprintDataProvider') is not None:
                for q in t['blueprintDataProvider']['posTagMap']:
                    if any(str(m['tagName']) == 'groundlevel' for m in q['tagNameList']): g = a[1]+int(q['tagPos']['y'])
        INFO[p] = (tuple(int(v) for v in s), a, g)                            # (w, h, d), anchor, ground layer
    return INFO[p]
def top(p, lvl):
    """newest file of a building not above that level"""
    if os.path.exists(f'{OUT}/{p}.blueprint'): return p
    return next(f'{p}{k}' for k in range(lvl, 0, -1) if os.path.exists(f'{OUT}/{p}{k}.blueprint'))
def anchor(p, x, z, r):
    (w, h, d), (ax, ay, az), g = info(p)
    px, pz = ((ax, az), (d-1-az, ax), (w-1-ax, d-1-az), (az, w-1-ax))[r]
    return x+px, ay-g, z+pz                                                   # y counted from the ground layer
def layout(lvl):
    """[(blueprint, x, z of its north-west corner, quarter turns)], size of the town"""
    out, z, W = [], 0, 0; roads = []
    def row(names, side, zr):
        x = 0; deep = 0; cross = []
        for n in names:
            if n is None: cross.append(x); x += 8; continue
            if isinstance(n, int): x += n; continue
            p = top(n, lvl); (w, h, d), a, g = info(p); deep = max(deep, d)
            out.append((p, x, zr-d if side == 'n' else zr+8, 2 if side == 'n' else 0)); x += w
        return x, deep, cross
    for north, south in STREETS:
        deep = max(info(top(n, lvl))[0][2] for n in north if isinstance(n, str)); zr = z+deep
        xn, _, cn = row(north, 'n', zr); xs, ds, cs = row(south, 's', zr)
        assert cn == cs, ('cross streets do not line up', cn, cs); W = max(W, xn, xs); roads.append((zr, cn, z)); z = zr+8+ds
    W = -(-W//8)*8; rd = 'infrastructure/roads/'
    for zr, cross, z0 in roads:
        for x in range(0, W, 8): out.append((rd+('intersection2' if x in cross else 'straight2'), x, zr, 0 if x in cross else 1))
    for x in roads[0][1]:
        zs = {zr for zr, _, _ in roads}
        for zz in range(0, z, 8):
            if zz not in zs: out.append((rd+'straight2', x, zz, 0))
    # barracks towers stand on the corners of the barracks lot, turned with it
    for p, x, zz, r in list(out):
        if p.startswith(ML+'barracks') and 'tower' not in p:
            for i, (ox, oz, q) in enumerate(((0, 0, 0), (24, 0, 1), (24, 24, 2), (0, 24, 3))[:min(lvl, 4)]):
                gx, gz = (24-ox, 24-oz) if r == 2 else (ox, oz); out.append((f'{ML}barrackstower{lvl}', x+gx, zz+gz, (r+q) % 4))
    boxes = [(p, x, zz, x+(info(p)[0][0] if r % 2 == 0 else info(p)[0][2]), zz+(info(p)[0][2] if r % 2 == 0 else info(p)[0][0])) for p, x, zz, r in out]
    for i, a in enumerate(boxes):
        for b in boxes[:i]:
            if a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4] and not ('barrack' in a[0] and 'barrack' in b[0]): raise SystemExit(f'plots overlap: {a} {b}')
    return out, (W, z)
def commands(lvl, only=None, skip=()):
    plots, (W, D) = layout(lvl); cx, cz = W//2, D//2; o = []
    for p, x, z, r in plots:
        base = p.rstrip('0123456789').split('/')[-1]
        if (only and base not in only) or base in skip: continue
        ax, ay, az = anchor(p, x, z, r); o.append(f'structurize paste ~{ax-cx} ~{ay-1} ~{az-cz} {PACK} {p.replace("/", ".")} {ROT[r]} true')
    return o, (W, D)
def files():
    fs = {}; _, (W, D) = layout(5); cx, cz = W//2, D//2; x0, x1, z0, z1 = -cx-4, W-cx+4, -cz-4, D-cz+4
    plate = []
    for y, q in ((-1, 'grass_block'), (-2, 'dirt'), (-3, 'dirt'), (-4, 'stone')):
        for a in range(x0, x1+1, 120): plate.append(f'fill ~{a} ~{y} ~{z0} ~{min(a+119, x1)} ~{y} ~{z1} minecraft:{q}')
    say = lambda t: 'tellraw @s ' + json.dumps({'text': '[Test town] '+t, 'color': 'green'})
    fs['1_start'] = plate+commands(5, only=('townhall',))[0]+['tp @s ~ ~ ~ 164 0', say('The Town Hall stands 90 blocks ahead of you. Remember this spot (F3 shows the coordinates). Pick US Military Base in the build tool, right-click the hut block (indoors, ground floor) and found the colony, then come back to this spot and run /function usmb:2_claim {id:1}')]
    fs['2_claim'] = ['$minecolonies colony claim $(id) 10 true', say('Now run /function usmb:3_town5')]
    for k in range(1, 6): fs[f'3_town{k}'] = commands(k, skip=('townhall',))[0]+[say(f'Laying out every building at level {k}. This takes a minute.')]
    fs['4_people'] = ['$minecolonies citizens spawnNew $(id)']*25
    return fs, (W, D)
def write(path):
    fs, size = files()
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'US Military Base test town (creative copies only)'}}, indent=1))
        for n, ls in fs.items(): z.writestr(f'data/usmb/function/{n}.mcfunction', '\n'.join(ls)+'\n')
    return fs, size
if __name__ == '__main__':
    p = sys.argv[1] if len(sys.argv) > 1 else DIST+'/usmb-test-town.zip'; os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); fs, size = write(p)
    print(p, {n: len(l) for n, l in fs.items()}, 'town', size)
