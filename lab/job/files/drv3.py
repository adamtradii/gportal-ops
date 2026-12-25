# drv3.py: animals and monsters in the caves that the Great Hall pack closes with stone. Nobody of the animals may die, no monster may be left in the finished rooms. It gets `farm`.
import re
import time

s = farm.srv  # noqa: F821
s.cmd('forceload add -1328 4880 -1232 4944')
time.sleep(8)
A = [('minecraft:cow', -1309.5, 66, 4896.5, ''), ('minecraft:sheep', -1245.5, 83, 4904.5, ''), ('minecraft:cow', -1302.5, 88, 4921.5, 'CustomName:\'"Berta"\','), ('minecraft:pig', -1310.5, 79, 4898.5, '')]
M = [('minecraft:zombie', -1310.5, 66, 4900.5), ('minecraft:zombie', -1311.5, 66, 4905.5), ('minecraft:skeleton', -1311.5, 79, 4898.5), ('minecraft:zombie', -1295.5, 86, 4898.5), ('minecraft:zombie', -1306.5, 67, 4882.5)]
for k, x, y, z, n in A:
    s.cmd('summon %s %s %s %s {Tags:["pocket"],%sPersistenceRequired:1b}' % (k, x, y, z, n))
for k, x, y, z in M:
    s.cmd('summon %s %s %s %s {Tags:["cavemob"],PersistenceRequired:1b}' % (k, x, y, z))
time.sleep(2)


def count(sel):
    m = s.size()
    s.cmd('execute as %s run say HERE @s' % sel, 'say COUNTED')
    s.wait('COUNTED', 10, m)
    return [q.split('] ')[-1][-80:] for q in s.text(m).split('\n') if re.search(r'\] HERE |HERE ', q) and 'run say' not in q]


a, b = count('@e[tag=pocket]'), count('@e[tag=cavemob]')
farm.check('the animals and monsters are in the caves', len(a) == len(A) and len(b) >= 3, '%d animals, %d monsters' % (len(a), len(b)))  # noqa: F821
farm.type('function greathall:start')  # noqa: F821
time.sleep(3)
a, b = count('@e[tag=pocket]'), count('@e[tag=cavemob]')
farm.check('all animals of the caves are alive', len(a) == len(A), '%d of %d: %s' % (len(a), len(A), a))  # noqa: F821
for q in A[:4]:
    s.cmd('execute as @e[tag=pocket,type=%s] run data get entity @s Pos' % q[0])
time.sleep(1)
farm.check('no monster of the caves is left', len(b) == 0, '%d left: %s' % (len(b), b))  # noqa: F821
ROOMS = [(-1285, 69, 4914, -1244, 95, 4943), (-1302, 69, 4892, -1287, 83, 4913), (-1248, 69, 4892, -1233, 80, 4915), (-1309, 69, 4929, -1286, 86, 4944), (-1284, 69, 4944, -1261, 82, 4967), (-1243, 69, 4916, -1232, 77, 4926),
         (-1318, 69, 4832, -1305, 77, 4928), (-1304, 69, 4832, -1281, 77, 4849), (-1280, 69, 4831, -1265, 82, 4849), (-1264, 69, 4831, -1249, 82, 4846), (-1330, 69, 4860, -1319, 74, 4880), (-1304, 69, 4914, -1286, 83, 4927)]
r = [q for x0, y0, z0, x1, y1, z1 in ROOMS for q in count('@e[type=#greathall:monsters,x=%d,y=%d,z=%d,dx=%d,dy=%d,dz=%d]' % (x0, y0, z0, x1 - x0, y1 - y0, z1 - z0))]
farm.check('no monster anywhere in the finished rooms', len(r) == 0, '%d: %s' % (len(r), r[:6]))  # noqa: F821
s.cmd('forceload remove -1328 4880 -1232 4944')
time.sleep(2)
