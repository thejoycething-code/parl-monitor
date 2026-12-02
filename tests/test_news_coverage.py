"""News coverage per board bill: ID-keyed aliases, strict matching, honest signals."""

import datetime
import gzip
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import news_coverage as coverage

TODAY = datetime.date(2026, 12, 2)


def art(headline, day, outlet="Outlet A", summary=""):
    return {"headline": headline, "url": "https://x/%s/%s" % (outlet, headline),
            "outlet": outlet, "published": day, "summary": summary, "source": "briefing"}


def board(rows):
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE bills_board (bill_id INTEGER PRIMARY KEY, title TEXT, sponsor TEXT,"
                 " house TEXT, stage TEXT, next_key_date TEXT, what_next TEXT, areas TEXT,"
                 " status TEXT, closed_note TEXT, closed_edition TEXT, session_ids TEXT,"
                 " last_update TEXT, board_snapshot TEXT)")
    for r in rows:
        conn.execute("INSERT INTO bills_board (bill_id, title, stage, next_key_date, status,"
                     " last_update) VALUES (?,?,?,?,?,?)", r)
    return conn


class AliasTest(unittest.TestCase):
    def test_shared_titles_give_no_alias(self):
        got = coverage.bill_aliases({4157: "Terminally Ill Adults (End of Life) Bill",
                                     3774: "Terminally Ill Adults (End of Life) Bill"})
        self.assertNotIn(3774, got)
        self.assertEqual(got[4157], ["leadbeater bill"])     # the hand alias survives

    def test_policy_area_is_not_an_alias(self):
        self.assertEqual(coverage.title_aliases("Immigration and Asylum Bill"),
                         {"Immigration and Asylum Bill"})

    def test_bracketed_title_gives_a_short_form(self):
        self.assertIn("Complications from Abortions",
                      coverage.title_aliases("Complications from Abortions (Annual Report) Bill [HL]"))

    def test_gdelt_query_uses_full_titles_and_uk_outlets(self):
        q = coverage.gdelt_query(["immigration and asylum bill", "something else"])
        self.assertEqual(q, '"immigration and asylum bill" sourcecountry:UK')
        self.assertEqual(coverage.gdelt_query(["no bill word here"]), "")


class MatchTest(unittest.TestCase):
    aliases = {4124: ["health bill"], 4254: ["immigration and asylum bill"]}

    def test_whole_phrase_only(self):
        hits = coverage.match([art("Mental Health Billing reform", "2026-11-30")], self.aliases)
        self.assertEqual(dict(hits), {})

    def test_short_title_needs_parliamentary_context(self):
        us = art("Senate health bill stalls in Texas", "2026-11-30")
        uk = art("MPs debate the Health Bill at report stage", "2026-11-30")
        hits = coverage.match([us, uk], self.aliases)
        self.assertEqual([a["headline"] for a in hits[4124]], [uk["headline"]])

    def test_long_title_needs_no_context(self):
        hits = coverage.match([art("What the Immigration and Asylum Bill means", "2026-11-30")],
                              self.aliases)
        self.assertEqual(len(hits[4254]), 1)

    def test_gdelt_articles_keep_their_bill(self):
        hits = coverage.match([dict(art("Unrelated headline", "2026-11-30"), bill_id=4254)],
                              self.aliases)
        self.assertEqual(len(hits[4254]), 1)


class SignalTest(unittest.TestCase):
    def rows(self, articles):
        conn = board([(1, "Quiet Measures Bill", "2nd reading", "2026-12-09", "live", "2026-11-01"),
                      (2, "Loud Reform Bill", "Committee", "2027-01-10", "live", "2026-10-01")])
        return {r["bill_id"]: r for r in coverage.run(conn, articles, today=TODAY)["bills"]}

    def test_moving_in_silence(self):
        rows = self.rows([art("MPs clash over Loud Reform Bill", "2026-12-01"),
                          art("Quiet Measures Bill noted by minister", "2026-09-01")])
        self.assertIn("moving in silence", rows[1]["signals"])
        self.assertNotIn("moving in silence", rows[2]["signals"])

    def test_a_failed_source_downgrades_silence(self):
        conn = board([(1, "Quiet Measures Bill", "2nd reading", "2026-12-09", "live", "2026-11-01")])
        arts = [art("MPs and Loud Reform Bill", "2026-12-01")]
        rows = coverage.run(conn, arts, today=TODAY, gaps=[1])["bills"]
        self.assertEqual(rows[0]["signals"], ["silence unconfirmed (a source failed)"])

    def test_stale_archive_never_claims_silence(self):
        rows = self.rows([art("Quiet Measures Bill noted by minister", "2026-09-01")])
        self.assertEqual(rows[1]["signals"], ["one-day story"])

    def test_breaking_through(self):
        arts = [art("MPs clash over Loud Reform Bill", "2026-12-0%d" % d, outlet="O%d" % d) for d in (1, 2)]
        arts.append(art("Loud Reform Bill: what peers said", "2026-10-01", outlet="Old"))
        rows = self.rows(arts)
        self.assertIn("breaking through", rows[2]["signals"])
        self.assertEqual((rows[2]["outlets"], rows[2]["days_covered"]), (3, 3))


class SweepTest(unittest.TestCase):
    def test_load_sweeps_dedupes_urls_across_days(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        item = {"headline": "H", "url": "https://u/1", "outlet": "O",
                "published": "2026-10-01T06:00:00+00:00", "summary": "S"}
        for day in ("20261001", "20261002"):
            os.makedirs(os.path.join(root, "archive", day))
            with gzip.open(os.path.join(root, "archive", day, "sweep.json.gz"), "wt") as fh:
                json.dump({"items": [item]}, fh)
        own = dict(item, url="https://u/2", outlet="Bills from current Parliamentary Session")
        with gzip.open(os.path.join(root, "archive", "20261002", "sweep.json.gz"), "wt") as fh:
            json.dump({"items": [item, own]}, fh)
        got = coverage.load_sweeps(root)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["published"], "2026-10-01")
        self.assertEqual(coverage.briefing_root(root), root)

    def test_markdown_discloses_a_stale_archive(self):
        conn = board([(1, "Quiet Measures Bill", "2nd reading", "2026-12-09", "live", "2026-11-01")])
        md = coverage.to_markdown(coverage.run(conn, [art("x", "2026-09-01")], today=TODAY))
        self.assertIn("silence is not measured", md)
        self.assertNotIn("—", md)


if __name__ == "__main__":
    unittest.main()
