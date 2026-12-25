"""Working machines for the oil buildings: pipes, pumps, shafts, tanks, pumpjack, distillation tower, engine. Blocks of Create, Create Diesel Generators (CDG)
and The Factory Must Grow (TFMG). What each of them needs was read in the mods' code and tried on a test server; the reasons stand beside the parts.
Rules for every machine in this pack:
- It must work however the building is turned or mirrored. So no data in the file may name a direction or a place, and nothing may hang on `pumpjack_bearing_b`
  turning with the building: the mod forgot that (see pumpjack()).
- Pipes are TFMG pipes with `Locked`: they keep the openings of the file. A plain pipe joins whatever fluid block stands beside it, and when only one side is
  left it opens the opposite one and spills.
- After any change: python src/machinecheck.py (every shaft turns, no two gears fight, every pump finds both its tanks)."""
from nbtlib import Float, IntArray
from shapes import *
C, G, T, D = 'create:', 'createdieselgenerators:', 'tfmg:', 'createdeco:'
CRUDE, DIESEL, GASOLINE = G+'crude_oil', G+'diesel', G+'gasoline'
SIX = {'north': (0, 0, -1), 'south': (0, 0, 1), 'east': (1, 0, 0), 'west': (-1, 0, 0), 'up': (0, 1, 0), 'down': (0, -1, 0)}
BACK = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east', 'up': 'down', 'down': 'up'}
FACE = {v: k for k, v in SIX.items()}
AXIS = {'north': 'z', 'south': 'z', 'east': 'x', 'west': 'x', 'up': 'y', 'down': 'y'}
yes, no = Byte(1), Byte(0)
def holds(fluid, mb): return Compound({'Fluid': Compound({'id': String(fluid), 'amount': Int(mb)})})

# ---------- pipes: black = crude oil, yellow = diesel, white = gasoline
KIND = {'crude': 'cast_iron_pipe', 'diesel': 'brass_pipe', 'gasoline': 'aluminum_pipe'}
def _write(b, c):
    kind, dirs, wall = b.pipes[c]; st = ','.join(f'{d}={"true" if d in dirs else "false"}' for d in sorted(SIX))
    if wall: b.put(*c, f'{G}{wall}_concrete_encased_fluid_pipe[{st}]')                      # looks like the wall it goes through
    else: b.put(*c, f'{T}{KIND[kind]}[{st},waterlogged=false]'); b.data(*c, Locked=yes)
