#!/bin/bash
# Lab cycle of the hill pack: world after the airbase run (runs/6) + hill_pack.zip, watchdog ON, shared lab lock, clean stops, snapshot to $S/runs_hill/<n>.
#   bash cycle_hill.sh <n> [modes] [folder with hill_pack.zip, report.json, target.npz]      modes, comma separated:
#   dims   = start from the Nether must refuse          owner = a named cow and a villager in the tunnel, a chest cart: must stop and list them, nothing changed
#   crash  = the server is stopped in the middle of the work, started again: the run must finish by itself; then a second break, reset typed in the Nether, start again
#   veh    = an assembled test vehicle stands in tunnel 1: must stop and say so
#   hard   = the server is killed two seconds after the Done line (the chunks are written to the disk only minutes later), started again; reset + start must give the finished hill
#   player = a logged-in test player (lab mod colonylab.jar of the colony helper, taken out again at the end) stands in the tunnel when the work is started: he is asked to leave every 15 seconds,
#            the line about the vehicle in the gate comes once, the work starts by itself when he is on the pad
#   second = start again after the run (must refuse), reset + start (checks and repairs)
S=/tmp/claude-0/s/964308353904/scratchpad; D=$S/lab-hill; N=$1; MODE=${2:-second}; P=${3:-$S/base/build/out}
[ -n "$N" ] || { echo "usage: cycle_hill.sh <n> [modes] [folder]"; exit 2; }
R=$S/runs_hill/$N; mkdir -p $R
# bash reads a script while it runs: work from an own copy, and test exactly the pack that was there when the run was asked for
if [ -z "$HILL_COPY" ]; then
  cp "$S/base/build/cycle_hill.sh" $R/driver.sh; cp $S/base/build/start_hill.sh $R/start.sh; cp $P/hill_pack.zip $P/target.npz $P/report.json $R/
  cp $S/base/build/{hill,design,d_core,d_inside,d_gates,d_outside,d_life,layout_phase1,hilllib,packer,replay}.py $R/ 2>/dev/null
  HILL_COPY=1 exec bash $R/driver.sh "$@"
