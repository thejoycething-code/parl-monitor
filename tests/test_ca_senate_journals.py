"""Senate recorded votes before 2016 from the Journals of the Senate
(tools/ca_senate_journals.py). Fixture: Journals, 41st Parliament 2nd Session,
issue 7 (28 October 2013), as sencanada.ca served it on 15 November 2026:
Senator Fraser's amendment on the Brazeau suspension, negatived 28-63-0."""

import gzip
import importlib.util
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402

spec = importlib.util.spec_from_file_location("ca_senate_journals",
                                              os.path.join(ROOT, "tools", "ca_senate_journals.py"))
sj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sj)

FIX = os.path.join(ROOT, "tests", "fixtures", "ca", "senate_journal_412_007jr_2013-10-28.html.gz")
TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist-ca.yaml"))


def page():
    with gzip.open(FIX, "rt", encoding="utf-8") as fh:
        return fh.read()


SENATORS = [("senator-2773", "Cowan, James S."), ("senator-3568", "Wells, David M."),
            ("senator-235202", "Wells, Kristopher"), ("senator-101", "Tkachuk, David"),
            ("senator-3001", "Stewart Olsen, Carolyn"), ("senator-3002", "Ruth, Nancy"),
            ("senator-3003", "Smith, Larry W."), ("senator-3004", "Smith, David P.")]


def store():
    conn = sqlite3.connect(":memory:")
    db.init_db(conn)
    ca_store.ensure_schema(conn)
    for pid, name in SENATORS:
        conn.execute("INSERT INTO ca_senators (person_id, name) VALUES (?,?)", (pid, name))
    # Kristopher Wells first votes in 2023; David Wells in 2015.
    for key, parl, date in (("senate-45-1-1", 45, "2023-03-01"), ("senate-42-1-1", 42, "2015-12-10")):
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, date) "
                     "VALUES (?,?,?,?,?,?)", (key, "senate", parl, 1, 1, date))
    conn.execute("INSERT INTO ca_votes (division_key, person_id, position) VALUES ('senate-45-1-1','senator-235202','Yea')")
    conn.execute("INSERT INTO ca_votes (division_key, person_id, position) VALUES ('senate-42-1-1','senator-3568','Yea')")
    conn.commit()
    return conn


class Parse(unittest.TestCase):
    def test_the_division_and_its_three_lists(self):
        votes = sj.parse_votes(sj.page_text(page()))
        self.assertEqual(len(votes), 1)
        v = votes[0]
        self.assertEqual((v["yeas"], v["nays"], v["abstentions"]), (28, 63, 0))
        self.assertEqual((len(v["yea"]), len(v["nay"]), len(v["abstain"])), (28, 63, 0))
        self.assertIsNone(v["problem"])
        self.assertEqual(v["result"], "Negatived")
        self.assertIn("Smith (Saurel)", v["nay"])
        self.assertIn("Nancy Ruth", v["nay"])
        self.assertIn("Fortin-Duplessis", v["nay"])
        self.assertIn("Internal Economy, Budgets and Administration", v["lead"])

    def test_the_next_sitting(self):
        self.assertEqual(sj.next_day(page(), "412"), "008jr_2013-10-29")
        self.assertIsNone(sj.next_day(page(), "411"))

    def test_a_short_list_is_a_problem(self):
        text = ("The motion was adopted on the following vote: YEAS The Honourable Senators "
                "Cowan, Tkachuk—3 NAYS The Honourable Senators Nil ABSTENTIONS The Honourable Senators Nil ")
        v = sj.parse_votes(text)[0]
        self.assertEqual(v["problem"], "Yea: 2 name(s) read, 3 printed")
        self.assertEqual(v["result"], "Adopted")


class Names(unittest.TestCase):
    def setUp(self):
        self.roster = sj.Roster.from_conn(store())

    def test_surnames_and_two_word_names(self):
        self.assertEqual(self.roster.resolve("Cowan")[0], "senator-2773")
        self.assertEqual(self.roster.resolve("Stewart Olsen")[0], "senator-3001")
        self.assertEqual(self.roster.resolve("Nancy Ruth")[0], "senator-3002")

    def test_a_senator_appointed_after_2016_is_no_candidate(self):
        self.assertEqual(self.roster.resolve("Wells")[0], "senator-3568")

    def test_a_senator_gone_before_2016_keeps_the_journal_name(self):
        pid, how = self.roster.resolve("LeBreton")
        self.assertIsNone(pid)
        rows, note = sj.positions({"yea": ["LeBreton"], "nay": ["Smith (Saurel)"], "abstain": []}, self.roster)
        self.assertEqual(rows[0][0], "senator-j-lebreton")
        self.assertEqual(rows[1][0], "senator-j-smith-saurel")     # two Smiths: never guessed
        self.assertIn("LeBreton", note)


class Pull(unittest.TestCase):
    def test_walks_from_issue_one_and_stores(self):
        day = page()
        urls = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                urls.append(url)
                if "001jr_2013-10-16" in url:
                    return day.replace("007jr_2013-10-28", "x").replace("008jr_2013-10-29", "007jr_2013-10-28")
                if "007jr_2013-10-28" in url:
                    return day.replace("008jr_2013-10-29", "000jr_none")
                raise FetchError("404")

        conn = store()
        days, divs, ours, gaps = sj.pull(conn, Client(), "2026-11-15", "41-2", tax=TAX, wl=WL,
                                         log=lambda *a: None)
        self.assertEqual((days, divs), (2, 2))
        self.assertTrue(urls[0].endswith("/412/journals/001jr_2013-10-16-e"))
        row = conn.execute("SELECT chamber, yeas, nays, result, source FROM ca_divisions "
                           "WHERE division_key='senate-41-2-j007-1'").fetchone()
        self.assertEqual(row, ("senate", 28, 63, "Negatived", "senate-journals"))


if __name__ == "__main__":
    unittest.main()
