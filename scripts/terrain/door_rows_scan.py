"""Where along the cliff should the future door be? For every 20-row window (north edge z 4766..4786) the least rock above the
bore's opening (y 69..78) over its last 8 columns (x -1171..-1164), with NATURAL ground heights, plus caves and built blocks in the
first 12 columns from the face (x -1175..-1164). Read-only."""
import json, pickle, sys
import numpy as np
S = '/tmp/claude-0/s/964308353904/scratchpad/'; R = S + 'road/'
sys.path.insert(0, R)
import yard_road as Y
from classify import kind                       # the site audit's classes: ground / veg / fluid / air / built
T = np.load(R + 'terr.npz'); G = T['G']; AX, AZ = -1440, 4512          # G[z - AZ, x - AX] = highest natural-ground block
w = Y.World()
TOP = 78; X8 = range(-1171, -1163); X12 = range(-1175, -1163); FACE = -1163
K = {n: kind(n) for n in set(w.names)}
def g(x, z): return int(G[z - AZ, x - AX])
def solid_run(x, z):
    """natural ground blocks in an unbroken run upward from y 79"""
    n = 0
    while TOP + 1 + n <= w.Y1 and K[w.nm(x, TOP + 1 + n, z)] == 'ground': n += 1
    return n
rows = []
for z0 in range(4766, 4787):
    zs = range(z0, z0 + 20)
    rock = min(g(x, z) - TOP for x in X8 for z in zs); run = min(solid_run(x, z) for x in X8 for z in zs)
    wx, wz = min(((g(x, z) - TOP, x, z) for x in X8 for z in zs))[1:]
    face = min(g(FACE, z) - TOP for z in zs); face_run = min(solid_run(FACE, z) for z in zs)
    thin = sum(1 for x in X8 for z in zs if g(x, z) - TOP < 3)
    cave = sum(1 for x in X12 for z in zs for y in range(69, TOP + 1) if K[w.nm(x, y, z)] in ('air', 'fluid'))
    floor = sum(1 for x in X12 for z in zs if K[w.nm(x, 68, z)] != 'ground')
    roofhole = sum(1 for x in X12 for z in zs for y in range(TOP + 1, min(g(x, z), TOP + 4) + 1) if K[w.nm(x, y, z)] in ('air', 'fluid'))
    built = [(x, y, z, w.nm(x, y, z)) for x in X12 for z in zs for y in range(64, 96) if K[w.nm(x, y, z)] == 'built']
    rows.append(dict(z0=z0, z1=z0 + 19, rock_min=rock, rock_run_min=run, worst=[wx, wz], columns_under_3=thin, face_rock_min=face, face_run_min=face_run,
                     cave_cells_in_bore=cave, floor_gaps=floor, roof_holes=roofhole, built=len(built), built_list=built[:6]))
if __name__ == '__main__':
    print('window      rock>78 min (G)  unbroken run  cols<3  face x-1163 (G/run)  caves in bore  floor gaps  roof holes  built')
    for r in rows:
        print(' %d..%d %s   %3d at %s      %3d       %3d        %3d / %3d          %4d         %3d        %3d      %d %s'
              % (r['z0'], r['z1'], '*' if r['z0'] == 4778 else ' ', r['rock_min'], r['worst'], r['rock_run_min'], r['columns_under_3'], r['face_rock_min'], r['face_run_min'],
                 r['cave_cells_in_bore'], r['floor_gaps'], r['roof_holes'], r['built'], r['built_list'] or ''))
    json.dump(rows, open(R + 'yard/door_rows_scan.json', 'w'))
    print('\nnatural ground G at x -1171..-1163 (columns), rows 4764..4800:')
    print('        ' + ' '.join('%4d' % x for x in range(-1171, -1162)))
    for z in range(4764, 4801): print('  %d  ' % z + ' '.join('%4d' % g(x, z) for x in range(-1171, -1162)))
