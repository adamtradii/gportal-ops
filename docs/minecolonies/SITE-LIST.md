<!-- made by scripts/minecolonies/manifest.py from the built pack; do not edit by hand -->
# Site list: room and hut position of every building

- **Front = north side of the box** (the road side) before you turn the building. All levels of a building use the same box, so plan each
  plot once. Lots are multiples of 8 so buildings line up; the standard roads are 8 wide.
- **Wide x deep** = blocks west-east x front-back. **High** = blocks above the ground layer at the top level (keep that much air free).
- **Below** = layers under the ground layer. The ground layer itself replaces the top block of the terrain; you walk on top of it.
- **Hut block** = distance from the west edge / from the front edge of the box (0 = the edge row), standing on the ground layer.
- **Path meets the road at** = the cells of the front edge (counted from the west, 0 = first) where the paving of the lot reaches the road.
- The mine tunnels (`miner...`) and the pits (`...quarryshaft1`) are missing here on purpose: the miner and the quarry place them
  themselves. Pits hang below their quarry yard with the same footprint: simple 32 deep, medium 64 deep.

## Farms and animals (`agriculture/`)

| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |
|---|---|---|---|---|---|---|
| composter | 1-5 | 16 x 16 | 9 | 1 | 2, 13 | 1-14 |
| farmer | 1-5 | 16 x 24 | 13 | 1 | 2, 4 | 1-9 |
| florist | 1-5 | 16 x 24 | 10 | 1 | 4, 4 | 2-12 |
| plantation | 1-5 | 24 x 24 | 10 | 1 | 2, 4 | 1-14 |
| beekeeper | 1-5 | 16 x 16 | 10 | 1 | 2, 4 | 1-7 |
| chickenherder | 1-5 | 16 x 24 | 10 | 1 | 2, 4 | 1-7 |
| cowboy | 1-5 | 16 x 24 | 10 | 1 | 2, 4 | 1-10 |
| fisherman | 1-5 | 24 x 24 | 11 | 3 | 3, 4 | 2-9 |
| rabbithutch | 1-5 | 16 x 24 | 10 | 1 | 5, 20 | 1-14 |
| shepherd | 1-5 | 16 x 24 | 10 | 1 | 6, 4 | 5-14 |
| stable | 1-5 | 24 x 24 | 11 | 1 | 2, 5 | 1-22 |
| swineherder | 1-5 | 16 x 24 | 10 | 1 | 5, 8 | 2-13 |
| bamboo | - | 16 x 8 | 16 | 1 | 0, 0 | all along |
| cactus | - | 16 x 8 | 4 | 1 | 0, 0 | all along |
| cocoa | - | 16 x 8 | 6 | 1 | 0, 0 | all along |
| crimson_fungus | - | 16 x 8 | 5 | 1 | 0, 0 | all along |
| glow_berries | - | 16 x 8 | 6 | 1 | 0, 0 | all along |
| kelp | - | 16 x 8 | 4 | 7 | 0, 0 | all along |
| sea_pickles | - | 16 x 8 | 4 | 3 | 0, 0 | all along |
| seagrass | - | 16 x 8 | 4 | 3 | 0, 0 | all along |
| sugar_cane | - | 16 x 8 | 4 | 1 | 0, 0 | all along |
| twisting_vines | - | 16 x 8 | 15 | 1 | 0, 0 | all along |
| vines | - | 16 x 8 | 5 | 1 | 0, 0 | all along |
| warped_fungus | - | 16 x 8 | 5 | 1 | 0, 0 | all along |
| weeping_vines | - | 16 x 8 | 6 | 1 | 0, 0 | all along |

## Workshops and storage (`craftsmanship/`)

| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |
|---|---|---|---|---|---|---|
| fletcher | 1-5 | 16 x 16 | 11 | 1 | 2, 4 | 1-9 |
| sawmill | 1-5 | 16 x 24 | 11 | 1 | 3, 5 | 2-15 |
| alchemist | 1-5 | 16 x 24 | 11 | 1 | 2, 5 | 1-10 |
| baker | 1-5 | 16 x 16 | 12 | 1 | 10, 5 | 1-11 |
| concretemixer | 1-5 | 16 x 24 | 14 | 1 | 2, 5 | 1-15 |
| dyer | 1-5 | 16 x 16 | 11 | 1 | 2, 4 | 1-9 |
| glassblower | 1-5 | 16 x 16 | 11 | 1 | 2, 5 | 1-11 |
| kitchen | 1-5 | 16 x 16 | 11 | 1 | 3, 4 | 2-12 |
| crusher | 1-5 | 16 x 24 | 13 | 1 | 2, 5 | 1-15 |
| sifter | 1-5 | 16 x 16 | 11 | 1 | 2, 4 | 1-15 |
| stonemason | 1-5 | 16 x 24 | 12 | 1 | 2, 4 | 1-15 |
| stonesmeltery | 1-5 | 16 x 24 | 15 | 1 | 3, 5 | 2-12 |
| blacksmith | 1-5 | 16 x 24 | 11 | 1 | 4, 6 | 1-14 |
| mechanic | 1-5 | 24 x 24 | 12 | 1 | 3, 8 | 3-23 |
| smeltery | 1-5 | 16 x 24 | 17 | 1 | 12, 5 | 2-13 |
| deliveryman | 1-5 | 16 x 16 | 11 | 1 | 8, 7 | 2-14 |
| warehouse | 1-5 | 32 x 40 | 17 | 1 | 8, 5 | 2-29 |

## School, library, research (`education/`)

| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |
|---|---|---|---|---|---|---|
| library | 1-5 | 24 x 24 | 13 | 1 | 7, 6 | 10-13 |
| school | 1-5 | 16 x 24 | 16 | 1 | 4, 7 | all along |
| university | 1-5 | 32 x 32 | 25 | 1 | 18, 10 | 14-29 |

## Core buildings (`fundamentals/`)

| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |
|---|---|---|---|---|---|---|
| builder | 1-5 | 16 x 24 | 11 | 1 | 3, 4 | 2-12 |
| cook | 1-5 | 24 x 24 | 11 | 1 | 12, 16 | 2-21 |
| hospital | 1-5 | 24 x 24 | 13 | 1 | 11, 9 | 9-14 |
| lumberjack | 1-5 | 16 x 24 | 11 | 1 | 3, 5 | 2-14 |
| miner | 1-5 | 16 x 24 | 13 | 6 | 2, 4 | all along |
| residence | 1-5 | 16 x 16 | 11 | 1 | 5, 5 | 6-8 |
| residencealt | 1-5 | 16 x 16 | 11 | 1 | 4, 4 | 7-9 |
| tavern | 1-3 | 24 x 24 | 13 | 1 | 3, 6 | 2-21 |
| townhall | 1-5 | 32 x 32 | 33 | 1 | 16, 20 | 14-28 |

## Roads, fences, mine tunnels, quarries (`infrastructure/`)

| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |
|---|---|---|---|---|---|---|
| bridge_pier | - | 8 x 8 | 7 | 4 | 1, 0 | - |
| bridge_span | - | 8 x 16 | 7 | 0 | 1, 0 | - |
| field_large | - | 24 x 24 | 4 | 1 | 11, 0 | - |
| field_small | - | 16 x 16 | 4 | 1 | 6, 3 | all along |
| mediumquarry | 1 | 32 x 40 | 14 | 0 | 2, 6 | all along |
| simplequarry | 1 | 16 x 24 | 8 | 0 | 2, 5 | 3-15 |
| corner | 1-2 | 8 x 8 | 4 | 1 | 0, 0 | all along |
| crosswalk | - | 8 x 8 | 4 | 1 | 0, 0 | all along |
| dead_end | 1-2 | 8 x 8 | 4 | 1 | 0, 0 | all along |
| intersection | 1-2 | 8 x 8 | 4 | 1 | 0, 0 | all along |
| main_corner | - | 11 x 11 | 4 | 1 | 0, 0 | all along |
| main_junction | - | 11 x 8 | 4 | 1 | 0, 7 | all along |
| main_step | - | 11 x 6 | 5 | 1 | 0, 0 | all along |
| main_straight | - | 11 x 12 | 4 | 1 | 0, 0 | all along |
| parking_lot | - | 24 x 16 | 4 | 1 | 0, 15 | all along |
| ramp | - | 8 x 8 | 8 | 1 | 0, 0 | all along |
| straight | 1-2 | 8 x 8 | 4 | 1 | 0, 0 | all along |
| straight_long | 1-2 | 8 x 24 | 5 | 1 | 0, 0 | all along |
| tjunction | 1-2 | 8 x 8 | 4 | 1 | 0, 0 | all along |

