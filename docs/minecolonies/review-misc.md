# Review: misc (src/h_misc.py): school, library, university, enchanter, graveyard, mysticalsite, netherworker

Status: done. All levels looked at in the level strips; fixes are in h_misc.py only.

## Fixed
| building | what was wrong | fix |
|---|---|---|
| university5 | back radar dish went through the back wall into the reading room (white concrete at 23..25,1,20; 3 shelves gone) | dish moved one back (z 26), nothing north of z 22 (`minz`) |
| university3-5, enchanter5 | bookshelf in an enclosed corner, no standing room (modwalk) | corner cell left free |
| library4/5 | 56/104 shelves (guide 87/106) | stacks 3 high from level 4, one short stack at 19..20,z7 (now passes) |
| university3-5 | 24/43/46 shelves (guide 31/55/63) | ground stacks 3 high, more stacks upstairs, third shelf at level 5 |
| school3+ | 8 seats at level 3 (guide 9) | one more desk and chair at 12,13 |
| graveyard1-5 | 8..40 graves (guide 9..50) | 10 per row instead of 8 (10..50), same spots on every level |
| school1-4, university1-5, enchanter2/5 | dark paved cells | low lamps and the pack's lamp posts, yard corner lanterns from level 2, lantern on a barrel |

## Left as is
- graveyard3: 30 graves, guide 31. Guide only; one more would break the grid.
- netherworker3-5 "dark paved cells": they are the lowest grass step of the earth bank, same as the ground around it.
- library5 modwalk "2 long falls": open side of the indoor stairs (14..15,z17), the owner's design; the mod avoids long drops.

## Nothing to fix
mysticalsite 1-5, netherworker 1-5.

## Not built (ideas)
- School level 3+: the wall map half covers one east window; map could be one or two columns narrower.
- Banister beside the library stairs.
