<!-- Written 2026-12-24 by a helper of the base lead session. Read from the code of the exact jars; nothing in here was run in a game yet. -->
# Can commands place FINISHED colony huts? (read from the code, nothing was run)

OWNER = the owner's player name.

Jars: structurize-1.0.832-1.21.1.jar (sha256 b6ede763..79ce), minecolonies-1.1.1368-1.21.1.jar (sha256 c3a2542a..9f9b), NeoForge 21.1.268, Minecraft 1.21.1,
kubejs 2101.7.2-build.381; the live server's log of 23 Dec shows the same versions.
PROVEN = the deciding bytecode was read by me; ASSUMED = not. Quotes such as `23 ifne 37` are bytecode offsets.

## Plain answer
1. YES per building: `/structurize paste <x> <y> <z> "US Military Base" "craftsmanship/storage/warehouse5" R90 true OWNER` places one finished, registered hut at the level in the file name; no op, no materials, no research, no builder.
2. ONLY PARTLY as one command: all these lines can run from one datapack function (one hut every few seconds, he may even play in survival), but no command FOUNDS the colony. After the town hall is pasted, the owner must right-click it once and press "Sign Covenant and Found Colony".
3. That last click can probably be scripted too: KubeJS is already on the server and its rules allow the two calls the button makes. Never tried; the lab has to show it.
4. He must be online, in the overworld, colony owner or officer. Before founding by hand he must select "US Military Base" in his build tool ("Switch Pack"), or the colony gets a random style.
5. Every paste overwrites its whole box without asking, undo is weak, and it all happens in one server tick: backup first, one hut every 5 seconds. The style pack was not on the live server in its last log (start 23 Dec 22:38): it needs the upload and one restart.

## 1. The commands (question 1)

### 1.1 `/structurize paste` : the only command that places a building
Class `com.ldtteam.structurize.commands.PasteCommand`, registered by `EntryPoint.register` from `RegisterCommandsEvent`.

    /structurize paste <pos> <pack> <path> [<rotation_mirror> [<pretty> [<player>]]]

| Argument | Type in the code | Example | Meaning |
|---|---|---|---|
| pos | `BlockPosArgument`, read by `getSpawnablePos` | `100 69 -40` | Where the HUT BLOCK (the anchor) goes, not a corner of the box. Only the technical world limits are tested (`isInSpawnableBounds`), no loaded chunk is needed (the claim lookup calls `getChunkAt`, which loads it). |
| pack | `StringArgumentType.string()` | `"US Military Base"` | The `name` in pack.json. Quote it (spaces). Written with dots instead of spaces it also works: `US.Military.Base`. |
| path | `StringArgumentType.string()` | `"fundamentals/townhall5"` | Path in the pack WITHOUT `.blueprint` (the command adds it). Quote it (slashes). `fundamentals.townhall5` also works. Case matters. |
| rotation_mirror | NeoForge `EnumArgument` of `RotationMirror` | `R90` | `NONE`, `R90` (clockwise), `R180`, `R270`, `MIR_NONE`, `MIR_R90`, `MIR_R180`, `MIR_R270`. Default NONE. |
| pretty | `BoolArgumentType.bool()` | `true` | true = "as if constructed by a builder". Default true. MUST be true for huts, see 2.1. |
| player | `GameProfileArgument` | `OWNER` | In whose name. Default: the player who typed it. Must be ONLINE. |

- PROVEN, permission level: NONE. `build()` has no `requires`, and a scan of every class of the jar finds no `hasPermission` and no `requires` string at all. Op is not needed.
- PROVEN, creative mode: only tested when the SOURCE of the command is a player.
  `7 getEntity; 10 instanceof Player; 13 ifeq 37; 17 getPlayerOrException; 20 isCreative; 23 ifne 37; 27 ldc "com.structurize.command.paste.no.perm" ... 35 iconst_0; 36 ireturn`
  = a player in survival gets the raw text `com.structurize.command.paste.no.perm`; a source without a player (console, command block, scheduled function) skips the test. The player NAMED in the last argument is never tested for creative.
