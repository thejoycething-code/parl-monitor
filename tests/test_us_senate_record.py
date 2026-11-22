"""US Senate roll calls from the Congressional Record (tools/us_senate_record.py). No network."""

import gzip
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402
import us_record as rec  # noqa: E402
import us_rollcalls as usr  # noqa: E402
import us_senate_record as usrec  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "us_senate_record")
TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = usr.empty_watchlist()
PID = "CREC-2026-09-30"

# The 100 senators of senate.gov's vote 256 (30 September 2026), as the store
# names them: official names, so suffixes ("King, Jr.") and accents ("Luján").
SENATORS = [
    ("Adam B. Schiff", "CA", "D"), ("Alan Armstrong", "OK", "R"), ("Alex Padilla", "CA", "D"),
    ("Amy Klobuchar", "MN", "D"), ("Andy Kim", "NJ", "D"), ("Angela D. Alsobrooks", "MD", "D"),
    ("Angus S. King, Jr.", "ME", "I"), ("Ashley Moody", "FL", "R"), ("Ben Ray Luján", "NM", "D"),
    ("Bernard Sanders", "VT", "I"), ("Bernie Moreno", "OH", "R"), ("Bill Cassidy", "LA", "R"),
    ("Bill Hagerty", "TN", "R"), ("Brian Schatz", "HI", "D"),
    ("Catherine Cortez Masto", "NV", "D"), ("Charles E. Schumer", "NY", "D"),
    ("Chris Van Hollen", "MD", "D"), ("Christopher A. Coons", "DE", "D"),
    ("Christopher Murphy", "CT", "D"), ("Chuck Grassley", "IA", "R"),
    ("Cindy Hyde-Smith", "MS", "R"), ("Cory A. Booker", "NJ", "D"),
    ("Cynthia M. Lummis", "WY", "R"), ("Dan Sullivan", "AK", "R"), ("Darline Graham", "SC", "R"),
    ("David McCormick", "PA", "R"), ("Deb Fischer", "NE", "R"), ("Edward J. Markey", "MA", "D"),
    ("Elissa Slotkin", "MI", "D"), ("Elizabeth Warren", "MA", "D"), ("Eric Schmitt", "MO", "R"),
    ("Gary C. Peters", "MI", "D"), ("Jack Reed", "RI", "D"), ("Jacky Rosen", "NV", "D"),
    ("James C. Justice", "WV", "R"), ("James E. Risch", "ID", "R"), ("James Lankford", "OK", "R"),
    ("Jeanne Shaheen", "NH", "D"), ("Jeff Merkley", "OR", "D"), ("Jerry Moran", "KS", "R"),
    ("Jim Banks", "IN", "R"), ("John Barrasso", "WY", "R"), ("John Boozman", "AR", "R"),
    ("John Cornyn", "TX", "R"), ("John Fetterman", "PA", "D"), ("John Hoeven", "ND", "R"),
    ("John Kennedy", "LA", "R"), ("John R. Curtis", "UT", "R"), ("John Thune", "SD", "R"),
    ("John W. Hickenlooper", "CO", "D"), ("Jon Husted", "OH", "R"), ("Jon Ossoff", "GA", "D"),
    ("Joni Ernst", "IA", "R"), ("Josh Hawley", "MO", "R"), ("Katie Boyd Britt", "AL", "R"),
    ("Kevin Cramer", "ND", "R"), ("Kirsten E. Gillibrand", "NY", "D"),
    ("Lisa Blunt Rochester", "DE", "D"), ("Lisa Murkowski", "AK", "R"),
    ("Margaret Wood Hassan", "NH", "D"), ("Maria Cantwell", "WA", "D"), ("Mark Kelly", "AZ", "D"),
    ("Mark R. Warner", "VA", "D"), ("Marsha Blackburn", "TN", "R"), ("Martin Heinrich", "NM", "D"),
    ("Mazie K. Hirono", "HI", "D"), ("Michael F. Bennet", "CO", "D"), ("Mike Crapo", "ID", "R"),
    ("Mike Lee", "UT", "R"), ("Mike Rounds", "SD", "R"), ("Mitch McConnell", "KY", "R"),
    ("Patty Murray", "WA", "D"), ("Pete Ricketts", "NE", "R"), ("Peter Welch", "VT", "D"),
    ("Rand Paul", "KY", "R"), ("Raphael G. Warnock", "GA", "D"), ("Richard Blumenthal", "CT", "D"),
    ("Richard J. Durbin", "IL", "D"), ("Rick Scott", "FL", "R"), ("Roger F. Wicker", "MS", "R"),
    ("Roger Marshall", "KS", "R"), ("Ron Johnson", "WI", "R"), ("Ron Wyden", "OR", "D"),
    ("Ruben Gallego", "AZ", "D"), ("Sheldon Whitehouse", "RI", "D"),
    ("Shelley Moore Capito", "WV", "R"), ("Steve Daines", "MT", "R"),
    ("Susan M. Collins", "ME", "R"), ("Tammy Baldwin", "WI", "D"), ("Tammy Duckworth", "IL", "D"),
    ("Ted Budd", "NC", "R"), ("Ted Cruz", "TX", "R"), ("Thom Tillis", "NC", "R"),
    ("Tim Kaine", "VA", "D"), ("Tim Scott", "SC", "R"), ("Tim Sheehy", "MT", "R"),
    ("Tina Smith", "MN", "D"), ("Todd Young", "IN", "R"), ("Tom Cotton", "AR", "R"),
    ("Tommy Tuberville", "AL", "R"),
]


