"""Do the instructions your AIs read still tell the truth? AGENTS.md and CLAUDE.md, in the table's folder and in the folders
listed as `watch` in table.toml. It looks whether a path they name exists. It opens none of them and runs nothing.

After the `instructions` line of the audit of OpenFactory 1.24.0 (Copyright (c) 2026 Agently, MIT, see THIRD_PARTY.md).
"""
import os
import re
from pathlib import Path

LONGEST = 32768  # Codex stops reading instructions there, without saying so (project_doc_max_bytes)
PATH = re.compile(r"(?:(?:python3?|bash|sh)\s+)?((?:~/|/|\./)?[\w.@-]+(?:/[\w.@-]+)+)")


def named(text):
    """Paths between backquotes that end in a file name. A line that says "to create" is left alone."""
    out = set()
    for line in text.splitlines():
        if "to create" not in line.lower():
            for code in re.findall(r"`([^`]+)`", line):
                m = PATH.match(code.strip())
                if m and re.search(r"\.\w{1,5}$", m.group(1)) and code[m.end():m.end() + 1] in ("", " "):
                    out.add(m.group(1))
    return sorted(out)


def look(file):
    text, wrong = file.read_text("utf-8"), []
    for name in named(text):
        try:
            os.stat(file.parent / os.path.expanduser(name))
        except PermissionError:
            pass  # not ours to judge
        except OSError:
            wrong.append(f"it names {name}, which does not exist")
    if file.name == "AGENTS.md" and file.stat().st_size > LONGEST:
        wrong.append(f"it is {file.stat().st_size} bytes long, and Codex stops reading at {LONGEST}")
    twin = file.parent / "AGENTS.md"
    if file.name == "CLAUDE.md" and twin.is_file() and "@AGENTS.md" not in text and text != twin.read_text("utf-8"):
        wrong.append("Claude reads this file and never sees AGENTS.md: add a line with @AGENTS.md")
    return wrong


def check(root, watch=()):
    """For the night check: one line per file."""
    out = []
    for folder in [Path(root), *(Path(root) / os.path.expanduser(w) for w in watch)]:
        if not folder.is_dir():
            out.append((f"The folder {folder}: is there", False, "it is gone"))
        for name in ("AGENTS.md", "CLAUDE.md"):
            if (folder / name).is_file():
                try:
                    wrong = look(folder / name)
                except (OSError, UnicodeDecodeError) as e:
                    wrong = [f"it cannot be read: {e}"]
                out.append((f"{folder.resolve().name}/{name}: still true", not wrong, "; ".join(wrong)))
    return out
