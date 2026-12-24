"""Planned in-box terrain WITHOUT any road: runs the terrain part of the lead's generator (read-only: lines up to 'H=np.where(box,H,N0)')
in a private namespace and saves it. Nothing of the generator is edited and no zip is written."""
import sys,numpy as np
S='/tmp/claude-0/s/964308353904/scratchpad/'
src=open(S+'terra/gen2.py').read()
cut=src.index('# road: cut/fill'); ns={}
exec(compile(src[:cut],'gen2-terrain-part','exec'),ns)
np.savez(S+'road/planbase.npz',Hpre=ns['H'].astype(np.float32),F=ns['F'],D=ns['D'].astype(np.float32),box=ns['box'],N0old=ns['N0'].astype(np.int16),art_old=ns['art'],GX=ns['GX'],GZ=ns['GZ'])
print('saved',ns['H'].shape,'GX',ns['GX'],'GZ',ns['GZ'])
