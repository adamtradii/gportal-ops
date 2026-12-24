"""Preview picture: the whole base inside its fence, plus one strip of level growth."""
import tempfile, numpy as np
from paths import HOME
import town
from render import shot
from PIL import Image, ImageDraw, ImageFont
TMP = tempfile.gettempdir()+'/usmb_preview.png'
def base(out, l=5, size=(2000, 1240)):
    OX, OZ = 12, 20; W, D = 256, 232; raw = town.place
    town.W, town.D = W, D; town.grid = np.zeros((town.H, D, W), dtype=np.int32); town.grid[:town.GY+1] = town.idx('grass_block')
    town.place = lambda p, x, z, r=0, oy=0: raw(p, x+OX, z+OZ, r, oy)
    town.build(l); w = 'walls/chain_link/'
    for i in range(1, 30):
        x = 4+8*i; n = 'fence_light' if i % 4 == 2 else 'fence_straight'
        if not 156 <= x < 180: raw(w+n, x, 12, 0)
        n, s, _ = town.load(town.O+w+n+'.blueprint'); d = s[2]; raw(w+('fence_light' if i % 4 == 2 else 'fence_straight'), x, 228-d, 2)
    for i in range(1, 26):
        z = 12+8*i; nm = 'fence_light' if i % 4 == 2 else 'fence_straight'; d = town.load(town.O+w+nm+'.blueprint')[1][2]
        raw(w+nm, 4, z, 3); raw(w+nm, 252-d, z, 1)
    for x, z, r in ((4, 12, 0), (244, 12, 1), (244, 220, 2), (4, 220, 3)): raw(w+'fence_corner', x, z, r)
    raw('military/gatehouse3', 156, 5, 0); raw('infrastructure/roads/straight2', 164, 0, 0)
    for x, z in ((8, 216), (240, 216)): raw('military/guardtower'+str(l), x, z, 0 if z < 100 else 2)
    town.render(out, 150, 36, size[0]/345, W/2, 16, D/2, *size); town.place = raw
def barracks(l, cell):
    """barracks with the towers of that level standing on their plots"""
    raw = (town.W, town.D, town.GY); town.W, town.D, town.GY = 36, 36, 3; town.grid = np.zeros((town.H, 36, 36), dtype=np.int32); town.grid[:4] = town.idx('grass_block')
    town.place(f'military/barracks{l}', 2, 2, 0)
    for i, (x, z, r) in enumerate(((0, 0, 0), (24, 0, 1), (24, 24, 2), (0, 24, 3))[:min(l, 4)]): town.place(f'military/barrackstower{l}', x+2, z+2, r)
    town.render(TMP, 205, 32, 6.6, 18, 9, 18, *cell); town.W, town.D, town.GY = raw; return Image.open(TMP).convert('RGB')
def strip(rows, cell=(400, 270)):
    n = max(len(r[1]) for r in rows); im = Image.new('RGB', (n*cell[0], len(rows)*(cell[1]+26)), (236, 240, 244)); d = ImageDraw.Draw(im); f = ImageFont.load_default(size=17)
    for j, (name, fs) in enumerate(rows):
        for i, p in enumerate(fs):
            y = j*(cell[1]+26); im.paste(barracks(i+1, cell) if 'barracks' in p else shot(town.O+p+'.blueprint', size=cell, yaw=205), (i*cell[0], y+26)); d.text((i*cell[0]+8, y+3), f'{name} level {i+1}', font=f, fill=(40, 48, 28))
    return im
if __name__ == '__main__':
    base(TMP)
    a = Image.open(TMP).copy(); s = strip([('Builder', [f'fundamentals/builder{i}' for i in range(1, 6)]), ('Town Hall', [f'fundamentals/townhall{i}' for i in range(1, 6)]), ('Barracks', [f'military/barracks{i}' for i in range(1, 6)])])
    o = Image.new('RGB', (2000, a.height+s.height)); o.paste(a, (0, 0)); o.paste(s, (0, a.height)); o.save(HOME+'/preview.png')
