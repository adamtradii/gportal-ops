# Building contract: "US Military Base" MineColonies style pack

Everyone who adds a building to this pack follows this page. It is complete: read it once, top to bottom, then draw.
Background if you need it: `docs/MINECOLONIES-PACK.md` (overview), `docs/minecolonies/R1-mechanics.md` (how blueprints are
read, placed and upgraded), `docs/minecolonies/R2-buildings.md` (what each building type needs). Search those two, do
not read them whole. "R2 G6" below means section G6 of the R2 file.

**What the owner wants:** a base that looks like his airbase and runs itself: every colony building works at every
level, feeds the Supply Depot, and people visibly live and work in it. A pretty shell that does not work, or a
working box without life in it, is only half the job.

## 1. What a building is here

One Python file per building, `scripts/minecolonies/buildings/<name>.py`:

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
              'dir': 'fundamentals',      # folder inside the pack
              'levels': 5, 'build': build, 'title': 'Crew Quarters'}]
```

Worked examples, read all three first: `buildings/residence.py` (small gable hut), `buildings/guardtower.py` (tower),
`buildings/builder.py` (arched shed with benches, racks and a fenced yard). `python3 kit.py` prints every kit function
with its arguments and one line of explanation. Decorations (no hut block) go into a
`DECORATIONS = [{'name', 'dir', 'build': f() -> Canvas, 'title'}]` list; set `c.hut = (x, y, z)` to the cell that should
sit under the player's cursor (see `buildings/airfield.py`).

## 2. Space and levels

1. **Axes.** +x east, +z south, +y up. The ground/floor layer is `y = 0`: pavement and floors replace the terrain's top
   block; people stand on it at `y = 1`. The **front faces south**: front wall on `z = 0`, the building runs north into
   negative z, the front apron lies at z = 1, 2 (3).
2. **One box, one hut position, one hut facing for all levels.** The hut block never moves or turns. The exporter puts
   every level into the union box, keeps the terrain where a level draws nothing, and clears what a lower level built
   and this one does not draw. So grow by adding (north and sideways); never shift the building.
3. **Size.** Use the sizes in your brief as a guide, stay under 32 x 32 for ordinary buildings, do not pave or clear
   more land than the building uses: other plots stand next to it.
4. **Site.** Draw the ground with a shell or `kit.ground(...)` (apron 1 wide around, 2-3 deep in front): it also clears
   the air above and puts solid-ground placeholders under the slab. Everything you do not draw stays as the player's
   terrain. A level that needs open sky or cleared trees over a yard must set those cells to `AIR`.
5. **Growth.** Level 1 is small and cheap (a new colony must afford it: no sea lanterns, no iron blocks, few glass).
   Every level adds something a player can see: longer, another bay or storey, a yard, better light, more equipment.
   Level 5 is the full airbase-size building.

## 3. Hard rules (the exporter and `validate.py` enforce most of them)

1. **Never guess an id.** Every block goes through the registry (`kit.B`, `canvas.REG`), dumped from the real game: an
   unknown id, property or value raises. Allowed: vanilla blocks and MineColonies' own functional blocks. **No Domum
   Ornamentum, no other mods.**
2. **No entities** (item frames, paintings, armour stands, minecarts, animals): the pack ships none.
3. **Nothing that falls, flows or burns**: no sand, gravel or concrete powder without a solid block under it; no lava,
   fire or campfires; water only where the building needs it and then contained on all sides and below. No redstone
   machines, no torches.
4. **Everything attached is attached**: ladders, buttons, lanterns, carpets, signs, doors (both halves), beds (both
   halves). Leaves get `persistent=true`.
5. **Survival blocks only**: nothing creative-only (bedrock, barriers, light blocks, command blocks, spawners,
   reinforced deepslate, budding amethyst, player heads).
6. **Containers are empty.** A vanilla chest or barrel is decoration and must hold nothing (its content would be
   demanded from the player as building material). Storage is racks, section 4.
7. **File base names are unique in the whole pack** and contain no digit except the level at the end.
8. No real unit insignia, no real base names, no red cross. A wool Stars and Stripes is fine (`kit.flagpole`,
   `kit.us_flag_wall`).
9. Original designs only. Official blueprints may be read for FUNCTION (what is needed, how many), never copied.

## 4. What MineColonies needs from any building

- **Hut block** (`kit.hut(c, x, 1, z, '<hut>', facing=...)`): on the floor, just inside the front door, against a wall,
  its front towards the room. Workers must reach a standing cell beside it.
- **Storage = `kit.rack_row` / `rack_pair` / `rack`** (`minecolonies:blockminecoloniesrack`). Racks are the only storage a
  building gets; couriers, crafters and the warehouse use nothing else. Two single racks must never touch sideways (the
  game merges them): use the row function. A worker must be able to stand beside or in front of each stack; two high is
  reachable, three high is not needed. Give every production building racks for its goods: at least the official median
  in your brief, more is good, that is what makes the base automatic.
- **Furnaces** that count are `minecraft:furnace` only, each with a free standing cell beside it. Blast furnaces and
  smokers are decoration.
- **Beds** (`kit.bed`): the cell above the pillow must be air (or another non-solid block). A bed is used only where the
  type needs one (your brief says so).
- **Walking**: from the edge of the box, through the door, to the hut block, every bed, rack, furnace, bench, seat and
  tagged position. Doors people use are WOODEN (nobody opens iron doors). Openings are 2 high; rooms at least 3. Main
  aisles 2 wide. Upper floors get stairs (better) or a ladder. No carpets or slabs in a doorway.
- **Tags** (`c.tag(x, y, z, 'name')`, written into the hut block by the exporter): only the ones your brief lists, plus
  - `sit`, `sit_in`, `sit_out` on the SEAT BLOCK: `kit.seat(c, x, y, z, look, tag)`, a bottom stair with air above and a
    free cell beside it. People really sit there: idle crafters at work, everybody at leisure in the town hall (from
    level 3), library, university, tavern and memorial. `sit_out` is not used in rain, so never ONLY `sit_out`.
  - `stand_in`, `stand_out` on a free floor cell: a place to stand around (notice board, counter, railing).
  - `work` on the bench (or the cell) where a crafter should stand while crafting; without it he works beside the hut
    block. Tag it EXACTLY where your brief says the type reads it.
  - `building_sign` on a sign: `kit.name_sign(...)`. The game writes the building's name and level on it.
  - Tag names are exact strings the mod reads. Anything else does nothing: do not invent any.
- **Light**: no indoor cell at block light 0 (monsters spawn there), yards lit well enough that the validator's warning
  is only about the outer apron. Lanterns at levels 1-2, sea lanterns set into roofs or ceilings from level 3. No
  froglights, glowstone (it is a marker for the firing range), shroomlights or redstone lamps.

**Every building of this pack has:** a name sign beside the front door (`kit.name_sign`, eye height y = 2), at least one
real seat with a tag from level 2, a workplace that shows what is done there, racks where goods are handled, and one or
two small signs of life outside (a bench with `sit_out`, crates, a planter with grass and a flower, a parking bay, a
flagpole). Keep outside details low and off the walking line.

## 5. The look (from `data/military_airbase.nbt`, the owner's airbase)

Look at the original of your shape before you draw: `python3 airbase.py L x0 x1 z0 z1 y0 y1` (plans), `X x z0 z1`,
`Z z x0 x1` (sections). Where things are: hangars x 150-186 and 192-228, z 101-150; control tower x 230-248, z 100-118;
barracks x 249-281, z 110-124; motor-pool bays x 231-249, z 132-147; fuel farm x 282-307, z 112-132; bunker x 283-293,
z 137-150; guard towers 5 x 5 at x 143 or 308, z 78 or 144; helipad x 254-305, z 78-109; rear gate x 236-252, z 154-163.

- **Walls** `green_terracotta` on a `cyan_terracotta` base course (1 high; 3 high on hangar-size sheds).
- **Roofs** `green_concrete`. Huts: stepped shallow gable, 1 overhang (`kit.gable_roof`). Sheds: barrel arch with
  `polished_deepslate` ribs (`kit.arch_roof`). Blocks: flat `polished_deepslate` slab with a slab rim (`kit.flat_roof`).
- **Windows** `gray_stained_glass`, 2 wide x 2 high, one course above the base, 2 wall blocks away from corners, in a
  regular rhythm. `light_blue_stained_glass` only for tower cabs.
- **Floors** `spruce_planks` where people live or work at desks; `polished_andesite` in workshops; `smooth_stone`
  aprons; `gray_concrete` roads with yellow centre marks 3 on / 3 off, `light_gray_concrete` pads; yellow/black hazard
  stripes around vehicle doors and thresholds (`kit.hazard_frame`).
- **Heavy / secure** `stone_bricks` (bunkers, footings, fence base). **Technical** `white_concrete` with a
  `red_concrete` band.
- **Timber** `spruce_log` legs, `spruce_planks`, `dark_oak_planks` rails and tower roofs with top-slab rims.
- **Fittings**: green beds with a barrel footlocker, spruce doors, barrels as crates, crafting / smithing / cartography
  tables, lecterns, bookshelves, anvils, stonecutters, grindstones, looms, cauldrons, brewing stands.
- **Fences** `stone_bricks` base, `iron_bars` 2-3 high, `polished_deepslate` posts (`kit.fence_run`, `kit.yard`).
- The same materials at every level. A building grows, it does not change style.

Shells: `kit.hut_shell` (barracks hut), `block_shell` (flat-roofed, storeys), `shed_shell` (hangar), `bays_shell` (motor
pool), `bunker_shell` (grass mound), `tech_shell` (white and red), `tank`, `yard` (fenced compound). Start from a shell;
that is what keeps 49 buildings one base. Colour accents are welcome where they explain something (a paint shop's
samples, a clinic's white beds), not as decoration for its own sake.

## 6. Check your work, every time

```
cd scripts/minecolonies
OUT=<your output folder from the brief>
python3 build_pack.py $OUT --only <name>                        # writes $OUT/usmilitarybase/<dir>/<name>N.blueprint
python3 validate.py $OUT/usmilitarybase --only <name>           # 0 errors; judge every warning
python3 strip.py $OUT/usmilitarybase <name>                     # $OUT/png/<name>.png: all levels side by side, front, back, roof off
python3 strip.py $OUT/usmilitarybase <name> --floors 8          # one more cut for an upper storey
python3 bpview.py $OUT/usmilitarybase/<dir>/<name>3.blueprint L 3 4 X 5 Z 9     # text plans (layers a..b) and sections
python3 -I <render.py> sheet <file.blueprint> -o x.png          # one level, large, from four sides
python3 labtest.py $OUT/usmilitarybase --only <name>            # the real server; the lead tells you when it is ready
```

LOOK at the strip picture with the Read tool, every time: roof closed, nothing floating, the door where the path is,
windows in rhythm, no bare box, inside furnished and walkable, each level reads as the same building one size bigger,
and it could stand on the airbase. Then change what bothers you. Two or three rounds are normal.

**Done** means, for every level: 0 validator errors, every warning explained, picture looked at and good, lab test
passed (or "waiting for labtest"), committed.

The validator is right until proven wrong. If you can prove it wrong (command, cell, why the game accepts it), tell the
lead instead of working around it. Usual causes: a torch-dark corner (add a lantern), a bench blocking the only way, a
fence or stair state changed by a neighbour added later, a lantern one cell below the ceiling.

## 7. Folders

`fundamentals/` townhall, builder, residence, tavern, cook, hospital, lumberjack, miner ·
`agriculture/horticulture/` farmer, plantation, composter, florist · `agriculture/husbandry/` fisherman, beekeeper,
cowboy, shepherd, swineherder, chickenherder, rabbithutch · `agriculture/fields/` field blueprints ·
`craftsmanship/storage/` warehouse, deliveryman · `craftsmanship/metallurgy/` blacksmith, smeltery, mechanic ·
`craftsmanship/masonry/` stonemason, stonesmeltery, crusher, sifter · `craftsmanship/carpentry/` sawmill, fletcher ·
`craftsmanship/luxury/` baker, kitchen, glassblower, dyer, concretemixer, alchemist · `education/` library, school,
university · `military/` guardtower, barracks, barrackstower, archery, combatacademy, gatehouse, stable · `mystic/`
enchanter, graveyard, mysticalsite, netherworker · `infrastructure/mineshafts/`, `infrastructure/roads/`,
`decorations/...`, `walls/...` for pieces without a hut block. These are the folders the mod looks in when a hut block
is placed by hand: do not move a building.
