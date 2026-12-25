# Base kit: everything one stop of the server needs, in one run

Workflow [Base kit](https://github.com/adamtradii/gportal-ops/actions/workflows/base-kit.yml), code `scripts/base_kit.py`, tests
`scripts/test_base_kit.py`. Written 2026-12-24. For the lead. It uploads the kit, proves every file by reading it back, and takes
exactly the same things away again.

**[V: ..]** = verified, the source is in section 8. **[NOT VERIFIED]** = nobody has seen it on the real server; all of them are in
section 7. Times are Pacific, UTC in brackets.

**State (2026-12-25, 8:01 AM Pacific, 16:01 UTC, third upload of the day):** the server holds exactly `pack/basekit/manifest.json` of main 57dc8e4 (sha256 `8ab06ccc813cb42dc9e9c9368f735161869a46cfd7c1d73538612b1d9987881c`): 379 entries = 362 files of the
building pack, 13 data packs, 2 scripts, 2 settings; the run "check" says identical. The server was off during all three uploads of that day and has not been started since; the lines of factory, power station and turbolift are not typed yet.

## 1. What is in the kit

| part | goes to | entry in `pack/basekit/kit.json` |
|---|---|---|
| style pack "US Military Base", version 5, 362 files, on the server since 2026-12-25; an older version was there before, so this entry says `"replace": true`. What is new: `docs/MINECOLONIES-PACK.md`, "For the base lead", point 9 | `blueprints/us-military-base/` | there |
| `airbase_terrain.zip`, `hill_pack.zip`, `colony_pack.zip`, `camp_pack.zip`, `greathall_pack.zip`, `works_pack.zip`, `garrison_pack.zip`, `hilltop_pack.zip`, `fuel_pack.zip`, `oil_pack.zip` | `world4/datapacks/` | there |
| `colony_base.js` (KubeJS) | `kubejs/server_scripts/` | there |
| `factory_pack.zip`, `power_pack.zip`, `turbolift_pack.zip`: underground factory, power station, turbolift with ten cabins (`FACTORY.md`, `POWER.md`, `TURBOLIFT.md` in this folder) | `world4/datapacks/` | there since 2026-12-25; the two last ones exchanged at 8:01 AM |
| `oil_start.js` (KubeJS): starts the oil station's pump and hangs the cabins of the three elevators on their ropes. Goes up together with factory and power station | `kubejs/server_scripts/` | there since 2026-12-25 |
| `maxOperationsPerTick` 1000 -> 50 in `config/structurize-server.toml` | one value, no other byte | there, a proposal: take the line out if it is not wanted |
| `workersalwaysworkinrain` false -> true in `config/minecolonies-server.toml` | one value, no other byte | there, a proposal: **needs the owner's yes** |
| resource pack offer (uniforms) | up to three lines of `server.properties` | not there, section 2 |

`pack/basekit/manifest.json` lists every single file with source, destination, size and sha256. It is written by the tool, never by
hand. A run does what the manifest says and nothing else, and it is refused when the manifest does not fit the files of the commit.

## 2. Make the kit (at the desk, no server contact)

**Add finished files.** One command, from the root of the repo. Each name is a path on this machine or `<branch or commit>:<path>`:
```
python3 scripts/base_kit.py add  <...>/hill_pack.zip  <...>/colony_pack.zip  origin/feat/colony-notes:scripts/colony/colony_base.js
```
It copies them to `pack/`, writes `kit.json` and `manifest.json` and prints what the kit holds. The same command with a newer file
replaces the old one. It refuses a zip that the game could not load, that would do something without a typed command, or that defines
a function another zip of the kit defines too; then nothing at all is written, not even the other files of that command. Tried with
the builds of 12:43 UTC of both zips and the script: accepted, 365 entries.

**A corrected file after the upload.** An older build of it is on the server then: `python3 scripts/base_kit.py add --replace <file>`.
Without `--replace` the next upload stops before the first write and says that the name is taken.

**Take something out.** Delete its line in `pack/basekit/kit.json`, then `python3 scripts/base_kit.py manifest`.

**Change a value.** Edit the line in `pack/basekit/kit.json`, then `python3 scripts/base_kit.py manifest`. `old` is the value before
the kit; the run stops when the server has another one, and the undo writes it back.

**Offer a resource pack.** Add these lines to `entries`, then `manifest`. The third line only when players without the pack must not
join:
```
  {"kind": "property", "key": "resource-pack", "new": "https://github.com/.../uniforms.zip"},
  {"kind": "property", "key": "resource-pack-sha1", "new": "<40 hex digits, sha1sum of the zip>"},
  {"kind": "property", "key": "require-resource-pack", "new": "true"}
```
Every check and upload first downloads the pack from that address without a login and compares the sha1.

**Then:** read the printed lines, commit `pack/`, write the printed sha256 of the manifest down, get it onto `main`. The upload asks
for that number: it is the proof that what goes up is what was reviewed.

## 3. Window 2, step by step

Before the window (read-only, the server may run):
- [ ] `feat/base-kit` is merged to `main`. A workflow can only be started when its file is on `main`.
- [ ] **Rehearsal now, with the kit as it is:** "Base kit", mode `check`. Expected: green, `Check: nothing of the kit is on the server,
      and it could go up`, both settings `as before`. This is the first contact of this code with the server. Red here costs nothing.
- [ ] The final files are added (section 2), on `main`, the sha256 is written down, and `check` with that `manifest_sha256` is green.

In the window. One FTP workflow at a time: start the next one only when the last one has finished.
1. Owner: everybody out, stop the server in the panel, make a NEW backup, wait until it is finished, say "backup done".
2. Lead: if the airbase pack goes up in the same window, run "World datapack" first (RUNBOOK.md, section 3).
3. Lead: "Base kit", mode `upload`, `manifest_sha256` = the number written down, `confirm` = `STOPPED`. About 5 minutes, 13 at most.
   The summary also says whether the server's own log shows a stop. If it warns that it does not, ask the owner before step 6.
4. Lead: go on only when the summary says `Upload done and verified` and `ALL ... entries of the manifest are on the server`. Anything
   else: section 5.
5. Lead: tag the commit, so that an undo is possible later: `git tag base-kit-1224 && git push origin base-kit-1224`.
6. Owner: start the server, wait until you can join, type no command yet.
7. Lead: "Server log (safe read)". It must show `Registered structure pack: US Military Base`, one `Found new data pack file/...` for
   each zip, `Loaded script server_scripts:colony_base.js`, `KubeJS server scripts ... with 0 errors` and `Done (`. The summary of the
   upload names the exact lines.
8. Lead: "Base kit", mode `check` once more. `Check: the whole kit is on the server, identical` means that neither the panel nor the
   game has changed a value at the start.
9. Owner: the commands of the kit, in the order the lead gives.

Not between 3:40 and 4:10, AM or PM (11:40 and 12:10, 23:40 and 0:10 UTC): the server restarts by itself at 4:00 AM **[V: S2]** and
probably at 4:00 PM. `upload` and `undo` are refused then.

## 4. The three modes

| mode | needs | does |
|---|---|---|
| `check` | nothing. A typed `manifest_sha256` must fit. | Reads only. For every entry `missing`, `same` or `different`, for every setting its present value, and what else lies in those folders. Red = an upload would be refused now, and why. |
| `upload` | `manifest_sha256`, `confirm` = `STOPPED` | Reads everything first; one doubt and nothing is written. Then: style pack, its `pack.json` last, data packs, script, settings, `server.properties`. Every file is read back and compared. |
| `undo` | the same | The other way round: puts the settings back, deletes exactly the kit's files, removes the empty folders. |

Good to know:
- **A run that was cut off or failed: start a NEW run with the same inputs.** It goes on where the old one ended. ("Re-run jobs" is
  refused.) Until an upload is complete, `base-kit-not-finished.txt` lies in the server's root; the game does not read it.
- Without `pack.json` the game does not see the style pack, so half a style pack is never used **[V: S3]**.
- Before a TOML file or `server.properties` is changed, a copy is put beside it (`....before-base-kit`), and it is removed when the
  new file has been read back. If a run dies in between, the next run repairs the file with that copy.
- Files of another content under a name of the kit stop the run. `"replace": true` in the entry of `kit.json` allows it. For the style
  pack it also means: files in its folder that the new version does not have are deleted. Replaced files are in the artifact
  `base-kit-replaced` for 14 days, scripts are not (they could hold a password), only their sha256 is in the log.
- A new version of the style pack needs another `version` in its `pack.json`: players only get it again when that number differs **[V: S3]**.
- The log is public. `server.properties` is never printed, and neither is its size or its sha256.

## 5. Results

| the run says | meaning | next |
|---|---|---|
| `Check: nothing of the kit is on the server, and it could go up` | Green. | The upload can come. |
| `Check: the whole kit is on the server, identical` | Green. | Nothing. |
| `Check: a part of the kit is on the server; an upload would complete it` | Green. A run was cut off, or the kit has grown. | Upload. |
| `Check: an upload would be refused` | Red. The lines `WOULD STOP AN UPLOAD` say why. | The table below. |
| `Refused, nothing on the server was touched` | An input was wrong, or the manifest does not fit the files. The server was not contacted. | Read the line, fix it, new run. |
| `Upload refused, nothing was changed` | Something on the server is not as the kit expects. | The table below. |
| `Upload done and verified` | Every entry is on the server, identical. | Section 3, step 5. |
| the same with the warning `STOPPED was typed, but the server's log shows no stop` | The files are right, but the server may be running. | The owner looks at the panel. If it runs: stop, then start. Only a start reads the files. |
| the same with `base-kit-not-finished.txt could not be removed` | A small file of this tool is left over. The game does not read it. | Nothing. The next upload or undo removes it. |
| `Upload NOT complete` | A part is on the server. | **The owner does not start the server.** New run, same inputs. Red again: `undo`, then the owner can start without the kit. |
| `Undo done and verified` | The files and values are as before the kit. | The server can be started. |
| `Undo done, but something was left alone` | Red. Something under a name of the kit was not what the kit had put there. | Look at the lines `LEFT ALONE`. |
| `Undo refused, nothing was changed`, `Undo NOT complete` | Not readable, or a delete is not proven. | New run, same inputs. |
| `The program broke off` | An error of the tool itself. The text says whether something had been written. | `check`, then tell whoever maintains the script. |
| no result at all | The job was cancelled or lost its machine. | If the summary says "Writing to the server has begun": like `Upload NOT complete`. Else nothing was changed. |

| the reason says | what to do |
|---|---|
| `could not be read (network)`, `could not be listed` | New run. |
| `... is 200 now, but the kit knows only 1000 (before) and 50 (after)` | Somebody has changed the value. If it is right, write it as `old` into `kit.json`, `manifest`, commit, new sha256. |
| `... taken by files of another content`, `... are not part of the kit` | Look at them. If they may go: `add --replace <file>` (section 2), or `"replace": true` by hand (section 4). |
| `world4/serverconfig/... is on the server, and the game takes the values of that file instead` | The setting must be changed there: write `world4/serverconfig/...` as its `destination` **[V: S4]**. |
| `another style pack with the name ...` | A second copy of the pack is in `blueprints/`. The game would take either of them **[V: S3]**. Delete that one first. |
| `... both define hill:start` | An older zip with the same functions is on the server. Remove it with "World datapack", or rename. |
| `the game loads another world than world4` | Stop. Find out why (a restore, a change in the panel?). |
| `run that kit again first` | A run died while it changed `server.properties`. Upload the kit of that run again; it repairs the file. |

## 6. Undo
- Server stopped, mode `undo`, the `manifest_sha256` of the kit that went up, `STOPPED`.
- **It takes away files and settings, not what commands have built in the world.** Before the first command of the kit was typed, the
  server is then as it was before. After that only the backup brings the world back.
- A file that was replaced because of `"replace": true` does not come back by itself: it is in the artifact of the upload.
- Do not undo while a colony uses the style pack: its buildings could not be upgraded or repaired any more **[V: S5]**.
- If the kit on `main` has changed since the upload: start the workflow on the tag of the uploaded commit ("Use workflow from" -> Tags).
- One trace can stay: a line `resource-pack=`, `resource-pack-sha1=` or `require-resource-pack=false` that was not in the file before.
  It means the same to the game as no line. An empty folder `blueprints/` can stay too.

## 7. What is not proven on the real server
1. This workflow has never run there. Its reading part uses the same code as "World datapack", which has **[V: S6]**; the sessions with
   60 files each are new.
2. Single files with `rm` in these folders, and `rmdir`. The pack installer has deleted whole folders there **[V: S7]**. If a delete fails,
   the run says so.
3. The time. 400 files took 81 to 88 seconds to upload **[V: S7]**; reading back is estimated the same.
4. That the server is stopped. The run reads the end of the server's log and tells what it shows, but it goes on either way: the typed
   word decides. The owner's stop of 2026-12-23 was in the log **[V: S8]**; a server that was killed writes nothing.
5. Whether the panel overwrites the three resource pack keys at a start. Step 8 of section 3 shows it.
6. The restart at 4:00 PM, and whether a planned restart also starts a server that was stopped.
7. The effect of the two settings in the game on this server. The names, the section and the old values are those of the lab's copy of the pack **[V: S4]**;
   the first `check` shows the real ones.

## 8. Sources
- **S1** `git rev-parse "HEAD:pack/us-military-base/dist/US Military Base"` gives 135f89f707e970bc34f721ed981b253cdc8a9c46, the same tree as commit
  d2e31c0 on the branch where the pack is made and tested (`docs/minecolonies/LAB.md`).
- **S2** Run 51583514219, 2026-12-24: the server's `latest.log` begins at 04:00:32 with a server start.
- **S3** structurize-1.0.832-1.21.1.jar, read with javap: `ServerStructurePackLoader.onServerStarting` lists the folders in `blueprints/`;
  `StructurePacks.discoverPackAtPath` skips a folder without `pack.json` and puts packs into a map by their `name` (the last one wins);
  `handleClientUpdate` sends a pack to a player when the `version` differs.
  The name of the folder does not matter: the mod's own packs lie in folders of other names (`sandstone` holds "Desert Oasis",
  minecolonies-1.1.1368). Commands use the name of the pack, `"US Military Base"`, and not `us-military-base`.
