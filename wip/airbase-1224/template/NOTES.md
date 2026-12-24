# template helper notes (resume here after a restart)
Goal: pre-rotated copy of military_airbase.nbt (164 x 35 x 457) placed with rotation none at -1132 69 4600; prove identical to original + clockwise_90.
Folders: $S/template (work), $S/lab-template (lab server), /home/user/wt-template (branch feat/airbase-template off origin/main b64306e).
## Log
- 08:2x UTC start. worktree made. No lock held. Nothing run in the lab yet.
- 08:27 nbt_typed.py written; selftest PASS: structure (2,516,027 bytes) + all 1024 chunks of fresh r.-3.9.mca byte-identical after parse+dump.
- Original: root keys size[457,35,164], entities (0, elem Compound), blocks 69,762 (ALL only pos+state: NO block has nbt), palette 66 (all vanilla), DataVersion 3955.
  Block-entity blocks in it (no nbt, game creates empty ones): barrels 56, chests 6, bed halves 60, blast furnaces 2, lecterns 3 = 127 expected in the world.
  Layers 33,34 empty. Layer 0 = 51,625 plain full cubes (concrete, grass_block, smooth_stone, stone_bricks, planks, froglights, sea_lantern, andesite).
- Fresh world at the site +-2 chunks: highest non-air y = 113; all chunks minecraft:full, DataVersion 3955 -> open air above ~115.
- Lab folder made ($S/lab-template), world = 4 fresh regions + level.dat, datapack airbase_tpl.zip (original structure, sha256 ccf247c8...).
- PLAN heights: G1 original cw90 on dirt floor y119 -> 120..154 (cycle 1); G2 pre-rotated on dirt floor y159 -> 160..194 (cycle 2);
  S1 SOURCE original cw90 open air 200..234 (cycle 1); B pre-rotated none open air 240..274 (cycle 2); X expected-fail original cw90 at y 280 without far sea (cycle 2).
- cycle1.sh written ($S/template/cycle1.sh, log cycle1.log).
- 08:32-08:37 CYCLE 1 done (log cycle1.log, console copy c1/out.txt, region snapshot c1/region). Lock released 08:37:29.
  Console: forceload Marked 176+154 (target, chunks -71..-61 x 287..316) and 165+154 (far sea check box, chunks -60..-32 x 287..297);
  fills 32636+32636+9676 dirt at y119; `Loaded template "terra:military_airbase" at -969, 200, 4600` (08:35:24, SOURCE S1 open air);
  `Loaded template "terra:military_airbase" at -969, 120, 4600` (08:36:33, G1 on dirt; sent BY HAND because cycle1.sh waited for the wrong
  reply text: the game says "Loaded template", not "Placed/Generated"); far probe Test passed; forceload remove all; clean stop (saved cleanly).
  The script result says FAILED only because of that pattern; I ended its wait with a `say` line. Both placements are in the snapshot.
- 08:38 CAPTURE + PROOF A PASS (capture_template.py on c1/region, box -1132 200 4600 size 164 35 457): 69,762 blocks = original, same block id at
  the rotated cell for 69,762 of 69,762, 0 other non-air cells, 330 chunks all minecraft:full DataVersion 3955, layout equals the original.
  127 block entities in the world box, all empty defaults (56 barrel {Items:[]}, 6 chest {Items:[]}, 60 bed, 3 lectern, 2 blast_furnace zeros).
  The original has NO nbt on any block -> the pre-rotated file carries none either (--nbt original), so the game takes the same path.
  Rule cross-check: 69,736 blocks equal the standard clockwise rule; 26 differ = neighbour updates by the game (16 iron_bars, 8 deepslate walls
  gained north=low, 2 spruce fences gained south=true).
  File: $S/template/military_airbase_rot.nbt (first capture; sha256 in proofA.json).
- 08:39 S1 (open air) vs G1 (on dirt floor), both original cw90: IDENTICAL, 0 of 2,623,180 cells differ, 127/127 block entities same (cmp_S1_G1.json).
- NEXT: cycle 2 = only target area force-loaded; X1 original cw90 at y280 must fail "not loaded"; B = rot none at y240; G2 = rot on dirt floor y159 -> y160.
- 08:39-08:43 CYCLE 2 done, result OK, lock released 08:43:09 (cycle2.log). Only 330 target chunks forced; far probes Test failed; X1/X2 original cw90 refused 'That position is not loaded'; B 'Loaded template "terra:military_airbase_rot" at -1132, 240, 4600' (with none); G2 at y160 (rotation left out). Next: bash post2.sh (snapshot c2 + comparisons).
- 08:44 PROOF B (post2.sh on c2 snapshot): NOT 100 %: S1 vs B: 2,623,173 of 2,623,180 cells identical, 7 differ, all polished_deepslate_wall
  north=low (original cw90) vs north=tall (pre-rotated capture); 127/127 block entities identical. G1 vs G2: the same 7. S1/G1 unchanged between
  cycle 1 and 2 (stable). Reports: proofB_S1_B.txt/json, ground_G1_G2.*, air_ground_S1_G2.*, stable_S1.*, stable_G1.*.
  Likely cause: the wall side height depends on the block ABOVE at the moment of the wall's update; the capture already holds the settled
  state of the block above, the original holds the unsettled one. Checking; plan: variant R = pure game rotation of the original states
  (no neighbour settling baked in) so the game repeats exactly what it does with the original.
