#!/usr/bin/env python3
"""checks2.py <n> [part ...] [--world folder] [--before folder]: the release tester's own look at the bigger base (phases 2 to 6 on a world where phase 1 stands and people live).
Read: the saved world, the world before, the plan, the target of every ground pack, the building files (phase 1: version 3, new ones: version 4), and the answers of the living world. No team's checker or code.
parts: cells owner vehicles drive walk light fluid float pits traps blueprint signs people monsters game speed      questions for the game go to runs/<n>/q_*.txt (rehearse2.py morning asks them)"""
import argparse, collections, glob, json, math, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import anvil as A
import lib1 as L1

S = '/tmp/claude-0/s/964308353904/scratchpad'; H = S + '/base/phases/release'; L1.H = H
PH = [(2, 'camp', 'Camp'), (3, 'greathall', 'Great Hall'), (4, 'works', 'Works'), (5, 'garrison', 'Garrison'), (6, 'hilltop', 'Hilltop')]
V3, V4 = S + '/base/phases/stylepack-v3/US Military Base', os.environ.get('REL_V4', '/home/user/wt-main/pack/us-military-base/dist/US Military Base')
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('n'); ap.add_argument('parts', nargs='*'); ap.add_argument('--world', default=''); ap.add_argument('--before', default=''); ap.add_argument('--suffix', default=''); ap.add_argument('--plan', default=S + '/base/phases/plan.json')
ap.add_argument('--people-only', action='store_true'); ap.add_argument('--overlay', action='store_true', help='no lab run yet: the planned blocks of the packs in runs/<n>/parts and the houses from the plan are laid over the world before (no light, no people)'); ap.add_argument('--model', type=int, default=0, help='no world of a rehearsal yet: lay the planner\'s own block model of phase N over the world before (only to try these checks)'); ap.add_argument('--phases', default='', help='for example 2,3: only these phases stand (default: those whose packs are in runs/<n>/parts)')
X0, X1, Y0, Y1, Z0, Z1 = -1350, -1036, 55, 132, 4676, 5058                                     # the looked-at box: the whole base of phases 1 to 6
OUT = []; SUF = ''
res_file = lambda n: '%s/runs/%s/checks.json' % (H, n)


def res(name, ok, text):
    ok = None if ok is None else bool(ok); OUT.append([name + SUF, 'PASS' if ok is True else 'FAIL' if ok is False else 'INFO', text]); print('%s  %s: %s' % (OUT[-1][1], name + SUF, text), flush=True)


short = lambda q: q.split(':', 1)[-1]
norm = lambda s: s if '[' not in s else s[:s.index('[')] + '[' + ','.join(sorted(s[s.index('[') + 1:-1].split(','))) + ']'          # the teams' lists name the properties in another order
top = lambda c, n=6: ', '.join('%s %d' % (short(str(k)) if isinstance(k, str) else ' > '.join(short(v) for v in k), v) for k, v in c.most_common(n))


class Base:
    """one rehearsal: files, plan, targets, buildings"""
    def __init__(self, a):
        self.a = a; self.r = '%s/runs/%s' % (H, a.n); self.facts = json.load(open(self.r + '/facts.json')) if os.path.exists(self.r + '/facts.json') else {}; self.world = a.world or self.r + '/world'; self.before = a.before or self.facts.get('world') or H + '/w0'
        self.plan = json.load(open(a.plan)); p = self.r + '/parts'; self.target = {k: '%s/%s/target.npz' % (p, k) for _, k, _ in PH if os.path.exists('%s/%s/target.npz' % (p, k))}
        self.phases = [int(q) for q in a.phases.split(',')] if a.phases else [1] + [n for n, k, _ in PH if os.path.isdir('%s/%s' % (p, k)) and os.listdir('%s/%s' % (p, k))]
        if 1 not in self.phases: self.phases.insert(0, 1)
        f = p + '/colony/huts.json'; q = json.load(open(f)) if os.path.exists(f) else json.load(open(S + '/final-B/huts.json')); self.huts = q['buildings']; ph = {e['id']: e.get('phase', 1) for e in self.plan['plots']}
        for b in self.huts: b['phase'] = b.get('phase') or ph.get(str(b['id']).split('.')[0], 1); b['r'] = b.get('r', L1.TURN.get(b.get('turn'), 0))
        self.huts = [b for b in self.huts if b['phase'] in self.phases or b['phase'] == 1]; self.new = [b for b in self.huts if b['phase'] > 1]
        self.reg, self.reg0 = A.Regions(self.world + '/region'), A.Regions(self.before + '/region'); self.pal = A.Palette(); t = time.time(); self.b = A.Box(self.reg, self.pal, X0, X1, Y0, Y1, Z0, Z1); self.b0 = A.Box(self.reg0, self.pal, X0, X1, Y0, Y1, Z0, Z1, False)
        if a.model: self.model(a.model)
        if a.overlay: self.lay()
        f = '%s/a_shapes.txt' % H; self.sh = L1.Shapes(f)
        for g in glob.glob(self.r + '/a_shapes*.txt') + glob.glob(H + '/runs/*/a_shapes*.txt'):
            for l in open(g):
                v = l.rstrip('\n').split('\t')
                if len(v) > 8: self.sh.t.setdefault(v[0], v)
        D = self.pal.mask(lambda s: bool(L1.DOOR.search(A.base(s))) or 'constructiontape' in s); self.door = D
        self.V, self.VC = L1.tops(self.b, self.lo, self.hi, self.pal.mask(lambda s: 'constructiontape' in s)); self.W, self.WC = L1.tops(self.b, self.lo, self.hi, D)
        print('%s: world %s (before %s) read in %.0f s, phases %s, %d buildings (%d new), targets %s; shapes unknown: %s' % (a.n, self.world, self.before, time.time() - t, self.phases, len(self.huts), len(self.new), sorted(self.target), self.sh.unknown.most_common(6)))

    def model(self, n):
        import pickle; J = S + '/base/joint/checker_work'; sys.path.insert(0, J); import cw; m = np.load(J + '/m_%d.npy' % n, mmap_mode='r'); nm = pickle.load(open(J + '/m_names.pkl', 'rb')); ix = np.array([self.pal.get(norm(('' if ':' in s.split('[')[0] else 'minecraft:') + s)) for s in nm], np.int32); b = self.b
        x0, x1, y0, y1, z0, z1 = max(X0, cw.X0), min(X1, cw.X1), max(Y0, cw.Y0), min(Y1, cw.Y1), max(Z0, cw.Z0), min(Z1, cw.Z1); b.ids[b.cut(x0, x1, y0, y1, z0, z1)] = ix[m[y0 - cw.Y0:y1 - cw.Y0 + 1, z0 - cw.Z0:z1 - cw.Z0 + 1, x0 - cw.X0:x1 - cw.X0 + 1]]
        self.phases = list(range(1, n + 1)); huts = {str(q['id']): q for q in self.huts}; TR = {'NONE': 0, 'R90': 1, 'R180': 2, 'R270': 3}
        for e in json.load(open(S + '/base/joint/plan_work/paste.json')):
            if e['phase'] <= n and str(e['id']) not in huts: self.huts.append(dict(id=e['id'], name=e.get('name', e['id']), hut=e.get('hut') or e.get('at'), box=e['box'], r=TR.get(e.get('turn', e.get('rot')), 0), path=e.get('file') or e.get('path'), phase=e['phase'], level=e.get('level') or 0, block=e['block']))
        self.new = [h for h in self.huts if h['phase'] > 1]; print('model of phase %d laid over x %d..%d y %d..%d z %d..%d' % (n, x0, x1, y0, y1, z0, z1))

    def lay(self):
        b = self.b; TR = {'NONE': 0, 'R90': 1, 'R180': 2, 'R270': 3}
        for n, k, _ in PH:
            if k not in self.target: continue
            q = np.load(self.target[k]); st = np.array([self.pal.get(norm(s)) for s in json.loads(bytes(q['states']).decode())], np.int32); o = [int(v) for v in q['origin']]; ch = q['changed']; y, z, x = np.nonzero(ch); T = st[q['T'][y, z, x]]; y, z, x = y + o[1] - Y0, z + o[2] - Z0, x + o[0] - X0; i = (y >= 0) & (y < b.ids.shape[0]) & (z >= 0) & (z < b.ids.shape[1]) & (x >= 0) & (x < b.ids.shape[2]); b.ids[y[i], z[i], x[i]] = T[i]; print('planned blocks of %s laid over the world: %d cells' % (k, i.sum()))
        have = {tuple(h['hut']) for h in self.huts}
        for e in json.load(open(S + '/base/joint/plan_work/paste.json')):
            if e['phase'] in self.phases and tuple(e['hut']) not in have: self.huts.append(dict(id=e['id'], name=e['name'], hut=e['hut'], box=e['box'], r=e['r'], path=e['path'], phase=e['phase'], level=e['level'], block=e['block']))
        self.new = [h for h in self.huts if h['phase'] > 1]
        for h in self.new:
            f = A.Blueprint('%s/%s.blueprint' % (V4, h['path'])); ids, _ = f.turned(h['r']); ix = np.array([-1 if s.startswith('structurize:') else self.pal.get(norm(s)) for s in f.names], np.int32)[ids]; x0, y0, z0, x1, y1, z1 = h['box']; c = b.cut(x0, x1, y0, y1, z0, z1); v = b.ids[c]
            if v.shape == ix.shape: b.ids[c] = np.where(ix >= 0, ix, v)

    def fresh(self):
        """shapes of all block names known by now (the list of names grows while other worlds are read)"""
        if getattr(self, '_n', 0) != len(self.pal.names): self._lo, self._hi = self.sh.arrays(self.pal); self._n = len(self.pal.names)
        return self._lo, self._hi
    lo = property(lambda s: s.fresh()[0]); hi = property(lambda s: s.fresh()[1])

    # ---- which cell belongs to whom
    def owners_map(self):
        """why[y, z, x] over the box: 0 nobody's plan, 2..6 the last ground pack that changes the cell, 11 a phase 1 building box, 12.. = 10 + phase of a new building box; want[y, z, x] = planned state (index into pal) or -1"""
        if hasattr(self, 'why'): return self.why, self.want
        b = self.b; why = np.zeros(b.ids.shape, np.uint8); want = np.full(b.ids.shape, -1, np.int32); self.outside_box = collections.Counter()
        for n, k, _ in PH:
            if k not in self.target or n not in self.phases: continue
            q = np.load(self.target[k]); st = np.array([self.pal.get(norm(s)) for s in json.loads(bytes(q['states']).decode())], np.int32); o = [int(v) for v in q['origin']]; ch = q['changed']; y, z, x = np.nonzero(ch); T = st[q['T'][y, z, x]]; y, z, x = y + o[1] - Y0, z + o[2] - Z0, x + o[0] - X0
            i = (y >= 0) & (y < why.shape[0]) & (z >= 0) & (z < why.shape[1]) & (x >= 0) & (x < why.shape[2]); self.outside_box[k] = int((~i).sum()); why[y[i], z[i], x[i]] = n; want[y[i], z[i], x[i]] = T[i]
        for h in sorted(self.huts, key=lambda h: h['phase']):
            k = h['box']; i = b.cut(max(k[0], X0), min(k[3], X1), max(k[1], Y0), min(k[4], Y1), max(k[2], Z0), min(k[5], Z1)); why[i] = 10 + h['phase']; want[i] = -1 if h['phase'] > 1 else want[i]
        self.why, self.want = why, want; return why, want

    def spaces(self):
        """air boxes of halls and ways of the standing phases: [(name, phase, box)]"""
        out = []; P = self.plan
        for h in P['halls']:
            q = h['air']; out += [(h['name'], h.get('phase', 1), tuple(k)) for k in (q if isinstance(q[0], list) else [q])]
        out += [('Tunnel 1', 1, (-1237, 69, 4693, -1217, 78, 4849)), ('Tunnel 2', 1, (-1216, 69, 4765, -1197, 78, 4849)), ('Tunnel 3', 1, (-1302, 69, 4850, -1197, 78, 4869)), ('East drive', 1, (-1212, 69, 4781, -1164, 77, 4791)), ('East drive', 1, (-1212, 69, 4781, -1201, 77, 4820))] + [(d['name'], d.get('phase', 1), tuple(d['air'])) for d in P['doors']]
        for w in P['ways']:
            if w.get('phase', 1) == 1 or w['kind'] in ('ramp', 'cable', 'stairs'): continue
            r = w['width'] / 2.
            for (x, y, z), (u, v, t) in zip(w['path'], w['path'][1:]): out.append((w['name'], w['phase'], (int(math.ceil(min(x, u) - r)) if x == u else int(min(x, u)), int(min(y, v)), int(math.ceil(min(z, t) - r)) if z == t else int(min(z, t)), int(math.floor(max(x, u) + r)) if x == u else int(max(x, u)), int(max(y, v)) + w['height'] - 1, int(math.floor(max(z, t) + r)) if z == t else int(max(z, t)))))
        return [q for q in out if q[1] in self.phases]

    def surfaces(self):
        """the plan's roads, squares and ways as (id, phase, kind, {(x, z): height of the feet}, follows the ground), drawn by the plan's own tool (plancells.py)"""
        import pickle, subprocess
        f = H + '/plancells.pkl'
        if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(self.a.plan): subprocess.run([sys.executable, H + '/plancells.py', self.a.plan], check=True, stdout=subprocess.DEVNULL)
        return [(i, p, kind, dict(zip(zip(x, z), h)), g) for i, (p, kind, x, z, h, g) in pickle.load(open(f, 'rb')).items() if p in self.phases]

    def walkers(self):
        """every place a person reaches on foot from the road behind the hangars: steps of one block, doors open"""
        if not hasattr(self, 'wk'): s = L1.support(self.b, self.W, -1137, 4843, 70, .6); self.wk = L1.flood(self.W, self.WC, [s] if s else [], 1.8, 1.0, 1.0)
        return self.wk

    def near(self, x, z, y, r=2, dy=1.6):
        """can a person get next to this place"""
        wk = self.walkers(); a0, a1, c0, c1 = max(x - r, X0) - X0, min(x + r, X1) - X0 + 1, max(z - r, Z0) - Z0, min(z + r, Z1) - Z0 + 1
        return a0 < a1 and c0 < c1 and bool((wk[:, c0:c1, a0:a1] & (np.abs(np.nan_to_num(self.W[:, c0:c1, a0:a1], nan=1e9) - y) <= dy)).any())


