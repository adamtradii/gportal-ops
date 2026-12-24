# Review "craft": warehouse, deliveryman, blacksmith, mechanic, smeltery, stonesmeltery, stonemason, crusher, sifter

Branch review/craft, only `pack/us-military-base/src/h_craft.py` changed. Status: DONE (all 45 files reviewed, fixed, checked).

## Fixed
| building | problem | fix |
|---|---|---|
| warehouse 1-5 | no network link bay (owner's plan) | cell = hut block + 2 in x (the way the hut faces), same height, yellow floor there and under the front wall behind it |
| warehouse 4-5 | the doorway covered the bay's wall | doorway no wider than at level 3 (`d0 = max(11, 14-l)`) |
| warehouse 3 | 72 racks (median 79); 2 dark indoor cells | next level's first rack pair added (80 racks); yard lamps light the doorway |
| sifter 1 | 1 rack (median 2) | west wall pair from level 1 (3 racks) |
| sifter 5 | 3 dark cells under the drum | flush glowstone at (14,0,7) |
| crusher 1-5, sifter 5 | conveyor was a ramp: climb it, then fall (15-57 long falls in modwalk) | cobblestone walls (rock on the belt) on the lowest four steps |
| warehouse, mechanic, smeltery, stonesmeltery, stonemason, crusher, sifter, deliveryman 5 | pitch dark paving | `post()` yard lamps (timber at 1-2, deepslate at 3+) |

## Nothing to fix
deliveryman 1-4, blacksmith 1-5.

## Warnings left
- blacksmith 1-5 "outdoor paved dark": it is the turf of the earth mound, not paving.
- warehouse 2: 4 cells on top of the log pile. crusher 2-5: 1-3 cells on top of the back bins.

## Checks (after last rebuild)
check.py 336 files 0 problems; audit 7/7 PASS; modwalk craftsmanship: my families all ok (kitchen3 FAIL is not mine);
validate --only craftsmanship: 0 errors. Never run in the game.