def pipe(b, kind, *pts, wall=(), colour='white'):
    """pipe along the corner points. The first and the last point are what it joins: a machine (left alone) or a pipe that is there already (gets a branch).
    Cells listed in wall go through a concrete wall of that colour"""
    if not hasattr(b, 'pipes'): b.pipes = {}
    run = [pts[0]]
    for p in pts[1:]:
        q = run[-1]; n = max(abs(p[i]-q[i]) for i in range(3)); assert sum(p[i] != q[i] for i in range(3)) == 1, (q, p)
        run += [tuple(q[i]+(p[i]-q[i])//n*k for i in range(3)) for k in range(1, n+1)]
    for i, c in enumerate(run):
        ends = i in (0, len(run)-1)
        if ends and c not in b.pipes: continue
        k = b.pipes.setdefault(c, (kind, set(), colour if c in wall else None)); assert k[0] == kind, (c, kind, k)
        for q in run[max(i-1, 0):i]+run[i+1:i+2]: k[1].add(FACE[tuple(q[j]-c[j] for j in range(3))])
        _write(b, c)
def pump(b, x, y, z, facing): b.put(x, y, z, f'{C}mechanical_pump[facing={facing}]')        # pushes to the side it faces, 48 mB a tick at 96 rpm; it is a small cog itself

# ---------- shafts
def cog(b, x, y, z, axis): b.put(x, y, z, f'{C}cogwheel[axis={axis}]')
def shaft(b, x0, x1, y0, y1, z0, z1, axis): b.box(x0, x1, y0, y1, z0, z1, f'{C}shaft[axis={axis}]')
def gearbox(b, x, y, z, axis): b.put(x, y, z, f'{C}gearbox[axis={axis}]')                    # joins the four sides that are not on its axis
def clutch(b, x, y, z, axis, off): b.put(x, y, z, f'{C}clutch[axis={axis},powered={"true" if off else "false"}]')          # a signal opens it
def switch(b, x, y, z, facing, on, off, inverted):
    """threshold switch: looks at the tank it faces ('down' = it stands on the tank). Signal from `on` mB up until it falls to `off`; inverted = the other way round.
    It gives its signal to the clutch beside it, no dust needed"""
    b.put(x, y, z, f'{C}stockpile_switch[facing={"north" if facing == "down" else facing},level=0,target={"floor" if facing == "down" else "wall"}]')
    b.data(x, y, z, OnAboveAmount=Float(on), OffBelowAmount=Float(off), Inverted=yes if inverted else no, Powered=yes if inverted else no, PoweredAfterDelay=no)
    # `Powered` says "the tank is full": false in truth, so the switch changes its mind in its first second and tells the clutch. Without that change it stays silent and the clutch closed

# ---------- tanks
def core(b, x0, y0, z0, w, h, block=C+'fluid_tank', fluid=None, each=8000):
    """square tank as the game shows it once it has joined up. fluid: what it holds at the start. Every block below the top layer brings its own share, so it does
    not matter which corner leads after a turn. None in the top layer: the block that is set last would read its share after the tank has joined, and stay a tank of its own"""
    for dx in range(w):
        for dz in range(w):
            for dy in range(h):
                win = 'window' if w == 1 or w == 3 and (dx == 1) != (dz == 1) else 'window_'+('n' if dz == 0 else 's')+('w' if dx == 0 else 'e') if w == 2 else 'plain'
                b.put(x0+dx, y0+dy, z0+dz, f'{block}[bottom={"true" if dy == 0 else "false"},shape={win},top={"true" if dy == h-1 else "false"}]')
                if fluid and dy < h-1: b.data(x0+dx, y0+dy, z0+dz, Uninitialized=yes, Window=yes, Size=Int(1), Height=Int(1), TankContent=holds(fluid, each))

MEK = 'mekanism:basic_mechanical_pipe'
def pipeline(b, x, y, z, *pts):
    """start of a long pipe, right below the head tank at x, y+1, z. A Create pump pushes nothing straight into a Mekanism pipe (measured), so its pump fills that small tank and the
    first pipe draws it out: `connection` 2 = pull, on all six sides, so it is the same however the building stands. The rest are plain pipes: they join by themselves and never spill at the end"""
    run = [(x, y, z)]
    for p in pts:
        q = run[-1]; n = max(abs(p[i]-q[i]) for i in range(3)); run += [tuple(q[i]+(p[i]-q[i])//n*k for i in range(3)) for k in range(1, n+1)]
    for c in run: b.put(*c, MEK)
    b.data(x, y, z, connection=IntArray([2]*6))

def feed(b, x, y, z):
    """one pipe between a tank above and an engine below: draws out of the tank (`connection` in the order down, up, north, south, west, east; 2 = pull), gives to the engine. It needs no turning
    pump: a hired builder sets the tank long after the engine has burnt its first bucket, and a pump that hangs on that engine would never turn again (seen in a test). Up and down do not turn with the building"""
    b.put(x, y, z, MEK); b.data(x, y, z, connection=IntArray([0, 2, 0, 0, 0, 0]))

# ---------- the big machines
def pumpjack(b, tail, pivot, head, z, crank, beam, side=1):
    """walking beam along x at height crank+3 in the plane z: tail at x=tail, pivot at x=pivot, head and well at x=head. The pivot's bearing, the one to click, stands at z+side.
    Returns the height of the beam.
    - The mod wants exactly one `bearing_b` 4 to 16 blocks from the pivot, looking along the beam, with a crank three blocks below it. It does not turn with
      the building, so after a quarter turn it looks across and the pumpjack does not start. So there are two, left and right of the tail, one looking along the
      beam and one across it, each with its own crank: whichever way the building stands, one of them is right and the other is not counted.
      It is also how a real pumpjack looks: two cranks, one on each side.
    - No glue: the radial chassis at the pivot takes every block that touches the beam in its plane, up to 8 blocks away, the linear chassis at the tail takes the
      two bearings. So nothing else may touch the beam in the plane z.
    - One turn of the crank brings 1,000 mB x head arm / tail arm."""
    y = crank+3; east = head > tail; to, fro = ('east', 'west') if east else ('west', 'east')
    for dz, f in ((-1, to), (1, 'south')):
        b.put(tail, crank, z+dz, f'{G}pumpjack_crank[facing={to}]'); b.data(tail, crank, z+dz, ScrollValue=Int(0))
        b.put(tail, y, z+dz, f'{G}pumpjack_bearing_b[facing={f}]')
    b.put(tail, y, z, f'{C}linear_chassis[axis=z,sticky_bottom=true,sticky_top=true]'); b.data(tail, y, z, ScrollValue=Int(1))
    b.box(min(tail, head)+1, max(tail, head)-1, y, y, z, z, beam)
    b.put(pivot, y, z, f'{C}radial_chassis[axis=z,sticky_east=true,sticky_north=true,sticky_south=true,sticky_west=true]')
    b.put(head, y, z, f'{G}pumpjack_head[facing={to}]')
    b.put(pivot, y, z+side, f'{G}pumpjack_bearing[facing={"north" if side > 0 else "south"}]')
    b.marker(pivot, y, z+side, 'usmb_oil')                                                  # the small server script oil_start.js waits for it and sets the beam in motion; without the script one right click does it
    return y
def well(b, x, y, z):
    """hole at height y, one pipe and one block of bedrock below it: the mod only asks for a pipe that ends on bedrock, how deep is all the same"""
    b.put(x, y, z, G+'pumpjack_hole'); pipe(b, 'crude', (x, y, z), (x, y-2, z)); b.put(x, y-2, z, 'bedrock')
def tower(b, x0, y0, z0):
    """burners at y0, crude oil at y0+1, diesel at y0+2, gasoline at y0+3 (3 x 3 each). The heat never goes out: the data of a burner fed with a creative blaze cake.
    The levels are in the file as freshly set blocks (top=true, bottom=true), not as they look in the end: the mod compares with the state it was set with, and only
    when that differs it puts the rims between the levels right. With the final look in the file they stay wrong for good (seen on the test server)"""
    for x in range(x0, x0+3):
        for z in range(z0, z0+3):
            b.put(x, y0, z, f'{C}blaze_burner[blaze=seething,facing=north]'); b.data(x, y0, z, isCreative=yes)
            for k in range(3): b.put(x, y0+1+k, z, f'{G}distillation_tank[bottom=true,shape=plain,top=true]')
def engine(b, x, y, z, facing, mb=1000):
    """large diesel engine, shaft along its facing, fuel from above only. It starts with its own tank full (20,000 ticks). Silencer: a quiet neighbour"""
    b.put(x, y, z, f'{G}large_diesel_engine[facing={facing},pipe=true,powered=false]')
    b.data(x, y, z, Height=Int(1), Upgrade=String(G+'silencer'), ScrollValue=Int(0), TankContent=holds(DIESEL, mb))
def flare(b, x, y, z): b.put(x, y, z, T+'flarestack[lit=false]')
