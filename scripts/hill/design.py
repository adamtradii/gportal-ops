#!/usr/bin/env python3
"""design.py - turns a plan (base/joint/README.md) into the finished blocks of the hill: Design(plan, region).build() fills vol.T.
Taste stands in d_core.STYLE, places in layout_phase1.py. Order: spaces -> walls and roof -> floors and roads -> details -> gates -> built roofs with earth -> outside -> life -> lamps -> seals -> checks."""
from d_core import *
from d_inside import Inside
try: from d_gates import Gates
except ImportError:
    class Gates: pass
try: from d_outside import Outside
except ImportError:
    class Outside: pass
try: from d_life import Life
except ImportError:
    class Life: pass


class Design(Core, Inside, Gates, Outside, Life):
    def build(d):
        d.spaces(); d.sweep(); d.roads = [d.along(dict(r)) for r in LAY.ROADS]; d.linings(); d.floors(); d.details()
        for step in ('gates', 'cover', 'outside', 'life', 'lotmarks', 'lamps', 'crevices', 'seals', 'finish'):
            if hasattr(d, step): getattr(d, step)()
        d.v.T[d.PROT] = d.v.B[d.PROT]; return d
