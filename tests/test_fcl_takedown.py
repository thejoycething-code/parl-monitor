"""The Find Case Law takedown check (tools/fcl_takedown.py), 22 December 2026."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import fcl_takedown as tk  # noqa: E402
from src import courts_page, db  # noqa: E402

BASE = "https://caselaw.nationalarchives.gov.uk/"


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    for i, path in enumerate(("ewhc/fam/2026/1", "ewca/civ/2026/2", "uksc/2026/3")):
        conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, url, event_date, issue_areas, "
                     "triage_score, extra) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     ("judgment:" + path, "2026-12-01", "judgment", "judgment", "High Court: A v B", BASE + path,
                      "2026-11-0{0}".format(i + 1), "[3]", 4, json.dumps({"court": "High Court", "excerpt": "x"})))
    return conn


class TakedownTests(unittest.TestCase):
    def test_gone_judgment_leaves_the_page_and_comes_back(self):
        conn = store()
        answers = {BASE + "ewhc/fam/2026/1": 404, BASE + "ewca/civ/2026/2": 200, BASE + "uksc/2026/3": None}
        self.assertEqual(len(courts_page.stored_judgments(conn)), 3)
        gone, back, unchecked = tk.check(conn, answers.get, "2026-12-27")
        self.assertEqual((gone, back, unchecked), (1, 0, [BASE + "uksc/2026/3"]))
        areas, score, extra = conn.execute("SELECT issue_areas, triage_score, extra FROM items "
                                           "WHERE id='judgment:ewhc/fam/2026/1'").fetchone()
        self.assertEqual((areas, score), ("[]", 0))
        self.assertEqual(json.loads(extra)["withdrawn"], {"on": "2026-12-27", "status": 404, "areas": [3], "score": 4})
        self.assertEqual(len(courts_page.stored_judgments(conn)), 2)
        # a second run leaves it alone; when the page is back, so are its areas
        self.assertEqual(tk.check(conn, answers.get, "2027-01-03")[0], 0)
        answers[BASE + "ewhc/fam/2026/1"] = 200
        self.assertEqual(tk.check(conn, answers.get, "2027-01-10")[1], 1)
        areas, score, extra = conn.execute("SELECT issue_areas, triage_score, extra FROM items "
                                           "WHERE id='judgment:ewhc/fam/2026/1'").fetchone()
        self.assertEqual((json.loads(areas), score, json.loads(extra)["restored"]), ([3], 4, "2027-01-10"))
        self.assertNotIn("withdrawn", json.loads(extra))

    def test_dry_run_changes_nothing_and_other_errors_are_unchecked(self):
        conn = store()
        gone, _, unchecked = tk.check(conn, lambda u: 410 if u.endswith("/1") else 503, "2026-12-27", dry_run=True)
        self.assertEqual(gone, 1)
        self.assertEqual(len(unchecked), 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM items WHERE issue_areas='[3]'").fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
