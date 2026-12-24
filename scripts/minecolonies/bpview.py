"""Text view of a blueprint: python3 bpview.py <file.blueprint> [L y0 y1 | X x | Z z | info] ...
L = plan layers (north at the top), X / Z = vertical sections. Characters are assigned per block name; legend printed last."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpio

FIXED = {'minecraft:air': ' ', 'structurize:blocksubstitution': '.', 'structurize:blocksolidsubstitution': ':',
         'minecraft:green_terracotta': 'T', 'minecraft:cyan_terracotta': 'C', 'minecraft:green_concrete': 'G',
         'minecraft:polished_deepslate': 'D', 'minecraft:gray_stained_glass': 'g', 'minecraft:spruce_planks': 'p',
         'minecraft:smooth_stone': 's', 'minecraft:stone_bricks': 'B', 'minecraft:spruce_log': 'L', 'minecraft:ladder': 'H',
         'minecraft:lantern': 'l', 'minecraft:sea_lantern': '*', 'minecraft:barrel': 'U', 'minecraft:chest': 'h',
         'minecraft:spruce_door': 'd', 'minecraft:iron_door': 'e', 'minecraft:dark_oak_planks': 'k',
         'minecraft:dark_oak_slab': '-', 'minecraft:iron_bars': '|', 'minecraft:gray_concrete': '#',
         'minecraft:yellow_concrete': 'Y', 'minecraft:black_concrete': 'K', 'minecraft:white_concrete': 'W',
         'minecraft:red_concrete': 'R', 'minecraft:polished_andesite': 'a', 'minecraft:light_gray_concrete': '=',
         'minecraft:spruce_slab': '_', 'minecraft:spruce_stairs': '/', 'minecraft:grass_block': ',',
         'minecraft:polished_deepslate_wall': 'i', 'minecraft:polished_deepslate_slab': '~',
         'minecraft:minecolonies_rack': 'r', 'minecolonies:blockminecoloniesrack': 'r'}
SPARE = list('0123456789@$%&+=?<>^vxyzqwjbnmofutEFJMNOPQSVXZ')


def view(path, cmds):
    with open(path, 'rb') as f:
        b = bpio.read(f.read())
    chars = dict(FIXED)
    used = set(chars.values())
    spare = [ch for ch in SPARE if ch not in used]
    legend = {}

    def ch(x, y, z):
        n = bpio.at(b, x, y, z)[0]
        if n.endswith('_bed'):
            c = 'Z'
        elif n.startswith('minecolonies:blockhut'):
            c = 'A'
        elif n in chars:
            c = chars[n]
        else:
            c = spare.pop(0) if spare else '?'
            chars[n] = c
        legend[c] = n if c not in ('Z', 'A') else ('bed' if c == 'Z' else 'hut block')
        return c
    print('%s  size x=%d y=%d z=%d  anchor %r' % (os.path.basename(path), b.sx, b.sy, b.sz, b.anchor))
    i = 0
    if not cmds:
        cmds = ['L', '0', str(b.sy - 1)]
    while i < len(cmds):
        k = cmds[i]
        if k == 'L':
            y0, y1 = int(cmds[i + 1]), int(cmds[i + 2])
            i += 3
            for y in range(y0, y1 + 1):
                print('--- y=%d (x 0..%d left to right, z 0..%d top to bottom)' % (y, b.sx - 1, b.sz - 1))
                for z in range(b.sz):
                    print('%2d %s' % (z, ''.join(ch(x, y, z) for x in range(b.sx))))
        elif k == 'X':
            x = int(cmds[i + 1])
            i += 2
            print('=== section x=%d (z 0..%d left to right)' % (x, b.sz - 1))
            for y in range(b.sy - 1, -1, -1):
                print('%2d %s' % (y, ''.join(ch(x, y, z) for z in range(b.sz))))
        elif k == 'Z':
            z = int(cmds[i + 1])
            i += 2
            print('=== section z=%d (x 0..%d left to right)' % (z, b.sx - 1))
            for y in range(b.sy - 1, -1, -1):
                print('%2d %s' % (y, ''.join(ch(x, y, z) for x in range(b.sx))))
        else:
            i += 1
    print('legend: ' + '  '.join('%s=%s' % (c, n.replace('minecraft:', '')) for c, n in sorted(legend.items())))


if __name__ == '__main__':
    view(sys.argv[1], sys.argv[2:])
