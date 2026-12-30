"""The drill: a work with errors planted on purpose, to see whether a reviewer still finds them."""
import json
import tomllib

from . import review
from .job import Job, JobError
from .table import stamp


class Drill(Job):
    """A job folder under drills/, whose work is already written and wrong. Nobody corrects it."""

    def __init__(self, root, ident):
        super().__init__(root, ident, "drills")
        path = self.dir / "planted.toml"
        try:
            self.planted = tomllib.loads(path.read_text("utf-8")).get("error", [])
            work = self.work_path(1).read_text("utf-8")
        except FileNotFoundError as e:
            raise JobError(f"{e.filename} is missing") from None
        except tomllib.TOMLDecodeError as e:
            raise JobError(f"{path}: {e}") from None
        if not self.planted:
            raise JobError(f"{path}: no [[error]]")
        for e in self.planted:
            if not review.says(work, e.get("quote", "")):
                raise JobError(f"{path}: the work does not say {e.get('quote')!r}")

    def work_path(self, n):
        return self.dir / self.spec["deliverable"]

    def reviewed(self):
        return []


def points(snag, e):
    """Does this snag point at this planted error? It tells where the reviewer looked, not whether its reason is right."""
    if not snag["quote"]:
        return any(review.says(snag["problem"], w) for w in e.get("about", []))
    return any(review.says(snag["quote"], w) or (review.says(w, snag["quote"]) and 2 * len(snag["quote"]) >= len(w))
               for w in [e["quote"], *e.get("also", [])])


def found(planted, snags):
    """Planted errors that were pointed at. One snag counts for one error, so quoting the whole text finds one."""
    left, hit = list(snags), []
    for e in planted:
        s = next((s for s in sorted(left, key=lambda s: sum(points(s, x) for x in planted)) if points(s, e)), None)
        if s:
            left.remove(s)
            hit.append(e["quote"])
    return hit


def fault(d):
    if d.get("unreadable"):
        return "handed in a form that cannot be read, twice, on a text with planted errors"
    return f"missed {len(d['missed'])} of {d['planted']} errors planted in another text"


def once(root, table, drill, name, ticket):
    from . import runner  # the runner uses this module too
    work, errors = drill.work_path(1).read_text("utf-8"), []
    for again in ("", "-again"):  # a form that cannot be read is sent back once, as in a real review
        reply = runner.call(root, table, name, ticket + again, runner.review_prompt(drill, 1, errors))
        r, errors = review.parse(reply)
        errors += review.fits(r, work, set())
        if not errors:
            break
    hit = [] if errors else found(drill.planted, r["snags"])
    result = {"member": name, "at": stamp(), "found": len(hit), "planted": len(drill.planted),
              "missed": [e["quote"] for e in drill.planted if e["quote"] not in hit],
              "verdict": r["verdict"], "form_errors": errors, "reply": reply.strip()}
    with (drill.dir / "results.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")
    return result
