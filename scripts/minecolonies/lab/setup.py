#!/usr/bin/env python3
"""Makes a lab on a fresh machine: a NeoForge server with the colony mods and our harness mod. See README.md.

  python3 setup.py <lab folder> --installer neoforge-21.1.268-installer.jar --mods <folder with the five mod jars> [--port 25599]

Needs Linux, a JDK 21 (java, javac, jar), Python 3.9+, 300 MB of disk and 4 GB of free RAM. The installer fetches Minecraft's server
from maven.neoforged.net, piston-meta.mojang.com, piston-data.mojang.com and libraries.minecraft.net. Running this script accepts the
Minecraft EULA (https://aka.ms/MinecraftEULA): it writes eula=true. The server listens on 127.0.0.1 only.
"""
import argparse, hashlib, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
INSTALLER = ("neoforge-21.1.268-installer.jar", "6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff",
             "https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar")
MODS = {        # the harness is compiled against exactly these; they are in the server pack this repository installs (docs/CUS2-PLAN.md)
    "minecolonies-1.1.1368-1.21.1.jar": "c3a2542aaced85aabfc58b38415b70e6b095a16787056e07880fc94320f09a9b",
    "structurize-1.0.832-1.21.1.jar": "b6ede7635c63a80bd3d034c1ad3e74c648b8478f341f883d7d29c3dcf90b79ce",
    "blockui-1.0.209-1.21.1.jar": "eec023231b21a606306cac6c588b5b07f51741f5e5bc831dba709d52332b82ab",
    "domum-ornamentum-1.0.231-main.jar": "04c0c902bdbcbd48e38bee5a323907ae0b7b7db4ff4a3e4da7c45334b65610a1",
    "multipiston-1.2.58-1.21.1.jar": "7ca26db4648589b7f76694c249d5096c0c0afb7615fe6adf9f638c6c825c15e7",
}
PROPERTIES = r"""difficulty=peaceful
enable-command-block=true
generate-structures=false
generator-settings={"layers"\:[{"block"\:"minecraft\:bedrock","height"\:1},{"block"\:"minecraft\:stone","height"\:123},{"block"\:"minecraft\:dirt","height"\:3},{"block"\:"minecraft\:grass_block","height"\:1}],"biome"\:"minecraft\:plains"}
level-type=minecraft\:flat
max-players=2
max-tick-time=-1
motd=lab
online-mode=false
server-ip=127.0.0.1
server-port=%d
simulation-distance=4
spawn-animals=true
spawn-monsters=false
spawn-npcs=true
spawn-protection=0
sync-chunk-writes=false
view-distance=4
"""


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lab"); ap.add_argument("--installer", required=True); ap.add_argument("--mods", required=True)
    ap.add_argument("--port", type=int, default=25599)
    a = ap.parse_args()
    lab = os.path.abspath(a.lab); srv = os.path.join(lab, "srv")
    bad = []
    if os.path.exists(srv):
        bad.append("%s is there already: give a new folder" % srv)
    for tool in ("java", "javac", "jar"):
        if not shutil.which(tool):
            bad.append("no %s in PATH (JDK 21 needed)" % tool)
    if shutil.which("java"):
        v = re.search(r'version "([^"]*)"', subprocess.run(["java", "-version"], capture_output=True, text=True).stderr)
        if not v or not re.match(r"21(\.|$)", v.group(1)):
            bad.append("java in PATH is version %s, 21 is needed" % (v.group(1) if v else "unknown"))
    for path, want, what in [(a.installer, INSTALLER[1], INSTALLER[2])] + [(os.path.join(a.mods, n), h, n) for n, h in MODS.items()]:
        if not os.path.isfile(path):
            bad.append("missing: %s (%s)" % (path, what))
        elif sha(path) != want:
            bad.append("another file than the lab was made for: %s (sha256 should be %s)" % (path, want))
    if bad:
        sys.exit("\n".join(bad))
    os.makedirs(os.path.join(srv, "mods")); os.makedirs(os.path.join(srv, "labtest")); os.makedirs(os.path.join(srv, "blueprints"))
    print("installing the server (up to a few minutes) ...", flush=True)
    r = subprocess.run(["java", "-jar", os.path.abspath(a.installer), "--installServer", srv], cwd=lab, capture_output=True, text=True)
    if r.returncode or not os.path.isfile(os.path.join(srv, "libraries/net/neoforged/neoforge/21.1.268/unix_args.txt")):
        sys.exit("the installer failed:\n" + (r.stdout + r.stderr)[-3000:])
    for n in MODS:
        shutil.copy(os.path.join(a.mods, n), os.path.join(srv, "mods"))
    write(os.path.join(srv, "eula.txt"), "eula=true\n")
    write(os.path.join(srv, "user_jvm_args.txt"), "-Xmx3G -Xms1G\n")
    write(os.path.join(srv, "server.properties"), PROPERTIES % a.port)
    write(os.path.join(srv, "config", "structurize-server.toml"), "[gameplay]\n\tmaxCachedChanges = 1\n")     # no undo history: it eats the heap
    for n in ("labctl.py", "start.sh", "restart_idle.py"):
        shutil.copy(os.path.join(HERE, n), lab)
    subprocess.run(["bash", os.path.join(HERE, "harness", "build.sh"), srv], check=True)
    sys.path.insert(0, lab)
    import labctl
    print("first start: %.0f s" % labctl.start(timeout=600), flush=True)
    print(labctl.cmd("lab packs"))
    print(labctl.cmd("lab registry %s" % os.path.join(lab, "registry.json"), timeout=300))
    print("the lab is ready and running: MC_LAB=%s python3 %s <built pack folder>" % (lab, os.path.join(os.path.dirname(HERE), "labtest.py")))


if __name__ == "__main__":
    main()
