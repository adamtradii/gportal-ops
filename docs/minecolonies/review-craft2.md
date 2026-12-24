# Review "craft2" (h_craft2.py): sawmill fletcher baker kitchen dyer glassblower concretemixer alchemist

Status: done (not tested in game). All changes are in pack/us-military-base/src/h_craft2.py.

## Fixed
| building, level | problem | fix |
|---|---|---|
| kitchen 3 | stacked barrels at (14,1-2,8) made a stair: barrel, barrel, tarp, tank top, 4-block drop (modwalk FAIL) | barrels side by side, one high |
| alchemist 1-4 | 2 to 8 leaves; mistletoe wants 10 (BuildingAlchemist.java:65-71) | grow-house shrub planter two wide from z13 (x8-9), small planter (x2-3, z13) |
| alchemist 1, 3 | racks below official median | one rack at (3,1,11), all levels |
| baker 2, dyer 1, concretemixer 1 | racks below official median | one rack earlier/extra (baker r2, dyer r, concretemixer r), kept on all later levels |
| fletcher 1-3, baker, kitchen, dyer, glassblower, concretemixer, alchemist | pitch dark paving/yard at night | pack lamp posts |

## Nothing wrong
sawmill (all levels).

## Left as is
- sawmill1: 1 dark cell, top of a stump at (12,23).
- kitchen4: 1 dark cell (2,0) at the road edge.
- Racks above the official median elsewhere.

## Not verified
In game: concrete water flow, builder order, alchemist shearing/wart work, worker paths.
