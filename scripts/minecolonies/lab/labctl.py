#!/usr/bin/env python3
"""Control of the lab server in lab/srv (127.0.0.1 only): start, stop, send console commands, wait for results.

Module use:
    import labctl
    labctl.fresh_world()                 # stop + delete lab/srv/world
    labctl.start()                       # boots, returns when the log shows "Done ("
    line = labctl.cmd('lab packs')       # -> 'LAB-OK packs count=23'  (raises LabError on LAB-FAIL or timeout)
    labctl.kv(line)['count']             # -> '23'
    labctl.stop()

CLI use:
    labctl.py start | stop | status | fresh
    labctl.py cmd [--timeout S] [--regex R] <console command ...>
    labctl.py run <file>                 # one console command per line, '#' comments, stops at the first failure

Only the standard library is used. Commands are sent one at a time: the harness answers every "lab <sub> ..."
command with exactly one line "LAB-OK <sub> ..." or "LAB-FAIL <sub> <reason>" in srv/out.txt.

Several processes on ONE server: cmd() holds an exclusive file lock (srv/.labctl.lock) from sending the command
until its result line, so result lines are never mixed up between processes. A test that needs several commands
without anybody else in between (place, dump, blocks, clear on one plot) wraps them:
    with labctl.lock():
        labctl.cmd(...); labctl.cmd(...)
The lock is per process (not per thread). Everything is relative to the folder this file is in: a copy of lab/
(with another server-port in its srv/server.properties) is an independent second server with its own labctl.py.
"""
import contextlib
import errno
import fcntl
import os
import re
import shutil
import subprocess
import sys
import time

LAB = os.path.dirname(os.path.abspath(__file__))
SRV = os.path.join(LAB, "srv")
START_SH = os.path.join(LAB, "start.sh")
OUT = os.path.join(SRV, "out.txt")
FIFO = os.path.join(SRV, "in")
PID_FILE = os.path.join(SRV, "java.pid")
LOCK_FILE = os.path.join(SRV, ".labctl.lock")
POLL_S = 0.05

# What the vanilla command parser prints when it rejects a line.
PARSER_ERRORS = re.compile(
    r"Unknown or incomplete command|Incorrect argument for command|<--\[HERE\]|Expected (whitespace|integer|quote)|"
    r"Unclosed quoted string|Integer must not be (less|more) than")


class LabError(RuntimeError):
    """LAB-FAIL line, rejected command, timeout, or the server is not there."""


def _pid():
    try:
        with open(PID_FILE) as f:
            pid = int(f.read().strip())
    except (OSError, ValueError):
        return None
    try:
        with open("/proc/%d/cmdline" % pid, "rb") as f:
            cmdline = f.read().replace(b"\0", b" ")
    except OSError:
        return None
    # The pid file can outlive its process: only a java process started from the NeoForge args file counts.
    return pid if b"neoforge" in cmdline and b"java" in cmdline else None


def running():
    """True while the lab server's java process (the pid in srv/java.pid) is alive."""
    return _pid() is not None


def _size():
    try:
        return os.path.getsize(OUT)
    except OSError:
        return 0


def _read_from(offset):
    """New complete lines of out.txt from a byte offset; returns (lines, new_offset)."""
    try:
        with open(OUT, "rb") as f:
            f.seek(offset)
            data = f.read()
    except OSError:
        return [], offset
    end = data.rfind(b"\n")
    if end < 0:
        return [], offset
    text = data[:end].decode("utf-8", "replace")
    return text.split("\n"), offset + end + 1


def tail(n=30):
    """The last n lines of the server console log."""
    try:
        with open(OUT, "rb") as f:
            f.seek(max(0, _size() - 20000))
            return f.read().decode("utf-8", "replace").splitlines()[-n:]
    except OSError:
        return []


def start(timeout=900):          # the small lab needs 15-40 s, the complete server pack two minutes and more; a server that dies ends the wait at once
    """Starts the server (if it is not running) and waits for 'Done ('. Returns the seconds it took."""
    if running():
        return 0.0
    t0 = time.time()
    subprocess.Popen(["bash", START_SH, SRV], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, cwd=LAB)
    offset = 0
    seen_pid = False
    while time.time() - t0 < timeout:
        time.sleep(1.0)
        lines, offset = _read_from(offset)
        for line in lines:
            if "Done (" in line and "For help" in line:
                return time.time() - t0
        if running():
            seen_pid = True
        elif seen_pid or time.time() - t0 > 20:
            raise LabError("server process ended during start:\n" + "\n".join(tail(40)))
    raise LabError("no 'Done (' within %d s:\n%s" % (timeout, "\n".join(tail(40))))


def send(text):
    """Writes one console line to the server's stdin fifo."""
    if not running():
        raise LabError("server is not running")
    try:
        fd = os.open(FIFO, os.O_WRONLY | os.O_NONBLOCK)
    except OSError as e:
        if e.errno == errno.ENXIO:
            raise LabError("nothing reads %s (server not running?)" % FIFO)
        raise
    try:
        os.write(fd, (text.strip() + "\n").encode("utf-8"))
    finally:
        os.close(fd)