fi
P=$R; LOG=$R/cycle.log; exec >>$LOG 2>&1
say(){ echo "$(date -u +%T) $*"; }
MINE=0; RES=OK
mypids(){ for p in $(pgrep -f 'neoforge/21.1.268/unix_args'); do [ "$(readlink /proc/$p/cwd 2>/dev/null)" = "$D" ] && echo $p; done; }
SAVED='ThreadedAnvilChunkStorage: All dimensions are saved'
stopserver(){
  [ -n "$(mypids)" ] || return 0
  say "stopping the server (clean)"; echo stop > $D/in
  for i in $(seq 1 150); do grep -aq "$SAVED" $D/out.txt && break; sleep 2; done
  grep -aq "$SAVED" $D/out.txt && say "saved cleanly" || { say "WARNING: no clean-save line"; RES=FAILED; }
  sleep 5; for i in $(seq 1 15); do [ -z "$(mypids)" ] && break; sleep 1; done
  for p in $(mypids); do kill -9 $p; say "ended leftover java $p"; done
  [ -f $D/hold.pid ] && kill $(cat $D/hold.pid) 2>/dev/null
  cat $D/out.txt >> $R/console.txt; sleep 2
}
boot(){
  rm -f $D/out.txt; nohup setsid bash $R/start.sh $D >/dev/null 2>&1 &
  for i in $(seq 1 240); do grep -aq 'Done (' $D/out.txt 2>/dev/null && break; sleep 2; done
  grep -aq 'Done (' $D/out.txt 2>/dev/null || { say "BOOT FAILED"; tail -30 $D/out.txt; exit 1; }
  say "booted: $(grep -a -m1 'Done (' $D/out.txt | cut -c1-120)"; sleep ${1:-10}
}
finish(){
  if [ $MINE = 1 ]; then stopserver; [ -n "$TICKPID" ] && kill $TICKPID 2>/dev/null
    grep -q '^hill' $S/lab.lock.d/owner 2>/dev/null && rm -rf $S/lab.lock.d && say "lock released"; fi
  say "driver end (result: ${RESULT:-FAILED})"
}
trap finish EXIT
say "=== hill cycle $N ($MODE) start; pack $(python3 -c "import json;print(json.load(open('$P/report.json'))['version'])"); waiting for the lock"
until mkdir $S/lab.lock.d 2>/dev/null; do sleep 5; done; echo "hill $(date -u +%T)" > $S/lab.lock.d/owner; MINE=1; say "lock taken"
free -m | sed -n 2p; rm -f $R/console.txt
rm -rf $D/world; mkdir -p $D/world/region $D/world/entities $D/world/sublevels $D/world/datapacks $D/world/data
W=${WORLD:-$S/runs/6/world}; cp $W/region/*.mca $D/world/region/; cp $W/entities/*.mca $D/world/entities/; cp $W/sublevels/* $D/world/sublevels/ 2>/dev/null; cp -r $W/data/. $D/world/data/; rm -f $D/world/data/chunks.dat
cp $S/fresh/level.dat $D/world/; cp $P/hill_pack.zip $D/world/datapacks/; cp ${AIRZIP:-$S/runs/6/airbase_terrain.zip} $D/world/datapacks/airbase_terrain.zip
sed -i 's/^max-tick-time=.*/max-tick-time=60000/; s/^server-port=.*/server-port=25597/' $D/server.properties
rm -f $D/mods/colonylab.jar; if echo ",$MODE," | grep -q ",player,"; then cp $S/colony-cmd/labmod/colonylab.jar $D/mods/ && say "lab mod with the test player is in"; fi
say "world = $W (after the airbase run); zip sha256 $(sha256sum $R/hill_pack.zip | cut -c1-64)"
boot
say "datapack / function load problems in the boot log:"
grep -a -iE 'hill_pack|hill:|Failed to load function|mcfunction|Whilst parsing command|Couldn.t load (function|tag)' $D/out.txt | grep -av 'loot_table' | cut -c1-300 | head -20
grep -a -iE 'Failed to load function|Couldn.t load tag hill' $D/out.txt | grep -aqi hill && { say "PACK DID NOT LOAD CLEANLY"; RES=FAILED; }
OUT=""
run(){ local label="$1" to="$2" pat="$3" cmd="$4" m t=0 hit=1
  m=$(stat -c %s $D/out.txt); echo "$cmd" > $D/in
  while [ $t -lt $to ]; do sleep 1; t=$((t+1)); OUT=$(tail -c +$((m+1)) $D/out.txt); echo "$OUT" | grep -aqE "$pat" && { hit=0; break; }; done
  say "CMD[$label] $cmd   (${t}s)"
  if [ -n "$OUT" ]; then echo "$OUT" | grep -av 'Percentiles\|Average time per tick\|Target tick rate\|running normally' | head -${5:-6} | cut -c1-420 | sed 's/^/    REPLY: /'; else say "    (no console output within $to s)"; fi
  return $hit
}
q(){ echo "$1" > $D/in; sleep ${2:-0.25}; }
count(){ echo "$OUT" | grep -ao 'count: [0-9]*' | tail -1 | grep -o '[0-9]*'; }
expect(){ local label="$1" to="$2" pat="$3" cmd="$4" m t=0 hit=1 new
  m=$(stat -c %s $D/out.txt); [ -n "$cmd" ] && echo "$cmd" > $D/in; say "CMD[$label] $cmd"
  while [ $t -lt $to ]; do sleep 1; t=$((t+1)); new=$(tail -c +$((m+1)) $D/out.txt | grep -a '\[Hill\]'); echo "$new" | grep -aqE "$pat" && { hit=0; break; }; done
  sleep 1; tail -c +$((m+1)) $D/out.txt | grep -a '\[Hill\]' | grep -av 'Running function' | sed 's/.*\[Not Secure\] //' | cut -c1-330 | sed 's/^/    SAY: /' | head -${5:-30}
  [ $hit = 0 ] && say "PASS: $label (after ${t} s)" || { say "TEST FAILED: $label (nothing matching '$pat' in $to s)"; RES=FAILED; }
  return $hit
}
has(){ echo ",$MODE," | grep -q ",$1,"; }
PAD='forceload add -1216 4848 -1169 4879'; PADLIST='[-74, 303][-74, 304][-75, 303][-75, 304][-76, 303][-76, 304]'       # six chunks round the owner's pad are loaded by hand, as if he stood there: the pack must leave exactly these
noforce(){ run "forceload query ($1)" 20 'orce loaded' 'forceload query'; [ "$(echo "$OUT" | grep -a 'orce loaded' | grep -aoE '\[-?[0-9]+, -?[0-9]+\]' | sort | tr -d '\n')" = "$PADLIST" ] && say "PASS: only the owner's six chunks are forced ($1)" || { say "TEST FAILED: FORCELOADS WRONG: $1"; RES=FAILED; }; }
unall(){ run "$1" 30 'Unmarked|orce load' 'forceload remove -1312 4672 -1121 4927'; sleep 2; q "$PAD" 1; }
vehicles(){ run "assembled vehicles ($1)" 20 'sub-levels' 'sable info @e[x=-1300..-900,z=4500..5150]' 24; VEH=$(echo "$OUT" | grep -ao 'Found [0-9]* sub-level' | grep -o '[0-9]*' | tail -1); VEH=${VEH:-0}; }
run "datapack list" 20 'data pack' 'datapack list'; echo "$OUT" | grep -aq 'hill_pack' || { say "PACK NOT LISTED"; RES=FAILED; }
run "the owner's pad is loaded by hand" 30 'Marked|orce load' "$PAD"; sleep 10; noforce before; vehicles before; V0=$VEH; say "vehicles before: $V0"
# inner functions typed by hand must do nothing: a gravel cell of the first step stays gravel
run "forceload a gravel cell" 30 'Marked|orce load' 'forceload add -1269 4873'; sleep 4; q 'function hill:s_g0' 1; q 'function hill:tick' 1
run "gravel still there?" 20 'Test passed|Test failed' 'execute if block -1269 72 4873 minecraft:gravel'; echo "$OUT" | grep -aq 'Test passed' && say "PASS: an inner function typed by hand does nothing" || { say "TEST FAILED: an inner function typed by hand changed the world"; RES=FAILED; }
run "forceload remove the gravel cell" 30 'Unmarked|orce load' 'forceload remove -1269 4873'; sleep 2
if has dims; then expect "start from the Nether must refuse" 20 'Not started: this only works in the normal world' 'execute in minecraft:the_nether run function hill:start'; noforce "after the refused start"; fi
if has owner; then
  run "forceload for the test animals" 30 'Marked|orce load' 'forceload add -1232 4776 -1201 4807'; sleep 8
  q 'summon minecraft:cow -1210.5 70 4790.5 {Tags:["hitest"],CustomName:"\"Bessie\"",PersistenceRequired:1b}'; q 'summon minecraft:villager -1212.5 70 4800.5 {Tags:["hitest"]}'; q 'summon minecraft:chest_minecart -1204.5 70 4795.5 {Tags:["hitest"]}'
  run "somebody's things standing there" 20 'Test passed|Test failed' 'execute if entity @e[tag=hitest]'
  M=$(stat -c %s $D/out.txt); expect "start with somebody's things there must stop" 120 'STOPPED, nothing was changed: the named or tame' 'function hill:start'
  NL=$(tail -c +$((M+1)) $D/out.txt | grep -ac 'In the work area:'); [ "$NL" = 3 ] && say "PASS: all 3 things are listed" || { say "TEST FAILED: listed $NL of 3"; RES=FAILED; }
  q 'execute as @e[tag=hitest] at @s run tp @s ~ -400 ~' 6; run "forceload remove" 30 'Unmarked|orce load' 'forceload remove -1232 4776 -1201 4807'; sleep 2; noforce "after the refused start 2"
