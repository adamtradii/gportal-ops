"""what a hand (or the pack) adds to the blocks: liquids to pour, levers, chests. PLAN coordinates (x east, y up, z south; world = plan + (-1057, 50, 4754))"""
L, WA = 'lava', 'water'
LIQUIDS = [   # (cell, liquid, where, what stands still without it)
 ((11, 6, 5), L, 'iron bay, beside the extruder', 'iron'), ((12, 3, 6), L, 'iron bay, slot in front of the fan', 'iron'),
 ((18, 6, 5), L, 'copper bay, beside the extruder', 'copper'), ((19, 3, 6), L, 'copper bay, slot in front of the fan', 'copper'),
 ((25, 6, 5), L, 'zinc bay, beside the extruder', 'zinc'), ((26, 3, 6), L, 'zinc bay, slot in front of the fan', 'zinc'),
 ((32, 6, 5), L, 'gold bay, beside the extruder', 'gold'), ((33, 3, 6), L, 'gold bay, slot in front of the fan', 'gold'),
 ((11, 6, -6), L, 'alloy bay, beside the iron extruder', 'alloy'), ((11, 5, -2), L, 'alloy bay, glass box in front', 'alloy'), ((11, 5, -4), WA, 'alloy bay, slot behind the andesite extruder', 'alloy'),
 ((18, 6, -5), L, 'gravel bay, beside the extruder (west)', 'gravel'), ((20, 6, -5), WA, 'gravel bay, beside the extruder (east)', 'gravel'),
 ((25, 6, -5), WA, 'sand bay, beside the extruder', 'sand'),
 ((32, 6, -5), WA, 'glass bay, beside the extruder', 'glass'), ((33, 3, -6), L, 'glass bay, slot in front of the fan', 'glass'),
 ((4, 3, -6), WA, 'engine room, slot above the water wheel', 'fuel pumps'),
 ((41, 1, 3), WA, 'pool in the farm hall', 'cardboard'), ((42, 1, 4), WA, 'pool in the farm hall', 'cardboard'),
 ((47, 6, -5), L, 'bone meal extruder, west side', 'bone meal'),
 ((52, 1, 0), L, 'overflow pit', 'burns surplus crops'),
 ((45, 9, -4), WA, 'field', 'farm'), ((53, 9, -4), WA, 'field', 'farm'), ((45, 9, 4), WA, 'field', 'farm'), ((53, 9, 4), WA, 'field', 'farm')]
OPTIONAL = [((49, 6, -5), 'garnished:garnish', 'bone meal extruder, east side (1 bucket of Liquid Garnish)', 'bone meal')]
LEVERS = [((13, 5, 9), 'iron'), ((20, 5, 9), 'copper'), ((27, 5, 9), 'zinc'), ((34, 5, 9), 'gold'), ((13, 5, -9), 'alloy'), ((20, 5, -9), 'gravel'), ((27, 5, -9), 'sand'), ((34, 5, -9), 'glass'),
          ((46, 5, -9), 'biodiesel'), ((48, 5, -9), 'bone meal'), ((46, 5, 9), 'food and engine fuel (kitchen fan, cardboard)'), ((42, 4, 10), 'farm arm'), ((47, 5, 1), 'wheat into the wheat chest')]
START_ON = ('biodiesel', 'bone meal', 'food and engine fuel', 'farm arm')
STOP = [((38, 11, -1), 'farm arm (lever beside the field; on = arm stands)')]
M, CR = 'minecraft:', 'create:'
OUTPUTS = [('iron', (12, 1, 2), [M+'iron_ingot', M+'iron_nugget']), ('copper', (19, 1, 2), [M+'copper_ingot', CR+'copper_nugget']), ('zinc', (26, 1, 2), [CR+'zinc_ingot', CR+'zinc_nugget']), ('gold', (33, 1, 2), [M+'gold_ingot', M+'gold_nugget', 'createaddition:electrum_nugget']),
           ('alloy', (12, 1, -3), [CR+'andesite_alloy', CR+'crushed_raw_iron']), ('gravel', (19, 1, -2), [M+'gravel']), ('sand', (26, 1, -2), [M+'sand']), ('glass', (33, 1, -2), [M+'glass']),
           ('wheat', (47, 1, 0), [M+'wheat']), ('food', (49, 1, 0), [M+'baked_potato']), ('cardboard', (46, 1, 5), [CR+'cardboard'])]
