"""What comes from Spool and OpenFactory: the fence, the reason that comes back, the goals, the instructions."""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path

from snaglist import again, cli, enclosure, gate, goals, instructions, night, runner
from snaglist.job import Job
from tests.test_snaglist import Folder

HERE = Path(__file__).resolve().parent.parent
TODAY = date(2027, 1, 10)


@unittest.skipIf(enclosure.missing(), enclosure.missing() or "the fence is there")
class TheFence(unittest.TestCase):
    def setUp(self):
        self.top = Path(tempfile.mkdtemp(dir="/var/tmp"))  # not /tmp: the fence empties it anyway
        self.addCleanup(shutil.rmtree, self.top)
        self.box = self.top / "box"
        self.box.mkdir()
        (self.top / "key.txt").write_text("not-a-real-key", "utf-8")

    def go(self, code, name="check.py"):
        (self.box / name).write_text(code, "utf-8")
        return enclosure.run(["python3", "check.py"], self.box)

    def test_R17_it_sees_no_file_no_key_and_no_network(self):
        os.environ["SNAGLIST_FAKE_KEY"] = "not-a-real-key"
        self.addCleanup(os.environ.pop, "SNAGLIST_FAKE_KEY")
        ran, code, said = self.go(f"""
import os, socket
assert "SNAGLIST_FAKE_KEY" not in os.environ
assert os.path.isfile("check.py") and not os.path.exists({str(self.top / 'key.txt')!r})
assert not os.path.exists({str(Path.home())!r}) or not os.listdir({str(Path.home())!r}) or {str(Path.home())!r} in {sys.base_prefix!r}
try:
    socket.create_connection(("1.1.1.1", 80), 2)
except OSError:
    print("all closed")
""")
        self.assertEqual((ran, code, said), (True, 0, "all closed"))

    def test_R17_a_failed_test_keeps_its_reason(self):
        self.assertIn("AssertionError: 4 trips", self.go("assert False, '4 trips'")[2])

    def test_R17_delivered_code_cannot_cut_the_test_short(self):
        for how in ("import os; os._exit(0)", "import sys; sys.exit(0)"):
            (self.box / "work.py").write_text(how, "utf-8")
            ran, code, said = self.go("import work\nassert False")
            self.assertTrue(ran and code, how + said)

    def test_R17_when_the_fence_does_not_start_nothing_runs(self):
        fake = self.top / "bin"
        fake.mkdir()
        (fake / "bwrap").write_text("#!/bin/sh\nexit 0\n", "utf-8")
        (fake / "bwrap").chmod(0o755)
        before = os.environ["PATH"]
        self.addCleanup(os.environ.__setitem__, "PATH", before)
        os.environ["PATH"] = f"{fake}{os.pathsep}{before}"
        ran, code, _ = self.go("open('ran', 'w').close()")
        self.assertEqual((ran, bool(code), (self.box / "ran").exists()), (False, True, False))


class WithoutAFence(Folder):
    def test_R17_a_test_never_runs_bare_unless_asked(self):
        j, real = Job(self.root, "truck-loads"), enclosure.missing
        self.play("truck-loads")
        self.addCleanup(setattr, enclosure, "missing", real)
        enclosure.missing = lambda: "the fence needs Linux"
        self.assertIn("--without-fence", str(gate.decide(j, True)))
        self.assertFalse(all(c["ok"] for c in gate.decide(j, True)))
        self.assertTrue(all(c["ok"] for c in gate.decide(j, "bare")))


class Again(Folder):
    def test_R18_a_reason_that_comes_back_is_named(self):
        said = []
        j = Job(self.root, "trench-letter")
        runner.run(self.root, self.t, j, say=said.append)
        self.assertEqual(again.same(j, 2), ["S2 is still there"])
        self.assertEqual(again.same(j, 1), [])
        self.assertIn("another author", "\n".join(said))
        self.assertIn("refused twice for the same reason", runner.work_prompt(j, 3))
        self.assertNotIn("refused twice", runner.work_prompt(j, 2))

    def test_R19_a_job_never_runs_twice_at_once(self):
        j = Job(self.root, "trench-letter")
        hold = "import sys, time; from snaglist import again; from snaglist.job import Job\n" \
               "with again.alone(Job(sys.argv[1], 'trench-letter')): print('in', flush=True); time.sleep(60)"
        p = subprocess.Popen([sys.executable, "-c", hold, str(self.root)], cwd=HERE, stdout=subprocess.PIPE)
        try:
            self.assertEqual(p.stdout.readline().strip(), b"in")
            code, said = self.cli("run", "trench-letter")
            self.assertEqual(code, 2)
            self.assertIn("already running", said)
        finally:
            p.kill()
            p.wait()
            p.stdout.close()
        for _ in range(50):  # Windows lets go a moment after the end
            try:
                with again.alone(j):
                    return
            except again.Busy:
                time.sleep(0.1)
        self.fail("the lock outlived the program that held it")


