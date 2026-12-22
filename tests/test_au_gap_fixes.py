"""The 13 November 2026 Australia gap fixes: the history plan reads the 46th
and 47th Parliaments' House days and NSW back to 2010 (tools/au_nsw_history.py)."""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import history_plans  # noqa: E402
import au_nsw_history  # noqa: E402
import au_states  # noqa: E402


def au_votes():
    return [p for p in history_plans.VOTES if p.cc == "au" and p.kind == "votes"][0]


class PlanTests(unittest.TestCase):
    def test_the_house_of_the_46th_and_47th_is_read_first(self):
        periods = au_votes().periods
        self.assertEqual([p.label for p in periods[:2]], ["47-house", "46-house"])
        argv = periods[0].argv
        self.assertIn("--chamber", argv)
        self.assertEqual(argv[argv.index("--chamber") + 1], "house")
        self.assertNotIn("--refill", argv)            # never read: no short days to refill

    def test_nsw_years_reach_2010(self):
        labels = [p.label for p in au_votes().periods if p.label.startswith("nsw-")]
        self.assertIn("nsw-2010", labels)
        self.assertEqual(labels[-1], "nsw-2010-r4")
        nt = [p for p in au_votes().periods if p.label == "nt-15th-assembly"]
        self.assertEqual(len(nt), 1)
        self.assertIn("nt-votes", nt[0].argv)

    def test_2010_to_2015_are_read_again_with_the_fixed_parser(self):
        r2 = [p for p in au_votes().periods if p.label.startswith("nsw-") and p.label.endswith("-r2")]
        self.assertEqual([p.label for p in r2], ["nsw-{0}-r2".format(y) for y in range(2015, 2009, -1)])
        for p in r2:
            self.assertIn("--reread-before", p.argv)
        self.assertIn("api.parliament.nsw.gov.au", au_votes().hosts)

    def test_2010_to_2015_are_read_a_third_time_for_the_resolver(self):
        r3 = [p for p in au_votes().periods if p.label.startswith("nsw-") and p.label.endswith("-r3")]
        self.assertEqual([p.label for p in r3], ["nsw-{0}-r3".format(y) for y in range(2015, 2009, -1)])
        for p in r3:
            self.assertIn("2026-11-16", p.argv)

    def test_2013_and_2010_are_read_a_fourth_time_for_one_surname_pairs(self):
        r4 = [p for p in au_votes().periods if p.label.startswith("nsw-") and p.label.endswith("-r4")]
        self.assertEqual([p.label for p in r4], ["nsw-2013-r4", "nsw-2010-r4"])
        for p in r4:
            self.assertIn("2026-12-23", p.argv)


class NswHistoryTests(unittest.TestCase):
    def test_reads_only_the_year_asked_and_exits_3_on_gaps(self):
        seen = {}

        def fake_pull(conn, client, today, tax, budget, years):
            seen["years"] = years
            return 0, 0, 0, 0, 1

        real_pull, real_client = au_states.pull_nsw, au_states.make_client
        au_states.pull_nsw, au_states.make_client = fake_pull, lambda raw_dir=None: object()
        try:
            with tempfile.TemporaryDirectory() as d:
                rc = au_nsw_history.main(["--year", "2019", "--db", os.path.join(d, "s.db"),
                                          "--date", "2026-11-13"])
        finally:
            au_states.pull_nsw, au_states.make_client = real_pull, real_client
        self.assertEqual(seen["years"], [2019])
        self.assertEqual(rc, 3)

    def test_reread_forgets_only_days_read_before_the_fix(self):
        from src import db
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.db")
            conn = db.init_db(db.connect(path))
            conn.executemany("INSERT INTO aus_hansard_days (state, date, chamber, toc_id, read_on) "
                             "VALUES (?,?,?,?,?)", [
                                 ("nsw", "2015-11-19", "Legislative Assembly", "a", "2026-11-13"),
                                 ("nsw", "2015-11-18", "Legislative Assembly", "b", "2026-11-14"),
                                 ("nsw", "2016-02-09", "Legislative Assembly", "c", "2026-11-13")])
            conn.commit()
            conn.close()
            real_pull, real_client = au_states.pull_nsw, au_states.make_client
            au_states.pull_nsw = lambda *a: (0, 0, 0, 0, 0)
            au_states.make_client = lambda raw_dir=None: object()
            try:
                rc = au_nsw_history.main(["--year", "2015", "--db", path, "--date", "2026-11-14",
                                          "--reread-before", "2026-11-14"])
            finally:
                au_states.pull_nsw, au_states.make_client = real_pull, real_client
            conn = db.connect(path)
            left = [r[0] for r in conn.execute("SELECT toc_id FROM aus_hansard_days ORDER BY toc_id")]
            conn.close()
        self.assertEqual(rc, 0)
        self.assertEqual(left, ["b", "c"])


