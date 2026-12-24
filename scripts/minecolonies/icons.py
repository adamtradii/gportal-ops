"""Original pixel icons for the pack (category icons 16x16 like the official packs, pack image 400x400)."""
import os

from PIL import Image

PAL = {
    '.': (0, 0, 0, 0),
    'G': (76, 83, 42, 255),      # green terracotta
    'g': (73, 91, 36, 255),      # green concrete
    'C': (87, 91, 91, 255),      # cyan terracotta
    'D': (72, 72, 73, 255),      # polished deepslate
    'd': (40, 40, 44, 255),
    'W': (207, 213, 214, 255),   # white concrete
    'R': (142, 33, 33, 255),     # red concrete
    'B': (45, 47, 143, 255),     # blue
    'Y': (241, 175, 21, 255),    # yellow concrete
    'K': (8, 10, 15, 255),       # black concrete
    'S': (158, 158, 158, 255),   # smooth stone
    's': (120, 120, 120, 255),
    'L': (172, 199, 190, 255),   # sea lantern
    'P': (115, 85, 49, 255),     # spruce planks
    'p': (58, 37, 16, 255),      # spruce log
    'N': (110, 160, 70, 255),    # plants
    'n': (70, 120, 50, 255),
    'T': (200, 170, 80, 255),    # wheat / gold
    'I': (216, 216, 216, 255),   # iron
    'i': (150, 150, 155, 255),
    'A': (125, 189, 242, 255),   # glass blue
    'V': (120, 70, 160, 255),    # mystic purple
}

ICONS = {
    'fundamentals': [
        '................',
        '.......gg.......',
        '......gggg......',
        '.....gggggg.....',
        '....gggggggg....',
        '...gggggggggg...',
        '..gggggggggggg..',
        '..DGGGGGGGGGGD..',
        '..DGGAAGGGGGGD..',
        '..DGGAAGGPPGGD..',
        '..DGGGGGGPPGGD..',
        '..DGGGGGGPPGGD..',
        '..DCCCCCCPPCCD..',
        '.SSSSSSSSSSSSSS.',
        '................',
        '................',
    ],
    'agriculture': [
        '................',
        '....T...T...T...',
        '...TTT.TTT.TTT..',
        '...TTT.TTT.TTT..',
        '....T...T...T...',
        '....n...n...n...',
        '....n...n...n...',
        '...Nn..Nn..Nn...',
        '....nN..nN..nN..',
        '....n...n...n...',
        '....n...n...n...',
        '..pppppppppppp..',
        '..PPPPPPPPPPPP..',
        '..pppppppppppp..',
        '................',
        '................',
    ],
    'craftsmanship': [
        '................',
        '....IIIIIII.....',
        '...IIIIIIIII....',
        '...IIiiiiiII....',
        '....ii.P.ii.....',
        '.......P........',
        '.......P........',
        '.......P........',
        '.......P........',
        '.......P........',
        '.......P........',
        '......DDD.......',
        '....DDDDDDD.....',
        '...DDDDDDDDD....',
        '...ddddddddd....',
        '................',
    ],
    'education': [
        '................',
        '................',
        '..RRRRRR.RRRRRR.',
        '..RWWWWR.RWWWWR.',
        '..RWddWR.RWddWR.',
        '..RWWWWR.RWWWWR.',
        '..RWddWR.RWddWR.',
        '..RWWWWR.RWWWWR.',
        '..RWddWR.RWddWR.',
        '..RWWWWR.RWWWWR.',
        '..RWWWWRRRWWWWR.',
        '..RRRRRRRRRRRRR.',
        '...ddddddddddd..',
        '................',
        '................',
        '................',
    ],
    'military': [
        '................',
        '.......Y........',
        '.......Y........',
        '......YYY.......',
        '..YYYYYYYYYYY...',
        '...YYYYYYYYY....',
        '....YYYYYYY.....',
        '.....YYYYY......',
        '....YYYYYYY.....',
        '....YYY.YYY.....',
        '...YYY...YYY....',
        '...Y.......Y....',
        '................',
        '.gggggggggggggg.',
        '.GGGGGGGGGGGGGG.',
        '................',
    ],
    'mystic': [
        '................',
        '.......V........',
        '.......V........',
        '......VLV.......',
        '.....VVLVV......',
        '..VVVVLLLVVVV...',
        '...VVLLLLLVV....',
        '....VLLLLLV.....',
        '...VVLLLLLVV....',
        '..VVVVLLLVVVV...',
        '.....VVLVV......',
        '......VLV.......',
        '.......V........',
        '.......V........',
        '................',
        '................',
    ],
    'infrastructure': [
        '................',
        '..ssssssssssss..',
        '..sSSSSSSSSSSs..',
        '..sSSSSSSSSSSs..',
        '..dddddddddddd..',
        '..dddddddddddd..',
        '..dYYdYYdYYdYY..',
        '..dddddddddddd..',
        '..dddddddddddd..',
        '..sSSSSSSSSSSs..',
        '..sSSSSSSSSSSs..',
        '..ssssssssssss..',
        '................',
        '................',
        '................',
        '................',
    ],
    'decorations': [
        '................',
        '...D............',
        '...DBBBRRRRRR...',
        '...DBBBWWWWWW...',
        '...DBBBRRRRRR...',
        '...DWWWWWWWWW...',
        '...DRRRRRRRRR...',
        '...D............',
        '...D............',
        '...D............',
        '...D............',
        '...D............',
        '...D............',
        '..DDD...........',
        '.SSSSS..........',
        '................',
    ],
    'walls': [
        '................',
        '..D....D....D...',
        '..DiiiiDiiiiD...',
        '..D.i.iD.i.iD...',
        '..DiiiiDiiiiD...',
        '..D.i.iD.i.iD...',
        '..DiiiiDiiiiD...',
        '..D.i.iD.i.iD...',
        '..DiiiiDiiiiD...',
        '..DsssssssssD...',
        '..DSSsSSsSSsD...',
        '..DsssssssssD...',
        '..DsSSsSSsSSD...',
        '..ddddddddddd...',
        '................',
        '................',
    ],
}


