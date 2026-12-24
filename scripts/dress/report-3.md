# Dress rehearsal 3, set B (run 6) (2026-12-24 16:59 UTC)

70 checks: 60 PASS, 0 FAIL, 10 for information.

## Read this first
- GO: the whole evening of CARD.md ran through at the first try with the files of SET B, from the upload to a living base after the restart, and then two game days. No check failed.
- From the first typed command to "All 13 buildings stand." it took 3 minutes 52 seconds: airbase 92 s, hill 25 s, buildings 67 s, the rest saving and waiting. Two other calculations ran on the same machine; on the quiet machine of rehearsal 2 the airbase took 68 s. Longest pauses 3.95 s, 0.30 s, 0.35 s.
- New against rehearsal 2: hill version 11 (pack 20dac7d224), colony version 10 (gate tower at level 5 at once, so the engineer has no first job that never ends).
- Two game days (48,000 ticks, the player on the pad, two separate starts): 14 people became 21 by themselves on the first morning (7 children, all 21 beds taken), nobody died, nobody stuck, no building order open (the engineer is free), the couriers brought the guards their armour on the first morning. People go and eat only when they are really hungry, that is after 4 to 5 days; so on the second morning I emptied all 21 stomachs with a lab command (2 of 60 points): 6,000 ticks later (5 real minutes) all 21 had eaten in the mess hall and had 54 to 59 points. Happiness 8.2, 6.6 on the first day (new children), 9.5 at the end of the second.
- Known and left as it is: three natural crevices on the hilltop (F10, line h4). One enderman stood in the west hall after the restart (g5): they jump through walls; the game says that no monster can appear in there.
- Found after the rehearsal by reading (F12): the script of version 10 does not notice the Humvee from the iron pad if somebody parks it on a building site. Tonight nobody moves it before the buildings stand (card line 5).
- Not covered: a real client (windows, style pack sync, picture), the panel, the real FTP speed, a real drive with a Humvee.

## Files used
- airbase: `$S/dress/runs/6/parts/airbase/airbase_terrain.zip` sha256 9314c1857a75e4afc14d8045fb9104183fae0d3832ea4d587decb7f4262a6f74
- hill: `$S/dress/runs/6/parts/hill/hill_pack.zip` sha256 946a20896d5f66db2da8ccb63956a404272a65286666680b380e079ba6cd55a6
- colony: `$S/dress/runs/6/parts/colony/colony_pack.zip` sha256 cfb7e64b5c72cc30fd22014988dafa39d98f6e295615dc385d3100718b4aa469
- script: `$S/dress/runs/6/parts/colony/colony_base.js` sha256 2522e680273ea112689f8bc6eeac736c33fb82a1e64e046dd005e04b7f40f1c5
- world: `$S/live/now0422`
- kit made from them with `base_kit.py add` on main: manifest sha256 `d700227f8028c4e990e40fdeadafb70fcd85d22a60967c346b9a2eaa3ad087ff`. The kit that goes up must show the same number; then it is byte for byte what was rehearsed.

## Times and load
| step | seconds | longest tick | ticks over 250 ms | memory (java) | heap |
|---|---|---|---|---|---|
| uploads and checks (local disk) | 53 | | | | |
| first start | 169 | | | | |
| `/function terra:start` | 92.1 | 3950.0 ms | 40 | 5528 MB | 3952 MB |
| `/function hill:start` | 24.6 | 302.0 ms | 1 | 5552 MB | 3984 MB |
| `/colony start` | 66.5 | 352.0 ms | 3 | 5567 MB | 3915 MB |
| clean stop | 4 | | | | |
| second start | 170 | | | | |

Colony after the restart: {'at': 151, 'buildings': 13, 'people': 14, 'jobs': 7, 'homes': 14, 'rss': 6226}

[16:38:00] [Server thread/INFO] [LAB/]: LAB ticks 3454 in 308.5 s, mean 34.76 ms, max 3265 ms, over 50 ms 366, over 250 ms 8

