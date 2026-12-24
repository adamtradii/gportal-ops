#!/bin/bash
# waits for the end of the airbase engineer's lab run, makes the pack on his finished world, then queues my lab run on it:   after_airbase.sh <airbase run folder> <my number> <modes>
S=/tmp/claude-0/s/964308353904/scratchpad; A=$1; N=$2; M=$3; B=$S/base/build; exec >>$S/runs_hill/queue.log 2>&1
echo "$(date -u +%T) waiting for $A"
while true; do      # a run that ends FAILED may be started again by its owner: three minutes of patience
  if tail -1 $A/cycle.log 2>/dev/null | grep -q 'driver end'; then
    tail -1 $A/cycle.log | grep -q 'result: OK' && break
    sleep 180; tail -1 $A/cycle.log | grep -q 'driver end' && break
  fi; sleep 3
done
echo "$(date -u +%T) $(tail -1 $A/cycle.log)"
if [ -f $A/world/region/r.-3.9.mca ] && [ -d $A/world/entities ] && python3 $B/remake.py $A/world $B/out_final > $S/runs_hill/remake_$N.log 2>&1; then
  echo "$(date -u +%T) pack made on $A/world: $(grep -a 'replayed\|^pack' $S/runs_hill/remake_$N.log | tail -2 | tr '\n' ' ')"
  WORLD=$A/world AIRZIP=$A/airbase_terrain.zip exec bash $B/cycle_hill.sh $N $M $B/out_final
else
  echo "$(date -u +%T) no usable world there, or the pack could not be made: running the present pack on runs/6"; exec bash $B/cycle_hill.sh $N $M $B/out
fi
