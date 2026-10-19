"""The staff site's home page (Christopher, 19 October 2026): the week's
edition as a dashboard, Campaign styling, tools sidebar, UK edition switcher."""

import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import home_page, partner  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "home")


def _edition(week):
    with open(os.path.join(FIX, "edition-{0}.md".format(week)), encoding="utf-8") as handle:
        return handle.read()


class Parse(unittest.TestCase):
    def setUp(self):
        self.doc = home_page.parse(_edition("2026-10-19"))

    def test_header(self):
        self.assertEqual(self.doc["edition"], 10)
        self.assertEqual(self.doc["date"], "Monday 19 October 2026")
        self.assertEqual(len(self.doc["sitting"]), 4)
        self.assertIn("Holyrood in recess until Sun 25 Oct", self.doc["sitting"])

    def test_big_dates(self):
        sec = next(s for s in self.doc["sections"] if s["name"] == "Big dates")
        bigs = home_page.big_dates(sec)
        self.assertEqual(len(bigs), 3)
        self.assertEqual(bigs[1]["when"], "Thursday 22 October")
        self.assertEqual(bigs[1]["where"], "LORDS")
        self.assertIn("puberty blockers", bigs[1]["body"])
        self.assertIn("108 to 357", bigs[1]["context"])

    def test_recorded_votes_keep_the_bill_for_every_vote(self):
        sec = next(s for s in self.doc["sections"] if s["name"] == "Recorded votes")
        found = [v for it in sec["items"] for v in home_page.votes(it)]
        self.assertEqual(len(found), 4)
        am18 = next(v for v in found if v["label"].endswith("Amendment 18"))
        self.assertTrue(am18["label"].startswith("Courts and Tribunals Bill"))
        self.assertEqual((am18["ayes"], am18["noes"], am18["result"]), (89, 312, "rejected"))

    def test_tables(self):
        sec = next(s for s in self.doc["sections"] if s["name"].startswith("This week"))
        self.assertEqual(sec["tables"][0]["head"][:3], ["When", "Where", "What"])
        self.assertGreaterEqual(len(sec["tables"][0]["rows"]), 9)


class Render(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def _page(self, week, counts=None):
        path = home_page.build(self.dir, partner.redact(_edition(week)), counts or {"tracked": 456, "archive": 14}, "Mon 19 Oct 2026")
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    def test_this_weeks_edition(self):
        page = self._page("2026-10-19")
        self.assertNotIn("{{", page)
        self.assertIn("Three big dates this week", page)
        self.assertIn("Edition 10 · Monday 19 October 2026", page)
        for title in ("This week · Mon 19 to Sun 25 October", "Recorded votes", "Bills we track, all legislatures",
                      "Petitions", "Key questions", "Decisions needed", "Further afield", "Government publications",
                      "Parliamentarians on our issues", "Secondary legislation"):
            self.assertIn(title, page, title)
        self.assertIn("Approved by both Houses; made 2026-07-16", page)
        # Further afield follows This week in the main column (Christopher, 19 October 2026).
        self.assertLess(page.index("<h2>This week"), page.index("<h2>Further afield"))
        self.assertLess(page.index("<h2>Further afield"), page.index("<h2>Recorded votes"))
        self.assertIn("Coverage notes", page)
        self.assertNotIn("https://www.gov.uk/guidance/crime-and-policing-act-2026-offences-relating-to-pornography</div>", page)

    def test_sidebar_tools_and_countries(self):
        page = self._page("2026-10-19")
        for href in ("/mp-votes.html", "/5ca.html", "/5ca-sheets.html", "/issues.html", "/petitions.html",
                     "/questions.html", "/bill-timelines.html", "/edition.html", "/archive/", "/tracker/#calendar"):
            self.assertIn('href="{0}"'.format(href), page)
        self.assertIn("United Kingdom", page)
        self.assertIn('class="st live">LIVE', page)
        self.assertIn("Germany", page)
        self.assertIn('class="st plan">PLANNED', page)
        self.assertIn(">456<", page)

    def test_an_older_edition_and_unknown_sections_still_render(self):
        page = self._page("2026-10-12")
        self.assertIn("Top lines", page)
        self.assertIn("Scotland, Wales and Northern Ireland", page)      # no card of its own: shown as written
        self.assertIn("This week in Parliament", page)                   # no big dates in that format

    def test_escaped_and_no_em_dashes(self):
        md = _edition("2026-10-19").replace("## Petitions", "## Odd <script>alert(1)</script> section\n\n- x\n\n## Petitions", 1)
        path = home_page.build(self.dir, md)
        with open(path, encoding="utf-8") as handle:
            page = handle.read()
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertNotIn("—", page)


class HomeOfTheSite(unittest.TestCase):
    def test_the_dashboard_is_the_home_page_when_built(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "tracker"))
        with open(os.path.join(tmp, "tracker", "index.html"), "w") as handle:
            handle.write("tracker")
        home_page.build(tmp, _edition("2026-10-19"))
        partner.build_site(tmp, "2026-10-19", partner.redact(_edition("2026-10-19")), ["2026-10-19", "2026-10-12"])
        with open(os.path.join(tmp, "index.html"), encoding="utf-8") as a, \
                open(os.path.join(tmp, "home.html"), encoding="utf-8") as b:
            self.assertEqual(a.read(), b.read())
        with open(os.path.join(tmp, "archive", "index.html"), encoding="utf-8") as handle:
            archive = handle.read()
        self.assertIn('href="/archive/2026-10-12.html"', archive)
        shutil.rmtree(tmp)

    def test_the_tracker_shares_the_sidebar(self):
        from src import tracker_app
        page = tracker_app.render([], [], {"built": "2026-10-19", "since": None, "areas": [], "countries": []})
        self.assertNotIn("<!--SIDEHEAD-->", page)
        self.assertIn("CitizenGO staff edition", page)
        self.assertIn("United Kingdom", page)


if __name__ == "__main__":
    unittest.main()
