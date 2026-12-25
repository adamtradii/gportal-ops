# LAB FARM: your test on a GitHub machine. WORKS since 24 Dec 22:15 UTC. Real mods, real start, up to 12 at the same time (the others wait in line), no lab lock, no memory of this machine

`F=/tmp/claude-0/s/964308353904/scratchpad/base/phases/labfarm/farm.sh`
`$F <name> [options] <file ...> -- "<command>" ["<command>" ...]`   (name: small letters, digits, -). The program sends, waits, brings the result, prints the report; exit code 0 = PASS.
A test takes 3 minutes (server start 70 to 100 s) plus what your commands need, so start it in the background:
```
nohup $F camp-7 S/base/phases/camp/current/camp_pack.zip -- "function camp:start" "function camp:start" "colony" "day 6000" > camp-7.log 2>&1 &
nohup $F camp-8-crash S/.../camp_pack.zip -- "crash 6 function camp:start" "restart" "colony" > camp-8.log 2>&1 &
nohup $F hall-3 S/.../camp_pack.zip S/.../greathall_pack.zip -- "function camp:start" "function greathall:start" > hall-3.log 2>&1 &
```
Result in `S/base/phases/labfarm/results/<name>/`: `report.md`, `result.json`, `console.txt` (whole log), `colony-*.json`, `changes.txt` + `changes.npz` (every block that differs from the start world: xyz, old, new, table), `world/region` + `world/entities` (the finished land: this folder is a "run folder" for labcheck.py; files without a changed block are the start world's), `check-*.txt`.
Land it started from ("before" for your checker): `S/base/phases/labfarm/base/phase1/region`. Compared with rehearsal 13: only 84 cells of grass, dirt and guano differ. Land files of old results are cleared away (the 10 newest stay, at least half an hour): copy what you need; `$F --fetch <name>` brings a result again for 3 days.

**Files**: `*.zip` = data pack (same name as one that is there = replaces it), `*.js` = KubeJS server script, others lie beside the job (`--file`). The kit of main is always in: since 25 Dec 00:46 UTC all eight packs of the whole base (main 8e5ca9f: airbase, hill, camp, great hall, works, garrison, hilltop, colony), the script and building pack version 4. So a test of exactly what is on main needs no file at all: `$F main-1 --base real -- "colony start => Make your base safe tonight" "colony" "restart" "colony"`. Phase 1 itself was built with building pack version 3.
**Commands**, typed by the test player (operator, survival, stands on the iron pad, cannot be hurt):
| command | what happens |
|---|---|
| `function x:start`, `colony start` | typed, then waits (at most 15 min) for `[Name] Done` / `Already built` (colony: people moved in, all buildings stand); STOPPED, PROBLEM, Not started, or 5 minutes without any line = FAIL. Time, longest tick and every chat line are written down |
| `<command> => <regex>` | the same with your own end words: `colony start => Now stop the server` |
| any other command | typed, 4 seconds for the answer; `expect <regex>` after it checks the answer |
| `console <command>` | typed into the server console (also with ` => <regex>`) |
| `wait 60`, `day 24000` | play on for 60 seconds; 24000 ticks as fast as possible while the colony lives (food, sleep, deaths are written down) |
| `restart`, `crash` | clean stop / power cut, then start again. A power cut loses what the game has not saved yet (minutes, also the records of packs that are finished): put `console save-all flush => Saved the game` before it when that has to stay |
| `crash 6 function x:start`, `stop 6 function x:start` | cut off 6 seconds after typing, start again, wait until the work has finished by itself (after a power cut that lost the record of the work the command is typed again) |
| `tp x y z`, `friend Friend x y z`, `colony` | the player goes there; a second player joins; are all people and buildings of the start still there |
| `snap one`, `dress sweep q.txt a.txt`, `run my.py`, `sh <line>` | keep the land as it is now; questions of the lab mod (sweep, cells, spawn, shapes, ents); your own driver (it gets `farm`); a shell line |
**Options**: `--base phase1` (default: finished phase 1, living colony of 20) or `real` (land of the REAL server of 25 Dec 00:13 UTC with everything the owner has changed, his five new vehicles too, colony alive on it), `full` (the FINISHED base of the final set on that land: 57 buildings, colony of 25, all records of the packs; for everything that comes after tonight), `before`, `land`, or the name of an earlier test (start phase 3 from your finished phase 2); `--stand x,y,z`; `--check "<shell line>"` after the stop (`$WORLD` `$BEFORE` `$OUT`, exit 0 = PASS, numpy is there); `--file <file or folder>`; `--style <folder>`; `--minutes 40`; `--no-wait`.
**Always checked**: our files load without a line of trouble (with the game's reason), no chunk stays forced, the colony is complete, clean stop. `$F --list` = what runs, which worlds there are; all finished tests in one list: `S/base/phases/labfarm/all-tests.tsv`.
**Faults that come only sometimes** (rel-a5: one evening in four stopped at a grass block that had turned to dirt): before you call a pack finished, send the same test 3 or 4 times under different names (`for i in 1 2 3 4; do nohup $F hall-9-$i ... & done`).
**Start worlds live 3 days on GitHub** (phase1 until 27 Dec 22:04 UTC, real until 28 Dec 00:26, full until 28 Dec 01:23; `$F --list`). For the lead: `$F --renew <name>` makes the next 3 days (3 minutes); `$F --keep <test> <name>` turns the finished world of a test into a start world; `$F --new-real <artifact of "Copy world regions"> [--colony full]` = newest real land (with `--colony full` as soon as more than phase 1 stands there, otherwise the lab's colony does not know the new buildings).
**THE REPOSITORY IS PUBLIC.** farm.sh reads every file before it goes out and refuses player names, addresses, jars and world files. Never go round it, never put anything of the mods into a job. Trouble with the farm: one line into `S/base/phases/labfarm/trouble.md`. When the line is long, a rehearsal of the release tester (name `rel-...`) goes first: please keep that name for him, and put several questions into one test instead of many small ones.
