# "Compatibility addon for MineColonies" + "Tweaks addon for MineColonies" on the CUS2 13.9.0 server

Round 1 (sections 1-9) was research only: no downloaded jar was executed (only unzipped, parsed and decompiled). Round 2 (section 10,
same day) booted the pair on a throwaway lab server with the full pack, round 3 (section 11) let a whole town of 151 colonists use a storage
network through it. Nothing was installed on the real server, and nothing outside `/tmp/claude-0/s/443615287592/scratchpad/mc/compat/` was modified. All times are UTC unless said otherwise.
Server facts used: Minecraft 1.21.1, NeoForge 21.1.268, `minecolonies-1.1.1368-1.21.1.jar`, `structurize-1.0.832-1.21.1.jar`,
`blockui-1.0.209-1.21.1.jar`, `domum-ornamentum-1.0.231-main.jar`, `multipiston-1.2.58-1.21.1.jar`, and (from
`/tmp/claude-0/s/443615287592/scratchpad/mc/jars/_listing.txt`) `refinedstorage-neoforge-2.0.9.jar`, `appliedenergistics2-19.2.20.jar`,
`create-1.21.1-6.0.10.jar`.

## 0. Verdict

1. **Do not take "the newest 1.21.1 file".** The newest files (Compatibility 3.63, Tweaks 3.37, both 2026-12-20) declare
   `minecolonies [1.1.1446-1.21.1-snapshot,)`. The server has 1.1.1368, so NeoForge refuses to load them (range evaluated with
   NeoForge's own Maven library: NOT satisfied).
2. **The files that fit MineColonies 1.1.1368 are exactly this pair** (the last builds compiled against 1.1.1368 / Structurize 1.0.832):

   | | Compatibility addon | Tweaks addon (mandatory companion) |
   |---|---|---|
   | file | `MineColonies_Compatibility-1.21.1-3.60.jar` | `MineColonies_Tweaks-1.21.1-3.33.jar` |
   | mod id / version | `minecolonies_compatibility` 3.60 | `minecolonies_tweaks` 3.33 |
   | CurseForge project / file id | 1006214 / 9255068 | 975812 / 8600087 |
   | uploaded | 2026-10-19 12:32:26Z | 2026-08-08 07:15:17Z |
   | size (bytes) | 1,511,130 | 793,271 |
   | sha1 | `31da491c423c1a47181906bd5f5463e7fc33cae0` | `1b65bef2848d6f13e8d785f34a76e4113284d08e` |
   | sha256 | `1ca9053f6c8a74b96fdc4b68ea9cc3a012d9f5abd133095b09e47b2503ff6e13` | `308947fa84cd555d409e539bfb363644a22199c59b2673c4b96a4a7bf56d4a17` |
   | md5 (= CDN ETag check) | `29d27eb1789910fb3fb734f2f8e15d4a` | `739e514406af45ecd87c8ae56bf85da8` |
   | file page | https://www.curseforge.com/minecraft/mc-mods/minecolonies-compatibility/files/9255068 | https://www.curseforge.com/minecraft/mc-mods/minecolonies-tweaks/files/8600087 |
   | direct URL used here | https://www.cursemaven.com/curse/maven/minecolonies-compatibility-1006214/9255068/minecolonies-compatibility-1006214-9255068.jar | https://www.cursemaven.com/curse/maven/minecolonies-tweaks-975812/8600087/minecolonies-tweaks-975812-8600087.jar |

   Both are typed "beta" on CurseForge. The newest files typed "release" (Compatibility 3.42, Tweaks 3.30) are older and wrong
   for 1.1.1368 (section 4.4).
3. Not on Modrinth. CurseForge only, source on GitHub (GPL-3.0).
4. Client and server both, identical versions (registries + a network channel versioned by the mod version).
5. Static checks of this pair against the server's real jars found no missing class, member or mixin target (section 4).
   Round 2 then **boot-tested** it: the full 13.9.0 pack plus this pair starts, runs at 20 TPS and stops cleanly (section 10).
   Round 3 **tested it at work** with Refined Storage: couriers fetch goods for a builder out of the network, the network crafts what is
   missing, and what the colony makes ends up in the network (section 11). The screens were then looked at in a real client with the colony mods and Refined Storage
   (what players have to know is in `ADDONS.md`). Still untested: AE2 and Create at work.
6. "Refined Storage crafting only works in Warehouses built after the mod is in": **confirmed in the author's wiki, in code and in a test**, with
   three corrections: it is *network crafting* (RS, AE2 and Create alike); plain item access through the link block works for
   existing Warehouses too; and one command gives an existing Warehouse the crafting as well (tested, section 11). **So the Warehouse may be built first.**
7. The crash of the Chef's cutting-board teaching screen (issue #208, fixed only in 3.61 which needs MineColonies >= 1.1.1411) does **not** hit this pack: tried in a
   real client with the pack's own versions (Polymorph 1.1.0, Farmer's Delight 1.3.4), the screen opens and teaches. It needs "Polymorph+", another mod.

## 1. Do the mods exist on Modrinth? No.

Lookups (all against `api.modrinth.com`, run 2026-12-24):

```
GET /v2/project/minecolonies-compatibility               -> HTTP 404
GET /v2/project/minecolonies_compatibility               -> HTTP 404
GET /v2/project/minecolonies-tweaks                      -> HTTP 404
GET /v2/project/minecolonies_tweaks                      -> HTTP 404
GET /v2/project/compatibility-addon-for-minecolonies     -> HTTP 404
GET /v2/project/tweaks-addon-for-minecolonies            -> HTTP 404
search 'Compatibility addon for MineColonies': total_hits=0
search 'Tweaks addon for MineColonies': total_hits=0
search 'minecolonies': total_hits=74  (all 74 read; no author giselle*/supernov*/steve_gall; the only titles with
   compat/tweak are Civillis Minecolonies Compatibility, Minecolonies/Farmer's Delight Compatibility Patch,
   Minecolonies Curios Compat, MineColonies and Epic Knights Compatibility Pack: different projects)
Modrinth user gisellevonbingen projects (4): just-enough-mekanism-multiblocks, more-mekanism-processing,
   ad-astra-giselle-addon, rs-crafting-monitor-in-grid
```

The slugs tried are guesses that returned 404; the conclusion rests on the title search and on the author's Modrinth account
(id `t8mZaJgJ`) not listing either mod. Saved: `mr_search_minecolonies_100.json`, `mr_user_giselle_projects.json`.

### What could be verified instead (CurseForge + GitHub)

`www.curseforge.com` answered HTTP 403 (Cloudflare challenge, tried once). Project data therefore comes from CFWidget
(`https://api.cfwidget.com/minecraft/mc-mods/<slug>`, a third-party mirror of the CurseForge API):

```
CFWidget compat: id=1006214 title='Compatibility addon for MineColonies'
   summary='Add compatibility contents between MineColonies and other mods.'
   created_at=2024-05-01T12:31:47.57Z downloads.total=3280429 license='' categories=['Utility & QoL', 'Addons']
   members=[('gisellevonbingen', 'Owner', 45101644)]
   files total=301, for 1.21.1=62; 1.21.1 by type: {'beta': 23, 'release': 39}
   newest 1.21.1 file typed "release": MineColonies_Compatibility-1.21.1-3.42.jar (2026-04-01, id 7856281)
CFWidget tweaks: id=975812 title='Tweaks addon for MineColonies'
   summary='Tweak your minecolonies experience. Custom Tools for citizen, more configuration etc...'
   created_at=2024-02-18T10:34:04.443Z downloads.total=3752288 license='' categories=['Utility & QoL', 'Addons']
   members=[('supernover0102', 'Owner', 102515781), ('gisellevonbingen', 'Owner', 45101644)]
   files total=205, for 1.21.1=36; 1.21.1 by type: {'beta': 7, 'release': 29}
   newest 1.21.1 file typed "release": MineColonies_Tweaks-1.21.1-3.30.jar (2026-05-15, id 8094330)
```

