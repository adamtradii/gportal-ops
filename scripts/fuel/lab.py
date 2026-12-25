#!/usr/bin/env python3
"""The Camelus and its diesel dock on a TEST server: what nobody wants to type by hand. It types cheats into the console, so never use it for the real server.

  python3 scripts/fuel/lab.py <lab folder> <what> ...

  pack              puts the data pack into the lab's world and loads it; its messages also go to the log, because nobody reads the test player's chat
  build             a test player at the towers, then fuel:start and fuel:dock
  show              towers, small tank, truck, port and engine in one line each; docked or not; where truck and rear arm stand
  fill 1=200 3=100 truck=300      buckets of diesel into tower 1, tower 3, the truck (0 empties)
  dock | undock     key R and the lever at the dock, as the owner does it
  valve 1 | valve 0               one click on the truck's red wheel "Pipeline valve", valve 0 = Shift + click
  pumps on | off    the truck's lever "Switch power pump"
  coal 8            pieces of coal into the red engine
  run park          any command of the pack (here fuel:park), with its answer
  again [pumps | valve]      docks a second time and says FLOWS or STANDS STILL; then switches the pumps (flows again) or the wheel (does not help) off and on

The lab folder needs all mods of the server and a copy of the real world with the truck in it: docs/airbase/FUEL.md, "A test server for this"."""
import json, math, os, re, sys, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuel_towers as F

# Blocks of the truck, in the place where the vehicle mod keeps them (copy of the world of 2026-12-24, 3:14 PM Pacific). They stay the same as long as nobody takes the truck apart.
PORT, TANK, VALVES = (20481030, 128, 20487182), (20481023, 130, 20487178), ((20481025, 129, 20487181), (20481025, 127, 20487181))      # filling line, emptying line: both on the shaft of the two red wheels
KEY_R, PUMPS = (20481025, 127, 20487179), (20481027, 129, 20487183)
LEVER, BEHIND = F.at(0, 2, 5), F.at(0, 2, 6)                                     # the dock's lever and the gray block it hangs on
PLAYER = 'Commander'
labctl = None


def raw(cmd, wait=.4):
    """types one console command and returns what the log says within the next moments"""
    start = labctl._size(); labctl.send(cmd); time.sleep(wait); return '\n'.join(labctl._read_from(start)[0])


def b(p): return '%d %d %d' % tuple(p)


def data(p, path, wait=.25):
    m = re.search(r'block data: (.*)', raw('data get block %s %s' % (b(p), path), wait)); return m[1].strip() if m else None


def fluid(p): return int(re.sub(r'\D', '', data(p, 'TankContent.Fluid.amount') or '') or 0)


def docked(): return data(F.CONNECTOR, 'OtherConnector') is not None


def vehicle(select):
    """middle, heading of the cab in degrees (0 north, 90 east) and speed of a vehicle"""
    r = raw('sable info @e[%s]' % select, .2); n = r'(-?[\d.]+(?:E-?\d+)?)'
    p, o, v = (re.search(k + ': ' + ' '.join([n] * c), r) for k, c in (('Position', 3), ('Orientation', 4), ('Linear Velocity', 3)))
    if not p: return None
    x, y, z, w = map(float, o.groups())
    return [round(float(q), 2) for q in p.groups()], round(math.degrees(math.atan2(-(1 - 2 * (y * y + z * z)), 2 * (x * z - y * w))) % 360), round(math.dist((0, 0, 0), list(map(float, v.groups()))), 2)


def run(name, wait=1.5):
    r = raw('execute as %s at @s run function fuel:%s' % (PLAYER, name), wait); print('/function fuel:' + name)
    for l in r.splitlines():
        if '[Fuel]' in l: print('    ', l.split(']: ', 1)[-1].replace('[Not Secure] ', '')[:240])


def show(title=''):
    e = raw('data get block ' + b(F.ENGINE), .3); burn, coal = re.search(r'BurnTime: (\d+)', e), re.search(r'count: (\d+)', e)
    print('%-34s tower 1 %d, tower 3 %d, small tank %d, TRUCK %d mB | dock %s, port %s | engine burns %s, coal %s | %s' % (
        title, fluid(F.corner(1)), fluid(F.corner(3)), fluid(F.SMALL), fluid(TANK), data(F.CONNECTOR, 'Tank.Amount'), data(PORT, 'Tank.Amount'),
        burn[1] if burn else '-', coal[1] if coal else 0, 'docked' if docked() else 'not docked'), flush=True)


def flows(title, wait=5):
    was = fluid(TANK); time.sleep(wait); now = fluid(TANK); ok = now > was
    print('%-62s truck %d -> %d mB  %s (%s)' % (title, was, now, 'FLOWS' if ok else 'STANDS STILL', 'docked' if docked() else 'not docked'), flush=True); return ok


def fill(p, buckets):
    raw('data merge block %s {TankContent:{Fluid:{id:"createdieselgenerators:diesel",amount:%d}}}' % (b(p), buckets * 1000) if buckets else 'data modify block %s TankContent set value {}' % b(p), .3)


def lever(on):                                                                   # the block behind is put down twice, so that the dock notices the lever
    raw('setblock %s minecraft:lever[face=wall,facing=west,powered=%s]' % (b(LEVER), 'true' if on else 'false'), .1)
    raw('setblock %s minecraft:white_concrete' % b(BEHIND), .1); raw('setblock %s minecraft:gray_concrete' % b(BEHIND), .1)