def _img(rows, scale=1):
    h = len(rows)
    w = len(rows[0])
    im = Image.new('RGBA', (w, h))
    px = im.load()
    for y, row in enumerate(rows):
        if len(row) != w:
            raise ValueError('ragged icon row %r' % row)
        for x, ch in enumerate(row):
            px[x, y] = PAL[ch]
    if scale != 1:
        im = im.resize((w * scale, h * scale), Image.NEAREST)
    return im


def _disabled(im):
    out = Image.new('RGBA', im.size)
    src = im.load()
    dst = out.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, a = src[x, y]
            v = int(0.3 * r + 0.59 * g + 0.11 * b)
            v = int(v * 0.6 + 60)
            dst[x, y] = (v, v, v, a)
    return out


def pack_image(path, picture=None):
    """400x400 pack picture. `picture`: optional PIL image (a render of the base) used as the main art."""
    im = Image.new('RGB', (400, 400), (58, 66, 38))
    px = im.load()
    # ground + sky bands in the palette, then the flag-on-wall motif
    for y in range(400):
        for x in range(400):
            if y < 230:
                t = y / 230.0
                px[x, y] = (int(120 + 50 * t), int(160 + 40 * t), int(205 + 25 * t))
            elif y < 250:
                px[x, y] = (72, 72, 73)
            else:
                px[x, y] = (76, 83, 42) if ((x // 25) + (y // 25)) % 2 == 0 else (73, 91, 36)
    if picture is not None:
        pic = picture.convert('RGBA')
        pic.thumbnail((380, 380))
        im.paste(pic, ((400 - pic.size[0]) // 2, (400 - pic.size[1]) // 2), pic)
    else:
        icon = _img(ICONS['fundamentals'], 16)
        im.paste(icon, (72, 60), icon)
        flag = _img(ICONS['decorations'], 8)
        im.paste(flag, (250, 20), flag)
    im.save(path)


def write_pack_icons(pack_dir, pack_icon_name, categories, picture=None):
    pack_image(os.path.join(pack_dir, pack_icon_name), picture)
    for cat in categories:
        d = os.path.join(pack_dir, cat)
        os.makedirs(d, exist_ok=True)
        im = _img(ICONS[cat])
        im.save(os.path.join(d, 'icon.png'))
        _disabled(im).save(os.path.join(d, 'icon_disabled.png'))
