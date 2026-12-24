# Dress rehearsal of the owner's evening
Lab only: no script here contacts the real server (the only host is 127.0.0.1). Paths point to the lab machine's scratch folder.

- `dress.sh <n> <airbase zip> <hill zip> <colony zip> <colony_base.js> <style pack folder, or - for the one on main>`: the whole evening of `CARD.md`,
  from "server stopped" to "playing in a living base": uploads with the real tools against a small FTP server, start, the three commands typed by a player,
  save, stop, old zip away, start again, checks, `report-<n>.md`.
- `rehearse.py` drives it, `checks.py` looks at the finished world (own reader `anvil.py`, vehicles `vehicles.py`), `teams.py` runs the three teams' checkers,
  `mistakes.py` tries what an owner can do wrong, `diskwatch.py` records when changed land reaches the disk, `fakejava.py` tests the driver without a game.
- `labmod/` is a small server mod for the lab (free space, shapes, monster spawning as the game itself sees them). Never put it on a real server.
- `CARD.md` is the owner's card, `FINDINGS.md` what was found.
