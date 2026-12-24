# The two storage add-on mods: colonists use Refined Storage

With these two mods the couriers of a MineColonies colony fetch what builders and craftsmen ask for out of a Refined Storage network, the network crafts what is missing, and
what the colony makes is stored in it.
Owner decision 2026-12-24: **yes, "Today, with the base"**. **On the server since 2026-12-24, 12:05 PM Pacific** (run 51658343803 of the workflow below, both files read back and identical;
the base kit had gone up five minutes before, in the same stop). Research, tests and known problems: `R3-compat-addons.md`.

| file (exactly this one) | bytes | page |
|---|---|---|
| `MineColonies_Compatibility-1.21.1-3.60.jar` | 1,511,130 | https://www.curseforge.com/minecraft/mc-mods/minecolonies-compatibility/files/9255068 |
| `MineColonies_Tweaks-1.21.1-3.33.jar` | 793,271 | https://www.curseforge.com/minecraft/mc-mods/minecolonies-tweaks/files/8600087 |

**Take neither newer nor older files.** The newest ones need a newer MineColonies than the one in this pack and stop the game while it starts. An older pair crashes it as well: see "The game
crashes while it starts" below. MineColonies itself stays as the pack brings it (1.1.1368).

How to connect the network to the Warehouse, step by step with pictures: **`CONNECT-STORAGE.md`**.

## Every player, once, before the next join
1. Open both pages above and press **Download** on each.
2. CurseForge app: the pack's profile, the three dots, **Open Folder**, then the folder `mods`.
3. Put both files in there, as they are (do not unpack them). Start the game.
4. In the CurseForge app never press **Update** on these two.
5. Give the game at least **6 GB** of memory: in the CurseForge app the gear *Settings* at the bottom left, tab *Minecraft*, *Java Settings*, the slider for the memory; it saves by itself. With 4 GB
   the first start of this pack ran out of memory in our test, with 6 GB everything worked. Not more than about three quarters of what the PC has.

Without both files nobody gets into the server any more, and with other versions neither. The server looks normal in the list. After **Join Server** the game shows (seen in a real client):
1. "Connection Lost" with a table: *Channel of mod "Compatibility addon for MineColonies" failed to connect: This channel is missing on the client side, but required on the server!*, and the same for
   "Tweaks addon for MineColonies".
2. After **Back to Server List** a second screen: "Incompatible client! Please use NeoForge 21.1.268". **That one is misleading.** The cure is the two files above, not another NeoForge.

With only **one** of the two files (seen as well):
- Tweaks is missing: the game itself does not start. Red screen "Error loading mods": *Mod minecolonies_compatibility requires minecolonies_tweaks 3.33 or above*. Put the second file in too.
- Compatibility is missing: the game starts, the join ends with the two screens above, the table then names only "Compatibility addon for MineColonies".

**The game crashes while it starts** (happened on the owner's PC on 2026-12-24 with Compatibility 3.42 and Tweaks 3.30, twice in a row): the crash report then blames mods that have nothing to do with
it, there it was *Waves* ("No value present", `waves.util.JsonHelpers.compareVersions`) with a hint about *Sable*. The real cause stands earlier in `logs/latest.log`: "Failed to register some entries"
and "Adding duplicate value ... to registry". Cure: look into the folder `mods`, delete every `MineColonies_Compatibility...` and `MineColonies_Tweaks...` that is not one of the two files above, put those two in.
With them the same game started and was on the server two minutes later.

## The server (lead)
Workflow **Colony add-on mods** (`.github/workflows/colony-addons.yml`), three modes:
- `check` only looks. Red means: an upload would be refused, and it says why.
- `upload`, with the server stopped, after a new backup, `STOPPED` typed into the confirm box: downloads both files, compares size and checksum, puts them into `mods/`,
  reads them back. Both or none.
- `undo`, with the server stopped: takes both away again. **Only for a world that never ran with them, or together with the backup from before them**: see "Leave the two mods in" below.

**Two settings go up with them**, `disableLeisure = false` and `decideDelay = 400` in `config/minecolonies_tweaks-server.toml`. By its own default the Tweaks mod takes the breaks away from
everybody who has a job: no free time any more, and craftsmen without an order hop from seat to seat instead of sitting down for a while. The two lines bring back what MineColonies does by itself,
because a base that should feel alive needs it. Measured by day in the test town (151 people): with the mod's defaults nobody ever had free time and the 15 craftsmen sat 0.6 % of the time;
with the two lines everybody has free time 10 % of the time and the craftsmen sit 21 %, as in MineColonies without the mods (20 %).
The game adds all the other lines of the file by itself. A settings file that is there already is never changed, `check` only tells what it says. Whoever wants work without breaks sets
them to `true` and `0`.

One run at a time with everything else that writes to the server (group `tfg-update`; GitHub drops a waiting run when a second one starts to wait: never start this one
while another is waiting). **After a pack install (`cus2-install.yml` empties `mods/`) run `upload` again BEFORE the first start**, and check first that MineColonies is
still the version the two were tested with; the tool refuses otherwise.

After the start the log must show `Done (` and no error that names `minecolonies_compatibility` or `minecolonies_tweaks`.

## Known problems
- **Never swap the mod Polymorph for "Polymorph+"** while these files are in: with that other mod the game crashes when a recipe is taught to the Chef's cutting board (addon issue #208). With the
  original Polymorph 1.1.0 of this pack it does not: teaching cutting, cooking, plating, crafting and bucket recipes was tried in a real client on 2026-12-24, no crash and no error.
  The other windows were opened as well and work: Town Hall with all pages, Warehouse, Builder's Hut, Courier's Hut, Mess Hall, Residence, the build options, clipboard and build tool.
- New in the Town Hall window: the lists **Repair Buildings** and **Upgrade Buildings**. They come from the Tweaks mod: pick a building, pick a builder.
- A line in the log file says that MineColonies gives no support while these addons are installed. That is normal, players do not see it.
- **Leave the two mods in.** A test server that was started without them after it had run with them: the link block was gone, 10 colonists stopped with errors within two minutes, 5 of their orders
  could not be read any more. Way back: only the backup from before.
- The button *Refresh* on the Warehouse page "Network Storage" finds the link block only by day. At night the courier is in bed and nothing happens. By day it takes a second; without the button the
  Warehouse finds the block by itself within two or three minutes.
