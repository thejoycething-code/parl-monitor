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


    def test_a_named_top_walks_the_low_block_with_a_floor_of_its_own(self):
        # 15 December 2026: the 6th and 7th Sabor's transcripts are ids ~3,000 to 15,660.
        conn = db.init_db(sqlite3.connect(":memory:"))
        asked = []
        client = mock.Mock()
        client.get_text.side_effect = lambda url, feed, slug: asked.append(slug) or "page"
        days = iter(["2015-09-23"] + ["2009-06-01"] * 50)
        run = mock.Mock(conn=conn, client=client, since="2010-01-01", until="2015-12-27",
                        today="2026-12-15", dry_run=False)
        run.out_of_time.return_value = False
        processed = []
        with mock.patch.dict(os.environ, {"HR_TD_TOP": "15660"}), \
                mock.patch.object(hr_chamber, "turns_of",
                                  side_effect=lambda page: {"turns": [{"date": next(days)}]}), \
                mock.patch.object(hr_chamber, "process",
                                  side_effect=lambda r, t, g, m: processed.append(t)), \
                mock.patch.object(hr_chamber, "roster", return_value={}):
            hr_chamber.speeches(run)
        self.assertEqual(asked[0], "fonogram-15660")
        self.assertEqual(processed, [15660])
        self.assertEqual(conn.execute("SELECT segments FROM hr_record_reads WHERE doc_id=?",
                                      ("fonogrami-floor-v2-from-15660",)).fetchone()[0], 15660 - 40)
        self.assertIsNone(conn.execute("SELECT 1 FROM hr_record_reads WHERE doc_id=?",
                                       (hr_chamber.TD_FLOOR_DOC,)).fetchone())

    def test_the_sitting_sabors_known_but_unread_transcripts_are_read(self):
        # 14 December 2026: 901 of the 11th's transcripts were known (party history)
        # and never read for speeches.
        conn = db.init_db(sqlite3.connect(":memory:"))
        start = hr_chamber.hph.START
        conn.execute("CREATE TABLE IF NOT EXISTS hr_transcripts (tdrid INTEGER PRIMARY KEY, "
                     "saziv TEXT, session_no TEXT, title TEXT, first_date TEXT, last_date TEXT, "
                     "speakers INTEGER, read_at TEXT)")
        for t, last in ((start, "2024-05-22"), (start + 1, "2025-03-01"), (start + 2, "2025-04-01"),
                        (start + 3, "2026-11-01")):
            conn.execute("INSERT INTO hr_transcripts (tdrid, saziv, last_date) VALUES (?,?,?)",
                         (t, "XI", last))
        cs.mark_read(conn, "hr", "tdrid-{0}".format(start + 2), "speeches", "2026-12-01", None,
                     1, 0, 0, "2026-12-01")
        client = mock.Mock()
        client.get_text.side_effect = lambda url, feed, slug: "page"
        run = mock.Mock(conn=conn, client=client, since="2024-05-22", until="2026-09-30",
                        today="2026-12-14", dry_run=False)
        run.out_of_time.return_value = False
        processed = []
        with mock.patch.object(hr_chamber, "turns_of",
                               side_effect=lambda page: {"turns": [{"date": "2025-01-01"}]}), \
                mock.patch.object(hr_chamber, "process",
                                  side_effect=lambda r, t, g, m: processed.append(t)), \
                mock.patch.object(hr_chamber, "roster", return_value={}):
            hr_chamber.speeches(run)
        self.assertEqual(processed, [start + 1, start])  # read one skipped, November's after --until

    def test_tenth_sabor_page_as_e_doc_sends_it_parses(self):
        # 8 December 2026: e-Doc sends the page gzipped, unlabelled; once
        # unpacked, the 10th Sabor's layout is the 11th's.
        import gzip
        from src import http
        with open(os.path.join(ROOT, "tests", "fixtures", "hr",
                               "fonogram-2016000-saziv-x.html.gz"), "rb") as fh:
            sent = gzip.compress(gzip.decompress(fh.read()))
        page = http._maybe_gunzip(sent, {"Content-Type": "text/html; charset=utf-8"})
        got = hr_chamber.turns_of(page.decode("utf-8"))
        self.assertEqual((got["saziv"], got["session_no"]), ("X", "13"))
        self.assertGreater(len(got["turns"]), 50)
        self.assertEqual(got["turns"][0]["date"], "2022-12-06")
        self.assertEqual(got["turns"][0]["speaker"], "Glasovac, Sabina")

if __name__ == "__main__":
    unittest.main()
