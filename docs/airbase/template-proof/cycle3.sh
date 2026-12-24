#!/bin/bash
# Lab cycle 3 (helper "template"): variant R = pure game rotation of the original, placed with rotation none.
# NEW level folder world3 (fresh regions).  ONLY the target area is force-loaded while R is placed.
#   X1   original clockwise_90 at y 280 -> must be refused ("not loaded")
#   R    terra:military_airbase_rot  none  open air      y 160
#   RG   terra:military_airbase_rot        on grass floor (floor y 119, structure y 120)
#   H    terra:military_airbase_hyb  none  open air      y 200   (hedge: settled capture with raw walls)
#   X2   original clockwise_90 refused again (the far sea was never loaded up to here)
#   S2   control, LAST: far sea force-loaded, original clockwise_90 open air y 240 (same boot as R)
# One boot-run-stop cycle under the shared lab lock.  Everything is logged to cycle3.log.
S=/tmp/claude-0/s/964308353904/scratchpad; D=$S/lab-template; T=$S/template; LOG=$T/cycle3.log
exec >>$LOG 2>&1
say(){ echo "$(date -u +%T) $*"; }
MINE=0
mypids(){ for p in $(pgrep -f 'neoforge/21.1.268/unix_args'); do [ "$(readlink /proc/$p/cwd 2>/dev/null)" = "$D" ] && echo $p; done; }
SAVED='ThreadedAnvilChunkStorage: All dimensions are saved'
finish(){
  if [ $MINE = 1 ]; then
    if [ -n "$(mypids)" ]; then
      say "stopping server"; echo stop > $D/in
      for i in $(seq 1 150); do grep -aq "$SAVED" $D/out.txt && break; sleep 2; done
      grep -aq "$SAVED" $D/out.txt && say "saved cleanly" || say "WARNING: no clean-save line"
      sleep 5
      for i in $(seq 1 10); do [ -z "$(mypids)" ] && break; sleep 1; done
      for p in $(mypids); do kill -9 $p; say "killed leftover java $p"; done
    fi
    [ -f $D/hold.pid ] && kill $(cat $D/hold.pid) 2>/dev/null
    grep -q '^template' $S/lab.lock.d/owner 2>/dev/null && rm -rf $S/lab.lock.d && say "lock released"
  fi
  say "driver end (result: ${RESULT:-FAILED})"
}
trap finish EXIT
say "=== cycle 3 start"
grep -q '^level-name=world3$' $D/server.properties || { say "server.properties does not say world3"; exit 1; }
for f in region/r.-3.9.mca region/r.-2.9.mca region/r.-3.8.mca region/r.-2.8.mca level.dat datapacks/airbase_tpl3.zip; do [ -s $D/world3/$f ] || { say "missing world3/$f"; exit 1; }; done
say "datapack sha256 $(sha256sum $D/world3/datapacks/airbase_tpl3.zip | cut -c1-64)"
say "waiting for lock"
until mkdir $S/lab.lock.d 2>/dev/null; do sleep 5; done; echo "template $(date -u +%T)" > $S/lab.lock.d/owner; MINE=1
say "lock taken; free: $(free -m | awk 'NR==2{print $7}') MB available"
if pgrep -f 'neoforge/21.1.268/unix_args' >/dev/null; then say "another server is running without the lock: giving up"; MINE=0; rm -rf $S/lab.lock.d; exit 1; fi
rm -f $D/out.txt
nohup setsid bash $S/start.sh $D >/dev/null 2>&1 &
for i in $(seq 1 200); do grep -aq 'Done (' $D/out.txt 2>/dev/null && break; sleep 2; done
grep -aq 'Done (' $D/out.txt 2>/dev/null || { say "BOOT FAILED"; tail -30 $D/out.txt; exit 1; }
say "booted: $(grep -a -m1 'Done (' $D/out.txt | cut -c1-120)"; sleep 10
grep -a -iE 'airbase_tpl|Preparing level|level "' $D/out.txt | cut -c1-200 | head -8