- PROVEN, a player is needed: `39 instanceof ServerPlayer; 42 ifne 56; 46 ldc "com.structurize.command.playernotfound"` ("Couldn't find player to save the scan!") and return 0. By name: `116 getPlayerList; 121 GameProfile.getId; 124 PlayerList.getPlayer(UUID)` = he must be logged in. That is the "needs a logged-in player" note of the other session, confirmed.
- PROVEN, other refusals: `224 StructurePacks.hasPack` false -> "The specified pack does not exist"; `255 getBlueprint` null -> "The specified blueprint does not exist". Success: "Paste successfully triggered", returns 1.
- PROVEN, order: `344 setup(...) ifne 349, else return 0` happens at once (hut block, building, level 1, claim); the blocks are only QUEUED: `410 Manager.addToQueue(new PlaceStructureOperation(...))` and appear in the next world tick.
- PROVEN, claim: tested by MineColonies in `setup`, see 2.5. Only the chunk of the hut block counts, not the box.

### 1.2 Other Structurize commands
`scan` (saves a region), `updateSchematicPack`, `DO`, `updateschematics` (single player only: `CommandSelection.INTEGRATED`), and `pasteFolder <pos> <pack> <folder> ...`: pastes a whole folder side by side on plots of 16 to 128 blocks (default 34). Do not use `pasteFolder` for the base: the SOURCE must be a creative player, positions are automatic, and it hands the FOLDER to the hut as its path, so later upgrades would not find their file. PROVEN.

### 1.3 MineColonies (`/minecolonies` and `/mc`)
PROVEN: no command places a hut, finishes one or changes a building's level. All 51 command classes were listed from the jar: `citizens` (info, kill, list, modify, reload, spawnNew, teleport, trackPath, walk), `colony` (addOfficer, canSpawnRaiders, setowner, claim, chunkstatus, info, printStats, raidhistory, resetStats, delete, export, list, loadAllColoniesFromBackup, loadBackup, raid, reclaimchunks, setAbandoned, setDeleteable, setRank, claiminfo, teleport, requestsystem-reset...), `kill ...`, backup, ranks, help, home, prune-world-now, resetsupplies, forceunloadchunks, whereami, whoami.
A scan of every class for callers of `setBuildingLevel` finds only: the hut block itself, SurvivalHandler, AbstractSchematicProvider, BuildingGateHouse, DirectPlaceMessage and the builder's AI. Callers of `createColony`: only the colony manager and `CreateColonyMessage` (the button in the town hall window).
Permission types (PROVEN, `checkPreCondition`): `IMCOPCommand` = `hasPermission(4)` or a player on the op list; `IMCColonyOfficerCommand` = the same or an officer of the colony; `IMCCommand` = any player.
Useful afterwards: `/mc citizens spawnNew <colony id>` (op) adds one citizen; `/mc colony claim <colony id> <range 0 to 10> <true|false>` (op, typed by a player) claims the chunks round the place where he stands.
Not usable: the item component `minecolonies:hut` {level, pastable} on a hut item. In the code its paste branch builds a wrong file path and an empty blueprint, so nothing would be placed (PROVEN by reading, `SurvivalHandler.handle`).

## 2. What a creative paste does with a hut (question 2)

### 2.1 `pretty` must be true
PROVEN, `AbstractBlockHut.setup`: `25 (pretty) ifne 37; 29 ServerPlayer.isCreative; 32 ifeq 37; 35 iconst_1; 36 ireturn` = with pretty false and a creative player it returns at once: the blocks come, but NO building is registered. In the build tool that is the button "Schematic Paste"; the right one is "Constructed".

### 2.2 Building object and level
PROVEN. Step A, at once (`setup`): `85 destroyBlock(pos,true); 93 setBlockAndUpdate; 117 onBlockPlacedByBuildTool` (stores rotation, pack name and path in the hut block, then `setPlacedBy` -> `RegisteredStructureManager.addNewBuilding`), then `setStructurePack`, `setBlueprintPath`, level 1, `setRotationMirror`, `onUpgradeComplete`.
Step B, when the blocks are placed: `CreativeBuildingStructureHandler.triggerSuccess` at the hut block: `39 contains("blueprintDataProvider"); 161 setDeconstructed; 170 readSchematicDataFromNBT` -> `AbstractSchematicProvider.upgradeBuildingLevelToSchematicData`:
`73 getSchematicName ... 89 substring(length-1); 92 Integer.parseInt` = THE LEVEL IS THE LAST CHARACTER OF THE NAME STORED INSIDE THE FILE (`blueprintDataProvider.schematicName` of the hut block), not the file name;
`102 ifle 228` (0 = nothing); `110 if_icmpgt 120` higher than now, or `114 isDeconstructed` (just set) -> go on; `125 if_icmpgt 228` higher than the building's maximum = nothing; `214 setBuildingLevel(level); 220 onUpgradeComplete(null, level)`.
CHECKED in the owner's pack (336 files read): 266 are hut files; the stored name equals the file name and the corners are right in all of them (0 mismatches). So `warehouse5` gives a level-5 warehouse, `builder1` a level-1 builder's hut. Pasting another level of the same hut on the same spot later sets the level of that file, up or down.

