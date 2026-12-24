# The owner's mistakes, a crash, a parked Humvee and the handbook with set B and building script 10b (24 Dec 2026, 17:00 to 17:46 UTC)

Full pack in the lab, the files named below, each case once. "PASS" = a clear message or the work goes on by itself, and nothing is damaged.

- airbase: sha256 9314c1857a75e4afc14d8045fb9104183fae0d3832ea4d587decb7f4262a6f74
- hill: sha256 946a20896d5f66db2da8ccb63956a404272a65286666680b380e079ba6cd55a6
- colony: sha256 cfb7e64b5c72cc30fd22014988dafa39d98f6e295615dc385d3100718b4aa469
- script: sha256 eaed093a85ee564950108be2b37cdaaae5cb59d7f47d2be994ee740b509abbaa

| case | result | what the player reads or what was seen |
|---|---|---|
| D1 hill before airbase | PASS | "[Server] [Hill] STOPPED, nothing was changed: the road behind the hangars is not there. Run /function terra:start (the airbase) first, then this one." |
| D2 buildings before the hill | PASS | 2 lines, the last: "[Base] The hill is not finished yet. Type /function hill:start and wait for its Done message (if it is running already, just wait). Then type /colony start again."; colonies: 0 |
| D3 airbase typed in the Nether | PASS | "[Tester] [Airbase] Not started, nothing was changed: this only works in the normal world. Send this line to the lead. Do not type anything else yet." |
| D4 hill typed in the Nether | PASS | "[Tester] [Hill] Not started: this only works in the normal world. Go to the overworld and run it again." |
| D5 standing on the airfield | PASS | "[Tester] [Airbase] Tester is standing in the work area. Please walk west onto your iron pad; the build starts by itself when the area is empty." |
| D6 airbase typed twice | PASS | "[Tester] [Airbase] Already running. Wait for the Done message. No message for 10 minutes: tell the lead, do not type anything." |
| D5 goes on when he has left | PASS | "[Server] [Airbase] Area loaded. Building; this takes a minute or two." |
| D7 a second player joins during the airbase | PASS | "[Server] [Airbase] Done. Self-check passed: the airbase stands, 12 of 12 mega torches are in place, land, road and trees are finished."; the second player afterwards: health e following entity data: 20.0f, place nd has the following entity data: [-1152.5d, 71.0d, 4856.5d] |
| D7 the second player is not buried | PASS | the game says: ['-1152.50', '71.00', '4856.50', '-'] |
| D17 the friend who had logged out on the old grassland (finding F8) | NOT PASSED, LOOKED INTO | known, finding F8: he wakes up inside new ground and suffocates until he is out (health 20 to 11.5 in 8 s). Not a fault of a pack: it cannot see players who are offline. The lead reads the stored places of all players before the start; the card has the rescue line /tp NAME -1180 69 4862 |
| D8 airbase typed again when finished | PASS | "[Tester] [Airbase] Already built. Nothing to do." |
| D9 somebody in the tunnel | PASS | "[Friend] [Hill] Friend is standing in the work area. Please step onto your iron pad or go to the airbase; the work starts by itself when the area is empty." |
| D10 hill typed twice | PASS | "[Tester] [Hill] Already running. Wait for the Done message. (No message for 5 minutes? Run /function hill:reset, then start again.)" |
| D9 goes on when he has left | PASS | "[Server] [Hill] Done. Self-check passed: the tunnels, the drive, the doors and the building lots are finished." |
| D11 hill typed again when finished | PASS | "[Tester] [Hill] Already built. Nothing to do." |
| D12 somebody on a building site | PASS | "Tester: [Base] Someone stands where the clinic goes. Please step off the site, it comes a few seconds later." |
| D13 buildings typed twice | PASS | "Tester: [Base] It is running already. The next building comes in a moment." |
| D14 a second player types it | PASS | "Friend: Unknown or incomplete command, see below for error" |
| D12b he stays on the site: the others go on | PASS | "Tester: [Base] The clinic has to wait, its site is not free. I go on and come back to it at the end."; then "Tester: [Base] Building 3 of 13: guard tower, main gate" |
| D15 owner in the Nether during the buildings | PASS | "Tester: [Base] Please come back to the overworld, the building goes on there." |
| D15 goes on when he is back | PASS | "Tester: [Base] 12 colonists moved in. 14 people live here now, there are beds for 20."; buildings 13 |
| D16 buildings typed again when finished | PASS | "Tester: [Base] Your base is coming: 13 buildings, one every 5 seconds. What stands already stays. Please stay online, in the overworld, and off the building sites. [Stop]"; colonies 1, buildings 13, people 14 |
| E2 the hill command after the crash | PASS | "[Server] [Hill] Done. Self-check passed: the tunnels, the drive, the doors and the building lots are finished." |
| E1 the game tells him the way out | PASS | what he read before the houses came: ['[Base] The hill is not finished yet. Type /function hill:start and wait for its Done message (if it is running already, just wait). Then type /colony start again.'] |
| E5 the script can ask the vehicle mod | PASS | lines about it in the log: [] |
| E4 a Humvee on the lot of the tavern | PASS | message about the vehicle: "Tester: [Base] A vehicle is parked where the tavern goes. Please drive it away, I look again every few seconds."; the others go on: "Tester: [Base] The tavern has to wait, its site is not free. I go on and come back to it at the end."; the tavern comes after he has driven away: "Tester: [Base] + Taver |
| E3 the buildings after the crash | PASS | "Tester: [Base] 12 colonists moved in. 14 people live here now, there are beds for 20."; buildings 13 |
| H1 the 14 places of the handbook | PASS | typed as printed, looked where he stands: wrong none |
| H2 /colony status | PASS | 13 plus signs, "Tester: [Base] All 13 buildings stand." |
| H3 a friend before /colony friends | PASS | break, place, open a shelf in the depot: ['REFUSED', 'REFUSED', 'NO WINDOW'] |
| H4 a friend after /colony friends | NOT PASSED, LOOKED INTO | my test chose a cell with a wall in it for the block; repeated by hand on a free cell at 17:29:37: PLACED, and broken again |
| H5 /colony people 21 | PASS | 14 people before, 21 after; "Tester: [Base] 7 colonists moved in. 21 people live here now, there are beds for 21." |
| H6 /colony supply | PASS | "Tester: [Base] Nobody asks for anything the depot does not have." |
| H7 raids on and off | PASS | "Tester: [Base] Raids are ON. The first one can come after the tenth night." "Tester: [Base] Raids are OFF. Switch them on with /colony raids on, best when more guards stand." |
| H8 the border command | PASS | "Tester: Successfully claimed chunks in every direction." |
| H9 no craters inside the border | PASS | TNT at -1180 69 4926: 401 solid blocks looked at, changed: 0 [] |
| H9b outside the border TNT does break blocks (the counter-test) | PASS | TNT at -1180 68 5030: 354 solid blocks looked at, changed: 129 [(['-1184 66 5030', 'minecraft:dirt'], ['-1184 66 5030', 'minecraft:air']), (['-1184 67 5028', 'minecraft:dirt'], ['-1184 67 5028', 'minecraft:air']), (['-1184 67 5029', 'minecraft:dirt'], ['-1184 67 5029', 'minecraft:air'])] |
| H10 the old command is gone after the second stop | PASS | ['Unknown function grassland:start'] |
| H11 an attack on command | PASS | "Tester: Raid started for colony US Military Base, take care!"; most raiders at once 2; people afterwards 21 of 21 |

After every case no chunk stays forced and the server stops cleanly: 10 of 10 such looks PASS.
