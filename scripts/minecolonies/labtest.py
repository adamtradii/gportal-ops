#!/usr/bin/env python3
"""Test a MineColonies / Structurize style pack on the real game server of the lab.

    python3 labtest.py <pack dir> [--only <name>[,<name>..]] [--jobs 4] [--lab <lab dir>] [--json out.json]
                       [--orient R90,MIR_NONE] [--as-shipped] [--keep] [--list] [--no-special]

<pack dir> is any folder with a pack.json and *.blueprint files below it (or a folder that holds exactly one such
folder). Nothing else is needed. --only takes a family ("fundamentals/builder"), the last part of its path
("builder"), one file ("fundamentals/builder3"), or a folder ("military/").
Exit code: 0 = everything passed, 1 = findings, 2 = something was not tested (the reason is printed).

What it does for every family (= all files with the same name up to the level digit)
  1. the mod's own loader reads every file of the pack; the block states it understood are compared with the raw file;
  2. level 1 is pasted on flat ground through the mod's creative path (AbstractBlockHut.setup + StructurePlacer),
     every higher level as an upgrade on the same spot, and after EVERY level
       BLOCK  the box is read back from the world and compared cell by cell with the blueprint
       STATE  same block, other properties than the blueprint says
       KEEP   a "keep the world" placeholder cell changed
       BE     a block entity is missing or has another id / other sign text
       SHAPE  the block would change its state on the next neighbour update
       POP    the block cannot stay there (canSurvive is false), or an item lies on the ground after level 1
       AGAIN  the mods' own "is this cell done" test says no: a builder would place it again on every visit
       REG    the colony's building record: type, level, max level = number of files, corners = box, schematic name,
              tags, racks, beds, furnaces and the other blocks a building registers = what the blueprint holds
  3. the highest level once turned 90 degrees and once mirrored on a fresh spot: the same checks;
  4. pieces without a hut block (decorations, roads, walls, fields, shafts, supplies): the same without REG.
  Special runs (whole pack or when selected): barracks with their towers, quarries with their pits, mine pieces in stone.

Known differences that are NOT findings (they are the mods' own doing, read from the placement handlers):
  structurize:blocksubstitution        keeps what stands there (checked: unchanged)
  structurize:blocksolidsubstitution   keeps a full block, else ground of the world (checked: a full block is there)
  structurize:blockfluidsubstitution   water of the dimension, or a waterlogged / solid block
  structurize:blocktagsubstitution     its captured block, air without one
  grass_block / dirt                   any block of #minecraft:dirt that is there already stays
  flowing water / lava cells           skipped: the paste places sources only, the flow comes later
  racks                                two single racks that touch become one double rack (variant, facing); counted
  leaves distance, hopper enabled      computed by the game
  items on the ground after an upgrade the paste breaks doors and torches of the old level like a player would; counted

Many callers can run at the same time on one server: every worker leases its own piece of land ("site", a colony of
its own) with a file lock, and every command carries a tag so that answers never mix.
"""
import argparse
import collections
import contextlib
import errno
import fcntl
import hashlib
import importlib.util
import json
import multiprocessing
import os
import queue
import re
import shutil
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpio  # noqa: E402

DEFAULT_LAB = "/tmp/claude-0/s/443615287592/scratchpad/lab"
ANCHOR_PACK, ANCHOR_TOWNHALL = "Medieval Oak", "fundamentals/townhall1"
SITES, PITCH = 24, 512                 # sites with a colony of their own; colonies must be 128+ blocks apart
SITE_X, SITE_Z, BARE_Z = 2048, 0, -2048  # bare sites (no colony) are for testing town halls
PLOT = 112                             # side of the square test plot of a site
SHOW = 3                               # cells printed per finding group
RACK = "minecolonies:blockminecoloniesrack"
NEIGHBOUR_PROPS = {"north", "east", "south", "west", "up", "down", "shape", "distance", "snowy", "attached", "bottom"}


class Skip(Exception):
    """Something could not be tested: exit code 2."""


# ---------------------------------------------------------------- server

