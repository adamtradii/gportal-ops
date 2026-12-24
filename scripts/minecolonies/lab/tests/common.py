"""Shared by the test programs of the lab: labtest.py as T, the lab folder, a leased site, blueprints."""
import json, os, sys
TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # scripts/minecolonies
sys.path.insert(0, TOOLS)
import labtest as T
LAB = os.environ.get("MC_LAB") or T.DEFAULT_LAB


def open_lab(pack=None, bare=False, site=True):
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate 100")
    sv = T.Server(LAB, ctl)
    name, lease = T.stage_pack(sv, T.find_pack(pack), False) if pack else (None, None)
    s = T.Site.lease(sv, bare) if site else None
    return sv, name, s