_lock_fd = None
_lock_depth = 0


@contextlib.contextmanager
def lock(timeout=900):
    """Exclusive use of this lab server among all processes that use labctl (file lock, re-entrant in one process)."""
    global _lock_fd, _lock_depth
    if _lock_depth == 0:
        fd = os.open(LOCK_FILE, os.O_CREAT | os.O_RDWR, 0o644)
        deadline = time.time() + timeout
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as e:
                if e.errno not in (errno.EAGAIN, errno.EACCES):
                    os.close(fd)
                    raise
                if time.time() > deadline:
                    os.close(fd)
                    raise LabError("lab server busy: %s is held by another process for more than %d s" % (LOCK_FILE, timeout))
                time.sleep(0.02)
        _lock_fd = fd
    _lock_depth += 1
    try:
        yield
    finally:
        _lock_depth -= 1
        if _lock_depth == 0:
            fd, _lock_fd = _lock_fd, None
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            finally:
                os.close(fd)


def cmd(text, wait_regex=None, timeout=120):
    """Sends a console command and returns the result line (from 'LAB-OK' on); see _cmd. Holds lock() meanwhile."""
    with lock():
        return _cmd(text, wait_regex, timeout)


def _cmd(text, wait_regex=None, timeout=120):
    """Sends a console command and returns the result line (from 'LAB-OK' on).

    wait_regex: what ends the wait. Default for 'lab <sub> ...' is the harness line 'LAB-(OK|FAIL) <sub> '. For any
    other command give a regex of the log line you expect, or leave it None to send without waiting (returns '').
    Raises LabError on a LAB-FAIL line, when the command parser rejects the line, when the server stops, on timeout.
    """
    text = text.strip()
    words = text.split()
    if wait_regex is None and len(words) >= 2 and words[0] == "lab":
        if words[1] == "tag" and len(words) >= 4:      # lab tag <tag> <sub> ... answers "LAB-OK #<tag> <sub> ..."
            wait_regex = r"LAB-(OK|FAIL) #%s %s( |$)" % (re.escape(words[2]), re.escape(words[3]))
        else:
            wait_regex = r"LAB-(OK|FAIL) %s( |$)" % re.escape(words[1])
    offset = _size()
    send(text)
    if wait_regex is None:
        return ""
    pattern = re.compile(wait_regex)
    deadline = time.time() + timeout
    while True:
        lines, offset = _read_from(offset)
        for line in lines:
            if pattern.search(line):
                at = line.find("LAB-")
                result = line[at:] if at >= 0 else line
                if result.startswith("LAB-FAIL"):
                    raise LabError(result)
                return result
            if PARSER_ERRORS.search(line):
                raise LabError("command rejected: %s | %s" % (text, line.strip()))
        if time.time() > deadline:
            raise LabError("timeout after %d s waiting for /%s/ after: %s" % (timeout, wait_regex, text))
        if not running():
            raise LabError("server stopped while waiting for: %s\n%s" % (text, "\n".join(tail(20))))
        time.sleep(POLL_S)


def kv(line):
    """key=value pairs of a result line as a dict (values are strings; quoted values lose their quotes)."""
    out = {}
    for m in re.finditer(r'(\w+)=("[^"]*"|\'[^\']*\'|\[[^\]]*\]|\{[^}]*\}|\S+)', line):
        v = m.group(2)
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        out[m.group(1)] = v
    return out


def stop(timeout=120):
    """Sends 'stop' and waits for the java process to end. Returns True if a server was running."""
    pid = _pid()
    if pid is None:
        return False
    send("stop")
    t0 = time.time()
    while time.time() - t0 < timeout:
        if _pid() != pid:
            return True
        time.sleep(0.5)
    raise LabError("server pid %d still alive %d s after 'stop'" % (pid, timeout))


def fresh_world():
    """Stops the server and deletes lab/srv/world, so the next start generates a new flat world."""
    stop()
    world = os.path.join(SRV, "world")
    if os.path.isdir(world):
        shutil.rmtree(world)
    return world


def _main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    op, args = argv[0], argv[1:]
    try:
        if op == "start":
            print("started in %.1f s" % start())
        elif op == "stop":
            print("stopped" if stop() else "was not running")
        elif op == "status":
            print("running pid %d" % _pid() if running() else "not running")
        elif op == "fresh":
            print("deleted " + fresh_world())
        elif op == "cmd":
            timeout, regex = 120, None
            while args and args[0] in ("--timeout", "--regex"):
                if args[0] == "--timeout":
                    timeout = int(args[1])
                else:
                    regex = args[1]
                args = args[2:]
            print(cmd(" ".join(args), regex, timeout))
        elif op == "run":
            with open(args[0]) as f:
                for raw in f:
                    line = raw.strip()
                    if line and not line.startswith("#"):
                        print("> " + line)
                        print(cmd(line, None, 600))
        else:
            print("unknown operation: " + op, file=sys.stderr)
            return 2
    except LabError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