def page(name):
    with gzip.open(os.path.join(FIX, name + ".htm.gz"), "rb") as fh:
        return fh.read()


def text(name):
    return rec.page_text(page(name))


def store(senators=SENATORS):
    """A store holding senate.gov's vote 252 with every senator on it."""
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO us_divisions (division_key, chamber, congress, session, roll, date) "
                 "VALUES ('senate-119-2-252', 'senate', 119, 2, 252, '2026-09-29')")
    for i, (name, state, party) in enumerate(senators):
        bio = "X{0:06d}".format(i)
        conn.execute("INSERT INTO us_members (bioguide, name, party, state, chamber, lis_id) "
                     "VALUES (?,?,?,?, 'senate', ?)", (bio, name, party, state, "S{0:03d}".format(i)))
        conn.execute("INSERT INTO us_votes (division_key, bioguide, position, party, state) "
                     "VALUES ('senate-119-2-252', ?, 'Yea', ?, ?)", (bio, party, state))
    return conn


def mods(*granules):
    """A day's MODS with these (granule id, class, sub-class) granules."""
    items = "".join(
        '<relatedItem type="constituent"><titleInfo><title>T</title></titleInfo><extension>'
        "<granuleClass>{1}</granuleClass><accessId>{0}</accessId>"
        "<subGranuleClass>{2}</subGranuleClass></extension></relatedItem>".format(*g)
        for g in granules)
    return ('<mods xmlns="http://www.loc.gov/mods/v3">' + items + "</mods>").encode("utf-8")


DAY = mods(("CREC-2026-09-30-pt1-PgD954", "DAILYDIGEST", "DDSCHAMBER"),
           ("CREC-2026-09-30-pt1-PgS5189-4", "SENATE", "PRAYER"),
           ("CREC-2026-09-30-pt1-PgS5198-3", "SENATE", "ALLOTHER"),
           ("CREC-2026-09-30-pt1-PgS5199", "SENATE", "SCLOTURE"),
           ("CREC-2026-09-30-pt1-PgS5199-3", "SENATE", "SCLOTURE"),
           ("CREC-2026-09-30-pt1-PgS5207", "SENATE", "ALLOTHER"),
           ("CREC-2026-09-30-pt1-PgS5241", "SENATE", "SLEGISLATIVE"),
           ("CREC-2026-09-30-pt1-PgS5246", "SENATE", "RECOGNIZING"))
EMPTY = b"<html><body><pre>\n  Mr. THUNE. I suggest the absence of a quorum.\n</pre></body></html>"


class FakeClient:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        self.asked.append(url)
        got = self.pages.get(url, EMPTY)
        if isinstance(got, Exception):
            raise got
        return got


def day_client(**extra):
    pages = {rec.MODS.format(PID): DAY,
             rec.PAGE.format(PID, PID + "-pt1-PgD954"): page(PID + "-pt1-PgD954"),
             rec.PAGE.format(PID, PID + "-pt1-PgS5199"): page(PID + "-pt1-PgS5199"),
             rec.PAGE.format(PID, PID + "-pt1-PgS5199-3"): page(PID + "-pt1-PgS5199-3")}
    pages.update(extra)
    return FakeClient(pages)


