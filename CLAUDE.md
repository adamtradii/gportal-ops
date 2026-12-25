# CLAUDE.md - gportal-ops handoff (read this first)

Ops for the owner's G-Portal Minecraft server, which now runs **TerraFirmaGreg
(TFG) Modern**. The Star Wars pack this box used to run lives in the sibling repo
`star-wars-galaxy-rpg` (dormant; `deploy-server.yml` there restores it).
Owner: Adam (adamtradii), a GitHub novice who mostly works from a phone. Keep
instructions short, tell him exactly which button to press, and never make him
merge a PR for an ops change - this repo is pushed to `main` directly.

## HARD RULES (owner directives, earned the hard way)
1. **Never guess external identifiers.** Verify every slug, owner/repo, asset
   name, API path, config key and version with a real lookup BEFORE shipping.
   If it cannot be verified, say so and make the change fail safely.
2. **First-contact automation gets one shot.** Front-load retries, resume,
   defensive defaults, dry-run paths and failure output that prints next steps.
   Five sequential fix-and-rerun cycles on this server each cost the owner a
   round trip; he considers that unacceptable.
3. **Diagnose from evidence, not pattern-matching.** Fetch the log
   (`fetch-logs.yml`) before proposing any fix. Three earlier "fixes" (Forge
   version, query/rcon, a supervisor-timeout theory) were wrong because the
   real cause was never read out of the log.
4. Never put the FTP password anywhere but repository secrets. Never publish
   the Star Wars repo (it carries third-party jars).
