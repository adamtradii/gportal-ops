# Site audit: what the terrain pack must not touch

Copies: old = Dec 23 ~23:14 PT, new = world copy fetched 2026-12-23 23:52:56 PT (autosave may lag ~5 min). Middle copy ~23:31 used only to date things.
Re-run before the real run: `python3 scripts/terrain/site_audit.py --old <old region> --new <fresh region> --entities <fresh entities> --sable <fresh sable> --mask <plan2.npz> --out <dir>` (about 5 s). `protected.json` boxes are exact block or entity extents, without any safety margin.
Sections A-F below are what the script writes; this top part is a hand reading of them.

## Answer
- **Inside the edit mask: one thing of the owner's.** 48 `offroad:borehead_contraption_entity` in a plane at x -1159..-1159.3, y 73..99, z 4845..4868 (rock-cutting wheels on barrels). The blocks at those positions are air. A second plane of 48 stands at x -1195.6 (33 blocks outside). Their controllers point into Sable plot storage (near 20480995 / 20481005), and no sub-level stored in the new or middle copy holds those blocks. So they are probably leftovers of a tunnel-boring rig; I cannot prove whether it is dead. Treat as owner's: do not place or remove blocks at x -1164..-1156, y 68..103, z 4841..4871, and ask him.
- Also inside the mask, not provably his: 3 powered rails and 2 cobblestone at x -1208..-1206, y 68..69, z 4766..4770, buried about 28 blocks under the hill (unchanged since 23:14).
- Everything else built inside the mask carries world-generation signs (farm hut at x -1118..-1102 z 4880..4900, four molten vents, scattered pumpkins).

## Within 24 blocks outside the mask (owner)
- Factory / pumpjack machine x -1194..-1165, y -61..74, z 4845..4872 (3 blocks from the mask edge).
- Humvee standing as blocks x -1184..-1173, y 70..74, z 4852..4858, with honey glue and a contraption diagram.
- Mekanism setup x -1196..-1186, y 75..92, z 4817..4828, and a minecart drill contraption at -1185,76,4817.
- New megatorch -1236,69,4738 (placed after 23:14, in an underground air space).
- Possibly his: small cobblestone patches under the hill near the road; 3 super glue entities at x -1228..-1225 z 4783..4794; a named starbuncle "Mothball" at -1217,102,4795.
- Generated, listed so nobody mistakes it: the cobblestone dungeon with lootr chests at x -1239..-1225 z 4773..4796.

## Further off (not in protected.json)
- Hilltop "industrial area" x -1257..-1232 y 102..127 z 4791..4816 and the slab/jungle-plank building x -1215..-1202 z 4880..4898: both hold lootr chests, so they are generated structures, unchanged since 23:14. Whether he uses or added to them cannot be told from the copies.

## Sable sub-levels
None stored in the new copy (the file is header only). The ~23:31 copy held one vehicle (204 blocks, Humvee-like) at -1202,71.6,4856.8, bounds x -1206.9..-1196.9 z 4850.3..4863.7, while a block Humvee also stood at x -1178. In the new copy only the block one exists. The sub-level may have been removed, or be loaded and in use: check again right before the run.

## Player changes since 23:14
- Humvee blocks re-placed around x -1184..-1171, z 4852..4858 (178 placed, 67 removed).
- Megatorches removed at -1167,72,4830, -1189,77,4829 and -1229,101,4858; added at -1236,69,4738 and -1237,85,4946.
- No digging of any size (5 single blocks). In the mask only 4 blocks changed besides grass turning to dirt.

