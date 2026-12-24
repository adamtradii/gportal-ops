"""One picture with every level of a building side by side, all at the same scale: seen from the front (south-west),
from the back (north-east), and with the roof cut off to look into the ground floor (and, with --floors, each storey).

  python3 strip.py <pack dir> <name> [-o out.png] [--cut 3] [--floors 3,8] [--render <render.py>] [--width 2400]

<name> = file base name without the level digit (builder), or a full decoration name (base_flagpole).
--front: which side the front door is on (north for this pack).
--cut N: the cut view shows everything up to N blocks above the floor (default 3 = head height).
--floors: extra cut rows, the same way, for upper storeys. The drawing itself is done by render.py (see
docs/MINECOLONIES-PACK.md for where it lives; environment variable MC_RENDER overrides the default).
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpio  # noqa: E402

DEFAULT_RENDER = '/tmp/claude-0/s/443615287592/scratchpad/render/render.py'


def find_levels(pack, name):
    hits = []
    for root, _, files in os.walk(pack):
        for f in files:
            m = re.match(r'^%s(\d?)\.blueprint$' % re.escape(name), f)
            if m:
                hits.append((int(m.group(1) or 0), os.path.join(root, f)))
    return sorted(hits)


def trim(im, bg):
    from PIL import ImageChops
    box = ImageChops.difference(im, Image.new('RGB', im.size, bg)).getbbox()
    return im.crop(box) if box else im


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('pack')
    ap.add_argument('name')
    ap.add_argument('-o', '--out')
    ap.add_argument('--cut', type=int, default=3)
    ap.add_argument('--floors', default='')
    ap.add_argument('--front', choices=('south', 'north'), default='north', help='side the front door is on')
    ap.add_argument('--render', default=os.environ.get('MC_RENDER', DEFAULT_RENDER))
    ap.add_argument('--width', type=int, default=2400)
    a = ap.parse_args(argv)
    files = find_levels(a.pack, a.name)
    if not files:
        sys.exit('no blueprint named %s in %s' % (a.name, a.pack))
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.pack)), 'png', a.name + '.png')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(files[0][1], 'rb') as f:
        b = bpio.read(f.read())
    floor = (b.anchor[1] - 1) if b.anchor else 0
    cuts = [a.cut] + [int(v) for v in a.floors.split(',') if v]
    f, r = ('ne', 'sw') if a.front == 'north' else ('sw', 'ne')
    side = {'ne': 'north-east', 'sw': 'south-west'}
    rows = [('front (from the %s)' % side[f], ['--view', f]), ('back (from the %s)' % side[r], ['--view', r])] + \
           [('cut %d above the floor' % n, ['--view', f, '--cut-y', str(floor + n)]) for n in cuts]
    bg = (238, 240, 243)
    tmp = tempfile.mkdtemp(prefix='strip_')

    def draw(scale, which):
        """Render the given rows at one scale; {(row, level index): trimmed image}."""
        jobs, got = {}, {}
        with cf.ThreadPoolExecutor(3) as ex:
            for r in which:
                for i, (_, path) in enumerate(files):
                    png = os.path.join(tmp, '%d_%d.png' % (r, i))
                    cmd = [sys.executable, '-I', a.render, 'iso', path, '-o', png, '--scale', str(scale), '--no-labels',
                           '--bg', '#%02x%02x%02x' % bg] + rows[r][1]
                    jobs[ex.submit(subprocess.run, cmd, capture_output=True, text=True)] = (r, i, png)
            for fut in cf.as_completed(jobs):
                r, i, png = jobs[fut]
                res = fut.result()
                if res.returncode or not os.path.exists(png):
                    sys.exit('render failed: %s\n%s' % (files[i][1], (res.stderr or res.stdout)[-800:]))
                got[(r, i)] = trim(Image.open(png).convert('RGB'), bg)
        return got

    # the box holds the biggest level plus the yard, so the first pass measures what is really drawn
    probe = 8
    seen = sum(im.width for im in draw(probe, [0]).values())
    scale = max(6, min(26, int(probe * (a.width - 18 * (len(files) + 1)) / max(1, seen))))
    ims = draw(scale, range(len(rows)))
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
    except OSError:
        font = ImageFont.load_default()
    pad, head = 18, 54
    colw = [max(ims[(r, i)].width for r in range(len(rows))) for i in range(len(files))]
    rowh = [max(ims[(r, i)].height for i in range(len(files))) for r in range(len(rows))]
    W, H = max(420, sum(colw) + pad * (len(files) + 1)), sum(h + head + pad for h in rowh) + pad
    sheet = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(sheet)
    y = pad
    for r, (title, _) in enumerate(rows):
        x = pad
        d.text((x, y), '%s: %s' % (a.name, title), fill=(40, 44, 50), font=font)
        for i, (lvl, _) in enumerate(files):
            im = ims[(r, i)]
            sheet.paste(im, (x + (colw[i] - im.width) // 2, y + head + rowh[r] - im.height))
            if lvl:
                d.text((x, y + 24), 'level %d' % lvl, fill=(90, 96, 104), font=font)
            x += colw[i] + pad
        y += rowh[r] + head + pad
    sheet.save(out)
    print(json.dumps({'out': os.path.abspath(out), 'size': sheet.size, 'levels': [l for l, _ in files], 'scale': scale}))


if __name__ == '__main__':
    main()