| field | Compatibility addon | Tweaks addon |
|---|---|---|
| CurseForge slug / id | `minecolonies-compatibility` / 1006214 | `minecolonies-tweaks` / 975812 |
| exact title | Compatibility addon for MineColonies | Tweaks addon for MineColonies |
| author | CurseForge owner gisellevonbingen; jar `authors="gisellevonbingen, supernova0102"` | CurseForge owners supernover0102 and gisellevonbingen; jar `authors="gisellevonbingen"` |
| licence | CFWidget field empty; jar `license="GPL 3.0"`; GitHub repo licence GPL-3.0 | same |
| side | CurseForge tags of file 9255068: `['Client', '1.21.1', 'NeoForge', 'Server']`; all jar dependencies `side="BOTH"` | file 8600087: same tags; same |
| source | https://github.com/gisellevonbingen-Minecraft/MineColonies_Compatibility (branch `1.21.1`) | https://github.com/gisellevonbingen-Minecraft/MineColonies_Tweaks (branch `1.21.1`) |
| mod id | `minecolonies_compatibility` | `minecolonies_tweaks` |

GitHub evidence (`gh api search/repositories`, `git ls-remote`, full clones in `src/`; both repositories have default branch
`1.19.2` and branches `1.19.2`, `1.20.1`, `1.21.1`):

```
gisellevonbingen-Minecraft/MineColonies_Compatibility | license=GPL-3.0 | stars=10 | open_issues=14 | pushed_at=2026-12-21T15:16:59Z
gisellevonbingen-Minecraft/MineColonies_Tweaks        | license=GPL-3.0 | stars=7  | open_issues=10 | pushed_at=2026-12-20T22:31:51Z
3013d16c87ff8c7231829200d4d63e461ac8205c	refs/heads/1.21.1      (Compatibility)
63981e298e8d35039e937751ec212679d7cf311c	refs/heads/1.21.1      (Tweaks)
```

The jar ties itself to those identifiers: `displayURL="https://legacy.curseforge.com/minecraft/mc-mods/minecolonies-compatibility"`,
`issueTrackerURL="https://github.com/gisellevonbingen-Minecraft/MineColonies_Compatibility/issues"` (same pattern in Tweaks).

Both CurseForge descriptions open with: "This mod is NOT OFFICIAL ADDON from MineColonies Team. If you use this mod, you should
CAN'T GET ANY SUPPORTS from MineColonies Team. DON'T SUBMIT ANY ISSUE to MineColonies Team if this mod installed."

## 2. Files for Minecraft 1.21.1 + NeoForge

Source: CFWidget file lists (`cfwidget_compat.json`, `cfwidget_tweaks.json`); every listed jar below was downloaded through
CurseMaven and its byte size equals CFWidget's `filesize`. Required-MineColonies column is read from each jar's own
`META-INF/neoforge.mods.toml` (`python3 -I scripts/deptable.py dl/*.jar`).

| file | CF file id | uploaded (UTC) | type | size | requires minecolonies | requires tweaks |
|---|---|---|---|---|---|---|
| MineColonies_Compatibility-1.21.1-3.63.jar | 10470386 | 2026-12-20 14:58:40 | beta | 1521095 | `[1.1.1446-1.21.1-snapshot,)` | `[3.37,)` |
| MineColonies_Compatibility-1.21.1-3.62.jar | 10082041 | 2026-12-06 10:28:56 | beta | 1518086 | `[1.1.1426-1.21.1-snapshot,)` | `[3.33,)` |
| MineColonies_Compatibility-1.21.1-3.61.jar | 9454723 | 2026-11-05 15:08:56 | beta | 1511324 | `[1.1.1411-1.21.1-snapshot,)` | `[3.33,)` |
| **MineColonies_Compatibility-1.21.1-3.60.jar** | **9255068** | 2026-10-19 12:32:26 | beta | 1511130 | `[1.1.1368-1.21.1-snapshot,)` | `[3.33,)` |
| MineColonies_Compatibility-1.21.1-3.59.jar | 9254871 | 2026-10-19 11:53:59 | beta | 1511119 | `[1.1.1368-1.21.1-snapshot,)` | `[3.33,)` |
| MineColonies_Compatibility-1.21.1-3.58.jar | 9099509 | 2026-10-08 15:19:21 | beta | 1508287 | `[1.1.1368-1.21.1-snapshot,)` | `[3.33,)` |
| MineColonies_Compatibility-1.21.1-3.57.jar | 8843817 | 2026-09-09 12:55:29 | beta | 1509995 | `[1.1.1368-1.21.1-snapshot,)` | `[3.33,)` |
| MineColonies_Compatibility-1.21.1-3.56.jar | 8640200 | 2026-08-13 13:39:59 | beta | 1509940 | `[1.1.1368-1.21.1-snapshot,)` | `[3.33,)` |
| MineColonies_Compatibility-1.21.1-3.55.jar | 8621088 | 2026-08-11 02:00:59 | beta | 1509802 | `[1.1.1368-1.21.1-snapshot,)` | `[3.33,)` |
| MineColonies_Compatibility-1.21.1-3.54.jar | 8600297 | 2026-08-08 08:21:54 | beta | 1506740 | `[1.1.1368-1.21.1-snapshot,)` | `[3.33,)` |
| MineColonies_Compatibility-1.21.1-3.53.jar | 8367517 | 2026-07-04 06:49:50 | beta | 1531820 | `[1.1.1333-1.21.1-snapshot,)` | `[3.31,)` |
| MineColonies_Compatibility-1.21.1-3.42.jar | 7856281 | 2026-04-01 | release | 1430280 | `[1.1.1285-1.21.1-snapshot,)` | `[3.28,)` |
| MineColonies_Tweaks-1.21.1-3.37.jar | 10468400 | 2026-12-20 13:30:38 | beta | 809419 | `[1.1.1446-1.21.1-snapshot,)` | - |
| MineColonies_Tweaks-1.21.1-3.36.jar | 9859177 | 2026-11-28 00:41:27 | beta | 796612 | `[1.1.1426-1.21.1-snapshot,)` | - |
| MineColonies_Tweaks-1.21.1-3.35.jar | 9826713 | 2026-11-26 12:50:54 | beta | 791792 | `[1.1.1426-1.21.1-snapshot,)` | - |
| MineColonies_Tweaks-1.21.1-3.34.jar | 9454104 | 2026-11-05 14:15:35 | beta | 793246 | `[1.1.1411-1.21.1-snapshot,)` | - |
| **MineColonies_Tweaks-1.21.1-3.33.jar** | **8600087** | 2026-08-08 07:15:17 | beta | 793271 | `[1.1.1368-1.21.1-snapshot,)` | - |
| MineColonies_Tweaks-1.21.1-3.32.jar | 8299715 | 2026-06-22 12:07:05 | beta | 793270 | `[1.1.1333-1.21.1-snapshot,)` | - |
| MineColonies_Tweaks-1.21.1-3.30.jar | 8094330 | 2026-05-15 | release | 805306 | `[1.1.1285-1.21.1-snapshot,)` | - |

How fast it moves: Compatibility shipped 10 builds for 1.21.1 between 2026-08-08 and 2026-12-20, Tweaks 5. The required
MineColonies floor moved three times in seven weeks (1411 on 11-05, 1426 on 11-26/12-06, 1446 on 12-20). The addon tracks
MineColonies snapshots; a pack pinned to 1.1.1368 has to stay pinned at 3.60 / 3.33.

### Newest files (not usable on this server)

```
MineColonies_Compatibility-1.21.1-3.63.jar  size 1521095  sha1 afc6d14f411e4c42fa4ec97b0f0e383751483e49
   sha256 2f3604dd63906d521439266b2a92e428e22f2a1df7245c295e296e843e325c54
   sha512 f7254b170b00178d42e7248bba4d9ef1e4d8f3818d6e1edc271946617e82f49baa9ee8019a27d3572d89a6db1c69f57d00c00820eb55fb745b01bf8a489db573
   https://www.curseforge.com/minecraft/mc-mods/minecolonies-compatibility/files/10470386
MineColonies_Tweaks-1.21.1-3.37.jar         size 809419   sha1 2ad9f4fbca8c3e53adba887baeedd6f8102ec26a
   sha256 b95a355a448bf8d17d6ff8b57f64eaf198bb349de7723a61d698a454dd179755
   sha512 9aaab766a822c788d8e63ada432b8bf80e47f511c70b783e43e0baad6733ac76b6e4114f3e6ac6bc66998d1b86d1072a911198879410795eaf6e771f88f1a0e4
   https://www.curseforge.com/minecraft/mc-mods/minecolonies-tweaks/files/10468400
```