# ---------------------------------------------------------------- the owner's own things
MACHINE = re.compile(r'^(create|createaddition|createcasing|create_.*|tfmg|mekanism.*|refinedstorage.*|computercraft|sable.*|simulated|offroad|aeronautics|createbigcannons|cbc.*|rechiseled.*|torchmaster|megacells|ae2|industrialforegoing.*|.*storage.*|minecolonies_compatibility):')


def owners_cells(B):
    """cells where the owner has changed something since phase 1 was finished in the lab: real copy against the finished rehearsal of phase 1, natural changes left out: {(x, y, z): state now}"""
    if not os.path.isdir(S + '/dress/runs/13/world/region'): return {tuple(q[:3]): q[3] for q in json.load(open(H + '/data/owner_cells.json'))}          # on the farm: the list made here (owner_list.py)
    lab = A.Box(A.Regions(S + '/dress/runs/13/world/region'), B.pal, X0, X1, Y0, Y1, Z0, Z1, False, False); d = np.argwhere(lab.ids != B.b0.ids); out = {}; nm = B.pal.names
    for y, z, x in d.tolist():
        u, v = nm[lab.ids[y, z, x]], nm[B.b0.ids[y, z, x]]; p, q = A.base(u), A.base(v)
        if p == q and not MACHINE.match(p) or any(re.search(i, p) and re.search(j, q) for i, j in L1.NOISE) or 'constructiontape' in q or 'constructiontape' in p or p.split('/')[-1] == q.split('/')[-1]: continue
        if B.b0.ids[y, z, x] == B.pal.get('missing') or lab.ids[y, z, x] == B.pal.get('missing'): continue
        out[x + X0, y + Y0, z + Z0] = v
    return out


