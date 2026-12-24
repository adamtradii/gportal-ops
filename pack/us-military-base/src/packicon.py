"""400x400 pack icon: a render of our own control tower and hangar"""
import tempfile, town
from paths import ASSETS
TMP = tempfile.gettempdir()+'/usmb_icon.png'
from PIL import Image, ImageDraw
def main():
    town.grid[:] = 0; town.grid[:town.GY+1] = town.idx('grass_block')
    for x in range(40, 160, 24): town.place('decorations/airfield/runway_middle', x, 96, 1)
    town.place('decorations/airfield/hangar', 58, 48, 0)
    town.place('decorations/airfield/control_tower', 102, 62, 0); town.place('decorations/airfield/helipad', 104, 84, 0)
    town.place('decorations/base/flagpole', 98, 84, 0)
    town.render(TMP, 205, 26, 12, 92, 20, 78, 800, 800)
    im = Image.open(TMP).resize((400, 400), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 399, 399), outline=(52, 62, 34), width=10); d.rectangle((10, 10, 389, 389), outline=(241, 190, 40), width=3)
    im.save(ASSETS+'/military_base.png')
if __name__ == '__main__': main()
