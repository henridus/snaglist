"""Runs a test on delivered code inside the fence of Spool: no network, no keys, no file but its own copy.

If the fence cannot start, the test does not run and does not count. It is never run bare instead.
These are limits against accidents. Whoever writes the test should not be the one who writes the code.
"""
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

FENCE = Path(__file__).resolve().parent / "spool" / "fence.py"
SECONDS, MEMORY = 60, 1 << 30
# Runs inside. The mark comes through the input, never in the command, where any program could read it.
# STARTED: the fence is up. FINISHED: the test reached its end, and was not cut short by an os._exit(0).
INSIDE = """
import os, resource, runpy, subprocess, sys
mark, command = sys.stdin.readline().strip(), sys.argv[1:]
os.write(1, f"STARTED {mark}\\n".encode())
for what, most in ((resource.RLIMIT_AS, %d), (resource.RLIMIT_FSIZE, 32 << 20), (resource.RLIMIT_CORE, 0)):
    resource.setrlimit(what, (most, most))
if command[0] in ("python", "python3") and len(command) > 1 and command[1].endswith(".py"):
    sys.argv, sys.path[0] = command[1:], os.getcwd()
    try:
        runpy.run_path(command[1], run_name="__main__")
    except SystemExit as e:
        if e.code:
            raise
        end = e.__traceback__
        while end.tb_next:
            end = end.tb_next
        who = end.tb_frame.f_code.co_filename
        if os.path.basename(who) != os.path.basename(command[1]) and not who.startswith(os.path.dirname(os.__file__) + "/unittest/"):
            sys.exit(f"{os.path.basename(who)} ended the test before its time")
else:
    if command[0] in ("python", "python3"):
        command[0] = sys.executable
    code = subprocess.run(command, stdin=subprocess.DEVNULL).returncode
    if code:
        sys.exit(code if code > 0 else 1)
sys.stdout.flush()
os.write(1, f"FINISHED {mark}\\n".encode())
""" % MEMORY


def missing():
    """Why the fence cannot be used here, or nothing."""
    if not sys.platform.startswith("linux"):
        return "the fence needs Linux"
    return "" if shutil.which("bwrap") else "the fence needs bubblewrap (its program is bwrap)"


def run(command, folder):
    """Returns (ran, exit code, what it said). ran is False when the fence did not start."""
    if missing():
        return False, 1, missing()
    python, mark = os.path.realpath(getattr(sys, "_base_executable", "") or sys.executable), secrets.token_hex(8)
    home = os.path.realpath(sys.base_prefix)
    read = [] if home.startswith("/usr") else ["--read", home]
    try:
        p = subprocess.run([sys.executable, "-I", str(FENCE), "--only", "--local", "--write", str(folder), *read, "--",
                            python, "-B", "-X", "utf8", "-c", INSIDE, *command], cwd=folder, input=mark + "\n",
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=SECONDS)
    except subprocess.TimeoutExpired:
        return True, 1, f"not finished after {SECONDS} seconds, stopped with all that it started"
    except OSError as e:
        return False, 1, str(e)
    started, finished = f"STARTED {mark}\n", f"FINISHED {mark}\n"
    if started not in p.stdout:
        return False, 1, f"the fence did not start: {p.stderr.strip()[-200:]}"
    said = (p.stdout.replace(started, "").replace(finished, "") + p.stderr).strip()
    if p.returncode == 0 and finished not in p.stdout:
        return True, 1, said + "\nthe test was cut short before its end, so it proves nothing"
    return True, p.returncode, said
