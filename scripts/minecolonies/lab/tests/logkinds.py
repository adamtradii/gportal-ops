"""Kinds of log lines, counted: every line of a server log that is WARN or ERROR, or names structurize / minecolonies / a missing structure / an exception.
  logkinds.py <log|log.gz> [<baseline log|log.gz>]     with a baseline: only what the baseline does not have, then what both have"""
import collections, gzip, re, sys
KNOWN = [  # lines that only the harness causes (see HARNESS.md)
    (r"Adding fakeplayer as \(important\) subscriber", "harness: a building placed without a real player"),
    (r"Handling Survival Placement in Colony", "harness: lab place"),
    (r"labharness|LAB-(OK|FAIL)|lab: colony", "harness"),
    (r"Can't keep up!", "lab machine shared by several programs"),
]


def kind(msg):
    msg = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{20,}", "<uuid>", msg)
    msg = re.sub(r"\b(Lab build|LabBare\d*|LabOwner\d*) ?[0-9a-f]*\b", "<lab>", msg)
    msg = re.sub(r"-?\d+(\.\d+)?", "#", msg)
    msg = re.sub(r"/[^ ,]*/", "/../", msg)
    msg = re.sub(r"(of type|blockhut)\s*[a-z]+", r"\1 <hut>", msg)
    msg = re.sub(r"(Registered structure pack:).*", r"\1 <pack>", msg)
    return msg[:230]


def read(path):
    out, first, last = collections.Counter(), {}, None
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            m = re.match(r"\[[^\]]*\] \[([^\]]*)/(\w+)\] \[([^\]]*)\]: (.*)", line)
            if m:
                thread, level, who, msg = m.groups()
                last = None
                if level in ("WARN", "ERROR", "FATAL") or re.search(r"structurize|minecolonies|domum|blockui|multipiston|[Cc]ouldn't find|Exception", who + " " + msg, re.I):
                    if any(re.search(p, msg) for p, _ in KNOWN):
                        k = ("known", "", "", next(w for p, w in KNOWN if re.search(p, msg)))
                    else:
                        k = (level, who.split("/")[0], "", kind(msg))
                    out[k] += 1
                    first.setdefault(k, line[:400])
                    last = k
            elif last and last[0] != "known" and re.match(r"(\S+(Exception|Error))\b|Caused by", line):
                k = (last[0], last[1], "trace", kind(line))
                out[k] += 1
                first.setdefault(k, line[:400])
    return out, first


a, fa = read(sys.argv[1])
b, fb = read(sys.argv[2]) if len(sys.argv) > 2 else (collections.Counter(), {})
print(sys.argv[1], sum(a.values()), "lines of", len(a), "kinds")
if len(sys.argv) > 2:
    print("baseline", sys.argv[2], sum(b.values()), "lines of", len(b), "kinds")
print("--- only here" if b else "--- all")
for k, n in sorted(a.items(), key=lambda kv: (kv[0][0] != "ERROR", kv[0][0], -kv[1])):
    if k not in b:
        print("%6d %s" % (n, " ".join(v for v in k if v)[:300]))
if b:
    print("--- in both (here / baseline)")
    for k, n in sorted(a.items(), key=lambda kv: (kv[0][0] != "ERROR", kv[0][0], -kv[1])):
        if k in b:
            print("%6d / %6d %s" % (n, b[k], " ".join(v for v in k if v)[:220]))
    print("--- only in the baseline")
    for k, n in sorted(b.items(), key=lambda kv: (kv[0][0] != "ERROR", kv[0][0], -kv[1])):
        if k not in a:
            print("%6d %s" % (n, " ".join(v for v in k if v)[:220]))
