"""Preview sheet: python src/render.py out.png fundamentals/townhall5 military/barracks3 ..."""
import sys
from paths import OUT
import iso
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from bp import load
C = {'gray_concrete':(62,66,70),'light_gray_concrete':(130,130,122),'smooth_stone':(165,165,165),'white_concrete':(228,232,233),'yellow_concrete':(241,175,21),'red_concrete':(150,34,32),'black_concrete':(12,14,18),
'green_concrete':(74,92,38),'green_terracotta':(78,84,44),'grass_block':(98,140,66),'glowstone':(255,225,150),'stone_bricks':(122,122,122),'polished_deepslate':(58,58,62),'polished_andesite':(140,144,142),'cyan_terracotta':(87,92,92),
'spruce_planks':(116,86,50),'dark_oak_planks':(68,44,22),'spruce_log':(60,40,20),'spruce_slab':(116,86,50),'dark_oak_slab':(68,44,22),'polished_deepslate_slab':(58,58,62),'polished_deepslate_wall':(58,58,62),'polished_deepslate_stairs':(58,58,62),
'red_wool':(160,38,34),'white_wool':(235,235,235),'blue_wool':(52,58,158),'green_wool':(84,110,28),'green_bed':(84,110,28),'white_bed':(230,230,230),'barrel':(130,96,54),'chest':(160,110,40),'lantern':(255,190,90),'bookshelf':(150,110,60),
'gravel':(131,127,126),'blocksolidsubstitution':(104,140,72),'blocksubstitution':(200,120,220),'dirt':(134,96,67),'coarse_dirt':(119,85,59),'spruce_stairs':(116,86,50),'dark_oak_stairs':(68,44,22),'crafting_table':(150,100,60),
'furnace':(100,100,100),'blast_furnace':(80,80,84),'smoker':(90,80,70),'hay_block':(200,170,40),'sand':(219,207,163),'water':(60,100,200),'spruce_door':(106,80,48),'dark_oak_door':(76,52,30),'spruce_fence':(116,86,50),'spruce_fence_gate':(130,96,56),
'light_blue_concrete':(36,137,199),'orange_concrete':(224,97,1),'blue_concrete':(45,47,143),'spruce_leaves':(97,130,90),'obsidian':(20,14,32),'smooth_stone_slab':(165,165,165),'stone_brick_wall':(122,122,122),'stone_brick_slab':(122,122,122),'stone_brick_stairs':(122,122,122),
'moss_carpet':(90,110,45),'campfire':(240,130,40),'composted_dirt':(90,60,40),'barrel_block':(120,80,40),'target':(230,170,160),'carved_pumpkin':(200,120,30),'beehive':(180,140,80),'soul_sand':(80,62,50),'cobblestone':(127,127,127),'iron_trapdoor':(200,200,200),
'white_carpet':(235,235,235),'green_carpet':(84,110,28),'mud_bricks':(137,103,79),'packed_mud':(142,106,79),'farmland':(110,76,48),'blockminecoloniesrack':(150,116,70),'spruce_trapdoor':(100,76,46),'dark_oak_trapdoor':(72,50,28),'lightning_rod':(196,110,80),
'bricks':(150,97,83),'dirt_path':(148,121,65),'lava':(240,120,20),'redstone_block':(170,20,10),'water_cauldron':(70,80,110),'jungle_log':(85,67,25),'moss_block':(89,109,45),'black_wool':(20,21,25),'yellow_wool':(248,197,39),'brown_concrete':(96,60,32),'purple_concrete':(100,32,156),'granite':(149,103,86),'polished_granite':(154,107,89),'diorite':(189,188,189),'polished_diorite':(193,193,195),'andesite':(136,136,137),'sandstone':(216,203,156),'cyan_concrete':(21,119,136),'lime_concrete':(94,169,24),'pink_concrete':(214,101,143),'magenta_concrete':(169,48,159),'brown_wool':(114,72,41),'gray_wool':(63,68,72),'cobbled_deepslate':(77,77,81),'deepslate_bricks':(71,71,71),'coal_block':(16,16,16),'sandstone_slab':(216,203,156),'mossy_cobblestone':(110,118,94),'podzol':(92,63,24),'mycelium':(111,99,101),'warped_nylium':(43,114,101),'crimson_nylium':(131,31,31)}
G = {'gray_stained_glass':(90,100,110,120),'light_blue_stained_glass':(120,180,220,110),'iron_bars':(140,140,140,110),'glass':(200,225,235,90),'gray_stained_glass_pane':(90,100,110,90),'glass_pane':(200,225,235,70),'sugar_cane':(130,180,90,200),'bamboo':(90,140,30,200),'cactus':(85,127,43,255),'chain':(60,64,78,200),'nether_wart':(130,20,20,200),
'spruce_wall_sign':(180,140,90,255),'light_gray_stained_glass':(170,170,165,100)}
C.update({'blockminecoloniesnamedgrave':(205,205,205),'polished_andesite_stairs':(140,144,142),'poppy':(190,30,20),'oxeye_daisy':(235,235,220),'white_tulip':(235,240,235),'azure_bluet':(220,225,225),'potted_fern':(90,140,60)})
def cells(p, cut=999, hide=('blocksubstitution',)):
    n, s, b = load(p); pal = [str(x['Name']).split(':')[1] for x in n['palette']]; out = []
    for i, k in enumerate(pal):
        if k == 'air' or k in hide: continue
        c = G.get(k) or ((*C[k], 255) if k in C else (150, 110, 70, 255) if k.startswith('blockhut') or k.endswith('quarry') else (200, 60, 160, 255) if k == 'decorationcontroller' else (170, 120, 80, 255))
        ys, zs, xs = np.where(b == i)
        for x, y, z in zip(xs, ys, zs):
            if y <= cut: out.append((x, y, z)+tuple(c))
    return s, out
def shot(p, yaw=148, pitch=32, size=(420, 320), cut=999, scale=None):
    (W, H, D), out = cells(p, cut); w, h = size
    top = max([o[1] for o in out]+[1])
    s = scale or min(w/((W+D)*.74), h/((W+D)*.42+top*.95))
    return iso.draw(out, W, H, D, yaw, pitch, s, W/2, min(top, 40)/2.2, D/2, w, h)
def sheet(out, files, cols=5, size=(420, 320), **k):
    from concurrent.futures import ThreadPoolExecutor
    rows = (len(files)+cols-1)//cols; im = Image.new('RGB', (cols*size[0], rows*(size[1]+18)), 'white'); dr = ImageDraw.Draw(im)
    for i, f in enumerate(files):
        kk = dict(k); 
        if isinstance(f, tuple): f, extra = f; kk.update(extra)
        x, y = (i % cols)*size[0], (i//cols)*(size[1]+18); im.paste(shot(f, size=size, **kk), (x, y+18)); dr.text((x+4, y+3), f.split('blueprints/')[-1].replace('.blueprint', '')+(' cut %s' % kk['cut'] if 'cut' in kk else ''), fill='black')
    im.save(out)
if __name__ == '__main__': sheet(sys.argv[1], [p if p.endswith('.blueprint') else f'{OUT}/{p}.blueprint' for p in sys.argv[2:]], yaw=205)