class ParseTests(unittest.TestCase):
    def test_a_cloture_vote_on_a_bill(self):
        (d,) = usrec.parse_record_votes(text(PID + "-pt1-PgS5199"))
        self.assertIsNone(d["error"])
        self.assertEqual((d["roll"], d["yeas"], d["nays"], d["vote_type"]), (253, 53, 47, "3/5"))
        self.assertEqual(d["legis_num"], "H.R. 7008")
        self.assertEqual(usr.legis_bill_key(d["legis_num"], 119), "119/hr/7008")
        self.assertTrue(d["question"].startswith("Is it the sense of the Senate that debate"))
        self.assertTrue(d["question"].endswith("shall be brought to a close?"))
        self.assertEqual(d["result"], "The motion was rejected.")
        self.assertTrue(d["description"].startswith("Cloture: the motion to proceed to Calendar No. 548"))
        self.assertIn(("Scott", "FL"), d["lists"]["YEAS"])
        self.assertIn(("Blunt Rochester", None), d["lists"]["NAYS"])

    def test_a_cloture_vote_on_a_nomination_has_no_bill(self):
        (d,) = usrec.parse_record_votes(text(PID + "-pt1-PgS5199-3"))
        self.assertEqual((d["roll"], d["yeas"], d["nays"], d["vote_type"]), (255, 53, 47, "1/2"))
        self.assertIsNone(d["legis_num"])
        self.assertEqual(d["result"], "The motion is agreed to.")
        self.assertIn("Keith Sonderling", d["description"])

    def test_lists_that_do_not_add_up_are_an_error(self):
        short = text(PID + "-pt1-PgS5199").replace("Wyden\n", "", 1)
        (d,) = usrec.parse_record_votes(short)
        self.assertIn("NAYS lists 46", d["error"])
        tally = text(PID + "-pt1-PgS5199").replace("resulted--yeas 53, nays 47",
                                                   "resulted--yeas 52, nays 47")
        self.assertIn("tally line", usrec.parse_record_votes(tally)[0]["error"])

    def test_names_in_columns_and_not_voting(self):
        body = ("  The yeas and nays resulted--yeas 3, nays 1, as follows:\n"
                "                      [Rollcall Vote No. 12 Ex.]\n\n"
                "                                YEAS--3\n\n"
                "Banks          Scott (FL)          Luján\n\n"
                "                                NAYS--1\n\n"
                "Wyden\n\n"
                "                             NOT VOTING--2\n\n"
                "Paul           Van Hollen\n\n"
                "  The nomination was confirmed.\n")
        (d,) = usrec.parse_record_votes(body)
        self.assertIsNone(d["error"])
        self.assertTrue(d["executive"])
        self.assertEqual(d["lists"]["YEAS"], [("Banks", None), ("Scott", "FL"), ("Luján", None)])
        self.assertEqual((d["yeas"], d["nays"], d["not_voting"]), (3, 1, 2))
        self.assertEqual(d["result"], "The nomination was confirmed.")

    def test_a_granule_without_a_vote_gives_nothing(self):
        self.assertEqual(usrec.parse_record_votes(rec.page_text(EMPTY)), [])

    def test_the_digest_line(self):
        self.assertEqual(usrec.parse_digest(text(PID + "-pt1-PgD954")),
                         (4, 256, {5199, 5200, 5241}))
        self.assertEqual(usrec.parse_digest("Record Votes: No record votes were taken today."),
                         (0, None, set()))
        self.assertEqual(usrec.parse_digest("Record Votes: One record vote was taken today. "
                                            "(Total--3) Page S12"), (1, 3, {12}))
        self.assertIsNone(usrec.parse_digest("The Senate met in pro forma session."))
        self.assertEqual(usrec.expand_pages("Pages S5301-11"), set(range(5301, 5312)))

    def test_only_granules_on_the_digest_pages_are_read(self):
        ids = [g["granule_id"].split("-pt1-")[1] for g in usrec.granules_to_read(
            rec.parse_mods(DAY), {5199, 5241})]
        # Each page's own granules, and the last one starting before it,
        # which may run onto it (PgS5198-3 onto S5199, PgS5207 onto S5241).
        self.assertEqual(ids, ["PgS5198-3", "PgS5199", "PgS5199-3", "PgS5207", "PgS5241"])
        ids = [g["granule_id"].split("-pt1-")[1] for g in usrec.granules_to_read(
            rec.parse_mods(DAY), {5200})]
        self.assertEqual(ids, ["PgS5199-3"])
        every = usrec.granules_to_read(rec.parse_mods(DAY))
        self.assertEqual(len(every), 5)   # no prayer, no tribute, no digest


class Record2024Tests(unittest.TestCase):
    """The first senate-2024 backfill run (18 November 2026): name lists broken
    by a page marker or a three-dash heading, a Digest whose page list sits
    behind print junk, and nomination votes in SEXECCAL granules."""

    def test_a_page_marker_inside_a_name_list(self):
        (d,) = usrec.parse_record_votes(text("CREC-2024-01-10-pt1-PgS66-3"))
        self.assertIsNone(d["error"])
        self.assertEqual((d["roll"], d["yeas"], d["nays"]), (5, 54, 45))
        names = [n for n, _ in d["lists"]["NAYS"]]
        self.assertEqual((names[14], names[15], names[-1]), ("Gillibrand", "Hassan", "Wyden"))
        self.assertEqual(d["lists"]["NOT VOTING"], [("Cantwell", None)])

    def test_a_three_dash_heading(self):
        (d,) = usrec.parse_record_votes(text("CREC-2024-03-22-pt1-PgS2578-2"))
        self.assertIsNone(d["error"])
        self.assertEqual((d["roll"], d["yeas"], d["nays"]), (110, 51, 47))
        self.assertIn(("Scott", "SC"), d["lists"]["NAYS"])

    def test_digest_pages_behind_print_junk(self):
        self.assertEqual(usrec.parse_digest(text("CREC-2024-01-24-pt1-PgD69")),
                         (4, 21, {232, 233, 235, 236}))

    def test_digest_with_no_pages_and_a_later_page_far_off(self):
        line = ("Record Votes: Two record votes were taken today. (Total--40) 30Recess: Senate "
                "convened at 12 noon and recessed at 7:17 p.m. (For Senate's program, see the "
                "remarks of the Majority Leader in today's Record on page S701.) Page S700")
        self.assertEqual(usrec.parse_digest(line), (2, 40, set()))

    def test_a_vote_page_is_read_whatever_its_class(self):
        g = [{"granule_class": "SENATE", "sub_class": c, "granule_id": "CREC-2024-01-24-pt1-" + i}
             for i, c in [("PgS233-2", "SEXECCAL"), ("PgS235-2", "SNOMINATIONS"),
                          ("PgS235-3", "SEXECCAL"), ("PgS237", "SEXECCAL"),
                          ("PgS240", "SNOMINATIONS")]]
        got = [x["granule_id"].split("-pt1-")[1] for x in usrec.granules_to_read(g, {235})]
        # Both on S235, and the readable granule before it.
        self.assertEqual(got, ["PgS233-2", "PgS235-2", "PgS235-3"])
        # Without pages: every readable class; nominations text still skipped.
        self.assertEqual([x["granule_id"].split("-pt1-")[1] for x in usrec.granules_to_read(g)],
                         ["PgS233-2", "PgS235-3", "PgS237"])


