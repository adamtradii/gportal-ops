# Lab farm

Tests our own data packs on a real server start with the real mods, on GitHub's free machines (this repository is public). Only this branch has it; nothing here touches the real server.

* `.github/workflows/lab-farm.yml` runs once for every push that changes `lab/job/`. `lab/job/job.json` says from which world the test starts and what the test player types; `lab/job/files/` holds our own packs for it.
* `build_server.py` makes the server folder on the machine: the server pack (the same release file that the installer `cus2-install.yml` uses), the loader and the game from NeoForge and Mojang, two add-on mods from CurseForge, all with pinned checksums. Nothing of it is ever committed or uploaded by a test.
* `run_job.py` (with `server.py`) is the test itself; the list of commands stands at its top. `lab/mods/` are our own two helper mods for tests (source beside them); they never go on a real server.
* `sender/` is a copy of the programs on the lead's machine that send a test and bring its result (`farm.sh`), and of the guide for the teams (`GUIDE.md`).
* The world of a test comes from a short-lived artifact and goes back into one (3 days). Player files never do.

To remove everything: delete the branch `lab-farm`, delete the caches that begin with `farm-server-` (Actions, Caches) and the artifacts of the workflow "Lab farm" (they also go by themselves after 3 days).