### Recommended files: extra hashes and provenance

```
MineColonies_Compatibility-1.21.1-3.60.jar
   sha512 145ff1ea8a344fdbc43bad079ee36c7343a8902c50422825a00606292bf8bae75ebbd609103ac4a64a9a1fee1dd8a15d0f895efa820767f8f9e833c5072f628c
MineColonies_Tweaks-1.21.1-3.33.jar
   sha512 2f58628bbb57c8b79ff18587c22f1f3fd443d875f2674f34691b7b325730365984722ab511fbaeed3e10322b4537e9b317eeefa23c58d090aeb8045ab54e9a38
```

CurseForge's own published hashes could not be read (site 403, API needs a key). The hashes are computed locally from the bytes
CurseMaven served. Cross-check against the CDN object (`curl -s -L -m 60 -I <cursemaven url>`):

```
== MineColonies_Compatibility-1.21.1-3.60.jar
   content-length: 1511130
   etag: "56953ecc29f603da4b129ab46223ddf1-1"          last-modified: Mon, 19 Oct 2026 12:32:27 GMT
   local md5 29d27eb1789910fb3fb734f2f8e15d4a ; S3 one-part ETag computed from it: 56953ecc29f603da4b129ab46223ddf1-1   (match)
== MineColonies_Tweaks-1.21.1-3.33.jar
   content-length: 793271
   etag: "739e514406af45ecd87c8ae56bf85da8"            last-modified: Sat, 08 Aug 2026 07:15:19 GMT
   local md5 739e514406af45ecd87c8ae56bf85da8                                                              (match)
```

The object timestamps are 1-2 s after the CurseForge upload times, the sizes equal CFWidget's, the MD5s equal the CDN ETags.
All downloads are in `dl/` with `dl/SHA256SUMS` (28 entries, `sha256sum -c` all OK).

## 3. Declared dependencies (from the jars) against the server

`unzip -p dl/MineColonies_Compatibility-1.21.1-3.60.jar META-INF/neoforge.mods.toml`:

```
modLoader="javafml"   loaderVersion="[4,)"   license="GPL 3.0"
[[mixins]] config="minecolonies_compatibility.mixin.client.json"
[[mixins]] config="minecolonies_compatibility.mixin.common.json"
[[mods]] modId="minecolonies_compatibility" version="3.60" displayName="Compatibility addon for MineColonies"
dependency minecraft             type="required" versionRange="[1.21.1,)"                    side="BOTH"
dependency neoforge              type="required" versionRange="[21.1.194,)"                  side="BOTH"
dependency minecolonies          type="required" versionRange="[1.1.1368-1.21.1-snapshot,)"  ordering="AFTER" side="BOTH"
dependency minecolonies_tweaks   type="required" versionRange="[3.33,)"                      ordering="AFTER" side="BOTH"
dependency immersiveengineering  type="optional" versionRange="[0,)"                         ordering="BEFORE" side="BOTH"
```

`unzip -p dl/MineColonies_Tweaks-1.21.1-3.33.jar META-INF/neoforge.mods.toml`: same loader lines, mod `minecolonies_tweaks` 3.33,
dependencies `minecraft [1.21.1,)`, `neoforge [21.1.194,)`, `minecolonies [1.1.1368-1.21.1-snapshot,)` (all required, BOTH).

Neither jar declares structurize, blockui, domum_ornamentum, refinedstorage, ae2 or create. No jar-in-jar.

Range evaluation with the Maven classes NeoForge 21.1.268 ships (`maven-artifact-3.8.5.jar` + `commons-lang3-3.14.0.jar`, read from
an existing NeoForge library folder; program `scripts/java/RangeCheck.java`; output saved in `rangecheck_maven385.txt`):

```
[1.1.1368-1.21.1-snapshot,)        contains 1.1.1368-1.21.1            -> YES (satisfied)
[1.1.1411-1.21.1-snapshot,)        contains 1.1.1368-1.21.1            -> NO (not satisfied)
[1.1.1426-1.21.1-snapshot,)        contains 1.1.1368-1.21.1            -> NO (not satisfied)
[1.1.1446-1.21.1-snapshot,)        contains 1.1.1368-1.21.1            -> NO (not satisfied)
[3.33,)                            contains 3.33                       -> YES (satisfied)
[3.37,)                            contains 3.33                       -> NO (not satisfied)
[21.1.194,)                        contains 21.1.268                   -> YES (satisfied)
[1.21.1,)                          contains 1.21.1                     -> YES (satisfied)
[4,)                               contains 4.0.45                     -> YES (satisfied)
```

