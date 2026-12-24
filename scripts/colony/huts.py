#!/usr/bin/env python3
"""huts.py - turns the building lots of a base plan into a data pack that places them FINISHED, one every five seconds.

    python3 huts.py --plan plan_phase1.json --phase 1 --pack "pack/US Military Base" --out out/ [--joint <folder with check.py, planlib.py>]
                    [--level Q1=3] [--name "Colony name"] [--player <name>] [--seconds 5] [--people 14] [--first-job T1] [--raids off|leave] [--force]

Writes <out>/colony_pack.zip (pack_format 48, namespace `colony`), <out>/huts.json (every building: hut block, box, turn, level) and <out>/huts.md.
In the game an operator types /function colony:start. He becomes the owner: he is marked with the tag colony_owner, no name is stored in the pack.
Nothing is written when a lot overlaps another one, has no blueprint, cannot be reached by the colony border, or fails the plan checker.

Facts used (each proven in the lab on 24 Dec 2026, see RUN-SHEET.md / NOTES.md):
  command    structurize paste <hut block x y z> "<pack>" "<path with level>" <NONE|R90|R180|R270> true <player selector>      1 = accepted, 0 = refused
  turning    the pack's front is the north side of the file: front n = NONE, e = R90, s = R180, w = R270 (clockwise, seen from above)
  height     hut block y = floor block y + 1 for every hut (file layer 0 is a hidden foundation, layer 1 replaces the floor block)
  border     the hut block's chunk must belong to the colony; a building of level L claims a square round its chunk (radius table CLAIM) and its own box
"""
import argparse, gzip, json, os, re, struct, sys, zipfile

PACK_NAME = 'US Military Base'
ROT = {'n': ('NONE', 0), 'e': ('R90', 1), 's': ('R180', 2), 'w': ('R270', 3)}
CLAIM = {'townhall': (0, 1, 1, 2, 3, 5), 'guardtower': (0, 2, 3, 3, 4, 5), 'barracks': (0, 2, 2, 2, 2, 2), 'gatehouse': (0, 1, 1, 2), 'barrackstower': (0,) * 6}
CLAIM_ANY = (0, 1, 1, 1, 2, 2)
FIRST_CLAIM, FAR = 4, 20                                 # initialColonySize, maxColonySize (minecolonies-server.toml, pack defaults)
TOWERS = ((0, 0, 0), (24, 0, 1), (24, 24, 2), (0, 24, 3))  # barracks towers: north-west corner in the unturned 32 x 32 lot, quarter turns
OWNER = '@a[tag=colony_owner,limit=1]'
ROUNDS = (45, 100, 130, 170, 220, 280, 360, 480, 600)                         # seconds after the last building


class Stop(Exception):
    pass


# ---- blueprint files -----------------------------------------------------------------------------------------------------------
def nbt(buf):
    if buf[:2] == b'\x1f\x8b': buf = gzip.decompress(buf)
    p = 0
    def rd(f, n):
        nonlocal p
        v = struct.unpack_from(f, buf, p)[0]; p += n; return v
    def text():
        nonlocal p
        n = rd('>H', 2); s = buf[p:p + n].decode('utf-8', 'replace'); p += n; return s
    def val(t):
        nonlocal p
        if t in (1, 2, 3, 4, 5, 6): return rd(('>b', '>h', '>i', '>q', '>f', '>d')[t - 1], (1, 2, 4, 8, 4, 8)[t - 1])
        if t == 8: return text()
        if t == 9:
            k = rd('>b', 1); return [val(k) for _ in range(rd('>i', 4))]
        if t == 10:
            d = {}
            while True:
                k = rd('>b', 1)
                if k == 0: return d
                n = text(); d[n] = val(k)
        if t in (7, 11, 12):
            w, c = {7: (1, 'b'), 11: (4, 'i'), 12: (8, 'q')}[t]; n = rd('>i', 4); a = struct.unpack_from('>%d%s' % (n, c), buf, p); p += n * w; return a
        raise ValueError('tag %d' % t)
    rd('>b', 1); text(); return val(10)