## Could not classify
Buried cobblestone/rail scraps, the super glue, the named starbuncle, and whether the borehead entities are live. Block-state-only changes (a lever flipped, a chest's contents) are not compared.


old `/tmp/claude-0/s/964308353904/scratchpad/wc/region` -> new `/tmp/claude-0/s/964308353904/scratchpad/fresh/region`; window x -1440..-929, z 4512..5119, y -64..191. Chunk columns missing: old 0, new 0. Block names only are compared (block-state changes are not seen).

## A. Changes old -> new

4799 blocks changed: natural noise 4522, digging 5, building 180, removed build 71, natural block added 21.

Top (before > after) pairs: grass_block > dirt 4443; biomesoplenty:fir_leaves > air 32; copycats:copycat_slope_layer > air 20; air > lava 17; air > copycats:copycat_byte_panel 13; large_amethyst_bud > amethyst_cluster 11; air > copycats:copycat_slope_layer 9; air > copycats:copycat_slab 9; air > copycats:copycat_stacked_half_layer 8; dirt > grass_block 7; air > gravel 6; medium_amethyst_bud > large_amethyst_bud 6; smooth_sandstone > air 6; air > small_amethyst_bud 5; air > cgs:guano_block 5; copycats:copycat_stacked_half_layer > air 5; copycats:copycat_trapdoor > air 5; gravel > air 4; air > copycats:copycat_shaft 4; copycats:copycat_shaft > air 4; copycats:copycat_byte_panel > copycats:copycat_sliding_door 4; copycats:copycat_byte_panel > create:copycat_panel 4; create:copycat_panel > air 4; air > copycats:copycat_board 4; copycats:copycat_board > air 4; air > create:redstone_link 3; create:redstone_link > smooth_sandstone 3; simulated:iron_handle > air 3; copycats:copycat_byte_panel > air 3; air > iron_bars 3

Non-noise clusters (at least 4 blocks, or any building):

| box | blocks | dig/build/removed/added | near mask | before > after |
|---|---|---|---|---|
| x -1184..-1171 y 69..74 z 4852..4858 | 247 | 0/178/67/2 | within24 | copycats:copycat_slope_layer>air 20, air>copycats:copycat_byte_panel 13, air>copycats:copycat_slope_layer 9, air>copycats:copycat_slab 9, air>copycats:copycat_stacked_half_layer 8 |
| x -1223..-1220 y -12..-12 z 4827..4827 | 4 | 2/0/0/2 | - | air>gravel 2, gravel>air 2 |
| x -1109..-1109 y 64..64 z 4880..4880 | 1 | 0/0/1/0 | inside | farmland>dirt 1 |
| x -1236..-1236 y 69..69 z 4738..4738 | 1 | 0/1/0/0 | within24 | air>torchmaster:megatorch 1 |
| x -1167..-1167 y 72..72 z 4830..4830 | 1 | 0/0/1/0 | within24 | torchmaster:megatorch>air 1 |
| x -1189..-1189 y 77..77 z 4829..4829 | 1 | 0/0/1/0 | within24 | torchmaster:megatorch>air 1 |
| x -1237..-1237 y 85..85 z 4946..4946 | 1 | 0/1/0/0 | - | air>torchmaster:megatorch 1 |
| x -1229..-1229 y 101..101 z 4858..4858 | 1 | 0/0/1/0 | - | torchmaster:megatorch>air 1 |

## B. Non-natural blocks inside the edit mask (y 40..140), newest copy


### Possibly the owner's

| id | count | box | new since old |
|---|---|---|---|
| minecraft:powered_rail | 3 | x -1206..-1206 y 69..69 z 4768..4770 | 0 |
| minecraft:cobblestone | 2 | x -1208..-1208 y 68..68 z 4768..4770 | 0 |

Block entities (0): none

### World-generated leftovers

| id | count | box | new since old |
|---|---|---|---|
| create:cut_crimsite | 52 | x -1129..-1125 y 40..67 z 4902..4905 | 0 |
| create:cut_scoria | 49 | x -1093..-1088 y 40..67 z 4847..4852 | 0 |
| minecraft:spruce_stairs | 41 | x -1117..-1112 y 69..72 z 4886..4891 | 0 |
| minecraft:mossy_cobblestone | 34 | x -1116..-1104 y 64..66 z 4880..4896 | 0 |
| create:cut_veridium | 30 | x -986..-981 y 40..52 z 4844..4849 | 0 |
| minecraft:spruce_trapdoor | 28 | x -1117..-1107 y 65..66 z 4881..4888 | 0 |
| minecraft:spruce_slab | 28 | x -1116..-1103 y 66..67 z 4886..4894 | 0 |
| minecraft:oak_planks | 23 | x -1116..-1112 y 65..70 z 4887..4892 | 0 |
| minecraft:carved_pumpkin | 21 | x -1162..-1045 y 64..72 z 4827..4940 | 0 |
| minecraft:mossy_stone_bricks | 19 | x -1116..-1104 y 65..65 z 4887..4893 | 0 |
| create:cut_ochrum | 11 | x -990..-985 y 40..41 z 5050..5055 | 0 |
| minecraft:mossy_stone_brick_stairs | 11 | x -1117..-1111 y 65..65 z 4891..4893 | 0 |
| minecraft:farmland | 7 | x -1106..-1103 y 64..64 z 4884..4892 | 0 |
| minecraft:jack_o_lantern | 5 | x -1161..-1070 y 65..72 z 4828..4915 | 0 |
| farmersdelight:carrot_crate | 5 | x -1106..-1105 y 65..66 z 4881..4883 | 0 |
| farmersdelight:cabbage_crate | 5 | x -1118..-1117 y 65..66 z 4886..4888 | 0 |
| create:cut_veridium_slab | 3 | x -982..-980 y 52..53 z 4846..4849 | 0 |
| minecraft:oak_fence | 3 | x -1116..-1112 y 67..69 z 4888..4892 | 0 |
| minecraft:dark_oak_fence | 3 | x -1114..-1114 y 70..70 z 4888..4890 | 0 |
| create:cut_ochrum_wall | 2 | x -988..-987 y 40..42 z 5049..5055 | 0 |
| farmersdelight:straw_bale | 2 | x -1115..-1114 y 64..64 z 4886..4886 | 0 |
| minecraft:mossy_cobblestone_slab | 2 | x -1105..-1105 y 64..65 z 4888..4888 | 0 |
| minecraft:smoker | 2 | x -1115..-1113 y 66..66 z 4888..4888 | 0 |
| farmersdelight:cutting_board | 2 | x -1114..-1107 y 66..67 z 4888..4889 | 0 |
| create:cut_scoria_slab | 2 | x -1092..-1089 y 67..67 z 4846..4846 | 0 |
| molten_vents:dormant_molten_veridium | 1 | x -983..-983 y 50..50 z 4846..4846 | 0 |
| create:cut_veridium_wall | 1 | x -987..-987 y 51..51 z 4844..4844 | 0 |
| molten_vents:dormant_molten_scoria | 1 | x -1091..-1091 y 65..65 z 4849..4849 | 0 |
| minecraft:spruce_fence_gate | 1 | x -1110..-1110 y 65..65 z 4887..4887 | 0 |
| molten_vents:dormant_molten_crimsite | 1 | x -1127..-1127 y 66..66 z 4904..4904 | 0 |
| create:cut_crimsite_slab | 1 | x -1127..-1127 y 67..67 z 4907..4907 | 0 |

Block entities (4): farmersdelight:cutting_board 2, minecraft:smoker 2

## C. Built clusters inside or within 24 blocks of the mask

| box | blocks | verdict | blocks in mask | main ids | block entities |
|---|---|---|---|---|---|
| x -1257..-1232 y 102..127 z 4791..4816 | 3097 | world-generated: has lootr / loot-table containers (generated structure) | 0 | green_terracotta 591, brown_terracotta 262, cobblestone 238, note_block 215, white_wool 131, dark_oak_planks 121 | create:simple_kinetic 94, minecraft:dropper 60, create:belt 42, minecraft:barrel 24, create:chute 22, create:fluid_pipe 21 |
| x -1194..-1165 y -61..74 z 4845..4872 | 1187 | possibly the owner's | 0 | create:industrial_iron_block 481, create:fluid_tank 144, createcasing:andesite_fluid_pipe 131, tfmg:heavy_casing_encased_shaft 83, createdieselgenerators:distillation_tank 54, copycats:copycat_slope_layer 25 | create:fluid_tank 144, createcasing:fluid_pipe 131, tfmg:tfmg_encased_shaft 83, copycats:multistate_copycat 57, createdieselgenerators:distillation_tank_block_entity 54, copycats:copycat 34 |
| x -1118..-1102 y 64..72 z 4880..4900 | 219 | world-generated: mossy blocks / cobwebs (generated ruin) | 219 | spruce_stairs 41, mossy_cobblestone 34, spruce_slab 28, spruce_trapdoor 28, oak_planks 23, mossy_stone_bricks 19 | farmersdelight:cutting_board 2, minecraft:smoker 2 |
| x -1043..-1035 y -14..-10 z 4573..4588 | 215 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 123, mossy_cobblestone 68, cobbled_deepslate 12, lootr:lootr_barrel 5, oak_planks 2, campfire 1 | lootr:lootr_barrel 5, minecraft:mob_spawner 1, minecraft:campfire 1, minecraft:furnace 1 |
| x -1239..-1225 y 67..73 z 4773..4796 | 191 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 126, mossy_cobblestone 62, lootr:lootr_chest 2, oak_planks 1 | lootr:lootr_chest 2 |
| x -1065..-1053 y 17..21 z 4963..4978 | 188 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 119, mossy_cobblestone 49, oak_planks 8, lootr:lootr_chest 3, cyan_bed 2, campfire 1 | lootr:lootr_chest 3, minecraft:bed 2, lootr:lootr_barrel 1, minecraft:smoker 1, minecraft:mob_spawner 1, minecraft:campfire 1 |
| x -1176..-1168 y -10..-6 z 4621..4629 | 187 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 126, mossy_cobblestone 59, spawner 1, lootr:lootr_chest 1 | lootr:lootr_chest 1, minecraft:mob_spawner 1 |
| x -1124..-1118 y -52..-48 z 4962..4970 | 158 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 110, mossy_cobblestone 45, lootr:lootr_chest 2, spawner 1 | lootr:lootr_chest 2, minecraft:mob_spawner 1 |
| x -1093..-1088 y -32..67 z 4846..4852 | 148 | world-generated: molten vent | 52 | create:cut_scoria 145, create:cut_scoria_slab 2, molten_vents:dormant_molten_scoria 1 |  |
| x -1129..-1125 y -26..67 z 4902..4907 | 144 | world-generated: molten vent | 54 | create:cut_crimsite 141, cobblestone 1, molten_vents:dormant_molten_crimsite 1, create:cut_crimsite_slab 1 |  |
| x -1010..-1004 y -33..-29 z 4843..4849 | 143 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 106, mossy_cobblestone 34, lootr:lootr_chest 2, spawner 1 | lootr:lootr_chest 2, minecraft:mob_spawner 1 |
| x -1221..-1215 y -16..-12 z 4730..4736 | 140 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 104, mossy_cobblestone 34, spawner 1, lootr:lootr_chest 1 | lootr:lootr_chest 1, minecraft:mob_spawner 1 |
| x -1154..-1148 y -5..-1 z 4852..4858 | 137 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 94, mossy_cobblestone 40, lootr:lootr_chest 2, spawner 1 | lootr:lootr_chest 2, minecraft:mob_spawner 1 |
| x -1157..-1151 y 29..33 z 4944..4950 | 137 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 102, mossy_cobblestone 33, spawner 1, lootr:lootr_chest 1 | minecraft:mob_spawner 1, lootr:lootr_chest 1 |
| x -961..-955 y -16..-12 z 5095..5103 | 136 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 84, mossy_cobblestone 50, spawner 1, lootr:lootr_chest 1 | minecraft:mob_spawner 1, lootr:lootr_chest 1 |
| x -959..-953 y -42..-38 z 4629..4635 | 130 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 91, mossy_cobblestone 36, chest 2, spawner 1 | minecraft:chest 2, minecraft:mob_spawner 1 |
| x -1073..-1067 y -17..-13 z 4940..4946 | 130 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 86, mossy_cobblestone 41, lootr:lootr_chest 2, spawner 1 | lootr:lootr_chest 2, minecraft:mob_spawner 1 |
| x -1182..-1176 y -45..-41 z 4604..4610 | 126 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 91, mossy_cobblestone 32, lootr:lootr_chest 2, spawner 1 | lootr:lootr_chest 2, minecraft:mob_spawner 1 |
| x -1032..-1026 y -26..-22 z 4714..4720 | 115 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 69, mossy_cobblestone 43, lootr:lootr_chest 2, spawner 1 | lootr:lootr_chest 2, minecraft:mob_spawner 1 |
| x -1196..-1186 y 75..92 z 4817..4828 | 110 | possibly the owner's | 0 | cobblestone 38, mekanism:bounding_block 28, mekanism:elite_universal_cable 23, chest 2, furnace 2, dirt_path 2 | mekanism:bounding_block 28, mekanism:elite_universal_cable 23, mekanismgenerators:advanced_solar_generator 2, mekanismgenerators:wind_generator 2, minecraft:furnace 2, minecraft:chest 2 |
| x -947..-941 y -13..-9 z 4945..4951 | 109 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 68, mossy_cobblestone 38, lootr:lootr_chest 2, spawner 1 | lootr:lootr_chest 2, minecraft:mob_spawner 1 |
| x -990..-985 y 11..42 z 5049..5055 | 51 | world-generated: molten vent | 13 | create:cut_ochrum 48, create:cut_ochrum_wall 2, molten_vents:dormant_molten_ochrum 1 |  |
| x -987..-980 y 31..53 z 4844..4849 | 41 | world-generated: molten vent | 35 | create:cut_veridium 36, create:cut_veridium_slab 3, molten_vents:dormant_molten_veridium 1, create:cut_veridium_wall 1 |  |
| x -1055..-1049 y -21..-17 z 5119..5119 | 35 | world-generated: mossy blocks / cobwebs (generated ruin) | 0 | cobblestone 29, mossy_cobblestone 6 |  |
| x -938..-929 y -1..5 z 4583..4590 | 35 | world-generated: deep planks/fence/cobble only (mineshaft-like) | 0 | oak_planks 27, oak_fence 8 |  |
| x -1213..-1209 y 19..21 z 4779..4783 | 25 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 9, oak_planks 9, lootr:lootr_barrel 4, campfire 1, furnace 1, fletching_table 1 | lootr:lootr_barrel 4, minecraft:furnace 1, minecraft:campfire 1 |
| x -974..-970 y -52..-50 z 4551..4555 | 24 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 9, oak_planks 6, lootr:lootr_barrel 4, campfire 1, deepslate_brick_wall 1, cartography_table 1 | lootr:lootr_barrel 4, minecraft:furnace 1, minecraft:campfire 1 |
| x -1240..-1236 y -7..-5 z 4733..4737 | 24 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 9, oak_planks 6, lootr:lootr_barrel 5, campfire 1, deepslate_brick_wall 1, easyanvils:minecraft/damaged_anvil 1 | lootr:lootr_barrel 5, minecraft:blast_furnace 1, easyanvils:anvil 1, minecraft:campfire 1 |
| x -1128..-1124 y 12..14 z 4990..4994 | 24 | world-generated: has lootr / loot-table containers (generated structure) | 0 | oak_planks 8, cobblestone 6, lootr:lootr_barrel 5, campfire 1, deepslate_brick_wall 1, furnace 1 | lootr:lootr_barrel 5, easyanvils:anvil 1, lootr:lootr_chest 1, minecraft:campfire 1, minecraft:furnace 1 |
| x -1184..-1180 y 20..22 z 5114..5117 | 24 | world-generated: has lootr / loot-table containers (generated structure) | 0 | oak_planks 10, cobblestone 5, lootr:lootr_barrel 5, campfire 1, cartography_table 1, cobblestone_wall 1 | lootr:lootr_barrel 5, minecraft:campfire 1, minecraft:blast_furnace 1 |
| x -1141..-1137 y -43..-41 z 4942..4946 | 23 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 8, oak_planks 5, lootr:lootr_barrel 5, tnt 1, campfire 1, crafting_table 1 | lootr:lootr_barrel 5, minecraft:furnace 1, minecraft:campfire 1, lootr:lootr_trapped_chest 1 |
| x -1231..-1227 y -11..-9 z 4749..4753 | 23 | world-generated: has lootr / loot-table containers (generated structure) | 0 | oak_planks 10, cobbled_deepslate 4, cyan_bed 2, campfire 1, smoker 1, candle 1 | minecraft:bed 2, lootr:lootr_barrel 1, minecraft:smoker 1, lootr:lootr_chest 1, minecraft:campfire 1 |
| x -972..-968 y -3..-1 z 4978..4982 | 23 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 8, lootr:lootr_barrel 6, oak_planks 4, campfire 1, smoker 1, crafting_table 1 | lootr:lootr_barrel 6, minecraft:smoker 1, minecraft:campfire 1, lootr:lootr_chest 1 |
| x -1001..-997 y -2..0 z 4914..4918 | 23 | world-generated: has lootr / loot-table containers (generated structure) | 0 | oak_planks 8, cobbled_deepslate 7, cyan_bed 2, campfire 1, smoker 1, lootr:lootr_barrel 1 | minecraft:bed 2, lootr:lootr_chest 1, lootr:lootr_barrel 1, minecraft:campfire 1, minecraft:smoker 1 |
| x -964..-960 y -52..-50 z 4779..4783 | 22 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 11, oak_planks 3, magenta_bed 2, campfire 1, furnace 1, lootr:lootr_barrel 1 | minecraft:bed 2, lootr:lootr_chest 1, minecraft:furnace 1, minecraft:campfire 1, lootr:lootr_barrel 1 |
| x -1102..-1098 y -37..-35 z 4713..4717 | 22 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 11, oak_planks 3, magenta_bed 2, campfire 1, smoker 1, crafting_table 1 | minecraft:bed 2, minecraft:campfire 1, lootr:lootr_barrel 1, lootr:lootr_chest 1, minecraft:smoker 1 |
| x -1129..-1125 y -1..1 z 4861..4865 | 22 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 11, yellow_bed 2, oak_planks 2, campfire 1, candle 1, cartography_table 1 | minecraft:bed 2, lootr:lootr_barrel 1, minecraft:campfire 1, lootr:lootr_chest 1, minecraft:furnace 1 |
| x -1136..-1132 y 37..39 z 4794..4798 | 22 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 13, oak_planks 2, red_bed 2, campfire 1, furnace 1, lootr:lootr_barrel 1 | minecraft:bed 2, easyanvils:anvil 1, lootr:lootr_barrel 1, minecraft:furnace 1, minecraft:campfire 1 |
| x -1125..-1121 y -40..-39 z 4673..4677 | 21 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 8, oak_planks 6, yellow_bed 2, campfire 1, cartography_table 1, lootr:lootr_barrel 1 | minecraft:bed 2, lootr:lootr_barrel 1, lootr:lootr_chest 1, minecraft:blast_furnace 1, minecraft:campfire 1 |
| x -1102..-1098 y -20..-18 z 4633..4637 | 21 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 8, oak_planks 5, yellow_bed 2, campfire 1, furnace 1, lootr:lootr_barrel 1 | minecraft:bed 2, minecraft:campfire 1, lootr:lootr_chest 1, minecraft:furnace 1, lootr:lootr_barrel 1 |
| x -1038..-1034 y -3..-1 z 4594..4598 | 21 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 13, green_bed 2, campfire 1, smoker 1, candle 1, lootr:lootr_barrel 1 | minecraft:bed 2, lootr:lootr_barrel 1, easyanvils:anvil 1, minecraft:smoker 1, minecraft:campfire 1 |
| x -953..-949 y -3..-1 z 5018..5022 | 21 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 11, lootr:lootr_barrel 6, campfire 1, furnace 1, lootr:lootr_chest 1, easyanvils:minecraft/chipped_anvil 1 | lootr:lootr_barrel 6, minecraft:campfire 1, minecraft:furnace 1, easyanvils:anvil 1, lootr:lootr_chest 1 |
| x -1127..-1123 y 22..24 z 4583..4587 | 21 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 9, oak_planks 4, cyan_bed 2, campfire 1, crafting_table 1, lootr:lootr_barrel 1 | minecraft:bed 2, minecraft:campfire 1, lootr:lootr_barrel 1, lootr:lootr_chest 1, minecraft:blast_furnace 1 |
| x -1001..-997 y -27..-25 z 4911..4915 | 20 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 12, green_bed 2, campfire 1, candle 1, cartography_table 1, lootr:lootr_barrel 1 | minecraft:bed 2, lootr:lootr_barrel 1, lootr:lootr_chest 1, minecraft:blast_furnace 1, minecraft:campfire 1 |
| x -1160..-1156 y -14..-12 z 4861..4865 | 20 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 7, oak_planks 5, lootr:lootr_barrel 3, campfire 1, smoker 1, lootr:lootr_chest 1 | lootr:lootr_barrel 3, minecraft:campfire 1, minecraft:smoker 1, easyanvils:anvil 1, lootr:lootr_chest 1 |
| x -1166..-1162 y -7..-5 z 4755..4759 | 20 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 9, oak_planks 4, yellow_bed 2, campfire 1, smoker 1, deepslate_brick_wall 1 | minecraft:bed 2, lootr:lootr_barrel 1, minecraft:smoker 1, minecraft:campfire 1 |
| x -1183..-1179 y 12..13 z 4816..4820 | 20 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 13, gray_bed 2, campfire 1, smoker 1, crafting_table 1, lootr:lootr_barrel 1 | minecraft:bed 2, minecraft:campfire 1, minecraft:smoker 1, lootr:lootr_chest 1, lootr:lootr_barrel 1 |
| x -1210..-1206 y 25..26 z 4730..4734 | 20 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 13, gray_bed 2, campfire 1, crafting_table 1, furnace 1, lootr:lootr_barrel 1 | minecraft:bed 2, minecraft:campfire 1, minecraft:furnace 1, lootr:lootr_chest 1, lootr:lootr_barrel 1 |
| x -1130..-1127 y -17..-15 z 4938..4942 | 19 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 10, magenta_bed 2, campfire 1, potted_bamboo 1, candle 1, furnace 1 | minecraft:bed 2, lootr:lootr_chest 1, minecraft:furnace 1, lootr:lootr_barrel 1, minecraft:campfire 1 |
| x -987..-983 y -16..-14 z 4754..4758 | 19 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 11, yellow_bed 2, campfire 1, smoker 1, candle 1, lootr:lootr_barrel 1 | minecraft:bed 2, easyanvils:anvil 1, minecraft:smoker 1, minecraft:campfire 1, lootr:lootr_barrel 1 |
| x -1083..-1079 y -7..-5 z 5108..5112 | 19 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 11, green_bed 2, campfire 1, smoker 1, potted_bamboo 1, lootr:lootr_barrel 1 | minecraft:bed 2, lootr:lootr_chest 1, minecraft:smoker 1, lootr:lootr_barrel 1, minecraft:campfire 1 |
| x -1056..-1052 y -55..-53 z 4773..4777 | 18 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 7, oak_planks 4, yellow_bed 2, campfire 1, deepslate_brick_wall 1, crafting_table 1 | minecraft:bed 2, minecraft:furnace 1, minecraft:campfire 1, lootr:lootr_barrel 1 |
| x -1046..-1042 y -43..-42 z 4578..4582 | 18 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 6, oak_planks 6, cyan_bed 2, campfire 1, furnace 1, lootr:lootr_barrel 1 | minecraft:bed 2, lootr:lootr_barrel 1, minecraft:furnace 1, minecraft:campfire 1 |
| x -1230..-1226 y 1..3 z 4810..4814 | 18 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 6, lootr:lootr_barrel 3, cobblestone 2, oak_planks 2, campfire 1, cobbled_deepslate_wall 1 | lootr:lootr_barrel 3, easyanvils:anvil 1, minecraft:campfire 1, minecraft:blast_furnace 1 |
| x -1086..-1082 y -12..-10 z 4911..4915 | 17 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 4, oak_planks 4, green_bed 2, campfire 1, candle 1, lootr:lootr_barrel 1 | minecraft:bed 2, minecraft:campfire 1, minecraft:blast_furnace 1, lootr:lootr_barrel 1, lootr:lootr_chest 1 |
| x -1185..-1181 y 35..37 z 4953..4956 | 17 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 5, oak_planks 3, cyan_bed 2, campfire 1, smoker 1, lootr:lootr_barrel 1 | minecraft:bed 2, minecraft:smoker 1, lootr:lootr_chest 1, minecraft:campfire 1, easyanvils:anvil 1, lootr:lootr_barrel 1 |
| x -1031..-1028 y -41..-39 z 4569..4573 | 16 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 5, oak_planks 3, red_bed 2, campfire 1, smoker 1, crafting_table 1 | minecraft:bed 2, lootr:lootr_barrel 1, lootr:lootr_chest 1, minecraft:smoker 1, minecraft:campfire 1 |
| x -1179..-1175 y -15..-14 z 4814..4818 | 16 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 5, oak_planks 3, magenta_bed 2, tnt 1, campfire 1, crafting_table 1 | minecraft:bed 2, minecraft:blast_furnace 1, lootr:lootr_barrel 1, minecraft:campfire 1, lootr:lootr_trapped_chest 1 |
| x -1207..-1199 y 67..68 z 4802..4804 | 16 | possibly the owner's | 0 | cobblestone 16 |  |
| x -1074..-1070 y -27..-25 z 4801..4805 | 15 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 7, yellow_bed 2, campfire 1, candle 1, cartography_table 1, lootr:lootr_barrel 1 | minecraft:bed 2, minecraft:blast_furnace 1, minecraft:campfire 1, lootr:lootr_barrel 1 |
| x -1112..-1109 y -27..-25 z 5014..5017 | 15 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 6, lootr:lootr_barrel 3, campfire 1, cartography_table 1, furnace 1, oak_planks 1 | lootr:lootr_barrel 3, minecraft:furnace 1, minecraft:campfire 1, lootr:lootr_chest 1 |
| x -1231..-1228 y -29..-27 z 4803..4807 | 14 | world-generated: has lootr / loot-table containers (generated structure) | 0 | oak_planks 5, lootr:lootr_barrel 4, campfire 1, cartography_table 1, lootr:lootr_chest 1, cobbled_deepslate_wall 1 | lootr:lootr_barrel 4, minecraft:campfire 1, lootr:lootr_chest 1, minecraft:blast_furnace 1 |
| x -1115..-1111 y 23..25 z 4722..4726 | 14 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobblestone 6, yellow_bed 2, campfire 1, candle 1, furnace 1, lootr:lootr_barrel 1 | minecraft:bed 2, minecraft:furnace 1, lootr:lootr_barrel 1, easyanvils:anvil 1, lootr:lootr_chest 1, minecraft:campfire 1 |
| x -1170..-1166 y -26..-24 z 5082..5085 | 12 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 5, lootr:lootr_barrel 4, campfire 1, cartography_table 1, furnace 1 | lootr:lootr_barrel 4, minecraft:furnace 1, minecraft:campfire 1 |
| x -1240..-1234 y 80..80 z 4765..4772 | 12 | possibly the owner's | 0 | cobblestone 12 |  |
| x -1230..-1227 y 81..82 z 4768..4771 | 12 | possibly the owner's | 0 | cobblestone 12 |  |
| x -1054..-1051 y -43..-41 z 4577..4581 | 11 | world-generated: has lootr / loot-table containers (generated structure) | 0 | cobbled_deepslate 4, red_bed 2, campfire 1, furnace 1, lootr:lootr_barrel 1, cobblestone_wall 1 | minecraft:bed 2, lootr:lootr_barrel 1, easyanvils:anvil 1, minecraft:campfire 1, minecraft:furnace 1 |
| x -1020..-1018 y -36..-35 z 4964..4968 | 11 | world-generated: deep planks/fence/cobble only (mineshaft-like) | 0 | cobblestone 11 |  |
| x -1233..-1228 y 67..68 z 4801..4802 | 10 | possibly the owner's | 0 | cobblestone 10 |  |
| x -1208..-1206 y 68..69 z 4766..4770 | 7 | possibly the owner's | 5 | powered_rail 5, cobblestone 2 |  |
| x -1135..-1134 y -54..-53 z 4725..4728 | 4 | world-generated: deep planks/fence/cobble only (mineshaft-like) | 0 | cobblestone 4 |  |
| x -1188..-1186 y -41..-37 z 4823..4827 | 3 | world-generated: deep planks/fence/cobble only (mineshaft-like) | 0 | cobblestone 3 |  |
| x -929..-929 y -2..-2 z 4583..4585 | 3 | world-generated: deep planks/fence/cobble only (mineshaft-like) | 0 | oak_planks 3 |  |
| x -1084..-1080 y 65..66 z 4869..4877 | 3 | world-generated: scattered pumpkins (world decoration) | 3 | carved_pumpkin 3 |  |
| x -1236..-1236 y 69..69 z 4738..4738 | 1 | possibly the owner's | 0 | torchmaster:megatorch 1 |  |
| x -1238..-1238 y 69..69 z 4785..4785 | 1 | possibly the owner's | 0 | cobblestone 1 |  |

## D. Entities inside or within 24 blocks of the mask

| id | where | count | x | y | z |
|---|---|---|---|---|---|
| ars_nouveau:drygmy | within24 | 1 | -1176.7..-1176.7 | 80.0..80.0 | 4703.3..4703.3 |
| ars_nouveau:starbuncle | inside | 1 | -1108.5..-1108.5 | 66.0..66.0 | 4897.5..4897.5 |
| ars_nouveau:starbuncle | within24 | 1 | -1217.2..-1217.2 | 102.0..102.0 | 4795.6..4795.6 |
| artifacts:mimic | inside | 9 | -1212.5..-985.5 | -42.0..38.0 | 4573.5..4803.5 |
| artifacts:mimic | within24 | 4 | -1229.5..-972.5 | -51.0..21.0 | 4555.5..5117.5 |
| create:contraption | within24 | 1 | -1185.5..-1185.5 | 76.1..76.1 | 4817.4..4817.4 |
| create:super_glue | within24 | 3 | -1227.0..-1225.5 | 69.0..71.0 | 4784.5..4793.5 |
| creeperoverhaul:cave_creeper | inside | 1 | -1169.5..-1169.5 | 13.0..13.0 | 4749.5..4749.5 |
| creeperoverhaul:cave_creeper | within24 | 1 | -1165.5..-1165.5 | 5.0..5.0 | 4816.5..4816.5 |
| lootr:item_frame | inside | 1 | -1106.0..-1106.0 | 66.5..66.5 | 4889.5..4889.5 |
| minecraft:bat | inside | 3 | -1170.5..-1139.7 | -5.9..15.1 | 4747.9..4820.5 |
| minecraft:bat | within24 | 4 | -1193.4..-1168.2 | 11.1..56.0 | 4758.7..4859.0 |
| minecraft:cow | inside | 2 | -1115.8..-1104.3 | 71.0..71.0 | 4731.7..4773.1 |
| minecraft:creeper | inside | 4 | -1161.5..-1126.5 | -42.0..-6.0 | 4817.2..4831.5 |
| minecraft:creeper | within24 | 3 | -1168.5..-1164.5 | -42.0..-15.0 | 4830.5..4875.5 |
| minecraft:enderman | inside | 2 | -1159.5..-1132.5 | 32.0..53.0 | 4741.5..4810.6 |
| minecraft:enderman | within24 | 1 | -1191.4..-1191.4 | -19.0..-19.0 | 4775.5..4775.5 |
| minecraft:fox | inside | 2 | -1132.7..-1112.3 | 71.0..71.0 | 4665.6..4780.4 |
| minecraft:glow_squid | inside | 2 | -1158.5..-1155.4 | -46.0..-44.0 | 4841.4..4844.6 |
| minecraft:item | inside | 40 | -1173.1..-937.0 | -38.0..71.0 | 4655.1..5094.4 |
| minecraft:item | within24 | 10 | -1207.5..-933.7 | -12.0..83.0 | 4735.2..5106.6 |
| minecraft:minecart | within24 | 1 | -1185.5..-1185.5 | 76.1..76.1 | 4817.4..4817.4 |
| minecraft:pig | inside | 1 | -1127.8..-1127.8 | 67.0..67.0 | 5060.5..5060.5 |
| minecraft:pig | within24 | 4 | -1185.3..-1175.8 | 63.0..70.0 | 4921.9..5037.9 |
| minecraft:skeleton | inside | 10 | -1212.5..-1106.5 | -26.0..42.0 | 4770.5..4936.5 |
| minecraft:skeleton | within24 | 8 | -1229.3..-1164.5 | -42.0..31.0 | 4765.6..4952.5 |
| minecraft:spider | inside | 1 | -1142.3..-1142.3 | -12.9..-12.9 | 4900.3..4900.3 |
| minecraft:witch | within24 | 1 | -1170.5..-1170.5 | -40.0..-40.0 | 4837.5..4837.5 |
| minecraft:wolf | within24 | 2 | -1185.7..-1177.7 | 70.0..80.0 | 4700.7..5039.7 |
| minecraft:zombie | inside | 1 | -1159.3..-1159.3 | 21.0..21.0 | 4754.4..4754.4 |
| offroad:borehead_contraption_entity | inside | 48 | -1159.3..-1159.0 | 72.9..99.1 | 4845.5..4867.7 |
| simulated:contraption_diagram | within24 | 1 | -1177.5..-1177.5 | 72.5..72.5 | 4856.0..4856.0 |
| simulated:honey_glue | within24 | 1 | -1178.0..-1178.0 | 70.0..70.0 | 4855.5..4855.5 |
| zombie_variants:cave_zombie | inside | 6 | -1161.5..-1135.5 | -42.0..-10.0 | 4836.3..4893.5 |
| zombie_variants:cave_zombie | within24 | 1 | -1221.5..-1221.5 | -24.0..-24.0 | 4770.5..4770.5 |

Contraption controllers (the block that drives each contraption entity):
- 48 x offroad:borehead_contraption_entity near x -1159: controller x 20481005..20481005 y 128..155 z 20495350..20495373 = Sable plot storage (a sub-level), not world coordinates

## E. Sable sub-levels stored in the newest copy: 0


## F. Protected boxes (protected.json)

| box | kind | what |
|---|---|---|
| x -1194..-1165 y -61..74 z 4845..4872 | owner | factory / pumpjack machine (Create, TFMG, diesel) |
| x -1196..-1186 y 75..92 z 4817..4828 | owner | Mekanism power / storage / machine setup |
| x -1207..-1199 y 67..68 z 4802..4804 | possibly_owner | placed blocks: cobblestone 16 |
| x -1240..-1234 y 80..80 z 4765..4772 | possibly_owner | placed blocks: cobblestone 12 |
| x -1230..-1227 y 81..82 z 4768..4771 | possibly_owner | placed blocks: cobblestone 12 |
| x -1233..-1228 y 67..68 z 4801..4802 | possibly_owner | placed blocks: cobblestone 10 |
| x -1208..-1206 y 68..69 z 4766..4770 | possibly_owner | placed blocks: powered_rail 5, cobblestone 2 |
| x -1236..-1236 y 69..69 z 4738..4738 | owner | megatorch |
| x -1238..-1238 y 69..69 z 4785..4785 | possibly_owner | placed blocks: cobblestone 1 |
| x -1184..-1173 y 70..74 z 4852..4858 | owner | vehicle standing as blocks (Humvee parts) |
| x -1219..-1217 y 101..103 z 4794..4796 | possibly_owner | 1 x ars_nouveau:starbuncle (entity) |
| x -1228..-1225 y 68..72 z 4783..4794 | possibly_owner | 3 x create:super_glue (entity) |
| x -1187..-1185 y 75..77 z 4816..4818 | owner | 1 x minecraft:minecart (entity) |
| x -1190..-1182 y 72..80 z 4813..4821 | owner | 1 x create:contraption (entity) |
| x -1200..-1192 y 68..102 z 4843..4873 | owner | 48 x offroad:borehead_contraption_entity (entity) |
| x -1164..-1156 y 68..103 z 4841..4871 | owner | 48 x offroad:borehead_contraption_entity (entity) |
| x -1192..-1184 y 67..75 z 4862..4870 | owner | 1 x create:stationary_contraption (entity) |
| x -1184..-1172 y 69..75 z 4852..4859 | owner | 1 x simulated:honey_glue (entity) |
| x -1182..-1174 y 68..76 z 4852..4860 | owner | 1 x simulated:contraption_diagram (entity) |

## Classification used

Natural ids present: ad_astra:oil, ars_nouveau:sourceberry_bush, biomesoplenty:barley, biomesoplenty:fir_leaves, biomesoplenty:fir_log, biomesoplenty:maple_log, biomesoplenty:orange_maple_leaf_pile, biomesoplenty:orange_maple_leaves, biomesoplenty:reed, biomesoplenty:sprout, biomesoplenty:toadstool, biomesoplenty:yellow_maple_leaf_pile, biomesoplenty:yellow_maple_leaves, cgs:deepslate_lead_ore, cgs:guano_block, cgs:lead_ore, create:asurine, create:crimsite, create:deepslate_zinc_ore, create:limestone, create:ochrum, create:scoria, create:veridium, create:zinc_ore, create_mf:sulfur_ore, create_new_age:magnetite_block, create_new_age:thorium_ore, createpropulsion:deepslate_platinum_ore, createpropulsion:platinum_ore, creatingspace:deepslate_nickel_ore, creatingspace:nickel_ore, farmersdelight:wild_beetroots, farmersdelight:wild_cabbages, farmersdelight:wild_carrots, farmersdelight:wild_onions, garnished:vermilion_kelp, garnished:vermilion_kelp_plant, garnished:voltaic_sea_grass, irons_spellbooks:deepslate_mithril_ore, mekanism:block_salt, mekanism:deepslate_fluorite_ore, mekanism:deepslate_lead_ore, mekanism:deepslate_osmium_ore, mekanism:deepslate_tin_ore, mekanism:deepslate_uranium_ore, mekanism:fluorite_ore, mekanism:lead_ore, mekanism:osmium_ore, mekanism:tin_ore, mekanism:uranium_ore, minecraft:allium, minecraft:amethyst_block, minecraft:amethyst_cluster, minecraft:andesite, minecraft:attached_pumpkin_stem, minecraft:azalea, minecraft:bedrock, minecraft:birch_log, minecraft:brewing_stand, minecraft:brown_mushroom, minecraft:brown_mushroom_block, minecraft:bubble_column, minecraft:budding_amethyst, minecraft:calcite, minecraft:chiseled_sandstone, minecraft:clay, minecraft:coal_ore, minecraft:coarse_dirt, minecraft:cobweb, minecraft:copper_ore, minecraft:cornflower, minecraft:dandelion, minecraft:deepslate, minecraft:deepslate_coal_ore, minecraft:deepslate_copper_ore, minecraft:deepslate_diamond_ore, minecraft:deepslate_gold_ore, minecraft:deepslate_iron_ore, minecraft:deepslate_lapis_ore, minecraft:deepslate_redstone_ore, minecraft:diamond_ore, minecraft:diorite, minecraft:dirt, minecraft:dripstone_block, minecraft:fern, minecraft:glow_lichen, minecraft:gold_ore, minecraft:granite, minecraft:grass_block, minecraft:gravel, minecraft:hanging_roots, minecraft:iron_ore, minecraft:kelp, minecraft:kelp_plant, minecraft:lapis_ore, minecraft:large_amethyst_bud, minecraft:large_fern, minecraft:lava, minecraft:lily_of_the_valley, minecraft:magma_block, minecraft:medium_amethyst_bud, minecraft:moss_block, minecraft:moss_carpet, minecraft:oak_leaves, minecraft:oak_log, minecraft:obsidian, minecraft:oxeye_daisy, minecraft:poppy, minecraft:pumpkin, minecraft:raw_copper_block, minecraft:raw_iron_block, minecraft:redstone_ore, minecraft:rooted_dirt, minecraft:sand, minecraft:sandstone, minecraft:seagrass, minecraft:short_grass, minecraft:shroomlight, minecraft:small_amethyst_bud, minecraft:smooth_basalt, minecraft:spruce_log, minecraft:stone, minecraft:sugar_cane, minecraft:sweet_berry_bush, minecraft:tall_grass, minecraft:tall_seagrass, minecraft:tuff, minecraft:water, mysticalagriculture:deepslate_inferium_ore, mysticalagriculture:deepslate_prosperity_ore, mysticalagriculture:inferium_ore, mysticalagriculture:prosperity_ore, tfmg:bauxite, tfmg:crude_oil, tfmg:deepslate_lead_ore, tfmg:deepslate_lithium_ore, tfmg:deepslate_nickel_ore, tfmg:fireclay, tfmg:fossilstone, tfmg:galena, tfmg:lead_ore, tfmg:lignite, tfmg:lithium_ore, tfmg:nickel_ore, tfmg:oil_deposit


Built ids present: aquaculture:tackle_box, aquaculture:worm_farm, copycats:copycat_board, copycats:copycat_byte, copycats:copycat_byte_panel, copycats:copycat_shaft, copycats:copycat_slab, copycats:copycat_sliding_door, copycats:copycat_slope, copycats:copycat_slope_layer, copycats:copycat_stacked_half_layer, copycats:copycat_trapdoor, create:analog_lever, create:andesite_belt_funnel, create:andesite_casing, create:andesite_encased_cogwheel, create:andesite_encased_large_cogwheel, create:andesite_encased_shaft, create:andesite_ladder, create:andesite_scaffolding, create:belt, create:black_seat, create:blaze_burner, create:brass_encased_shaft, create:brass_funnel, create:chute, create:cogwheel, create:copycat_panel, create:creative_crate, create:cut_andesite, create:cut_crimsite, create:cut_crimsite_slab, create:cut_dripstone, create:cut_ochrum, create:cut_ochrum_wall, create:cut_scoria, create:cut_scoria_slab, create:cut_veridium, create:cut_veridium_slab, create:cut_veridium_wall, create:depot, create:encased_chain_drive, create:fluid_pipe, create:fluid_tank, create:flywheel, create:glass_fluid_pipe, create:industrial_iron_block, create:item_vault, create:large_cogwheel, create:large_water_wheel, create:mechanical_arm, create:mechanical_pump, create:metal_girder, create:ornate_iron_window_pane, create:redstone_link, create:rose_quartz_lamp, create:schematic_table, create:schematicannon, create:shaft, create:small_tuff_brick_slab, create:small_tuff_brick_stairs, create:small_tuff_bricks, create:spruce_window_pane, create:water_wheel_structure, create:zinc_block, create_connected:brass_gearbox, create_connected:encased_chain_cogwheel, create_connected:kinetic_battery, create_connected:six_way_gearbox, createbigcannons:cannon_mount, createbigcannons:steel_autocannon_barrel, createbigcannons:steel_autocannon_breech, createbigcannons:steel_autocannon_recoil_spring, createcasing:andesite_fluid_pipe, createcasing:andesite_mechanical_pump, createcasing:industrial_iron_gearbox, createdieselgenerators:diesel, createdieselgenerators:distillation_tank, createdieselgenerators:large_diesel_engine, createdieselgenerators:pumpjack_bearing, createdieselgenerators:pumpjack_crank, createdieselgenerators:pumpjack_hole, easyanvils:minecraft/anvil, easyanvils:minecraft/chipped_anvil, easyanvils:minecraft/damaged_anvil, farmersdelight:beetroot_crate, farmersdelight:cabbage_crate, farmersdelight:carrot_crate, farmersdelight:cooking_pot, farmersdelight:cutting_board, farmersdelight:stove, farmersdelight:straw_bale, lootr:lootr_barrel, lootr:lootr_chest, lootr:lootr_trapped_chest, mekanism:bounding_block, mekanism:crusher, mekanism:elite_universal_cable, mekanism:ultimate_energy_cube, mekanism:ultimate_smelting_factory, mekanism:ultimate_universal_cable, mekanismgenerators:advanced_solar_generator, mekanismgenerators:wind_generator, minecraft:acacia_fence_gate, minecraft:acacia_trapdoor, minecraft:andesite_slab, minecraft:barrel, minecraft:beetroots, minecraft:birch_fence, minecraft:birch_planks, minecraft:birch_stairs, minecraft:blast_furnace, minecraft:brown_concrete, minecraft:brown_terracotta, minecraft:brown_wool, minecraft:campfire, minecraft:candle, minecraft:candle_cake, minecraft:cartography_table, minecraft:carved_pumpkin, minecraft:chain, minecraft:chest, minecraft:cobbled_deepslate, minecraft:cobbled_deepslate_wall, minecraft:cobblestone, minecraft:cobblestone_stairs, minecraft:cobblestone_wall, minecraft:crafting_table, minecraft:cut_sandstone, minecraft:cyan_bed, minecraft:cyan_terracotta, minecraft:dark_oak_fence, minecraft:dark_oak_planks, minecraft:dark_oak_slab, minecraft:dark_oak_stairs, minecraft:deepslate_brick_wall, minecraft:dirt_path, minecraft:dispenser, minecraft:dropper, minecraft:farmland, minecraft:fletching_table, minecraft:furnace, minecraft:gray_bed, minecraft:gray_glazed_terracotta, minecraft:green_bed, minecraft:green_terracotta, minecraft:iron_bars, minecraft:iron_trapdoor, minecraft:jack_o_lantern, minecraft:jungle_planks, minecraft:jungle_slab, minecraft:jungle_stairs, minecraft:lantern, minecraft:lever, minecraft:light_gray_concrete, minecraft:light_gray_concrete_powder, minecraft:light_gray_wool, minecraft:lightning_rod, minecraft:magenta_bed, minecraft:mossy_cobblestone, minecraft:mossy_cobblestone_slab, minecraft:mossy_stone_brick_stairs, minecraft:mossy_stone_bricks, minecraft:note_block, minecraft:oak_door, minecraft:oak_fence, minecraft:oak_planks, minecraft:oak_slab, minecraft:oak_stairs, minecraft:oak_trapdoor, minecraft:orange_carpet, minecraft:packed_mud, minecraft:potted_bamboo, minecraft:potted_dead_bush, minecraft:potted_red_tulip, minecraft:powered_rail, minecraft:red_bed, minecraft:red_carpet, minecraft:redstone_lamp, minecraft:redstone_torch, minecraft:scaffolding, minecraft:smithing_table, minecraft:smoker, minecraft:smooth_sandstone, minecraft:smooth_stone, minecraft:smooth_stone_slab, minecraft:spawner, minecraft:spruce_fence, minecraft:spruce_fence_gate, minecraft:spruce_planks, minecraft:spruce_slab, minecraft:spruce_stairs, minecraft:spruce_trapdoor, minecraft:stone_brick_wall, minecraft:stone_slab, minecraft:stone_stairs, minecraft:stripped_birch_wood, minecraft:stripped_jungle_wood, minecraft:stripped_oak_log, minecraft:stripped_oak_wood, minecraft:tnt, minecraft:trapped_chest, minecraft:white_wool, minecraft:yellow_bed, molten_vents:dormant_molten_crimsite, molten_vents:dormant_molten_ochrum, molten_vents:dormant_molten_scoria, molten_vents:dormant_molten_veridium, offroad:wheel_mount, refinedstorage:controller, refinedstorage:crafting_grid, refinedstorage:disk_drive, refinedstorage:disk_interface, simulated:analog_transmission, simulated:black_portable_engine, simulated:directional_gearshift, simulated:iron_handle, simulated:linked_typewriter, simulated:physics_assembler, tfmg:heavy_casing_encased_shaft, torchmaster:megatorch, visualworkbench:minecraft/crafting_table
