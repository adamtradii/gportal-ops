#!/usr/bin/env python3
"""What stands on the real server, as lists of blocks for the release test. The generators of this repository make them, so nothing has to be copied after an upload.

    python3 scripts/release_round/stand.py <folder>      writes the lists of everything in STANDS (round.py does it itself when it freezes a round, into rounds/<round>/stand)

AFTER AN UPLOAD of a new pack: add its name to STANDS, in the order in which the lines are typed, its line to LINES and its rooms to ROOMS. Then the next round builds and checks it too.
Files: <name>_cells.json (format: land.py), <name>_data.json (blocks with all their settings and the data of the machines: data.py), levers.json, rooms.json (closed = nobody may ever be in there, open = people, but no monsters, lamps = a row
of lamps that is counted now and then, here the charge of the battery; boxes x0 y0 z0 x1 y1 z1)"""
import json, os, re, subprocess, sys, tempfile, zipfile
import places
STANDS = ['fuel', 'oil', 'factory', 'power', 'turbolift']                      # the files of the real server since the third upload, 2026-12-25, 16:01 UTC, in the order in which their lines are typed: the turbolift last
LINES = {                                                                      # what the owner has typed => the words of the end (also when everything is there already)
    'fuel': [r'function fuel:start => \[Fuel\] (?:Done|The four towers have)', r'function fuel:dock => \[Fuel\] (?:Done\. The diesel|The dock is there)'],
    'oil': [r'function oil:start => \[Oil\] (?:Now type /save-all|All is there)'],
    'factory': [r'function factory:start => \[Factory\] (?:Now type /save-all|All is there|Everything else is there|Done\. The factory is (?:whole|up to date))'],
    'power': [r'function power:start => \[Power\] (?:Now type /save-all|All is there|Done\. The power station is whole)'],
    'turbolift': [r'function turbolift:start => \[Turbolift\] (?:Now type /save-all|All is there)']}
ROOMS = {
    'factory': dict(closed={'factory': [-1250, 42, 4920, -1189, 57, 4944], 'lift shaft': [-1255, 42, 4926, -1251, 88, 4930]}),
    'power': dict(closed={'bamboo': [-1245, 70, 4803, -1241, 75, 4823], 'battery': [-1261, 71, 4812, -1257, 75, 4816]}, open={'hall': [-1264, 69, 4783, -1241, 77, 4828], 'way': [-1246, 69, 4829, -1241, 110, 4847], 'hill': [-1247, 104, 4837, -1236, 112, 4905]}, lamps=[-1264, 70, 4801, -1264, 70, 4815])}          # (the cabins of the turbolift: out of its words.json)
MEANT = {('factory', 'turbolift'): 24}                                         # so many blocks two packs want differently on purpose: the turbolift's Factory cabin stands in the wall of the engine room, and there the turbolift is right
bid = lambda s: s.split('[')[0].split('{')[0]


def fuel():
    sys.path.insert(0, os.path.join(places.ROOT, 'scripts', 'fuel')); import fuel_towers as F
    new = {p: n for k in F.TOWERS for p, (_, n) in F.plan(k).items()}; new.update({p: F.PIPE for p in F.way()}); new.update({F.at(*k): v for k, v in F.DOCK}); new.update({F.sign(n)[0]: 'minecraft:dark_oak_wall_sign' for n in F.TOWERS})
    return {'fuel_cells.json': dict(about='white fuel towers, dock and the pipes under the towers', new=[[*c, bid(q)] for c, q in sorted(new.items())], touched=sorted(map(list, F.feed())), moving=[])}


def oil():
    """touched = earth that gets grass and leaves that may wither; moving = the beam of the pumpjack; data = what the building file says about every single machine"""
    sys.path.insert(0, os.path.join(places.ROOT, 'scripts', 'oil')); import oil_site as O
    skip = re.compile(r'structurize:|minecolonies:|linear_chassis|radial_chassis|pumpjack_bearing_b|pumpjack_head'); kind = {O.turned(t['x'], t['y'], t['z']): t for t in O.TILES}
    return {'oil_cells.json': dict(about='oil station, both pipes and the land round it', new=[[*c, bid(q)] for c, q in sorted(O.NEW.items()) if bid(q) not in O.KEEP], touched=sorted(map(list, set(O.SHELL) | set(O.LEAF))), moving=sorted(map(list, O.BEAM))),
            'oil_data.json': [[*c, bid(O.STN[c]), t] for c, t in sorted(kind.items()) if c in O.STN and not skip.search(O.STN[c])]}


