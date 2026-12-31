"""Runs a job: work, review, gate, and again until the gate opens or the rounds run out."""
import re

from . import again, council, course, drill, gate, review
from .job import sha
from .members import CallFailed, ask
from .table import TableError, question, record, seat, standing, stamp


class Stopped(ValueError):
    """The lead said no, or could not decide. A person takes over."""


def fence(name, text):
    return f"<<<<< {name}\n{text.rstrip()}\n>>>>> {name}\n"


def brief(job):
    parts = [f"The request, in the person's exact words:\n{fence('request', job.spec['ask'])}"]
    parts += [fence(name, text) for name, text in job.material_texts()]
    return "\n".join(parts)


def hint(check):
    """What the author may know of a refused check. Never the expected words: copying them would open the gate."""
    if check["what"].startswith("The text says"):
        return "The gate refused: a fact the person expects is missing or wrong. Reread the material and recompute."
    if check["what"].startswith("The text never says"):
        return "The gate refused: the file contains something the person ruled out."
    return f"The gate refused: {check['detail']}"


def steps(job):
    return course.load(job.root, job.spec["course"]) if job.spec.get("course") else None


def work_prompt(job, n):
    text = f"""You are doing a piece of work. Someone from a rival AI company will review it, then a program will check it.
Write the complete file {job.spec['deliverable']}, and nothing else: no comment before or after, no code fence around it.
Use only the material below. If something you need is missing, say so in the file instead of inventing it.
After the file, add one last line: "Claim: done", or "Claim: not done, because ...".

{brief(job)}"""
    if steps(job):
        text += "\n" + fence("how this kind of work is done here", course.write_step(steps(job)))
    asked = council.reservations(job)
    if n == 1 and asked:
        text += "\nBefore you start, other members said this must be settled in the file:\n"
        text += "".join(f"- {s['id']}: {s['problem']}\n" for s in asked)
    if n > 1:
        left = [s for s in job.ledger() if s["state"] in ("open", "still there")]
        text += "\n" + fence("your previous version", job.work_path(n - 1).read_text("utf-8"))
        text += "\nWhat is still wrong. Fix all of it everywhere in the file, and change nothing else:\n"
        text += "".join(f"- {s['id']}: {s['problem']}" + (f" (your words: \"{s['quote']}\")" if s["quote"] else "")
                        + "\n" for s in left)
        text += "".join(f"- {hint(c)}\n" for c in (job.gate() or {"checks": []})["checks"]
                        if not c["ok"] and c["what"] != gate.SEES)
        if again.same(job, n - 1):
            text += "\nPart of this was refused twice for the same reason. Do not patch it: write that part again from the material.\n"
    return text


def review_prompt(job, n, errors=()):
    text = f"""You are reviewing work done by an AI from another company. You did not take part in it.
Compare the work with the request and the material: what is false, missing, added, or replaced. Recompute every number.
Do not fix anything. Something wrong that you can see is a snag, even a small one. A matter of taste is not.
For each snag, quote the exact place and give the case in which it fails. For a test, ask: would it also pass without the work?
If there is any snag, the verdict is SNAGS. A snag you noticed and did not write down is the worst outcome.

{brief(job)}
{fence('the work, ' + job.spec['deliverable'], job.work_path(n).read_text('utf-8'))}"""
    if steps(job) and course.review_step(steps(job)):
        text += "\n" + fence("what a review looks at here", course.review_step(steps(job)))
    earlier = job.ledger(before=n)
    if earlier:
        text += "\nSnags raised so far, some before the work was written. Search the whole work for each one before you close it:\n"
        text += "".join(f"- {s['id']} ({s['state']}): {s['problem']}" +
                        (f" (it said: \"{s['quote']}\")" if s["quote"] else "") + "\n" for s in earlier)
    text += f"\nAnswer with this form only. Aim for 200 words; above {review.MAX_WORDS} it is sent back. If there is no snag, write \"- none\" under Snags:\n\n{review.FORM}\n"
    if errors:
        text += "\nYour last answer was sent back, because: " + "; ".join(errors) + "\n"
    return text


def split_claim(reply):
    """Takes the author's own claim off the file. It is counted, never believed."""
    text = reply.strip()
    m = re.search(r"\n?[*_`]*Claim:\s*(.+?)[*_`]*\s*$", text, re.I)
    claim = m.group(1).strip() if m else ""
    text = text[:m.start()].rstrip() if m else text
    m = re.fullmatch(r"```[\w.-]*\n(.*?)\n?```", text, re.S)
    return (m.group(1) if m else text) + "\n", claim


def call(root, table, name, ticket, prompt):
    ok, why = standing(root, name)
    if not ok:
        raise TableError(f"{name} cannot be called ({why}). Run: snaglist probe {name}")
    try:
        return ask(root, name, table["members"][name], ticket, prompt)
    except CallFailed as e:
        record(root, name, False, str(e))
        raise


def probe(root, table, name):
    """Asks a sum nobody could have prepared. Returns (ok, detail)."""
    m = table["members"][name]
    if m.get("scripted"):
        record(root, name, True, "scripted, no model behind it")
        return True, "scripted, no model behind it"
    if "inbox" in m:
        record(root, name, True, "messages go through its inbox")
        return True, "messages go through its inbox"
    q, answer = question()
    try:
        reply = ask(root, name, m, "probe", q)
    except CallFailed as e:
        record(root, name, False, str(e))
        return False, str(e)
    ok = answer in re.findall(r"\d+", reply.replace(",", ""))
    detail = "right answer" if ok else f"wrong answer: {reply.strip()[:60]!r}"
    record(root, name, ok, detail)
    return ok, detail


