"""The table in AGENTS.md, enforced. Each test names the rule it holds; tests/sabotage.py proves it can fail."""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from snaglist import gate, review, table
from snaglist.job import Job, sha
from tests.test_snaglist import GOOD, Folder, form

HERE = Path(__file__).resolve().parent.parent
CODE = sorted((HERE / "snaglist").glob("*.py"))
FACTORY = [HERE / "tests" / "sabotage.py"]


def tree(path):
    return ast.parse(path.read_text("utf-8"))


class Source(unittest.TestCase):
    def test_R1_only_the_gate_writes_done(self):
        writers = [p.name for p in CODE for n in ast.walk(tree(p)) if isinstance(n, ast.Dict)
                   for k, v in zip(n.keys, n.values)
                   if isinstance(k, ast.Constant) and k.value == "state" and "'done'" in ast.unparse(v)]
        self.assertEqual(writers, ["gate.py"], "only gate.close may build a decision that says done")

    def test_R6_the_gate_never_imports_what_calls_a_model(self):
        reached, todo = set(), ["gate"]
        while todo:
            name = todo.pop()
            path = HERE / "snaglist" / f"{name}.py"
            if name in reached or not path.is_file():
                continue
            reached.add(name)
            for n in tree(path).body:  # top level: an import inside a function is not reached by importing the gate
                if isinstance(n, ast.ImportFrom) and n.level:
                    todo += [n.module] if n.module else [a.name for a in n.names]
        self.assertGreater(len(reached), 3)
        self.assertEqual(reached & {"members", "runner"}, set())

    def test_R9_standard_library_only(self):
        used = set()
        for p in CODE + FACTORY:
            for n in ast.walk(tree(p)):
                if isinstance(n, ast.Import):
                    used |= {a.name.split(".")[0] for a in n.names}
                elif isinstance(n, ast.ImportFrom) and not n.level:
                    used.add(n.module.split(".")[0])
        self.assertEqual(used - set(sys.stdlib_module_names) - {"snaglist"} - {p.stem for p in FACTORY}, set())
        self.assertNotIn("dependencies", tomllib.loads((HERE / "pyproject.toml").read_text("utf-8"))["project"])

    def test_R10_every_text_is_opened_as_utf8(self):
        """Without it, Windows reads m³ as mÂ³, and the gate refuses a right text."""
        bad = []
        for p in CODE + FACTORY:
            for n in ast.walk(tree(p)):
                if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)):
                    continue
                given = [ast.unparse(a) for a in n.args] + [ast.unparse(k.value) for k in n.keywords if k.arg == "encoding"]
                text = n.func.attr in ("read_text", "write_text") or any(k.arg == "text" for k in n.keywords)
                if text and "'utf-8'" not in given:
                    bad.append(f"{p.name}:{n.lineno} say utf-8")
        self.assertEqual(bad, [])

    def test_R10_the_demo_runs_on_a_windows_console(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable, "-m", "snaglist", "demo", d + "/demo"], cwd=HERE, capture_output=True,
                               env={**os.environ, "PYTHONIOENCODING": "cp1252"}, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace")[-400:])
        self.assertIn("48 m³ of loose soil", p.stdout.decode("utf-8"))
        self.assertNotIn("\ufffd", p.stdout.decode("utf-8"))

    def test_R11_the_readme_counts_the_tests_right(self):
        real = unittest.defaultTestLoader.discover(str(HERE / "tests"), top_level_dir=str(HERE)).countTestCases()
        said = re.search(r"the (\d+) tests", (HERE / "README.md").read_text("utf-8"))
        self.assertEqual(int(said.group(1)), real, f"README.md must say: the {real} tests")

    def test_R12_every_rule_names_a_test_that_exists(self):
        tests = "".join(p.read_text("utf-8") for p in (HERE / "tests").glob("test_*.py"))
        rows = re.findall(r"^\| (R\d+) \|.*\|([^|]+)\|$", (HERE / "AGENTS.md").read_text("utf-8"), re.M)
        self.assertGreater(len(rows), 9)
        for rule, checks in rows:
            names = re.findall(r"`(test_\w+)`", checks)
            self.assertTrue(names, f"{rule} names no test: write one, or drop the rule")
            for n in names:
                self.assertIn(f"def {n}(", tests, f"{rule} cites a test that does not exist")