def factory():
    """halls, elevator, storage line, line to the fuel towers; the version that lies in the kit: the present one, or the first one (pack d393a7d070), whose nine other blocks and black letters the generator still knows"""
    sys.path.insert(0, os.path.join(places.ROOT, 'scripts', 'groundpack')); import frozen
    kit = frozen.content(os.path.join(places.ROOT, 'pack', 'datapacks', 'factory_pack.zip')); env = {k: v for k, v in os.environ.items() if k not in ('FACTORY_OLDER', 'OLD_LAND')}
    with tempfile.TemporaryDirectory() as d:
        make = lambda *a, **e: subprocess.run([sys.executable, '-B', os.path.join(places.ROOT, 'scripts', 'factory', 'factory_pack.py'), *a], env={**env, **e}, check=True, capture_output=True); make('--ready', d)
        if kit != frozen.content(d + '/factory_pack.zip'):
            if frozen.sha(frozen.read(os.path.join(places.ROOT, 'pack', 'datapacks', 'factory_pack.zip'))) != FIRST: sys.exit('stand.py: the factory pack in the kit is neither the one that scripts/factory writes now nor the first one')
            env['FACTORY_OLDER'] = '1'; make('--ready', d)
        code = "import json, sys; sys.path.insert(0, %r); import factory_pack as B; print(json.dumps([[*c, q[c], d.get(c)] for q, d in ((B.CELL, B.DATA), (B.TOW, B.TDATA)) for c in sorted(q)]))" % os.path.join(places.ROOT, 'scripts', 'factory')
        data = json.loads(subprocess.run([sys.executable, '-B', '-c', code], env=env, check=True, capture_output=True, text=True).stdout)
        return {'factory_cells.json': load(d, 'factory_cells.json'), 'factory_data.json': data, 'levers.json': load(d, 'levers.json')}


FIRST = 'e270715b5f3fec10a665f5a009cca645531a1a726ab508299d4a955c4c72bffd'     # factory_pack.zip as it went up on 2026-12-25, 12:35 UTC


def load(d, n):
    with open(os.path.join(d, n)) as f: return json.load(f)


def other(name):
    """power station, turbolift: their own list of blocks already holds signs and settings"""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable, '-B', os.path.join(places.ROOT, 'scripts', name, name + '_pack.py'), '--ready', d], check=True, capture_output=True); out = {n: load(d, n) for n in (name + '_cells.json', 'levers.json') if os.path.exists(os.path.join(d, n))}
        if name == 'turbolift': out['rooms.json'] = dict(closed=rooms(load(d, 'words.json')))
        return out


def rooms(words): return {k[7:]: [int(v) for v in b.split(',')] for n, t in words.items() if n.startswith('for round.py freeze') for k, b in [q.split('=') for q in t.split()]}


def write(out):
    os.makedirs(out, exist_ok=True); levers, room = [], {'closed': {}, 'open': {}, 'lamps': None}
    for name in STANDS:
        for n, v in ({'fuel': fuel, 'oil': oil, 'factory': factory}.get(name) or (lambda: other(name)))().items():
            if n == 'levers.json': levers += v; continue
            if n == 'rooms.json': [room[k].update(b) for k, b in v.items()]; continue
            with open(os.path.join(out, n), 'w') as f: json.dump(v, f, separators=(',', ':'))
    for name in STANDS: r = ROOMS.get(name, {}); [room[k].update(r.get(k, {})) for k in ('closed', 'open')]; room['lamps'] = r.get('lamps', room['lamps'])
    for n, v in (('levers.json', levers), ('rooms.json', room)):
        with open(os.path.join(out, n), 'w') as f: json.dump(v, f)


if __name__ == '__main__': write(sys.argv[1]); print('\n'.join('%9d  %s' % (os.path.getsize(os.path.join(sys.argv[1], n)), n) for n in sorted(os.listdir(sys.argv[1]))))
