"""Prince Edward Island: members from each Hansard's cover, recorded
divisions from the Clerk's roll call, bills from the Order Paper, speeches
from the Hansard and the Question Period transcript (src/ingest/prov_pe.py,
src/ingest/prov_pe_hansard.py). Fixtures, as prov_fetch.pdf_text reads them:
the Hansard of 8 April 2026 (67th General Assembly, 3rd Session: one
division, Bill 104 at report stage), the Tuesday Order Paper and the
Question Period transcript of 10 November 2026."""

import gzip
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import prov_store as ps  # noqa: E402
from src.ingest import prov_pe as pe  # noqa: E402
from src.ingest import prov_pe_hansard as ph  # noqa: E402
from src.ingest import prov_pe_journal as pj  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov")


def fxz(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


HANSARD = fxz("pe_hansard_20260408.txt.gz")
ORDER_PAPER = fxz("pe_order_paper_20261110.txt.gz")
QP = fxz("pe_qp_20261110.txt.gz")
H2024 = fxz("pe_hansard_20240410.txt.gz")      # 67-1: no members table, Motion 102 defeated 6-16
H2022 = fxz("pe_hansard_20220301.txt.gz")      # 66-2: "Mr. Gallant:" labels, no brackets


class Index(unittest.TestCase):
    def test_the_listed_days_load_oldest_first(self):
        days = pe.load_index()
        self.assertGreaterEqual(len(days), 8)
        self.assertEqual([d["date"] for d in days], sorted(d["date"] for d in days))
        self.assertIn("2026-04-08", [d["date"] for d in pe.listed_days("2026-01-01", "2026-12-31")])

    def test_anything_but_a_dms_link_is_refused(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as fh:
            fh.write("hansard:\n  - {date: 2026-04-08, url: 'https://www.assembly.pe.ca/x.pdf'}\n")
        try:
            with self.assertRaises(ValueError):
                pe.load_index(fh.name)
        finally:
            os.unlink(fh.name)

    def test_a_missing_index_is_no_days(self):
        self.assertEqual(pe.load_index("/nonexistent/prov_pe_hansard.yaml"), [])


class Cover(unittest.TestCase):
    def test_session_and_date(self):
        self.assertEqual(pe.session_of(HANSARD), (67, 3))
        self.assertEqual(pe.day_date(HANSARD[:3000]), "2026-04-08")
        self.assertEqual(pe.session_of(QP), (67, 3))
        self.assertEqual(pe.day_date(QP[:1500]), "2026-11-10")

    def test_the_days_members_with_their_parties(self):
        cover = pe.parse_cover(HANSARD)
        self.assertEqual(cover["speaker"]["key"], "brad-trivers")
        self.assertEqual(len(cover["members"]), 25)
        by = {m["key"]: m for m in cover["members"]}
        self.assertEqual(by["rob-lantz"]["party"], "PC")
        self.assertEqual(by["rob-lantz"]["role"], "Premier")
        self.assertEqual(by["hal-perry"]["party"], "Liberal")
        self.assertEqual(by["peter-bevan-baker"]["party"], "Green")
        self.assertEqual(by["gilles-arsenault"]["party"], "Independent")
        # A name never runs across lines into the next column.
        self.assertTrue(all("\n" not in m["name"] for m in cover["members"]))


class OlderLayouts(unittest.TestCase):
    """The 2022 and 2024 Hansards (read on the Mini, 13 November 2026)."""

    def test_the_session_spelled_out(self):
        self.assertEqual(pe.ordinal_number("Sixty-sixth"), 66)
        self.assertEqual(pe.ordinal_number("67th"), 67)
        self.assertEqual(pe.ordinal_number("Seventieth"), 70)
        self.assertIsNone(pe.ordinal_number("Many"))
        self.assertEqual(pe.session_of(H2022), (66, 2))
        self.assertEqual(pe.session_of(H2024), (67, 1))

    def test_no_members_table_is_not_a_failure(self):
        self.assertEqual(pe.parse_cover(H2024)["members"], [])

    def test_the_stored_members_of_the_assembly_stand_in(self):
        from src import db
        conn = db.init_db(db.connect(":memory:"))
        ps.upsert_member(conn, "pe", "zack-bell", name="Zack Bell", given="Zack", surname="Bell")
        ps.see_on_cover(conn, "pe", "zack-bell", 67, "PC", "Charlottetown-Winsloe", "2025-11-18")
        cover = pe.stored_cover(conn, 67, "2025-11-20")
        self.assertEqual([m["key"] for m in cover["members"]], ["zack-bell"])
        self.assertEqual(pe.stored_cover(conn, 66, "2025-11-20")["members"], [])

    def test_a_member_who_left_does_not_stand_in_after_the_last_cover_he_was_on(self):
        """Steven Myers left Georgetown-Pownal; Brendan Curran won the seat.
        Undated, both stood in for every day of the 67th."""
        from src import db
        conn = db.init_db(db.connect(":memory:"))
        for key, name in (("steven-myers", "Steven Myers"), ("brendan-curran", "Brendan Curran")):
            given, surname = name.split()
            ps.upsert_member(conn, "pe", key, name=name, given=given, surname=surname)
        for d in ("2024-04-10", "2024-11-20"):
            ps.see_on_cover(conn, "pe", "steven-myers", 67, "PC", "Georgetown-Pownal", d)
        for d in ("2025-11-18", "2026-04-08"):
            ps.see_on_cover(conn, "pe", "brendan-curran", 67, "PC", "Georgetown-Pownal", d)
        keys = lambda d: [m["key"] for m in pe.stored_cover(conn, 67, d)["members"]]  # noqa: E731
        self.assertEqual(keys("2024-05-01"), ["steven-myers"])
        self.assertEqual(keys("2026-04-09"), ["brendan-curran"])
        self.assertEqual(keys("2023-01-01"), ["steven-myers"])     # before any cover: the earliest

    def test_a_defeated_motion_nays_first(self):
        votes = pe.parse_votes(H2024)
        self.assertEqual(len(votes), 1)
        v = votes[0]
        self.assertEqual((v["yeas"], v["nays"], v["result"]), (6, 16, "defeated"))
        self.assertIsNone(v["bill_number"])          # Bill 110 was named earlier; Motion 102 was voted
        self.assertTrue(v["question"].startswith("Motion 102: Demanding depth"))
        self.assertIn("Trivers", v["nay_labels"])

    def test_the_2022_speeches(self):
        turns = ph.parse_day(H2022)
        self.assertGreater(len(turns), 400)
        labels = {t["label"] for t in turns}
        self.assertIn("Premier King", labels)
        self.assertIn("Mr. Gallant", labels)


class TitledKeys(unittest.TestCase):
    def test_a_title_is_not_a_given_name(self):
        text = ("Member and Party Constituency (District) Other Responsibilities\n"
                "Bevan-Baker, Dr. Peter (G) New Haven-Rocky Point (17) Third Party House Leader\n")
        m = pe.parse_cover(text)["members"][0]
        self.assertEqual((m["key"], m["given"]), ("peter-bevan-baker", "Peter"))

    def test_a_titled_key_folds_into_the_plain_one(self):
        from src import db
        conn = db.init_db(db.connect(":memory:"))
        for key, given in (("dr-peter-bevan-baker", "Dr. Peter"), ("peter-bevan-baker", "Peter")):
            ps.upsert_member(conn, "pe", key, name=given + " Bevan-Baker", surname="Bevan-Baker", given=given)
            ps.replace_terms(conn, "pe", key, [{"legislature": 67, "party": "Green", "riding": "x"}], "hansard-cover",
                             legislature=67)
        conn.execute("INSERT INTO prov_speeches (prov, member_key) VALUES ('pe', 'dr-peter-bevan-baker')")
        self.assertEqual(pe.merge_titled(conn), ["dr-peter-bevan-baker"])
        keys = [r[0] for r in conn.execute("SELECT member_key FROM prov_members WHERE prov='pe'")]
        self.assertEqual(keys, ["peter-bevan-baker"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_member_terms WHERE prov='pe'").fetchone()[0], 1)
        self.assertEqual(conn.execute("SELECT member_key FROM prov_speeches").fetchone()[0], "peter-bevan-baker")


class Divisions(unittest.TestCase):
    def test_the_roll_call_of_bill_104(self):
        votes = pe.parse_votes(HANSARD)
        self.assertEqual(len(votes), 1)
        v = votes[0]
        self.assertEqual((v["bill_number"], v["stage"], v["result"]), ("104", "Report of the Committee", "carried"))
        self.assertEqual((v["yeas"], v["nays"]), (24, 0))
        self.assertEqual(len(v["yea_labels"]), 24)
        self.assertIn("Bevan-Baker", v["yea_labels"])

    def test_every_name_resolves_and_the_roll_call_is_the_count(self):
        raw = pe.parse_votes(HANSARD)[0]
        rows, ok, note = pe.resolve_division(raw, pe.SurnameResolver(pe.parse_cover(HANSARD)))
        self.assertTrue(ok)
        self.assertEqual(note, pe.ROLL_NOTE)
        self.assertTrue(all(r["member_key"] for r in rows))

    def test_two_members_of_one_surname_are_ambiguous(self):
        cover = {"speaker": None, "members": [
            {"key": "matthew-mackay", "surname": "MacKay"}, {"key": "jane-mackay", "surname": "MacKay"}]}
        key, how = pe.SurnameResolver(cover).resolve("MacKay")
        self.assertIsNone(key)
        self.assertTrue(how.startswith("ambiguous: "))


class MissedLists(unittest.TestCase):
    """The 2023-25 divisions parse_votes did not read (13 December 2026)."""

    BELLS = "[The bells were rung]\nG. McNeilly: Madam Speaker, opposition is ready for the vote.\n"

    def test_no_heads_the_speakers_call_says_the_side(self):       # 15 November 2023
        d, = pe.parse_votes(
            "Clerk: Bill No. 28, Mental Health Act, read a third time.\nSpeaker: A recorded division has been "
            "requested. Please ring the bell.\n" + self.BELLS +
            "Speaker: Hon. members, all those voting against the motion, please stand.\n[The Clerk calls the roll]\n"
            "Bernard\nBevan-Baker\nSpeaker: All those voting in support of the motion, please stand.\n"
            "[The Clerk calls the roll]\nArsenault\nBell\nBurridge\nSpeaker: Carried.\n")
        self.assertEqual((d["nay_labels"], d["yea_labels"]),
                         (["Bernard", "Bevan-Baker"], ["Arsenault", "Bell", "Burridge"]))
        self.assertEqual((d["result"], d["bill_number"]), ("carried", "28"))

    def test_other_words_a_list_taken_up_again_and_a_lost_amendment(self):       # 3 April 2025
        d, = pe.parse_votes(
            "R. Henderson: Bill 10 is before us." + " We debate." * 200 + "\nShall the amendment carry?\n"
            "Speaker: A recorded division has been required.\n" + self.BELLS +
            "Speaker: All those voting against the amendment, please stand.\n[The Deputy Clerk calls the roll]\nNAYS\n"
            "Bell\nBurridge\nCompton\nChair: Hon. members - clerk, I'm so sorry.\n"
            "[The Deputy Clerk continues to call the roll]\nArsenault\nCroucher\n"
            "Speaker: All those voting in favour of the amendment, please stand.\n[The Deputy Clerk calls the roll]\n"
            "YEAS\nBernard\nPerry\nSpeaker: Hon. member, your amendment has not passed.\n")
        self.assertEqual(d["nay_labels"], ["Bell", "Burridge", "Compton", "Arsenault", "Croucher"])
        self.assertEqual(d["yea_labels"], ["Bernard", "Perry"])
        self.assertEqual((d["result"], d["vote_on"], d["bill_number"]), ("defeated", "amendment", None))

    def test_two_divisions_one_by_each_wording(self):              # 29 November 2023
        one = (self.BELLS + "Speaker: All those voting against the motion, please stand.\n[The Clerk calls the roll]\n"
               "NAYS\nPerry\nSpeaker: All those supporting the motion, please stand.\n[The Clerk calls the roll]\nYEAS\n"
               "Arsenault\nBell\nSpeaker: Hon. members, the motion has passed.\n")
        got = pe.parse_votes("Speaker: The member has requested a standing division.\n" + one +
                             "Speaker: A recorded division has been requested.\n" + one +
                             "Speaker: A recorded division has been requested. No? Withdrawn.\n")
        self.assertEqual([(d["seq"], d["yeas"], d["nays"]) for d in got], [(1, 2, 1), (2, 2, 1)])

    def test_journal_heads_wholly_in_brackets(self):               # 12 June 2018
        d, = pj.parse("(Bill No. 29)\nOn the Motion that the Bill do now pass, a Recorded Division was sought and the "
                      "names were recorded by the Clerk Assistant as follows:\n(Nays 1)\nJamie Fox (Borden-Kinkora)\n"
                      "(Yeas 2)\nHon. Premier\nHon. Heath MacDonald (Finance)\nThe Question was CARRIED.\n")
        self.assertEqual((d["yeas"], len(d["yea_labels"]), d["nays"], len(d["nay_labels"]), d["bill_number"]),
                         (2, 2, 1, 1, "29"))


class OrderPaper(unittest.TestCase):
    def test_the_bills_before_the_house(self):
        op = pe.parse_order_paper(ORDER_PAPER)
        self.assertEqual((op["legislature"], op["session"]), (67, 3))
        self.assertEqual(len(op["bills"]), 24)
        first = op["bills"][0]
        self.assertEqual(first, {"number": "34", "title": "An Act to Amend the Registered Health Professions Act",
                                 "promoter": "Hon. Cory Deagle", "stage": "3rd Reading", "government": True})
        self.assertEqual(len({b["number"] for b in op["bills"]}), 24)


class Speeches(unittest.TestCase):
    def test_question_period_files_are_asked_for_from_2025_only(self):
        import sqlite3
        from types import SimpleNamespace
        from unittest import mock
        asked = []
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE prov_speech_sittings (sitting_key, status, note, record_url)")
        ctx = SimpleNamespace(since="2010-01-01", until="2025-01-10", dry_run=False, refresh=False,
                              conn=conn, stop=lambda: False)
        with mock.patch.object(ph, "_qp_bytes", side_effect=lambda c, d: asked.append(d["date"])), \
                mock.patch.object(pe, "listed_days", return_value=[]):
            self.assertEqual(ph.list_days(ctx), [])
        self.assertEqual(asked, ["2025-01-01", "2025-01-02", "2025-01-03",
                                 "2025-01-07", "2025-01-08", "2025-01-09", "2025-01-10"])

    def test_the_hansard_day(self):
        turns = ph.parse_day(HANSARD)
        self.assertGreater(len(turns), 300)
        self.assertIn("Statements by Members", {t["rubric"] for t in turns})
        self.assertIn("C. Simpson", {t["label"] for t in turns})

    def test_the_question_period_transcript(self):
        turns = ph.parse_day(QP)
        self.assertGreater(len(turns), 100)
        self.assertIn("Hon. C. Deagle", {t["label"] for t in turns})

    def test_subjects_from_the_table_of_contents(self):
        subjects = ph.toc_subjects(HANSARD)
        self.assertIn("Bill 104 – Disclosure to Protect Against Intimate Partner Violence Act", subjects)
        self.assertTrue(any(s.endswith(" (further)") for s in subjects) or "Affordable housing" in subjects)

    def test_the_question_period_address(self):
        self.assertEqual(ph.qp_url("2026-11-10"), pe.FILES + "OQP%20Transcripts/QP-10%20November%202026.pdf")

    def test_an_initial_and_a_surname_name_one_member(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE prov_members (prov, member_key, given, surname)")
        conn.executemany("INSERT INTO prov_members VALUES ('pe', ?, ?, ?)", [
            ("carolyn-simpson", "Carolyn", "Simpson"), ("matthew-mackay", "Matthew", "MacKay"),
            ("matthew-macfarlane", "Matthew", "MacFarlane")])

        class Inner:
            def resolve(self, raw, date, legislature=None):
                return None, "inner"

        r = ph._Initialled(Inner(), conn)
        self.assertEqual(r.resolve("C. Simpson", "2026-04-08")[0], "carolyn-simpson")
        self.assertEqual(r.resolve("Hon. M. MacKay", "2026-04-08")[0], "matthew-mackay")
        self.assertEqual(r.resolve("Speaker", "2026-04-08"), (None, "inner"))
        self.assertEqual(r.resolve("Ms. Simpson", "2026-04-08")[0], "carolyn-simpson")
        self.assertEqual(r.resolve("Mr. MacFarlane", "2026-04-08")[0], "matthew-macfarlane")


if __name__ == "__main__":
    unittest.main()


class ArchivedLinks(unittest.TestCase):
    def test_wayback_captures_of_assembly_files_only(self):
        ok = ("https://web.archive.org/web/20190601000000id_/http://www.assembly.pe.ca/sittings/"
              "2018spring/hansard/2018-04-10-hansard.pdf")
        self.assertTrue(pe.ARCHIVED.match(ok))
        self.assertFalse(pe.ARCHIVED.match(ok.replace("id_/", "/")))
        self.assertFalse(pe.ARCHIVED.match("https://web.archive.org/web/20190601000000id_/http://example.org/a.pdf"))

    def test_the_index_loads(self):
        days = pe.load_index()
        self.assertGreater(len(days), 200)
        self.assertEqual(days, sorted(days, key=lambda d: d["date"]))


class Journal(unittest.TestCase):
    """The Journal of 24 November 2015 (Wayback capture of the old site)."""

    def setUp(self):
        from src.ingest import prov_pe_journal as pj
        self.pj = pj
        with open(os.path.join(os.path.dirname(__file__), "fixtures", "pe", "journal-2015-11-24.txt"),
                  encoding="utf-8") as fh:
            self.text = fh.read()

    def test_two_divisions_with_printed_totals(self):
        ds = self.pj.parse(self.text)
        self.assertEqual([(d["yeas"], d["nays"], d["result"]) for d in ds], [(10, 15, "defeated"), (8, 17, "defeated")])
        self.assertEqual([(len(d["yea_labels"]), len(d["nay_labels"])) for d in ds], [(10, 15), (8, 17)])
        self.assertTrue(ds[0]["question"].startswith("Motion 56 (Protecting food safety"))
        self.assertEqual(self.pj.parse_date(self.text), "2015-11-24")

    def test_offices_and_names_resolve_and_tally(self):
        stored = [("brad-trivers", "Brad", "Trivers"), ("peter-bevan-baker", "Peter", "Bevan-Baker")]
        r = self.pj.JournalResolver(stored, self.pj.load_roles(), "2015-11-24", pe.slug)
        journal = {"resolver": r}
        for d in self.pj.parse(self.text):
            votes, ok, note = pe.journal_division(d, journal)
            self.assertTrue(ok, note)
        self.assertEqual(r.resolve("Bradley G. Trivers (Rustico-Emerald)")[0], "brad-trivers")
        self.assertEqual(r.resolve("Leader of the Third Party")[0], "peter-bevan-baker")
        self.assertEqual(r.resolve("Hon. Premier")[0], "wade-maclauchlan")
        self.assertEqual(r.resolve("Hon. Richard Brown (Workforce and Advanced Learning)")[0], "richard-brown")

    def test_an_office_with_no_dated_holder_stays_unknown(self):
        r = self.pj.JournalResolver([], self.pj.load_roles(), "2012-06-01", pe.slug)
        self.assertIsNone(r.resolve("Hon. Leader of the Opposition")[0])


class JournalLayouts(unittest.TestCase):
    def test_an_empty_side_and_a_dropped_paren(self):
        from src.ingest import prov_pe_journal as pj
        with open(os.path.join(os.path.dirname(__file__), "fixtures", "pe", "journal-2016-04-07.txt"),
                  encoding="utf-8") as fh:
            ds = pj.parse(fh.read())
        self.assertEqual((ds[0]["yeas"], ds[0]["nays"], len(ds[0]["yea_labels"])), (24, 0, 24))
        self.assertIn("Hon. Doug Currie (Education, Early Learning and Culture)", ds[0]["yea_labels"])

    def test_a_portfolio_without_hon_is_not_a_district(self):
        from src.ingest import prov_pe_journal as pj
        self.assertEqual(pj.split_entry("Robert Henderson (Health and Wellness)")[1], None)
        self.assertEqual(pj.split_entry("Kathleen Casey (Charlottetown – Lewis Point)")[1], "Charlottetown-Lewis Point")

    def test_a_list_of_names_runs_on_over_the_page(self):
        """22 November 2018, 4 December 2018, 12 July 2019: prov_fetch.pdf_text
        puts =====PAGE between pages, and the list does not end there."""
        from src.ingest import prov_pe_journal as pj
        page = "\n=====PAGE\nJOURNAL OF THE LEGISLATIVE ASSEMBLY \n \n"
        ds = pj.parse("the names were recorded by the Clerk as follows: \n \nNays (2) \n \n"
                      "Steven Myers (Georgetown-St. Peters)" + page + "Sidney MacEwen (Morell-Mermaid) \n \n"
                      "Yeas (3) \n" + page + "Hon. Premier \nHal Perry (Tignish-Palmer Road)" + page +
                      "Brad Trivers (Rustico-Emerald) \n \nORDERED, that the Report be adopted. \n")
        self.assertEqual(len(ds), 1)
        self.assertEqual((ds[0]["nays"], len(ds[0]["nay_labels"])), (2, 2))
        self.assertEqual((ds[0]["yeas"], len(ds[0]["yea_labels"])), (3, 3))

    def test_dates_and_misprints(self):
        from src.ingest import prov_pe_journal as pj
        self.assertEqual(pj.parse_date("JOURNAL\n\nWEDNESDAY, DECEMBER 2 2015\n\nJournals for Friday, 27 November, 2015 "
                                       "were adopted"), "2015-12-02")
        self.assertEqual(pj.parse_date("JOURNAL\n\nLEDNESDAY, 10 JULY 2019 \n\nJournals for Friday, 5 July, 2019 "
                                       "were adopted"), "2019-07-10")
        self.assertEqual(pj.parse_date("JOURNAL\n  TUESDAY, NOVEMBER 17 2015\n"), "2015-11-17")
        r = pj.JournalResolver([("alan-mcisaac", "Alan", "McIsaac")], {}, "2017-12-20", pe.slug)
        self.assertEqual(r.resolve("Hon. Alan McIssac (Agriculture and Fisheries)")[0], "alan-mcisaac")


class Leftovers(unittest.TestCase):
    """The second half of a division an older read split at a page break."""
    URL = "https://web.archive.org/web/2019id_/http://www.assembly.pe.ca/sittings/2018spring/journal/2018-05-02-journal.pdf"

    def setUp(self):
        import sqlite3
        from src import prov_store as ps
        self.ps = ps
        self.conn = sqlite3.connect(":memory:")
        ps.ensure_schema(self.conn)

    def div(self, seq, yeas, nays, yea, nay, url=None):
        key = self.ps.division_key("pe", 65, 3, "2018-05-02", seq)
        self.ps.store_division(self.conn, {
            "division_key": key, "prov": "pe", "legislature": 65, "session": 3, "date": "2018-05-02", "seq": seq,
            "kind": "recorded", "yeas": yeas, "nays": nays, "source_url": url or self.URL, "positions_ok": 1,
            "tally_note": "names and printed totals from the Journal",
            "votes": [{"position": p, "ordinal": i, "raw_label": l, "member_key": l.lower()}
                      for p, ls in (("Yea", yea), ("Nay", nay)) for i, l in enumerate(ls, 1)]})
        return key

    def day(self, n):
        self.ps.store_sitting(self.conn, "pe", self.ps.sitting_key("pe", 65, 3, "2018-05-02"), "2018-05-02", "u", divisions=n)

    def marked(self):
        return [r[0] for r in self.conn.execute("SELECT division_key FROM prov_divisions WHERE positions_ok=0 ORDER BY 1")]

    def test_the_old_half_is_marked_and_the_like_votes_are_not(self):
        self.div(1, 2, 1, ["A", "B"], ["C"])
        two = self.div(2, 2, 1, ["A", "B"], ["C"])
        three = self.div(3, 2, 0, ["A", "B"], [])
        self.day(2)
        self.assertEqual(pe.mark_leftovers(self.conn), [(three, two)])
        self.assertEqual(self.marked(), [three])
        note = self.conn.execute("SELECT tally_note FROM prov_divisions WHERE division_key=?", (three,)).fetchone()[0]
        self.assertEqual(note, "duplicate: leftover of a page-split Journal list; the full vote is stored as " + two)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM prov_votes WHERE division_key=?", (three,)).fetchone()[0], 2)
        self.assertEqual(pe.mark_leftovers(self.conn), [])

    def test_a_vote_the_day_still_counts_is_left(self):
        self.div(1, 2, 1, ["A", "B"], ["C"])
        self.div(2, 2, 0, ["A", "B"], [])
        self.day(2)
        self.assertEqual(pe.mark_leftovers(self.conn), [])

    def test_other_names_totals_or_source_are_left(self):
        self.div(1, 2, 1, ["A", "B"], ["C"])
        self.div(2, 2, 0, ["A", "D"], [])
        self.div(3, 1, 0, ["A"], [])
        self.div(4, 2, 1, ["A", "B"], ["C"], url="https://docs.assembly.pe.ca/hansard.pdf")
        self.day(1)
        self.assertEqual(pe.mark_leftovers(self.conn), [])


class FormerMembers(unittest.TestCase):
    """2024 Hansards print no member list; King and Jameson left in February
    2025, before any stored cover named them."""

    def cover(self):
        return {"speaker": None, "members": [
            {"key": "kent-dollar", "name": "Kent Dollar", "given": "Kent", "surname": "Dollar",
             "riding": "Brackley-Hunter River", "party": "PC", "role": ""},
            {"key": "carolyn-simpson", "name": "Carolyn Simpson", "given": "Carolyn", "surname": "Simpson",
             "riding": "Charlottetown-Hillsborough Park", "party": "Liberal", "role": ""},
            {"key": "zack-bell", "name": "Zack Bell", "given": "Zack", "surname": "Bell",
             "riding": "Charlottetown-Winsloe", "party": "PC", "role": ""}]}

    def test_listed_file_resolves_king_and_jameson_in_2024(self):
        cover = pe.with_former(self.cover(), 67, "2024-04-10")
        r = pe.SurnameResolver(cover)
        self.assertEqual(r.resolve("King")[0], "dennis-king")
        self.assertEqual(r.resolve("Jameson")[0], "natalie-jameson")
        self.assertIsNone(r.resolve("Dollar")[0])
        self.assertEqual(r.resolve("Bell")[0], "zack-bell")

    def test_after_they_left_the_stored_cover_stands(self):
        cover = pe.with_former(self.cover(), 67, "2025-11-13")
        self.assertEqual(cover, self.cover())
        self.assertEqual(pe.with_former(self.cover(), 66, "2024-04-10"), self.cover())


class CommonCrawl(unittest.TestCase):
    """Old-site files read from Common Crawl WARC records by byte range."""

    URL = "http://www.assembly.pe.ca/sittings/2016fall/journal/2016-11-17-journal.pdf"
    WARC = ("https://data.commoncrawl.org/crawl-data/CC-MAIN-2018-05/segments/1516084891485.97/warc/"
            "CC-MAIN-20180122153557-20180122173557-00718.warc.gz")

    def record(self, body, url=None, status=b"200 OK", chunked=False):
        import gzip
        payload = body
        if chunked:
            payload = b"%x\r\n" % 4 + body[:4] + b"\r\n" + b"%x\r\n" % (len(body) - 4) + body[4:] + b"\r\n0\r\n\r\n"
        http = (b"HTTP/1.1 " + status + b"\r\nContent-Type: application/pdf\r\n"
                + (b"Transfer-Encoding: chunked\r\n" if chunked else b"") + b"\r\n" + payload)
        warc = (b"WARC/1.0\r\nWARC-Type: response\r\nWARC-Target-URI: " + (url or self.URL).encode()
                + b"\r\nContent-Length: " + str(len(http)).encode() + b"\r\n\r\n" + http + b"\r\n\r\n")
        return gzip.compress(warc)

    def test_body_of_the_response_record(self):
        self.assertEqual(pe.warc_body(self.record(b"%PDF-1.4 x"), self.URL), b"%PDF-1.4 x")
        self.assertEqual(pe.warc_body(self.record(b"%PDF-1.4 x", chunked=True), self.URL), b"%PDF-1.4 x")

    def test_wrong_url_or_status_is_unreadable(self):
        from src.prov_fetch import Unreadable
        with self.assertRaises(Unreadable):
            pe.warc_body(self.record(b"%PDF", url="http://www.assembly.pe.ca/other.pdf"), self.URL)
        with self.assertRaises(Unreadable):
            pe.warc_body(self.record(b"gone", status=b"404 Not Found"), self.URL)

    def test_get_pdf_checks_the_hash_and_archives(self):
        import hashlib
        body = b"%PDF-1.4 journal"
        rec = self.record(body)
        test = self

        class Client:
            archived = []

            def _ranged(self, url, feed, slug, spec, timeout=None):
                test.assertEqual((url, spec), (test.WARC, "bytes=100-{0}".format(100 + len(rec) - 1)))
                return rec

            def archive(self, raw, feed, slug):
                self.archived.append(slug)

        class Ctx:
            client, raw_feed, gaps = Client(), "prov-pe", []

            def gap(self, msg):
                self.gaps.append(msg)

        entry = {"url": self.URL, "cc": {"warc": self.WARC, "offset": 100, "length": len(rec),
                                         "sha256": hashlib.sha256(body).hexdigest()}}
        ctx = Ctx()
        self.assertEqual(pe.get_pdf(ctx, entry, "journal-pe-2016-11-17"), body)
        self.assertEqual(ctx.client.archived, ["journal-pe-2016-11-17"])
        # The listed sum was taken without the file's last line end.
        rec = self.record(body + b"\r\n")
        entry["cc"]["length"] = len(rec)
        self.assertEqual(pe.get_pdf(ctx, entry, "journal-pe-2016-11-17"), body + b"\r\n")
        entry["cc"]["sha256"] = "0" * 64
        self.assertIsNone(pe.get_pdf(ctx, entry, "journal-pe-2016-11-17"))
        self.assertIn("sha256", ctx.gaps[-1])

    def write(self, text):
        import tempfile
        fh = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False)
        fh.write(text)
        fh.close()
        self.addCleanup(os.unlink, fh.name)
        return fh.name

    def test_index_accepts_only_crawl_entries_of_assembly_files(self):
        sha = "a" * 64
        good = self.write('journals:\n  - {{date: 2016-11-17, url: "{0}", warc: "{1}", offset: 1, length: 2, '
                          'sha256: {2}, session: "65-2"}}\n'.format(self.URL, self.WARC, sha))
        j = pe.load_index(good, "journals")[0]
        self.assertEqual((j["cc"]["offset"], j["session"]), (1, (65, 2)))
        self.assertEqual([d["date"] for d in pe.journal_only_days("2016-01-01", "2016-12-31", good)], ["2016-11-17"])
        bad = self.write('hansard:\n  - {{date: 2016-11-17, url: "{0}", warc: "https://example.org/x.warc.gz", '
                         'offset: 1, length: 2, sha256: {1}}}\n'.format(self.URL, sha))
        with self.assertRaises(ValueError):
            pe.load_index(bad)

    def test_listed_crawl_files(self):
        self.assertEqual(sum(1 for d in pe.load_index() if "cc" in d), 13)
        self.assertEqual(len(pe.journal_only_days("2016-11-01", "2016-12-31")), 12)


class SpokenRollCalls(unittest.TestCase):
    """2010-14 and 2020-22: the Clerk names members by office and riding."""

    def text(self):
        with open(os.path.join(ROOT, "tests", "fixtures", "pe", "hansard-2020-06-30-rollcall.txt"), encoding="utf-8") as fh:
            return fh.read()

    def test_both_sides_read_with_the_interrupted_list(self):
        from src.ingest import prov_pe_spoken as sp
        (d,) = sp.parse(self.text())
        self.assertEqual((d["nays"], d["yeas"], d["result"]), (12, 14, "carried"))
        self.assertEqual(d["nay_labels"][0], "Member from Montague-Kilmuir")
        self.assertIn("Minister of Agriculture and Land and Justice and Public Safety", d["nay_labels"])
        self.assertIn("Member from Charlottetown-Winsloe", d["yea_labels"])      # after "Clerk: –"
        self.assertEqual(d["yea_labels"][-1], "Member from Tyne Valley-Sherbrooke")

    def test_labels(self):
        from src.ingest import prov_pe_spoken as sp
        self.assertEqual(sp.labels("The hon. Member from Charlottetown-Winsloe, the Member from Montague-Kilmuir; "
                                   "and the hon. Minister of Agriculture and Land and the Minister of Justice and "
                                   "Public Safety."),
                         ["Member from Charlottetown-Winsloe", "Member from Montague-Kilmuir",
                          "Minister of Agriculture and Land and the Minister of Justice and Public Safety"])
        self.assertEqual(sp.labels("the hon. Member from Summerside-South Drive. For the members attending "
                                   "virtually, I'm just going to ask you"), ["Member from Summerside-South Drive"])

    def test_offices_learned_only_when_answered_consistently(self):
        from src.ingest import prov_pe_spoken as sp
        day = ("Speaker: The hon. Minister of Finance.\n\nMs. Compton: Thank you.\n\n"
               "Speaker: The hon. Minister of Finance.\n\nMs. Compton: Yes.\n\n"
               "Speaker: The hon. Minister of Health and Wellness.\n\nMr. Aylward: Acting.\n\n"
               "Speaker: The hon. Minister of Fisheries and Communities speaking to the bill.\n\nMr. Fox: x\n")
        self.assertEqual(sp.learn_offices([("2020-06-30", day)], "2020-06-30"), {"ministeroffinance": "Compton"})

    def test_an_office_that_changed_hands_in_the_session(self):
        from src.ingest import prov_pe_spoken as sp
        def day(name):
            return "Speaker: The hon. Minister of Transportation and Infrastructure.\n\nMr. {0}: Yes.\n\n".format(name)
        dated = [("2021-10-22", day("Aylward") * 6), ("2022-04-28", day("Aylward")), ("2022-05-03", day("Aylward")),
                 ("2022-11-01", day("Deagle") * 3), ("2022-11-09", day("Deagle") * 6), ("2022-11-17", day("Deagle"))]
        key = "ministeroftransportationandinfrastructure"
        self.assertEqual(sp.learn_offices(dated, "2022-05-06"), {key: "Aylward"})
        self.assertEqual(sp.learn_offices(dated, "2022-11-30"), {key: "Deagle"})
        self.assertEqual(sp.learn_offices([("2022-05-03", day("Aylward")), ("2022-11-01", day("Deagle"))],
                                          "2022-08-01"), {})

    def test_the_votes_own_day_outweighs_an_acting_minister_near_it(self):      # 9 November 2022
        from src.ingest import prov_pe_spoken as sp
        def day(name):
            return "Speaker: The hon. Minister of Finance.\n\nMr. {0}: Yes.\n\n".format(name)
        dated = [("2022-11-08", day("Aylward") * 3), ("2022-11-09", day("McLane") * 4), ("2022-11-10", day("Aylward") * 3)]
        self.assertEqual(sp.learn_offices(dated, "2022-11-09"), {"ministeroffinance": "McLane"})

    def test_two_portfolios_of_one_minister(self):                                # 24 November 2020
        from src.ingest import prov_pe_spoken as sp
        text = "Speaker: The hon. Minister of Justice and Public Safety.\n\nMr. Thompson: Yes.\n\n" * 2
        members = [{"key": "bloyce-thompson", "surname": "Thompson", "name": "Bloyce Thompson", "riding": "Stanhope-Marshfield"}]
        r = sp.SpokenResolver(members, [("2020-11-26", text)], "2020-11-24")
        self.assertEqual(r.resolve("Minister of Agriculture and Land and the Minister of Justice and Public Safety")[0],
                         "bloyce-thompson")

    def test_dated_offices(self):
        from src.ingest import prov_pe_spoken as sp
        members = [{"key": "ernie-hudson", "surname": "Hudson", "name": "Ernie Hudson", "riding": "Alberton-Bloomfield"},
                   {"key": "hal-perry", "surname": "Perry", "name": "Hal Perry", "riding": "Tignish-Palmer Road"}]
        want = ["Minister of Transportation and Infrastructure", "Leader of the Opposition"]
        got = sp.SpokenResolver(members, [], "2023-06-02").resolve_all(want)
        self.assertEqual([k for k, _ in got], ["ernie-hudson", "hal-perry"])
        got = sp.SpokenResolver(members, [], "2022-05-06").resolve_all(want)
        self.assertEqual([k for k, _ in got], [None, None])

    def test_a_premier_with_a_portfolio(self):                     # 27 November 2015
        from src.ingest import prov_pe_spoken as sp
        members = [{"key": "wade-maclauchlan", "surname": "MacLauchlan", "name": "Wade MacLauchlan", "riding": "York-Oyster Bed"}]
        r = sp.SpokenResolver(members, [], "2015-11-27")
        self.assertEqual(r.resolve("Premier and Minister of Justice and Public Safety")[0], "wade-maclauchlan")

    def test_resolution_by_riding_office_and_roles(self):
        from src.ingest import prov_pe_spoken as sp
        members = [{"key": "cory-deagle", "surname": "Deagle", "name": "Cory Deagle", "riding": "Montague-Kilmuir"},
                   {"key": "darlene-compton", "surname": "Compton", "name": "Darlene Compton",
                    "riding": "Belfast-Murray River"},
                   {"key": "dennis-king", "surname": "King", "name": "Dennis King", "riding": "Brackley-Hunter River"}]
        day = "Speaker: The hon. Minister of Finance.\n\nMs. Compton: a\n\nSpeaker: The hon. Minister of Finance.\n\nMs. Compton: b\n"
        r = sp.SpokenResolver(members, [("2020-06-30", day)], "2020-06-30")
        got = r.resolve_all(["Member from Montague- Kilmuir".replace("- ", "-"), "Minister of Finance and Deputy Premier",
                             "Premier", "Minister of Health and Wellness"])
        self.assertEqual([k for k, _ in got], ["cory-deagle", "darlene-compton", "dennis-king", None])
        dup = r.resolve_all(["Member from Belfast-Murray River", "Minister of Finance"])
        self.assertEqual([k for k, _ in dup], [None, None])

    def test_roster_district_stands_over_a_misprint(self):
        cover = {"speaker": None, "members": [{"key": "brad-trivers", "riding": "Rustico-Emeraly", "name": "Brad Trivers",
                                               "given": "Brad", "surname": "Trivers", "party": "PC", "role": ""}]}
        got = pe.with_roster(cover, 65, "2015-06-30")["members"]
        self.assertEqual([m["key"] for m in got if m["riding"] == "Rustico-Emerald"], ["brad-trivers"])
        self.assertEqual(len(got), 27)
        self.assertEqual(len(pe.with_roster(cover, 65, "2018-06-12")["members"]), 27)

    def test_roster_fills_seats_the_cover_lacks(self):
        cover = {"speaker": None, "members": [{"key": "sonny-gallant", "riding": "Evangeline-Miscouche",
                                               "name": "Sonny Gallant", "given": "Sonny", "surname": "Gallant",
                                               "party": "Liberal", "role": ""}]}
        got = pe.with_roster(cover, 66, "2021-11-16")
        ridings = {m["riding"]: m["key"] for m in got["members"]}
        self.assertEqual(ridings["Charlottetown-Winsloe"], "zack-bell")
        self.assertEqual(ridings["Evangeline-Miscouche"], "sonny-gallant")
        self.assertEqual(len(got["members"]), 27)
        self.assertEqual(pe.with_roster(cover, 66, "2020-06-30")["members"][0]["key"], "sonny-gallant")
        self.assertIn("robert-mitchell", {m["key"] for m in pe.with_roster(cover, 66, "2020-06-30")["members"]})

    def test_a_stored_member_without_a_party_takes_the_listed_one_of_the_day(self):
        cover = {"speaker": None, "members": [{"key": "bush-dumville", "riding": "West Royalty-Springvale",
                                               "name": "Bush Dumville", "given": "Bush", "surname": "Dumville",
                                               "party": None, "role": ""}]}
        party = lambda d: {m["key"]: m["party"] for m in pe.with_roster(cover, 65, d)["members"]}["bush-dumville"]  # noqa: E731
        self.assertEqual([party("2017-12-20"), party("2018-05-02")], ["Liberal", "Independent"])

    def test_stored_votes_are_filled_and_a_stored_party_is_left(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE prov_divisions (division_key, prov, legislature, date)")
        conn.execute("CREATE TABLE prov_votes (division_key, member_key, party_at_vote)")
        conn.executemany("INSERT INTO prov_divisions VALUES (?,?,?,?)", [
            ("a", "pe", 65, "2017-12-20"), ("b", "pe", 65, "2018-05-02"), ("c", "pe", 64, "2014-05-13"),
            ("d", "yt", 65, "2018-05-02")])
        conn.executemany("INSERT INTO prov_votes VALUES (?,?,?)", [
            ("a", "bush-dumville", None), ("b", "bush-dumville", None), ("b", "nobody-listed", None),
            ("c", "colin-lavie", "kept"), ("d", "bush-dumville", None)])
        self.assertEqual(pe.fill_listed_parties(conn), 2)
        self.assertEqual([p for (p,) in conn.execute("SELECT party_at_vote FROM prov_votes ORDER BY rowid")],
                         ["Liberal", "Independent", None, "kept", None])
        self.assertEqual(pe.fill_listed_parties(conn), 0)

    def test_the_days_own_hansard_is_counted_once(self):
        """The session's list is made from the first day read, so it holds
        every other day's Hansard already."""
        days = [{"date": d} for d in ("2021-11-04", "2021-11-16", "2021-11-17")]
        ctx = type("Ctx", (), {})()
        with mock.patch.object(pe, "listed_days", lambda lo, hi: days), \
                mock.patch.object(pe, "fetch_day", lambda ctx, d: ("text " + d["date"], None, 66, 2)):
            for day in ("2021-11-04", "2021-11-16"):
                got = pe.session_texts(ctx, 66, 2, day, "text " + day)
                self.assertEqual(sorted(d for d, _ in got).count(day), 1, day)
        self.assertEqual(got[-1], ("2021-11-16", "text 2021-11-16"))

    def test_a_stored_member_who_had_left_does_not_keep_the_seat(self):
        """The stored cover nearest 2022 is of July 2019: Heath MacDonald's
        Cornwall-Meadowbank was Mark McLane's from 15 November 2021."""
        cover = {"speaker": None, "members": [
            {"key": "heath-macdonald", "name": "Heath MacDonald", "given": "Heath", "surname": "MacDonald",
             "riding": "Cornwall-Meadowbank", "party": None, "role": ""}]}

        def holder(date):
            return [m["key"] for m in pe.with_roster(cover, 66, date)["members"]
                    if m["riding"] == "Cornwall-Meadowbank"]
        self.assertEqual(holder("2020-06-30"), ["heath-macdonald"])
        self.assertEqual(holder("2021-10-01"), [])
        self.assertEqual(holder("2022-05-06"), ["mark-mclane"])