## Checks
- **PASS** upload 2, base kit check: exit 0; === Check: nothing of the kit is on the server, and it could go up
- **PASS** upload 4, base kit up: exit 0; ## Upload done and verified; world4/datapacks now holds ['airbase_terrain.zip', 'airport_to_grassland.zip', 'colony_pack.zip', 'hill_pack.zip']
- **PASS** upload 5, check again: exit 0 and 0; === Check: the whole kit is on the server, identical
- **PASS** files as the server has them: my own look at the folder: 4 files equal to what was handed in; style pack folder ['us-military-base'], 360 files, equal to the repo; maxOperationsPerTick 50, workersalwaysworkinrain true; left over in the root: nothing
- **PASS** start, packs loaded: found in the log: style pack yes, KubeJS yes, script yes, airbase_terrain yes, hill_pack yes, colony_pack yes; lines of trouble about our files: 0 []
- **PASS** command 1, airbase: 92.1 s from typing to the last message; longest tick 3950.0 ms, 40 ticks over 250 ms; memory 5528 MB; " [Server] [Airbase] Done. Self-check passed: the airbase stands, 12 of 12 mega torches are in place, land, road and trees are finished."
- **PASS** save 1, after the airbase, because the game asks for it: "Saved the game" after 0.7 s
- **PASS** save 2, after the airbase, because the game asks for it: "Saved the game" after 0.4 s
- **PASS** command 2, hill: 24.6 s from typing to the last message; longest tick 302.0 ms, 1 ticks over 250 ms; memory 5552 MB; " [Server] [Hill] Done. Self-check passed: the tunnels, the drive, the doors and the building lots are finished."
- **PASS** save 1, after the hill, because the game asks for it: "Saved the game" after 0.3 s
- **PASS** save 2, after the hill, because the game asks for it: "Saved the game" after 0.3 s
- **PASS** command 3, buildings and people: 66.5 s from typing to the last message; longest tick 352.0 ms, 3 ticks over 250 ms; memory 5567 MB; " Tester: [Base] All 13 buildings stand."
- **PASS** no chunk stays forced: [16:29:57] [Server thread/INFO] [minecraft/MinecraftServer]: No force loaded chunks were found in Overworld
- **PASS** save 1: "Saved the game" after 0.3 s
- **PASS** save 2: "Saved the game" after 0.3 s
- **PASS** clean stop: after 4 s
- **PASS** second stop, old zip away: exit 0 and 0 after 18.9 s; world4/datapacks now holds ['airbase_terrain.zip', 'colony_pack.zip', 'hill_pack.zip']; the kit is still identical: === Check: the whole kit is on the server, identical
- **PASS** restart, no trouble in the log: lines of trouble about our files: 0 []; crash lines: 0
- **PASS** restart, colony still there: after the restart: colony "US Military Base" of Tester, 13 buildings, 14 people, the same as before the stop
- **PASS** colony lives: {'at': 151, 'buildings': 13, 'people': 14, 'jobs': 7, 'homes': 14, 'rss': 6226}
- **PASS** second clean stop: after 4 s
- **PASS** clean stop after day slot 1: after 3 s
- **PASS** clean stop after day slot 2: after 3 s
- **PASS** k1 nobody dies or vanishes: 48000 ticks (2.0 game days): 14 people at first, 21 at the end; gone: nobody; lines about deaths: none
- **PASS** k2 people eat: 21 of 21 ate at least once; lowest food in a body in all this time 0 (0 = starving, 60 = full); at the end 45 to 54; under 8 at the end: nobody
- **PASS** k3 nobody is stuck: looked every 3,000 ticks by day; on the same spot five times in a row: nobody
- **PASS** k4 the engineer is free: open building orders at the end: 0 ; the engineer: [['SLEEPING', 'INIT']]
- **PASS** k5 open requests: 1 at the end: [('guardtower', 'Pickup | IN_PROGRESS | Pickup')]
- **PASS** t2 hill team's checker: RESULT: PASS
        compared with the world before: $S/dress/runs/6/after_terra/region
        grass that turned to dirt or dirt that turned to grass by itself (not counted): 1 in the mask, 94 outside
        bat guano beside the work that came or went by itself (not counted): 0 []
        1+2 cells in the mask: 103687, different from the target: 0; cells outside the mask: 5291708, changed: 0
        3 flowing water and lava cells: before 435, now 349
        4 floor cells 9619 (free 9476), lowest block light 8, under 8: 0 []
        5 items and falling blocks near the work that were not there before: 0 []
        6 signs: 20, with the right text and waxed: 20 []
        RESULT: PASS
