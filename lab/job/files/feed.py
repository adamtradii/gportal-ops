"""feed.py up|bit|flat <words>  (farm driver): is the owner's energy cube fed? It is set to 100 MJ (256 = full) and read again after 12 seconds"""
import re, time
s = farm.srv; P = '-1274 68 4876'                                                                                                                       # noqa: F821
def mj():
    r = s.ask('execute in minecraft:overworld run data get block %s energy_containers[0].stored' % P, r'block data|no elements|not a block|not loaded', 20) or ''; m = re.search(r'block data: (-?\d+)', r); return int(m.group(1)) / 1e6 if m else -1
s.cmd('execute in minecraft:overworld run data modify block %s energy_containers[0].stored set value 100000000L' % P); time.sleep(1); a = mj(); time.sleep(12); b = mj()
farm.check('the energy cube of the storage: ' + ' '.join(args[1:]), b > 250 if args[0] == 'up' else b > a if args[0] == 'bit' else b <= a, '%.3f MJ, 12 seconds later %.3f MJ (256 = full)' % (a, b))     # noqa: F821
