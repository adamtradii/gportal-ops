# Run sheet: the finished colony buildings (24 Dec 2026)

One command places 13 finished buildings, founds the colony, brings 14 people, gives them food, medicine, weapons and tools.
From typing it to the line "All 13 buildings stand.": 66 to 98 seconds in the labs. The real server is slower: plan 2 to 3 minutes.
Proven on 24 Dec in the big lab: 364 mods, the finished halls of the hill pack, a player in survival. Table at the end.

## A. What is uploaded (server stopped, after the backup), then ONE start. For Claude.
| What | From `/tmp/claude-0/s/964308353904/scratchpad/final/colony/` | To on the server |
|---|---|---|
| Building style pack: folder with 360 files (340 buildings), 2 MB, version 2, as on main (from commit 44fb5a5) | repository, `pack/us-military-base/dist/US Military Base/` | `blueprints/US Military Base/` or `blueprints/us-military-base/` (pack.json lies directly in it; the folder name does not matter, proven) |
| Data pack, 77 KB | `colony_pack.zip` | `world4/datapacks/colony_pack.zip` |
| Helper script, 21 KB | `colony_base.js` | `kubejs/server_scripts/colony_base.js` |

- The restart is needed for the building style only: it is read once, at the start of the server. Data pack and script can be exchanged later with `/reload` (proven).
- Check in the log after the start: `Registered structure pack: US Military Base`, `Loaded ... KubeJS server scripts ... with 0 errors`, no line `Failed to load function colony:`.
- Check once in `server.properties`: `spawn-npcs=true` and `spawn-animals=true` (both are the default). With false the people vanish.
- No other setting is needed tonight (section E).
- The hill pack comes FIRST (its Done message). My command ALWAYS looks at the building sites itself, three cells in each of 60 chunks, whatever the hill's record says, and once more right before every single house. No house goes into rock, also not after a crash.
- Order: hill Done, `/save-all flush`, then `/colony start`. My command saves once more by itself before the first and after the last house (the same as `/save-all flush`). "Saved the game" is no proof that everything is on the disk: with the saving mods of this pack only a clean stop of the server writes every chunk (measured by the release tester). So the stop, the second backup and the start at the end of the card are a must; my last chat line says so too.
- Harmless lines in the log: `Error loading blueprint: US Military Base:./blueprints/...` (two per building, the game looks once without the file ending).

## B. What you do (you are operator; survival or creative, both work)
1. Join and stay in the overworld. A good place to stand and watch is the iron pad beside the pump (-1180 69 4862): it is on no building site.
2. Type `/colony start`
3. The game stands still for a moment: "Saved the game". Then watch the chat: "Building 1 of 13: base headquarters" up to "Building 13 of 13: crew quarters 3", one every 5 seconds. The game adds lines like "All land within 2 chunks of ... has been claimed": that is your border growing.
4. At the end you see 13 plus signs, "All 13 buildings stand.", "14 people live here now" and "Saved the game", then the reminder: stop the server in the panel, make a backup, start it again.
5. That is all. Nothing to click. If you leave or the server restarts normally in the middle, it goes on by itself when you are back (proven).

All commands of the evening together: airbase about 1 minute, hill about 30 seconds, this one about 2 minutes. Always wait for the Done line of the one before.