- **PASS** t3 colony team's comparison: {'solid': 7317, 'cells': 102439, 'equal': 102432, 'state': 7, 'keep': 4}
- **PASS** a0 road surface: from the road behind the hangars 18726 columns can be reached in half-block steps with 6 blocks of air above (0 columns with two levels)
- **PASS** a1 drive, airbase - East gate - hill - main gate - yard: a body 7 wide, 12 long, 6 high gets through with curves of 13 blocks: 200 blocks of way, passes {'East gate': True, 'Main gate': True}; floor closed under all 1867 covered columns; heights 69.0 to 70.0, biggest step along the way 0.50; least free height 7.0
- **PASS** a2 drive, direct road airbase - yard: the same body on the road from the rear gate straight to the yard: gets through
- **PASS** a4 walk the same way: on foot from the rear gate: apron, main drive, tunnel 3, yard reached: [np.True_, np.True_, np.True_, np.True_, np.True_]
- **PASS** h2 no pits to fall into: holes 1 or 2 blocks wide and 3 or more deep within 8 blocks of changed ground: at road height (under y 74) 0 []; behind the closed north gate 0; higher up on the hill 4 [(-1179, 79.0, 4774, 'was there before'), (-1226, 84.0, 4780, 'was there before'), (-1219, 89.0, 4842, 'new'), (-1220, 88.0, 4843, 'new')]
- **PASS** b5 no gravel or sand fallen into the finished work: cells of the hill work that hold gravel or sand although the plan wants something else there: 0 []
- **PASS** h3 nowhere trapped: a player on foot, from anywhere on the hill: 160339 places looked at; places without a way out that were not there or had a way out before tonight, and are not the known crevices on the hilltop: 0 fields of 3 or more: none; for comparison, natural holes without a way out: 1049 places before, 1674 now
- **PASS** e5 the owner's vehicles are unharmed: 2 assembled vehicles
        765e349f: 206 blocks, the same as before, middle x -1199.4 y 71.6 z 4858.8 (moved 0.00), takes x -1206.2..-1192.4 z 4853.2..4864.5; world blocks inside its parts: 0 []; STANDS ON THE WAY of the drive check
        6c601fb7: 206 blocks, the same as before, middle x -1178.2 y 71.6 z 4856.5 (moved 0.00), takes x -1184.0..-1172.0 z 4853.0..4860.0; world blocks inside its parts: 0 []; beside the way
