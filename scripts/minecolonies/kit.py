"""Building kit in the look of the airbase (military_airbase.nbt): shared palette and parts.

Conventions (all functions take the Canvas first):
- +x east, +z south, +y up. A building's FRONT faces south (+z) unless said otherwise.
- "ground y" g = the layer of the walking surface outside (apron/floor blocks replace the terrain's top block
  at y = g); rooms stand on a floor at y = g, their first air layer is g + 1.
- facing names: north/south/east/west.
"""
from canvas import Canvas, AIR, KEEP, SOLID, DIRS, CW, CCW, OPP, HORIZ, AXIS, REG, parse, fmt

# ---- palette: every id is checked against the 1.21.1 registry when this module is imported ----------------
P = dict(
    wall='minecraft:green_terracotta',        # normal walls
    base='minecraft:cyan_terracotta',         # base course of every wall (1 high, 3 on hangars)
    roof='minecraft:green_concrete',          # gable and arched roofs
    trim='minecraft:polished_deepslate',      # flat roofs, parapets, pilasters, door frames, ribs
    trim_slab='minecraft:polished_deepslate_slab',
    trim_stairs='minecraft:polished_deepslate_stairs',
    trim_wall='minecraft:polished_deepslate_wall',
    glass='minecraft:gray_stained_glass',     # windows: 2 wide x 2 high
    glass_cab='minecraft:light_blue_stained_glass',  # tower cabs only
    floor='minecraft:spruce_planks',          # living/office floors
    floor_work='minecraft:polished_andesite',  # workshop/hangar floors
    apron='minecraft:smooth_stone',           # sidewalks and aprons around buildings
    apron_slab='minecraft:smooth_stone_slab',
    road='minecraft:gray_concrete',
    pad='minecraft:light_gray_concrete',
    line='minecraft:yellow_concrete',         # floor markings
    haz_a='minecraft:yellow_concrete',        # hazard stripes: 2 yellow, 2 black
    haz_b='minecraft:black_concrete',
    heavy='minecraft:stone_bricks',           # secure/heavy buildings, fence base, tower footings
    tech='minecraft:white_concrete',          # technical: towers, tanks
    band='minecraft:red_concrete',            # red band on technical buildings
    bars='minecraft:iron_bars',
    light='minecraft:sea_lantern',            # roof lights (level 3+ only: hard to get early)
    lantern='minecraft:lantern',
    door='minecraft:spruce_door',
    door_secure='minecraft:iron_door',
    button='minecraft:stone_button',
    log='minecraft:spruce_log',
    plank='minecraft:spruce_planks',
    plank_slab='minecraft:spruce_slab',
    plank_stairs='minecraft:spruce_stairs',
    fence='minecraft:spruce_fence',
    gate='minecraft:spruce_fence_gate',
    trapdoor='minecraft:spruce_trapdoor',
    dark='minecraft:dark_oak_planks',         # tower rails and roofs
    dark_slab='minecraft:dark_oak_slab',
    dark_stairs='minecraft:dark_oak_stairs',
    bed='minecraft:green_bed',
    locker='minecraft:barrel',
    chest='minecraft:chest',
    metal='minecraft:iron_block',
    ladder='minecraft:ladder',
    grass='minecraft:grass_block',
    dirt='minecraft:dirt',
    gravel='minecraft:gravel',
    sand='minecraft:sand',
    wool_r='minecraft:red_wool', wool_w='minecraft:white_wool', wool_b='minecraft:blue_wool', wool_o='minecraft:orange_wool',
    wool_g='minecraft:green_wool',
    carpet_g='minecraft:green_carpet',
    table='minecraft:spruce_slab',
    bookshelf='minecraft:bookshelf',
    crafting='minecraft:crafting_table',
    furnace='minecraft:furnace',
    water='minecraft:water',
)
for _k, _v in P.items():
    REG.norm(_v)


def B(name, **props):
    """'spruce_stairs', facing='north' -> validated state string. Unknown ids/properties raise."""
    if ':' not in name:
        name = 'minecraft:' + name
    return REG.norm(fmt(name, {k: str(v).lower() if isinstance(v, bool) else str(v) for k, v in props.items()}))


def rng(a, b):
    return range(min(a, b), max(a, b) + 1)


# ---- ground ----------------------------------------------------------------------------------------------
def foundation(c, x0, z0, x1, z1, g, depth=2):
    """Solid-ground placeholder under a footprint (layers g-1 .. g-depth): filled only where the terrain has holes."""
    c.fill((x0, g - depth, z0), (x1, g - 1, z1), SOLID, over=False)


def ground(c, x0, z0, x1, z1, g, block=None, clear=4, depth=2):
    """A paved patch at ground level with `clear` layers of air above it and foundation below."""
    c.fill((x0, g, z0), (x1, g, z1), block or P['apron'])
    if clear:
        c.fill((x0, g + 1, z0), (x1, g + clear, z1), AIR, over=False)
    if depth:
        foundation(c, x0, z0, x1, z1, g, depth)


