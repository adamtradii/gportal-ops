"""Oil field: stations that pump crude oil, make diesel and gasoline and run on their own diesel. Every machine really works; the parts and the reasons are in machines.py.
After a paste somebody has to right-click the big bearing of the pumpjack once with an empty hand (nothing else starts it), the rest runs from the first second."""
from h_deco import *
from machines import *
REG = []
def deco(path, w, d, h, f=0):
    def wrap(fn): REG.append((path, w, d, h, None, f, lambda b: (setattr(b, 'keep', True), fn(b)))); return fn
    return wrap
O = 'decorations/oil/'
DARK, STEEL, LIGHT = 'polished_deepslate', C+'industrial_iron_block', 'light_gray_concrete'
FULL_, NEAR, REST = .95, .90, .85                                            # a flare starts when its tank is 95 % full and ends at 90 %; the diesel flare rests while gasoline is over 85 %

def round_tank(b, cx, cz, h, band):
    """product tank: the real 3 x 3 tank (x, z +-1, from the floor, h high) in a round white shell with a window on every free side"""
    core(b, cx-1, 1, cz-1, 3, h)
    for x in range(cx-2, cx+3):
        for z in range(cz-2, cz+3):
            edge = max(abs(x-cx), abs(z-cz)) == 2; corner = abs(x-cx) == 2 and abs(z-cz) == 2
            if corner: continue
            b.put(x, 0, z, 'smooth_stone')
            if edge:
                for y in range(1, h+1): b.put(x, y, z, band if y == h-1 else 'white_concrete')
            b.put(x, h+1, z, 'white_concrete')
def windows(b, cells, y0, y1):
    for x, z in cells: b.box(x, x, y0, y1, z, z, 'glass')