# A pre-2016 NSW table of contents, in the shape the Mini's 13 November 2026
# archive showed: attributes on <division>, voters named with id 0, tellers.
OLD_TOC = """<hansard.toc sid="HANSARD-1" pid="HANSARD-2">
  <hansard.header><date>2015-11-19T00:00:00+11:00</date><parliament.number></parliament.number>
    <session.number></session.number><chamber>Legislative Assembly</chamber><draft>false</draft>
  </hansard.header>
  <proceeding pos="10">
    <proceedinginfo><text>Bills</text></proceedinginfo>
    <topic uid="HANSARD-1323879322-1" ref="20">
      <topicinfo><text id="" type="Bill">Abortion Law Reform (Miscellaneous Acts Amendment) Bill 2015</text></topicinfo>
      <subproceeding pos="30">
        <subproceedinginfo><text>Second Reading</text></subproceedinginfo>
        <speech><talk.start><talker><id>75</id><name>Mr Troy Grant</name><electorate>Dubbo</electorate></talker></talk.start></speech>
        <division pos="240">
          <ayes><text>Ayes, 2</text><count>2</count>
            <aye><id>0</id><name>Mr Grant</name><teller>false</teller></aye>
            <aye><id>0</id><name>Ms Berejiklian</name><teller>true</teller></aye>
          </ayes>
          <noes><text>Noes, 1</text><count>1</count>
            <noe><id>0</id><name>Mr Nobody</name><teller>false</teller></noe>
          </noes>
        </division>
      </subproceeding>
    </topic>
  </proceeding>
</hansard.toc>"""


