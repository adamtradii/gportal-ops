# CUS2: Create Ultimate Selection 2 on the G-Portal server

**Status 2026-12-23: the installer is built. The server has NOT been switched and nothing was uploaded.** The research below
the line was written for 12.0.0; where it differs, this part is right.

- **Primary source = the owner's server pack 13.9.0** (release `cus2-serverpack` of this repo, asset 930510212, 826,941,552 bytes,
  pinned by sha256 in `scripts/build_cus2.py`). It names Minecraft 1.21.1, **NeoForge 21.1.268**, Java 21. Its mods accept 21.1.248
  or newer. 336 jars, 334 go up (NeoAuth and AppleSkin are client-only), 1,293 files, 785 MB.
- **Fall-back = 12.0.0 from Modrinth** (`source=mrpack`, 317 jars, 756 MB). It names NeoForge 21.1.234, **but does not start on it**: its
  own JEI needs 21.1.238 or newer (local boot: "Mod jei requires neoforge 21.1.238 or above"). On 21.1.238 it starts.
- **Players need the client of the same version.** Modrinth has 12.0.0 at most (all 7 versions checked); where a 13.9.0 client comes
  from is OPEN (CurseForge answers 403 to us).

## Steps
1. Owner, G-Portal panel: Stop; pick Minecraft 1.21.1 + NeoForge 21.1.268 (this EMPTIES the server, the TFG world too); Java 21; Start
   once; wait for Done; Stop.
2. Actions -> "Install Create Ultimate Selection 2" -> mode `check` (read-only). Green = ready. Red = the summary says what to do.
3. Same workflow, mode `install`, confirm `INSTALL`, wipe_world `true` (first install only: the empty first start made a world without
   the pack's mods).
4. Only when the world already has the two storage add-on mods (`docs/minecolonies/ADDONS.md`): the install emptied `mods/`, so run "Colony add-on mods",
   mode `upload`, now. A start without them deletes their blocks.
5. Owner: Start. Then run "Fetch server logs" and look for `Done (`.

Modes, inputs and what is refused: the header of `.github/workflows/cus2-install.yml`. The proof that the server is switched is the
`ModLauncher running: args [... --fml.neoForgeVersion, 21.1.x ... --fml.mcVersion, 1.21.1 ...]` line in `logs/latest.log`
(`scripts/cus2_gate.py`). Marker: `.cus2-version` (`13.9.0 INSTALLING` while an install runs). While it is there `tfg-update.yml` refuses
to install TFG unless `replace_cus2=true`.

NeoAuth only adds a "log in again" button to the client's multiplayer screen (README: "client-side only"; server mixin list empty; the
constructor does nothing on a dedicated server). It does not change server logins: with `online-mode=true` Microsoft accounts join as usual.
There is no voice chat mod in either version, so no voice port fix.

---

# Research notes (12.0.0): CUS2 (Create Ultimate Selection 2 - Create Aeronautics) plan (research 2026-12-23, local, not committed)

Scratch data: /tmp/claude-0/s/964308353904/scratchpad/cus2/ (vers.json, pack/cus2.mrpack, pack/x/modrinth.index.json, nf/, *.html)

## 1. The pack (read from the mrpack itself)
- Modrinth project utInyO11, slug create-ultimate-selection-2, side server=required client=required, 1.21.1 neoforge only.
- Newest release: **12.0.0** (version id KoJnR6KZ, 2026-09-19). Older: 11.6.0, 10.1.0, 8.6.0, 8.0.0, 6.2.0 (all release). Only ONE file per version: the .mrpack (235,283,775 bytes; sha512 matched the API hash).
- modrinth.index.json dependencies: **minecraft 1.21.1, neoforge 21.1.234** (installer exists on maven.neoforged.net: neoforge-21.1.234-installer.jar, 6.97 MB, version.json id neoforge-21.1.234 inheritsFrom 1.21.1).
- Index has 298 files, all from cdn.modrinth.com, every one has sha1 + sha512 + fileSize:
  - 274 mods: **235 server-capable (env.server required), 39 client-only (env.server unsupported)**
  - 24 resourcepacks/shaderpacks (19 + 5), env.server required but client things: do NOT install on the server.