class TheGate(Folder):
    """One wrong thing at a time in a job that is otherwise done. The gate must name that thing, and only that one."""

    def setUp(self):
        super().setUp()
        self.j, g = self.play()
        self.assertEqual(g["state"], "done")
        self.last = g["round"]

    def refused_for(self, *what):
        g = gate.close(self.j)
        self.assertEqual(g["state"], "refused")
        self.assertEqual([c["what"] for c in g["checks"] if not c["ok"]], list(what))
        self.assertTrue(all(c["detail"] for c in g["checks"] if not c["ok"]), "a refusal says why")

    def text(self):
        return self.j.work_path(self.last).read_text("utf-8")

    def deliver(self, text):
        """Changes the delivered text and its review record, so that only the content is wrong."""
        self.j.work_path(self.last).write_text(text, "utf-8")
        self.j.save(self.last, reviewed_sha256=sha(self.j.work_path(self.last)))

    def spec(self, change):
        p = self.j.dir / "job.toml"
        p.write_text(change(p.read_text("utf-8")), "utf-8")
        self.j = Job(self.root, self.j.id)

    def test_R1_a_job_nobody_reviewed_is_not_done(self):
        shutil.rmtree(self.j.dir / "rounds")
        self.refused_for("There is a reviewed work")

    def test_R1_an_empty_file_is_not_done(self):
        self.spec(lambda t: re.sub(r"(?ms)^\[\[check\]\].*", "", t))
        self.deliver("  \n")
        self.refused_for("Something was delivered")

    def test_R3_an_unusable_form_is_a_refusal(self):
        f = self.j.round(self.last) / "review.md"
        f.write_text(f.read_text("utf-8") + "By the way, the total looks odd.\n", "utf-8")
        self.refused_for("The review follows the form")

    def test_R3_only_accepted_is_accepted(self):
        f = self.j.round(self.last) / "review.md"
        closed = re.search(r"Closed: (.*)", f.read_text("utf-8")).group(1)
        f.write_text(form(Closed=closed, Snags="\n- quote: none | problem: no date"), "utf-8")
        self.refused_for("The reviewer accepted it", "No snag is left")

    def test_R6_a_missing_fact_is_a_refusal(self):
        must = next(c["contains"] for c in self.j.spec["check"] if "contains" in c)
        self.assertIn(must, self.text())
        self.deliver(self.text().replace(must, "some"))
        self.refused_for(f"The text says “{must}”")

    def test_R6_a_ruled_out_word_is_a_refusal(self):
        self.spec(lambda t: t.replace('lacks = "TBD"', 'lacks = "to be agreed"'))
        self.assertEqual(gate.close(self.j)["state"], "done")
        self.deliver(self.text() + "Price: to be agreed\n")
        self.refused_for("The text never says “to be agreed”")

    def test_R6_a_test_that_cannot_start_or_never_ends_is_a_failure(self):
        work = self.j.work_path(self.last)
        for bare in (True, False):
            ok, why = gate.run_check(self.j, work, ["no-such-program-anywhere"], bare)
            self.assertIs(ok, False)
            self.assertTrue(why)
        with mock.patch.object(gate.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 60)) as run:
            self.assertIs(gate.run_check(self.j, work, ["x"], bare=True)[0], False)
        self.assertLessEqual(run.call_args.kwargs["timeout"], 300)

    def test_R6_a_failing_test_hands_over_its_last_line(self):
        code = "print('a'); print('the total is wrong'); raise SystemExit(1)"
        self.assertEqual(gate.run_check(self.j, self.j.work_path(self.last), [sys.executable, "-c", code], bare=True),
                         (False, "the total is wrong"))

    def test_R7_done_is_lost_when_a_test_file_changes(self):
        j, _ = self.play("truck-loads")
        self.assertEqual(gate.verify(j, allow_run="bare"), [])
        f = next((j.dir / "checks").glob("*.py"))
        f.write_text(f.read_text("utf-8") + "\n", "utf-8")
        self.assertIn("changed since", " ".join(gate.verify(j, allow_run="bare")))
        self.assertEqual(gate.verify(Job(self.root, "street-notice")), ["the gate never said done"])


class TheForm(unittest.TestCase):
    def test_R4_an_empty_quote_is_never_found(self):
        self.assertFalse(review.says("anything", "") or review.says("anything", " ** "))

    def test_R4_whole_words_only_but_signs_may_touch(self):
        for text, quote in (("cost (net)here", "(net)"), ("a+b", "+b"), ("50%of it", "50%")):
            self.assertTrue(review.says(text, quote), quote)
        for text in ("trenches", "retrench"):
            self.assertFalse(review.says(text, "trench"), text)

    def test_R3_an_unreadable_withdrawal_is_an_error(self):
        r, errors = review.parse(GOOD.replace("Withdrawn: none", "Withdrawn: the second one, my mistake"))
        self.assertEqual(r["withdrawn"], {})
        self.assertIn("unreadable Withdrawn", str(errors))

    def test_R3_an_empty_checked_line_is_an_error(self):
        self.assertIn("Checked is empty", review.parse(form(Checked="", Snags="\n- quote: none | problem: no date"))[1])


class TheTable(Folder):
    def with_table(self, change):
        t = json.loads(json.dumps(self.t))
        change(t)
        return str(table.check(t))

    def test_R1_a_member_without_family_or_voice_is_refused(self):
        self.assertIn("no family", self.with_table(lambda t: t["members"]["alder"].update(family="")))
        self.assertIn("either a command or an inbox",
                      self.with_table(lambda t: t["members"]["alder"].update(command=["x"], inbox="y")))

    def test_R1_a_subject_needs_both_sides(self):
        for side in ("does", "reviews"):
            self.assertIn("someone who does and someone who reviews",
                          self.with_table(lambda t: t["subjects"]["writing"].update({side: []})))

    def test_R2_a_member_never_probed_is_not_trusted(self):
        (self.root / "proofs.json").unlink()
        self.assertEqual(table.standing(self.root, "alder"), (False, "never probed"))


if __name__ == "__main__":
    unittest.main()