fi
if has veh; then
  run "forceload for a test vehicle" 30 'Marked|orce load' 'forceload add -1240 4800 -1217 4831'; sleep 8
  q 'fill -1231 70 4812 -1228 71 4817 minecraft:iron_block' 1; run "a test vehicle in tunnel 1" 20 'Assembled|ouldn|rror|ncorrect|nknown' 'sable assemble area -1231 70 4812 -1228 71 4817'; sleep 3
  run "it is there" 30 'sub-levels' 'sable info @e[x=-1240..-1217,z=4800..4831]' 12; echo "$OUT" | grep -aq 'Found 1 ' || { say "TEST FAILED: no test vehicle"; RES=FAILED; }
  run "forceload remove" 30 'Unmarked|orce load' 'forceload remove -1240 4800 -1217 4831'; sleep 8
  expect "start with a vehicle where something will be built must stop" 200 'STOPPED, nothing was changed: an assembled vehicle' 'function hill:start'; sleep 2; noforce "after the start refused for the vehicle"
  run "forceload to take it out" 30 'Marked|orce load' 'forceload add -1240 4800 -1217 4831'; sleep 8; run "test vehicle removed" 20 'Removed|sub-levels|rror' 'sable remove @e[x=-1240..-1217,z=4800..4831]'; run "forceload remove 2" 30 'Unmarked|orce load' 'forceload remove -1240 4800 -1217 4831'; sleep 2
