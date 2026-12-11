"""Votes of earlier Hungarian terms never take the current term's papers
(11 December 2026: papers are numbered afresh each term)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from src import amendtext_hu, hu_store  # noqa: E402
import hu_rollcalls  # noqa: E402


class PastTerms(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        hu_store.ensure_schema(self.conn)
        self.tax, self.wl = hu_store.load_taxonomy(), hu_store.watchlist()
        self.conn.execute("INSERT INTO hu_papers (paper_key, izon, title, areas, source) VALUES "
                          "('T/229', '229', 'Az abortusz szabályozásáról', '[1]', 'wapi')")

    def vote(self, ts, date, motion, title):
        hu_rollcalls.store_division(self.conn, {
            "ts": ts, "date": date, "time": "10:00", "mode": "Listás", "yes": 1, "no": 2, "abstain": 0,
            "total": 3, "result": "Elfogadva",
            "motions": [{"iromany": motion, "title": title, "outcome": "x"}]},
            self.tax, self.wl, "2026-12-11", source=hu_rollcalls.FELICITAS)

    def row(self, ts):
        return tuple(self.conn.execute("SELECT paper_key, title, areas FROM hu_divisions WHERE "
                                       "vote_ts=?", (ts,)).fetchone())

    def test_a_past_vote_keeps_its_own_title(self):
        self.vote("a", "2006-06-19", "T/229", "Az utakról")
        self.vote("b", "2026-10-01", "T/229", "Más cím")
        hu_rollcalls.link_divisions(self.conn, self.tax, self.wl)
        self.assertEqual(self.row("a"), ("T/229 (38)", "Az utakról", "[]"))
        self.assertEqual(self.row("b")[:2], ("T/229", "Az abortusz szabályozásáról"))

    def test_a_wrong_join_is_undone_and_stays_undone(self):
        self.vote("a", "2006-06-19", "229/4", "x")
        self.vote("c", "2012-06-19", "T/229", "x")
        self.conn.execute("UPDATE hu_divisions SET paper_key='T/229', areas='[1]', "
                          "title='Az abortusz szabályozásáról'")
        self.assertEqual(hu_rollcalls.past_terms(self.conn, self.tax, self.wl), 2)
        self.assertEqual(self.row("a"), (None, None, "[]"))
        self.assertEqual(self.row("c"), ("T/229 (39)", None, "[]"))
        self.assertEqual(hu_rollcalls.past_terms(self.conn, self.tax, self.wl), 0)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM hu_divisions").fetchone()[0], 2)

    def test_the_amendment_is_in_its_terms_folder(self):
        wrong = "https://www.parlament.hu/irom43/01426/01426.pdf"
        self.assertEqual(amendtext_hu.pdf_url(wrong, "1426", "30", "2010-11-29"),
                         "https://www.parlament.hu/irom39/01426/01426-0030.pdf")
        self.assertEqual(amendtext_hu.pdf_url(wrong, "1426", "30", "2026-11-29"),
                         "https://www.parlament.hu/irom43/01426/01426-0030.pdf")


if __name__ == "__main__":
    unittest.main()
