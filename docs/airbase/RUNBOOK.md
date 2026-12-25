# Airbase terrain: run book (upload, the one run, proof, undo). CLOSED: done on 24 December 2026

**The airbase stands. Nobody has to do anything from this book any more** (closed on 2026-12-25).

| | |
|---|---|
| the file | `pack/datapacks/airbase_terrain.zip`, 617,727 bytes, sha256 `9314c1857a75e4afc14d8045fb9104183fae0d3832ea4d587decb7f4262a6f74`, "pack 0ab781069b" in its messages; in the repository since commit 831fe59, unchanged |
| the upload | 2026-12-24, 12:06 PM Pacific (20:06 UTC): server stopped at 11:49 AM, new backup finished at 11:58. **Not with "World datapack" as section 3 says, but with "Base kit"** (run 51657554184), in one go with the hill, the colony, the building pack and a script; read back, identical |
| the run | server up at 12:17:28 PM, `/function terra:start` at 12:41:16, `Done. Self-check passed` at 12:42:41: 85 seconds, no STOPPED, no PROBLEM. Saved twice, 12:45:16 and 12:45:29 |
| the proof | a copy of the world of 12:59 PM against the finished rehearsal: 1,701 places different, each one explained (things that the owner had moved, grass that became dirt, amethyst, lava at the edge of the copy) |
| afterwards | clean stop at 1:05 PM, second backup, the old `airport_to_grassland.zip` deleted at 1:13 PM with "World datapack", mode `remove`; server up again at 1:28 PM |
| since then | the zip stays on the server, because the base kit holds it (section 5, step 5 was left out on purpose). `/function terra:start` answers `Already built. Nothing to do.` |

Still of use: 4.4 (everything the pack can say), 4.7 and 6 (undo), 8 (sources), 9 (what the day has answered). The rest is the plan as it was written on the morning of that day; where the day went another way, the text says so.
`scripts/test_runbook.py` goes on comparing this book with the file: its sha256 and every message that it can print.

Every statement has a mark:
- **[V: S..]** verified. The source is in section 8: a past workflow run of this repo, a line of CLAUDE.md, code read
  from the jar of the game or of a mod, a file of a sister branch, a test of this branch, GitHub's documentation.
- **[LAB 3]**, **[LAB 5]**: lab cycles with two older builds. **[LAB 7]** to **[LAB 10]**: the final cycles, with the file
  that went up. The lab is a copy of the world, in most cycles with no player online: times and lag differ from the real server.
- **[REAL]** read in the real server's own log or settings on 24 December.
- **[NOT VERIFIED]** nobody had checked it before the run. Section 9 says what the day has answered.

**This repository is public: any signed-in GitHub account can read its job logs, step summaries and artifacts
[V: S14].** The server log holds the network address of everybody who joins, `server.properties` holds the RCON password.
So: the log only through "Server log (safe read)", the settings only through "Server settings (safe read)", and never a
password in a workflow input.

Times are Pacific. The server log is in Pacific time too **[V: S2]**.

---------------------------------------------------------------------------------------------------------------------

## 1. Card for the owner

*(Closed: nothing of this is to be done now. It is the card of the plan; on the day the owner got the steps one at a time,
together with those of the hill and the colony.)*

The lead sends these steps one at a time. Nothing here starts before the lead says so.

**Rules, until the lead says "finished"**
- Do not build, park or leave animals on the airfield, or between the airfield and your iron pad.
- Never type `/function grassland:start` again. That is the old command. It flattens the field.
- If the game shows a line with STOPPED or PROBLEM: do not do what the line says. Send the line to the lead.
- If the server stops or restarts by itself: do not press Start. Tell the lead.
- If anything looks wrong: do nothing, tell the lead. The way back is the newest backup.

**The run.** Plan about one hour. Do not begin between 1:30 and 4:30 o'clock, AM or PM: the server may restart at 4:00.

1. The lead sends you a picture of the result, made on a copy of your world. Answer "OK" if that is what you want.
2. Open the server in the G-Portal panel. Is a restart planned there? Tell the lead the times.
3. Look who is in the game. Everybody else leaves, and nobody joins until the lead says "finished".
4. Stop the server in the panel.
5. Make a NEW backup in the panel. Wait until the panel shows it as finished.
6. Tell the lead "backup done". Do not start the server yet.
7. Wait for the lead's "uploaded". Then start the server and wait until you can join (about 3 minutes last time).
8. Join. Go to your iron pad, beside the pumpjack: x -1180, y 69, z 4862. It must be the normal world, not the Nether
   and not the End. Do not type a command yet.
9. Wait for the lead's "pack is loaded".
10. Type this once:

    ```
    /function terra:start
    ```
11. Stay on the pad. Do not type it a second time, also not when the game freezes or throws you out.
    If you are thrown out, join again after a minute.
12. Wait for the line `[Airbase] Done. Self-check passed`. In the test it came after about a minute. On your server it
    can take several minutes. If it is not there after 10 minutes, tell the lead which line came last. Do nothing else.
13. Type `/save-all flush` and wait for `Saved the game`. Wait 10 seconds. Type it once more.
    If the game answers `Unknown or incomplete command`, stop the server in the panel instead.
14. Tell the lead "done and saved". Stop the server when the lead asks, and start it again when the lead says so.

**The floating wheels by hand: only if the lead sends you this part**
- W1. This changes the world, so a finished backup comes first. Is your newest backup from today? If not: stop the
  server, make a backup, wait until the panel shows it as finished, start the server.
- W2. In the normal world, stand next to the two walls of floating wheels. Type these two lines, one after the other:

  ```
  /kill @e[type=offroad:borehead_contraption_entity,x=-1197,y=70,z=4843,dx=2,dy=32,dz=29]
  /kill @e[type=offroad:borehead_contraption_entity,x=-1161,y=70,z=4843,dx=2,dy=32,dz=29]
  ```
- W3. Each line should answer `Killed 48 entities`. Is the number smaller? Walk closer and type that line again: all
  answers for one line together must add up to 48. `No entity was found` means that nothing is left near you: look
  whether that wall of wheels is gone. Tell the lead all answers.

Basis of the card: the 4:00 restart **[V: S8d for the old server, NOT VERIFIED for this one]**; "one hour" is an estimate
**[NOT VERIFIED]**; steps 2, 4 and 5 **[NOT VERIFIED: nobody here has seen the panel]**; "3 minutes" **[V: S2]**; the place
**[LAB 3, LAB 5]**, see 4.3; "about a minute" **[LAB 3: 29 seconds, LAB 5: 73 seconds]**; step 13
**[V: S3e, S17]**; the wheel lines **[LAB 3, V: S5]**, on the real server never run **[NOT VERIFIED]**.

---------------------------------------------------------------------------------------------------------------------

## 2. Lead: before the run

Everything here only reads the server. The one exception is `max-tick-time` in 2.3, and that needs the owner's OK.

### 2.1 Get the tools onto main
- Merge `feat/airbase-ops` into `main`, then dispatch every workflow with ref `main`. A workflow can only be dispatched
  when its file is on the default branch **[V: S14]**.
- One run at a time. Every workflow that has the FTP secrets shares the concurrency group `tfg-update`, except the two
  that only read logs, "Fetch server logs" and "Server log (safe read)" **[V: S9, test_workflows.py]**. GitHub keeps one
  waiting run per group, and a newer one cancels it **[V: S14]**. So wait until a run has finished before the next one.
