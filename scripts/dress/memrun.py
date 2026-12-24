"""memrun.py <command...>: runs it at the lowest priority and says how much memory it needed at most"""
import subprocess, sys, time, resource, os
t=time.time(); os.nice(19); p=subprocess.run(sys.argv[1:]); r=resource.getrusage(resource.RUSAGE_CHILDREN); print('exit %d, %.0f s, at most %d MB'%(p.returncode,time.time()-t,r.ru_maxrss/1024),file=sys.stderr)