- **S4** The lab's copy of the pack: `config/structurize-server.toml`, `config/minecolonies-server.toml`, and
  `world/serverconfig/readme.txt`, written by NeoForge: "Any server configs put in this folder will override the corresponding server
  config from <instance path>/config/<config path>".
- **S5** docs/colony/paste-by-command.md, section 4, branch `feat/colony-notes`.
- **S6** Run 51581386714, 2026-12-24: "World datapack", mode check, green, six FTP sessions in one second; a missing file was answered
  with `550 path does not exists (<path>)`.
- **S7** Run 51443800925, 2026-12-23, the installer of the modpack: `rm -rf` of five folders, then 1293 files with `mkdir -pf`, `rm -f`
  and `put`, chunks of 400 files in 81 and 88 seconds. A plain `put` over an existing file: run 51523209786, read back and verified.
  The server's root had no folder `blueprints` on 2026-12-24, 05:37 UTC: run 51519225338.
- **S8** Run 51443373345: the log ends with `Stopping server` at 13:32:38 on 2026-12-23, the owner's stop before the installation; run
  51519225338: the same line at the end of a crash, 21:34:43. The folder `kubejs/server_scripts` is on the server: its log of the first
  start with the pack has `Loaded script server_scripts:main.js` (run 51447492737).
