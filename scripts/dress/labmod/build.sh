#!/bin/bash
# compiles the tester's own lab helper mod; output dresslab.jar (never on a real server)
unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
S=/tmp/claude-0/s/964308353904/scratchpad; H=$S/dress/labmod; L=$S/labsrv/libraries
CP=$(find $L -name '*.jar' | tr '\n' ':')$(ls $S/lab-dress/mods/minecolonies-*.jar | head -1)
mkdir -p $H/out && javac -J-Xmx500m -proc:none -nowarn -parameters -d $H/out -cp "$CP" $(find $H/src -name '*.java') 2>&1 | grep -v 'warning' | head -60
cp -r $H/res/. $H/out/ && jar cf $H/dresslab.jar -C $H/out . && ls -la $H/dresslab.jar
