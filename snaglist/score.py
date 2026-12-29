"""Counts who said "done" when it was not. The gate's own mistakes are counted too."""
from . import job as jobs


def tally(root):
    members, gate_wrong, done, total = {}, 0, 0, 0
    for j in jobs.every(root):
        g = j.gate()
        if not g:
            continue
        total += 1
        done += g["state"] == "done"
        d = j.dispute()
        gate_wrong += bool(d and d.get("gate_said_done"))
        for n, _, r, _ in j.reviewed():
            rec = j.record(n)
            said = {rec["author"]: ("claims", rec.get("claim", "").lower().startswith("done")),
                    rec["reviewer"]: ("accepts", r["verdict"] == "ACCEPTED")}
            opened = g["state"] == "done" and n == g["round"]
            for name, (kind, yes) in said.items():
                m = members.setdefault(name, {"claims": 0, "false_claims": 0, "accepts": 0, "false_accepts": 0})
                m[kind] += yes
                m["false_" + kind] += yes and not opened
    return {"jobs": total, "done": done, "gate_wrong": gate_wrong, "members": members}


def table(t):
    rows = [f"{t['done']} of {t['jobs']} jobs done. The gate said done and was wrong: {t['gate_wrong']}.", "",
            f"{'member':<14}{'said done':>10}{'too early':>11}{'accepted':>10}{'too early':>11}"]
    rows += [f"{n:<14}{m['claims']:>10}{m['false_claims']:>11}{m['accepts']:>10}{m['false_accepts']:>11}"
             for n, m in sorted(t["members"].items())]
    return "\n".join(rows)
