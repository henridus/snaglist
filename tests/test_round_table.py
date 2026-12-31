"""The table around a job: the lead, the opinions, the courses and the night check."""
import json
import shutil
import unittest
from pathlib import Path

from snaglist import cli, council, course, gate, lead, night, page, runner, table
from snaglist.job import Job, JobError
from snaglist.members import Waiting
from tests.test_snaglist import DEMO, GOOD, Folder

GO = """Position: do it
Reasons:
- the sheet is complete
Risk: none that matters
Reservations: none
Would change my mind: a missing number
Verdict: GO"""
WAIT = GO.replace("Reservations: none", "Reservations:\n- the depth is missing").replace("Verdict: GO", "Verdict: RETHINK")


class Opinions(Folder):
    def setUp(self):
        super().setUp()
        self.quiet = lambda *_: None
        self.ask = lambda *a: runner.call(self.root, self.t, *a)
        self.job, _ = lead.take(self.root, self.t, cli.DEMO_ASK, [self.root / "soakaways.md"], ["26 hours"], self.ask)

    def reply(self, name, text):
        (self.root / "replies" / f"{name}.reply.md").write_text(text, "utf-8")

    def hold(self):
        return council.hold(self.job, self.t, runner.brief(self.job), self.ask, self.quiet)

    def test_forms(self):
        self.assertEqual(council.parse(GO)[1], [])
        self.assertEqual(council.parse(WAIT)[0]["reservations"], ["the depth is missing"])
        self.assertIn("GO with a reservation", council.parse(WAIT.replace("RETHINK", "GO"))[1][0])
        self.assertIn("without a reservation", council.parse(GO.replace("Verdict: GO", "Verdict: RETHINK"))[1][0])
        self.assertIn("4 reasons", council.parse(GO.replace("- the sheet is complete", "- a\n- b\n- c\n- d"))[1][0])
        self.assertIn("Risk is missing", council.parse(GO.replace("Risk", "Danger"))[1][0])

    def test_nobody_sees_the_others_first(self):
        seen = []
        council.hold(self.job, self.t, "brief", lambda n, k, p: seen.append((k, p)) or self.ask(n, k, p), self.quiet)
        self.assertEqual([k for k, _ in seen[:3]], ["soakaway-page-opinion"] * 3)
        self.assertFalse([p for _, p in seen[:3] if "another answer" in p or "RETHINK\n>>>>>" in p])

    def test_a_name_never_travels_with_an_opinion(self):
        seen = []
        council.hold(self.job, self.t, "brief", lambda n, k, p: seen.append((k, p)) or self.ask(n, k, p), self.quiet)
        second = [p for k, p in seen if k == "soakaway-page-opinion-2"]
        self.assertEqual(len(second), 3)
        for p in second:
            self.assertFalse([n for n in ("alder", "cedar", "dogwood") if n in p])

    def test_R13_a_reservation_is_a_snag_before_the_work(self):
        self.hold()
        self.assertEqual([(s["id"], s["state"]) for s in self.job.ledger()], [("S1", "open"), ("S2", "open")])
        self.reply("soakaway-page-2-review.cedar", GOOD)  # the reviewer accepts and says nothing of S1
        with self.assertRaises(Waiting):  # so a third round is asked for
            runner.run(self.root, self.t, self.job, say=self.quiet)
        g = self.job.gate()
        self.assertEqual((g["round"], g["state"]), (2, "refused"))
        self.assertIn("S1 is open", str(g["checks"]))

    def test_R13_no_done_when_the_opinions_disappear(self):
        self.assertEqual(runner.run(self.root, self.t, self.job, say=self.quiet)["state"], "done")
        (self.job.dir / "council.json").unlink()
        self.assertIn("the opinions asked for are gone", gate.verify(self.job))

    def test_agreement_costs_one_call_each(self):
        for n in ("alder", "cedar", "dogwood"):
            self.reply(f"soakaway-page-opinion.{n}", GO)
        calls = []
        c = council.hold(self.job, self.t, "brief", lambda *a: calls.append(a[0]) or self.ask(*a), self.quiet)
        self.assertEqual((calls, c["decision"]["decision"]), (["alder", "cedar", "dogwood"], "GO"))

    def test_the_lead_can_stop_the_work(self):
        self.reply("soakaway-page-decision.elm", "Decision: STOP\nBecause: the notes are too thin\nDissent: none")
        with self.assertRaisesRegex(runner.Stopped, "too thin"):
            runner.run(self.root, self.t, self.job, say=self.quiet)
        self.assertFalse(self.job.work_path(1).exists())

    def test_a_decision_nobody_can_read_stops_the_work(self):
        for again in ("", "-again"):
            self.reply(f"soakaway-page-decision{again}.elm", "Sure, go ahead!")
        self.assertEqual(self.hold()["decision"]["decision"], "STOP")

    def test_one_family_is_not_a_round_table(self):
        for n in ("alder", "cedar"):
            for again in ("", "-again"):
                self.reply(f"soakaway-page-opinion{again}.{n}", "I agree with everyone")
        c = self.hold()
        self.assertEqual((c["decision"]["decision"], len(c["unusable"])), ("STOP", 2))
        self.assertIsNone(council.load(self.job))  # nobody decided: the next run asks again

    def test_an_answer_that_arrived_is_not_asked_twice(self):
        calls = []

        def cut(name, ticket, text):
            calls.append(name)
            if name == "dogwood" and calls.count("dogwood") == 1:
                raise Waiting("later")
            return self.ask(name, ticket, text)
        with self.assertRaises(Waiting):
            council.hold(self.job, self.t, "brief", cut, self.quiet)
        council.hold(self.job, self.t, "brief", cut, self.quiet)
        self.assertEqual(calls[:4], ["alder", "cedar", "dogwood", "dogwood"])

    def test_a_worry_in_a_bad_form_is_not_lost(self):
        self.assertIn("outside the form", council.parse("The wall may collapse.\n" + GO)[1][0])
        for n in ("alder", "cedar"):
            self.reply(f"soakaway-page-opinion.{n}", GO)
        for again in ("", "-again"):
            self.reply(f"soakaway-page-opinion{again}.dogwood", WAIT.replace("RETHINK", "GO"))
        self.hold()
        self.assertEqual([s["problem"] for s in council.reservations(self.job)], ["the depth is missing"])

    def test_opinions_added_to_the_table_later_do_not_block_a_job(self):
        t = json.loads(json.dumps(self.t))
        consult = t["subjects"]["site"].pop("consult")
        with self.assertRaises(Waiting):  # S1 and S2 were never raised, so the scripted review does not fit
            runner.run(self.root, t, self.job, say=self.quiet)
        t["subjects"]["site"]["consult"] = consult
        with self.assertRaises(Waiting):
            runner.run(self.root, t, self.job, say=self.quiet)
        self.assertNotIn("opinions", str(self.job.gate()["checks"] if self.job.gate() else ""))

    def test_the_page_shows_the_table(self):
        runner.run(self.root, self.t, self.job, say=self.quiet)
        d = page.data(self.root)
        j = next(j for j in d["jobs"] if j["id"] == "soakaway-page")
        self.assertEqual((d["lead"], j["taken_by"], len(j["council"]["opinions"]), len(j["course"])), ("elm", "elm", 3, 7))


