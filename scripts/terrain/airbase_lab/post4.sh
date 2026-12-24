#!/bin/bash
# after a cycle: independent suite, audit, comparison with the prediction.   bash post4.sh <n>
S=/tmp/claude-0/s/964308353904/scratchpad; R=$S/runs/$1
echo "== suite"; python3 $S/verify/airbase_verify.py --before $S/fresh/region --after $R/world --plan $R/plan2.npz --pack $R/airbase_terrain.zip --out $R/verify 2>&1 | cut -c1-420
echo "== comparison with the prediction"; python3 $S/terra/x4/cmp4.py $R
echo "== biome cells"; python3 $S/terra/x4/bio5.py $R
echo "== audit"; mkdir -p $R/audit; python3 /home/user/wt-audit/scripts/terrain/site_audit.py --old $S/fresh/region --new $R/world/region --entities $R/world/entities --sable $R/world/sublevels --mask $R/plan2.npz --out $R/audit > $R/audit/out.txt 2>&1; tail -5 $R/audit/out.txt; ls $R/audit