def owner(B):
    why, want = B.owners_map(); own = owners_cells(B); b = B.b; nm = B.pal.names; lost = []; inplan = []
    for (x, y, z), v in own.items():
        c = (y - Y0, z - Z0, x - X0); w = nm[b.ids[c]]
        if A.base(w) != A.base(v): lost.append(((x, y, z), short(v)[:40], short(w)[:40], int(why[c])))
        elif why[c] and why[c] != 11: inplan.append((x, y, z))
    res('o1 what the owner built by hand since the first evening', not lost, '%d cells (against the finished first evening): other block now %d %s; cells of it that a plan touches at all: %d %s' % (len(own), len(lost), lost[:8], len(inplan), inplan[:4]))
    # every machine, chest, cable, torch: all worlds chunks of the copy
    fake = argparse.Namespace(n=B.a.n, before=B.before, world=B.world); pal = A.Palette(); t = time.time(); D, E0, E1, n, gone = L1.differences(fake, pal); names = np.array([A.base(s) for s in pal.names]); y, z, x = D[:, 1] - Y0, D[:, 2] - Z0, D[:, 0] - X0; i = (y >= 0) & (y < why.shape[0]) & (z >= 0) & (z < why.shape[1]) & (x >= 0) & (x < why.shape[2]); w = np.zeros(len(D), np.uint8); w[i] = why[y[i], z[i], x[i]]
    for k, f in B.target.items():                                                                       # planned cells outside the looked-at box
        q = np.load(f); o = [int(v) for v in q['origin']]; ch = q['changed']; a1, a2, a3 = D[:, 1] - o[1], D[:, 2] - o[2], D[:, 0] - o[0]; m = (a1 >= 0) & (a1 < ch.shape[0]) & (a2 >= 0) & (a2 < ch.shape[1]) & (a3 >= 0) & (a3 < ch.shape[2]); m[m] = ch[a1[m], a2[m], a3[m]]; w[m & (w == 0)] = 2
    for h in B.huts: k = h['box']; w[(D[:, 0] >= k[0]) & (D[:, 0] <= k[3]) & (D[:, 1] >= k[1]) & (D[:, 1] <= k[4]) & (D[:, 2] >= k[2]) & (D[:, 2] <= k[5])] = 10 + h['phase']
    B.D, B.Dw, B.Dn = D, w, pal
    res('o2 the copy is complete', not gone, '%d chunks looked at, %d gone afterwards; %d cells differ: %s; %d in no plan (%.0f s)' % (n, len(gone), len(D), ', '.join('%s %d' % ({2: 'camp', 3: 'great hall', 4: 'works', 5: 'garrison', 6: 'hilltop', 11: 'phase 1 buildings'}.get(k, 'new buildings of phase %d' % (k - 10)), (w == k).sum()) for k in sorted(set(w.tolist()) - {0})), (w == 0).sum(), time.time() - t))
    have = {(rx * 32 + i % 32, rz * 32 + i // 32) for rx, rz in L1.chunks_of(B.before + '/region') for r0 in [A.Regions(B.before + '/region').data(rx, rz)] for i in range(1024) if r0[4 * i:4 * i + 3] != b'\0\0\0'}; q0 = D[w == 0]
    edge = np.array([z >= 319 or any((x + i, z + j) not in have for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, z in zip((q0[:, 0] >> 4).tolist(), (q0[:, 2] >> 4).tolist())], bool) if len(q0) else np.zeros(0, bool); pairs = collections.defaultdict(list); noise = state = felled = dug = 0
    for x, y, z, p, q in q0[~edge].tolist():
        u, v = names[p], names[q]
        if u == v: state += 1; continue
        if any(re.search(i, u) and re.search(j, v) for i, j in L1.NOISE) or 'constructiontape' in u or 'constructiontape' in v: noise += 1; continue
        if z >= 4990 and u.endswith('_log') and re.search('air$|leaves$|sapling$', v): felled += 1; continue          # the forester works in the wood south of the fence
        if -1165 <= x <= -1105 and 4990 <= z <= 5060 and y < 69 and re.search('ladder$|air$|cobble|torch$|planks$|fence$|_slab$', v): dug += 1; continue          # the miner's own shaft under the mine
        pairs[u + ' > ' + v].append((x, y, z))
    ender = [(k, q) for k, v in pairs.items() for q in v if re.match(r'minecraft:(grass_block|dirt|sand|red_sand|gravel|clay|podzol|mycelium|pumpkin|melon|brown_mushroom|red_mushroom|dandelion|poppy|cactus|tnt|moss_block|rooted_dirt|mud) > minecraft:air$', k) or re.match(r'minecraft:air > minecraft:(grass_block|dirt|sand|gravel|clay|pumpkin|melon)$', k)]
    if len(ender) <= 4: [pairs[k].remove(q) for k, q in ender]; pairs = {k: v for k, v in pairs.items() if v}                              # single blocks: endermen carry them about at night (seen in d1night: one of them held the grass block)
    else: ender = []
    s = sorted(pairs.items(), key=lambda q: -len(q[1]))[:12]; res('o3 nothing outside the plans changed', not pairs, '%d cells outside every plan differ: %d natural (grass, leaves, water), %d only in their state, %d at the edge of the copy (lab effect), %d of trees the forester has felled, %d in the miner\'s shaft, %d single blocks as endermen carry them %s, %d others: %s' % (len(q0), noise, state, edge.sum(), felled, dug, len(ender), [q for _, q in ender][:4], sum(map(len, pairs.values())), '; '.join('%s %d at %s' % (k, len(v), v[:2]) for k, v in s)))
    skip = re.compile(r'lootr|mob_spawner|trial_spawner|sculk|bed$|campfire|beehive|bee_nest|decorated_pot|brushable|suspicious|minecolonies:|structurize:|sign$'); e0 = {k: v for k, v in E0.items() if not skip.search(v['id'])}; w0 = {}; rows = []; inv = []
    for (x, y, z), v in e0.items():
        c = (y - Y0, z - Z0, x - X0); k = int(why[c]) if 0 <= c[0] < why.shape[0] and 0 <= c[1] < why.shape[1] and 0 <= c[2] < why.shape[2] else 0; u = E1.get((x, y, z))
        if u is not None and u['id'].startswith('lootr:') and 'LootTable' in v: continue
        if u is None or u['id'] != v['id']: rows.append(((x, y, z), short(v['id']), short(u['id']) if u else 'nothing', k))
        elif k != 11 and L1.items(u) != L1.items(v): inv.append(((x, y, z), short(v['id']), L1.items(v)[:90], L1.items(u)[:90]))
    ours = [q for q in rows if q[3] in (2, 3, 4, 5, 6) or q[3] > 11]; other = [q for q in rows if q not in ours]; c = collections.Counter(short(v['id']) for v in e0.values())
    res('o4 machines, chests, cables, torches', not other, '%d blocks with contents of their own before (%s ...); gone or replaced where no plan is: %d %s; inside a plan (blocks of the first evening that the plan opens again, to be looked at): %d %s' % (len(e0), top(c, 8), len(other), other[:8], len(ours), ours[:8]))
    res('o5 contents of chests and machines outside the houses', not inv or None, 'other items inside than before: %d %s' % (len(inv), inv[:4])); P = [q for q in own if MACHINE.match(own[q])]; print('   machines among the cells of the owner: %d' % len(P))
    f0, f1 = A.entities(B.before + '/entities'), A.entities(B.world + '/entities'); keep = re.compile(r'contraption|minecart|glue|item_frame|armor_stand|boat|painting|package|cannon|carriage|drone|_rover|airship|leash'); f = lambda E: collections.Counter((e[0], round(e[1]), round(e[2]), round(e[3])) for e in E if keep.search(e[0]) and 4096 < e[3] < 5120); u, v = f(f0), f(f1); miss = u - v; res('o6 parked and placed things', not miss, 'carts, contraptions, glue, frames before %d, after %d; missing: %s; new: %s' % (sum(u.values()), sum(v.values()), list(miss)[:6], list(v - u)[:6]))
    fb = [e[:4] for e in f1 if e[0] == 'minecraft:falling_block' and X0 < e[1] < X1]; it = [e for e in f1 if e[0] == 'minecraft:item' and X0 < e[1] < X1 and Z0 < e[3] < Z1 and e[2] > 60]; res('o7 no falling blocks, litter', not fb, 'falling blocks saved: %d %s; items lying about: %d (%s)' % (len(fb), fb[:3], len(it), collections.Counter(A.plain(e[4]).get('Item', {}).get('id') for e in it).most_common(8)))


def cells(B):
    """every planned cell of every ground pack, in the finished world: the last pack that touches a cell counts, houses excepted"""
    why, want = B.owners_map(); b = B.b; nm = B.pal.names
    if not B.target: return res('c0 the planned ground', None, 'no target.npz in the parts folder')
    bs = np.array([A.base(s) for s in nm]); m = (want >= 0) & (why < 10); x = m & (b.ids != want); y_, z_, x_ = np.nonzero(x); bad = collections.defaultdict(list); soft = state = 0
    for y, z, i in zip(y_.tolist(), z_.tolist(), x_.tolist()):
        u, v = nm[want[y, z, i]], nm[b.ids[y, z, i]]; p, q = A.base(u), A.base(v)
        if p == q: state += 1; continue
        if re.match(r'minecraft:(grass_block|dirt)$', p) and re.match(r'minecraft:(grass_block|dirt|dirt_path)$', q) or re.search('leaves', p) and q == 'minecraft:air' or p == 'minecraft:air' and re.search(r'vine|grass|snow|leaf_pile|mushroom|fern|flower', q) or p.split('/')[-1].split(':')[-1] == q.split('/')[-1].split(':')[-1]: soft += 1; continue
        bad[int(why[y, z, i])].append(((i + X0, y + Y0, z + Z0), short(p), short(q)))
    marks = {tuple(h['hut'][:3]) for h in B.new} | {(h['hut'][0], h['hut'][1] + 1, h['hut'][2]) for h in B.new}; own = owners_cells(B) if any(bad.values()) else {}; his = lambda c: c in own and A.base(b.at(*c)) == A.base(B.b0.at(*c))          # a block the owner has set himself and the pack has left alone: that is right
    for n, k, t in PH:
        if k not in B.target or n not in B.phases: continue
        v = [q for q in bad.get(n, []) if q[0] not in marks]; left = [q for q in v if his(q[0])]; v = [q for q in v if q not in left]; tot = int((m & (why == n)).sum()); res('c%d the ground of phase %d as planned' % (n, n), not v, '%s: %d cells of the plan (without the lots, cells outside my box %d): other block %d %s %s%s' % (t, tot, B.outside_box[k], len(v), top(collections.Counter((q[1], q[2]) for q in v), 5), v[:4], '; left alone because the owner has set them himself: %d %s' % (len(left), [(q[0], q[2]) for q in left[:4]]) if left else ''))
    print('   grass, leaves and the like: %d, only another state: %d' % (soft, state)); lots = [h['name'] for h in B.new if 'yellow_concrete' in b.at(*h['hut'])]; res('c7 no building mark is left', not lots, 'yellow blocks still standing on hut places: %s' % (lots or 'none'))


# ---------------------------------------------------------------- driving
def drivable(h, ceil, width, length, height, N, tilt=False):
    """ok[heading, 2z, 2x]: closed floor under every covered block, no step over half a block inside the body, free up to `height` above its highest floor block; tilt = on a slope: the body lies along the floor,
    so the free height counts above every single block (half a block more than the body, as the WORKS team measured with the real Humvee)"""
    nz, nx = h.shape; has = ~np.isnan(h); H0 = np.where(has, h, -1e3).astype(np.float32); C0 = np.where(has, ceil, -1e3).astype(np.float32); F0 = C0 - H0; ok = np.zeros((N, 2 * nz, 2 * nx), bool); ex = np.zeros_like(has); ez = np.zeros_like(has); ex[:, :-1] = np.abs(H0[:, 1:] - H0[:, :-1]) > .5 + 1e-3; ez[:-1] = np.abs(H0[1:] - H0[:-1]) > .5 + 1e-3
    def shift(a, dz, dx, fill):
        o = np.full(a.shape, fill, a.dtype); z0, z1, x0, x1 = max(0, -dz), min(nz, nz - dz), max(0, -dx), min(nx, nx - dx)
        if z0 < z1 and x0 < x1: o[z0:z1, x0:x1] = a[z0 + dz:z1 + dz, x0 + dx:x1 + dx]
        return o
    for (k, fz, fx), cells in L1.footprints(width, length, N).items():
        cs = set(cells); g = np.ones((nz, nx), bool); hi = np.full((nz, nx), -1e6, np.float32); lo = np.full((nz, nx), 1e6, np.float32)
        for dz, dx in cells:
            g &= shift(has, dz, dx, False)
            if tilt: lo = np.minimum(lo, shift(F0, dz, dx, -1e3))
            else: hi = np.maximum(hi, shift(H0, dz, dx, -1e3)); lo = np.minimum(lo, shift(C0, dz, dx, -1e3))
            if (dz, dx + 1) in cs: g &= ~shift(ex, dz, dx, True)
            if (dz + 1, dx) in cs: g &= ~shift(ez, dz, dx, True)
        ok[k, fz::2, fx::2] = g & (lo >= height + .5 - 1e-3 if tilt else lo - hi >= height - 1e-3)
    return ok


def turns(N, radius):
    """for every heading: straight one block, curve right, curve left: (heading after, dz, dx) in half blocks"""
    dt = 2 * math.pi / N; out = np.zeros((3, N, 3), int)
    for k in range(N):
        t = k * dt; out[0, k] = (k, round(2 * math.sin(t)), round(2 * math.cos(t)))
        for i, s in ((1, 1), (2, -1)): t2 = t + s * dt; cx, cz = -s * math.sin(t) * radius, s * math.cos(t) * radius; out[i, k] = ((k + s) % N, round(2 * (cz - s * math.cos(t2) * radius)), round(2 * (cx + s * math.sin(t2) * radius)))
    return out


def spread(ok, start, N, radius):
    """number of steps from any start pose to every pose, -1 = not reached"""
    M = turns(N, radius); d = np.full(ok.shape, -1, np.int16); f = np.nonzero(start); d[f] = 0; n = 0
    while len(f[0]) and n < 30000:
        n += 1; K, Z, X = [], [], []
        for m in M:
            k, z, x = m[f[0], 0], f[1] + m[f[0], 1], f[2] + m[f[0], 2]; i = (z >= 0) & (z < ok.shape[1]) & (x >= 0) & (x < ok.shape[2]); k, z, x = k[i], z[i], x[i]; i = ok[k, z, x] & (d[k, z, x] < 0); k, z, x = k[i], z[i], x[i]; d[k, z, x] = n; K.append(k); Z.append(z); X.append(x)
        q = np.unique(np.ravel_multi_index((np.concatenate(K), np.concatenate(Z), np.concatenate(X)), ok.shape)); f = np.unravel_index(q, ok.shape)
    return d


def back(d, p, N, radius):
    """the poses before p, back to a start pose"""
    M = turns(N, radius); out = []
    while d[p] > 0:
        for m in M:
            hit = None
            for k in ((p[0]) % N, (p[0] - 1) % N, (p[0] + 1) % N):
                if m[k, 0] != p[0]: continue
                q = (k, p[1] - int(m[k, 1]), p[2] - int(m[k, 2]))
                if 0 <= q[1] < d.shape[1] and 0 <= q[2] < d.shape[2] and d[q] == d[p] - 1: hit = q; break
            if hit: break
        p = hit; out.append(p)
    return out


def drives(B):
    b = B.b; V, VC = B.V, B.VC; ph = B.phases; s = L1.support(b, V, -1137, 4843, 70, .6)
    if not s: return res('d0 the road behind the hangars', False, 'no floor at -1137 4843')
    low = (V >= 66.4) & (V <= 71.6); f = L1.flood(V, VC, [s], 6.0, .5, .5, low); has = f.any(0); j = f.shape[0] - 1 - f[::-1].argmax(0); zz, xx = np.indices(has.shape); h = np.where(has, V[j, zz, xx], np.nan); ceil = np.where(has, V[j, zz, xx] + VC[j, zz, xx], np.nan)
    res('d0 the roads hang together', has.sum() > 3000, 'from the road behind the hangars %d columns can be reached in half-block steps with 6 blocks of air above (heights %.1f to %.1f)' % (has.sum(), np.nanmin(h), np.nanmax(h))); N = 24
    def closed(q, boxes):
        q = q.copy()
        for x0, x1, z0, z1 in boxes: q[z0 - Z0:z1 - Z0 + 1, x0 - X0:x1 - X0 + 1] = np.nan
        return q
    def tour(name, h, ceil, start, goals, shut=(), size=(7, 12, 6), radius=12.5, must=True, tilt=False):
        """start = (x0, x1, z0, z1, heading or None); goals = [(name, x0, x1, z0, z1, heading or None)] one after the other; heading 0 = east, 6 = south, 12 = west, 18 = north. All poses that fulfil one goal are the starts for the next"""
        hh = closed(h, shut); key = (id(h), tuple(shut), size); ok = OK.get(key)
        if ok is None: ok = OK[key] = drivable(hh, ceil, size[0], size[1], size[2], N, tilt)
        def region(g):
            m = np.zeros(ok.shape, bool); ks = range(N) if g[4] is None else [(g[4] + i) % N for i in (-2, -1, 0, 1, 2)]; z0, z1, x0, x1 = max(0, 2 * (g[2] - Z0)), max(0, 2 * (g[3] - Z0) + 1), max(0, 2 * (g[0] - X0)), max(0, 2 * (g[1] - X0) + 1)
            for k in ks: m[k, z0:z1, x0:x1] = True
            return m & ok
        cur = region(start); legs = []
        if not cur.any(): res(name, False if must else None, 'the body cannot even stand at the start'); return None
        for g in goals:
            d = spread(ok, cur, N, radius); hit = region(g[1:]) & (d >= 0)
            if not hit.any():
                k, z, x = np.nonzero(d >= 0); res(name, False if must else None, 'gets as far as x %d..%d, z %d..%d, but not to: %s; done before: %s' % (x.min() // 2 + X0, x.max() // 2 + X0, z.min() // 2 + Z0, z.max() // 2 + Z0, g[0], [q[0] for q in goals[:goals.index(g)]] or 'nothing')); return None
            legs.append(d); cur = hit
        q = np.where(cur, legs[-1].astype(np.int32), 1 << 30); p = tuple(int(v) for v in np.unravel_index(q.argmin(), q.shape)); way = [p]
        for d in legs[::-1]: way += back(d, p, N, radius); p = way[-1]
        way = way[::-1]; mid = [(X0 + p[2] / 2, Z0 + p[1] / 2, float(h[min(p[1] // 2, h.shape[0] - 1), min(p[2] // 2, h.shape[1] - 1)])) for p in way]; ln = sum(math.dist(mid[i][:2], mid[i + 1][:2]) for i in range(len(mid) - 1)); fp = L1.footprints(size[0], size[1], N); c = sorted({(p[1] // 2 + dz, p[2] // 2 + dx) for p in way for dz, dx in fp[p[0], p[1] % 2, p[2] % 2]})
        res(name, True, 'a body %d wide, %d long, %d high with curves of %s blocks: %.0f blocks of way over %s; floor heights %.1f to %.1f' % (*size, radius, ln, ' - '.join(g[0] for g in goals), min(q[2] for q in mid), max(q[2] for q in mid)))
        with open('%s/runs/%s/q_sweep_%s.txt' % (H, B.a.n, name.split()[0]), 'w') as o:
            for z, x in c:
                if not math.isnan(h[z, x]): o.write('%d %.2f %d %d %.2f %d\n' % (x + X0, h[z, x] + .02, z + Z0, x + X0 + 1, h[z, x] + 5.4, z + Z0 + 1))
        B.ways = getattr(B, 'ways', []) + [(name, [q[:2] for q in mid])]; return way
    OK = {}
    gate = (-1126, -1116, 4838, 4849, 12); yard = ('yard', -1191, -1172, 4846, 4872, None); direct = (-1168, -1163, 4836, 4866)
    tour('d1 the loop of the first evening', h, ceil, gate, [('East gate', -1171, -1163, 4781, 4791, None), ('main drive', -1212, -1200, 4800, 4840, None), ('main gate', -1199, -1196, 4853, 4866, None), yard], [direct]); tour('d1b the direct road', h, ceil, gate, [yard], [(-1171, -1162, 4776, 4800)])
    if 2 in ph:
        lane = (-1143, -1134, 4866, 4900, 6); tour('d2 camp round', h, ceil, gate, [('gate lane south', -1143, -1133, 4880, 4900, 6), ('camp street east', -1130, -1118, 4914, 4928, 0), ('south road south', -1120, -1108, 4936, 4948, 6), ('back street west', -1150, -1135, 4951, 4965, 12), ('center lane north', -1166, -1156, 4930, 4945, 18), ('camp street west', -1190, -1178, 4914, 4928, 12)]); tour('d2b south road to its end', h, ceil, lane, [('south road', -1120, -1108, 4930, 4945, 6), ('end of the south road', -1120, -1108, 5022, 5034, 6)]); tour('d2c yard to camp street', h, ceil, (-1191, -1172, 4846, 4872, None), [('gate lane south', -1143, -1133, 4880, 4900, 6), ('camp street west', -1190, -1178, 4914, 4928, 12)])
    if 3 in ph:
        tour('d3 the big round', h, ceil, (-1200, -1185, 4915, 4927, 12), [('south door', -1243, -1230, 4916, 4926, 12), ('Great Hall', -1280, -1260, 4914, 4943, None), ('hall street', -1304, -1288, 4914, 4927, 12), ('west road north', -1317, -1305, 4860, 4895, 18), ('works street, south end', -1280, -1265, 4831, 4847, None), ('tunnel 3 east', -1240, -1225, 4850, 4869, 0), ('main gate', -1199, -1196, 4853, 4866, None)])
        tour('d3b the big round the other way', h, ceil, (-1191, -1172, 4846, 4872, 12), [('main gate', -1204, -1198, 4853, 4866, None), ('tunnel 3 west', -1250, -1235, 4850, 4869, 12), ('works street, south end', -1280, -1265, 4831, 4847, None), ('west road south', -1317, -1305, 4860, 4895, 6), ('hall street', -1304, -1288, 4914, 4927, 0), ('Great Hall', -1280, -1260, 4914, 4943, None), ('south door', -1243, -1230, 4916, 4926, 0), ('camp street', -1200, -1185, 4915, 4927, 0)])
    if 4 in ph:
        tour('d4 the truck round', h, ceil, (-1191, -1172, 4846, 4872, 12), [('main gate', -1204, -1198, 4853, 4866, None), ('tunnel 3 west', -1250, -1235, 4850, 4869, 12), ('works street north', -1280, -1265, 4800, 4825, 18), ('cross street east', -1250, -1238, 4764, 4779, 0), ('main street', -1212, -1200, 4795, 4830, None), ('East gate', -1171, -1163, 4781, 4791, None)], [direct]); tour('d4b into the motor pool', h, ceil, (-1280, -1265, 4800, 4825, 18), [('motor pool', -1260, -1241, 4742, 4760, None)]); tour('d4c machine hall', h, ceil, (-1280, -1265, 4790, 4825, None), [('machine hall', -1258, -1243, 4790, 4822, None)], must=False); tour('d4d fuel point', h, ceil, (-1250, -1205, 4850, 4869, None), [('beside the pumps', -1232, -1219, 4860, 4869, None)])
    if 5 in ph: tour('d5 garrison street', h, ceil, (-1120, -1108, 4930, 4950, 6), [('garrison street east', -1070, -1058, 4951, 4965, 0)])
    if 6 in ph:
        route = {}
        for i, _, _, c, _ in B.surfaces():
            if i in ('RAMP', 'HR1', 'HR2', 'HR3', 'HR4', 'HR5', 'SQ1'): route.update({k: (v if i != 'SQ1' else 104.) for k, v in c.items()})
        for x in range(-1284, -1262):
            for z in range(4764, 4780): route.setdefault((x, z), 69.)
        g = np.full(has.shape, np.nan, np.float32)
        for (x, z), v in route.items():
            if X0 <= x <= X1 and Z0 <= z <= Z1: g[z - Z0, x - X0] = v
        near = np.abs(V - g[None]) <= 1.6; s2 = [k for x in range(-1282, -1266) for z in range(4766, 4778) for k in [L1.support(b, V, x, z, 69, .6)] if k]; f2 = L1.flood(V, VC, s2, 6.0, .5, .5, near); h2 = f2.any(0); j2 = f2.shape[0] - 1 - f2[::-1].argmax(0); u = np.where(h2, V[j2, zz, xx], np.nan); c2 = np.where(h2, V[j2, zz, xx] + VC[j2, zz, xx], np.nan); res('d6a the ramp and the hill road hang together', bool(h2[4910 - Z0, -1270 - X0]), '%d columns from the cross street up in half-block steps, heights %.1f to %.1f; the landing square is reached: %s' % (h2.sum(), np.nanmin(u) if h2.any() else -1, np.nanmax(u) if h2.any() else -1, 'yes' if h2[4910 - Z0, -1270 - X0] else 'NO'))
        if h2.any(): tour('d6 up to the landing square', u, c2, (-1284, -1262, 4766, 4777, None), [('ramp', -1326, -1312, 4800, 4840, None), ('hill road, first bend', -1326, -1312, 4872, 4888, None), ('hill road, second bend', -1300, -1286, 4826, 4860, None), ('landing square', -1288, -1252, 4893, 4927, None)], tilt=True); tour('d6b down again', u, c2, (-1288, -1252, 4893, 4927, None), [('hill road', -1274, -1260, 4850, 4880, 18), ('ramp', -1326, -1312, 4800, 4840, 18), ('cross street', -1284, -1262, 4764, 4779, None)], tilt=True)
    json.dump(getattr(B, 'ways', []), open('%s/runs/%s/ways.json' % (H, B.a.n), 'w'))


# ---------------------------------------------------------------- on foot
def walk(B):
    wk = B.walkers(); b = B.b; rows = []; bad = []
    for q in B.huts:
        x, y, z = q['hut']; hb = b.at(x, y, z); kind = str(q.get('block', '')); stands = not kind.startswith('minecolonies:blockhut') or 'blockhut' in hb; r = B.near(x, z, y, 2, 1.6); d = L1.front_doors(b_view(B), dict(q, turn=('NONE', 'R90', 'R180', 'R270')[q['r']])); k = q['box']; dx, dz = L1.FRONT[q['r']]
        dr = [any((lambda c: c and wk[c])(L1.support(b, B.W, x_ + dx * i, z_ + dz * i, y_, 1.6)) for i in (1, 2, 3)) for x_, y_, z_, _ in d if X0 + 4 < x_ < X1 - 4 and Z0 + 4 < z_ < Z1 - 4]; good = stands and r; rows.append('%s %s: hut block %s, reached on foot %s, front doors %d (reached %d)%s' % (q['id'], q['name'], 'stands' if stands else 'MISSING (%s)' % hb, 'yes' if r else 'NO', len(d), sum(dr), '' if good else '  <<<')); good or bad.append(q['name'])
    res('w1 every building reached on foot from the airbase', not bad, '%d buildings, not good: %s' % (len(B.huts), bad or 'none') + ''.join('\n        ' + r for r in rows if '<<<' in r or B.a.n == 'all')); miss = []; n = 0; off = []
    for i, p, kind, c, ground in B.surfaces():
        if kind == 'vehicle' and p == 1: continue
        if not ground:                                                                                  # is the floor where the plan has it
            v = collections.Counter()
            for (x, z), h in c.items():
                if X0 + 1 < x < X1 - 1 and Z0 + 1 < z < Z1 - 1:
                    q = B.V[:, z - Z0, x - X0]; q = q[~np.isnan(q) & (np.abs(np.nan_to_num(q, nan=-99) - h) < 1.6)]; d = float(q[np.abs(q - h).argmin()] - h) if len(q) else None; v[None if d is None else round(d * 2) / 2] += 1
            w = {k: n_ for k, n_ in v.items() if k != 0}
            if w and sum(w.values()) > 2: off.append('%s (phase %d): %s' % (i, p, ', '.join('%d of %d columns %s' % (n_, sum(v.values()), 'without a floor there' if k is None else '%+.1f' % k) for k, n_ in sorted(w.items(), key=lambda q: -q[1]))))
        t = [k for k in c if X0 + 1 < k[0] < X1 - 1 and Z0 + 1 < k[1] < Z1 - 1]; got = sum(any(wk[:, z - Z0, x - X0] & (np.abs(np.nan_to_num(B.W[:, z - Z0, x - X0], nan=-99) - c[x, z]) <= (9 if ground else 2.1))) for x, z in t); n += 1
        if got < .8 * len(t): miss.append('%s: %d of %d columns' % (i, got, len(t)))
    res('w2 every street, path and way can be walked', not miss, '%d surfaces of the plan; less than 80 %% of the columns reached: %s' % (n, miss or 'none')); P = []
    res('w4 floors at the height of the plan', not off or None, 'difference between the real floor and the plan (feet): %s' % (off or 'none'))
    if 3 in B.phases: P += [('stairs of the Great Hall, top', -1248, 98, 4931), ('gallery', -1260, 84, 4915), ('magazine 1', -1326, 69, 4864), ('magazine 2', -1326, 69, 4876), ('west road', -1311, 69, 4880)]
    if 2 in B.phases: P += [('hilltop tower', -1244, 104, 4920), ('north tower', -1139, 70, 4748), ('south gate walk', -1090, 70, 5017), ('fields', -1184, 66, 4986)]
    if 4 in B.phases: P += [('ridge tower', -1254, 103, 4835), ('machine hall', -1252, 69, 4800), ('motor pool', -1250, 69, 4750), ('fuel point', -1226, 69, 4872)]
    if 5 in B.phases: P += [('garrison street', -1060, 70, 4958), ('pilots', -1138, 70, 4741)]
    if 6 in B.phases: P += [('landing square', -1270, 104, 4910), ('radar', -1296, 101, 4940), ('memorial', -1272, 103, 4935)]
    no = [q for q in P if not B.near(q[1], q[3], q[2], 3, 2.6)]; res('w3 the places a visitor wants to see', not no, '%d places; not reached on foot: %s' % (len(P), no or 'none'))


class b_view:
    """what front_doors of the old library wants to see"""
    def __init__(self, B): self.b = B.b if not isinstance(B.b, b_box) else B.b; self.b = b_box(B.b)


class b_box:
    def __init__(self, b): self.q = b
    def at(self, x, y, z): return self.q.at(x, y, z) if X0 <= x <= X1 and Y0 <= y <= Y1 and Z0 <= z <= Z1 else 'missing'


def ask_all(B):
    """overlay mode (no light known yet): the living world is asked at midnight about EVERY place to stand in halls, houses, on new streets and squares"""
    wk = B.walkers(); why, _ = B.owners_map(); ny = wk.shape[0]; zz, xx = np.indices(wk.shape[1:]); f = np.clip(np.floor(np.nan_to_num(B.W, nan=Y0) + 1e-3).astype(int) - Y0, 1, ny - 2); m = np.zeros(wk.shape, bool); new = (why >= 2) & (why <= 6) | (why > 10)
    for j in range(ny): m[j] = new[f[j], zz, xx] | new[f[j] - 1, zz, xx]
    for n, p, k in B.spaces(): c = B.b.cut(max(k[0], X0), min(k[3], X1), max(k[1], Y0), min(k[4], Y1), max(k[2], Z0), min(k[5], Z1)); q = (slice(None),) + c[1:]; m[q] |= (B.W[q] >= k[1] - 1.1) & (B.W[q] <= k[4])
    j, z, x = np.nonzero(m & wk); h = B.W[j, z, x]; q = sorted({(int(a) + X0, int(math.floor(c + 1e-3)), int(d) + Z0) for a, c, d in zip(x, h, z)}); open('%s/runs/%s/q_spawn.txt' % (H, B.a.n), 'w').write(''.join('%d %d %d\n' % k for k in q)); print('   questions for the night: %d places in halls, houses and on new ground' % len(q))


def light(B):
    if B.a.overlay: return ask_all(B)
    wk = B.walkers(); b = B.b; lots = np.zeros(wk.shape, bool); ny = wk.shape[0]
    for h in B.huts: k = h['box']; lots[max(0, k[1] - Y0):k[4] - Y0 + 1, max(0, k[2] - Z0):k[5] - Z0 + 1, max(0, k[0] - X0):k[3] - X0 + 1] = True
    f = np.clip(np.floor(np.nan_to_num(B.W, nan=Y0) + 1e-3).astype(int) - Y0, 0, ny - 2); zz, xx = np.indices(wk.shape[1:]); bl = np.zeros(wk.shape, np.uint8)
    for j in range(ny): bl[j] = np.maximum(b.bl[f[j], zz, xx], b.bl[f[j] + 1, zz, xx])
    inlot = np.zeros(wk.shape, bool)
    for j in range(ny): inlot[j] = lots[f[j], zz, xx]
    for p in B.phases:
        m = np.zeros(wk.shape, bool); names = collections.Counter()
        for n, q, k in B.spaces():
            if q != p: continue
            c = b.cut(max(k[0], X0), min(k[3], X1), Y0, Y1, max(k[2], Z0), min(k[5], Z1)); m[c] |= (B.W[c] >= k[1] - 1.1) & (B.W[c] <= k[1] + 1.1) | (B.W[c] >= k[1] - 1.1) & (B.W[c] <= k[4]) & (p > 1)
        m &= wk & ~inlot; d = m & (bl < 8); j, z, x = np.nonzero(d)
        if m.any(): res('l%d light in the halls of phase %d' % (p, p), bl[m].min() >= 7 if p > 1 else (not d.any() or None), '%d places to stand (without the buildings), lowest block light %d, under 8: %d %s' % (m.sum(), bl[m].min(), d.sum(), [(int(q) + X0, round(float(B.W[i, r, q]), 1), int(r) + Z0, int(bl[i, r, q])) for i, r, q in zip(j, z, x)][:8]))
    out = []
    for i, p, kind, c, ground in B.surfaces():
        if p == 1 or kind not in ('road',) or ground: continue
        t = [(x, z) for x, z in c if X0 < x < X1 and Z0 < z < Z1]; v = []
        for x, z in t:
            q = np.nonzero(wk[:, z - Z0, x - X0] & (np.abs(np.nan_to_num(B.W[:, z - Z0, x - X0], nan=-99) - c[x, z]) <= 2.1))[0]
            if len(q) and not inlot[q[0], z - Z0, x - X0]: v.append(int(bl[q[0], z - Z0, x - X0]))
        if v: out.append((i, min(v), sum(q == 0 for q in v), len(v)))
    res('l8 streets outside', None, 'street, lowest block light, columns with light 0, columns: %s' % out); B.bl8 = bl; B.inlot = inlot
    # questions for the game: every place where a body can stand on foot in the base, streets and houses included, natural ground too (sorted later)
    keep = wk.copy(); j, z, x = np.nonzero(keep); h = B.W[j, z, x]; q = sorted({(int(a) + X0, int(math.floor(c + 1e-3)), int(d) + Z0) for a, c, d in zip(x, h, z)}); dark = [k for k in q if Y0 <= k[1] <= Y1 and b.bl[k[1] - Y0, k[2] - Z0, k[0] - X0] == 0]
    open('%s/runs/%s/q_spawn.txt' % (H, B.a.n), 'w').write(''.join('%d %d %d\n' % k for k in dark)); res('l9 places with no lamp light at all', None, '%d of %d places a person can stand on; the game is asked at midnight which of them let a monster appear' % (len(dark), len(q)))


def fluid(B):
    b = B.b; nm = b.pal.names; fl = b.pal.mask(L1.fluid)[b.ids]; hall = np.zeros(b.ids.shape, bool)
    for n, p, k in B.spaces(): hall[b.cut(max(k[0], X0), min(k[3], X1), k[1], min(k[4], Y1), max(k[2], Z0), min(k[5], Z1))] = True
    lots = np.zeros(b.ids.shape, bool)
    for h in B.huts: k = h['box']; lots[b.cut(max(k[0], X0), min(k[3], X1), max(k[1], Y0), min(k[4], Y1), max(k[2], Z0), min(k[5], Z1))] = True
    free = B.hi[b.ids] < -5; i = fl & hall & ~lots; w = lambda m: [(int(x) + X0, int(y) + Y0, int(z) + Z0, short(nm[b.ids[y, z, x]])) for y, z, x in np.argwhere(m)[:6]]; res('f1 no water or lava in the halls', not i.any(), 'cells of fluids inside the planned air boxes: %d %s' % (i.sum(), w(i))); why, want = B.owners_map(); near = (why >= 2) & (why <= 6) | hall
    for _ in range(10):
        q = near.copy()
        for ax in range(3): q |= np.roll(near, 1, ax) | np.roll(near, -1, ax)
        near = q
    fa = b.pal.mask(lambda s: bool(L1.FALLS.search(A.base(s)))); loose = np.zeros(b.ids.shape, bool); loose[1:] = fa[b.ids][1:] & (free | fl)[:-1]; b0 = B.b0; f0 = b.pal.mask(L1.fluid)[b0.ids] | (B.hi[b0.ids] < -5); l0 = np.zeros(b.ids.shape, bool); l0[1:] = fa[b0.ids][1:] & f0[:-1]; m = loose & near & ~l0; res('f2 nothing hangs loose near the work', not m.any(), 'sand, gravel and the like with nothing under it within 10 blocks of the work, new: %d %s' % (m.sum(), w(m)))
    flow = b.pal.mask(lambda s: bool(re.match(r'minecraft:(water|lava)\[level=[1-9]', s))); m = flow[b.ids] & ~flow[b0.ids] & near & ~lots; res('f3 no new running water or lava', not m.any() or None, 'flowing cells near the work that did not flow before: %d %s' % (m.sum(), w(m)))
    gr = b.pal.mask(lambda s: bool(re.search(r'(^|:)(sand|red_sand|gravel)$|concrete_powder', A.base(s)))); g2 = np.zeros(b.ids.shape, bool); t = want >= 0; g2[t] = gr[want[t]]; m = gr[b.ids] & ~gr[b0.ids] & t & ~g2; res('f4 no gravel or sand fallen into finished work', not m.any(), 'cells of the work that hold it although the plan wants something else: %d %s' % (m.sum(), w(m)))


def floats(B):
    b = B.b; solid = b.pal.mask(lambda s: bool(L1.PLANT.search(A.base(s)))) | (B.hi > -5); f, f0 = L1.hanging(b.ids, solid), L1.hanging(B.b0.ids, solid); new = f & ~f0; lv = b.pal.mask(lambda s: 'leaves' in A.base(s))[b.ids]; res('f5 nothing new floats in the air', not (new & ~lv).any() and new.sum() <= 12, 'blocks without any contact to the ground: %d before, %d after, new %d: %s, for example %s' % (f0.sum(), f.sum(), new.sum(), top(collections.Counter(A.base(b.pal.names[i]) for i in b.ids[new])), [(int(x) + X0, int(y) + Y0, int(z) + Z0) for y, z, x in np.argwhere(new)[:6]]))


def pits(B):
    b = B.b; H1, H0 = L1.surface(b, B.sh), L1.surface(B.b0, B.sh)
    def deep(h):
        out = np.zeros(h.shape, bool)
        for w, d in ((1, 1), (2, 1), (1, 2), (2, 2)):
            z, x = h.shape; core = np.full(h.shape, -1e3); rim = np.full(h.shape, 1e3)
            for i in range(-1, w + 1):
                for k in range(-1, d + 1):
                    s = np.full(h.shape, np.nan); z0, z1, x0, x1 = max(0, -i), min(z, z - i), max(0, -k), min(x, x - k); s[z0:z1, x0:x1] = h[z0 + i:z1 + i, x0 + k:x1 + k]
                    if 0 <= i < w and 0 <= k < d: core = np.fmax(core, s)
                    elif 0 <= i < w or 0 <= k < d: rim = np.fmin(rim, s)
            m = (rim - core >= 2.9) & (rim < 1e3) & (core > -1e3)
            for i in range(w):
                for k in range(d): out[i:, k:] |= m[:z - i, :x - k]
        return out
    d1, d0 = deep(H1), deep(H0); ch = np.abs(np.nan_to_num(H1) - np.nan_to_num(H0)) > .01; nr = ch.copy()
    for _ in range(4): k = nr.copy(); k[1:] |= nr[:-1]; k[:-1] |= nr[1:]; k[:, 1:] |= nr[:, :-1]; k[:, :-1] |= nr[:, 1:]; nr = k
    lot = np.zeros(d1.shape, bool)
    for h in B.huts: k = h['box']; lot[max(0, k[2] - Z0):k[5] - Z0 + 1, max(0, k[0] - X0):k[3] - X0 + 1] = True
    n = d1 & ~d0 & nr & ~lot; w = [(int(x) + X0, float(H1[z, x]), int(z) + Z0) for z, x in np.argwhere(n)]; res('p1 no new pits outside', not w, 'holes 1 or 2 blocks wide and 3 or more deep, near changed ground, not there before: %d %s' % (len(w), w[:10]))


def traps(B):
    b = B.b; now, n = L1.trapped(b, B.sh); was, _ = L1.trapped(B.b0, B.sh); new = {k: [y for y in v if not any(abs(y - u) < 3 for u in was.get(k, ()))] for k, v in now.items()}; new = {k: v for k, v in new.items() if v}; F = [g for g in L1.fields(new) if len(g) >= 3]
    txt = lambda g: '%d places x %d..%d z %d..%d y %.0f..%.0f, floor %s' % (len(g), min(k[0] for k in g), max(k[0] for k in g), min(k[1] for k in g), max(k[1] for k in g), min(min(new[k]) for k in g), max(max(new[k]) for k in g), collections.Counter(short(A.base(b.at(k[0], int(math.ceil(min(new[k]))) - 1, k[1]))) for k in g).most_common(2)); B.trap = F
    res('p2 nowhere trapped', not F, 'a player on foot, from anywhere: %d places looked at; without a way out, and that was not so before: %d fields of 3 or more: %s; natural holes without a way out: %d places before, %d now' % (n, len(F), [txt(g) for g in F[:8]] or 'none', sum(map(len, was.values())), sum(map(len, now.values()))))


def blueprint(B):
    """each building against its own file, block names, turned by my own code: phase 1 against version 3 AND against what stood there before (people and couriers use it), new ones against version 4"""
    b = B.b; rows = []; bad = 0; have = np.array([A.base(s) for s in b.pal.names])
    for q in B.huts:
        root = V3 if q['phase'] == 1 else V4; f = '%s/%s.blueprint' % (root, q['path'])
        if not os.path.exists(f): rows.append('%s: no file %s' % (q['name'], q['path'])); bad += 1; continue
        f = A.Blueprint(f); ids, an = f.turned(q['r']); x0, y0, z0, x1, y1, z1 = q['box']
        if ids.shape != (y1 - y0 + 1, z1 - z0 + 1, x1 - x0 + 1): rows.append('%s: size of the file %s, of the box %s' % (q['name'], ids.shape, q['box'])); bad += 1; continue
        if x0 < X0 or x1 > X1 or y0 < Y0 or y1 > Y1 or z0 < Z0 or z1 > Z1: rows.append('%s: outside my box' % q['name']); continue
        w = b.ids[b.cut(x0, x1, y0, y1, z0, z1)]; want = np.array([A.base(s) for s in f.names]); u, v = want[ids], have[w]; ph = np.char.startswith(u, 'structurize:'); d = (u != v) & ~ph; soft = d & (np.isin(u, ['minecraft:grass_block', 'minecraft:dirt', 'minecraft:farmland', 'minecraft:dirt_path']) & np.isin(v, ['minecraft:grass_block', 'minecraft:dirt', 'minecraft:farmland', 'minecraft:dirt_path']) | np.char.endswith(v, '/polished_deepslate_wall') & (u == 'minecraft:polished_deepslate_wall') | (np.char.find(v, 'constructiontape') >= 0))
        if q['phase'] == 1: d &= b.ids[b.cut(x0, x1, y0, y1, z0, z1)] != B.b0.ids[b.cut(x0, x1, y0, y1, z0, z1)]       # what differs from the file AND from this morning
        if re.search(r'field|farmer|lumberjack|cowboy|chicken', q['path']): soft |= d & ((np.char.find(v, 'wheat') >= 0) | (v == 'minecraft:air') | (v == 'minecraft:water'))
        if 'concretemixer' in q['path']: soft |= d & (u == 'minecraft:water')                                  # he puts powder into the water and takes the concrete out
        d &= ~soft; c = collections.Counter(zip(u[d].tolist(), v[d].tolist())); bad += int(d.sum())
        if d.any(): rows.append('%s %s: %d of %d cells: %s, for example %s' % (q['id'], q['path'].split('/')[-1], d.sum(), ids.size, top(c, 4), [(int(x) + x0, int(y) + y0, int(z) + z0) for y, z, x in np.argwhere(d)[:3]]))
    res('b1 buildings against their files', bad == 0, '%d buildings (%d new), %d wrong blocks' % (len(B.huts), len(B.new), bad) + ''.join('\n        ' + r for r in rows))


def signs(B):
    """every sign in the new work: what is written on it"""
    why, _ = B.owners_map(); out = []; odd = []; lots = {tuple(h['hut']) for h in B.new}
    for (x, y, z), t in sorted(B.b.be.items()):
        if not t['id'].endswith('sign'): continue
        w = int(why[y - Y0, z - Z0, x - X0])
        if not 2 <= w <= 6: continue
        L = []
        for side in ('front_text', 'back_text'):
            for m in (t.get(side) or {}).get('messages', []):
                try: v = json.loads(m); v = v if isinstance(v, str) else v.get('text', '') + ''.join(e if isinstance(e, str) else e.get('text', '') for e in v.get('extra', []))
                except ValueError: v = m
                if v: L.append(v)
        s = ' / '.join(L); out.append(((x, y, z), w, s))
        if re.search(r'[^\x20-\x7e]', s) or not s or 'BUILDING PLACE' in s.upper() or not t.get('is_waxed'): odd.append(((x, y, z), s, 'waxed' if t.get('is_waxed') else 'not waxed'))
    res('s1 signs', not odd or None, '%d signs in the new work: %s; empty, strange letters, left over or not fixed: %d %s' % (len(out), sorted({q[2] for q in out})[:60], len(odd), odd[:8]))


# ---------------------------------------------------------------- people
def people(B):
    f = next((g for g in (B.r + '/colony_broken_end.json', B.r + '/colony_evening.json', B.r + '/colony_after.json') if os.path.exists(g)), None)
    if not f: return res('q0 people', None, 'no list of the colony')
    c = json.load(open(f))[0]; z = c['citizens']; b = {q['pos']: q for q in c['buildings']}; P = lambda s: tuple(int(v) for v in s.split()[-3:]); body = [q for q in z if 'at' in q]; wk = B.walkers(); lost = []; wall = []
    for q in body:
        x, y, w = P(q['at'])
        if not (X0 + 3 < x < X1 - 3 and Z0 + 3 < w < Z1 - 3): continue
        if 'miner' in str(q.get('job')) and y < 69: continue                                      # he is down in the shaft he digs himself
        if B.near(x, w, y, 2, 2.6): continue
        k = next((h['box'] for h in B.huts if h['box'][0] <= x <= h['box'][3] and h['box'][1] <= y <= h['box'][4] and h['box'][2] <= w <= h['box'][5]), None)
        if k and any('ladder' in B.pal.names[i] for i in np.unique(B.b.ids[B.b.cut(max(k[0], X0), min(k[3], X1), max(k[1], Y0), min(k[4], Y1), max(k[2], Z0), min(k[5], Z1))])): continue          # upstairs in a house with a ladder
        lost.append((q['name'], q['at'], q.get('job')))
    e = B.r + '/ents_after.txt'
    if os.path.exists(e): wall = [l.split('\t')[7].strip() for l in open(e) if l.startswith('minecolonies:') and l.split('\t')[6] == 'in_wall']
    res('q1 everybody is alive and nobody is buried', len(body) == len(z) and not wall, '%d people, %d with a body; the game says "in a wall" for: %s' % (len(z), len(body), wall or 'nobody')); res('q2 everybody stands where one can walk to', not lost, 'places that cannot be reached on foot from the airbase: %s' % (lost or 'none'))
    want = {tuple(h['hut']): h for h in B.huts if str(h.get('block', '')).startswith('minecolonies:blockhut')}; have = {P(k): q for k, q in b.items()}; miss = [h['name'] for k, h in want.items() if k not in have]; low = ['%s level %d of %d' % (h['name'], have[k]['level'], h['level']) for k, h in want.items() if k in have and (have[k]['level'] != h['level'] or not have[k]['built'])]; more = [q['name'] for k, q in have.items() if k not in want]
    res('q3 the colony knows every building', not miss and not low, '%d buildings in the colony, %d in the plan; unknown to the colony: %s; other level or not built: %s; not in the plan: %s' % (len(have), len(want), miss or 'none', low or 'none', more or 'none')); far = []; homes = collections.Counter()
    for q in z:
        if q.get('work') and q.get('home'):
            d = math.dist(P(q['work'])[::2], P(q['home'])[::2])
            if d > 160: far.append((q['name'], q.get('job', '')[13:], round(d)))
        homes[(q.get('home') or 'none').split(' ')[0]] += 1
    jobs = collections.Counter(str(q.get('job') or 'none').split(':')[-1] for q in z if not q.get('child')); res('q4 jobs and homes', None, '%d people, room for %d; jobs: %s; homes: %s; work farther than 160 blocks from home: %s; work orders open: %s' % (len(z), c['max'], dict(jobs.most_common()), dict(homes), far or 'nobody', [(o['type'], o['path'], o['at']) for o in c['orders']][:4]))
    empty = [q['name'] or q['type'] for q in c['buildings'] if not q['citizens'] and not re.search('townhall|residence|tavern|barracks$|gatehouse|mystical|library|school|stash|postbox', q['type'])]; res('q5 work places without anybody', None, '%d: %s' % (len(empty), empty))


def monsters(B):
    SP = [k for _, _, k in B.spaces()] + [h['box'] for h in B.huts]
    for k, when in (('after', 'end of the evening'), ('morning', 'after the restart')):
        f = '%s/ents_%s.txt' % (B.r, k)
        if not os.path.exists(f): continue
        e = [l.rstrip('\n').split('\t') for l in open(f)]; m = [(q[0], round(float(q[1])), round(float(q[2])), round(float(q[3]))) for q in e if len(q) > 5 and q[5] == 'MONSTER' and any(u[0] <= float(q[1]) <= u[3] + 1 and u[1] - 1 <= float(q[2]) <= u[4] + 1 and u[2] <= float(q[3]) <= u[5] + 1 for u in SP)]; end = [q for q in m if 'enderman' in q[0]]; m = [q for q in m if q not in end]; res('m1 no monster inside, ' + when, not m, 'monsters in halls and buildings: %d %s; endermen (they jump through walls): %d' % (len(m), m[:6], len(end)))


def game(B):
    """the answers of the living world"""
    for f in sorted(glob.glob(B.r + '/a_sweep_*.txt')):
        t = [l.rstrip('\n').split('\t') for l in open(f)]; bad = [q for q in t if q[1] != '0']; res('g1 %s asked in the game' % os.path.basename(f)[8:-4], not bad, "the game's own collision shapes: %d columns of the way from the floor to 5.4 above, blocked: %d %s" % (len(t), len(bad), [q[2][:80] for q in bad[:5]]))
    f = B.r + '/a_spawn.txt'
    if not os.path.exists(f): return
    why, _ = B.owners_map(); SP = B.spaces(); T = [l.rstrip('\n').split('\t') for l in open(f)]; said = [q[0] for q in T if q[0].startswith('#')]; bad = [tuple(int(v) for v in q[0].split()) for q in T if len(q) > 1 and q[1].startswith('SPAWN')]; own = [q for q in ((-1236, 69, 4738), (-1234, 69, 4857), (-1237, 85, 4946)) if 'megatorch' in B.b.at(*q)]; c = collections.defaultdict(list); nat = re.compile(r'grass_block|dirt|podzol|mud$|sand$|gravel|stone$|granite$|andesite$|diorite$|tuff|coarse|rooted|moss_block|leaves|_log|clay|deepslate$|snow|ice|calcite|ore$|water|pumpkin|cobble')
    def where(x, y, z):
        for h in B.huts:
            k = h['box']
            if k[0] <= x <= k[3] and k[1] - 1 <= y <= k[4] and k[2] <= z <= k[5]: return 'building %s' % h['name']
        for n, p, k in SP:
            if k[0] <= x <= k[3] and k[1] - 1 <= y <= k[4] and k[2] <= z <= k[5]: return 'hall ' + n
        w = max(int(why[min(max(y - 1 - Y0, 0), why.shape[0] - 1), z - Z0, x - X0]), int(why[min(max(y - Y0, 0), why.shape[0] - 1), z - Z0, x - X0])) if X0 <= x <= X1 and Z0 <= z <= Z1 else 0; g = A.base(B.b.at(x, y - 1, z)) if Y0 < y <= Y1 else ''
        if nat.search(g): return 'natural ground'
        return 'paved by phase %d' % w if 2 <= w <= 6 else 'paved, old'
    for q in bad: c[where(*q)].append(q)
    hot = {k: v for k, v in c.items() if not k.startswith(('natural', 'paved, old'))}; near = lambda q: any(all(abs(q[i] - m[i]) <= 64 for i in range(3)) for m in own); cov = {k: [q for q in v if near(q)] for k, v in hot.items()}; hot = {k: [q for q in v if not near(q)] for k, v in hot.items()}; hot = {k: v for k, v in hot.items() if v}
    res('g2 no monster can appear in halls, houses and on streets', not hot, 'asked the game at midnight for %d places without lamp light: a monster could appear at %d: %s; of these in halls, houses, on new streets: %s; the same, but inside the reach of the owner\'s own mega torches (the lab has no record of them): %s; %s' % (sum(1 for _ in open(B.r + '/q_spawn.txt')), len(bad), '; '.join('%s %d' % (k, len(v)) for k, v in sorted(c.items(), key=lambda q: -len(q[1]))[:8]) or 'none', {k: (len(v), v[:3]) for k, v in list(hot.items())[:8]} or 'none', {k: len(v) for k, v in cov.items() if v} or 'none', (said or [''])[0][:260]))


def speed(B):
    F = B.facts; b, a = F.get('quiet_before', {}), F.get('quiet_after', {})
    if b and a: res('t1 the bigger base while nothing special happens', a.get('mean_ms', 99) < 40, 'mean tick %s ms before, %s ms after (50 = the limit); longest %s and %s ms; ticks a second %s and %s; java %s and %s MB; heap after cleaning %s MB; entities %s and %s; loaded chunks %s and %s' % (b.get('mean_ms'), a.get('mean_ms'), b.get('longest_ms'), a.get('longest_ms'), b.get('tps'), a.get('tps'), b.get('rss'), a.get('rss'), F.get('heap_after_gc_mb'), b.get('entities'), a.get('entities'), b.get('chunks'), a.get('chunks')))
    P = [q for k, v in F.items() if k.startswith('chain') and isinstance(v, dict) for q in v.get('parts', [])]
    if P: worst = max(P, key=lambda q: q.get('longest_ms') or 0); res('t2 lag while it is built', all((q.get('longest_ms') or 0) < 2000 for q in P), 'for a friend who plays elsewhere: ' + '; '.join('%s %.0f s, %s ticks a second (worst five seconds %s), longest tick %s ms' % (q['part'], q['seconds'], q.get('tps'), q.get('worst_5s_tps'), q.get('longest_ms')) for q in P) + '; the worst: %s' % worst['part'])


def vehicles(B):
    """the owner's assembled vehicles (Humvee, aircraft): the same blocks as before, the same place, nothing built into them; does one stand on a way of the plan"""
    import vehicles as V
    f = lambda d: d + '/sublevels' if os.path.isdir(d + '/sublevels') else d + '/sable/sublevels'; S0, S1 = {}, {}
    for d, o in ((f(B.before), S0), (f(B.world), S1)):
        for p in sorted(glob.glob(d + '/*.slvls')):
            for _, n in V.blobs(p): o[V.ident(n)] = n                               # the last record of a vehicle counts
    b, bad, rows, block = B.b, [], [], []; ways = [(i, p, c) for i, p, k, c, g in B.surfaces() if k != 'cable']

    def inside(m, cells, box):                                                      # solid blocks of the world where the parts of the vehicle are
        o, c, r = m['pose']['orientation'], m['pose']['rotation_point'], m['pose']['position']; out = {}
        for x, y, z in cells:
            v = np.array((x + .5 - c['x'], y + .5 - c['y'], z + .5 - c['z'])); u = np.array((o['x'], o['y'], o['z'])); g = v + 2 * np.cross(u, np.cross(u, v) + o['w'] * v) + (r['x'], r['y'], r['z']); i = tuple(math.floor(s) for s in g)
            if b.x0 <= i[0] <= b.x1 and b.y0 <= i[1] <= b.y1 and b.z0 <= i[2] <= b.z1 and B.hi[box.ids[i[1] - b.y0, i[2] - b.z0, i[0] - b.x0]] > -5: out[i] = box.at(*i)
        return out
    for k, n in S0.items():
        b0, c0, e0 = V.vehicle(n); m = S1.get(k)
        if sum(b0.values()) < 3: continue
        if m is None: bad.append(k); rows.append('%s: %d blocks, GONE' % (k[:8], sum(b0.values()))); continue
        b1, c1, e1 = V.vehicle(m); q0, q1 = n['pose']['position'], m['pose']['position']; mv = math.dist([q0[i] for i in 'xyz'], [q1[i] for i in 'xyz']); had, now = inside(n, e0, B.b0), inside(m, e1, b); new = {i: s for i, s in now.items() if i not in had}
        w1 = m['world_bounds']; hit = sorted({i for i, p, c in ways for (x, z), h in c.items() if w1['minX'] < x < w1['maxX'] and w1['minZ'] < z < w1['maxZ'] and h is not None and w1['minY'] - 2 < h < w1['maxY']}); same = c0 == c1 and set(e0) == set(e1); ok = same and mv < 1.5 and not new; ok or bad.append(k); hit and block.append(k[:8])
        rows.append('%s: %d blocks, %s, middle x %.1f y %.1f z %.1f (moved %.2f), takes x %.1f..%.1f z %.1f..%.1f; solid blocks in its space %d, before %d, new %s; stands on: %s' % (k[:8], sum(b1.values()), 'the same as before' if same else 'NOT the same', q1['x'], q1['y'], q1['z'], mv, w1['minX'], w1['maxX'], w1['minZ'], w1['maxZ'], len(now), len(had), list(new.items())[:3] or 'none', hit or 'no way of the plan'))
    res("v1 the owner's vehicles are unharmed", not bad, '%d assembled vehicles' % len(rows) + ''.join('\n        ' + r for r in rows)); res('v2 no vehicle stands on a way of the plan', None if block else True, 'vehicles on ways: %s' % (block or 'none'))


PARTS = dict(speed=speed, people=people, cells=cells, walk=walk, light=light, fluid=fluid, float=floats, blueprint=blueprint, signs=signs, vehicles=vehicles, pits=pits, monsters=monsters, drive=drives, game=game, owner=owner, traps=traps)
if __name__ == '__main__':
    a = ap.parse_args(); SUF = a.suffix; t = time.time(); B = Base(a)
    for p in a.parts or PARTS:
        t1 = time.time()
        try: PARTS[p](B)
        except Exception as e: import traceback; traceback.print_exc(); res(p, False, 'my own check broke off: %r' % e)
        print('   (%s: %.0f s)' % (p, time.time() - t1), flush=True)
    f = res_file(a.n); os.makedirs(os.path.dirname(f), exist_ok=True); old = json.load(open(f)) if os.path.exists(f) else []; json.dump([q for q in old if q[0] not in {k[0] for k in OUT}] + OUT, open(f, 'w'), indent=1); print('%d checks, %d FAIL, %.0f s' % (len(OUT), sum(q[1] == 'FAIL' for q in OUT), time.time() - t))
    import resource; print('memory at most %d MB' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024))
