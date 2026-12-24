"""Shared loading for the road helper scripts: W (block index array), names, ground height, built mask, tree mask."""
import sys,re,pickle,numpy as np
S='/tmp/claude-0/s/964308353904/scratchpad/'; R=S+'road/'
X0,X1,Z0,Z1=-1440,-929,4512,5119; Y0=0
W=np.load(R+'W.npy',mmap_mode='r'); names,BE,meta=pickle.load(open(R+'W.pkl','rb'))
names=list(names)
def idx(pred): return np.array([bool(pred(n)) for n in names])
