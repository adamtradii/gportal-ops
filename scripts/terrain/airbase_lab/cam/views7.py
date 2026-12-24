"""python3 views7.py <tag> [set ...]   sets: wall tree coast south line lane pond road air"""
import sys
from cam import *
tag=sys.argv[1]; want=sys.argv[2:] or ['wall','tree','coast','south','line','lane','pond','road','air']
SETS={
 'wall':(('driving out of the yard',(-1172,71.6,4855),(-1150,70,4846)),('standing on the pad, N side',(-1178,70.6,4848),(-1162,68,4842)),('10 up over the pad',(-1180,80,4856),(-1160,67,4842)),('S side: from the pad SE part',(-1172,70.6,4861),(-1160,69,4867))),
 'tree':(('road at the apron mouth',(-1149,70.6,4806),(-1161,84,4780)),('from the E, 88 up',(-1143,88,4776),(-1165,92,4775)),('air 40 up, from the E',(-1128,104,4790),(-1163,86,4776)),('from the N at the wood',(-1150,78,4752),(-1163,88,4775))),
 'coast':(('air over the runway fence looking SE at z 4700..4750',(-972,95,4690),(-948,60,4728)),('on the beach at z 4690 looking S',(-956,66,4692),(-953,63,4712)),('from a boat',(-932,66,4722),(-958,64,4722)),('air from the sea',(-915,92,4722),(-955,62,4722))),
 'south':(('south coast from the sea',(-1040,80,5130),(-1040,64,5070)),('SE corner from the sea',(-925,84,5120),(-965,64,5065)),('SW cove',(-1025,82,5104),(-1050,64,5078)),('pilot view from the S',(-998,110,5134),(-1000,69,4990))),
 'line':(('outside the SW fence corner looking S',(-1058,73,4926),(-1062,70,4990)),('from the taxiway over the fence, looking W',(-1048,76,4965),(-1075,69,4965)),('air, looking N',(-1060,95,5010),(-1060,70,4960)),('north side',(-1058,72,4742),(-1061,71,4700))),
 'lane':(('air over the lane looking N',(-1145,110,4745),(-1146,72,4695)),('in the lane',(-1146,74,4736),(-1146,75,4690)),('air from the E',(-1110,105,4700),(-1150,72,4700)),('in the new wood',(-1118,75,4708),(-1150,76,4695))),
 'pond':(('pond from the E',(-1146,76,4992),(-1164,61,4992)),('air over the pond',(-1150,84,5002),(-1163,60,4990)),('valley looking N',(-1158,70,5012),(-1160,62,4985)),('valley looking S',(-1156,74,4965),(-1160,62,4995))),
 'road':(('gate to yard',(-1131,72,4843),(-1165,69,4855)),('yard to gate',(-1170,70.6,4855),(-1132,71,4843)),('air over the junction',(-1150,95,4870),(-1150,69,4830)),('road to the door',(-1149,70.6,4832),(-1152,72,4790))),
 'air':(('from the SW',(-1240,150,4990),(-1140,69,4840)),('from the NW',(-1235,150,4680),(-1130,69,4800)),('from the NE',(-905,140,4560),(-1040,69,4720)),('from the SE',(-905,140,5130),(-1040,69,4960)))}
for k in want:
    ims=[]
    for t,e,l in SETS[k]: im=shot(tag,e,l,None,900,560,80); label(im,'%s: %s %s'%(tag,t,e)); ims.append(im)
    stack([stack(ims[i:i+2],True) for i in range(0,4,2)]).save(D+'pic/%s_%s.png'%(tag,k)); print('pic/%s_%s.png'%(tag,k))
