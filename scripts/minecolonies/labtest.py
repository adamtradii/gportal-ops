#!/usr/bin/env python3
"""Test a MineColonies / Structurize style pack on the real game server of the lab.

    python3 labtest.py <pack dir> [--only <name>[,<name>..]] [--jobs 4] [--lab <lab dir>] [--json out.json]
                       [--orient R90,MIR_NONE] [--as-shipped] [--keep] [--list] [--no-special]

<pack dir> is any folder with a pack.json and *.blueprint files below it (or a folder that holds exactly one such
folder). Nothing else is needed. --only takes a family ("fundamentals/builder"), the last part of its path
("builder"), one file ("fundamentals/builder3"), or a folder ("military/").
<lab dir> is the folder with the test server: --lab, else the environment variable MC_LAB, else ~/mc-lab. lab/setup.py makes
one on a fresh machine (lab/README.md); the server is started when it does not run.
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
  Special runs (whole pack or when the family is selected), named after what they do:
    "towers of <barracks>"    every barracks level, then each tower it brought up to that level in its plot, 4 directions;
                              no barracks upgrade may touch a tower
    "pit of <quarry>"         the shaft file 2 below the quarry's hut block, where the quarrier digs it
    "mine below <miner>"      ladder, shaft pieces and one tunnel piece of every kind at the places the miner puts them
    "placing <supply camp or ship>"  on land / on water, by the mod's own test of the spot and a player's placement
  Fields (scarecrow, plantation field): the colony must know them afterwards, with their working positions.

Known differences that are NOT findings (they are the mods' own doing, read from the placement handlers):
  structurize:blocksubstitution        keeps what stands there (checked: unchanged)
  structurize:blocksolidsubstitution   keeps a full block, else ground of the world (checked: a full block is there)
  structurize:blockfluidsubstitution   water of the dimension, or a waterlogged / solid block
  structurize:blocktagsubstitution     its captured block, air without one
  grass_block / dirt                   any block of #minecraft:dirt that is there already stays
  flowing water / lava                 the paste places sources only; the test waits until it has flowed, then compares
  named graves, way points             the handlers place nothing: the colony keeps the spot for later (REG checks graves)
  pressure plates                      an item of the old level that lies on one presses it
  MineColonies gates                   canSurvive is only asked when a player places one by hand; a gate raises or shuts itself as soon as
                                       a block beside it changes (open, hinge); counted
  racks                                two single racks that touch become one double rack (variant, facing); counted
  corner stairs in a mirrored piece    vanilla mirrors some of them with left and right swapped; counted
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
import glob
import hashlib
import importlib.util
import itertools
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

DEFAULT_LAB = os.path.join(os.path.expanduser("~"), "mc-lab")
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
    COUNT = itertools.count()

    def __init__(self, lab, labctl):
        self.lab, self.ctl = lab, labctl
        self.srv = os.path.join(lab, "srv")
        self.out = os.path.join(self.srv, "out.txt")
        self.fifo = os.path.join(self.srv, "in")
        self.me = "t%x_%x_%x" % (os.getpid(), int(time.time() * 1000) & 0xFFFFFF, next(Server.COUNT))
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
        start = time.time()
        end = start + timeout
        while tag not in self.got:
            if not self._poll():
                if time.time() > end:
                    raise Skip("no answer from the server within %d s (%s)" % (timeout, tag))
                if not self.ctl.running():
                    raise Skip("the lab server stopped during the test")
                time.sleep(0.004 if time.time() - start < 2 else 0.05)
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

CATEGORIES = {"agriculture", "craftsmanship", "decorations", "education", "fundamentals", "infrastructure", "military", "mystic", "walls"}


def find_pack(path):
    path = os.path.abspath(path)
    if not os.path.isdir(path):
        raise Skip("%s: no such folder" % path)
    subs = sorted(d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d)))
    if os.path.isfile(os.path.join(path, "pack.json")) or CATEGORIES & set(subs):
        return path
    subs = [d for d in subs if os.path.isfile(os.path.join(path, d, "pack.json"))]
    if len(subs) != 1:
        raise Skip("%s: no pack.json, no category folders, and %d folders with a pack.json below" % (path, len(subs)))
    return os.path.join(path, subs[0])


def pack_meta(root):
    """pack.json, or for a folder that holds only the built blueprints the one of the finished pack beside it (../../dist/<pack>/),
    or a stand-in. The name matters: a barracks names the pack its towers come from."""
    found = [os.path.join(root, "pack.json")]
    found += sorted(glob.glob(os.path.join(glob.escape(os.path.dirname(os.path.dirname(root))), "dist", "*", "pack.json")))
    for p in found:
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    return {"name": "Lab build %s" % hashlib.sha256(root.encode()).hexdigest()[:6], "authors": ["lab"], "desc": "test copy", "icon": "",
            "mods": ["structurize", "minecolonies"], "version": "1", "pack-format": "1"}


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
    os.makedirs(base, exist_ok=True)
    h = pack_hash(root)
    meta = pack_meta(root)
    name = meta["name"]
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
            folder, new_name = re.sub(r"[^A-Za-z0-9 _.-]", "_", name), name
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
            if new_name != name or not os.path.isfile(os.path.join(tmp, "pack.json")):
                with open(os.path.join(tmp, "pack.json"), "w", encoding="utf-8") as f:
                    json.dump(dict(meta, name=new_name), f, indent=2)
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


SWAP = {"inner_left": "inner_right", "inner_right": "inner_left", "outer_left": "outer_right", "outer_right": "outer_left"}


def mirror_stairs(rotmir, a, b):
    """The same corner stair with left and right swapped, in a mirrored piece: vanilla's StairBlock.mirror forgets to swap them."""
    (an, ap), (bn, bp) = parse(a), parse(b)
    return rotmir.startswith("MIR_") and an == bn and an.endswith("_stairs") and SWAP.get(ap.get("shape")) == bp.get("shape") and all(
        ap[k] == bp.get(k) for k in ap if k != "shape")


