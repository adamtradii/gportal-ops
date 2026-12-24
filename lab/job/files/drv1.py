# drv1.py: driver for the lab farm: things and people in the way of the Great Hall pack, people who walk in while it works, the steel door of the magazines. It gets `farm`.
import re
import time

s = farm.srv  # noqa: F821
P = 'Tester'


def ask(cmd, pat, sec=20):
    return (s.ask(cmd, pat, sec) or '').strip()[-260:]


def is_block(x, y, z, what):
    m = s.size()
    s.cmd('execute if block %d %d %d %s run say YES-%d-%d-%d' % (x, y, z, what, abs(x), y, z))
    return bool(s.wait('YES-%d-%d-%d' % (abs(x), y, z), 3, m))


# 1 an animal with a name in the work area: the pack must stop before the first block and name it
s.cmd('forceload add -1260 4920 -1236 4940')
time.sleep(4)
s.cmd('summon minecraft:cow -1246.5 104 4933.5 {CustomName:\'"Berta"\',NoAI:1b,NoGravity:1b,PersistenceRequired:1b}')
time.sleep(1)
farm.type('function greathall:start', done='STOPPED, nothing was changed: the named or tame', fail='Done. Self-check|PROBLEM', seconds=60)  # noqa: F821
farm.check('nothing was dug while the cow stood there', is_block(-1270, 75, 4930, 'minecraft:stone') or not is_block(-1270, 75, 4930, 'minecraft:air'), 'the middle of the hall is still rock')  # noqa: F821
s.cmd('kill @e[type=minecraft:cow,name=Berta]')
time.sleep(1)

# 2 a chest of the owner inside the later hall, colonists on the hilltop, a friend in the work area
s.cmd('setblock -1270 80 4930 minecraft:chest{Items:[{Slot:0b,id:"minecraft:diamond",count:3}]}')
farm.join('Friend', 'survival', [-1246.5, 104, 4933.5])  # noqa: F821
s.cmd('tp @e[type=minecolonies:citizen,limit=4,sort=random] -1247.5 104 4933.5')
time.sleep(1)
farm.type('function greathall:start', done='Friend is standing in the work area', fail='Done. Self-check|PROBLEM|STOPPED|Area loaded', seconds=60)  # noqa: F821
time.sleep(6)
farm.check('it waits as long as he stands there', not is_block(-1270, 75, 4930, 'minecraft:air'), 'the middle of the hall is still rock')  # noqa: F821
m = s.size()
s.cmd('tp Friend -1180.5 69 4866.5')
l = s.wait('Area loaded', 60, m)
farm.check('it starts by itself when he has left', bool(l), (l or 'no line')[-160:])  # noqa: F821

# 3 both walk in again and again while it works
spots = [(-1246.5, 104, 4934.5), (-1281.5, 71, 4849.5), (-1270.5, 87, 4916.5), (-1295.5, 75, 4921.5), (-1311.5, 75, 4880.5), (-1246.5, 99, 4932.5), (-1262.5, 69, 4852.5), (-1290.5, 75, 4938.5), (-1258.5, 73, 4838.5)]
i, end = 0, None
t = time.time()
while time.time() - t < 180:
    end = s.wait(r'\[Great Hall\] (Done|PROBLEM|STOPPED)', 1.2, m)
    if end:
        break
    for n, k in ((P, i), ('Friend', i + 4)):
        s.cmd('tp %s %s %s %s' % (n, *spots[k % len(spots)]))
    i += 1
farm.check('it finishes although two players walk in %d times' % i, bool(end and 'Done' in end), (end or 'no line')[-260:])  # noqa: F821
time.sleep(2)
m = s.size()
s.cmd('execute as @a at @s if block ~ ~1 ~ #greathall:hard run say STUCK @s')
time.sleep(1)
farm.check('nobody is stuck in a wall', 'STUCK' not in s.text(m).replace('run say STUCK', ''), ask('data get entity Friend Pos', 'entity data') + ' ' + ask('data get entity Tester Pos', 'entity data'))  # noqa: F821
farm.check('the chest is still there with its three diamonds', 'count: 3' in ask('data get block -1270 80 4930 Items', 'block data|no block entity|not a block entity'), ask('data get block -1270 80 4930 Items', 'block data|no block entity|not a block entity'))  # noqa: F821
farm.check('the pack said so', bool(re.search(r'Somebody built something at -1270 80 4930', s.text(0))), 'Somebody built something at -1270 80 4930: it stays as it is')  # noqa: F821

# 4 the steel door of the magazines
for side, at in (('from the road', (-1316, 70, 4871)), ('from inside', (-1318, 70, 4869))):
    s.cmd('tp %s %s 69 4870.5' % (P, -1314.5 if side == 'from the road' else -1319.5))
    time.sleep(3)
    a = ask('lab use %s %d %d %d' % (P, *at), 'LAB .* uses')
    o = is_block(-1317, 69, 4870, 'minecraft:iron_door[open=true]')
    time.sleep(3)
    c = is_block(-1317, 69, 4870, 'minecraft:iron_door[open=false]')
    farm.check('the steel door opens %s and shuts again' % side, o and c, a)  # noqa: F821
s.cmd('tp %s -1180.5 69 4862.5' % P, 'setblock -1270 80 4930 minecraft:air', 'forceload remove -1260 4920 -1236 4940', 'lab leave Friend')
time.sleep(3)
