# MineColonies style pack "US Military Base" (work in progress, started 2026-12-24)

Owner ask (2026-12-24): "can you make a minecolonies structure pack for US military base ... matching the theme of the airport you
designed earlier", then "I want to automate a lot of the base with minecolonies and make it feel like a living world, so having
compatibility for minecolonies is important", then "Swarm" (= fan the work out to helper agents, `.claude/skills/helpers`).
The airport = the `military_airbase` structure of the airbase job; a copy is `scripts/minecolonies/data/military_airbase.nbt`
(457 x 35 x 164, 69,762 blocks, all vanilla; sha256 ccf247c8b3866fd9d23e6b21a0995809d734b059647822a0f489cf7d7be861c8).

**Status (2026-12-24, 2 AM Pacific): tools built, two example buildings generated, design teams about to start. Nothing is on the
game server. Nothing goes there (pack or mods) without the owner's OK and a fresh G-Portal backup.**
Work happens in cloud session 01AJA3 on branch `claude/tfg-workers-handoff-xpnbzz`; the finished, lab-verified pack lands on
`main` in one commit. This file is the hand-over: a new session reads this, then `scripts/minecolonies/CONTRACT.md`.

## Target (read from the server pack itself, release `cus2-serverpack`, 13.9.0)
Minecraft 1.21.1, NeoForge 21.1.268, Java 21. Jars in the pack: `minecolonies-1.1.1368-1.21.1.jar`,
`structurize-1.0.832-1.21.1.jar`, `blockui-1.0.209-1.21.1.jar`, `domum-ornamentum-1.0.231-main.jar`,
`multipiston-1.2.58-1.21.1.jar` (+ `towntalk-1.2.0.jar`); Refined Storage 2.0.9, AE2 19.2.20, Create 6.0.10 are in the pack too.
`config/structurize-server.toml`: `allowPlayerSchematics = true`, `ignoreSchematicsFromJar = false`.

## The pack
- Name **US Military Base** (the name is the pack's key inside colony data: never rename it), folder `usmilitarybase`,
  `pack.json` version 1 (bump on every update: clients re-download when the number differs), mods `structurize` + `minecolonies`.
- **Install = server only:** copy the folder `usmilitarybase/` into `<server root>/blueprints/`. Structurize sends it to
  every player at login. Log line to look for: `Registered structure pack: US Military Base`.
- Vanilla blocks + MineColonies' own functional blocks only (no Domum Ornamentum): cheap for builders, nothing to retexture.
- 49 hut buildings (all levels: 5, tavern and gatehouse 3), mine/quarry pieces, supply camp + ship, fields, fences, roads and the
  airbase's own buildings as decorations (hangar, control tower, motor pool, barracks, fuel farm, bunkers, helipad, gate ...).
  What each hut is on this base: `python3 scripts/minecolonies/program.py`.

## How it is made (all in `scripts/minecolonies/`)
| file | what |
|---|---|
| `CONTRACT.md` | the rules every building follows (ids, coordinates, levels, look, checks). Read first. |
| `program.py` | every hut: base name, folder, levels, name on the base, shape, sizes, idea; prints what is missing |
| `briefs.py` | the ten design teams and the brief each helper gets |
| `kit.py` | the airbase look as parts: palette, walls, windows, roofs, furniture, and whole shells (`hut_shell` barracks hut, `block_shell` flat-roof block, `shed_shell` arched hangar shed, `bays_shell` motor-pool bays, `bunker_shell`, `tech_shell` white + red band, `tank`, `yard` fenced compound) |
| `canvas.py` | block canvas with the 1.21.1 registry (unknown id or property raises), neighbour-dependent states (`connect`) |
| `export.py` | canvas(es) -> `.blueprint` files: shared box for all levels, upgrade clean-up, hut block entity, tags |
| `build_pack.py` | builds the whole pack folder from `buildings/*.py` (`python3 build_pack.py <out> [--only a,b]`) |
| `validate.py` | offline checks of a built pack (structure, support, reachability, light, per-hut requirements, level series) |
| `labtest.py` | the same pack on a real NeoForge server with the colony mods (loads, places, upgrades, reads back) |
| `bpview.py`, `airbase.py` | text plans/sections of any blueprint / of the airbase; `airbase.crop` cuts decoration pieces |
| `icons.py` | original 16x16 category icons and the pack image |
| `nbtio.py`, `bpio.py` | NBT and blueprint reader/writer (151 official blueprints rebuilt identically) |
| `buildings/*.py` | one file per building; `residence.py` and `guardtower.py` are the worked examples |
| `data/` | the airbase template, the block registries, per-hut requirements |

Research the code rests on (decompiled from the exact jars, every fact with file:line): `docs/minecolonies/R1-mechanics.md`
(levels and names, hut block entity, placement semantics, pack UI, fixed paths, test hooks), `docs/minecolonies/R2-buildings.md`
(what each hut needs), `docs/minecolonies/R3-compat-addons.md` (the two addons).

## Facts that decide the design (details and evidence in R1)
- Levels are files `<folder>/<base><N>.blueprint`; the level is read from the LAST character of the hut's `schematicName`, which
  must equal the file base name; no other digit in the name. Every level 1..max must exist or the Build button is hidden.
- The hut block is the blueprint's anchor; its block entity needs only `blueprintDataProvider` {schematicName, corner1, corner2,
  posTagMap}. Block-entity id `minecolonies:colonybuilding`, except warehouse (`minecolonies:warehouse`) and enchanter
  (`minecolonies:enchanter`).
