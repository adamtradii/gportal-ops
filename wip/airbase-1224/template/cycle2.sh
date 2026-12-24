#!/bin/bash
# Lab cycle 2 (helper "template"): same world as cycle 1, ONLY the target area force-loaded (not the far sea).
# X1/X2: the original with clockwise_90 must be refused ("not loaded"); B: the pre-rotated copy, rotation none, open
# air at y 240; G2: the pre-rotated copy on a dirt floor (floor y 159, template y 160).
# One boot-run-stop cycle under the shared lab lock. Everything is logged to cycle2.log.
S=/tmp/claude-0/s/964308353904/scratchpad; D=$S/lab-template; T=$S/template; LOG=$T/cycle2.log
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
say "=== cycle 2 start; waiting for lock"
until mkdir $S/lab.lock.d 2>/dev/null; do sleep 5; done; echo "template $(date -u +%T)" > $S/lab.lock.d/owner; MINE=1
say "lock taken"
if pgrep -f 'neoforge/21.1.268/unix_args' >/dev/null; then say "another server is running without the lock: giving up"; MINE=0; rm -rf $S/lab.lock.d; exit 1; fi
rm -f $D/out.txt
nohup setsid bash $S/start.sh $D >/dev/null 2>&1 &
for i in $(seq 1 200); do grep -aq 'Done (' $D/out.txt 2>/dev/null && break; sleep 2; done
grep -aq 'Done (' $D/out.txt 2>/dev/null || { say "BOOT FAILED"; tail -30 $D/out.txt; exit 1; }
say "booted: $(grep -a -m1 'Done (' $D/out.txt | cut -c1-120)"; sleep 10
grep -a -iE 'data pack|datapack|airbase_tpl' $D/out.txt | cut -c1-200 | head -8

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
BAD='Failed to place template|There is no template with id|out of this world|Unknown or incomplete command|Incorrect argument for command|Too many blocks in the specified area|No blocks were filled'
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
run "forceload query (before)" 20 'orce loaded' 'forceload query'
echo "$OUT" | grep -aq 'No force loaded chunks' || { say "NOTE: force-loaded chunks were left over; removing them"; run "forceload remove all" 20 'orce load' 'forceload remove all'; sleep 30; }
# target area only: chunks x -71..-61, z 287..316 (330 chunks) in two commands
run "forceload target A" 30 'Marked|orce load' 'forceload add -1136 4592 -961 4847'
run "forceload target B" 30 'Marked|orce load' 'forceload add -1136 4848 -961 5071'
sleep 15
run "forceload query (target only)" 20 'orce loaded' 'forceload query'
say "force-loaded chunk count in the reply: $(echo "$OUT" | grep -ao '\[-\?[0-9]*, -\?[0-9]*\]' | wc -l)"
run "probe target NW corner" 20 'Test passed|Test failed' 'execute if loaded -1132 240 4600'
run "probe target SE corner" 20 'Test passed|Test failed' 'execute if loaded -969 240 5056'
run "probe far sea -920" 20 'Test passed|Test failed' 'execute if loaded -920 240 4700'
run "probe far sea -600" 20 'Test passed|Test failed' 'execute if loaded -600 240 4700'
run "probe far sea -512" 20 'Test passed|Test failed' 'execute if loaded -512 240 4764'
# X1: the original with clockwise_90 needs the far sea -> must be refused now
run "X1 original cw90, far sea not loaded" 240 "$OKT|not loaded|$BAD" 'place template terra:military_airbase -969 280 4600 clockwise_90'
echo "$OUT" | grep -aq 'not loaded' && say "X1 as expected: refused, not loaded" || { say "X1 UNEXPECTED (far sea seems loaded)"; RES=X1_UNEXPECTED; }
# dirt floor for the on-ground copy (floor y 159), three strips of at most 32768 blocks
retry "floor 1" 40 'Successfully filled' 'fill -1132 159 4600 -969 159 4798 minecraft:dirt' || exit 1
retry "floor 2" 10 'Successfully filled' 'fill -1132 159 4799 -969 159 4997 minecraft:dirt' || exit 1
retry "floor 3" 10 'Successfully filled' 'fill -1132 159 4998 -969 159 5056 minecraft:dirt' || exit 1
# B: the pre-rotated copy, rotation none (written out), open air
retry "B pre-rotated none open air y240" 20 "$OKT" 'place template terra:military_airbase_rot -1132 240 4600 none' || exit 1
sleep 3
# G2: the pre-rotated copy, rotation left out (= none), on the dirt floor
retry "G2 pre-rotated on dirt y160" 10 "$OKT" 'place template terra:military_airbase_rot -1132 160 4600' || exit 1
sleep 3
run "X2 original cw90 again" 240 "$OKT|not loaded|$BAD" 'place template terra:military_airbase -969 280 4600 clockwise_90'
echo "$OUT" | grep -aq 'not loaded' && say "X2 as expected: refused, not loaded" || { say "X2 UNEXPECTED"; RES=X2_UNEXPECTED; }
sleep 20
run "tick query" 20 'Percentiles|Average' 'tick query'
run "forceload remove all (end)" 20 'orce load' 'forceload remove all'
sleep 5
grep -a -E 'ERROR|Exception|keep up' $D/out.txt | grep -a -v -E 'yggdrasil|authlib' | tail -15 | cut -c1-220
RESULT=$RES
exit 0
