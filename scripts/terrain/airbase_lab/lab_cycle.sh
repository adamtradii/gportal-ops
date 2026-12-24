#!/bin/bash
# Lab cycle of the pack engineer (from cycle 7 on): fresh copy of the world + the datapack, watchdog ON (max-tick-time=60000), shared lab lock, clean stops, snapshot to $S/runs/<n>.
#   bash cycle7.sh <n> [modes] [world copy]          world copy = a folder with region/ entities/ sable/sublevels/ level.dat; default: the one the pack was built from (placement.json)
# The owner's two vehicles (Sable) are in the world and loaded, as on the real server with him on the pad: two chunk rows of the pad are force-loaded by hand and released at the end.
# modes, comma separated:
#   dims    = start from the Nether and from the End must refuse
#   types   = one wild animal of every type in the pack's lists: none may be taken for somebody's pet
#   owner   = somebody's animals (named, tame, from a bucket), people, vehicles, placed things and a rock-cutting wheel in the area: must stop and list them all
#   veh     = an assembled vehicle on the slab: must stop; the two on the pad must not stop the run
#   zoo     = tagged wild test animals all over the work area before the real start: every one must be alive afterwards
#   chest   = a chest in the place of a hangar: the land is finished, the airbase is NOT placed, the chest is still there; taken away, a new start goes on
#   player  = with a logged-in test player (lab mod colonylab.jar of the colony helper, taken out again at the end): he stands in the work area and is asked to leave, walks out, walks in
#             during the land work, is told so and protected; needs "chest" (its first start is used)
#   crash   = the server is stopped while the trees are planted, started again and left alone: the run must finish by itself
#   lost    = the server is stopped in the land work, ALL BLOCKS OF THE RUN ARE TAKEN BACK (the old region files are put back, the data files stay): the run must notice and lay them again
#   second  = after the run: start again (must refuse), terra:reset + terra:start (must only re-check)
#   night   = the clock is set to midnight and stopped before the run. Only for the suite: the owner's solar panel (-1191 81 4827) stands in the always loaded spawn area; as soon as any chunk is
#             forced or anybody is online it switches itself on by day and off by night (a block entity ticks only then), and the copy was made with nobody online, panel off. By day the suite
#             therefore counts this one cell three times (P2 P4 P5); by night it stays as it is in the copy.
#   break   = failure paths: airbase refused, area never loads, area unloaded, one wrong mega torch, a record without an airbase
S=/tmp/claude-0/s/964308353904/scratchpad; D=$S/labsrv; T=$S/terra; N=$1; MODE=${2:-second}; COPY=$3
[ -n "$N" ] || { echo "usage: cycle7.sh <n> [modes] [world copy]"; exit 2; }
R=$S/runs/$N; mkdir -p $R; LOG=$R/cycle.log; exec >>$LOG 2>&1
say(){ echo "$(date -u +%T) $*"; }
MINE=0; RES=OK
mypids(){ for p in $(pgrep -f 'neoforge/21.1.268/unix_args'); do [ "$(readlink /proc/$p/cwd 2>/dev/null)" = "$D" ] && echo $p; done; }
SAVED='ThreadedAnvilChunkStorage: All dimensions are saved'
stopserver(){
  [ -n "$(mypids)" ] || return 0
  echo 'save-all flush' > $D/in; for i in $(seq 1 60); do tail -c 3000 $D/out.txt | grep -aq 'Saved the game' && break; sleep 1; done; sleep 15       # level.dat is written by a thread of its own that a stop cuts off
  say "stopping the server (save-all flush, 15 s, clean stop)"; echo stop > $D/in
  for i in $(seq 1 150); do grep -aq "$SAVED" $D/out.txt && break; sleep 2; done
  grep -aq "$SAVED" $D/out.txt && say "saved cleanly" || { say "WARNING: no clean-save line"; RES=FAILED; }
  sleep 5; for i in $(seq 1 15); do [ -z "$(mypids)" ] && break; sleep 1; done
  for p in $(mypids); do kill -9 $p; say "ended leftover java $p"; done
  [ -f $D/hold.pid ] && kill $(cat $D/hold.pid) 2>/dev/null
  cat $D/out.txt >> $R/console.txt; sleep 2
}
boot(){
  rm -f $D/out.txt; nohup setsid bash $T/start_pack.sh $D >/dev/null 2>&1 &
  for i in $(seq 1 200); do grep -aq 'Done (' $D/out.txt 2>/dev/null && break; sleep 2; done
  grep -aq 'Done (' $D/out.txt 2>/dev/null || { say "BOOT FAILED"; tail -30 $D/out.txt; exit 1; }
  say "booted: $(grep -a -m1 'Done (' $D/out.txt | cut -c1-120)"
  for i in $(seq 1 90); do echo 'list' > $D/in; sleep 2; grep -aq 'players online' $D/out.txt && break; done     # on a busy machine the first ticks take half a minute: the console answers only then
  grep -aq 'players online' $D/out.txt || { say "THE CONSOLE DOES NOT ANSWER"; exit 1; }
  say "the console answers"; sleep ${1:-10}
}
finish(){
  if [ $MINE = 1 ]; then stopserver; [ -n "$TICKPID" ] && kill $TICKPID 2>/dev/null
    grep -q '^pack' $S/lab.lock.d/owner 2>/dev/null && rm -rf $S/lab.lock.d && say "lock released"; fi
  say "driver end (result: ${RESULT:-FAILED})"
}
trap finish EXIT
P=${PACKDIR:-$T}
[ -n "$COPY" ] || COPY=$(python3 -c "import json;print(json.load(open('$P/placement.json'))['built_from']['copy'])")
[ -d "$COPY/region" ] || { say "no world copy at $COPY"; exit 2; }
say "=== cycle $N ($MODE) start; pack $(python3 -c "import json;print(json.load(open('$P/placement.json'))['version'])"); waiting for lock"
until mkdir $S/lab.lock.d 2>/dev/null; do sleep 0.2; done; echo "pack $(date -u +%T)" > $S/lab.lock.d/owner; MINE=1; say "lock taken"
# small servers of other helpers (heap up to 2200 MB) run beside every lab; any other server, or too little free memory, is waited for (3 minutes at most)
others(){ for p in $(pgrep -f 'neoforge/21.1.268/unix_args'); do h=$(tr '\0' '\n' < /proc/$p/cmdline 2>/dev/null | grep -m1 -o '^-Xmx[0-9]*m$' | grep -o '[0-9]*'); [ -n "$h" ] && [ "$h" -le 2200 ] || echo $p; done; }
for i in $(seq 1 60); do [ -z "$(others)" ] && [ "$(free -m | awk '/^Mem/{print $7}')" -ge 9000 ] && break; sleep 3; done
if [ -n "$(others)" ] || [ "$(free -m | awk '/^Mem/{print $7}')" -lt 9000 ]; then say "another server is running without the lock, or less than 9000 MB are free: giving up"; free -m | sed -n 2p; MINE=0; rm -rf $S/lab.lock.d; exit 1; fi
free -m | sed -n 2p; rm -f $R/console.txt
rm -rf $D/world; mkdir -p $D/world/region $D/world/entities $D/world/sublevels $D/world/datapacks
cp $COPY/region/*.mca $D/world/region/; cp $COPY/entities/*.mca $D/world/entities/; cp $COPY/sable/sublevels/* $D/world/sublevels/ 2>/dev/null
if [ -f $COPY/level.dat ]; then cp $COPY/level.dat $D/world/; else cp $COPY/level.dat_old $D/world/level.dat; say "the copy has no level.dat: level.dat_old used"; fi; cp $P/airbase_terrain.zip $D/world/datapacks/
sed -i 's/^max-tick-time=.*/max-tick-time=60000/' $D/server.properties; say "server.properties: $(grep max-tick-time $D/server.properties)"
rm -f $D/mods/colonylab.jar; if echo ",$MODE," | grep -q ",player,"; then cp $S/colony-cmd/labmod/colonylab.jar $D/mods/ && say "lab mod with the test player is in"; fi
cp $P/airbase_terrain.zip $P/plan2.npz $P/placement.json $P/gen_report.json $P/pred.npz $P/pred.pkl.gz $R/; cp $S/road/routes.json $T/veg_source.py $T/gen2.py $T/world_array.py $R/; echo "$COPY" > $R/before.txt
python3 $T/x4/samecopy.py $P/placement.json $COPY || RES=FAILED
say "world reset from $COPY; zip sha256 $(sha256sum $R/airbase_terrain.zip | cut -c1-64)"
boot
say "server.properties as the server has it: $(grep max-tick-time $D/server.properties)"
say "datapack / function load problems in the boot log:"
grep -a -iE 'airbase_terrain|terra:|Failed to load function|mcfunction|Whilst parsing command|Couldn.t load (function|tag)' $D/out.txt | grep -av 'loot_table' | cut -c1-300 | head -20
grep -a -iE 'Failed to load function|Couldn.t load tag terra' $D/out.txt | grep -aqi terra && { say "PACK DID NOT LOAD CLEANLY"; RES=FAILED; }
OUT=""
alive(){ [ -n "$(mypids)" ] || { say "THE LAB SERVER IS GONE (killed from outside, out of memory or the watchdog): the cycle ends here, start it again"; dmesg 2>/dev/null | grep -a 'Killed process' | tail -1 | cut -c1-160; exit 1; }; }
run(){                                                # run <label> <timeout s> <reply regex> <command>
  local label="$1" to="$2" pat="$3" cmd="$4" m t=0 hit=1
  alive; m=$(stat -c %s $D/out.txt); echo "$cmd" > $D/in
  while [ $t -lt $to ]; do sleep 1; t=$((t+1)); OUT=$(tail -c +$((m+1)) $D/out.txt); echo "$OUT" | grep -aqE "$pat" && { hit=0; break; }; done
  say "CMD[$label] $cmd   (${t}s)"
  if [ -n "$OUT" ]; then echo "$OUT" | grep -av 'Percentiles\|Average time per tick\|Target tick rate\|running normally' | head -${5:-6} | cut -c1-420 | sed 's/^/    REPLY: /'; else say "    (no console output within $to s)"; fi
  return $hit
}
q(){ echo "$1" > $D/in; sleep ${2:-0.25}; }
count(){ echo "$OUT" | grep -ao 'count: [0-9]*' | tail -1 | grep -o '[0-9]*'; }
expect(){                                             # expect <label> <timeout s> <regex that must come in the pack's own lines> <command>
  local label="$1" to="$2" pat="$3" cmd="$4" m t=0 hit=1 new
  alive; m=$(stat -c %s $D/out.txt); [ -n "$cmd" ] && echo "$cmd" > $D/in; say "CMD[$label] $cmd"
  while [ $t -lt $to ]; do sleep 1; t=$((t+1)); new=$(tail -c +$((m+1)) $D/out.txt | grep -a '\[Airbase\]'); echo "$new" | grep -aqE "$pat" && { hit=0; break; }; done
  sleep 1; tail -c +$((m+1)) $D/out.txt | grep -a '\[Airbase\]' | grep -av 'Running function' | sed 's/.*\[Not Secure\] //' | cut -c1-330 | sed 's/^/    SAY: /' | head -${5:-30}
  [ $hit = 0 ] && say "PASS: $label (after ${t} s)" || { say "TEST FAILED: $label (nothing matching '$pat' in $to s)"; RES=FAILED; }
  return $hit
}
has(){ echo ",$MODE," | grep -q ",$1,"; }
PADC=8                                                # chunks of the pad forced by hand: x -1216..-1185 and -1184..-1169 (chunk x -76..-74), z 4848..4879 ... see padload
padload(){ run "the pad is loaded by hand (as if the owner stood there)" 20 'Marked|orce load|No chunks' 'forceload add -1216 4848 -1169 4879'; sleep 6; }
noforce(){ run "forceload query ($1)" 20 'orce loaded' 'forceload query'; if echo "$OUT" | grep -a 'orce loaded' | grep -aqE '^[^:]*:[^:]*:[^:]*: *6 force loaded chunks were found|No force loaded|6 force loaded'; then say "PASS: no chunk of the pack stays forced ($1)"; else say "TEST FAILED: FORCELOADS LEFT: $1"; RES=FAILED; fi; }
vehicles(){ run "assembled vehicles ($1)" 20 'sub-levels' 'sable info @e[x=-1300..-900,z=4500..5150]' 24; echo "$OUT" | grep -a 'Found' | grep -aq 'Found 2 ' && say "PASS: the owner's two vehicles are there ($1)" || { say "TEST FAILED: vehicles $1"; RES=FAILED; }; }
gonevoid(){ q "execute as @e[tag=$1] at @s run tp @s ~ -400 ~"; sleep ${2:-6}; q "kill @e[tag=$1]" 2; run "test things taken out" 20 'Test passed|Test failed' "execute if entity @e[tag=$1]"; echo "$OUT" | grep -aq 'Test failed' || { say "TEST FAILED: test things still there"; RES=FAILED; }; }
run "datapack list" 20 'data pack' 'datapack list'; echo "$OUT" | grep -aq 'airbase_terrain' || { say "PACK NOT LISTED"; RES=FAILED; }
run "commandModificationBlockLimit" 10 'amerule' 'gamerule commandModificationBlockLimit'
has night && { q 'time set 18000' 1; run "the clock is stopped at midnight" 10 'amerule' 'gamerule doDaylightCycle false'; }
padload; vehicles "before"
noforce before
if has dims; then
  expect "start from the Nether must refuse" 20 'Not started, nothing was changed: this only works in the normal world' 'execute in minecraft:the_nether run function terra:start'
  expect "start from the End must refuse" 20 'Not started, nothing was changed: this only works in the normal world' 'execute in minecraft:the_end run function terra:start'
  noforce "after the refused starts"
