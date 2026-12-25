"""put_station.py: driver for the lab farm: puts the oil station's file into the building pack of the test server (the tool reads it at the moment of the paste)"""
import glob, os, shutil
here = os.path.dirname(os.path.abspath(__file__)); d = getattr(farm, 'd', None) or getattr(farm.srv, 'd', None)
root = [os.path.dirname(p) for p in glob.glob(os.path.join(d, 'blueprints', '*', 'pack.json'))]; print('building packs on the server:', root)
for r in root:
    os.makedirs(os.path.join(r, 'decorations', 'oil'), exist_ok=True); shutil.copy(os.path.join(here, 'oil_station.blueprint'), os.path.join(r, 'decorations', 'oil', 'oil_station.blueprint')); print('station put into', r)
assert root
