#!/usr/bin/env python3
"""What stands on the real server, as lists of blocks for the release test. The generators of this repository make them, so nothing has to be copied after an upload.

    python3 scripts/release_round/stand.py <folder>      writes the lists of everything in STANDS (round.py does it itself when it freezes a round, into rounds/<round>/stand)

AFTER AN UPLOAD of a new pack: add its name to STANDS, in the order in which the lines are typed, and its line to LINES. Then the next round builds and checks it too.
Files: <name>_cells.json (format: land.py), <name>_data.json (blocks with all their settings and the data of the machines: data.py), levers.json"""
import json, os, re, subprocess, sys, tempfile, zipfile
import places
STANDS = ['fuel', 'oil', 'factory', 'power', 'turbolift']                      # the files of the real server since 2026-12-25, 14:12 UTC, in the order in which their lines are typed: the turbolift last
LINES = {                                                                      # what the owner has typed => the words of the end (also when everything is there already)
    'fuel': [r'function fuel:start => \[Fuel\] (?:Done|The four towers have)', r'function fuel:dock => \[Fuel\] (?:Done\. The diesel|The dock is there)'],
    'oil': [r'function oil:start => \[Oil\] (?:Now type /save-all|All is there)'],
    'factory': [r'function factory:start => \[Factory\] (?:Now type /save-all|All is there|Everything else is there|Done\. The factory is (?:whole|up to date))'],
    'power': [r'function power:start => \[Power\] (?:Now type /save-all|All is there|Done\. The power station is whole)'],
    'turbolift': [r'function turbolift:start => \[Turbolift\] (?:Now type /save-all|All is there)']}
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
    """the version that lies in the kit: the present one, or the first one (pack d393a7d070), whose nine other blocks and black letters the generator still knows"""
    sys.path.insert(0, os.path.join(places.ROOT, 'scripts', 'groundpack')); import frozen
    kit = frozen.content(os.path.join(places.ROOT, 'pack', 'datapacks', 'factory_pack.zip')); env = {k: v for k, v in os.environ.items() if k not in ('FACTORY_OLDER', 'OLD_LAND')}
    with tempfile.TemporaryDirectory() as d:
        make = lambda *a, **e: subprocess.run([sys.executable, '-B', os.path.join(places.ROOT, 'scripts', 'factory', 'factory_pack.py'), *a], env={**env, **e}, check=True, capture_output=True); make('--ready', d)
        if kit != frozen.content(d + '/factory_pack.zip'):
            if frozen.sha(frozen.read(os.path.join(places.ROOT, 'pack', 'datapacks', 'factory_pack.zip'))) != FIRST: sys.exit('stand.py: the factory pack in the kit is neither the one that scripts/factory writes now nor the first one')
            env['FACTORY_OLDER'] = '1'; make('--ready', d)
        code = "import json, sys; sys.path.insert(0, %r); import factory_pack as B; print(json.dumps([[*c, B.CELL[c], B.DATA.get(c)] for c in sorted(B.CELL)]))" % os.path.join(places.ROOT, 'scripts', 'factory')
        data = json.loads(subprocess.run([sys.executable, '-B', '-c', code], env=env, check=True, capture_output=True, text=True).stdout)
        return {'factory_cells.json': load(d, 'factory_cells.json'), 'factory_data.json': data, 'levers.json': load(d, 'levers.json')}


FIRST = 'e270715b5f3fec10a665f5a009cca645531a1a726ab508299d4a955c4c72bffd'     # factory_pack.zip as it went up on 2026-12-25, 12:35 UTC


def load(d, n):
    with open(os.path.join(d, n)) as f: return json.load(f)


def other(name):
    """power station, turbolift: their own list of blocks already holds signs and settings"""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable, '-B', os.path.join(places.ROOT, 'scripts', name, name + '_pack.py'), '--ready', d], check=True, capture_output=True); return {n: load(d, n) for n in (name + '_cells.json', 'levers.json') if os.path.exists(os.path.join(d, n))}


def write(out):
    os.makedirs(out, exist_ok=True); levers = []
    for name in STANDS:
        for n, v in ({'fuel': fuel, 'oil': oil, 'factory': factory}.get(name) or (lambda: other(name)))().items():
            if n == 'levers.json': levers += v; continue
            with open(os.path.join(out, n), 'w') as f: json.dump(v, f, separators=(',', ':'))
    with open(os.path.join(out, 'levers.json'), 'w') as f: json.dump(levers, f)


if __name__ == '__main__': write(sys.argv[1]); print('\n'.join('%9d  %s' % (os.path.getsize(os.path.join(sys.argv[1], n)), n) for n in sorted(os.listdir(sys.argv[1]))))
