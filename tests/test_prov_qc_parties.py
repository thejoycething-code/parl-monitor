"""Quebec's party at the vote in the 39th Legislature, whose record prints none
(prov_qc.fill_elected_parties, config/prov_qc_parties.yaml)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.ingest import prov_qc as qc  # noqa: E402

CHANGES = {"legislature": 39, "changes": [
    {"member": "1", "date": "2011-06-21", "party": "IND"}, {"member": "1", "date": "2012-04-05", "party": "PQ"}],
    "composition": [{"date": "2012-01-01", "IND": 1, "PLQ": 1}, {"date": "2012-08-01", "PQ": 1, "PLQ": 1}]}


class Parties(unittest.TestCase):
    def setUp(self):
        self.conn = c = sqlite3.connect(":memory:")
        c.execute("CREATE TABLE prov_divisions (division_key, prov, legislature, date)")
        c.execute("CREATE TABLE prov_votes (division_key, member_key, party_at_vote)")
        c.execute("CREATE TABLE prov_member_terms (prov, member_key, legislature, party, start, end, source)")
        c.executemany("INSERT INTO prov_member_terms VALUES ('qc',?,39,?,'2008-12-08',?,'depcir')",
                      [("1", "PQ", "2012-09-03"), ("2", "PLQ", "2012-09-03"), ("3", "PLQ", "2010-08-09")])
        days = ("2010-06-01", "2011-06-21", "2011-12-09", "2012-04-05", "2012-06-14")
        c.executemany("INSERT INTO prov_divisions VALUES (?,'qc',39,?)", [(d, d) for d in days])
        c.executemany("INSERT INTO prov_votes VALUES (?,'1',NULL)", [(d,) for d in days])
        c.execute("INSERT INTO prov_votes VALUES ('2010-06-01','2','printed')")

    def stored(self):
        return [p for (p,) in self.conn.execute("SELECT party_at_vote FROM prov_votes ORDER BY rowid")]

    def test_elected_then_changed_and_the_day_itself_left(self):
        self.assertEqual(qc.fill_elected_parties(self.conn, CHANGES), (3, []))
        self.assertEqual(self.stored(), ["PQ", None, "IND", None, "PQ", "printed"])

    def test_nothing_is_written_when_the_members_do_not_add_up(self):
        wrong = dict(CHANGES, composition=[{"date": "2012-08-01", "PQ": 2, "PLQ": 1}])
        n, problems = qc.fill_elected_parties(self.conn, wrong)
        self.assertEqual((n, len(problems)), (0, 1))
        self.assertEqual(self.stored(), [None] * 5 + ["printed"])

    def test_the_reviewed_list_is_whole(self):
        listed = qc.load_party_changes()
        for c in listed["changes"]:
            self.assertTrue(c["quoted"] and c["source"], c)
            self.assertIn(c["party"], {"IND", "ON", "CAQ", "PQ"})
        self.assertEqual(sum(v for k, v in listed["composition"][0].items() if k != "date"), 124)


if __name__ == "__main__":
    unittest.main()
