"""Lay out a whole base from the finished blueprints and render it (preview, and proof that lots and roads share one grid)."""
import sys, numpy as np
from paths import OUT
import iso
from bp import load
from render import C, G
from PIL import Image
O = OUT+'/'
W, D, H, GY = 232, 200, 44, 8
grid = np.zeros((H, D, W), dtype=np.int32); names = ['air']; ix = {'air': 0}
def idx(n):
    if n not in ix: ix[n] = len(names); names.append(n)
    return ix[n]
grid[:GY+1] = idx('grass_block')
SKIP = {'blocksubstitution', 'blocksolidsubstitution', 'blockfluidsubstitution', 'blocktagsubstitution', 'decorationcontroller'}
def place(path, x, z, r=0, oy=0):
    n, s, b = load(O+path+'.blueprint'); pal = [str(q['Name']).split(':')[1] for q in n['palette']]; o = n['optional_data']['structurize']['primary_offset']; g = 0
    for t in n['tile_entities']:
        if (int(t['x']), int(t['y']), int(t['z'])) == tuple(int(o[k]) for k in 'xyz') and t.get('blueprintDataProvider') is not None:
            for q in t['blueprintDataProvider']['posTagMap']:
                if any(str(m['tagName']) == 'groundlevel' for m in q['tagNameList']): g = int(o['y'])+int(q['tagPos']['y'])
    m = np.array([-1 if p in SKIP else idx(p) for p in pal]); a = m[b]; a = np.rot90(a, -r, axes=(1, 2)) if r else a      # quarter turns clockwise seen from above
    h, d, w = a.shape; y0 = GY-g+oy; ys = slice(max(0, y0), min(H, y0+h)); sub = a[ys.start-y0:ys.stop-y0]
    dst = grid[ys, z:z+d, x:x+w]; dst[sub >= 0] = sub[sub >= 0]
def render(out, yaw, pitch, s, cx, cy, cz, w, h):
    v = []
    for i, n in enumerate(names):
        if n == 'air': continue
        c = G.get(n) or ((*C[n], 255) if n in C else (170, 120, 80, 255))
        if n.startswith('blockhut') or n.endswith('quarry'): c = (150, 110, 70, 255)
        ys, zs, xs = np.where(grid == i); v.append(np.column_stack([xs, ys, zs, np.tile(c, (len(xs), 1))]))
    iso.draw(np.vstack(v), W, H, D, yaw, pitch, s, cx, cy, cz, w, h).save(out)
R = 'infrastructure/roads/'
def road(x0, x1, z, axis='x', holes=()):
    for a in range(x0, x1, 8):
        if axis == 'x': place(R+('intersection2' if a in holes else 'straight2'), a, z, 1)
        else: place(R+('intersection2' if a in holes else 'straight2'), z, a, 0)
def build(l=5):
    L = str(l); t = lambda n, k=5: n+str(min(l, k))
    F, CR, A, E, ML, MY = 'fundamentals/', 'craftsmanship/', 'agriculture/', 'education/', 'military/', 'mystic/'
    # avenue 1 (z 40..47) and avenue 2 (z 120..127), cross streets at x 72 and x 152
    road(0, 232, 40, holes=(72, 152)); road(0, 232, 120, holes=(72, 152)); road(48, 120, 72, 'z'); road(48, 120, 152, 'z'); road(0, 40, 152, 'z')
    # north of avenue 1, fronts turned to the road
    x = 0
    for n, w, d in ((ML+'barracks', 32, 32), (F+'residence', 16, 16), (F+'residencealt', 16, 16), (F+'cook', 24, 24), (F+'townhall', 32, 32), (F+'hospital', 24, 24)):
        place(t(n), x, 40-d, 2)
        if n.endswith('barracks'):
            for i, (ox, oz, r) in enumerate(((0, 0, 0), (24, 0, 1), (24, 24, 2), (0, 24, 3))):
                gx, gz = 24-ox, 24-oz; place(t(ML+'barrackstower'), x+gx, 40-d+gz, (r+2) % 4) if i < min(l, 4) else None
        x += w
    x = 160
    for n, w, d in ((E+'university', 32, 32), (E+'library', 24, 24), (E+'school', 16, 24)): place(t(n), x, 40-d, 2); x += w
    # south of avenue 1
    x = 0
    for n, w, d in ((CR+'storage/warehouse', 32, 40), (CR+'storage/deliveryman', 16, 16), (CR+'metallurgy/mechanic', 24, 24)): place(t(n), x, 48, 0); x += w
    x = 80
    for n, w in ((F+'builder', 16), (CR+'carpentry/sawmill', 16), (CR+'metallurgy/blacksmith', 16), (CR+'metallurgy/smeltery', 16)): place(t(n), x, 48, 0); x += w
    x = 160
    for n, w in ((CR+'masonry/crusher', 16), (CR+'luxury/concretemixer', 16), (CR+'masonry/stonemason', 16), (F+'miner', 16)): place(t(n), x, 48, 0); x += w
    # north of avenue 2
    x = 0
    for n, w, d in ((F+'tavern', 24, 24), (CR+'luxury/baker', 16, 16), (CR+'luxury/dyer', 16, 16), (CR+'luxury/alchemist', 16, 24)): place(n+str(min(l, 3) if 'tavern' in n else l), x, 120-d, 2); x += w
    x = 80
    for n, w, d in ((ML+'combatacademy', 24, 24), (ML+'archery', 24, 32), (MY+'enchanter', 16, 16), (ML+'guardtower', 8, 8)): place(t(n), x, 120-d, 2); x += w
    x = 160
    for n, w, d in ((A+'horticulture/farmer', 16, 24), (A+'husbandry/cowboy', 16, 24), (A+'horticulture/florist', 16, 24), (A+'husbandry/fisherman', 24, 24)): place(t(n), x, 120-d, 2); x += w
    # airfield south of avenue 2
    place('decorations/airfield/hangar', 0, 130, 0) if False else None
    for x in (4, 48): place('decorations/airfield/hangar', x, 128, 2)
    place('decorations/airfield/control_tower', 92, 130, 0); place('decorations/airfield/fuel_depot', 112, 130, 0); place('decorations/airfield/helipad', 156, 130, 0); place('decorations/airfield/helipad', 184, 130, 0); place('decorations/base/radar_station', 212, 130, 0)
    for x in range(0, 232, 24): place('decorations/airfield/runway_middle', x if x+24 <= W else W-24, 175, 1)
    place('decorations/base/water_tower', 142, 132); place('decorations/base/flagpole', 140, 150)
if __name__ == '__main__':
    build(int(sys.argv[2]) if len(sys.argv) > 2 else 5); render(sys.argv[1], 150, 34, 6.2, W/2, 12, D/2, 1900, 1150)
