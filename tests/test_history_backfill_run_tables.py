"""Under a history backfill (PM_BACKFILL=1) the weekly steps' run tables are
left alone, as their step heartbeats are (23 October 2026: Chris, "backfill
everyone back to 2010")."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import agenda, db, gov_docs, petitions, regional_agenda, secondary_leg, uk_civic_store  # noqa: E402,E501


class RunTablesTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))

    def count(self, table):
        return self.conn.execute("SELECT COUNT(*) FROM {0}".format(table)).fetchone()[0]

    def calls(self):
        return (("sec_leg_runs", lambda: secondary_leg.record_run(
                    self.conn, "pl", "src", "2026-10-23", 1, 1, 1, "n")),
                ("gov_doc_runs", lambda: gov_docs.record_run(
                    self.conn, "pl", "src", "2026-10-23", 1, 1, 1, "n")),
                ("country_petition_runs", lambda: petitions.record_run(
                    self.conn, "pl", "src", "2026-10-23", 1, 1, 1, "n")),
                ("regional_agenda_runs", lambda: regional_agenda.record_run(
                    self.conn, "pl", "x", "2026-10-23", "ok")),
                ("uk_civic_runs", lambda: uk_civic_store.record_run(
                    self.conn, "src", "2026-10-23", True)))

    def test_skipped_under_the_backfill_and_written_otherwise(self):
        with mock.patch.dict(os.environ, {"PM_BACKFILL": "1"}):
            for table, call in self.calls():
                call()
                self.assertEqual(self.count(table), 0, table)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PM_BACKFILL", None)
            for table, call in self.calls():
                call()
                self.assertEqual(self.count(table), 1, table)

    def test_agenda_too(self):
        src = open(os.path.join(ROOT, "src", "agenda.py"), encoding="utf-8").read()
        self.assertIn('os.environ.get("PM_BACKFILL") == "1"', src)


if __name__ == "__main__":
    unittest.main()