5. **THIS REPOSITORY IS PUBLIC** (read from the GitHub API 2026-12-24: private=false;
   tfgworkers is private). Any signed-in GitHub account can read every job log, step
   summary and artifact, and GitHub prints typed inputs into the log. So never print or
   upload a server file as it is when it may hold a password, a token or a network address
   (`server.properties`, configs, the raw `latest.log`: it holds players' addresses), and
   never type a secret into an input. Read the log with `server-log.yml`, settings with
   `server-settings.yml`. A region copy is public too for the day its artifact lives.

## Create Ultimate Selection 2 (2026-12-23): the installer is built, the server is not switched yet
The owner is replacing TFG with this pack (NeoForge 21.1.268, Minecraft 1.21.1). Read **docs/CUS2-PLAN.md**. Workflow `cus2-install.yml`
(modes build_only | check | install), code `scripts/build_cus2.py` (payload, no server contact), `scripts/cus2_gate.py` (is the server
switched?), `scripts/tfg_ftp.py` (FTP half, set per pack by env: WIPE_DIRS, FIXES, MARKER, REQUIRE_JAR, STRICT_WIPE; unset = TFG).
Tests: `test_build_cus2.py`, `test_cus2_gate.py`. **All FTP tests need `lftp` installed** (`apt-get install lftp`): without it
test_tfg_ftp.py shows 7 failures that say nothing about the code. While `.cus2-version` is on the server, `tfg-update.yml` refuses
unless `replace_cus2=true`.

## World datapacks and the safe server tools (2026-12-24, airbase terrain; run book: docs/airbase/RUNBOOK.md)
- `grassland-datapack.yml` ("World datapack"): modes check | upload | remove for ONE zip of `pack/datapacks/` in `world4/datapacks`.
  Inputs: `zip`, `expected_sha256` (must equal the repo file for `airbase_terrain.zip`), `also_remove` (one OLD zip, deleted only after the
  new one is read back), `confirm` = STOPPED for every writing mode ("Re-run jobs" is refused for them: start a new run). Code:
  `scripts/datapack_guard.py` (inputs, no server contact; a pack may hold only functions, structures and tags of its own namespace, so
  nothing can run before the typed command; `airport_to_grassland.zip` can be removed but not uploaded again) and
  `scripts/datapack_ftp.py` (decisions from `get` of the exact name, never from a listing; no folder created; no `put -c`; an upload is
  refused when level-name is not world4 or another known pack defines the same function names).
- `scripts/ftp_exact.py` is the one way these small tools touch the server: "not on the server" only for this server's own words about
  exactly that path (`550 path does not exists (<path>)`), every upload read back and compared, every session and every run with a time
  limit (a silent FTP server kept one lftp `cd` busy for ten minutes). `tfg_ftp.py` (pack updaters) keeps its older, looser test.
- **Never print `server.properties`** (the panel writes rcon.password into it). `server-settings.yml` ("Server settings (safe read)",
  `scripts/props_keys.py`) prints fourteen allowlisted keys and nothing else. `server-file.yml` (`scripts/server_file.py`) refuses get, put
  and delete for that file; `append` sets a key without printing the file, reads it back, and puts the old one back when that fails.
- **Read the server's log with `server-log.yml`** ("Server log (safe read)", `scripts/server_log.py`): the lines that matter, no network
  addresses, plus the names of the older logs. The game begins a new `latest.log` at every start and at midnight: look at the first time
  stamp before concluding that something did not happen.
- A new zip in `world4/datapacks` is enabled by the game at the next server start (log: `Found new data pack file/<zip>, loading it
  automatically`); it does nothing until an op types its `/function ...:start`. Sources and the full sequence: the run book.
- **`base-kit.yml` ("Base kit", `scripts/base_kit.py`, docs/airbase/BASE-KIT.md)**: check | upload | undo for a whole kit in one run: a style
  pack folder, data packs, one KubeJS script, single values in TOML files and the resource pack keys of `server.properties`. It obeys
  `pack/basekit/manifest.json` and nothing else. Files come in with `python3 scripts/base_kit.py add ...`; after a change by hand in
  `pack/basekit/kit.json` or in a file of the kit: `python3 scripts/base_kit.py manifest` (`test_base_kit.py` notices when that was forgotten).
- Tests: `test_ftp_exact.py`, `test_datapack_guard.py`, `test_datapack_ftp.py`, `test_props_keys.py`, `test_server_log.py`,
  `test_server_file.py`, `test_workflows.py` (they need lftp), `test_runbook.py`: the run book is closed (the airbase was built on 24 December),
  but it has to go on fitting the committed `airbase_terrain.zip` (sha256, every message the pack can print).

## Factory, power station, elevators, turbolift, 25 December 2026
On the server since 8:01 AM Pacific (third upload of the day, main 57dc8e4, read back identical; the factory went up at 6:12 AM); nobody has typed their lines yet. Every pack is written by a generator out of small lists in this repository; **never edit the zips**. The test of each one rebuilds the
exact bytes and plays a part of it offline (needs `numpy`, no server). What stands where, commands, messages, numbers, what is known and open, how to change and test it: the documents.

| what | generator | test | document |
|---|---|---|---|
| underground factory, its elevator, storage line, line to the fuel towers | `scripts/factory/` | `test_factory_pack.py` | `docs/airbase/FACTORY.md` |
| power station with two more elevators | `scripts/power/` (elevators: `scripts/factory/lifts.py`) | `test_power_pack.py` | `docs/airbase/POWER.md` |
| turbolift, ten cabins | `scripts/turbolift/` | `test_turbolift_pack.py` | `docs/airbase/TURBOLIFT.md` |
| shared: the old land without a copy of the world, the small model of the game | `scripts/groundpack/` | by the tests above | first lines of each file |
| release test on the lab farm before an upload: freeze, send, judge | `scripts/release_round/round.py` | `test_release_round.py` | its first lines |

- Lines after an upload, in this order: `fuel:start`, `fuel:dock`, `oil:start`, `factory:start`, `power:start`, `turbolift:start` last; then `/save-all flush`. The kit's `oil_start.js` hangs the cabins of all elevators on their ropes: it goes up together with the packs (its source: `scripts/factory/oil_start.js`).
- After every `factory:undo`: `power:start` and `turbolift:start` once each (tested on the farm). The first sets the two cables again that station and factory share, the second takes the cabin "Factory" out of the rock. Every start line typed again also repairs what somebody has broken.
- Public repository: `oldland.json` holds only the places that a generator reads, never more of the owner's world. `scripts/factory/factory.json` is the source of the factory's halls; the design that the owner had sent is not here and does not belong here.

## MineColonies style pack "US Military Base" (2026-12-24): version 5 on the server since 2026-12-25, 1:31 AM Pacific
The owner's own design, 342 blueprints. Source `pack/us-military-base/` (read its `CLAUDE.md` before any change: scripts only, never a
`.blueprint` by hand), plan and status `docs/MINECOLONIES-PACK.md`, what was tested `docs/minecolonies/LAB.md`. It goes up with the base kit
(`docs/airbase/BASE-KIT.md`). **Whoever changes the pack:** raise `VERSION` in `src/pack.py`, run `src/pack.py`, then
`python3 scripts/base_kit.py manifest`, all in one commit; otherwise the kit refuses to run.
**The two storage add-on mods** (couriers use Refined Storage; owner 2026-12-24: yes, "Today, with the base"): `docs/minecolonies/ADDONS.md`. Workflow
**`colony-addons.yml`** (`check` | `upload` | `undo`, server STOPPED for the last two; rules in `scripts/colony_addons.py`, tests `test_colony_addons.py`). Exactly
Compatibility 3.60 and Tweaks 3.33, on the server (since 2026-12-24, 12:05 PM Pacific) AND on every player's PC. `cus2-install.yml` empties `mods/`: upload them again before the first start.

