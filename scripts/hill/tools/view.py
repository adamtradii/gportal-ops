"""view.py <scene.pkl> <out.png> ex ey ez lx ly lz fov [x0 x1 y0 y1 z0 z1]"""
import sys, pickle
sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/build'); sys.path.insert(0,'/tmp/claude-0/s/964308353904/scratchpad/base/v2')
import render3d as R, persp
def load(p):
    x0,y0,z0,ids,states,_=pickle.load(open(p,'rb')); s=R._S.Scene(x0,y0,z0,(1,1,1)); s.ids=ids; s.states=states; s.index={n:i for i,n in enumerate(states)}; return s
if __name__=='__main__':
    a=sys.argv; s=load(a[1]); v=[float(q) for q in a[3:]]; b=[int(q) for q in v[7:13]] if len(v)>=13 else [int(v[0])-75,int(v[0])+75,60,118,int(v[2])-75,int(v[2])+75]
    persp.shot(s.crop(*b),a[2],eye=v[:3],look=v[3:6],fov=v[6],far=300)