def run(root, table, job, allow_run=False, say=print):
    """Continues from whatever is already on disk. Raises Waiting when a person must carry a message."""
    with again.alone(job):
        return play(root, table, job, allow_run, say)


def play(root, table, job, allow_run, say):
    subject = job.spec["subject"]
    planted = table["subjects"].get(subject, {}).get("drill")
    planted = drill.Drill(root, planted) if planted else None
    first, consult = job.record(1), table["subjects"].get(subject, {}).get("consult")
    author, reviewer = (first["author"], first["reviewer"]) if first else seat(root, table, subject)
    steps(job)  # a course that can end unchecked stops here, before anyone is called
    say(f"{job.id}: {author} does, {reviewer} reviews")
    if consult and not first:
        c = council.load(job) or council.hold(job, table, brief(job), lambda *a: call(root, table, *a), say)
        if c["decision"]["decision"] != "GO":
            raise Stopped(f"{job.id} does not start: {c['decision']['because']}"
                          + (f". To ask again, delete {job.dir / 'council.json'} and {job.dir / 'opinions'}" if council.load(job) else ""))
    n = 0
    while n < job.max_rounds + sum(blind(job, i) for i in range(1, n + 1)):  # a blind review costs the author nothing
        n += 1
        if not job.work_path(n).is_file():
            if blind(job, n - 1):
                # The author has nothing to fix: the same text goes to someone who can see.
                _, reviewer = seat(root, table, subject, author, [job.record(i)["reviewer"] for i in range(1, n) if blind(job, i)])
                work, claim = job.work_path(n - 1).read_text("utf-8"), job.record(n - 1)["claim"]
                say(f"  the same text goes to {reviewer}")
            else:
                work, claim = split_claim(call(root, table, author, f"{job.id}-{n}-work", work_prompt(job, n)))
            job.save(n, author=author, author_family=table["members"][author]["family"], reviewer=reviewer,
                     reviewer_family=table["members"][reviewer]["family"], claim=claim, worked_at=stamp(),
                     consulted=council.load(job) is not None)
            job.work_path(n).write_text(work, "utf-8")
        reviewer, claimed = job.record(n)["reviewer"], job.record(n).get("claim", "")
        if any(m not in table["members"] for m in (author, reviewer)):
            raise TableError(f"this job was started by {author} and {reviewer}, who are no longer both at the table")
        if not (job.round(n) / "review.md").is_file():
            job.save(n, drill_asked=planted.id if planted else "")
            review_once(root, table, job, n, reviewer)
        verdict = job.reviewed()[n - 1][2]["verdict"]
        asked = job.record(n).get("drill_asked")
        if asked and verdict == "ACCEPTED" and "drill" not in job.record(n):
            r = drill.once(root, table, drill.Drill(root, asked), reviewer, f"{job.id}-{n}-drill")
            job.save(n, drill={**{k: r[k] for k in ("found", "planted", "missed")}, "unreadable": bool(r["form_errors"])})
            if r["missed"]:
                record(root, reviewer, False, drill.fault(job.record(n)["drill"]))
        g = job.gate() if job.gate() and job.gate()["round"] > n else gate.close(job, allow_run)
        say(f"  round {n}: {author} says {claimed or 'nothing'!r}, {reviewer} says {verdict!r}, "
            + (f"the gate says {g['state']!r}" if g["round"] == n else "(earlier round)"))
        if g["round"] == n:
            for c in g["checks"]:
                if not c["ok"]:
                    say(f"    {c['detail']}")
            twice = again.same(job, n)
            if twice:
                say(f"    refused twice for the same reason ({'; '.join(twice)}): give it to another author, or look at the request itself")
            if g["state"] == "done":
                for title, who, asks in course.after_gate(steps(job)) if steps(job) else []:
                    say(f"  still to do: {title}, by the {who}" + (f". Ask {asks}" if asks else ""))
                break
    return job.gate()


def blind(job, n):
    """True if the reviewer accepted round n and then failed its drill."""
    return bool(job.record(n).get("drill", {}).get("missed"))


def review_once(root, table, job, n, reviewer):
    """One chance to hand in a readable form. After that the bad form stands, and the gate refuses it."""
    known = {s["id"] for s in job.ledger()}
    work, sent_back = job.work_path(n).read_text("utf-8"), []
    for attempt in ("review", "review-again"):
        reply = call(root, table, reviewer, f"{job.id}-{n}-{attempt}", review_prompt(job, n, sent_back))
        r, errors = review.parse(reply)
        errors = errors + review.fits(r, work, known)
        sent_back = errors + stuck(job, n, work, r)
        if not sent_back:
            break
    job.save(n, reviewed_sha256=sha(job.work_path(n)), reviewed_at=stamp(), form_errors=errors)
    (job.round(n) / "review.md").write_text(reply.strip() + "\n", "utf-8")


def stuck(job, n, work, r):
    """Snags closed in this review although their words are still there. Asked once; the gate decides either way."""
    return [f"{s['id']} is closed, but the work still says \"{s['quote']}\". If these words are wrong, leave {s['id']} "
            f"out of Closed. If they are right as they stand, move it to Withdrawn and say why"
            for s in job.ledger(n, [(work, r)]) if s["state"] == "still there" and s["id"] in r["closed"]]
