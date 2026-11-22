"""Nunavut: members from each Hansard's members page, the rare recorded votes
by surname, speeches (src/ingest/prov_nu.py, src/ingest/prov_nu_hansard.py).
Fixtures, as prov_fetch.pdf_text reads them: the final Hansard of 4 November
2003 (1st Assembly, 6th Session: two recorded votes on the Human Rights Act),
the unedited Blues of 5 November 2026 (7th Assembly, 2nd Session), and the
first page of the Hansard listing."""

import gzip
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_store as ps  # noqa: E402
from src.ingest import prov_nu as nu  # noqa: E402
from src.prov_fetch import Context  # noqa: E402
from tests.test_prov_nt import _Client  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov")
URL_2003 = nu.BASE + "/sites/default/files/Hansard_20031104.pdf"
URL_2026 = nu.BASE + "/sites/default/files/2026-11/20261105_Blues_English_0.pdf"


def fxz(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def text_2003():
    return fxz("nu_hansard_20031104.txt.gz")


def text_2026():
    return fxz("nu_blues_20261105.txt.gz")


class SessionBetween(unittest.TestCase):
    def test_the_session_around_a_day_that_prints_none(self):
        conn = db.init_db(db.connect(":memory:"))
        for key, d, leg, sess in (("nu-6-2-2025-02-27", "2025-02-27", 6, 2), ("nu-6-2-2025-03-03", "2025-03-03", 6, 2),
                                  ("nu-7-1-2025-12-01", "2025-12-01", 7, 1)):
            conn.execute("INSERT INTO prov_speech_sittings (sitting_key, prov, legislature, session, date) "
                         "VALUES (?,?,?,?,?)", (key, "nu", leg, sess, d))
        self.assertEqual(nu.session_between(conn, "2025-02-28"), (6, 2))
        self.assertEqual(nu.session_between(conn, "2025-06-01"), (None, None))   # between two sessions


class Scanned(unittest.TestCase):
    def test_ocr_only_when_the_text_layer_is_near_empty(self):
        raw = b"%PDF-" + b"x" * 315000
        thin = "UNEDITED TRANSCRIPT, THURSDAY, MARCH 5, 2026"
        pages = [(1, "Nunavut Hansard page one"), (2, ">> House adjourns 17:15")]
        self.assertEqual(nu.scanned_text(raw, thin, ocr_pages=pages),
                         "Nunavut Hansard page one\n=====PAGE\n>> House adjourns 17:15")
        full = "y" * 200000
        self.assertEqual(nu.scanned_text(raw, full, ocr_pages=pages), full)


class HouseRose(unittest.TestCase):
    def test_closing_lines(self):
        self.assertTrue(nu.house_rose(">> House concludes at 15:54"))
        self.assertTrue(nu.house_rose("The House stands adjourned until 1:30"))
        # The Blues of 28 October 2026.
        self.assertTrue(nu.house_rose("Thank you.\n>>House adjourns 17:15\n"))
        self.assertFalse(nu.house_rose("Item 12: Oral Questions\nQuestion 1"))
        self.assertTrue(nu.house_rose(text_2026()))


class Listing(unittest.TestCase):
    def test_english_days(self):
        days = nu.list_days(fxz("nu_hansard_listing_p0.html.gz"))
        self.assertEqual(days[0], {"date": "2026-11-05", "url": URL_2026, "final": False})
        self.assertEqual(len({d["date"] for d in days}), len(days))
        self.assertFalse([d for d in days if "inuktitut" in d["url"].lower()])

    def test_final_hansard_over_the_blues(self):
        html = ('<a href="/files/20031104_Blues_English.pdf">November 4, 2003</a>'
                '<a href="/files/Hansard_20031104.pdf">November 4, 2003</a>'
                '<a href="/files/Hansard_20031104_Inuktitut.pdf">November 4, 2003</a>')
        (day,) = nu.list_days(html)
        self.assertEqual((day["date"], day["final"]), ("2003-11-04", True))
        self.assertTrue(day["url"].endswith("/Hansard_20031104.pdf"))


class Cover(unittest.TestCase):
    def test_2026_members_and_speaker(self):
        text = text_2026()
        self.assertEqual(nu.session_of(text), (7, 2))
        cover = nu.parse_cover(text)
        self.assertEqual(cover["speaker"]["key"], "david-joanasie")
        self.assertEqual(len(cover["members"]), 21)            # 22 seats: 21 and the Speaker
        names = {m["name"] for m in cover["members"]}
        self.assertIn("Cecile Nelvana Lyall", names)
        self.assertIn("John Main", names)

    def test_2003_members_and_speaker(self):
        text = text_2003()
        self.assertEqual(nu.session_of(text), (1, 6))
        cover = nu.parse_cover(text)
        self.assertEqual(cover["speaker"]["key"], "kevin-o-brien")
        self.assertEqual(len(cover["members"]), 18)


class Votes(unittest.TestCase):
    def setUp(self):
        self.text = text_2003()
        self.divs = nu.parse_votes(self.text)
        self.resolver = nu.SurnameResolver(nu.parse_cover(self.text))

    def test_two_votes_both_tally(self):
        self.assertEqual([(d["yeas"], d["nays"], d["abstentions"]) for d in self.divs], [(6, 9, 1), (10, 8, 0)])
        for d in self.divs:
            votes, ok, note = nu.nt.resolve_division(d, self.resolver)
            self.assertTrue(ok, (d["seq"], note))
            self.assertEqual(len(votes), d["yeas"] + d["nays"] + d["abstentions"])

    def test_amendment_and_third_reading(self):
        amend, third = self.divs
        self.assertEqual(amend["vote_on"], "amendment")
        self.assertIn("sexual orientation", amend["question"])
        self.assertEqual((third["bill_number"], third["stage"]), ("12", "Third Reading"))
        self.assertIn("Human Rights Act", third["question"])

    def test_2026_sitting_has_none(self):
        self.assertEqual(nu.parse_votes(text_2026()), [])

    def test_surname_resolution(self):
        self.assertIsNone(self.resolver.resolve("Mr. Nobody")[0])


class Collect(unittest.TestCase):
    def test_collect_stores_the_day(self):
        conn = db.init_db(db.connect(":memory:"))
        listing = '<a href="/sites/default/files/Hansard_20031104.pdf">November 4, 2003</a>'
        pages = {nu.BASE + "/robots.txt": "User-agent: *\nDisallow: /admin/\n",
                 nu.LISTING: listing,
                 URL_2003: b"%PDF-1.7 stand-in: pdf_text is mocked"}
        ctx = Context(conn, _Client(pages), "nu", since="2003-11-04", until="2003-11-04", log=lambda *a: None)
        with mock.patch.object(nu, "pdf_text", return_value=text_2003()):
            stats = nu.collect(ctx)
        self.assertEqual((stats["days_read"], stats["divisions"], stats["tally_gaps"]), (1, 2, 0), ctx.gaps)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_votes WHERE division_key=?",
                                      (ps.division_key("nu", 1, 6, "2003-11-04", 2),)).fetchone()[0], 18)
        # An old sitting does not mark its members as sitting now.
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_members WHERE prov='nu' AND sitting=1")
                         .fetchone()[0], 0)
        with mock.patch.object(nu, "pdf_text", return_value=text_2003()):
            again = nu.collect(Context(conn, _Client(pages), "nu", since="2003-11-04", until="2003-11-04",
                                       log=lambda *a: None))
        self.assertEqual(again["days_read"], 0)


