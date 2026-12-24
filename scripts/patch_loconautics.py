#!/usr/bin/env python3
"""Turn off Loconautics' broken Create Big Cannons hook, in the jar only.

Crash 2026-12-23 21:34:42: loconautics 0.1.4BETA CbcTrainCompat.onShellImpact reads ProjectileContext.projectile, a field
that Create Big Cannons has only from 5.11.4 on; the pack ships 5.11.3, so every cannon hit was a NoSuchFieldError. The
read comes before the mod's own config checks, so no setting helps. The fix empties the mixin list of
loconautics.cbc.mixins.json (lost: cannon hits no longer knock or derail Loconautics trains). Not needed with CBC >= 5.11.4.

usage: patch_loconautics.py <original.jar> <patched.jar>
"""
import sys, zipfile, json, copy
src,dst=sys.argv[1:3]; F='loconautics.cbc.mixins.json'
a=zipfile.ZipFile(src); b=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED); n=0
for i in a.infolist():
    d=a.read(i.filename)
    if i.filename==F:
        j=json.loads(d); assert j['mixins']==['AbstractCannonProjectileDerailMixin']; j['mixins']=[]; d=json.dumps(j,indent=2).encode(); n+=1
    k=copy.copy(i); k.compress_type=i.compress_type
    b.writestr(k,d)
b.close(); assert n==1
x=zipfile.ZipFile(dst); a=zipfile.ZipFile(src); assert x.testzip() is None and x.namelist()==a.namelist()
ch=[k for k in a.namelist() if a.read(k)!=x.read(k)]; assert ch==[F]; print('changed only',ch)
