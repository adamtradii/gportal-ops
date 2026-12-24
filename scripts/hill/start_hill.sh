cd $1; rm -f in; mkfifo in; sleep 100000 > in & echo $! > hold.pid
exec java -Dlabname=hill -Xmx7g -Djava.net.preferIPv4Stack=true @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui < in > out.txt 2>&1