class Speeches(unittest.TestCase):
    def test_turns_and_resolution(self):
        from src import prov_classify as pc, prov_speeches as sp
        from src.ingest import prov_nu_hansard as h
        conn = db.init_db(db.connect(":memory:"))
        pages = {nu.BASE + "/robots.txt": "User-agent: *\nDisallow: /admin/\n",
                 URL_2026: b"%PDF-1.7 stand-in: pdf_text is mocked"}
        ctx = Context(conn, _Client(pages), "nu", log=lambda *a: None)
        day = {"key": "nu-2026-11-05", "date": "2026-11-05", "url": URL_2026, "document": URL_2026}
        with mock.patch.object(nu, "pdf_text", return_value=text_2026()):
            turns, problems = h.read_day(ctx, day)
        self.assertEqual((day["legislature"], day["session"]), (7, 2))
        main = next(t for t in turns if t["label"] == "Hon. John Main")
        self.assertEqual(main["hint"], "John Main")
        self.assertIn("Cecile Nelvana Lyall", {t.get("hint") for t in turns if "Lyall" in t["label"]})
        self.assertFalse([t for t in turns if t["label"].startswith("Speaker") and t.get("hint")])
        got = sp.store_day(ctx, day, turns, h.resolver(ctx), pc.load_taxonomy(), pc.load_watchlist("nu"))
        self.assertEqual(got["members"], got["resolved"], got)


if __name__ == "__main__":
    unittest.main()


