#!/usr/bin/env python3
"""hungry.py <n> <slot> [points]: helper beside `rehearse.py <n> --stages day,day`: in the morning of that slot every colonist gets an almost empty stomach, so that two days are enough to see whether they find the mess hall"""
import json, sys, time, os; H = os.path.dirname(os.path.abspath(__file__)); n, slot = sys.argv[1], int(sys.argv[2]); v = sys.argv[3] if len(sys.argv) > 3 else '2'; t = time.time(); lab = os.path.dirname(H) + '/lab-dress'
while time.time() - t < 3000:
    try: D = [d for d in json.load(open('%s/runs/%s/facts.json' % (H, n))).get('days', []) if d['slot'] == slot]
    except ValueError: D = []
    if D and 0 <= D[-1]['time'] <= 3500:
        with open(lab + '/in', 'w') as f: f.write('dress hunger %s\n' % v)
        print(time.strftime('%T', time.gmtime()), 'sent at time', D[-1]['time'], 'of slot', slot, flush=True); time.sleep(3); print([l[-120:] for l in open(lab + '/out.txt', errors='replace').read().split('\n') if 'DRESS hunger' in l or 'dress hunger' in l][-2:]); break
    time.sleep(1)
