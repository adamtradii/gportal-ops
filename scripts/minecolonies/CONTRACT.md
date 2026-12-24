# Building contract: "US Military Base" MineColonies style pack

Everyone who adds a building to this pack follows this page. It is short on purpose; the code it points to is the
detail. Owner ask and verified format facts: `docs/MINECOLONIES-PACK.md`. Mod rules per building type:
`scripts/minecolonies/data/requirements.json` and `docs/minecolonies/R2-buildings.md`.

## 1. What a building is here

One Python file per building in `scripts/minecolonies/buildings/<name>.py`:

```python
from canvas import Canvas, AIR
import kit
from kit import P, B

def build(level):            # level 1..5 (1..3 for tavern and gatehouse)
    c = Canvas()
    ...                       # draw with the kit; set the hut block with kit.hut(...)
    return c

BUILDINGS = [{'name': 'residence',        # file base name: residence1.blueprint ... residence5.blueprint
              'hut': 'citizen',           # hut block = minecolonies:blockhut<hut>
              'type': 'minecolonies:residence',   # building type id, only when it differs from minecolonies:<hut>
              'dir': 'fundamentals',      # folder inside the pack (see section 6)
              'levels': 5, 'build': build, 'title': 'Crew Quarters'}]
```

`buildings/residence.py` and `buildings/guardtower.py` are the worked examples. Copy their shape.

Decorations (no hut block) go in a `DECORATIONS = [{'name', 'dir', 'build': f() -> Canvas, 'title'}]` list; set
`c.hut = (x, y, z)` to the cell that should sit under the player's cursor. See `buildings/airfield.py`.

## 2. Hard rules (the exporter and validator enforce most of them)

1. **Never guess an id.** Every block goes through the registry (`canvas.REG`): an unknown id, property or value
   raises. Block ids come from `data/vanilla_blocks_1.21.1.json` and `data/mod_blocks.json` only. Vanilla blocks
   plus MineColonies' own functional blocks; **no Domum Ornamentum, no other mods**.
2. **Coordinates.** +x east, +z south, +y up. Ground/floor layer is `y = 0` (`G`): pavement and floors replace the
   terrain's top block; the first air layer is `y = 1`. The **front faces south (+z)**; put the front wall on `z = 0`
   and let the building run north (negative z).
3. **All levels share one box and one hut position.** The hut block never moves between levels. The exporter puts
   every level into the union box, keeps the terrain where a level draws nothing, and clears what a lower level
   built and this one does not draw. So grow a building by adding to it; do not shift it.
4. **Hut block**: inside, on the floor, next to the front door, against a wall, front of the block towards the
   room (`kit.hut(c, x, 1, z, '<hut>', facing=...)`). It must be reachable on foot from the door.
5. **Reachable on foot**: from the edge of the box through the door to the hut block, every bed, rack, chest,
   furnace and every tagged position. Doors are wooden (citizens cannot open iron doors); a secure look uses an
   iron door only where nobody has to walk. Stairs or ladders for every upper floor. Ceilings at least 3 clear
   where people walk (2 is the minimum the validator accepts).
6. **Light**: no floor cell indoors at block light 0 (mobs spawn there). Hanging lanterns at levels 1-2, sea
   lanterns set into roofs/ceilings from level 3. Never froglights, glowstone, redstone lamps or torches.
7. **Nothing that falls, flows or burns loose**: no sand/gravel/concrete powder without a block under it, no lava,
   no fire, no water except where the mod needs it (and then contained). No redstone machines. No entities.
8. **Everything attached is attached**: ladders, buttons, lanterns, carpets, doors, beds as pairs. The validator
   checks; fix what it reports instead of arguing with it.
9. **Buildable in survival**: every block obtainable in survival 1.21.1; no bedrock, barriers, command blocks,
   spawners, budding amethyst, reinforced deepslate, player heads, or anything creative-only.
10. **Site**: draw the ground you need with `kit.ground(...)` or a shell (apron 1 wide around, 2-3 deep in front),
    which also clears the air above and puts solid-ground placeholders 2 layers below. Do not flatten more
    land than the building uses.
11. **Names**: file base names are unique in the whole pack (the mod finds blueprints by base name).
12. No real unit insignia, no real base names. A wool Stars and Stripes is fine (`kit.flagpole`, `kit.us_flag_wall`).

## 3. The look (from `data/military_airbase.nbt`, the owner's airbase)

Study the original with `python3 airbase.py L x0 x1 z0 z1 y0 y1` / `X x z0 z1` / `Z z x0 x1` (text slices) and cut
real pieces with `airbase.crop(x0, x1, z0, z1)`. Where things are: hangars x 150-186 and 192-228, z 101-150;
control tower x 230-248, z 100-118; barracks x 249-281, z 110-124; motor-pool bays x 231-249, z 132-147;
fuel farm x 282-307, z 112-132; bunker x 283-293, z 137-150; guard towers 5 x 5 at x 143 or 308, z 78 or 144; helipad
x 254-305, z 78-109; rear gate x 236-252, z 154-163.

