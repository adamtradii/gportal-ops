"""The building program: every MineColonies hut and what it is on this base.

One row per hut: file base name, folder, levels, the base's name for it, the airbase building type it copies
(shape), the outside size at level 1 and level 5 (wall lines, width x depth; guidance, not law), and the idea.
`python3 program.py` prints the table and which rows have no building module yet.

Shapes (see CONTRACT.md section 3): hut = gable barracks hut · block = flat deepslate-roofed block ·
shed = arched hangar-type shed · bays = flat-roofed open vehicle bays (motor pool) · tower · yard = fenced compound
with a small hut · bunker = stone-brick room under a grass mound · tech = white concrete with a red band.
"""

ROWS = [
    # family core -------------------------------------------------------------------------------------------------
    dict(hut='townhall', name='townhall', dir='fundamentals', levels=5, family='core', title='Base Headquarters',
         shape='block', l1='13x9, 1 storey', l5='25x15, 2 storeys',
         idea='Command post: front desk, map room (cartography tables, lecterns), commander\'s office upstairs; '
              'flagpole with the flag on the forecourt from level 2; roof aerial at level 5.'),
    dict(hut='builder', name='builder', dir='fundamentals', levels=5, family='core', title='Engineer Shop',
         shape='shed', l1='9x9', l5='15x19',
         idea='Combat-engineer workshop: open work bay with hazard-striped door, benches (crafting table, stonecutter), '
              'material racks along the walls, a fenced material yard beside it at higher levels.'),
    dict(hut='citizen', name='residence', dir='fundamentals', levels=5, family='core', title='Crew Quarters',
         type='minecolonies:residence', shape='hut', l1='9x7', l5='9x15', idea='DONE: buildings/residence.py'),
    dict(hut='tavern', name='tavern', dir='fundamentals', levels=3, family='core', title='Visitor Center and Canteen',
         shape='hut', l1='11x11', l5='11x19 (level 3)',
         idea='Reception desk and canteen tables in front, four guest bunks behind a partition; the place recruits arrive.'),
    dict(hut='cook', name='cook', dir='fundamentals', levels=5, family='core', title='Mess Hall',
         shape='hut', l1='9x9', l5='13x21',
         idea='Serving line with the kitchen (furnaces/smokers) at the back, rows of tables with stools in front.'),
    dict(hut='hospital', name='hospital', dir='fundamentals', levels=5, family='core', title='Base Clinic',
         shape='tech', l1='9x9', l5='15x17',
         idea='White concrete with the red band; ward with beds along the walls, dispensary (brewing stand, barrels). '
              'No red cross emblem anywhere.'),
    dict(hut='lumberjack', name='lumberjack', dir='fundamentals', levels=5, family='core', title='Forestry Detail',
         shape='yard', l1='7x7 hut', l5='13x13 yard with hut',
         idea='Small hut with a covered log store and chopping yard; stacked spruce logs, sapling crates.'),
    # family logistics ---------------------------------------------------------------------------------------------
    dict(hut='warehouse', name='warehouse', dir='craftsmanship/storage', levels=5, family='logistics',
         title='Supply Depot', shape='shed', l1='15x15', l5='25x31',
         idea='The hangar as a warehouse: arched roof, deepslate ribs, big hazard-striped door, rows of racks with '
              'forklift aisles, loading apron in front. The centre of the base\'s automation: make it roomy.'),
    dict(hut='deliveryman', name='deliveryman', dir='craftsmanship/storage', levels=5, family='logistics',
         title='Motor Pool Dispatch', shape='bays', l1='9x9, one bay', l5='19x16, two bays (the airbase motor pool)',
         idea='Courier base: open vehicle bay(s) with iron-block lintel and hazard threshold, dispatch office, bunk.'),
    dict(hut='mechanic', name='mechanic', dir='craftsmanship/metallurgy', levels=5, family='logistics',
         title='Vehicle Workshop', shape='shed', l1='9x11', l5='15x21',
         idea='Arched workshop: inspection pit line in yellow, tool benches (smithing table, anvil, stonecutter), parts racks.'),
    dict(hut='blacksmith', name='blacksmith', dir='craftsmanship/metallurgy', levels=5, family='logistics',
         title='Armory', shape='bunker', l1='7x9', l5='13x15',
         idea='Stone-brick secure store with a forge corner (anvil, blast furnace), weapon racks; heavy look, wooden '
              'door for the workers.'),
    dict(hut='smeltery', name='smeltery', dir='craftsmanship/metallurgy', levels=5, family='logistics',
         title='Foundry', shape='block', l1='9x9', l5='15x15',
         idea='Furnace line on the back wall under a deepslate chimney stack per furnace, ore and ingot racks, stone floor.'),
    dict(hut='sawmill', name='sawmill', dir='craftsmanship/carpentry', levels=5, family='logistics',
         title='Carpentry Shop', shape='hut', l1='9x9', l5='13x19',
         idea='Open-sided timber shed end (spruce posts) with saw bench, lumber stacks, finished-goods racks.'),
    dict(hut='fletcher', name='fletcher', dir='craftsmanship/carpentry', levels=5, family='logistics',
         title='Ordnance Shop', shape='hut', l1='7x9', l5='11x15',
         idea='Small arms and ammunition workshop: fletching tables, target board on the wall, crates.'),
    # family industry ----------------------------------------------------------------------------------------------
    dict(hut='stonemason', name='stonemason', dir='craftsmanship/masonry', levels=5, family='industry',
         title='Masonry Shop', shape='yard', l1='9x9', l5='15x17',
         idea='Stone yard with cut-stone stacks, a roofed bench area (stonecutter), racks.'),
    dict(hut='stonesmeltery', name='stonesmeltery', dir='craftsmanship/masonry', levels=5, family='industry',
         title='Kiln House', shape='block', l1='9x9', l5='15x15',
         idea='Row of kilns (furnaces) in stone-brick housings with deepslate stacks, raw and fired stock racks.'),
    dict(hut='crusher', name='crusher', dir='craftsmanship/masonry', levels=5, family='industry',
         title='Rock Crusher', shape='tech', l1='7x9', l5='13x15',
         idea='White-and-red plant: raised hopper tower, conveyor ramp (slabs), gravel and sand bins.'),
    dict(hut='sifter', name='sifter', dir='craftsmanship/masonry', levels=5, family='industry',
         title='Screening Plant', shape='tech', l1='7x9', l5='11x15',
         idea='Open-sided screen shed with bins for the sorted material.'),
    dict(hut='concretemixer', name='concretemixer', dir='craftsmanship/luxury', levels=5, family='industry',
         title='Concrete Batch Plant', shape='tech', l1='9x9', l5='13x17',
         idea='White silo with the red band over the mixer trough, powder store, hardstanding. Makes the base\'s own '
              'concrete, so it matters.'),
    dict(hut='glassblower', name='glassblower', dir='craftsmanship/luxury', levels=5, family='industry',
         title='Glassworks', shape='block', l1='9x9', l5='13x15',
         idea='Furnace hall with sand bins and a glazed front (bigger window bands than elsewhere).'),
    dict(hut='dyer', name='dyer', dir='craftsmanship/luxury', levels=5, family='industry',
         title='Paint Shop', shape='hut', l1='7x9', l5='11x15',
         idea='Paint store and spray bay: cauldrons, coloured-wool sample wall, drying racks.'),
    dict(hut='baker', name='baker', dir='craftsmanship/luxury', levels=5, family='industry',
         title='Bakery', shape='hut', l1='7x9', l5='11x15',
         idea='Ovens (furnaces/smokers) on the back wall, flour store, counter to the front.'),
    dict(hut='kitchen', name='kitchen', dir='craftsmanship/luxury', levels=5, family='industry',
         title='Field Kitchen', shape='hut', l1='7x9', l5='11x15',
         idea='Cook-house that feeds the mess hall: stoves, prep tables, cold store.'),
    dict(hut='alchemist', name='alchemist', dir='craftsmanship/luxury', levels=5, family='industry',
         title='Chemical Laboratory', shape='tech', l1='7x9', l5='11x15',
         idea='White lab block with red band: brewing benches, sample racks, a small fenced herb/netherwart plot.'),
    # family military ----------------------------------------------------------------------------------------------
    dict(hut='guardtower', name='guardtower', dir='military', levels=5, family='military', title='Guard Tower',
         shape='tower', l1='5x5', l5='5x5, taller', idea='DONE: buildings/guardtower.py'),
    dict(hut='barracks', name='barracks', dir='military', levels=5, family='military', title='Barracks Compound',
         shape='yard', l1='21x21 compound', l5='29x29 compound',
         idea='Fenced compound with a gate, parade square with flagpole, orderly room (the barracks hut block), and '
              'positions for the barracks blocks (barrackstower huts) around the square.'),
    dict(hut='barrackstower', name='barrackstower', dir='military', levels=5, family='military', title='Barracks Block',
         shape='hut', l1='9x9', l5='9x17',
         idea='The airbase barracks hut for the guards: bunks = level, footlockers, weapons rack by the door.'),
    dict(hut='archery', name='archery', dir='military', levels=5, family='military', title='Firing Range',
         shape='yard', l1='7x17', l5='15x29',
         idea='Covered firing line (shooting positions), open lanes, target butts against an earth backstop.'),
    dict(hut='combatacademy', name='combatacademy', dir='military', levels=5, family='military',
         title='Combat Training Center', shape='yard', l1='11x13', l5='19x23',
         idea='Fenced training yard with sparring dummies, instructor hut, obstacle elements.'),
    dict(hut='gatehouse', name='gatehouse', dir='military', levels=3, family='military', title='Entry Control Point',
         shape='yard', l1='13x7', l5='21x9 (level 3)',
         idea='The airbase gate: road through the fence, guard hut beside it, hazard-striped barriers, floodlights.'),
    # family agriculture -------------------------------------------------------------------------------------------
    dict(hut='farmer', name='farmer', dir='agriculture/horticulture', levels=5, family='agriculture',
         title='Farm Detail', shape='hut', l1='7x7', l5='11x13',
         idea='Tool and seed store with a covered porch; fields are separate.'),
    dict(hut='plantation', name='plantation', dir='agriculture/horticulture', levels=5, family='agriculture',
         title='Plantation Station', shape='hut', l1='7x9', l5='11x15', idea='Store hut with drying racks; fields are separate.'),
    dict(hut='composter', name='composter', dir='agriculture/horticulture', levels=5, family='agriculture',
         title='Compost Yard', shape='yard', l1='7x7', l5='11x13', idea='Roofed row of compost barrels in a fenced yard.'),
    dict(hut='florist', name='florist', dir='agriculture/horticulture', levels=5, family='agriculture',
         title='Grounds Maintenance', shape='block', l1='7x9', l5='11x15',
         idea='Greenhouse: glazed roof bays over planting beds, potting bench.'),
    dict(hut='fisherman', name='fisherman', dir='agriculture/husbandry', levels=5, family='agriculture',
         title='Boat House', shape='hut', l1='7x7', l5='11x13', idea='Hut with a pier and net racks; needs water in front.'),
    dict(hut='beekeeper', name='beekeeper', dir='agriculture/husbandry', levels=5, family='agriculture',
         title='Apiary', shape='yard', l1='7x7', l5='11x13', idea='Hive stands among flower beds, honey store hut.'),
    dict(hut='cowboy', name='cowboy', dir='agriculture/husbandry', levels=5, family='agriculture',
         title='Cattle Pen', shape='yard', l1='11x11', l5='17x19', idea='Fenced pasture with trough and a feed hut.'),
    dict(hut='shepherd', name='shepherd', dir='agriculture/husbandry', levels=5, family='agriculture',
         title='Sheep Pen', shape='yard', l1='11x11', l5='17x19', idea='Fenced pasture with shearing shed.'),
    dict(hut='swineherder', name='swineherder', dir='agriculture/husbandry', levels=5, family='agriculture',
         title='Pig Pen', shape='yard', l1='11x11', l5='17x19', idea='Fenced sty with mud patch and feed store.'),
    dict(hut='chickenherder', name='chickenherder', dir='agriculture/husbandry', levels=5, family='agriculture',
         title='Poultry Yard', shape='yard', l1='9x9', l5='13x15', idea='Netted run (iron bars) with coop.'),
    dict(hut='rabbithutch', name='rabbithutch', dir='agriculture/husbandry', levels=5, family='agriculture',
         title='Rabbit Hutch', shape='yard', l1='9x9', l5='13x15', idea='Low hutches along a fenced run.'),
    # family education and mystic ----------------------------------------------------------------------------------
    dict(hut='library', name='library', dir='education', levels=5, family='education', title='Base Library',
         shape='block', l1='9x9', l5='15x17, 2 storeys', idea='Reading room with bookshelf stacks, study desks.'),
    dict(hut='school', name='school', dir='education', levels=5, family='education', title='Base School',
         shape='hut', l1='9x9', l5='11x19', idea='Classroom: benches facing a board, teacher\'s desk, play yard.'),
    dict(hut='university', name='university', dir='education', levels=5, family='education',
         title='Research Laboratory', shape='block', l1='11x11', l5='21x19, 2 storeys',
         idea='Lab benches, briefing theatre, archive stacks; aerials on the roof.'),
    dict(hut='enchanter', name='enchanter', dir='mystic', levels=5, family='education', title='Signals Bunker',
         shape='bunker', l1='7x9', l5='11x15',
         idea='Cipher room under the mound: bookshelf-lined, enchanting table as the cipher machine.'),
    dict(hut='graveyard', name='graveyard', dir='mystic', levels=5, family='education', title='Military Cemetery',
         shape='yard', l1='11x13', l5='19x25',
         idea='Rows of white headstones in grass, flagpole, small chapel hut for the undertaker.'),
    dict(hut='mysticalsite', name='mysticalsite', dir='mystic', levels=5, family='education', title='Memorial',
         shape='yard', l1='7x7', l5='13x13', idea='Stone memorial with flag and lanterns on a paved square.'),
    dict(hut='netherworker', name='netherworker', dir='mystic', levels=5, family='education',
         title='Nether Expedition Gate', shape='bunker', l1='9x9', l5='13x17',
         idea='Blast-walled portal chamber (obsidian frame), kit store, decontamination lobby.'),
    # family underground -------------------------------------------------------------------------------------------
    dict(hut='miner', name='miner', dir='fundamentals', levels=5, family='underground', title='Mine Head',
         shape='shed', l1='9x9', l5='13x15', idea='Pit-head building over the shaft with a hoist frame, ore racks.'),
]