## Failsafes of the TFG auto-update (2026-11-29; owner turned the schedule back on 11-28 and said "please enable/write failsafes")
All in `.github/workflows/tfg-update.yml` + `scripts/tfg_ftp.py` (new subcommands), `scripts/old_pack.py`, `scripts/crew_gate.py`,
`scripts/crew_api_check.py` (vendored copy of tfgworkers `lab/api_check.py`). Tests: `python3 scripts/test_failsafes.py` (needs lftp).
1. **Stage + verify before delete.** Serverpack size must equal the release asset size (`asset_size.txt` -> build_pack), every staged
   file's size+sha256 goes to `stage-manifest.json` (`stagemanifest`) and is re-checked right before the wipe (`stagecheck`, also: a
   TerraFirmaGreg-Core jar in mods/, >= MIN_STAGED_FILES). Any failure before the wipe = nothing on the server changes.
2. **Backup + automatic rollback.** `old_pack.py` rebuilds the INSTALLED pack from the server's `.tfg-version` (`<tag>` = plain TFG,
   `<tag>+cf<n>` = TFG + the additions lock with additions_version n from git history, checkout fetch-depth 0) into `old/stage`.
   `backup` (read-only) lists the server's mods/ with sizes, `find -l` manifests of the other pack folders, mirrors config/ (the server's
   own, runtime-edited copy; used only if every listed file came down with its size), copies any server jar the rebuilt pack lacks
   (<= 600 MB), and builds `rollback-stage/` = the server's mods/ exactly + old pack + server config; `rollback.json` says ready/why.
   Only names/sizes are published (artifact `server-manifest-<run>`); file contents stay on the runner (configs hold tokens).
   After the wipe, if upload/fixes/put-back/verify fail, `rollback` = wipe -> upload rollback-stage -> fixes -> put back crew files ->
   verify. The marker is never changed by a failed run, so it still names the old pack.
3. **Post-install verify** (`verify`, before the marker): mods/ read back = staged jars + kept files (crew jar) with exact sizes; a jar
   that is not in the pack is deleted once and re-listed; every staged top-level entry of config/kubejs/defaultconfigs/... exists.
   Mismatch -> rollback. A dry run prints the comparison against the NEW pack (differences expected) and passes.
4. **Crew jar gate** (`crew_gate.py`): the crew jar saved from the server vs the TFC bundled in the NEW pack's TerraFirmaGreg-Core
   (META-INF/jarjar). Schedule: MISSING / no crew jar / cannot check = no install. Manual run: warning only.
5. **Time guard** (`timeguard`, Pacific time with DST, restarts 4 AM / 4 PM PT): a scheduled run does not start within 90 min before
   or 30 min after a restart, and does not wipe with < 120 min left (install + full rollback). NOTE: GitHub fires the 09:17 UTC cron
   hours late (runs 87-94 started 16:48-21:27 UTC). Manual runs are not time-guarded.
6. **Loud failure:** concurrency group `tfg-update`; on any failure a step-summary table + issue `TFG auto-update failed <date>`
   (comment if it exists) saying whether the server was untouched, rolled back, or is PARTIAL.
