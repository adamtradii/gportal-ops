import pickle,re,collections
import numpy as np
S='/tmp/claude-0/s/964308353904/scratchpad/'; D=S+'terra/w7/cam/'
def world(tag):
    W=np.load(D+tag+'_W.npy',mmap_mode='r'); B=np.load(D+tag+'_B.npy',mmap_mode='r')
    n,bn,win=pickle.load(open(D+tag+'_n.pkl','rb'))
    return W,n,B,bn,win
X0,X1,Z0,Z1,Y0,Y1=-1240,-897,4520,5135,20,175
def base(n): return n.split('[')[0]
AIR={'minecraft:air','minecraft:cave_air','minecraft:void_air'}
def lutb(names,f): return np.array([bool(f(n)) for n in names])
def is_air(n): return base(n) in AIR
WATERB={'water','bubble_column','kelp','kelp_plant','seagrass','tall_seagrass','voltaic_sea_grass','vermilion_kelp','vermilion_kelp_plant'}
def is_water(n): return base(n).split(':')[1] in WATERB
def is_wlog(n): return 'waterlogged=true' in n
PLANT=('short_grass','tall_grass','fern','large_fern','sprout','barley','toadstool','poppy','dandelion','allium','cornflower','oxeye','lily_of_the_valley','azalea','leaf_pile','wild_onions','wild_','reed','sugar_cane','moss_carpet','glow_lichen','mushroom','bush','clover','petal','litter','tulip','orchid','bluet','rose','lavender','goldenrod','violet','sapling','vine','cattail','dead_bush','pointed_dripstone','small_amethyst','medium_amethyst','large_amethyst','amethyst_cluster','cobweb','hanging_roots','spore_blossom','dripleaf','flower','coral','sea_pickle','lily_pad','berry')
def is_plant(n):
    b=base(n).split(':')[1]
    if b in('flowering_azalea_leaves','azalea_leaves','grass_block'): return False
    return any(p in b for p in PLANT) and not b.endswith('_leaves') and not b.endswith('_block')
def is_leaf(n): return base(n).endswith('_leaves')
def is_log(n):
    b=base(n).split(':')[1]; return b.endswith('_log') or b.endswith('_wood') or b.endswith('_stem') and 'mushroom' not in b
def soil_like(n): return not(is_air(n) or is_water(n) or is_plant(n) or is_leaf(n) or is_log(n))
def ix(a,x0): return a-x0
P=np.load(S+'runs/6/plan2.npz')
def plan(): return P
