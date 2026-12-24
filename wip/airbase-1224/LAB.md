# Lab server rules (shared by all helpers)
One container, ~15 GB memory shared by everything. A lab server takes ~10-11 GB. So:
- ONLY ONE Java server may run at any time. Take the lock first, release it after Java has exited:
    acquire:  until mkdir /tmp/claude-0/s/964308353904/scratchpad/lab.lock.d 2>/dev/null; do sleep 5; done; echo "<who> $(date -u +%T)" > /tmp/claude-0/s/964308353904/scratchpad/lab.lock.d/owner
    release:  rm -rf /tmp/claude-0/s/964308353904/scratchpad/lab.lock.d
  Hold it only while your server runs (one boot-run-stop cycle), never across long analysis.
- While a server runs keep your own Python under ~1.5 GB (int16/int32 numpy arrays of block ids, never arrays of strings).
- $S/labsrv belongs to the "pack" helper. Anyone else who needs a server makes a private folder: bash $S/mklab.sh <name>  ->  $S/lab-<name>
- start:   nohup setsid bash $S/start.sh <dir> >/dev/null 2>&1 &      console: <dir>/out.txt     commands: echo '<cmd>' > <dir>/in
- wait for the line 'Done (' in out.txt, THEN wait 10 more seconds before the first command (earlier a command sent too soon failed).
- stop:    echo stop > <dir>/in ; wait for 'ThreadedAnvilChunkStorage: All dimensions are saved' in out.txt ; sleep 5 ;
           pkill -9 -f 'neoforge/21.1.268/unix_args' ; kill $(cat <dir>/hold.pid)
  Killing right after 'save-all flush' loses chunks (seen once: 80% of the area missing). Always stop cleanly.
- world: <dir>/world/region/*.mca (+ level.dat, datapacks/). server.properties there: level-name=world, flat level-type is ignored when level.dat exists.
- A full boot takes ~60-100 s. The server binds 127.0.0.1:25599 only.