## Guards (`military/`)

| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |
|---|---|---|---|---|---|---|
| archery | 1-5 | 24 x 32 | 11 | 1 | 2, 5 | 1-22 |
| barracks | 1-5 | 32 x 32 | 23 | 1 | 11, 14 | 8-23 |
| barrackstower | 1-5 | 8 x 8 | 23 | 1 | 4, 1 | all along |
| combatacademy | 1-5 | 24 x 24 | 10 | 1 | 2, 4 | 1-9 |
| gatehouse | 1-3 | 24 x 16 | 13 | 1 | 2, 5 | 8-15 |
| guardtower | 1-5 | 8 x 8 | 23 | 1 | 5, 2 | all along |

## Enchanter, graveyard, nether (`mystic/`)

| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |
|---|---|---|---|---|---|---|
| enchanter | 1-5 | 16 x 16 | 23 | 1 | 2, 4 | 1-11 |
| graveyard | 1-5 | 24 x 24 | 15 | 1 | 2, 4 | 4-12 |
| mysticalsite | 1-5 | 24 x 24 | 19 | 1 | 11, 9 | 10-13 |
| netherworker | 1-5 | 16 x 16 | 14 | 1 | 4, 4 | 1-14 |

## Decorations (`decorations/`)

| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |
|---|---|---|---|---|---|---|
| control_tower | - | 16 x 16 | 35 | 1 | 1, 0 | 1-14 |
| fuel_depot | - | 24 x 24 | 10 | 1 | 8, 1 | all along |
| hangar | - | 40 x 48 | 17 | 1 | 0, 0 | 0-37 |
| helipad | - | 24 x 24 | 5 | 1 | 0, 0 | all along |
| helipad_large | - | 56 x 32 | 5 | 1 | 0, 0 | all along |
| runway_end | - | 24 x 24 | 5 | 1 | 0, 0 | all along |
| runway_middle | - | 24 x 24 | 5 | 1 | 0, 0 | all along |
| taxiway_corner | - | 16 x 16 | 5 | 1 | 0, 0 | all along |
| taxiway_straight | - | 16 x 16 | 5 | 1 | 0, 0 | all along |
| taxiway_tee | - | 16 x 16 | 5 | 1 | 0, 0 | all along |
| vehicle_garage | - | 24 x 24 | 11 | 1 | 0, 0 | all along |
| windsock | - | 7 x 3 | 8 | 0 | 1, 0 | 1-1 |
| break_area | - | 8 x 8 | 6 | 1 | 0, 7 | all along |
| comms_mast | - | 7 x 7 | 23 | 0 | 0, 0 | all along |
| crate_stack | - | 6 x 5 | 4 | 0 | 0, 4 | all along |
| flagpole | - | 13 x 5 | 15 | 0 | 8, 0 | 8-12 |
| floodlight | - | 3 x 4 | 10 | 0 | 1, 3 | - |
| lamp_post | - | 1 x 2 | 5 | 0 | 0, 1 | all along |
| parade_ground | - | 32 x 24 | 5 | 1 | 1, 0 | all along |
| parked_jeep | - | 5 x 7 | 5 | 0 | 0, 6 | all along |
| parked_truck | - | 5 x 9 | 5 | 0 | 0, 8 | all along |
| radar_station | - | 16 x 16 | 15 | 0 | 5, 1 | all along |
| water_tower | - | 11 x 11 | 16 | 0 | 5, 2 | - |
| ammo_bunker | - | 16 x 16 | 8 | 1 | 9, 1 | 6-8 |
| barriers | - | 8 x 2 | 2 | 0 | 0, 1 | all along |
| sandbag_post | - | 8 x 8 | 5 | 0 | 0, 7 | - |
| vehicle_checkpoint | - | 16 x 8 | 7 | 1 | 15, 1 | all along |
| supplycamp | - | 16 x 16 | 8 | 1 | - | all along |
| supplyship | - | 15 x 32 | 13 | 2 | - | all along |

