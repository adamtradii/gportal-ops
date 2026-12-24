# Airbase terrain: run book (upload, the one run, proof, undo)

Written 2026-12-24 on branch `feat/airbase-ops`. For the lead; section 1 is the short card for the owner.
It is a draft until every FILL IN mark is replaced.

Every statement has a mark:
- **[V: S..]** verified. The source is in section 8: a past workflow run of this repo, a line of CLAUDE.md, code read
  from the game jar, a file of a sister branch, or a test of this branch.
- **[NOT VERIFIED]** nobody checked it. Treat it as a guess. All of them are listed again in section 9.
- **[FILL IN]** only the final lab proof can say it. The lead writes it in before the run.

Times are Pacific. The server log is in Pacific time too **[V: S2]**.

---------------------------------------------------------------------------------------------------------------------

## 1. Card for the owner

The lead sends these steps one at a time. Nothing here starts before the lead says so.

**Any day before the run**
1. Join the game and stand next to the two walls of floating wheels. Type these two lines, one after the other:

   ```
   /kill @e[type=offroad:borehead_contraption_entity,x=-1197,y=70,z=4843,dx=2,dy=32,dz=29]
   /kill @e[type=offroad:borehead_contraption_entity,x=-1161,y=70,z=4843,dx=2,dy=32,dz=29]
   ```
   Each answer should read `Killed 48 entities`. If a number is smaller, walk closer and type that line again.
   Tell the lead both answers.
2. Wait. The lead copies the area, tests the pack on the copy and sends you a picture of the result.

**The run (only when the picture is what you want)**

3. Tell the lead "OK".
4. Stop the server in the G-Portal panel.
5. Make a NEW backup in the G-Portal panel. Wait until the panel shows it as finished.
6. Tell the lead "backup done". Do not start the server yet.
7. Wait for the lead's "uploaded". Then start the server and wait until you can join (about 3 minutes last time).
8. Wait for the lead's "pack is loaded".
9. Go to **[FILL IN: the place]**. Type this once:

   ```
   /function terra:start
   ```
10. Stay in the game. Do not type it a second time, also not when the game freezes or throws you out.
    If you are thrown out, join again after a minute.
11. When the chat shows **[FILL IN: the last message of the pack]**, tell the lead.
    If it has not come after **[FILL IN: minutes]**, tell the lead what the chat showed last and do nothing else.

**If anything looks wrong:** do nothing, tell the lead. The way back is the backup of step 5.

Basis of the card: step 1 **[V: S5, lab only]**; steps 4 to 6 **[NOT VERIFIED: panel]**; step 7 "3 minutes" **[V: S2]**;
step 9 and 10 **[V: S2, S3e]**; everything marked FILL IN comes from the final lab proof.

---------------------------------------------------------------------------------------------------------------------

## 2. Lead: before the run

Steps 2.1 to 2.3 and 2.5 to 2.8 only read the server. Step 2.4 is the owner's own change (two commands).

### 2.1 Get the tools onto main
- Merge `feat/airbase-ops` into `main`, then dispatch every workflow with ref `main`. A workflow file must be on the
  default branch before it can be dispatched **[NOT VERIFIED: GitHub documentation, not tried here]**.
- One run at a time. All FTP workflows of this repo share the concurrency group `tfg-update` **[V: S7]**. GitHub keeps
  one run waiting per group and cancels an older waiting one **[NOT VERIFIED: GitHub documentation]**. So wait until a
  run has finished before the next one is dispatched.
