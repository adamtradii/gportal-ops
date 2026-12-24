"""Briefs for the design helpers (one helper per team of buildings). `python3 briefs.py` lists the teams,
`python3 briefs.py <team>` prints that team's brief. The lead pastes the brief into the helper's prompt; the brief
stands alone (a helper knows nothing else).
"""
import sys

import program

TEAMS = {
    'core': ['townhall', 'builder', 'lumberjack'],
    'service': ['tavern', 'cook', 'hospital', 'kitchen', 'baker'],
    'logistics': ['warehouse', 'deliveryman', 'mechanic'],
    'metalwood': ['blacksmith', 'smeltery', 'sawmill', 'fletcher', 'stonemason', 'stonesmeltery'],
    'plant': ['crusher', 'sifter', 'concretemixer', 'glassblower', 'dyer', 'alchemist'],
    'military': ['barracks', 'barrackstower', 'archery', 'combatacademy', 'gatehouse'],
    'farm': ['farmer', 'plantation', 'composter', 'florist', 'fisherman', 'beekeeper'],
    'livestock': ['cowboy', 'shepherd', 'swineherder', 'chickenherder', 'rabbithutch', 'library', 'school'],
    'special': ['university', 'enchanter', 'graveyard', 'mysticalsite', 'netherworker'],
    'underground': ['miner'],
}

EXTRA = {
    'logistics': """
EXTRA FOR THIS TEAM (the owner's priority: he wants the base automated through the Supply Depot):
- The warehouse is the heart of the colony. Give it the most racks the level allows (official medians per level are in
  data/requirements.json; meet or beat them), wide aisles (2 clear) so couriers never jam, and a loading apron.
- NETWORK LINK BAY: the owner plans to link the warehouse to his Refined Storage / AE2 / Create storage with the
  "Compatibility addon for MineColonies" (a link block placed by hand inside the warehouse). At EVERY level keep one
  free floor cell (air above it, nothing planned there) within 2 blocks of the hut block, on the hut block's floor,
  inside the building, against an outside wall, and mark it: floor block `minecraft:yellow_concrete` at that cell with
  a 1-wide `yellow_concrete` service strip in the floor leading from it to the nearest outside wall (his cable route).
  Tag nothing there; say where it is in your report (coordinates relative to the hut block).
- deliveryman = courier base ("Motor Pool Dispatch"): the airbase motor pool is the model (kit.bays_shell).
""",
    'military': """
EXTRA FOR THIS TEAM:
- barracks + barrackstower work as a pair: the barracks blueprint CONTAINS barracks-tower hut blocks (child huts) that
  the builder later builds from military/barrackstower1..5 in the same pack. Read docs/minecolonies/R1-mechanics.md
  section B6 and the barracks rows in R2 before drawing. Child hut blocks get their block entity with
  `canvas.te(x, y, z, export.child_hut_te('barrackstower0'))`; the child building is turned by the difference between
  the child hut block's facing and the facing of the hut in barrackstower1.blueprint, and its box is placed relative
  to that hut block: lay the compound out so each tower's whole box fits inside the barracks' box without overlapping
  another tower or the barracks' own structures, at every barracks level. Number of towers per barracks level: R2.
- gatehouse (max level 3) needs the tags the mod reads (knight x2, archer x2, gate): see R1 D7 / R2. The look is the
  airbase's rear gate (buildings/airfield.py `airbase_gate`, template x 232-258, z 156-162).
- guardtower is done (buildings/guardtower.py): read it first, your towers and barracks blocks should sit well beside it.
""",
    'underground': """
THIS TEAM IS DIFFERENT: besides the miner's hut it builds the special pieces the mod looks up by fixed name.
Read docs/minecolonies/R1-mechanics.md sections D3, D4, D5, D6 completely before anything else.
1. fundamentals/miner1..5 "Mine Head": hut `miner`; needs the tags `cobble` and `ladder` on horizontally adjacent
   cells and a ladder shaft going down from the ladder tag (see R1 D5 for the exact geometry the miner derives from the
   two tags, and R2 for what official miner huts provide per level).
2. infrastructure/mineshafts: `simplequarry1` + `simplequarryshaft1`, `mediumquarry1` + `mediumquarryshaft1` (R1 D6:
   the quarry hut blocks are `minecolonies:simplequarry` / `minecolonies:mediumquarry`; max level 1). Study the official
   ones' geometry (sizes, anchors, what the shaft file contains) with the tools below and keep the same functional
   geometry; the look above ground is ours (fenced pit head, hazard stripes, floodlight).
3. infrastructure/mineshafts: `minermainshaft` and the seven node pieces `minerx2top`, `minerx4`, `minerx2right`,
   `minerx2left`, `minerx3leftright`, `minerx3topleft`, `minerx3topright`: SAME sizes and anchors as the official
   pieces (9x4x9 anchor (4,0,4); 7x5x7 anchor (3,0,3)), anchor block and block entity as the official ones (R1 D5),
   with our materials (stone-brick ribs, spruce props, lanterns). If you cannot prove a piece fits in the lab, leave it
   out: the mod falls back to the pack "Minecolonies Original" for these eight files, which is safe.
4. decorations/supplies: `supplycamp` and `supplyship` (no level digit). A player needs one of them to start a colony
   with this pack (R1 D4). Camp: a small forward operating post (tent-like green hut or tarp shelter, crates, a
   flagpole, a campfire is NOT allowed: use a lantern). Ship: a flat-bottomed landing craft / supply barge sitting in
   water. Anchor = `structurize:blocktagsubstitution` with block entity id `structurize:tagsubstitution` holding
   `blueprintDataProvider {schematicName: "supplycamp"|"supplyship", corner1, corner2, posTagMap}` with the tags
   `invisible` at the anchor (0,0,0) and `groundlevel` (camp: on the ground layer; ship: on the waterline layer; R1 C2 +
   D4 item 2 give the exact meaning and the placement checks). The barrels/chest carry the starter kit; use exactly the
   official loadout (ids and counts read from the official medievaloak supplycamp):
     barrel A: 1 minecolonies:blockhuttownhall (slot 0), 1 structurize:sceptergold (slot 1), 16 minecraft:paper (slot 26)
     barrel B: 64 minecraft:oak_log · barrel C: 64 minecraft:stone · barrel D: 32 bread, 16 potato, 16 carrot
     barrel E: 64 minecraft:cobblestone · barrel F: 5 water bottles (minecraft:potion with components
     {"minecraft:potion_contents": {potion: "minecraft:water"}}, slots 0-3 and 26) · barrel G: 64 minecraft:oak_log
     chest: stone_hoe, stone_pickaxe, stone_shovel, stone_axe (slots 0-3)
   Item NBT form (1.21.1): `Items: [{Slot: Byte, id: String, count: Int, components?: Compound}]`, block entity ids
   `minecraft:barrel` / `minecraft:chest`. Also two MineColonies racks as in the official camp (R2: rack facts).
   Containers with items are allowed ONLY in these two files. Read the official files with bpio (snippet in
   docs/minecolonies/R1-mechanics.md D4 and `python3 bpview.py`) for the STRUCTURE of the data, never for the design.
The exporter has no ready function for tag-substitution anchors: write `export.write_special(...)`-style code in your
own module `buildings/_underground.py` using bpio.build directly (see export.write_decoration for the pattern), and
tell the lead what you needed, so it can move into export.py.
""",
    'farm': """
EXTRA FOR THIS TEAM:
- plantation fields: the plantation worker needs field blueprints with `minecolonies:blockhutplantationfield` anchors
  and work tags (R1 D7, R2). Official packs keep them in agriculture/fields/ (e.g. "Bamboo field", "Sugarcane field").
  Do the plantation hut first, then the fields R2 says the worker can use; keep official functional geometry (what is
  tagged where), our look (raised concrete-kerbed beds, irrigation channel contained by slabs).
- fisherman: needs open water to fish in front of the hut; draw the pier over `structurize:blockfluidsubstitution`
  cells only if R1 C1 says that keeps existing water (it does: read it); never place loose water.
""",
}


