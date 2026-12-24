"""Classify every block name of the world copy: GROUND (natural terrain), VEG (plants/trees), FLUID/AIR, BUILT (everything else).
BUILT is deliberately broad (anything not proven natural); clusters are reviewed by eye afterwards."""
import re
GROUND_MC='stone granite diorite andesite dirt grass_block gravel sand sandstone deepslate tuff calcite clay dripstone_block smooth_basalt coarse_dirt rooted_dirt magma_block amethyst_block budding_amethyst moss_block raw_copper_block podzol mud snow_block red_sand'.split()
GROUND_MOD={'create:asurine','create:limestone','create:scoria','create:veridium','create:crimsite','create:ochrum','tfmg:galena','tfmg:fireclay','tfmg:lignite','tfmg:bauxite','mekanism:block_salt','create_new_age:magnetite_block','cgs:guano_block'}
VEG_RE=re.compile(r'leaves$|_log$|leaf_pile$|short_grass|(^|:)fern$|large_fern|tall_grass|seagrass|kelp|sea_grass|sprout|toadstool|pumpkin$|barley|reed$|sugar_cane|wild_|berry_bush|mushroom|glow_lichen|moss_carpet|azalea|hanging_roots|poppy|dandelion|oxeye_daisy|cornflower|allium|lily_of_the_valley|amethyst_cluster|amethyst_bud|attached_pumpkin_stem|sourceberry')
def kind(n):
    ns,p=n.split(':')
    if p in('air','cave_air','void_air'): return 'air'
    if p in('water','lava','bubble_column') or n in('ad_astra:oil','createdieselgenerators:diesel'): return 'fluid'
    if ns=='minecraft' and p in GROUND_MC: return 'ground'
    if n in GROUND_MOD or p.endswith('_ore') or (ns=='molten_vents' and p.startswith('dormant_')): return 'ground'
    if VEG_RE.search(p) and not any(q in p for q in('stripped','planks','crate','carved','jack_o')): return 'veg'
    return 'built'
