#!/usr/bin/env python3
"""pictures.py - the four pictures for the owner, drawn from the finished world of the pack (out/target.npz): python3 pictures.py [--before <region dir>] [names]"""
import sys, time
from design import *
import persp
a = sys.argv[1:]; reg = S + 'runs/6/world/region'
if '--before' in a: i = a.index('--before'); reg = a[i + 1]; a = a[:i] + a[i + 2:]
d = Design(S + 'base/joint/plan_phase1.json', reg).build(); s = d.v.sc; O = S + 'base/build/'; c = s.crop(-1310, -1125, 60, 120, 4670, 4930)
V = {'preview_street': ((-1206.5, 70.7, 4846.5), (-1207.5, 71.6, 4800), 80), 'preview_drive': ((-1170, 70.7, 4786.5), (-1206, 72, 4787), 80), 'preview_door': ((-1138.5, 70.7, 4790), (-1163, 76.6, 4785.8), 78), 'preview_street3': ((-1201.0, 70.7, 4859.5), (-1240, 71.2, 4857), 80),
     'preview_main': ((-1150, 73, 4884), (-1185, 69, 4871), 80)}
for k, (e, l, f) in V.items():
    if not a or k in a: persp.shot(c, O + k + '.png', eye=e, look=l, fov=f, far=300)
if not a or 'preview_lots' in a: R.picture(s.crop(-1230, -1130, 60, 104, 4836, 4930), O + 'preview_lots.png', yaw=325, pitch=35, size=(1700, 1200), detail=4, light='day')
if not a or 'preview_plan' in a: R.picture(s.crop(-1306, -1130, 64, 96, 4686, 4930), O + 'preview_plan.png', yaw=0, pitch=90, size=(1500, 2000), detail=2, light='inside', cut_above=78)
