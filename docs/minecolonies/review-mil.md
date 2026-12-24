# Review "mil": guardtower, barrackstower, barracks, gatehouse, archery, combatacademy (src/h_mil.py)

Status: done (script checks only, nothing tried in the game).

## Fixed
| Building, levels | Wrong | Fix |
|---|---|---|
| gatehouse 2-3 | 2 `gate` tags, official count is 3 (validate.py warning; visitor spawn / teleport spot) | third tag at (11,0,2), roadway |
| barracks 1-5 | yard pitch dark, 62-96 cells at block light 0 | five more lamp posts: (6,9) (6,22) (25,12) (25,23) (17,24) |
| combatacademy 1-5 | training yard pitch dark, 5-172 cells | lanterns on the yard fence posts, all levels |
| archery 1-5 | range and bank dark, 2-56 cells | lanterns on range fence posts and bank ends; the two lamp posts from level 1 |
| barrackstower 3 | 3 dark cells on the south-east parapet | lantern on that corner |

## Left as it is
- barracks1, 5 dark cells at x 30-31, z 0-6: a locked tower plot, nothing may be placed there (it could not be cleared later).
- archery4, 1 dark cell (20,2,0): far front corner at the lot edge.
- modwalk "possible long falls" (guardtower2, barrackstower2-4, gatehouse1-3, archery4-5): edges of parapets, roof walks, the
  wall stubs and the range tower deck. modwalk does not take those drops and reports no trapped spot; changing the parapets
  would change the look.
- Mirrored barracks: towers one block off (known limit).

## Checked
check.py 28 files 0 problems; audit/all.py all PASS; validate.py 0 errors, 2 warnings (the two above).
All archery stands: clear eye-height ray from every walkable cell beside each `work` tag to every target (own script).
