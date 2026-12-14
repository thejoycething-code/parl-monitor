"""Yukon Hansard speeches (src/ingest/prov_yt_hansard.py), from the sittings of
29 October 2026 (36-1, No. 52) and 6 March 2025 (35-1, No. 224), and the Recent Hansard by Date listing, as the
Mac Mini fetched them on 10 November 2026. The PDF's text is the fixture
(pypdf's reading, as prov_fetch.pdf_text gives it)."""
import gzip
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_classify as pc, prov_names as pn, prov_speeches as sp, prov_store as ps  # noqa: E402
from src.ingest import prov_yt as yt, prov_yt_hansard as h  # noqa: E402
from src.prov_fetch import Context, Unreadable  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov")
URL = "https://yukonassembly.ca/sites/default/files/hansard/36-1-52.pdf"


def gz(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def roster_conn():
    conn = db.init_db(db.connect(":memory:"))
    with open(os.path.join(FIX, "yt_mlas.html"), encoding="utf-8") as fh:
        rows = yt.parse_roster(fh.read())
    for r in rows:
        ps.upsert_member(conn, "yt", r["key"], name=r["name"], surname=r["surname"], given=r["given"],
                         riding=r["riding"], party=r["party"], sitting=1)
        ps.replace_terms(conn, "yt", r["key"], [{"legislature": 36, "party": r["party"],
                                                  "riding": r["riding"], "party_dated": 0}],
                         "roster", legislature=36)
    return conn


class ParseDay(unittest.TestCase):
    def setUp(self):
        self.turns = h.parse_day(gz("yt_hansard_36-1-52.txt.gz"))

    def test_turns_rubrics_and_subjects(self):
        self.assertEqual(len(self.turns), 319)
        self.assertEqual(sum(sp.is_chair(t["label"]) for t in self.turns), 40)
        rubrics = {t["rubric"] for t in self.turns}
        self.assertTrue({"Oral Question Period", "Members’ Statements", "Committee Of The Whole"} <= rubrics)
        subjects = {t["subject"] for t in self.turns if t["subject"]}
        # A heading printed over two lines is one subject.
        self.assertIn("Question — Yukon First Nation representation in public service", subjects)
        self.assertIn("Bill No. 205, Third Appropriation Act 2025-26 — Third Reading", subjects)
        self.assertIn("205", {t["bill"] for t in self.turns})

    def test_a_turn_runs_to_the_next_label_and_polls_are_not_speech(self):
        gerle = [t for t in self.turns if t["label"] == "Adam Gerle"][0]
        self.assertEqual(gerle["subject"], "Statement — Road safety during Halloween")
        text = " ".join(gerle["paras"])
        self.assertTrue(text.startswith("As Halloween approaches, children across the Yukon"))
        self.assertIn("carry flashlights", text)
        self.assertFalse([t for t in self.turns if " ".join(t["paras"]).strip() in ("Agree.", "Disagree.")])
        # "My question is:" inside a speech is not a label.
        self.assertFalse([t for t in self.turns if t["label"].startswith("My ")])


class ParseTheThirtyFifth(unittest.TestCase):
    """The 35th Legislature printed "Hon. Mr. Clarke" and "Ms. White" and
    "Question re:" headings (No. 224, 6 March 2025)."""

    def setUp(self):
        self.turns = h.parse_day(gz("yt_hansard_35-1-224.txt.gz"))

    def test_titled_labels_take_the_front_matters_full_name(self):
        hints = {t["label"]: t.get("hint") for t in self.turns}
        self.assertEqual(hints["Hon. Mr. Clarke"], "Nils Clarke")
        self.assertEqual(hints["Mr. Dixon"], "Currie Dixon")
        self.assertIn("Question re: Economic outlook", {t["subject"] for t in self.turns})

    def test_every_member_turn_resolves_against_the_past_members(self):
        conn = db.init_db(db.connect(":memory:"))
        ctx = Context(conn, None, "yt", log=lambda *a: None)
        ctx.text = lambda url, slug: gz("yt_past_members.html.gz")
        yt.fetch_past_members(ctx, 35)
        day = {"key": "yt-35-1-2025-03-06", "date": "2025-03-06", "legislature": 35,
               "session": 1, "url": URL, "document": URL}
        t = sp.store_day(ctx, day, self.turns, h.resolver(ctx), pc.load_taxonomy(), pc.load_watchlist("yt"))
        self.assertEqual((t["members"], t["resolved"], t["status"]), (47, 47, "ok"))


class ListAndRead(unittest.TestCase):
    def test_the_listing_gives_the_sessions_sittings_by_date(self):
        ctx = mock.Mock()
        ctx.text.return_value = gz("yt_hansard_listing.html.gz")
        days = h.list_days(ctx, "36-1")
        self.assertEqual(days[-1]["url"], URL)
        self.assertEqual(days[-1]["date"], "2026-10-29")
        self.assertEqual(len({d["key"] for d in days}), len(days))
        self.assertTrue(all(d["url"].split("/")[-1].startswith("36-1-") for d in days))
        self.assertEqual(len(h.list_days(ctx, "35-1")) > 100, True)

    def test_a_pdf_cut_before_the_adjournment_is_read_again(self):
        ctx = mock.Mock()
        ctx.bytes.return_value = b"%PDF stand-in"
        full = gz("yt_hansard_36-1-52.txt.gz")
        day = {"key": "yt-36-1-2026-10-29", "url": URL}
        with mock.patch.object(h, "pdf_text", return_value=full):
            turns, problems = h.read_day(ctx, day)
        self.assertEqual((len(turns), problems), (319, []))
        with mock.patch.object(h, "pdf_text", return_value=full[:len(full) // 2]):
            with self.assertRaises(Unreadable):
                h.read_day(ctx, day)


class HowTheHouseAdjourned(unittest.TestCase):
    def test_the_printed_forms(self):                # complete PDFs stored unreadable until 13 December 2026
        for line in ("The House adjourned at 5:30 p.m.", "The House adjourned 5:29 p.m.", "The house adjourned at 5:30 p.m.",
                     "The Housed adjourned at 5:22 p.m."):
            self.assertTrue(h._ADJOURNED.match(line), line)
        self.assertFalse(h._ADJOURNED.match("The House adjourned debate on Motion No. 5."))


class StoreDay(unittest.TestCase):
    def test_every_member_turn_resolves(self):
        conn = roster_conn()
        ctx = Context(conn, None, "yt", log=lambda *a: None)
        day = {"key": "yt-36-1-2026-10-29", "date": "2026-10-29", "legislature": 36,
               "session": 1, "url": URL, "document": URL}
        turns = h.parse_day(gz("yt_hansard_36-1-52.txt.gz"))
        t = sp.store_day(ctx, day, turns, h.resolver(ctx), pc.load_taxonomy(), pc.load_watchlist("yt"))
        self.assertEqual(t["members"], 319 - 40)
        self.assertEqual(t["resolved"], t["members"])
        self.assertEqual(t["status"], "ok")


FRONT = """YUKON LEGISLATIVE ASSEMBLY
SPEAKER — Hon. Nils Clarke, MLA, Riverdale North
CABINET MINISTERS
NAME CONSTITUENCY PORTFOLIO
Hon. Sandy Silver Klondike Premier
Hon. Jeanie Dendys Mountainview Minister of Tourism and Culture
{private}OFFICIAL OPPOSITION
 Yukon Party
Stacey Hassard Leader of the Official Opposition
 Pelly-Nisutlin
 THIRD PARTY
 New Democratic Party
 Liz Hanson Leader of the Third Party
  Whitehorse Centre
{independent} LEGISLATIVE STAFF
 Deputy Clerk Linda Kolody
Published under the authority of the Speaker of the Yukon Legislative Assembly
Yukon Party
"""
PRIVATE = "GOVERNMENT PRIVATE MEMBERS\n Yukon Liberal Party\n Ted Adel Copperbelt North\n Don Hutton Mayo-Tatchun\n"


class PartyList(unittest.TestCase):
    """The front matter dates each Member's party (14 December 2026)."""
    MEMBERS = {"silver": ("Sandy", ["Silver"]), "mclean": ("Jeanie", ["McLean", "Dendys"]),
               "adel": ("Ted", ["Adel"]), "hutton": ("Don", ["Hutton"]), "hassard": ("Stacey", ["Hassard"]),
               "hanson": ("Elizabeth", ["Hanson"]), "nils": ("Nils", ["Clarke"])}

    def read(self, private=PRIVATE, independent="", rosters=None):
        blocks = h.parse_party_list(FRONT.format(private=private, independent=independent))
        return h.resolve_party_list(blocks, self.MEMBERS, rosters or {})

    def test_each_caucus_and_the_cabinet(self):
        found, problems = self.read()
        self.assertEqual(problems, [])
        self.assertEqual(found, {"silver": "Yukon Liberal Party", "mclean": "Yukon Liberal Party",
                                 "adel": "Yukon Liberal Party", "hutton": "Yukon Liberal Party",
                                 "hassard": "Yukon Party", "hanson": "New Democratic Party"})

    def test_a_cabinet_with_no_private_members_takes_the_rosters_party_or_none(self):
        one = {"silver": "Yukon Liberal Party", "mclean": "Yukon Liberal Party"}
        self.assertEqual(self.read(private="", rosters=one)[0]["silver"], "Yukon Liberal Party")
        found, problems = self.read(private="", rosters=dict(one, mclean="Yukon Party"))
        self.assertNotIn("silver", found)
        self.assertEqual(len(problems), 1)

    def test_a_member_under_two_parties_gets_none(self):
        found, problems = self.read(independent="INDEPENDENT MEMBER\n Don Hutton Mayo-Tatchun\n")
        self.assertNotIn("hutton", found)
        self.assertEqual(problems, ["hutton is listed under two parties"])

    def test_the_days_before_the_list_take_the_reviewed_parties(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        for leg, key, party in ((32, "brad-cathers", "Yukon Party"), (33, "darius-elias", "Yukon Party"),
                                (33, "sandy-silver", "Liberal Party")):
            ps.upsert_member(conn, "yt", key, surname=key.split("-")[-1].title())
            ps.replace_terms(conn, "yt", key, [{"legislature": leg, "party": party, "party_dated": 0}],
                             "past-members", legislature=leg)
        h.fill_reviewed_parties(conn)
        h.fill_reviewed_parties(conn)                                  # again changes nothing
        r = pn.Resolver.from_conn(conn, "yt")
        for key, leg, date, party in (
                ("brad-cathers", 32, "2010-11-02", "Independent"), ("brad-cathers", 32, "2011-06-29", None),
                ("brad-cathers", 32, "2011-09-01", "Yukon Party"), ("todd-hardy", 32, "2010-05-11", "New Democratic Party"),
                ("darius-elias", 33, "2012-05-01", "Yukon Liberal Party"), ("darius-elias", 33, "2012-08-17", None),
                ("darius-elias", 33, "2012-11-01", "Independent"), ("sandy-silver", 33, "2013-05-16", "Yukon Liberal Party"),
                ("sandy-silver", 33, "2015-05-16", None)):
            self.assertEqual(r.party_at(key, date, leg), party, (key, date))

    def test_a_hansard_without_the_list(self):
        self.assertEqual(h.parse_party_list("Yukon Legislative Assembly\nSpeaker: I will now call the House"), [])

    def test_a_change_of_party_is_dated_on_the_votes(self):
        conn = db.init_db(db.connect(":memory:"))
        ps.ensure_schema(conn)
        ps.upsert_member(conn, "yt", "don-hutton", name="Don Hutton", surname="Hutton", given="Don")
        ps.replace_terms(conn, "yt", "don-hutton", [{"legislature": 34, "party": "Independent", "riding": "Mayo-Tatchun",
                                                     "start": None, "end": None, "party_dated": 0}], "past-members",
                         legislature=34)
        out = PRIVATE.replace(" Don Hutton Mayo-Tatchun\n", "")
        h.store_party_list(conn, FRONT.format(private=PRIVATE, independent=""), "2020-12-22", 34, 3)
        h.store_party_list(conn, FRONT.format(private=out, independent="INDEPENDENT\n Don Hutton Mayo-Tatchun\n"),
                           "2021-03-10", 34, 3)
        res = pn.Resolver.from_conn(conn, "yt")
        self.assertEqual([res.party_at("don-hutton", d, 34) for d in ("2020-12-22", "2021-02-01", "2021-03-10")],
                         ["Yukon Liberal Party", None, "Independent"])


if __name__ == "__main__":
    unittest.main()