fi
run "forceload zoo" 30 'Marked|orce load' 'forceload add -1312 4672 -1121 4927'; sleep 15
q 'summon minecraft:cow -1210.5 70 4800.5 {Tags:["hizoo"],PersistenceRequired:1b}'; q 'summon minecraft:pig -1225.5 70 4700.5 {Tags:["hizoo"],PersistenceRequired:1b}'; q 'summon minecraft:zombie -1250.5 70 4860.5 {Tags:["himon"],PersistenceRequired:1b,ArmorItems:[{},{},{},{id:"minecraft:iron_helmet",count:1}]}'; q 'summon minecraft:skeleton -1211.5 70 4830.5 {Tags:["himon"],PersistenceRequired:1b}'
run "items before" 20 'Test passed|Test failed' 'execute if entity @e[type=minecraft:item]'; I0=$(count); I0=${I0:-0}
q 'data modify storage hilltest m set value 1b'; unall "forceload remove zoo"; sleep 1
M0=$(stat -c %s $D/out.txt); T0=$(date +%s.%N)
if has hard; then
  expect "start (the server will be killed right after the Done line)" 300 'Done\. Self-check passed|PROBLEM|STOPPED' 'function hill:start'; sleep 2
  say "--- the server is killed two seconds after Done, as in a crash: most of the new land is not on the disk yet, but the notes of the pack may be"; for p in $(mypids); do kill -9 $p; done; kill $(cat $D/hold.pid) 2>/dev/null; cat $D/out.txt >> $R/console.txt; sleep 5
  boot 1; m0=$(stat -c %s $D/out.txt); for i in $(seq 1 90); do sleep 1; tail -c +$((m0+1)) $D/out.txt | grep -a '\[Hill\]' | grep -aqE 'Done\. Self-check passed|PROBLEM|STOPPED' && break; done
  say "what the pack says by itself after the restart (within $i s):"; grep -a '\[Hill\]' $D/out.txt | sed 's/.*\[Not Secure\] //' | cut -c1-300 | sed 's/^/    SAY: /' | head -20
  run "forceload to look at the record" 30 'Marked|orce load' 'forceload add -1312 4672 -1121 4927'; sleep 12
  expect "start after the crash: says that parts are missing, or that it is built" 30 'PROBLEM: my record says|Already built|Already running|Done\. Self-check passed' 'function hill:start'; unall "forceload remove that"
  expect "reset after the power cut" 15 '\] Reset\.' 'function hill:reset'; expect "start again after the power cut" 300 'Done\. Self-check passed|PROBLEM|STOPPED' 'function hill:start'; tail -30 $D/out.txt | grep -a '\[Hill\]' | grep -aq 'Done\. Self-check passed' || { say "TEST FAILED: no Done line"; RES=FAILED; }
  q "$PAD" 2; noforce "after the power cut"
