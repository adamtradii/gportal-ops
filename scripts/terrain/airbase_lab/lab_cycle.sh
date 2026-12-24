#!/bin/bash
# Lab cycle of the pack engineer (from cycle 5 on; the pack removes the floating wheels itself): fresh world copy + the datapack, watchdog ON (max-tick-time=60000),
# shared lab lock, clean stops, snapshot to $S/runs/<n>.   bash cycle5.sh <n> [modes]   modes, comma separated:
#   types   = one wild animal of every type in the pack's lists: none may be taken for somebody's pet
#   dims    = start from the Nether and from the End must refuse
#   owner   = a named cow, tame wolf and horse, villager, boat and armour stand in the area: must stop, list all six, leave the wheels alone
#   zoo     = tagged wild test animals all over the work area before the real start: every one must be alive afterwards
#   crash   = one chunk is force-loaded by hand; the server is stopped in the middle of the land work, started again, reset (typed in the Nether), started;
#             stopped once more while the trees are planted, started again and left alone: the run must finish by itself; only the chunk of the hand stays forced
#   second  = after the run: start again (must refuse), terra:reset + terra:start (must only re-check)
#   break   = failure paths: airbase refused, area never loads, area unloaded, one wrong mega torch
S=/tmp/claude-0/s/964308353904/scratchpad; D=$S/labsrv; T=$S/terra; N=$1; MODE=${2:-second}
[ -n "$N" ] || { echo "usage: cycle5.sh <n> [modes]"; exit 2; }
R=$S/runs/$N; mkdir -p $R; LOG=$R/cycle.log; exec >>$LOG 2>&1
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
  rm -f $D/out.txt; nohup setsid bash $S/start.sh $D >/dev/null 2>&1 &
  for i in $(seq 1 200); do grep -aq 'Done (' $D/out.txt 2>/dev/null && break; sleep 2; done
  grep -aq 'Done (' $D/out.txt 2>/dev/null || { say "BOOT FAILED"; tail -30 $D/out.txt; exit 1; }
  say "booted: $(grep -a -m1 'Done (' $D/out.txt | cut -c1-120)"; sleep ${1:-10}
}
finish(){
  if [ $MINE = 1 ]; then stopserver; [ -n "$TICKPID" ] && kill $TICKPID 2>/dev/null
    grep -q '^pack' $S/lab.lock.d/owner 2>/dev/null && rm -rf $S/lab.lock.d && say "lock released"; fi
  say "driver end (result: ${RESULT:-FAILED})"
}
trap finish EXIT
P=${PACKDIR:-$T}
say "=== cycle $N ($MODE) start; pack $(python3 -c "import json;print(json.load(open('$P/placement.json'))['version'])"); waiting for lock"
until mkdir $S/lab.lock.d 2>/dev/null; do sleep 5; done; echo "pack $(date -u +%T)" > $S/lab.lock.d/owner; MINE=1; say "lock taken"
if pgrep -f 'neoforge/21.1.268/unix_args' >/dev/null; then say "another server is running without the lock: giving up"; MINE=0; rm -rf $S/lab.lock.d; exit 1; fi
free -m | sed -n 2p; rm -f $R/console.txt
rm -rf $D/world; mkdir -p $D/world/region $D/world/entities $D/world/sublevels $D/world/datapacks
cp $S/fresh/region/*.mca $D/world/region/; cp $S/fresh/entities/*.mca $D/world/entities/; cp $S/fresh/sable/sublevels/* $D/world/sublevels/ 2>/dev/null
cp $S/fresh/level.dat $D/world/; cp $P/airbase_terrain.zip $D/world/datapacks/
sed -i 's/^max-tick-time=.*/max-tick-time=60000/' $D/server.properties; say "server.properties: $(grep max-tick-time $D/server.properties)"
cp $P/airbase_terrain.zip $P/plan2.npz $P/placement.json $P/gen_report.json $P/pred.npz $P/pred.pkl.gz $R/; cp $S/road/routes.json $T/veg_source.py $T/gen2.py $R/
say "world reset from $S/fresh ($(cat $S/fresh/READY)); zip sha256 $(sha256sum $R/airbase_terrain.zip | cut -c1-64)"
boot
say "server.properties as the server has it: $(grep max-tick-time $D/server.properties)"
say "datapack / function load problems in the boot log:"
grep -a -iE 'airbase_terrain|terra:|Failed to load function|mcfunction|Whilst parsing command|Couldn.t load (function|tag)' $D/out.txt | grep -av 'loot_table' | cut -c1-300 | head -20
grep -a -iE 'Failed to load function|Couldn.t load tag terra' $D/out.txt | grep -aqi terra && { say "PACK DID NOT LOAD CLEANLY"; RES=FAILED; }
OUT=""
run(){                                                # run <label> <timeout s> <reply regex> <command>
  local label="$1" to="$2" pat="$3" cmd="$4" m t=0 hit=1
  m=$(stat -c %s $D/out.txt); echo "$cmd" > $D/in
  while [ $t -lt $to ]; do sleep 1; t=$((t+1)); OUT=$(tail -c +$((m+1)) $D/out.txt); echo "$OUT" | grep -aqE "$pat" && { hit=0; break; }; done
  say "CMD[$label] $cmd   (${t}s)"
  if [ -n "$OUT" ]; then echo "$OUT" | grep -av 'Percentiles\|Average time per tick\|Target tick rate\|running normally' | head -${5:-6} | cut -c1-420 | sed 's/^/    REPLY: /'; else say "    (no console output within $to s)"; fi
  return $hit
}
q(){ echo "$1" > $D/in; sleep ${2:-0.25}; }
count(){ echo "$OUT" | grep -ao 'count: [0-9]*' | tail -1 | grep -o '[0-9]*'; }
expect(){                                             # expect <label> <timeout s> <regex that must come in the pack's own lines> <command>
  local label="$1" to="$2" pat="$3" cmd="$4" m t=0 hit=1 new
  m=$(stat -c %s $D/out.txt); [ -n "$cmd" ] && echo "$cmd" > $D/in; say "CMD[$label] $cmd"
  while [ $t -lt $to ]; do sleep 1; t=$((t+1)); new=$(tail -c +$((m+1)) $D/out.txt | grep -a '\[Airbase\]'); echo "$new" | grep -aqE "$pat" && { hit=0; break; }; done
  sleep 1; tail -c +$((m+1)) $D/out.txt | grep -a '\[Airbase\]' | grep -av 'Running function' | sed 's/.*\[Not Secure\] //' | cut -c1-330 | sed 's/^/    SAY: /' | head -${5:-30}
  [ $hit = 0 ] && say "PASS: $label (after ${t} s)" || { say "TEST FAILED: $label (nothing matching '$pat' in $to s)"; RES=FAILED; }
  return $hit
}
has(){ echo ",$MODE," | grep -q ",$1,"; }
noforce(){ run "forceload query ($1)" 20 'orce loaded' 'forceload query'; echo "$OUT" | grep -aq 'No force loaded' && say "PASS: no chunk stays forced ($1)" || { say "TEST FAILED: FORCELOADS LEFT: $1"; RES=FAILED; }; }
handonly(){ run "forceload query ($1)" 20 'orce loaded' 'forceload query'; echo "$OUT" | grep -aqE 'A force loaded chunk was found in Overworld at: \[-69, 300\]' && say "PASS: only the chunk forced by hand stays forced ($1)" || { say "TEST FAILED: forced chunks after $1"; RES=FAILED; }; }
gonevoid(){ q "execute as @e[tag=$1] at @s run tp @s ~ -400 ~"; sleep ${2:-6}; run "test things taken out" 20 'Test passed|Test failed' "execute if entity @e[tag=$1]"; echo "$OUT" | grep -aq 'Test failed' || { say "TEST FAILED: test things still there"; RES=FAILED; }; }
run "datapack list" 20 'data pack' 'datapack list'; echo "$OUT" | grep -aq 'airbase_terrain' || { say "PACK NOT LISTED"; RES=FAILED; }
run "commandModificationBlockLimit" 10 'amerule' 'gamerule commandModificationBlockLimit'
noforce before
if has dims; then
  expect "start from the Nether must refuse" 20 'Not started: this only works in the normal world' 'execute in minecraft:the_nether run function terra:start'
  expect "start from the End must refuse" 20 'Not started: this only works in the normal world' 'execute in minecraft:the_end run function terra:start'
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
  run "forceload for the test animals" 30 'Marked|orce load' 'forceload add -1168 4784 -1057 4911'; sleep 12
  q 'summon minecraft:cow -1100.5 71 4800.5 {Tags:["abtest"],CustomName:"\"Bessie\"",PersistenceRequired:1b}'
  q 'summon minecraft:wolf -1080.5 71 4900.5 {Tags:["abtest"],Owner:[I;1,2,3,4],Sitting:1b}'
  q 'summon minecraft:horse -1120.5 71 4850.5 {Tags:["abtest"],Tame:1b}'
  q 'summon minecraft:armor_stand -1090.5 71 4850.5 {Tags:["abtest"]}'
  q 'summon minecraft:villager -1095.5 71 4810.5 {Tags:["abtest"]}'
  q 'summon minecraft:boat -1096.5 71 4815.5 {Tags:["abtest"]}'
  run "somebody's things standing there" 20 'Test passed|Test failed' 'execute if entity @e[tag=abtest]'
  run "forceload remove" 30 'Unmarked|orce load' 'forceload remove -1168 4784 -1057 4911'; M=$(stat -c %s $D/out.txt)
  expect "start with somebody's animals there must stop" 300 'STOPPED, nothing was changed: the named or tame' 'function terra:start'
  NL=$(tail -c +$((M+1)) $D/out.txt | grep -ac 'In the work area:'); [ "$NL" = 6 ] && say "PASS: all 6 things are listed" || { say "TEST FAILED: listed $NL of 6"; RES=FAILED; }
  sleep 2; noforce "after the start refused for somebody's things"
  run "storage after the refused start" 20 'torage' 'data get storage terra:airbase'
  run "forceload to take them out" 30 'Marked|orce load' 'forceload add -1168 4784 -1057 4911'; sleep 12
  run "the east wheel wall is still there" 20 'Test passed|Test failed' 'execute if entity @e[type=offroad:borehead_contraption_entity,x=-1161,y=70,z=4843,dx=2,dy=32,dz=29]'; [ "$(count)" = 48 ] && say "PASS: a refused start leaves the wheels alone" || { say "TEST FAILED: wheels $(count)"; RES=FAILED; }
  gonevoid abtest; run "forceload remove 2" 30 'Unmarked|orce load' 'forceload remove -1168 4784 -1057 4911'; sleep 2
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
if has crash; then
  run "one chunk forced by hand before the pack runs" 20 'Marked|orce load' 'forceload add -1100 4800'
  expect "start (to be interrupted in the land work)" 120 'Area loaded. Building' 'function terra:start'
  sleep 14; run "step reached" 10 'has [0-9]+|none is set' 'scoreboard players get step abt'; stopserver
  say "--- the server is started again after the interruption"; boot 10
  run "step after the restart" 10 'has [0-9]+|none is set' 'scoreboard players get step abt'; sleep 3; run "step 3 s later (the run goes on by itself)" 10 'has [0-9]+|none is set' 'scoreboard players get step abt'
  expect "reset, typed in the Nether" 15 '\] Reset\.' 'execute in minecraft:the_nether run function terra:reset'
  sleep 2; handonly "after the reset of a broken run"
  expect "start again (to be interrupted while the trees are planted)" 300 'The airbase is placed' 'function terra:start'
  sleep 3; run "step reached 2" 10 'has [0-9]+|none is set' 'scoreboard players get step abt'; stopserver
  say "--- the server is started again and left alone"; boot 1
  expect "the interrupted run finishes by itself" 300 'Done\. Self-check passed|PROBLEM' ''
  grep -a '\[Airbase\]' $D/out.txt | sed 's/.*\[Not Secure\] //' | cut -c1-300 | sed 's/^/    ALL SAY LINES OF THIS BOOT: /'
  grep -aq 'Done\. Self-check passed' $D/out.txt || RES=FAILED
  sleep 2; handonly "after the run"; run "the hand's chunk is released by hand" 20 'Unmarked|orce load' 'forceload remove -1100 4800'
