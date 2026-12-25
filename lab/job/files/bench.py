# how fast does the server start with other settings of the Java machine (same machine, one after the other)
import re, time
s = farm.srv; rows = []
sets = [('as now', ['-Xms1g', '-XX:+UseG1GC', '-XX:MaxGCPauseMillis=200']), ('xms6g', ['-Xms6g', '-XX:+UseG1GC', '-XX:MaxGCPauseMillis=200']), ('parallel', ['-Xms6g', '-XX:+UseParallelGC']),
        ('c1 only', ['-Xms6g', '-XX:+UseG1GC', '-XX:TieredStopAtLevel=1']), ('no verify', ['-Xms6g', '-XX:+UseG1GC', '-XX:MaxGCPauseMillis=200', '-XX:-BytecodeVerificationRemote']), ('as now again', ['-Xms1g', '-XX:+UseG1GC', '-XX:MaxGCPauseMillis=200'])]
for name, flags in sets:
    s.stop(); farm.keep_console(); s.flags = flags; s.start(); s.boot(600); time.sleep(5); t = s.text(); d = re.search(r'Initial datapack load took ([0-9.]+ \S+)', t)
    rows.append('%s: %.0f s, data packs %s' % (name, s.boot_s, d and d.group(1)))
    print(rows[-1], flush=True)
farm.check('start times', None, ' | '.join(rows))