| dependency | declared by 3.60 / 3.33 | server has | result |
|---|---|---|---|
| minecraft | `[1.21.1,)` required | 1.21.1 | compatible |
| neoforge | `[21.1.194,)` required | 21.1.268 | compatible |
| javafml loader | `[4,)` | FML 4.0.45 (in NeoForge 21.1.268) | compatible |
| minecolonies | `[1.1.1368-1.21.1-snapshot,)` required | `1.1.1368-1.21.1` (jar's own mods.toml) | compatible, and it is the exact build both addons were compiled against |
| minecolonies_tweaks | `[3.33,)` required by Compatibility | 3.33 (to be added) | compatible; 3.34+ cannot be used (needs minecolonies >= 1.1.1411) |
| structurize | not declared; Tweaks uses 17 of its classes, Compatibility none; built against 1.0.832-1.21.1-snapshot (the floor MineColonies 1.1.1368 itself declares) | 1.0.832-1.21.1 | compatible (link check: all resolved) |
| blockui | not declared; Compatibility uses 15 of its classes, Tweaks 31; built against 1.0.199 (MineColonies 1.1.1368's own floor) | 1.0.209 | compatible (link check: all resolved; BlockUI mixins `ItemIcon`, `Pane`, `View` match) |
| domum_ornamentum | not declared; neither addon jar references any of its classes | 1.0.231 | no dependency |
| multipiston | not declared; neither addon jar references any of its classes | 1.2.58 | no dependency |
| refinedstorage | not declared, loaded if mod id `refinedstorage` is present; built against `refinedstorage-neoforge-2.0.0.jar` (CurseForge file 7039043) | 2.0.9 | compatible by static check; same generation |
| ae2 | not declared, loaded if `ae2` present; built against 19.2.16 | 19.2.20 | compatible by static check |
| create | not declared, loaded if `create` present; built against 6.0.8-169 | 6.0.10 | compatible by static check |
| immersiveengineering | optional `[0,)` | not in the pack | not applicable |
| newest 3.63 / 3.37 | `minecolonies [1.1.1446-1.21.1-snapshot,)` | 1.1.1368 | **incompatible** (will not load) |

Build inputs at the release commits (`git show ace57a9:gradle.properties`, `git show 33efa6f:gradle.properties`):

```
3.60: minecolonies_version=1.1.1368-1.21.1-snapshot structurize_version=1.0.832-1.21.1-snapshot blockui_version=1.0.199-1.21.1-snapshot
      domumornamentum_version=1.0.223-snapshot minecolonies_tweaks_version=3.33 refined_storage_file=7039043
      appliedenergistics2_version=19.2.16 create_version=6.0.8-169 jei_version=19.19.6.235 neoforge_api_version=21.1.247
3.33: minecolonies_version=1.1.1368-1.21.1-snapshot structurize_version=1.0.832-1.21.1-snapshot neoforge_api_version=21.1.200
```

### Refined Storage generation

The addon's RS module is enabled by `ModList.isLoaded("refinedstorage")` and uses `com.refinedmods.refinedstorage.api.*`,
`.common.*` and `com.refinedmods.refinedstorage.neoforge.api.RefinedStorageNeoForgeApi`: that is Refined Storage 2 (the 1.21.1
rewrite; Modrinth project `refined-storage`, id `KDvYkUg3`, lists source `https://github.com/refinedmods/refinedstorage2`), whose
mod id is `refinedstorage`. CFWidget for project 243076:
`MATCH 7039043 refinedstorage-neoforge-2.0.0.jar v2.0.0 release 2025-09-27`. The server's jar, fetched from Modrinth and matched by
name, size and sha1 (`refinedstorage-neoforge-2.0.9.jar`, 4,360,871 bytes, sha1 `59d8e734ccb6eaab4cdf04093c55872af7a3e23a`), declares
`modId='refinedstorage' version='2.0.9'`. Same generation on both sides; there is no `refinedstorage2` mod id involved.

## 4. Static compatibility checks (no code executed)

Tools written for this: `scripts/classfile.py` (class-file reader), `scripts/linkcheck.py` (every class/method/field reference of
the addon in given namespaces must exist in the library jars), `scripts/mixincheck.py` (every mixin target class, injector target
method, `@At` INVOKE/FIELD/NEW target, `@Shadow`, `@Accessor`, `@Invoker` must exist in the target class).

Library jars: the five MineColonies-family jars the server runs (`/tmp/claude-0/s/443615287592/scratchpad/mc/jars/`), plus the
server's exact versions of the other mods fetched from Modrinth (file name, byte size equal to the server listing, sha1 equal to
Modrinth's): `refinedstorage-neoforge-2.0.9.jar`, `appliedenergistics2-19.2.20.jar`, `create-1.21.1-6.0.10.jar`,
`jei-1.21.1-neoforge-19.76.1.484.jar`, `Jade-1.21.1-NeoForge-15.10.6.jar`, `FarmersDelight-1.21.1-1.3.4.jar`,
`ars_nouveau-1.21.1-5.14.0.jar`, `polymorph-neoforge-1.1.0+1.21.1.jar`, `curios-neoforge-9.5.1+1.21.1.jar` (in `dl/ref/`), plus
Mojang-named Minecraft 1.21.1 and NeoForge 21.1.268 jars read from an existing NeoForge library folder.

### 4.1 Linkage

```
LINK CHECK FINAL Compat 3.60 vs all server-side jars obtained
  subject classes checked: 627   library classes indexed: 30109
  class references in namespaces : 6182, resolved 6174, MISSING 4 distinct classes
  member references in namespaces: 4318, resolved 4302, MISSING 0, UNKNOWN 9
  MISSING_CLASS: net/minecraft/client/gui/components/ImageButton, .../WidgetSprites, .../events/GuiEventListener,
                 net/minecraft/client/renderer/Rect2i      (vanilla client classes, not present in server-side jars)
LINK CHECK FINAL Tweaks 3.33 vs MineColonies family, JEI, Curios, Minecraft 1.21.1 + NeoForge 21.1.268
  class references in namespaces : 2198, resolved 2194, MISSING 4 distinct classes
  member references in namespaces: 1999, resolved 1990, MISSING 0, UNKNOWN 6
  MISSING_CLASS: net/minecraft/client/StringSplitter, .../gui/components/events/GuiEventListener,
                 net/minecraft/client/renderer/MultiBufferSource, .../texture/OverlayTexture   (same reason)
```

The reference counts are per use; MISSING/UNKNOWN count distinct names. "UNKNOWN" entries are methods inherited from classes
outside the jars given: JDK classes (`Object.equals`, `Enum.ordinal`, `AbstractList.iterator`) and, once in Tweaks, NeoForge's
event-bus library (`LivingChangeTargetEvent.setCanceled`).
Namespaces checked: `com/minecolonies`, `com/ldtteam`, `steve_gall/minecolonies_tweaks`, `com/refinedmods`, `appeng`,
`com/simibubi/create`, `net/createmod`, `com/tterrag/registrate`, `dev/engine_room`, `mezz/jei`, `snownee/jade`,
`vectorwing/farmersdelight`, `com/hollingsworth`, `com/illusivesoulworks`, `top/theillusivec4`, `net/neoforged/neoforge`,
`net/minecraft`. Tool sanity check: Immersive Engineering (not in the pack, not supplied) is reported as 20 missing classes.
Full outputs: `linkcheck_compat360_full.txt`, `linkcheck_tweaks333_full.txt`, `linkcheck_compat360_optional.txt`.

### 4.2 Mixins

Both mods ship two mixin configs with `"required": true` and `"injectors": {"defaultRequire": 1}` (an injector that finds no
target is a hard crash when the target class loads). The refmap named in the configs is not in the jars (names are used as written).

```
MIXIN CHECK  mod=MineColonies_Compatibility-1.21.1-3.60.jar
TOTALS: at not statically checked=1; mixins OK=39; mixins SKIP=6; ok accessor=12; ok injector=57; ok invoker=3;
        ok shadow field=16; ok shadow method=5; skipped target (class not in the jars given)=6; target classes found=39
MIXIN CHECK  mod=MineColonies_Tweaks-1.21.1-3.33.jar
TOTALS: mixins OK=72; ok accessor=9; ok injector=103; ok invoker=4; ok shadow field=53; ok shadow method=11; target classes found=83
```

The 6 skipped Compatibility mixins target mods that are not in the pack (Butchercraft x2, Cobblemon, Oreberries Replanted,
Reliquary x2); all are `@Pseudo`, Mixin skips them. The one unchecked `@At` is a `@ModifyVariable ... STORE` in
`EntityAIWorkFarmerMixin` (target method `getSurfacePos(BlockPos, Integer)` exists).

Compatibility 3.60 mixin targets (all found in the server's jars):

| config | mixin -> target |
|---|---|
| common, Minecraft | AbstractArrowAccessor, BlockBehaviourMixin, CropBlockAccessor, ItemStackMixin, SmithingTransformRecipeAccessor, SmithingTrimRecipeAccessor, StemBlockAccessor |
| common, MineColonies | AbstractBuildingGuards, AbstractEntityAIBasic, AbstractEntityAICrafting (accessor + mixin), AbstractEntityAIFight, AbstractEntityAIHerder, **AbstractWarehouseRequestResolver**, AnimalHerdingModule, AttackMoveAI, **BuildingEntry**, CompatibilityManager, ContainerCrafting, EntityAIWorkBlacksmith, **EntityAIWorkDeliveryman**, EntityAIWorkFarmer, EquipmentTypeEntry, GenericRecipeCategory, PrivateCraftingTeachingTransferHandler, PrivateWorkerCraftingRequestResolver, RecipeStorage, **TileEntityWareHouse**, TinkersToolHelper |
| common, other mods | `appeng/blockentity/networking/CableBusBlockEntity` (AE2 19.2.20: `onChunkUnloaded()V` found), `com/refinedmods/refinedstorage/api/network/impl/autocrafting/AutocraftingNetworkComponentImpl` (RS 2.0.9: private field `providerByTaskId Ljava/util/Map;` found) |
| client | own `TeachRecipeScreen`; MineColonies `AbstractModuleWindow`, `SettingsModuleView`, `SettingsModuleWindow$1`, `WindowCrafting`, `WindowListRecipes$1`, `WindowListRecipes`; BlockUI `ItemIcon` |

Warehouse-related lines from `mixincheck_compat360.txt`:

```
[mixins] minecolonies.AbstractWarehouseRequestResolverMixin   OK
    target com/minecolonies/core/colony/requestsystem/resolvers/core/AbstractWarehouseRequestResolver : found in minecolonies-1.1.1368-1.21.1.jar
      @Shadow method getWarehouseInternalCount(...BuildingWareHouse;...IRequest;)I : ok
      @WrapOperation canResolveRequest_getWarehouseInternalCount -> canResolveRequest(...)Z [INVOKE getWarehouseInternalCount : 2 matches] : ok
      @WrapOperation attemptResolveRequest_getMatchingItemStacksInWarehouse -> attemptResolveRequest(...) [INVOKE getMatchingItemStacksInWarehouse : 1 match] : ok
      @WrapOperation getFollowupRequestForCompletion_getMatchingItemStacksInWarehouse -> getFollowupRequestForCompletion(...) [... : 1 match] : ok
[mixins] minecolonies.TileEntityWareHouseMixin                OK
      @Inject hasMatchingItemStackInWarehouse -> hasMatchingItemStackInWarehouse(Lnet/minecraft/world/item/ItemStack;IZZI)Z [TAIL] : ok
      @Inject dumpInventoryIntoWareHouse -> dumpInventoryIntoWareHouse(Lcom/minecolonies/api/inventory/InventoryCitizen;)V [HEAD] : ok
[mixins] minecolonies.EntityAIWorkDeliverymanMixin            OK
      @Shadow method getAndCheckWareHouse()Lcom/minecolonies/api/colony/buildings/workerbuildings/IWareHouse; : ok
      @Inject gatherIfInTileEntity -> gatherIfInTileEntity(...BlockEntity;...ItemStack;)Z [TAIL] : ok
[mixins] minecolonies.BuildingEntryMixin                      OK
      @Inject produceBuilding -> produceBuilding(...BlockPos;...IColony;)...IBuilding; [TAIL] : ok
```

Tweaks 3.33 has 19 client and 53 common mixins (Minecraft `ChunkGenerator`, `Screen`, `AbstractContainerScreen`; MineColonies
buildings, AI, research, crops, racks, colony, citizens; BlockUI `Pane`, `View`). Full list with every injector in
`mixincheck_tweaks333.txt`.

### 4.3 Which optional modules switch on in this pack

`ModuleManager` in 3.60 registers modules by mod id (no version check): minecraft, ae2, aether, ars_nouveau, atmospheric, cobblemon,
create, croptopia, culturaldelights, dynamictrees, musketmod, farmersdelight, butchercraft, fruitsdelight, immersiveengineering,
jade, meadow, vinery, neapolitan, oreberriesreplanted, pamhc2trees, polymorph, refinedstorage, regions_unexplored, reliquary,
scguns, silentgear, tacz, undergarden. Matching these against the 336 jar names of the server listing (`server_enabled_jars.txt`): **ae2, ars_nouveau,
create, farmersdelight, jade, polymorph, refinedstorage** are present (plus JEI plugin code; Curios for Tweaks). All seven were
included in the link check above. The match is by jar file name, not by reading each pack jar's mod id.

### 4.4 Controls (what the checks do and do not prove)

* Real negative control: the newest file typed "release", Tweaks 3.30, against MineColonies 1.1.1368:
  ```
  [mixins] minecolonies.FoodUtilsMixin                          FAIL
      @Redirect hasBestOptionInInv2 -> hasBestOptionInInv(...)Z [INVOKE ...ItemStorage;getItem()... ordinal=2 : 2 matches  <-- FAIL]
      @Redirect checkForFoodInBuilding2 -> checkForFoodInBuilding(...) [INVOKE ...ItemStorage;getItem()... ordinal=2 : 2 matches  <-- FAIL]
  [client] minecolonies.RestaurantMenuModuleWindow2Mixin        FAIL   (@Redirect ... ordinal=1 : 0 matches)
  ```
  This agrees with Tweaks issue #97 ("Minecolonies-1.1.1368 Crash with Latest Version Tweaks Addon 1-3.30"). (A third FAIL line
  in that file, `AbstractWindowSkeletonsMixin`, is an artifact: its target is a class of Tweaks 3.30 itself, which was not on the
  library list.) Compatibility 3.42 has four mixins whose target classes (`EntityAIKnight`, `EntityAIRanger`, `KnightCombatAI`,
  `RangerCombatAI`) do not exist in 1.1.1368; Mixin skips such mixins with a warning, so those guard features would silently not
  work. So "pick the latest *release*" is wrong too: the lower-bound-only ranges of 3.42 / 3.30 (`[1.1.1285-1.21.1-snapshot,)`)
  let them start on 1.1.1368, and Tweaks 3.30 then crashes.
* The newest 3.63 / 3.37 pass the same static checks against 1.1.1368 (`mixincheck_compat363_vs_mc1368.txt`,
  `mixincheck_tweaks337_vs_mc1368.txt`). What stops them is the declared range, which NeoForge enforces before any class loads.
  Editing a jar's metadata to get around that was not considered.
* A static pass is not a boot test. Runtime behaviour, mod interactions and the client half were not exercised.

## 5. What the addon adds

No new MineColonies hut or building. No `blueprints/` folder, no `.blueprint` or `.nbt` file in either jar
(`find x/MineColonies_Compatibility-1.21.1-3.60 x/MineColonies_Tweaks-1.21.1-3.33 \( -iname '*.blueprint' -o -iname '*.nbt' -o -ipath '*blueprints*' -o -ipath '*schematic*' \)` -> no output).

Registry names in Compatibility 3.60 that exist on this server (decompiled registry classes + recipes in the jar):

| registry name | type | in-game name | recipe in the jar (`data/minecolonies_compatibility/recipe/crafting/`) |
|---|---|---|---|
| `minecolonies_compatibility:citizen_grid` | block + block entity + item + menu (RS module) | Grid for Colonist | shapeless: any `#refinedstorage:grids` + `refinedstorage:advanced_processor` + `minecolonies:blockhutwarehouse` |
| `minecolonies_compatibility:citizen_terminal` | AE2 cable part item + menu (AE2 module) | ME Terminal for Colonist | shapeless: `ae2:terminal` + `minecolonies:blockhutwarehouse` + `ae2:engineering_processor` |
| `minecolonies_compatibility:citizen_stock_keeper` | block + block entity + item + menu (Create module) | Stock Keeper for Colonist | shaped column: `minecolonies:blockhutwarehouse` / `create:stock_link` / `#c:ingots/gold` |
| `minecolonies_compatibility:common_network_storage` | block + block entity + item | Common Network Storage | shapeless: `#c:chests` + `#c:gems/diamond` + `minecolonies:blockhutwarehouse` |
| `minecolonies_compatibility:restrict_tool` | item | Zoning Tool | - |
| `minecolonies_compatibility:butcherable_icon` | item (icon) | - | - |

The ingredient ids were checked in the server's jars (`item.refinedstorage.advanced_processor`, tag file
`data/refinedstorage/tags/item/grids.json`, `item.ae2.terminal`, `item.ae2.engineering_processor`, `block.create.stock_link`,
`block.minecolonies.blockhutwarehouse`). Each link block costs one Warehouse hut block. Whether the pack's KubeJS scripts change
these recipes was not checked.

Also in the jar: menu types (`bucket_filling_teach`, `smithing_teach`, `smithing_template_inventory`, `access_direction_holder`,
`stonecutting_teach_teach`), new jobs/modules on existing buildings (gunner on guard tower/barracks tower/gate house, orchardist
on the forester, smithing on the blacksmith, fluid manager on the courier hut, butcher on herder huts, stonecutting on the
stonemason), Farmer's Delight cooking/cutting teach menus, a warehouse module with key `warehouse_refinfedstoprage_grid` (tab
"Network Storage"), item tags under `data/minecolonies/tags/item` (14 files) and `data/c/tags`, lang keys for 1.20.1-only link
blocks (`citizen_slave`, `citizen_inventory`, `citizen_extension`) that have no module in the 1.21.1 jar. The pack also has
Storage Drawers and Sophisticated Storage (`StorageDrawers-neoforge-1.21.1-13.11.4.jar`, `sophisticatedstorage-1.21.1-1.6.30.2280.jar`):
3.60 has no module for either (the wiki's "Controller Slave for Colonist" for Storage Drawers exists here only as a lang key), and
Mekanism QIO is "Planned". The generic route is Common Network Storage; wiki: "`Common Network Storage` is supports universial
chests and item handler blocks. ... This block will links Warehouse with blocks around of self." It is storage only (the wiki
table marks network crafting for Refined Storage, AE2 and Create only).

