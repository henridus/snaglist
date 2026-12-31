import argparse
import json
import shutil
import sys
from pathlib import Path

from . import __version__, again, course, drill, enclosure, gate, job as jobs, lead, live, night, page, runner, score, table
from .members import CallFailed, Waiting

HERE = Path(__file__).resolve().parent
DEMO_ASK = "Write the page that answers: will a soakaway work in my garden? Use only our own sites."


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # a Windows console may not know every letter
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="snaglist", description="AIs from rival families do the work and review it. "
                                "A plain program, the gate, is the only one allowed to say done.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--root", default=".", help="folder holding table.toml and jobs/ (default: here)")
    sub = p.add_subparsers(dest="do", required=True, metavar="COMMAND")
    c = sub.add_parser("demo", help="play five jobs with scripted members: no key, no network")
    c.add_argument("folder", nargs="?", default="snaglist-demo")
    c = sub.add_parser("init", help="write a starter table.toml and one job")
    c = sub.add_parser("probe", help="check which members really answer")
    c.add_argument("members", nargs="*")
    c = sub.add_parser("take", help="give a request to the lead, who picks the team and the course")
    c.add_argument("request", help="your exact words")
    c.add_argument("--with", dest="files", nargs="+", default=[], metavar="FILE", help="the facts the team may use")
    c.add_argument("--must", action="append", default=[], metavar="TEXT", help="words the result has to contain; the author is never told")
    c.add_argument("--run", action="store_true", help="start the work straight away")
    sub.add_parser("courses", help="list the courses, and refuse one that can end without a review and the gate")
    c = sub.add_parser("night", help="replay the traps and recheck every done; exit code 1 if something slips through")
    c.add_argument("--live", action="store_true", help="also hand planted errors to the real reviewers")
    c = sub.add_parser("who", help="say who would do and who would review a subject")
    c.add_argument("subject")
    for name, text in (("run", "work, review, gate, until it opens or the rounds run out"),
                       ("gate", "decide again from the files; exit code 0 means done"),
                       ("verify", "check that an earlier done still holds")):
        c = sub.add_parser(name, help=text)
        c.add_argument("job")
        c.add_argument("--allow-run", action="store_true", help="let the gate run the job's own test commands, inside the fence (Linux)")
        c.add_argument("--without-fence", action="store_true", help="with --allow-run: run them with your own rights")
        if name == "gate":
            c.add_argument("--json", action="store_true", help="print the decision as JSON")
    c = sub.add_parser("drill", help="give reviewers a work with planted errors, and count what they find")
    c.add_argument("drill")
    c.add_argument("members", nargs="*", help="default: everyone at the table")
    c.add_argument("--times", type=int, default=3, help="the same reviewer can find everything, then nothing (default: 3)")
    c = sub.add_parser("dispute", help="record that a job is wrong, whatever the gate said")
    c.add_argument("job")
    c.add_argument("why")
    sub.add_parser("score", help="count who said done too early, the gate included")
    c = sub.add_parser("live", help="show the table while it works, in your browser; on this computer only")
    c.add_argument("--port", type=int, default=8321)
    c = sub.add_parser("page", help="write snaglist.html, a single file to open in a browser")
    c.add_argument("--out")
    a = p.parse_args(argv)
    try:
        return globals()["do_" + a.do](a, Path(a.root))
    except runner.Stopped as e:
        print(f"stopped. {e}. It is for a person to decide")
        return 1
    except Waiting as e:
        print(f"waiting. {e}")
        return 3
    except (table.TableError, jobs.JobError, CallFailed, FileExistsError, again.Busy, course.CourseError, OSError) as e:
        print(f"snaglist: {e}", file=sys.stderr)
        return 2