### 2.3 Marked as built? Anything missing against a builder's work?
PROVEN: yes, built. A builder's finished job ends in the same method (`AbstractWorkOrder.onCompleted` -> `readSchematicDataFromNBT` -> `upgradeBuildingLevelToSchematicData`). Beds, racks, furnaces, seats and so on register block by block with the same call as in the builder's handler: `CreativeBuildingStructureHandler 218 building.registerBlockPosition(state, pos, world)`; the position tags (work places, seats, stalls, patrol points) sit in the hut block's data and are read in step B. Rotation turns corners and tags too.
Missing after a paste (nothing that works): the "building built" statistics, the event log entry, the advancement, the builder's experience, waypoints, `BuildingConstructionModEvent`.
Tavern (3 levels), guard towers, hospital beds, warehouse racks: nothing special, they register through the same path. ASSUMED only in the sense that it was read, not run.

### 2.4 The border
PROVEN: it grows: `AbstractBuilding.onUpgradeComplete` -> `ChunkDataHelper.claimBuildingChunks`, radius by level, plus every chunk of the building's box (limit `maxColonySize` 20 chunks from the centre). One chat line per building ("All land within %d chunks of %s has been claimed."). The number of possible citizens is recalculated.

### 2.5 Outside the claim, or no colony yet
PROVEN, `AbstractBlockHut.canPaste`: the colony is looked up at the hut block's chunk in the PLAYER's dimension (he must be in the same dimension as the paste).
- No colony there: `21 blockHutTownHall; 24 if_acmpne 29; 27 iconst_1` = only a town hall is allowed. Any other hut: refused, nothing is placed, the command returns 0, the player reads "You need to place a Town Hall first!" (he owns no colony) or "You cannot place a building outside of your colony! ..." (he owns one).
- Colony there: needs the right PLACE_HUTS (owner and officers; an op in creative always passes, `Permissions.hasPermission 42 hasPermissions; 49 isCreative`). A second town hall is refused ("This colony already has a Town Hall placed at: ..."), so is a second tavern.
- NOT tested: the rest of the box, other buildings in the way, research, items in the pack, level of the town hall.
- Only the town hall and the tavern have placing rules of their own (all hut block classes checked). Decorations of the pack (roads, fences, walls, parade ground) are no huts: the same command places them anywhere, with or without a colony.

### 2.6 THE TOWN HALL: a paste does not found the colony
PROVEN: with no building found, `165 ifnonnull 207; 173 blockHutTownHall; 176 if_acmpeq 387; 387 iconst_1` = the town hall's blocks are placed and its block stores pack, path, name, corners and tags, but there is no colony. A player must right-click it: `BlockHutTownHall.useItemOn` -> `GetColonyInfoMessage` -> window "Settlement Covenant" with a name field and the button "Sign Covenant and Found Colony" -> `CreateColonyMessage`: `460 createColony(level, pos, player, name, pack); 480 addNewBuilding(te)`. `addNewBuilding` runs step B again (`51 upgradeBuildingLevelToSchematicData`), so a pasted level-5 town hall counts as level 5 from the first second. Claim at the start: 9 x 9 chunks (initialColonySize 4).
Refused when: another colony owns or is too near the place (minColonyDistance 8), the player already owns a colony (then a window offers to delete or abandon the old one), nearer to the world spawn than `mindistancefromworldspawn` (0 here) or farther than `maxdistancefromworldspawn` (30000 here).
TRAP, PROVEN: the button does not send the pasted pack but the pack that is SELECTED in the owner's build tool: `WindowTownHallColonyManage.onCreate: 133 getstatic StructurePacks.selectedPack; 136 getName`, and the server writes it into the town hall: `90 (reactivate) ifeq 106; 170 getStructurePack(packName); 173 te.setStructurePack`. After every login the client selects a RANDOM pack (`ClientStructurePackLoader.onServerSyncAttempt` -> `ensureSelectedPack: 56 Constants.rand; 65 nextInt`). So right before pressing the button the owner must open the build tool, press "Switch Pack" and select "US Military Base", else the town hall and the colony style belong to some other pack and later repairs would rebuild it in that style.
Also PROVEN: a town hall cannot be pasted a second time once the colony exists (2.5), so choose its level before founding. Its 6 racks and 2 beds are not registered at founding (the building did not exist while the blocks were placed); one repair by a builder fixes that; a script could also register them (the same call `registerBlockPosition` for every block of the box).

