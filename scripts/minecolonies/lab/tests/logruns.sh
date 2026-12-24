#!/bin/bash
# Two clean server runs whose logs can be compared: a pack you know (baseline), then the pack under test, in place from the start.
# usage: logruns.sh <known pack folder> <pack folder with pack.json> <folder for the logs>      (lab folder: $MC_LAB, else ~/mc-lab)
# then:  python3 logkinds.py <out>/log_test.log <out>/log_baseline.log     (and the same with *_start.log)
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"; LAB="${MC_LAB:-$HOME/mc-lab}"; LT="$HERE/../../labtest.py"
BASE="$(realpath "$1")"; TEST="$(realpath "$2")"; mkdir -p "$3"; OUT="$(realpath "$3")"
one() {   # name, pack folder
  python3 "$LAB/labctl.py" stop
  rm -rf "$LAB/srv/blueprints"; mkdir -p "$LAB/srv/blueprints"
  [ "$1" = test ] && cp -r "$2" "$LAB/srv/blueprints/"
  python3 "$LAB/labctl.py" start
  cp "$LAB/srv/logs/latest.log" "$OUT/log_$1_start.log"
  python3 -u "$LT" "$2" --lab "$LAB" --jobs 4 > "$OUT/log_$1.txt" 2>&1 || echo "exit $?" >> "$OUT/log_$1.txt"
  cp "$LAB/srv/logs/latest.log" "$OUT/log_$1.log"
}
one baseline "$BASE"
one test "$TEST"