class Record2024MoreTests(unittest.TestCase):
    """The second senate-2024 run (19 November 2026): 319 stored, four gaps."""

    def test_a_court_of_impeachment_roll_call(self):
        (d,) = usrec.parse_record_votes(text("CREC-2024-04-17-pt1-PgS2802-2"))
        self.assertIsNone(d["error"])
        self.assertEqual((d["roll"], d["yeas"], d["nays"], d["executive"]), (129, 49, 51, False))

    def test_a_singular_yea_heading(self):
        (d,) = usrec.parse_record_votes(text("CREC-2024-07-29-pt1-PgS5540"))
        self.assertIsNone(d["error"])
        self.assertEqual((d["roll"], d["yeas"], d["nays"]), (220, 73, 13))
        self.assertIn("YEAS", d["lists"])
        self.assertNotIn("YEA", d["lists"])

    def test_a_full_stop_after_the_last_name(self):
        d = usrec.parse_record_votes(text("CREC-2024-11-19-pt1-PgS6621-3"))[0]
        self.assertIsNone(d["error"])
        self.assertEqual((d["roll"], len(d["lists"]["NOT VOTING"])), (283, 33))
        self.assertEqual(d["lists"]["NOT VOTING"][-1], ("Warnock", None))

    def test_a_correction_note_repeating_the_heading(self):
        (d,) = usrec.parse_record_votes(text("CREC-2024-11-19-pt1-PgS6622-5"))
        self.assertIsNone(d["error"])
        self.assertEqual((d["roll"], d["yeas"], d["nays"]), (286, 50, 45))


class Record2021Tests(unittest.TestCase):
    """The senate-2021 and senate-2022 runs (19 November 2026): headings
    printed four more ways, and a list's last name cut short by GPO's text."""

    def test_a_misspelt_heading_no_longer_merges_two_roll_calls(self):
        # "[Rolllcall Vote No. 109 Leg.]": 108 took 109's lists (93-6).
        got = [(d["roll"], d["yeas"], d["nays"], d["error"])
               for d in usrec.parse_record_votes(text("CREC-2021-03-05-pt1-PgS1219-2"))]
        self.assertEqual(got, [(108, 49, 50, None), (109, 93, 6, None)])

    def test_heading_spellings(self):
        for raw in ("[Rollcall Vote No. 307 Legislative]", "[Rollcall Vote 416 Leg.]",
                    "[Rolllcall Vote No. 109 Leg.]", "[Rollcall Vote No. 99 Ex.]"):
            m = usrec.VOTE_HEAD.search(raw)
            self.assertIsNotNone(m, raw)
        self.assertEqual(usrec.VOTE_HEAD.search("[Rollcall Vote No. 307 Legislative]").group(2),
                         "Leg")

    def test_a_stray_dash_after_the_count(self):
        (d,) = usrec.parse_record_votes(text("CREC-2022-03-22-pt1-PgS1288"))
        self.assertEqual((d["roll"], d["yeas"], d["nays"], d["error"]), (99, 50, 46, None))

    def test_mixed_case_headings(self):
        d = usrec.parse_record_votes(text("CREC-2022-12-22-pt1-PgS10065-2"))[0]
        self.assertEqual((d["roll"], d["yeas"], d["nays"], d["error"]), (412, 10, 87, None))
        self.assertEqual(sorted(d["lists"]), ["NAYS", "NOT VOTING", "YEAS"])

    def test_the_last_name_cut_short_is_printed_so(self):
        d = usrec.parse_record_votes(text("CREC-2021-02-04-pt1-PgS413-7"))[0]
        self.assertEqual((d["roll"], d["error"]), (23, None))
        self.assertEqual(d["lists"]["NAYS"][-1], ("Wyde", None))

    def roster(self):
        recs = [legislator("W000779", "Ron", "Wyden", [("OR", "Democrat", "2017-01-03", "2023-01-03")],
                           full="Ron Wyden"),
                legislator("S001194", "Brian", "Schatz", [("HI", "Democrat", "2017-01-03", "2023-01-03")]),
                legislator("T000476", "Thom", "Tillis", [("NC", "Republican", "2021-01-03", "2027-01-03")]),
                legislator("P000603", "Rand", "Paul", [("KY", "Republican", "2017-01-03", "2023-01-03")]),
                legislator("P000449", "Rob", "Portman", [("OH", "Republican", "2017-01-03", "2023-01-03")]),
                legislator("S001203", "Tina", "Smith", [("MN", "Democrat", "2021-01-03", "2027-01-03")]),
                legislator("X000001", "Ann", "Smitz", [("ZZ", "Democrat", "2021-01-03", "2027-01-03")])]
        return usrec.TermRoster(usrec.senate_terms(recs)).on("2021-02-04")

    def test_a_cut_name_matches_only_one_senator_one_letter_longer(self):
        day = self.roster()
        self.assertEqual(day.find_cut("Wyde")[0], "W000779")
        self.assertEqual(day.find_cut("Tilli")[0], "T000476")
        self.assertEqual(day.find_cut("Pau")[0], "P000603")
        self.assertIsNone(day.find_cut("Smit"))      # Smith and Smitz: never a guess
        self.assertIsNone(day.find_cut("Wy"))        # too short
        self.assertIsNone(day.find_cut("Wyd"))       # two letters short
        self.assertIsNone(day.find_cut("Wyde", "OH"))

    def test_only_a_lists_last_name_may_be_a_cut_one(self):
        day = self.roster()
        d = {"lists": {"NAYS": [("Wyde", None), ("Paul", None)], "YEAS": [("Tillis", None), ("Wyde", None)]}}
        unknown = usrec.resolve(d, day)
        self.assertEqual(unknown, ["Wyde"])           # first of NAYS: left out
        self.assertEqual(sorted(p["bioguide"] for p in d["positions"]),
                         ["P000603", "T000476", "W000779"])


