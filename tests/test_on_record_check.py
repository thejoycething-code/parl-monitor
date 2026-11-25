"""A second reading of said-versus-voted records (tools/on_record_check.py; Chris, 22 November 2026)."""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]

import on_record_check as c  # noqa: E402
from src import db, on_record  # noqa: E402
from test_on_record import store  # noqa: E402


def answer(path, mapping):
    text = open(path, encoding="utf-8").read()
    for word_ref, (real, why) in mapping.items():
        head = "### item: " + word_ref + " || "
        i = text.index(head)
        j = text.index("REAL: ", i)
        k = text.index("WHY: ", j)
        text = text[:j] + "REAL: " + real + text[j + 6:k] + "WHY: " + why + text[k + 5:]
    open(path, "w", encoding="utf-8").write(text)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.conn.execute(db.ON_RECORD_CHECKS_SQL)
        self.q = os.path.join(tempfile.mkdtemp(), "queue.md")

    def test_round_trip_drops_a_no_and_marks_a_yes(self):
        self.assertEqual(c.queue_out(self.conn, self.q, "2026-11-22", 25, log=lambda *_: None), 2)
        text = open(self.q, encoding="utf-8").read()
        self.assertIn(c.QUEUE_MARKER, text)
        self.assertNotIn("—", text)
        answer(self.q, {"h:1": ("YES", "Praised the bill, then voted it down."),
                        "https://bsky.app/profile/x/post/1": ("NO", "The post regrets backing it: no side.")})
        lines = []
        self.assertEqual(c.queue_in(self.conn, self.q, "2026-11-22", log=lines.append), 2)
        self.assertIn("session queue: 2 item(s) scored", lines)
        found = on_record.contradictions(self.conn)
        self.assertNotIn(2, found)
        self.assertTrue(found[1][0]["checked"])
        self.assertIn("Checked on a second reading.", on_record.lines(found[1])[0])
        self.assertEqual(c.pending(self.conn), [])

    def test_blank_and_bad_answers_stay_unchecked(self):
        c.queue_out(self.conn, self.q, "2026-11-22", 25, log=lambda *_: None)
        answer(self.q, {"h:1": ("MAYBE", "")})
        lines = []
        self.assertEqual(c.queue_in(self.conn, self.q, "2026-11-22", log=lines.append), 0)
        self.assertTrue(any("REAL must be YES or NO" in l for l in lines))
        self.assertEqual(len(c.pending(self.conn)), 2)

    def test_another_queue_is_refused(self):
        open(self.q, "w").write("# something else\n")
        self.assertIsNone(c.queue_in(self.conn, self.q, "2026-11-22", log=lambda *_: None))


if __name__ == "__main__":
    unittest.main()
