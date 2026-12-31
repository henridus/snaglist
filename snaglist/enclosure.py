"""Runs a test on delivered code inside the fence of Spool: no network, nothing of your home folder,
none of your environment variables. It works on a copy, in memory.

If the fence cannot start, the test does not run and does not count. It is never run bare instead.
These are limits against accidents. Whoever writes the test should not be the one who writes the code.
"""
import os
import secrets
import shutil
import subprocess
import sys
import threading
from pathlib import Path

FENCE = Path(__file__).resolve().parent / "spool" / "fence.py"
SECONDS, MEMORY, MOST_SAID, KEPT = 60, 1 << 30, 10 << 20, 4000
# Runs inside, on a copy in memory. The mark comes through the input, never in the command, where any program could read it.
# STARTED: the fence is up. FINISHED: the test reached its end, and the delivered file did not cut it short.
INSIDE = """
import os, resource, runpy, shutil, subprocess, sys
mark, folder, delivered, command = sys.stdin.readline().strip(), sys.argv[1], sys.argv[2], sys.argv[3:]
os.write(1, f"STARTED {mark}\\n".encode())
for what, most in ((resource.RLIMIT_AS, %d), (resource.RLIMIT_CORE, 0)):
    resource.setrlimit(what, (most, most))
shutil.copytree(folder, "/tmp/box")
os.chdir("/tmp/box")

def python(args):
    while args and args[0] in ("-B", "-u", "-I", "-s", "-E"):
        args = args[1:]
    if not args or args[0].startswith("-") and args[0] not in ("-m", "-c") or args[0] in ("-m", "-c") and len(args) < 2:
        sys.exit("write this test as python3 FILE, python3 -m MODULE or python3 -c CODE")
    sys.path.insert(0, "/tmp/box")
    if args[0] == "-m":
        sys.argv = args[1:]
        runpy.run_module(args[1], run_name="__main__", alter_sys=True)
    elif args[0] == "-c":
        sys.argv = ["-c", *args[2:]]
        exec(compile(args[1], "<the test>", "exec"), {"__name__": "__main__"})
    else:
        sys.argv = args
        runpy.run_path(args[0], run_name="__main__")

try:
    if command[0] in ("python", "python3"):
        python(command[1:])
    else:
        code = subprocess.run(command, stdin=subprocess.DEVNULL).returncode
        if code:
            sys.exit(code if code > 0 else 1)
except SystemExit as e:
    if e.code:
        raise
    step = e.__traceback__
    while step:
        if os.path.basename(step.tb_frame.f_code.co_filename) == delivered:
            sys.exit(f"{delivered} ended the test before its time")
        step = step.tb_next
finally:
    sys.stdout.flush()
os.write(1, f"\\nFINISHED {mark}\\n".encode())
""" % MEMORY


def missing():
    """Why the fence cannot be used here, or nothing."""
    if not sys.platform.startswith("linux"):
        return "the fence needs Linux"
    return "" if shutil.which("bwrap") else "the fence needs bubblewrap (its program is bwrap)"


def run(command, folder, delivered):
    """Returns (ran, exit code, what it said). ran is False when the fence did not start."""
    if missing():
        return False, 1, missing()
    python, mark = os.path.realpath(getattr(sys, "_base_executable", "") or sys.executable), secrets.token_hex(8)
    home = os.path.realpath(sys.base_prefix)
    read = ["--read", str(folder)] + ([] if home.startswith("/usr") else ["--read", home])
    size, first, last, late = 0, b"", b"", threading.Event()
    try:
        p = subprocess.Popen([sys.executable, "-I", str(FENCE), "--only", "--local", *read, "--", python, "-P", "-B",
                              "-X", "utf8", "-c", INSIDE, str(folder), delivered, *command],
                             cwd="/", stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except OSError as e:
        return False, 1, str(e)
    with p:
        clock = threading.Timer(SECONDS, lambda: (late.set(), p.kill()))
        clock.start()
        try:
            p.stdin.write(f"{mark}\n".encode())
            p.stdin.close()
        except BrokenPipeError:  # the fence did not start; seen below
            pass
        while piece := p.stdout.read1(1 << 16):  # kept: the start and the end, never all of it
            size, first, last = size + len(piece), (first + piece)[:200], (last + piece)[-KEPT:]
            if size > MOST_SAID:
                p.kill()
                break
        p.wait()
        clock.cancel()
    started, finished = f"STARTED {mark}\n".encode(), f"\nFINISHED {mark}\n".encode()
    said = last.replace(started, b"").replace(finished, b"").decode("utf-8", "replace").strip()
    if started not in first:
        return False, 1, f"the fence did not start: {said[-200:]}"
    if late.is_set():
        return True, 1, f"not finished after {SECONDS} seconds, stopped with all that it started"
    if size > MOST_SAID:
        return True, 1, "stopped: it printed more than 10 MB"
    if p.returncode == 0 and finished not in last:
        return True, 1, said + "\nthe test was cut short before its end, so it proves nothing"
    return True, p.returncode, said
