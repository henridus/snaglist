"""Opinions before the work. Several members answer the same question, each alone; the lead decides; nobody votes.

A reservation that is still there after the decision becomes a snag before the first line is written,
so the gate cannot open over it.
"""
import json
import re
import shutil

from . import review
from .table import stamp

WAIT = ("GO", "RETHINK")
FIELDS = ("Position", "Reasons", "Risk", "Reservations", "Would change my mind", "Verdict")
FORM = """Position: one sentence, how this should be done
Reasons:
- a fact that can be checked, three lines at most
Risk: the main one
Reservations:
- something the work must settle before it can be called done, one per line. Or: none
Would change my mind: what you would have to see
Verdict: GO or RETHINK"""
DECISION = """Decision: GO or STOP
Because: which opinion you follow and why, in one or two sentences
Dissent: who disagreed and on what. Or: none"""


def fields(text, names):
    """Reads `Name: value` parts. A list under a name keeps one line per item. Returns (values, faults of form)."""
    out, faults, here = {}, [], None
    for line in text.splitlines():
        line = re.sub(r"^[\s>#*]+(?=(?:" + "|".join(names) + r")\b)", "", line).strip()
        m = re.match(r"(" + "|".join(names) + r")\**\s*:\s*\**\s*(.*)", line)
        if m:
            here = m.group(1)
            faults += [f"{here} appears twice"] if here in out else []
            out[here] = m.group(2).strip()
        elif line and not line.startswith("```"):
            if here:
                out[here] = (out[here] + "\n" + line).strip()
            else:
                faults.append(f"outside the form: {line[:80]}")
    return out, faults


def items(value):
    lines = [re.sub(r"^[-*•]\s+", "", x).strip() for x in value.splitlines() if x.strip()]
    return [x for x in lines if review.norm(x).strip(" .") != "none"]


def parse(text):
    """Returns (opinion, errors). A GO that hides a reservation is sent back, like an accepted work with a remark."""
    f, faults = fields(text, FIELDS)
    errors = [f"{k} is missing" for k in FIELDS if not f.get(k)] + faults
    o = {"position": f.get("Position", ""), "reasons": items(f.get("Reasons", "")), "risk": f.get("Risk", ""),
         "reservations": items(f.get("Reservations", "")), "change": f.get("Would change my mind", ""),
         "verdict": f.get("Verdict", "").strip("*. ").upper()}
    if f.get("Reasons") and not 1 <= len(o["reasons"]) <= 3:
        errors.append(f"{len(o['reasons'])} reasons, between 1 and 3 are needed")
    if f.get("Verdict") and o["verdict"] not in WAIT:
        errors.append(f"unknown verdict {o['verdict']!r}")
    if o["verdict"] == "GO" and o["reservations"]:
        errors.append("GO with a reservation: then the verdict is RETHINK")
    if o["verdict"] == "RETHINK" and not o["reservations"]:
        errors.append("RETHINK without a reservation: say what must be settled")
    if len(text.split()) > review.MAX_WORDS:
        errors.append(f"{len(text.split())} words, {review.MAX_WORDS} at most")
    return o, errors


def parse_decision(text):
    f, faults = fields(text, ("Decision", "Because", "Dissent"))
    errors = [f"{k} is missing" for k in ("Decision", "Because", "Dissent") if not f.get(k)] + faults
    d = {"decision": f.get("Decision", "").strip("*. ").upper(), "because": f.get("Because", ""), "dissent": f.get("Dissent", "")}
    if f.get("Decision") and d["decision"] not in ("GO", "STOP"):
        errors.append(f"unknown decision {d['decision']!r}")
    return d, errors


def load(job):
    p = job.dir / "council.json"
    return json.loads(p.read_text("utf-8")) if p.is_file() else None


def reservations(job):
    """What the opinions left open, as snags raised before round 1. A reservation repeated word for word counts once."""
    c, seen, out = load(job), set(), []
    given = [(o["by"], o["last"]["reservations"]) for o in (c or {}).get("opinions", [])]
    given += [(o["by"], o.get("reservations", [])) for o in (c or {}).get("unusable", [])]  # a bad form does not hide a worry
    for by, texts in given:
        for text in texts:
            if review.norm(text) not in seen:
                seen.add(review.norm(text))
                out.append({"id": f"S{len(out) + 1}", "raised_in": 0, "state": "open", "quote": "", "problem": text, "by": by})
    return out


def prompt(job, brief, others=(), errors=()):
    text = f"""Several AIs from different companies get this question at the same time. Nobody sees the others' answers.
Do not do the work. Say how it should be done, what could go wrong, and what must be settled before it can be called done.
Judge only from the request and the material. A verdict of GO means you have no reservation at all.

{brief}"""
    if others:
        text += "\nYou have already answered. Here are the other answers, without names. Keep your position or change it, " \
                "for a reason and not to please. Drop a reservation only if you now think it is wrong:\n\n"
        text += "\n".join(others)
    text += f"\nAnswer with this form only. Aim for 200 words; above {review.MAX_WORDS} it is sent back:\n\n{FORM}\n"
    return text + (sent_back(errors) if errors else "")