class OldNswFormatTests(unittest.TestCase):
    def test_the_older_table_of_contents_gives_its_divisions(self):
        toc = au_states.parse_nsw_toc(OLD_TOC)
        self.assertEqual(toc["date"], "2015-11-19")
        topic = toc["topics"][0]
        self.assertEqual(topic["bills"], [])          # no bill id before 2016
        self.assertIn("Abortion Law Reform", topic["heading"])
        self.assertEqual(topic["stages"], ["Second Reading"])
        d = topic["divisions"][0]
        self.assertEqual((d["ayes"], d["noes"]), (2, 1))
        self.assertEqual(d["votes"], [("name:Mr Grant", "aye"), ("name:Ms Berejiklian", "aye"),
                                      ("name:Mr Nobody", "no")])

    def test_named_voters_are_resolved_to_members(self):
        resolve = au_states.nsw_name_resolver(
            _members_conn([("nsw:120", "Ms Gladys Berejiklian"), ("nsw:121", "Mr Berejiklian"),
                           ("nsw:9", "Mr Andrew Fraser"), ("nsw:10", "Mr John Fraser")]),
            {"75": ("Mr Troy Grant", "Dubbo")}, "Legislative Assembly", "2015-11-19")
        self.assertEqual(resolve("name:Mr Grant"), "75")          # the day's speaker
        self.assertEqual(resolve("name:Ms Berejiklian"), "120")   # honorific picks the woman
        self.assertEqual(resolve("name:Mr Fraser"), "name:Mr Fraser")   # two: left named
        self.assertEqual(resolve("name:Mr Andrew Fraser"), "9")
        self.assertEqual(resolve("118"), "118")

    def test_initials_honorifics_chamber_and_dates_pick_the_member(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE aus_members (member_key TEXT, state TEXT, name TEXT, chamber TEXT, "
                     "first_seen TEXT, last_seen TEXT)")
        conn.executemany("INSERT INTO aus_members VALUES (?, 'nsw', ?, ?, ?, ?)", [
            ("nsw:1", "Mr Ray Williams", "Legislative Assembly", "2007-03-01", "2019-03-01"),
            ("nsw:2", "Mr John Williams", "Legislative Assembly", "2007-03-01", "2019-03-01"),
            ("nsw:3", "Revd Fred Nile", "Legislative Council", "2005-01-01", "2023-03-01"),
            ("nsw:4", "Mr Ian Evans", "Legislative Council", "1990-01-01", "1999-01-01"),
            ("nsw:5", "Mr Greg Evans", "Legislative Council", "2009-01-01", "2016-01-01"),
            ("nsw:6", "Ms Sue Smith", "Legislative Assembly", "2010-01-01", "2016-01-01"),
        ])
        la = au_states.nsw_name_resolver(conn, {}, "Legislative Assembly", "2012-05-01")
        lc = au_states.nsw_name_resolver(conn, {}, "Legislative Council", "2012-05-01")
        self.assertEqual(la("name:Mr R. C. Williams"), "1")   # initials pick Ray
        self.assertEqual(la("name:Mr J. D. Williams"), "2")
        self.assertEqual(la("name:Mr Williams"), "name:Mr Williams")   # two sat: left named
        self.assertEqual(lc("name:Reverend Nile"), "3")       # Reverend matches Revd
        self.assertEqual(lc("name:Mr Evans"), "5")            # only Greg sat in 2012
        self.assertEqual(lc("name:Ms Smith"), "6")            # other House, the only one
        self.assertEqual(la("name:Mr Smith"), "name:Mr Smith")   # Mr never matches Ms

    def test_learned_sexes_nearness_and_the_division_settle_old_names(self):
        # The store's last 216 unnamed NSW votes (24 November 2026): 'Mr Smith'
        # in Feb 2010, before Greg Smith was first seen and with a 2022 Smith
        # in the same House; and the Council's two Robertsons in 2010, both
        # named only 'The Hon.'.
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE aus_members (member_key TEXT, state TEXT, name TEXT, chamber TEXT, "
                     "first_seen TEXT, last_seen TEXT)")
        conn.execute("CREATE TABLE aus_divisions (division_key TEXT, chamber TEXT, date TEXT)")
        conn.execute("CREATE TABLE aus_votes (division_key TEXT, member_key TEXT, vote TEXT, "
                     "teller INTEGER, PRIMARY KEY (division_key, member_key))")
        conn.executemany("INSERT INTO aus_members VALUES (?, 'nsw', ?, ?, ?, ?)", [
            ("nsw:2191", "Mr Greg Smith", "Legislative Assembly", "2010-03-09", "2014-11-13"),
            ("nsw:2241", "Mr NATHANIEL SMITH", "Legislative Assembly", "2022-11-17", "2022-11-17"),
            ("nsw:49", "The Hon. John Robertson", "Legislative Council", "2010-02-23", "2017-08-02"),
            ("nsw:2180", "The Hon. Christine Robertson", "Legislative Council", "2010-02-23", "2010-12-02"),
            ("nsw:7", "Mr John Fraser", "Legislative Assembly", "2010-01-01", "2020-01-01"),
        ])
        la = au_states.nsw_name_resolver(conn, {}, "Legislative Assembly", "2010-02-23")
        self.assertEqual(la("name:Mr Smith"), "2191")           # seen weeks later, not 2022
        lc = au_states.nsw_name_resolver(conn, {}, "Legislative Council", "2010-02-25")
        self.assertEqual(lc("name:Ms Robertson"), "2180")       # John is a man's name here
        self.assertEqual(lc("name:Mr Robertson"), "name:Mr Robertson")   # Christine unknown
        self.assertEqual(lc("name:Mr Robertson", {"2180"}), "49")        # she voted too
        conn.execute("INSERT INTO aus_divisions VALUES ('d1', 'Legislative Council', '2010-02-25')")
        conn.executemany("INSERT INTO aus_votes VALUES ('d1', ?, ?, 0)",
                         [("nsw:name:Mr Robertson", "aye"), ("nsw:name:Ms Robertson", "no")])
        self.assertEqual(au_states.resolve_nsw_named_votes(conn), 0)
        self.assertEqual(sorted(conn.execute("SELECT member_key, vote FROM aus_votes").fetchall()),
                         [("nsw:2180", "no"), ("nsw:49", "aye")])

    def test_the_archived_2015_and_2010_days_give_their_divisions(self):
        # Sitting days from the Mini's 13 November 2026 archive (the first pass
        # stored no division from either).
        def fixture(name):
            with open(os.path.join(ROOT, "tests", "fixtures", "au_states", name)) as f:
                return au_states.parse_nsw_toc(f.read())
        for name, want in (("nsw_toc_la_2015-11-19.xml", [(46, 36), (37, 45)]),
                           ("nsw_toc_la_2010-11-30.xml", [(48, 40), (40, 48), (38, 30)])):
            toc = fixture(name)
            divs = [d for t in toc["topics"] for d in t["divisions"]]
            self.assertEqual([(d["ayes"], d["noes"]) for d in divs], want, name)
            for d in divs:
                self.assertEqual(len(d["votes"]), d["ayes"] + d["noes"], name)
        ethics = [t for t in fixture("nsw_toc_la_2010-11-30.xml")["topics"] if t["divisions"]][-1]
        self.assertEqual(ethics["heading"], "Education Amendment (Ethics) Bill 2010")
        self.assertEqual(ethics["divisions"][0]["stage"], "Agreement in Principle")


class AustraliaPhotoTests(unittest.TestCase):
    def test_openaustralia_is_the_last_fallback(self):
        from src import member_photos as mph
        routes = mph.ROUTES["au"]
        oa = routes[-1]
        self.assertTrue(oa.fallback and oa.usable)
        self.assertIn("Wikimedia Commons", routes[-2].chamber)   # Commons is asked first
        self.assertEqual(oa.photo("11063", "David Farley", "house", {})[0],
                         "https://www.openaustralia.org.au/images/mpsL/11063.jpg")
        self.assertEqual(oa.photo("uk.org/x", "X", None, {}), (None, None))


def _members_conn(rows):
    import sqlite3
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE aus_members (member_key TEXT, state TEXT, name TEXT, chamber TEXT, "
                 "first_seen TEXT, last_seen TEXT)")
    conn.executemany("INSERT INTO aus_members VALUES (?, 'nsw', ?, 'Legislative Assembly', NULL, NULL)",
                     rows)
    return conn


if __name__ == "__main__":
    unittest.main()
