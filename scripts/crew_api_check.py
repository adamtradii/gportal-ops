#!/usr/bin/env python3
# VENDORED COPY of adamtradii/tfgworkers lab/api_check.py (commit 42550a22), so the TFG updater can check the crew jar
# against a NEW pack before installing it (tfgworkers is a separate private repo). Keep it in sync by hand.
"""Does every TFC member the crew jar calls exist in the TFC the pack really runs?  (2026-10-27, 0.13.17 move)

TFG ships TFC as a fork bundled INSIDE TerraFirmaGreg-Core (config/crash_assistant/modlist.json: modId tfc, 3.2.25 in
0.13.15, 3.2.28 in 0.13.17), while mod/build.gradle compiles against Modrinth's upstream jar. A method the fork lacks is a
NoSuchMethodError in the server thread (TFCAnimalProperties.isFood, 2026-10-27 06:51 PT). This script reads the crew jar's
constant-pool member references (javap -c) and resolves each one against the bundled TFC jar, walking superclasses and
interfaces inside TFC. A reference that only an outside type (Minecraft, Forge, Java) could satisfy is listed as
`unverified`; a reference nothing can satisfy is MISSING and the script exits 1.

usage: api_check.py <crew.jar> <tfc.jar> [more_prefix ...]
"""
import re, subprocess, sys, zipfile

crew, tfc = sys.argv[1], sys.argv[2]
PREFIXES = ["net/dries007/tfc/"] + sys.argv[3:]

def javap(cp, classes, flags):
    out = ""
    for i in range(0, len(classes), 150):
        r = subprocess.run(["javap", *flags, "-cp", cp, *classes[i:i + 150]], capture_output=True, text=True)
        out += r.stdout
    return out

names = [n[:-6].replace("/", ".") for n in zipfile.ZipFile(crew).namelist() if n.endswith(".class") and n.startswith("dev/adamtradii/")]
code = javap(crew, names, ["-c", "-p"])
REF = re.compile(r"//\s+(Method|InterfaceMethod|Field)\s+([^.\s]+(?:/[^.\s]+)*)\.([^:\s]+):(\S+)")
refs = {}   # (owner, name, desc) -> kind
for m in REF.finditer(code):
    kind, owner, name, desc = m.groups()
    owner = owner.strip('"')
    if any(owner.startswith(p) for p in PREFIXES):
        refs[(owner, name, desc)] = kind
print(f"crew classes: {len(names)}; distinct TFC member refs: {len(refs)}")

tfc_classes = {n[:-6] for n in zipfile.ZipFile(tfc).namelist() if n.endswith(".class")}
owners = sorted({o for o, _, _ in refs})
missing_classes = [o for o in owners if o not in tfc_classes]
cache = {}   # class -> (members set of (name, desc), supers list)

def load(classes):
    todo = [c for c in classes if c not in cache and c in tfc_classes]
    text = javap(tfc, [c.replace("/", ".") for c in todo], ["-p", "-s"])
    # javap prints one block per class: header line then members each followed by '    descriptor: ...'
    blocks = re.split(r"(?m)^(?=(?:Compiled from .*\n)?(?:public |protected |private |abstract |final |static |sealed )*(?:class|interface|enum|@interface|record) )", text)
    for b in blocks:
        h = re.search(r"(?m)^(?:(?:public|protected|private|abstract|final|static|sealed) )*(?:class|interface|enum|record|@interface) ([^\s<{]+)(?:<[^{]*?>)?(?: extends ([^{]+?))?(?: implements ([^{]+?))?\s*\{", b)
        if not h: continue
        cname = h.group(1).replace(".", "/")
        sup = []
        for g in (h.group(2), h.group(3)):
            if g:
                sup += [re.sub(r"<.*", "", s.strip()).replace(".", "/") for s in re.split(r",(?![^<]*>)", g)]
        mem = set()
        lines = b.splitlines()
        for i, ln in enumerate(lines):
            d = re.match(r"\s+descriptor: (\S+)", ln)
            if d and i:
                prev = lines[i - 1].strip().rstrip(";")
                nm = re.search(r"([\w$<>]+)(?:\(.*\))?(?:\s+throws .*)?$", prev)
                if nm: mem.add((nm.group(1), d.group(1)))
        cache[cname] = (mem, sup)

def resolve(owner, name, desc, seen=None):
    seen = seen if seen is not None else set()
    if owner in seen: return "no"
    seen.add(owner)
    if owner not in tfc_classes:
        return "outside"
    load([owner])
    if owner not in cache: return "outside"
    mem, sup = cache[owner]
    if (name, desc) in mem or name == "<init>" and (name, desc) in mem: return "ok"
    res = "no"
    for s in sup:
        r = resolve(s, name, desc, seen)
        if r == "ok": return "ok"
        if r == "outside": res = "outside"
    return res

load(owners)
missing, unverified = [], []
for (o, n, d), k in sorted(refs.items()):
    if o in missing_classes:
        missing.append((o, n, d, "CLASS MISSING")); continue
    r = resolve(o, n, d)
    if r == "no": missing.append((o, n, d, k))
    elif r == "outside": unverified.append((o, n, d, k))
for o in missing_classes:
    print("MISSING CLASS", o)
for o, n, d, k in missing:
    print(f"MISSING {k}: {o}.{n}{d}")
print(f"unverified (inherited from outside TFC, expected fine): {len(unverified)}")
for o, n, d, k in unverified[:40]:
    print(f"  {o}.{n}{d}")
print(f"RESULT: {'FAIL' if missing else 'OK'} ({len(refs) - len(missing) - len(unverified)} resolved in TFC, {len(unverified)} unverified, {len(missing)} missing)")
sys.exit(1 if missing else 0)