- **Walls**: `green_terracotta` on a `cyan_terracotta` base course (1 high; 3 high on hangar-size sheds).
- **Roofs**: `green_concrete`. Huts: stepped shallow gable, 2 run to 1 rise, 1 overhang (`kit.gable_roof`).
  Sheds: barrel arch with `polished_deepslate` ribs every 6 (`kit.arch_roof`). Blocks: flat `polished_deepslate`
  slab roof, 1 overhang, deepslate-slab rim (`kit.flat_roof`).
- **Windows**: `gray_stained_glass`, 2 wide x 2 high, one course above the base, at least 2 wall blocks from a
  corner. `light_blue_stained_glass` only for tower cabs.
- **Floors**: `spruce_planks` where people live or work at desks; `polished_andesite` in workshops and sheds;
  `smooth_stone` aprons; `gray_concrete` roads, `light_gray_concrete` pads; `yellow_concrete` lines;
  yellow/black hazard stripes (2 + 2) around vehicle doors and thresholds (`kit.hazard_frame`).
- **Heavy / secure**: `stone_bricks` (bunkers, footings, fence base). **Technical**: `white_concrete` with a
  `red_concrete` band (tanks, towers).
- **Timber**: `spruce_log` legs, `spruce_planks` platforms, `dark_oak_planks` rails and tower roofs with
  `dark_oak_slab[type=top]` rims.
- **Fittings**: green beds with a barrel footlocker, spruce doors, barrels and chests, crafting/smithing/
  cartography tables, lecterns, bookshelves, anvils, stonecutters, blast furnaces: all seen on the airbase.
- **Fences**: `stone_bricks` base, `iron_bars` 2-3 high, `polished_deepslate` posts (`kit.fence_run`, `kit.yard`).
- **Levels**: the same materials at every level. A building grows (longer, another bay, another storey, a
  yard, a flagpole); it does not change style. Level 1 is small and cheap, level 5 is the full airbase-size thing.

Shells that already look right: `kit.hut_shell` (barracks type), `kit.block_shell` (flat-roof HQ / motor-pool
type), `kit.shed_shell` (hangar type, any width), `kit.yard` (fenced compound). Use them; add to `kit.py` only
through the lead (send the function in your report), so the look stays one look.

## 4. What MineColonies needs from a building

Read `data/requirements.json` for your hut(s) before drawing: beds, racks, furnaces, special blocks, tags, and the
counts per level the official packs use. Tags are set with `c.tag(x, y, z, 'name')`; the exporter writes them into
the hut block. Storage is `kit.rack(...)` (MineColonies racks), not vanilla chests, wherever workers store goods.

## 5. Check your work, every time

```
cd scripts/minecolonies
python3 build_pack.py /tmp/out --only <name>[,<name>]      # writes /tmp/out/usmilitarybase/...
python3 validate.py /tmp/out/usmilitarybase --only <name>  # 0 errors required; read every warning
python3 bpview.py /tmp/out/usmilitarybase/<dir>/<name>3.blueprint L 3 4 X 5 Z 9   # text plans and sections
python3 -I <render dir>/render.py sheet <file.blueprint> -o /tmp/out/<name>3.png   # picture: LOOK at it
python3 labtest.py <name>                                   # real server: loads, places every level, reads back
```

Look at the picture of every level before you call a building done: roof closed, no floating blocks, door where
the path is, the level reads as the same building one size up.

## 6. Folders

`fundamentals/` townhall, builder, residence, tavern, cook, hospital, lumberjack, miner ·
`agriculture/horticulture/` farmer, plantation, composter, florist · `agriculture/husbandry/` fisherman, beekeeper,
cowboy, shepherd, swineherder, chickenherder, rabbithutch · `craftsmanship/storage/` warehouse, deliveryman ·
`craftsmanship/metallurgy/` blacksmith, smeltery, mechanic · `craftsmanship/masonry/` stonemason, stonesmeltery,
crusher, sifter · `craftsmanship/carpentry/` sawmill, fletcher · `craftsmanship/luxury/` baker, kitchen, glassblower,
dyer, concretemixer, alchemist · `education/` library, school, university · `military/` guardtower, barracks,
barrackstower, archery, combatacademy, gatehouse · `mystic/` enchanter, graveyard, mysticalsite, netherworker ·
`infrastructure/...`, `decorations/...`, `walls/...` for pieces without a hut block.

## 7. Report (what the lead needs back)

Per building: name, box size, blocks per level, what each level adds, which requirement rows it meets, validator
result (paste the last line), lab result (paste the LAB lines), and anything you could not verify, said plainly.