# ---- walls, openings -------------------------------------------------------------------------------------
def walls(c, x0, z0, x1, z1, y0, h, base_h=1, wall=None, base=None, corners=None):
    """Perimeter walls of the rectangle, y0 .. y0+h-1; the lowest base_h courses in the base colour.
    corners: block for the four corner columns (e.g. P['trim'] pilasters)."""
    wall = wall or P['wall']
    base = base or P['base']
    if base_h:
        c.walls((x0, y0, z0), (x1, y0 + base_h - 1, z1), base)
    if h > base_h:
        c.walls((x0, y0 + base_h, z0), (x1, y0 + h - 1, z1), wall)
    if corners:
        for x in (x0, x1):
            for z in (z0, z1):
                c.fill((x, y0, z), (x, y0 + h - 1, z), corners)


def room(c, x0, z0, x1, z1, g, h, floor=None, **kw):
    """Floor at g, walls g+1 .. g+h, air inside, foundation below. Interior is x0+1..x1-1, z0+1..z1-1."""
    c.fill((x0, g, z0), (x1, g, z1), floor or P['floor'])
    c.fill((x0 + 1, g + 1, z0 + 1), (x1 - 1, g + h, z1 - 1), AIR)
    walls(c, x0, z0, x1, z1, g + 1, h, **kw)
    foundation(c, x0, z0, x1, z1, g)


def window(c, x, y, z, along, w=2, h=2, glass=None):
    """Window starting at (x, y, z), w wide along axis 'x' or 'z', h high."""
    glass = glass or P['glass']
    for i in range(w):
        for j in range(h):
            if along == 'x':
                c.set(x + i, y + j, z, glass)
            else:
                c.set(x, y + j, z + i, glass)


