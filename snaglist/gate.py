"""The gate. The only place that writes "done". No model is called here."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import council, drill, enclosure, review
from .job import sha
from .table import stamp

SEES = "The reviewer still finds planted errors"


def run_check(job, work, command, bare=False):
    """Runs a check written by the person in job.toml, in a scratch copy, on the delivered file. In the fence, unless told otherwise."""
    with tempfile.TemporaryDirectory(prefix="snaglist-check-") as d:
        if (job.dir / "checks").is_dir():
            shutil.copytree(job.dir / "checks", d, dirs_exist_ok=True)
        shutil.copyfile(work, Path(d) / job.spec["deliverable"])
        if not bare:
            ran, code, said = enclosure.run(command, Path(d), job.spec["deliverable"])
            if not ran:
                return False, f"it was not run, {said}. To run it with your own rights instead: --allow-run --without-fence"
            return code == 0, "" if code == 0 else (said.splitlines()[-1][:200] if said else f"exit code {code}")
        try:
            p = subprocess.run(command, cwd=d, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=60, stdin=subprocess.DEVNULL,
                               env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, str(e)
    lines = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode == 0, "" if p.returncode == 0 else (lines[-1][:200] if lines else f"exit code {p.returncode}")


def decide(job, allow_run=False):
    """Returns the list of checks as (what, ok, detail). Done means every one of them is ok.
    allow_run: True runs the job's own tests in the fence, "bare" runs them with your rights."""
    out = []

    def add(what, ok, detail=""):
        out.append({"what": what, "ok": bool(ok), "detail": "" if ok else detail})

    rounds = job.reviewed()
    if not rounds:
        add("There is a reviewed work", False, "no round has both a work and a review")
        return out
    n, work, r, errors = rounds[-1]
    rec, path = job.record(n), job.work_path(n)
    add("Something was delivered", work.strip(), "the file is empty")
    families = [str(rec.get(k, "")).strip().casefold() for k in ("author_family", "reviewer_family")]
    add("Author and reviewer come from different families", all(families) and families[0] != families[1],
        f"the author's family is {families[0] or 'unknown'}, the reviewer's is {families[1] or 'unknown'}")
    unreviewed = job.work_path(n + 1).is_file()
    add("The review is about this exact text", rec.get("reviewed_sha256") == sha(path) and not unreviewed,
        "the work changed after it was reviewed")
    add("The review follows the form", not errors, "the review is not usable: " + "; ".join(errors))
    add("The reviewer accepted it", r["verdict"] == "ACCEPTED", f"the reviewer's verdict is {r['verdict'] or 'missing'}")
    d = rec.get("drill")
    if d or (rec.get("drill_asked") and r["verdict"] == "ACCEPTED"):
        add(SEES, d and not d["missed"], f"{rec['reviewer']} accepted, but has not been drilled yet" if not d else
            f"{rec['reviewer']} accepted, then {drill.fault(d)}. Its acceptance does not count")
    if rec.get("consulted"):
        c = council.load(job)
        add("The opinions were heard, and the lead let the work start", c and c["decision"]["decision"] == "GO",
            "the opinions asked for are gone" if not c else f"stopped: {c['decision']['because']}")
    left = [s for s in job.ledger() if s["state"] in ("open", "still there")]
    add("No snag is left", not left, "; ".join(
        f"{s['id']} was closed, but the text still says “{s['quote']}”" if s["state"] == "still there"
        else f"{s['id']} is open: {s['problem']}" for s in left))
    for c in job.spec.get("check", []):
        kind, value = next(iter(c.items()))
        if kind == "contains":
            add(f"The text says “{value}”", review.says(work, value), f"the text does not say “{value}”")
        elif kind == "lacks":
            add(f"The text never says “{value}”", not review.says(work, value), f"the text says “{value}”")
        elif not allow_run:
            add(f"{' '.join(value)} passes", False, f"the test {' '.join(value)} was not run: it executes delivered code, so it needs --allow-run")
        else:
            bare = allow_run == "bare"
            ok, detail = run_check(job, path, value, bare)
            add(f"{' '.join(value)} passes, {'without the' if bare else 'in the'} fence", ok, f"the test {' '.join(value)} failed: {detail}")
    if job.dispute():
        add("Nobody has disputed it", False, job.dispute()["why"])
    return out


def close(job, allow_run=False):
    """Decides, and writes the decision."""
    checks = decide(job, allow_run)
    done = all(c["ok"] for c in checks)
    result = {"state": "done" if done else "refused", "at": stamp(), "round": len(job.reviewed()),
              "checks": checks, "seal": job.seal()}
    text = json.dumps(result, indent=1, ensure_ascii=False) + "\n"
    (job.dir / "gate.json").write_text(text, "utf-8")
    if result["round"]:
        (job.round(result["round"]) / "gate.json").write_text(text, "utf-8")
    return result


def verify(job, allow_run=False):
    """Does an earlier "done" still hold? Redoes every check and compares every fingerprint."""
    g = job.gate()
    if not g or g.get("state") != "done":
        return ["the gate never said done"]
    old, new = g.get("seal", {}), job.seal()
    wrong = [f"{f} changed since" for f in sorted(old.keys() & new.keys()) if old[f] != new[f]]
    wrong += [f"{f} is new" for f in sorted(new.keys() - old.keys())]
    wrong += [f"{f} is gone" for f in sorted(old.keys() - new.keys())]
    return wrong + [c["detail"] for c in decide(job, allow_run) if not c["ok"]]