class RepairCutTests(unittest.TestCase):
    """--repair-cut (19 November 2026): the 2021-2022 votes stored before
    find_cut, each missing the senator whose name GPO cut short."""

    PID21 = "CREC-2021-02-04"
    GID = "CREC-2021-02-04-pt1-PgS413-7"

    def roster(self):
        d = usrec.parse_record_votes(text(self.GID))[0]
        recs, n = [], 0
        for names in d["lists"].values():
            for surname, state in names:
                last = "Wyden" if surname == "Wyde" else surname
                n += 1
                recs.append(legislator("R{0:06d}".format(n), "A", last,
                                       [(state or "S{0}".format(n % 50), "Democrat",
                                         "2021-01-03", "2023-01-03")], lis="L{0}".format(n)))
        return usrec.TermRoster(usrec.senate_terms(recs))

    class NoCut:
        """The roster as it was before find_cut."""
        def __init__(self, day):
            self.day = day

        def find(self, surname, state=None):
            return self.day.find(surname, state)

    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        self.day = self.roster().on("2021-02-04")
        d = usrec.parse_record_votes(text(self.GID))[0]
        ok, _areas, gap = usrec.store_vote(self.conn, d, "2021-02-04", self.NoCut(self.day),
                                           TAX, WL, "2026-11-19")
        self.assertTrue(ok)
        self.assertEqual(gap, "senate-117-1-23: no senator for Wyde")
        usrec._gap(self.conn, "2026-11-19", gap)
        self.conn.commit()
        self.client = FakeClient({
            rec.MODS.format(self.PID21): mods((self.GID, "SENATE", "ALLOTHER")),
            rec.PAGE.format(self.PID21, self.GID): page(self.GID)})

    def votes(self):
        return self.conn.execute("SELECT COUNT(*) FROM us_votes WHERE "
                                 "division_key='senate-117-1-23'").fetchone()[0]

    def test_the_missing_position_is_added_and_nothing_else_changes(self):
        before = self.conn.execute("SELECT * FROM us_votes ORDER BY bioguide").fetchall()
        div = self.conn.execute("SELECT * FROM us_divisions").fetchall()
        self.assertEqual(len(before), 99)
        got = usrec.repair_cut(self.conn, self.client, "2026-11-19", self.roster(),
                               log=lambda *a: None)
        self.assertEqual(got, (1, 1, 0))
        self.assertEqual(self.votes(), 100)
        after = self.conn.execute("SELECT * FROM us_votes ORDER BY bioguide").fetchall()
        self.assertTrue(set(before) <= set(after))
        self.assertEqual(self.conn.execute("SELECT * FROM us_divisions").fetchall(), div)
        added = [r for r in after if r not in before]
        self.assertEqual(added[0][2], "Nay")
        # Again: nothing more to add.
        self.assertEqual(usrec.repair_cut(self.conn, self.client, "2026-11-19", self.roster(),
                                          log=lambda *a: None), (1, 0, 0))
        self.assertEqual(self.votes(), 100)

    def test_two_candidates_leave_the_vote_as_it_is(self):
        recs = self.roster().terms + usrec.senate_terms([legislator(
            "Z000001", "Zed", "Wydex", [("ZZ", "Democrat", "2021-01-03", "2023-01-03")])])
        got = usrec.repair_cut(self.conn, self.client, "2026-11-19", usrec.TermRoster(recs),
                               log=lambda *a: None)
        self.assertEqual(got, (0, 0, 1))
        self.assertEqual(self.votes(), 99)

    def test_only_record_copies(self):
        self.conn.execute("UPDATE us_divisions SET record_source=NULL")
        self.assertEqual(usrec.repair_cut(self.conn, self.client, "2026-11-19", self.roster(),
                                          log=lambda *a: None), (0, 0, 0))


class RosterTests(unittest.TestCase):
    def test_every_name_on_both_votes_resolves_to_one_senator(self):
        roster = usrec.Roster(store(), 119)
        for name in (PID + "-pt1-PgS5199", PID + "-pt1-PgS5199-3"):
            (d,) = usrec.parse_record_votes(text(name))
            self.assertEqual(usrec.resolve(d, roster), [])
            self.assertEqual(len({p["bioguide"] for p in d["positions"]}), 100)

    def test_shared_surnames_need_the_state_and_strangers_are_never_guessed(self):
        roster = usrec.Roster(store(), 119)
        self.assertIsNone(roster.find("Scott"))
        self.assertEqual(roster.find("Scott", "SC")[1], "Tim Scott")
        self.assertEqual(roster.find("King")[1], "Angus S. King, Jr.")
        self.assertEqual(roster.find("Lujan")[1], "Ben Ray Luján")
        self.assertEqual(roster.find("Smith")[1], "Tina Smith")
        self.assertIsNone(roster.find("Nobody"))


def legislator(bio, first, last, terms, full=None, lis=None):
    """A congress-legislators record: terms are (state, party, start, end)."""
    name = {"first": first, "last": last}
    if full:
        name["official_full"] = full
    return {"id": {"bioguide": bio, "lis": lis},
            "name": name,
            "terms": [{"type": "sen", "state": st, "party": party, "start": s, "end": e}
                      for st, party, s, e in terms]}


