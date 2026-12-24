# US Military Base: testing it in the game

Work through this in a **creative copy**, never in the live world first. About an hour for everything. Tell Claude what you see after each
step, or just say "step 3 done"; Claude reads `logs/latest.log` in between.

## What has already been tried
Three real servers and one real game (same Minecraft, NeoForge and MineColonies versions as yours) have loaded, placed and used the pack. One of the
servers had all 334 mods of your server pack. The game had MineColonies only. You only need to look for what is left: do you like it, and does it get
along with your own game and your terrain.

| already proven there | still open: you |
|---|---|
| all 340 blueprints load, every building goes up level by level, 1 to 5, also turned and mirrored | do you like the looks and proportions |
| every worker finds the way to work, bed, seat, rack and furnace, and fits through everywhere on that way | does it feel like a base |
| a town of 82 huts with 151 colonists lives in it: they work, eat, sleep, train, patrol, get healed, go to school | your own game: shaders, map and other client mods |
| the complete server pack, all 334 mods: every building, the town, hired builders, no error in the log because of the pack | |
| barracks with their towers, quarry pits, mine tunnels, fields, supply camp and ship | your own terrain |
| in the game itself: menus, icons, preview, step 2 below clicked through, every building at level 5 seen from outside and inside | |

## Before you start (10 minutes)
1. **Pack:** whoever has joined the server has it already: the server sends its version by itself and replaces any other copy in the game folder, an older as well as a
   newer one. Then there is nothing to do here. Without the server: unpack `US Military Base v4.zip` and drag its folder `blueprints` into the game folder, so that
   `pack.json` ends up directly inside `blueprints\US Military Base\`. The game folder is `%USERPROFILE%\curseforge\minecraft\Instances\<pack name>\`. Restart
   the game, the folder is read only once at the start.
2. **World A, the look-at-everything world:** Create New World, Creative. Tab *World*: World Type *Superflat*, Generate Structures *OFF*, *Customize*,
   *Presets*, put this line into the box at the top, *Use Preset*, *Done*:
   `minecraft:bedrock,120*minecraft:stone,3*minecraft:dirt,minecraft:grass_block;minecraft:plains`
   (flat and green, with 120 blocks of stone below, so mines and quarries work too). The list must then show *Stone 120*.
3. **World B, the copy of your own world:** copy its folder inside `saves\` in the File Explorer and give the copy another name. Open the copy, press Esc,
   *Open to LAN*, Game Mode *Creative*, Allow Commands *ON*. That switches this copy to creative with commands, the original stays as it is.
4. **Two items:** the *Build Tool* and the *Supply Camp*, both in the creative tab *Minecolonies General*. The huts are in *Minecolonies Huts*.

## Step 1: the pack shows up (World A)
Right-click with the Build Tool, **Switch Pack**, heading **Local**, *US Military Base*, **Select**. Next to it stands a pack with your own player name, and the
two swap places now and then: type `US` into the search box at the top.
Look for: its icon, and nine category icons in the build tool.
After every start of the game the tool is back on some other pack. The name next to *Switch Pack* must say *US Military Base* before you place anything.

## Step 2: camp, town hall, builder (World B)
1. **Supply Camp:** right-click with it on open ground of 16 x 17 blocks (up to a third may be bumpy). *Select Style*, *US Military Base*, *Place Supply Camp*, green
   check mark. Works once per player and world.
2. **Town Hall:** Build Tool, *Fundamentals* (the flag), *Town Hall*, *Level: 1*. The arrows on the right move the preview, *+* and *-* raise and lower it. The brown
   and white pattern of the lot must lie level with the lawn; if you clicked on a tuft of grass it starts one too high, press *-* once. Green check mark,
   then **Constructed**, then the red X. (*Schematic Paste* is the wrong button: it leaves helper blocks standing.)
3. **Colony:** right-click the Town Hall's hut block, **Sign Covenant and Found Colony**. The colony takes over the pack that is selected in the build tool at that
   moment; the window that follows must say *Colony Pack: US Military Base*.
4. **Builder's Hut:** the same way, but this time **Assign to Builder**. A colonist moves in by themselves. Right-click the hut block, *Build Options*, *Build Building*.
   Dirt in the list is for filling up the lot, so flat ground is cheap.
5. **Material:** in the hut window the third tab on the left (chest, *Required Resources*). In creative the small button on each line hands over the whole amount without you
   having it. *Building inventory is full*: wait until the builder has taken some, then press the rest.
6. **Requests:** a red mark over a worker's head means they are waiting for something: here first a shovel, a pickaxe if stone is in the way, or a thing that did not fit
   in before. Right-click the worker (the first click may only show what they say, then click again), envelope tab, *Fulfill*. In creative you do not need to have it.
7. When level 1 stands: *Build Options* again, now the button is called *Upgrade*. The list shows only what is new. Look for: nothing left over from level 1, nothing missing.

Single holes in the lawn come from tall grass or sunflowers that stood one block lower: the mod takes two-high plants for solid ground, in every style pack.
Fill them by hand, or cut tall plants first.

## Step 3: every building at level 5 (World A)
The quick way is the test town, a data pack that lays out every building along streets (270 x 200 blocks).
1. Put `usmb-test-town.zip` (from the folder `test town`) into the world's `datapacks\` folder without unpacking it, type `/reload`.
2. Go to a free flat spot and stay there for all of these:
   - `/function usmb:1_start` lays a lawn and the Town Hall and turns you towards it, 90 blocks away. Note where you stand (F3). Switch the build tool to *US Military
     Base*, right-click the Town Hall's hut block and found the colony. Come back to the same spot.
   - `/function usmb:2_claim {id:1}` claims the land.
   - `/function usmb:3_town5` lays every building at level 5. Takes about a minute.
   - `/function usmb:4_people {id:1}` brings 25 colonists. Run it again until the houses are full.
3. Walk or fly through. Look for: missing blocks, things facing the wrong way, floating pieces, dark rooms.

More than 25 colonists need research first: University, branch *Civilian* (*Outpost* 50, *Hamlet* 100, *Village* 150, *City* 250 on this server). In
creative mode each research finishes at once. These huts are for looking and living only; do not upgrade them, commands leave the wrong
file name in them. To try upgrades use the Build Tool as in step 2. `usmb:3_town1` to `3_town4` lay the lower levels on the same plots.

## Step 4: guards (World A, in the test town)
Barracks and its four towers, Archery, Combat Academy, Gatehouse. Look for: guards on patrol and on the towers, archers shooting at the targets, fighters hitting the
dummies. Normal: a gate guard leaves the gateway for a short walk now and then. The mod takes a guard who stands still for stuck, in every style pack.

## Step 5: below ground and fields (World A)
- **Mine:** go down with the miner. Look for: the miner uses the ladder, the first tunnels have lamps.
- **Simple Quarry:** place it, build a Mine if there is none, hire a *Quarrier* there and assign them to the Quarry.
- **Farm field and one plantation field:** right-click the scarecrow, choose the seeds.

## Step 6: the log
Claude does this one: `logs/latest.log`, searched for `structurize`, `minecolonies`, `Couldn't find structure`, `ERROR`.
- Good: `Registered structure pack: US Military Base`
- Harmless, only in the test town: `Error loading blueprint: US Military Base:./blueprints/...` with a `NoSuchFileException`. Huts placed by command know their file
  name without its ending; the mod notices it whenever it works out the colony ranking. Huts from the build tool do not have this.

