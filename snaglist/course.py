"""A course: the steps one kind of work goes through, from the request to the end. One page per course, in courses/.

The format, and the idea of refusing a course that can end unchecked, follow the workflows of OpenFactory 1.24.0
(Copyright (c) 2026 Agently, MIT, see THIRD_PARTY.md). A page starts with `name`, `does`, `starts` and `ends`; then:

    ## 1. Write
    - By: team                         one or more of lead, team, reviewer, gate, person
    - Next: Review, when it is written one line per way out; without it, the step below; `end` is the end
    - Changes: nothing                 for a step that only looks
    - Asks: the person, when ...       what the person decides in this step
"""
import re
from pathlib import Path

HEAD, WHO = ("name", "does", "starts", "ends"), ("lead", "team", "reviewer", "gate", "person")


class CourseError(ValueError):
    pass


def key(title):
    return "-".join(re.findall(r"[a-z0-9]+", re.sub(r"^\d+\.\s*", "", title.lower())))


def parse(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    head = dict(re.findall(r"^(\w+): *(.+)$", m.group(1), re.M)) if m else {}
    steps = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, rest = block.partition("\n")
        lines = re.findall(r"^- (By|Next|Changes|Asks): *(.+)$", rest, re.M)
        words = re.sub(r"^- (By|Next|Changes|Asks):.*\n?", "", rest, flags=re.M).strip()
        steps.append({"id": key(title), "title": re.sub(r"^\d+\.\s*", "", title.strip()), "text": words,
                      "by": [w.strip() for k, v in lines if k == "By" for w in v.split(",")],
                      "next": [key(v.split(",")[0]) for k, v in lines if k == "Next"],
                      "asks": next((v for k, v in lines if k == "Asks"), ""),
                      "looks": any(k == "Changes" and v.strip(" .") == "nothing" for k, v in lines)})
    for i, s in enumerate(steps):
        s["next"] = s["next"] or [steps[i + 1]["id"] if i + 1 < len(steps) else "end"]
    return head, steps


def reach(by_id, start, without=()):
    """The steps that can be reached from `start` without crossing those in `without`."""
    seen, todo = set(), [start]
    while todo:
        x = todo.pop()
        if x not in seen and x not in without:
            seen.add(x)
            todo += by_id[x]["next"] if x in by_id else []
    return seen


def check(text):
    """Refuses a course that leads nowhere, turns in circles, or can end without a review and the gate."""
    head, steps = parse(text)
    bad = [f"no {k!r} at the top" for k in HEAD if not head.get(k)]
    if not steps:
        return bad + ["no step"]
    by_id = {s["id"]: s for s in steps}
    if len(by_id) != len(steps):
        bad.append("two steps have the same name")
    for s in steps:
        bad += [] if s["by"] else [f"{s['title']}: nobody does it"]
        bad += [f"{s['title']}: unknown role {w!r}" for w in s["by"] if w not in WHO]
        bad += [f"{s['title']} leads to a step that does not exist: {n}" for n in s["next"] if n != "end" and n not in by_id]
    bad += [f"no step is only the {guard}'s" for guard in ("reviewer", "gate") if not any(s["by"] == [guard] for s in steps)]
    if bad:
        return bad
    reached = reach(by_id, steps[0]["id"])
    bad += [f"{s['title']}: no way leads there" for s in steps if s["id"] not in reached]
    for s in steps:
        if "end" not in reach(by_id, s["id"]):
            bad.append(f"{s['title']}: turns in circles, never ends")
        if s["looks"] or "team" not in s["by"]:
            continue
        for guard in ("reviewer", "gate"):
            if "end" in reach(by_id, s["id"], {x["id"] for x in steps if x["by"] == [guard]}):
                bad.append(f"{s['title']}: the course can end without the {guard}")
    return bad


def load(root, name):
    path = Path(root) / "courses" / f"{name}.md"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) or not path.is_file():
        raise CourseError(f"no course {name!r} in {Path(root) / 'courses'}")
    text = path.read_text("utf-8")
    bad = check(text)
    if bad:
        raise CourseError(f"{path}: " + "; ".join(bad))
    head, steps = parse(text)
    return {"id": name, **head, "steps": steps}


def every(root):
    return [load(root, p.stem) for p in sorted((Path(root) / "courses").glob("*.md"))]


def write_step(c):
    """What the author is told: only the steps of the team that change something."""
    return "\n\n".join(f"{s['title']}\n{s['text']}" for s in c["steps"] if "team" in s["by"] and not s["looks"])


def review_step(c):
    return "\n\n".join(s["text"] for s in c["steps"] if s["by"] == ["reviewer"])


def after_gate(c):
    """What is left to do once the gate says done, in order: (step, who, what to ask)."""
    at = next((i for i, s in enumerate(c["steps"]) if s["by"] == ["gate"]), len(c["steps"]))
    return [(s["title"], ", ".join(s["by"]), s["asks"]) for s in c["steps"][at + 1:]]
