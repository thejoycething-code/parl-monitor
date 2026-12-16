"""tools/sd_committees.py --backfill: month windows over the Record's committee index."""
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sd_committees as sc  # noqa: E402
from src.ingest.senedd import RecordContribution  # noqa: E402


class MonthWindowTests(unittest.TestCase):
    def test_windows(self):
        self.assertEqual(sc.month_windows("2016-11", "2017-02"),
                         [("2017-02-01", "2017-02-28"), ("2017-01-01", "2017-01-31"),
                          ("2016-12-01", "2016-12-31"), ("2016-11-01", "2016-11-30")])


class BackfillTests(unittest.TestCase):
    def test_reads_each_month_and_stores_matches(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE sd_events (key TEXT PRIMARY KEY, member_id, member_name, dated, heading, "
                     "areas, matched_terms, excerpt, first_seen, last_seen)")
        conn.execute("CREATE TABLE gaps (edition, feed, detail)")
        index = {("2018-01-01", 1): [("111", "Health Committee", "2018-01-10")]}
        contrib = [RecordContribution("c1", 42, "A Member", "Item", "matched text"),
                   RecordContribution("c2", None, "A witness", "Item", "matched text")]
        with mock.patch.object(sc.senedd, "fetch_record_index",
                               lambda client, page, start=None, end=None: index.get((start, page), [])), \
                mock.patch.object(sc.senedd, "fetch_record_meeting", lambda client, mid: ([], contrib)), \
                mock.patch.object(sc.filt, "match_passages", lambda tax, wl, text, title="": ["m"]), \
                mock.patch.object(sc.filt, "aggregate_passages", lambda m: ([1], ["t"], "ex")):
            got = sc.backfill(None, conn, None, None, "2026-12-16", "2018-01", "2018-02", 3600)
        self.assertEqual(got, (1, 1, 0, "2018-01"))
        self.assertEqual(conn.execute("SELECT key, member_id, dated FROM sd_events").fetchall(),
                         [("sdcc111-c1", 42, "2018-01-10")])


if __name__ == "__main__":
    unittest.main()
