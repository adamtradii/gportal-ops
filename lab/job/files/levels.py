"""levels.py <text>: driver for the lab farm: levels of the station's tanks and of the four towers, is the pump running, which chunks are forced"""
import re, time
s = farm.srv
def ask(cmd, want):
    m = s.size(); s.cmd(cmd); l = s.wait(want, 15, m); return (l or 'no answer').split(']: ')[-1].strip()[-160:]
def tank(x, y, z): t = ask('data get block %d %d %d TankContent' % (x, y, z), r'has the following block data|Found no elements|is not a block entity|No elements|not loaded'); q = re.search(r'amount: (\d+).*?id: "[a-z_]+:(\w+)"|id: "[a-z_]+:(\w+)".*?amount: (\d+)', t); return '%s %s' % ((q[1] or q[4]), (q[2] or q[3])) if q else 'empty' if 'Found no' in t or 'data: {}' in t else t[-60:]
out = {'tower %d' % (i + 1): tank(x, 70, z) for i, (x, z) in enumerate([(-1096, 4889), (-1088, 4889), (-1096, 4899), (-1088, 4899)])}
out['pump'] = ask('data get block -1106 75 4724 Running', r'has the following|Found no|not a block entity|not loaded')[-20:]
out['forced'] = ask('execute in minecraft:overworld run forceload query', r'force loaded|No force')[-160:]
print('LEVELS', args, out); farm.check('levels ' + ' '.join(args), None, str(out))
