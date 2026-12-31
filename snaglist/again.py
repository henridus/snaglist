"""The same reason of refusal two rounds running, and the same job running twice at once.

Two refusals have the same reason when the program of Spool that groups failed checks gives them one fingerprint.
It leaves durations out, so "took 12 ms" and "took 15 ms" are one reason. See spool/README.md.
"""
import json
import os
import re
from contextlib import contextmanager

from .spool import ci_failure_grouping as spool


def reasons(checks):
    """One line per thing refused. A snag is known by its number, because reviewers rephrase. Left out: the bare verdict,
    which gives no reason, and a test that was not run, which is not the author's fault."""
    out = []
    for c in checks:
        if not c["ok"] and c["what"] != "The reviewer accepted it" and "was not run" not in c["detail"]:
            snags = re.findall(r"\b(S\d+) (?:is open|was closed)", c["detail"]) if c["what"] == "No snag is left" else []
            out += [(c["what"], s) for s in snags] or [(c["what"], c["detail"])]
    return out


def same(job, n):
    """What the gate refused in round n and had already refused, for the same reason, in the round before."""
    if job.record(n - 1).get("drill", {}).get("missed"):
        return []  # the same text went to another reviewer: the author has not tried again
    failures, said = [], {}
    for k in (n - 1, n):
        p = job.round(k) / "gate.json"
        for i, (what, detail) in enumerate(reasons(json.loads(p.read_text("utf-8"))["checks"]) if p.is_file() else []):
            said[f"{k}-{i}"] = k, f"{detail} is still there" if what == "No snag is left" else detail
            failures.append({"id": f"{k}-{i}", "user_id": "gate", "repository": job.id, "check": what, "exit_code": 1,
                             "error_lines": [detail], "run_at": k})
    groups = spool.plan({"failures": failures, "existing": [], "ignore_prefixes": []})["repairs"]
    return [said[g["failure_ids"][-1]][1] for g in groups if {said[i][0] for i in g["failure_ids"]} == {n - 1, n}]


class Busy(ValueError):
    pass


@contextmanager
def alone(job):
    """One run per job at a time: two would pay for every call twice. The system lets go when the program ends, even badly."""
    with (job.dir / ".running").open("a+b") as f:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Busy(f"{job.id} is already running. Starting it twice would pay for every call twice") from None
        yield