def load_labctl(lab):
    spec = importlib.util.spec_from_file_location("labctl", os.path.join(lab, "labctl.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@contextlib.contextmanager
def flock(path, timeout=900):
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o644)
    end = time.time() + timeout
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError as e:
            if e.errno not in (errno.EAGAIN, errno.EACCES) or time.time() > end:
                os.close(fd)
                raise
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(fd)


class Server:
    """Console client: every command carries a tag, answers are picked out of the console log by it."""

    def __init__(self, lab, labctl):
        self.lab, self.ctl = lab, labctl
        self.srv = os.path.join(lab, "srv")
        self.out = os.path.join(self.srv, "out.txt")
        self.fifo = os.path.join(self.srv, "in")
        self.me = "t%x_%x" % (os.getpid(), int(time.time() * 1000) & 0xFFFFFF)
        self.tmp = os.path.join(lab, "runs", "labtest", self.me)
        os.makedirs(self.tmp, exist_ok=True)
        self.n, self.off, self.got = 0, os.path.getsize(self.out), {}
        self.seen = time.time()

    def file(self, name):
        return os.path.join(self.tmp, name)

    def send(self, text):
        self.n += 1
        tag = "%s.%d" % (self.me, self.n)
        data = ("lab tag %s %s\n" % (tag, text)).encode("utf-8")
        for _ in range(400):
            try:
                fd = os.open(self.fifo, os.O_WRONLY | os.O_NONBLOCK)
                try:
                    os.write(fd, data)
                finally:
                    os.close(fd)
                return tag
            except OSError as e:
                if e.errno == errno.EAGAIN:
                    time.sleep(0.02)
                    continue
                raise Skip("the lab server is not running (%s)" % e)
        raise Skip("the lab server does not read its console")

    def _poll(self):
        size = os.path.getsize(self.out)
        if size < self.off:
            raise Skip("the lab server was restarted during the test")
        if size == self.off:
            return False
        with open(self.out, "rb") as f:
            f.seek(self.off)
            data = f.read(size - self.off)
        end = data.rfind(b"\n")
        if end < 0:
            return False
        self.off += end + 1
        mark = "#" + self.me + "."
        for line in data[:end].decode("utf-8", "replace").split("\n"):
            at = line.find(mark)
            if at > 0 and "LAB-" in line[:at]:
                tag, rest = line[at + 1:].split(" ", 1)
                self.got[tag] = ("LAB-OK" in line[:at], rest)
        return True

    def wait(self, tag, timeout=180):
        """-> (ok, text after the tag)"""
        end = time.time() + timeout
        while tag not in self.got:
            if not self._poll():
                if time.time() > end:
                    raise Skip("no answer from the server within %d s (%s)" % (timeout, tag))
                if not self.ctl.running():
                    raise Skip("the lab server stopped during the test")
                time.sleep(0.004)
        return self.got.pop(tag)

    def call(self, text, timeout=180):
        ok, line = self.wait(self.send(text), timeout)
        if not ok:
            raise RuntimeError(line)
        return line

    def load(self, name):
        p = self.file(name)
        with open(p) as f:
            d = json.load(f)
        os.unlink(p)
        return d

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def kv(line):
    out = {}
    for m in re.finditer(r'(\w+)=("[^"]*"|\'[^\']*\'|\S+)', line):
        v = m.group(2)
        out[m.group(1)] = v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'" else v
    return out


def q(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"')


# ---------------------------------------------------------------- pack on the server

def find_pack(path):
    path = os.path.abspath(path)
    if os.path.isfile(os.path.join(path, "pack.json")):
        return path
    subs = [d for d in sorted(os.listdir(path)) if os.path.isfile(os.path.join(path, d, "pack.json"))] if os.path.isdir(path) else []
    if len(subs) != 1:
        raise Skip("%s: no pack.json here and %d folders with one below" % (path, len(subs)))
    return os.path.join(path, subs[0])


def pack_files(root):
    out = []
    for d, _, fs in os.walk(root):
        out += [os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/") for f in fs if f.endswith(".blueprint")]
    return sorted(out)


def pack_hash(root):
    h = hashlib.sha256()
    for d, dirs, fs in os.walk(root):
        dirs.sort()
        for f in sorted(fs):
            p = os.path.join(d, f)
            h.update(os.path.relpath(p, root).encode() + b"\0")
            with open(p, "rb") as fh:
                h.update(hashlib.sha256(fh.read()).digest())
    return h.hexdigest()[:12]


def stage_pack(sv, root, as_shipped):
    """Puts a copy of the pack into the server's blueprints folder and registers it. Returns (pack name, lease fd).

    The pack keeps its own name when no other caller is using that name for other content; otherwise the copy gets
    "<name> <hash>". Copies are kept (they are found again by their hash) until a newer pack needs the name."""
    base = os.path.join(sv.srv, "labtest")
    bdir = os.path.join(sv.srv, "blueprints")
    os.makedirs(bdir, exist_ok=True)
    h = pack_hash(root)
    with open(os.path.join(root, "pack.json"), encoding="utf-8") as f:
        name = json.load(f)["name"]
    with flock(os.path.join(base, "packs.lock")):
        reg_path = os.path.join(base, "packs.json")
        reg = {}
        if os.path.exists(reg_path):
            with open(reg_path) as f:
                reg = json.load(f)
        reg = {k: v for k, v in reg.items() if os.path.isfile(os.path.join(bdir, k, "pack.json"))}

        def lease(folder, how):
            fd = os.open(os.path.join(base, "pack_%s.lease" % folder), os.O_CREAT | os.O_RDWR, 0o644)
            try:
                fcntl.flock(fd, how | fcntl.LOCK_NB)
                return fd
            except OSError:
                os.close(fd)
                return None

        folder = next((k for k, v in reg.items() if v["hash"] == h and (v["name"] == name or not as_shipped)), None)
        if folder is None:
            folder, new_name = os.path.basename(root), name
            holder = next((k for k, v in reg.items() if v["name"] == name or k == folder), None)
            if holder is not None:
                fd = lease(holder, fcntl.LOCK_EX)
                if fd is None:
                    if as_shipped:
                        raise Skip("another caller is testing a different pack named %r right now" % name)
                    folder, new_name = "%s_%s" % (folder, h[:6]), "%s %s" % (name, h[:6])
                else:
                    shutil.rmtree(os.path.join(bdir, holder), ignore_errors=True)
                    reg.pop(holder)
                    os.close(fd)
            tmp = os.path.join(base, "stage_" + h)
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.copytree(root, tmp)
            if new_name != name:
                with open(os.path.join(tmp, "pack.json"), encoding="utf-8") as f:
                    meta = json.load(f)
                meta["name"] = new_name
                with open(os.path.join(tmp, "pack.json"), "w", encoding="utf-8") as f:
                    json.dump(meta, f, indent=2)
            shutil.rmtree(os.path.join(bdir, folder), ignore_errors=True)
            os.rename(tmp, os.path.join(bdir, folder))
            reg[folder] = {"name": new_name, "hash": h}
            with open(reg_path, "w") as f:
                json.dump(reg, f, indent=1)
        fd = lease(folder, fcntl.LOCK_SH)
        name = reg[folder]["name"]
        line = sv.call("reloadpacks", 60)
        if ('"%s"' % name) not in line:
            raise Skip("the server did not register the pack %r: %s" % (name, line))
    return name, fd


# ---------------------------------------------------------------- land

class Site:
    """One piece of land, leased with a file lock for as long as the process lives."""

    def __init__(self, sv, i, bare, fd):
        self.sv, self.i, self.bare, self.fd = sv, i, bare, fd
        self.ox, self.oz = SITE_X + i * PITCH, BARE_Z if bare else SITE_Z
        self.x0, self.z0 = self.ox + 32, self.oz - PLOT // 2         # test plot
        self.dirty_file = os.path.join(sv.srv, "labtest", "%s_%d.dirty" % ("bare" if bare else "site", i))
        self.surface = None

    @staticmethod
    def lease(sv, bare=False, timeout=900):
        end = time.time() + timeout
        while True:
            for i in range(6 if bare else SITES):
                fd = os.open(os.path.join(sv.srv, "labtest", "%s_%d.lock" % ("bare" if bare else "site", i)), os.O_CREAT | os.O_RDWR, 0o644)
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    os.close(fd)
                    continue
                site = Site(sv, i, bare, fd)
                site.prepare()
                return site
            if time.time() > end:
                raise Skip("all test sites are in use")
            time.sleep(0.2)

    def prepare(self):
        sv = self.sv
        if os.path.exists(self.dirty_file):          # the last user died in the middle of a test
            self.drop_colony()
            sv.call("flat %d %d %d %d" % (self.x0 - 16, self.z0 - 16, self.x0 + PLOT + 15, self.z0 + PLOT + 15), 300)
            os.unlink(self.dirty_file)
        sv.call("blocks %d -64 %d %d 200 %d %s" % (self.x0, self.z0, self.x0, self.z0, sv.file("col.json")))
        col = sv.load("col.json")
        self.surface = -64 + max(i for i, v in enumerate(col["blocks"]) if col["palette"][v] != "minecraft:air")
        if self.bare:
            return
        at = kv(sv.call("colonyat %d %d" % (self.ox, self.oz)))
        if at["id"] == "0":
            # the anchor town hall of the site, from an official pack; it stays for later runs
            info = blueprint(sv, ANCHOR_PACK, ANCHOR_TOWNHALL, "NONE")
            sv.call("place %s %s %d %d %d NONE 1 LabSite%d" % (q(ANCHOR_PACK), q(ANCHOR_TOWNHALL), self.ox, self.surface + info["anchor_above_surface"], self.oz, self.i))
            at = kv(sv.call("colonyat %d %d" % (self.ox, self.oz)))
        cx, cz = self.x0 + PLOT // 2, self.z0 + PLOT // 2
        if kv(sv.call("colonyat %d %d" % (cx + PLOT // 2 + 16, cz)))["id"] != at["id"]:
            # the mod's own claim call (/minecolonies colony claim <id> 10), 21 x 21 chunks around the town hall
            sv.call("claim %d %d 10" % (self.ox, self.oz))
        self.colony = at["id"]

    def drop_colony(self):
        """bare sites: the colony a tested town hall founded"""
        if self.bare:
            at = kv(self.sv.call("colonyat %d %d" % (self.x0 + PLOT // 2, self.z0 + PLOT // 2)))
            if at["id"] != "0":
                self.sv.call("delcolony %s" % at["id"])

    def mark(self):
        with open(self.dirty_file, "w") as f:
            f.write(self.sv.me)

    def clean(self, box=None):
        self.drop_colony()
        if box is None:
            box = (self.x0 - 16, self.z0 - 16, self.x0 + PLOT + 15, self.z0 + PLOT + 15)
        self.sv.call("flat %d %d %d %d" % box, 300)

    def release(self):
        os.close(self.fd)

    @property
    def owner(self):
        return "Lab%s%d" % ("Bare" if self.bare else "Site", self.i)


# ---------------------------------------------------------------- reading blueprints and the world

def blueprint(sv, pack, path, rotmir):
    name = "bp%d.json" % sv.n
    sv.call("blueprint %s %s %s %s" % (q(pack), q(path), rotmir, sv.file(name)))
    return sv.load(name)


_parsed = {}


def parse(s):
    r = _parsed.get(s)
    if r is None:
        n, _, p = s.partition("[")
        r = _parsed[s] = (n, dict(kv_.split("=", 1) for kv_ in p[:-1].split(",")) if p else {})
    return r


def turn(x, z, rotmir, sx, sz):
    """cell of the unrotated blueprint -> cell after rotation/mirroring (Blueprint.setRotationMirrorRelative)"""
    if rotmir.startswith("MIR_"):
        x = sx - 1 - x
    r = rotmir.replace("MIR_", "")
    return {"NONE": (x, z), "R90": (sz - 1 - z, x), "R180": (sx - 1 - x, sz - 1 - z), "R270": (z, sx - 1 - x)}[r]


class Rules:
    """What counts as a full block etc., from the lab server's registry dump."""

    def __init__(self, lab):
        with open(os.path.join(lab, "registry.json")) as f:
            r = json.load(f)
        self.blocks = r["blocks"]
        self.tags = {k: set(v) for part in ("block_tags", "block_tags_other") for k, v in r[part].items()}

    def full(self, state):
        n, p = parse(state)
        b = self.blocks.get(n)
        return bool(b) and not b["air"] and not b["fluid"] and (b["collision_default"] == "full" or p.get("type") == "double" or n in (
            "minecraft:dirt_path", "minecraft:farmland", "minecraft:soul_sand", "minecraft:mud"))

    def tag(self, t, state):
        return parse(state)[0] in self.tags.get(t, ())


# ---------------------------------------------------------------- findings

class Findings:
    def __init__(self, name):
        self.name, self.items, self.notes, self.skipped = name, [], collections.Counter(), []
        self.known = set()

    def add(self, kind, file, rotmir, cell, expected, found, note=""):
        key = (kind, file, tuple(cell) if cell else None, str(expected).split("[")[0])
        again = key in self.known
        if rotmir == "NONE":
            self.known.add(key)
        self.items.append({"kind": kind, "file": file, "rotmir": rotmir, "cell": list(cell) if cell else None, "expected": expected,
                           "found": found, "note": note, "same_as_unrotated": again and rotmir != "NONE"})

    def fresh(self):
        return [i for i in self.items if not i["same_as_unrotated"]]

    def lines(self):
        groups = collections.OrderedDict()
        for i in self.fresh():
            groups.setdefault((i["kind"], i["file"], i["rotmir"], str(i["expected"]), str(i["found"]), i["note"]), []).append(i["cell"])
        out = []
        for (kind, file, rotmir, e, f, note), cells in groups.items():
            where = "" if cells[0] is None else " at " + " ".join("%d,%d,%d" % tuple(c) for c in cells[:SHOW]) + (" and %d more" % (len(cells) - SHOW) if len(cells) > SHOW else "")
            out.append("  %-5s %s%s%s: expected %s, found %s%s" % (kind, file, "" if rotmir == "NONE" else " " + rotmir, where, e, f, " (%s)" % note if note else ""))
        return out


def judge(rules, e, w, b):
    """One cell: blueprint state e, world state w, world state before the paste b -> None or (kind, note)."""
    if e == w:
        return None
    en, ep = parse(e)
    wn, wp = parse(w)
    if en == "structurize:blocksubstitution":
        if w == b or (wn == parse(b)[0] and all(k in NEIGHBOUR_PROPS for k in wp if wp[k] != parse(b)[1].get(k))):
            return None
        return "KEEP", "stood there before: " + b
    if en == "structurize:blocksolidsubstitution":
        return None if rules.full(w) else ("BLOCK", "a full block was promised here")
    if en == "structurize:blockfluidsubstitution":
        return None if wn == "minecraft:water" or wp.get("waterlogged") == "true" or rules.full(w) else ("BLOCK", "water was promised here")
    if en == "structurize:blocktagsubstitution":
        return None if wn == "minecraft:air" else ("BLOCK", "marker without a captured block should leave air")
    if en in ("minecraft:grass_block", "minecraft:dirt") and rules.tag("minecraft:dirt", w):
        return None
    if en in ("minecraft:water", "minecraft:lava") and ep.get("level", "0") != "0":
        return None
    if en != wn:
        return "BLOCK", ""
    diff = {k for k in set(ep) | set(wp) if ep.get(k) != wp.get(k)}
    if en == RACK:
        return "note", "racks joined"
    if en.endswith("_leaves"):
        diff.discard("distance")
    if en == "minecraft:hopper":
        diff.discard("enabled")
    if not diff:
        return None
    return "STATE", ",".join("%s: %s -> %s" % (k, ep.get(k), wp.get(k)) for k in sorted(diff))


SIGN_TEXT = re.compile(r"messages:\[(.*?)\]")


def check_box(ctx, out, file, rotmir, bp, before, world, shape, match, back, level, wmin):
    """Read-back, block entities, items, shapes, the mods' own match test."""
    rules = ctx.rules
    sx, sy, sz = bp["size"]
    if world["size"] != bp["size"]:
        out.add("BLOCK", file, rotmir, None, "box %s" % bp["size"], "box %s" % world["size"])
        return
    pe, pw, pb = bp["palette"], world["palette"], before["palette"]
    groups = {}
    for i, t in enumerate(zip(bp["blocks"], world["blocks"], before["blocks"])):
        g = groups.get(t)
        if g is None:
            groups[t] = [i]
        else:
            g.append(i)

    def cell(i):
        y, r = divmod(i, sx * sz)
        z, x = divmod(r, sx)
        ox, oz = back[(x, z)]
        return (ox, y, oz)

    bad = set()
    for (e, w, b), cells in groups.items():
        r = judge(rules, pe[e], pw[w], pb[b])
        if r is None:
            continue
        if r[0] == "note":
            out.notes[r[1]] += len(cells)
            bad.update(cells)
            continue
        bad.update(cells)
        for i in cells:
            out.add(r[0], file, rotmir, cell(i), pe[e], pw[w], r[1])

    def index(x, y, z):
        return (y * sz + z) * sx + x

    # block entities
    have = {tuple(a - b for a, b in zip(o["pos"], wmin)): o for o in world["block_entities"]}
    for o in bp["block_entities"]:
        p = tuple(o["pos"])
        i = index(*p)
        if i in bad or parse(pe[bp["blocks"][i]])[0].startswith("structurize:block"):
            continue
        g = have.get(p)
        if g is None:
            out.add("BE", file, rotmir, cell(i), "block entity %s on %s" % (o["id"], pe[bp["blocks"][i]]), "none")
        elif g["id"] != o["id"]:
            out.add("BE", file, rotmir, cell(i), "block entity %s" % o["id"], g["id"])
        elif "sign" in o["id"] and SIGN_TEXT.findall(o["nbt"]) != SIGN_TEXT.findall(g.get("nbt", "")):
            out.add("BE", file, rotmir, cell(i), "sign text %s" % SIGN_TEXT.findall(o["nbt"]), SIGN_TEXT.findall(g.get("nbt", "")))
    # entities of the blueprint, items on the ground
    items = [e for e in world["entities"] if e["id"] == "minecraft:item"]
    for e in items:
        what = re.search(r'Item:\{[^}]*id:"([^"]+)"', e.get("nbt", ""))
        what = what.group(1) if what else "?"
        if level == 1 and not ctx.upgrade_items_ok:
            c = tuple(min(max(int(v // 1) - m, 0), s - 1) for v, m, s in zip(e["pos"], wmin, (sx, sy, sz)))
            out.add("POP", file, rotmir, cell(index(*c)), "nothing falls off", "item %s on the ground" % what)
        else:
            out.notes["items dropped by the upgrade"] += 1
    want_e = collections.Counter(e["id"] for e in bp["entities"])
    have_e = collections.Counter(e["id"] for e in world["entities"] if e["id"] != "minecraft:item")
    for k, n in want_e.items():
        if have_e.get(k, 0) < n:
            out.add("BE", file, rotmir, None, "%d x entity %s" % (n, k), str(have_e.get(k, 0)))
    # shapes
    for kind, key in (("SHAPE", "shape_mismatch"), ("POP", "cannot_survive")):
        for o in shape[key]:
            p = tuple(a - b for a, b in zip(o["pos"], wmin))
            i = index(*p)
            e = pe[bp["blocks"][i]]
            if parse(e)[0] == "structurize:blocksubstitution":
                continue
            if kind == "SHAPE":
                n = parse(o["is"])[0]
                if n == RACK:
                    out.notes["racks that change on the next update"] += 1
                    continue
                out.add(kind, file, rotmir, cell(i), o["is"], o["expected"], "the state it would change to")
            else:
                out.add(kind, file, rotmir, cell(i), "%s stays" % o["state"], "it cannot survive there")
    for o in shape.get("errors", []):
        out.add("SHAPE", file, rotmir, None, "no error", str(o))
    # the mods' own test
    for o in match["not_matching"]:
        i = index(*o["pos"])
        if i in bad:
            continue
        out.add("AGAIN", file, rotmir, cell(i), o["blueprint"], o["world"], "handler " + o["handler"] + (" " + o["error"] if "error" in o else ""))


def expected_blocks(rules, bp, wmin):
    """What the mod's registerBlockPosition rules would register for this blueprint: key in 'lab building' -> positions."""
    pal = bp["palette"]
    sx, sy, sz = bp["size"]
    want = collections.defaultdict(set)
    leaves = rules.tags.get("minecraft:leaves", set())
    cells = {}
    interesting = {}
    for idx, s in enumerate(pal):
        n, p = parse(s)
        keys = []
        if n == RACK:
            keys.append("containers")
        if n.endswith("_bed"):
            keys.append("bed:" + p["part"] + ":" + p["facing"])
        if rules.blocks.get(n, {}).get("class") == "FurnaceBlock":
            keys.append("FurnaceUserModule")
        if n == "minecraft:target":
            keys.append("BuildingArchery.shootingTargets")
        if n == "minecraft:glowstone":
            keys.append("BuildingArchery.shootingStands")
        if n == "minecolonies:composted_dirt":
            keys.append("BuildingFlorist.plantGround")
        if n == "minecolonies:barrel_block":
            keys.append("BuildingComposter.barrels")
        if n in rules.tags.get("c:bookshelves", ()):
            keys += ["BuildingLibrary.bookCases", "BuildingUniversity.bookCases"]
        if n.endswith("_carpet"):
            keys.append("BuildingSchool.carpet")
        if n == "minecolonies:blockminecoloniesnamedgrave":
            keys.append("BuildingGraveyard.visualGravePositions")
        if n == "minecolonies:blockhutbarrackstower":
            keys.append("BuildingBarracks.towers")
        if n == "minecraft:soul_sand":
            keys.append("BuildingAlchemist.soulsand")
        if n in leaves:
            keys.append("BuildingAlchemist.leaves")
        if n == "minecraft:brewing_stand":
            keys.append("BuildingAlchemist.brewingStands")
        if n in ("minecraft:carved_pumpkin", "minecraft:jack_o_lantern"):
            keys.append("pumpkin")
        if n == "minecraft:hay_block":
            keys.append("hay")
        if keys:
            interesting[idx] = keys
    for i, v in enumerate(bp["blocks"]):
        if v in interesting:
            y, r = divmod(i, sx * sz)
            z, x = divmod(r, sx)
            for k in interesting[v]:
                want[k].add((x + wmin[0], y + wmin[1], z + wmin[2]))
    step = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
    beds = set()
    for k in [k for k in want if k.startswith("bed:")]:
        _, part, facing = k.split(":")
        for x, y, z in want.pop(k):
            dx, dz = step[facing] if part == "foot" else (0, 0)
            beds.add((x + dx, y, z + dz))
    want["BedHandlingModule"] = beds
    want["BuildingHospital.bedMap"] = set(beds)
    hay = want.pop("hay", set())
    want["BuildingCombatAcademy.fightingPos"] = {(x, y - 1, z) for x, y, z in want.pop("pumpkin", set()) if (x, y - 1, z) in hay}
    return want


def check_building(ctx, out, file, rotmir, bp, wmin, pos, line, record, level, files, btype):
    """The colony's record of the building against the blueprint."""
    def bad(what, expected, found, note=""):
        out.add("REG", file, rotmir, None, "%s = %s" % (what, expected), found, note)

    r = kv(line)
    base = file.split("/")[-1]
    has_digit = base[-1:].isdigit()
    if r.get("paste_schematic") != base:
        bad("schematic name read by the hut block", base, r.get("paste_schematic"), "schematicName in the hut's blueprintDataProvider")
    if has_digit and r.get("paste_level") != str(level):
        bad("level after the paste", level, r.get("paste_level"), "the mod takes the last digit of schematicName")
    if r.get("layers_cut_below_world", "0") != "0":
        out.skipped.append("%s: %s layers lie below the world" % (file, r["layers_cut_below_world"]))
    if record is None:
        bad("building registered", "yes", "no")
        return
    if record["type"] != btype:
        bad("building type", btype, record["type"])
    if record["level"] != level:
        bad("building level", level, record["level"])
    if record["max_level"] != files:
        bad("max level of the building = number of files", record["max_level"], files)
    sx, sy, sz = bp["size"]
    box = [list(wmin), [wmin[0] + sx - 1, wmin[1] + sy - 1, wmin[2] + sz - 1]]
    if record["corners"] != box:
        bad("corners = box of the blueprint", box, record["corners"], "corner1/corner2 in the hut's blueprintDataProvider")
    if record["rotmir"] != rotmir:
        bad("rotation", rotmir, record["rotmir"])
    if record.get("te_path", "").replace(".blueprint", "") != file:
        bad("blueprint path", file, record.get("te_path"))
    tags = {k: sorted([a + b for a, b in zip(p, pos)] for p in v) for k, v in bp["tags"].items()}
    have = {k: sorted(v) for k, v in record["tags"].items()}
    if tags != have:
        for k in sorted(set(tags) | set(have)):
            if tags.get(k) != have.get(k):
                bad("tag '%s'" % k, tags.get(k), have.get(k))
    want = expected_blocks(ctx.rules, bp, wmin)
    fields = {k: {tuple(p["pos"]) for p in v} for k, v in record["position_fields"].items()}
    fields["containers"] = {tuple(p["pos"]) for p in record["containers"]} - {tuple(pos)}
    modules = set(record["modules"])
    back = ctx.back
    for key, cells in want.items():
        if key in ("containers",):
            got = fields.get(key, set())
        elif key in ("BedHandlingModule", "FurnaceUserModule"):
            if key not in modules:
                continue
            got = {tuple(p["pos"]) for p in record["module_blocks"].get(key, [])}
        else:
            if key.split(".")[0] != record["class"]:
                continue
            got = fields.get(key, set())
        out.notes["registered " + key] = max(out.notes["registered " + key], len(cells))
        for c in sorted(cells - got):
            x, y, z = (a - b for a, b in zip(c, wmin))
            ox, oz = back[(x, z)]
            out.add("REG", file, rotmir, (ox, y, oz), "%s knows this block" % key, "not registered")
        if got - cells:
            out.notes["left over from a lower level: " + key] += len(got - cells)
    ctx.records.setdefault(file, {})[rotmir] = {k: record[k] for k in record if k != "nbt"}


# ---------------------------------------------------------------- the runs

class Ctx:
    def __init__(self, sv, pack, info, rules, site, bare_site):
        self.sv, self.pack, self.info, self.rules, self.site, self._bare = sv, pack, info, rules, site, bare_site
        self.back, self.records, self.upgrade_items_ok = {}, {}, False

    def bare(self):
        if self._bare is None:
            self._bare = Site.lease(self.sv, bare=True)
        return self._bare


def back_table(sx, sz, rotmir):
    return {turn(x, z, rotmir, sx, sz): (x, z) for x in range(sx) for z in range(sz)}


def place_and_check(ctx, out, site, file, rotmir, pos, level, files, bp, extra=""):
    """One paste at pos plus every check. bp = blueprint JSON in this rotation. Returns the building record or None."""
    sv = ctx.sv
    a, (sx, sy, sz) = bp["anchor"], bp["size"]
    wmin = [pos[i] - a[i] for i in range(3)]
    wmax = [wmin[0] + sx - 1, wmin[1] + sy - 1, wmin[2] + sz - 1]
    box = "%d %d %d %d %d %d" % (*wmin, *wmax)
    osx, osz = (sz, sx) if rotmir.endswith(("R90", "R270")) else (sx, sz)
    ctx.back = back_table(osx, osz, rotmir)
    t0 = sv.send("blocks %s %s" % (box, sv.file("before.json")))
    hut = bp["is_hut"]
    t1 = sv.send("place %s %s %d %d %d %s %d %s" % (q(ctx.pack), q(file), *pos, rotmir, level if hut else 0, site.owner))
    ok, line = sv.wait(t0)
    if not ok:
        raise RuntimeError(line)
    before = sv.load("before.json")
    ok, line = sv.wait(t1, 300)
    if not ok:
        out.add("REG" if hut else "BLOCK", file, rotmir, None, "the mod places it", line)
        return None
    sv.call("ticks 4")
    tags = [sv.send("blocks %s %s" % (box, sv.file("world.json"))), sv.send("shapecheck %s %s" % (box, sv.file("shape.json"))),
            sv.send("match %s %s %d %d %d %s %s" % (q(ctx.pack), q(file), *pos, rotmir, sv.file("match.json")))]
    if hut:
        tags.append(sv.send("building %d %d %d %s" % (*pos, sv.file("building.json"))))
    answers = [sv.wait(t, 300) for t in tags]
    for (ok, text) in answers[:3]:
        if not ok:
            raise RuntimeError(text)
    world, shape, match = sv.load("world.json"), sv.load("shape.json"), sv.load("match.json")
    check_box(ctx, out, file, rotmir, bp, before, world, shape, match, ctx.back, level, wmin)
    record = None
    if hut:
        record = sv.load("building.json") if answers[3][0] else None
        check_building(ctx, out, file, rotmir, bp, wmin, pos, line, record, level, files, ctx.info[file]["building_type"])
    return record


def spot(site, bp, dy=0):
    """anchor position so that the box starts at the plot corner and the ground of the blueprint is the ground of the world"""
    a, s = bp["anchor"], bp["size"]
    if s[0] > PLOT - 8 or s[2] > PLOT - 8:
        raise Skip("box %s does not fit the %d plot" % (s, PLOT))
    return [site.x0 + 4 + a[0], site.surface + bp["anchor_above_surface"] + dy, site.z0 + 4 + a[2]]


def footprint(pos, bp, m=4):
    a, s = bp["anchor"], bp["size"]
    return (pos[0] - a[0] - m, pos[2] - a[2] - m, pos[0] - a[0] + s[0] - 1 + m, pos[2] - a[2] + s[2] - 1 + m)


def check_raw(ctx, out, root, file, bp):
    """The raw file against what the mod's loader made of it: unknown blocks become air, unknown properties vanish."""
    with open(os.path.join(root, file + ".blueprint"), "rb") as f:
        raw = bpio.read(f.read())
    if [raw.sx, raw.sy, raw.sz] != bp["size"]:
        out.add("BLOCK", file, "NONE", None, "size %s" % [raw.sx, raw.sy, raw.sz], str(bp["size"]))
        return
    pairs = {}
    for i, (r, m) in enumerate(zip(raw.flat, bp["blocks"])):
        if (r, m) not in pairs:
            pairs[(r, m)] = i
    for (r, m), i in pairs.items():
        n, p = raw.palette[r]
        mn, mp = parse(bp["palette"][m])
        lost = {k: v for k, v in p.items() if mp.get(k) != v}
        if n != mn or lost:
            y, rest = divmod(i, raw.sx * raw.sz)
            z, x = divmod(rest, raw.sx)
            out.add("BLOCK", file, "NONE", (x, y, z), bpio.format_state(n, p), bp["palette"][m], "as read by the game from the file")


def run_family(ctx, root, name, files, orients):
    """files: [(level, path)] sorted."""
    out = Findings(name)
    t0 = time.time()
    done = 0
    hut = ctx.info[files[0][1]]["is_hut"]
    btype = ctx.info[files[0][1]].get("building_type")
    site = ctx.bare() if btype == "minecolonies:townhall" else ctx.site
    levels = [l for l, _ in files]
    if hut and levels != list(range(1, len(levels) + 1)):
        out.add("REG", files[0][1], "NONE", None, "one file per level from 1 up", "levels %s" % levels, "missing level file")
    site.mark()
    n_levels = levels[-1] if hut else len(files)
    pos = None
    boxes = []
    try:
        for level, file in files:
            bp = blueprint(ctx.sv, ctx.pack, file, "NONE")
            check_raw(ctx, out, root, file, bp)
            here = spot(site, bp)
            if pos is None:
                pos = here
            elif [pos[i] - bp["anchor"][i] for i in range(3)] != boxes[-1]:
                out.notes["box moves between levels"] += 1
            boxes.append([pos[i] - bp["anchor"][i] for i in range(3)])
            ctx.upgrade_items_ok = len(boxes) > 1
            place_and_check(ctx, out, site, file, "NONE", pos, level, n_levels, bp)
            done += 1
        clean_box = footprint(pos, bp, 12)
        if not ctx.keep:
            site.clean(clean_box)
        ctx.upgrade_items_ok = False
        turned = 0
        for rotmir in orients:
            level, file = files[-1]
            bp = blueprint(ctx.sv, ctx.pack, file, rotmir)
            pos = spot(site, bp)
            place_and_check(ctx, out, site, file, rotmir, pos, level, n_levels, bp)
            site.clean(footprint(pos, bp, 12))
            turned += 1
    except Skip:
        raise
    if not ctx.keep:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(site.dirty_file)
    return {"name": name, "hut": hut, "type": btype, "levels": done, "files": len(files), "turned": turned, "orients": len(orients),
            "items": out.items, "lines": out.lines(), "notes": dict(out.notes), "skipped": out.skipped, "seconds": time.time() - t0,
            "records": ctx.records}


# ---------------------------------------------------------------- main

def families(paths):
    fam = collections.OrderedDict()
    for p in paths:
        m = re.match(r"^(.*\D)(\d)$", p)
        fam.setdefault(m.group(1) if m else p, []).append((int(m.group(2)) if m else 0, p))
    out = collections.OrderedDict()
    for k, v in fam.items():
        v.sort()
        if len(v) == 1 and v[0][0] != 1:            # a name that just ends in a digit (minerx4) or has none
            out[v[0][1]] = [(1, v[0][1])]
        else:
            out[k] = v
    return out


def select(fam, only):
    if not only:
        return fam, []
    out, missing = collections.OrderedDict(), []
    for o in only:
        o = o.replace(".blueprint", "")
        hit = [k for k in fam if k == o or k.split("/")[-1] == o or (o.endswith("/") and k.startswith(o))]
        if hit:
            for k in hit:
                out[k] = fam[k]
            continue
        one = [(k, v) for k in fam for v in fam[k] if v[1] == o or v[1].split("/")[-1] == o]
        if one:
            for k, v in one:
                out.setdefault(v[1], []).append(v)
        else:
            missing.append(o)
    return out, missing


def worker(n, args, lab, pack, root, info, tasks, results):
    sv = None
    site = None
    ctx = None
    try:
        ctl = load_labctl(lab)
        sv = Server(lab, ctl)
        rules = Rules(lab)
        site = Site.lease(sv)
        ctx = Ctx(sv, pack, info, rules, site, None)
        ctx.keep = args.keep
        while True:
            try:
                name, files = tasks.get(timeout=0.5)
            except queue.Empty:
                break
            if name is None:
                break
            ctx.records = {}
            try:
                results.put(run_family(ctx, root, name, files, args.orients))
            except Skip as e:
                results.put({"name": name, "error": str(e)})
                raise
            except Exception as e:  # noqa: BLE001 - one broken family must not end the run
                results.put({"name": name, "error": "%s: %s" % (type(e).__name__, e), "trace": traceback.format_exc()})
                site.clean()
                if ctx._bare:
                    ctx._bare.clean()
    except Skip as e:
        results.put({"worker": n, "error": str(e)})
    except Exception as e:  # noqa: BLE001
        results.put({"worker": n, "error": "%s: %s" % (type(e).__name__, e), "trace": traceback.format_exc()})
    finally:
        if site:
            site.release()
        if ctx is not None and ctx._bare is not None:
            ctx._bare.release()
        if sv:
            sv.close()
        results.put({"worker": n, "end": True})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("pack")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--lab", default=os.environ.get("MC_LAB", DEFAULT_LAB))
    ap.add_argument("--json")
    ap.add_argument("--orient", default="R90,MIR_NONE")
    ap.add_argument("--as-shipped", action="store_true", help="insist on the pack's own name, no renamed copy")
    ap.add_argument("--keep", action="store_true", help="leave the buildings standing (one family per site)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--no-special", action="store_true")
    args = ap.parse_args(argv)
    args.orients = [o for o in args.orient.split(",") if o]
    t0 = time.time()
    try:
        root = find_pack(args.pack)
        paths = [p[:-len(".blueprint")] for p in pack_files(root)]
        fam, missing = select(families(paths), [o for o in args.only.split(",") if o])
        if args.list:
            for k, v in fam.items():
                print(k, " ".join(str(l) for l, _ in v))
            return 0
        lab = os.path.abspath(args.lab)
        ctl = load_labctl(lab)
        os.makedirs(os.path.join(lab, "srv", "labtest"), exist_ok=True)
        with flock(os.path.join(lab, "srv", "labtest", "start.lock"), 600):
            if not ctl.running():
                print("starting the lab server ...", flush=True)
                ctl.start()
        ctl.send("tick rate 100")            # the checks wait for ticks, not for the clock
        sv = Server(lab, ctl)
        pack, lease = stage_pack(sv, root, args.as_shipped)
        line = sv.call("loadall %s %s" % (q(pack), sv.file("loadall.json")), 300)
        loaded = sv.load("loadall.json")
        info = {b["path"]: b for b in loaded["blueprints"]}
        print("pack %r: %s" % (pack, line.split(" out=")[0]), flush=True)
        failed = 0
        for b in loaded["blueprints"]:
            if not b["ok"]:
                failed += 1
                print("  LOAD  %s: %s" % (b["path"], b["error"]))
            elif b.get("missing_mods"):
                failed += 1
                print("  LOAD  %s: missing mods %s" % (b["path"], b["missing_mods"]))
        sv.close()
    except Skip as e:
        print("LABTEST: NOT TESTED: %s" % e)
        return 2

    tasks, results = multiprocessing.Queue(), multiprocessing.Queue()
    order = sorted(fam.items(), key=lambda kv_: -sum((info.get(p, {}).get("size") or [1, 1, 1])[0] * (info.get(p, {}).get("size") or [1, 1, 1])[2] for _, p in kv_[1]))
    skipped = ["%s: no such family or file" % m for m in missing]
    total = 0
    for name, files in order:
        if any(p not in info or not info[p]["ok"] for _, p in files):
            skipped.append("%s: a file of it does not load" % name)
            continue
        tasks.put((name, files))
        total += 1
    jobs = max(1, min(args.jobs, total))
    for _ in range(jobs):
        tasks.put((None, None))
    procs = [multiprocessing.Process(target=worker, args=(n, args, lab, pack, root, info, tasks, results), daemon=True) for n in range(jobs)]
    for p in procs:
        p.start()
    ended = 0
    done = {}
    while ended < jobs:
        try:
            r = results.get(timeout=5)
        except queue.Empty:
            if not any(p.is_alive() for p in procs):
                break
            continue
        if r.get("end"):
            ended += 1
            continue
        if "error" in r:
            where = r.get("name") or "worker %d" % r["worker"]
            skipped.append("%s: %s" % (where, r["error"]))
            print("LABTEST %s: NOT TESTED: %s" % (where, r["error"]), flush=True)
            if "trace" in r:
                print(r["trace"], file=sys.stderr)
            if "name" in r:
                done[r["name"]] = r
            continue
        done[r["name"]] = r
        for s in r["skipped"]:
            skipped.append("%s: %s" % (r["name"], s))
        kinds = collections.Counter(i["kind"] for i in r["items"] if not i["same_as_unrotated"])
        for line in r["lines"]:
            print(line)
        full = r["levels"] == r["files"] and r["turned"] == r["orients"] and not r["skipped"]
        verdict = "FAIL" if kinds else "PASS" if full else "NOT COMPLETE"
        notes = ", ".join("%s %d" % (k, v) for k, v in sorted(r["notes"].items()) if v)
        print("LABTEST %s: %s levels=%d/%d turned=%d/%d%s%s (%.1f s)" % (r["name"], verdict, r["levels"], r["files"], r["turned"], r["orients"],
              " findings: " + ", ".join("%s %d" % kv_ for kv_ in sorted(kinds.items())) if kinds else "", " | " + notes if notes else "", r["seconds"]), flush=True)
    for name, _ in order:
        if name not in done and not any(s.startswith(name + ":") for s in skipped):
            skipped.append("%s: not reached" % name)
    bad = [n for n, r in done.items() if any(not i["same_as_unrotated"] for i in r.get("items", []))]
    print("LABTEST TOTAL: %d of %d families tested, %d passed, %d with findings, %d files failed to load, %d not tested, %.0f s" % (
        len([1 for r in done.values() if "error" not in r]), len(fam) + len(missing), len([1 for n, r in done.items() if "error" not in r and n not in bad]), len(bad), failed, len(skipped), time.time() - t0))
    for s in skipped:
        print("  NOT TESTED " + s)
    if args.json:
        with open(args.json, "w") as f:
            json.dump({"pack": pack, "root": root, "families": done, "skipped": skipped, "loadall": loaded}, f)
    return 2 if skipped else 1 if bad or failed else 0


if __name__ == "__main__":
    sys.exit(main())
