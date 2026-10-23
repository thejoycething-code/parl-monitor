"""The European Parliament's member profiles (src/member_profiles.py, Spec
"eu", 21 October 2026), their staff-site pages (src/country_pages.py) and
the US profiles' caucus and committee seats (src/us_profiles.member_groups),
on small stores built here. No network."""
import csv
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, noise  # noqa: E402
from src import member_intel as mi  # noqa: E402
from src import member_profiles as mp  # noqa: E402
from src import member_service as ms  # noqa: E402
from src import us_profiles  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402

TODAY = "2026-10-21"


def eu_store():
    conn = db.init_db(db.connect(":memory:"))
    for col in ("country", "group_label", "group_org", "email"):
        if col not in [c[1] for c in conn.execute("PRAGMA table_info(eu_meps)")]:
            conn.execute("ALTER TABLE eu_meps ADD COLUMN {0} TEXT".format(col))
    ms.ensure(conn)
    mi.ensure(conn)
    conn.execute(vv.SCHEMA_SQL)
    conn.executemany(
        "INSERT INTO eu_meps (person_id, name, country, group_label, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?)",
        [("1", "Christine ANDERSON", "Germany", "Europe of Sovereign Nations Group", TODAY, TODAY),
         ("2", "Jan KOWALSKI", "Poland", "European Conservatives and Reformists Group", TODAY,
          TODAY),
         ("3", "Anne LEFT", "France", "Renew Europe Group", TODAY, TODAY)])
    conn.executemany(
        "INSERT INTO eu_divisions (vote_id, date, label, favor, against, abstention, areas, tier, "
        "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
        [("MTG-PL-2026-07-08-DEC-1", "2026-07-08", "Cyprus 1974 resolution - Am 1/11", 300, 250,
          20, "[1]", 1, TODAY, TODAY),
         ("MTG-PL-2026-07-08-DEC-2", "2026-07-08", "Roads and bridges", 500, 50, 10, "[]", None,
          TODAY, TODAY)])
    conn.executemany("INSERT INTO eu_votes (vote_id, person_id, position) VALUES (?,?,?)",
                     [("MTG-PL-2026-07-08-DEC-1", "1", "favor"),
                      ("MTG-PL-2026-07-08-DEC-1", "2", "against"),
                      ("MTG-PL-2026-07-08-DEC-2", "1", "favor"),
                      ("MTG-PL-2026-07-08-DEC-2", "3", "favor")])
    # Service: 1 and 2 sit (an open term-10 seat), 3 left.
    ms.replace(conn, "eu", "eu-ep-meps", TODAY, periods=[
        ms.period("1", "1", "Christine ANDERSON", "EP", "10", "2024-07-16", None, "day"),
        ms.period("1", "1", "Christine ANDERSON", "EP", "9", "2019-07-02", "2024-07-15", "day"),
        ms.period("2", "2", "Jan KOWALSKI", "EP", "10", "2024-07-16", None, "day"),
        ms.period("3", "3", "Anne LEFT", "EP", "10", "2024-07-16", "2025-12-31", "day")],
        spells=[ms.spell("1", "1", "Christine ANDERSON", "group", "ESN", "org/7038",
                         "2024-07-16", None),
                ms.spell("1", "1", "Christine ANDERSON", "party",
                         "Alternative für Deutschland (AfD)", "org/6900", "2024-07-16", None),
                ms.spell("2", "2", "Jan KOWALSKI", "group", "ID", "org/7000", "2024-07-16",
                         "2026-08-31"),
                ms.spell("2", "2", "Jan KOWALSKI", "group", "ECR", "org/7001", "2026-09-01",
                         None)],
        covers="every European Parliament term of each MEP")
    conn.execute("INSERT INTO eu_pqs (identifier, date, title, asker, areas, tier, first_seen, "
                 "last_seen) VALUES (?,?,?,?,?,?,?,?)",
                 ("E-10-2026-000123", "2026-09-01", "Funding of abortion abroad", "2", "[1]", 1,
                  TODAY, TODAY))
    conn.execute("INSERT INTO mi_interests (cc, source, member_key, member_ref, name, category, "
                 "text, role, declared, url, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                 ("eu", "eu-dci", "1", "1", "Christine ANDERSON",
                  "Declaration of awareness of a conflict of interest",
                  "I am a member of an association working on this file.",
                  "Rapporteur shadow, FEMM", "2026-03-01",
                  "https://data.europarl.europa.eu/x.pdf", TODAY))
    conn.execute("INSERT INTO vote_verdicts (cc, division_key, with_us_side, basis, confidence, "
                 "reason, positions_version, status) VALUES (?,?,?,?,?,?,?,?)",
                 ("eu", "MTG-PL-2026-07-08-DEC-1", "yes", "rules", "high", "our position",
                  "2", "automatic"))
    conn.commit()
    return conn