class File:
    """one .blueprint: size, hut block (anchor), its block id, the level stored inside, where the floor layer is"""
    def __init__(s, root, path):
        f = os.path.join(root, *path.split('/')) + '.blueprint'
        if not os.path.exists(f): raise Stop('the style pack has no file %s.blueprint' % path)
        n = nbt(open(f, 'rb').read()); s.path = path; s.w, s.h, s.d = int(n['size_x']), int(n['size_y']), int(n['size_z'])
        o = n['optional_data']['structurize']['primary_offset']; s.anchor = (int(o['x']), int(o['y']), int(o['z'])); ax, ay, az = s.anchor
        i = (ay * s.d + az) * s.w + ax; v = n['blocks'][i // 2] & 0xffffffff; s.block = n['palette'][(v >> 16) if i % 2 == 0 else (v & 0xffff)]['Name']
        s.schematic, s.floor_layer = None, ay - 1
        for t in n['tile_entities']:
            if (int(t['x']), int(t['y']), int(t['z'])) == s.anchor and 'blueprintDataProvider' in t:
                b = t['blueprintDataProvider']; s.schematic = b.get('schematicName')
                for q in b.get('posTagMap', []):
                    if any(m.get('tagName') == 'groundlevel' for m in q['tagNameList']): s.floor_layer = ay + int(q['tagPos']['y'])


def turn(x, z, W, D, r): return ((x, z), (D - 1 - z, x), (W - 1 - x, D - 1 - z), (z, W - 1 - x))[r]


# ---- lots -------------------------------------------------------------------------------------------------------------------------
def building(root, e, level, floor, r, x, z, name, parent=None):
    base = e.rsplit('/', 1)[-1]; f = File(root, '%s%d' % (e, level)); w, d = (f.w, f.d) if r % 2 == 0 else (f.d, f.w); hx, hz = turn(f.anchor[0], f.anchor[2], f.w, f.d, r)
    if not f.schematic or f.schematic[-1] != str(level): raise Stop('%s: the file says level "%s", the name says %d' % (f.path, f.schematic, level))
    if not f.block.startswith('minecolonies:blockhut'): raise Stop('%s: its anchor is %s, not a hut block' % (f.path, f.block))
    y0 = floor - f.floor_layer; hut = (x + hx, y0 + f.anchor[1], z + hz)
    t = CLAIM.get(base, CLAIM_ANY)
    return dict(name=name, kind=base, path=f.path, level=level, turn=('NONE', 'R90', 'R180', 'R270')[r], r=r, hut=hut, block=f.block, box=(x, y0, z, x + w - 1, y0 + f.h - 1, z + d - 1),
                chunk=(hut[0] >> 4, hut[2] >> 4), radius=t[min(level, len(t) - 1)], parent=parent, floor=floor)


def lots(plan, phase, root, levels):
    out = []; seen = {}
    for e in plan['plots']:
        if e.get('phase', 1) > phase: continue          # a later phase contains the earlier ones: what stands is skipped, and the border is worked out for all of them
        hut = re.sub(r'(\.blueprint)?$', '', e['hut']); m = re.match(r'^(.*?)\d$', hut); hut = m.group(1) if m else hut
        lv = levels.get(e['id'], e.get('level') or e.get('level_max') or 1)
        while lv > 1 and not os.path.exists('%s/%s%d.blueprint' % (root, hut, lv)): lv -= 1
        if e.get('front') not in ROT: raise Stop('%s: front must be n, e, s or w' % e['id'])
        n = e.get('name_on_base') or hut.split('/')[-1]; seen[n] = seen.get(n, 0) + 1
        b = building(root, hut, int(lv), int(e['y']), ROT[e['front']][1], int(e['x']), int(e['z']), n); b['id'] = e['id']; b['nr'] = seen[n]; out.append(b)
        if b['kind'] == 'barracks':
            r = b['r']; x0, _, z0 = b['box'][:3]
            for i, (ox, oz, q) in enumerate(TOWERS[:min(b['level'], 4)]):
                tx, tz = turn(ox, oz, 25, 25, r)          # corner of an 8 x 8 tower in the 32 x 32 lot
                t = building(root, hut.rsplit('/', 1)[0] + '/barrackstower', b['level'], int(e['y']), (r + q) % 4, x0 + tx, z0 + tz, '%s, tower %d' % (n, i + 1), parent=e['id']); t['id'] = '%s.%d' % (e['id'], i + 1); t['nr'] = 1; out.append(t)
    for b in out:
        if seen.get(b['name'], 0) > 1: b['name'] = '%s %d' % (b['name'], b['nr'])
    return out


def order(B):
    """headquarters first, then always the nearest building whose hut block already lies inside the border; returns (order, chunks claimed, remarks)"""
    hq = [b for b in B if b['kind'] == 'townhall']
    if len(hq) != 1: raise Stop('the plan needs exactly one headquarters (townhall), it has %d' % len(hq))
    if sum(b['kind'] == 'tavern' for b in B) > 1: raise Stop('only one tavern per colony is allowed')
    hq = hq[0]; c0 = hq['chunk']; claimed = set(); note = []
    def claim(cx, cz, r):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                if (x - c0[0]) ** 2 + (z - c0[1]) ** 2 <= FAR ** 2: claimed.add((x, z))
    def chunks(b): x0, _, z0, x1, _, z1 = b['box']; return {(x, z) for x in range(x0 >> 4, (x1 >> 4) + 1) for z in range(z0 >> 4, (z1 >> 4) + 1)}
    dist = lambda b: (b['hut'][0] - hq['hut'][0]) ** 2 + (b['hut'][2] - hq['hut'][2]) ** 2
    claim(*c0, FIRST_CLAIM); claim(*c0, hq['radius']); claimed |= chunks(hq); out = [hq]; left = [b for b in B if b is not hq]
    hq['border_before'] = 0
    while left:
        ok = [b for b in left if b['chunk'] in claimed and (not b['parent'] or any(q['id'] == b['parent'] for q in out))]
        if not ok:
            raise Stop('these lots lie outside the border when their turn comes, and no other building pushes it far enough: ' + '; '.join('%s %s (hut chunk %d %d)' % (b['id'], b['name'], *b['chunk']) for b in left))
        ok.sort(key=lambda b: (b['parent'] is None, dist(b))); b = ok[0]; left.remove(b); more = chunks(b) - claimed
        b['border_before'] = len(claimed); b['chunks_beyond'] = len(more)
        if more: note.append('%s %s: its hut block lies inside the border, %d of its %d chunks do not yet (the building claims them itself)' % (b['id'], b['name'], len(more), len(chunks(b))))
        if b['kind'] != 'barrackstower': claim(*b['chunk'], b['radius'])
        claimed |= {c for c in more}; out.append(b)
    return out, claimed, note


def overlaps(B):
    bad = []
    for i, a in enumerate(B):
        for b in B[:i]:
            if a['parent'] == b['id'] or b['parent'] == a['id']: continue
            A, C = a['box'], b['box']
            if all(A[k] <= C[k + 3] and C[k] <= A[k + 3] for k in range(3)): bad.append('%s %s and %s %s overlap' % (a['id'], a['name'], b['id'], b['name']))
    return bad


def with_checker(joint, plan, B, phase):
    """the joint plan checker: every rule about the lots must pass; and the boxes from the blueprint files must be the boxes the checker looked at"""
    sys.path.insert(0, joint); import check, planlib                                       # noqa: E401
    rep, w = check.run(plan); d = check.as_json(rep, w); bad = []
    for r in d['rules']:
        for f in r['findings']:
            if f['status'] == 'FAIL': bad.append('plan checker, rule %s: %s' % (r['rule'], f['text']))
    by = {l['id']: l for l in d['lots']}
    for b in B:
        if b['parent']: continue
        l = by.get(b['id'])
        if not l: bad.append('%s: the plan checker did not see this lot' % b['id']); continue
        if tuple(l['hut_block']) != b['hut']: bad.append('%s: hut block %s here, %s in the plan checker' % (b['id'], b['hut'], l['hut_block']))
        if l['rect'] != [b['box'][0], b['box'][2], b['box'][3], b['box'][5]]: bad.append('%s: lot %s here, %s in the plan checker' % (b['id'], b['box'], l['rect']))
        if l['top'] != b['box'][4]: bad.append('%s: top layer %d here, %s in the plan checker' % (b['id'], b['box'][4], l['top']))
    return bad, d['result'], d.get('ground', '')


def spread(cells, n=3):
    """n cells spread over the list (15 %, 50 %, 85 %)"""
    k = len(cells); return [cells[int(k * q)] for q in ((.15, .5, .85) if n == 3 else [(i + .5) / n for i in range(n)])]


def chunks_of(box):
    x0, _, z0, x1, _, z1 = box
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1): yield (cx, cz), (max(x0, cx * 16), min(x1, cx * 16 + 15), max(z0, cz * 16), min(z1, cz * 16 + 15))