elif has crash; then
  if has player; then
    run "a player joins" 60 'LAB joined|LAB command failed' 'lab join Tester survival'; sleep 4; q 'effect give Tester minecraft:resistance 120 4 true'; q 'tp Tester -1206.5 69 4820.5' 2; run "where he stands" 10 'entity data' 'data get entity Tester Pos'
    MP=$(stat -c %s $D/out.txt); expect "he is asked to leave and nothing starts" 60 'Tester is standing in the work area' 'function hill:start'; sleep 38
    NP=$(tail -c +$((MP+1)) $D/out.txt | grep -a '\[Hill\]' | grep -ac 'Tester is standing in the work area'); NV=$(tail -c +$((MP+1)) $D/out.txt | grep -a '\[Hill\]' | grep -ac 'A vehicle stands in the opening'); NB=$(tail -c +$((MP+1)) $D/out.txt | grep -ac 'Area loaded. Building')
    say "in about 40 s: asked to leave $NP times, the vehicle line $NV times, started $NB times"; [ "$NP" -ge 3 ] && [ "$NP" -le 4 ] && [ "$NV" -le 1 ] && [ "$NB" = 0 ] && say "PASS: he is asked again every 15 s, the vehicle line does not repeat, nothing starts" || { say "TEST FAILED: the lines while somebody stands there"; RES=FAILED; }
    expect "start (to be interrupted): he walks onto the pad, the work starts by itself" 30 'Area loaded. Building' 'tp Tester -1180.5 69 4862.5'
  else expect "start (to be interrupted)" 120 'Area loaded. Building' 'function hill:start'; fi; sleep 4; run "step reached" 10 'has [0-9]+|none is set' 'scoreboard players get step hil'; stopserver
  say "--- the server is started again and left alone"; boot 1; expect "the interrupted run finishes by itself" 300 'Done\. Self-check passed|PROBLEM' ''; grep -aq 'Done\. Self-check passed' $D/out.txt || RES=FAILED
  sleep 2; noforce "after the interrupted run"
else
  ( while true; do echo 'tick query' > $D/in; sleep 1; done ) & TICKPID=$!
  echo 'function hill:start' > $D/in; say "CMD[start] function hill:start"; DONE=0
  for i in $(seq 1 600); do sleep 1; NEW=$(tail -c +$((M0+1)) $D/out.txt | grep -a '\[Hill\]'); echo "$NEW" | grep -aqE 'Done\. Self-check passed' && { DONE=1; break; }; echo "$NEW" | grep -aqE 'PROBLEM|STOPPED' && { DONE=2; break; }; done
  T1=$(date +%s.%N); sleep 3; kill $TICKPID 2>/dev/null; TICKPID=""
  say "run ended after $(python3 -c "print(round($T1-$T0,1))") s wall (state $DONE: 1 = done line seen, 2 = PROBLEM or STOPPED, 0 = timeout)"
  tail -c +$((M0+1)) $D/out.txt | grep -a '\[Hill\]' | sed 's/.*\[Not Secure\] //' | cut -c1-330 | sed 's/^/    SAY: /'
  [ $DONE = 1 ] && say "PASS: the run ends with the Done line" || { say "TEST FAILED: no Done line"; RES=FAILED; }
  say "Can't keep up lines during the run:"; tail -c +$((M0+1)) $D/out.txt | grep -a "Can't keep up" | cut -c1-200 | sed 's/^/    /'
  say "longest single tick: $(tail -c +$((M0+1)) $D/out.txt | grep -ao 'P99: [0-9.]*ms' | sed 's/P99: //;s/ms//' | sort -n | tail -1) ms"
  say "errors / exceptions / watchdog during the run:"; tail -c +$((M0+1)) $D/out.txt | grep -aE 'ERROR|FATAL|Exception|rror executing|Failed to|stopped due to limit' | grep -av 'tick query' | cut -c1-300 | sort | uniq -c | sort -rn | head -15
  noforce "after run"