## Your first evening
1. After about one minute the seven jobs are taken (healer, cook, engineer, two couriers, two guards) and everybody has a bed. The other seven people are your reserve for later buildings. `/colony report` shows who does what.
2. The couriers carry armour to the guards, the cook brings fuel to his stove, the guards walk through the tunnel and round the base.
3. After about four minutes the engineer lays his first blocks: he makes the guard tower at the main gate one level higher. Go and watch him.
4. In the evening people walk home through the tunnel and sleep. In the morning they start again. If it is night in the game when you begin, they go to bed first.
5. FIRST, open the headquarters: right-click its hut block inside, ground floor (-1184 70 4904). There you see your people, their mood and the border.
6. SECOND, visit the tavern on the first evening: guests arrive. Right-click one; the button "Recruit for ..." shows what he wants for joining you.
7. THIRD, look into the supply depot: put your own things into its shelves, the couriers use them.
8. Food: 2,560 cooked meals lie in the mess hall, enough for a long time. Later put cooked food into the shelves there; other dishes: right-click the hut block (-1230 69 4817), page "Menu".
9. More people: children are born until the 21 beds are full. Faster: `/colony people 18`.
10. Upgrades: these buildings stand at their top level already. A later building: right-click its hut block, "Build Options", "Upgrade". Then type `/colony supply`: whatever your people wait for comes into the depot, the couriers bring it. Use it also when somebody stands around and waits.
11. Attacks are OFF. When you have more guards: `/colony raids on`. None comes before the tenth night of the colony (3 hours and 20 minutes of play). If you want a fight now: `/minecolonies colony raid 1 now`. In the lab two attackers came, the two guards beat them after six minutes, nobody died.
12. Friends cannot build or open chests inside your border ("You do not have permission to do this in this colony!"). When they are online, type `/colony friends`, then they can. Explosions inside the border break no blocks any more, they only hurt.

## C. If something is refused
| You see | What it means | What to do |
|---|---|---|
| "Nothing was built." and "The halls in the hill are not finished yet" | The hill command has not run. | `/function hill:start`, wait for its Done message, then again. |
| "Nothing was built." and "The record says the hill is finished, but it is not there. Send this line to Claude." | The server crashed and lost parts of the hill. No house stands yet, nothing was built into the rock. | Send the line. [Claude: `/function hill:reset`, `/function hill:start`, wait for Done, `/save-all flush`, `/colony start`.] |
| The same line or "The hill is not complete. Send this line to Claude." after "I stopped before the ..." or "Houses stand already, so the hill command cannot repair it." | The server crashed while houses were standing, and parts of the hill are lost. | Send the line. [Claude: the hill pack refuses as soon as houses stand. The way back is the backup: put it back, start, repeat the three commands.] |
| "I cannot look at the building sites yet" | The land is still loading. | Type `/colony start` again after ten seconds. |
| "! a part of it is missing: ..." or "! the colony does not know it: ..." in the list | A crash lost a part of that building, or the colony forgot it. | Send the line. [Claude: people out of the box, then `/function colony:again/NN` with the number of the building from "Building NN of 13". It places that one again over what is there; things in its shelves are lost. NOT run on a server yet.] |
| "Something stands where this building goes: chest at ..." | A chest, machine or vehicle is on the site. Nothing was overwritten. | Move it. The next try comes by itself. |
| "Someone stands where the ... goes" | You or a friend stand on the site. | Step off. |
| "Please come back to the overworld" | You are in another dimension. | Go back, it goes on by itself. |
| "This base was started by another player" | A second operator typed it. | Only the one who began can go on. |
| "It is running already" | You typed it twice. | Nothing. |
| "The game does not accept the ... yet" | Refused three times. | Nothing. It tries again twice at the end. |
| "- missing: ..." in the list | That building is not there. | Click "Try the missing ones again". What stands is skipped. |
| "You cannot place a building outside of your colony!" | Border too small (does not happen with these 13). | Stand next to the site, `/minecolonies colony claim 1 2 true`, then `/colony start`. |
| "The headquarters stands. Now found the colony, in this order" | The helper script did not run. | Section D. The chain waits and goes on by itself. |
| "Unknown or incomplete command" for /colony | You are not operator, or the script is not on the server. | `/function colony:start`; Claude checks the script. |