## What some huts want from you
The mod does not do these by itself, in any style pack. The first one matters most: **without a menu nobody gets food, and after a day the whole
colony stops working** (seen in the test town).

| hut | what you do |
|---|---|
| **Dining Hall** | *Menu*: tick dishes, up to 5 per level. People in level 5 homes only touch filling food: bread is not enough; steak, cooked chicken and everything from the tab *Minecolonies Food* is |
| Nether Mine | *Menu* too: what the miner takes along. Loot from a trip is unpacked when the next trip is due, three days later |
| Apiary | *Get hive tool*, right-click each hive, then any other block to put the tool away; and tick *Flowers* (poppy, dandelion) |
| Composter's Hut | *Items to Compost*: tick what may go in |
| Enchanter's Tower | *Gather Targets*: pick workers to study |
| Sifter | *Minimum Stock* page: a mesh (a string mesh is enough) **and** something to sift: gravel, sand or dirt. Couriers bring it from then on |
| Workshops | *Teach Recipe*; they only work when something is ordered |
| Mine | a spruce sign for every level, or a Sawmill that knows the recipe |
| Quarry | hire a *Quarrier* in the Mine and assign them to the Quarry |

## Tips for the real base
- **Somebody hangs or stands still for good?** Right-click their hut block, *Recall Worker* (or Town Hall, citizens page, *Recall Citizen*). That puts them
  back beside the hut and they start again. Then tell Claude where it was.
- **Ladders that start one block up** are for you, colonists stay off them on purpose: jump on. They are at the Fuel Depot, Radar Station, Water Tower, Control
  Tower and Supply Ship, at the helipad of Hospital 5, the tower of the Archery and the training wall of the Combat Academy.
- **Gatehouse:** if a gate stands open after building, or its top row looks different, right-click it once.
- **How long it takes:** with all material at hand a new builder needs about 1 game day (20 minutes) for a Residence or Guard Tower at level 1, 2 for the
  Builder's Hut, 3 for the Warehouse, 7 for the Barracks and 30 for the Hangar. More builders share the orders. One Quarrier digs the simple pit in about
  25 days, the medium one in about 90.
- **Couriers:** one Courier's Hut for every 8 to 10 huts, and the Warehouse in the middle. In the test town 2 couriers for 76 huts left everybody waiting; a
  Warehouse can use up to 10 at level 5.
- **Warehouse:** the square with the yellow and black frame on the floor is the hatch for a storage network. Until you use it, it simply shows the ground
  below; over a hole or a cave put any block into it. To use it you need the two add-on mods, on the server and on every PC: `ADDONS.md` says which files and how. Then:
  the cable comes up through that square, the *Grid for Colonist* stands on top of it, and in the Warehouse window, tab *Network Storage*, press
  *Refresh* by day. Lead the cable straight down through two blocks and only then to the side: builders fill the layer right under the floor with earth.
- **Barracks:** turn it as you like, but do not mirror it. The mod does not mirror the four towers in it, so they would stand one block off.
- **Homes** close to work and a guard tower near each quarter keep colonists happy; that was all they complained about in the test town.
- **Guard tower next to the Nether Mine:** zombified piglins come through while the portal is open.
- A colony lives only while you are inside its land or close by.
- The server settings `spawn-npcs` and `spawn-animals` must be `true`.
- Raids are on by default, on average every 14 nights.
- **Taking a building down:** your pack has the mod Amendments. When a ceiling goes, the lamps on it fall and burn where they land, in every style pack.
  Set `falling_lanterns = "NO_FIRE"` in `config/amendments-common.toml` on the server first, or take the lamps down by hand. Upgrades are safe.