- Links: [World datapack](https://github.com/adamtradii/gportal-ops/actions/workflows/grassland-datapack.yml),
  [Server settings (safe read)](https://github.com/adamtradii/gportal-ops/actions/workflows/server-settings.yml),
  [Copy world regions](https://github.com/adamtradii/gportal-ops/actions/workflows/world-region-copy.yml),
  [Server file toolbox](https://github.com/adamtradii/gportal-ops/actions/workflows/server-file.yml),
  [Fetch server logs](https://github.com/adamtradii/gportal-ops/actions/workflows/fetch-logs.yml).

### 2.2 Rehearsal 1, read-only: "World datapack", mode = check
All other inputs stay as they are. It sends only `cd`, `get` and `ls` **[V: S9, test_check_lists_names_and_sizes_and_changes_nothing]**.
This is the first contact of the new code with the real server; the real upload uses the same reading steps.

A good run ends green, is titled `Check of world4/datapacks` and prints one line for each known zip (the sha256 is
printed in full, shortened here):
```
airbase_terrain.zip: not on the server
airport_to_grassland.zip: on the server, 21325 bytes, sha256 870dfa3c...490a51, the same file as in this repo
natural_terrain.zip: not on the server
the world the game loads (server.properties): level-name: world4
```
followed by any other entry of the folder with its size, or `nothing else is in the folder`.
- The `level-name` line must say `world4`. With any other value the check ends red and an upload is refused: the
  game would never load a zip in `world4/datapacks` **[V: S9]**. Of `server.properties` only this one value is shown
  **[V: S9]**.
- `airport_to_grassland.zip` is expected to be there with exactly these numbers: run S1 uploaded this file and read it
  back **[V: S1]**, and the file in the repo has not changed since **[V: S10]**.
- `natural_terrain.zip` is expected to be absent: the workflow has only ever run twice, a check and that one upload
  **[V: S1]**. Nobody has listed the folder since **[NOT VERIFIED]**. The check will say.
- If `natural_terrain.zip` IS there: it defines `terra:start` and `terra:wait` like the airbase pack **[V: S10]**. The
  upload then refuses until it is gone (3.3).
- "Not on the server" is said only when the server itself answers that the path does not exist. This server words
  that as `550 path does not exists (<path>)` for a file in `world4` **[V: S4]**, and the code reads exactly that as
  absent **[V: S9, test_absent_is_the_servers_own_wording]**.
- A line `could not be read (...): unknown` is anything else, for example a network error **[V: S9]**. Run the check
  again. If it says so every time, the line shows the server's answer; that has to be understood before the real run.

### 2.3 Rehearsal 2, read-only: "Server settings (safe read)"
Leave `keys` empty. It prints eleven keys of `server.properties` and nothing else of that file; the downloaded copy is
deleted **[V: S9, test_props_keys.py]**. Never use "Server file toolbox" `get` for `server.properties`: the panel writes the
RCON password into that file **[V: S8a]**. On this branch the toolbox refuses it **[V: S9, test_workflows.py]**.

| key | what to compare it with |
|---|---|
| `level-name` | Must be `world4`. The datapack workflow is fixed to `world4/datapacks` **[V: S4, S7]**. Game default `world` **[V: S3f]**. |
| `max-tick-time` | Game default 60000 ms **[V: S3f]**. Above 0 the server runs a watchdog that stops the whole server when one tick takes longer (4.4) **[V: S3g]**. The lab server runs with `-1`, so the lab never shows this failure **[V: S11]**. Compare with the longest tick of the lab proof **[FILL IN]**. |
| `function-permission-level` | Game default 2 **[V: S3f]**. The game parses every function with this level when it loads the pack; a command that needs more makes that function fail to load **[V: S3e]**. `/function` itself needs level 2, and commands inside a function run with level 2 at most **[V: S3e]**. Lab: 2 **[V: S11]**. A server value below the lab's is a stop sign. |
| `op-permission-level` | Game default 4 **[V: S3f]**. `/kill` and `/function` need 2, `/save-all flush` needs 4 **[V: S3e]**. Selion ran `/function` and a spread command on Dec 23 **[V: S2]**, so he has at least 2. Whether he has 4 is **[NOT VERIFIED]**. |
| `view-distance`, `simulation-distance` | Lab: 5 and 5 **[V: S11]**. Game default 10 and 10 **[V: S3f]**. |
| `sync-chunk-writes` | Lab: false **[V: S11]**. Game default true **[V: S3f]**. What that does to the run time is **[NOT VERIFIED]**. |
| `enable-command-block`, `spawn-protection`, `difficulty`, `max-world-size` | For the record. Defaults false, 16, easy, 29999984 **[V: S3f]**. |

A key that is missing prints `<key>: not set`; the game then uses its default **[V: S3f]**. A number with a space
behind it is pointed out: the game reads that as "not a number" and silently uses its default **[V: S3f]**.
To see the lab's values the same way: `python3 scripts/props_keys.py <lab server>/server.properties`.

### 2.4 The wheels (owner, card step 1)
- The two commands are those of `docs/airbase/wheels-removal.md` on branch `docs/wheels-removal`. In a lab copy they
  removed exactly the 96 `offroad:borehead_contraption_entity`, answered `Killed 48 entities` twice and changed no
  block **[V: S5]**. On the real server they have not been run **[NOT VERIFIED]**.
- `/kill` needs permission level 2 **[V: S3e]**. A selector only finds loaded entities, so he stands next to the walls
  **[V: S5]**.
- Whether a backup is made before this step is the owner's decision. The backup of card step 5 comes later.

### 2.5 Fresh copy of the area: "Copy world regions"
- Inputs of the last copy **[V: S4]**: regions `-3.9 -3.8 -2.9 -2.8`, optional `-4.9 -4.8 40002.40002`,
  entities `true`, sable `true`. Whether the final pack touches other regions: **[FILL IN]** (the verify suite's
  window x -1232..-929, z 4560..5119 lies in exactly those four regions **[V: S6]**).
- The copy is a 1-day artifact named `regions` **[V: S7]**. Download it the same day.
- A copy of a RUNNING server can be up to 5 minutes old: the game saves every 300 seconds **[V: S3h, S2]**. Take it at
  least 10 minutes after the wheel commands, or after the owner stopped the server. That 10 minutes are enough is
  **[NOT VERIFIED]**; the copy itself proves it: it must hold 0 borehead entities. If it still holds some, copy again.

### 2.6 Final lab proof on that copy
- `python3 scripts/terrain/airbase_verify.py --before <regiondir> --after <world dir> --plan <plan2.npz> --pack <zip> --out <dir>`
  (branch `feat/airbase-verify`). Exit code 0 only if every check passed **[V: S6]**. Run 1 failed ten checks
  **[V: S6]**; the result of the final build is **[FILL IN]**.
- Write down from the passing lab cycle **[FILL IN]**: the sha256 of the exact zip that ran; the time from the command
  to the last message; the longest tick; the exact text of the last message; whether a second `/function terra:start`
  is harmless; where a player may stand; whether the pack un-forces its chunks at the end.
- Known differences between lab and server: the lab has `max-tick-time=-1` **[V: S11]** and no player online. Anything
  that depends on a player or on other running machines of the base is **[NOT VERIFIED]** by the lab.

### 2.7 The picture for the owner
`scripts/terrain/render_result.py` on branch `feat/airbase-pictures` **[V: S12, exists; not run here]**.

### 2.8 Commit the proven zip
- Commit the exact lab-proven file as `pack/datapacks/airbase_terrain.zip` on `main`.
- Check it without the server: `MODE=upload ZIP=airbase_terrain.zip CONFIRM=STOPPED EXPECTED_SHA256=<sha of 2.6> python3 scripts/datapack_guard.py`.
  It must end with `inputs OK`. It refuses a zip that is damaged, has no `pack.mcmeta` at its top, lacks
  `data/terra/function/start.mcfunction`, has another sha256, or would start by itself (`load` / `tick` function tag)
  **[V: S9, test_datapack_guard.py]**.
- Take `expected_sha256` from the lab record of 2.6, not from the output of this command. Otherwise the check proves
  nothing.

### 2.9 Owner: OK, stop, NEW backup (card steps 3 to 6)
- The exact names of the panel's backup buttons, whether a backup of a running server is complete, and how a restore
  behaves are **[NOT VERIFIED]**: the panel has never been seen from here. Hence "stop first, then backup".
- The upload workflow cannot see whether the server is stopped. The typed word `STOPPED` is the only check
  **[V: S7]**.

---------------------------------------------------------------------------------------------------------------------

## 3. Lead: the upload

### 3.1 Inputs of "World datapack"
| input | value |
|---|---|
| mode | `upload` |
| zip | `airbase_terrain.zip` |
| expected_sha256 | the sha256 from the lab record (2.6) |
| also_remove | `airport_to_grassland.zip` |
| confirm | `STOPPED` |

### 3.2 What it does, in this order **[V: S9, test_datapack_ftp.py]**
1. Checks the inputs and the repo file. A refused request never reaches the server: no FTP command is sent.
2. Reads the folder: is each of the three known zips there, with which size and sha256. A network error stops the run
   with nothing changed.
3. Refuses if the server's `level-name` is not `world4`, or if another known pack that would stay defines the same
   function names.
4. `rm -f` of the exact name, plain `put`, reads the file back and compares it byte by byte. Up to 3 tries.
5. Only then deletes the old zip, and proves it: the server must answer "does not exist" to a `get` of that name.
6. Reads the folder again and writes the step summary.

It creates no folder, never uses `put -c`, never deletes anything but those exact zip names **[V: S9]**, as CLAUDE.md
asks **[V: S8b]**.

### 3.3 Results
| the run says | meaning | next |
|---|---|---|
| `Upload done and verified` (green) | New zip on the server, identical to the repo file. Old zip gone. | Section 4. |
| `REFUSED: ...` (red, first step) | An input was wrong. Nothing on the server was touched. | Fix the input, run again. |
| `Upload refused, nothing was changed` | Another pack on the server defines the same functions, or the game loads another world than `world4`. The summary says which. | Same functions: run mode=remove for that zip (confirm STOPPED), then the upload again. Other world: stop and find out why. |
| `Upload stopped, nothing was changed` | A zip in the folder could not be read (network). | Run again. |
| `Stopped, nothing was changed` | The folder `world4/datapacks` does not exist or could not be opened. | Read the error line. A missing folder means the world is not `world4` any more: stop and find out why. |
| `Upload FAILED` | No try could be read back identical. The name is back as it was before the run; the old zip was not touched. | Run again. If the summary says "may still be on the server": mode=check first. |
| `Upload done, but one step FAILED` | The new zip is up, the old one could not be deleted or proven gone. | mode=remove for the old zip, then mode=check. The owner does not start the server before that. |

Whether deleting works in this folder has never been tried: the old workflow's `remove` never ran **[V: S1]**.
CLAUDE.md records that the pack updater deletes and overwrites files by exact name on this FTP, in `mods/` and
`config/` **[V: S8b]**; for `world4/datapacks` it is **[NOT VERIFIED]** until this run. If it fails, the run says so
and the new zip stays in place (3.3, last row).

How long the run takes is **[NOT VERIFIED]**: it is the first run of this code. The old upload job took 14 seconds
**[V: S1]**; this one opens about four times as many FTP sessions.

### 3.4 Option: try the writing steps first, in the same stop window
The upload fails safe, so this is not needed. It moves the one untried step (a delete in this folder) in front of the
real upload: run mode `remove`, zip `airport_to_grassland.zip`, confirm `STOPPED` first. If it ends green, the delete
works and the old pack is gone, which the plan wants anyway; then run the upload of 3.1 with also_remove `none`. If
it ends red, its summary says whether the old zip is still there, and the cause can be read before the new zip is
touched.

---------------------------------------------------------------------------------------------------------------------

## 4. The run

### 4.1 How the new zip becomes active
No command is needed for that. At every server start the game enables each new pack it finds in
`<world>/datapacks`:

- `net.minecraft.server.Main` builds the pack list with `ServerPacksSource.createPackRepository(access)`, which reads
  the folder `LevelResource.DATAPACK_DIR` = `"datapacks"` of the world as pack source `PackSource.WORLD` **[V: S3b]**.
- `PackSource.WORLD` is created with `shouldAddAutomatically` = true **[V: S3c]**. A regular file whose name ends in
  `.zip` is a pack; it needs `pack.mcmeta` with `pack.pack_format` and `pack.description`, else the log says
  `Missing metadata in pack {}` and the pack is not offered **[V: S3d]**.
- `WorldLoader.PackConfig.createResourceManager` calls `MinecraftServer.configurePackRepository` **[V: S3a]**, which
  does this (NeoForge's patched class, the one that runs):

  ```
  155: invokevirtual PackRepository.getAvailablePacks          for every pack that exists now
  196: invokevirtual DataPackConfig.getDisabled
  201: invokeinterface List.contains / 206: ifne 346           skip it only if level.dat lists it as disabled
  220: invokeinterface Set.contains                            was it enabled before?
  234: invokevirtual Pack.getPackSource
  237: invokeinterface PackSource.shouldAddAutomatically
  249: invokevirtual FeatureFlagSet.isSubsetOf                 the pack asks for no feature the world lacks
  258: ldc_w "Found new data pack {}, loading it automatically"
  272: invokeinterface Set.add                                 -> it is enabled
  ```
  and, for a pack that was enabled but is gone: `141: ldc_w "Missing data pack {}"`, a warning and nothing else
  **[V: S3a]**. The airbase pack asks for no feature: its `pack.mcmeta` holds only `pack_format` and `description`
  **[V: S13, work-in-progress build]**.

The same route worked on Dec 23 for `airport_to_grassland.zip` **[V: S1, S2]**:
```
upload run, 10:34:53 PM                                  upload done, read back and verified
[23Dec2026 22:39:34.319] [main/INFO] ...                 Found new data pack file/airport_to_grassland.zip, loading it automatically
[23Dec2026 22:41:01.792] [Server thread/INFO] ...        Done (11.068s)! For help, type "help"
[23Dec2026 23:11:56.164] [Server thread/INFO] ...        [Selion: Running function grassland:start]
```
The "Found new" line is written only for a name that `level.dat` does not list as enabled yet; a zip name the
server loaded before is loaded again without it **[V: S3a]**. `airbase_terrain.zip` has never been on the server
**[NOT VERIFIED until the check of 2.2]**, so the line is expected.

`/reload` would also pick up a new pack (`ReloadCommand.discoverNewPacks`) **[V: S3i]**. It is not the route used
here: it has not been tried on this modded server **[NOT VERIFIED]**.

### 4.2 After the owner started the server: is the pack loaded?
- Read the whole log: "Server file toolbox", action `get`, path `logs/latest.log`. "Fetch server logs" prints only the
  last 400 lines **[V: S7]**, and the lines needed here are written in the first minute of a start that then logs
  thousands of lines **[V: S2]**.
- Must be there: `Found new data pack file/airbase_terrain.zip, loading it automatically` and later `Done (`.
- Expected once: `Missing data pack file/airport_to_grassland.zip` (the deleted old pack) **[V: S3a]**. Harmless.
- Must NOT be there: `Failed to load function` (a function of the pack does not parse on this server; the game then
  leaves that function out) **[V: S3e]**, and
  `Failed to load datapacks, can't proceed with server load` (the server does not start at all) **[V: S3b]**.
  In both cases: nothing has run yet, the world is unchanged. Stop the server, run mode=remove for
  `airbase_terrain.zip`, start again, and take the problem back to the lab.
- Only after that: tell the owner "pack is loaded".

### 4.3 Where the owner stands
**[FILL IN]** from the lab proof (2.6). What is known:
- On Dec 23, ten seconds before the command, he ran a spread command that put one player at x -1249.5, z 4850.5
  **[V: S2]**. That this player was himself is the likely reading, **[NOT VERIFIED]**.
- The work-in-progress build of the pack force-loads its own area in `start.mcfunction` **[V: S13]**, so the edits
  would not depend on where he stands. Whether the final build does the same: **[FILL IN]**.

### 4.4 The command, what he sees, how long
- The command: `/function terra:start`. It needs permission level 2 **[V: S3e]**; he had that on Dec 23 **[V: S2]**.
- First answer in the chat: `Running function terra:start` **[V: S3e; S2 shows the same line for grassland:start]**.
  If the answer is `Unknown function terra:start` **[V: S3e]**, the pack is not loaded: nothing happened, back to 4.2.
- The commands inside a function do not print their own answers (the game runs them with output switched off)
  **[V: S3e]**. He only sees what the pack sends on purpose.
- The work-in-progress build sends `[Airbase] Loading the area. Give it up to a minute.`, then
  `[Airbase] Building. This takes about a minute.`, then `[Airbase] Done.` in green, or a line starting with
  `[Airbase] PROBLEM:` **[V: S13]**. The texts of the final build: **[FILL IN]**.
- How long: **[FILL IN]** from the lab.
- What happened on Dec 23 with the smaller pack **[V: S2]**: 4 seconds after the command the server was 2 seconds
  behind; 39 seconds after it Selion was disconnected; he was back 9 seconds later; at 58 seconds the log said
  `Can't keep up! ... Running 38769ms or 775 ticks behind`. So a freeze and a disconnect are to be expected. How
  long the longest single tick was, and whether that run finished all its work, this log does not show
  **[NOT VERIFIED]**.
- The risk to rule out before the run: if one tick takes longer than `max-tick-time`, the watchdog logs
  `A single server tick took ... seconds` and `Considering it to be crashed, server will forcibly shutdown.` and stops
  the server in the middle of the edit **[V: S3g]**. The lab cannot show this (`max-tick-time=-1` there) **[V: S11]**.
  Compare the server's value (2.3) with the lab's longest tick (2.6). Raising the value is a change to
  `server.properties` and needs the owner's OK; whether the panel keeps that key is **[NOT VERIFIED]**
  (CLAUDE.md: the panel keeps custom keys **[V: S8a]**).

### 4.5 If the last message does not appear
The owner does nothing and tells the lead what the chat showed last. Then:
1. Do not have the command typed again. For the work-in-progress build a second start answers
   `[Airbase] Already running.` or `Already built by this pack` and does nothing **[V: S13]**; for the final build
   that is **[FILL IN]**.
2. Read the whole log (4.2). In this order:
   - no `Running function terra:start` line: the command never reached the server. Nothing happened.
   - `A single server tick took` / `forcibly shutdown`: the watchdog stopped the server mid-edit **[V: S3g]**.
     Also read the newest crash report ("Fetch server logs" prints it **[V: S7]**).
   - `Stopping server` or a crash report without that line: the server went down for another reason. Read the 30
     lines before it (CLAUDE.md, failure signatures **[V: S8c]**).
   - a line with `[Airbase] PROBLEM`. A `say` line is written to the log, a `tellraw` line is not **[V: S3e]**. The
     work-in-progress build uses `say` for its PROBLEM lines and `tellraw` for `Done.` **[V: S13]**; the final build:
     **[FILL IN]**.
   - none of these and the server is up: the pack may still be working. Wait the lab time once more.
3. A half-finished edit is not repaired by hand. Either the lab has proven that a second start finishes the job
   **[FILL IN]**, or the backup goes back (section 6). The owner decides.

---------------------------------------------------------------------------------------------------------------------

## 5. Lead: after the run
1. **Copy**: "Copy world regions" with the inputs of 2.5, at least 10 minutes after the last message, or after a stop
   (same reason as 2.5).
2. **Verify**: `airbase_verify.py` with `--before` = the copy of 2.5 and `--after` = the new copy. Exit code 0 is the
   proof **[V: S6]**. Send the owner the before/after picture (2.7).
3. **Log**: get `logs/latest.log` (4.2). Look for an `ERROR` or exception after `Running function terra:start` of a
   kind that was not in the log before the command. The Sable "Server UDP channel caught exception" errors are not
   new: on Dec 23 there were 208 of them before the command, the first during the start **[V: S2]**.
4. **Remove the zip** when the owner next stops the server: "World datapack", mode `remove`, zip
   `airbase_terrain.zip`, confirm `STOPPED`. A good run says `Removed airbase_terrain.zip` **[V: S9]**. The start
   after that logs `Missing data pack file/airbase_terrain.zip` once **[V: S3a]**. A function the pack had scheduled simply does not run once the pack is gone **[V: S3e]**.
   Before removing: make sure the pack has finished and un-forced its chunks **[FILL IN]**.
5. Tell the owner what was verified and what was not.

---------------------------------------------------------------------------------------------------------------------

## 6. Undo
- The only undo for the world is the owner's G-Portal backup of card step 5. How to restore it, how long it takes and
  whether it puts `world4/datapacks` back as well: **[NOT VERIFIED]**. Ask the owner to read the panel's wording to
  the lead before he presses restore.
- The region copy of 2.5 is for comparing, not for undoing: no workflow of this repo writes region files back
  **[V: S7]**.
- Undo of the upload alone (before the command was typed): server stopped, mode `remove` for `airbase_terrain.zip`.
  The world is then as before, because a pack does nothing until its start command is typed: the guard refuses a zip
  with a `load` or `tick` function tag **[V: S9]**. To put the old pack back: mode `upload`, zip
  `airport_to_grassland.zip`, confirm `STOPPED`.
- A server file that the workflow deletes or replaces and that is not identical to the repo's copy is saved as the
  run's artifact `removed-datapacks` for 14 days **[V: S7, S9]**.

---------------------------------------------------------------------------------------------------------------------

## 7. One-page checklist for the lead
```
[ ] feat/airbase-ops merged to main
[ ] World datapack mode=check: green, airport_to_grassland.zip same as repo, natural_terrain.zip absent
[ ] Server settings (safe read): level-name world4; max-tick-time noted; function-permission-level >= 2
[ ] owner: two wheel commands, "Killed 48 entities" twice
[ ] region copy (>= 10 min later or server stopped): 0 borehead entities
[ ] final lab proof: verify exit 0; sha256, time, longest tick, last message, place, re-run answer written into this file
[ ] longest lab tick is far below the server's max-tick-time (or max-tick-time <= 0)
[ ] picture sent; owner says OK
[ ] zip committed to main; datapack_guard.py says "inputs OK" with the lab's sha256
[ ] owner: server stopped, NEW backup finished, "backup done"
[ ] World datapack mode=upload, also_remove=airport_to_grassland.zip, confirm=STOPPED: "Upload done and verified"
[ ] owner starts the server; whole log read: "Found new data pack file/airbase_terrain.zip", "Done (", no "Failed to load"
[ ] owner at the place, /function terra:start once; last message seen
[ ] region copy, verify exit 0, log read, picture to the owner
[ ] later, server stopped: mode=remove airbase_terrain.zip
```

---------------------------------------------------------------------------------------------------------------------

## 8. Sources
- **S1** Workflow "Grassland datapack", the only two runs before this branch: 51524759211 (check, 2026-12-24 06:14 UTC)
  and 51527816520 (upload of `airport_to_grassland.zip` from commit be89f22, job 06:34:53 to 06:35:07 UTC = Dec 23
  10:34 PM Pacific, log line `upload done, read back and verified`). Its `ls` printed nothing in both runs, before
  the first upload.
- **S2** The server's `logs/latest.log` as printed by "Server file toolbox" runs 51530323288 (06:51 UTC),
  51531011053 (06:55 UTC), 51533959262 (07:14 UTC) and 51536252302 (07:29 UTC) on 2026-12-24. Lines used (server time):
  `22:38:06` first line of the start; `22:39:34.319 Found new data pack file/airport_to_grassland.zip, loading it
  automatically`; `22:41:01.792 Done (11.068s)!`; `23:11:46.422 [Selion: Spread 1 player(s) around -1249.5, 4850.5
  ...]`; `23:11:56.164 [Selion: Running function grassland:start]`; `23:12:00.263 Can't keep up! ... Running 2085ms or
  41 ticks behind`; `23:12:35.788 Selion lost connection: Disconnected`; `23:12:44.933 Selion joined the game`;
  `23:12:53.996 Can't keep up! ... Running 38769ms or 775 ticks behind`; Sable `Saving sub-levels` blocks at 23:16:58,
  23:21:58 and 23:26:58 (every 5 minutes). Pacific time: the function line is missing in the 06:55 UTC copy and present
  in the 07:14 UTC copy, and the FTP listing dates the upload of 06:35 UTC as `Dec 23 22:35` (S4). The log at
  06:51 UTC, 12 minutes after the start, was already about 8,700 lines long.
- **S3** Game code, read with `javap -p -c -constants` from the lab server's libraries. Classes that NeoForge replaces
  were read from `neoforge-21.1.268-server.jar` ("NF"), the others from `server-1.21.1-20240808.144430-srg.jar`
  ("vanilla").
  - **S3a** NF `net.minecraft.server.MinecraftServer.configurePackRepository(PackRepository, WorldDataConfiguration,
    boolean, boolean)` (the offsets quoted in 4.1); NF `net.minecraft.server.WorldLoader$PackConfig.createResourceManager`
    calls it.
  - **S3b** NF `net.minecraft.server.Main` (calls `ServerPacksSource.createPackRepository(LevelStorageAccess)`; string
    `Failed to load datapacks, can't proceed with server load. You can either fix your datapacks or reset to vanilla
    with --safeMode`); NF `ServerPacksSource.createPackRepository` (`LevelResource.DATAPACK_DIR`,
    `new FolderRepositorySource(path, PackType.SERVER_DATA, PackSource.WORLD, validator)`); vanilla `LevelResource`
    static init (`"datapacks"` -> `DATAPACK_DIR`).
  - **S3c** vanilla `PackSource` static init: `WORLD = create(decorateWithSource("pack.source.world"), true)`.
  - **S3d** vanilla `PackDetector.detectPackResources` (regular file, name ends with `.zip`); NF
    `Pack.readPackMetadata` (`Missing metadata in pack {}`); vanilla `PackMetadataSection` (section `pack`, fields
    `description`, `pack_format`, optional `supported_formats`).
  - **S3e** vanilla `FunctionCommand` (`hasPermission(2)`; `modifySenderForExecution` =
    `withSuppressedOutput().withMaximumPermission(2)`); vanilla `KillCommand` (`hasPermission(2)`); vanilla
    `SaveAllCommand` (`hasPermission(4)`, literal `flush`); vanilla `ServerFunctionLibrary` (folder `function`, suffix
    `.mcfunction`, string `Failed to load function {}`); vanilla `ServerFunctionManager` (tags `load` and `tick`;
    `getGameLoopSender` = permission 2, output suppressed); vanilla `ServerFunctionLibrary` again (it parses with a
    source of level `functionCompilationLevel`; `lambda$reload$5` logs the error and does not put the function into
    the map); vanilla `FunctionCallback.handle` (`getFunctions().get(id).ifPresent(...)`); vanilla `SayCommand`
    (`PlayerList.broadcastChatMessage`, which NF `PlayerList` passes to `MinecraftServer.logChatMessage`) and vanilla
    `TellRawCommand` (`ServerPlayer.sendSystemMessage` only); `assets/minecraft/lang/en_us.json` in
    `server-1.21.1-20240808.144430-extra.jar`: `commands.function.scheduled.single` = `Running function %s`,
    `arguments.function.unknown` = `Unknown function %s`.
  - **S3f** NF `net.minecraft.server.dedicated.DedicatedServerProperties` constructor (the eleven keys and their
    defaults); NF `net.minecraft.server.dedicated.Settings` (`loadFromFile`: `java.util.Properties.load`, UTF-8 then
    ISO-8859-1; `wrapNumberDeserializer` returns null on `NumberFormatException`, `get` then takes the default); NF
    `DedicatedServer.getFunctionCompilationLevel` and `getMaxTickLength` (they return those two properties).
  - **S3g** NF `net.minecraft.server.dedicated.DedicatedServer.initServer` (starts the thread `Server Watchdog` only
    when `getMaxTickLength() > 0`); NF `ServerWatchdog.run` (strings `A single server tick took {} seconds (should be
    max {})`, `Considering it to be crashed, server will forcibly shutdown.`).
  - **S3h** NF `MinecraftServer.computeNextAutosaveInterval`: `Math.max(100, (int)(tickrate * 300.0f))` ticks.
  - **S3i** NF `net.minecraft.server.commands.ReloadCommand.discoverNewPacks`.
- **S4** Workflow "Copy world regions" runs 51536430271 (07:30 UTC) and 51539833280 (07:52 UTC), 2026-12-24: the
  `ls` of `world4` in unix format (`drwxrwxrwx 2 none none 4096 Dec 23 22:35 datapacks`, `level.dat`, `region`, ...),
  the inputs of the latest copy, and the server's answer to a `get` of a file that is not there:
  `get: Access failed: 550 path does not exists (world4/region/r.40002.40002.mca)`.
- **S5** `docs/airbase/wheels-removal.md`, branch `docs/wheels-removal` (commit 309bb3e).
- **S6** `docs/airbase/verify-run1.md` and `scripts/terrain/airbase_verify.py`, branch `feat/airbase-verify`
  (commit 96c81dd).
- **S7** The workflow files of this repo as they are on this branch (`grassland-datapack.yml`, `server-settings.yml`,
  `server-file.yml`, `world-region-copy.yml`, `fetch-logs.yml`).
- **S8** CLAUDE.md of this repo: **S8a** "The panel rewrites `server.properties` on every start (injects server-ip,
  server-port, query.port, rcon.port, rcon.password) but preserves custom keys"; **S8b** "Upload = `rm -f` exact name +
  PLAIN `put` (never `-c`)", "no NLST", "lftp's exit status is the status of the LAST command only", "A transient FTP
  error is never read as 'file absent'"; **S8c** "Failure signatures".
- **S9** The tests of this branch, all passing on 2026-12-24: `scripts/test_datapack_guard.py`,
  `scripts/test_datapack_ftp.py`, `scripts/test_props_keys.py`, `scripts/test_workflows.py`. They run the real `lftp`
  against a local folder. They do not prove how the G-Portal server answers.
- **S10** The zips in `pack/datapacks/` of this repo: `airport_to_grassland.zip` 21,325 bytes, sha256
  `870dfa3ccfdd220eb8e3a2e46b5ef7c04e1e05b98afee1c964df1e5912490a51`, one commit only (be89f22), functions
  `grassland:*`; `natural_terrain.zip` 278,966 bytes, sha256
  `c7bcf9da281bccc49117b3da537ffa0f833d214e781d2a789edce86c77138612`, functions `terra:*` (158, among them
  `terra:start` and `terra:wait`).
- **S11** The lab server's `server.properties`, read with `scripts/props_keys.py` on 2026-12-24: `max-tick-time: -1`,
  `function-permission-level: 2`, `op-permission-level: 4`, `view-distance: 5`, `simulation-distance: 5`,
  `sync-chunk-writes: false`, `level-name: world`.
- **S12** Branch `feat/airbase-pictures` (commit 289405f): `scripts/terrain/render_result.py`.
- **S13** The work-in-progress build `airbase_terrain.UNTESTED-wip.zip` on branch `wip/airbase-snapshot-1224`
  (353,951 bytes, sha256 `f0192b8a6bb6ff3b1610e1b097b5c3a0523d1113b0f2a9805856937466e03d92`): 86 functions, no `load`
  or `tick` tag, the `tellraw` / `say` texts quoted in 4.4 and 4.5, seven `forceload add` lines in `start.mcfunction`
  and the matching `forceload remove` lines in `fin`, `fail` and `giveup`. It is NOT the final build.

---------------------------------------------------------------------------------------------------------------------

## 9. Everything that is not verified, in one list
1. How the G-Portal panel makes and restores a backup; whether a backup of a running server is complete; whether a
   restore brings `world4/datapacks` back.
2. That deleting a file in `world4/datapacks` over FTP works (first try is the real run).
3. That `natural_terrain.zip` is not on the server (the check of 2.2 answers it).
4. The server's current `server.properties` values (the read of 2.3 answers it).
5. The two wheel commands on the real server (lab only).
6. Whether Selion has permission level 4 (only needed for `/save-all flush`).
7. That 10 minutes after a change the region files on disk hold it.
8. Everything marked FILL IN: place, texts, times, longest tick, re-run behaviour, chunk un-forcing of the FINAL pack.
9. Whether another mod of the pack changes the watchdog, the autosave or the datapack loading.
10. How long the new upload job runs; GitHub's rules for dispatch and waiting runs (documentation only).
11. `/reload` as a way to load the pack on this server.