def site_cells(joint, B):
    """for every CHUNK of every lot three cells that are rock today and must be free when the hall is carved (or a hole today and ground afterwards).
    A server that crashed may have lost single chunks, so every chunk has to prove itself; a chunk where hardly anything has to be done proves nothing and is left out"""
    import ground as G, numpy as np                                                          # noqa: E401
    for b in B:
        x0, y0, z0, x1, y1, z1 = b['box']; f = b['floor']; b['site'] = []; hx, _, hz = b['hut']
        if not (G.X0 <= x0 and x1 <= G.X1 and G.Z0 <= z0 and z1 <= G.Z1): continue
        for ch, (a0, a1, c0, c1) in chunks_of(b['box']):
            c = np.asarray(G.CLS[f:y1 + 1, c0 - G.Z0:c1 - G.Z0 + 1, a0 - G.X0:a1 - G.X0 + 1])
            rock = [(a0 + int(x), f + 1 + int(y), c0 + int(z), 'free') for y, z, x in np.argwhere(c[1:] == G.ROCK)]
            hole = [(a0 + int(x), f, c0 + int(z), 'ground') for z, x in np.argwhere(c[0] == G.AIR)]
            for q in (rock, hole):
                q = [t for t in q if (t[0], t[2]) != (hx, hz)]                                  # the hill pack's mark stands on the hut block's place
                if len(q) >= 12: b['site'].append(dict(chunk=ch, cells=spread(q))); break


MOVES = re.compile(r'door|gate|bed$|sign|button|lever|sapling|crop|wheat|potato|carrot|farmland|grass|fern|flower|vine|snow|fire|water|lava|sand$|gravel|powder|barrel|chest|furnace|smoker|table|stand|cauldron|composter|cake|candle|bell|pot$|poppy|dandelion|tulip|orchid|daisy|bush|leaves|wool$|carpet|banner|dirt|lectern|hopper|dispenser|dropper|rail|redstone|repeater|comparator|observer|piston|tnt|kelp|melon|pumpkin|hay')
ANGULAR = re.compile(r'torch|lantern|pane|bars|chain|ladder|head$|skull|plate$|wire|wall$|fence|slab$|stairs$|rod$|scaffolding|anvil|end_rod')     # stay where they are, but are not full blocks