- The builder places the exact block state, never moves or re-places the hut block, clears `air` cells, keeps the world at
  `structurize:blocksubstitution`, fills holes at `structurize:blocksolidsubstitution`. Items inside containers become building
  costs: containers stay empty (the supply camp is the one exception).
- Without a `groundlevel` tag the layer under the hut block is the ground surface: our floor/pavement layer is y = 0 and hut blocks
  stand on y = 1.
- A colony can only be STARTED with this pack if it has `decorations/supplies/supplycamp.blueprint` / `supplyship.blueprint`
  carrying the town hall block. Miner shaft pieces fall back to the pack "Minecolonies Original" when a pack has none.

## The two addons the owner asked about (full report: docs/minecolonies/R3-compat-addons.md)
- "Compatibility addon for MineColonies" (CurseForge 1006214) + mandatory "Tweaks addon for MineColonies" (975812); not on
  Modrinth; needed on server AND every client.
- **Not the newest files.** Newest (3.63 / 3.37) need MineColonies >= 1.1.1446 and will not load on 1.1.1368. The pair that fits:
  `MineColonies_Compatibility-1.21.1-3.60.jar` (file 9255068, sha1 31da491c423c1a47181906bd5f5463e7fc33cae0) +
  `MineColonies_Tweaks-1.21.1-3.33.jar` (file 8600087, sha1 1b65bef2848d6f13e8d785f34a76e4113284d08e).
- Network crafting through the Warehouse only works for Warehouses built after the addon is installed; plain courier access to
  the storage network also works for older ones. The link block is placed by hand inside the Warehouse: our Supply Depot keeps a
  marked free cell and a cable route for it at every level.
- Known risk on 3.60: with Polymorph (in the pack) the Chef's Farmer's Delight cutting-board screen crashes the client (fixed
  only in a version that needs a newer MineColonies). Boot test in the lab: in progress. Owner decision: pending.

## Lab
NeoForge 21.1.268 server with the five colony jars and a small harness mod (console commands `lab ...`: load every blueprint of
a pack, place/upgrade a building with a fake player, let a real builder build it, dump what the colony registered, read blocks
back, check every placed state against what the game would compute). Lives in the session scratchpad (not in the repo); how to
rebuild it: `docs/minecolonies/LAB.md` (written when the harness is final).

## Done / next
- [x] format + mechanics research (R1), addon research (R3)
- [x] generator, kit with all airbase shapes, validator, pack builder, icons, viewers
- [x] examples: Crew Quarters (residence, 5 levels), Guard Tower (5 levels); 12 airbase pieces + 9 base decorations
- [ ] building requirements research (R2) -> `data/requirements.json`, racks in the kit
- [ ] lab harness final -> `labtest.py`; picture renderer final
- [ ] ten design teams build the other 47 huts + special pieces (briefs: `python3 briefs.py <team>`)
- [ ] merge, full lab run, pictures for the owner, install notes, land on `main`
- [ ] owner: go/no-go for the live install; yes/no on the two addons
