"""The night check: is the gate still a gate, does yesterday's "done" still hold, and can the reviewers still see?

Without --live it calls no model and costs nothing. It alerts on one thing: something that says done and should not,
or a check that no longer works. It repairs nothing.
"""
import json
import shutil
import tempfile
from pathlib import Path

from . import drill, gate, goals, instructions, job as jobs, runner, table
from .members import CallFailed, Waiting


def traps(root):
    """Plays the trap jobs in a copy, with their scripted answers. Each says what must happen in `expect`."""
    source, out = Path(root) / "traps", []
    if not (source / "table.toml").is_file():
        return [("traps", False, f"no traps in {source}: nothing shows that the gate still refuses")]
    with tempfile.TemporaryDirectory(prefix="snaglist-night-") as d:
        copy = Path(d) / "traps"
        shutil.copytree(source, copy)
        t = table.load(copy)
        for j in jobs.every(copy):
            for name in t["members"]:  # each trap starts with a full table: failing a drill costs a seat
                runner.probe(copy, t, name)
            want = j.spec.get("expect")
            try:
                got = runner.run(copy, t, j, say=lambda *_: None)["state"]
            except (Waiting, CallFailed, table.TableError, jobs.JobError) as e:
                got = f"broken ({e})"
            out.append((f"{j.spec['title']}: must be {want}", got == want, f"it is {got}"))
    if {j.spec.get("expect") for j in jobs.every(source)} != {"done", "refused"}:
        out.append(("The traps", False, "they need at least one job that must be done and one that must be refused"))
    return out


def standing_dones(root):
    out, d = [], Path(root) / "jobs"
    for p in sorted(d.iterdir()) if d.is_dir() else []:
        if not (p / "gate.json").is_file():
            continue
        try:
            j = jobs.Job(root, p.name)
            if j.gate().get("state") == "done":
                wrong = [w for w in gate.verify(j) if "--allow-run" not in w]
                note = " (its own test was not run again)" if j.needs_run() else ""
                out.append((f"{j.spec['title']}{note}: still done", not wrong, "; ".join(wrong)))
        except (jobs.JobError, ValueError, KeyError) as e:
            out.append((f"{p.name}: can be read", False, str(e)))
    return out


def big_work(root):
    return goals.check(root)


def what_they_read(root):
    return instructions.check(root, table.load(root).get("watch", []))


def eyes(root, t=None):
    """--live: every reviewer of a subject with a drill gets the planted errors now."""
    out, seen, t = [], set(), t or table.load(root)
    for s in t["subjects"].values():
        for name in s["reviews"] if s.get("drill") else []:
            if (name, s["drill"]) in seen:
                continue
            seen.add((name, s["drill"]))
            ok, why = table.standing(root, name)
            if not ok:
                out.append((f"{name} has a seat", False, why))
                continue
            try:
                r = drill.once(root, t, drill.Drill(root, s["drill"]), name, f"night-{table.stamp()[:10]}-{s['drill']}")
                out.append((f"{name} finds the planted errors", not r["missed"], f"{r['found']} of {r['planted']}"))
            except (Waiting, CallFailed) as e:
                out.append((f"{name} finds the planted errors", False, f"no answer: {e}"))
    return out


def run(root, live=False):
    checks = []
    for part in (traps, standing_dones, big_work, what_they_read) + ((eyes,) if live else ()):
        try:
            checks += part(root)
        except (table.TableError, jobs.JobError, OSError, ValueError, KeyError) as e:  # a broken check is not a good night
            checks.append((f"{part.__name__.replace('_', ' ')}: can be checked", False, str(e)))
    bad = [c for c in checks if not c[1]]
    lines = [f"{table.stamp()[:16].replace('T', ' ')} UTC: {'good' if not bad else f'NOT GOOD, {len(bad)} to look at'}", "",
             "If this date is not today's, count it as not good: the check did not run.", ""]
    lines += [f"- {'ok' if ok else 'NO'}: {what}" + ("" if ok else f", but {why}") for what, ok, why in checks]
    (Path(root) / "NIGHT.md").write_text("\n".join(lines) + "\n", "utf-8")
    with (Path(root) / "night.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": table.stamp(), "good": not bad, "checks": len(checks), "bad": [c[0] for c in bad]},
                           ensure_ascii=False) + "\n")
    return lines, not bad
