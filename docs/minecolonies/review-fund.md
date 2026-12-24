# Review "fund" (src/h_fund.py): builder residence residencealt lumberjack miner townhall cook tavern hospital

State: DONE (all levels looked at, fixes built and checked). Never run in the game.

| building, levels | wrong | fix |
|---|---|---|
| tavern 3 | chairs at local (13,1,17) and (13,1,19) faced the west wall, not the table (13,1,18) between them | backs north / south |
| tavern 2 | 15 visitor seats, official count 16 | one bar stool at (6,1,12), level 2 only (level 3 has 19) |
| tavern 1, 3 | dark paving at the door (L1) and behind the hall (L3) | door lamp posts from level 1; post at (13,22) on L3 |
| miner 1 | no rack (official 1) | the rack of level 2 (east wall, z5-6) now starts at level 1, same spot |
| miner 1-5 | dark paving in yard, spoil heap, road corner | posts (14,22),(2,22) from L1, (12,10), (10,1) from L4 |
| lumberjack 1-5 | nursery pitch dark | lamp post (6,19) |
| builder 1-5 | dark yard | lamp post (15,9); L5 also (12,22) by the practice wall |
| townhall 3 | dark by the memorial bench and car park | low lantern posts (1,5) and (29,5) (levels 3-5) |
| hospital 4, 5 | ambulance bay east edge dark | lamp post (23,7) |

Nothing to fix: residence, residencealt, cook.

Left as is: hospital 5 helipad overwrites four of the ward's roof glowstones (ward still lit, only dimmer);
residence 5 has no rain barrel outside (the outside stair takes its place).

For the lead: scripts/minecolonies/facts.py residencealt prints hut block `blockhutresidencealt`, which is not in
data/mod_states.json. The pack uses `blockhutcitizen` there (file residencealt<N>), which looks right.