class Goals(Folder):
    BASE = {"title": "t", "ask": "a", "owner": "birch", "started": TODAY - timedelta(5),
            "trials": [{"on": TODAY, "what": "all", "result": "fine", "whole": True}]}

    def judge(self, **more):
        return goals.judge(self.root, {**self.BASE, **more}, TODAY)

    def test_R20_a_goal_is_done_only_with_a_job_the_gate_accepts_today(self):
        self.assertEqual(self.judge(), ([], []))
        self.play("trench-letter")
        self.assertEqual(self.judge(done=True, job="trench-letter"), ([], []))
        for wrong in ({}, {"job": "street-notice"}, {"job": "nowhere"}):
            self.assertIn("no job that the gate accepts", str(self.judge(done=True, **wrong)))
        letter = Job(self.root, "trench-letter").work_path(3)
        letter.write_text(letter.read_text("utf-8") + "one word", "utf-8")
        self.assertIn("no job that the gate accepts", str(self.judge(done=True, job="trench-letter")))

    def test_R20_what_drags_is_seen(self):
        day = lambda n: TODAY + timedelta(n)
        self.assertIn("5 days", str(self.judge(trials=[{"on": day(-5), "what": "x", "result": "y"}])))
        self.assertIn("nobody has tried", str(self.judge(trials=[])))
        self.assertIn("without a reason", str(self.judge(holds=[{"what": "photo"}])))
        self.assertIn("still on hold", str(self.judge(holds=[{"what": "photo", "why": "rain", "until": day(-1)}])))
        self.assertEqual(self.judge(holds=[{"what": "photo", "why": "rain", "until": day(1)}]), ([], []))
        self.assertIn("promised before", str(self.judge(dates=[{"said_on": day(-3), "was": day(1), "now": day(1)}])))
        slips = [{"said_on": TODAY, "was": day(1), "now": day(n)} for n in (1, 3, 6)]
        self.assertIn("moved back 2 times", self.judge(dates=slips)[1][0])

    def test_R20_a_change_without_a_yes_goes_to_the_person(self):
        change = {"what": "no price", "why": "none known"}
        self.assertEqual(self.judge(changes=[change])[1], ["your request was changed without your yes: no price"])
        self.assertIn("without your yes", str(self.judge(changes=[change], done=True)[1]))
        self.assertEqual(self.judge(changes=[{**change, "yes": "5 January: fine"}]), ([], []))

    def test_R20_a_badly_written_goal_is_said_to_be(self):
        self.assertIn("“ask” is missing", self.judge(ask="")[0])
        self.assertIn("without quotes", str(self.judge(started="2027-01-05")))
        self.assertIn("still to come", str(self.judge(trials=[{"on": TODAY + timedelta(1), "what": "x", "result": "y"}])))
        (self.root / "goals" / "bad.toml").write_text("title = ", "utf-8")
        self.assertIn("cannot be read", str(goals.check(self.root, TODAY)))

    def test_the_starter_example_is_well_written(self):
        import tomllib
        g = tomllib.loads((Path(cli.HERE) / "starter/goals/example.toml").read_text("utf-8"))
        self.assertEqual(goals.malformed(g, TODAY), [])


class Instructions(Folder):
    def test_R21_a_path_that_does_not_exist_is_seen_in_the_morning(self):
        f = self.root / "AGENTS.md"
        f.write_text("Read `table.toml`, `jobs/trench-letter/job.toml` and `python3 tools/check.py --all`.\n"
                     "`tools/later.py` is to create. The type is `text/html`, the site `https://example.com/a.html`.\n", "utf-8")
        self.assertEqual(instructions.look(f), ["it names tools/check.py, which does not exist"])
        lines, good = night.run(self.root)
        self.assertFalse(good)
        self.assertIn("tools/check.py", "\n".join(lines))

    def test_R21_instructions_an_ai_never_reads_are_seen(self):
        (self.root / "AGENTS.md").write_text("x" * 40000, "utf-8")
        (self.root / "CLAUDE.md").write_text("something else", "utf-8")
        said = str(instructions.check(self.root))
        self.assertIn("40000 bytes", said)
        self.assertIn("never sees AGENTS.md", said)
        (self.root / "CLAUDE.md").write_text("@AGENTS.md", "utf-8")
        self.assertNotIn("never sees", str(instructions.check(self.root)))
        self.assertIn("it is gone", str(instructions.check(self.root, ["nowhere"])))

    def test_our_own_instructions_are_still_true(self):
        self.assertEqual(instructions.look(HERE / "AGENTS.md"), [])


class Taken(unittest.TestCase):
    def test_R22_code_taken_as_it_was_stays_as_it_was(self):
        """The fingerprint is that of Spool's file at the commit named in snaglist/spool/README.md."""
        f = HERE / "snaglist/spool/ci_failure_grouping.py"
        self.assertEqual(hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest(), "5f8e5fd2c81f559c90d61b0da1ac42fd91fce6f50eefbc4fc97804f932bc189d")
        self.assertIn("AshlrAI", (HERE / "snaglist/spool/LICENSE").read_text("utf-8"))