SPECIAL = [
    dict(name='simplequarry', dir='infrastructure/mineshafts', family='underground', title='Quarry (small)'),
    dict(name='mediumquarry', dir='infrastructure/mineshafts', family='underground', title='Quarry (medium)'),
    dict(name='minermainshaft and the seven minerx* pieces', dir='infrastructure/mineshafts', family='underground',
         title='Mine shaft pieces'),
    dict(name='supplycamp, supplyship', dir='decorations/supplies', family='underground', title='Supply camp and ship'),
    dict(name='fields', dir='infrastructure/fields', family='agriculture', title='Farm fields and plantation fields'),
]


def _main():
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    have = set()
    try:
        import sys
        sys.path.insert(0, here)
        import build_pack
        blds, decos = build_pack.load_modules()
        have = {b['name'] for b in blds}
    except Exception as e:      # the table still prints if a module is broken
        print('could not load building modules: %s' % e)
    fam = None
    for r in ROWS:
        if r['family'] != fam:
            fam = r['family']
            print('\n== %s' % fam)
        print('%s %-14s %-26s %-28s %-6s L1 %-14s L5 %s' % ('ok ' if r['name'] in have else '-- ', r['name'], r['dir'],
                                                          r['title'], r['shape'], r['l1'], r['l5']))
    missing = [r['name'] for r in ROWS if r['name'] not in have]
    print('\n%d of %d hut buildings present; missing: %s' % (len(ROWS) - len(missing), len(ROWS), ', '.join(missing) or 'none'))


if __name__ == '__main__':
    _main()