def sent_back(errors):
    return "\nYour last answer was sent back, because: " + "; ".join(errors) + "\n"


def decision_prompt(job, brief, opinions):
    return f"""You are the project lead. You do not do the work and you cannot call it done. The members below do not all say go.
Decide whether the work starts. Do not count votes: weigh the reasons. Their reservations stay on the list whatever you decide,
and the work will not pass until each one is settled. Say STOP only if the work cannot be done with this material.

{brief}
{opinions}
Answer with this form only:

{DECISION}
"""


def twice(call, name, ticket, make, read):
    """One chance to correct a form. Returns (raw answer, parsed answer, errors)."""
    errors = []
    for again in ("", "-again"):
        raw = call(name, ticket + again, make(errors))
        parsed, errors = read(raw)
        if not errors:
            break
    return raw.strip(), parsed, errors


def hold(job, table, brief, ask, say=print):
    """Asks everyone alone. If their verdicts differ, each reads the others once. If not everyone says go, the lead decides."""
    from .runner import fence  # the runner uses this module too
    heard = job.dir / "opinions"

    def call(name, ticket, text):
        """An answer is kept as soon as it arrives: an interrupted round does not ask, or pay, twice."""
        p = heard / f"{ticket}.{name}.md"
        if not p.is_file():
            answer = ask(name, ticket, text)
            heard.mkdir(exist_ok=True)
            p.write_text(answer, "utf-8")
        return p.read_text("utf-8")

    names, kept, lost = table["subjects"][job.spec["subject"]]["consult"], [], []
    for name in names:
        raw, o, errors = twice(call, name, f"{job.id}-opinion", lambda e: prompt(job, brief, errors=e), parse)
        if errors:
            lost.append({"by": name, "errors": errors, "raw": raw, "reservations": o["reservations"]})
            say(f"  {name}: no usable opinion ({errors[0]})")
        else:
            kept.append({"by": name, "family": table["members"][name]["family"], "first": o, "last": o})
            say(f"  {name}, alone: {o['verdict']}, {o['position']}")
    fault = ""
    out = {"asked": names, "opinions": kept, "unusable": lost, "at": stamp(), "decision": None}
    if len({o["family"] for o in kept}) < 2:
        fault = "fewer than two families gave a usable opinion"
    elif lost or any(o["first"]["verdict"] != "GO" for o in kept):
        differ = len({o["first"]["verdict"] for o in kept}) > 1
        if differ:
            say("  they disagree: each reads the others, without names")
        for o in kept if differ else []:
            others = [fence("another answer", show(x["first"])) for x in kept if x is not o]
            _, new, errors = twice(call, o["by"], f"{job.id}-opinion-2", lambda e: prompt(job, brief, others, e), parse)
            if not errors:
                o["last"] = new
            say(f"  {o['by']}: {o['first']['verdict']} -> {o['last']['verdict']}")
        lead = table.get("lead")
        if lead:
            view = "\n".join(fence(f"opinion of {o['by']}", show(o["last"])) for o in kept)
            view += "\n".join(fence(f"opinion of {o['by']}, not in the form", o["raw"]) for o in lost)
            _, d, errors = twice(call, lead, f"{job.id}-decision",
                                 lambda e: decision_prompt(job, brief, view) + (sent_back(e) if e else ""), parse_decision)
            out["decision"] = {"by": lead, **d}
            fault = f"the lead's form cannot be read: {errors[0]}" if errors else ""
        else:
            fault = "not everyone says go, and the table has no lead to decide"
    else:
        out["decision"] = {"by": "", "decision": "GO", "because": "everyone says go", "dissent": "none"}
    if fault:  # nobody decided anything, so nothing is kept: the next run asks again
        shutil.rmtree(heard, ignore_errors=True)
        return {**out, "decision": {"by": "", "decision": "STOP", "because": fault, "dissent": "none"}}
    d = out["decision"]
    say(f"  {d['by'] or 'the program'} decides: {d['decision']}, {d['because']}")
    (job.dir / "council.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", "utf-8")
    left = reservations(job)
    if left:
        say(f"  {len(left)} {'snag is' if len(left) == 1 else 'snags are'} on the list before the work starts")
    return out


def show(o):
    rows = lambda x: "".join(f"\n- {i}" for i in x) or "\n- none"
    return (f"Position: {o['position']}\nReasons:{rows(o['reasons'])}\nRisk: {o['risk']}\nReservations:{rows(o['reservations'])}\n"
            f"Would change my mind: {o['change']}\nVerdict: {o['verdict']}")
