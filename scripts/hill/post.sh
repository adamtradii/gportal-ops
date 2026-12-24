#!/bin/bash
# post.sh <my run number>: waits for the end of the lab run, then looks at the saved world with everything I have: cells, light, items, signs, the owner's vehicles
S=/tmp/claude-0/s/964308353904/scratchpad; R=$S/runs_hill/$1; cd $S/base/build
until grep -q "driver end" $R/cycle.log 2>/dev/null; do sleep 3; done
grep -E "TEST FAILED|driver end" $R/cycle.log
[ -d $R/world/region ] || { echo "no world saved"; exit 1; }
python3 labcheck.py $R > $R/labcheck.txt 2>&1; cut -c1-420 $R/labcheck.txt
W=$(python3 -c "import json;print(json.load(open('$R/report.json'))['before'].replace('/region',''))")
[ -d $W/sublevels ] && python3 $S/terra/x4/veh7.py $W/sublevels $R/world/sublevels 2>&1 | cut -c1-300 | tee $R/vehicles.txt