- Server mods from the index: 235 jars, 502.0 MB (largest: L_Ender's Cataclysm 1.21.1-3.32). 
- **overrides/mods/ holds 84 more jars (229 MB, bundled in the pack, not in the index)**, e.g. minecolonies (78 MB), towntalk (52 MB), irons_spellbooks, biomesoplenty, structurize, refinedstorage, ftb-chunks/quests/teams/library, kubejs, kotlinforforge, sophisticated*, aeroworks, creatingspace. Read from each jar's mods.toml: all declare BOTH (or sides unset/library), none client-only. They all go on the server. NeoAuth-1.21.1-1.0.0.jar is among them (login/auth mod: check it does not block online-mode logins; UNVERIFIED).
- Server set total = 235 + 84 = **319 mod jars, about 731 MB** (502 + 229).
- Client-only (39): AdvancementPlaques, AmbientSounds, Auroras, BHMenu, BadOptimizations, BetterAdvancements, BetterF3, BetterThirdPerson, Controlling, ImmediatelyFast, JustEnoughResources, LegendaryTooltips, MouseTweaks, Prism, Searchables, athena, chat_heads, cherishedworlds, createbetterfps, defaultoptions, drippyloadingscreen (x2), entity_model_features, entity_texture_features, entityculling, fallingleaves, fast-ip-ping, fusion, iris, jmi, justzoom, notenoughanimations, particular, reeses-sodium-options, skinlayers3d, sodium, sodiumextras, sodiumoptionsapi, yeetusexperimentus. (Total 103 MB.)
- Overrides: only `overrides/` with config/ (18 MB, 544 entries, many .bak), kubejs/ (2.8 MB: assets, client_scripts, config, server_scripts, startup_scripts), mods/ (229 MB). No `server-overrides/`. No server.properties, no JVM args file in the pack. config/voicechat exists but no voicechat jar is in the pack, so the voicechat `port=-1` fix is not needed. Config has ftbchunks/ftbteams/aeroclaims/openpartiesandclaims files (claims exist; relevant if bots ever return, not for plain play).
- **No ready server pack**: the Modrinth page has one file per version (the mrpack), the description (BisectHosting promo, no server instructions), no source/issues/discord links, no gallery server file. Server install = we build it from the mrpack. (The BH "CF/" image paths hint the pack also exists on CurseForge, see 4.)

## 2. G-Portal (public wiki)
Verified from g-portal.com/wiki/en (reachable, 200):
- Wiki page "NeoForge" (/wiki/en/minecraft-neoforge/): Java 21 for MC 1.20.5 to 1.21.11 (so 1.21.1 needs Java 21; 26.1+ needs Java 25). Says GPORTAL offers NeoForge "as a one-click modpack ... pick the version from the modpack list in the web interface". Generic server route: run the NeoForge installer "Install server", accept eula, mods/ folder.
- Wiki "How do I upload a custom jar for Forge": panel basic settings has "Custom Jar", and the Java version "can be changed under the mod selection once you have selected a different Minecraft version". Wiki "How do mods work": stop the server, FTP into mods/, upload, restart; "after selecting the mod loader the server should be started once so folders such as mods are created".
- NOT verified (help.g-portal.com 403; panel screens are behind login, I could not see them): the exact panel menu names and whether a NeoForge 21.1.234 entry exists. Our own CLAUDE.md records: panel "Modification" screen; changing the Forge version there reinstalls and WIPES the directory (and once left the Java runtime broken; "Verify Game Files" on the Game server files page repaired it); the panel rewrites server.properties each start; "Restart for update" toggle off.

Owner click steps (steps marked [UNVERIFIED] are from our notes or wiki wording, not seen in the panel):
1. Tell us first. We make a safety copy of anything wanted (TFG world stays on the server dir; a switch WIPES the directory) - he must be fine losing the TFG world and files. [we cannot back up the TFC world over FTP quickly; his decision].
2. G-Portal web interface > pick the server > **Stop** it.
3. Open the **Modification** screen (modpack/loader selection) [name from our notes]. Choose Minecraft 1.21.1 with NeoForge; choose **NeoForge 21.1.234** if offered, otherwise the nearest 21.1.x (the pack needs 21.1.234; a different build is risky: UNVERIFIED which builds the panel lists). If only a "Custom Jar" route exists, we build/upload a NeoForge server (installer run on the Actions runner, upload libraries/ + run files) and he picks it under Custom Jar [UNVERIFIED].
4. Set **Java 21** under the mod selection / basic settings [wiki says changeable there; UNVERIFIED label]. RAM: this pack has no stated figure; the server has 16 GB; set max heap about 10-12 GB [our guess, not from the pack].
5. Save/confirm the reinstall (it wipes the directory), then **Start** once so the runtime creates mods/, eula.txt, server.properties; wait for the first "Done" or a crash, then **Stop**.
6. If Java never launches / blank console: **Verify Game Files** on the Game server files page (fixed this before), then Start again; else G-Portal support ticket.
7. Tell us "panel switched"; we run the install workflow (below), then he presses **Start**.

## 3. Install plan (nothing written yet)
Existing pieces that carry over: scripts/tfg_ftp.py `upload` (rm exact name + plain put, chunked, retry, read-back verify, never `put -c`), `wipe` (WIPE_DIRS limited to mods config kubejs defaultconfigs scripts tacz patchouli_books; CUS2 needs only mods config kubejs), `fixes`, `marker`, `backup`/`verify`/`rollback`, server-file.yml (get/append/put/delete one file), fetch-logs.yml.
Fixes list for CUS2 (FIXES in tfg_ftp.py is TFG-specific, must be switched by an env/pack arg):
- eula.txt `eula=true` keep. `server.properties`: `enable-query=false` keep (harmless). `enable-rcon=true` keep. DROP `level-type=tfc:overworld` (that would break the new world; leave default) and DROP modernfix + voicechat fixes (no such mods here; voicechat not in the pack). Add `online-mode=true`, `view-distance`/`simulation-distance` per taste.
- New code needed:
  1. `scripts/build_cus2.py` (like build_pack.py): fetch the mrpack from Modrinth (url from the version API; check the file hash sha512 cb09e831...), read modrinth.index.json, pick files with `path` under mods/ and env.server != unsupported (235), download each from its `downloads` url, REFUSE on size/sha1 mismatch (sha512 also present), take `overrides/` (config, kubejs, mods - 84 jars), drop `*.bak` optionally, skip resourcepacks/shaderpacks and client-only. Stage tree `stage/{mods,config,kubejs}` (about 731 MB, 319 jars). Check the dependencies pass: NeoForge 21.1.234 and MC 1.21.1 from index; fail if the panel's loader differs.
  2. `.github/workflows/cus2-install.yml` (new, dispatch only, runs on ubuntu-latest, inputs: dry_run, pack_version default newest, wipe_dirs yes/no): steps = build stage (above) -> `stagemanifest`/`stagecheck` -> backup listing (read-only) -> wipe mods/config/kubejs (the fresh panel install holds the loader's own files; do NOT wipe libraries, world, run scripts, user_jvm_args.txt) -> `upload` -> `fixes` -> `verify` (sizes) -> `marker` (.cus2-version = 12.0.0) -> summary. Concurrency group shared with tfg-update so nothing overlaps. Upload time estimate: 731 MB over FTP in about 120 MB chunks, likely 15-30 min based on the TFG runs.
  3. tfg_ftp.py: parametrize WIPE_DIRS / FIXES / marker name via env (default stays TFG so the old workflow is untouched); `PROTECTED_DIRS` stays.
  4. Optional later: a `cus2-update.yml` that compares `.cus2-version` with the newest Modrinth version (NOT scheduled; world is new and updates of a Create pack can break saves).
- TFG auto-update safety: `.github/TFG_AUTO_UPDATE` reads **off** (comment: "Owner 2026-12-18/19: stop all scheduled everything. Schedule OFF; manual runs still work.") but tfg-update.yml still contains `schedule: cron 17 9 * * *`, which skips while off; a MANUAL run of tfg-update.yml would still install TFG over the new pack (writes marker, wipes mods/config). To be safe, after the switch: add a guard to tfg-update.yml (refuse if `.cus2-version` exists on the server) or disable the workflow in the Actions tab. The crew side (tfgworkers deploy-gportal, TFG crew jar) is separate and must also not be run against the new pack.

## 4. Client
- Modrinth: the pack page https://modrinth.com/modpack/create-ultimate-selection-2 (200). In the Modrinth App: Browse > Modpacks > search "Create Ultimate Selection 2 - Create Aeronautics" > Install version 12.0.0 (it installs NeoForge 21.1.234 and Java via the app). Or download the .mrpack and Add instance > Import from file. Player RAM: set 6-8 GB for the instance [guess; the pack gives no figure]. Pack includes 5 shaderpacks (BSL, Complementary x2, MakeUp, photon) and 19 resource packs, so client install is large (~340 MB mods in index + 229 MB overrides).
- CurseForge: https://www.curseforge.com/minecraft/modpacks/create-ultimate-selection-2 returned 403 to us (blocked, not confirmed to exist); the BisectHosting image paths ("images/CF/Create_Ultimate_Selection_2") suggest a CurseForge listing exists but I could not confirm. Use the Modrinth app (works with the same pack; the CurseForge app cannot import .mrpack directly, Prism/ATLauncher/Modrinth App can).
- Version must match the server exactly (12.0.0). Client-only mods may stay; the 39 listed ones are not installed on the server.

## Blockers / unknowns
1. Panel menu names and whether NeoForge 21.1.234 (or a custom jar route) exists: needs the owner's screenshot or us building a custom server jar.
2. Switching wipes the server dir (TFG world, crew mod). Owner decision on keeping a world backup.
3. Heap/RAM and server performance unknown (319 mods incl. minecolonies, ars, irons spellbooks, creating space): set RAM high, watch first boot.
4. NeoAuth (in overrides) may need config for online-mode logins: read its config before first Start.
5. Whole-server: crew/orchestrator code is TFG 1.20.1 only; it will not run on this pack.
