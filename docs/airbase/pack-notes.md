# pack helper notes (airbase terrain datapack) - keep current
Started 2026-12-24 08:00 UTC. Brief: harden + prove $S/terra/airbase_terrain.zip (R1..R12). Branch feat/airbase-terrain, worktree /home/user/wt-airbase.
## State
- 08:00 read gen2.py, helper scripts, LAB.md. $S/fresh/READY already exists (copy 23:52:56 PT). hv/region = 23:31 copy (wide.* built from it).
- labsrv/world = result of the lead's zip on hv/region (not yet inspected).
## Findings (newest last)
- 08:10 FIRST RUN INSPECTED (lab0 = lead's zip on hv/region): **the template was NOT placed** (0 schematic blocks in the world; 13 megatorches stand on bare slab).
  Cause (read from the server jar, PlaceCommand.placeTemplate bytecode): `checkLoaded(level, ChunkPos(pos), ChunkPos(pos.offset(template.getSize())))`
  uses the UNROTATED size (457,35,164) -> needs chunks x -61..-32, z 287..297 loaded (x -976..-497, z 4592..4767), far east of the forceloaded area.
  In a function the failure ("That position is not loaded") is silent. Fix: forceload that box too (or it never places).
- lab0 also removed 2 smokers + 2 farmersdelight cutting boards (BE at -1107..-1115, 66..67, 4888..4889, under the slab) via the junk pass; and 2 stale
  create:analog_lever block entities at -1175/-1176 69 4856 (block there is AIR in the input copy: the game drops them at chunk load, logged before the function ran).
- lab0: 227 changed cells outside edit columns, all natural->natural (107 columns at z>=5104 rim: ore/stone features regenerated; 6 columns z 4880..4896).
- Random ticks (leaf decay, grass spread) need a player within 128 blocks (ServerChunkCache.tickChunks) -> none in the lab. Do not rely on leaf decay.
- 08:20 scope narrowed by the lead: no own verifier (use $S/verify/airbase_verify.py when it exists), no road redesign (route from JSON), no pictures (R12).
  Keep: generator, R3 R4 R6 R7 R9 R10 R11, all lab cycles, commit generator + zip. Also write $S/terra/placement.json each run.
- Audit list received (protected.json in /home/user/wt-audit/docs/airbase/, 19 boxes) + lead's 7 items. Freeze zone (1): columns x -1172..-1148, z 4833..4879.
  Provisional P clips it at (-1150,4838)/(-1155,4827): told the lead (SendMessage main).
- Torchmaster (jar read): megatorch = EntityBlockingLightBlock (plain Block, no block entity, no canSurvive); onPlace registers in the level registry
  (saved in world/data/torchmaster_lights_minecraft_overworld.dat). Dump command: `torchmaster torchdump` (logs "Torches in dimension", "  name @ pos").
- New megatorch layout checked against the schematic: all 12 on grass with nothing above. World: x -1028 z 4632+56k (8), x -1127 z 4744..4912 (4), y 70.
- Schematic: 457x35x164, 69,762 blocks, all vanilla ids, no block NBT, no entities. Layer 0 covers the whole footprint (51,625 columns).
- wide.* rebuilt from $S/fresh/region at 08:08 (old one kept as terra/v/wide_hv.*).
- Slab interior (fresh): grass 70, dirt 66..69, stone below with embedded kelp/sea grass (earlier pack left plants), floating ores y 71..81 at x -1162..-1125 z 4712..4800.
- Megatorches in fresh copy: (-1236,69,4738), (-1234,69,4857), (-1237,85,4946). (-1167,72,4830) no longer exists.
- Lab run 1 had NO entities in the world (boot2.sh copies region only): copy entities too from now on.
- 08:35 lead decisions: template baseline = forceload the unrotated check box (switchable via placement.json "template" entry: id, pos, rotation,
  forceload boxes, file); owner wants the floating wheels removed (another helper), keep freeze zone (1) until a fresh copy shows them gone, derive entity
  zones from the entity files at generation time; verify suite = $S/verify/airbase_verify.py (reads plan keys edit,H,F,dr,RH,box; pack tag junk; one
  `place template ... clockwise_90`); snapshot each cycle to $S/runs/<n>/; report longest tick (use `tick query` P99 = max of last 100 ticks, TickCommand).
- Verify run-1 defects to fix: shell over water/air (13,380 + 1,435 columns), surface off plan 796 cols, 164 plants within 5 of footprint,
  13 item drops (plants popped), 12 gravel/water swaps outside mask at x -937..-936 (unsupported natural gravel next to changed cells),
  38 air cells beside water at south rim, junk fill too wide (restrict to ruin box + id list).
- DESIGN of the rework (gen2.py): whitelist tags old/open/wet/lplant/wplant (explicit natural ids present in the modified volume), junk only inside
  the ruin box + exposed carved pumpkins by exact cell, protected = anything else (CEIL map: highest built/void/protected y within margin; a column is
  edited only if its lowest changed y >= CEIL+4), order: junk -> plants -> clear top-down -> stone core/wet -> dirt -> sand/gravel -> grass -> road
  -> biomes -> template (retry) -> torches/lamps -> plants (guarded) -> self-check `say` line; done-marker in command storage terra:airbase.
  Rim rule: a rim column whose change would touch unsupported outside sand/gravel, or let water in/out, is dropped from edit (iterated).
- lootr:item_frame entity at (-1107,66,4889) inside the buried ruin: keep a 3x3x3 pocket around placed-type entities untouched (else it pops and drops loot).
- 08:45 LEAD: hill road DROPPED. Road = routes.json option "yard": explicit cells [x, z, y_top, block, kind]; until the file exists generate with NO road.
  Wheels: owner removes them (2 kill commands, run them first in every lab cycle); generator assumes offroad:borehead_contraption_entity removed
  (--removed-entities) but reports how many the copy still holds. Road cells at x >= -1162 allowed inside the pad freeze zone; x -1168..-1163 only if
  placement.json "yard_strip_ok": true. West blend narrow; assert >= 8 blocks from the tunnel boxes ($S/tunnels/tunnels.json).
- Facts found while reworking: natural cave mouth at the slab's west edge x -1166..-1163, z 4738..4743 (open from y 79 down to y 22; big natural cave
  under the west part of the slab at y 41..65) -> boundary heights use a pit-filled ground (closing, radius 3) so the new terrain does not funnel into it.
  farmersdelight:wild_onions etc. are natural wild crops (were freezing with margin 8) -> natural plant list. East of the fence the natural sea bed is
  y 35 only 31 blocks away -> rim cone slope 2 per block (1:1 would leave a 2-block apron).
