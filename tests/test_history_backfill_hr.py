"""Croatia for the history backfill (23 October 2026: Chris, "backfill
everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hr_chamber  # noqa: E402
import hr_rollcalls  # noqa: E402
from src import chamber_store as cs, db  # noqa: E402


class CroatiaTests(unittest.TestCase):
    def test_saziv_nodes_back_to_the_6th(self):
        self.assertEqual({n: hr_rollcalls.SAZIV_NODE[n] for n in (6, 7, 8, 9)},
                         {6: 164, 7: 166, 8: 168, 9: 170})

    def test_the_questions_walk_resumes_below_its_floor(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        cs.mark_read(conn, "hr", hr_chamber.Q_FLOOR_DOC, "questions", "2026-10-23", None, 5000,
                     0, 0, "2026-10-23")
        asked = []

        def get_text(url, feed, slug):
            asked.append(slug)
            return '<a href="ZastupnickoPitanjeKarticaView.aspx?id=9000">x</a>' if slug == "pitanja" else "card"

        # A block of 2000-2001 cards among the 2020 ids (14 December 2026)
        # no longer ends the walk; only Q_OLD_STREAK_HISTORY old in a row does.
        dates = iter(["2015-01-01"] * 3 + ["2001-01-01"] * 30 + ["2015-01-01"] * 2
                     + ["2009-01-01"] * 40)
        client = mock.Mock(get_text=get_text)
        run = mock.Mock(conn=conn, client=client, since="2010-01-01", until="2024-05-15",
                        today="2026-10-23", dry_run=False, taxes=[])
        run.out_of_time.return_value = False
        with mock.patch.object(hr_chamber, "Q_OLD_STREAK_HISTORY", 40), \
                mock.patch.object(hr_chamber, "parse_question",
                               side_effect=lambda page, qid: {"date": next(dates), "title": "t"}), \
                mock.patch.object(hr_chamber.cs, "classify_question", return_value=None):
            hr_chamber.questions(run)
        self.assertEqual(asked[1], "pitanje-4999")
        floor = conn.execute("SELECT segments FROM hr_record_reads WHERE doc_id=?",
                             (hr_chamber.Q_FLOOR_DOC,)).fetchone()[0]
        self.assertEqual(floor, 4999 - 74)          # 3 + 30 old + 2, then 40 old in a row
        self.assertFalse(run.stopped is True)

    def test_a_second_window_keeps_a_floor_of_its_own(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        cs.mark_read(conn, "hr", hr_chamber.Q_FLOOR_DOC, "questions", "2026-10-23", None, 5000,
                     0, 0, "2026-10-23")
        asked = []

        def get_text(url, feed, slug):
            asked.append(slug)
            return '<a href="ZastupnickoPitanjeKarticaView.aspx?id=9000">x</a>' if slug == "pitanja" else "card"

        run = mock.Mock(conn=conn, client=mock.Mock(get_text=get_text), since="2024-05-15",
                        until="2026-10-01", today="2026-12-14", dry_run=False, taxes=[],
                        stopped=False)
        run.out_of_time.return_value = False
        with mock.patch.dict(os.environ, {"HR_Q_FLOOR": "pitanja-floor-sabor-11"}), \
                mock.patch.object(hr_chamber, "Q_MAX_BACKFILL", 10), \
                mock.patch.object(hr_chamber, "parse_question",
                                  side_effect=lambda page, qid: {"date": "2025-01-01", "title": "t"}), \
                mock.patch.object(hr_chamber.cs, "classify_question", return_value=None):
            hr_chamber.questions(run)
        self.assertEqual(asked[1], "pitanje-9015")  # from the top, not below 5000
        floor = conn.execute("SELECT segments FROM hr_record_reads WHERE doc_id=?",
                             ("pitanja-floor-sabor-11",)).fetchone()[0]
        self.assertEqual(floor, 9006)
        self.assertTrue(run.stopped)                # capped: partial, the rest next run


if __name__ == "__main__":
    unittest.main()
