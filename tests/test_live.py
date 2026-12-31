"""The live map: who is at work now, and who may look."""
import http.client
import json
import threading
import time

from snaglist import live, members, page
from snaglist.job import Job
from tests.test_snaglist import Folder


class TheLiveMap(Folder):
    def test_R23_a_member_is_at_work_only_while_it_is_called(self):
        with live.busy(self.root, "ann", "some-job-2-review-again", 300):
            x, = live.now(self.root)
            self.assertEqual((x["who"], x["job"], x["round"], x["doing"], x["person"]), ("ann", "some-job", 2, "review", False))
        self.assertEqual(live.now(self.root), [])
        with self.assertRaises(members.CallFailed):
            members.ask(self.root, "ann", {"command": ["no-such-program-anywhere"]}, "some-job-1-work", "x")
        self.assertEqual(live.now(self.root), [], "a call that failed is over")

    def test_R23_a_call_that_was_killed_is_not_shown_for_ever(self):
        live._write(self.root, "ann", "some-job-1-work", 10)
        p = live._file(self.root, "ann", "some-job-1-work")
        p.write_text(json.dumps({**json.loads(p.read_text("utf-8")), "since": time.time() - 60}), "utf-8")
        self.assertEqual(live.now(self.root), [])

    def test_a_message_a_person_must_carry_stays_until_the_answer_is_there(self):
        with self.assertRaises(members.Waiting):
            members.ask(self.root, "ann", {"inbox": "in"}, "take-some-words-abc123", "x")
        x, = live.now(self.root)
        self.assertTrue(x["person"] and x["doing"] == "take")
        (self.root / "in/take-some-words-abc123.ann.reply.md").write_text("here", "utf-8")
        self.assertEqual(members.ask(self.root, "ann", {"inbox": "in"}, "take-some-words-abc123", "x"), "here")
        self.assertEqual(live.now(self.root), [])

    def test_R23_the_live_map_answers_this_computer_only(self):
        s = live.server(self.root, 0)
        self.addCleanup(s.server_close)
        self.assertEqual(s.server_address[0], "127.0.0.1")
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.shutdown)

        def get(path, host="localhost"):
            c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=10)
            c.request("GET", path, headers={"Host": host})
            r = c.getresponse()
            return r.status, r.read().decode("utf-8")
        self.assertEqual(get("/data.json", "evil.example")[0], 403)
        self.assertEqual(get("/table.toml")[0], 404)
        self.assertIn('"live": true', get("/")[1])
        self.assertIn("members", json.loads(get("/data.json")[1]))

    def test_work_that_nobody_reviewed_yet_is_on_the_map_without_a_verdict(self):
        j = Job(self.root, "trench-letter")
        j.save(1, author="alder", author_family="a", reviewer="birch", reviewer_family="b", claim="done")
        j.work_path(1).write_text("Dear customer", "utf-8")
        r, = next(x for x in page.data(self.root)["jobs"] if x["id"] == j.id)["rounds"]
        self.assertEqual((r["work"], r["claim"], r["verdict"], r["gate"]), ("Dear customer", "done", "", None))
