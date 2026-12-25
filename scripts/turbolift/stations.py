"""The one list of the turbolift's stations. One more station = one more line (docs/airbase/TURBOLIFT.md, "How to change it") and then `/function turbolift:start` once.
number, name on the panel, centre x, floor block y, centre z, door looks to (n e s w), column and row on the panel, when it may be built (commands of `execute`, all must be true)"""
OIL=('if block -1106 75 4724 createdieselgenerators:pumpjack_bearing',)                                       # the pump of the finished oil station (read in a finished test world); the oil pack keeps this land loaded
FACTORY=('if data storage factory:base {done:1b}','unless data storage factory:base {run:1b}')
GONE={5:('unless data storage factory:base {done:1b}','if data storage factory:base {run:1b}')}                         # a place that can be taken away again (the factory has an undo of its own): (the place is gone, somebody works there right now). While it is gone nobody rides there, its name is on no panel, and the next start takes its cabin away
LATER=()                                                                                                    # in the list, but not in this version of the pack: this place waits for a version of its own
STATIONS=[
 (1,'Great Hall',   -1258, 68,4946,'n',0,0,()),
 (2,'Machine hall', -1260, 68,4782,'n',0,1,()),
 (3,'Supply depot', -1235, 68,4848,'s',0,2,()),                                                                # at the street in front of the depot, beside the parking places; the rock west of it belongs to the power station's lift 3
 (4,'Hilltop',      -1247,103,4908,'w',0,3,()),
 (5,'Factory',      -1252, 43,4922,'e',0,4,FACTORY),
 (6,'Headquarters', -1166, 69,4913,'s',1,0,()),
 (7,'Hangars',      -1127, 69,4789,'e',1,1,()),                                                                # on the lawn at the west fence, opposite of the alley between the hangars (in the alley it would have closed the way from the street to the airfield)
 (8,'Fuel towers',  -1079, 69,4909,'n',1,2,()),
 (9,'South gate',   -1096, 69,5021,'n',1,3,()),
 (10,'Oil station', -1109, 69,4746,'e',1,4,OIL),
]
