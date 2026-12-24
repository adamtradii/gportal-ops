#!/bin/bash
# ONE LINE for the day of the run (server stopped, new copy fetched):
#     bash $S/terra/rebuild.sh <world copy folder> [out folder]
# Makes the pack from that copy and proves it offline: generator (stops by itself when something of somebody's is in the way), replay of all fill commands on the copy (gravity, water:
# all must be 0), 90 staged failures in a simulator, and the last check before an upload against the copy the last proven pack was built from.  About 5 minutes, below 1.5 GB of memory.
# Then the lab cycle on the same copy:     bash $S/terra/cycle7.sh <next free number> second <world copy folder>
S=/tmp/claude-0/s/964308353904/scratchpad; T=$S/terra; COPY=$(realpath "$1"); OUT=${2:-$T}; [ -d "$COPY/region" ] && [ -d "$COPY/entities" ] || { echo "usage: rebuild.sh <copy folder with region/ and entities/> [out folder]"; exit 2; }
mkdir -p $OUT; OUT=$(realpath $OUT); L=$OUT/rebuild; mkdir -p $L; BAD=0; t0=$(date +%s)
OLD=$(python3 -c "import json;print(json.load(open('$T/proven.json'))['copy'])" 2>/dev/null || echo $COPY)
echo "== generator on $COPY"; python3 $T/gen2.py --copy $COPY --out $OUT > $L/gen.log 2>&1 || { echo "GENERATOR STOPPED:"; tail -5 $L/gen.log | cut -c1-600; exit 1; }
grep -E "^mask settled|^freeze zones|^strip beside|^WARNING|^wrote" $L/gen.log | cut -c1-260; Z=$OUT/airbase_terrain.zip; SHA=$(sha256sum $Z | cut -c1-64); echo "sha256 $SHA"
echo "== replay of the fill commands on the copy (all numbers must be 0)"
for g in "" --gap6; do python3 -I $T/x4/mk_replay_zip.py $Z $L/rep$g.zip $g > /dev/null; python3 -I $S/wf/side_effects/r2/py/replay2.py $L/rep$g.zip $COPY/region rebuild$g > $L/replay$g.txt 2>&1
  grep -E "^G |^DYNAMIC|^F |^new air" $L/replay$g.txt | cut -c1-150; N=$(grep -cE "static replay: 0|gravity triggers 0  falls 0|next part\): 0|beside a source: 0|sideways: 0" $L/replay$g.txt); [ "$N" = 5 ] || { echo "REPLAY NOT CLEAN"; BAD=1; }; done
echo "== staged failures"; python3 $T/sim/scen.py $Z $COPY/region > $L/scenarios.txt 2>&1; grep -E "^WRONG|^RESULT|Error" $L/scenarios.txt | cut -c1-240; grep -q "RESULT: .* 0 WRONG" $L/scenarios.txt || BAD=1
echo "== last check before the upload: $OLD -> $COPY"; python3 -I $T/precheck.py --old $OLD --new $COPY --pack $Z --sha256 $SHA --out $L > $L/precheck.txt 2>&1; echo "exit $?"; grep -vE "^ok" $L/precheck.txt | cut -c1-300
[ $BAD = 0 ] && echo "RESULT: offline checks passed ($(( $(date +%s) - t0 )) s). A FAIL above for changed blocks is judged by a person: this build already contains them." || echo "RESULT: NOT CLEAN, do not use"
echo "next: bash $T/cycle7.sh <number> second $COPY"; exit $BAD
