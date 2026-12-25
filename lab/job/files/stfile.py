"""stfile.py: makes a REAL storage file of Refined Storage (test goods only) to try the reader scripts/storage_facts.py on: 2 item blocks, 1 fluid block, one item with a name, one more network far away."""
import re, time
s = farm.srv; C = farm.check                                                                      # noqa: F821
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def ask(c, p, t=20): return s.ask(c, p, t) or ''
ov('forceload add -1190 4850 -1170 4870'); time.sleep(4); X, Y, Z = -1180, 110, 4860
for i, b in enumerate(('refinedstorage:creative_controller', 'refinedstorage:64k_storage_block', 'refinedstorage:1k_storage_block', 'refinedstorage:4096b_fluid_storage_block')): ov('setblock %d %d %d %s' % (X + i, Y, Z, b))
time.sleep(4)
def rsq(t): r = ask(t, r'RSQ .*', 20); print(r[-300:], flush=True); return r
N = '%d %d %d' % (X, Y, Z)
rsq('rsq net ' + N)
for i, n in (('minecraft:gravel', 5000), ('minecraft:iron_ingot', 123), ('minecraft:diamond', 77), ('create:zinc_nugget', 20000), ('create:cardboard', 9)): rsq('rsq put %s "%s" %d' % (N, i, n))
rsq('rsq putf %s "minecraft:lava" 7000' % N)
ov('setblock %d %d %d refinedstorage:importer[direction=up]' % (X, Y + 1, Z)); ov('setblock %d %d %d minecraft:chest' % (X, Y + 2, Z)); time.sleep(1)
ov('item replace block %d %d %d container.0 with minecraft:gravel[minecraft:custom_name=\'"my own name"\'] 64' % (X, Y + 2, Z)); time.sleep(40); r = rsq('rsq has ' + N)
C('the goods lie in the storage', 'gravel' in r and '77' in r, r[-300:])
s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 300)); ov('forceload remove all'); time.sleep(3)