### 2.7 Child buildings: the barracks towers
PROVEN: the files barracks1..5 hold 1, 2, 3, 4, 4 tower huts, stored as `barrackstower0`. They are registered with the barracks as UNBUILT level-0 towers (`HutPlacementHandler`, `BuildingBarracks.registerBlockPosition: 69 towers ... addBarracks`), and their space (6,528 cells) is left as it is. So a pasted barracks has no towers yet: paste `military/barrackstower<N>` on each tower hut. For a barracks pasted with rotation NONE and its hut block at X Y Z (read from the files):

| Tower | Position | Rotation |
|---|---|---|
| 1 (from level 1) | X-7 Y Z-13 | NONE |
| 2 (from level 2) | X+19 Y Z-10 | R90 |
| 3 (from level 3) | X+16 Y Z+16 | R180 |
| 4 (from level 4) | X-10 Y Z+13 | R270 |

For a turned barracks turn offsets and rotations with it: R90 maps (dx, dz) to (-dz, dx) and adds R90 to each tower. Re-pasting on an existing tower hut keeps the building object (`addNewBuilding: 16 containsKey; 19 ifne 309`), so the link to the barracks stays.

## 3. From a datapack function (question 3)

- PROVEN, typing `/function ...` needs permission 2 (op). `FunctionCommand.modifySenderForExecution: 1 withSuppressedOutput; 4 iconst_2; 5 withMaximumPermission(2)`; `withMaximumPermission: 2 permissionLevel; 5 if_icmpgt 12` = raises to 2, never lowers. The ENTITY stays: inside a typed function the source is still the owner, so the creative test of 1.1 applies.
- PROVEN, after `schedule function` the player is gone: `FunctionCallback.handle` runs it with `ServerFunctionManager.getGameLoopSender: createCommandSourceStack; iconst_2; withPermission; withSuppressedOutput`: no entity, overworld, permission 2, silent. So: the creative test is skipped (works while he plays in survival), but the long form with `true OWNER` is required, and he must be online, in the overworld and owner or officer of the colony (2.5 uses HIS dimension).
- PROVEN, permission: paste asks for none, so `function-permission-level` (2) does not matter.
- PROVEN, loading: functions are parsed when the datapack loads; the mod's commands are already in the dispatcher then (`Commands.<init>` fires the register event before the function library reads the files). None of the six arguments needs a registry. A line that does not parse makes only THAT function file fail ("Failed to load function ..."), the others load. So put paste lines in files of their own: if Structurize were ever missing, the terrain functions would still load.
- PROVEN, silent: inside functions neither "Paste successfully triggered" nor the command's own errors are shown. Read the return value: `execute store result score s01 terra_huts run structurize paste ...` gives 1 = accepted, 0 = refused. MineColonies' own refusals (2.5) do reach his chat.
- 1 comes back BEFORE the blocks stand; they follow in the next tick or ticks.

Ready pattern (1.21 folder name `function`, one file per building, never run):

    # data/terra/function/huts/s01.mcfunction : repeats itself every 5 s until the game accepts the paste, then goes on
    scoreboard players set s01 terra_huts 0
    execute store result score s01 terra_huts run structurize paste 100 69 -40 "US Military Base" "fundamentals/builder5" NONE true OWNER
    execute if score s01 terra_huts matches 0 run schedule function terra:huts/s01 100t
    execute if score s01 terra_huts matches 1 run schedule function terra:huts/s02 100t

    # data/terra/function/huts/start.mcfunction : typed by the owner
    scoreboard objectives add terra_huts dummy
    schedule function terra:huts/s01 1t

