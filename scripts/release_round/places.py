"""Where the release test works. Two folders come from the environment, both OUTSIDE of this repository (they hold logs, chat lines and saved worlds, and this repository is public):

  LAB_FARM      the folder of the lab farm's sender: farm.sh, results/<test>/, base/<start world>/ (branch lab-farm, lab/farm/sender/GUIDE.md)
  RELEASE_WORK  rounds/<round>/ (the frozen files, lists, RESULTS.txt) and logs/"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'groundpack')]


def folder(name):
    p = os.environ.get(name)
    if not p: sys.exit('%s is not set: a folder outside of this repository (see scripts/release_round/places.py)' % name)
    p = os.path.abspath(p)
    if os.path.commonpath([p, ROOT]) == ROOT: sys.exit('%s lies inside the repository: %s' % (name, p))
    return p


def farm(*a): return os.path.join(folder('LAB_FARM'), *a)
def work(*a): return os.path.join(folder('RELEASE_WORK'), *a)
def round_(rnd, *a): return work('rounds', rnd, *a)
def result(run, *a): return farm('results', run, *a)
