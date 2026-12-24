"""the reviewer's own replay and checks (replay9, t12, t15b; read-only) on my newest pack over the finished airbase world"""
import sys, pickle, os, runpy
sys.dont_write_bytecode=True; HP='/tmp/claude-0/s/964308353904/scratchpad/wf/evening/hill-place/'; ME='/tmp/claude-0/s/964308353904/scratchpad/base/build/tmp/hp/'; sys.path.insert(0,HP)
S='/tmp/claude-0/s/964308353904/scratchpad/'
import rd, replay9
if sys.argv[1]=='make':
    replay9.play(ME+'z11', S+'runs/10/world/region', ME+'np.pkl'); b=rd.load(S+'runs/10/world/region',-1340,-1100,30,150,4640,4960,be=True); pickle.dump(b,open(ME+'bp.pkl','wb'),4); pickle.dump(b,open(ME+'live.pkl','wb'),4)
else:
    import base; base.D=ME; runpy.run_path(HP+sys.argv[1], run_name='__main__')
