"""The shared member card (src/member_cards.py, templates/member-card.html) and
the Canadian staff-site parity fixes of 22 October 2026: the vote pages' top
links, the country 5CA matrix's photos, the country home's week and big
dates, and the key-debate-today box. Fixtures only, no network."""
import csv
import datetime
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_pages, country_site, debate_packs, home_page  # noqa: E402
from src import member_cards as mc  # noqa: E402

# templates/eu-votes.html went with the old EU tracker (23 October 2026: Chris, "Remove the partner vote trackers"): the EU
# page is country-votes now.
# (23 October 2026: Chris, 'Move them onto the shared template'): au-, ie-, us- and de-votes
# templates are gone; their pages are the shared template's.
TEMPLATES = ("country-votes",)


def _store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE mi_interests (cc TEXT, source TEXT, member_key TEXT, member_ref TEXT, name TEXT,
            category TEXT, text TEXT, role TEXT, paid TEXT, start TEXT, end TEXT, last_seen TEXT,
            declared TEXT, url TEXT);
        CREATE TABLE mi_groups (cc TEXT, source TEXT, member_key TEXT, member_ref TEXT, name TEXT,
            kind TEXT, group_type TEXT, group_key TEXT, group_name TEXT, role TEXT, start TEXT,
            end TEXT, last_seen TEXT);
    """)
    rows = [("ca", "ca-disclosure", "25524", None, "Pierre Poilievre", "Assets", "a house", None, None,
             None, None, "2026-10-20", None, "https://ethics.example/1"),
            ("ca", "ca-gifts", "25524", None, "Pierre Poilievre", "Gifts", "a gift", None, None,
             None, None, "2026-10-20", None, "https://ethics.example/2"),
            ("ca", "ca-disclosure", None, None, "Unmatched Name", "Assets", "x", None, None,
             None, None, "2026-10-20", None, None)]
    conn.executemany("INSERT INTO mi_interests VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    groups = [("ca", "t", "25524", None, None, "committee", None, "k1", "Finance", None, None, None, "x"),
              ("ca", "t", "25524", None, None, "committee", None, "k2", "Old committee", None, None,
               "2020-01-01", "x"),
              ("ca", "t", "25524", None, None, "cross_party", None, "k3", "Pro-life caucus", None, None,
               None, "x")]
    conn.executemany("INSERT INTO mi_groups VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", groups)
    return conn


class Fields(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.fca = os.path.join(self.tmp, "5ca")
        os.makedirs(self.fca)
        head = ["Decision-Maker", "++", "+", "0", "-", "--", "Evidence items", "Party", "Province"]
        with open(os.path.join(self.fca, "ca-5ca-commons-abortion.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(head)
            w.writerow(["Pierre Poilievre (Conservative) - Battle River", "1", "", "", "", "", "3", "Conservative", "Alberta"])
            w.writerow(["Same Name (Liberal) - A", "", "1", "", "", "", "1", "Liberal", "Ontario"])
            w.writerow(["Same Name (Liberal) - B", "", "", "", "1", "", "1", "Liberal", "Ontario"])
        with open(os.path.join(self.fca, "ca-5ca-senate-abortion.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(head)
            w.writerow(["Harder, Peter (PSG) - Ontario", "", "", "", "", "1", "2", "PSG", "Ontario"])
        self.photos = os.path.join(self.tmp, "photos")
        os.makedirs(self.photos)
        with open(os.path.join(self.photos, "ca.json"), "w", encoding="utf-8") as fh:
            fh.write('{"senator-206019": "member-photos/ca/abc.jpg"}')

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def fields(self, members):
        return mc.fields(_store(), "ca", members, "2026-10-22", fca_dir=self.fca, photo_dir=self.photos,
                         profiles_dir=os.path.join(self.tmp, "none"), photo_fn=False)

    def test_facts_that_exist_and_nothing_else(self):
        got = self.fields([("25524", "Pierre Poilievre"), ("senator-206019", "Harder, Peter"),
                           ("1", "Same Name"), ("2", "Nobody Here")])
        p = got["25524"]
        self.assertEqual(p["int"], [2, "https://ethics.example/2"])
        self.assertEqual(p["com"], ["Finance"])                     # an ended seat is left out
        self.assertEqual(p["grp"], ["Pro-life caucus"])
        self.assertEqual(p["fca"], [["Abortion", "++"]])
        self.assertEqual(p["fcau"], "/ca/5ca.html?chamber=commons")
        self.assertNotIn("ph", p)
        h = got["senator-206019"]
        self.assertEqual(h["ph"], "member-photos/ca/abc.jpg")
        self.assertEqual(h["fca"], [["Abortion", "--"]])
        self.assertEqual(h["fcau"], "/ca/5ca.html?chamber=senate")
        self.assertNotIn("1", got)                                   # a name printed twice: never guessed
        self.assertNotIn("2", got)                                   # no facts: no card entry at all
        self.assertEqual(mc.coverage(got, 4)["fca"], 2)

    def test_photo_function_wins_over_the_manifest(self):
        got = mc.photos("ca", ["a", "b"], self.photos, photo_fn=lambda cc, k: "p/{0}/{1}.jpg".format(cc, k) if k == "a" else None)
        self.assertEqual(got, {"a": "p/ca/a.jpg"})

    def test_fold(self):
        self.assertEqual(mc.fold("Harder, Peter"), mc.fold("Peter HARDER"))
        self.assertEqual(mc.fold("Michèle Audette [DERIVED]"), mc.fold("Michele Audette"))

    def test_no_tables_no_facts(self):
        self.assertEqual(mc.interests(sqlite3.connect(":memory:"), "ca"), {})
        self.assertEqual(mc.groups(sqlite3.connect(":memory:"), "ca", "2026-10-22"), {})


class Component(unittest.TestCase):
    def test_every_vote_page_carries_the_one_card(self):
        for name in TEMPLATES:
            with open(os.path.join(ROOT, "templates", name + ".html"), encoding="utf-8") as fh:
                page = fh.read()
            self.assertEqual(page.count(mc.MARK), 1, name)
            self.assertIn("memberCard(", page, name)
            self.assertNotIn('<div class="mepcard"><h2>', page, name)   # the one-line box is gone
            injected = mc.inject(page)
            self.assertNotIn(mc.MARK, injected)
            self.assertIn("function memberCard(o)", injected)
            self.assertEqual(mc.inject(injected), injected)

    def test_card_classes_are_prefixed_and_nothing_is_hotlinked(self):
        comp = mc.component()
        for cls in re.findall(r'class="([^"$]+)"', comp):
            for c in cls.split():
                self.assertTrue(c.startswith("mc-") or len(c) <= 2, c)
        self.assertNotIn("ourcommons", comp)
        self.assertNotIn("members-api", comp)
        self.assertIn('onerror="this.remove()"', comp)                # initials stay when an image fails

    def test_country_votes_top_links_are_not_the_sidebar_nav(self):
        with open(os.path.join(ROOT, "templates", "country-votes.html"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertNotIn('class="nav"', page)
        self.assertIn('<div class="topnav">', page)


class FiveCAMatrix(unittest.TestCase):
    def test_country_matrix_never_draws_a_uk_portrait(self):
        with open(os.path.join(ROOT, "templates", "fca_matrix.html"), encoding="utf-8") as fh:
            page = fh.read()
        swapped = country_pages._swap(page, country_pages.FCA_SWAPS_MATRIX, "matrix")
        self.assertIn("members-api.parliament.uk", page)            # the UK's own page keeps its photos
        self.assertNotIn("members-api.parliament.uk", swapped)
        self.assertIn('<span class="ph"', swapped)


class HomeWeek(unittest.TestCase):
    def doc(self, when_rows, date="Thursday 22 October 2026"):
        table = {"head": ["When", "Where", "What", "Issue"], "rows": when_rows}
        return {"date": date, "sitting": [], "sections": [
            {"level": 2, "name": "This week · Thu 22 October to Sun 1 November", "intro": [], "items": [],
             "quotes": [], "paras": [], "tables": [table]},
            {"level": 2, "name": "Further afield · Mon 2 November to 27 December", "intro": [], "items": [],
             "quotes": [], "paras": [], "tables": [{"head": table["head"], "rows": [
                 ["Fri 18 Dec", "GOVT", "A consultation closes", "free speech"]]}]}]}

    def test_midweek_home_shows_monday_to_sunday(self):
        doc = country_site.rewindow(self.doc([
            ["Thu 22 Oct", "SENATE", "[S-231](https://x) second reading *Watched: Senate MAID bill.*", "assisted dying"],
            ["Mon 26 Oct", "SENATE", "S-235 committee", "prostitution and trafficking"],
            ["Tue 27 Oct", "SENATE", "Privilege case", "assisted dying"]]), datetime.date(2026, 10, 22))
        names = [s["name"] for s in doc["sections"]]
        self.assertIn("This week · Mon 19 to Sun 25 October", names)
        self.assertIn("Further afield · Mon 26 October to 20 December", names)
        this = next(s for s in doc["sections"] if s["name"].startswith("This week"))
        later = next(s for s in doc["sections"] if s["name"].startswith("Further afield"))
        self.assertEqual([r[0] for r in this["tables"][0]["rows"]], ["Thu 22 Oct · BIG DATE"])
        self.assertEqual([r[0] for r in later["tables"][0]["rows"]], ["Mon 26 Oct", "Tue 27 Oct", "Fri 18 Dec"])
        self.assertEqual(doc["date"], "Monday 19 October 2026")
        bigs = home_page.big_dates(next(s for s in doc["sections"] if s["name"] == "Big dates"))
        self.assertEqual(len(bigs), 1)
        self.assertEqual(bigs[0]["when"], "Thursday 22 October")
        self.assertEqual(bigs[0]["why"], "Watched: Senate MAID bill.")

    def test_weekend_home_shows_the_coming_week(self):
        self.assertEqual(country_site.home_week(datetime.date(2026, 10, 24)), datetime.date(2026, 10, 26))
        self.assertEqual(country_site.home_week(datetime.date(2026, 10, 19)), datetime.date(2026, 10, 19))

    def test_unwatched_rows_make_no_big_date_and_an_edition_with_its_own_keeps_it(self):
        doc = country_site.rewindow(self.doc([["Thu 22 Oct", "SENATE", "S-235", ""]]), datetime.date(2026, 10, 22))
        self.assertFalse([s for s in doc["sections"] if s["name"] == "Big dates"])
        doc = self.doc([["Thu 22 Oct", "SENATE", "x *Watched: y*", ""]])
        doc["sections"].insert(0, {"level": 2, "name": "Big dates", "intro": [], "items": [], "tables": [],
                                   "paras": [], "quotes": [["BIG DATE · **Friday 23 October** · DÁIL", "z"]]})
        doc = country_site.rewindow(doc, datetime.date(2026, 10, 22))
        self.assertEqual(len([s for s in doc["sections"] if s["name"] == "Big dates"]), 1)


class KeyDebateToday(unittest.TestCase):
    def test_country_box_reads_its_own_feed_and_paths(self):
        js = debate_packs.country_sidebar_script("ca")
        self.assertIn("fetch('/ca/debate-today.json'", js)
        self.assertIn('#side a[href="/ca/debate-packs.html"]', js)
        self.assertNotIn("fetch('/debate-today.json'", js)
        self.assertNotIn("/debate-packs/today.html", js)              # no live page for a country
        self.assertIn("Prep pack ready before the debate", js)

    def test_country_packs_library_reads_its_own_feed(self):
        page = country_pages.packs_library("ca", [])
        self.assertIn("fetch('/ca/debate-today.json'", page)
        self.assertNotIn("fetch('/debate-today.json'", page)
        self.assertNotIn("debate-packs/today.html", page)

    def test_sidebar_carries_it_only_with_a_feed(self):
        ed = {"code": "ca", "name": "Canada", "base": "/ca/", "tools": (), "today": True}
        self.assertIn("/ca/debate-today.json", home_page.sidebar("home", {}, None, ed))
        self.assertNotIn("debate-today.json", home_page.sidebar("home", {}, None, dict(ed, today=False)))
        self.assertIn("fetch('/debate-today.json'", home_page.sidebar("home", {}, None, None))


if __name__ == "__main__":
    unittest.main()
