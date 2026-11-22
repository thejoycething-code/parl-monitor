"""A bill brief hears when its bill moves on (tools/brief_stage_updates.py; Chris, 22 November 2026)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import brief_stage_updates as bsu  # noqa: E402


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
    CREATE TABLE bills_board (bill_id INTEGER PRIMARY KEY, title TEXT, stage TEXT, status TEXT,
      next_key_date TEXT, closed_note TEXT);
    CREATE TABLE brief_log (slug TEXT PRIMARY KEY, subject TEXT, generated_at TEXT, path TEXT,
      status TEXT, asana_gid TEXT);
    INSERT INTO bills_board VALUES (4178, 'Hospice Funding Bill', '2nd reading', 'live', '2026-11-27', NULL);
    INSERT INTO bills_board VALUES (4171, 'Relationships and Sex Education (FE Sector) Bill', '2nd reading',
      'live', NULL, NULL);
    INSERT INTO brief_log VALUES ('bill-hospice-funding-bill', 'Hospice Funding Bill', '2026-11-16', 'x',
      'pending', 'T1');
    INSERT INTO brief_log VALUES ('bill-relationships-and-sex-education-fe-sector-bill', 'RSE', '2026-11-16',
      'x', 'rejected', 'T2');
    """)
    return conn


class StageUpdateTests(unittest.TestCase):
    def setUp(self):
        self.conn, self.posts = store(), []

    def transport(self, url, payload, headers):
        self.posts.append((url, payload["data"]["text"]))
        return {"data": {"gid": "S1"}}

    def go(self, day):
        return bsu.run(self.conn, day, {"asana_pat": "x"}, transport=self.transport, log=lambda *_: None)

    def test_first_sight_is_a_baseline_and_rejected_briefs_are_left_alone(self):
        self.assertEqual(self.go("2026-11-23"), 0)
        self.assertEqual(self.posts, [])
        rows = self.conn.execute("SELECT slug, bill_id FROM brief_stage_watch").fetchall()
        self.assertEqual(rows, [("bill-hospice-funding-bill", 4178)])

    def test_a_move_comments_once_on_the_review_task(self):
        self.go("2026-11-23")
        self.conn.execute("UPDATE bills_board SET stage = 'Committee stage', next_key_date = '2026-12-09'")
        self.assertEqual(self.go("2026-11-30"), 1)
        self.assertEqual(len(self.posts), 1)
        url, text = self.posts[0]
        self.assertTrue(url.endswith("/tasks/T1/stories"))
        self.assertIn("moved from 2nd reading to Committee stage", text)
        self.assertIn("2026-12-09", text)
        self.assertNotIn("—", text)
        self.assertEqual(self.go("2026-12-07"), 0, "speaks once per change")

    def test_a_close_points_at_the_evaluate_stage(self):
        self.go("2026-11-23")
        self.conn.execute("UPDATE bills_board SET status = 'closed', closed_note = 'Royal Assent 2026-12-01'")
        self.go("2026-12-07")
        self.assertIn("Evaluate stage", self.posts[0][1])
        self.assertIn("Royal Assent 2026-12-01", self.posts[0][1])

    def test_id_once_known_survives_a_retitle(self):
        self.go("2026-11-23")
        self.conn.execute("UPDATE bills_board SET title = 'Hospice Funding (No. 2) Bill', stage = 'Report stage' "
                          "WHERE bill_id = 4178")
        self.assertEqual(self.go("2026-11-30"), 1)

    def test_dry_run_records_nothing(self):
        bsu.run(self.conn, "2026-11-23", {}, dry_run=True, log=lambda *_: None)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM brief_stage_watch").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