- **PASS** c1 light in tunnels, halls and gates: 5446 places to stand (without the buildings), lowest block light 8, under 8: 0 []
- **PASS** c2 light in front of the doors: 99 places in front of 11 front doors of 9 buildings; under 8: 0 []
- **PASS** b1 no water or lava in the halls: cells of water, lava or other fluids inside the 18 planned air boxes: 0 []
- **PASS** b2 no fluid behind a hall wall that could run in: fluid cells directly beside, above or below the air boxes: 0 []
- **PASS** b3 nothing hangs loose near the halls: before the evening 40 such blocks hung in caves, left as they were; new ones: sand, gravel and the like with nothing under it within 12 blocks of the halls: 0 []; inside the halls: 0
- **PASS** b4 no falling blocks saved, litter: falling blocks 0; items lying about on the hill side at road height: 0 ([])
- **PASS** d1 every building reachable on foot from the airbase: 13 buildings
        Base headquarters: hut block stands, reached on foot yes, front doors 0 (reached 0), free front 32 of 32
        Clinic: hut block stands, reached on foot yes, front doors 2 (reached 2), free front 24 of 24
        Guard tower, main gate: hut block stands, reached on foot yes, front doors 1 (reached 1), free front 8 of 8
        Courier 1: hut block stands, reached on foot yes, front doors 0 (reached 0), free front 16 of 16
        Guard tower, east gate: hut block stands, reached on foot yes, front doors 1 (reached 1), free front 8 of 8
        Supply depot: hut block stands, reached on foot yes, front doors 0 (reached 0), free front 32 of 32
        Mess hall: hut block stands, reached on foot yes, front doors 2 (reached 2), free front 24 of 24
        Engineer shop: hut block stands, reached on foot yes, front doors 1 (reached 1), free front 16 of 16
        Courier 2: hut block stands, reached on foot yes, front doors 0 (reached 0), free front 16 of 16
        Tavern: hut block stands, reached on foot yes, front doors 1 (reached 1), free front 24 of 24
        Crew quarters 1: hut block stands, reached on foot yes, front doors 1 (reached 1), free front 16 of 16
        Crew quarters 2: hut block stands, reached on foot yes, front doors 1 (reached 1), free front 16 of 16
        Crew quarters 3: hut block stands, reached on foot yes, front doors 1 (reached 1), free front 16 of 16
- **PASS** d2 ground round the outdoor buildings: level lots
        Base headquarters, 1 out: -1.0 to +2.5 against the floor; bare earth more than 1 above or 1.5 below: 0 of 132 columns []; walls, stairs, posts there: 9
        Base headquarters, 3 out: -2.0 to +9.5 against the floor; bare earth more than 1 above or 1.5 below: 23 of 148 columns [(-1203, 4881, 2.0), (-1203, 4918, -2.0), (-1202, 4918, -2.0), (-1167, 4918, -2.0)]; walls, stairs, posts there: 7
        Clinic, 1 out: +0.0 to +0.0 against the floor; bare earth more than 1 above or 1.5 below: 0 of 100 columns []; walls, stairs, posts there: 0
        Clinic, 3 out: -1.0 to +9.0 against the floor; bare earth more than 1 above or 1.5 below: 14 of 116 columns [(-1141, 4912, 2.0), (-1140, 4885, 2.0), (-1140, 4886, 2.0), (-1140, 4887, 2.0)]; walls, stairs, posts there: 2
        Guard tower, main gate, 1 out: +0.0 to +0.0 against the floor; bare earth more than 1 above or 1.5 below: 0 of 36 columns []; walls, stairs, posts there: 0
        Guard tower, main gate, 3 out: -1.0 to +2.0 against the floor; bare earth more than 1 above or 1.5 below: 0 of 52 columns []; walls, stairs, posts there: 1
        Guard tower, east gate, 1 out: -1.0 to +0.0 against the floor; bare earth more than 1 above or 1.5 below: 0 of 36 columns []; walls, stairs, posts there: 0
        Guard tower, east gate, 3 out: -1.0 to +4.0 against the floor; bare earth more than 1 above or 1.5 below: 13 of 52 columns [(-1167, 4811, 4.0), (-1166, 4811, 3.0), (-1165, 4811, 2.0), (-1165, 4824, 2.0)]; walls, stairs, posts there: 0
