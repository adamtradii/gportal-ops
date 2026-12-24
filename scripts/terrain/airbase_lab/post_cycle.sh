#!/bin/bash
# after a lab cycle: independent suite, comparison with the prediction, biome cells, vehicles, audit.   bash post7.sh <n>        (the copy the cycle began with stands in runs/<n>/before.txt)
S=/tmp/claude-0/s/964308353904/scratchpad; R=$S/runs/$1; B=$(cat $R/before.txt); mkdir -p $R/verify $R/audit
echo "== suite (before = $B)"; python3 $S/verify/airbase_verify.py --before $B/region --after $R/world --plan $R/plan2.npz --pack $R/airbase_terrain.zip --out $R/verify 2>&1 | cut -c1-420
echo "== comparison with the prediction"; python3 $S/terra/x4/cmp4.py $R
echo "== biome cells"; python3 $S/terra/x4/bio5.py $R
echo "== the owner's vehicles"; python3 $S/terra/x4/veh7.py $B/sable/sublevels $R/world/sublevels
echo "== audit"; python3 /home/user/wt-audit/scripts/terrain/site_audit.py --old $B/region --new $R/world/region --entities $R/world/entities --sable $R/world/sublevels --mask $R/plan2.npz --out $R/audit > $R/audit/out.txt 2>&1; tail -5 $R/audit/out.txt
echo "== level.dat after the stop"; ls -la $R/world/level.dat* 