else
  # ---- the run itself; tick times are sampled every second
  sleep 10                                            # the 100 tick window of the first sample must not hold a slow tick of the boot any more
  M0=$(stat -c %s $D/out.txt); T0=$(date +%s.%N)
  ( while true; do echo 'tick query' > $D/in; sleep 1; done ) & TICKPID=$!
  echo 'function terra:start' > $D/in; say "CMD[start] function terra:start"; DONE=0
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
  q 'forceload remove all'; sleep 2
fi
run "wheels left" 20 'Test passed|Test failed' 'execute if entity @e[type=offroad:borehead_contraption_entity]'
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
  step(){ python3 -c "import json;print([n for n,_ in json.load(open('$R/gen_report.json'))['sequence']].index('$1'))"; }
  setup(){ q 'function terra:reset'; sleep 1; for o in abt abt_run abt_fl; do q "scoreboard objectives add $o dummy"; done; for v in step tries late ptries tplok tpltry fix full; do q "scoreboard players set $v abt 0"; done; q 'scoreboard players set busy abt_run 1'; }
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
  noforce "after the failure paths"
  run "storage at the end" 20 'storage|Storage' 'data get storage terra:airbase'
fi
stopserver; RESULT=$RES
rm -rf $S/lab.lock.d; MINE=0; say "lock released"
rm -rf $R/world; mkdir -p $R/world; cp -r $D/world/region $D/world/entities $D/world/data $D/world/level.dat $R/world/ 2>/dev/null; cp -r $D/world/sublevels $R/world/ 2>/dev/null
say "snapshot in $R ($(du -sh $R | cut -f1))"; say "driver end (result: $RESULT)"
trap - EXIT
