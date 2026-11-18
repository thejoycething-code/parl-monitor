"""The US Congress's Politician Profiles: bills, floor speeches and service
(src/us_politicians.py, 18 November 2026). No network: the US vote page's
store in memory (tests/test_us_votes.py)."""

import datetime
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_politicians as cpol  # noqa: E402
from src import member_service as ms  # noqa: E402
from src import us_politicians as up  # noqa: E402
from tests import test_us_votes as tus  # noqa: E402

TODAY = datetime.date(2026, 11, 18)


def store():
    conn = tus.store()
    conn.execute("UPDATE us_bills SET triage_score = 3 WHERE bill_key = '119/hr/21'")
    conn.execute("INSERT INTO us_bills (bill_key, congress, bill_type, number, title, sponsor, introduced, areas, "
                 "triage_score) VALUES ('119/hr/500', 119, 'hr', 500, 'Tangential AI data bill', 'A1', '2025-04-01', '[7]', 1)")
    conn.execute("INSERT INTO us_bills (bill_key, congress, bill_type, number, title, sponsor, introduced, areas) "
                 "VALUES ('118/hr/7', 118, 'hr', 7, 'Unjudged keyword hit', 'A1', '2023-01-09', '[1]')")
    conn.execute("INSERT INTO us_cosponsors VALUES ('119/hr/21', 'G1', '2025-01-06', NULL, 0)")
    conn.execute("UPDATE us_record_speeches SET triage_score = 2, section = 'house', title = 'HYDE AMENDMENT''S 50TH ANNIVERSARY' "
                 "WHERE speech_key = 'g4/A1'")
    conn.execute("UPDATE us_record_speeches SET triage_score = 1 WHERE speech_key = 'g3/A1'")
    conn.commit()
    return conn


class Events(unittest.TestCase):
    def setUp(self):
        self.got = up.events(store())

    def test_only_the_judges_twos_and_threes(self):
        lines = [r[1] for r in self.got["bill"]["A1"]]
        self.assertEqual(lines, ["Sponsored H.R. 21 · Born-Alive"])         # never a raw keyword hit
        self.assertEqual([r[1] for r in self.got["debate"]["A1"]],
                         ["Spoke in: Hyde Amendment's 50th Anniversary (House floor)"])

    def test_a_bill_read_by_a_human_shows_before_the_judge(self):
        got = up.events(store(), bill_keys={"118/hr/7"})
        self.assertIn("Sponsored H.R. 7 · Unjudged keyword hit", [r[1] for r in got["bill"]["A1"]])

    def test_cosponsors_and_a_withdrawal(self):
        self.assertEqual(self.got["bill"]["S1"][0][1], "Cosponsored H.R. 21 · Born-Alive")
        date, line, url = self.got["bill"]["O1"][0]
        self.assertEqual(date, "2025-02-01")
        self.assertTrue(line.startswith("Withdrew cosponsorship of H.R. 21"), line)
        self.assertEqual(url, "https://www.congress.gov/bill/119th-congress/house-bill/21")

    def test_unshout(self):
        self.assertEqual(up._unshout("CELEBRATING AND DEFENDING LIFE"), "Celebrating and Defending Life")
        self.assertEqual(up._unshout("Dobbs v. Jackson (Executive Session)"), "Dobbs v. Jackson (Executive Session)")


class History(unittest.TestCase):
    def test_spells_in_congress(self):
        conn = store()
        ms.ensure(conn)
        ms.replace(conn, "us", "us-congress-legislators", "2026-11-18", periods=[
            ms.period("S1", "S1", "Senator", "house", "2011-2013", "2011-01-05", "2013-01-03", seat="OK-03"),
            ms.period("S1", "S1", "Senator", "senate", "2013-2019", "2013-01-03", "2019-01-03", seat="OK"),
            ms.period("S1", "S1", "Senator", "senate", "2019-2025", "2019-01-03", "2025-01-03", seat="OK"),
            ms.period("S1", "S1", "Senator", "senate", "2025-2031", "2025-01-03", "2031-01-03", seat="OK"),
        ], spells=[ms.spell("S1", "S1", "Senator", "party", "Republican", None, "2011-01-05", "2031-01-03")])
        h = up.history(conn, TODAY)["S1"]
        self.assertEqual(h["served"], [("2011-01-05", "2013-01-03", "House · Oklahoma, district 3"),
                                       ("2013-01-03", None, "Senate · Oklahoma")])
        self.assertEqual(h["parties"], [("Republican", "2011-01-05", None)])


class Pages(unittest.TestCase):
    def test_the_profile_has_speeches_and_bills_tabs(self):
        site = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, site, True)
        done = cpol.write(site, store(), TODAY, only=("us",))
        self.assertEqual(set(done), {"us/representatives", "us/senators"})
        with open(os.path.join(site, "us", "politicians", "representatives", "A1.html"), encoding="utf-8") as h:
            page = h.read()
        self.assertIn('data-tab="bill"', page)
        self.assertIn("Speeches<em>1</em>", page)
        self.assertIn("Sponsored H.R. 21 · Born-Alive", page)
        self.assertNotIn("Tangential AI data bill", page)
        self.assertNotIn("Unjudged keyword hit", page)
        self.assertNotIn("LONG-EXCERPT-TEXT", page)                    # a line and a link, never the text
        with open(os.path.join(site, "us", "politicians", "senators", "S1.html"), encoding="utf-8") as h:
            senator = h.read()
        # Cosponsorships are on the Bills tab, not the Timeline (the site's size).
        self.assertEqual(senator.count("Cosponsored H.R. 21"), 1)

    def test_other_parliaments_get_no_bills_tab(self):
        from src import politicians as pol
        self.assertIn("bill", pol.OPT_IN_KINDS)
        from tests import test_country_politicians as tcp
        site = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, site, True)
        cpol.write(site, tcp.store(), TODAY, only=("ca",))
        folder = os.path.join(site, "ca", "politicians", "mps")
        page = open(os.path.join(folder, sorted(f for f in os.listdir(folder) if f.endswith(".html"))[0]),
                    encoding="utf-8").read()
        self.assertNotIn('data-tab="bill"', page)


if __name__ == "__main__":
    unittest.main()
