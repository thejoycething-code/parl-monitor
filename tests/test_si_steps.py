"""SI business items: the procedure record behind the tracker's SI status.

The detail record said the CWSA regulations were "awaiting the Lords" in
October 2026; the business items show Lords approval on 13 July and the
instrument made on 16 July. Fixtures are the live payloads of 18 Oct 2026.
"""

import json
import os
import sys
import unittest
import unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.ingest import sis  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "si")


def _load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return json.load(handle)


class DraftAffirmative(unittest.TestCase):
    def setUp(self):
        self.s = sis.summarise_steps(_load("bi-draft-affirmative.json"))

    def test_both_houses_approved_and_made(self):
        self.assertEqual(self.s["approved"], {"Commons": "2026-07-08", "Lords": "2026-07-13"})
        self.assertEqual(self.s["made"], "2026-07-16")
        self.assertEqual(self.s["concluded"], "2026-07-13")

    def test_status_is_not_awaiting_the_lords(self):
        line = sis.status_from_steps("Draft affirmative", self.s, "2026-10-18")
        self.assertEqual(line, "Approved by both Houses; made 2026-07-16")

    def test_committee_reports_kept_with_links(self):
        texts = [c["text"] for c in self.s["committees"]]
        self.assertTrue(any("Joint Committee on Statutory Instruments" in t for t in texts))
        self.assertFalse(any(c["flagged"] for c in self.s["committees"]))
        self.assertTrue(all(c["link"] for c in self.s["committees"]))

    def test_steps_in_date_order(self):
        dates = [r["date"] for r in self.s["steps"]]
        dated = [d for d in dates if d]
        self.assertEqual(dated, sorted(dated))
        self.assertEqual(dates[:len(dated)], dated)     # undated steps sort last

    def test_no_deadline_for_draft_affirmative(self):
        self.assertIsNone(self.s["deadline"])


class MadeNegative(unittest.TestCase):
    def setUp(self):
        self.s = sis.summarise_steps(_load("bi-made-negative.json"))

    def test_objection_period_end_read_not_counted(self):
        self.assertEqual(self.s["deadline"], {"date": "2026-11-23", "kind": "objection"})
        self.assertEqual(self.s["in_force"], "2026-11-05")

    def test_status_while_open_and_after(self):
        self.assertEqual(sis.status_from_steps("Made negative", self.s, "2026-10-18"),
                         "Objection period ends 2026-11-23")
        self.assertEqual(sis.status_from_steps("Made negative", self.s, "2026-11-30"),
                         "Objection period ended 2026-11-23")


class Partial(unittest.TestCase):
    def test_commons_only_approval(self):
        s = sis.summarise_steps([{"itemDate": "2026-07-08T00:00:00", "houses": ["Commons"],
                                  "steps": ["Instrument approved"]}])
        self.assertEqual(sis.status_from_steps("Draft affirmative", s, "2026-10-18"),
                         "Commons approved 2026-07-08; awaiting the Lords")

    def test_empty(self):
        s = sis.summarise_steps([])
        self.assertEqual(sis.status_from_steps("Draft affirmative", s, "2026-10-18"),
                         "Awaiting approval by both Houses")
        self.assertEqual(sis.status_from_steps("Made negative", s, "2026-10-18"),
                         "status not yet recorded")


class RefreshStoredSIs(unittest.TestCase):
    """tools/refresh_si_steps.py: the one-off for a week already pulled."""

    def test_stored_si_is_brought_up_to_date(self):
        import sqlite3
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import refresh_si_steps
        from src import db
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        extra = {"procedure": "Draft affirmative", "status": "Laid 2026-05-20; Commons approved 2026-07-08; awaiting the Lords",
                 "made": None, "text_link": "https://www.legislation.gov.uk/ukdsi/2026/9780348283426"}
        conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, extra) "
                     "VALUES ('si:G6pPGK1m', '2026-10-11', 'si', 'si', 'CWSA regs', ?)", (json.dumps(extra),))
        client = unittest.mock.Mock()
        client.get_json.return_value = _load("bi-draft-affirmative.json")
        done, failed = refresh_si_steps.refresh(conn, client, "2026-10-18", log=lambda *_: None)
        self.assertEqual((done, failed), (1, 0))
        got = json.loads(conn.execute("SELECT extra FROM items").fetchone()[0])
        self.assertEqual(got["status"], "Approved by both Houses; made 2026-07-16")
        self.assertEqual(got["text_link"], extra["text_link"])          # what was there is kept
        self.assertIn("G6pPGK1m/BusinessItems", client.get_json.call_args[0][0])

    def test_a_failed_fetch_leaves_the_item_alone(self):
        import sqlite3
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import refresh_si_steps
        from src import db
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, extra) "
                     "VALUES ('si:X', '2026-10-11', 'si', 'si', 't', '{\"status\": \"old\"}')")
        client = unittest.mock.Mock()
        client.get_json.side_effect = IOError("refused")
        self.assertEqual(refresh_si_steps.refresh(conn, client, "2026-10-18", log=lambda *_: None), (0, 1))
        self.assertEqual(json.loads(conn.execute("SELECT extra FROM items").fetchone()[0]), {"status": "old"})


if __name__ == "__main__":
    unittest.main()