def copy_new(source, target):
    target = Path(target)
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f"{target} already exists and is not empty")
    shutil.copytree(source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    return target


def do_demo(a, root):
    root = copy_new(HERE / "demo", a.folder)
    t = table.load(root)
    print("Scripted demo: the replies were written in advance, no AI is called. The gate is the real one.\n")
    for name in t["members"]:
        runner.probe(root, t, name)
    print(f'snaglist take "{DEMO_ASK}" --with soakaways.md --must "26 hours" --run\n')
    do_take(argparse.Namespace(request=DEMO_ASK, files=[root / "soakaways.md"], must=["26 hours"], run=True), root)
    print()
    for j in jobs.every(root):
        if not j.gate():
            runner.run(root, t, j, allow_run="bare" if enclosure.missing() else True)  # a person wrote this code
            print()
    print("snaglist night\n")
    print("\n".join(night.run(root)[0]) + "\n")
    out = page.write(root)
    print(score.table(score.tally(root)))
    print(f"\nOpen {out.resolve()} in a browser.\nThen change one word in "
          f"{jobs.Job(root, 'trench-letter').work_path(3)} and run:\n"
          f"  {'python3 -m snaglist' if sys.argv[0].endswith('__main__.py') else 'snaglist'} --root {root} verify trench-letter")
    return 0


def do_init(a, root):
    if (root / "table.toml").exists():
        raise FileExistsError("table.toml already exists")
    shutil.copytree(HERE / "starter", root, dirs_exist_ok=True)
    print("Wrote table.toml and jobs/first-job. Edit both, then: snaglist probe, snaglist run first-job")
    return 0


def do_probe(a, root):
    t, bad = table.load(root), 0
    for name in a.members or t["members"]:
        if name not in t["members"]:
            raise table.TableError(f"{name} is not a member")
        ok, detail = runner.probe(root, t, name)
        bad += not ok
        print(f"{'ok ' if ok else 'NO '} {name}: {detail}")
    return 1 if bad else 0


def do_take(a, root):
    t = table.load(root)
    j, missing = lead.take(root, t, a.request, a.files, a.must, lambda *x: runner.call(root, t, *x))
    if missing:
        print(f"{t['lead']} does not start it. Missing: {missing}")
        return 1
    print(f"{t['lead']} gives it to {t['subjects'][j.spec['subject']].get('team', j.spec['subject'])}: jobs/{j.id}"
          + (f", course {j.spec['course']}" if j.spec.get("course") else ""))
    if not a.run:
        print(f"Add what must be true to jobs/{j.id}/job.toml, then: snaglist run {j.id}")
        return 0
    return 0 if runner.run(root, t, j)["state"] == "done" else 1


def do_courses(a, root):
    found = course.every(root)
    for c in found:
        print(f"{c['id']}: {c['name']}\n  " + " > ".join(f"{s['title']} ({', '.join(s['by'])})" for s in c["steps"]))
    print(f"{len(found)} courses, none can end without a review and the gate" if found else "no course in courses/")
    return 0


def do_night(a, root):
    lines, good = night.run(root, a.live)
    print("\n".join(lines))
    return 0 if good else 1


def do_who(a, root):
    author, reviewer = table.seat(root, table.load(root), a.subject)
    s = table.load(root)["subjects"][a.subject]
    print(f"{author} does, {reviewer} reviews" + (f", after the opinions of {', '.join(s['consult'])}" if s.get("consult") else ""))
    return 0


def allowed(a, root):
    j = jobs.Job(root, a.job)
    if j.needs_run() and not a.allow_run:
        raise jobs.JobError(f"{j.id} has a test that runs the delivered code on this computer. "
                            "If you accept that, add --allow-run. Nothing was decided")
    return j


def rights(a):
    return "bare" if a.allow_run and a.without_fence else a.allow_run


def do_run(a, root):
    g = runner.run(root, table.load(root), allowed(a, root), rights(a))
    return 0 if g["state"] == "done" else 1


def do_gate(a, root):
    g = gate.close(allowed(a, root), rights(a))
    if a.json:
        print(json.dumps(g, indent=1, ensure_ascii=False))
    else:
        for c in g["checks"]:
            print(f"{'ok ' if c['ok'] else 'NO '} {c['what'] if c['ok'] else c['detail']}")
        print(g["state"])
    return 0 if g["state"] == "done" else 1


def do_verify(a, root):
    wrong = gate.verify(allowed(a, root), rights(a))
    for w in wrong:
        print("NO ", w)
    print("no longer done" if wrong else "still done")
    return 1 if wrong else 0


def do_drill(a, root):
    t, d, all_found = table.load(root), drill.Drill(root, a.drill), True
    names = a.members or list(t["members"])
    for name in names:
        if name not in t["members"]:
            raise table.TableError(f"{name} is not a member")
    for name in names:
        for i in range(1, a.times + 1):
            r = drill.once(root, t, d, name, f"{d.id}-drill-{jobs.sha(d.work_path(1))[:6]}-{i}")
            all_found &= not r["missed"]
            note = "unusable form: " + "; ".join(r["form_errors"]) if r["form_errors"] else \
                "missed " + ", ".join(f"“{q}”" for q in r["missed"]) if r["missed"] else ""
            print(f"{name} {i}: found {r['found']} of {r['planted']}" + (f", {note}" if note else ""), flush=True)
    return 0 if all_found else 1


def do_dispute(a, root):
    j = jobs.Job(root, a.job)
    before = j.gate() or {}
    said = before.get("state") == "done" or bool((j.dispute() or {}).get("gate_said_done"))
    (j.dir / "dispute.json").write_text(json.dumps(
        {"why": a.why, "at": table.stamp(), "gate_said_done": said}, indent=1, ensure_ascii=False) + "\n", "utf-8")
    gate.close(j)
    print("recorded; " + ("this counts as the gate's mistake" if said else "the gate had not said done"))
    return 0


def do_score(a, root):
    print(score.table(score.tally(root)))
    return 0


def do_live(a, root):
    table.load(root)
    s = live.server(root, a.port)
    print(f"http://127.0.0.1:{s.server_port}  (stop with Ctrl+C)", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.server_close()
    return 0


def do_page(a, root):
    print(page.write(root, a.out).resolve())
    return 0