(coordinates are examples.) Order the steps from the town hall outwards, because every finished hut pushes the border.

## 4. Upgrades and repairs afterwards (question 4)

PROVEN: a pasted level N can be upgraded to N + 1 or repaired by the colony's own builder. `WorkOrderBuilding.create` takes the building's pack name, its path with the last character replaced by the wanted level, and the rotation stored in the hut block. The paste stores all three (`onBlockPlacedByBuildTool`: rotation, pack, path; the building the same). The usual rules apply: a builder's hut of at least the target level, he picks jobs up by himself only within 100 blocks.
- The style pack must stay on the server under the same `name` and with the same folders, otherwise the next level is not found.
- Research is not asked when pasting, but it is asked when UPGRADING a locked hut ("Build a University and research this hut to unlock it!"). Pasting at the top level avoids that. Repairs need no research.
- PROVEN difference to the build tool: the command stores the path WITHOUT `.blueprint`. Harmless for huts (one log line "Error loading blueprint" per paste). NOT harmless for QUARRIES: the quarrier searches for `1.blueprint` in the path to find the pit file (`shaft1.blueprint`), does not find it and would take the yard file for the pit. Place `simplequarry1` and `mediumquarry1` with the build tool (section 7), not by command.

## 5. The ground, blocks, undo, freeze (question 5)

- PROVEN, no "clear everything first". Five passes over the whole box: 0 solid blocks, 1 less solid ones, 2 water in the box is removed, 3 everything else INCLUDING AIR, 4 entities. In pass 3 an air cell of the file deletes the world block there, without drops, and removes non-living things (item frames, minecarts, not dropped items) in that cell. The result: the whole box ends up exactly as in the file, also the empty top layers. Hall roofs, pipes, cables and machines inside the box are gone. Vanilla chests spill their contents on the floor (`ChestBlock.onRemove -> Containers.dropContentsOnDestroy`), other blocks do what their own mod decides; nothing is saved.
- PROVEN, no protection of any kind: no claim, distance, owner or "is something there" test for the box.
- Placeholders with pretty = true (PROVEN): `blocksubstitution` = keep what is there; `blocksolidsubstitution` (the hidden foundation layer) = keep a good solid block, else the natural ground block of the place or dirt; `blockfluidsubstitution` = water. With pretty = false the brown/blue placeholder blocks themselves would stand there.
- Entities: the mechanism exists; the owner's 336 files contain none.
- Undo (PROVEN): no command. Only a window in creative mode: Shape Tool or Scan Tool -> button "Open Un-Redo Window" -> left arrow. It lists the last 49 operations of that player (`maxCachedChanges` 50, `66 if_icmplt` removes the last at 50), in memory only: gone after a restart. Pastes run by a scheduled function count as the owner's. The hut block is set before the recording starts, so after an undo the hut block and the registered building remain: break the hut block by hand. A backup of the world is the real undo.
- FREEZE. PROVEN: `Manager.onWorldTick: 11 iload_1; 12 iinc; 33 maxOperationsPerTick; 36 if_icmpgt 96 ... 55 apply` runs up to 1001 operations per tick, and each `apply` places up to `getStepsPerCall` = the same setting = 1000 cells. So by default up to about 1,000,000 cells per tick: one hut, or a whole queue of huts, is placed inside ONE server tick. A 32 x 40 x 19 warehouse is 24,320 cells (4,878 real blocks, 124 racks), a town hall 35,840, all huts of the pack at their top level together 414,336.
  How long that takes is NOT knowable from the code. ASSUMED: a hiccup of a second or so for one big hut, many seconds for the whole list at once. The live server already had one 38.8 s stall on 23 Dec (log 23:12:53, cause not read) and the usual watchdog limit is 60 s.
  Cure 1 (enough): one hut per scheduled step, 5 seconds apart. Cure 2 (PROVEN by the same lines): set `maxOperationsPerTick = 50` in `config/structurize-server.toml` for that evening: at most 51 x 50 = 2,550 cells per tick, so the town hall spreads over roughly 15 to 60 ticks. The setting is used by the paste, undo and area tools only, not by the builders. ASSUMED: the change is picked up without a restart; safest is to set it before the restart that loads the style pack.

