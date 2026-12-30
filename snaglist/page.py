"""Writes one HTML file: the table, the work with its snags painted on it, and the gate."""
import base64
import json
from pathlib import Path

from . import job as jobs, review, score, table

HERE = Path(__file__).resolve().parent


def data(root):
    t = table.load(root)
    out = {"note": t.get("note", ""), "score": score.tally(root), "jobs": [], "members": {
        n: {"family": m["family"], "ok": table.standing(root, n)[0], "why": table.standing(root, n)[1],
            "proof": table.proofs(root).get(n, {}).get("detail", "")} for n, m in t["members"].items()}}
    for j in jobs.every(root):
        done, rounds = j.reviewed(), []
        for i, (n, work, r, errors) in enumerate(done, 1):
            g, rec = j.round(n) / "gate.json", j.record(n)
            rounds.append({"work": work, "author": rec.get("author"), "reviewer": rec.get("reviewer"),
                           "claim": rec.get("claim", ""), "verdict": r["verdict"], "checked": r["checked"],
                           "drill": rec.get("drill"),
                           "snags": review.ledger([(w, x) for _, w, x, _ in done[:i]]),
                           "gate": json.loads(g.read_text("utf-8")) if g.is_file() else None})
        if rounds and j.gate():
            rounds[-1]["gate"] = j.gate()
        out["jobs"].append({"id": j.id, "title": j.spec["title"], "ask": j.spec["ask"], "file": j.spec["deliverable"],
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
