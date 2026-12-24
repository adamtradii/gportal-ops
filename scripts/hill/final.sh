#!/bin/bash
# final.sh <world folder of the last airbase run> <my run number> [modes]: makes the pack on that world (out_final), runs every offline check and, when all are clean, queues the lab run
S=/tmp/claude-0/s/964308353904/scratchpad; B=$S/base/build; W=${1%/}; N=$2; M=${3:-dims,owner,veh,crash,second}; L=$S/runs_hill/final_$N.log; cd $B || exit 1; exec > >(tee $L) 2>&1
[ -f $W/region/r.-3.9.mca ] || { echo "no region in $W"; exit 1; }
echo "$(date -u +%T) pack on $W"; python3 remake.py $W $B/out_final > $S/runs_hill/remake_$N.log 2>&1 || { tail -20 $S/runs_hill/remake_$N.log; echo "REMAKE FAILED"; exit 1; }
grep -E "note:|^pack|replayed|finished worlds|changed cells|WARNING" $S/runs_hill/remake_$N.log | cut -c1-300
python3 stepcheck.py out_final $W/region | cut -c1-200 | tee $S/runs_hill/steps_$N.txt; grep -q '^worst: hanging 0 , beside water or lava 0 , woken water or lava 0' $S/runs_hill/steps_$N.txt || { echo "STEP CHECK NOT CLEAN"; exit 1; }
python3 tmp/onlive.py $S/live/now0422/region out_final/hill_pack.zip out_final/target.npz
grep -q '^WARNING' $S/runs_hill/remake_$N.log && { echo "THE GUARD WOULD STOP"; exit 1; }
A=$(dirname $W)/airbase_terrain.zip; [ -f $A ] || A=$S/terra/airbase_terrain.zip
echo "$(date -u +%T) offline checks clean; lab run $N ($M) queued, sha256 $(sha256sum out_final/hill_pack.zip | cut -c1-64)"
WORLD=$W AIRZIP=$A nohup setsid bash $B/cycle_hill.sh $N $M $B/out_final >/dev/null 2>&1 &
sleep 2
