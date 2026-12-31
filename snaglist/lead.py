"""The project lead: an AI that reads a request and says which team takes it. It does none of the work."""
import hashlib
import json
import re
import shutil
from pathlib import Path

from . import council, course
from .job import TAKEN, Job, JobError, every

FORM = """Subject: one name from the list of teams
Course: one name from the list of courses. Or: none
Title: a short title
File: the plain name of the file to deliver, such as page.md
Missing: what the team would have to invent, because neither the request nor the material says it. Or: none"""
KEYS = ("Subject", "Course", "Title", "File", "Missing")


def prompt(root, table, request, files, errors=()):
    from .runner import fence
    teams = "\n".join(f"- {n}: {s.get('team', n)}" + (f". {s['about']}" if s.get("about") else "") for n, s in table["subjects"].items())
    courses = "\n".join(f"- {c['id']}: {c['does']}. Starts when {c['starts']}" for c in course.every(root)) or "- none"
    text = f"""You are the project lead of a table of AIs. You do not do the work, you do not reword the request, and you cannot call it done.
Choose the team that takes this request and the course it follows. Something missing that the work can simply admit is not missing.

{fence('request', request)}
{chr(10).join(fence(p.name, p.read_text('utf-8')) for p in files) or 'No material was given.'}
Teams:
{teams}

Courses:
{courses}

Answer with this form only:

{FORM}
"""
    return text + (council.sent_back(errors) if errors else "")


def read(root, table, text):
    f, faults = council.fields(text, KEYS)
    errors = [f"{k} is missing" for k in KEYS if not f.get(k)] + faults
    if errors:
        return f, errors
    f = {k: v.strip("*` ") for k, v in f.items()}
    if f["Subject"] not in table["subjects"]:
        errors.append(f"{f['Subject']!r} is not a team")
    if f["Course"].lower().strip(".") == "none":
        f["Course"] = ""
    elif f["Course"] not in [c["id"] for c in course.every(root)]:
        errors.append(f"{f['Course']!r} is not a course")
    if not re.fullmatch(r"[\w][\w.-]*\.\w+", f["File"]):
        errors.append(f"{f['File']!r} is not a plain file name")
    elif f["File"].casefold() in TAKEN:
        errors.append(f"{f['File']!r} is a name the program uses itself")
    return f, errors


def take(root, table, request, files, must, call):
    """Writes the job, with the request word for word. Returns (job, what is missing)."""
    if not table.get("lead"):
        raise JobError("table.toml names no lead")
    files = [Path(p) for p in files]
    for p in files:
        if not p.is_file():
            raise JobError(f"{p} is not a file")
        try:
            p.read_text("utf-8")
        except UnicodeDecodeError:
            raise JobError(f"{p} is not a text file; materials must be text") from None
    if len({p.name.casefold() for p in files}) < len(files):
        raise JobError("two files have the same name")
    whole = "\0".join([request] + [f"{p.name}\0{p.read_text('utf-8')}" for p in files])
    ticket = "-".join(["take", *re.findall(r"[a-z0-9]+", request.lower())[:4], hashlib.sha256(whole.encode("utf-8")).hexdigest()[:6]])
    for j in every(root):  # the same request with the same facts: carry on with the job it already has
        if j.spec.get("ticket") == ticket:
            return j, ""
    _, f, errors = council.twice(call, table["lead"], ticket, lambda e: prompt(root, table, request, files, e),
                                 lambda text: read(root, table, text))
    if errors:
        raise JobError(f"{table['lead']} did not say who takes it: {'; '.join(errors)}")
    if f["Missing"].lower().strip(" .") != "none":
        return None, f["Missing"]
    base = ident = "-".join(re.findall(r"[a-z0-9]+", f["Title"].lower())[:5]) or "job"
    n = 1
    while (Path(root) / "jobs" / ident).exists():
        n += 1
        ident = f"{base}-{n}"
    folder = Path(root) / "jobs" / ident
    (folder / "materials").mkdir(parents=True)
    for p in files:
        shutil.copyfile(p, folder / "materials" / p.name)
    q = lambda s: json.dumps(s, ensure_ascii=False)  # a JSON string is also a TOML string
    lines = [f"title = {q(f['Title'])}", f"subject = {q(f['Subject'])}"] + ([f"course = {q(f['Course'])}"] if f["Course"] else []) + \
            [f"taken_by = {q(table['lead'])}", f"ticket = {q(ticket)}", f"ask = {q(request)}", f"deliverable = {q(f['File'])}", "rounds = 3", "",
             "# What must be true whatever the AIs say. Work it out yourself before the work starts.",
             "# [[check]]", '# contains = "the result you expect"', ""] + \
            [x for m in must for x in ("[[check]]", f"contains = {q(m)}", "")]
    (folder / "job.toml").write_text("\n".join(lines), "utf-8")
    return Job(root, ident), ""
