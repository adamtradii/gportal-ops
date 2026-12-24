# Review "agri" (src/h_agri.py), 2026-12-24
All 12 huts looked at on every level (strip pictures, text plans, pen escape flood-fill, check/audit/modwalk/validate).

## Fixed
| building, level | problem | fix |
|---|---|---|
| plantation 2,4,5 cactus; 2-4 bamboo | fewer tagged plots than the official 4/8/12/16/20 (5 cactus at L5) | cactus rows now 2 apart (z 9,11,13,15), no plot ever moves on upgrade; bamboo hedges 2/4/6/8/10 long |
| plantation 2 | packing shed pitch dark (2 cells) | lantern on a shed barrel (all shed levels) |
| beekeeper 5 | the 2-high crate stack at the back wall led onto the roof, then a long drop (modwalk, 14 falls) | crates moved one block south |
| composter 1-3 | front walk and heaps pitch dark (31/2/2 cells) | lamp posts (15,6),(0,6) from level 1 plus one at (5,1) |
| farmer 1,2 | dark corner beside the silo (15,9) | lamp post there (all levels) |
| fisherman 1-5 | dark pond rim | lanterns on the rim posts from level 1, one new rim post at (23,20) |
| rabbithutch 5 | floodlight mast ran through the roof eave | mast moved to the lot edge x=15, lamps face west |

## Nothing to fix
cowboy, shepherd, swineherder, chickenherder, stable, florist. Pens (cowboy, shepherd, swineherder, chickenherder, rabbit runs,
bee meadow) are closed: an animal flood-fill with 1.25 jump never leaves them. Stable paddock is open on purpose (script docstring).

## Not verified
Nothing was run in the game (mount behaviour in the stable's one-wide gap, cactus pathing in 1-wide lanes).

## Restart
Done. Build: `python src/build.py`, then check.py, audit/all.py, modwalk.py, validate.py.