def write_grid(path):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Decision-Maker", "Country", "Group", "Column", "Comments",
                    "Evidence: Cyprus 1974 resolution (2026-07-08); Nigeria (2026-07-09); plus 26 "
                    "AUTOMATIC verdict(s), not signed off"])
        w.writerow(["Christine ANDERSON", "Germany", "ESN", "++", "", ""])
        w.writerow(["Jan KOWALSKI [AUTOMATIC]", "Poland", "ECR", "-",
                    "AUTOMATIC (0 with, 1 against), not signed off", ""])


class EuProfiles(unittest.TestCase):
    def setUp(self):
        noise.load_yaml.__globals__["_FILES"].clear()
        self.tmp = tempfile.mkdtemp()
        self.cfg = os.path.join(self.tmp, "config")
        os.makedirs(self.cfg)
        self.grid = os.path.join(self.tmp, "eu-5ca.csv")
        write_grid(self.grid)
        self.old_grid = mp.EU_5CA
        mp.EU_5CA = self.grid

    def tearDown(self):
        mp.EU_5CA = self.old_grid
        noise.load_yaml.__globals__["_FILES"].clear()
        shutil.rmtree(self.tmp)

    def build(self, conn):
        return mp.build(conn, "eu", TODAY, config_dir=self.cfg)

    def test_roster_sitting_national_party_and_group_on_the_day(self):
        data = self.build(eu_store())
        a, b, c = (data["members"][k] for k in ("1", "2", "3"))
        self.assertTrue(a.current)
        self.assertTrue(b.current)
        self.assertFalse(c.current)                         # term-10 seat closed
        self.assertEqual(a.region, "Germany")
        self.assertIn(("National party", "Alternative für Deutschland (AfD)"), a.extra)
        # Only the vote on our ground; the group is the one on the day (2 was in ID then).
        self.assertEqual([v["key"] for v in a.votes], ["MTG-PL-2026-07-08-DEC-1"])
        self.assertEqual(b.votes[0]["party"], "ID")
        self.assertEqual(b.votes[0]["basis"], mp.SPELL_ON_DAY)
        self.assertFalse(c.votes)

    def test_verdicts_questions_interests_and_placement(self):
        data = self.build(eu_store())
        a, b = data["members"]["1"], data["members"]["2"]
        self.assertEqual(a.votes[0]["with_us"], "with")
        self.assertTrue(a.votes[0]["verdict_automatic"])
        self.assertEqual(b.votes[0]["with_us"], "against")
        self.assertEqual([q["key"] for q in b.questions], ["E-10-2026-000123"])
        self.assertEqual(b.questions[0]["role"], "written question")
        self.assertEqual(len(a.interests), 1)
        self.assertEqual(a.placement["column"], "++")
        self.assertTrue(b.placement["automatic"])
        self.assertEqual(data["placement"]["signed"], 2)
        self.assertEqual(data["placement"]["automatic"], 26)

    def test_rendered_profile_and_index(self):
        data = self.build(eu_store())
        out = os.path.join(self.tmp, "profiles")
        written, _removed = mp.write(data, out)
        self.assertEqual(written, 2)                       # 3 has no record on our ground
        files = sorted(os.listdir(os.path.join(out, "eu")))
        self.assertIn("index.md", files)
        text = open(os.path.join(out, "eu", [f for f in files if f.startswith("christine")][0]),
                    encoding="utf-8").read()
        self.assertIn("**National party:** Alternative für Deutschland (AfD)", text)
        self.assertIn("## 5CA placement", text)
        self.assertIn("**++** (with us, strongly)", text)
        self.assertIn("AUTOMATIC verdict from our settled positions", text)
        self.assertIn("## Declared interests (1)", text)
        self.assertIn("## Length of service", text)
        self.assertNotIn("No verdicts:", text)
        b = open(os.path.join(out, "eu", [f for f in files if f.startswith("jan")][0]),
                 encoding="utf-8").read()
        self.assertIn("AUTOMATIC, placed by automatic verdicts", b)
        self.assertIn("## Questions on our ground (1)", b)
        index = open(os.path.join(out, "eu", "index.md"), encoding="utf-8").read()
        self.assertIn("| 5CA |", index)
        self.assertNotIn("Anne LEFT", index)               # left, and no record: not listed
        self.assertTrue(index.startswith("# European Union: member profiles"))
        self.assertIn("www.europarl.europa.eu, behind a bot check", index)

    def test_staff_site_pages_and_sidebar_link(self):
        from src import country_pages, country_site
        data = self.build(eu_store())
        prof = os.path.join(self.tmp, "profiles")
        mp.write(data, prof)
        pages, search = country_pages.profile_pages("eu", prof)
        self.assertIn("eu/members/index.html", pages)
        self.assertEqual(len(pages), 3)
        page = [v for k, v in pages.items() if "christine" in k][0]
        self.assertIn('href="/eu/members/index.html"', page)
        self.assertNotIn(".md", page.split("<body", 1)[-1].replace(".md)", ""))
        self.assertTrue(all(r["u"].startswith("/eu/members/") for r in search))
        site = os.path.join(self.tmp, "site")
        os.makedirs(os.path.join(site, "eu", "members"))
        open(os.path.join(site, "eu", "members", "index.html"), "w").close()
        old = country_site.SITE_DIR
        try:
            country_site.use_site(site)
            tools = [t[1] for t in country_site.edition("eu")["tools"]]
            self.assertIn("Member profiles", tools)
            self.assertEqual(country_site.country_active(country_site.edition("eu"),
                                                         "members/x.html"), "/eu/members/index.html")
            self.assertNotIn("Member profiles", [t[1] for t in country_site.edition("pl")["tools"]])
        finally:
            country_site.use_site(old)
        # A country with no profiles gets no pages.
        self.assertEqual(country_pages.profile_pages("pl", prof), ({}, []))

    def test_grid_links_become_the_sheets_page_or_text(self):
        from src import country_pages
        md = "- From [the grid](../../briefs/eu-5ca.csv) over 2. See [x](other.md) and [n](index.md#notes)."
        self.assertEqual(country_pages.profile_markdown("eu", md, "/eu/5ca-sheets-ep.html"),
                         "- From [the grid](/eu/5ca-sheets-ep.html) over 2. See "
                         "[x](/eu/members/other.html) and [n](/eu/members/index.html#notes).")
        self.assertTrue(country_pages.profile_markdown("eu", md).startswith("- From the grid over"))


