# Airbase template: a pre-rotated copy (work in progress)

Why: `place template terra:military_airbase -969 69 4600 clockwise_90` first requires every chunk of
pos .. pos + UNROTATED size (457 x 35 x 164) to be loaded: x -969..-512, z 4600..4764, about 330 chunks of open
sea east of the base (PlaceCommand.placeTemplate -> checkLoaded, read from the server jar). A copy that is already
turned (164 x 35 x 457) and placed with rotation `none` at -1132 69 4600 needs only the airbase's own area.

Method: the game does the rotation. The original is placed once with clockwise_90 in open air in a lab world, the
result is read back from the chunk files with typed NBT tools, written as a structure file, placed again with
rotation none, and the two results are compared cell by cell.

Scripts (scripts/terrain): `nbt_typed.py` (typed NBT reader/writer, region access), `capture_template.py`
(capture + proof A), `compare_template.py` (proof B).

Status: see the end of this file once the lab cycles are done.
