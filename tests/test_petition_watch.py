"""The 100,000 e-petition watch (Chris, 22 November 2026: "Build 3")."""
import datetime
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import petition_watch as pw  # noqa: E402
from src import db, uk_civic_store  # noqa: E402

TODAY = datetime.date(2026, 11, 23)


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript(db.SCHEMA)
    uk_civic_store.ensure_schema(conn)
    rows = [(1, "Stop assisted suicide", "open", 60000, "2027-03-01"),
            (2, "Slow one", "open", 30000, "2026-12-01"),
            (3, "Small", "open", 9000, "2027-01-01")]
    for pid, title, state, sig, closing in rows:
        conn.execute("INSERT INTO uk_petitions (petition_id, title, state, signatures, url, closing_date, first_seen, "
                     "last_seen) VALUES (?, ?, ?, ?, ?, ?, 'x', 'x')",
                     (pid, title, state, sig, "https://petition.parliament.uk/petitions/%d" % pid, closing))
    conn.executemany("INSERT INTO petition_snapshots (petition_id, captured_at, signatures) VALUES (?, ?, ?)",
                     [(1, "2026-11-09", 40000), (2, "2026-11-09", 29000)])
    return conn


class Client:
    def __init__(self, counts):
        self.counts, self.calls = counts, []

    def get_json(self, url, feed, slug, archive=True):
        self.calls.append((url, archive))
        pid = int(url.rsplit("/", 1)[1].split(".")[0])
        return {"data": {"id": pid, "attributes": {"action": "Petition %d" % pid, "state": "open",
                                                    "signature_count": self.counts[pid]}}}


class PetitionWatchTests(unittest.TestCase):
    def test_on_course_then_reached_each_alert_once(self):
        conn = store()
        client = Client({1: 70000, 2: 31000})
        got = pw.run(conn, client, TODAY, log=lambda *_: None)
        self.assertEqual(len(got), 1)                        # 1 gains ~2,143/day, due before March; 2 too slow
        self.assertIn("heading for 100,000", got[0])
        self.assertIn("about 2,142 a day", got[0])
        self.assertEqual([u for u, _a in client.calls], ["https://petition.parliament.uk/petitions/1.json",
                                                         "https://petition.parliament.uk/petitions/2.json"])
        self.assertFalse(any(a for _u, a in client.calls))   # not archived
        self.assertEqual(pw.run(conn, Client({1: 80000, 2: 31000}), TODAY, log=lambda *_: None), [])
        got = pw.run(conn, Client({1: 100500, 2: 31000}), TODAY, log=lambda *_: None)
        self.assertIn("has passed 100,000", got[0])
        self.assertEqual([r[0] for r in pw.candidates(conn)], [2])   # reached ones stop being read

    def test_assess_bands(self):
        self.assertEqual(pw.assess(100000, None, None, TODAY), ("reached", None))
        self.assertEqual(pw.assess(80000, None, None, TODAY), ("on-course", None))
        self.assertEqual(pw.assess(50000, 100, "2026-12-01", TODAY), (None, None))
        self.assertEqual(pw.assess(50000, 5000, "2026-12-31", TODAY), ("on-course", "2026-12-04"))

    def test_message_says_what_100k_means_and_has_no_em_dash(self):
        text = pw.message(["• x"], TODAY)
        self.assertIn("Westminster Hall debate", text)
        self.assertNotIn("—", text)
        self.assertIsNone(pw.message([], TODAY))


if __name__ == "__main__":
    unittest.main()