Tweaks 3.33 (namespace `minecolonies_tweaks`): no blocks; 36 items (`resourcescroll_<colour>` x16, `inventoryscroll` and
`inventoryscroll_<colour>` x16, `universityscroll`, `copyscroll`, `resourcescroll_book`), one menu, data components, commands
`/minecolonies_tweaks` and `/tweaks_mc` (sub-commands `citizens`, `researches`), Curios slot data, 89 `c:` item tag files
that put MineColonies crops and foods into common tags (for example `c:crops/onion` = `minecolonies:onion`), and behaviour changes
that are on by default. Defaults read from the
3.33 jar's config classes: `vanillaFarmland=true` (wiki: "Caution: if change this, all planted MineColonies crops when before are
will break into item"), `ignoreBiome=true`, `canPerformBonemeal=true`, `newRetrieveMethod=true` (config comment: "Citizen can works same field to without wait time. Also work in field list by
sequentially"),
`plantAfterHoe=true`, `plantAfterHarvest=true`, `disableLeisure=true`, `disableInteractionDelay=true`, `dyerDisableBleaching=true`,
`leavesFree=true`, raider `disableImmunity=true` and `disableThorns=true`, `blockMiningDelay=500`, warehouse `couriersPerLevel=2`,
maximum stock `kindsPerLevel=5`, `emptyColoniesGenerationChance=1.0` (no change), research `speed=1.0`. Tweaks is a required
dependency (Compatibility links against `steve_gall.minecolonies_tweaks.*`), so these come with it; they are options in the
Tweaks config files (client, common and server spec). The `vanillaFarmland` caution is about changing that option while MineColonies
crops are planted; whether adding Tweaks to a world with planted MineColonies crops has the same effect was not tested.
Its CurseForge page lists one incompatibility, "Minecolonies Quality of life" (no jar with that name in the server listing).