## 6. Where the server finds the style pack (question 6)

- PROVEN, `ServerStructurePackLoader.onServerStarting`, once per server start: every mod jar's `blueprints/<mod>/*`, every folder in `<server>/blueprints/`, and `<server>/blueprints/clients/<player id>/*`. Put the folder that holds `pack.json` directly into `<server>/blueprints/` (e.g. `<server>/blueprints/us-military-base/pack.json`); the folder's name does not matter.
- The command wants the `name` from pack.json: `US Military Base`. The file needs `pack-format` 1 and all `mods` present: both true. Proof in the log: `Registered structure pack: US Military Base`.
- LIVE SERVER, read in the last fetched log (23 Dec, start 22:38): 23 packs registered, US Military Base is NOT among them. Folder upload and one restart are still to do.
- PROVEN: the server sends missing packs to every client at login (this one is 0.62 MB zipped); players install nothing. A client replaces its copy only when `version` in pack.json changes, so raise the version (now "1") with every change of the pack. A pack that lies only on the owner's PC is uploaded under a private name with his player id in it and cannot be named in a command.
- Path strings (case matters, no extension): `fundamentals/{townhall,builder,residence,residencealt,cook,hospital,lumberjack,miner}1..5`, `fundamentals/tavern1..3`, `craftsmanship/storage/{warehouse,deliveryman}1..5`, `craftsmanship/carpentry/{sawmill,fletcher}`, `craftsmanship/masonry/{crusher,sifter,stonemason,stonesmeltery}`, `craftsmanship/metallurgy/{blacksmith,mechanic,smeltery}`, `craftsmanship/luxury/{alchemist,baker,concretemixer,dyer,glassblower,kitchen}`, `agriculture/horticulture/{farmer,plantation,composter,florist}`, `agriculture/husbandry/{cowboy,shepherd,swineherder,chickenherder,rabbithutch,beekeeper,fisherman,stable}`, `education/{school,library,university}`, `military/{guardtower,barracks,barrackstower,archery,combatacademy}1..5`, `military/gatehouse1..3`, `mystic/{enchanter,graveyard,mysticalsite,netherworker}`.
- Height for `pos` y, CHECKED in all hut files (marker `groundlevel` is one block under the hut block in every one of them, boat house, mine and quarry yards included): hut block y = floor block y + 1.
- Fields: plantation fields and scarecrow fields register when their block is placed (`setPlacedBy` -> `addBuildingExtension`). Not certain: a plantation field counts its working spots at that very moment; if the plants are placed later in the same paste the log says "does not have ANY VALID tagged working positions". Check in the lab.

## 7. By hand in creative mode (question 7)

PROVEN from the client classes and the language files. Op is NOT needed for the tool; the only test is creative mode (`updatePlacementOptions: 32 LocalPlayer.isCreative; 35 ifeq 90`). Op (level 2) is needed once for `/gamemode creative`.

Once per login:
1. `/gamemode creative`. Take the "Build Tool" (creative tab "Structurize", or `/give @s structurize:sceptergold`).
2. Right-click any block with it. Top left button "Switch Pack" -> under "US Military Base" press "Select". (Repeat after every login: the game picks a random pack until you do, see 2.6.)

For each hut:
3. Right-click the TOP of a floor block, at the spot where the hut block should stand. The see-through preview appears with its floor ONE BLOCK ABOVE the block you clicked (`useOn: clickedPos.relative(face)`, then `getGroundAnchorOffset` = 1). For a floor level with the ground press the minus button of the arrow pad once.
4. Bottom row of icons: folder (hover shows Fundamentals, Craftsmanship, Military ...), in Craftsmanship and Agriculture one sub-folder more, then the hut ("Warehouse", "Builder's Hut" ...), then on the left "Level: 5".
5. Arrow pad on the right: the two round arrows turn it, the four arrows move it, plus and minus raise and lower it. ESC hides the window so you can look; right-click brings it back.
6. Green check mark -> a list of three: "Schematic Paste", "Constructed", "Assign to Builder". Press "Constructed". It stands at once, finished and registered.
   "Schematic Paste" = blocks only, NO building in the colony. "Assign to Builder" = the normal way with builder and materials.
