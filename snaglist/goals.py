"""A goal: a big piece of work that takes days and several jobs. One file per goal, in goals/. This says what is wrong with it.

After the goals of OpenFactory 1.24.0 (Copyright (c) 2026 Agently, MIT, see THIRD_PARTY.md). Added here: a goal that says
done must name a job that the gate accepted, and that still holds today. Every field is explained in the starter's example.
"""
import tomllib
from datetime import date
from pathlib import Path

from . import gate, job as jobs, table

NEEDS = {"trials": ("on", "what", "result"), "changes": ("what", "why"), "holds": ("what",), "dates": ("said_on", "was", "now"), "cuts": ("on", "what")}
DAYS = {"trials": ("on",), "holds": ("until", "ended"), "dates": ("said_on", "was", "now"), "cuts": ("on",)}
PAST = {"trials": ("on",), "holds": ("ended",), "dates": ("said_on",), "cuts": ("on",)}


def malformed(g, today):
    bad = [f"“{k}” is missing" for k in ("title", "ask", "owner", "started") if not g.get(k)]
    for part, fields in NEEDS.items():
        rows = g.get(part, [])
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            bad.append(f"{part} must be written as [[{part}]]")
            continue
        bad += [f"{part}: “{f}” is missing" for r in rows for f in fields if not r.get(f)]
        bad += [f"{part}: {f} must be a date such as 2027-01-31, without quotes" for r in rows for f in DAYS.get(part, ())
                if r.get(f) and type(r[f]) is not date]
    if g.get("started") and type(g["started"]) is not date:
        bad.append("started must be a date such as 2027-01-31, without quotes")
    if type(g.get("quiet_days", 1)) is not int:
        bad.append("quiet_days must be a number, without quotes")
    if bad:
        return bad
    past = [g["started"]] + [r[f] for part, fields in PAST.items() for r in g.get(part, []) for f in fields if r.get(f)]
    return ["something is written as done on a day still to come"] if any(d > today for d in past) else []


def holds(root, ident):
    try:
        return not [w for w in gate.verify(jobs.Job(root, str(ident))) if "--allow-run" not in w]
    except (jobs.JobError, ValueError, KeyError, OSError):
        return False


def judge(root, g, today):
    """Returns (what its owner must look at, what only the person can settle)."""
    owner, person = malformed(g, today), []
    if owner:
        return owner, person
    for c in g.get("changes", []):
        if not c.get("yes"):
            person.append(f"your request was changed without your yes: {c['what']}")
    if g.get("done"):
        if not g.get("job") or not holds(root, g["job"]):
            owner.append("it says done, and names no job that the gate accepts today")
        return owner, person
    trials = sorted(g.get("trials", []), key=lambda t: t["on"])
    idle = (today - (trials[-1]["on"] if trials else g["started"])).days
    if idle > g.get("quiet_days", 1):
        owner.append(f"nothing was really tried for {idle} days" if trials else "nobody has tried the whole yet")
    for h in g.get("holds", []):
        if h.get("ended"):
            continue
        if not h.get("why") or not h.get("until"):
            owner.append(f"on hold without a reason or an end: {h['what']}")
        elif h["until"] < today:
            owner.append(f"still on hold after {h['until']}: {h['what']}")
    dates = sorted(g.get("dates", []), key=lambda d: d["said_on"])
    whole = [t["on"] for t in trials if t.get("whole")]
    if any(not whole or d["said_on"] < min(whole) for d in dates):
        owner.append("a date was promised before the whole was tried once")
    later = [d for d in dates if d["now"] > d["was"]]
    if len(later) >= 2 and not any(c["on"] >= later[-1]["said_on"] for c in g.get("cuts", [])):
        person.append(f"the date moved back {len(later)} times: what do we leave out?")
    return owner, person


def check(root, today=None):
    """For the night check: one line per goal."""
    out, today = [], today or table.now().date()
    for p in sorted((Path(root) / "goals").glob("*.toml")):
        if p.name == "example.toml":
            continue
        try:
            g = tomllib.loads(p.read_text("utf-8"))
            owner, person = judge(root, g, today)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
            g, owner, person = {}, [f"it cannot be read: {e}"], []
        out.append((f"Goal, {g.get('title', p.name)}: on track", not owner + person,
                    "; ".join([*owner, *(f"FOR YOU: {x}" for x in person)])))
    return out
