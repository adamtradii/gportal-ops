#!/usr/bin/env python3
"""Restart the lab server as soon as no labtest.py caller holds a piece of land (new harness jar, new config).
usage: restart_idle.py [seconds to wait for the others, default 900]"""
import fcntl, glob, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import labctl
end = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 900)
base = os.path.join(HERE, "srv", "labtest")
os.makedirs(base, exist_ok=True)
start = os.open(os.path.join(base, "start.lock"), os.O_CREAT | os.O_RDWR)
fcntl.flock(start, fcntl.LOCK_EX)              # new callers wait here
held = []
for p in sorted(glob.glob(os.path.join(base, "site_*.lock")) + glob.glob(os.path.join(base, "bare_*.lock"))):
    fd = os.open(p, os.O_RDWR)
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            if time.time() > end:
                sys.exit("still in use: " + p)
            time.sleep(0.5)
    held.append(fd)
t = time.time()
if labctl.running():
    labctl.stop()
labctl.start()
print("restarted in %.0f s" % (time.time() - t))