- Never use "Re-run jobs" for a run that changes the server: it is refused **[V: S9]**. Start a new run.

| workflow | what it is for here |
|---|---|
| [World datapack](https://github.com/adamtradii/gportal-ops/actions/workflows/grassland-datapack.yml) | check, upload, remove (2.2, 3, 5) |
| [Server settings (safe read)](https://github.com/adamtradii/gportal-ops/actions/workflows/server-settings.yml) | fourteen keys of `server.properties` (2.3, 4.2) |
| [Server log (safe read)](https://github.com/adamtradii/gportal-ops/actions/workflows/server-log.yml) | the lines that matter, addresses hidden (4.2, 4.6, 5) |
| [Server file toolbox](https://github.com/adamtradii/gportal-ops/actions/workflows/server-file.yml) | read `config/torchmaster.toml` (2.4); set `max-tick-time` (2.3) |
| [Copy world regions](https://github.com/adamtradii/gportal-ops/actions/workflows/world-region-copy.yml) | the area as files, and a listing of `world4` (2.6, 2.10, 5) |
| [Fetch server logs](https://github.com/adamtradii/gportal-ops/actions/workflows/fetch-logs.yml) | only for the newest crash report, addresses hidden (4.6) |
| [Base kit](https://github.com/adamtradii/gportal-ops/actions/workflows/base-kit.yml) | not part of this run: everything for the base itself in one upload, docs/airbase/BASE-KIT.md |

### 2.2 What is in world4/datapacks: "World datapack", mode = check
All other inputs stay as they are. It sends only `cd`, `get` and `ls` **[V: S9]**. It is also the first contact of the new
code with the real server; the upload uses the same reading steps. A good run is green, is titled
`Check of world4/datapacks` and prints one line per known zip (the sha256 is printed in full, shortened here):
```
airbase_terrain.zip: not on the server
airport_to_grassland.zip: on the server, 21325 bytes, sha256 870dfa3c...490a51, the same file as in this repo
natural_terrain.zip: not on the server
the world the game loads (server.properties): level-name: world4
```
and then any other entry of the folder with its size, or `nothing else is in the folder`.
- `level-name` must be `world4`. With any other value the check ends red and an upload is refused: the game would never
  load a zip in `world4/datapacks` **[V: S9]**.
- `airport_to_grassland.zip` is expected with exactly these numbers: run S1 uploaded this file and read it back
  **[V: S1]**, and the file in the repo has not changed since **[V: S10]**.
- `natural_terrain.zip` is expected to be absent **[NOT VERIFIED: nobody has listed the folder since S1]**. If it IS
  there: it defines `terra:start` like the airbase pack **[V: S10]**, and the upload refuses until it is gone (3.3).
- "Not on the server" is said only when the server answers `550 path does not exists` for exactly that path and the
  folder itself could be opened in the same run **[V: S4, S9]**. `could not be read (...): unknown` is anything else, for
  example a network error: run the check again.

### 2.3 Settings: "Server settings (safe read)", `keys` empty
It prints fourteen keys and nothing else of that file; the copy is deleted **[V: S9]**.

| key | what to compare it with |
|---|---|
| `max-tick-time` | The go / no-go of this run, see below. Game default 60000 **[V: S3f]**. |
| `function-permission-level` | Must be 2 or more. Game default 2, lab 2 **[V: S3f, S11]**. The game parses every function with this level when it loads the pack; a command that needs more makes that function fail to load **[V: S3e]**. While running, a function has AT LEAST level 2: a typed one keeps the player's own higher level, the scheduled steps have level 2 **[V: S3m]**. |
| `op-permission-level` | Game default 4 **[V: S3f]**. `/kill` and `/function` need 2, `/save-all flush` needs 4 **[V: S3e]**. The owner ran `/function` on Dec 23 **[V: S2]**, so they have at least 2; whether they have 4 is **[NOT VERIFIED]**. |
| `level-name` | Must be `world4` **[V: S4]**. |
| `view-distance`, `simulation-distance`, `sync-chunk-writes` | Lab: 5, 5, false **[V: S11]**. Game defaults 10, 10, true **[V: S3f]**. What a difference does to the run time is **[NOT VERIFIED]**. |
| `spawn-npcs`, `spawn-animals` | Both must be `true` (the default): with `spawn-npcs=false` the colonists would be removed. |
| `enable-command-block`, `spawn-protection`, `difficulty`, `max-world-size`, `spawn-monsters` | For the record. Defaults false, 16, easy, 29999984 **[V: S3f]**. |

`<key>: not set` means that the game uses its default **[V: S3f]**.

**The watchdog (`max-tick-time`).** Above 0 it stops the whole server in the middle of the edit when the server is more
than `max-tick-time` ms BEHIND ITS SCHEDULE. It does not measure one tick, although its log line says so **[V: S3g]**. The
schedule moves on by 50 ms a tick, so many slow ticks add up. The backlog is written off only when the log says
`Can't keep up!`, at most once in 300 ticks **[V: S3g]**. With the default of 60000 the server is stopped when 300 ticks in
a row take 250 ms on average.
- What is known: on Dec 23, with the small old pack, the real server was 38,769 ms behind after 300 ticks of 179 ms on
  average, and it was not stopped **[V: S2]**. So its value is above 38,769, or 0 or less. Earlier that evening it was up
  to 22,816 ms behind with no pack at work at all **[V: S2]**.
- **Read on the day: 600000 [REAL]. That is ten minutes, no danger; nothing was changed.**
- The lab cannot answer this. Its largest logged backlog in the run was 2,315 ms **[LAB 3]**, and a cycle with
  `max-tick-time=60000` was not stopped **[LAB 5]**; that says nothing about the speed of the real server.
- **Value 0 or less:** nothing to do. **Value above 0: ask the owner to allow `-1` for the run.** Then:
  1. Server stopped, after the backup (card step 6): "Server file toolbox", action `append`, path `server.properties`,
     content `max-tick-time=-1`. It answers `replaced: max-tick-time -> max-tick-time=-1` (or `appended: ...` when the
     file had no such line) and `saved server.properties; read back: ...` **[V: S9]**.
  2. After the start, before "pack is loaded": the safe settings read must say `max-tick-time: -1`. The game writes the
     file again at every start **[V: S3f]**, so this shows what it loaded. Whether the panel overwrites this key is
     **[NOT VERIFIED]** (it keeps custom keys **[V: S8a]**); this read is the test.
  3. After the run, server stopped: the same with the old value. With -1 a server that really hangs is not stopped by
     itself any more.

### 2.4 Two more read-only looks
- **Mega torches**: "Server file toolbox", action `get`, path `config/torchmaster.toml`. `megaTorchRadius` must be 59 or
  more, else parts of the airbase are not covered. The modpack ships 64 **[V: S16]**; the real
  file says 64 as well **[REAL]**.
- **No older structure file in the world**: the game takes a structure from `<world>/generated/terra/structures/` before
  it looks into the pack **[V: S3l]**. The folder `world4/generated` did not exist on Dec 23, 11:30 PM **[V: S4]**. The
  listing of `world4` in the log of the copy run (2.6, `sable` = true) shows it again.

### 2.5 The floating wheels
- 96 rock-cutting wheels (`offroad:borehead_contraption_entity`) hang in two walls of 48 at the pad and over the new road.
- Build 1cf676a038 stops while they are there, with the STOPPED line of 4.4 **[LAB 3]**. Build 51befea343 removes them
  itself and says `Removed the floating rock-cutting wheels: 48 + 48.` **[LAB 5]**. The final build has no line about
  them: in the newest copy of the real world (24 December, 4:22 AM) they were gone already, so card part W was not sent. A
  wheel in the work area would have stopped the start like anything else that belongs to somebody **[V: S20]**.
- By hand: the two commands of card part W removed exactly these 96 in the lab, answered `Killed 48 entities` twice and
  changed no block **[LAB 3, V: S5]**. `/kill` needs level 2 and only finds loaded entities, so the player stands next to them
  **[V: S3e]**.
- They change the world, so a finished backup comes first (card W1). On the day of the run that is the backup of card
  step 5, when part W is done right after step 8.

### 2.6 Fresh copy of the area for the final lab cycle: "Copy world regions"
- Inputs of the last copy **[V: S4]**: regions `-3.9 -3.8 -2.9 -2.8`, optional `-4.9 -4.8 40002.40002`, entities `true`,
  sable `true`. Both builds work inside x -1200..-929, z 4560..5119 **[V: S13]**, which lies in those four regions.
- The result is an artifact named `regions` that lives one day **[V: S7]** and is public for that day.
- **Best with the server stopped: the stop writes everything [V: S3n].** On a running server the blocks on disk can be
  older than the world: the 5-minute autosave writes no blocks, because the mod smoothchunk cancels that part; it saves
  changed blocks itself, about 5 minutes of game time later **[V: S17]**. How old a copy of a running server really is:
  **[NOT VERIFIED]**.

### 2.7 Final lab cycle on that copy
The suite is `scripts/terrain/airbase_verify.py` on `feat/airbase-verify` (0c7841e). Exit code 0 only means "no check
failed"; checks without an input file are skipped and do not count **[V: S6]**. So give it every file, and accept only a last
line that says `RESULT: PASS` **and** `0 skipped`:
```
python3 scripts/terrain/airbase_verify.py --before <copy>/region --before-entities <copy>/entities --after <world> \
  --plan plan2.npz --pack airbase_terrain.zip --placement placement.json --routes routes.json --route-option combined \
  --original military_airbase.nbt --protected protected.json --tunnels tunnels.json --out <dir>
```
| file | where it is |
|---|---|
| `airbase_terrain.zip`, `plan2.npz`, `placement.json`, `routes.json` | the snapshot folder of the final lab cycle, all four from the same one |
| `military_airbase.nbt` | the owner's schematic ("Copy world regions" with `schematics` = true); sha256 begins ccf247c8 |
| `protected.json` | branch `feat/site-audit`, docs/airbase |
| `tunnels.json` | branch `feat/tunnel-map`, docs/airbase |

**The values of the lab.** The last column is the file that went up: cycles 7 to 10 on the copy of 24 December, 4:22 AM, and
the real run where it says so **[V: S20]**.

| value | cycle 3 | cycle 5 | final cycle |
|---|---|---|---|
| build | 1cf676a038 | 51befea343 | 0ab781069b |
| sha256 of the zip | 3bc5be2c312d78e6748531f91f05c36bc8e3eab20af31708626b3ab251bbd01a | 67a31e98efc7fa7b732b84af03dc767cbfb24427193b5e6a474552ad9e20de77 | 9314c1857a75e4afc14d8045fb9104183fae0d3832ea4d587decb7f4262a6f74 |
| suite | 35 pass, 1 FAIL (E2: beef and leather of one cow), 0 skipped | 31 pass, 5 FAIL, 0 skipped (P2 P4 P5: one solar generator of the owner had switched off; P7: one cobblestone in a cave far outside, x -887, y -51; E2: one porkchop) | 36 of 36 PASS (cycle 10) |
| command to Done | 29 s (area loaded after 11 s) | 73 s in two pieces (57 s, a server stop on purpose, 16 s) | 71 s (area loaded after 14 s); the real run: 85 s (14 s) |
| longest single tick | 1,494 ms | not measured while building | 1.26 s, when the airbase is placed; all others up to 0.50 s. The real run: not measured |
| largest logged backlog | 2,315 ms | none in the building pieces; 4,865 ms six seconds after a server start | none, no `Can't keep up!`. The real run: not written down |
| `max-tick-time` in the lab | -1 | 60000, not stopped | 60000, not stopped; the real server has 600000 |
| chunks still forced afterwards | none | none of the pack's | none |
| second `/function terra:start` | `Already built. Nothing to do.` | the same | the same |
| server stopped in the middle (clean), then started | not tried | tried twice, goes on by itself; the time it was left alone it finished with the Done line | goes on by itself and finishes (cycle 7, and again in a dress rehearsal) |
| server killed in the middle, then started | not tried | not tried | not killed, but the result staged (cycle 9): all blocks of the copy put back, the records kept. The pack noticed it, laid the land again and finished; 844 of 20.7 million places differ from the plan, 843 of them under water |

Both points that were open here are answered by the last column.

### 2.8 The picture for the owner
`python3 scripts/terrain/render_result.py --before <copy> --after <world> --out <dir>` on branch `feat/airbase-pictures`
**[V: S12, exists; not run here]**.

### 2.9 Commit the proven zip
- Done: commit 831fe59. `scripts/test_runbook.py` fails when the sha256 of the committed zip or a message of the pack is
  missing here.
- Check it without the server: `MODE=upload ZIP=airbase_terrain.zip CONFIRM=STOPPED EXPECTED_SHA256=<sha of 2.7> python3 scripts/datapack_guard.py`.
  It must end with `inputs OK`. It refuses a zip that is damaged, has no `pack.mcmeta` at its top, lacks
  `data/terra/function/start.mcfunction`, has another sha256, or holds anything that could act by itself (load and tick
  tags, overlays, advancements and every other kind of file than functions, structures and tags) **[V: S9]**.
- Take `expected_sha256` from the lab record, not from the output of this command. Otherwise the check proves nothing.

### 2.10 The day of the run
1. **Time.** No command within 90 minutes before 4 AM or 4 PM **[V: S8d, the rule of the old server]**, nor before a
   restart the owner finds in the panel. If it can be avoided, not across midnight: the log starts a new file then
   **[V: S18]**.
2. **Only the owner is online.** The world spawn (-1159 68 4861) lies inside the work area **[V: S4]**. Nobody may join
   for the first time, die or respawn during the run.
3. **After "backup done", server still stopped: copy the regions again** (inputs of 2.6) and compare with the copy the
   final lab cycle ran on (branch `feat/site-audit`, b962468):
   ```
   python3 scripts/terrain/site_audit.py --old <lab copy>/region --new <new copy>/region --entities <new copy>/entities \
     --sable <new copy>/sable --mask plan2.npz --out <dir>
   ```
   In its `report.md`, section A must show nothing dug, built or removed near the mask, and section B "Possibly the
   owner's" must be `(none)`. It compares block names only **[V: S19]**. Anything else: no upload; back to the lab with the
   new copy.
4. **This copy is the "before" of section 5.** Keep it with the zip and the files of 2.7 in a place that lasts; the
   artifact is gone after a day.
5. `max-tick-time`, if the owner allowed it (2.3, step 1). Then the upload (section 3).

How the panel's backup buttons are called, whether a backup of a running server is complete and how a restore behaves is
**[NOT VERIFIED]**. Hence "stop first, then backup". The upload cannot see whether the server is stopped: the typed word
`STOPPED` is the only check **[V: S7]**.

---------------------------------------------------------------------------------------------------------------------

## 3. Lead: the upload

*(On the day "Base kit" did it instead, `docs/airbase/BASE-KIT.md`. Of this section only mode `remove` was used, for the old zip.)*

### 3.1 Inputs of "World datapack"
| input | value |
|---|---|
| mode | `upload` |
| zip | `airbase_terrain.zip` |
| expected_sha256 | the sha256 of the final cycle (2.7) |
| also_remove | `airport_to_grassland.zip` |
| confirm | `STOPPED` |

### 3.2 What it does, in this order **[V: S9, test_datapack_ftp.py]**
1. Checks the inputs and the repo file. A refused request never reaches the server.
2. Reads the folder: each of the three known zips, with size and sha256. A network error stops the run with nothing changed.
3. Refuses if `level-name` is not `world4`, or if another known pack that would stay defines the same function names.
4. Writes one line into the summary: "Writing to the server has started. ... If NO result follows ...".
5. `rm -f` of the exact name, plain `put`, reads the file back and compares it byte by byte. Up to 3 tries.
6. Only then deletes the old zip, and proves it: the server must answer "does not exist" to a `get` of that name.
7. Reads the folder again and writes the result.

It creates no folder, never uses `put -c` and never deletes anything but those exact zip names **[V: S9]**, as CLAUDE.md
asks **[V: S8b]**. When the FTP server stops answering, it gives up by itself after about 25 minutes and says what it
knows; the job limit is 40 minutes **[V: S7, S9]**. How long a normal run takes is **[NOT VERIFIED]**; the old upload job
took 14 seconds **[V: S1]**.

### 3.3 Results
| the run says | meaning | next |
|---|---|---|
| `Upload done and verified` (green) | New zip on the server, identical to the repo file. Old zip gone. | Section 4. |
| `REFUSED: ...` (red, first step) | An input was wrong. Nothing on the server was touched. | Start a new run with the right input. |
| `Upload refused, nothing was changed` | Another pack on the server defines the same functions, or the game loads another world than `world4`, or `server.properties` could not be read. The summary says which. | Same functions: mode=remove for that zip, then the upload again. Not read: a new run. Other world: stop and find out why. |
| `Upload stopped, nothing was changed` | A zip in the folder could not be read (network). | A new run. |
| `Stopped, nothing was changed` | The folder `world4/datapacks` does not exist or could not be opened, or the FTP server was so slow that the time was used up before anything was written. | Read the error line. A missing folder means that the world is not `world4` any more: stop and find out why. Slow: a new run later. |
| `Upload FAILED` | No try could be read back identical. The name is back as it was before the run, or the summary says that it is not; the old zip was not touched. | Follow the last lines of the summary: a new run, or mode=check first. |
| `Upload done, but one step FAILED` | The new zip is up, the old one could not be deleted or proven gone. | The owner does not start the server. mode=check, then mode=remove for the old zip. |
| **no result heading at all** (cancelled, timed out) | Nobody knows what the folder holds. | The owner does NOT start the server. mode=check. |
| `Removed <zip>`, `Nothing to remove` (green) | The zip is gone; or it was not there. | - |
| `Remove stopped, nothing was changed`, `Remove FAILED` | Not read; or the delete is not confirmed. | A new run; or mode=check first. |
| `Check of world4/datapacks` | Only looked. Red when something could not be read or the world is not `world4`. | 2.2. |

Deleting works in this folder: on 24 December at 1:13 PM mode `remove` took `airport_to_grassland.zip` away at the first try,
and the server answered that it does not exist **[REAL]**. Before that nobody had tried it.

Option, not needed: run mode=remove for `airport_to_grassland.zip` first, in the same stop window. Then the one untried
step comes before the upload, and the upload runs with also_remove `none`.

---------------------------------------------------------------------------------------------------------------------

## 4. The run

### 4.1 How the new zip becomes active
By the next server start, without a command: the game enables every pack it finds in `<world>/datapacks` that
`level.dat` does not list as switched off, and logs `Found new data pack file/<zip>, loading it automatically`
**[V: S3a to S3d]**. The same route worked on Dec 23 for the old pack **[V: S1, S2]**. A pack does nothing until its
command is typed (2.9). `/reload` is not used: nobody has tried it on this server **[NOT VERIFIED]**.

### 4.2 After the start: is the pack loaded?
Run "Server log (safe read)" (leave `log` at `latest.log`) after the owner can join. On Dec 23 the `Found new` line came
88 seconds after the first line of the log and `Done (` after 175 seconds **[V: S2]**: earlier they are simply not there yet.
1. The first printed line gives the span of the log. It must begin with today's start: `it begins with a server start`.
2. Must be there: `Found new data pack file/airbase_terrain.zip, loading it automatically`, and later `Done (`.
   The first line comes only at the FIRST start with a new zip name **[V: S3a]**. After a second start it is missing
   although the pack is on; then the owner types `/datapack list enabled`, and the answer must hold
   `[file/airbase_terrain.zip (world)]`.
3. Must NOT be there:
   - `Failed to load function` (the game leaves that function out **[V: S3e]**);
   - `Couldn't load tag`, `Couldn't read tag list` or `Not all defined tags` with a name that begins with `terra:`. Then
     the pack's block lists are missing, and its commands change nothing without saying so **[V: S3k, S16]**;
   - `Failed to load datapacks` (the server does not start at all **[V: S3b]**).

   If one of them is there: nothing has run yet, the world is unchanged. Stop the server, mode=remove for
   `airbase_terrain.zip`, start again, and take it back to the lab.
4. Known and harmless: four times `Couldn't load tag medieval_buildings:has_structure/...` (tower, fort, house_1,
   house_2); `Not all defined tags` with names of other mods; one `Missing data pack file/airport_to_grassland.zip`, the
   deleted old pack **[V: S2, LAB 3, LAB 5]**.
5. If `max-tick-time` was changed: read the settings again (2.3, step 2).
6. Only then tell the owner "pack is loaded".

### 4.3 Where the owner stands
- On the iron pad beside the pumpjack: x -1180, y 69, z 4862. No command of the two builds touches x -1169 or anything
  west of it **[V: S13]**, and in the lab no cell of the pad (x -1196..-1169, z 4843..4874) changed **[LAB 3, LAB 5]**. At
  z 4858 stands the machine itself; z 4862 is free floor **[V: S4, the copy of Dec 23]**.
- In the normal world. Older builds load the area in the world the command is typed in, while the later steps always run
  in the normal world **[V: S3j]**. The final build refuses in the Nether and the End and says so **[LAB 7]**.
- The final build asks a player who stands in the work area (x -1162 and further east, and the road strip x -1168..-1163,
  z 4850..4860) to walk to the pad, asks again every 30 seconds and waits 2 minutes. Tried with a player of the lab: the
  build began by itself one second after they stood on the pad. Somebody who walks in while it is built is named at once and
  gets protection; health stayed 20 of 20 **[LAB 7]**.

### 4.4 The command and everything the pack can say
- `/function terra:start` needs level 2 **[V: S3e]**. First answer: `Running function terra:start` **[V: S3e]**.
  `Unknown function terra:start`: the pack is not loaded, nothing happened, back to 4.2.
  `Unknown function grassland:start`: the old command; the old pack is gone, nothing happened.
- The commands inside a function print nothing themselves **[V: S3e]**. The player only sees the pack's own lines. They are also in
  the server log, as `[Not Secure] [<sender>] [Airbase] ...` **[LAB 3]**; the sender is `Server`, or the player who typed the
  command, or the animal the line is about. Only the green `[Airbase] Done.` at the very end is not logged **[V: S3e]**.
- On Dec 23, with the small old pack, the owner was thrown out 39 seconds after the command and was back 9 seconds later
  **[V: S2]**. On the day of the run the log shows no disconnect between the command and Done **[REAL]**.

A good run, in this order (the final build; without `[Airbase]`; the times are those of the real run **[REAL]**):

| line | after |
|---|---|
| `Started (pack 0ab781069b). Loading the area; this takes about half a minute. Stay on your iron pad until the Done message.` | 0 s |
| `Area loaded. Building; this takes a minute or two.` | 14 s |
| `The land is finished. Placing the airbase.` | 68 s |
| `The airbase is placed. Planting trees and grass.` | 71 s |
| `Done. Self-check passed: the airbase stands, 12 of 12 mega torches are in place, land, road and trees are finished.` | 85 s |
| `Now type /save-all flush and wait for "Saved the game". Wait 10 seconds, then type it once more.` | 85 s |

Every other line. Each `STOPPED`, `PROBLEM` and `Not started` ends with `Send this line to the lead. Do not type anything else yet.` or, after a list, with
`Send these lines to the lead. Do not type anything else yet.`; that end is left out in the table. After each of them a second `/function terra:start` really runs again: only a Done makes it answer `Already built`. The lead decides, after reading the log.

| line | seen in | next |
|---|---|---|
| `Already built. Nothing to do.` | LAB 10 | What it answers today. No harm. |
| `Already running. Wait for the Done message. No message for 10 minutes: tell the lead, do not type anything.` | read from the pack | Typed twice during the run. No harm. Wait. |
| `Area loaded. Everything is built already; checking the airbase and the mega torches.` | LAB 10 | A start after a reset: it does not lay the land twice. Done after 31 s. |
| `Not started, nothing was changed: this only works in the normal world.` | LAB 7 | To the pad, then again on the lead's word. |
| `<name> is standing in the work area. Please walk west onto your iron pad; the build starts by itself when the area is empty.` | LAB 7 | They walk to the pad. It goes on by itself. |
| `<name> is in the work area while it is being built. Walk west onto your iron pad now.` | LAB 7 | They walk to the pad. The build goes on meanwhile. |
| `In the work area: <name> at <x> <y> <z>` (one line each) or `In the work area or right beside it: an assembled vehicle (Humvee, aircraft). Its middle is at x -1174 or further east.`, then `STOPPED, nothing was changed: the animals, people, vehicles or placed things listed above are in the work area.` | LAB 7 | Nothing changed. Take them out, then again on the lead's word. Wild animals do not count. |
| `STOPPED, nothing was changed: somebody stood in the work area for 2 minutes.` | read from the pack | Nothing changed. To the pad, then again on the lead's word. |
| `STOPPED, nothing was changed: the area did not finish loading after 3 minutes.` | staged | Nothing changed. Read the log first. |
| `STOPPED, nothing was changed: the pack did not load completely, or the ground is not the expected slab.` | staged | Nothing changed. As in 4.2, step 3. |
| `STOPPED, nothing was changed: the check for assembled vehicles did not run.` or `STOPPED before the next step: the check of the work area did not say yes.` | staged | A question to the game got no answer. Read the log. |
| `STOPPED, nothing was changed: an airbase stands here already, but the pack has no record of it.` | staged | The record is lost, the airbase is not. Nothing to do; never start again after a reset without the lead. |
| `PROBLEM: this world's record says that the airbase is finished, but it is not there.` | staged | Blocks and record do not fit together, as after a restore of only a part of the world: section 6. |
| `The game refused to place the airbase (its area is probably not fully loaded yet). Trying again every 2 seconds, at most 15 times.` | staged | Wait. |
| `PROBLEM: the game refused to place the airbase 15 times. The land is finished, the airbase is missing.` | staged | Half finished: 4.6, step 7. |
| `Something stands in the place of the airbase: between x <x> and <x>, z <z> and <z>` (one line each), then `STOPPED: the land is finished, the airbase is NOT placed, because its place is not empty (see above).` | LAB 7, a chest | The thing is not touched. Take it away, start again on the lead's word: it goes on. |
| `STOPPED: the land is finished, the airbase is NOT placed, because the look at its place did not run.` | staged | Read the log, then start again on the lead's word. |
| `PROBLEM: part of the area is no longer loaded; the build stopped halfway.` | staged | Half finished: 4.6, step 7. |
| `step <name> did not finish` (one line each), then `PROBLEM: the land is not complete (steps above). The airbase was NOT placed.` | staged | Half finished: 4.6, step 7. |
| `check failed: <what> at <x> <y> <z>` (one line each), then `PROBLEM: the self-check failed (see the lines above).` | staged | Finished, but something is missing: 4.6, step 7. |
| `Reset. /function terra:start checks everything again; finished terrain, trees and grass are not laid twice.` | LAB 10 | Somebody typed `/function terra:reset`. Only on the lead's word. |

"Staged" = made to happen on purpose, on the farm or in a simulator of the commands **[V: S20]**. The older builds of cycles 3 and 5 had other words for the same things; they are in the history of this file.

### 4.5 Save, before anybody copies the world
- After Done: `/save-all flush`, wait for `Saved the game`, wait 10 seconds, once more (card step 13). Every save without
  the word `flush` leaves the blocks out on this server, also the 5-minute autosave, but writes the other data files
  **[V: S17]**. So until this save a crash could leave old blocks with new data. The second one catches chunks that were
  just being unloaded during the first. **Even two are not enough:** in a rehearsal 225 of the 525 chunks held the new land
  only after the clean stop **[V: S20]**. So a stop and a second backup belong to the end of such a day; that is how it was done.
- Each one is in the server log as `Saved the game` **[V: S3e]**: check it with the safe log read.
- Without level 4 the game answers `Unknown or incomplete command, see below for error` **[V: S3e]**. Then the owner stops
  the server in the panel: a clean stop writes everything **[V: S3n]**.
- `level.dat` and `data/` are written a moment later by a separate thread **[V: S17]**. Nobody kills the server in the
  first seconds after the answer.

### 4.6 If the Done line does not come
The owner does nothing. The lead runs "Server log (safe read)" and goes through this list from the top:
1. `[Airbase] Done. Self-check passed` is in the log: the run is finished, only the line was missed. Go on with 4.5.
2. Compare the FIRST time stamp of the log with the moment the command was typed. **If the log begins later, a missing line
   proves nothing**: the game starts a new `latest.log` at every start and at midnight **[V: S18]**. The run prints the
   names of the older logs; read the right one by its name (input `log`). If the server restarted: 4.7.
3. `A single server tick took`, `Considering it to be crashed`, `Stopping server` or a crash report after the command:
   the server went down. 4.7. ("Fetch server logs" prints the newest crash report.)
4. A STOPPED or PROBLEM line: the table of 4.4.
5. The log covers the whole time and has no `Running function terra:start`: the command never reached the server.
   Nothing happened. Ask for the exact answer in the chat.
6. None of these and the server is up: it may still be working. Wait until 10 minutes have passed since the last
   `[Airbase]` line, then step 7.
7. **Half finished, server up.** Nothing is repaired by hand. The owner saves (4.5) and stops the server; the lead copies
   the regions and runs the suite (section 5), so that they can say what is missing. The normal way is the backup (section
   6). A second start is proven for two cases: a clean stop in the middle, and blocks that were lost while the record was
   kept; the final build laid the land again and finished **[LAB 7, LAB 9]**. The owner decides.

### 4.7 If the server stops, crashes or restarts between the command and the save after Done
- **Nobody presses Start.** The pack goes on BY ITSELF at the next start: its next step is stored in `level.dat`, its
  loaded chunks in `data/` **[V: S3j]**. In the lab it was stopped at step 87 and stood at step 108 a quarter of a minute
  after the next start **[LAB 5]**.
- After a clean stop everything was written **[V: S3n]**, and the lab run that was left alone afterwards ended with the
  Done line **[LAB 5]**. After a crash, a watchdog stop or a killed process the disk can hold new data with old blocks:
  the pack goes on over land that lost its earlier steps. The final build notices that and lays the land again
  **[LAB 9]**; the result was whole, but not perfect (2.7).
- **So the rule: restore the backup of card step 5 (section 6) before the next start. Do not run the pack again on this
  world.**
- Whether G-Portal starts a crashed server again by itself is **[NOT VERIFIED]**. If the server came back alone and the
  pack is already going on: wait for Done and save (4.5), then the same rule. The only exception: the older log ends with a
  clean stop (`All dimensions are saved`), the final lab cycle has proven that case, and the full suite passes (section 5).
- Only if no backup can be restored: server stopped, mode=remove for `airbase_terrain.zip`. The stored steps then do
  nothing **[V: S3e]**, but the chunks stay loaded for good. After the start the owner releases them in the normal world,
  one line at a time (at most 256 chunks a line **[V: S3j]**; these are the 525 chunks of the final build **[V: S20]**):
  ```
  /forceload remove -1168 4560 -929 4831
  /forceload remove -1168 4832 -929 5103
  /forceload remove -1168 5104 -929 5119
  /forceload query
  ```
  The last answer should be `No force loaded chunks were found in Overworld`, unless somebody keeps chunks loaded on purpose.
  *(Since 25 December the oil station keeps six chunks in this area loaded on purpose, x -1136 to -1089, z 4704 to 4735: today these lines would let them go too. Ask the lead first.)*

---------------------------------------------------------------------------------------------------------------------

## 5. Lead: after the run
1. **Log**: "Server log (safe read)". The Done line, `Saved the game` twice after it, no PROBLEM. Look at the kinds of
   ERROR that came only after the command. Not new: Sable's `Server UDP channel caught exception`, 208 times before the
   command on Dec 23 **[V: S2]**.
2. **Copy**: the owner stops the server. "Copy world regions" with the inputs of 2.6. In the listing of `world4/data`,
   `torchmaster_lights_minecraft_overworld.dat` must be newer than the Done line (before: 271 bytes, Dec 23 21:23
   **[V: S4]**): it is the list of the mega torches that work **[V: S16]**.
3. **Verify**: the command of 2.7 with `--before` = the copy of 2.10 and `--after` = the folder that holds the new `region`
   and `entities`. The proof is `RESULT: PASS` with `0 skipped`. If a check fails, explain every cell it lists
   before anybody says "proven": the owner's machines run in the meantime (a solar generator that switched off failed three
   checks in **[LAB 5]**). A failed T, M, R or G check (airbase, torches, road, ground) is never explained away: no second
   run; the owner sees what differs and decides about the backup.
4. **Picture**: 2.8, and send it to the owner.
5. *(Left out on the day: the base kit holds the zip, so it stays on the server.)* After a PASS, with the server still stopped: put `max-tick-time` back (2.3, step 3), and mode=remove for
   `airbase_terrain.zip` (`Removed airbase_terrain.zip` **[V: S9]**). At Done the pack has released its chunks **[LAB 3,
   LAB 5]**. The next start logs `Missing data pack file/airbase_terrain.zip` once **[V: S3a]**.
6. The owner starts the server. Tell them "finished", what was verified and what was not.

---------------------------------------------------------------------------------------------------------------------

## 6. Undo
- **The world**: only the owner's G-Portal backup of card step 5 (or a newer one) brings it back. How to restore it, how
  long it takes and what it covers: **[NOT VERIFIED]**. Ask the owner to read the panel's words to the lead before they
  press restore.
- **A restore must bring back the whole folder `world4` together**: `region`, `entities`, `data` and `level.dat`. The list
  of working mega torches is in `data/torchmaster_lights_minecraft_overworld.dat` and is never rebuilt from the blocks
  **[V: S16]**: old blocks with a new list leave 12 invisible torches that keep mobs away for good. The pack's done
  marker, its loaded chunks and its stored steps are in `data` and `level.dat` too **[V: S3j]**.
- After a restore, before the next start: mode=check. `airbase_terrain.zip` must be gone (else mode=remove). The old
  `airport_to_grassland.zip` may be back with the backup: harmless as long as nobody types its command.
- The region copies are for comparing, not for undoing: no workflow of this repo writes region files back **[V: S7]**.
- **The upload alone** (command not typed yet): server stopped, mode=remove for `airbase_terrain.zip`. The world is as
  before.
- **Never put `airport_to_grassland.zip` back.** Its command clears x -1162..-985, y 30..130, z 4570..5104, the place of the
  airbase **[V: S10]**. The upload refuses it **[V: S9]**. `natural_terrain.zip` also starts with `terra:start` and must not
  be uploaded once the airbase stands.
- A server file that the workflow deletes or replaces and that is not identical to the repo's copy is kept as the run's
  artifact `removed-datapacks` for 14 days **[V: S7, S9]**.

---------------------------------------------------------------------------------------------------------------------

## 7. One-page checklist for the lead
*(The plan's checklist. What was really done is at the top.)*
```
BEFORE
[ ] feat/airbase-ops merged to main; scripts/test_*.py green
[ ] World datapack mode=check: green, airport_to_grassland.zip same as repo, natural_terrain.zip absent
[ ] Server settings (safe read): level-name world4, function-permission-level 2 or more
[ ] max-tick-time is 0 or less, OR the owner allowed -1 for the run
[ ] config/torchmaster.toml: megaTorchRadius 59 or more
[ ] listing of world4: no folder "generated"
[ ] final lab cycle: RESULT: PASS, 0 skipped; table 2.7 and the messages of 4.4 refreshed; no FILL IN left
[ ] zip committed; datapack_guard.py says "inputs OK" with the lab's sha256; test_runbook.py green
[ ] picture sent; owner says OK
THE DAY
[ ] more than 90 minutes to 4 AM / 4 PM and to every restart planned in the panel; only the owner online
[ ] owner: server stopped, NEW backup finished, "backup done"
[ ] regions copied again; nothing built, dug or parked in the area since the lab copy; copy kept
[ ] if allowed: max-tick-time=-1 set
[ ] World datapack mode=upload, also_remove=airport_to_grassland.zip, confirm=STOPPED: "Upload done and verified"
[ ] owner starts; safe log read: "Found new data pack file/airbase_terrain.zip", "Done (", no "Failed to load",
    no tag line with terra:
[ ] if changed: safe settings read says max-tick-time: -1
[ ] only if the final build needs it: card part W, 48 + 48
[ ] owner on the pad, normal world: "pack is loaded", /function terra:start once, Done line
[ ] /save-all flush twice; both in the log
AFTER
[ ] owner stops the server; regions copied; verify: RESULT: PASS, 0 skipped; picture to the owner
[ ] max-tick-time back to its old value; mode=remove airbase_terrain.zip
[ ] owner starts; "finished", with what was verified and what was not
IF THE SERVER WENT DOWN BETWEEN THE COMMAND AND THE SAVE: nobody presses Start; restore the backup (4.7, 6)
```

---------------------------------------------------------------------------------------------------------------------

## 8. Sources
- **S1** Workflow "Grassland datapack" (the old name of "World datapack"), the only two runs before this branch:
  51524759211 (check, 2026-12-24 06:14 UTC) and 51527816520 (upload of `airport_to_grassland.zip` from commit be89f22, job
  06:34:53 to 06:35:07 UTC = Dec 23 10:34 PM Pacific, log line `upload done, read back and verified`).
- **S2** The server's `logs/latest.log` of Dec 23, read with "Server file toolbox" on 2026-12-24. Lines used (server time):
  `22:38:06` first line of the start; `22:39:34.319 Found new data pack file/airport_to_grassland.zip, loading it
  automatically`; four `Couldn't load tag medieval_buildings:has_structure/...`; `22:41:01.792 Done (11.068s)!`;
  `23:11:56.164 [<owner>: Running function grassland:start]`; `23:12:00.263 Can't keep up! ... Running 2085ms or 41 ticks
  behind`; `23:12:35.788 <owner> lost connection: Disconnected`; `23:12:44.933 <owner> joined the game`; `23:12:53.996
  Can't keep up! ... Running 38769ms or 775 ticks behind`. Between the two `Can't keep up!` lines lie 53,733 ms; plus the 35
  ms left over from the first, minus the 38,769 ms, that is 14,999 ms of schedule: 300 ticks of 50 ms, which took 179 ms
  each on average. An older log of the same evening (18:03 to 21:36) has 77 such lines, the largest `Running 22816ms` at 18:46:19.
  Pacific time: the FTP listing dates the upload of 06:35 UTC as `Dec 23 22:35` (S4). The numbers of the runs that printed
  these logs are left out here on purpose; the lead has them.
- **S3** Game code, read with `javap -p -c -constants` from the lab server's libraries. Classes that NeoForge replaces were
  read from `neoforge-21.1.268-server.jar` ("NF"), the others from `server-1.21.1-20240808.144430-srg.jar` ("vanilla").
  - **S3a** NF `MinecraftServer.configurePackRepository`: for every available pack (155) that is not in
    `DataPackConfig.getDisabled` (196..206) and was not enabled before (220): `PackSource.shouldAddAutomatically` (237),
    feature flags (249), log `Found new data pack {}, loading it automatically` (258), enabled (272). A pack that was
    enabled but is gone: `Missing data pack {}` (141), a warning and nothing else. Called by NF
    `WorldLoader$PackConfig.createResourceManager`.
  - **S3b** NF `net.minecraft.server.Main` (`ServerPacksSource.createPackRepository(LevelStorageAccess)`; string
    `Failed to load datapacks, can't proceed with server load. ...`); NF `ServerPacksSource.createPackRepository`
    (`LevelResource.DATAPACK_DIR` = `"datapacks"`, `PackSource.WORLD`).
  - **S3c** vanilla `PackSource` static init: `WORLD = create(decorateWithSource("pack.source.world"), true)`.
  - **S3d** vanilla `PackDetector.detectPackResources` (regular file, name ends with `.zip`); NF `Pack.readPackMetadata`
    (`Missing metadata in pack {}`; sections `overlays` and `neoforge:overlays`).
  - **S3e** vanilla `FunctionCommand`, `KillCommand` (`hasPermission(2)`); `SaveAllCommand` (`hasPermission(4)`, literal
    `flush`; the success answer is sent with "tell the operators" = true, so it is logged); `ServerFunctionLibrary` (folder
    `function`, `Failed to load function {}`; it parses with level `functionCompilationLevel`, and a function that fails is
    not put into the map); `FunctionCallback.handle` (`getFunctions().get(id).ifPresent(...)`); `SayCommand` (logged) and
    `TellRawCommand` (not logged); `EntitySelector` (loaded entities). Texts: `assets/minecraft/lang/en_us.json` in
    `server-1.21.1-20240808.144430-extra.jar`.
  - **S3f** NF `DedicatedServerProperties` constructor (the eleven keys and their defaults); NF `Settings` (a value that is
    no number is replaced by the default); NF `net.minecraft.server.Main` 467: `DedicatedServerSettings.forceSave` at every
    start.
  - **S3g** NF `ServerWatchdog.run` 14..34: now minus `getNextTickTime()` is compared with `max-tick-time`; strings
    `A single server tick took {} seconds (should be max {})` and `Considering it to be crashed, server will forcibly
    shutdown.`; `exit()` = `System.exit(1)`, and halt after 10 seconds. NF `DedicatedServer.initServer` starts it only for a
    value above 0. NF `MinecraftServer.runServer` 114..214: the overload line needs more than 2 seconds of backlog and at
    least 15 seconds of schedule (300 ticks) since the last one, and only then the backlog is written off.
  - **S3j** Scheduled functions: vanilla `PrimaryLevelData` (`ScheduledEvents`), run by NF `ServerLevel.tickTime` with the
    server as the sender, in the overworld (`ServerFunctionManager.getGameLoopSender`). Forced chunks: `data/chunks.dat`, put
    back by NF `MinecraftServer.prepareLevels` 181..260. `ForceLoadCommand` uses the dimension of the sender and at most 256
    chunks a command.
  - **S3k** vanilla `TagLoader` (`Couldn't load tag {} as it is missing following references: {}`, `Couldn't read tag list {}
    from {} in data pack {}`); `MappedRegistry.bindTags` (`Not all defined tags for registry {} are present in data pack: {}`).
  - **S3l** `StructureTemplateManager`: the first source is `loadFromGenerated` (`generated/<namespace>/structures/<path>.nbt`),
    then the packs.
  - **S3m** vanilla `CommandSourceStack.withMaximumPermission(2)` returns the sender unchanged when it already has 2 or
    more; `getGameLoopSender` = level 2.
  - **S3n** NF `MinecraftServer.stopServer` 220..224: `saveAllChunks(false, true, false)`, the second value is `flush`.
- **S4** Workflow "Copy world regions" runs 51536430271 (07:30 UTC) and 51539833280 (07:52 UTC), 2026-12-24: the listing of
  `world4` (`datapacks`, `level.dat`, `region`, ..., no `generated`) and of `world4/data`, the inputs of the latest copy, the
  copy itself with its `level.dat` (spawn -1159 68 4861), and the server's answer for a file that is not there:
  `get: Access failed: 550 path does not exists (world4/region/r.40002.40002.mca)`.
- **S5** `docs/airbase/wheels-removal.md`, branch `docs/wheels-removal` (commit 309bb3e).
- **S6** `scripts/terrain/airbase_verify.py` and `docs/airbase/verify-suite.md`, branch `feat/airbase-verify` (commit
  0c7841e): the last line of `main` is `return 1 if nfail else 0`; without a routes file the road checks are
  `SKIPPED-NO-ROUTE`.
- **S7** The workflow files of this repo as they are on this branch.
- **S8** CLAUDE.md of this repo: **S8a** "The panel rewrites `server.properties` on every start (injects server-ip,
  server-port, query.port, rcon.port, rcon.password) but preserves custom keys"; **S8b** "Upload = `rm -f` exact name + PLAIN
  `put` (never `-c`)", "no NLST", "lftp's exit status is the status of the LAST command only"; **S8c** "Failure signatures";
  **S8d** failsafe 5: restarts at 4 AM and 4 PM Pacific, no start within 90 minutes before (written for the old modpack; world
  files dated Dec 23 16:00 and 16:09 in S4 fit it).
- **S9** The tests of this branch (`scripts/test_*.py`), all passing on 2026-12-24. They run the real `lftp` against a local
  folder and a small local FTP server. They do not prove how the G-Portal server answers.
- **S10** The zips in `pack/datapacks/` of this repo: `airport_to_grassland.zip` 21,325 bytes, sha256
  `870dfa3ccfdd220eb8e3a2e46b5ef7c04e1e05b98afee1c964df1e5912490a51`, one commit only (be89f22), functions `grassland:*`;
  `natural_terrain.zip` 278,966 bytes, functions `terra:*`, among them `terra:start` and `terra:wait`.
- **S11** The lab server's `server.properties` before cycle 4, read with `scripts/props_keys.py`: `max-tick-time: -1`,
  `function-permission-level: 2`, `op-permission-level: 4`, `view-distance: 5`, `simulation-distance: 5`,
  `sync-chunk-writes: false`. Cycles 4 and 5 ran with `max-tick-time: 60000`.
- **S12** Branch `feat/airbase-pictures` (commit 289405f): `scripts/terrain/render_result.py`.
- **S13** The zips of lab cycles 3 and 5 themselves (sha256 in 2.7): every `fill`, `setblock` and `fillbiome` lies in
  x -1168..-938, z 4568..5107; the `forceload add` lines cover 525 chunks (x -73..-59, z 285..319), cycle 5 also three at
  x -75; the `say` and `tellraw` texts; `done` is set only in the function that says Done.
- **S14** GitHub: `gh api repos/adamtradii/gportal-ops` says `private: false`, `visibility: public` (2026-12-24).
  Documentation: "You must be logged in to a GitHub account to view workflow run information, including for public
  repositories."; "This event will only trigger a workflow run if the workflow file exists on the default branch."; one run
  can wait in a concurrency group, "any additional pending runs cancel the previous one"; re-running uses the same commit.
- **S15** Lab cycles 3 (10:13 to 10:17 UTC), 4 (11:16 to 11:33) and 5 (11:37 to 11:53) of 2026-12-24: `cycle.log`,
  `console.txt` and `verify/` in the snapshot folders `runs/3`, `runs/4`, `runs/5` of the lead's work folder. They are not in
  this repo.
- **S16** The pre-flight findings (side_effects, command_engine, megatorch, wheels) in the lead's work folder: 157 claims, each
  read a second time by another checker; 148 confirmed, 8 partly, 1 refuted. Used here: Torchmaster 21.1.13 keeps its torches per dimension in `data/torchmaster_lights_<dimension>.dat` and never compares
  it with the blocks; `megaTorchRadius` default 64, all airbase columns are covered down to 59; a block list that did not load
  makes `fill ... replace #list` change nothing without an error.
- **S17** `smoothchunk-1.21-4.1.jar`, `ServerChunkCacheMixin.onSaveALlChunks`: a save without `flush` is cancelled; its own
  saver runs 300 seconds later, 10 chunks a tick (the lab's config file; the server's was not read). The real server lists the
  same jar (S2). `fastasyncworldsave-1.21.1-2.7.jar`:
  `level.dat`, `data/*.dat` and player data are written on one background thread. NF `ServerLevel.save`: the data files are
  written on every save.
- **S18** `loader-4.0.45.jar`, `log4j2.xml`: `latest.log` is replaced at every start (`OnStartupTriggeringPolicy`) and when
  the date changes (`TimeBasedTriggeringPolicy`); the old one becomes `logs/yyyy-MM-dd-<i>.log.gz`.
- **S19** `scripts/terrain/site_audit.py`, branch `feat/site-audit` (commit b962468), and the report it wrote for lab cycle 2.
- **S20** Lab cycles 7 to 10 (2026-12-24, 14:08 to 14:50 UTC) with the committed file, the simulator of its commands (82 staged failures) and the dress rehearsals of the whole kit: notes and snapshot folders in the
  lead's work folder, not in this repo. The real server: its log of 24 December, 12:17 to 1:06 PM Pacific, read with "Server log (safe read)"; runs 51581386714 (what lies in the folder), 51583447090 and 51583514219
  (settings), 51657554184 (upload).

---------------------------------------------------------------------------------------------------------------------

## 9. What was not verified before the run, and what the day has answered
1. The panel's backup: two were made that day with the server stopped, the panel said "Done". Nobody has tried a restore.
2. Restarts: the server restarted by itself at 4:00:32 AM on 24 December **[REAL]**, so a second one at 4 PM is assumed. Whether G-Portal starts a crashed server again by itself: still not known.
3. Settings: `max-tick-time` 600000, `function-permission-level` 2, `op-permission-level` 4, view and simulation distance 10, `level-name` world4 **[REAL]**. Whether the panel overwrites `max-tick-time`: not tried, nothing had to be changed.
4. `megaTorchRadius` is 64 **[REAL]**.
5. `natural_terrain.zip` was not on the server **[REAL]**.
6. Deleting in `world4/datapacks` over FTP works **[REAL]**. The upload of the whole kit, 366 entries, each one read back, was done within 6 minutes (12:00 to 12:06 PM).
7. The real server's speed: 85 seconds against 71 in the lab, although it runs with twice the view distance.
8. The two wheel commands: not needed.
9. The owner has level 4: `/save-all flush` worked **[REAL]**.
10. How old the blocks on disk are: two saves with `flush` do not write everything, the clean stop does (4.5).
11. A killed server: staged, not tried for real (2.7, last line).
12. A player in the work area: tried in the lab (4.3).
13. The free place on the pad: the owner stood there, no complaint.
14. `/reload` as a way to load the pack: still not tried.
15. "About one hour": 1 hour 40 minutes from the first stop to the second start, with the hill and the colony.