7. The window stays open (pressing again pastes again). Red X closes it.

That is about eight clicks per hut; ASSUMED one to two minutes each with aiming, so a morning for 50 huts, against one typed line for the function. The town hall placed this way still needs the button "Sign Covenant and Found Colony" (2.6). Undo: 5.

## 8. Limits, the script route, the lab plan (question 8)

### 8.1 What cannot be known without running it
Time per paste and the length of the freeze; whether every block of the owner's 336 files loads in this pack (they were never opened by a game); whether beds, work places and couriers behave after the paste; whether plantation fields find their spots; whether the client's window shows what the code says; the live server's own settings files (read here: the lab copy's).
Also true after a perfect paste: only 4 people come by themselves, the colony is capped at 25 until research (`maxCitizensFromResearch 17 bipush 25`). A finished town with 4 people is mostly empty; `/mc citizens spawnNew <id>` (op) adds people one by one. Raids count finished buildings (each level-5 building adds 10: `5 + level*level/5`) but scale with people present against people possible (`Math.min(1, citizens / max)`), so they grow with the population.

### 8.2 Can a server without players run it?
PROVEN: not from the console alone (1.1: "Couldn't find player to save the scan!"), and naming a player who is not logged in fails the same way. A fake player works in code if the command runs with HIM as the source: `instanceof ServerPlayer` is true for NeoForge's `FakePlayer`, and MineColonies accepts one as owner (`setOwner` only needs name and id; it logs "Adding fakeplayer as subscriber: this should not happen" and goes on). `FakePlayer.displayClientMessage` is empty, so refusal texts are invisible: read return values and results.
Tool for that: KubeJS 2101.7.2 is in the pack and runs server scripts, also on the live server (its log: "Loaded 1/1 KubeJS server scripts"). Its class filter allows `com.minecolonies`, `net.minecraft` and `net.neoforged.neoforge` (`ClassFilter.isAllowed0`: everything not denied is allowed; `kubejs.classfilter.txt` denies neither), and a script can add an op command with `ServerEvents.basicCommand(name, ...)`. `/kubejs eval` is no way in: it is only registered outside production (`879 FMLLoader.isProduction; 882 ifne 921`).

### 8.3 Consequence: the founding click can be scripted too
What the button does on the server is two calls: `IColonyManager.createColony(level, pos, player, name, pack)` and `getServerBuildingManager().addNewBuilding(townHallBlockEntity, level)`. A KubeJS server script can make the same two calls for the owner, with the right pack name, so without the trap of 2.6. Then one typed command could do everything: paste the town hall, found, paste the rest. ALLOWED BY THE CODE (class filter, method signatures, `checkcast ServerPlayer` satisfied by the real player); NOT RUN, so ASSUMED to work until the lab has done it.

### 8.4 Lab script (never run; for a private lab folder only)

    // <lab>/kubejs/server_scripts/hut_lab.js      console: hut_lab paste 100 -60 100 fundamentals/townhall5 NONE | hut_lab found 100 -60 100 | hut_lab list
    const FakePlayerFactory = Java.loadClass('net.neoforged.neoforge.common.util.FakePlayerFactory')
    const GameProfile = Java.loadClass('com.mojang.authlib.GameProfile')
    const UUID = Java.loadClass('java.util.UUID')
    const GameType = Java.loadClass('net.minecraft.world.level.GameType')
    const BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
    const IColonyManager = Java.loadClass('com.minecolonies.api.colony.IColonyManager')
    const PACK = 'US Military Base'
    ServerEvents.basicCommand('hut_lab', event => {
      const level = event.level, a = String(event.input).split(' '), mgr = IColonyManager.getInstance()
      const p = FakePlayerFactory.get(level, new GameProfile(UUID.fromString('00000000-0000-4000-8000-000000000001'), 'LabOwner'))
      p.setGameMode(GameType.CREATIVE)
      if (a[0] == 'paste') {
        level.getServer().getCommands().performPrefixedCommand(p.createCommandSourceStack().withPermission(4),
          `structurize paste ${a[1]} ${a[2]} ${a[3]} "${PACK}" "${a[4]}" ${a[5]} true`)
      } else if (a[0] == 'found') {
        const pos = new BlockPos(parseInt(a[1]), parseInt(a[2]), parseInt(a[3]))
        const colony = mgr.createColony(level, pos, p, 'Lab Base', PACK)
        colony.getServerBuildingManager().addNewBuilding(level.getBlockEntity(pos), level)
      } else {
        mgr.getColonies(level).forEach(c => {
          console.info('colony ' + c.getID() + ' ' + c.getName() + ' max people ' + c.getCitizenManager().getMaxCitizens())
          c.getServerBuildingManager().getBuildings().values().forEach(b => console.info(b.getBuildingDisplayName() + ' ' + b.getPosition().toShortString()
            + ' level ' + b.getBuildingLevel() + ' built ' + b.isBuilt() + ' racks ' + b.getContainers().size() + ' ' + b.getStructurePack() + ' ' + b.getBlueprintPath()))
        })
      }
    })