fi
run "forceload to look" 30 'Marked|orce load' 'forceload add -1312 4672 -1121 4927'; sleep 12
run "falling blocks" 20 'Test passed|Test failed' 'execute if entity @e[type=minecraft:falling_block]'; [ -z "$(count)" ] && say "PASS: no falling blocks" || { say "TEST FAILED: falling blocks $(count)"; RES=FAILED; }
run "items after" 20 'Test passed|Test failed' 'execute if entity @e[type=minecraft:item]'; I1=$(count); I1=${I1:-0}; [ "$I1" -le "$I0" ] && say "PASS: no new items on the floor ($I0 before, $I1 after)" || { say "note: items $I0 before, $I1 after (loot of wild animals and hens counts too; labcheck part 5 decides from the saved world)"; q 'execute as @e[type=minecraft:item] run data get entity @s Item' 1; q 'execute as @e[type=minecraft:item] run data get entity @s Pos' 1; tail -40 $D/out.txt | grep -a 'entity data' | cut -c1-200; }
run "test animals alive" 20 'Test passed|Test failed' 'execute if entity @e[tag=hizoo]'; [ "$(count)" = 2 ] && say "PASS: both test animals are alive" || { say "TEST FAILED: test animals $(count)"; RES=FAILED; }
run "test monsters gone" 20 'Test passed|Test failed' 'execute if entity @e[tag=himon]'; [ -z "$(count)" ] && say "PASS: the test monsters are gone" || say "note: test monsters left: $(count)"
q 'execute as @e[tag=hizoo] run data get entity @s Pos' 1; tail -6 $D/out.txt | grep -a 'entity data' | cut -c60-200
# the two small steel doors: each button must open its door (a pressed button is set by hand here; the block over the door is changed and put back so that the door looks at its neighbours, as a real press makes it do)
door(){ local n="$1" x=$2 z=$3 bx=$4 bz=$5 f=$6 top=$7
  q "setblock $bx 70 $bz minecraft:stone_button[face=wall,facing=$f,powered=true]" 0.4; q "setblock $x 71 $z minecraft:stone" 0.4; q "setblock $x 71 $z minecraft:$top" 0.4
  run "door $n open?" 20 'Test passed|Test failed' "execute if block $x 69 $z minecraft:iron_door[open=true]"; echo "$OUT" | grep -aq 'Test passed' && say "PASS: the button opens the door ($n)" || { say "TEST FAILED: the button does not open the door ($n)"; RES=FAILED; }
  q "setblock $bx 70 $bz minecraft:stone_button[face=wall,facing=$f,powered=false]" 0.4; q "setblock $x 71 $z minecraft:stone" 0.4; q "setblock $x 71 $z minecraft:$top" 0.4
  run "door $n closed again?" 20 'Test passed|Test failed' "execute if block $x 69 $z minecraft:iron_door[open=false]"; echo "$OUT" | grep -aq 'Test passed' && say "PASS: and it closes again ($n)" || { say "TEST FAILED: the door stays open ($n)"; RES=FAILED; }
}
door "east, outside" -1164 4795 -1163 4795 north polished_deepslate; door "east, inside" -1164 4795 -1165 4796 west polished_deepslate; door "main, outside" -1197 4849 -1196 4849 north sea_lantern; door "main, inside" -1197 4849 -1198 4850 west sea_lantern
if [ "$(python3 -c "import json;r=json.load(open('$P/report.json'));print(any(p[0]==[-1218,70,4679] for p in r['probes']))")" = True ]; then door "north, outside" -1217 4692 -1217 4691 west polished_deepslate; door "north, inside" -1217 4692 -1218 4693 south polished_deepslate
  run "the whole ladder is there" 20 'Test passed|Test failed' 'execute if blocks -1218 69 4679 -1218 74 4679 -1218 69 4679 all if block -1218 69 4679 minecraft:ladder[facing=south] if block -1218 74 4679 minecraft:ladder[facing=south]'; echo "$OUT" | grep -aq 'Test passed' && say "PASS: ladder" || { say "TEST FAILED: ladder"; RES=FAILED; }