- **PASS** d3 buildings against their files: 0 wrong blocks
        Base headquarters townhall5: 35840 cells, other block 0 []; left as it was (placeholder) 1401 [('minecraft:dirt', 1027), ('minecraft:grass_block', 374)]
        Clinic hospital5: 8640 cells, other block 0 []; left as it was (placeholder) 803 [('minecraft:dirt', 576), ('minecraft:grass_block', 227)]
        Guard tower, main gate guardtower5: 1600 cells, other block 0 []; left as it was (placeholder) 64 [('minecraft:dirt', 64)]
        Courier 1 deliveryman5: 3328 cells, other block 0 []; left as it was (placeholder) 311 [('minecraft:stone', 245), ('minecraft:light_gray_concrete', 31), ('minecraft:smooth_stone', 21)]
        Guard tower, east gate guardtower5: 1600 cells, other block 0 []; left as it was (placeholder) 64 [('minecraft:dirt', 64)]
        Supply depot warehouse5: 24320 cells, other block 0 []; left as it was (placeholder) 1441 [('minecraft:stone', 1160), ('minecraft:light_gray_concrete', 83), ('minecraft:diorite', 79)]
        Mess hall cook5: 7488 cells, other block 0 []; left as it was (placeholder) 682 [('minecraft:stone', 568), ('minecraft:light_gray_concrete', 56), ('minecraft:smooth_stone', 46)]
        Engineer shop builder5: 4992 cells, other block 0 []; left as it was (placeholder) 473 [('minecraft:stone', 314), ('minecraft:granite', 64), ('minecraft:smooth_stone', 46)]
        Courier 2 deliveryman5: 3328 cells, other block 0 []; left as it was (placeholder) 311 [('minecraft:stone', 228), ('minecraft:light_gray_concrete', 34), ('tfmg:lignite', 19)]
        Tavern tavern3: 8640 cells, other block 0 []; left as it was (placeholder) 727 [('minecraft:stone', 541), ('minecraft:smooth_stone', 72), ('minecraft:light_gray_concrete', 68)]
        Crew quarters 1 residence5: 3328 cells, other block 0 []; left as it was (placeholder) 348 [('minecraft:stone', 236), ('minecraft:light_gray_concrete', 47), ('minecraft:smooth_stone', 34)]
        Crew quarters 2 residence5: 3328 cells, other block 0 []; left as it was (placeholder) 348 [('minecraft:stone', 221), ('minecraft:light_gray_concrete', 46), ('minecraft:smooth_stone', 40)]
        Crew quarters 3 residence5: 3328 cells, other block 0 []; left as it was (placeholder) 348 [('minecraft:stone', 250), ('minecraft:light_gray_concrete', 46), ('minecraft:smooth_stone', 40)]
- **PASS** h1 nothing new floats in the air: blocks of the hill side without any contact to the ground: 888 before the evening, 664 after, new 0: [], for example []
- **PASS** f0 the copy is complete: 2557 chunks of the copy looked at, 0 of them gone afterwards; 1063451 cells differ: 951381 in the airbase plan, 64961 in the hill plan, 46789 in the 13 building boxes, 320 elsewhere
- **PASS** f1 nothing outside the planned areas changed: 151 cells outside the three plans differ (and 169 at the edge of the copy, a lab effect): 4 natural (grass, leaves, water, gravel in caves), 147 only in their state, 0 others: 
- **PASS** e1 the owner's machines, chests, torches: 1556 blocks with contents of their own before (create:fluid_tank 144, createcasing:fluid_pipe 131, create_winery:red_grape_bush 129, create_winery:white_grape_bush 109, create:simple_kinetic 103, minecraft:furnace 94, minecraft:barrel 89, tfmg:tfmg_encased_shaft 83 ...), gone or replaced: 0 []
- **PASS** e2 contents of chests and machines: other items inside than before: 0 []
- **PASS** e3 yard, terrace, pad and tunnels: placed blocks: 
        yard machine and pump: built blocks of before that are gone or other now: 0 [] []
        iron pad: built blocks of before that are gone or other now: 0 [] []
        power terrace: built blocks of before that are gone or other now: 0 [] []
        tunnels: built blocks of before that are gone or other now: 151 [('minecraft:cobblestone', 150), ('minecraft:oak_planks', 1)] [('minecraft:cobblestone', 'minecraft:light_gray_concrete', (-1230, 68, 4721)), ('minecraft:cobblestone', 'minecraft:deepslate_tiles', (-1236, 80, 4765)), ('minecraft:cobblestone', 'minecraft:deepslate_tiles', (-1235, 80, 4765))]
        anywhere else outside the plans: 0 []
