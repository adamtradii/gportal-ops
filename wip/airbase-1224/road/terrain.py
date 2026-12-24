"""Derive from the newest world copy: natural ground height G, top block TOP, built-block list, tree columns. Cached in terr.npz."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/road')
from base import *; from classify import kind
k=np.array([kind(n) for n in names]); isg=k=='ground'; isb=k=='built'; isv=k=='veg'; isf=k=='fluid'
Wa=np.asarray(W); NY=Wa.shape[0]
Mg=isg[Wa]; G=(NY-1-np.argmax(Mg[::-1],0)).astype(np.int16); G[~Mg.any(0)]=-1; del Mg         # highest natural-ground block
Ms=(Wa!=0)&~isf[Wa]&~isv[Wa]; TOPS=(NY-1-np.argmax(Ms[::-1],0)).astype(np.int16); del Ms    # highest solid non-plant block (ground or built)
Mn=Wa!=0; TOP=(NY-1-np.argmax(Mn[::-1],0)).astype(np.int16); del Mn                           # highest non-air block (incl. trees, water)
Mw=isf[Wa]; WTOP=(NY-1-np.argmax(Mw[::-1],0)).astype(np.int16); WTOP[~Mw.any(0)]=-1; del Mw   # highest fluid block
by,bz,bx=np.nonzero(isb[Wa]); bi=Wa[by,bz,bx]                                                 # every 'built' block
tree=np.array([n.endswith('_log') or n.endswith('leaves') for n in names])
Mt=tree[Wa]; logc=np.array([n.endswith('_log') for n in names])[Wa]
yy=np.arange(NY)[:,None,None]
treecol=(Mt&(yy>G[None])).any(0); logcol=(logc&(yy>G[None])).any(0)
np.savez(R+'terr.npz',G=G,TOPS=TOPS,TOP=TOP,WTOP=WTOP,by=by.astype(np.int16),bz=bz.astype(np.int16),bx=bx.astype(np.int16),bi=bi,treecol=treecol,logcol=logcol)
print('built blocks',len(by),'tree cols',int(treecol.sum()),'log cols',int(logcol.sum()))
