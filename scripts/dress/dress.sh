#!/bin/bash
# dress.sh <n> <airbase zip> <hill zip> <colony zip> <colony_base.js> <style pack folder "US Military Base", or - for the one on main> [more options of rehearse.py, for example --two-runs]
# The dress rehearsal of the owner's evening (CARD.md), from "server stopped" to "playing in a living base", with exactly the files that will go up.
#   1 lab folder like the real server, newest world copy, old airbase zip   2 uploads with the real tools (small FTP server on this machine)
#   3 start, log   4 the player types the three commands   5 save twice, stop, start again, play   6 the teams' checkers and my own   7 report-<n>.md
# Every step can be started alone: see rehearse.py --stages, checks.py, teams.py, report.py.
set -u; S=/tmp/claude-0/s/964308353904/scratchpad; D=$S/dress; cd "$D" || exit 1
[ $# -ge 6 ] || { sed -n 2,7p "$0"; exit 2; }
n=$1 air=$2 hill=$3 colony=$4 script=$5 style=$6; shift 6; world=${WORLD:-$S/live/now0422}; r=$D/runs/$n; p=$r/parts; mkdir -p "$p"/{airbase,hill,colony,style}
for f in "$air" "$hill" "$colony" "$script"; do [ -s "$f" ] || { echo "missing: $f"; exit 2; }; done; [ "$style" = - ] || [ -d "$style" ] || { echo "missing: $style"; exit 2; }
# the files are frozen first: what is rehearsed is what is written into the report, whatever the teams do meanwhile
cp "$air" "$p/airbase/airbase_terrain.zip"; cp "$hill" "$p/hill/hill_pack.zip"; cp "$colony" "$p/colony/colony_pack.zip"; cp "$script" "$p/colony/colony_base.js"; rm -rf "$p/style/US Military Base"; [ "$style" = - ] || cp -r "$style" "$p/style/US Military Base"
need(){ [ -s "$1" ] && cp "$1" "$2" || { echo "missing for the checks: $1"; exit 2; }; }
for f in plan2.npz placement.json routes.json; do need "$(dirname "$air")/$f" "$p/airbase/$f"; done
for f in target.npz report.json; do need "$(dirname "$hill")/$f" "$p/hill/$f"; done
need "${HUTS:-$(dirname "$colony")/huts.json}" "$p/colony/huts.json"
( cd "$p" && find . -type f ! -path './style/*' -exec sha256sum {} + ) | tee "$r/sha256.txt"
opt=(--airbase "$p/airbase/airbase_terrain.zip" --hill "$p/hill/hill_pack.zip" --colony "$p/colony/colony_pack.zip" --script "$p/colony/colony_base.js" --world "$world" --walk "$@")
[ "$style" = - ] || opt+=(--style "$p/style/US Military Base")
nice -n 15 python3 rehearse.py "$n" --stages prep,upload "${opt[@]}" || exit 1
[ -z "${WAIT_GO:-}" ] || { echo "$(date -u +%T) ready; waiting for runs/$n/go"; until [ -e "$r/go" ]; do sleep 1; done; }          # everything is prepared, the lab is taken only after the word
python3 rehearse.py "$n" --stages evening "${opt[@]}" || echo "the evening ended early: see runs/$n/rehearse.log"
rm -rf "$r/world"; cp -r "$S/lab-dress/world4" "$r/world"                                      # the world right after the first clean stop, for all checkers
nice -n 19 python3 checks.py "$n" --world "$r/world" > "$r/out_checks.txt" 2>&1 & c=$!
nice -n 19 python3 teams.py "$n" > "$r/out_teams.txt" 2>&1 & t=$!
wait $c; wait $t                                                                                 # the checks write the questions for the living world
python3 rehearse.py "$n" --stages morning "${opt[@]}" || echo "the restart ended early: see runs/$n/rehearse.log"
nice -n 19 python3 checks.py "$n" game --world "$r/world" >> "$r/out_checks.txt" 2>&1
nice -n 19 python3 checks.py "$n" vehicles --world "$S/lab-dress/world4" --suffix " (after the restart and the drive)" >> "$r/out_checks.txt" 2>&1
python3 report.py "$n"; echo "report: $D/report-$n.md"; grep -c FAIL "$D/report-$n.md"
