"""Breaks Snaglist on purpose, one rule at a time, and says which test notices. A test that never fails protects nothing.

    python3 tests/sabotage.py             all of them; exit code 1 if one goes unseen
    python3 tests/sabotage.py --tests tests.test_snaglist     what an older set of tests would have seen
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
# rule, what goes wrong for the user, file, the right line, the broken line
BUGS = [
    ("R1", "an AI may approve work from its own company", "gate.py", "all(families) and families[0] != families[1]", "all(families)"),
    ("R4", "a snag closes although its wrong words are still in the text", "review.py",
     'if s["state"] == "closed" and s["quote"] and says(work, s["quote"]):', "if False:"),
    ("R5", "a reviewer that missed planted errors still opens the gate", "gate.py", 'd and not d["missed"]', "True"),
    ("R7", "a file changed after the decision is not noticed", "gate.py", "if old[f] != new[f]", "if False"),
    # The next five were pointed out by mutmut on 31 December 2026: the 48 tests of the time let every one of them through.
    ("R6", "a test that crashes or never ends counts as passed", "gate.py", "return False, str(e)", "return True, str(e)"),
    ("R6", "a fact the person asked for is missing, and the gate opens", "gate.py",
     'add(f"The text says “{value}”", review.says(work, value),', 'add(f"The text says “{value}”", True,'),
    ("R3", "a review nobody can read counts as a good one", "gate.py", 'add("The review follows the form", not errors,',
     'add("The review follows the form", True,'),
    ("R1", "a job that nobody reviewed is done", "gate.py", 'add("There is a reviewed work", False,', 'add("There is a reviewed work", True,'),
    ("R2", "a member that has never answered is trusted", "table.py", 'return False, "never probed"', 'return True, "never probed"'),
    ("R13", "a reservation given before the work is forgotten", "job.py", "[*rounds, *extra], council.reservations(self))", "[*rounds, *extra], [])"),
    ("R14", "the lead gives itself the work", "table.py", "if lead in does:", "if False:"),
    ("R15", "a course may end without a review", "course.py", 'for guard in ("reviewer", "gate"):', 'for guard in ("gate",):'),
    ("R16", "the night check calls everything good", "night.py", "bad = [c for c in checks if not c[1]]", "bad = []"),
    ("R17", "when the fence is not there, the delivered code runs with your rights", "gate.py", "if not bare:", "if not bare and not enclosure.missing():"),
    ("R17", "delivered code ends the test early, and that counts as passed", "enclosure.py", "if p.returncode == 0 and finished not in last:", "if False:"),
    ("R17", "the delivered code can read your keys", "enclosure.py", '"--only", ', ""),
    ("R17", "a test that never stops printing fills the memory of your computer", "enclosure.py", "if size > MOST_SAID:\n                p.kill()", "if False:\n                p.kill()"),
    ("R18", "the same reason comes back, and nobody says so", "again.py", "== {n - 1, n}]", "== set()]"),
    ("R23", "another web site can read your work through the live map", "live.py", 'not in ("127.0.0.1", "localhost")', 'in ()'),
    ("R23", "an AI that was killed is shown at work for ever", "live.py", 'if x["most"] and time.time()', 'if False and time.time()'),
    ("R19", "the same job runs twice at once, and pays twice", "runner.py", "with again.alone(job):", "if True:"),
    ("R20", "a goal calls itself done without a job the gate accepts", "goals.py", 'if not g.get("job") or not holds(root, g["job"]):', "if False:"),
    ("R20", "your request is changed without your yes", "goals.py", 'if not c.get("yes"):', "if False:"),
    ("R21", "the instructions name a file that is gone", "instructions.py", 'wrong.append(f"it names {name}, which does not exist")', "pass"),
]


def attempt(bug, tests):
    """Returns the names of the tests that fail once the bug is in."""
    rule, what, file, right, wrong = bug
    with tempfile.TemporaryDirectory(prefix="snaglist-sabotage-") as d:
        copy = Path(d) / "copy"
        shutil.copytree(HERE, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "docs"))
        p = copy / "snaglist" / file
        text = p.read_text("utf-8")
        if text.count(right) != 1:
            raise SystemExit(f"sabotage is out of date: {file} has {text.count(right)} times {right!r}")
        p.write_text(text.replace(right, wrong), "utf-8")
        done = subprocess.run([sys.executable, "-m", "unittest", *tests], cwd=copy, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=300, stdin=subprocess.DEVNULL)
    return sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)))


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--tests", nargs="*", default=[])
    tests = a.parse_args().tests
    sys.stdout.reconfigure(encoding="utf-8")
    if attempt(("", "", "gate.py", '"""The gate.', '"""The gate.'), tests):
        raise SystemExit("the tests already fail without any bug: repair that first")
    unseen = 0
    with ThreadPoolExecutor(4) as pool:
        for bug, seen in zip(BUGS, pool.map(lambda b: attempt(b, tests), BUGS)):
            unseen += not seen
            print(f"{'seen  ' if seen else 'UNSEEN'} {bug[0]:4} {bug[1]}" + (f"\n            by {', '.join(seen[:3])}"
                  + (f" and {len(seen) - 3} more" if len(seen) > 3 else "") if seen else ""))
    print(f"\n{len(BUGS) - unseen} of {len(BUGS)} bugs seen")
    return 1 if unseen else 0


if __name__ == "__main__":
    sys.exit(main())
