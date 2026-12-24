#!/bin/bash
# usage: start.sh <server dir>   console -> <dir>/out.txt, commands: echo '<cmd>' > <dir>/in
D="$1"; cd "$D" || exit 1
rm -f in; mkfifo in
# keeps the fifo open for writing; the pid stays in a variable, because a restart writes a new hold.pid while this script still ends
sleep infinity > in & HOLD=$!; echo $HOLD > hold.pid
: > out.txt
java @user_jvm_args.txt @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui < in >> out.txt 2>&1 &
echo $! > java.pid
wait $!
kill "$HOLD" 2>/dev/null