class FinalReplacesBlues(unittest.TestCase):
    def test_a_day_read_from_the_blues_is_owed_once_the_final_is_listed(self):
        from src import prov_speeches as sp
        from src.ingest import prov_nu_hansard as h
        conn = db.init_db(db.connect(":memory:"))
        blues = nu.BASE + "/files/20031104_Blues_English.pdf"
        day = {"key": "nu-2003-11-04", "date": "2003-11-04", "url": blues, "legislature": 1, "session": 6}
        sp.store_sitting(conn, "nu", day, {}, "ok")
        self.assertTrue(sp.day_done(conn, "nu-2003-11-04"))
        listing = '<a href="/sites/default/files/Hansard_20031104.pdf">November 4, 2003</a>'
        pages = {nu.BASE + "/robots.txt": "User-agent: *\nDisallow: /admin/\n", nu.LISTING: listing}
        ctx = Context(conn, _Client(pages), "nu", since="2003-11-01", until="2003-11-30", log=lambda *a: None)
        (listed,) = h.list_days(ctx)
        self.assertEqual(listed["url"], URL_2003)
        self.assertFalse(sp.day_done(conn, "nu-2003-11-04"))


class OlderCover(unittest.TestCase):
    """2010 to 2019: the members page prints the Speaker, the Officers and
    the address, and the Members after them (backfill, 10 November 2026)."""

    TEXT = ("Nunavut Canada\nLEGISLATIVE ASSEMBLY OF NUNAVUT\n2nd Session 3rd Assembly\nHANSARD\n"
            "=====PAGE\nLegislative Assembly of Nunavut\n \nSpeaker\nHon. James Arreak\n(Uqqummiut)\n"
            "Officers\nClerk\nJohn Quirke\n \nDeputy Clerk\nNancy Tupik\nBox 1200\nIqaluit, Nunavut, X0A 0H0\n"
            "Website: www.assembly.nu.ca\nHon. Eva Aariak\n(Iqaluit East)\nPremier; Minister of Executive\n \n"
            "James Arvaluk\n(Tununiq)\n \nHon. Lorne Kusugak\n(Rankin Inlet South – Whale Cove)\n"
            "Minister of Energy\n \n=====PAGE\nTable of Contents\nOpening Prayer ..... 1138\n")

    def test_members_after_the_officers(self):
        cover = nu.parse_cover(self.TEXT)
        self.assertEqual(nu.session_of(self.TEXT), (3, 2))
        self.assertEqual(cover["speaker"]["key"], "james-arreak")
        self.assertEqual([m["key"] for m in cover["members"]], ["eva-aariak", "james-arvaluk", "lorne-kusugak"])
        self.assertNotIn("john-quirke", {m["key"] for m in cover["members"]})


class CommitteeClauseVote(unittest.TestCase):
    """26 October 2023: the Chair's clause vote on Bill 35, an abstention
    called as "Anyone standing up for abstentions?", the result said
    against-first, and the cover's "P.J. Akeeagok" read as "Pauloosie"."""

    COVER = ("Legislative Assembly of Nunavut \n \nSpeaker \nHon. Tony Akoak \n (Gjoa Haven) \nOfficers  \n"
             "Clerk \nJohn Quirke \nBox 1200 \nTel (867) 975-5000 Fax (867) 975-5190 Toll-Free (877) 334-7266  \n"
             "Hon. David Akeeagok \n(Quttiktuq)  \nMinister of Economic Development \n \nHon. P.J. Akeeagok \n"
             "(Iqaluit-Niaqunnguu) \nPremier \n \nJanet Brewster \n(Iqaluit-Sinaa) \n \nLorne Kusugak \n"
             "(Rankin Inlet South) \n \n=====PAGE\nTable of Contents\n")
    BODY = ("Bill 35 - An Act Respecting the Constituencies of Nunavut - Consideration in Committee\n"
            "Hon. Lorne Kusugak: Thank you, Mr. Chairman. I request a recorded vote. Chairman: Thank you. "
            "So that it's very clear, all those that are in favour of clause 2, please stand. Okay. Ms. Brewster. "
            "Mr. Pauloosie Akeeagok. All those opposed to clause 2, please stand up. Mr. David Akeeagok. "
            "Mr. Kusugak. We’re just tallying up the vote. Sorry, Mr. Speaker, Mr. Akoak. Anyone standing up "
            "for abstentions? Mr. Akoak. Abstentions. I had to make sure that this is right. There are 2 against "
            "clause 2; 2 for clause 2, and 1 abstention. Therefore, clause 2 is defeated.\n")

    def test_the_vote(self):
        text = self.COVER + self.BODY
        cover = nu.parse_cover(text)
        self.assertEqual(len(cover["members"]), 4)
        (d,) = nu.parse_votes(text)
        self.assertEqual((d["yeas"], d["nays"], d["abstentions"], d["result"]), (2, 2, 1, "defeated"))
        votes, ok, note = nu.nt.resolve_division(d, nu.SurnameResolver(cover))
        self.assertTrue(ok, note)
        self.assertEqual({v["member_key"]: v["position"] for v in votes},
                         {"janet-brewster": "Yea", "p-j-akeeagok": "Yea", "david-akeeagok": "Nay",
                          "lorne-kusugak": "Nay", "tony-akoak": "Abstain"})