## 6. Warehouse integration, and the "built after the mod is in" claim

### How it works (3.60, decompiled)

* `MineColoniesCompatibility.java:135`: `ModBuildings.wareHouse.get().getModuleProducers().add(ModBuildingModules.NETWORK_STORAGE)`.
  Every Warehouse building object, old or new, gets the `NetworkStorageModule` and the "Network Storage" tab.
* Item access is done by mixins on MineColonies classes (section 4.2): the warehouse resolver's stock count and item lookup, the
  warehouse block entity's "has item" and "dump inventory", and the courier's pick-up. These are class-wide, so they apply to
  every Warehouse.
* A link block is registered with the Warehouse when (a) the builder places it (`AbstractBuilding.registerBlockPosition` ->
  `IModuleWithExternalBlocks.onBlockPlacedInBuilding`, MineColonies `AbstractBuilding.java:1038-1040`, called from
  `BuildingStructureHandler.java:112`, plus the creative placer and the assistant hammer), or (b) the module's colony-tick search
  finds it. In 3.60 the search is a MineColonies path job that starts at the hut block, is limited to
  `BoundingBox.fromCorners(building.getCorners())` and tests each visited cell and the one above it
  (`IModuleWithExternalWorkingBlocks.createWorkingBlocksFindPath`, `PathJobFindWorkingBlocks`: `searchHeight = 2`). The "Refresh"
  button triggers the same search (`NetworkStorageRefreshMessage.handle` -> `requestFindWorkingBlocks()`). A block a player places
  by hand is therefore picked up by the search, not by an event. Wiki: "1. Place link block at warehouse floor.
  2. Open 'Network Storage' tab in Warehouse building. 3. Click 'Refresh' button."
* Network crafting is done by two request resolvers the module contributes (`NetworkStorageModule.java:55-60`:
  `NetworkCraftingRequestResolver`, `NetworkCraftingProductionResolver`).
* RS: `CitizenGridBlockEntity.hasPermission` asks the RS security component whether the **colony owner's** UUID may extract/insert
  (wiki: "Colony master should have permissions for access network"); the grid draws RS energy (`energyUsage` default 1).
  AE2: the terminal is a cable part ("Place that terminal at ME Cable in Warehouse building"). Create: "Using 'Packager', insert the
  requested packages into 'Stock Keeper for Colonist'".

### Basis for "only in Warehouses built after"

Documentation, `Courier-‐-Network-Storage.md` in the addon's wiki (clone `src/compat-wiki`, HEAD f39d64d, 2026-12-06), lines 59-62:

```
# Network Crafting
Warehouse can be request item or autocrafting to connected 'Network Storage'.
Only available in warehouses built after installing or updating this mod.
```

Code, MineColonies 1.1.1368 `AbstractBuilding.java`:

```
1400   public final ImmutableCollection<IRequestResolver<?>> getResolvers() {
1402      if (requestManager.getProviderHandler().getRegisteredResolvers(this).isEmpty()) {
1403         return this.createResolvers();
          } else { ...returns the resolvers already registered for this building... }
1424   public ImmutableCollection<IRequestResolver<?>> createResolvers() {
1427      for (ICreatesResolversModule module : this.getModulesByType(ICreatesResolversModule.class)) {
1428         builder.addAll(module.createResolvers());
```

`RegisteredStructureManager.java:490` calls `onProviderAddedToColony(building)` when a hut is added to the colony, and
`ProviderHandler.java:35` registers `provider.getResolvers()`. A Warehouse that already has registered resolvers never calls
`createResolvers()` again, so it never gets the module's two network-crafting resolvers. A Warehouse whose hut block is placed
after the addon is installed gets them.

So the claim is right in substance, with these corrections:
* It concerns **network crafting / autocraft requests**, for RS, AE2 and Create alike. Couriers taking items out of and putting
  items into the network through a link block does not depend on when the Warehouse was built.
* "Built" means the hut block is placed and the building is created in the colony, not that construction is finished.
* For an existing Warehouse, `/minecolonies colony requestsystem-reset <colonyID>` (`CommandRSReset`, permission level 4 or config
  `canPlayerUseResetCommand`) runs `StandardRequestManager.reset()` -> `setup()` (empty stores) -> `InitialUpdate`, which calls
  `onProviderAddedToColony` for every building, which registers the module's resolvers too. **Tested, it works** (section 11); the author does
  not document it. A reset also drops the colony's open requests; in the test the builder asked again by itself.

### Does a custom Warehouse blueprint need anything for it?

* Nothing is required in the blueprint, and the jar contains no blueprint of its own.
* The link block must end up **inside the Warehouse's bounding box** (the schematic's footprint and height), on the floor. Issue
  #178 (2026-04-18, Create): "the stock keeper was two blocks below the warehouse, within the building's borders ... then at some
  point today it stopped working ... If I move it closer to the hut block it finds it again, but no longer under the floor." Issue
  #191 (1.20.1) is the same kind of report for a link block on another floor, away from the hut block. The area search was
  reworked only in 3.62 (commit 0d20857 "AreaSearch"), which this server cannot run. For a custom blueprint that means: leave one
  free floor cell on the hut block's level and near it, inside the schematic bounds, with a route for the RS cable / ME cable /
  Create logistics to reach it.
* Putting the link block itself into the blueprint should also register it (the builder path above), but then the schematic
  depends on the addon and the builder needs the item. Derived from code, not tested. An AE2 terminal is a cable part, not a
  block; whether a builder can place it from a blueprint was not checked.

## 7. Known issues

