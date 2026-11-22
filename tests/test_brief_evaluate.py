"""The Evaluate stage pre-filled under rulebook section 35 (tools/brief_evaluate.py; Chris, 22 November 2026)."""

import csv
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import brief_evaluate as be  # noqa: E402
import brief_stage_updates as bsu  # noqa: E402


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
    CREATE TABLE bills_board (bill_id INTEGER PRIMARY KEY, title TEXT, stage TEXT, status TEXT,
      next_key_date TEXT, closed_note TEXT);
    CREATE TABLE brief_log (slug TEXT PRIMARY KEY, subject TEXT, generated_at TEXT, path TEXT,
      status TEXT, asana_gid TEXT);
    CREATE TABLE campaign_performance (petition_id INTEGER PRIMARY KEY, name TEXT, signatures INTEGER,
      new_members INTEGER, reactivated INTEGER, raised_eur REAL);
    CREATE TABLE looker_campaigns (program TEXT PRIMARY KEY, signatures INTEGER, new_members INTEGER,
      otd_eur REAL, md_eur REAL, sent_emails INTEGER, start_date TEXT);
    CREATE TABLE uk_bill_stages (id INTEGER PRIMARY KEY, bill_id INTEGER, description TEXT, house TEXT,
      sittings TEXT);
    INSERT INTO bills_board VALUES (4178, 'Hospice Funding Bill', '2nd reading', 'live', NULL, NULL);
    INSERT INTO brief_log VALUES ('bill-hospice-funding-bill', 'Hospice Funding Bill', '2026-11-16', 'x',
      'pending', 'T1');
    INSERT INTO campaign_performance VALUES (17165, 'Hospices', 100000, 20000, 5000, 4000.5);
    INSERT INTO looker_campaigns VALUES ('EN_GB-2025-11-20-Local-NA-ZRE-17165-Hosp', 100521, 23127, 4823.7, 107.31,
      1191452, '2025-11-20');
    INSERT INTO looker_campaigns VALUES ('EN_GB-2026-03-01-Local-NA-ZRE-18000-Late', 30000, 6000, 10, 1, 50000,
      '2026-03-01');
    INSERT INTO uk_bill_stages VALUES (1, 4178, '2nd reading', 'Commons', '["2026-11-27"]');
    INSERT INTO uk_bill_stages VALUES (2, 4178, '1st reading', 'Commons', '["2026-07-01"]');
    """)
    return conn


class EvaluateTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.tmp = tempfile.mkdtemp()
        self.patch = mock.patch.object(be, "BRIEFS_DIR", self.tmp)
        self.patch.start()
        self.posts = []
        bsu.run(self.conn, "2026-11-16", {}, log=lambda *_: None)   # baseline
        self.conn.execute("UPDATE bills_board SET status = 'closed', closed_note = 'fell'")
        bsu.run(self.conn, "2026-12-07", {}, log=lambda *_: None)   # the close

    def tearDown(self):
        self.patch.stop()

    def cells(self, slug="bill-hospice-funding-bill"):
        with open(os.path.join(self.tmp, slug + "-evaluate.csv"), encoding="utf-8") as h:
            return {r[0]: r[1] for r in csv.reader(h) if r}

    def transport(self, url, payload, headers):
        self.posts.append(payload["data"]["text"])
        return {"data": {"gid": "S"}}

    def test_a_closed_bill_without_a_petition_waits(self):
        closed = be.due(self.conn, "2026-12-07", log=lambda *_: None)
        self.assertEqual(list(closed), ["bill-hospice-funding-bill"])
        self.assertFalse(os.listdir(self.tmp))

    def test_numbers_from_max_first_and_judgement_cells_never(self):
        be.link(self.conn, "bill-hospice-funding-bill", [17165], evaluate_task="https://app.asana.com/0/1/2")
        be.due(self.conn, "2026-12-07", secrets={"asana_pat": "x"}, transport=self.transport, log=lambda *_: None)
        c = self.cells()
        self.assertEqual(c["Total Signatures"], "100000")          # campaign_performance wins
        self.assertEqual(c["Reactivated Members"], "5000")
        self.assertEqual(c["Acquired %"], "20.0%")
        self.assertEqual(c["Number of total emails sent for this campaign"], "1191452")  # Looker only
        self.assertEqual(c["Asana link to the Evaluate task"], "https://app.asana.com/0/1/2")
        for never in ("Did you win the political fight?", "Total € spent", "Cost of the offline actions",
                      "Was it a good decision to run this campaign?", "Moving forward"):
            self.assertEqual(c[never], "[CAMPAIGNER]", never)
        self.assertEqual(c["Emails Bluebook link related to this campaign"], "[CAMPAIGNER]")
        self.assertIn("2026-11-27", c)                              # draft timeline: since the brief
        self.assertNotIn("2026-07-01", c)
        self.assertEqual(len(self.posts), 1)
        be.due(self.conn, "2026-12-14", secrets={"asana_pat": "x"}, transport=self.transport, log=lambda *_: None)
        self.assertEqual(len(self.posts), 1, "comments once")

    def test_incomplete_money_is_left_blank(self):
        self.conn.execute("DELETE FROM campaign_performance")
        be.link(self.conn, "bill-hospice-funding-bill", [18000])
        be.fill(self.conn, "bill-hospice-funding-bill", "2026-12-07", log=lambda *_: None)
        c = self.cells()
        self.assertEqual(c["Total Signatures"], "30000")
        self.assertEqual(c["Total € raised"], "[CAMPAIGNER]")
        with open(os.path.join(self.tmp, "bill-hospice-funding-bill-evaluate.md"), encoding="utf-8") as h:
            self.assertIn("money left blank", h.read())

    def test_petitions_sum_and_the_brief_itself_is_untouched(self):
        be.link(self.conn, "bill-hospice-funding-bill", [17165])
        be.link(self.conn, "bill-hospice-funding-bill", [18000])
        be.fill(self.conn, "bill-hospice-funding-bill", "2026-12-07", log=lambda *_: None)
        self.assertEqual(self.cells()["Total Signatures"], str(100000 + 30000))
        self.assertEqual(sorted(os.listdir(self.tmp)),
                         ["bill-hospice-funding-bill-evaluate.csv", "bill-hospice-funding-bill-evaluate.md"])


if __name__ == "__main__":
    unittest.main()
