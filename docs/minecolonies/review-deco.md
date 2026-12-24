# Review "deco": h_deco.py and h_quarry.py

State: DONE. All pieces looked at in pictures; fixes in src/h_deco.py only (h_quarry.py needed none).
Last results (full build 340 blueprints): check.py 0 problems; audit/all.py all PASS; pit_test both pits walked, 0 dark spots;
validate.py on every deco / road / wall / field piece: 0 errors, 0 warnings.

## Fixed
- New 11-wide main road set in infrastructure/roads: main_straight (11x12, two lamps), main_step (11x6, one block up
  towards the back via a half-slab row), main_corner (11x11), main_junction (11x8, the 8-wide asphalt road runs through).
  No site-plan file was available: tile lengths and the lamps are the reviewer's choice.
- Paving at block light 0 lit: parade_ground, parking_lot, helipad, helipad_large, runway_middle, runway_end,
  taxiway_corner, taxiway_tee, vehicle_garage apron, fuel_depot, flagpole, radar_station gate, vehicle_checkpoint kerb,
  parked_truck, parked_jeep, bridge_pier deck, seagrass and sea_pickles rims.

## Left as is
- The 8-wide tiles (except straight_long), ramp and main_step/corner/junction have no lamps: dark at night like any road.
- Mine tunnel pieces: arms, floor, mainshaft ladder/cobble/sign match the official medievaloak files (same size, anchor
  offset). Their anchor is a plain floor block, not a tag substitution, so they carry no "invisible" tag and a
  non-creative player also sees them in the build tool. Placement is not affected.
- supplycamp 3 corner cells, tank tops, garage/break_area roofs: dark, harmless.
- control_tower ground pad has two notches, lifted as it is from the airbase.

## Not verified
- Nothing was run in the game.

## Tools used (scratchpad only)
Composite pictures of roads, bridge, fence ring and blast wall ring: all join.
