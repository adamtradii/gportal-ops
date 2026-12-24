#!/bin/bash
# Compiles the lab harness against the lab server's own jars and installs labharness-1.0.jar into <server dir>/mods.
# usage: build.sh [server dir]     (default: srv in the lab folder $MC_LAB, else ~/mc-lab). Re-runnable; needs only javac + jar (JDK 21).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRV="$(cd "${1:-${MC_LAB:-$HOME/mc-lab}/srv}" && pwd)"
OUT="$(mktemp -d)"; trap 'rm -rf "$OUT"' EXIT
NF="$SRV/libraries/net/neoforged/neoforge/21.1.268"
[ -f "$NF/neoforge-21.1.268-server.jar" ] || { echo "no NeoForge 21.1.268 in $SRV" >&2; exit 1; }
mkdir -p "$OUT/classes"
# NeoForge-patched Minecraft classes first, then the unpatched rest, then the NeoForge API, then every library and mod jar.
CP="$NF/neoforge-21.1.268-server.jar"
while IFS= read -r j; do CP="$CP:$j"; done < <(find "$SRV/libraries/net/minecraft/server" -name '*-srg.jar' | sort)
CP="$CP:$NF/neoforge-21.1.268-universal.jar"
while IFS= read -r j; do CP="$CP:$j"; done < <(find "$SRV/libraries" -name '*.jar' | sort)
for j in "$SRV"/mods/*.jar; do case "$(basename "$j")" in labharness-*) ;; *) CP="$CP:$j";; esac; done
find "$HERE/src" -name '*.java' | sort > "$OUT/sources.txt"
javac --release 21 -encoding UTF-8 -nowarn -proc:none -Xmaxerrs 200 -d "$OUT/classes" -cp "$CP" @"$OUT/sources.txt"
cp -r "$HERE/resources/." "$OUT/classes/"
printf 'Automatic-Module-Name: labharness\n' > "$OUT/manifest.txt"
rm -f "$OUT/labharness-1.0.jar"
jar --create --file "$OUT/labharness-1.0.jar" --manifest "$OUT/manifest.txt" -C "$OUT/classes" .
# Copy beside the target and rename: a running server keeps its already opened jar intact (it uses the new one after a restart).
cp "$OUT/labharness-1.0.jar" "$SRV/mods/labharness-1.0.jar.new"
mv -f "$SRV/mods/labharness-1.0.jar.new" "$SRV/mods/labharness-1.0.jar"
echo "installed $SRV/mods/labharness-1.0.jar ($(stat -c %s "$SRV/mods/labharness-1.0.jar") bytes)"
