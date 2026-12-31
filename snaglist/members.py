"""Calling a member: either a command line, or an inbox folder where a person carries the messages."""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import live


class Waiting(Exception):
    """An inbox member has not answered yet."""


class CallFailed(Exception):
    pass


def ask(root, name, member, ticket, prompt):
    """Send a prompt, return the reply. `ticket` names the message, e.g. trench-letter-1-work."""
    if "inbox" in member:
        box = Path(root) / member["inbox"]
        box.mkdir(parents=True, exist_ok=True)
        reply = box / f"{ticket}.{name}.reply.md"
        if reply.is_file() and reply.stat().st_size:
            live.gone(root, name, ticket)
            return reply.read_text("utf-8")
        asked = box / f"{ticket}.{name}.prompt.md"
        asked.write_text(prompt, "utf-8")
        live.wait(root, name, ticket)
        raise Waiting(f"{name}: send {asked} and save the answer as {reply.name} in the same folder")
    with live.busy(root, name, ticket, member.get("timeout", 300)):
        return run(name, member, prompt)


def run(name, member, prompt):
    command = member["command"]
    program = shutil.which(command[0])
    if not program:
        raise CallFailed(f"{command[0]} is not installed")
    # An empty folder: the member sees what the prompt gives it, not your project.
    with tempfile.TemporaryDirectory(prefix="snaglist-") as empty:
        with tempfile.TemporaryDirectory(prefix="snaglist-prompt-") as aside:
            note = Path(aside) / "prompt.md"
            note.write_text(prompt, "utf-8")
            by_file = any("{prompt_file}" in c for c in command)
            args = [program] + [c.replace("{prompt_file}", str(note)) for c in command[1:]]
            try:
                done = subprocess.run(args, input=None if by_file else prompt, cwd=empty, text=True,
                                      encoding="utf-8", errors="replace", capture_output=True,
                                      stdin=subprocess.DEVNULL if by_file else None,
                                      timeout=member.get("timeout", 300), env={**os.environ, "NO_COLOR": "1"})
            except subprocess.TimeoutExpired:
                raise CallFailed(f"no answer after {member.get('timeout', 300)} s") from None
            except OSError as e:
                raise CallFailed(str(e)) from None
    if done.returncode:
        tail = (done.stderr or done.stdout).strip().splitlines()[-1:] or ["no message"]
        raise CallFailed(f"exit code {done.returncode}: {tail[0][:200]}")
    if not done.stdout.strip():
        raise CallFailed("empty answer")
    return re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", done.stdout)