def term_roster(senators=SENATORS, start="2025-01-03", end="2031-01-03"):
    """Every senator of SENATORS in office from `start` to `end`."""
    recs = []
    for i, (name, state, party) in enumerate(senators):
        last = name.replace(", Jr.", "").split()[-1]
        if name in ("Catherine Cortez Masto", "Chris Van Hollen", "Lisa Blunt Rochester",
                    "Shelley Moore Capito", "Margaret Wood Hassan", "Ben Ray Luján"):
            last = {"Catherine Cortez Masto": "Cortez Masto", "Chris Van Hollen": "Van Hollen",
                    "Lisa Blunt Rochester": "Blunt Rochester",
                    "Shelley Moore Capito": "Capito", "Margaret Wood Hassan": "Hassan",
                    "Ben Ray Luján": "Luján"}[name]
        full_party = {"D": "Democrat", "R": "Republican", "I": "Independent"}[party]
        recs.append(legislator("X{0:06d}".format(i), name.split()[0], last,
                               [(state, full_party, start, end)], full=name,
                               lis="S{0:03d}".format(i)))
    return usrec.TermRoster(usrec.senate_terms(recs))


class TermRosterTests(unittest.TestCase):
    """Past Congresses (18 November 2026): names matched to the senators in
    office on the day, from the congress-legislators terms."""

    RECORDS = [
        legislator("B000944", "Sherrod", "Brown",
                   [("OH", "Democrat", "2007-01-04", "2013-01-03"),
                    ("OH", "Democrat", "2013-01-03", "2019-01-03")], full="Sherrod Brown"),
        legislator("B001268", "Scott", "Brown", [("MA", "Republican", "2010-02-04", "2013-01-03")]),
        legislator("K000384", "Tim", "Kaine", [("VA", "Democrat", "2013-01-03", "2019-01-03")],
                   full="Timothy M. Kaine"),
        legislator("W000437", "Roger", "Wicker", [("MS", "Republican", "2007-12-31", "2013-01-03")],
                   full="Roger F. Wicker"),
        # A House term never puts anyone on the Senate roster.
        {"id": {"bioguide": "H000001"}, "name": {"first": "Hugh", "last": "Kaine"},
         "terms": [{"type": "rep", "state": "VA", "party": "Democrat",
                    "start": "2011-01-05", "end": "2013-01-03"}]},
    ]

    def roster(self):
        return usrec.TermRoster(usrec.senate_terms(self.RECORDS))

    def test_only_senators_in_office_that_day(self):
        day = self.roster().on("2012-06-12")
        self.assertIsNone(day.find("Kaine"))              # sworn in 2013; the House Kaine never
        self.assertEqual(day.find("Wicker")[0], "W000437")
        self.assertEqual(self.roster().on("2014-03-04").find("Kaine")[0], "K000384")
        self.assertIsNone(self.roster().on("2014-03-04").find("Wicker"))  # term ended

    def test_two_browns_need_the_state_one_brown_does_not(self):
        day = self.roster().on("2011-03-01")
        self.assertIsNone(day.find("Brown"))
        self.assertEqual(day.find("Brown", "MA")[0], "B001268")
        self.assertEqual(day.find("Brown", "OH")[0], "B000944")
        # Before Scott Brown was sworn in, "Brown" is Sherrod Brown alone.
        self.assertEqual(self.roster().on("2010-01-20").find("Brown")[0], "B000944")

    def test_the_terms_party_and_state_are_stored_not_todays(self):
        bio, name, state, party, _lis = self.roster().on("2011-03-01").find("Brown", "MA")
        self.assertEqual((name, state, party), ("Scott Brown", "MA", "R"))

    def test_both_fixture_votes_resolve_on_the_day(self):
        day = term_roster().on("2026-09-30")
        for name in (PID + "-pt1-PgS5199", PID + "-pt1-PgS5199-3"):
            (d,) = usrec.parse_record_votes(text(name))
            self.assertEqual(usrec.resolve(d, day), [])
            self.assertEqual(len({p["bioguide"] for p in d["positions"]}), 100)

    def test_nobody_is_in_office_outside_the_terms(self):
        (d,) = usrec.parse_record_votes(text(PID + "-pt1-PgS5199"))
        self.assertEqual(len(usrec.resolve(d, term_roster().on("2024-06-01"))), 100)

    def test_a_history_day_is_stored_with_no_senators_in_the_store(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        stored, _ours, _gaps = usrec.read_day(conn, day_client(), {"packageId": PID,
                                                                    "dateIssued": "2026-09-30"},
                                              term_roster(), TAX, WL, "2026-10-30",
                                              log=lambda *a: None)
        self.assertEqual(stored, 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_votes WHERE "
                                      "division_key='senate-119-2-253'").fetchone()[0], 100)
        row = conn.execute("SELECT m.name, m.chamber, v.party, v.state FROM us_votes v JOIN "
                           "us_members m USING (bioguide) WHERE v.division_key='senate-119-2-253' "
                           "AND m.bioguide='X000006'").fetchone()
        self.assertEqual(row, ("Angus S. King, Jr.", "senate", "I", "ME"))

    def test_history_pull_reads_the_terms_once_and_says_when_the_clock_stops(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        asked, lines = [], []

        class TermsClient(FakeClient):
            def get_json(self, url, feed, slug, archive=True, **kw):
                asked.append(url)
                return []

        class Spent:
            seconds = 60.0

            def exhausted(self):
                return True

            def disclose(self, what, done):
                return "  time budget (60s) reached after {0} {1}; the rest drains".format(
                    done, what)

        client = TermsClient({})
        orig = rec.list_days_sitemap
        rec.list_days_sitemap = lambda c, s, u: [{"packageId": PID, "dateIssued": "2026-09-30"}]
        try:
            got = usrec.pull(conn, client, "2026-10-30", since="2010-01-01", until="2010-12-31",
                             tax=TAX, wl=WL, log=lines.append, budget=Spent(), history=True)
        finally:
            rec.list_days_sitemap = orig
        self.assertEqual(got, (0, 0, 0))
        self.assertEqual(asked, [usrec.MEMBERS_CURRENT, usrec.MEMBERS_HISTORICAL])
        self.assertTrue(any("time budget" in x for x in lines))

    def test_the_plan_reads_the_senate_years_before_2025(self):
        from src import history_plans
        plan = history_plans.all_plans()[("us", "votes")]
        senate = [p for p in plan.periods if p.label.startswith("senate-")]
        self.assertEqual([p.label for p in senate][0], "senate-2024")
        self.assertEqual([p.label for p in senate][-1], "senate-2009")
        self.assertIn("--history", senate[0].argv)


class PullTests(unittest.TestCase):
    def test_a_day_is_stored_from_the_record_and_marked(self):
        conn, client = store(), day_client()
        stored, ours, gaps = usrec.read_day(conn, client, {"packageId": PID,
                                                           "dateIssued": "2026-09-30"},
                                            usrec.Roster(conn, 119), TAX, WL, "2026-10-30",
                                            log=lambda *a: None)
        # Votes 254 (PgS5199-2) and 256 (on S5241) are not in these fixtures.
        self.assertEqual(stored, 2)
        row = conn.execute("SELECT chamber, congress, session, roll, date, bill_key, yeas, nays, "
                           "record_source FROM us_divisions WHERE division_key='senate-119-2-253'"
                           ).fetchone()
        self.assertEqual(row, ("senate", 119, 2, 253, "2026-09-30", "119/hr/7008", 53, 47, "crec"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_votes WHERE "
                                      "division_key='senate-119-2-253'").fetchone()[0], 100)
        self.assertEqual(conn.execute("SELECT position FROM us_votes v JOIN us_members m "
                                      "USING (bioguide) WHERE v.division_key='senate-119-2-253' "
                                      "AND m.name='Tim Scott'").fetchone()[0], "Yea")
        # The Digest counted four; the Record pages read printed two: a gap.
        self.assertEqual(gaps, 1)
        self.assertIn("Digest counts 4", conn.execute("SELECT detail FROM gaps").fetchone()[0])

    def test_a_day_already_held_costs_two_requests(self):
        conn = store()
        for roll in (253, 254, 255, 256):
            conn.execute("INSERT INTO us_divisions (division_key, chamber, congress, session, "
                         "roll) VALUES (?, 'senate', 119, 2, ?)",
                         ("senate-119-2-{0}".format(roll), roll))
        client = day_client()
        self.assertEqual(usrec.read_day(conn, client, {"packageId": PID, "dateIssued": "2026-09-30"},
                                        usrec.Roster(conn, 119), TAX, WL, "2026-10-30"), (0, 0, 0))
        self.assertEqual(len(client.asked), 2)

    def test_senate_gov_replaces_a_record_copy(self):
        conn, client = store(), day_client()
        usrec.read_day(conn, client, {"packageId": PID, "dateIssued": "2026-09-30"},
                       usrec.Roster(conn, 119), TAX, WL, "2026-10-30", log=lambda *a: None)
        usr.drop_record_copy(conn, "senate-119-2-253")
        self.assertIsNone(conn.execute("SELECT 1 FROM us_divisions WHERE "
                                       "division_key='senate-119-2-253'").fetchone())
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_votes WHERE "
                                      "division_key='senate-119-2-253'").fetchone()[0], 0)
        # A senate.gov row is never dropped.
        usr.drop_record_copy(conn, "senate-119-2-252")
        self.assertIsNotNone(conn.execute("SELECT 1 FROM us_divisions WHERE "
                                          "division_key='senate-119-2-252'").fetchone())

    def test_pull_senate_reads_a_record_copy_again(self):
        conn = store()
        conn.execute("INSERT INTO us_divisions (division_key, chamber, congress, session, roll, "
                     "question, record_source) VALUES ('senate-119-1-11', 'senate', 119, 1, 11, "
                     "'from the Record', 'crec')")
        with open(os.path.join(ROOT, "tests", "fixtures", "us_senate", "vote_119_1_00011.xml"),
                  "rb") as fh:
            vote = fh.read()
        menu = (b"<vote_summary><votes><vote><vote_number>00011</vote_number><issue></issue>"
                b"</vote></votes></vote_summary>")

        class SenateClient(FakeClient):
            def get_json(self, url, feed, slug, archive=True, **kw):
                return []

        client = SenateClient({usr.SENATE_MENU.format(119, 1): menu,
                               usr.SENATE_MENU.format(119, 2): b"<vote_summary/>",
                               usr.SENATE_VOTE.format(119, 1, 11): vote})
        usr.pull_senate(conn, client, "2026-10-30", congress=119, tax=TAX, wl=WL,
                        log=lambda *a: None)
        self.assertIn(usr.SENATE_VOTE.format(119, 1, 11), client.asked)
        row = conn.execute("SELECT question, record_source FROM us_divisions "
                           "WHERE division_key='senate-119-1-11'").fetchone()
        self.assertNotEqual(row[0], "from the Record")
        self.assertIsNone(row[1])

    def test_a_refused_mods_is_a_gap(self):
        conn = store()
        client = FakeClient({rec.MODS.format(PID): FetchError(rec.MODS.format(PID), usrec.FEED,
                                                              "x", 4, "HTTP 503")})
        self.assertEqual(usrec.read_day(conn, client, {"packageId": PID, "dateIssued": "2026-09-30"},
                                        usrec.Roster(conn, 119), TAX, WL, "2026-10-30"), (0, 0, 1))


