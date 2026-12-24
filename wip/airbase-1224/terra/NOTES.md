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