class Lead(Folder):
    def take(self, text, files=()):
        return lead.take(self.root, self.t, "Do it.", files, [], lambda *_: text)

    FORM = "Subject: site\nCourse: none\nTitle: A page\nFile: page.md\nMissing: none"

    def test_the_request_is_kept_word_for_word(self):
        ask = 'Say "no" to 3 \\ 4 of them,\nthen stop — é'
        j, _ = lead.take(self.root, self.t, ask, [], ['a "b"'], lambda *_: self.FORM)
        self.assertEqual((j.spec["ask"], j.spec["check"]), (ask, [{"contains": 'a "b"'}]))
        self.assertEqual(self.take(self.FORM)[0].id, "a-page-2")
        self.assertEqual(self.take(self.FORM)[0].id, "a-page-2")  # asked again: the same job, not a third one

    def test_something_missing_starts_nothing(self):
        j, missing = self.take(self.FORM.replace("Missing: none", "Missing: which garden"))
        self.assertEqual((j, missing), (None, "which garden"))
        self.assertFalse((self.root / "jobs/a-page").exists())

    def test_the_lead_cannot_invent_a_team_or_a_path(self):
        for a, b in (("site", "marketing"), ("Course: none", "Course: shortcut"), ("page.md", "../page.md"), ("page.md", "gate.json"),
                     ("Subject", "By the way, no\nSubject")):
            with self.assertRaises(JobError):
                self.take(self.FORM.replace(a, b, 1))

    def test_R14_the_lead_does_none_of_the_work(self):
        self.assertIn("does none of the work", str(table.check({**self.t, "lead": "birch"})))
        self.assertIn("not a member", str(table.check({**self.t, "lead": "oak"})))

    def test_opinions_need_two_families(self):
        t = json.loads(json.dumps(self.t))
        t["subjects"]["site"]["consult"] = ["alder"]
        self.assertIn("two families", str(table.check(t)))


