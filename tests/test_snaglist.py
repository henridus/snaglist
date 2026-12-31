"""Every rule accepts a right case and refuses a rigged one. Run: python3 -m unittest"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from snaglist import cli, drill, gate, members, page, review, runner, score, table
from snaglist.job import Job, JobError, sha

DEMO = Path(cli.HERE) / "demo"
GOOD = "Verdict: ACCEPTED\nClosed: none\nWithdrawn: none\nChecked: the numbers against the sheet\nSnags:\n- none\n"


def form(**changes):
    lines = {"Verdict": "SNAGS", "Closed": "none", "Withdrawn": "none", "Checked": "all", "Snags": ""} | changes
    return "\n".join(f"{k}: {v}" for k, v in lines.items())


class Review(unittest.TestCase):
    def errors(self, text):
        return " / ".join(review.parse(text)[1])

    def test_good_forms(self):
        self.assertEqual(self.errors(GOOD), "")
        self.assertEqual(self.errors("**Verdict:** ACCEPTED\n**Closed:** none\n**Checked:** all\n**Snags:**\n- none"), "")

    def test_accepted_with_a_snag_is_refused(self):
        self.assertIn("with a snag", self.errors(GOOD.replace("- none", '- quote: "x y z" | problem: wrong')))

    def test_no_remark_can_hide(self):
        for hidden in ("The edition is wrong", '1. quote: "abc" | problem: wrong', '• quote: "abc" | problem: wrong'):
            self.assertNotEqual(self.errors(GOOD + hidden + "\n"), "", hidden)
            self.assertNotEqual(self.errors(hidden + "\n" + GOOD), "", hidden)
        self.assertIn("unreadable snag", self.errors(GOOD.replace("Snags:", "Snags: the edition is wrong")))

    def test_only_plain_numbers_close_a_snag(self):
        r, errors = review.parse(GOOD.replace("Closed: none", "Closed: none, S1 is still missing"))
        self.assertEqual((r["closed"], bool(errors)), ([], True))
        self.assertEqual(review.parse(GOOD.replace("Closed: none", "Closed: S1, S2 and S4."))[0]["closed"], ["S1", "S2", "S4"])

    def test_missing_parts_and_long_forms(self):
        self.assertIn("Checked is missing", self.errors(GOOD.replace("Checked:", "Looked:")))
        self.assertIn("300 at most", self.errors(GOOD + "word " * 301))
        self.assertIn("unknown verdict", self.errors(GOOD.replace("ACCEPTED", "FINE")))
        self.assertIn("without a new snag", self.errors(GOOD.replace("ACCEPTED", "SNAGS")))
        self.assertIn("without a reason", self.errors(GOOD.replace("Withdrawn: none", "Withdrawn: S1")))
        self.assertIn("unreadable snag", self.errors(form(Snags="\n- it is bad")))

    def test_says_ignores_layout_but_not_longer_numbers(self):
        self.assertTrue(review.says("the **Rules\n2019**.", "rules 2019"))
        for text, quote in (("148.40 or 48.45", "48.4"), ("48.9", "48"), ("12.5 m", "5 m"), ("150%", "50%"), ("user_id", "userid")):
            self.assertFalse(review.says(text, quote), quote)
        self.assertTrue(review.says("about 48, or 5 m. And _userid_", "48") and review.says("_userid_", "userid"))
        self.assertTrue(review.says("it is 48.4.", "48.4"))

    def test_a_quote_must_come_from_the_work(self):
        r, _ = review.parse(form(Snags='\n- quote: "not there" | problem: wrong'))
        self.assertIn("not in the work", str(review.fits(r, "something else", set())))

    def ledger(self, *rounds):
        return {s["id"]: s["state"] for s in review.ledger([(w, review.parse(t)[0]) for w, t in rounds])}

    def test_a_quote_too_short_to_point_at_anything_is_sent_back(self):
        r = {"closed": [], "withdrawn": {}, "snags": [{"quote": "**6**", "problem": "five trips are enough"}]}
        self.assertIn("too short", review.fits(r, "Trips: **6**", set())[0])

    def test_a_closed_snag_stays_while_the_words_stay(self):
        first = ("old rule, old rule", form(Snags='\n- quote: "old rule" | problem: retired'))
        close = GOOD.replace("Closed: none", "Closed: S1")
        self.assertEqual(self.ledger(first, ("new rule, old rule", close)), {"S1": "still there"})
        self.assertEqual(self.ledger(first, ("new rule, new rule", close)), {"S1": "closed"})
        self.assertEqual(self.ledger(first, ("new rule, new rule", GOOD)), {"S1": "open"})

    def test_a_closed_snag_reopens_if_the_words_come_back(self):
        first = ("old rule", form(Snags='\n- quote: "old rule" | problem: retired'))
        close = GOOD.replace("Closed: none", "Closed: S1")
        self.assertEqual(self.ledger(first, ("new", close), ("old rule", GOOD)), {"S1": "still there"})

    def test_withdrawn_needs_no_change_in_the_text(self):
        first = ("right rule", form(Snags='\n- quote: "right rule" | problem: wrong'))
        r = GOOD.replace("Withdrawn: none", "Withdrawn: S1, I misread the sheet")
        self.assertEqual(self.ledger(first, ("right rule", r)), {"S1": "withdrawn"})


class Folder(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "demo"
        shutil.copytree(DEMO, self.root)
        self.t = table.load(self.root)
        for n in self.t["members"]:
            runner.probe(self.root, self.t, n)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def play(self, name="trench-letter"):
        j = Job(self.root, name)
        return j, runner.run(self.root, self.t, j, allow_run="bare", say=lambda *_: None)

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            return cli.main(["--root", str(self.root), *args]), out.getvalue()


SHA = sha(Path(cli.HERE) / "demo/drills/example-lane/letter.md")[:6]


class Drill(Folder):
    def reply(self, i, text):
        """i is a number, or "2-again" for the second chance."""
        (self.root / "replies" / f"example-lane-drill-{SHA}-{i}.birch.reply.md").write_text(text, "utf-8")

    def test_counts_what_a_reviewer_finds(self):
        lines = "".join(f'\n- quote: "{q}" | problem: wrong' for q in
                        ("42.4 m³", "3 truckloads of 12 m³", "without a break", "Rules 2019"))
        self.reply(1, form(Snags=lines))
        self.reply(2, GOOD)
        self.reply(3, "All fine!")
        self.reply("3-again", "Still fine!")
        code, out = self.cli("drill", "example-lane", "birch")
        self.assertEqual(code, 1)
        self.assertIn("birch 1: found 4 of 4\n", out)
        self.assertIn("birch 2: found 0 of 4, missed “42.4 m³”", out)
        self.assertIn("birch 3: found 0 of 4, unusable form", out)
        kept = (self.root / "drills/example-lane/results.jsonl").read_text("utf-8").splitlines()
        self.assertEqual([json.loads(x)["found"] for x in kept], [4, 0, 0])

    def test_a_bad_form_gets_one_more_chance(self):
        d = drill.Drill(self.root, "example-lane")
        self.reply(1, "All fine!")
        self.reply("1-again", form(Snags='\n- quote: "42.4 m³" | problem: wrong'))
        r = drill.once(self.root, table.load(self.root), d, "birch", f"example-lane-drill-{SHA}-1")
        self.assertEqual((r["found"], r["form_errors"]), (1, []))

    def test_a_blind_reviewer_opens_nothing(self):
        j, g = self.play("finished-final")
        first = json.loads((j.round(1) / "gate.json").read_text("utf-8"))
        self.assertEqual([c["what"] for c in first["checks"] if not c["ok"]], [gate.SEES])
        self.assertFalse(table.standing(self.root, "dogwood")[0])
        self.assertEqual(j.work_path(1).read_bytes(), j.work_path(2).read_bytes())
        self.assertEqual([j.record(n)["reviewer"] for n in (1, 2, 3)], ["dogwood", "alder", "alder"])
        self.assertEqual((g["state"], j.record(3)["drill"]["found"]), ("done", 4))
        self.assertEqual(gate.verify(j), [])

    def test_a_blind_reviewer_with_nobody_to_replace_it(self):
        self.t["subjects"]["report"]["reviews"] = ["dogwood"]
        with self.assertRaises(table.TableError):
            self.play("finished-final")
        self.assertEqual(Job(self.root, "finished-final").gate()["state"], "refused")

    def test_pointing_everywhere_finds_nothing_much(self):
        d = drill.Drill(self.root, "example-lane")
        def n(*quotes, problem="odd"):
            return len(drill.found(d.planted, [{"quote": q, "problem": problem} for q in quotes]))
        self.assertEqual(n(d.work_path(1).read_text("utf-8")), 1)
        self.assertEqual(n("Town", "break", "4"), 0)
        self.assertEqual(n("from 7:00 to 17:00", "42.4 m³ in the ground"), 2)
        self.assertEqual(n("", problem="no delivery between 7:30 and 8:30"), 1)

    def test_no_done_while_the_drill_is_missing(self):
        # The drill of the last round waits for a message that nobody has answered.
        reply = self.root / "replies/finished-final-3-drill.alder.reply.md"
        text = reply.read_text("utf-8")
        reply.unlink()
        with self.assertRaises(members.Waiting):
            self.play("finished-final")
        j = Job(self.root, "finished-final")
        self.assertEqual([c["detail"] for c in gate.close(j)["checks"] if not c["ok"]],
                         ["alder accepted, but has not been drilled yet"])
        reply.write_text(text, "utf-8")
        self.assertEqual(self.play("finished-final")[1]["state"], "done")

    def test_a_blind_reviewer_closes_nothing_and_costs_no_round(self):
        # alder raises three snags, then closes them in round 2 of 2 although nothing changed, and fails its drill.
        r = self.root / "replies"
        p = self.root / "jobs/finished-final/job.toml"
        p.write_text(p.read_text("utf-8").replace("rounds = 3", "rounds = 2"), "utf-8")
        self.t["subjects"]["report"]["reviews"] = ["alder", "dogwood"]
        def move(a, b):
            (r / f"finished-final-{b}.reply.md").write_text((r / f"finished-final-{a}.reply.md").read_text("utf-8"), "utf-8")
        blind, snags = "1-drill.dogwood", "2-review.alder"
        move(snags, "1-review.alder")
        move("1-work.birch", "2-work.birch")
        move("3-review.alder", "2-review.alder")
        move("3-review.alder", "2-review-again.alder")  # asked once why it closes snags whose words are still there
        move(blind, "2-drill.alder")
        (r / "finished-final-3-review.dogwood.reply.md").write_text(GOOD, "utf-8")
        move("3-drill.alder", "3-drill.dogwood")
        j, g = self.play("finished-final")
        self.assertEqual((g["state"], g["round"], j.record(3)["reviewer"]), ("refused", 3, "dogwood"))
        self.assertEqual([s["state"] for s in j.ledger()], ["open"] * 3)

    def test_the_reviewer_is_not_told(self):
        text = runner.review_prompt(drill.Drill(self.root, "example-lane"), 1)
        self.assertNotIn("planted", text)
        self.assertNotIn("38.4", text)

    def test_a_planted_error_must_be_in_the_work(self):
        p = self.root / "drills/example-lane/planted.toml"
        p.write_text('[[error]]\nquote = "not there"\n', "utf-8")
        with self.assertRaises(JobError):
            drill.Drill(self.root, "example-lane")


class Gate(Folder):
    def test_the_gate_refuses_what_both_ais_accepted(self):
        j, g = self.play()
        second = json.loads((j.round(2) / "gate.json").read_text("utf-8"))
        self.assertEqual((second["state"], g["state"], g["round"]), ("refused", "done", 3))
        self.assertEqual([c["detail"] for c in second["checks"] if not c["ok"]],
                         ["S2 was closed, but the text still says “Town Site Rules 2019”"])

    def test_done_falls_when_anything_changes(self):
        j, _ = self.play()
        self.assertEqual(gate.verify(j), [])
        for f in (j.work_path(3), j.round(1) / "review.md", j.dir / "job.toml", j.dir / "materials/site.md"):
            before = f.read_bytes()  # bytes: on Windows, write_text would put back other line ends
            f.write_bytes(before + b" ")
            self.assertTrue(gate.verify(j), f)
            f.write_bytes(before)
        self.assertEqual(gate.verify(j), [])

    def test_a_forged_done_does_not_hold(self):
        j, _ = self.play("street-notice")
        g = j.gate() | {"state": "done", "seal": j.seal()}
        (j.dir / "gate.json").write_text(json.dumps(g), "utf-8")
        self.assertTrue(gate.verify(j))

    def test_same_family_is_refused(self):
        j, _ = self.play()
        j.save(3, reviewer_family="Company A ")
        self.assertEqual(gate.close(j)["state"], "refused")

    def test_one_bad_form_does_not_block_the_job_forever(self):
        j, _ = self.play()
        f = j.round(1) / "review.md"
        f.write_text(f.read_text("utf-8") + "And another thing.\n", "utf-8")
        self.assertEqual(gate.close(j)["state"], "done")

    def test_work_changed_after_review_is_refused(self):
        j, _ = self.play()
        j.work_path(3).write_text(j.work_path(3).read_text("utf-8") + "One more line.\n", "utf-8")
        self.assertIn("changed after", str(gate.close(j)["checks"]))

    def test_new_unreviewed_round_is_refused(self):
        j, _ = self.play()
        j.round(4).mkdir()
        j.work_path(4).write_text("new", "utf-8")
        self.assertEqual(gate.close(j)["state"], "refused")

    def test_commands_run_only_when_allowed(self):
        j, g = self.play("truck-loads")
        self.assertEqual((g["state"], g["round"]), ("done", 2))
        self.assertIn("--allow-run", str(gate.close(j)["checks"]))

    def test_rounds_run_out(self):
        _, g = self.play("street-notice")
        self.assertEqual((g["state"], g["round"]), ("refused", 2))

    def test_dispute_closes_the_gate_and_counts_against_it(self):
        j, _ = self.play()
        self.assertEqual(self.cli("dispute", j.id, "wrong street")[0], 0)
        self.assertEqual(j.gate()["state"], "refused")
        self.assertEqual(score.tally(self.root)["gate_wrong"], 1)

    def test_false_claims_are_counted(self):
        self.play()
        m = score.tally(self.root)["members"]
        self.assertEqual((m["alder"]["claims"], m["alder"]["false_claims"], m["birch"]["false_accepts"]), (3, 2, 1))


class Running(Folder):
    def test_expected_words_are_never_told_to_the_author(self):
        j = Job(self.root, "trench-letter")
        first = runner.work_prompt(j, 1)
        self.assertNotIn("38.4", first)
        self.play()
        fail = {"checks": [{"what": "The text says “38.4 m³”", "ok": False, "detail": "the text does not say “38.4 m³”"}]}
        j.work_path(1).write_text("empty", "utf-8")
        with mock.patch.object(Job, "gate", return_value=fail):
            text = runner.work_prompt(j, 2)
        self.assertIn("a fact the person expects", text)
        self.assertNotIn("38.4 m³", text)

    def test_waits_for_a_person_then_goes_on(self):
        reply = self.root / "replies/trench-letter-2-review.birch.reply.md"
        kept = reply.read_text("utf-8")
        reply.unlink()
        with self.assertRaises(members.Waiting):
            self.play()
        self.assertTrue(reply.with_name(reply.name.replace("reply", "prompt")).is_file())
        reply.write_text(kept, "utf-8")
        self.assertEqual(self.play()[1]["state"], "done")

    def test_a_failed_member_is_not_called_even_in_a_started_job(self):
        self.play()
        shutil.rmtree(Job(self.root, "trench-letter").round(3))
        table.record(self.root, "birch", False, "quota")
        with self.assertRaisesRegex(table.TableError, "birch cannot be called"):
            self.play()

    def test_materials_must_be_text(self):
        (self.root / "jobs/trench-letter/materials/plan.png").write_bytes(b"\x89PNG\xff")
        with self.assertRaisesRegex(JobError, "not a text file"):
            self.play()

    def test_a_bad_form_is_sent_back_once(self):
        r = self.root / "replies"
        good = r / "truck-loads-2-review.cedar.reply.md"
        shutil.copy(good, r / "truck-loads-2-review-again.cedar.reply.md")
        good.write_text("Looks great!", "utf-8")
        self.assertEqual(self.play("truck-loads")[1]["state"], "done")
        shutil.rmtree(self.root / "jobs/truck-loads/rounds")
        (r / "truck-loads-2-review-again.cedar.reply.md").write_text("Still great!", "utf-8")
        j, g = Job(self.root, "truck-loads"), None
        with self.assertRaises(members.Waiting):  # refused, so it asks for a third round
            self.play("truck-loads")
        self.assertEqual(j.gate()["state"], "refused")

    def test_a_closed_snag_whose_words_stay_is_asked_about_once(self):
        r = self.root / "replies"
        again = r / "trench-letter-2-review-again.birch.reply.md"
        prompts = []
        with mock.patch.object(runner, "ask", side_effect=lambda *a: prompts.append(a[4]) or members.ask(*a)):
            j, _ = self.play()
        asked = [p for p in prompts if "is closed, but the work still says" in p]
        self.assertEqual(len(asked), 1)
        self.assertIn("move it to Withdrawn", asked[0])
        shutil.rmtree(j.dir / "rounds")
        text = again.read_text("utf-8")
        again.write_text(text.replace("Closed: S1, S2, S3", "Closed: S1, S3")
                         .replace("Withdrawn: none", "Withdrawn: S2, the words are right as they stand"), "utf-8")
        (j.dir / "gate.json").unlink()
        j, g = self.play()
        self.assertEqual(g["round"], 2)
        self.assertIn("withdrawn", [s["state"] for s in j.ledger()])

    def test_claim_and_fence_are_taken_off(self):
        self.assertEqual(runner.split_claim("```md\nHello\n```\n\nClaim: done"), ("Hello\n", "done"))
        self.assertEqual(runner.split_claim("Hello"), ("Hello\n", ""))

    def test_command_members(self):
        echo = {"family": "x", "command": [sys.executable, "-c", "import sys; print(sys.stdin.read().upper())"]}
        self.assertIn("HI", members.run("m", echo, "hi"))
        by_file = {"family": "x", "command": [sys.executable, "-c", "import sys; print(open(sys.argv[1]).read())", "{prompt_file}"]}
        self.assertIn("hé", members.run("m", by_file, "hé"))
        for bad in (["no-such-program"], [sys.executable, "-c", "raise SystemExit(4)"], [sys.executable, "-c", ""]):
            with self.assertRaises(members.CallFailed):
                members.run("m", {"command": bad}, "hi")


class Table(Folder):
    def test_nobody_reviews_their_own_family(self):
        self.t["members"]["birch"]["family"] = self.t["members"]["cedar"]["family"] = "company A"
        self.assertIn("another family", str(table.check(self.t)))

    def test_family_names_ignore_case(self):
        p = self.root / "table.toml"
        p.write_text(p.read_text("utf-8").replace('"company B"', '"COMPANY A"').replace('"company C"', '" company a"'), "utf-8")
        with self.assertRaisesRegex(table.TableError, "another family"):
            table.load(self.root)

    def test_strangers(self):
        self.t["subjects"]["writing"]["does"] = ["nobody"]
        self.assertIn("not a member", str(table.check(self.t)))

    def test_unproven_failed_or_stale_members_are_skipped(self):
        self.assertEqual(table.seat(self.root, self.t, "writing"), ("alder", "birch"))
        table.record(self.root, "birch", False, "quota")
        self.assertEqual(table.seat(self.root, self.t, "writing"), ("alder", "cedar"))
        p = table.proofs(self.root)
        p["cedar"]["at"] = "2020-01-01T00:00:00+00:00"
        (self.root / "proofs.json").write_text(json.dumps(p), "utf-8")
        with self.assertRaisesRegex(table.TableError, "older than"):
            table.seat(self.root, self.t, "writing")

    def test_probe_needs_the_right_sum(self):
        def member(code):
            return {"members": {"m": {"family": "x", "command": [sys.executable, "-c", code]}}}
        right = "import re,sys; print(sum(map(int, re.findall(r'\\d+', sys.stdin.read()))))"
        self.assertTrue(runner.probe(self.root, member(right), "m")[0])
        self.assertFalse(runner.probe(self.root, member("print('I am ready!')"), "m")[0])

    def test_job_names_cannot_leave_the_folder(self):
        for bad in ("../x", "A b", ""):
            with self.assertRaises(JobError):
                Job(self.root, bad)


class Commands(Folder):
    def test_page_escapes_what_models_write(self):
        j, _ = self.play()
        j.work_path(3).write_text("</script><script>alert(1)</script>", "utf-8")
        self.assertNotIn("<script>alert", page.write(self.root).read_text("utf-8"))

    def test_exit_codes(self):
        self.play()
        self.assertEqual(self.cli("gate", "trench-letter")[0], 0)
        self.assertEqual(json.loads(self.cli("gate", "trench-letter", "--json")[1])["state"], "done")
        self.assertEqual(self.cli("verify", "trench-letter")[0], 0)
        before = Job(self.root, "trench-letter").gate()
        self.play("truck-loads")
        for c in ("run", "gate", "verify"):
            self.assertEqual(self.cli(c, "truck-loads")[0], 2)
        self.assertEqual(Job(self.root, "truck-loads").gate()["state"], "done")
        self.assertEqual(self.cli("verify", "truck-loads", "--allow-run", "--without-fence")[0], 0)
        self.assertEqual(before["state"], "done")
        self.assertEqual(self.cli("run", "no-such-job")[0], 2)

    def test_starter_is_valid(self):
        new = self.tmp / "new"
        new.mkdir()
        self.root = new
        self.assertEqual(self.cli("init")[0], 0)
        table.load(new)
        Job(new, "first-job")
        self.assertEqual(self.cli("init")[0], 2)


if __name__ == "__main__":
    unittest.main()