fi
unall "forceload remove look"; vehicles after; [ "$VEH" = "$V0" ] && say "PASS: $VEH vehicles as before" || { say "TEST FAILED: vehicles $V0 before, $VEH after"; RES=FAILED; }
run "storage" 20 'storage|Storage' 'data get storage hill:base'
if has second; then
  expect "second start must refuse" 15 'Already built' 'function hill:start'
  run "forceload the halls" 30 'Marked|orce load' 'forceload add -1312 4672 -1121 4927'; sleep 12; expect "second start with the halls loaded must refuse too" 15 'Already built' 'function hill:start'
  q 'setblock -1227 82 4730 minecraft:stone' 1; expect "a hill that is not there must not be called built" 15 'PROBLEM: my record says' 'function hill:start'; q 'setblock -1227 82 4730 minecraft:deepslate_tiles' 1
  expect "with the block back it is built again" 15 'Already built' 'function hill:start'; unall "forceload remove the halls"
  expect "reset, typed in the Nether" 15 '\] Reset\.' 'execute in minecraft:the_nether run function hill:reset'
  expect "start again after reset only checks and repairs" 300 'Done\. Self-check passed|PROBLEM|STOPPED' 'function hill:start'; tail -30 $D/out.txt | grep -a '\[Hill\]' | grep -aq 'Done\. Self-check passed' || { say "TEST FAILED: no Done line"; RES=FAILED; }
  sleep 2; noforce "after the second run"
  # as if the houses stood: something built stands where a yellow mark was. A repair must be refused and the hill must still count as finished
  run "forceload a mark" 30 'Marked|orce load' 'forceload add -1230 4817'; sleep 4; q 'setblock -1230 69 4817 minecraft:bookshelf' 1; run "forceload remove a mark" 30 'Unmarked|orce load' 'forceload remove -1230 4817'; q 'function hill:reset' 2
  expect "a repair is refused when houses stand on the lots" 120 'STOPPED, nothing was changed: houses stand' 'function hill:start'
  run "finished flag after the refusal" 20 'Test passed|Test failed' 'execute if data storage hill:state {done:1b}'; echo "$OUT" | grep -aq 'Test passed' && say "PASS: the hill still counts as finished" || { say "TEST FAILED: the finished flag is gone"; RES=FAILED; }
  run "forceload a mark" 30 'Marked|orce load' 'forceload add -1230 4817'; sleep 4; q 'setblock -1230 69 4817 minecraft:yellow_concrete' 1; run "forceload remove a mark" 30 'Unmarked|orce load' 'forceload remove -1230 4817'; sleep 2; noforce "after the refused repair"
fi
stopserver; rm -f $D/mods/colonylab.jar; RESULT=$RES
rm -rf $S/lab.lock.d; MINE=0; say "lock released"
rm -rf $R/world; mkdir -p $R/world/region $R/world/entities; cp $D/world/region/r.-3.9.mca $R/world/region/; cp $D/world/entities/r.-3.9.mca $R/world/entities/ 2>/dev/null; cp $D/world/level.dat $R/world/; cp -r $D/world/data $R/world/; cp -r $D/world/sublevels $R/world/ 2>/dev/null
say "snapshot in $R ($(du -sh $R | cut -f1))"; say "driver end (result: $RESULT)"
trap - EXIT