def windows_row(c, a, b, fixed, y, along, w=2, h=2, gap=3, margin=2, skip=(), glass=None):
    """Evenly spaced windows on a straight wall. along='x': wall cells (a..b, fixed=z); along='z': (fixed=x, a..b).
    margin: wall cells kept solid at both ends; gap: minimum wall cells between windows;
    skip: coordinates along the wall that must stay solid (doors and their frames)."""
    lo, hi = min(a, b) + margin, max(a, b) - margin
    n = hi - lo + 1
    if n < w:
        return []
    count = max(1, (n + gap) // (w + gap))
    used = count * w + (count - 1) * gap
    start = lo + (n - used) // 2
    out = []
    for i in range(count):
        s = start + i * (w + gap)
        cells = list(range(s, s + w))
        if any(t in skip for t in cells):
            continue
        if along == 'x':
            window(c, s, y, fixed, 'x', w, h, glass)
        else:
            window(c, fixed, y, s, 'z', w, h, glass)
        out.append(s)
    return out


def door(c, x, y, z, facing, block=None, hinge='left', open_=False):
    """Two-block door with its lower half at (x, y, z). `facing` = the direction a player looks when walking IN
    through it from outside (the door panel sits on the outside edge). Clears nothing else."""
    block = block or P['door']
    c.set(x, y, z, B(block, facing=facing, half='lower', hinge=hinge, open=open_))
    c.set(x, y + 1, z, B(block, facing=facing, half='upper', hinge=hinge, open=open_))


def secure_door(c, x, y, z, facing, hinge='left'):
    """Iron door with a stone button beside it outside and inside (iron doors need a button)."""
    door(c, x, y, z, facing, P['door_secure'], hinge)


def hazard_frame(c, cells):
    """Paint an ordered list of cells with 2-yellow / 2-black hazard stripes (door frames, thresholds)."""
    for i, (x, y, z) in enumerate(cells):
        c.set(x, y, z, P['haz_b'] if (i // 2) % 2 == 0 else P['haz_a'])


# ---- roofs -----------------------------------------------------------------------------------------------
def gable_courses(span):
    """Shallow stepped gable (2 run : 1 rise) over `span` cells: list of (rise, [offsets])."""
    out = []
    i = 0
    while True:
        lo, hi = 2 * i, span - 1 - 2 * i
        if lo > hi:
            break
        if hi - lo + 1 <= 4:
            out.append((i, list(range(lo, hi + 1))))
            break
        out.append((i, [lo, lo + 1, hi - 1, hi]))
        i += 1
    return out


def gable_roof(c, x0, z0, x1, z1, y, ridge='x', overhang=1, roof=None, gable=None, eave=None):
    """Stepped gable roof over the wall rectangle x0..x1, z0..z1 (outer wall lines). The first course sits at y
    (walls end at y-1) and overhangs by `overhang` on all sides. ridge='x': the ridge runs east-west.
    The gable end walls are filled with `gable` (default wall colour) up to the roof. Returns the ridge y."""
    roof = roof or P['roof']
    gable = gable or P['wall']
    if ridge == 'x':
        a0, a1, b0, b1 = x0, x1, z0, z1
    else:
        a0, a1, b0, b1 = z0, z1, x0, x1
    span = (b1 - b0 + 1) + 2 * overhang
    top = y
    for rise, offs in gable_courses(span):
        yy = y + rise
        top = yy
        for o in offs:
            b = b0 - overhang + o
            for a in range(a0 - overhang, a1 + overhang + 1):
                p = (a, yy, b) if ridge == 'x' else (b, yy, a)
                c.set(*p, roof)
        # gable end walls: the cells between the two sides of this course, on the two end wall lines
        inner = [b0 - overhang + o for o in range(min(offs), max(offs) + 1)]
        lo, hi = min(offs), max(offs)
        between = [b0 - overhang + o for o in range(lo, hi + 1) if o not in offs]
        for b in between:
            if b0 <= b <= b1:
                for a in (a0, a1):
                    p = (a, yy, b) if ridge == 'x' else (b, yy, a)
                    c.set(*p, gable)
                # air inside under the roof
                for a in range(a0 + 1, a1):
                    p = (a, yy, b) if ridge == 'x' else (b, yy, a)
                    c.set(*p, AIR, over=False)
    if eave:
        for a in range(a0 - overhang, a1 + overhang + 1):
            for b in (b0 - overhang - 1, b1 + overhang + 1):
                p = (a, y, b) if ridge == 'x' else (b, y, a)
                c.set(*p, eave, over=False)
    return top


def flat_roof(c, x0, z0, x1, z1, y, overhang=1, block=None, rim=None):
    """Flat roof like the motor pool: a full layer at y overhanging the walls by `overhang`, and a rim of slabs at y+1
    on the wall line."""
    block = block or P['trim']
    rim = P['trim_slab'] if rim is None else rim
    c.fill((x0 - overhang, y, z0 - overhang), (x1 + overhang, y, z1 + overhang), block)
    if rim:
        c.walls((x0, y + 1, z0), (x1, y + 1, z1), rim)          # the rim stands on the wall line, as on the motor pool
    return y + 1


def arch_profile(width, rise):
    """Barrel arch over `width` cells rising `rise` above the springing line: list of heights (1..rise) per cell,
    flat on top like the hangars."""
    out = []
    half = (width - 1) / 2.0
    for i in range(width):
        t = abs(i - half) / (half + 0.5)
        h = rise * (1 - t ** 2.2) ** (1 / 2.2)
        out.append(max(1, min(rise, int(round(h + 0.35)))))
    return out


def arch_roof(c, x0, z0, x1, z1, y, rise, along='z', roof=None, rib=None, rib_every=6, light=None, light_every=3):
    """Barrel roof between the side walls. along='z': the vault runs north-south, the arch spans x0..x1.
    The roof skin starts at y (walls end at y-1). Ribs of `rib` at both ends and evenly spaced between them (at most
    rib_every apart); optional lights in the crown midway between ribs (light_every is ignored, kept for old callers).
    Returns the crown y."""
    roof = roof or P['roof']
    rib = P['trim'] if rib is None else rib
    if along == 'z':
        s0, s1, l0, l1 = x0, x1, z0, z1
    else:
        s0, s1, l0, l1 = z0, z1, x0, x1
    prof = arch_profile(s1 - s0 + 1, rise)
    crown = y + rise - 1
    # ribs at both ends and evenly spaced between them, at most rib_every apart; lights midway between two ribs
    length = l1 - l0
    nseg = max(1, -(-length // rib_every))
    ribs = sorted({l0 + (k * length + nseg // 2) // nseg for k in range(nseg + 1)}) if rib else []
    lights = {(a + b) // 2 for a, b in zip(ribs, ribs[1:]) if b - a >= 2} if (light and ribs) else set()
    for li in range(l0, l1 + 1):
        is_rib = li in ribs
        for i, h in enumerate(prof):
            s = s0 + i
            top = y + h - 1
            # close vertical gaps to the neighbouring column so the skin has no holes
            lowest = top
            for j in (i - 1, i + 1):
                if 0 <= j < len(prof) and prof[j] < h:
                    lowest = min(lowest, y + prof[j])
            if i in (0, len(prof) - 1):
                lowest = y                      # the skin stands on the side wall: no gap above the wall top
            for yy in range(lowest, top + 1):
                p = (s, yy, li) if along == 'z' else (li, yy, s)
                c.set(*p, rib if is_rib else roof)
            for yy in range(y, lowest):
                p = (s, yy, li) if along == 'z' else (li, yy, s)
                c.set(*p, AIR, over=False)
        if li in lights and not is_rib:
            mid = (s0 + s1) // 2
            p = (mid, crown, li) if along == 'z' else (li, crown, mid)
            c.set(*p, light)
    return crown


def arch_soffit(width, rise):
    """For each cell across the span: height (0 = the springing course y) of the LOWEST roof block over it, as
    arch_roof builds it. The cell below that is the highest free cell under the vault: a hanging lantern goes there."""
    prof = arch_profile(width, rise)
    out = []
    for i, h in enumerate(prof):
        lowest = h - 1
        for j in (i - 1, i + 1):
            if 0 <= j < len(prof) and prof[j] < h:
                lowest = min(lowest, prof[j])
        if i in (0, len(prof) - 1):
            lowest = 0
        out.append(lowest)
    return out


def arch_lantern(c, x0, x1, spring, rise, x, z, along='z'):
    """Hang a lantern directly under the vault skin of an arch_roof / shed_shell (span x0..x1, first roof course at
    `spring`) over the cell x (along='z'; for along='x' pass the z span and swap x / z). Returns the lantern's y."""
    sof = arch_soffit(x1 - x0 + 1, rise)
    if along == 'z':
        y = spring + sof[x - x0] - 1
        lantern(c, x, y, z)
    else:
        y = spring + sof[z - x0] - 1
        lantern(c, x, y, z)
    return y


def arch_end(c, x0, z0, x1, z1, y, rise, along='z', at=None, block=None):
    """Fill the lunette (end wall under the arch) at one end; `at` = the z (or x) of that end."""
    block = block or P['wall']
    if along == 'z':
        s0, s1 = x0, x1
    else:
        s0, s1 = z0, z1
    prof = arch_profile(s1 - s0 + 1, rise)
    for i, h in enumerate(prof):
        s = s0 + i
        for yy in range(y, y + h - 1):
            p = (s, yy, at) if along == 'z' else (at, yy, s)
            c.set(*p, block)


# ---- furniture and fittings ------------------------------------------------------------------------------
def bed(c, x, y, z, facing, color='green'):
    """Bed with its FOOT at (x, y, z) and its head one block further in `facing`. Returns the head position."""
    dx, dy, dz = DIRS[facing]
    blk = 'minecraft:%s_bed' % color
    c.set(x, y, z, B(blk, facing=facing, part='foot'))
    c.set(x + dx, y, z + dz, B(blk, facing=facing, part='head'))
    return (x + dx, y, z + dz)


def hut(c, x, y, z, name, facing='south'):
    """The building's hut block (the blueprint's anchor). name: 'citizen', 'guardtower', 'townhall' ...
    facing = the side the block's front shows to (use the side people come from)."""
    c.set(x, y, z, B('minecolonies:blockhut' + name, facing=facing))
    c.hut = (x, y, z)


def barrel(c, x, y, z, facing='up'):
    c.set(x, y, z, B(P['locker'], facing=facing))


def chest(c, x, y, z, facing):
    c.set(x, y, z, B(P['chest'], facing=facing, type='single'))


def lantern(c, x, y, z, hanging=True):
    c.set(x, y, z, B(P['lantern'], hanging=hanging))


def ladder(c, x, y0, y1, z, facing):
    """Ladder column; `facing` = the side the climber is on (the ladder hangs on the block opposite)."""
    for y in rng(y0, y1):
        c.set(x, y, z, B(P['ladder'], facing=facing))


def button(c, x, y, z, facing, face='wall'):
    c.set(x, y, z, B(P['button'], facing=facing, face=face))


def stairs(c, x, y, z, block, facing, half='bottom'):
    """`facing` = the direction you walk when going UP the stairs."""
    c.set(x, y, z, B(block, facing=facing, half=half))


def slab(c, x, y, z, block, type_='bottom'):
    c.set(x, y, z, B(block, type=type_))


def trapdoor(c, x, y, z, facing, half='top', open_=False, block=None):
    c.set(x, y, z, B(block or P['trapdoor'], facing=facing, half=half, open=open_))


def table(c, x, y, z):
    """A small table: fence post with a pressure-plate-thin top is fiddly for builders; use a top slab."""
    c.set(x, y, z, B(P['plank_slab'], type='top'))


def stool(c, x, y, z, facing):
    """Seat = a stair; `facing` = the direction the sitter looks."""
    c.set(x, y, z, B(P['plank_stairs'], facing=OPP[facing], half='bottom'))


def seat(c, x, y, z, facing, tag='sit', block=None):
    """A seat citizens really use: a bottom stair (the sitter looks towards `facing`) with a tag on it.
    tag: 'sit' (any time), 'sit_in' (indoors, used when it rains), 'sit_out' (outdoors, not used in rain).
    Needs air above and a free cell beside it. One person per seat."""
    c.set(x, y, z, B(block or P['plank_stairs'], facing=OPP[facing], half='bottom'))
    c.tag(x, y, z, tag)


def name_sign(c, x, y, z, facing, wood='spruce'):
    """Wall sign that shows the building's name and level by itself (MineColonies fills in any sign that carries the
    tag 'building_sign'). (x, y, z) = the sign's own cell in front of the wall, `facing` = the side it is read from.
    Put one beside the front door of every building, at y + 1 above the door sill (eye height)."""
    c.set(x, y, z, B(wood + '_wall_sign', facing=facing))
    c.tag(x, y, z, 'building_sign')


def floodlight(c, x, g, z, h=8, light=None):
    """Mast of deepslate walls from g+1 with a light on top (like the apron floodlights)."""
    c.set(x, g, z, P['trim'])
    c.fill((x, g + 1, z), (x, g + h, z), P['trim_wall'])
    c.set(x, g + h + 1, z, light or P['light'])


def flagpole(c, x, g, z, h=9, flag='us'):
    """Flagpole (deepslate wall mast on a deepslate foot) with a small wool flag flying east."""
    c.set(x, g, z, P['trim'])
    c.fill((x, g + 1, z), (x, g + h, z), P['trim_wall'])
    c.set(x, g + h + 1, z, B('minecraft:lightning_rod', facing='up'))
    if flag == 'us':
        # 5 wide x 3 high: blue canton (2x2) at the hoist, red/white stripes
        top = g + h
        rows = [['b', 'b', 'r', 'r', 'r'], ['b', 'b', 'w', 'w', 'w'], ['r', 'r', 'r', 'r', 'r']]
        colour = {'b': P['wool_b'], 'r': P['wool_r'], 'w': P['wool_w']}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                c.set(x + 1 + i, top - j, z, colour[ch])


def fence_run(c, x0, z0, x1, z1, g, height=3, post_every=4, base=True):
    """Perimeter fence on a straight line: stone-brick base at g+1 (if base), iron bars above, deepslate posts."""
    assert x0 == x1 or z0 == z1
    cells = [(x, z) for x in rng(x0, x1) for z in rng(z0, z1)]
    n = len(cells)
    for i, (x, z) in enumerate(cells):
        post = i % post_every == 0 or i == n - 1
        y = g + 1
        if post:
            c.fill((x, y, z), (x, y + height, z), P['trim'])
            continue
        if base:
            c.set(x, y, z, P['heavy'])
            c.fill((x, y + 1, z), (x, y + height - 1, z), P['bars'])
        else:
            c.fill((x, y, z), (x, y + height - 1, z), P['bars'])


def sandbags(c, cells, g, height=1):
    """Low sandbag wall (sandstone-coloured smooth sandstone would not match; the airbase uses none):
    use stone-brick walls? Kept simple: light-gray concrete 'jersey barrier' blocks."""
    for (x, z) in cells:
        c.fill((x, g + 1, z), (x, g + height, z), P['pad'])


def crate(c, x, y, z):
    barrel(c, x, y, z, 'up')


def us_flag_wall(c, x, y, z, along='x'):
    """7 x 4 flag painted on a wall (cells replace wall blocks); (x, y, z) = lower-left corner seen from outside."""
    rows = ['bbbrrrr', 'bbbwwww', 'rrrrrrr', 'wwwwwww']
    colour = {'b': P['wool_b'], 'r': P['wool_r'], 'w': P['wool_w']}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            p = (x + i, y + 3 - j, z) if along == 'x' else (x, y + 3 - j, z + i)
            c.set(*p, colour[ch])


# ---- whole shells in the three airbase building types ----------------------------------------------------------
def hut_shell(c, x0, z0, x1, z1, g=0, wall_h=4, ridge='z', apron=1, front=2):
    """Gable hut (the airbase barracks): apron, plank floor, cyan base course + green walls, stepped green roof
    with 1 overhang. The FRONT is the south side (z1); `front` = apron depth there. Interior: x0+1..x1-1,
    z0+1..z1-1, y g+1..g+wall_h (+ the roof space). Returns {'eave': y of the first roof course, 'ridge': top y}."""
    span = (x1 - x0 + 1) if ridge == 'z' else (z1 - z0 + 1)
    eave = g + wall_h + 1
    top = eave + len(gable_courses(span + 2)) - 1
    ground(c, x0 - apron, z0 - apron, x1 + apron, z1 + max(apron, front), g, P['apron'], clear=top - g + 1)
    room(c, x0, z0, x1, z1, g, wall_h)
    gable_roof(c, x0, z0, x1, z1, eave, ridge=ridge)
    return {'eave': eave, 'ridge': top}


def block_shell(c, x0, z0, x1, z1, g=0, storey_h=4, storeys=1, apron=1, front=2, floor=None, wall=None):
    """Flat-roofed block (the airbase HQ / motor pool): cyan base course, green walls, plank floors, a
    polished-deepslate roof slab overhanging by 1 with a deepslate-slab rim. storey_h = clear room height.
    Storey s (0-based) has its floor at g + s*(storey_h+1). Returns {'roof': y of the roof slab, 'floors': [...]}."""
    roof_y = g + storeys * (storey_h + 1)
    ground(c, x0 - apron, z0 - apron, x1 + apron, z1 + max(apron, front), g, P['apron'], clear=roof_y - g + 2)
    floors = []
    for s in range(storeys):
        y = g + s * (storey_h + 1)
        floors.append(y)
        c.fill((x0, y, z0), (x1, y, z1), floor or P['floor'])
        c.fill((x0 + 1, y + 1, z0 + 1), (x1 - 1, y + storey_h, z1 - 1), AIR)
        walls(c, x0, z0, x1, z1, y + 1, storey_h, base_h=1 if s == 0 else 0, wall=wall)
        if s:
            c.walls((x0, y, z0), (x1, y, z1), P['trim'])          # floor band between storeys
    foundation(c, x0, z0, x1, z1, g)
    flat_roof(c, x0, z0, x1, z1, roof_y)
    return {'roof': roof_y, 'floors': floors}


def shed_shell(c, x0, z0, x1, z1, g=0, wall_h=4, rise=None, base_h=1, floor=None, door_w=5, door_h=None,
               rib_every=6, light=None, apron=1, front=3, centre_line=True):
    """Arched shed (the airbase hangar, any size): the vault runs north-south, side walls on x0/x1, closed back wall
    (north, z0), front wall (south, z1) with a centred door opening door_w wide framed in hazard stripes.
    Floor polished andesite with a yellow centre line. rise = height of the arch above the side walls.
    Returns {'spring': first arch y, 'crown': top y, 'door': (xa, xb, top y of the opening)}."""
    width = x1 - x0 + 1
    if rise is None:
        rise = max(3, width // 6 + 2)
    spring = g + wall_h + 1
    crown = spring + rise - 1
    ground(c, x0 - apron, z0 - apron, x1 + apron, z1 + max(apron, front), g, P['apron'], clear=crown - g + 1)
    c.fill((x0, g, z0), (x1, g, z1), floor or P['floor_work'])
    foundation(c, x0, z0, x1, z1, g)
    prof = arch_profile(width, rise)
    # clear the inside up to the roof skin
    for i, h in enumerate(prof):
        c.fill((x0 + i, g + 1, z0), (x0 + i, spring + h - 2, z1), AIR)
    # side walls
    for x in (x0, x1):
        c.fill((x, g + 1, z0), (x, g + base_h, z1), P['base'])
        c.fill((x, g + base_h + 1, z0), (x, g + wall_h, z1), P['wall'])
    arch_roof(c, x0, z0, x1, z1, spring, rise, along='z', rib_every=rib_every, light=light)
    # end walls up into the arch
    for z in (z0, z1):
        c.fill((x0, g + 1, z), (x1, g + base_h, z), P['base'])
        c.fill((x0, g + base_h + 1, z), (x1, g + wall_h, z), P['wall'])
        arch_end(c, x0, z0, x1, z1, spring, rise, along='z', at=z)
        for x in (x0, x1):
            c.fill((x, g + 1, z), (x, g + wall_h, z), P['trim'])    # deepslate corner posts
    # front door opening with hazard frame
    if door_h is None:
        door_h = min(wall_h, max(3, wall_h - 1))
    mid = (x0 + x1) // 2
    xa, xb = mid - door_w // 2, mid - door_w // 2 + door_w - 1
    c.fill((xa, g + 1, z1), (xb, g + door_h, z1), AIR)
    frame = [(xa - 1, g + 1 + i, z1) for i in range(door_h)] + [(x, g + door_h + 1, z1) for x in range(xa - 1, xb + 2)] \
        + [(xb + 1, g + door_h - i, z1) for i in range(door_h)]
    hazard_frame(c, frame)
    if centre_line:
        c.fill((mid, g, z0 + 1), (mid, g, z1 + front), P['line'])
    return {'spring': spring, 'crown': crown, 'door': (xa, xb, g + door_h)}


def yard(c, x0, z0, x1, z1, g=0, height=3, post_every=4, gate=None, gate_w=3, floor=None):
    """Fenced compound (the airbase perimeter): stone-brick base, iron bars, deepslate posts on the rectangle's edge.
    gate: 'south' | 'north' | 'east' | 'west' puts a gate_w-wide opening in the middle of that side.
    floor: block for the ground inside (None = leave the terrain). Returns the opening cells [(x, z), ...]."""
    if floor:
        c.fill((x0, g, z0), (x1, g, z1), floor)
    for a, b in (((x0, z0), (x1, z0)), ((x0, z1), (x1, z1)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1))):
        c.fill((a[0], g, a[1]), (b[0], g, b[1]), P['heavy'])
        foundation(c, a[0], a[1], b[0], b[1], g)
        fence_run(c, a[0], a[1], b[0], b[1], g, height=height, post_every=post_every)
    opening = []
    if gate:
        if gate in ('south', 'north'):
            z = z1 if gate == 'south' else z0
            mid = (x0 + x1) // 2
            cells = [(x, z) for x in range(mid - gate_w // 2, mid - gate_w // 2 + gate_w)]
            posts = [(cells[0][0] - 1, z), (cells[-1][0] + 1, z)]
        else:
            x = x1 if gate == 'east' else x0
            mid = (z0 + z1) // 2
            cells = [(x, z) for z in range(mid - gate_w // 2, mid - gate_w // 2 + gate_w)]
            posts = [(x, cells[0][1] - 1), (x, cells[-1][1] + 1)]
        for (x, z) in cells:
            c.fill((x, g + 1, z), (x, g + height + 1, z), AIR)
            c.set(x, g, z, P['road'])
            opening.append((x, z))
        for (x, z) in posts:
            c.fill((x, g + 1, z), (x, g + height + 1, z), P['trim'])
    return opening


def bays_shell(c, x0, z0, x1, z1, g=0, bays=1, height=6, apron=1, front=3, floor=None):
    """Motor-pool type (the airbase motor pool: two bays, height 8): a flat-roofed block whose whole south front (z1)
    is open vehicle bays. Side and back walls cyan base + green terracotta up to g+height, full-height green partitions
    between the bays, an iron-block lintel across each bay at g+height (so a bay opening is height-1 high), black/yellow
    hazard threshold on the front line, polished-deepslate roof slab at g+height+1 with a slab rim.
    The clear width x1-x0-1 must be bays*w + (bays-1). Returns {'roof': y, 'bays': [(xa, xb), ...], 'lintel': y}."""
    inner = x1 - x0 - 1
    w = (inner - (bays - 1)) // bays
    if w * bays + (bays - 1) != inner:
        raise ValueError('bays_shell: clear width %d does not divide into %d bays with 1-thick partitions' % (inner, bays))
    roof_y = g + height + 1
    ground(c, x0 - apron, z0 - apron, x1 + apron, z1 + max(apron, front), g, P['apron'], clear=roof_y - g + 2)
    c.fill((x0, g, z0), (x1, g, z1), floor or P['apron'])
    c.fill((x0 + 1, g + 1, z0 + 1), (x1 - 1, g + height, z1), AIR)
    for x in (x0, x1):
        c.fill((x, g + 1, z0), (x, g + 1, z1), P['base'])
        c.fill((x, g + 2, z0), (x, g + height, z1), P['wall'])
    c.fill((x0, g + 1, z0), (x1, g + 1, z0), P['base'])
    c.fill((x0, g + 2, z0), (x1, g + height, z0), P['wall'])
    spans, x = [], x0 + 1
    for i in range(bays):
        spans.append((x, x + w - 1))
        x += w
        if i < bays - 1:
            c.fill((x, g + 1, z0), (x, g + height, z1), P['wall'])
            x += 1
    for (xa, xb) in spans:
        c.fill((xa, g + height, z1), (xb, g + height, z1), P['metal'])
        for xx in range(xa, xb + 1):
            c.set(xx, g, z1, P['haz_b'] if (xx - x0 - 1) % 2 == 0 else P['haz_a'])
    foundation(c, x0, z0, x1, z1, g)
    flat_roof(c, x0, z0, x1, z1, roof_y)
    return {'roof': roof_y, 'bays': spans, 'lintel': g + height}


def bunker_shell(c, x0, z0, x1, z1, g=0, wall_h=3, front=2, cap=2, door_x=None):
    """Ammunition-bunker type (the airbase bunkers: 7 x 11 outside, wall_h 3): a stone-brick room (floor at g, walls
    g+1..g+wall_h, brick roof at g+wall_h+1 over the inside) buried under a stepped grass mound on the west, east and
    north sides; the south front (z1) is a stepped polished-deepslate retaining wall with a wooden door in the middle.
    The mound reaches wall_h cells out from the walls at its foot, so the footprint is (x0-wall_h .. x1+wall_h,
    z0-wall_h .. z1+front). cap = grass layers above the roof (each one cell narrower). Inside: x0+1..x1-1,
    z0+1..z1-1, y g+1..g+wall_h. Lighting is up to the caller (no windows). Returns {'top': highest y, 'door': (x, z)}."""
    m = wall_h
    # ground: keep the terrain under the mound, fill holes; pave a strip in front
    c.fill((x0 - m, g, z0 - m), (x1 + m, g, z1), SOLID, over=False)
    ground(c, x0 - m, z1 + 1, x1 + m, z1 + front, g, P['apron'], clear=wall_h + cap + 2)
    foundation(c, x0 - m, z0 - m, x1 + m, z1, g)
    # the room
    c.fill((x0, g, z0), (x1, g, z1), P['heavy'])
    c.fill((x0 + 1, g + 1, z0 + 1), (x1 - 1, g + wall_h, z1 - 1), AIR)
    c.walls((x0, g + 1, z0), (x1, g + wall_h, z1), P['heavy'])
    top = g + wall_h + 1
    c.fill((x0 + 1, top, z0 + 1), (x1 - 1, top, z1 - 1), P['heavy'])
    # the mound: slope on three sides, grass on the wall heads, cap layers over the roof
    for k in range(1, wall_h + 1):
        d = wall_h + 1 - k
        y = g + k
        c.fill((x0 - d, y, z0 - d), (x0 - 1, y, z1 - 1), P['grass'], over=False)
        c.fill((x1 + 1, y, z0 - d), (x1 + d, y, z1 - 1), P['grass'], over=False)
        c.fill((x0 - d, y, z0 - d), (x1 + d, y, z0 - 1), P['grass'], over=False)
    for x in (x0, x1):
        c.fill((x, top, z0), (x, top, z1 - 1), P['grass'])
    c.fill((x0, top, z0), (x1, top, z0), P['grass'])
    for j in range(1, cap + 1):
        if x0 + j > x1 - j or z0 + j > z1 - 1:
            break
        c.fill((x0 + j, top + j, z0 + j), (x1 - j, top + j, z1 - 1), P['grass'])
        hi = top + j
    else:
        hi = top + cap
    c.fill((x0 - m, g + 1, z0 - m), (x1 + m, hi + 1, z1), AIR, over=False)      # open sky over the slopes
    # the front: stepped deepslate retaining wall
    for k in range(1, wall_h + 1):
        d = wall_h + 1 - k
        c.fill((x0 - d, g + k, z1), (x1 + d, g + k, z1), P['trim'])
    c.fill((x0, top, z1), (x1, top, z1), P['trim'])
    for j in range(1, cap + 1):
        if x0 + j > x1 - j:
            break
        c.fill((x0 + j, top + j, z1), (x1 - j, top + j, z1), P['trim'])
    dx = (x0 + x1) // 2 if door_x is None else door_x
    c.fill((dx, g + 1, z1), (dx, g + 2, z1), AIR)
    door(c, dx, g + 1, z1, 'north')
    return {'top': hi, 'door': (dx, z1)}


def tech_shell(c, x0, z0, x1, z1, g=0, wall_h=5, apron=1, front=2, floor=None, band=True):
    """Technical type (fuel tanks, control-tower shaft): white concrete walls with one red band course directly under
    the top course, polished-andesite floor, flat polished-deepslate roof slab with a slab rim.
    Inside: x0+1..x1-1, z0+1..z1-1, y g+1..g+wall_h. Returns {'roof': y, 'band': y of the red course}."""
    roof_y = g + wall_h + 1
    ground(c, x0 - apron, z0 - apron, x1 + apron, z1 + max(apron, front), g, P['apron'], clear=roof_y - g + 2)
    c.fill((x0, g, z0), (x1, g, z1), floor or P['floor_work'])
    c.fill((x0 + 1, g + 1, z0 + 1), (x1 - 1, g + wall_h, z1 - 1), AIR)
    c.walls((x0, g + 1, z0), (x1, g + wall_h, z1), P['tech'])
    by = g + wall_h - 1
    if band:
        c.walls((x0, by, z0), (x1, by, z1), P['band'])
    foundation(c, x0, z0, x1, z1, g)
    flat_roof(c, x0, z0, x1, z1, roof_y)
    return {'roof': roof_y, 'band': by}


def disk(d):
    """Cells (dx, dz) of a round footprint of odd diameter d, centred on (0, 0): 5 -> rows 3,5,5,5,3; 7 -> 3,5,7,7,7,5,3."""
    if d % 2 != 1:
        raise ValueError('disk: diameter must be odd')
    r = (d - 1) // 2
    lim = (r + 0.5) ** 2
    return [(dx, dz) for dx in range(-r, r + 1) for dz in range(-r, r + 1) if dx * dx + dz * dz <= lim]


def tank(c, cx, g, cz, d=7, h=7, ladder_side='west', vent=True, band=True, hollow=True):
    """Round white storage tank or silo like the fuel farm's (d 7, h 7): stands on the ground layer g (courses g+1 ..
    g+h), closed bottom and top, a red band one course under the top, a ladder up one side to the top, a smooth-stone
    slab vent in the middle of the top. hollow=False fills it solid (cheaper to reason about, dearer to build).
    Returns the list of top cells [(x, y, z)]."""
    cells = set(disk(d))
    ring = {p for p in cells if any((p[0] + a, p[1] + b) not in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    for k in range(1, h + 1):
        y = g + k
        use = cells if (k in (1, h) or not hollow) else ring
        for (dx, dz) in cells:
            if (dx, dz) in use:
                c.set(cx + dx, y, cz + dz, P['band'] if (band and k == h - 1 and (dx, dz) in ring) else P['tech'])
            else:
                c.set(cx + dx, y, cz + dz, AIR)
    r = (d - 1) // 2
    if ladder_side:
        ox, _, oz = DIRS[ladder_side]
        ladder(c, cx + ox * (r + 1), g + 1, g + h, cz + oz * (r + 1), ladder_side)
    if vent:
        slab(c, cx, g + h + 1, cz, P['apron_slab'])
    return [(cx + dx, g + h, cz + dz) for (dx, dz) in sorted(cells)]


# ---- MineColonies storage ------------------------------------------------------------------------------------------
RACK = 'minecolonies:blockminecoloniesrack'


def rack(c, x, y, z, facing='south'):
    """One MineColonies rack (27 slots). Two single racks must never touch sideways: the game merges touching singles
    into a double rack and the blueprint would no longer describe what stands there. Use rack_pair for two in a row.
    (Above/below each other is fine.)"""
    c.set(x, y, z, B(RACK, variant='blockrackemptysingle', facing=facing))


def rack_pair(c, x, y, z, toward):
    """A double rack (54 slots) on two cells: the main half at (x, y, z), the second half one cell further in `toward`
    (north/south/east/west). States exactly as the game writes them (BlockMinecoloniesRack.updateShape)."""
    dx, _, dz = DIRS[toward]
    c.set(x, y, z, B(RACK, variant='blockrackempty', facing=toward))
    c.set(x + dx, y, z + dz, B(RACK, variant='blockrackair', facing=OPP[toward]))


def rack_row(c, x, y, z, along, n, height=1):
    """n rack cells in a row starting at (x, y, z) going `along` (a direction), `height` cells high: double racks, plus
    one single at the end when n is odd (kept apart from nothing: a single may touch a double). Returns the cells."""
    dx, _, dz = DIRS[along]
    cells = []
    for h in range(height):
        i = 0
        while i < n:
            px, pz = x + dx * i, z + dz * i
            if i + 1 < n:
                rack_pair(c, px, y + h, pz, along)
                cells += [(px, y + h, pz), (px + dx, y + h, pz + dz)]
                i += 2
            else:
                rack(c, px, y + h, pz, OPP[along])
                cells.append((px, y + h, pz))
                i += 1
    return cells


# ---- `python3 kit.py`: the whole kit on one page ---------------------------------------------------------------------
def _reference():
    import inspect
    here = globals()
    rows = [(f.__code__.co_firstlineno, n, f) for n, f in here.items()
            if inspect.isfunction(f) and f.__module__ == __name__ and not n.startswith('_')]
    for _, n, f in sorted(rows, key=lambda r: r[0]):
        doc = ' '.join((inspect.getdoc(f) or '').split())
        print('%s%s\n      %s' % (n, inspect.signature(f), doc[:420] + ('...' if len(doc) > 420 else '')))
    print('\nP (palette):')
    for k, v in P.items():
        print('  %-12s %s' % (k, v))


if __name__ == '__main__':
    _reference()