fi
if has types; then
  run "forceload for the types" 30 'Marked|orce load' 'forceload add -1104 4800 -1089 4815'; sleep 8; q 'scoreboard objectives add abt dummy'; q 'scoreboard players set own abt 0'
  M=$(stat -c %s $D/out.txt); NT=0
  for id in $(python3 -c "
import zipfile,json
z=zipfile.ZipFile('$R/airbase_terrain.zip')
print(' '.join(v['id'] for t in ('animals','fish') for v in json.loads(z.read('data/terra/tags/entity_type/ab_%s.json'%t))['values']))"); do q "summon $id -1096.5 80 4808.5 {Tags:[\"abtype\"],NoAI:1b}" 0.12; NT=$((NT+1)); done
  sleep 2; tail -c +$((M+1)) $D/out.txt | grep -ac 'Summoned new' > $R/ntypes.txt; say "animal types in the lists: $NT, summoned: $(cat $R/ntypes.txt)"
  tail -c +$((M+1)) $D/out.txt | grep -a "Unknown entity\|Can't find\|Unable to summon\|nvalid" | cut -c1-200 | sort | uniq -c | head -20
  M=$(stat -c %s $D/out.txt); q 'execute as @e[tag=abtype] run function terra:ab_own' 2; NF=$(tail -c +$((M+1)) $D/out.txt | grep -ac 'In the work area:')
  tail -c +$((M+1)) $D/out.txt | grep -a 'In the work area:' | sed 's/.*\[Airbase\]/    /' | sort | uniq -c; [ "$NF" = 0 ] && say "PASS: no wild animal is taken for somebody's" || { say "TEST FAILED: $NF wild animals are taken for somebody's"; RES=FAILED; }
  gonevoid abtype 45; q 'scoreboard objectives remove abt'; run "forceload remove" 30 'Unmarked|orce load' 'forceload remove -1104 4800 -1089 4815'; sleep 2; noforce "after the types"
fi
if has owner; then
  run "forceload for the test animals" 30 'Marked|orce load' 'forceload add -1168 4784 -1057 4911'; run "forceload for the test fish" 30 'Marked|orce load' 'forceload add -960 4896 -945 4911'; sleep 14
  q 'summon minecraft:cow -1100.5 71 4800.5 {Tags:["abtest"],CustomName:"\"Bessie\"",PersistenceRequired:1b}'
  q 'summon minecraft:wolf -1080.5 71 4900.5 {Tags:["abtest"],Owner:[I;1,2,3,4],Sitting:1b}'
  q 'summon minecraft:horse -1120.5 71 4850.5 {Tags:["abtest"],Tame:1b}'
  q 'summon minecraft:armor_stand -1090.5 71 4850.5 {Tags:["abtest"]}'
  q 'summon minecraft:villager -1095.5 71 4810.5 {Tags:["abtest"]}'
  q 'summon minecraft:boat -1096.5 71 4815.5 {Tags:["abtest"]}'
  q 'summon minecraft:axolotl -953.5 57 4900.5 {Tags:["abtest"],CustomName:"\"Lotti\"",PersistenceRequired:1b}'
  q 'summon minecraft:cod -951.5 57 4903.5 {Tags:["abtest"],FromBucket:1b}'
  q 'summon minecraft:item_display -1099.5 72 4845.5 {Tags:["abtest"]}'
  q 'summon offroad:borehead_contraption_entity -1110.5 80 4830.5 {Tags:["abtest"]}'
  run "somebody's things standing there" 20 'Test passed|Test failed' 'execute if entity @e[tag=abtest]'; NT=$(count)
  run "forceload remove" 30 'Unmarked|orce load' 'forceload remove -1168 4784 -1057 4911'; run "forceload remove fish" 30 'Unmarked|orce load' 'forceload remove -960 4896 -945 4911'; M=$(stat -c %s $D/out.txt)
  expect "start with somebody's things there must stop" 300 'STOPPED, nothing was changed: the animals' 'function terra:start'
  NL=$(tail -c +$((M+1)) $D/out.txt | grep -ac 'In the work area:'); [ "$NL" = "$NT" ] && [ "${NT:-0}" -ge 9 ] && say "PASS: all $NT things are listed" || { say "TEST FAILED: listed $NL of $NT"; RES=FAILED; }
  sleep 2; noforce "after the start refused for somebody's things"
  run "storage after the refused start" 20 'torage' 'data get storage terra:airbase'
  run "forceload to take them out" 30 'Marked|orce load' 'forceload add -1168 4784 -1057 4911'; run "forceload fish" 30 'Marked|orce load' 'forceload add -960 4896 -945 4911'; sleep 12
  gonevoid abtest 8; run "forceload remove 2" 30 'Unmarked|orce load' 'forceload remove -1168 4784 -1057 4911'; run "forceload remove 3" 30 'Unmarked|orce load' 'forceload remove -960 4896 -945 4911'; sleep 2
fi
if has veh; then
  run "forceload for a test vehicle" 30 'Marked|orce load' 'forceload add -1104 4800 -1089 4815'; sleep 8
  q 'fill -1101 72 4803 -1098 73 4808 minecraft:iron_block' 1; run "a test vehicle on the slab" 20 'Assembled|ouldn|rror|ncorrect|nknown' 'sable assemble area -1101 72 4803 -1098 73 4808'; sleep 3
  run "it is there" 20 'sub-levels' 'sable info @e[x=-1120..-1080,z=4780..4830]' 12; echo "$OUT" | grep -aq 'Found 1 ' || { say "TEST FAILED: no test vehicle"; RES=FAILED; }
  run "forceload remove" 30 'Unmarked|orce load' 'forceload remove -1104 4800 -1089 4815'; sleep 10
  expect "start with an assembled vehicle on the slab must stop" 300 'STOPPED, nothing was changed: the animals' 'function terra:start'
  tail -c 4000 $D/out.txt | grep -a 'Airbase' | grep -aq 'an assembled vehicle' && say "PASS: the vehicle is named" || { say "TEST FAILED: vehicle not named"; RES=FAILED; }
  sleep 2; noforce "after the start refused for the vehicle"
  run "forceload to take it out" 30 'Marked|orce load' 'forceload add -1104 4800 -1089 4815'; sleep 10; run "test vehicle removed" 20 'Removed|sub-levels|rror' 'sable remove @e[x=-1120..-1080,z=4780..4830]'
  run "forceload remove 2" 30 'Unmarked|orce load' 'forceload remove -1104 4800 -1089 4815'; sleep 2; vehicles "after the test vehicle was taken out"
fi
ZOO=0
if has zoo; then
  # where the airbase, new land, new sea and the road will be (no wolves, foxes, sheep, chickens or rabbits: the wild wolves and foxes of the copy would hunt them)
  q 'forceload add -1168 4576 -945 4831'; q 'forceload add -1168 4832 -945 5087'; sleep 25; i=0
  for p in "cow -1115.5 71 4720.5" "cow -1100.5 71 4760.5" "cow -1090.5 71 4790.5" "pig -1080.5 71 4820.5" "pig -1120.5 71 4850.5" "goat -1110.5 71 4870.5" "mooshroom -1070.5 71 4880.5" "donkey -1060.5 71 4900.5" \
           "pig -1040.5 71 4700.5" "horse -1000.5 71 4650.5" "goat -1010.5 71 4900.5" "cow -1150.5 71 4700.5" "pig -1140.5 71 4730.5" "armadillo -1135.5 71 4760.5" "cow -1150.5 71 4790.5" "pig -1155.5 71 4800.5" \
           "cow -1145.5 71 4840.5" "camel -1158.5 71 4900.5" "cow -1150.5 71 4950.5" "pig -1120.5 71 4960.5" "panda -1100.5 71 5000.5" "cow -1090.5 71 5040.5" "sniffer -1130.5 71 5080.5" "pig -1070.5 71 5060.5" \
           "cow -1000.5 71 5050.5" "llama -1050.5 71 4620.5" "bee -1105.5 74 4810.5" "parrot -1112.5 73 4835.5" "wandering_trader -1099.5 71 4845.5" "frog -1085.5 71 4865.5" "turtle -1140.5 71 4650.5" "cow -1165.5 69 4855.5" \
           "cod -955.5 58 4700.5" "salmon -950.5 58 4750.5" "squid -955.5 56 4900.5" "dolphin -950.5 59 4950.5" "tropical_fish -960.5 58 5000.5" "glow_squid -955.5 55 4650.5" "cow -1025.5 71 4980.5" "mule -1108.5 71 4888.5"; do
    set -- $p; q "summon minecraft:$1 $2 $3 $4 {Tags:[\"abzoo\"],PersistenceRequired:1b}"; i=$((i+1))
  done
  sleep 1; run "test animals in the area" 20 'Test passed|Test failed' 'execute if entity @e[tag=abzoo]'; ZOO=$(count); say "test animals: $ZOO of $i summoned"
  q 'forceload remove -1168 4576 -945 4831'; q 'forceload remove -1168 4832 -945 5087'; sleep 3; noforce "after placing the test animals"
fi
run "items before" 20 'Test passed|Test failed' 'execute if entity @e[type=minecraft:item]'
doneby(){ grep -a '\[Airbase\]' $D/out.txt | grep -av 'Running function' | sed 's/.*\[Not Secure\] //' | cut -c1-300 | sed 's/^/    ALL SAY LINES OF THIS BOOT: /'; grep -aq 'Done\. Self-check passed' $D/out.txt || RES=FAILED; }
if has lost || has crash || has chest; then
  if has chest; then
    run "forceload for the chest" 30 'Marked|orce load' 'forceload add -1118 4797'; sleep 5; q 'setblock -1118 72 4797 minecraft:chest' 1; q 'data modify block -1118 72 4797 Items append value {Slot:3b,id:"minecraft:diamond",count:7}' 1; run "forceload remove" 30 'Unmarked|orce load' 'forceload remove -1118 4797'
    if has player; then
      run "a player joins; he comes in at the world spawn, inside the work area" 60 'LAB joined|LAB command failed' 'lab join Tester survival'; sleep 5; q 'tp Tester -1150.5 71 4861.5'; sleep 2; run "where he stands" 10 'entity data' 'data get entity Tester Pos'
      expect "he is asked to leave and nothing starts" 120 'Tester is standing in the work area' 'function terra:start'
      M=$(stat -c %s $D/out.txt); sleep 40; tail -c +$((M+1)) $D/out.txt | grep -a 'Airbase' | grep -aq 'Tester is standing in the work area' && say "PASS: he is asked again" || { say "TEST FAILED: not asked again"; RES=FAILED; }
      tail -c +$((M+1)) $D/out.txt | grep -a 'Airbase' | grep -aq 'Area loaded' && { say "TEST FAILED: it began although he stood there"; RES=FAILED; }
      expect "he walks onto the pad: the build starts by itself" 60 'Area loaded. Building' 'tp Tester -1180.5 69 4862.5'; sleep 6
      expect "he walks in during the land work: he is told" 30 'Tester is in the work area while it is being built' 'tp Tester -1150.5 72 4700.5'; sleep 1
      run "he is protected" 10 'Test passed|Test failed' 'execute if entity @a[name=Tester,nbt={active_effects:[{id:"minecraft:resistance",amplifier:4b}]}]'; echo "$OUT" | grep -aq 'Test passed' && say "PASS: resistance" || { say "TEST FAILED: no resistance"; RES=FAILED; }
      sleep 5; run "his health inside the building ground" 10 'entity data' 'data get entity Tester Health'; q 'tp Tester -1180.5 69 4862.5'
      expect "a chest in the place of a hangar: land yes, airbase no" 300 'STOPPED: the land is finished, the airbase is NOT placed' ''
    else
    expect "start with a chest in the place of a hangar: land yes, airbase no" 300 'STOPPED: the land is finished, the airbase is NOT placed' 'function terra:start'
    fi
    tail -c 6000 $D/out.txt | grep -aq 'Something stands in the place of the airbase' && say "PASS: the place is named" || { say "TEST FAILED: place not named"; RES=FAILED; }
    sleep 2; noforce "after the stop for the chest"; run "forceload for the chest 2" 30 'Marked|orce load' 'forceload add -1118 4797'; sleep 5
    run "the chest is still there, with its contents" 20 'Test passed|Test failed' 'execute if data block -1118 72 4797 {Items:[{id:"minecraft:diamond",count:7}]}'; echo "$OUT" | grep -aq 'Test passed' && say "PASS: the chest and its contents are untouched" || { say "TEST FAILED: chest gone"; RES=FAILED; }
    run "no airbase was placed" 20 'Test passed|Test failed' 'execute if data storage terra:airbase {placed:1b}'; echo "$OUT" | grep -aq 'Test failed' && say "PASS: no airbase" || { say "TEST FAILED: airbase placed"; RES=FAILED; }
    q 'data modify block -1118 72 4797 Items set value []' 1; q 'setblock -1118 72 4797 minecraft:air' 1; run "forceload remove 2" 30 'Unmarked|orce load' 'forceload remove -1118 4797'
  fi
  if has lost; then
    expect "start (to be interrupted in the land work)" 120 'Area loaded. Building' 'function terra:start'
    sleep 22; q 'tick freeze'; run "step reached (the clock is stopped, so that the save and the stop catch exactly this step)" 10 'has [0-9]+|none is set' 'scoreboard players get step abt'; stopserver
    say "--- all blocks of the run are lost: the region files of the copy are put back, the data files stay"; cp $COPY/region/*.mca $D/world/region/; boot 5
    run "step after the restart" 10 'has [0-9]+|none is set' 'scoreboard players get step abt'
    expect "the run notices the lost blocks, lays them again and finishes by itself" 400 'Done\. Self-check passed|PROBLEM|STOPPED' ''; doneby
  else
    expect "start (to be interrupted while the trees are planted)" 300 'The airbase is placed' 'function terra:start'
    if has crash; then
      sleep 3; q 'tick freeze'; run "step reached (clock stopped)" 10 'has [0-9]+|none is set' 'scoreboard players get step abt'; stopserver
      say "--- the server is started again and left alone"; boot 1
      expect "the interrupted run finishes by itself" 300 'Done\. Self-check passed|PROBLEM' ''; doneby
    else expect "the run finishes" 300 'Done\. Self-check passed|PROBLEM' ''; doneby; fi
  fi
  sleep 2; noforce "after the run"
else
  # ---- the run itself; tick times are sampled every second
  sleep 10                                            # the 100 tick window of the first sample must not hold a slow tick of the boot any more
  M0=$(stat -c %s $D/out.txt); T0=$(date +%s.%N)
  ( while true; do echo 'tick query' > $D/in; sleep 1; done ) & TICKPID=$!
  sleep 1.5; M0=$(stat -c %s $D/out.txt); T0=$(date +%s.%N); echo 'function terra:start' > $D/in; say "CMD[start] function terra:start"; DONE=0
  for i in $(seq 1 600); do
    sleep 1; NEW=$(tail -c +$((M0+1)) $D/out.txt | grep -a '\[Airbase\]')
    echo "$NEW" | grep -aqE 'Done\. Self-check passed' && { DONE=1; break; }; echo "$NEW" | grep -aqE 'PROBLEM|STOPPED' && { DONE=2; break; }
  done
  T1=$(date +%s.%N); sleep 3; kill $TICKPID 2>/dev/null; TICKPID=""
  say "run ended after $(python3 -c "print(round($T1-$T0,1))") s wall (state $DONE: 1 = done line seen, 2 = PROBLEM or STOPPED, 0 = timeout)"
  tail -c +$((M0+1)) $D/out.txt | grep -a '\[Airbase\]' | sed 's/\[Server thread\/INFO\] \[minecraft\/MinecraftServer\]: \[Not Secure\] //' | cut -c1-330 | sed 's/^/    SAY: /'
  [ $DONE = 1 ] || RES=FAILED
  say "Can't keep up lines during the run:"; tail -c +$((M0+1)) $D/out.txt | grep -a "Can't keep up" | cut -c1-200 | sed 's/^/    /'
  say "tick times during the run (P99 of each sample = longest of the last 100 ticks), highest five:"
  tail -c +$((M0+1)) $D/out.txt | grep -ao 'P99: [0-9.]*ms' | sed 's/P99: //;s/ms//' | sort -n | tail -5 | tr '\n' ' '; echo
  say "longest single tick: $(tail -c +$((M0+1)) $D/out.txt | grep -ao 'P99: [0-9.]*ms' | sed 's/P99: //;s/ms//' | sort -n | tail -1) ms"
  say "errors / exceptions / watchdog during the run:"; tail -c +$((M0+1)) $D/out.txt | grep -aE 'ERROR|FATAL|Exception|rror executing|Failed to|stopped due to limit' | grep -av 'tick query' | cut -c1-300 | sort | uniq -c | sort -rn | head -15
  noforce "after run"
fi
run "falling blocks" 20 'Test passed|Test failed' 'execute if entity @e[type=minecraft:falling_block]'
run "items after" 20 'Test passed|Test failed' 'execute if entity @e[type=minecraft:item]'
run "storage" 20 'storage|Storage' 'data get storage terra:airbase'
run "schedule left over" 10 'chedul|No events' 'schedule clear terra:ab_tick'
if has zoo; then
  q 'forceload add -1216 4864 -1153 5119'; q 'forceload add -1216 4624 -1153 4783'; q 'forceload add -944 4576 -897 5087'; sleep 25
  run "test animals alive" 20 'Test passed|Test failed' 'execute if entity @e[tag=abzoo]'; Z2=$(count)
  [ "${Z2:-0}" = "$ZOO" ] && say "PASS: all $ZOO test animals are alive after the run" || { say "TEST FAILED: test animals alive ${Z2:-0} of $ZOO"; RES=FAILED; }
  run "test animals still in the work area" 20 'Test passed|Test failed' 'execute if entity @e[tag=abzoo,x=-1162,y=36,z=4570,dx=224,dy=104,dz=534]'
  M=$(stat -c %s $D/out.txt); q 'execute as @e[tag=abzoo] run data get entity @s Pos'; sleep 1; tail -c +$((M+1)) $D/out.txt | grep -a 'entity data' | sed 's/.*MinecraftServer\]: //' | cut -c1-140 | sed 's/^/    /' | head -45
  q 'forceload remove -1216 4864 -1153 5119'; q 'forceload remove -1216 4624 -1153 4783'; q 'forceload remove -944 4576 -897 5087'; padload; sleep 2
fi
vehicles "after the run"
run "tick query" 20 'Percentiles' 'tick query'; tail -c 600 $D/out.txt | grep -a 'Percentiles\|Average' | tail -2 | cut -c1-200 | sed 's/^/    /'
if has second; then
  expect "second start must refuse" 15 'Already built' 'function terra:start'
  expect "reset" 15 '\] Reset\.' 'function terra:reset'
  M2=$(stat -c %s $D/out.txt); ( while true; do echo 'tick query' > $D/in; sleep 1; done ) & TICKPID=$!
  expect "start again after reset only checks" 300 'Done\. Self-check passed|PROBLEM|STOPPED' 'function terra:start'
  tail -c +$((M2+1)) $D/out.txt | grep -a '\[Airbase\]' | grep -aq 'Done\. Self-check passed' || { say "TEST FAILED: no Done line"; RES=FAILED; }
  sleep 3; kill $TICKPID 2>/dev/null; TICKPID=""
  say "longest single tick in the second run: $(tail -c +$((M2+1)) $D/out.txt | grep -ao 'P99: [0-9.]*ms' | sed 's/P99: //;s/ms//' | sort -n | tail -1) ms"
  noforce "after second run"
  run "falling blocks 2" 20 'Test passed|Test failed' 'execute if entity @e[type=minecraft:falling_block]'
fi
if has break; then
  python3 -c "import zipfile;print(zipfile.ZipFile('$R/airbase_terrain.zip').read('data/terra/function/ab_tpl.mcfunction').decode())" > $R/free_n.txt
  step(){ python3 -c "import json;print([n for n,_ in json.load(open('$R/gen_report.json'))['sequence']].index('$1'))"; }
  setup(){ q 'function terra:reset'; sleep 1; for o in abt abt_run abt_fl; do q "scoreboard objectives add $o dummy"; done; for v in step tries late ptries tplok tpltry fix vfix outw; do q "scoreboard players set $v abt 0"; done; q 'scoreboard players set full abt 1'; q "scoreboard players set free abt $(grep -ao 'free abt matches [0-9]*' $R/free_n.txt | head -1 | grep -o '[0-9]*$')"; q 'scoreboard players set busy abt_run 1'; q 'data modify storage terra:airbase run set value 1b'; }
  say "--- failure paths (no chunk is force-loaded here, so nothing can be placed or changed)"
  setup; q "scoreboard players set step abt $(step tpl)"; q 'data remove storage terra:airbase placed'
  expect "the game refuses to place the airbase: says so, tries 15 times, stops" 60 'PROBLEM: the game refused to place the airbase 15 times' 'schedule function terra:ab_tick 1t replace'
  q 'data modify storage terra:airbase placed set value 1b'
  setup; q "scoreboard players set step abt $(step wait)"; q 'scoreboard players set tries abt 173'; q 'data remove storage terra:airbase terrain'
  expect "the area never loads: gives up" 60 'STOPPED, nothing was changed: the area did not finish loading' 'schedule function terra:ab_tick 1t replace'
  setup; q "scoreboard players set step abt $(step c5)"; q 'scoreboard players set late abt 393'
  expect "the area is unloaded in the middle: stops" 60 'PROBLEM: part of the area is no longer loaded' 'schedule function terra:ab_tick 1t replace'
  q 'data modify storage terra:airbase terrain set value 1b'
  run "forceload torch" 30 'Marked|orce load' 'forceload add -1028 4800'; sleep 6
  q 'setblock -1028 70 4800 minecraft:air'; q 'setblock -1028 70 4800 torchmaster:megatorch[waterlogged=true]'; q 'function terra:reset'
  expect "a wet mega torch must fail the self-check" 200 'PROBLEM: the self-check failed' 'function terra:start'
  q 'forceload add -1028 4800'; sleep 5; q 'setblock -1028 70 4800 minecraft:air'; q 'forceload remove -1028 4800'; q 'function terra:reset'
  expect "with the wrong torch taken away the next start repairs it" 200 'Done\. Self-check passed' 'function terra:start'
  q 'data remove storage terra:airbase terrain'; q 'data remove storage terra:airbase built'; q 'data remove storage terra:airbase done'
  expect "an airbase stands, but there is no record of it: must stop" 200 'STOPPED, nothing was changed: an airbase stands here already' 'function terra:start'
  for k in terrain built done; do q "data modify storage terra:airbase $k set value 1b"; done
  noforce "after the failure paths"
  run "storage at the end" 20 'storage|Storage' 'data get storage terra:airbase'
fi
has night && run "the clock runs again" 10 'amerule' 'gamerule doDaylightCycle true'
run "the pad is released again" 20 'Unmarked|orce load' 'forceload remove -1216 4848 -1169 4879'; run "forceload query (end)" 20 'orce loaded' 'forceload query'; echo "$OUT" | grep -aq 'No force loaded' && say "PASS: nothing is forced at the end" || { say "TEST FAILED: forced chunks at the end"; RES=FAILED; }
stopserver; RESULT=$RES; rm -f $D/mods/colonylab.jar
rm -rf $S/lab.lock.d; MINE=0; say "lock released"
rm -rf $R/world; mkdir -p $R/world; cp -r $D/world/region $D/world/entities $D/world/data $R/world/ 2>/dev/null; cp $D/world/level.dat* $R/world/ 2>/dev/null; cp -r $D/world/sublevels $R/world/ 2>/dev/null
say "snapshot in $R ($(du -sh $R | cut -f1))"; say "driver end (result: $RESULT)"
trap - EXIT