- gen2.py structure (v2, 08:30): classes -> CEIL map (protected top per column, with margins) -> surface H (lead's model + general boundary + cone clip)
  -> build_plan (A codes) -> iterate dropping columns (clearance, rim hazards) -> boxes -> commands -> functions (start/wait/pN/tpl/post/vN/fin).

# RESTART 2026-12-24 09:00 UTC (new helper "pack"; decisions D1..D10 of the restart brief override the older lines above)
## State (keep current)
- 09:05 committed the predecessor's mid-rework generator + notes as a checkpoint (feat/airbase-terrain ae983ca, pushed).
- 09:55 gen2.py REWRITTEN and complete (predecessor's version kept as gen2_pred.py). `cd $S/terra && python3 gen2.py` (22 s) writes
  airbase_terrain.zip, plan2.npz, placement.json, gen_report.json. No lab cycle run yet with it.
## Design of gen2.py (v3)
- Mask = box columns (x -1162..-938, z 4570..5104) + the listed road cells in the yard strip x -1168..-1163. Hill corridor gone.
  Hard asserts: nothing at x <= -1169, nothing in the pad box, strip = only road cells + the 10 listed support blocks, nearest
  changed column 29 blocks from a tunnel box (assert > 8).
- Road = routes.json option "yard" (454 cells, 438 columns, 66 in the strip): cells placed by `fill <cell> <block> replace #terra:old`,
  6 cells of air above each (natural blocks only), support under them (strip: only support_needed). Kerbs get a flush VERGE (ground at the
  road's own block level, a bottom slab counts half a block lower; next to the yard it steps down to the yard level), then 1:1 banks.
  The 8-block freeze strip beside the pad (x -1162..-1157, z 4837..4880, 264 columns) is opened only within 3 columns of the road for
  those banks (lead agreed 09:35).
- Template = pre-rotated structure (lead decision 09:30): $S/template/final/placement.json, proof IDENTICAL, sha256 checked by the generator;
  `place template terra:military_airbase_rot -1132 69 4600 none`; retried up to 15 times (40 t apart) until a probe block stands; skipped
  when the probe already stands (a second run never re-places it). Fallback (original + clockwise_90 + far forceload): `--template none`.
- Footprint rule (lead decision 09:40): every cell at y >= 69 in a footprint column is air before the place step (slab grass/dirt, floating
  ore bits, 48 ruin cells + 1 pumpkin lantern by exact cells); outside the footprint a flat apron at y 69 for 4 columns.
- Protection: explicit natural whitelist tags (old / open / lplant / loose) built from the ids present in the cells that change;
  junk = exact cells only (ruin pieces at y 69..72: spruce_stairs 41, oak_planks 3, dark_oak_fence 3, oak_fence 1; carved pumpkins 3).
  Nothing else non-natural is ever replaced (fills are `replace #terra:<tag>`). Trees / leaf piles / wild crops / reed count as
  natural vegetation: no freeze, never replaced (none stands inside the box).
- Ruin: proven world-generated (identical block for block in seed-regenerated terrain $S/terra/x/pristine.*: planks 23/23, stairs 41/41,
  smokers 2/2, cutting boards 2/2 ...). Its buried part (y <= 68, incl. 2 smokers, 2 cutting boards, the lootr item frame) is NOT touched.
- Simulation before writing (simulate()): final block classes of mask + ring; hazards seen from each changed cell: water beside open
  air, loose sand/gravel beside a change, plant on a changed block, mushroom beside a change, lichen losing its wall, lava beside new
  water/air, water plant losing its footing. Remedies: plug (stone), stone for loose gravel (5 cells), plant removed first (5 cells);
  at the rim: a slab column stops its cut at the sensitive level (4 columns) or the column is left alone (2 columns).
- Order of the run: start (forceload chunk by chunk, remembering which ones it marked) -> wait (all 525 chunks loaded) -> a0 (junk,
  plants, loose gravel) -> b* (everything that becomes solid: core under new land) -> c* (per 32 x 32 tile: clear, water, soil, sand /
  gravel on a stone foot, grass) -> road -> bio* -> tpl -> post (12 megatorches, only into air) -> v* (trees, grass; once per world)
  -> fin (self-check `say`, done marker, release only the chunks it marked). 3 ticks between functions; budget 40,000 changed
  cells per function.
- Numbers of the current plan: edit 120,288 columns; 921k changed cells; 28,778 commands in 93 functions; 258 trees, 261 grass patches,
  45 sea plants; steps > 3 between edited columns 0 (max 3); rim: mean 1.4, 44 of 1,560 pairs over 3 (steep natural shore NW and S, the
  natural cave mouth at x -1163 z 4740 = 35, pit north of the yard causeway).
## Facts found (new)
- The box holds NO tree parts and only 4 land-plant ids (short_grass, BOP barley, toadstool, sprout); the old pack left kelp / sea grass
  embedded in the slab's stone and pumpkins in its dirt.
- Pumpkin lanterns are world-generated: 12 of 12 carved pumpkins and 2 of 2 jack o lanterns of the box that lie in pristine-covered
  columns are at the same place in the seed-regenerated terrain (feature randomness differs slightly elsewhere: 46 of 58 window-wide).
- A NEW addition is coming (lead 09:45): base door + door road; routes.json will gain options.door / options.combined (+ keep_clear
  boxes). Until options.combined exists use "yard"; x -1162..-1139, z 4776..4850 is provisional.
## for verify (what the suite should know; I do not edit the suite)
- plan2.npz keys: H (top solid block y per column; road full cell = its y, bottom slab = y - 1 (its support), lamp = base y; footprint 68),
  edit, F, box, N0, freeze, road (road columns incl. kerbs and lamps), lamp, verge, bank, same, changed, lowest; RH = surface height of
  road cells (y + 1, or y + 0.5 on a bottom slab; 0 elsewhere); dr = 0 on road cells, > 4 elsewhere (the old centre-line meaning is gone).
- Junk tag ids are only changed at exact cells (51): ruin pieces at y >= 69 inside the footprint and 3 carved pumpkins.
- Embedded sea plants / pumpkins below the surface inside the old slab are left as they are (below N0, not hollows of this pack).

## Lab cycles (newest last)
- CYCLE 1 (09:42..09:46 UTC, pack 20fca65628, route "yard", pre-rotated template): run 29 s start -> "Done. Self-check passed"; verify suite
  FAIL: 32 pass / 3 fail (P8, E2, G2) / 1 skipped (R9). Longest tick 5.5 s (the start function marking 525 chunks at once); building
  ticks 0.3..0.65 s; template placement about 1.3 s. Template from a FUNCTION at y 69 on the prepared ground: 69,762 of 69,762, states
  right, 26 joining cells = the game's own, 127 block entities. Snapshot $S/runs/1 (world, zip, plan, placement, routes, verify, console).
  * G2: 13 footprint columns at the gate (x -1132, z 4837..4849) were marked "verge" (H 69) in plan2.npz; world right. FIXED: verge excludes F.
  * P8: 5 farmland blocks of the buried ruin (y 64) turned to dirt: the pack had filled the air pocket above them (dirt under the
    airbase). FIXED: under the footprint only cells above the highest solid run of 3 (at or below y 68) are filled; pockets stay.
  * E2: 16 items from the pack: natural gravel hanging over water in the old sea strip fell when a NEIGHBOURING TILE changed (it is
    woken 2 ticks after the neighbour's fill, its own tile comes 3+ ticks later), kelp on it broke. FIXED: every sand / gravel block
    that hangs over nothing today (also stacked on one) and is changed or touches a changed cell is turned to stone in step a0
    (222 cells). 4 items are NOT the pack: porkchop = a pig that sits inside the slab's dirt at y 67 with Health 2 in the copy
    (buried by the earlier pack; it dies as soon as its chunk loads); 2 glow ink + 1 essence = 2 glow squid at y -45 that die in
    every lab load (wheels helper saw the same with no pack).
  * Own comparison (x/cmp_pred.py: lab world against the generator's predicted block of every cell of the plan volume, 10.7 M cells):
    450 cells differed outside airbase and new plants: 256 grass -> dirt under new tree trunks (the tree feature does that), 176
    buried kelp stems -> kelp tips (the block above them changed), 8 water cells of a flooded buried cave drained (flowing water
    whose source was filled; under 4+ solid blocks), 5 farmland, 4 buried barley, 1 gravel. Fixed: kelp (whole buried stem replaced
    by stone when the block above it changes, 1,118 cells), barley (buried plant under a new block is filled), farmland, gravel.
  * torchmaster torchdump prints nothing in this version (pictures helper: FilteredLightManager.getEntries() is empty); the
    registry is world/data/torchmaster_lights_minecraft_overworld.dat.
- 09:55 route switched to option "combined" (routes.json version 3, door rows 4778..4797): 1,448 cells in 1,420 columns, 31 keep-clear
  boxes, 7 lamp posts, 1 jack o lantern to remove first (-1149 72 4828: junk by exact cell). Generator: verge flush with the
  kerbs, behind it the land may rise 3:1 (was 1:1) so the hill stands as a face round the apron notch; where two limits cross, heights go
  from one fixed side to the other in proportion to the distances; columns whose step to a neighbour is 3 or more get bare stone
  (47 columns). Asserts: every keep-clear box lies over edited columns, ground below it, nothing non-natural inside.
- Other changes for cycle 2: forceload in batches of 70 chunks (functions l0..l7, 10 ticks apart); 25,000 changed cells per step;
  placement.json carries route.option / route.version / route.file_sha256; routes.json is copied beside the zip.
- CYCLE 2 (10:02..10:07 UTC, pack 7264362931, route "combined" v3, fixes of cycle 1): run 31 s; verify suite 35 PASS / 1 FAIL (E2) / 0 skipped.
  E2 = ONE item, the porkchop of the pig the earlier pack buried: in the copy it stands ALIVE in a 1-high pocket (Pos -1127.78 67.0
  5060.49, Health 2, a toadstool cell with dirt above); it dies when the pack turns the pocket to dirt. The suite explains such a drop
  only within about 4 blocks of the mob's old place; this time the porkchop lay 4.7 away (cycle 1: 1.6). Lead: leave the pig.
  My own drops are at ZERO (0 gravel, 0 kelp, 0 falling blocks). x/cmp_pred.py: 253 of 10.4 M cells differ from the prediction outside
  airbase and new plants: 239 grass -> dirt under new tree trunks, 14 water cells of the buried flooded cave at x -971..-962, y 47,
  z 4649..4659 ran dry. Ticks: 2.7 s once at the first batch of 70 chunks (the other 7 batches <= 0.45 s), building 0.2..0.6 s per
  step, 1.9 s once at the end (airbase placement or the 300-feature tree step). Snapshot $S/runs/2 (+ audit, audit_before).
  Audit on the newest copy with the final mask (runs/2/audit_before/report.md): section B "possibly the owner's" inside the mask: none,
  block entities inside: none.
- 10:15 changes for cycle 3 (pack 1cf676a038):
  * tags renamed terra:ab_old / ab_open / ab_lplant / ab_loose / ab_junk, all with "replace": true; a copy of the junk list stays at
    terra:junk for the verify suite (no command uses it). Reason: the game MERGES tags of all enabled packs by name and the earlier
    terrain pack (still on the real server) has terra:old and terra:junk with a wide list.
  * every function except start / reset is terra:ab_* (the earlier pack has terra:wait and terra:p0..: a step of this pack must
    never resolve to one of those). Objectives abt / abt_run / abt_fl.
  * wheel guard: after loading, ab_go stops the run (forceloads released, nothing changed, a `say` line) if any
    offroad:borehead_contraption_entity is inside x -1164..-1140, y 60..110, z 4835..4880.
  * storage marker terrain:1b after the last terrain step: a start after reset skips the terrain and only checks airbase, torches
    and self-check again (so a second full pass can never take away the grass and sea plants the first one set).
  * forceload in batches of 24 chunks growing outward from the gate, 8 ticks apart; plant steps of 100 features.