def whole_cells(root, B):
    """for every chunk of every building three plain full blocks above the floor: when none of them is there, that part of the building is missing (a crash lost the chunk)"""
    for b in B:
        def grid(path):
            n = nbt(open(os.path.join(root, *path.split('/')) + '.blueprint', 'rb').read()); q = n['blocks']; pal = [t['Name'] for t in n['palette']]
            w, h, d = int(n['size_x']), int(n['size_y']), int(n['size_z']); return w, h, d, [pal[((q[i // 2] & 0xffffffff) >> 16) if i % 2 == 0 else (q[i // 2] & 0xffff)] for i in range(w * h * d)]
        w, h, d, g = grid(b['path']); x0, y0, z0 = b['box'][:3]; up = b['path'][:-1] + str(b['level'] + 1); by = {}
        up = grid(up)[3] if os.path.exists(os.path.join(root, *up.split('/')) + '.blueprint') else None      # a building that can still be raised: only blocks that stay
        if up and len(up) != len(g): up = None
        for y in range(b['floor'] + 1 - y0, h):
            for z in range(d):
                for x in range(w):
                    k = (y * d + z) * w + x; t = g[k]
                    if not t.startswith('minecraft:') or t == 'minecraft:air' or MOVES.search(t) or (up and up[k] != t): continue
                    X, Z = turn(x, z, w, d, b['r']); X += x0; Z += z0; by.setdefault((X >> 4, Z >> 4), ([], []))[bool(ANGULAR.search(t))].append((X, y0 + y, Z, t))
        b['whole'] = [dict(chunk=c, cells=spread(q if len(q) >= 6 else q + v)) for c, (q, v) in sorted(by.items()) if len(q) + len(v) >= 3]


# ---- the data pack ------------------------------------------------------------------------------------------------------------------
def tell(text, color='green', who='@a[tag=colony_owner]', bold=False, more=None):
    j = [{'text': '[Base] ', 'color': 'dark_green'}, dict({'text': text, 'color': color}, **({'bold': True} if bold else {}))]
    if more: j += more
    return 'tellraw %s %s' % (who, json.dumps(j, ensure_ascii=True))


def click(text, command, color='aqua'):
    return {'text': text, 'color': color, 'underlined': True, 'clickEvent': {'action': 'run_command', 'value': command}, 'hoverEvent': {'action': 'show_text', 'contents': command}}


ITEM = {'wall_torch': 'torch', 'soul_wall_torch': 'soul_torch', 'redstone_wall_torch': 'redstone_torch', 'redstone_wire': 'redstone', 'water': None, 'air': None, 'bubble_column': None}


def material(root, job):
    """what the engineer needs to raise a pasted building by one level: blocks of the next file that are not in the present one, as item:count (a tenth more, for safety)"""
    def cells(path):
        n = nbt(open(os.path.join(root, *path.split('/')) + '.blueprint', 'rb').read()); b = n['blocks']; pal = [q['Name'] for q in n['palette']]; k = int(n['size_x']) * int(n['size_y']) * int(n['size_z'])
        return [pal[((b[i // 2] & 0xffffffff) >> 16) if i % 2 == 0 else (b[i // 2] & 0xffff)] for i in range(k)], [q.get('Properties') or {} for q in n['palette']], n
    a, b = cells(job['path'])[0], cells(job['path'][:-1] + str(job['level'] + 1))[0]; c = {}
    for x, y in zip(a, b):
        if x == y or y.startswith('structurize:') or y == 'minecraft:air' or 'blockhut' in y: continue
        i = y.split(':'); i = '%s:%s' % (i[0], ITEM.get(i[1], i[1])) if ITEM.get(i[1], i[1]) else None
        if i: c[i] = c.get(i, 0) + 1
    return ','.join('%s:%d' % (i, k + (k + 9) // 10) for i, k in sorted(c.items(), key=lambda q: -q[1]))


HILL = 'data storage hill:state {done:1b}'                                                      # left by the hill pack together with its Done message
RECORD = 'The record says the hill is finished, but it is not there. Send this line to Claude.'
TODO = 'The hill is not finished yet. Type /function hill:start and wait for its Done message (if it is running already, just wait). Then type /colony start again.'
FREE = '#minecraft:replaceable'                                                                 # air, plants, snow, water: everything a hall may hold


def functions(B, name, seconds, people, player, job=None, noraids=True):
    n = len(B); T = seconds * 20; F = {}; hq = B[0]; owner = player or OWNER; P = lambda b: '%d %d %d' % b['hut']; last = n + 1
    who = player or '@a[tag=colony_owner]'; run = 'execute in minecraft:overworld run '
    say = lambda t, c='green', **k: tell(t, c, who, **k)
    small = lambda b: b['name'][0].lower() + b['name'][1:]
    mark = lambda b: '#s_' + b['id']                                                             # 1 = this lot was built once (the id of the plan, so a later pack with more lots reads the same marks)
    box = lambda b: '%d %d %d %d' % (b['box'][0], b['box'][2], b['box'][3], b['box'][5])
    zero = lambda *v: ['scoreboard players set #%s colony 0' % q for q in v]

    def probe(cells, gone):
        """three cells of one chunk: #g fits, #n does not fit; a chunk that cannot be read answers neither and counts as #blind"""
        L = zero('g', 'n')
        for x, y, z, k in cells:
            yes, no = {'free': ('if', 'unless'), 'ground': ('unless', 'if')}.get(k, ('if', 'unless')); t = FREE if k in ('free', 'ground') else k
            L += ['execute %s block %d %d %d %s run scoreboard players add #g colony 1' % (yes, x, y, z, t), 'execute %s block %d %d %d %s run scoreboard players add #n colony 1' % (no, x, y, z, t)]
        return L + ['execute if score #n colony matches 2..%s run scoreboard players add #bad colony 1' % (' if score #g colony matches 0' if gone else ''),
                    'execute if score #g colony matches 0 if score #n colony matches 0 run scoreboard players add #blind colony 1']

    F['start'] = [
        '# typed by the operator who shall own the base. Safe to type again: buildings that stand are skipped.',
        'execute unless entity @s[type=minecraft:player] run return run say [Base] A player has to type this in the chat: /colony start',
        'scoreboard objectives add colony dummy',
        '# somebody else has started this base already',
        'execute if score #owned colony matches 1 unless entity @s[tag=colony_owner] run return run ' + tell('This base was started by another player. Only that player can go on with it. (An operator can forget that with /function colony:reset)', 'gold', '@s'),
        '# it is running already: do not begin anew, only make sure that it goes on',
        'execute if score #busy colony matches 1 if score #stop colony matches 0 run return run function colony:zz/running',
        '# 1. the hill pack must have finished: it leaves {done:1b} in the storage hill:state together with its Done message',
        'execute unless %s run return run function colony:zz/nohill' % HILL,
        '# 2. and the building sites themselves must be ready: after a crash the record can be on the disk while the halls are not',
        run + 'function colony:zz/sites',
        'execute if score #dark colony matches 1.. run return run ' + tell('I cannot look at the building sites yet. Nothing was built. Please type /colony start again in a few seconds.', 'gold', '@s'),
        'execute if score #site colony matches 1.. run return run function colony:zz/nosites',
        '# 3. may this player found a colony there? (the helper script answers 2 = no, and says why; without the script the game itself decides later)',
        'scoreboard players set #may colony 1', run + 'execute store result score #may colony run function colony:zz/may', 'execute if score #may colony matches 2 run return 0',
        'tag @a remove colony_owner', 'tag @s add colony_owner', 'scoreboard players set #owned colony 1', 'scoreboard players set #busy colony 1',
        'scoreboard players set #stop colony 0', 'scoreboard players set #step colony 1', 'scoreboard players set #try colony 0', 'scoreboard players set #wait colony 0',
        'scoreboard players set #pass colony 1', 'scoreboard players set #left colony 0', 'scoreboard players set #away colony 0', 'scoreboard players set #occ colony 0', 'scoreboard players set #nohill colony 0',
        tell('Your base is coming: %d buildings, one every %d seconds. What stands already stays. Please stay online, in the overworld, and off the building sites.' % (n, seconds), who='@s', more=[{'text': ' '}, click('[Stop]', '/function colony:stop', 'red')]),
        'schedule function colony:loop 1s replace',
        '# the helper script does the same as /save-all flush before the first house comes (that writes much, not everything: only a clean stop of the server does)', 'function colony:zz/save']
    F['zz/nohill'] = [tell('Nothing was built.', 'gold', '@s'), tell(TODO, 'gold', '@s')]
    F['zz/may'] = ['# loads only when the helper script colony_base.js is installed; run as the player who typed', 'return run colony may %s' % P(hq)]
    F['zz/save'] = ['# loads only when the helper script colony_base.js is installed', 'return run execute as %s at @s run colony save' % owner]
    F['zz/save_last'] = ['# loads only when the helper script colony_base.js is installed', 'return run execute as %s at @s run colony save last' % owner]
    F['zz/running'] = ['schedule function colony:loop 1s replace', tell('It is running already. The next building comes in a moment.', 'gold', '@s')]
    F['reset'] = ['# forgets who started the base and where the chain was. Buildings and colony stay.', 'function colony:stop', 'tag @a remove colony_owner', 'scoreboard objectives remove colony', tell('Forgotten. /colony start begins again; what stands is skipped.', who='@s')]

    # ---- are the halls carved and the lots levelled? For each lot one function; #bad = chunks that are still as they were, #blind = chunks that cannot be read
    F['zz/sites'] = ['# %d test cells in %d chunks of %d lots: rock (or a hole) before the hill pack, free (or ground) after it' % (sum(len(q['cells']) for b in B for q in b.get('site', [])), sum(len(b.get('site', [])) for b in B), n)] + zero('site', 'dark', 'up')
    F['zz/sites'] += ['forceload add ' + box(b) for b in B] + ['scoreboard players set #forced colony 1']
    for i, b in enumerate(B, 1):
        F['b/%02d_site' % i] = ['# %s: is its site ready? Nothing is changed here.' % b['name']] + zero('bad', 'blind') + [l for q in b.get('site', []) for l in ['# chunk %d %d' % tuple(q['chunk'])] + probe(q['cells'], False)]
        F['zz/sites'] += ['# ' + b['name'], 'scoreboard players set #bad colony 0', 'scoreboard players set #blind colony 1', 'execute if block %s %s run scoreboard players set #blind colony 0' % (P(b), b['block']), 'execute if block %s %s run scoreboard players add #up colony 1' % (P(b), b['block']),
                          'execute if score %s colony matches 1 run scoreboard players set #blind colony 0' % mark(b),
                          'execute unless score %s colony matches 1 unless block %s %s run function colony:b/%02d_site' % (mark(b), P(b), b['block'], i), 'execute if score #blind colony matches 1.. run scoreboard players add #dark colony 1',
                          'execute if score #bad colony matches 1.. run scoreboard players add #site colony 1', 'execute if score #bad colony matches 1.. run ' + tell('Not ready: the site of the %s.' % small(b), 'gray', '@s')]
    F['zz/sites'] += ['# leave the chunks loaded when they could not be read: the next try works then'] + ['execute if score #dark colony matches 0 run function colony:zz/release']
    F['zz/nosites'] = [tell('Nothing was built.', 'gold', '@s'), '# houses stand already: the hill pack refuses to work then, so nobody is sent there; the way back is the backup',
                       'execute if score #up colony matches 1.. run ' + tell('Houses stand already, so the hill command cannot repair it.', 'gold', '@s'),
                       tell(RECORD, 'red', '@s')]

    F['stop'] = ['schedule clear colony:loop'] + ['schedule clear colony:zz/round%d' % k for k in range(1, len(ROUNDS) + 1)] + ['scoreboard objectives add colony dummy', 'scoreboard players set #stop colony 1', 'scoreboard players set #busy colony 0',
                 run + 'function colony:zz/release', say('Stopped. What stands, stands. ', 'gold', more=[click('[Go on]', '/function colony:go')])]
    F['go'] = ['execute unless entity @s[tag=colony_owner] run return run function colony:start', 'scoreboard players set #stop colony 0', 'scoreboard players set #busy colony 1', 'scoreboard players set #try colony 0', 'scoreboard players set #wait colony 0', 'scoreboard players set #occ colony 0', 'schedule function colony:loop 1s replace', say('Going on.')]

    # ---- the heart: every few seconds one look at the building whose turn it is (runs from the schedule: server, overworld)
    L = ['# runs every %d seconds until all buildings stand' % seconds, 'execute if score #stop colony matches 1 run return 0', 'schedule function colony:loop %dt replace' % T,
         '# the owner must be there, and in the overworld (the game pastes into the world HE is in)', 'execute unless entity %s run return 0' % owner,
         'scoreboard players set #here colony 0', 'execute as %s at @s if dimension minecraft:overworld run scoreboard players set #here colony 1' % owner,
         'execute if score #here colony matches 0 run return run function colony:zz/world', 'scoreboard players set #away colony 0',
         '# the record of the finished hill is gone (a crash, or somebody typed hill:reset): the hill may be at work, so wait', 'execute unless %s run return run function colony:zz/hillgone' % HILL, 'scoreboard players set #nohill colony 0']
    for i, b in enumerate(B, 1): L.append('execute if score #step colony matches %d run return run function colony:b/%02d' % (i, i))
    F['loop'] = L + ['execute if score #step colony matches %d.. run return run function colony:zz/end' % last]
    F['zz/world'] = ['scoreboard players add #away colony 1', 'execute if score #away colony matches 1 run ' + say('Please come back to the overworld, the building goes on there.', 'gold'), 'execute if score #away colony matches 12.. run scoreboard players set #away colony 0']
    F['zz/hillgone'] = ['scoreboard players add #nohill colony 1', 'execute if score #nohill colony matches 1 run ' + say('I wait: the record of the finished hill is gone. Send this line to Claude.', 'red'), 'execute if score #nohill colony matches 24.. run scoreboard players set #nohill colony 0']
    R = lambda b: 'x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d' % (b['box'][0], b['box'][1], b['box'][2], b['box'][3] - b['box'][0], b['box'][4] - b['box'][1], b['box'][5] - b['box'][2])
    F['zz/release'] = ['# only what this pack has loaded itself: another pack may be at work on the same ground', 'execute unless score #forced colony matches 1 run return 0', 'scoreboard players set #forced colony 0'] + ['forceload remove ' + box(b) for b in B]
    for i, b in enumerate(B, 1):
        k = '%02d' % i; label = small(b) if not b['name'].startswith('HQ') else b['name']; stands = 'execute if block %s %s' % (P(b), b['block'])
        paste = 'execute store result score #ok colony run structurize paste %s "%s" "%s" %s true %s' % (P(b), PACK_NAME, b['path'], b['turn'], owner)
        body = ['# %d of %d: %s, level %d (%s, turn %s, lot x %d..%d, y %d..%d, z %d..%d)' % (i, n, b['name'], b['level'], b['path'], b['turn'], b['box'][0], b['box'][3], b['box'][1], b['box'][4], b['box'][2], b['box'][5]), 'forceload add ' + box(b), 'scoreboard players set #forced colony 1']
        body.append(stands + (' run return run function colony:b/%s_done' % k if i == 1 else ' unless data block %s {colony:0} run return run function colony:b/%s_done' % (P(b), k)))
        body += ['# it stood here once and is gone: the owner took it away. Never build it again by itself', 'execute if score %s colony matches 1 run return run function colony:b/%s_gone' % (mark(b), k)]
        if i > 1: body += ['# the hut block stands, but it belongs to no colony: do not paste again and again', stands + ' run return run function colony:b/%s_alien' % k]
        body += [
                 'execute if entity @a[%s] run return run function colony:b/%s_people' % (R(b), k),
                 '# look at the site once more, right before the paste: also after a crash and a restart no house goes into rock', 'function colony:b/%s_site' % k,
                 'execute if score #blind colony matches 1.. run return 0', 'execute if score #bad colony matches 1.. run return run function colony:b/%s_rock' % k,
                 '# the helper script (if it is installed) looks for chests, machines and vehicles in the box: 2 = something is there',
                 'scoreboard players set #look colony 0', 'execute store result score #look colony run function colony:b/%s_look' % k, 'execute if score #look colony matches 2 run return run function colony:b/%s_taken' % k,
                 '# the hill pack marks the hut block with yellow concrete and a sign: take both away without dropping items',
                 'execute if block %s minecraft:yellow_concrete run setblock %d %d %d minecraft:air' % (P(b), b['hut'][0], b['hut'][1] + 1, b['hut'][2]), 'execute if block %s minecraft:yellow_concrete run setblock %s minecraft:air' % (P(b), P(b)),
                 'scoreboard players add #try colony 1', 'scoreboard players set #ok colony 0', paste, 'execute if score #ok colony matches 0 run return run function colony:b/%s_no' % k,
                 'scoreboard players set #wait colony 0', 'scoreboard players set #occ colony 0', say('Building %d of %d: %s' % (i, n, label)), 'execute as %s at @s run playsound minecraft:block.anvil.place master @s ~ ~ ~ 0.4 0.8' % owner]
        F['b/' + k] = body
        F['b/%s_look' % k] = ['# loads only when the helper script colony_base.js is installed', 'return run execute as %s run colony look %d %d %d %d %d %d %s' % (owner, *b['box'], label)]
        F['b/%s_known' % k] = ['# loads only when the helper script is installed: 1 = the colony knows this building, 2 = the hut block stands but the colony does not know it', 'return run execute as %s run colony known %s' % (owner, P(b))]
        F['b/%s_whole' % k] = ['# %s: is every part of it there? Nothing is changed here.' % b['name']] + zero('bad', 'blind') + [l for q in b.get('whole', []) for l in ['# chunk %d %d' % tuple(q['chunk'])] + probe(q['cells'], True)]
        F['b/%s_rock' % k] = ['# rock where this building goes: stop the chain, change nothing', 'schedule clear colony:loop', 'scoreboard players set #busy colony 0', 'function colony:zz/release', say('I stopped before the %s: its site is not ready.' % label, 'gold'), say(RECORD, 'red')]
        later = 'execute if score #occ colony matches 6.. run ' + ('scoreboard players set #occ colony 0' if i == 1 else 'return run function colony:b/%s_later' % k)
        F['b/%s_people' % k] = ['scoreboard players add #occ colony 1', 'execute if score #occ colony matches 1 run ' + say('Someone stands where the %s goes. Please step off the site, it comes a few seconds later.' % label, 'gold'), later]
        F['b/%s_taken' % k] = ['# the helper script has told what stands there', 'scoreboard players add #occ colony 1', later]
        F['b/%s_gone' % k] = ['execute if score #pass colony matches 1 run ' + say('The %s was built before and is gone. I leave the place alone.' % label, 'gold'), 'scoreboard players set #try colony 0', 'scoreboard players set #wait colony 0', 'scoreboard players set #occ colony 0',
                              'scoreboard players set #step colony %d' % (i + 1), 'function colony:%s' % ('b/%02d' % (i + 1) if i < n else 'zz/end')]
        if i > 1: F['b/%s_alien' % k] = ['execute if score #pass colony matches 1 run ' + say('The %s stands, but it does not belong to the colony. I go on. Send this line to Claude.' % label, 'red'), 'scoreboard players set #try colony 0', 'scoreboard players set #wait colony 0', 'scoreboard players set #occ colony 0',
                                         'scoreboard players set #step colony %d' % (i + 1)]
        if i > 1: F['b/%s_later' % k] = ['# occupied for 30 seconds: everything else goes on, this one gets another try at the end', say('The %s has to wait, its site is not free. I go on and come back to it at the end.' % label, 'gold'), 'scoreboard players add #left colony 1',
                                         'scoreboard players set #try colony 0', 'scoreboard players set #wait colony 0', 'scoreboard players set #occ colony 0', 'scoreboard players set #step colony %d' % (i + 1)]
        F['again/' + k] = ['# ONLY WHEN CLAUDE ASKS FOR IT (repair after a crash): places the %s once more, over everything that stands in its box' % label,
                           'execute unless entity @s[tag=colony_owner] run return run ' + tell('Only the owner of the base can do that, after /colony start.', 'gold', '@s'), 'execute unless dimension minecraft:overworld run return run ' + tell('Please come back to the overworld first.', 'gold', '@s'),
                           'execute if score #busy colony matches 1 run return run ' + tell('The buildings are still coming. Type it again when the list is there.', 'gold', '@s'),
                           'execute if entity @a[%s] run return run ' % R(b) + tell('Someone stands on the site. Please step off and type it again.', 'gold', '@s'),
                           '# the paste command refuses a player who is not in creative mode: let the server do it, one tick later', 'schedule function colony:b/%s_again 1t replace' % k]
        F['b/%s_again' % k] = ['# placed by the server, not by the player (see colony:again/%s)' % k, 'forceload add ' + box(b), 'scoreboard players set #forced colony 1', 'scoreboard players set #ok colony 0', paste, 'schedule function colony:zz/release 60s replace',
                               'execute if score #ok colony matches 0 run return run ' + say('The game did not accept the %s.' % label, 'red'), 'scoreboard players set %s colony 1' % mark(b), say('Once more: %s.' % label)]
        nxt = ['scoreboard players set %s colony 1' % mark(b), 'scoreboard players set #try colony 0', 'scoreboard players set #wait colony 0', 'scoreboard players set #occ colony 0']
        if i == 1:
            F['b/01_done'] = ['# the headquarters stands. Is the colony founded? The helper script knows it, and founds it if not (asked once every two minutes)',
                              'scoreboard players set #ok colony 0', 'execute if score #wait colony matches 0 store result score #ok colony run function colony:b/01_found', 'execute if score #ok colony matches 1 run return run function colony:b/01_founded',
                              '# without the script the owner does it by hand and the chain waits for him; the hut block tells when it is done',
                              'execute unless data block %s {colony:0} run return run function colony:b/01_founded' % P(b),
                              'scoreboard players add #wait colony 1', 'execute if score #wait colony matches 1 run function colony:zz/byhand', 'execute if score #wait colony matches 24.. run scoreboard players set #wait colony 0']
            F['b/01_found'] = ['# loads only when the helper script colony_base.js is installed', 'return run execute as %s run colony found %s %s' % (owner, P(b), name)]
            F['b/01_founded'] = nxt + ['scoreboard players set #step colony 2', 'function colony:b/02' if n > 1 else 'function colony:zz/end']
            F['zz/byhand'] = [say('The headquarters stands. Now found the colony, in this order:', 'gold'),
                              say('1. Hold the Build Tool, right-click any block, top left "Switch Pack", then "%s", button "Select", red X.' % PACK_NAME, 'yellow'),
                              say('2. Right-click the hut block of the headquarters at %s (inside, ground floor).' % P(b), 'yellow'),
                              say('3. Type a name and press "Sign Covenant and Found Colony". The next building comes by itself.', 'yellow')]
            F['b/01_no'] = ['execute if score #try colony matches 1 run ' + say('The game did not accept the headquarters. Is the style pack "%s" on the server, and was the server restarted after the upload? I try again every %d seconds.' % (PACK_NAME, seconds), 'red')]
        else:
            F['b/%s_done' % k] = nxt + ['scoreboard players set #step colony %d' % (i + 1), 'function colony:%s' % ('b/%02d' % (i + 1) if i < n else 'zz/end')]
            F['b/%s_no' % k] = ['execute if score #try colony matches ..2 run return 0', '# refused three times: go on, come back to it at the end', 'scoreboard players add #left colony 1',
                                say('The game does not accept the %s yet. I go on and try it again at the end.' % label, 'gold'), 'scoreboard players set #try colony 0', 'scoreboard players set #step colony %d' % (i + 1)]
    F['zz/end'] = ['# all had their turn. Anything left? then two more rounds', 'execute if score #left colony matches 1.. if score #pass colony matches ..2 run return run function colony:zz/again', 'schedule clear colony:loop', 'scoreboard players set #busy colony 0',
                   'function colony:status', 'function colony:zz/release', 'scoreboard players set #ok colony 0', 'execute store result score #ok colony run function colony:zz/firstday',
                   'execute if score #ok colony matches 0 run function colony:zz/firstday_byhand'] + ['schedule function colony:zz/round%d %ds replace' % (k, t) for k, t in enumerate(ROUNDS, 1)] + ['function colony:zz/save_last']
    for k in range(1, len(ROUNDS) + 1):
        F['zz/round%d' % k] = ['# the first minutes: what the people ask for goes into the depot, the engineer gets his first job. Loads only when the helper script is installed', 'execute as %s at @s run colony round%s' % (owner, ' %d %d %d %s' % (*job['hut'], job['material']) if job else ' -')]
    F['zz/again'] = ['scoreboard players add #pass colony 1', 'scoreboard players set #left colony 0', 'scoreboard players set #try colony 0', 'scoreboard players set #occ colony 0', 'scoreboard players set #step colony 1', say('Trying the missing ones again.', 'gold')]
    F['zz/firstday'] = ['# loads only when the helper script colony_base.js is installed', 'return run execute as %s at @s run colony firstday %d%s' % (owner, people, ' noraids' if noraids else '')]
    F['zz/firstday_byhand'] = [say('Now by hand: 1. mess hall: put food into its racks and tick it on the page "Menu". 2. Colonists come by themselves (four), more with /minecolonies citizens spawnNew 1.', 'yellow')]

    # ---- the list, true to what stands in the world. The one who types it gets the answer; run by the chain itself: the owner
    ask = lambda t, c='green', **k: tell(t, c, '@a[tag=colony_ask]', **k)
    F['status'] = ['execute if entity @s[type=minecraft:player] unless entity @a[tag=colony_owner] run return run ' + tell('Nothing was started yet. /colony start begins.', 'gold', '@s'),
                   'tag @a remove colony_ask', 'execute if entity @s[type=minecraft:player] run tag @s add colony_ask', 'execute unless entity @s[type=minecraft:player] run tag %s add colony_ask' % who,
                   'scoreboard objectives add colony dummy', run + 'function colony:zz/list', 'tag @a remove colony_ask']
    S = ['# #sum = hut blocks that stand, #far = too far away to look, #odd = something is wrong with it, #mis = never built, #tak = built once and taken away by the owner'] + zero('sum', 'far', 'odd', 'mis', 'tak')
    for i, b in enumerate(B, 1):
        at = ' (%d %d %d)' % b['hut']; if_ = 'execute if score #is colony matches %s run '
        S += ['scoreboard players set #is colony 0', 'execute if loaded %s if block %s %s run scoreboard players set #is colony 1' % (P(b), P(b), b['block']), 'execute unless loaded %s run scoreboard players set #is colony 2' % P(b),
              'execute if score #is colony matches 0 if score %s colony matches 1 run scoreboard players set #is colony 5' % mark(b),
              '# it stands: does the colony know it, and is every part of it there?', 'scoreboard players set #k colony 1', if_ % 1 + 'execute store result score #k colony run function colony:b/%02d_known' % i, if_ % 1 + 'execute if data block %s {colony:0} run scoreboard players set #k colony 2' % P(b),
              'scoreboard players set #bad colony 0', if_ % 1 + 'function colony:b/%02d_whole' % i,
              if_ % 1 + 'scoreboard players add #sum colony 1', if_ % 2 + 'scoreboard players add #far colony 1', if_ % 0 + 'scoreboard players add #mis colony 1', if_ % 5 + 'scoreboard players add #tak colony 1',
              'execute if score #is colony matches 1 if score #bad colony matches 1.. run scoreboard players set #is colony 3', 'execute if score #is colony matches 1 if score #k colony matches 2 run scoreboard players set #is colony 4',
              'execute if score #is colony matches 3..4 run scoreboard players add #odd colony 1',
              if_ % 1 + ask('+ %s, level %d' % (b['name'], b['level'])), if_ % 0 + ask('- missing: %s%s' % (b['name'], at), 'red'), if_ % 5 + ask('taken away: %s%s' % (b['name'], at), 'gray'), if_ % 2 + ask('? too far away to look: %s%s' % (b['name'], at), 'gray'),
              if_ % 3 + ask('! a part of it is missing: %s%s. Send this line to Claude.' % (b['name'], at), 'red'), if_ % 4 + ask('! the colony does not know it: %s%s. Send this line to Claude.' % (b['name'], at), 'red')]
    F['zz/list'] = S + ['execute if score #odd colony matches 1.. run ' + ask('Please send the lines with ! to Claude.', 'red'),
                        'execute if score #sum colony matches %d if score #odd colony matches 0 run ' % n + ask('All %d buildings stand.' % n, bold=True),
                        'execute if score #mis colony matches 1.. run ' + ask('Not complete yet. ', 'gold', more=[click('[Try the missing ones again]', '/function colony:start')]),
                        'execute if score #mis colony matches 0 if score #far colony matches 1.. run ' + ask('Come nearer, then I can see the rest.', 'gold'),
                        'execute if score #mis colony matches 0 if score #far colony matches 0 if score #odd colony matches 0 if score #tak colony matches 1.. run ' + ask('Everything else stands.')]
    return F


def write(B, claimed, note, a, info):
    os.makedirs(a.out, exist_ok=True); F = functions(B, a.name, a.seconds, a.people, a.player, next((b for b in B if b['id'] == a.first_job), None), a.raids == 'off'); z = os.path.join(a.out, 'colony_pack.zip')
    def put(zf, name, text):
        i = zipfile.ZipInfo(name, (2026, 12, 24, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; zf.writestr(i, text)
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
        put(f, 'pack.mcmeta', json.dumps({'pack': {'pack_format': 48, 'description': 'Colony buildings of the base, placed finished: /function colony:start'}}, indent=1) + '\n')
        for k in sorted(F): put(f, 'data/colony/function/%s.mcfunction' % k, '\n'.join(F[k]) + '\n')
    json.dump(dict(info=info, buildings=B, chunks=len(claimed)), open(os.path.join(a.out, 'huts.json'), 'w'), indent=1)
    md = ['# Buildings of the chain, in order', '', '| # | Building | Level | File | Hut block | Turn | Box (x, y, z) | Border when its turn comes |', '|---|---|---|---|---|---|---|---|']
    for i, b in enumerate(B, 1): md.append('| %d | %s (%s) | %d | %s | %d %d %d | %s | %d..%d, %d..%d, %d..%d | %s |' % (i, b['name'], b['id'], b['level'], b['path'], *b['hut'], b['turn'], b['box'][0], b['box'][3], b['box'][1], b['box'][4], b['box'][2], b['box'][5], 'founds the colony' if i == 1 else '%d chunks' % b['border_before']))
    md += ['', 'Border at the end: %d chunks.' % len(claimed)] + ['- ' + q for q in note] + ['', info]
    open(os.path.join(a.out, 'huts.md'), 'w').write('\n'.join(md) + '\n'); return z, F


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--plan', required=True); p.add_argument('--phase', type=int, default=1); p.add_argument('--pack', required=True, help='folder of the style pack (the one with pack.json)'); p.add_argument('--out', required=True)
    p.add_argument('--joint', help='folder of the joint plan tools; without it only the built-in checks run'); p.add_argument('--level', action='append', default=[], help='ID=n, another level than the plan'); p.add_argument('--name', default='US Military Base')
    p.add_argument('--player', help='a player name instead of "the one who types" (not for published packs)'); p.add_argument('--seconds', type=int, default=5); p.add_argument('--people', type=int, default=14); p.add_argument('--first-job', help='id of a lot that is placed one level lower and raised by the engineer as his first job (needs the helper script)'); p.add_argument('--raids', choices=('off', 'leave'), default='off', help='off = the colony starts with raids switched off (/colony raids on switches them on)'); p.add_argument('--force', action='store_true')
    a = p.parse_args(); plan = json.load(open(a.plan)); lv = dict((q.split('=')[0], int(q.split('=')[1])) for q in a.level)
    if a.first_job:
        e = [q for q in plan['plots'] if q['id'] == a.first_job]
        if not e: print('--first-job %s: no such lot' % a.first_job); return 1
        lv[a.first_job] = max(1, lv.get(a.first_job, e[0].get('level') or e[0].get('level_max') or 2) - 1)
    try:
        if json.load(open(os.path.join(a.pack, 'pack.json')))['name'] != PACK_NAME: raise Stop('the style pack is not called "%s"' % PACK_NAME)
        B = lots(plan, a.phase, a.pack, lv); bad = overlaps(B); info = 'Checked: no two lots overlap.'
        if a.joint:
            b2, res, ground = with_checker(a.joint, plan, B, a.phase); bad += b2; info += ' Plan checker: %s, no failure; ground %s.' % (res, ground)
        if a.joint: site_cells(a.joint, B)
        whole_cells(a.pack, B)
        if bad and not a.force: raise Stop('NOTHING WRITTEN:\n  ' + '\n  '.join(bad))
        B, claimed, note = order(B)
    except Stop as x:
        print(x); return 1
    for b in B:
        if b['id'] == a.first_job: b['material'] = material(a.pack, b)
    z, F = write(B, claimed, note, a, info)
    for i, b in enumerate(B, 1): print('%2d %-26s L%d %-42s hut %s %s box %s border %d' % (i, b['name'], b['level'], b['path'], b['hut'], b['turn'], b['box'], b['border_before']))
    for q in note: print('note:', q)
    print('%s: %d functions, %d bytes; %s' % (z, len(F), os.path.getsize(z), info)); return 0


if __name__ == '__main__': sys.exit(main())
