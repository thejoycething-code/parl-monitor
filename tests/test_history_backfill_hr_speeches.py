"""Croatia's earlier transcripts (23 October 2026: Chris, "backfill everyone
back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hr_chamber  # noqa: E402
from src import chamber_store as cs, db  # noqa: E402


class CroatiaSpeechesTests(unittest.TestCase):
    def test_walk_down_below_the_11th_keeps_the_window_and_stops_on_old(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        asked = []
        client = mock.Mock()
        client.get_text.side_effect = lambda url, feed, slug: asked.append(slug) or "page"
        days = iter(["2020-05-01", "2024-06-01"] + ["2009-01-01"] * 50)
        run = mock.Mock(conn=conn, client=client, since="2010-01-01", until="2024-05-21",
                        today="2026-10-23", dry_run=False)
        run.out_of_time.return_value = False
        processed = []
        with mock.patch.object(hr_chamber, "turns_of",
                               side_effect=lambda page: {"turns": [{"date": next(days)}]}), \
                mock.patch.object(hr_chamber, "process",
                                  side_effect=lambda r, t, g, m: processed.append(t)), \
                mock.patch.object(hr_chamber, "roster", return_value={}):
            hr_chamber.speeches(run)
        start = hr_chamber.hph.START - 1
        self.assertEqual(asked[0], "fonogram-{0}".format(start))
        self.assertEqual(processed, [start])            # the 2024-06 one is after --until
        floor = conn.execute("SELECT segments FROM hr_record_reads WHERE doc_id=?",
                             (hr_chamber.TD_FLOOR_DOC,)).fetchone()[0]
        self.assertEqual(floor, start - 41)


if __name__ == "__main__":
    unittest.main()