# run <label> <timeout s> <reply regex> <command>: send one console command, wait until a new console line matches
# the regex (or the timeout), log every new console line verbatim (first 12).
OUT=""
run(){
  local label="$1" to="$2" pat="$3" cmd="$4" m t=0 hit=1
  m=$(stat -c %s $D/out.txt)
  echo "$cmd" > $D/in
  while [ $t -lt $to ]; do
    sleep 1; t=$((t+1))
    OUT=$(tail -c +$((m+1)) $D/out.txt)
    echo "$OUT" | grep -aqE "$pat" && { hit=0; break; }
  done
  say "CMD[$label] $cmd   (${t}s)"
  if [ -n "$OUT" ]; then echo "$OUT" | head -12 | cut -c1-330 | sed 's/^/    REPLY: /'; else say "    (no console output within $to s)"; fi
  return $hit
}
BAD='Failed to place template|There is no template with id|out of this world|Unknown or incomplete command|Incorrect argument for command|Too many blocks in the specified area|No blocks were filled|Invalid'
# retry <label> <tries> <success regex> <command>: repeat while the reply says the position is not loaded.
retry(){
  local label="$1" tries="$2" ok="$3" cmd="$4" n=0
  while [ $n -lt $tries ]; do
    n=$((n+1)); run "$label try $n" 240 "$ok|not loaded|$BAD" "$cmd"
    echo "$OUT" | grep -aqE "$ok" && return 0
    echo "$OUT" | grep -aq 'not loaded' || { say "UNEXPECTED reply for $label"; return 1; }
    sleep 5
  done
  say "gave up on $label after $tries tries"; return 1
}
OKT='Loaded template'
RES=OK
run "datapack list enabled" 20 'data pack' 'datapack list enabled'
echo "$OUT" | grep -ao 'file/airbase_tpl3.zip' | head -1 | sed 's/^/    enabled: /'
run "forceload query (before)" 20 'orce loaded' 'forceload query'
echo "$OUT" | grep -aq 'No force loaded chunks' || { say "NOTE: force-loaded chunks were left over; removing them"; run "forceload remove all" 20 'orce load' 'forceload remove all'; sleep 30; }
# target area only: chunks x -71..-61, z 287..316 (330 chunks) in two commands
run "forceload target A" 30 'Marked|orce load' 'forceload add -1136 4592 -961 4847'
run "forceload target B" 30 'Marked|orce load' 'forceload add -1136 4848 -961 5071'
sleep 15
run "forceload query (target only)" 20 'orce loaded' 'forceload query'
say "force-loaded chunk count in the reply: $(echo "$OUT" | grep -ao '\[-\?[0-9]*, -\?[0-9]*\]' | wc -l)"
run "probe target NW corner" 20 'Test passed|Test failed' 'execute if loaded -1132 160 4600'
run "probe target SE corner" 20 'Test passed|Test failed' 'execute if loaded -969 160 5056'
run "probe far sea -920" 20 'Test passed|Test failed' 'execute if loaded -920 160 4700'
run "probe far sea -600" 20 'Test passed|Test failed' 'execute if loaded -600 160 4700'
run "probe far sea -512" 20 'Test passed|Test failed' 'execute if loaded -512 160 4764'
# X1: the original with clockwise_90 needs the far sea -> must be refused
run "X1 original cw90, far sea not loaded" 240 "$OKT|not loaded|$BAD" 'place template terra:military_airbase -969 280 4600 clockwise_90'
echo "$OUT" | grep -aq 'not loaded' && say "X1 as expected: refused, not loaded" || { say "X1 UNEXPECTED (far sea seems loaded)"; RES=X1_UNEXPECTED; }
# grass floor like the real ground (floor y 119), three strips of at most 32768 blocks
retry "floor 1" 40 'Successfully filled' 'fill -1132 119 4600 -969 119 4798 minecraft:grass_block' || exit 1
retry "floor 2" 10 'Successfully filled' 'fill -1132 119 4799 -969 119 4997 minecraft:grass_block' || exit 1
retry "floor 3" 10 'Successfully filled' 'fill -1132 119 4998 -969 119 5056 minecraft:grass_block' || exit 1
# R: pure rotation, rotation none written out, open air
retry "R pure rotation, none, open air y160" 20 "$OKT" 'place template terra:military_airbase_rot -1132 160 4600 none' || exit 1
sleep 3
# RG: the same file on the grass floor, rotation left out (= none)
retry "RG pure rotation on grass y120" 10 "$OKT" 'place template terra:military_airbase_rot -1132 120 4600' || exit 1
sleep 3
# H: hedge variant
retry "H hybrid, none, open air y200" 10 "$OKT" 'place template terra:military_airbase_hyb -1132 200 4600 none' || RES=H_FAILED
sleep 3
run "probe far sea -600 (again)" 20 'Test passed|Test failed' 'execute if loaded -600 160 4700'
run "X2 original cw90 again" 240 "$OKT|not loaded|$BAD" 'place template terra:military_airbase -969 280 4600 clockwise_90'
echo "$OUT" | grep -aq 'not loaded' && say "X2 as expected: refused, not loaded" || { say "X2 UNEXPECTED"; RES=X2_UNEXPECTED; }
# S2 control, last: now load the far sea too and let the game rotate the original in this same boot
run "forceload far A" 30 'Marked|orce load' 'forceload add -960 4592 -721 4767'
run "forceload far B" 30 'Marked|orce load' 'forceload add -720 4592 -497 4767'
sleep 15
retry "S2 original cw90 open air y240" 40 "$OKT" 'place template terra:military_airbase -969 240 4600 clockwise_90' || RES=S2_FAILED
sleep 20
run "tick query" 20 'Percentiles|Average' 'tick query'
run "forceload remove all (end)" 20 'orce load' 'forceload remove all'
sleep 5
grep -a -E 'ERROR|Exception|keep up' $D/out.txt | grep -a -v -E 'yggdrasil|authlib|RuntimeDistCleaner' | tail -15 | cut -c1-220
RESULT=$RES
exit 0