@deco(O+'oil_station', 24, 24, 18)
def station(b):
    # ---- ground
    b.pad(0, 23, 0, 7, 'gray_concrete'); b.pad(0, 23, 8, 23, 'smooth_stone')
    for x in range(24): b.put(x, 0, 7, LIGHT)
    for k in (2, 3, 4, 5, 10, 11, 12, 13, 18, 19, 20, 21): b.put(k, 0, 3, 'yellow_concrete')
    b.box(0, 23, 1, 17, 0, 23, AIR)
    # ---- fence round the plant
    ring = [(x, 8) for x in range(24)]+[(23, z) for z in range(9, 24)]+[(x, 23) for x in range(22, -1, -1)]+[(0, z) for z in range(22, 8, -1)]
    free = {(x, 8) for x in range(5, 7)}|{(x, 8) for x in range(13, 21)}|{(15, 23), (16, 23)}
    posts = {(0, 8), (4, 8), (7, 8), (12, 8), (21, 8), (23, 8), (23, 13), (23, 18), (23, 23), (17, 23), (14, 23), (9, 23), (4, 23), (0, 23), (0, 18), (0, 13)}
    chain(b, [c for c in ring if c not in free], posts)
    for x in (5, 6): gate(b, x, 8); b.put(x, 4, 8, DARK)
    for x in (15, 16): gate(b, x, 23); b.put(x, 4, 23, DARK)
    # ---- pumpjack: beam along x in the plane z 12, tail x 1, pivot x 5, head and well x 11
    b.pad(1, 11, 10, 14, LIGHT)
    y = pumpjack(b, 1, 5, 11, 12, 3, 'yellow_concrete', None)
    well(b, 11, 2, 12)
    b.box(1, 2, 1, 2, 11, 13, 'stone_bricks'); b.put(1, 3, 12, STEEL)
    for z, s in ((10, 1), (14, -1)):
        for x, dx in ((3, 1), (7, -1)):
            b.box(x, x, 1, 2, z, z, DARK); b.put(x, 3, z, DARK); b.put(x+dx, 3, z, DARK); b.box(x+dx, x+dx, 4, 4, z, z, DARK); b.put(x+dx, 5, z, DARK); b.put(5, 5, z, DARK)
    b.put(5, 5, 13, DARK); b.put(5, 5, 11, DARK); b.put(5, 6, 11, STEEL)
    # ---- line shaft, y 3, z 13
    for z in (11, 12, 13): cog(b, 2, 3, z, 'x')
    shaft(b, 3, 8, 3, 3, 13, 13, 'x'); gearbox(b, 9, 3, 13, 'y'); shaft(b, 10, 11, 3, 3, 13, 13, 'x'); cog(b, 12, 3, 13, 'x'); shaft(b, 13, 15, 3, 3, 13, 13, 'x'); cog(b, 16, 3, 13, 'x'); cog(b, 17, 3, 13, 'x')
    # ---- engine with its own diesel tank above it
    for k in (1, 2, 3): cog(b, 9, k, 14, 'z')
    engine(b, 9, 1, 15, 'north'); gearbox(b, 9, 1, 16, 'x'); cog(b, 9, 2, 16, 'y'); pump(b, 9, 2, 15, 'down')
    core(b, 9, 3, 15, 2, 2, T+'steel_fluid_tank', DIESEL)
    b.put(10, 1, 15, STEEL); b.put(10, 2, 15, 'lever[face=floor,facing=east]'); b.box(10, 10, 1, 2, 16, 16, DARK)
    # ---- tower x 13..15, z 10..12
    tower(b, 13, 1, 10)
    b.box(13, 15, 5, 5, 10, 12, STEEL)
    pump(b, 12, 2, 12, 'east'); cog(b, 12, 3, 12, 'x')                          # crude oil: well -> tower
    pump(b, 12, 3, 11, 'west'); pipe(b, 'diesel', (12, 3, 11), (11, 3, 11), (11, 4, 11), (10, 4, 11), (10, 4, 15))       # diesel for the engine's own tank, straight from the tower: no customer can empty it
    pump(b, 16, 3, 12, 'east'); pump(b, 16, 4, 12, 'east')                      # diesel and gasoline out of the tower
    # ---- tanks: diesel x 18..22 z 9..13, gasoline x 18..22 z 15..19
    H = 6; cap = 9*H*8000
    round_tank(b, 20, 11, H, 'yellow_concrete'); round_tank(b, 20, 17, H, 'red_concrete')
    pipe(b, 'diesel', (16, 3, 12), (19, 3, 12), wall={(18, 3, 12)})
    pipe(b, 'gasoline', (16, 4, 12), (17, 4, 12), (17, 4, 16), (19, 4, 16), wall={(18, 4, 16)})
    # ---- between the tanks (z 14): the two pumps for the outlets, the two flares
    cog(b, 17, 3, 14, 'x'); cog(b, 18, 3, 14, 'x'); cog(b, 18, 4, 14, 'x'); cog(b, 18, 5, 14, 'x')
    pump(b, 18, 2, 14, 'west'); pipe(b, 'gasoline', (19, 2, 16), (19, 2, 14), (18, 2, 14), wall={(19, 2, 15)})
    pump(b, 18, 1, 14, 'west'); pipe(b, 'diesel', (19, 1, 12), (19, 1, 14), (18, 1, 14), wall={(19, 1, 13)})
    clutch(b, 19, 3, 14, 'x', True); gearbox(b, 20, 3, 14, 'z'); cog(b, 20, 2, 14, 'y'); pump(b, 21, 2, 14, 'up')
    switch(b, 19, 3, 13, 'north', cap*FULL_, cap*NEAR, True); switch(b, 19, 3, 15, 'south', cap*REST, cap*(REST-.1), False)
    pipe(b, 'diesel', (21, 1, 12), (21, 1, 14), (21, 2, 14), wall={(21, 1, 13)}); pipe(b, 'diesel', (21, 2, 14), (21, 3, 14), (22, 3, 14), (22, 15, 14)); flare(b, 22, 15, 14)
    clutch(b, 19, 5, 14, 'x', True); gearbox(b, 20, 5, 14, 'z'); cog(b, 20, 6, 14, 'y'); pump(b, 21, 6, 14, 'up')
    switch(b, 19, 5, 15, 'south', cap*FULL_, cap*NEAR, True)
    pipe(b, 'gasoline', (21, 5, 16), (21, 5, 14), (21, 6, 14), wall={(21, 5, 15)}); pipe(b, 'gasoline', (21, 6, 14), (21, 15, 14)); flare(b, 21, 15, 14)
    # ---- outlets and filling stands in the fence line
    pipe(b, 'diesel', (18, 1, 14), (17, 1, 14), (17, 1, 9), (18, 1, 9), (18, 3, 9), (18, 3, 8), (19, 3, 8)); pipe(b, 'diesel', (18, 1, 9), (18, 1, 8))
    pipe(b, 'gasoline', (18, 2, 14), (17, 2, 14), (17, 2, 9), (17, 3, 9), (15, 3, 9), (15, 3, 8), (14, 3, 8)); pipe(b, 'gasoline', (15, 3, 9), (15, 2, 9), (15, 2, 8))
    for x, s in ((18, 19), (15, 14)):
        core(b, x, 1, 8, 1, 2, T+'steel_fluid_tank'); b.put(s, 3, 8, C+'spout'); b.put(s, 1, 8, C+'depot')
    plaque(b, 1, 9)
