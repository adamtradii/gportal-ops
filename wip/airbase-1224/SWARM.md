# Swarm started 2026-12-24 ~00:05 PT (lead session 01CJBo) — airbase job
Owner asks (Dec 23-24): keep the airbase (schematic military_airbase) on the cleared slab, natural terrain around it,
drive-up road from the gate behind the hangars to the hilltop industrial area ("A: that's my current industrial area"),
megatorches lined up in the airbase, can you see my tunnels west of the industrial area, fix the Humvee gun. "Swarm this."
Nothing goes on the real server before: owner sees the picture, makes a NEW G-Portal backup, says OK.
Helpers (each has a folder in the scratchpad + a git worktree/branch of gportal-ops; lead merges to main):
- tunnels  $S/tunnels  /home/user/wt-tunnels  feat/tunnel-map       map tunnels + clearance vs plan + tie-in facts
- pack     $S/terra    /home/user/wt-airbase  feat/airbase-terrain  harden + prove airbase_terrain.zip (R1..R12)
- humvee   $S/humvee   /home/user/wt-humvee   docs/humvee-gun       verify how assembly picks blocks; owner steps
- audit    $S/audit    /home/user/wt-audit    feat/site-audit       what is built/parked in+near the edit mask; changes
Design fixed by lead: airbase at `place template ... -969 69 4600 clockwise_90` (x -1132..-969, z 4600..5056, ground y 69);
megatorches row A x=-1028, row B x=-1127, z=4632+56k (8 + 4); road route provisional until the tunnel map is in.
Lab: $S/LAB.md (one Java at a time, lock dir $S/lab.lock.d). Fresh world copy: $S/fresh (READY marker).
Still on the real server: old airport_to_grassland.zip in world4/datapacks (delete when uploading the new pack);
Loconautics patched jar installed (cannon crash fix, proven live by the owner's test shot).
Added ~00:20 PT on the owner's "split this up to go even faster":
- verify   $S/verify   /home/user/wt-verify   feat/airbase-verify   verification suite airbase_verify.py; first run on $S/run1 (snapshot of lab run 1)
- road     $S/road     /home/user/wt-road     feat/road-routes      route options routes.json + picture (gentler grade), no generator edits
- pictures $S/pictures /home/user/wt-pictures feat/airbase-pictures megatorch-layout.png, Torchmaster facts, before/after renderer
pack keeps: generator ($S/terra/gen2.py), lab cycles, integration, final zip.
~00:35 PT: humvee DONE (lever off before assembling; glue fine), audit DONE (protected.json; 96 orphan borehead entities),
pictures DONE (megatorch-layout.png sent to owner; megatorch needs [waterlogged=false]), verify DONE (run 1 FAILS: no airbase,
hollow land in old sea strip and west blend; script $S/verify/airbase_verify.py).
Root cause of missing airbase: /place template checks the UNROTATED size box (x -976..-497, z 4592..4767) for loaded chunks.
Baseline fix (pack helper): forceload that box (~190 chunks would be generated on the real server).
Better fix in progress (helper "template", $S/template, wt-template feat/airbase-template): pre-rotated structure captured from
the game's own rotation, placed with rotation none at -1132 69 4600. Decide at final assembly.
Owner ~00:30 PT about the floating wheels: "Remove them." Helper "wheels" ($S/wheels, wt-wheels docs/wheels-removal) lab-tests:
  kill @e[type=offroad:borehead_contraption_entity,x=-1197,y=70,z=4843,dx=2,dy=32,dz=29]  and the same with x=-1161
Owner turned ultracode on + /workflow-authoring: workflow airbase-preflight (run wf_92215b09-6e2, task w1yvuuejk): 7 readers
+ 3 checkers; findings in $S/wf/<topic>/findings.md; pass results to the pack helper.
Still running: tunnels, pack, road, template, wheels, preflight workflow.
~00:45 PT Dec 24: tunnels DONE (feat/tunnel-map head 4827bbd; $S/tunnels/tunnels.png, tunnels.json, NOTES.md). Three bored tunnels 20 wide x 10 high,
floor block y 68: T1 x -1237..-1217 z 4679..4849; T2 x -1216..-1197 z 4765..4849; T3 x -1302..-1197 z 4850..4869, mouth x -1197 level with the pad.
LEAD VERIFIED ($S/leadchk/chk1.py, chk2.py; fresh vs seed-regenerated $S/lab-tunnels/world/region): cross-sections match; hilltop building
x -1257..-1232 z 4791..4816 and the "house" x -1215..-1202 z 4880..4898 are WORLD-GENERATED (identical except trees). Owner's builds = iron pad +
pumpjack x -1196..-1163 z 4843..4874 (top y 68), Mekanism terrace x -1198..-1180 z 4812..4830, the tunnels.
LEAD DECISION: road destination = the owner's YARD (gate -> east edge of the pad, ~36 blocks, 1 block down), hill road dropped as default
(kept as alternative "hilltop" in $S/road/routes.json). Sent to road + pack helpers 00:50 PT. Pack builds with no road until routes.json exists;
flag placement.json "yard_strip_ok" (cells x -1168..-1163 = owner's levelled yard) false until the owner says OK.
Asked the owner (00:55 PT) to confirm "road ends at your yard". Old mock-up label A was at (-1312,4764), route A passed the pad.
Wheels: owner has the two kill commands; not yet reported back. Final proof needs a fresh copy showing them gone.
~00:58 PT: owner answered "Road to my yard" (yard road final, strip x -1168..-1163 approved as described to them). Relayed to road + pack.
~01:00 PT: owner interrupted and wrote "nvm"; ALL background work was stopped by them/the app (pack, road, template helpers and the
pre-flight workflow killed). DO NOT RESTART unless the owner asks. No lab server running, no lab lock held (checked).
Unfinished work saved: gportal-ops branch wip/airbase-snapshot-1224 (head ba2cc37, folder wip/airbase-1224: terra, road, template, wf findings,
SWARM.md, LAB.md, leadchk). pack and road helpers had pushed nothing before. Lead asked the owner what "nvm" covers (stop the job, or carry on).
Real server unchanged since the Loconautics patch + grassland run: flat slab still there, no airbase placed, old airport_to_grassland.zip still in world4/datapacks.
