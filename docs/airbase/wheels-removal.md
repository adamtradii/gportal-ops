# Removing the 96 floating bore wheels: lab test (2026-12-24 UTC)

## Result
Yes. In a lab copy the two commands below removed exactly the 96 `offroad:borehead_contraption_entity` entities.

```
kill @e[type=offroad:borehead_contraption_entity,x=-1197,y=70,z=4843,dx=2,dy=32,dz=29]
kill @e[type=offroad:borehead_contraption_entity,x=-1161,y=70,z=4843,dx=2,dy=32,dz=29]
```
In game, type each with a leading `/`.

## Console
| check | before | after | 30 s later |
|---|---|---|---|
| all borehead entities | 96 | none | none |
| wall 1 box | 48 | none | none |
| wall 2 box | 48 | none | none |
| item entities in the window | 5 | 5 | 5 |

Replies to the kills: `Killed 48 entities`, `Killed 48 entities`. No ERROR, WARN or exception line from the first kill to the end of the run.

## World comparison (window x -1216..-1137, z 4832..4895, all heights)
World copy fetched 2026-12-23 23:52 Pacific, compared with the saved lab world after a clean stop.
- Blocks: 0 block states changed in 20 chunks.
- Block entities: 717 before, 715 after. The two missing are `create:analog_lever` at -1175 69 4856 and -1176 69 4856. The lab server rejected them
  while loading the chunk ("Invalid block entity"), before any command was sent. The kills did not cause this. Whether the real server shows the same is not checked.
- Entities (region files r.-3.8 and r.-3.9): 96 borehead entities gone, none left. Also gone: 2 glow squid at y -44/-46 (they left glow ink items dated, by item age,
  to before the first kill) and 1 old glow ink item (age 5676 of 6000 ticks). Zombies and bats that are no longer in the window were not removed from the world.
  Glue, contraption diagram and stationary contraption are still there.

## Side effects
- One wall 2 wheel carries 1 stone brick in its barrel. It is deleted with the wheel; nothing is dropped.
- Code reading (javap, Create 6.0.10 and Offroad 1.3.3): killing calls `Entity.kill`, then `Contraption.stop` on removal. That path does not place blocks,
  and the rock cutting wheel actor has no stop action. The lab run is the main proof.

## For the real server
- A selector only finds loaded entities: stand by the factory. Each reply should say 48. If it says fewer, move closer and run it again.
  The lab used `forceload` instead of a player.
- The commands need cheat (operator) rights. Whether Selion has them was not checked.
- Not tested: a player standing nearby; anything that changed after the world copy was made.
