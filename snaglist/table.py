"""The table: who is seated, who does what, and who has proved they answer."""
import json
import random
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROOF_DAYS = 7


class TableError(ValueError):
    pass


def now():
    return datetime.now(timezone.utc)


def stamp():
    return now().isoformat(timespec="seconds")


def load(root):
    path = Path(root) / "table.toml"
    if not path.is_file():
        raise TableError(f"no table.toml in {Path(root).resolve()} (create one with: snaglist init)")
    try:
        t = tomllib.loads(path.read_text("utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise TableError(f"table.toml: {e}") from None
    for m in t.get("members", {}).values():
        m["family"] = str(m.get("family", "")).strip().casefold()  # xAI and xai are the same family
    problems = check(t)
    if problems:
        raise TableError("table.toml: " + "; ".join(problems))
    return t


def check(t):
    """A table is wrong if it seats a stranger, or lets a family review its own work."""
    members, subjects, bad = t.get("members", {}), t.get("subjects", {}), []
    for name, m in members.items():
        if not m.get("family"):
            bad.append(f"{name} has no family")
        if sum(k in m for k in ("command", "inbox")) != 1:
            bad.append(f"{name} needs either a command or an inbox")
    if not subjects:
        bad.append("no subjects")
    watch = t.get("watch", [])
    if not isinstance(watch, list) or not all(isinstance(w, str) for w in watch):
        bad.append('watch must be a list of folders, such as ["~/my-project"]')
    lead = t.get("lead")
    if lead and lead not in members:
        bad.append(f"the lead, {lead}, is not a member")
    for subject, s in subjects.items():
        does, reviews, consult = s.get("does", []), s.get("reviews", []), s.get("consult", [])
        strangers = [n for n in dict.fromkeys(does + reviews + consult) if n not in members]
        bad += [f"{subject}: {n} is not a member" for n in strangers]
        if not does or not reviews:
            bad.append(f"{subject}: needs someone who does and someone who reviews")
        if strangers:
            continue
        if lead in does:
            bad.append(f"{subject}: {lead} leads, so it does none of the work")
        if consult and len({members[n].get("family") for n in consult}) < 2:
            bad.append(f"{subject}: opinions need members from at least two families")
        for n in does:
            if all(members[r].get("family") == members[n].get("family") for r in reviews):
                bad.append(f"{subject}: nobody from another family can review {n}")
    return bad


def proofs(root):
    path = Path(root) / "proofs.json"
    return json.loads(path.read_text("utf-8")) if path.is_file() else {}


def record(root, name, ok, detail):
    p = proofs(root)
    p[name] = {"ok": ok, "at": stamp(), "detail": detail}
    (Path(root) / "proofs.json").write_text(json.dumps(p, indent=1, ensure_ascii=False) + "\n", "utf-8")


def standing(root, name):
    """Returns (may be called, reason). A member is never trusted on its word."""
    p = proofs(root).get(name)
    if not p:
        return False, "never probed"
    if not p["ok"]:
        return False, f"last call failed: {p['detail']}"
    if now() - datetime.fromisoformat(p["at"]) > timedelta(days=PROOF_DAYS):
        return False, f"last proof is older than {PROOF_DAYS} days"
    return True, f"answered on {p['at'][:16].replace('T', ' ')} UTC"


def seat(root, t, subject, author=None, skip=()):
    """Pick the first author and reviewer who are both proven and come from different families."""
    if subject not in t["subjects"]:
        raise TableError(f"subject {subject!r} is not in table.toml")
    s, m = t["subjects"][subject], t["members"]
    for a in [author] if author else s["does"]:
        for r in s["reviews"]:
            if r not in skip and m[a]["family"] != m[r]["family"] and standing(root, a)[0] and standing(root, r)[0]:
                return a, r
    why = "; ".join(f"{n}: {standing(root, n)[1]}" for n in dict.fromkeys(s["does"] + s["reviews"])
                    if not standing(root, n)[0])
    if skip:
        raise TableError(f"nobody else can review: {', '.join(dict.fromkeys(skip))} failed the drill on this job. "
                         f"Add a member of another family to the reviews of {subject!r}")
    raise TableError(f"nobody can take {subject!r} right now ({why}). Run: snaglist probe")


def question():
    a, b = random.randint(100, 999), random.randint(100, 999)
    return f"Reply with one number only, no words: what is {a} + {b}?", str(a + b)
