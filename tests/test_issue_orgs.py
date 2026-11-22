import json
import sqlite3
import unittest

from src import db, issue_orgs, politicians


class IssueOrgs(unittest.TestCase):
    def setUp(self):
        self.orgs = issue_orgs.load()

    def test_sides(self):
        side = {o["name"]: o["side"] for o in self.orgs}
        self.assertEqual(side["Humanists UK"], "other")
        self.assertEqual(side["Right To Life UK"], "ours")

    def test_match_names_and_aliases(self):
        got = issue_orgs.match("Talk hosted by the British Humanist Association and SPUC", self.orgs)
        self.assertIn(("Humanists UK", "other"), got)
        self.assertIn(("SPUC", "ours"), got)

    def test_short_capitals_and_vetoes(self):
        self.assertEqual(issue_orgs.match("We care about this", self.orgs), [])
        self.assertIn(("CARE", "ours"), issue_orgs.match("Researcher funded by CARE", self.orgs))
        self.assertEqual(issue_orgs.match("CARE pension scheme revaluation", self.orgs), [])


class Donations(unittest.TestCase):
    def test_profile_shows_group_donations(self):
        conn = sqlite3.connect(":memory:")
        db.init(conn) if hasattr(db, "init") else conn.executescript(db.SCHEMA)
        conn.execute("INSERT INTO member_interest VALUES (1, 7, 'Commons', "
                     "'Donations and other support (including loans) for activities as an MP', "
                     "'Stonewall - staff support', '2026-10-01', '2026-10-02', ?)",
                     (json.dumps([{"name": "DonorName", "value": "Stonewall Equality Ltd"}]),))
        conn.execute("INSERT INTO member_interest VALUES (2, 7, 'Commons', 'Employment and earnings', "
                     "'Stonewall article fee', '2026-10-01', '2026-10-02', '[]')")
        got = politicians.donations_from_groups(conn)
        self.assertEqual([r[0] for r in got[7]], ["Stonewall"])
        html = politicians._interests_card({"facts": {"int": [2, "u"], "don": got[7]}}, {})
        self.assertIn("From groups on our issues", html)
        self.assertIn("the other side", html)


if __name__ == "__main__":
    unittest.main()
