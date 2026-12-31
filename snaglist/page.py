"""Writes one HTML file: the table, the work with its snags painted on it, and the gate."""
import base64
import json
from pathlib import Path

from . import council, course, job as jobs, review, score, table

HERE = Path(__file__).resolve().parent


def data(root):
    t = table.load(root)
    out = {"note": t.get("note", ""), "score": score.tally(root), "jobs": [], "members": {
        n: {"family": m["family"], "ok": table.standing(root, n)[0], "why": table.standing(root, n)[1],
            "proof": table.proofs(root).get(n, {}).get("detail", "")} for n, m in t["members"].items()}}
    s = t["subjects"]
    out["lead"] = t.get("lead", "")
    out["teams"] = {n: {"name": x.get("team", n), **{k: x.get(k, []) for k in ("does", "reviews", "consult")}} for n, x in s.items()}
    night = Path(root) / "NIGHT.md"
    out["night"] = night.read_text("utf-8").splitlines() if night.is_file() else []
    for j in sorted(jobs.every(root), key=lambda j: not council.load(j)):  # the jobs that used the whole table come first
        c = course.load(root, j.spec["course"]) if j.spec.get("course") else None
        done, rounds = j.reviewed(), []
        for n, work, r, _ in done:
            g, rec = j.round(n) / "gate.json", j.record(n)
            rounds.append({"work": work, "author": rec.get("author"), "reviewer": rec.get("reviewer"),
                           "claim": rec.get("claim", ""), "verdict": r["verdict"], "checked": r["checked"],
                           "drill": rec.get("drill"),
                           "snags": j.ledger(before=n + 1),
                           "gate": json.loads(g.read_text("utf-8")) if g.is_file() else None})
        if rounds and j.gate():
            rounds[-1]["gate"] = j.gate()
        out["jobs"].append({"id": j.id, "title": j.spec["title"], "ask": j.spec["ask"], "file": j.spec["deliverable"],
                            "taken_by": j.spec.get("taken_by", ""), "subject": j.spec["subject"], "council": council.load(j),
                            "course": c and [{"title": x["title"], "by": x["by"], "played": x["by"] in (["reviewer"], ["gate"])
                                                   or ("team" in x["by"] and not x["looks"]) or (x["by"] == ["lead"] and bool(council.load(j)))}
                                                  for x in c["steps"]],
                            "rounds": rounds, "max": j.max_rounds})
    return out


def write(root, out=None):
    html = (HERE / "page.html").read_text("utf-8")
    for w in ("400", "600"):
        font = (HERE / "fonts" / f"barlow-semi-condensed-latin-{w}-normal.woff2").read_bytes()
        html = html.replace(f"@FONT{w}@", base64.b64encode(font).decode())
    # "<" is escaped so that nothing a model wrote can close the script tag.
    html = html.replace("@DATA@", json.dumps(data(root), ensure_ascii=False).replace("<", "\\u003c"))
    out = Path(out) if out else Path(root) / "snaglist.html"
    out.write_text(html, "utf-8")
    return out