Issue lists were read with `gh api -X GET search/issues -f q='repo:<owner>/<repo> is:issue'` (all 151 issue titles of
Compatibility and all 74 of Tweaks; bodies of the ones cited below). **Only titles and issue bodies are readable from here;
comments (the maintainer's answers) are not** (repository-scoped API calls and github.com pages returned 403).

Affecting the recommended 3.60 / 3.33 on this pack:

| issue | what | status for 3.60 / 3.33 |
|---|---|---|
| Compatibility #208 (2026-10-31) | "Trying to Teach the Chef Cutting Board Recipes Crashes the Game", reported on 3.60 ("It also happens on release version 1.21.1-3.42") | **Present in 3.60.** Fix commit 430882b "Fixed crash with polymorph+ #208" is in 3.61. 3.60's `PolymorphModule` does `menu.getResultSlots().get(0)` on a list that is empty until a recipe is set. Client-side screen code. **Tried in a real client on 2026-12-24 with the pack's own Polymorph 1.1.0 and Farmer's Delight 1.3.4: no crash**; the original Polymorph never calls that line, only the fork "Polymorph+" does, as the title of the fix says. |
| Compatibility #207 (2026-10-28) | "Multiplayer Server BUG. NeoForge 1.21.1 - CAFM 3.60": Grid for Colonist stops working while the colony owner is offline, even with officers online | Closed the next day, 1 comment, not readable. No commit references it. The 3.60 RS code has no owner-online check (it passes the owner's UUID to RS security). Cause unverified; worth testing on a multiplayer server. |
| Tweaks #102 (2026-11-01) | "MineColonies 1.1.1410 crashes with MineColonies Tweaks 3.33" (`TreeMixin ... Invalid descriptor`); the reporter's 1.1.1405 worked | Not a problem on 1.1.1368, but it means: **if the pack later updates MineColonies, both addons must be re-picked in the same step.** |
| Tweaks #97 (2026-08-26) | Tweaks 3.30 crashes on MineColonies 1.1.1368 | Avoided by using 3.33 (section 4.4). |
| Tweaks #98 (2026-09-13) | With Tweaks 3.33 on MineColonies 1.1.1387, MineColonies crops were reported to yield other mods' items (Farmer's Delight onion, cabbage, tomato, rice) | Closed 2026-10-09, 1 comment, not readable. Tweaks does add MineColonies crops to `c:` tags. The pack has Farmer's Delight. Unverified for this pack. |
| Compatibility #193 (open) | Create: colonists do not fetch from the package system although Network Storage is connected (3.51, MineColonies 1.1.1300) | open, no answer readable |
| Compatibility #138 (open) | AE2: large quantities not retrieved properly (ATM10 with MEGA Cells, ExtendedAE) | open |
| Tweaks #77 (2026-01-27) | "Broken Builder AI with C2ME", gone with C2ME `reduceLockRadius = false` | The pack has `c2me-neoforge-mc1.21.1-0.4.0-alpha.0.124.jar`. Whether Tweaks is the cause is not readable. |
| Compatibility #45 (2024-08-19, Forge, closed "not planned") and #100 (2025-05-20, Forge 1.19.2) | "Removing Minecolonies Compatibility consistently breaks worlds with the error 'invalid player data', saves are unrecoverable" (seen after a gunner/orchardist had been hired); "Removed the Mod and now noone can join any more" | Old versions; whether 3.60 on 1.21.1 still behaves so is unknown. Treat adding the addon as hard to undo: the way back is the world backup taken before the first start with it, not deleting the jars. |

Pattern in the older titles: about a dozen reports of the form "broken with newer Minecolonies" (Compatibility #27, #57, #60, #62,
#69, #94; Tweaks #15, #17, #21, #25, #33, #48, #92, #96, #102). The two addons mixin deeply into MineColonies internals and only
match the MineColonies build they were compiled for, in both directions.

Already fixed in 3.60 (verified in the 3.60 jar or by commit date): #201 "World Crash and Corrupted when moving pattern Refined
Storage" and #202 "Server crash: IllegalStateException: No pattern found for ItemResource[item=minecraft:air] in
CitizenGridBlockEntity autocrafting" (reported with RS 2.0.9; the empty-output guard from commit 89c7869, 3.57, is in the 3.60
decompile at `CitizenGridBlockEntity.java:363-366`); #203 (Cultural Delights, 3.58); #205 "AddRemoveRecipeMessage Mismatch
RuntimeId" (3.59); #204 (Let's Do Vinery, 3.60); AE2 menu double registration (3.54/3.55).

What 3.60 misses compared with 3.63: the #208 fix (3.61), the reworked link-block area search and JEI show-recipe changes (3.62),
food tag / Farmer's Delight tier changes (3.63). What Tweaks 3.33 misses (commit log): 3.34 "Fixed #102" for MineColonies
1.1.1410+, 3.35 "Removed getFirstRecipeIgnoreBleach", 3.36 "#93" and "BuildingRequestBuildMessage", 3.37 "Allow bees to grow
MineColonies crops" and "Restore food tag compatibility".

Crash reports "with MineColonies 1.1.13xx on 1.21.1": Tweaks #97 (old 3.30 on 1.1.1368) and Compatibility #202 (3.56 on about
1.1.1367, fixed in 3.57). No report of 3.60 + 3.33 crashing on load with 1.1.1368 was found in the titles and bodies read.

## 8. Not verified

* No in-game test with a client: the screens of the link block. (Boot test, couriers and network crafting came later: sections 10 and 11.)
* AE2 and Create instead of Refined Storage: not tried, only read in the code.
* CurseForge itself was unreadable (403). Project facts come from CFWidget, downloads from CurseMaven, both third parties. Official
  CurseForge hashes were not obtained; the local hashes are cross-checked only against the CDN ETag (MD5), size and upload time.
* The Modrinth "not found" rests on searches and guessed slugs returning 404; a project under an unrelated name cannot be excluded.
* GitHub issue comments, PRs and attached crash logs were not readable. Of the 225 issues, all titles were read, bodies only of
  the ones cited.
* Whether the link block can be shipped inside a blueprint is a code inference; AE2 terminal placement by a builder is unknown.
* Vanilla client classes (8 names in section 4.1) and client-only behaviour could not be checked from server-side jars.
* Which optional modules are active was decided from jar file names in the server listing.
* Recipe changes, tag unification or settings in the pack's configs and KubeJS scripts that touch these mods were not reviewed (they were
  present in the section 10 boots, which logged no error about these mods).
* The server's own jars for RS, AE2, Create, JEI, Jade, Farmer's Delight, Ars Nouveau, Polymorph and Curios were not available;
  Modrinth files with the same file name and byte size as the server listing were used instead.
* That MineColonies `1.1.1368-1.21.1` (the pack's jar) and `1.1.1368-1.21.1-snapshot` (the addon's build dependency) are the same
  build is inferred from the build number; the link and mixin checks were run against the pack's jar itself.
* Interaction with C2ME, Sable, Smarter Farmers and the rest of the pack: starts and idles fine together (section 10), and a town of 151 worked
  with all of them for half a day (section 11). Longer than that is untested.
* Picking up and re-placing an existing Warehouse hut block should make it a new building with the new resolvers; that follows
  from the code path above and was not tested.
* Updating MineColonies to >= 1.1.1446 in order to use 3.63 / 3.37 was not investigated (the addon's own build then uses Structurize
  1.0.840, BlockUI 1.0.212, Domum Ornamentum 1.0.237).

## 9. Evidence files (all under `/tmp/claude-0/s/443615287592/scratchpad/mc/compat/`)

| what | files |
|---|---|
| downloads + hashes | `dl/*.jar` (19 addon jars), `dl/ref/*.jar` (9 reference jars), `dl/SHA256SUMS`, `dl_plan.tsv`, `dl_headers_*.txt` |
| CurseForge mirror data | `cfwidget_compat.json`, `cfwidget_tweaks.json`, `cfwidget_refined-storage.json`, `cf_description_*.txt`, `cf_page.html` (the 403 page) |
| Modrinth lookups | `mr_search_minecolonies_100.json`, `mr_user_giselle_projects.json`, `mr_project_*.json`, `mr_versions_*.json` |
| GitHub | `gh_search_repos_*.json`, `lsremote_*.txt`, `gh_issues_compat.json`, `gh_issues_compat_p2.json`, `gh_issues_tweaks.json`, clones in `src/` (`compat-1.21.1`, `tweaks-1.21.1`, `compat-wiki`, `tweaks-wiki`), `compat_gradle_history.txt`, `tweaks_gradle_history.txt` |
| extracted / decompiled | `x/` (unzipped jars), `decomp/compat-3.60`, `decomp/tweaks-3.33`, `decomp/minecolonies-1.1.1368` (Vineflower) |
| checks | `rangecheck_maven385.txt`, `linkcheck_*.txt`, `mixincheck_*.txt`, `refns_*.txt`, `server_enabled_jars.txt`, `libs_all.txt` |
| tools | `scripts/classfile.py`, `scripts/linkcheck.py`, `scripts/mixincheck.py`, `scripts/modstoml.py`, `scripts/deptable.py`, `scripts/mr_find.py`, `scripts/issue_show.py`, `scripts/refns.py`, `scripts/java/RangeCheck.java` |

## 10. Boot tests (round 2, 2026-12-24, throwaway lab servers, NeoForge 21.1.268)

Same two jars as in the verdict (sha256 checked before each copy). The full pack was staged with the owner's own
`scripts/build_cus2.py` from the pinned server pack (334 server jars); each run had a fresh world unless noted.

