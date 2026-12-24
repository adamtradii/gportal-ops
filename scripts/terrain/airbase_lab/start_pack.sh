# server start of the pack engineer's lab: like $S/start.sh, but 7 GB heap (small servers of other helpers may run beside it), more CPU priority than the picture scripts, and
# when the machine runs out of memory a program that took more than 2.7 GB goes before this server
cd $1; rm -f in; mkfifo in; sleep 100000 > in & echo $! > hold.pid
echo -300 > /proc/$$/oom_score_adj 2>/dev/null
exec nice -n -10 java -Dlabname=pack -Xmx7g -Djava.net.preferIPv4Stack=true @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui < in > out.txt 2>&1
