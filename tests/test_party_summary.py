import sqlite3
import unittest

from src import party_summary as ps


class OverviewTests(unittest.TestCase):
    def test_counts_by_party_and_merges_labour_co_op(self):
        rows = [{"member_id": 1, "column": "++", "comments": ""},
                {"member_id": 2, "column": "--", "comments": "LEADING OPPONENT: 3 ..."},
                {"member_id": 3, "column": "0", "comments": ""}]
        over = ps.overview(rows, {1: "Conservative", 2: "Labour (Co-op)", 3: "Labour"})
        lab = next(d for d in over if d["party"] == "Labour")
        self.assertEqual((lab["n"], lab["--"], lab["0"], lab["opponents"], lab["against_pct"]),
                         (2, 1, 1, 1, 50))
        self.assertEqual(over[0]["party"], "Labour")


class HistoryTests(unittest.TestCase):
    def test_party_at_the_date_of_the_vote(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            "CREATE TABLE member_party (member_id, party, started, ended);"
            "CREATE TABLE members (id, party);"
            "CREATE TABLE mp_events (member_id, date, ref, areas, kind);"
            "CREATE TABLE stance (ref, stance);")
        conn.executemany("INSERT INTO member_party VALUES (?,?,?,?)",
                         [(1, "Conservative", "2010-01-01", "2019-12-01"), (1, "Reform UK", "2019-12-02", None)])
        conn.execute("INSERT INTO members VALUES (1, 'Reform UK')")
        conn.executemany("INSERT INTO mp_events VALUES (?,?,?,?, 'vote')",
                         [(1, "2017-03-01", "div:c1:aye", "[1]"), (1, "2025-06-17", "div:c2:no", "[1]"),
                          (1, "2025-06-17", "div:l3:no", "[1]"), (1, "2025-06-18", "div:c4:no", "[2]")])
        conn.executemany("INSERT INTO stance VALUES (?,?)",
                         [("div:c1:aye", 2), ("div:c2:no", -2), ("div:l3:no", 2), ("div:c4:no", 2)])
        hist = ps.history(conn, 1)
        self.assertEqual(hist, {"Conservative": {"2017": [1, 0]}, "Reform UK": {"2025": [0, 1]}})
        page = ps.markdown("Abortion", [], hist, min_votes=1)
        self.assertIn("| Conservative | 100% (1/1) |  |", page)


if __name__ == "__main__":
    unittest.main()