def judge(rules, e, w, b, rotmir="NONE"):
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
    if en in PLACES_NOTHING:
        return ("note", "reserved spots (graves, way points)") if w == b or wn == "minecraft:air" else ("BLOCK", "the handler places nothing here")
    if en != wn:
        return "BLOCK", ""
    if mirror_stairs(rotmir, e, w):
        return "note", "mirrored corner stairs (vanilla)"
    diff = {k for k in set(ep) | set(wp) if ep.get(k) != wp.get(k)}
    if en == RACK:
        return "note", "racks joined"
    if en.endswith("_leaves"):
        diff.discard("distance")
    if en == "minecraft:hopper":
        diff.discard("enabled")
    if en == "minecraft:target":
        diff.discard("power")                    # an arrow has just hit it
    if diff and en.startswith("minecolonies:gate_") and diff <= {"open", "hinge", "powered"}:
        return "note", "gate cells the mod raised or shut itself"
    if not diff:
        return None
    return "STATE", ",".join("%s: %s -> %s" % (k, ep.get(k), wp.get(k)) for k in sorted(diff))


PLACES_NOTHING = ("minecolonies:blockminecoloniesnamedgrave", "minecolonies:blockwaypoint")
SIGN_TEXT = re.compile(r"messages:\[(.*?)\]")