## D. By hand (only if the script is missing)
1. You need the Build Tool: `/give @s structurize:sceptergold`. Hold it and right-click any block.
2. Top left: "Switch Pack". Find "US Military Base", press "Select". Close the window (red X). Without this step the colony gets a random style.
3. Right-click the hut block of the headquarters at -1184 70 4904 (inside, ground floor). The window "Settlement Covenant" opens.
4. Type a name, press "Sign Covenant and Found Colony". The next building comes by itself.
5. Food: right-click the hut block of the mess hall (-1230 69 4817), page "Menu", tick 5 or more dishes, put that food into the racks. People: `/minecolonies citizens spawnNew 1`, ten times.

## E. Settings: none is needed tonight
| File | Key | Now | Could be | Why | Takes effect |
|---|---|---|---|---|---|
| `config/minecolonies-server.toml` | `[gameplay] workersalwaysworkinrain` | false | true | In rain workers of huts below the top level stop. Ours stand at the top level and go on, so it matters only for later huts. | next start |
| `config/structurize-server.toml` | `[gameplay] maxOperationsPerTick` | 1000 | 50 | The headquarters makes the server stand still once, 2.2 seconds in the lab. With 50 no tick was longer than 0.3 s. Not dangerous either way (the server's own limit is 10 minutes). | next start |
| `config/minecolonies-server.toml` | `[combat] minimumnumberofnightsbetweenraids`, `averagenumberofnightsbetweenraids` | 10, 14 | leave | Raids are switched with `/colony raids on` or `off`, kept in the world, no restart. | |
| `config/minecolonies-server.toml` | `[gameplay] forceloadcolony`, `loadtime` | true, 20 | leave | The base keeps working up to 20 minutes after you left it. | |

## F. Undo
There is no undo command. The backup is the undo. One single building: right-click its hut block, "Build Options", "Deconstruct"; or break the hut block (the walls stay).

## G. What is proven and what is not
| Step | Result | Where |
|---|---|---|
| 1. Paste by command, by a player in survival, all four directions | PASS, every block compared | small lab |
| 2. Founding by script: owner, border, hut registered | PASS | both labs |
| 3. All 13 buildings of the real plan in one go | PASS, 102,439 cells, 0 wrong, nothing outside the 13 lots changed | both labs |
| 4. Border grows far enough without a claim command | PASS, 237 to 249 chunks | both labs |
| 5. Jobs, homes, beds, racks by themselves | PASS, everything filled within 80 s | both labs |
| 6. Menu, meals, medicine, weapons, tools by script | PASS; people eat from day 4, sick people are healed | small lab, 6 game days |
| 7. The engineer raises a building that was pasted | PASS: engineer shop 1 to 2, turned quarters 1 to 2, first blocks at the gate tower after 4 minutes | both labs |
| 8. Server restart: colony stays; restart in the middle of the chain: it goes on by itself | PASS | small lab |
| 9. Refusals: hall not carved, chest, minecart, person, second operator, typed twice, no operator, outside the border, no colony yet | PASS, nothing was changed, clear message | small lab |
| 11. Newest version (15:10 UTC): record of the hill set but halls missing, one single chunk lost under a lot (67 cases) or in a finished house (45 cases), crash in the middle, typed in the Nether, all paths above once more | PASS in my replay: the pack runs in an interpreter on the real blocks of hill runs 5, 7, 8, 9, 10 and of the finished airbase before the hill; the script runs in the game's own script engine with stand-ins | the version before it: release tester's rehearsal 2 |
| 10. Broken or missing scripts next to it | PASS, nothing else stops | small lab |
| Friends: refused inside the border, allowed after `/colony friends`; guests in the tavern on the first evening | PASS | small lab |
| Start at night | PASS: people go to bed first, work starts in the morning | small lab |
| The windows and buttons of section D and "Your first evening" (names read from the mod's English file) | NOT tried by a real client | |
| A raid by command: message, two attackers walk into the crew quarters, the two guards beat them, nobody dies | PASS, one small raid | small lab |
| Looks and sounds in the owner's own game, a big raid | NOT tried | |
| Speed on the real server | NOT measured, assumed slower | |