class UsGroups(unittest.TestCase):
    def test_caucus_officers_and_committees_flagged_by_name(self):
        conn = sqlite3.connect(":memory:")
        mi.ensure(conn)
        rows = [("us", "us-cmo", "S001", "S001", "Chris Smith", "cross_party", "CMO",
                 "pro-life caucus", "Congressional Pro-Life Caucus", "Chair/Co-Chair", TODAY),
                ("us", "us-cmo", "S001", "S001", "Chris Smith", "cross_party", "CMO",
                 "bike caucus", "Congressional Bike Caucus", "Chair/Co-Chair", TODAY),
                ("us", "us-committees", "S001", "S001", "Chris Smith", "committee", "house",
                 "HSFA", "Committee on Foreign Affairs", "Member", TODAY),
                ("us", "us-cmo", "X999", "X999", "Gone", "cross_party", "CMO",
                 "pro-choice caucus", "Pro-Choice Caucus", "Chair/Co-Chair", TODAY),
                ("us", "us-fd", "S001", "S001", "Chris Smith", "other", None, "x", "x", None,
                 TODAY)]
        conn.executemany("INSERT INTO mi_groups (cc, source, member_key, member_ref, name, kind, "
                         "group_type, group_key, group_name, role, last_seen) "
                         "VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
        got = us_profiles.member_groups(conn, {"S001": 0})
        self.assertEqual(set(got), {"S001"})                 # X999 is not on the page
        caucus = got["S001"]["caucus"]
        self.assertEqual([c[0] for c in caucus], ["Congressional Pro-Life Caucus",
                                                  "Congressional Bike Caucus"])  # flagged first
        self.assertEqual(caucus[0][2][0], [1])
        self.assertIn("Pro-Life", caucus[0][2][1])
        self.assertIsNone(caucus[1][2])
        self.assertEqual(got["S001"]["committees"][0][:2], ["Committee on Foreign Affairs", "Member"])

    def test_no_table_no_groups(self):
        self.assertEqual(us_profiles.member_groups(sqlite3.connect(":memory:"), {"S001": 0}), {})

    def test_the_template_draws_them(self):
        # (23 October 2026: Chris, 'Move them onto the shared template'): templates/us-votes.html is
        # gone; the seats are the shared template's member sections.
        page = open(os.path.join(ROOT, "src", "older_vote_pages.py"), encoding="utf-8").read()
        self.assertIn('old.get("groups")', page)
        self.assertIn("Caucus officer seats", page)
        self.assertIn("ON OUR GROUND", page)


if __name__ == "__main__":
    unittest.main()