def rows_for(team):
    names = TEAMS[team]
    by = {r['name']: r for r in program.ROWS}
    return [by[n] for n in names]


def brief(team, worktree, branch, render_cmd='python3 -I /tmp/claude-0/s/443615287592/scratchpad/render/render.py'):
    rows = rows_for(team)
    lines = []
    for r in rows:
        lines.append('- %s  ->  %s/%s1..%d.blueprint  "%s"  (hut block minecolonies:blockhut%s; shape: %s; level 1 about %s, '
                     'top level about %s)\n    idea: %s'
                     % (r['name'], r['dir'], r['name'], r['levels'], r['title'], r['hut'], r['shape'], r['l1'], r['l5'], r['idea']))
    return TEMPLATE.format(team=team, worktree=worktree, branch=branch, rows='\n'.join(lines), extra=EXTRA.get(team, ''),
                           render=render_cmd, names=','.join(r['name'] for r in rows))


TEMPLATE = """You are a building designer on a team that is making a MineColonies style pack (blueprint pack) called
"US Military Base" for the owner's Minecraft 1.21.1 NeoForge server (MineColonies 1.1.1368, Structurize 1.0.832).
Every building must look like it belongs to the owner's existing airbase (a vanilla-block build: green terracotta on
a cyan base course, green concrete roofs, polished deepslate trim, gray glass, hazard stripes) and must WORK as a
MineColonies building at every level. The lead (the session that started you) merges your work. Team: {team}.

YOUR BUILDINGS (do them in this order; every level of each):
{rows}
{extra}
WHERE YOU WORK
- Your own git worktree: {worktree}  (branch {branch}, already created from the lead's branch). Work ONLY there;
  never in /home/user/gportal-ops itself, never on another branch.
- All code is in {worktree}/scripts/minecolonies . You may create and edit ONLY: buildings/<your building>.py (one file
  per building), buildings/_{team}.py (helpers shared by your buildings, optional), and your notes file
  {worktree}/docs/minecolonies/notes-{team}.md . Do NOT edit kit.py, canvas.py, export.py, validate.py, build_pack.py,
  labtest.py, data/* or another team's files: if one of them is wrong or lacks something, tell the lead at once with
  SendMessage (to: "main") with the evidence (command, output, what you expected) and carry on with a workaround in
  your own module. Other teams work in parallel in their own worktrees.

READ FIRST (in this order, completely)
1. {worktree}/scripts/minecolonies/CONTRACT.md  - the rules of the pack. They are binding.
2. {worktree}/scripts/minecolonies/buildings/residence.py and guardtower.py - the worked examples; kit.py - the parts.
3. {worktree}/scripts/minecolonies/data/requirements.json rows of your huts, and their sections in
   {worktree}/docs/minecolonies/R2-buildings.md (what the mod's code needs from each building: beds, racks, furnaces,
   tags, counts per level in the official packs). docs/minecolonies/R1-mechanics.md for how blueprints are read.
4. The airbase itself: `python3 airbase.py L x0 x1 z0 z1 y0 y1` (plans), `X x z0 z1`, `Z z x0 x1` (sections); CONTRACT
   section 3 says where each original building stands. Look at the original of your shape before you draw.

HARD RULES (project rules, not negotiable)
- Never guess a block id, property, tag name or number: ids come from the registry (kit.B / canvas.REG raise on
  unknown ones), mod facts from R1/R2/requirements.json or from the decompiled sources they cite. If something is not
  established, say so in your notes and build so it fails safe.
- Original designs only. You may read official MineColonies blueprints for FUNCTION (what a hut needs, counts,
  tags) but never copy their layout or look. No real unit insignia or base names.
- No secrets anywhere. No pull requests. Never push to main or to the lead's branch. Never stop, start or signal a
  server or any process you did not start (the lab servers are shared: use labtest.py only).
- Commit often in your worktree and push your branch early and after every finished building:
  `git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -m "<what> [skip ci]"` then
  `git push -u origin {branch}` (retry a network error up to 4 times). Never force-push. No model names in commits.
- Keep {worktree}/docs/minecolonies/notes-{team}.md current as you go (what is done, what is open, decisions, facts you
  verified and where): a restart must be able to continue from it.

THE LOOP FOR EVERY BUILDING (do not skip steps; a building is done only when all of them are clean)
  cd {worktree}/scripts/minecolonies
  OUT=/tmp/claude-0/s/443615287592/scratchpad/out-{team}
  python3 build_pack.py $OUT --only <name>                 # writes $OUT/usmilitarybase/<dir>/<name>N.blueprint
  python3 validate.py $OUT/usmilitarybase --only <name>    # 0 errors required; read and judge every warning
  python3 bpview.py $OUT/usmilitarybase/<dir>/<name>3.blueprint L 3 4 X 5 Z 9     # text plans / sections
  {render} sheet $OUT/usmilitarybase/<dir>/<name>N.blueprint -o $OUT/png/<name>N.png   # then LOOK at the picture
        with the Read tool, every level: roof closed, nothing floating, door where the path is, windows aligned,
        the level reads as the same building one size bigger, and it looks like the airbase.
  python3 labtest.py $OUT --only <name>                    # the real server: pack loads, every level is placed as an
        upgrade on the same spot, the mod recognises the building, beds/racks/furnaces are found, states are consistent.
        It queues for a free lab server by itself; never run two at once yourself.
Design guidance: level 1 is small and cheap (a new colony must afford it), each level adds something you can see
(longer, another bay or storey, a yard, a flagpole, better light), the top level is the full airbase-size building.
All levels share one box and one hut-block position and facing. Use the kit shells so the look stays one look.
People must be able to walk everywhere they work; give workers a real workplace (benches, stock, a desk) and the
citizens something to look at. Interiors matter: the owner wants a living base.

WHEN YOU FINISH (or run out of road) reply with a report, short and factual:
- per building: name, box size, blocks per level, what each level adds, which requirement rows it meets and how,
  the validator's last line, the lab test's result lines, pictures written (paths);
- kit/exporter/validator problems you hit or functions you wish the kit had (with code if you wrote one);
- what you could NOT verify, plainly; what is unfinished and where your notes and branch are.
"""


if __name__ == '__main__':
    if len(sys.argv) < 2:
        seen = set()
        for t, names in TEAMS.items():
            print('%-12s %s' % (t, ', '.join(names)))
            seen |= set(names)
        allnames = {r['name'] for r in program.ROWS}
        print('not in a team: %s' % (', '.join(sorted(allnames - seen - {'residence', 'guardtower'})) or 'none'))
    else:
        t = sys.argv[1]
        print(brief(t, '/home/user/wt-mcpack-%s' % t, 'feat/mcpack-%s' % t))
