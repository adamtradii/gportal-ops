import sys,collections
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/leadchk')
from box import box
S='/tmp/claude-0/s/964308353904/scratchpad/'
F=S+'fresh/region'; P=S+'lab-tunnels/world/region'
TREE=('leaves','_log','short_grass','fern','tall_grass','flower','dandelion','poppy','cornflower','sprout','bush','vine','clover','moss','mushroom','_ore','sapling','pumpkin','snow','tulip','daisy','allium','bluet','orchid','lily','violet','rose','lavender','wildflower','grass_block','dirt','stone','gravel','andesite','diorite','granite','tuff','deepslate','water','sand','clay','coarse','podzol','calcite','dripstone','air')
def nat(n): return n is None or any(t in n for t in TREE)
def cmp(name,x0,x1,y0,y1,z0,z1):
    bf=box(F,x0,x1,y0,y1,z0,z1); bp=box(P,x0,x1,y0,y1,z0,z1)
    d=collections.Counter((bp.get(k),bf[k]) for k in bf if bf[k]!=bp.get(k))
    odd=[(k,v) for k,v in d.items() if not (nat(k[0]) and nat(k[1]))]
    print(f'== {name}: cells {len(bf)} (pristine {len(bp)}), differing {sum(d.values())}, of which not plain nature<->nature: {sum(v for k,v in odd)}')
    for k,v in sorted(odd,key=lambda t:-t[1])[:30]: print('   ',v,k[0],'->',k[1])
    nb=collections.Counter(n for n in bf.values() if not nat(n)); print('   fresh non-natural blocks:',sum(nb.values()),nb.most_common(14))
    nbp=collections.Counter(n for n in bp.values() if not nat(n)); print('   pristine non-natural blocks:',sum(nbp.values()),nbp.most_common(8))
cmp('hilltop building',-1260,-1229,98,130,4788,4819)
cmp('house south (road helper: jungle planks, packed mud)',-1218,-1199,68,102,4877,4901)
cmp('Mekanism terrace',-1198,-1180,72,94,4812,4830)
cmp('pad + pumpjack',-1196,-1163,60,76,4843,4874)