(Another session planned a lab-only mod for the same purpose; either will do.)

### 8.5 Lab test plan
Setup: private lab folder (mklab.sh, lock as in LAB.md), flat world, pack folder in `<lab>/blueprints/us-military-base/`, the script above, the datapack with two paste function files (one correct, one with a wrong word).

| # | Do | Read back | Pass |
|---|---|---|---|
| 1 | Boot | out.txt | `Registered structure pack: US Military Base`; KubeJS server scripts 2/2, 0 errors; "Failed to load function" for the wrong file only |
| 2 | Console: `structurize paste 100 -60 100 "US Military Base" "fundamentals/townhall5" NONE true OWNER` | answer | refused (unknown or not logged-in player): the limit is as described |
| 3 | `hut_lab paste ... fundamentals/builder5 NONE` before any colony | block at the spot | nothing placed |
| 4 | `hut_lab paste ... fundamentals/townhall5 NONE`, 10 s, `data get block <pos>` | block data | schematicName townhall5, pack US Military Base, path fundamentals/townhall5 |
| 5 | `hut_lab found <pos>`, `hut_lab list` | log | "New Colony Id: 1", Town Hall level 5, built true |
| 6 | One each: builder5, residence5, warehouse5 (turned R90), hospital5, guardtower5, tavern3, barracks5 plus its 4 towers, plantation5 and one field, then all 52 types | `hut_lab list` | every one at the level of its file, built true, racks: warehouse 124, right people number (residence 5 each) |
| 7 | A hut far outside the claim | block, list | nothing placed; the same spot works after a neighbour pushed the border |
| 8 | After each paste: `tick query`, and "Can't keep up" lines; once with maxOperationsPerTick 1000, once 50; then 10 huts queued at once | log | no tick over 2 s with one hut per 5 s; record the 1000 / queued numbers |
| 9 | A function file with the short form (no name), run with the fake player as source; then the scheduled chain with the name | score, list | first: 1 and the hut stands; second: 0, tried again every 5 s, no errors (nobody is logged in) |
| 10 | Stop cleanly, compare every pasted box with its file (python, region files), start again, `hut_lab list` | counts | 0 wrong blocks except placeholder cells; same buildings and levels after the restart; no errors with "minecolonies" or "structurize" in the log |

NOT testable there: the by-name form with a real logged-in player, his windows and the pack selection, chat messages, the live server's speed and its real terrain. So on the live server start with ONE small hut (residence) at the edge, look at it, then run the chain.

## 9. Recommended order for the owner
0. Backup. Pack folder into `<server>/blueprints/`, optional `maxOperationsPerTick = 50`, one restart, log line checked.
1. `/function terra:huts/townhall` (one paste at its final level; it cannot be pasted again later).
2. Either the scripted founding (8.3) or by hand: Build Tool -> "Switch Pack" -> "US Military Base" -> "Select" -> red X -> right-click the town hall block -> name -> "Sign Covenant and Found Colony".
3. `/function terra:huts/start`: one hut every 5 s from the town hall outwards, he stays online in the overworld. About 5 minutes for 50 huts. A hut that is refused (0) is tried again until the border has reached it; if it never does: stand there and `/mc colony claim 1 2 true` (op; claims the chunks round the player, 2 = 5 x 5).
4. Barracks towers after the barracks (2.7), tavern at level 3 at once (a second paste of a tavern is refused), quarries with the build tool (section 4).
5. Builders, couriers and guards are then hired in the hut windows as usual.
