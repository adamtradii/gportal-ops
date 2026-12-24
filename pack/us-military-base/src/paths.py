"""All folders in one place, relative to this file. Forward slashes everywhere, also on Windows."""
import glob, os
SRC = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/')
HOME = os.path.dirname(SRC)
DATA = SRC+'/data/'                       # block state tables for Minecraft 1.21.1 and the mods
OUT = HOME+'/build/blueprints'            # written by build.py
ASSETS = HOME+'/build/assets'             # icons
DIST = HOME+'/dist'                       # written by pack.py: the folder and zip for the server
def files(root=OUT, pattern='**/*.blueprint'):
    root = root.replace('\\', '/').rstrip('/')
    return sorted(p.replace('\\', '/') for p in glob.glob(glob.escape(root)+'/'+pattern, recursive=True))