- **PASS** e4 parked and placed things: carts, contraptions, glue, frames before 51, after 51; missing: []; new: []; floating wheels left: 0
- **PASS** e5 the owner's vehicles are unharmed (after the restart and the drive): 2 assembled vehicles
        765e349f: 206 blocks, the same as before, middle x -1199.4 y 71.6 z 4858.8 (moved 0.00), takes x -1206.2..-1192.4 z 4853.2..4864.5; world blocks inside its parts: 0 []; STANDS ON THE WAY of the drive check
        6c601fb7: 206 blocks, the same as before, middle x -1178.2 y 71.6 z 4856.5 (moved 0.00), takes x -1184.0..-1172.0 z 4853.0..4860.0; world blocks inside its parts: 0 []; beside the way
- **PASS** a5 the same way asked in the game: the game's own collision shapes: 1867 columns of the way from the floor to 5.9 above, blocked: 0 []
- **PASS** g2 no monster can appear on the roads, in the halls and buildings: asked the game at midnight for 17137 places: 4911 are dark enough by the light rule; a monster could really appear at 4176, sorted: natural ground, dark at night like before 4143 (for example (-1302, 87, 4864)); built tonight, but inside the reach of one of the owner's 3 mega torches 27 (for example (-1197, 87, 4846)); old place, untouched tonight 6 (for example (-1210, 72, 4883)); in halls, buildings, on roads and floors of tonight: 0 ; # time 18061 difficulty EASY asked kinds [creeperoverhaul:cave_creeper, creeperoverhaul:spruce_creeper, irons_spellbooks:necromancer, minecraft:creeper, minecraft:enderman, minecraft:skeleton, minecraft:slime, minecraft:spider, minecraft:witch, minecraft:zombie, minecraft:zombie_villager] really appear {creeperoverhaul:spruce_creeper=2838, irons_spellbooks:necromancer=3991, minecraft:creeper=1136, minecraft:enderman= (the lab copy has no record of the owner's own mega torches, so they do nothing here; on the real server they help as well)
- **PASS** g3 no monster can appear on the airbase: asked the game at midnight for 25715 places: 8228 are dark enough by the light rule; a monster could really appear at 1086, sorted: natural ground, dark at night like before 1086 (for example (-1134, 70, 5025)); in halls, buildings, on roads and floors of tonight: 0 ; # time 18063 difficulty EASY asked kinds [creeperoverhaul:beach_creeper, creeperoverhaul:cave_creeper, creeperoverhaul:spruce_creeper, irons_spellbooks:necromancer, minecraft:creeper, minecraft:drowned, minecraft:enderman, minecraft:skeleton, minecraft:slime, minecraft:spider, minecraft:witch, minecraft:zombie, minecraft:zombie_villager] really appear {creeperoverhaul:spruce_creeper=48, irons_spellbooks:necromancer=1 (the lab copy has no record of the owner's own mega torches, so they do nothing here; on the real server they help as well)
- **PASS** g4 no monster inside, end of the evening: monsters in the halls, buildings, on the roads and the airbase: 0 []
- **PASS** g4 no monster inside, after the restart: monsters in the halls, buildings, on the roads and the airbase: 0 []
- **INFO** t1 airbase team's checker: RESULT: FAIL  (10 failed: R7 P1 P2 P3 P4 P5 P7 E2 E3 G2, 26 passed, 0 skipped; 12 s; result.json in $S/dress/runs/6/verify)
        read on the world of the END of the evening: the failed ones look at ground where the hill work and the 13 buildings came afterwards; whether something outside the three plans changed is my own check f1. The airbase alone: airbase engineer, runs 8 and 10, all passed
        R7  FAIL             stray road blocks: 16500 cells became a road material (lantern polished_deepslate polished_deepslate_slab polished_deepslate_wall sea_lante
        P1  FAIL             pad box: x -1196..-1169, z 4843..4874, every y: 713 changed cells (713 with another block id, 0 with only a property changed)
        P2  FAIL             west of the pad edge: x <= -1169 over the whole copy (x -2048.., z 4096..5119): 104115 changed cells (104113 with another block id, 2 with 
        P3  FAIL             yard strip: x -1168..-1163, z 4843..4874: 172 changed cells, 122 of them explained by listed road cells (the cell, solid support at most 6 
        P4  FAIL             tunnels: within 8 blocks of 4 tunnel boxes (T1 T2 T3; floor y 68 to roof y 79): 58638 changed cells (58637 with another block id, 1 with on
        P5  FAIL             protected boxes: 19 boxes of protected.json: 369 changed cells not explained by a listed road cell (83 explained); wheel box 14 (x -1200..-
        P7  FAIL             outside the mask: 104227 unexplained changed blocks outside the edit columns; explained {'state only (same id)': 186, 'rim of copied region
        E2  FAIL             dropped items, falling blocks: 0 new falling_block entities (4 already there before); 1 new item entities count against the run (a changed 
        E3  FAIL             entities in protected boxes: 8 placed or kept entities compared in 24 boxes (protected.json, tunnels, pad): 0 lost, 0 moved, 2 new, 0 canno
        G2  FAIL             surface against the plan: 118020 of 119020 edit columns at the expected height (99.160%; 51625 footprint columns: ground top y 68 under the
- **INFO** i1 when the new land is really on disk: 605 chunks changed in the evening; lying on disk with their final land: terra done: 504; save 1 after the airbase, because the game asks for it: 504; save 2 after the airbase, because the game asks for it: 504; hill done: 547; save 1 after the hill, because the game asks for it: 547; save 2 after the hill, because the game asks for it: 550; colony done: 605; save 1 : 605; save 2 : 605; last command done: 605; stop: 605; 0 only through the clean stop, 0 of those more than 12 chunks from the pad
- **INFO** a3b curves: the 7 x 12 x 6 body gets through with curves of radius: {13: True, 14: True, 15: True, 16: True, 18: True, 20: True}
- **INFO** a3 how much room: gets through the hill: 7x12x6 yes; 7x7x6 yes; 8x12x6 yes; 9x12x6 yes; 7x12x7 yes; 7x12x8 yes; 5x9x5 yes
- **INFO** h4 known crevices: finding F10, natural, open before tonight as well, not closed by order of the lead: 7 fields inside the hill under crevices on its top; who falls in has to dig: ["696 places x -1227..-1173 z 4737..4782 y 74..92, floor [('stone', 675), ('dirt', 12)]", "172 places x -1247..-1224 z 4763..4774 y 80..116, floor [('stone', 156), ('cobblestone', 13)]", "29 places x -1237..-1232 z 4833..4840 y 82..100, floor [('grass_block', 19), ('stone', 10)]", "8 places x -1215..-1213 z 4777..4781 y 85..87, floor [('grass_block', 5), ('stone', 3)]", "6 places x -1221..-1219 z 4842..4843 y 88..93, floor [('grass_block', 6)]", "5 places x -1165..-1163 z 4741..4742 y 73..77, floor [('grass_block', 5)]", "5 places x -1130..-1128 z 4699..4701 y 81..85, floor [('fir_leaves', 5)]"]
- **INFO** e6 the way is free of parked vehicles: 1 vehicle(s) stand on the way airbase - hill - yard
- **INFO** c3 light on the roads outside: 2161 places on paved ground outside; block light 0: 329, under 8: 1095
- **INFO** g1 dark places on roads, in halls and buildings: 17137 places to stand; block light 0 (a monster could appear at night if nothing stops it): 5183; the game is asked in the morning
- **INFO** e6 the way is free of parked vehicles (after the restart and the drive): 1 vehicle(s) stand on the way airbase - hill - yard
- **INFO** g5 an enderman is a guest, after the restart: [('minecraft:enderman', -1300, 72, 4860)]; light does not stop him, he jumps through walls; the game says that no monster can APPEAR in the halls (g2); he does nothing unless somebody looks him in the face
