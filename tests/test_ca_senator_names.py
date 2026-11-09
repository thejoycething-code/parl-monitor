"""Senators' names as the Senate shows them (22 October 2026).

The Senate prints 'Simons, Paula' on its vote pages and senator list, and
ca_senators.name keeps that form: the profile files are named from it and
the 5CA sheets and member cards match on it. The pages show 'Paula Simons',
and 'The Honourable Paula Simons' where the UK card prints a title. Display
only: no profile file, key or stored name changes.
"""

import csv
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_pages, country_votes as cv, member_profiles as mp  # noqa: E402
from src.editions import ca as ed_ca  # noqa: E402


def _store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE ca_members (person_id TEXT, name TEXT, party TEXT, constituency TEXT,
            province TEXT, sitting INTEGER);
        CREATE TABLE ca_senators (person_id TEXT, name TEXT, affiliation TEXT, province TEXT,
            first_seen TEXT, last_seen TEXT);
        CREATE TABLE ca_votes (division_key TEXT, person_id TEXT, party TEXT, position TEXT);
    """)
    conn.execute("INSERT INTO ca_members VALUES ('25524', 'Pierre Poilievre', 'Conservative', "
                 "'Battle River--Crowfoot', 'Alberta', 1)")
    conn.execute("INSERT INTO ca_senators VALUES ('senator-217516', 'Simons, Paula', 'ISG', 'Alberta', "
                 "'2026-01-01', '2026-10-20')")
    conn.executemany("INSERT INTO ca_votes VALUES (?,?,?,?)", [
        ("s-1", "senator-217516", "ISG", "Yea"), ("s-1", "25524", "Conservative", "Nay")])
    return conn


class SenatorDisplay(unittest.TestCase):
    def test_surname_first_becomes_given_first(self):
        self.assertEqual(mp.senator_display("Simons, Paula"), "Paula Simons")
        self.assertEqual(mp.senator_display("Martin,  Yonah"), "Yonah Martin")
        self.assertEqual(mp.senator_display("Paula Simons"), "Paula Simons")
        self.assertEqual(mp.senator_display("Odd, Name, Here"), "Odd, Name, Here")

    def test_roster_shows_and_styles_senators_and_keeps_the_stored_name(self):
        ros = mp.roster(_store(), mp.SPECS["ca"])
        s = ros.by_key["senator-217516"]
        self.assertEqual(s.name, "Simons, Paula")            # stored, keyed and filed by
        self.assertEqual(s.shown, "Paula Simons")
        self.assertEqual(s.styled, "The Honourable Paula Simons")
        self.assertEqual(mp.filename(s), mp.filename(mp.Member("senator-217516", "Simons, Paula")))
        mpp = ros.by_key["25524"]
        self.assertEqual((mpp.shown, mpp.styled), ("Pierre Poilievre", "Pierre Poilievre"))

    def test_profile_heading_carries_the_style(self):
        import inspect
        src = inspect.getsource(mp.render_member)
        self.assertIn('out = ["# {0}".format(md(m.styled)), ""]', src)

    def test_vote_card_style_and_card_match_on_the_stored_name(self):
        ros = mp.roster(_store(), mp.SPECS["ca"])
        seen = {}

        def fields(conn, cc, members, today):
            seen.update(dict(members))
            return {}
        from src import member_cards
        real = member_cards.fields
        member_cards.fields = fields
        try:
            got = cv._cards(_store(), "ca", ["senator-217516", "25524"],
                            [ros.by_key["senator-217516"], ros.by_key["25524"]], "2026-10-22")
        finally:
            member_cards.fields = real
        self.assertEqual(seen["senator-217516"], "Simons, Paula")
        self.assertEqual(got["0"]["st"], "The Honourable")
        self.assertNotIn("st", got.get("1", {}))
        # Each card also opens the member's Politician Profile (9 November 2026).
        self.assertEqual(got["0"]["pf"], "/ca/politicians/senators/senator-217516.html")

    def test_card_template_prints_the_style(self):
        with open(os.path.join(ROOT, "templates", "member-card.html"), encoding="utf-8") as fh:
            self.assertIn('${o.style ? e(o.style) + " " : ""}${e(o.name)}', fh.read())
        with open(os.path.join(ROOT, "templates", "country-votes.html"), encoding="utf-8") as fh:
            self.assertIn("style: c.st", fh.read())

    def test_edition_positions_show_given_first(self):
        names = sorted(n for n, _p, _v in ed_ca.positions(_store(), "s-1"))
        self.assertEqual(names, ["Paula Simons", "Pierre Poilievre"])


class SenateSheetPages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        head = ["Decision-Maker", "++", "+", "0", "-", "--", "Evidence items", "Party", "Province"]
        with open(os.path.join(self.tmp, "ca-5ca-senate-abortion.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(head)
            w.writerow(["Simons, Paula (ISG) - Alberta", "", "", "1", "", "", "6", "ISG", "Alberta"])

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_sheet_pages_show_given_first(self):
        labels = {3: "Abortion"}
        chambers = country_pages.fiveca_sheets("ca", labels, directory=self.tmp)
        rows = [r for c in chambers for rs in c["rows"].values() for r in rs]
        self.assertEqual([r["name"] for r in rows], ["Paula Simons"])
        self.assertEqual(rows[0]["who"], "Simons, Paula (ISG) - Alberta")   # the sheet is unchanged


if __name__ == "__main__":
    unittest.main()
