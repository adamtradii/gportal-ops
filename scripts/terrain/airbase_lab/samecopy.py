#!/usr/bin/env python3
"""is this world copy the one the pack was built from?   python3 samecopy.py <placement.json> <copy folder>"""
import sys,json,hashlib,os
b=json.load(open(sys.argv[1])).get('built_from',{}).get('region_sha256',{}); d=sys.argv[2]+'/region'
now={q:hashlib.sha256(open(os.path.join(d,q),'rb').read()).hexdigest() for q in sorted(os.listdir(d)) if q.endswith('.mca')}
if b==now: print('PASS: the pack was built from exactly this copy (%d region files)'%len(b)); sys.exit(0)
print('TEST FAILED: the pack was NOT built from this copy; different files:',[q for q in sorted(set(b)|set(now)) if b.get(q)!=now.get(q)]); sys.exit(1)
