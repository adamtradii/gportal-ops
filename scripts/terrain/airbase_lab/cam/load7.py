"""python3 load7.py <tag> pred:<gen out dir> | <region dir>     -> ../<tag>_W.npy _B.npy _n.pkl"""
import sys,pickle
import numpy as np
S='/tmp/claude-0/s/964308353904/scratchpad/'
sys.path.insert(0,S+'terra/x4'); sys.path.insert(0,S+'terra/w7')
import reg
X0,X1,Z0,Z1,Y0,Y1=-1240,-897,4520,5135,20,175
tag,src=sys.argv[1:3]
if src.startswith('pred:'):
    import picpred7
    W,n,B,bn,y0=picpred7.predicted(X0,X1,Z0,Z1,src[5:])       # y0=30
    a=np.zeros((Y1-Y0+1,)+W.shape[1:],np.int16); k=min(W.shape[0],Y1-y0+1); a[y0-Y0:y0-Y0+k]=W[:k]; a[:y0-Y0]=W[0]; W=a
    b=np.zeros(((Y1-Y0+1+3)//4,)+B.shape[1:],np.int16)
    for i in range(b.shape[0]): b[i]=B[min(max((Y0+4*i-y0)//4,0),B.shape[0]-1)]
    B=b
else: W,n,B,bn=reg.load(src,X0,X1,Z0,Z1,Y0,Y1,True,True)
np.save(S+'terra/w7/cam/%s_W.npy'%tag,W.astype(np.int16)); np.save(S+'terra/w7/cam/%s_B.npy'%tag,B); pickle.dump((n,bn,(X0,X1,Z0,Z1,Y0,Y1)),open(S+'terra/w7/cam/%s_n.pkl'%tag,'wb')); print(tag,W.shape,len(n))