def sign_text(nbt):
    """the plain words on both sides of a sign; the game writes '{"text": "HQ"}' back as '"HQ"'"""
    out = []
    for side in SIGN_TEXT.findall(nbt):
        for line in re.findall(r"'((?:[^'\\]|\\.)*)'", side):
            try:
                v = json.loads(line)
            except ValueError:
                v = line
            out.append(v.get("text", "") if isinstance(v, dict) else v)
    return out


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

    # an item reaches 0.125 beyond its middle, and a plate stays down for a second after the item rolled off
    pressed = {(int(e["pos"][0] // 1) + dx, int(e["pos"][1] // 1), int(e["pos"][2] // 1) + dz)
               for e in world["entities"] if e["id"] == "minecraft:item" for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
    bad = set()
    for (e, w, b), cells in groups.items():
        r = judge(rules, pe[e], pw[w], pb[b], rotmir)
        if r is None:
            continue
        if r[0] == "note":
            out.notes[r[1]] += len(cells)
            bad.update(cells)
            continue
        bad.update(cells)
        for i in cells:
            if ctx.people and r[1] in ("open: false -> true", "open: true -> false") and pe[e].split("[")[0].endswith(("_door", "_gate", "_trapdoor")):
                out.notes["doors a citizen walks through"] += 1
                continue
            if r[1] == "powered: false -> true" and "_pressure_plate" in pe[e]:
                y, rest = divmod(i, sx * sz)
                if (rest % sx + wmin[0], y + wmin[1], rest // sx + wmin[2]) in pressed:
                    out.notes["pressure plates under a dropped item"] += 1
                    continue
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
        elif "sign" in o["id"] and sign_text(o["nbt"]) != sign_text(g.get("nbt", "")):
            out.add("BE", file, rotmir, cell(i), "sign text %s" % sign_text(o["nbt"]), str(sign_text(g.get("nbt", ""))))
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
                if mirror_stairs(rotmir, o["is"], o["expected"]):
                    out.notes["mirrored corner stairs (vanilla)"] += 1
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

    r = kv(line or "")
    base = file.split("/")[-1]
    has_digit = base[-1:].isdigit() and line is not None
    if line is not None and r.get("paste_schematic") != base:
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
    have = record.get("te_path", "").replace(".blueprint", "")
    if have != file and (line is not None or have.rstrip("0123456789") != file.rstrip("0123456789")):     # a builder leaves the path of the first level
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
        self.back, self.records, self.upgrade_items_ok, self.people = {}, {}, False, False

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
    return check_placed(ctx, out, site, file, rotmir, pos, level, files, bp, before, line)


def check_placed(ctx, out, site, file, rotmir, pos, level, files, bp, before, line=None):
    """Every check for a piece that stands at pos. before = 'lab blocks' of the box before it was built;
    line = the answer of 'lab place', None when a builder built it."""
    sv = ctx.sv
    a, (sx, sy, sz) = bp["anchor"], bp["size"]
    wmin = [pos[i] - a[i] for i in range(3)]
    box = "%d %d %d %d %d %d" % (*wmin, wmin[0] + sx - 1, wmin[1] + sy - 1, wmin[2] + sz - 1)
    ctx.back = back_table(*((sz, sx) if rotmir.endswith(("R90", "R270")) else (sx, sz)), rotmir)
    hut = bp["is_hut"]
    # water moves one block in 5 ticks, lava in 30
    flows = {parse(s)[0] for s in bp["palette"] if parse(s)[1].get("level", "0") != "0" and parse(s)[0] in ("minecraft:water", "minecraft:lava")}
    sv.call("ticks %d" % (150 if "minecraft:lava" in flows else 60 if flows else 4))
    wet = [(i, parse(bp["palette"][v])[0]) for i, v in enumerate(bp["blocks"]) if parse(bp["palette"][v])[1].get("level", "0") != "0" and parse(bp["palette"][v])[0] in flows]
    for again in range(20 if wet else 0):        # it flows only where the chunks tick already, and that takes real time on a busy server
        sv.call("blocks %s %s" % (box, sv.file("world.json")))
        w = sv.load("world.json")
        if all(parse(w["palette"][w["blocks"][i]])[0] == f for i, f in wet):
            break
        time.sleep(0.25)
        sv.call("ticks 60")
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


def check_fields(ctx, out, file, rotmir, bp, wmin):
    """Farm and plantation fields register themselves with the colony when they are placed (BlockScarecrow / BlockPlantationField.setPlacedBy)."""
    sx, sy, sz = bp["size"]
    farm, plant = set(), set()
    for i, v in enumerate(bp["blocks"]):
        n, p = parse(bp["palette"][v])
        if n == "minecolonies:blockhutplantationfield" or (n == "minecolonies:blockhutfield" and p["half"] == "lower"):
            y, r = divmod(i, sx * sz)
            (plant if n.endswith("plantationfield") else farm).add((r % sx + wmin[0], y + wmin[1], r // sx + wmin[2]))
    if not farm and not plant:
        return
    ctx.sv.call("colony %s %s" % (ctx.site.colony, ctx.sv.file("colony.json")))
    known = collections.defaultdict(list)
    for e in ctx.sv.load("colony.json")["extensions"]:
        known[tuple(e["pos"])].append(e)
    for pos in sorted(farm | plant):
        cell = tuple(a - b for a, b in zip(pos, wmin))
        cell = ctx.back[(cell[0], cell[2])]
        cell = (cell[0], pos[1] - wmin[1], cell[1])
        got = [e for e in known[pos] if e["valid"] and (pos in farm) == (e["type"] == "minecolonies:farmfield")]
        if not got:
            out.add("REG", file, rotmir, cell, "the colony knows this field", str([e["type"] for e in known[pos]]))
        for e in got:
            out.notes["registered field " + e["type"].split(":")[1]] = 1
            if pos in plant and not e["working_positions"]:
                out.add("REG", file, rotmir, cell, "working positions (tag '%s')" % e["work_tag"], "none")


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
            if not hut:
                check_fields(ctx, out, file, "NONE", bp, boxes[-1])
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
            if not hut:
                check_fields(ctx, out, file, rotmir, bp, [pos[i] - bp["anchor"][i] for i in range(3)])
            site.clean(footprint(pos, bp, 12))
            turned += 1
    except Skip:
        raise
    return result(ctx, out, site, name, t0, done, len(files), turned, len(orients), hut=hut, type=btype)


def result(ctx, out, site, name, t0, done, files, turned, orients, **more):
    if not ctx.keep:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(site.dirty_file)
    return dict({"name": name, "levels": done, "files": files, "turned": turned, "orients": orients, "items": out.items, "lines": out.lines(),
                 "notes": dict(out.notes), "skipped": out.skipped, "seconds": time.time() - t0, "records": ctx.records}, **more)


# ---------------------------------------------------------------- special runs

MINE = "infrastructure/mineshafts/"                       # fixed in the mod (MineNode.NodeType)
MINE_PIECES = ["minerx2top", "minerx2left", "minerx2right", "minerx3leftright", "minerx3topleft", "minerx3topright", "minerx4"]
MINE_EXITS = {"minerx2top": ("NONE",), "minerx2right": ("R270",), "minerx2left": ("R90",), "minerx3leftright": ("R90", "R270"),
              "minerx3topleft": ("NONE", "R270"), "minerx3topright": ("NONE", "R90"), "minerx4": ("NONE", "R90", "R270")}   # MinerLevel.closeNextNode
TURNS = ("NONE", "R90", "R180", "R270")
AHEAD = {"NONE": (1, 0), "R90": (0, 1), "R180": (-1, 0), "R270": (0, -1)}      # where a tunnel piece leads
NODE, NODE_TOP = 7, 4                     # blocks from one tunnel piece to the next; its top layer = the floor of the mine level above
SIDES = ("north", "east", "south", "west", "up")


def still_there(ctx, out, what, file, rotmir, pos, note, shared=False):
    """A piece that was placed earlier: the mods' own test cell by cell, without the cells other pieces may change.
    shared: a mine piece; its floor and its ceiling layer also belong to the pieces beside, below and above it, so there one full
    block may have replaced another."""
    ctx.sv.call("match %s %s %d %d %d %s %s" % (q(ctx.pack), q(file), *pos, rotmir, ctx.sv.file("still.json")))
    lost = 0
    bp = blueprint(ctx.sv, ctx.pack, file, rotmir)
    sx, _, sz = bp["size"]
    back = back_table(*((sz, sx) if rotmir.endswith(("R90", "R270")) else (sx, sz)), rotmir)
    for o in ctx.sv.load("still.json")["not_matching"]:
        e, w = o["blueprint"], o["world"]
        if parse(e)[0] in PLACES_NOTHING or judge(ctx.rules, e, w, w, rotmir) is None or parse(e)[0] == RACK:
            continue
        x, y, z = o["pos"]
        if shared and y in (0, NODE_TOP) and ctx.rules.full(e) and ctx.rules.full(w):
            out.notes["mine floor and ceiling blocks shared with a neighbour"] += 1
            continue
        ox, oz = back[(x, z)]
        out.add("KEEP", file, rotmir, (ox, y, oz), e, w, note)
        lost += 1
    return lost


def joined_fences(out, file):
    """Fences and walls of the barracks that end at a tower join it once it stands (two blueprints meet there): notes, not findings."""
    keep = []
    for i in out.items:
        if i["file"] == file and i["kind"] in ("STATE", "KEEP", "SHAPE"):
            (en, ep), (wn, wp) = parse(str(i["expected"])), parse(str(i["found"]))
            if en == wn and all(k in SIDES for k in ep if ep[k] != wp.get(k)):
                out.notes["barracks fences that join a tower"] += 1
                continue
        keep.append(i)
    out.items = keep


def run_towers(ctx, root, name, files, orients):
    out, t0, done = Findings(name), time.time(), 0
    site, top = ctx.site, files[-1][0]
    site.mark()
    ctx.upgrade_items_ok = True
    for rotmir in TURNS:
        pos, towers = None, {}
        for level, file in files:
            bp = blueprint(ctx.sv, ctx.pack, file, rotmir)
            pos = pos or spot(site, bp)
            rec = place_and_check(ctx, out, site, file, rotmir, pos, level, top, bp)
            if rec is None:
                break
            for p, (tfile, trot, tl) in towers.items():
                still_there(ctx, out, "tower", tfile, trot, p, "the upgrade to %s changed a finished tower" % file)
            kids = {tuple(c["pos"]): c for c in rec["child_buildings"]}
            want = sum("blockhutbarrackstower" in bp["palette"][v] for v in bp["blocks"])
            if len(kids) != want or want != min(level, 4):
                out.add("REG", file, rotmir, None, "%d towers (one more per level, at most 4)" % min(level, 4), "%d hut blocks, %d registered" % (want, len(kids)))
            for p, c in sorted(kids.items()):
                before = towers.get(p, (None, None, 0))[2]
                if c["type"] != "minecolonies:barrackstower" or c["level"] != before:
                    out.add("REG", file, rotmir, None, "tower at level %d" % before, "%s level %s" % (c["type"], c["level"]))
                base = re.sub(r"\d*(\.blueprint)?$", "", c["path"])
                for tl in range(before + 1, level + 1):
                    tfile = base + str(tl)
                    if tfile not in ctx.info:
                        out.add("REG", file, rotmir, None, "tower file %s" % tfile, "no such file")
                        break
                    tbp = blueprint(ctx.sv, ctx.pack, tfile, c["rotmir"])
                    place_and_check(ctx, out, site, tfile, c["rotmir"], list(p), tl, c["max_level"], tbp)
                    towers[p] = (tfile, c["rotmir"], tl)
                    done += 1
            # the towers must not have damaged the barracks either
            still_there(ctx, out, "barracks", file, rotmir, pos, "a tower changed the barracks")
            joined_fences(out, file)
        out.notes["towers"] = max(out.notes["towers"], len(towers))
        site.clean()
    return result(ctx, out, site, name, t0, len(files), len(files), 4, 4, towers_placed=done)


def run_pit(ctx, root, name, files, orients):
    out, t0, done = Findings(name), time.time(), 0
    site, file = ctx.site, files[0][1]
    shaft = re.sub(r"1$", "shaft1", file)            # EntityAIQuarrier.getShaftPath
    site.mark()
    if shaft not in ctx.info:
        out.add("REG", file, "NONE", None, "pit file %s" % shaft, "no such file")
    else:
        for rotmir in TURNS:
            bp = blueprint(ctx.sv, ctx.pack, file, rotmir)
            pos = spot(site, bp)
            ctx.upgrade_items_ok = False
            place_and_check(ctx, out, site, file, rotmir, pos, 1, 1, bp)
            sbp = blueprint(ctx.sv, ctx.pack, shaft, rotmir)
            down = [pos[0], pos[1] - 2, pos[2]]
            low = down[1] - sbp["anchor"][1]
            if low < -64:
                out.skipped.append("%s: %d layers of the pit lie below the lab's world" % (shaft, -64 - low))
            ctx.upgrade_items_ok = True
            place_and_check(ctx, out, site, shaft, rotmir, down, 0, 1, sbp)
            still_there(ctx, out, "yard", file, rotmir, pos, "the pit changed the yard above it")
            done += 1
            site.clean()
    return result(ctx, out, site, name, t0, 1, 1, done, 4)


def run_mine(ctx, root, name, files, orients):
    """EntityAIStructureMiner / BuildingMiner.initStructure / MinerLevel, on hut level 1 (mining limit y 48)."""
    out, t0, turned = Findings(name), time.time(), 0
    sv, site, file = ctx.sv, ctx.site, files[0][1]
    site.mark()
    for rotmir in TURNS:
        bp = blueprint(sv, ctx.pack, file, rotmir)
        a = bp["anchor"]
        pos = [site.x0 + PLOT // 2 - 8 + a[0], site.surface + bp["anchor_above_surface"], site.z0 + PLOT // 2 - 8 + a[2]]
        ctx.upgrade_items_ok = False
        rec = place_and_check(ctx, out, site, file, rotmir, pos, 1, len(files), bp)
        tags = rec["tags"] if rec else {}
        if len(tags.get("ladder", [])) != 1 or len(tags.get("cobble", [])) != 1:
            out.add("REG", file, rotmir, None, "one 'ladder' and one 'cobble' tag", "%s / %s" % (tags.get("ladder"), tags.get("cobble")))
            break
        lad, cob = tags["ladder"][0], tags["cobble"][0]
        v = (lad[0] - cob[0], lad[2] - cob[2])
        rot = {(1, 0): "R90", (0, 1): "R180", (-1, 0): "R270", (0, -1): "NONE"}.get(v)
        if rot is None or lad[1] != cob[1]:
            out.add("REG", file, rotmir, None, "ladder and cobble side by side", "%s / %s" % (lad, cob))
            break

        def column():
            sv.call("blocks %d -64 %d %d %d %d %s" % (lad[0], lad[2], lad[0], lad[1], lad[2], sv.file("col.json")))
            c = sv.load("col.json")
            y, state = lad[1], None
            while y > -64 and c["palette"][c["blocks"][y + 64]].startswith("minecraft:ladder"):
                state = c["palette"][c["blocks"][y + 64]]
                y -= 1
            return y + 1, state

        low, state = column()
        if state is None:
            out.add("BLOCK", file, rotmir, None, "a ladder at the 'ladder' tag", "none")
            break
        cx, cz = lad[0] + 3 * v[0], lad[2] + 3 * v[1]
        levels, start = [], None
        while low >= 48 and len(levels) < 8:
            start = (levels[-1] - 6) if levels else (start or low - 5)
            while low - 1 >= start:                      # by hand: 7 x 7 dug out, cobblestone behind the ladder, ladder
                low -= 1
                sv.call("fill %d %d %d %d %d %d minecraft:air" % (cx - 3, low, cz - 3, cx + 3, low, cz + 3))
                sv.call("fill %d %d %d %d %d %d minecraft:cobblestone" % (cob[0], low, cob[2], cob[0], low, cob[2]))
                sv.call("fill %d %d %d %d %d %d %s" % (lad[0], low, lad[2], lad[0], low, lad[2], state))
            at = [cx, low + 2, cz]
            sbp = blueprint(sv, ctx.pack, MINE + "minermainshaft", rot)
            ctx.upgrade_items_ok = True
            place_and_check(ctx, out, site, MINE + "minermainshaft", rot, at, 0, 1, sbp)
            levels.append(at[1])
            now, state2 = column()
            if now != low or state2 != state:
                out.add("BLOCK", MINE + "minermainshaft", rot, None, "one ladder from the hut down to y %d" % low, "it ends at y %d (%s)" % (now, state2))
                break
        out.notes["mine levels"] = len(levels)
        # tunnels: the deepest level first, as the miner does; every kind of piece behind a straight one
        placed = []
        kinds = list(MINE_PIECES)
        for depth in reversed(levels):
            for d in TURNS:
                if AHEAD[d] == (-v[0], -v[1]) or not kinds:
                    continue
                kind = kinds.pop(0)
                dx, dz = AHEAD[d]
                todo = [("minerx2top", d, 1, 0, 0), (kind, d, 2, 0, 0)]
                for ex in MINE_EXITS[kind]:
                    e = TURNS[(TURNS.index(d) + TURNS.index(ex)) % 4]
                    todo.append(("minerx2top", e, 2, AHEAD[e][0], AHEAD[e][1]))
                for piece, r, n, ox, oz in todo:
                    at = [cx + NODE * (dx * n + ox), depth, cz + NODE * (dz * n + oz)]
                    pbp = blueprint(sv, ctx.pack, MINE + piece, r)
                    place_and_check(ctx, out, site, MINE + piece, r, at, 0, 1, pbp)
                    placed.append((piece, r, at))
        for piece, r, at in placed:
            still_there(ctx, out, "tunnel", MINE + piece, r, at, "changed by the tunnel one mine level (4 blocks) above, or beside it", True)
        for y in levels:
            still_there(ctx, out, "shaft", MINE + "minermainshaft", rot, [cx, y, cz], "changed by a tunnel piece", True)
        turned += 1
        site.clean()
    return result(ctx, out, site, name, t0, 1, 1, turned, 4)


def run_supplies(ctx, root, name, files, orients):
    out, t0, done = Findings(name), time.time(), 0
    sv, site, file = ctx.sv, ctx.site, files[0][1]
    ship = "supplyship" in file
    site.mark()
    for rotmir in TURNS:
        bp = blueprint(sv, ctx.pack, file, rotmir)
        pos = spot(site, bp)
        a, (sx, sy, sz) = bp["anchor"], bp["size"]
        wmin = [pos[i] - a[i] for i in range(3)]
        if ship:                                     # a lake, 9 deep
            sv.call("fill %d %d %d %d %d %d minecraft:water" % (wmin[0] - 3, site.surface - 8, wmin[2] - 3, wmin[0] + sx + 2, site.surface, wmin[2] + sz + 2))
        box = "%d %d %d %d %d %d" % (*wmin, wmin[0] + sx - 1, wmin[1] + sy - 1, wmin[2] + sz - 1)
        sv.call("blocks %s %s" % (box, sv.file("before.json")))
        before = sv.load("before.json")
        line = kv(sv.call("supplies %s %s %d %d %d %s %s" % (q(ctx.pack), q(file), *pos, rotmir, site.owner)))
        if line.get("allowed") != "true":
            out.add("REG", file, rotmir, None, "the mod allows this spot", str({k: line[k] for k in line if k in ("not_solid", "needs_air_above", "errors", "limit")}))
        if line.get("item_used") != "true":
            out.add("REG", file, rotmir, None, "the player's supply item is used up", "still there")
        sv.call("ticks 60")
        for sub in ("blocks", "shapecheck"):
            sv.call("%s %s %s" % (sub, box, sv.file(sub + ".json")))
        sv.call("match %s %s %d %d %d %s %s" % (q(ctx.pack), q(file), *pos, rotmir, sv.file("match.json")))
        ctx.back = back_table(*((sz, sx) if rotmir in ("R90", "R270") else (sx, sz)), rotmir)
        ctx.upgrade_items_ok = False
        check_box(ctx, out, file, rotmir, bp, before, sv.load("blocks.json"), sv.load("shapecheck.json"), sv.load("match.json"), ctx.back, 1, wmin)
        done += 1
        site.clean()
    return result(ctx, out, site, name, t0, 1, 1, done, 4)


def specials(fam, info):
    """extra runs for the selected families: name -> (function, files)"""
    out = collections.OrderedDict()
    for name, files in fam.items():
        kind = (info.get(files[0][1]) or {}).get("building_type")
        if kind == "minecolonies:barracks":
            out["towers of " + name] = (run_towers, files)
        elif kind in ("minecolonies:simplequarry", "minecolonies:mediumquarry", "minecolonies:largequarry"):
            out["pit of " + name] = (run_pit, files)
        elif kind == "minecolonies:miner":
            out["mine below " + name] = (run_mine, files)
        elif name.split("/")[-1] in ("supplycamp", "supplyship", "nethership"):
            out["placing " + name] = (run_supplies, files)
    return out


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


def worker(n, args, lab, pack, root, info, extra, tasks, results):
    sv = None
    site = None
    ctx = None
    try:
        ctl = load_labctl(lab)
        sv = Server(lab, ctl)
        rules = Rules(lab)
        site = Site.lease(sv)
        ctx = Ctx(sv, pack, info, rules, site, None)
        ctx.keep, ctx.specials = args.keep, extra
        while True:
            try:
                name, files = tasks.get(timeout=0.5)
            except queue.Empty:
                break
            if name is None:
                break
            ctx.records = {}
            try:
                results.put(ctx.specials[name][0](ctx, root, name, files, args.orients) if name in ctx.specials else run_family(ctx, root, name, files, args.orients))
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
        if not os.path.isfile(os.path.join(lab, "labctl.py")):
            raise Skip("no lab in %s: make one with lab/setup.py, or name yours with --lab or MC_LAB" % lab)
        ctl = load_labctl(lab)
        os.makedirs(os.path.join(lab, "srv", "labtest"), exist_ok=True)
        with flock(os.path.join(lab, "srv", "labtest", "start.lock"), 600):
            if not ctl.running():
                print("starting the lab server ...", flush=True)
                ctl.start()
        ctl.send("tick rate 100")            # the checks wait for ticks, not for the clock
        sv = Server(lab, ctl)
        if not os.path.isfile(os.path.join(lab, "registry.json")):
            sv.call("registry %s" % os.path.join(lab, "registry.json"), 300)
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
    extra = collections.OrderedDict() if args.no_special else specials(collections.OrderedDict(o for o in order if o[0] not in {s.split(":")[0] for s in skipped}), info)
    for name, (_, files) in extra.items():
        tasks.put((name, files))
        order.append((name, files))
        total += 1
    jobs = max(1, min(args.jobs, total))
    for _ in range(jobs):
        tasks.put((None, None))
    procs = [multiprocessing.Process(target=worker, args=(n, args, lab, pack, root, info, extra, tasks, results), daemon=True) for n in range(jobs)]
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
    print("LABTEST TOTAL: %d of %d families and special runs tested, %d passed, %d with findings, %d files failed to load, %d not tested, %.0f s" % (
        len([1 for r in done.values() if "error" not in r]), len(fam) + len(extra) + len(missing), len([1 for n, r in done.items() if "error" not in r and n not in bad]), len(bad), failed, len(skipped), time.time() - t0))
    for s in skipped:
        print("  NOT TESTED " + s)
    if args.json:
        with open(args.json, "w") as f:
            json.dump({"pack": pack, "root": root, "families": done, "skipped": skipped, "loadall": loaded}, f)
    return 2 if skipped else 1 if bad or failed else 0


if __name__ == "__main__":
    sys.exit(main())
