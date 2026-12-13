"""The Senate's open data files (src/it_senato_dump.py, tools/it_senato_dump.py),
against blocks cut from the 16th legislature's files of
github.com/SenatoDellaRepubblica/OpenData (CC BY 3.0), read on 13 December 2026:
the living wills bill's final vote (16-183-1), a secret ballot on it
(16-179-24), one whose names and totals differ (16-179-42), a vote eight names
short (16-857-11) and a quorum check (16-859-2)."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import it_rollcalls as rc  # noqa: E402
import it_senato_dump as tool  # noqa: E402
from src import db, filter as filt, it_senato_dump as sd  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "it-senato-dump")
PATHS = {p: os.path.join(FIX, p + "-16.zip") for p in sd.PARTS}
VOTE = "http://dati.senato.it/votazione/"


class Reading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta, cls.lists = sd.votes(PATHS["votazioni"])

    def test_a_vote_and_its_names(self):
        m, names = self.meta[VOTE + "16-183-1"], self.lists[VOTE + "16-183-1"]
        self.assertEqual((m["favorevoli"], m["contrari"], m["esito"]), ("150", "123", "approvato"))
        self.assertEqual((len(names["favorevole"]), len(names["contrario"])), (150, 123))
        self.assertTrue(sd.adds_up(m, names))

    def test_a_secret_ballot_is_checked_by_who_voted(self):
        m, names = self.meta[VOTE + "16-179-24"], self.lists[VOTE + "16-179-24"]
        self.assertTrue(sd.secret(m))
        self.assertNotIn("favorevole", names)
        self.assertTrue(sd.adds_up(m, names))

    def test_names_left_out_are_counted(self):
        m, names = self.meta[VOTE + "16-857-11"], self.lists[VOTE + "16-857-11"]
        self.assertFalse(sd.adds_up(m, names))
        self.assertEqual(sd.short_by(m, names), 8)
        m = dict(m, favorevoli="1")    # a list longer than its total is never explained
        self.assertEqual(sd.short_by(m, names), 0)

    def test_senators_have_the_group_of_the_day(self):
        members = rc.parse_senators(sd.senators(PATHS["composizione"], 16))
        self.assertEqual(members["S:1121"]["name"], "Enzo Giorgio Secondo Ghigo")
        self.assertEqual(rc.group_on(members["S:1121"]["groups"], "2009-03-26"), "PdL")

    def test_a_senator_unnamed_in_the_file_is_named_by_another(self):
        rows = {r["s"] for r in sd.senators(PATHS["composizione"], 16)}
        more = {r["s"] for r in sd.senators(PATHS["composizione"], 16, sd_names())}
        self.assertGreater(len(more), len(rows))

    def test_bills_have_their_subjects(self):
        readings, rows, terms = sd.bills(PATHS["ddl"], 16)
        self.assertIn("S.10", readings.values())
        uri = next(u for u, f in readings.items() if f == "S.10")
        self.assertTrue([t for t in terms if t["d"] == uri and t["label"]])

    def test_months_without_a_vote(self):
        sat = [(str(n), "2017-01-{0:02d}".format(n)) for n in range(1, 12)] + [("20", "2017-02-01")]
        self.assertEqual(tool.silent_months(sat, set()), ["2017-01"])
        self.assertEqual(tool.silent_months(sat, {"2017-01"}), [])


def sd_names():
    """A name for every senator the file numbers."""
    class Named(dict):
        def get(self, key, default=None):
            return "Senatore " + key
    return Named({"0": "0"})


class Storing(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO it_members (member_key, chamber, name, grp, groups, first_seen, last_seen) "
                          "VALUES ('S:1121','senato','Enzo Ghigo','NOW',?, '2026-10-01','2026-12-12')",
                          (json.dumps([{"from": "2022-10-13", "to": None, "grp": "NOW"}]),))
        tax = filt.load_taxonomy(rc.taxonomy_path(), country=rc.TAXONOMY_COUNTRY)
        self.run_once = lambda: tool.run(self.conn, 16, PATHS, tax, rc.empty_watchlist(), "2026-12-13",
                                         others=sd_names())
        self.counts = self.run_once()

    def one(self, sql, *args):
        return tuple(self.conn.execute(sql, args).fetchone())

    def test_the_living_wills_vote(self):
        row = self.one("SELECT date, sitting, number, ayes, noes, is_final, positions_source, areas FROM "
                       "it_divisions WHERE division_key='senato-16-183-1'")
        self.assertEqual(row[:7], ("2009-03-26", 183, 1, 150, 123, 1, tool.SOURCE))
        self.assertIn(2, json.loads(row[7]))
        votes = dict(tuple(r) for r in self.conn.execute(
            "SELECT position, COUNT(*) FROM it_votes WHERE division_key='senato-16-183-1' GROUP BY 1"))
        self.assertEqual((votes["aye"], votes["no"]), (150, 123))
        self.assertEqual(self.one("SELECT COUNT(*) FROM it_votes WHERE grp IS NULL"), (0,))

    def test_a_secret_ballot_says_who_voted_never_how(self):
        got = {r[0] for r in self.conn.execute(
            "SELECT DISTINCT position FROM it_votes WHERE division_key='senato-16-179-24'")}
        self.assertIn("secret", got)
        self.assertFalse(got & {"aye", "no", "abstain"})

    def test_names_that_do_not_add_up_are_not_stored(self):
        self.assertEqual(self.one("SELECT positions_source, positions_fetched FROM it_divisions WHERE "
                                  "division_key='senato-16-179-42'"), (tool.UNTRUSTED, 0))
        self.assertEqual(self.one("SELECT COUNT(*) FROM it_votes WHERE division_key='senato-16-179-42'"), (0,))
        self.assertEqual(self.counts["untrusted"], 1)

    def test_a_quorum_check_is_no_vote(self):
        self.assertEqual(self.counts["quorum"], 1)
        self.assertEqual(self.one("SELECT COUNT(*) FROM it_divisions WHERE division_key='senato-16-859-2'"), (0,))

    def test_a_sitting_senator_keeps_their_group_and_date(self):
        name, grp, seen, groups = self.one("SELECT name, grp, last_seen, groups FROM it_members "
                                           "WHERE member_key='S:1121'")
        self.assertEqual((name, grp, seen), ("Enzo Ghigo", "NOW", "2026-12-12"))
        self.assertEqual([s["grp"] for s in json.loads(groups)], ["PdL", "NOW"])
        self.assertEqual(self.one("SELECT COUNT(*) FROM it_members WHERE last_seen > '2013-03-14'"), (1,))

    def test_a_second_run_changes_nothing(self):
        before = [tuple(r) for r in self.conn.execute("SELECT * FROM it_votes ORDER BY 1, 2")]
        self.assertEqual(self.run_once(), self.counts)
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT * FROM it_votes ORDER BY 1, 2")], before)


if __name__ == "__main__":
    unittest.main()