| run | jars | result |
|---|---|---|
| A1 | 13: the 5 colony mods, both addons, RS 2.0.9, AE2 19.2.20, GuideME, Create 6.0.10, Polymorph, Farmer's Delight | started in 18 s, 20 TPS, 2 ERROR lines, clean stop |
| A2 | same world, plus a test agent that forces every server-side class the addons change to load | 80 classes asked, 72 loaded; 6 belong to absent optional mods, 1 is client-only, 1 needs JEI (present in the full pack) |
| B0 | 334: full pack without the addons (baseline) | started in 2 min 11 s |
| **B1** | **336: full pack + both addons** | **started in 2 min 5 s, 20 TPS (5.4 ms per tick), 0 FATAL, no crash report, clean stop** |
| B2 | same world as B1, with the test agent | 73 of 80 loaded; the other 7 = 6 absent optional mods + the client-only class; Tweaks 53 and Compatibility 30 changes applied, none failed; 1022 ERROR lines, 0 FATAL |

- The three addon blocks (`minecolonies_compatibility:common_network_storage`, `citizen_grid`, `citizen_stock_keeper`) were placed from the
  console next to a warehouse hut block, ticked for 75 s, and came back from disk after a restart.
- **What the addons add to the log (B1 against B0, line by line):** 3 ERROR lines, all harmless: two from Cristel Lib, which prints every mod
  name as an error, and one "Attempted to load class .../jei/GenericRecipeCategory for invalid dist DEDICATED_SERVER" (the addon lists a
  client-only class; the server skips it at every start). About 21 WARN lines: classes of absent optional mods, and MineColonies' own banner:
  "Minecolonies has detected an addon mod that alters Minecolonies core code recklessly ... the Official Minecolonies Team will not be able
  to provide you any support". That banner is the price of the addon: bugs go to the addon's author, not to the MineColonies team.
- Every other error line of the pack (about 1,018) is there without the addons too.

## 11. A town at work with the pair (round 3, 2026-12-24)

Full pack 13.9.0 + both addons (336 jars), the "US Military Base" town at level 5: 82 huts, 151 colonists, 8 couriers. The Refined Storage network stood
under the hatch of the Warehouse: link block `minecolonies_compatibility:citizen_grid` on the hatch, two cables below it, a creative controller, an external
storage with a chest, for the second row an Autocrafter beside the controller. Test program: `scripts/minecolonies/lab/tests/town/network.py`.

| question | what happened |
|---|---|
| Does the town still work with the addons? | yes: 6,642 of 6,642 ways found, half a day with happiness 9.9, nobody hurt, hungry, teleported or stuck |
| Does the link block get connected by itself? | yes, after 300 to 1,600 ticks by day. The search starts where a courier stands, so at night it finds nothing: in 6,000 ticks of night it did not connect. The "Refresh" button of the block does the same search at once |
| **Do couriers fetch from the network?** | **yes.** A builder was asked for a flagpole. Five of its eight materials lay only in the network; a courier took exactly the 13 iron bars, 12 blue wool, 19 red wool, 1 glowstone and 1 polished deepslate, and the flagpole stood after 7,000 ticks (6 minutes), complete |
| **Does the network craft what is missing?** | **yes.** The same order, but bars, glowstone and deepslate only as patterns in the Autocrafter: the network made 16 bars from 6 ingots, 1 glowstone and 4 deepslate by itself, a courier took them, the flagpole was complete after 7,045 ticks. The Warehouse stood after the addon was installed, as the wiki asks |
| **Does the colony store into the network?** | **yes.** Within half a day the couriers put in 171 planks, 219 cobblestone, iron, gold, copper and coal ore, wool, mutton, beef, milk, inferium essence and flowers, everything they brought back to the Warehouse |
| **What if the Warehouse stood before the addons came?** | **fetching works at once, crafting after one command.** Small server (5 colony mods + Refined Storage), town at level 5 set up without the addons, stop, both jars in, start: the link connected after 675 ticks, a courier took the 12 blue and 19 red wool out of the network, but bars, glowstone and deepslate were not crafted in 16,000 ticks. After `/minecolonies colony requestsystem-reset 1` the network made them within 1,200 ticks, and the flagpole was complete 4,668 ticks after the command |
| **Do colonists still take breaks?** | **only with two settings changed.** By its own defaults Tweaks sets `disableLeisure = true` (nobody with a job gets free time) and `decideDelay = 0` (a craftsman without an order sits down for 0 instead of 400 ticks, so he hops from seat to seat). Same town by day (small server, level 5, 151 people): own defaults: free time 0 %, the 15 craftsmen sit 0.6 % of the time and walk 817 blocks per 1,000 looks; with `disableLeisure = false`: 9 % and 2.8 %; with `decideDelay = 400` as well: 10.5 % and 20.8 %, 304 blocks; plain MineColonies: craftsmen sit 20.4 %, 573 blocks. A settings file with only these two lines is enough: NeoForge keeps the values and adds the rest at the start. The upload of the two mods brings it along (`ADDONS.md`). Every other default of the two mods was read against the code: more work done or no difference, nothing that is missing in the town |
| Does the link block survive an upgrade of the Warehouse? | yes, at every level from 1 to 5, each built by the town's own builders (25,855, about 60,000, 30,367 and 28,195 ticks): link block and both cables in place, still connected |

How to connect it to the "US Military Base" Warehouse: the framed square in the floor, 2 blocks in front of the hut block, is free at every level. Cable
straight down through that floor cell and the block below it, sideways only from the layer below that: the builder fills the layer right under the floor
with earth at every upgrade and would replace a cable there. Link block on top of the square. The *Grid for Colonist* is made from a Refined Storage grid,
an advanced processor and a Warehouse hut block. The owner of the colony needs the right to use the network.

**Warehouse first, addons later** is fine: put in the jars at any later stop, place cable and link block, press *Refresh* in the tab "Network Storage". Only for network
crafting type once `/minecolonies colony requestsystem-reset 1` (1 = the number of the colony, `/minecolonies colony list` shows it; needs operator level 4 or the
server console).

What that means in practice: whatever couriers bring to the Warehouse goes into the network first, and only into the racks if the network does not take it. So the
network needs room (or a whitelist on its storages), and food for the colony then lies in the network too, where only couriers get at it.

## 12. The pair in a real game client (round 4, 2026-12-24)

NeoForge client on a virtual screen, software drawing. First the 5 colony mods + Refined Storage, then with Polymorph 1.1.0, Farmer's Delight 1.3.4 and JEI, at the end the complete player pack
(366 jars + both files). What a player has to do and reads on the screen: `ADDONS.md`, `CONNECT-STORAGE.md`.

| question | what happened |
|---|---|
| Does the complete pack start with both files? | yes, title screen after 216 s (194 s without them). 19 new log lines, all harmless: 4 "Reference map", 6 "Error loading class" for mods that are not installed, 7 of the "no support" banner, 2 "Cristel Lib" |
| Windows in the complete pack | Warehouse with 7 tabs, "Network Storage" with the link in it, *Refresh*, the link block ("Linked with: ..."), "Teach Recipe" on the cutting tab: no crash, no error of the two mods |
| Windows with the smaller sets | Town Hall (7 pages), Town Map, "Repair Buildings" and "Upgrade Buildings" (new, from Tweaks), Builder's Hut, Courier's Hut (new tabs "Bucket Filling Recipes" and "Lava Cauldron"), Chef's Kitchen, Mess Hall, Residence, build options, clipboard, build tool with this building pack |
| Link by day / at night | by itself in 2 to 3 minutes, with *Refresh* in about 1 second / nothing is found |
| A courier's trip | 64 white wool that lay only in the network reached the Builder's Hut about 2 minutes after the order |
| World left and loaded again | the link stands |
| Issue #208 | does not happen: cutting, cooking, plating, crafting and bucket recipes taught with Polymorph 1.1.0. It belongs to the other mod "Polymorph+" |
| **Memory** | with 4 GB for the game the very first start loaded its textures twice and the second round ended in "OutOfMemoryError: Java heap space"; three later starts were fine; a single player world got no picture within 2 minutes. With **6 GB** everything worked, the whole process then takes 9.6 GB |
| On the owner's PC (32 GB) | with an older pair (3.42 + 3.30) a crash at every start, with 3.60 + 3.33 started and on the real server at 12:37 PM Pacific |

Not tested: a network with a Security Manager (read in the code only), the block "Common Network Storage", the scrolls in use, a real graphics card with shaders.