def key_r(on): raw('setblock %s create:powered_toggle_latch[facing=west,powering=%s,powered=false]' % (b(KEY_R), 'true' if on else 'false'), .2)


def valve(on):
    """what a click on a red wheel does (with Shift: closes): it turns both valves"""
    for v in VALVES: raw('data merge block %s {Pointer:{Speed:0f,Target:%df,Value:%df,Force:1b}}' % (b(v), on, on), .2)


def pumps(on): raw('setblock %s minecraft:lever[face=wall,facing=south,powered=%s]' % (b(PUMPS), 'false' if on else 'true'), .2)      # not powered = the pumps run


def coal(n):
    """by way of a hopper, as `item replace` does not work on the engine"""
    x, y, z = F.ENGINE; top = b((x, y + 1, z)); raw('setblock %s minecraft:hopper{Items:[{Slot:0b,id:"minecraft:coal",count:%d}]}' % (top, n), .3); time.sleep(n * .42 + 1)
    raw('data modify block %s Items set value []' % top, .2); raw('setblock %s minecraft:air' % top, .2)


def dock(): key_r(True); lever(True); time.sleep(3.5)


def undock(): lever(False); time.sleep(2.5)


def pack():
    """the same commands as the real pack, but every message is said aloud as well"""
    files = F.pack(); out = {}
    for name, text in files.items():
        lines = []
        for l in text.splitlines():
            i = l.find('tellraw @s ')
            if name.endswith('.mcfunction') and i >= 0:
                lines.append(l[:i] + 'say ' + ''.join(p if isinstance(p, str) else p.get('text', '(number)') for p in json.loads(l[i + 11:])))      # `say` cannot tell a score
            lines.append(l)
        out[name] = '\n'.join(lines) + '\n' if name.endswith('.mcfunction') else text
    folder = os.path.join(labctl.SRV, 'world', 'datapacks'); os.makedirs(folder, exist_ok=True)
    with zipfile.ZipFile(os.path.join(folder, 'fuel_pack.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(out): z.writestr(name, out[name])
    start = labctl._size(); labctl.send('reload'); t = time.time(); log = ''
    while time.time() - t < 150 and 'Server resource reload complete' not in log: time.sleep(1); log = '\n'.join(labctl._read_from(start)[0])
    bad = [l[:300] for l in log.splitlines() if 'Failed to load function fuel:' in l]
    print('loaded in %d s, faults: %s' % (time.time() - t, bad or 'none')); return not bad


def build():
    raw('lab town player %s -1091 70 4895' % PLAYER, 2); t = time.time(); places = [F.corner(1), F.CONNECTOR, F.ROOM[:3], (F.ROOM[3], F.ROOM[1], F.ROOM[5])]
    raw('forceload add -1104 4864 -1040 4927')                                   # the land around the helipad: for a test player the server loads only the surroundings of the place where it joined. Never do this with the truck's own chunks
    while not ('THERE' in raw('execute %s run say THERE' % ' '.join('if loaded ' + b(p) for p in places), .5) and vehicle('name=' + F.TRUCK)):      # a fresh world takes a while
        if time.time() - t > 90: print('the towers or the truck do not load: is the copy of the real world in place, with its folder sublevels?'); return False
        time.sleep(2)
    time.sleep(3); run('start', 2.5); run('dock', 3); return True


def again(then=''):
    fill(F.corner(1), 200); fill(F.corner(3), 200); fill(TANK, 100); pumps(True); valve(1); undock(); dock(); coal(6); pumps(False); time.sleep(1); pumps(True); first = flows('docked, wheel open, pumps off and on, coal in')
    undock(); dock(); second = flows('released with the lever and docked again')
    if then == 'pumps': pumps(False); time.sleep(1); pumps(True); second = flows('"Switch power pump" off and on again')
    if then == 'valve': valve(0); time.sleep(2); valve(1); second = flows('red wheel shut and opened again')
    return first and second


def main(a):
    global labctl
    if len(a) < 2: print(__doc__); return 2
    sys.path.insert(0, os.path.abspath(a[0])); import labctl as l; labctl = l
    if not labctl.running(): print('that test server is not running: python3 %s/labctl.py start' % a[0]); return 2
    what, rest = a[1], a[2:]
    if what in ('dock', 'undock', 'coal', 'again') and not data(F.CONNECTOR, 'Extension'): print('there is no dock yet: python3 scripts/fuel/lab.py %s build' % a[0]); return 1
    if what == 'pack': return 0 if pack() else 1
    if what == 'build': return 0 if build() and not show() else 1
    elif what == 'show': show(); print('truck', vehicle('name=' + F.TRUCK), 'rear arm', vehicle(F.ARM), '(middle, heading of the cab, speed)')
    elif what == 'fill':
        for k, v in (r.split('=') for r in rest): fill({'1': F.corner(1), '3': F.corner(3), 'truck': TANK}[k], int(v))
        time.sleep(1); show()
    elif what == 'dock': dock(); show()
    elif what == 'undock': undock(); show()
    elif what == 'valve': valve(int(rest[0])); show()
    elif what == 'pumps': pumps(rest[0] == 'on'); show()
    elif what == 'coal': coal(int(rest[0])); show()
    elif what == 'run': run(rest[0], 2)
    elif what == 'again': return 0 if again(rest[0] if rest else '') else 1
    else: print(__doc__); return 2
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
