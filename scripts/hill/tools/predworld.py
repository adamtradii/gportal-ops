"""the world the airbase engineer predicts for his newest pack (terra/pred.npz), laid over the live copy: to look at my plan on it before his lab run is through"""
import sys, gzip, pickle
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build')
from hilllib import *
_orig = R.load_world
P = np.load(S + 'terra/pred.npz', allow_pickle=True); Q = pickle.load(gzip.open(S + 'terra/pred.pkl.gz', 'rb'))
DEF = {'minecraft:grass_block': 'minecraft:grass_block[snowy=false]', 'minecraft:deepslate': 'minecraft:deepslate[axis=y]', 'minecraft:water': 'minecraft:water[level=0]'}
def load(region, x0, x1, y0, y1, z0, z1, **k):
    s = _orig(S + 'live/now0422/region', x0, x1, y0, y1, z0, z1, **k); W = P['W']; oy, oz, ox = int(P['y0']), int(P['z0']), int(P['x0']); names = Q['names']; ny, nz, nx = W.shape
    a = [max(s.y0, oy), max(s.z0, oz), max(s.x0, ox)]; b = [min(s.y0 + s.ids.shape[0], oy + ny), min(s.z0 + s.ids.shape[1], oz + nz), min(s.x0 + s.ids.shape[2], ox + nx)]
    sl = tuple(slice(p - q, r - q) for p, q, r in zip(a, (s.y0, s.z0, s.x0), b)); wl = tuple(slice(p - q, r - q) for p, q, r in zip(a, (oy, oz, ox), b)); w = W[wl]; cur = s.ids[sl]
    bn = np.array([names.index(base(q)) if base(q) in names else -1 for q in s.states])[cur]; diff = bn != w; n = 0
    new = cur.copy()
    for i in np.unique(w[diff]):
        nm = names[i]; m = diff & (w == i); new[m] = s.id(RS.norm_state(DEF.get(nm, nm)))
    s.ids[sl] = new
    for (x, y, z), st in Q['veg'].items():
        if a[2] <= x < b[2] and a[1] <= z < b[1] and a[0] <= y < b[0]:
            if diff[y - a[0], z - a[1], x - a[2]]: s.ids[y - s.y0, z - s.z0, x - s.x0] = s.id(RS.norm_state(st)); n += 1
    load.info = (int(diff.sum()), n); return s
R.load_world = load
