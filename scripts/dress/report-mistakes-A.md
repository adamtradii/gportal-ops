# The owner's mistakes and broken-off evenings, Set A (24 Dec 2026)

Full pack in the lab, the files named below, each case once. "PASS" = a clear message or the work goes on by itself, and nothing is damaged.

- airbase: sha256 9314c1857a75e4afc14d8045fb9104183fae0d3832ea4d587decb7f4262a6f74
- hill: sha256 52eac84d58fda9a1bcccbb41babb7bfce6dfcf16466cce8f935d884b9e8e1fd9
- colony: sha256 e3f21309e28440453a8fbf927f992d6286eff6d2c8d0d7dc371fe8e4a2ca1118
- script: sha256 f3ae39b2855f550b444aa8c8c69c3caf691f6d277676c69d2931c974e2e13a59

| case | result | what the player reads or what was seen |
|---|---|---|
| D1 hill before airbase | PASS | "[Server] [Hill] STOPPED, nothing was changed: the road behind the hangars is not there. Run /function terra:start (the airbase) first, then this one." |
| D2 buildings before the hill | PASS | 15 lines, the last: "[Base] The halls in the hill are not finished yet. First type /function hill:start and wait for its Done message, then type /colony start again."; colonies: 0 |
| D3 airbase typed in the Nether | PASS | "[Tester] [Airbase] Not started, nothing was changed: this only works in the normal world. Send this line to the lead. Do not type anything else yet." |
| D4 hill typed in the Nether | PASS | "[Tester] [Hill] Not started: this only works in the normal world. Go to the overworld and run it again." |
| D5 standing on the airfield | PASS | "[Tester] [Airbase] Tester is standing in the work area. Please walk west onto your iron pad; the build starts by itself when the area is empty." |
| D6 airbase typed twice | PASS | "[Tester] [Airbase] Already running. Wait for the Done message. No message for 10 minutes: tell the lead, do not type anything." |
| D5 goes on when he has left | PASS | "[Server] [Airbase] Area loaded. Building; this takes a minute or two." |
| D7 a second player joins during the airbase | PASS | "[Server] [Airbase] Done. Self-check passed: the airbase stands, 12 of 12 mega torches are in place, land, road and trees are finished."; the second player afterwards: health e following entity data: 20.0f, place nd has the following entity data: [-1154.5d, 71.0d, 4858.5d] |
| D7 the second player is not buried | PASS | the game says: ['-1154.50', '71.00', '4858.50', '-'] |
| D17 the friend who had logged out on the old grassland (finding F8) | FAIL | the game says: ['-1161.50', '71.00', '4761.50', 'in_wall']; health and place 8 s after he is back: ('e following entity data: 12.5f', 'er has the following entity data: [-1161.5d, 71.0d, 4761.5d]'), before ('e following entity data: 20.0f', 'er has the following entity data: [-1161.5d, 71.0d, 4761.5d]') |
| D8 airbase typed again when finished | PASS | "[Tester] [Airbase] Already built. Nothing to do." |
| D9 somebody in the tunnel | PASS | "[Friend] [Hill] Friend is standing in the work area. Please step onto your iron pad or go to the airbase; the work starts by itself when the area is empty." |
| D10 hill typed twice | PASS | "[Tester] [Hill] Already running. Wait for the Done message. (No message for 5 minutes? Run /function hill:reset, then start again.)" |
| D9 goes on when he has left | PASS | "[Server] [Hill] Done. Self-check passed: the tunnels, the drive, the doors and the building lots are finished." |
| D11 hill typed again when finished | PASS | "[Tester] [Hill] Already built. Nothing to do." |
| D12 somebody on a building site | PASS | "Tester: [Base] Someone stands where the clinic goes. Please step off the site, it comes a few seconds later." |
| D13 buildings typed twice | PASS | "Tester: [Base] It is running already. The next building comes in a moment." |
| D14 a second player types it | PASS | "Friend: Unknown or incomplete command, see below for error" |
| D15 owner in the Nether during the buildings | PASS | "Tester: [Base] Please come back to the overworld, the building goes on there." |
| D15 goes on when he is back | PASS | "Tester: [Base] 12 colonists moved in. 14 people live here now, there are beds for 20."; buildings 13 |
| D16 buildings typed again when finished | PASS | "Tester: [Base] Your base is coming: 13 buildings, one every 5 seconds. What stands already stays. Please stay online, in the overworld, and off the building sites. [Stop]"; colonies 1, buildings 13, people 14 |
| D airbase, server stopped in the middle | PASS | ended 15 s after "[Airbase] Area loaded"; after the restart it finished by itself: "[Server] [Airbase] Done. Self-check passed: the airbase stands, 12 of 12 mega torches are in place, land, road and trees are finished." |
| D hill, server stopped in the middle | PASS | ended 6 s after "[Hill] Area loaded"; after the restart it finished by itself: "[Server] [Hill] Done. Self-check passed: the tunnels, the drive, the doors and the building lots are finished." |
| D buildings, server stopped in the middle | PASS | ended 3 s after "Building 4 of 13"; after the restart it finished by itself: "Tester: [Base] 11 colonists moved in. 14 people live here now, there are beds for 20." |
| D buildings after the interruption | PASS | colonies 1, buildings 13, people 14 |
| E1 airbase after the crash | PASS | "[Server] [Airbase] STOPPED, nothing was changed: an airbase stands here already, but the pack has no record of it. Send this line to the lead. Do not type anything else yet." |
| E2 airbase repaired after the reset | FAIL | "[Server] [Airbase] STOPPED, nothing was changed: an airbase stands here already, but the pack has no record of it. Send this line to the lead. Do not type anything else yet." |
| E1 hill after the crash | PASS | "[Server] [Hill] PROBLEM: the self-check failed (see the lines above). Send these lines to Claude. Do not type anything else yet." |
| E2 hill repaired after the reset | FAIL | "[Server] [Hill] PROBLEM: the self-check failed (see the lines above). Send these lines to Claude. Do not type anything else yet." |
| E3 the buildings after the repair | PASS | "Tester: [Base] 12 colonists moved in. 14 people live here now, there are beds for 19."; buildings 13 |

After every case no chunk stays forced and the server stops cleanly: 14 of 14 such looks PASS.

What the FAIL lines mean:
- D17: finding F8, a real danger for a friend who logged out on the old grassland. The card has two lines against it.
- E2 (airbase, hill): after the crash there was nothing to repair, the land was complete; both packs refuse or stop with a clear line because their records were gone. Damage: one lot sign left in the headquarters (F11). The buildings came all the same (E3).
The finished worlds were checked in full: after all mistakes 27 checks 0 FAIL, after the three stops 27 checks 0 FAIL, after the crash 27 checks 1 FAIL (that sign).