7. **Auto-refreeze:** a failed scheduled run writes `off` to `.github/TFG_AUTO_UPDATE` (commit `[skip ci]` to main).
Also: a scheduled run refuses without a ready rollback. The refresh_mods review-branch rule is unchanged (schedule never refreshes).
`FAILSAFES_READY` in the Freeze gate step holds the schedule until the failsafes were dry-run on the real server.
**Dry run 46221251375 (2026-11-29 03:38-03:45 UTC, green):** server marker `0.13.17` (plain TFG), newest = `0.13.19+cf2`
(TFG 0.13.19 = TerraFirmaGreg-Core 0.9.36, + the 31 Crownfall mods for the FIRST time); rollback ready (old 0.13.17 rebuilt, all 216
server jars matched by name+size, server config/ copied, 581 files); crew jar `tfgcrew-1.20.1-0.2.0.jar` (845,904 bytes) vs Core 0.9.36:
OK, 0 missing (also tfgworkers api-check run 46221253788 on main's jar: 0 missing); stage check 4,302 files; dry verify lists the
expected 0.13.17 -> 0.13.19 differences. FAILSAFES_READY = yes after it. Backup step ~4.5 min (config mirror).

## Current state (2026-10-30): the pack is "TFG Crownfall" (TFG + Crownfall mods); updater still frozen
Owner 2026-10-29 22:45 PT: "Add the crownfall mods and TFG into a new pack and configure the autoupdater using that pack."
Running notes (what is verified, what is next, exact commands): **docs/CROWNFALL-PACK.md**.
- **Pack = TFG's serverpack + `pack/crownfall/additions.json` mods (side both|server) + `pack/crownfall/overrides/`.** Built by
  `scripts/build_pack.py` (tests: `python3 scripts/test_build_pack.py`). The lock (`additions.json`) is written by the mod-list work
  (branch feat/crownfall-lock); every jar is downloaded from its `url` and checked against `size` + `sha1` (REFUSED on mismatch), two jars
  of one mod id or a missing mandatory dependency of an added mod are refused, all BEFORE the first FTP step.
- **Marker / pack version = `<tfg tag>+cf<additions_version>`** (e.g. `0.13.17+cf1`) in `.tfg-version` (same file as before). A change
  of EITHER the TFG release or `additions_version` installs. `pack=tfg` (fall-back) writes the plain tag, so switching packs reinstalls.
- **Inputs of `tfg-update.yml`:** `dry_run`, `version_match` (TFG tag, no leading v), `force`, `wipe_world`, plus NEW `pack` =
  crownfall (default) | tfg and `refresh_mods` (default true; manual runs of the crownfall pack only): `scripts/refresh_additions.py` looks
  for newer Forge 1.20.1 Modrinth files (CurseForge-id mods stay pinned unless `pack/crownfall/cf-updates.json` gives a newer file).
- **Refresh gate (a refreshed mod must pass the boot test before players see it).** If the refresh CHANGES the lock, the run pushes the
  refreshed `additions.json` to a NEW branch `pack-refresh/<UTC date>-<run id>` (never main), prints the branch name and STOPS before any
  server step (not even an FTP read). The install only ever uses the lock on the dispatched ref (main). Flow: lead lab-tests that branch's
  lock, merges it to main, then runs "TFG auto-update" again (refresh_mods=false, or true: an unchanged lock goes straight through).
  There is no path that installs a refresh from the run that found it, and nothing commits to main from the workflow. A dry run only
  reports the change (pushes nothing) and rehearses on the refreshed lock.
- **Fall back to plain TFG:** run "TFG auto-update" with `pack=tfg` (and `refresh_mods=false`). It wipes the same folders and installs the
  TFG serverpack; folders that only the Crownfall overrides brought (see `wipe-extra.txt` in the run's earlier log) are not known to it
  and stay until removed by hand.
- **Wipe list** = `mods config kubejs defaultconfigs scripts tacz patchouli_books` + any other top-level folder the overrides bring
  (`wipe-extra.txt`, validated: never `world*`, `logs`, `crash-reports`, `libraries`, `backups`, `minecolonies`, `DiscordIntegration-Data`,
  hidden or nested names; a bad name aborts before any delete). **MineColonies colony data is in `<world>/minecolonies/`** (colonies.dat,
  per-dimension colony<N>.dat, backups; ldtteam/minecolonies `BackUpHelper`, `LevelResource.ROOT`), i.e. inside `world/`: it survives every
  run except `wipe_world=true`, which now prints that warning.
- **Client:** workflow `pack-release.yml` (manual; `tfg_version` latest|tag, `dry_run`) builds TFG's `-curseforge.zip` with manifest name
  "TFG Crownfall", version `<tfg>+cf<n>`, the CurseForge ids of the added mods (Modrinth-only mods as jars in `overrides/mods`) and the overrides,
  and attaches `TFG-Crownfall-<tfg>-cf<n>-client.zip` to release `crownfall-<tfg>+cf<n>` of this repo (public, so the download is public).
- **Verified TFG assets (0.13.17):** `TerraFirmaGreg-Modern-<ver>-serverpack.zip` (no root folder: mods/ config/ kubejs/ defaultconfigs/
  tacz/ ...) and `TerraFirmaGreg-Modern-<ver>-curseforge.zip` (manifest.json + overrides/). The release API 403s from the cloud sandbox;
  tags (`git ls-remote`) and `releases/download/...` URLs work.
- **Schedule ON since 2026-11-28** (`.github/TFG_AUTO_UPDATE` = on, owner) with the failsafes above. The refresh never runs on the schedule.

## Earlier state (2026-10-27): INCIDENT + updater frozen (v2 updater, still how the FTP half works)
- **Incident.** Unattended `tfg-update.yml` runs 40356210574 (10-26, ->0.13.16) and 40530320802 (10-27 15:22-15:57 UTC,
  0.13.15 -> 0.13.17) wiped `mods config ...`, then failed the upload step, so "Re-apply server fixes", "Put back the
  saved files" (crew mod + `config/tfgcrew-common.toml`) and the version marker were SKIPPED. Marker still says 0.13.15
  while the server holds a (nearly complete) 0.13.17 with no crew mod, no voicechat/modernfix/server.properties fixes.
- **Root cause (from the job logs).** `put -c` onto a remote file that already exists in full ends in
  `put: stage/x: file size increased during transfer` (xaeroworldmap/yet_another_config_lib failed on tries 2-3 only,
  after try 1 had uploaded them complete; tacz/* and five top-level files failed on try 1 because they were already
  there: tacz survived the wipe in both runs, README.md, server-icon.png, server_starter.conf, forge-auto-install.txt and
  DiscordIntegration-Data/Messages.toml are never wiped at all). **lftp's exit status is the status of the LAST command
  only**: the 10-27 chunk 0000 (five such errors, last put fine) reported "done (try 1)", chunk 0005 failed only because
  its last file (tacz/ulv_guns.zip) was one of them. So most of the pack did upload; the five top-level files were never
  refreshed; and a resume onto a SMALLER stale file would have silently appended (corrupted) data. The wipe step
  (`|| true`, no output) took 11 min and was never checked.
- **Fix (v2 updater).** All FTP logic is `scripts/tfg_ftp.py` (tests: `python3 scripts/test_tfg_ftp.py`, real lftp
  against a temp dir with the incident's failures injected). Upload = `rm -f` exact name + PLAIN `put` (never `-c`);
  failures read from lftp's own `put:` lines, retried per file x3, a failed chunk no longer stops the run; read-back
  verify of a sample. Wipe is verified (listing, else get-probes) and retried x3, leftovers are a warning. Fixes, crew-mod
  put-back run after ANY upload outcome (`if: always()`); the version marker is written only if upload AND fixes
  succeeded. A transient FTP error is never read as "file absent" (version marker, keep files, server.properties).
  A keep-file that is not on the server is only a warning. `concurrency` group stops two runs overlapping.
- **FROZEN.** The daily schedule skips unless `.github/TFG_AUTO_UPDATE` says `on` (default `off`): the crew mod is pinned
  to a pack version (tfgworkers/CLAUDE.md). Manual "Run workflow" always works.
- **Inputs.** `dry_run=true` (read-only rehearsal: prints the plan, changes nothing), `version_match` (plain version =
  exact tag; TFG tags have no `v`: `0.13.17`; otherwise a regex), `force=true` (reinstall although the marker matches),
  `wipe_world`.
- **Owner decision 2026-10-27 16:25 PT: finish 0.13.17** (no rollback). Real run is dispatched by the lead after the
  owner stops the server; tfgworkers' deploy-gportal then puts the crew mod back (it is not on the server).
- Idea not built: upload to `*.new` folders and swap by rename (seconds of mixed state instead of ~40 min); needs a
  rename probe on G-Portal FTP first.

## Earlier state (2026-09-03)
- Server: `us2092751.g-portal.game`, game port **26305** (TCP; UDP shared with
  voice chat), rcon 26295, 14 GB RAM, Java 17, Forge **1.20.1-47.4.13**
  (pinned by TFG's pakku-lock; do not move it).
- Installed pack: **TFG Modern 0.13.9** from GitHub releases
  (`TerraFirmaGreg-Team/Modpack-Modern`, asset
  `TerraFirmaGreg-Modern-<ver>-serverpack.zip`). Marker file on the server:
  `.tfg-version`. Players install the matching
  `TerraFirmaGreg-Modern-<ver>-curseforge.zip` via the CurseForge app (Import).
- Last boot before the fix (log fetched 2026-09-03): the pack loads fully in
  ~150 s, then Simple Voice Chat fails to bind UDP 24454 ("Address already in
  use" - another tenant on the shared host) and shuts the server down. Fix
  applied and read back: `port=-1` in
  `config/voicechat/voicechat-server.properties` and `enable-query=false` in
  `server.properties`. **The boot after this fix has not been observed yet.**
  Next step: owner presses Start, then run `fetch-logs.yml` and confirm
  `Done (...)!` with no `Stopping server` after it.
- Open question: whether G-Portal forwards UDP on 26305 (needed for voice to
  actually connect). Server stability does not depend on it.

## Workflows (dispatch from Actions tab, or via the GitHub MCP
`actions_run_trigger` with ref=main; the cloud sandbox cannot reach FTP,
CurseForge, Modrinth or modrepo.de directly - GitHub Actions is the only plane)
- `pack-release.yml` - builds + publishes the Crownfall CLIENT zip (see Current state). `docs/CROWNFALL-PACK.md` has the commands.
- `tfg-update.yml` - FROZEN daily 09:17 UTC schedule (see Current state) + manual. Installs the pack chosen by `pack`
  (crownfall default = TFG + Crownfall mods, or plain tfg). Compares `.tfg-version` to the pack version of the
  newest non-prerelease TFG release (+ `+cf<additions_version>`); on change (or `force=true`) deletes ONLY
  `mods config kubejs defaultconfigs scripts tacz patchouli_books` (+ the overrides' own top-level folders), uploads the
  new pack (listing-free chunked lftp), then re-applies every fix below.
  Never touches the world unless `wipe_world=true` is passed by a human.
  Skips the pack's `server.properties`, `user_jvm_args.txt`, installers,
  launch scripts and `libraries/` (G-Portal owns the runtime).
  A full force reinstall takes ~25-45 min. FTP code: `scripts/tfg_ftp.py`.
- `server-file.yml` - `get` / `append` / `put` / `delete` one file.
  `append` is a SET: a `key=value` line replaces an existing line with that
  key; other lines are appended once. Use `\n` in `content` for several lines.
  Only `append` works for `server.properties` (RCON password): read it with `server-settings.yml`.
- `server-settings.yml` - read-only: fourteen harmless keys of `server.properties`.
- `server-log.yml` - read-only: the lines of `logs/latest.log` (or an older log) that matter, addresses hidden.
- `grassland-datapack.yml` - check / upload / remove one datapack zip in `world4/datapacks`.
- `base-kit.yml` - check / upload / undo the base kit (style pack, data packs, script, settings): docs/airbase/BASE-KIT.md.
- `fetch-logs.yml` - prints `logs/latest.log` tail (400 lines), newest crash
  report (addresses hidden), and a root `ls`. Job logs over ~70 KB come back as a file from the
  MCP tool; parse `logs_content` with python and grep for
  `ERROR|Exception|Stopping server|Done \(`.

## Crew mod survives updates (2026-10-13)
tfgworkers' crew mod lives in `mods/` and `config/`, which an update wipes. The updater saves every path in
`KEEP_FILES` (workflow env) plus the server's `.keep-files` (written by tfgworkers' deploy-gportal) before the wipe and
puts them back after, read back and compared. Until 2026-10-12 the version marker went up with `put -c`: the old
file ("0.13.9" + newline) was the same size as "0.13.10", the resume sent nothing, the marker never changed, and
EVERY daily run reinstalled 0.13.10 - deleting the crew mod each time. The marker is now a plain put, verified.

## Fixes the updater re-applies (all verified against primary sources)
| file | line | why |
|---|---|---|
| config/voicechat/voicechat-server.properties | `port=-1` | default UDP 24454 is taken on the host; bind failure shuts the server down |
| server.properties | `enable-query=false` | query binds UDP on the game port; the mod's own config says sharing it with voice "may crash the server" |
| server.properties | `enable-rcon=true` | harmless; panel injects rcon.port/password |
| server.properties | `level-type=tfc:overworld` | must exist before the first world generation |
| config/modernfix-mixins.properties | `mixin.perf.clear_mixin_classinfo=false` | Greate `whenItemHeld` InjectionError during ModernFix class-info clearing |
| eula.txt | `eula=true` | a fresh G-Portal install ships none; without it Java never launches |

## G-Portal facts (observed, not documentation)
- FTP: needs `set ftp:ssl-allow yes`; no NLST (lftp `mirror` and `ls`-based
  logic fail on some dirs - upload with generated `mkdir -pf` + `put -c`
  scripts fed on stdin, never `-f` after the host); no SITE CHMOD
  (`ftp:use-site-chmod no`); drops long sessions (chunk ~120 MB, retry x3).
- The panel rewrites `server.properties` on every start (injects server-ip,
  server-port, query.port, rcon.port, rcon.password) but preserves custom keys.
- Changing the Forge version on the Modification screen triggers a
  reinstall that WIPES the directory and, once, left the Forge runtime broken
  (Java never launched, `logs/` never created, Console blank, panel "Failed").
  **Verify Game Files** (Game server files page) repaired that without
  touching our files. **Wipe Server** is the day-one reset - avoid.
- "Restart for update" toggle on that page lets G-Portal move the Forge
  version on its own; owner was told to turn it OFF.
- Server root = FTP root. Forge runtime is outside the FTP-visible tree.
- Panel Console is blank whenever Java never launched; a blank console after
  Verify Game Files + Start means a G-Portal support ticket, not a file fix.

## Failure signatures -> meaning
- No `logs/` dir after Start: Java never launched -> Verify Game Files, then
  check `eula.txt` exists.
- `Done (...)` then `Stopping server` ~1 s later, no crash report: a mod
  called shutdown - grep the 30 lines before `Stopping server` (voicechat was
  the culprit; a new one would show there too).
- `InjectionError ... greate$whenItemHeld`: modernfix fix missing.
- `550 path does not exists` on `config/...`: the directory was wiped -
  run `tfg-update.yml` with `force=true`.

## What NOT to do
- Do not re-enable `enable-query=true` (undoes the voice fix).
- Do not set `wipe_world=true` unless a TFG release note requires it and the
  owner agreed.
- Do not create a `run-ops.yml` that executes arbitrary branch scripts with
  the FTP secrets - the safety classifier refuses to commit it twice; owner
  was given the YAML to add himself if he wants it.
- Do not ask the owner to merge PRs here; push to `main`.

## If the server still dies after the voicechat fix
Fetch the log, find the first ERROR before `Stopping server`, and fix THAT
file with `server-file.yml`. If Java does not launch at all after Verify Game
Files, send the owner this ticket text for G-Portal support:
"Forge 1.20.1-47.4.13 server never starts Java: Start shows Failed within
seconds, Console stays blank, no logs/ directory is created. Verify Game
Files and Wipe Server were tried. Please check the base Forge runtime
provisioning for this server."