class JsonClient(FakeClient):
    """watch.vote answers: url -> dict (or an exception)."""

    def get_json(self, url, feed, slug, archive=True, **kw):
        return self.get_bytes(url, feed, slug)


def wv_list(*votes):
    return {"votes": [{"id": 1192026000 + roll, "date": date + "T14:30:00-04:00",
                       "chamber": "senate", "congress": 119, "voteNumber": roll,
                       "question": "On the Motion"} for roll, date in votes],
            "count": len(votes), "offset": 0, "limit": 100}


def wv_positions(roll, question, yeas, total=100, position="Yea"):
    out = []
    for i, (name, state, party) in enumerate(SENATORS[:total]):
        pos = "Yea" if i < yeas else "Nay"
        out.append({"bioguideId": "X{0:06d}".format(i), "name": name, "party": party,
                    "state": state, "position": position if i == 0 else pos})
    return {"vote": {"id": 1192026000 + roll, "key": "119-2026-s{0}".format(roll),
                     "congress": 119, "session": 2, "chamber": "senate", "voteNumber": roll,
                     "date": "2026-09-30", "question": question, "result": "Motion Rejected"},
            "positions": out, "count": len(out), "total": 100, "page": 1, "pageSize": 100,
            "pageCount": 1}


class WatchVoteTests(unittest.TestCase):
    def client(self, **answers):
        pages = {usrec.WV_LIST.format(119, 0): wv_list((256, "2026-09-30"), (255, "2026-09-30"),
                                                       (254, "2026-09-30"), (252, "2026-09-29"),
                                                       (1, "2025-01-03"))}
        for roll in (254, 256):
            pages[usrec.WV_POSITIONS.format(1192026000 + roll, 1)] = wv_positions(
                roll, "On the Cloture Motion H.R. 7008", 53)
        pages.update(answers)
        return JsonClient(pages)

    def test_missing_roll_calls_of_the_session_only(self):
        conn = store()
        conn.execute("INSERT INTO us_divisions (division_key, chamber, congress, session, roll) "
                     "VALUES ('senate-119-2-255', 'senate', 119, 2, 255)")
        todo = usrec.wv_missing(conn, self.client(), "2026-10-31")
        # Oldest first; 252 and 255 are held, and vote 1 is the first session's.
        self.assertEqual([t[1] for t in todo], [254, 256])

    def test_stored_and_marked_and_counted_from_positions(self):
        conn = store()
        conn.execute("INSERT INTO us_divisions (division_key, chamber, congress, session, roll) "
                     "VALUES ('senate-119-2-255', 'senate', 119, 2, 255)")
        stored, _ours, gaps = usrec.fill_from_watch_vote(conn, self.client(), "2026-10-31",
                                                         TAX, WL, log=lambda *a: None)
        self.assertEqual((stored, gaps), (2, 0))
        row = conn.execute("SELECT date, bill_key, yeas, nays, result, record_source FROM "
                           "us_divisions WHERE division_key='senate-119-2-254'").fetchone()
        self.assertEqual(row, ("2026-09-30", "119/hr/7008", 53, 47, "Motion Rejected",
                               "watchvote"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_votes WHERE "
                                      "division_key='senate-119-2-254'").fetchone()[0], 100)
        # senate.gov's file replaces a watch.vote copy too.
        usr.drop_record_copy(conn, "senate-119-2-254")
        self.assertIsNone(conn.execute("SELECT 1 FROM us_divisions WHERE "
                                       "division_key='senate-119-2-254'").fetchone())

    def test_a_short_or_strange_answer_stores_nothing(self):
        conn = store()
        conn.execute("INSERT INTO us_divisions (division_key, chamber, congress, session, roll) "
                     "VALUES ('senate-119-2-255', 'senate', 119, 2, 255)")
        client = self.client(**{
            usrec.WV_POSITIONS.format(1192026254, 1): wv_positions(254, "Q", 50, total=99),
            usrec.WV_POSITIONS.format(1192026256, 1): wv_positions(256, "Q", 50,
                                                                   position="Smith")})
        stored, _ours, gaps = usrec.fill_from_watch_vote(conn, client, "2026-10-31", TAX, WL,
                                                         log=lambda *a: None)
        self.assertEqual((stored, gaps), (0, 2))
        self.assertIsNone(conn.execute("SELECT 1 FROM us_divisions WHERE roll IN (254, 256)"
                                       ).fetchone())

    def test_the_limit_leaves_the_rest_for_the_next_run(self):
        conn = store()
        usrec.fill_from_watch_vote(conn, self.client(), "2026-10-31", TAX, WL, limit=1,
                                   log=lambda *a: None)
        self.assertEqual([r for (r,) in conn.execute(
            "SELECT roll FROM us_divisions WHERE record_source='watchvote'")], [254])

    def test_a_refused_list_is_one_gap(self):
        conn = store()
        url = usrec.WV_LIST.format(119, 0)
        client = JsonClient({url: FetchError(url, usrec.WV_FEED, "x", 1, "HTTP 403")})
        self.assertEqual(usrec.fill_from_watch_vote(conn, client, "2026-10-31", TAX, WL,
                                                    log=lambda *a: None), (0, 0, 1))


if __name__ == "__main__":
    unittest.main()