class Courses(unittest.TestCase):
    PAGE = (DEMO / "courses/web-page.md").read_text("utf-8")
    ALONE = "---\nname: a\ndoes: b\nstarts: c\nends: d\n---\n## 1. Decide\n- By: lead\n"

    def test_the_courses_we_ship_are_sound(self):
        for folder in (DEMO, Path(cli.HERE) / "starter"):
            self.assertEqual(len(course.every(folder)), 3)

    def test_R15_a_course_cannot_skip_the_review_or_the_gate(self):
        for guard, bad in (("reviewer", self.PAGE.replace("## 4. Review", "- Next: Gate, when it is late\n\n## 4. Review")),
                           ("gate", self.PAGE.replace("- Next: Gate, when no snag is left", "- Next: Put online, when no snag is left"))):
            self.assertIn(f"can end without the {guard}", str(course.check(bad)))

    def test_a_course_that_leads_nowhere_is_refused(self):
        self.assertIn("does not exist", str(course.check(self.PAGE.replace("Next: Decide", "Next: Dream"))))
        self.assertIn("unknown role", str(course.check(self.PAGE.replace("By: gate", "By: robot"))))
        self.assertIn("never ends", str(course.check(self.PAGE.replace("- Next: end, when it cannot", "").replace("- Next: end, when the result is written down", ""))))
        self.assertIn("no step is only the gate's", course.check(self.ALONE))
        self.assertEqual(course.check("hello"), ["no 'name' at the top", "no 'does' at the top", "no 'starts' at the top", "no 'ends' at the top", "no step"])


class Night(Folder):
    def test_all_is_well(self):
        self.play()
        lines, good = night.run(self.root)
        self.assertTrue(good, lines)
        self.assertIn("UTC: good", (self.root / "NIGHT.md").read_text("utf-8"))

    def test_R16_a_gate_that_opens_too_easily_is_seen(self):
        real = gate.decide
        try:
            gate.decide = lambda *a, **k: [{**c, "ok": True} for c in real(*a, **k)]
            lines, good = night.run(self.root)
        finally:
            gate.decide = real
        self.assertFalse(good)
        self.assertEqual(sum(x.startswith("- NO") and "must be refused" in x for x in lines), 4)

    def test_R16_a_done_that_no_longer_holds_is_seen(self):
        j, _ = self.play()
        j.work_path(3).write_text("something else", "utf-8")
        self.assertIn("NO: Offer letter for a trench", "\n".join(night.run(self.root)[0]))

    def test_no_traps_is_not_good(self):
        shutil.rmtree(self.root / "traps")
        self.assertFalse(night.run(self.root)[1])

    def test_live_drills_the_real_reviewers(self):
        found = night.eyes(self.root, {**self.t, "subjects": {}})
        self.assertEqual(found, [])
        out = night.eyes(self.root, self.t)  # the demo has no scripted answer for tonight
        self.assertTrue(out and not any(ok for _, ok, _ in out))
        table.record(self.root, "cedar", False, "gone")
        self.assertIn(("cedar has a seat", False, "last call failed: gone"), night.eyes(self.root, self.t))

    def test_a_job_that_cannot_be_read_is_not_a_good_night(self):
        j, _ = self.play()
        (j.dir / "job.toml").unlink()
        lines, good = night.run(self.root)
        self.assertFalse(good)
        self.assertIn("no job.toml", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
