# road helper notes (route options for the drive-up road) - keep current
Started 2026-12-24 ~08:05 UTC. Brief: 2-3 route options gate (-1133,4843,y69) -> hilltop industrial area, as data for gen2.py.
Folder $S/road, worktree /home/user/wt-road (branch feat/road-routes). Design only; generator not edited.
## State
- 08:05 read load.py/loadw.py/hm.py/ind.py/gen2.py. Next: load fresh world into $S/road/W.npy, derive ground/built/trees.
## Findings (newest last)
- 08:10 W.npy (int16, x -1440..-929, z 4512..5119, y 0..191) + W.pkl from $S/fresh/region (loadr.py). terr.npz = ground G, TOP, built blocks, tree columns (terrain.py, classify.py). clusters.py lists built clusters.
- BUILT THINGS near the route (newest copy):
  * hilltop building: surface part x -1257..-1232, z 4791..4816, y 102..127 (floor y 102 dark oak, belts/droppers y 103). Under it and east: cobblestone/mossy cobble + 2 lootr chests at y 67..73, x -1239..-1225, z 4773..4802 (dungeon + tunnel), super glue x3 at (-1227..-1225.5, 69..71, 4784..4794).
  * Mekanism/RS workshop on the hill face x -1196..-1186, z 4817..4828, y 75..92 (wind generators at -1195,88,4824/4826 up to y 92), minecart (-1185.5,76,4817), powered rail (-1186,76,4817). NOT in the brief; keep 8 clear.
  * machine/pumpjack x -1194..-1165, z 4845..4872 (y 0..74); Humvee as blocks x -1184..-1173, z 4852..4858.
  * house (jungle planks, packed mud...) x -1215..-1202, z 4880..4898, y 71..100.
  * borehead entities: 48 at x -1195.6 (z 4847.7..4869.7, y 72.8..98.8) and 48 at x -1159.3..-1159.0 (z 4845.5..4867.7, y 72.9..99.1).
  * megatorch blocks in the newest copy: (-1236,69,4738) underground, (-1234,69,4857) underground, (-1237,85,4946). NONE at (-1167,72,4830): grass at y 71, air above (audit report line 28 says it was removed). Kept as a freeze point anyway.
  * tunnel scraps: powered rail x5 at (-1206,69,4766..4770), cobblestone (-1207..-1199, 67..68, 4802..4804), (-1238..-1234, 66..69, 4836..4838), (-1240..-1227, 80..82, 4765..4772); rail+redstone torch at (-1227..-1226, 69, 4681..4684) (rel. ground +1 = a portal?).
  * carved pumpkins / jack o lanterns scattered on the surface = natural (pumpkin patch biome), not built. Named starbuncle "Mothball" at (-1217,102,4796) (a pet, mobile).
- COORDINATOR MESSAGE (audit): keep surface AND side slopes out of columns x -1172..-1148, z 4833..4879 (rock-cutting wheels at x -1159). Lead's bend through (-1150,4838) is inside. Protected boxes: /home/user/wt-audit/docs/airbase/protected.json.
- TERRAIN: box (x>=-1162) flat grass y 70. Hill edge at x -1163: y 79..88 for z 4700..4810 (the slab was cut into the hill: a 10-18 block cliff at the box edge). Plateau y 100..103 west of x -1215. South of z 4835 a flat yard at y 67..72 (machine, house) under a cliff at x -1215..-1220.
- VEHICLE (humvee_v3_survival.nbt): 12 long x 7 wide x 6 high (5 + one lever under), 4 offroad:wheel_mount with offroad:large_tire at x=2 and x=9 (wheelbase 7), z=2 / z=4 facing out (track ~4). Brass gearbox between each pair -> all 4 wheels driven. Redstone links beside the FRONT mounts (x=1) -> front steering.
- OFFROAD 1.3.3 (decompiled WheelMountBlockEntity, TireLike; Vineflower in $S/road/jar/src):
  * TireLike.LARGE_TIRE radius 1.25f. suspensionRestDistance / MAX_ALLOWED_EXTENSION 0.65.
  * computeYaw(): -signal/15 * PI/4 * 0.6667 -> max steering 30 deg. Wheelbase 7 -> tightest turn ~12.1 blocks (rear axle centre), if only the front steers.
  * ground = 3 rays straight down at the wheel centre and +-1 block along the rolling direction, the highest hit wins; spring travel 0.65 -> a half block step (0.5) is inside the travel, a full block (1.0) is not.
  * drive force per wheel = kineticSpeed(RPM) * (1-brake) * min(friction,1) * 1.75; NO grip limit from weight. Rolling drag per wheel = v * 0.075 * strengthMul.
  * Sable 2.0.6: DEFAULT_GRAVITY (0,-11,0); block mass default 1.0 (heavy 2, light 0.5, super_light 0.25; wheel mount heavy); friction default 1.0 (ice 0, mud 0.25) -> road material does not matter.
  * => steepest slope it can hold: sin(angle) = n_wheels*1.75*RPM / (11*mass). Mass est. 100..185, RPM at the wheels unknown (network 64). NOT measured live.
- 08:45 LEAD DECISION (coordinator message): PRIMARY destination = the owner's yard (iron pad + pumpjack), not the hilltop (the hilltop building and the "house" are world-generated). Deliver: option "yard" (gate -> east edge of the pad ~x -1169, pad top y 68, flush, half-block steps, pad/machines never changed, strip x -1168..-1163 = needs_owner_ok + variant stopping at the box edge, design as if the borer heads at x -1159.2 are gone and list cells under them), "hilltop" = alternative (what exists), "mouth" = info only. routes.json = {"options":{"yard":{cells:[[x,z,y_top,block,kind]...],P,width,length,height_change,max_step,needs_owner_ok_cells,under_entities,notes},...}}; routes.png for the owner.
- hilltop work so far: options.py (north-shoulder 296 long, 1 in 8.2, inside radius 10.2, cut<=4/fill<=6 outside the box, 298 trunks; nose-loop 296 long, 1 in 8.2, fill 8-9 at the hill's north nose, 245 trunks; baseline 176 long 1 in 4.9, 90 columns in the wheel keep-out). Gate bend: centre radius 16 round (-1127,4826.5), started inside the gate (fence is at x -1130; gate pad gray concrete x -1132..-1125, z 4838..4848).
- tunnels.json read 08:40: T1 x -1236..-1217 z 4679..4849, T2 x -1216..-1197 z 4765..4849, T3 x -1302..-1197 z 4850..4869 (mouth x -1197), floor block y 68, roof block y 79. Hilltop routes cross T1/T2 with 14+ blocks of rock (road y 93..101).
