#!/bin/bash
# after_colony.sh <pid of the colony engineer's waiting test> <my run number> <modes> <pack folder> <world folder>: lets his short test go first, then starts my lab run
S=/tmp/claude-0/s/964308353904/scratchpad; B=$S/base/build; P=$1; N=$2; M=$3; O=$4; W=$5; echo "$(date -u +%T) waiting for process $P"
while [ -d /proc/$P ] && grep -aq test10 /proc/$P/cmdline 2>/dev/null; do sleep 2; done; echo "$(date -u +%T) his test is over; lab run $N ($M) queued with $(python3 -c "import json;print(json.load(open('$O/report.json'))['version'])")"
A=$(dirname $W)/airbase_terrain.zip; WORLD=$W AIRZIP=$A exec bash $B/cycle_hill.sh $N $M $O
