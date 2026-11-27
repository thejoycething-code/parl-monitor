"""State legislators, a page per state (src/us_state_legislators.py,
19 November 2026). No network: a store in memory."""

import datetime
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src import us_state_legislators as sl  # noqa: E402

TODAY = datetime.date(2026, 11, 19)


def store():
    conn = db.init_db(db.connect(":memory:"))
    for pid, name, party, chamber, district in (("p1", "Ann Ally", "Republican", "upper", "5"),
                                                ("p2", "Bob Other", "Democratic", "lower", "12"),
                                                ("p3", "Cy Quiet", "Republican", "lower", "3")):
        conn.execute("INSERT INTO uss_people (person_id, state, name, party, chamber, district) VALUES (?, 'az', ?, ?, ?, ?)",
                     (pid, name, party, chamber, district))
    for bid, key, ident, title, areas, score in (
            ("b1", "AZ/2026/SB1095", "SB 1095", "gender transition; minors; prohibitions", "[3]", 3),
            ("b2", "AZ/2026/HB9", "HB 9", "tangential data bill", "[7]", 1),
            ("b3", "AZ/2026/HB10", "HB 10", "unjudged keyword hit", "[1]", None),
            ("b4", "AZ/2026/HB11", "HB 11", "watched by hand", "[]", None)):
        conn.execute("INSERT INTO uss_bills (bill_id, bill_key, state, session, identifier, title, url, areas, triage_score) "
                     "VALUES (?, ?, 'az', '2026', ?, ?, ?, ?, ?)", (bid, key, ident, title, "https://example.org/" + bid, areas, score))
    for vid, bid in (("v1", "b1"), ("v2", "b2"), ("v3", "b3")):
        conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, motion, result, chamber) "
                     "VALUES (?, ?, 'az', '2026', '2026-02-23', 'Third reading', 'pass', 'upper')", (vid, bid))
        conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) VALUES (?, 0, 'Ally', 'p1', 'no')", (vid,))
    conn.execute("INSERT INTO uss_sponsors (bill_id, seq, name, person_id, is_primary, classification) VALUES ('b1', 0, 'Other', 'p2', 1, 'primary')")
    conn.execute("INSERT INTO uss_sponsors (bill_id, seq, name, person_id, is_primary, classification) VALUES ('b4', 0, 'Other', 'p2', 0, 'cosponsor')")
    conn.execute("INSERT INTO uss_sponsors (bill_id, seq, name, person_id, is_primary, classification) VALUES ('b3', 0, 'Other', 'p2', 1, 'primary')")
    conn.commit()
    return conn


WATCH = {"AZ/2026/HB11": ([1], "watched")}


class Gather(unittest.TestCase):
    def test_only_judged_or_watched_bills(self):
        got = {p["id"]: p for p in sl.gather(store(), WATCH)["az"]}
        self.assertEqual([(v[1], v[2]["id"]) for v in got["p1"]["votes"]], [("No", "SB 1095")])
        self.assertEqual([(k, b["id"]) for k, b in got["p2"]["bills"]], [("Sponsored", "SB 1095"), ("Cosponsored", "HB 11")])
        self.assertEqual(got["p3"]["votes"] + got["p3"]["bills"], [])


class Pages(unittest.TestCase):
    def test_a_page_per_state_and_the_index(self):
        site = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, site, True)
        done = sl.write(site, store(), TODAY)
        self.assertEqual(done, {"az": 3})
        page = open(os.path.join(site, "us", "state-legislators", "az.html"), encoding="utf-8").read()
        self.assertIn("Ann Ally", page)
        self.assertIn("<b>No</b> on", page)
        self.assertNotIn("with us", page.replace("with-us", ""))     # no verdict on a state vote
        self.assertNotIn("unjudged keyword hit", page)
        self.assertNotIn("tangential data bill", page)
        self.assertIn("<small>(Third reading, pass)</small>", page)
        index = open(os.path.join(site, "us", "state-legislators.html"), encoding="utf-8").read()
        self.assertIn('href="/us/state-legislators/az.html"', index)
        self.assertIn("Wyoming<small>not in the store yet</small>", index)
        self.assertIn("1 of 50 legislatures", index)


class Verdicts(unittest.TestCase):
    def test_a_judged_vote_is_marked_and_counted(self):
        from src import vote_verdicts as vv
        conn = store()
        conn.execute("UPDATE uss_votes SET positions_ok = 1, yes = 0, no = 1")
        vv.ensure_table(conn)
        vv.write_judged(conn, "uss", "v1", "no", "high", 3, "A No kept the ban on gender transition for minors.", TODAY, 1)
        got = {p["id"]: p for p in sl.gather(conn, WATCH)["az"]}
        self.assertEqual((got["p1"]["with"], got["p1"]["against"]), (1, 0))
        self.assertEqual(got["p1"]["votes"][0][6], "with*")
        page = sl.state_page("az", "Arizona", sl.gather(conn, WATCH)["az"], TODAY)
        self.assertIn('<b>No</b> <span class="w">with us*</span> on', page)
        self.assertIn("1 with us · 0 against", page)
        readings = sl.readings_page(conn, TODAY, WATCH)
        self.assertIn("SB 1095", readings)
        self.assertIn("ours: No · automatic, high", readings)
        self.assertIn("A No kept the ban", readings)
        self.assertIn("Code v1", readings)
        self.assertEqual(got["p1"]["places"], {3: ("+", 1, 0, True)})
        self.assertIn("placed: ", page)
        self.assertIn("+*", page)
        site = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, site, True)
        sl.write(site, conn, TODAY)
        csv = open(os.path.join(site, "us", "state-legislators", "az-5ca.csv"), encoding="utf-8").read().splitlines()
        self.assertEqual(csv[0].split(",")[:3], ["state", "chamber", "person_id"])
        self.assertEqual(csv[1].split(",")[-4:], ["+", "1", "0", "yes"])
        self.assertIn("az-5ca.csv", open(os.path.join(site, "us", "state-legislators", "az.html"), encoding="utf-8").read())

    def test_only_judged_bills_reach_the_queue(self):
        from src import vote_verdicts as vv
        conn = store()
        conn.execute("UPDATE uss_votes SET positions_ok = 1, yes = 0, no = 1")
        self.assertEqual([i["row"]["key"] for i in vv.pending(conn, ["uss"])], ["v1"])


class Placement(unittest.TestCase):
    def test_majority_decides_even_split_is_zero_never_double(self):
        self.assertEqual(sl.place({1: [3, 1, False]}), {1: ("+", 3, 1, False)})
        self.assertEqual(sl.place({1: [1, 3, True]}), {1: ("-", 1, 3, True)})
        self.assertEqual(sl.place({1: [2, 2, False]}), {1: ("0", 2, 2, False)})
        self.assertEqual(sl.place({1: [9, 0, False]})[1][0], "+")            # consistent is +, never ++

    def test_one_vote_against_us_on_assisted_suicide_is_minus(self):
        self.assertEqual(sl.place({2: [5, 1, False]})[2][0], "-")

    def test_unjudged_state_bills_with_a_roll_call_are_queued_whenever_they_moved(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import us_triage
        conn = store()
        conn.execute("UPDATE uss_bills SET triage_score = NULL, latest_action_at = '2025-03-01'")
        conn.execute("UPDATE uss_votes SET positions_ok = 1 WHERE vote_id = 'v3'")
        ids = [i.id for i in us_triage.pending(conn) if i.id.startswith("uss_bills:")]
        self.assertEqual(ids, ["uss_bills:b3"])                              # old, but it has a full roll call


if __name__ == "__main__":
    unittest.main()
