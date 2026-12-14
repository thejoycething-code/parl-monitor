"""Northwest Territories: members from the Hansard cover, recorded votes by
constituency (src/ingest/prov_nt.py). Fixture: the unedited Hansard of 6
November 2026 (1st Session, Day 109, 20th Assembly), as prov_fetch.pdf_text
reads it, and the first page of the Hansard listing."""

import gzip
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_store as ps  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.ingest import prov_nt as nt  # noqa: E402
from src.prov_fetch import Context  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov")
DAY_URL = nt.BASE + "/sites/default/files/hansard/2026-11/109HN261106.pdf"


def fxz(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def day_text():
    return fxz("nt_hansard_261106.txt.gz")


class _Client:
    user_agent = "CitizenGO-ParlMonitor/1.0 (contact: test)"
    throttle = 1.1

    def __init__(self, pages):
        self.pages, self.asked, self.host_throttles = pages, [], {}

    def set_host_throttle(self, host, seconds):
        self.host_throttles[host] = max(seconds, self.host_throttles.get(host, 0))

    def get_text(self, url, feed, slug, archive=True, fallback_encoding=None):
        self.asked.append(url)
        if url not in self.pages:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        return self.pages[url]

    def get_bytes(self, url, feed, slug, archive=True):
        self.asked.append(url)
        if url not in self.pages:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        page = self.pages[url]
        return page if isinstance(page, bytes) else page.encode()



class HouseRose(unittest.TestCase):
    def test_the_house_and_a_committee_of_the_whole_assembly(self):
        self.assertTrue(nt.house_rose("...\nThe House adjourned at 6:02 p.m."))
        # Territorial Leadership Committee, 30 November 2023 (tlc231130): no
        # House to adjourn, the record ends on its closing heading.
        self.assertTrue(nt.house_rose("We stand adjourned.\n---ADJOURNMENT\n=====PAGE\nPage 18"))
        self.assertFalse(nt.house_rose("Item 5: Oral Questions\nQuestion 12"))
        # The heading only counts in the record's last pages.
        self.assertFalse(nt.house_rose("---ADJOURNMENT\n" + "x" * 7000))


class CommitteeRecords(unittest.TestCase):
    """Days of 2015 to 2019 stored unreadable until 13 December 2026: the
    cover of a committee of all Members names no session."""

    def test_the_assembly_and_session_nought(self):
        head = "NORTHWEST TERRITORIES LEGISLATIVE ASSEMBLY \n 18th Assembly \n"
        for kind in ("ROUND TABLE", "TERRITORIAL LEADERSHIP COMMITTEE", "Mid-Term Review Committee"):
            self.assertEqual(nt.session_of(head + kind + " \nMonday"), (18, 0), kind)
        self.assertEqual(nt.session_of(head + "HANSARD \nMonday"), (None, None))
        self.assertTrue(nt.house_rose("We are adjourned. \n---ADJOURNED \n"))      # 18 October 2019


class Listing(unittest.TestCase):
    def test_days_and_pdfs(self):
        days = nt.list_days(fxz("nt_hansard_listing_p0.html.gz"))
        self.assertEqual(len(days), 50)
        self.assertEqual(days[0], {"date": "2026-11-06", "url": DAY_URL})


class EmptyFiles(unittest.TestCase):
    def test_a_file_served_empty_is_read_from_its_reviewed_copy(self):
        entry = {"date": "2026-11-06", "listed": DAY_URL, "document": "https://web.archive.org/x.pdf"}
        for served, date, want in ((b"", "2026-11-06", "copy"), (b"%PDF-site", "2026-11-06", "site"),
                                   (b"", "2026-11-05", "wrong day"), (None, "2026-11-06", "not fetched")):
            files = {DAY_URL: served, entry["document"]: b"%PDF-copy"}
            ctx = mock.Mock(bytes=lambda url, slug, archive=False: files[url])
            seen = []
            with mock.patch.object(nt, "load_empty_files", lambda: {date: dict(entry, date=date)}), \
                    mock.patch.object(nt, "pdf_text", lambda raw: seen.append(raw) or day_text()):
                day = {"date": date, "url": DAY_URL}
                if want == "wrong day":
                    with self.assertRaises(nt.Unreadable):
                        nt.fetch_day(ctx, day)
                elif want == "not fetched":
                    self.assertIsNone(nt.fetch_day(ctx, day))
                else:
                    self.assertEqual(nt.fetch_day(ctx, day)[2:], (20, 1))
                    self.assertEqual(seen, [b"%PDF-" + want.encode()])
        self.assertIn("2014-10-17", nt.load_empty_files())


class Cover(unittest.TestCase):
    def test_members_and_speaker(self):
        text = day_text()
        self.assertEqual(nt.session_of(text), (20, 1))
        cover = nt.parse_cover(text)
        self.assertEqual(cover["speaker"]["key"], "shane-thompson")
        self.assertEqual(len(cover["members"]), 17)       # 19 seats, one vacant: 17 and the Speaker
        by_key = {m["key"]: m for m in cover["members"]}
        # A name over two lines, and a constituency whose ')' the PDF drops.
        self.assertEqual(by_key["jane-weyallon-armstrong"]["riding"], "Monfwi")
        self.assertEqual(by_key["sheryl-yakeleya"]["riding"], "Dehcho")
        self.assertEqual(by_key["r-j-simpson"]["riding"], "Hay River North")

    def test_constituency_spelling(self):
        r = nt.CoverResolver(nt.parse_cover(day_text()))
        self.assertEqual(r.resolve("Deh Cho")[0], "sheryl-yakeleya")
        self.assertEqual(r.resolve("Tu Nedhe -Wiilideh")[0], "richard-edjericon")
        self.assertEqual(r.resolve("Yellowkni fe South")[0], "caroline-wawzonek")
        self.assertIsNone(r.resolve("Nowhere")[0])


class Votes(unittest.TestCase):
    def setUp(self):
        self.text = day_text()
        self.divs = nt.parse_votes(self.text)
        self.resolver = nt.CoverResolver(nt.parse_cover(self.text))

    def test_six_divisions_all_tally(self):
        self.assertEqual([(d["yeas"], d["nays"], d["abstentions"]) for d in self.divs],
                         [(17, 0, 0), (16, 0, 0), (8, 0, 6), (9, 0, 6), (9, 0, 6), (16, 0, 0)])
        for d in self.divs:
            votes, ok, note = nt.resolve_division(d, self.resolver)
            self.assertTrue(ok, (d["seq"], note))

    def test_one_list_for_opposed_and_abstaining(self):
        # "All those opposed, please stand. All those abstaining, please
        # stand." then ONE list: the result gives zero opposed, 6 abstaining.
        d = self.divs[2]
        votes, ok, _ = nt.resolve_division(d, self.resolver)
        abst = {v["member_key"] for v in votes if v["position"] == "Abstain"}
        self.assertIn("caroline-wawzonek", abst)
        self.assertEqual(len(abst), 6)
        self.assertEqual(d["question"], "MOTION 98-20(1): NORTHWEST TERRITORIES DOMESTIC ENERGY PRODUCTION "
                                        "AND USE IN THE NORTHWEST TERRITORIES")

    def test_bill_and_stage(self):
        self.assertEqual((self.divs[4]["bill_number"], self.divs[4]["stage"]), ("66", "Second Reading"))
        self.assertEqual((self.divs[5]["bill_number"], self.divs[5]["stage"]), ("67", "Third Reading"))
        self.assertIn("FERTILITY", self.divs[3]["question"])
        self.assertIn("WHEREAS", self.divs[3]["motion_text"])

    def test_both_sides_one_list_is_a_gap(self):
        text = ("YELLOWKNIFE, NORTHWEST TERRITORIES\nMR. SPEAKER: All those in favour, please stand.\n"
                "RECORDED VOTE\nCLERK OF THE HOUSE (Mr. Glen Rutland): The Member for Sahtu.\n"
                "MR. SPEAKER: All those opposed, please stand. All those abstaining, please stand.\n"
                "CLERK OF THE HOUSE (Mr. Glen Rutland): The Member for Monfwi. The Member for Frame Lake.\n"
                "MR. SPEAKER: The results of the recorded vote: 1 in favour, 1 opposed, 1 abstaining.")
        (d,) = nt.parse_votes(text)
        self.assertIn("both", d["problem"])


class Collect(unittest.TestCase):
    def test_collect_stores_the_day(self):
        conn = db.init_db(db.connect(":memory:"))
        pages = {nt.BASE + "/robots.txt": "User-agent: *\nDisallow: /admin\n",
                 nt.LISTING: fxz("nt_hansard_listing_p0.html.gz"),
                 DAY_URL: b"%PDF-1.7 stand-in: pdf_text is mocked"}
        ctx = Context(conn, _Client(pages), "nt", since="2026-11-06", until="2026-11-06", log=lambda *a: None)
        with mock.patch.object(nt, "pdf_text", return_value=day_text()):
            stats = nt.collect(ctx)
        self.assertEqual((stats["days_read"], stats["divisions"], stats["tally_gaps"]), (1, 6, 0), ctx.gaps)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_members WHERE prov='nt' AND sitting=1")
                         .fetchone()[0], 18)
        self.assertEqual(conn.execute("SELECT position FROM prov_votes WHERE division_key=? AND member_key=?",
                                      (ps.division_key("nt", 20, 1, "2026-11-06", 3), "kieron-testart"))
                         .fetchone()[0], "Yea")
        self.assertIsNone(ps.sitting_over_seats(conn, "nt"))
        with mock.patch.object(nt, "pdf_text", return_value=day_text()):
            again = nt.collect(Context(conn, _Client(pages), "nt", since="2026-11-06", until="2026-11-06",
                                       log=lambda *a: None))
        self.assertEqual(again["days_read"], 0)


class VotesAndProceedingsTests(unittest.TestCase):
    """The Votes and Proceedings as a second record (12 November 2026):
    the OCR text of 3 June 2026 as the Mini read it (pdftoppm -r 300 -gray,
    tesseract --psm 6), against the 20th Assembly's cover (6 November 2026,
    plus Inuvik Twin Lakes, vacant by then)."""

    def setUp(self):
        from src.ingest import prov_nt_vp as vp
        self.vp = vp
        with open(os.path.join(FIX, "nt_vp_260603.ocr.txt"), encoding="utf-8") as fh:
            self.votes = vp.parse_votes(fh.read())
        cover = nt.parse_cover(day_text())
        cover["members"].append({"key": "lesa-semmler", "name": "Lesa Semmler", "given": "Lesa",
                                 "surname": "Semmler", "riding": "Inuvik Twin Lakes"})
        self.resolver = nt.CoverResolver(cover)

    def test_every_vote_reads_with_its_counts_across_a_page_break(self):
        self.assertEqual([vp_counts(v) for v in self.votes],
                         [(10, 0, 7), (11, 3, 0), (15, 0, 0), (16, 0, 0), (16, 0, 0), (16, 0, 0)])
        self.assertEqual(self.votes[1]["nay_labels"], ["Range Lake", "Tu Nedhé-Wiilideh", "Yellowknife Centre"])
        self.assertEqual(self.votes[0]["nay_labels"], [])
        for v in self.votes:
            _votes, ok, note = nt.resolve_division(dict(v, problem=None), self.resolver)
            self.assertTrue(ok, note)                      # an OCR slip ("Wililideh") still resolves

    def test_matched_by_counts_in_order_only_when_both_hold_as_many(self):
        hansard = [{"yeas": 10, "nays": 0, "abstentions": 7}, {"yeas": 16, "nays": 0, "abstentions": 0},
                   {"yeas": 16, "nays": 0, "abstentions": 0}]
        self.assertIs(self.vp.match(hansard, self.votes, 0), self.votes[0])
        self.assertIsNone(self.vp.match(hansard, self.votes, 1))      # 2 in the Hansard, 3 in the V&P
        hansard.append({"yeas": 16, "nays": 0, "abstentions": 0})
        self.assertIs(self.vp.match(hansard, self.votes, 3), self.votes[5])

    def test_a_failed_hansard_list_is_replaced_only_by_a_full_tally(self):
        hansard = [{"yeas": 11, "nays": 3, "abstentions": 0, "yea_labels": ["Frame Lake"] * 11,
                    "nay_labels": ["Range Lake", "Range Lake", "Yellowknife Centre"], "abs_labels": [],
                    "problem": None}]
        _v, ok, note = nt.resolve_division(hansard[0], self.resolver)
        self.assertFalse(ok)

        class Ctx:
            pass
        ctx = Ctx()
        ctx.nt_vp_days = {"2026-06-03": (self.votes, "https://example/vp.pdf")}
        orig = self.vp.day_votes
        self.vp.day_votes = lambda c, date, ld: c.nt_vp_days.get(date, (None, "none"))
        try:
            got = nt.second_record(ctx, {"date": "2026-06-03"}, hansard, 0, self.resolver, note)
            self.assertIsNotNone(got)
            votes, ok, why = got
            self.assertTrue(ok)
            self.assertTrue(why.startswith("names from the Votes and Proceedings"))
            self.assertEqual(sum(1 for v in votes if v["position"] == "Nay"), 3)
            self.assertIsNone(nt.second_record(ctx, {"date": "2026-06-04"}, hansard, 0, self.resolver, note))
        finally:
            self.vp.day_votes = orig

    def test_without_tesseract_or_before_2024_it_is_not_asked(self):
        class Ctx:
            second_records = True
        self.assertIsNone(self.vp.day_votes(Ctx(), "2023-10-04", nt.long_date)[0])
        self.assertIsNone(self.vp.day_votes(object(), "2026-06-03", nt.long_date)[0])

    def test_the_listing_gives_each_pdf_its_date(self):
        html = ('<a href="/sites/default/files/votes-and-proceedings/2026-08/June%203%2C%202026%20Votes%20and'
                '%20Proceedings.pdf">x</a>')
        self.assertEqual(self.vp.list_pdfs(html, nt.long_date),
                         [{"date": "2026-06-03", "url": nt.BASE + "/sites/default/files/votes-and-proceedings/"
                           "2026-08/June%203%2C%202026%20Votes%20and%20Proceedings.pdf"}])


def vp_counts(v):
    return (v["yeas"], v["nays"], v["abstentions"])


class HeadedResults1312(unittest.TestCase):
    """Votes of 2010 to 2026 called and not read until 13 December 2026: the
    Speaker's count in any other wording, under a RECORDED VOTE heading."""

    def vote(self, said, yea="Mr. Moses, Ms. Bisaro and Mr. Bromley", nay="Mr. Nadli",
             clerk="CLERK OF THE HOUSE (Mr. Mercer)"):
        text = ("YELLOWKNIFE, NORTHWEST TERRITORIES\nRECORDED VOTE\nMR. SPEAKER: All those in favour, please stand.\n"
                "{0}: {1}.\nMR. SPEAKER: All those opposed, please stand.\n{0}: {2}.\nMR. SPEAKER: {3}\n"
                "---Carried\nItem 18, first reading of bills.\n").format(clerk, yea, nay, said)
        got = nt.parse_votes(text)
        self.assertEqual(nt.recorded_votes_called(text), 1)
        return [(d["yeas"], d["nays"], d["abstentions"], len(d["yea_labels"]), len(d["nay_labels"])) for d in got]

    def test_the_wordings(self):
        for said in (
                "All those in favour, three; all those opposed, one; abstentions, zero. The motion is carried.",
                "All those abstaining, please stand. Thank you. For: three; against: one; abstaining: zero. Motion is carried.",
                "Results: yes, three; no, one; abstentions, zero. Motion is carried.",
                "All those abstaining? Three yes, one no, zero abstentions. The motion is carried.",
                "The Legislative Assembly recorded vote results: in favour, 3; opposed, 1. The motion is carried.",
                "No problem. The recorded vote: all those in favour, 3; those opposed, one. The motion is carried.",
                "All those abstaining. Three yes, one no. The motion is carried.",
                "The motion is three yes, one no, zero abstentions. The motion is carried. Three in favour, one against.",
                "To the motion, three yeses. One against. Zero abstention. The motion has passed.",
                "There are two no -- sorry, there are 3 in favour, 1 for no, 0 abstentions. Motion carried.",
                "To the motion, there is 3 in favour, 1 voted no, and zero for abstention. Motion carried.",
                "The results of the recorded vote are th ree in favour, one opposed, zero abstentions.",
                "All those in favour, 3. Those opposed, one. Abstentions, zero. Bill 15 has passed.",
                "The motion is carried three to one."):
            self.assertEqual(self.vote(said), [(3, 1, 0, 3, 1)], said)

    def test_a_count_that_cannot_be_paired_is_not_read(self):
        for said in ("Motion is carried unanimously.", "In favour, three; opposed, one; opposed, two. The motion is carried.",
                     "Three in favour and some opposed. The motion is carried."):
            self.assertEqual(self.vote(said), [], said)

    def test_who_reads_the_list(self):                  # 2012, 2014, 2015
        for clerk in ("HONOURARY TA BLE OFFICER (Mr. Tony Whitford)", "HONOURARY TABLE OFFICER (Mr. Whitford)",
                      "PRINCIPAL CLERK, CORPORATE AND INTERPARLIAMENTARY AFFAIRS (Ms. Bennett)",
                      "PRINCIPAL CLERK, COMMITTEES AND PUBLIC AFFAIRS (Mr. Ball)"):
            self.assertEqual(self.vote("Yes, three; no, one; abstentions, zero.", clerk=clerk), [(3, 1, 0, 3, 1)], clerk)

    def test_the_speaker_adds_a_member(self):           # 2 November 2016
        got = self.vote("For the record, Member for Deh Cho is also in support of the motion. All those in favour of "
                        "the motion: 3. All those opposed: 1. All those abstained: 0.",
                        yea="Member for Sahtu, Member for Thebacha", nay="Member for Kam Lake")
        self.assertEqual(got, [(3, 1, 0, 3, 1)])

    def test_no_one_opposing_and_the_contents_line(self):
        self.assertEqual(self.vote("The results of the recorded vote: 3 in favour, no abstentions, no one opposing.", nay=""),
                         [(3, 0, 0, 3, 0)])                                     # 26 February 2019
        self.assertIsNone(nt._HEAD.search("RECORDED VOTE ......................... 2602"))

    def test_three_unread_votes_count_as_three(self):   # 24 February 2014
        one = "RECORDED VOTE\nCHAIRMAN: All those in favour.\nCLERK (Ms. X): Mr. Moses.\nCHAIRMAN: Carried.\n---Carried\n"
        self.assertEqual(nt.recorded_votes_called("YELLOWKNIFE, NORTHWEST TERRITORIES\n" + one * 3), 3)

    def test_a_surname_one_letter_out(self):            # "Mr. Ramsey", 7 March 2014
        cover = {"members": [{"key": "david-ramsay", "name": "David Ramsay", "riding": "Kam Lake"}]}
        self.assertEqual(nt.CoverResolver(cover).resolve("Mr. Ramsey")[0], "david-ramsay")


if __name__ == "__main__":
    unittest.main()


class Speeches(unittest.TestCase):
    def test_turns_and_resolution(self):
        from src import prov_classify as pc, prov_speeches as sp
        from src.ingest import prov_nt_hansard as h
        conn = db.init_db(db.connect(":memory:"))
        pages = {nt.BASE + "/robots.txt": "User-agent: *\nDisallow: /admin\n",
                 DAY_URL: b"%PDF-1.7 stand-in: pdf_text is mocked"}
        ctx = Context(conn, _Client(pages), "nt", log=lambda *a: None)
        day = {"key": "nt-2026-11-06", "date": "2026-11-06", "url": DAY_URL, "document": DAY_URL}
        with mock.patch.object(nt, "pdf_text", return_value=day_text()):
            turns, problems = h.read_day(ctx, day)
        self.assertEqual((day["legislature"], day["session"]), (20, 1))
        labels = [t["label"] for t in turns]
        self.assertIn("MR. HAWKINS", labels)
        self.assertNotIn("CLERK OF THE HOUSE", " ".join(labels))
        hawkins = next(t for t in turns if t["label"] == "MR. HAWKINS")
        self.assertEqual(hawkins["hint"], "Robert Hawkins")
        got = sp.store_day(ctx, day, turns, h.resolver(ctx), pc.load_taxonomy(), pc.load_watchlist("nt"))
        self.assertEqual(got["members"], got["resolved"], got)
        subjects = {t["subject"] for t in turns if t["subject"]}
        self.assertIn("MOTION 100-20(1): MEDICAL TRAVEL COVERAGE FOR FERTILITY TREATMENTS", subjects)


class OlderLayouts(unittest.TestCase):
    """The 2019 and 2022 Hansards (legacy/ PDFs): one comma-separated list
    per side, "The results of the recorded vote are: 15 in favour", and a
    cover that misprints a constituency."""

    TEXT = ("YELLOWKNIFE, NORTHWEST TERRITORIES\nBILL 38: PROTECTED AREAS ACT, THIRD READING\n"
            "DEPUTY SPEAKER: The Member has requested a recorded vote.\nRECORDED VOTE\n"
            "All those in favour, please rise.\nCLERK OF THE HOUSE (Mr. Mercer):  The\n"
            "Member for Inuvik Twin Lakes, the Member f or Hay\nRiver South, the Member for Nahendeh.\n"
            "DEPUTY SPEAKE R: All those opposed, please\nrise. All those abstaining, please rise. The results of\n"
            "the recorded vote are: 3 in favour, zero opposed,\nand zero abstentions. The motion is carried.\n"
            "---Carried\nBill 38 has received its third reading.\n")
    COVER = {"speaker": None, "members": [
        {"key": "lesa-semmler", "riding": "Inuvik Twin Lakes"},
        {"key": "rocky-simpson", "riding": "Hay River South"},
        {"key": "shane-thompson", "riding": "Nahendah"}]}

    def test_one_list_and_the_result(self):
        (d,) = nt.parse_votes(self.TEXT)
        self.assertEqual((d["yeas"], d["nays"], d["abstentions"]), (3, 0, 0))
        self.assertEqual((d["bill_number"], d["stage"]), ("38", "Third Reading"))
        votes, ok, note = nt.resolve_division(d, nt.CoverResolver(self.COVER))
        self.assertTrue(ok, note)
        self.assertEqual(votes[-1]["member_key"], "shane-thompson")       # cover's "Nahendah"

    def test_a_misprint_is_never_a_guess_between_two(self):
        cover = {"speaker": None, "members": [{"key": "a", "riding": "Range Lake"},
                                              {"key": "b", "riding": "Rangi Lake"}]}
        self.assertIsNone(nt.CoverResolver(cover).resolve("Ranga Lake")[0])

    def test_a_vote_called_but_not_read_is_counted(self):
        self.assertEqual(nt.recorded_votes_called(day_text()), len(nt.parse_votes(day_text())))
        unread = self.TEXT.replace("3 in favour, zero opposed,\nand zero abstentions", "a majority")
        self.assertEqual((nt.recorded_votes_called(unread), len(nt.parse_votes(unread))), (1, 0))


class SpokenForms(unittest.TestCase):
    """The other ways the Hansard prints a recorded vote, from the 2010 to
    2026 sittings the backfill read (10 November 2026)."""

    COVER = {"speaker": None, "members": [
        {"key": "a", "name": "Frederick Blake", "riding": "Mackenzie Delta"},
        {"key": "b", "name": "Lesa Semmler", "riding": "Inuvik Twin Lakes"},
        {"key": "c", "name": "Diane Archie", "riding": "Inuvik Boot Lake"},
        {"key": "d", "name": "Robert C. McLeod", "riding": "Yellowknife South"},
        {"key": "e", "name": "Jackie Jacobson", "riding": "Nunakput"}]}

    def day(self, body, result="The results of the recorded vote: 3 in favour, zero opposed, 2 abstentions."):
        return ("YELLOWKNIFE, NORTHWEST TERRITORIES\nBILL 9: AN ACT, THIRD READING\n"
                "MR. SPEAKER: The Member has requested a recorded vote.\nRECORDED VOTE\n" + body +
                "\nMR. SPEAKER: " + result + " The motion is carried.\n---Carried\n")

    LISTS = ("MR. SPEAKER: All those in favour, please rise.\n"
             "CLERK OF THE HOUSE (Mr. Mercer): The Member for Mackenzie Delta, the member for Inuvik "
             "Twin Lakes, the Member for Nunakput.\n"
             "MR. SPEAKER: All those opposed, please stand. All those abstaining, please rise.\n"
             "DEPUTY CL ERK OF THE HO USE (Ms. Kay): The Member for Inuvik Boot Lake, the Member for "
             "Yellowknife South.\n")

    def read(self, text):
        (d,) = nt.parse_votes(text)
        votes, ok, note = nt.resolve_division(d, nt.CoverResolver(self.COVER))
        self.assertTrue(ok, note)
        return d, {v["member_key"]: v["position"] for v in votes}

    def test_split_labels_and_lower_case_member(self):
        d, got = self.read(self.day(self.LISTS))
        self.assertEqual(got, {"a": "Yea", "b": "Yea", "e": "Yea", "c": "Abstain", "d": "Abstain"})

    def test_counts_after_in_favour(self):
        d, _ = self.read(self.day(self.LISTS, "Colleagues, all those in favour, three. Zero opposed. Two abstentions."))
        self.assertEqual((d["yeas"], d["nays"], d["abstentions"]), (3, 0, 2))

    def test_abstentions_a_few_sentences_on(self):
        d, _ = self.read(self.day(self.LISTS, "Colleagues, the results are three in favour, zero opposed. "
                                              "Bill 9 has had third reading. Oh, and two abstentions."))
        self.assertEqual((d["yeas"], d["nays"], d["abstentions"]), (3, 0, 2))

    def test_result_split_by_a_page_break(self):
        text = self.day(self.LISTS, "The results of the recorded vote: 3 in favour,\n=====PAGE\n"
                                    "Page 3116 NORTHWEST TERRITORIES HANSARD March 9, 2018\n"
                                    "zero opposed, 2 abstentions.")
        d, _ = self.read(text)
        self.assertEqual((d["yeas"], d["abstentions"]), (3, 2))

    def test_a_ministers_abstaining_is_no_call(self):
        body = self.LISTS.replace("MR. SPEAKER: All those in favour",
                                  "HON. ROBERT C. MCLEOD: We will be abstaining.\nMR. SPEAKER: All those in favour")
        _, got = self.read(self.day(body))
        self.assertEqual(got["a"], "Yea")

    def test_flavour_and_a_dropped_word(self):
        body = (self.LISTS.replace("in favour", "in flavour")
                .replace("the member for Inuvik Twin Lakes", "the Member for Inuvik Lakes"))
        _, got = self.read(self.day(body))
        self.assertEqual(got["b"], "Yea")

    def test_a_misheard_constituency(self):
        res = nt.CoverResolver(self.COVER)
        self.assertEqual(res.resolve("Nunavut")[0], "e")

    def test_roll_call(self):
        body = ("SPEAKER (HON. SHANE THOMPSON): All those in favour.\n"
                "CLERK OF THE HOUSE (Mr. Rutland): The Member for Mackenzie Delta.\nMR. BLAKE: In favour.\n"
                "CLERK OF THE HOUSE (Mr. Rutland): The Member for Inuvik Twin Lakes.\nMS. SEMMLER: In favour.\n"
                "CLERK OF THE HOUSE (Mr. Rutland): Mr. Speaker, the Member for Nunakput has indicated he is "
                "in favour. The Member for Inuvik Boot Lake.\nHON. DIANE ARCHIE: Abstain.\n"
                "CLERK OF THE HOUSE (Mr. Rutland): The Member for Yellowknife South.\n"
                "HON. ROBERT C. MCLEOD: Abstaining.\n")
        _, got = self.read(self.day(body))
        self.assertEqual(got, {"a": "Yea", "b": "Yea", "e": "Yea", "c": "Abstain", "d": "Abstain"})

    def test_surnames_before_2015(self):
        body = ("MR. SPEAKER: All those in favour, please rise.\n"
                "CLERK OF THE HOUSE (Mr. Mercer): Mr. Blake, Ms. Semmler, Mr. Jacobson.\n"
                "MR. SPEAKER: All those opposed, please stand. All those abstaining, please rise.\n"
                "CLERK OF THE HOUSE (Mr. Mercer): Ms. Archie, Mr. McLeod.\n")
        _, got = self.read(self.day(body))
        self.assertEqual(got, {"a": "Yea", "b": "Yea", "e": "Yea", "c": "Abstain", "d": "Abstain"})


class SpacedOrdinal(unittest.TestCase):
    def test_17_th_assembly(self):
        # The 2012 to 2015 covers: "2nd Session Day 1 17 th Assembly".
        self.assertEqual(nt.session_of("NORTHWEST TERRITORIES\n2nd Session Day 1 17 th Assembly\nHANSARD"), (17, 2))


class RunTogether(unittest.TestCase):
    """pypdf 6.14 (the Mini's) reads some 2018-2020 PDFs a page to a line."""

    COVER = ("NORTHWEST TERRITORIES  LEGISLATIVE ASSEMBLY    3rd Session Day 27 18th Assembly   HANSARD\n"
             "=====PAGE\n \nLegislative Assembly of the Northwest Territories Members of the Legislative "
             "Assembly Speaker Hon. Jackson Lafferty (Monfwi)  ______________  Hon. Glen Abernethy (Great "
             "Slave) Government House Leader Minister of Health  Mr. Tom Beaulieu (Tu Nedhe-Wiilideh)  "
             "Mr. R.J. Simpson (Hay River North)  ______________ Officers Clerk of the Legislative Assembly "
             "Mr. Tim Mercer  Deputy Clerk Ms. Sarah KayCommittee Clerks Ms. Jennifer Franki-Smith (trainee)\n")

    def test_cover(self):
        cover = nt.parse_cover(self.COVER)
        self.assertEqual(cover["speaker"]["key"], "jackson-lafferty")
        self.assertEqual([(m["key"], m["riding"]) for m in cover["members"]],
                         [("glen-abernethy", "Great Slave"), ("tom-beaulieu", "Tu Nedhe-Wiilideh"),
                          ("r-j-simpson", "Hay River North")])

    def test_speeches(self):
        from src.ingest import prov_nt_hansard as h
        body = ("YELLOWKNIFE, NORTHWEST TERRITORIES Thursday, March 15, 2018 Members Present Hon. Glen "
                "Abernethy   The House met at 1:31 p.m. Prayer MR. DAVID BLACK: [English translation not "
                "provided.]  SPEAKER (Hon. Jackson Lafferty): Good afternoon, Members. " + "x " * 1000 +
                " MR. SPEAKER: Masi. DEPUTY CLERK OF THE HOUSE (Ms. Kay): Orders of the day. "
                "SOME HON. MEMBERS: Agreed.  ---Applause  The House adjourned at 4:02 p.m.\n")
        labels = [t["label"] for t in h.parse_day(body)]
        self.assertEqual(labels[:2], ["MR. DAVID BLACK", "SPEAKER (Hon. Jackson Lafferty)"])
        self.assertIn("MR. SPEAKER", labels)
        self.assertIn("SOME HON. MEMBERS", labels)

    def test_a_sitting_outside_yellowknife(self):
        from src.ingest import prov_nt_hansard as h
        body = ("INUVIK, NORTHWEST TERRITORIES\nMonday, August 28, 2023\nThe House met at 1:30 p.m.\n"
                "SPEAKER ( Hon. Frederick Blake Jr.) :\nMembers, this sitting is in Inuvik.\n"
                "The House adjourned at 3:00 p.m.\n")
        self.assertEqual(len(h.parse_day(body)), 1)


class NamedCountsAndDashedRidings(unittest.TestCase):
    COVER = {"speaker": None, "members": [
        {"key": "a", "name": "Bob McLeod", "riding": "Yellowknife South"},
        {"key": "b", "name": "Robert McLeod", "riding": "Inuvik Twin Lakes"},
        {"key": "c", "name": "Caroline Cochrane", "riding": "Range Lake"},
        {"key": "d", "name": "Kevin O'Reilly", "riding": "Frame Lake"}]}

    def test_each_count_after_its_side(self):
        # 6 March 2025 and 22 February 2016.
        text = ("YELLOWKNIFE, NORTHWEST TERRITORIES\nMR. SPEAKER: All those in favour, please stand.\n"
                "RECORDED VOTE\nCLERK OF THE HOUSE (Mr. Glen Rutland): Mr. O‟Reilly, Ms. Coch rane.\n"
                "MR. SPEAKER: All those opposed, please stand. All those abstaining, please stand.\n"
                "CLERK OF THE HOUSE (Mr. Glen Rutland): Mr. McLeod – Yellowknife South , "
                "Mr. McLeod – Inuvik Twin Lakes .\n"
                "MR. SPEAKER: Thank you. Those in favour, two. Opposed, zero. Abstentions, two. "
                "The motion is carried.\n---Carried\n")
        (d,) = nt.parse_votes(text)
        self.assertEqual((d["yeas"], d["nays"], d["abstentions"]), (2, 0, 2))
        votes, ok, note = nt.resolve_division(d, nt.CoverResolver(self.COVER))
        self.assertTrue(ok, note)
        self.assertEqual({v["member_key"]: v["position"] for v in votes},
                         {"c": "Yea", "d": "Yea", "a": "Abstain", "b": "Abstain"})


class BackfillForms(unittest.TestCase):
    """More spoken forms from the 2010-2026 backfill (11 November 2026)."""

    COVER = {"speaker": None, "members": [
        {"key": "a", "name": "Bob McLeod", "riding": "Yellowknife South"},
        {"key": "b", "name": "Robert McLeod", "riding": "Inuvik Twin Lakes"},
        {"key": "c", "name": "Kevin O'Reilly", "riding": "Frame Lake"},
        {"key": "d", "name": "Julie Green", "riding": "Yellowknife Centre"}]}

    def read(self, body):
        text = "YELLOWKNIFE, NORTHWEST TERRITORIES\n" + body
        divs = nt.parse_votes(text)
        res = nt.CoverResolver(self.COVER)
        got = []
        for d in divs:
            votes, ok, note = nt.resolve_division(d, res)
            self.assertTrue(ok, note)
            got.append(((d["yeas"], d["nays"], d["abstentions"]),
                        {v["member_key"]: v["position"] for v in votes}))
        self.assertEqual(nt.recorded_votes_called(text), len(divs))
        return got

    def test_committee_votes_for_and_against(self):
        # 27 February 2014: CHAIRMAN, "Votes are six for, nine against.", "McLeo d".
        (got,) = self.read("RECORDED VOTE CHAIRMAN (Mr. Bouchard): All those in favour, please stand.\n"
                           "DEPUTY CLERK OF THE HOUSE (Mr. Schauerte): Mr. O'Reilly, Ms. Green.\n"
                           "CHAIRMAN (Mr. Bouchard): All those opposed, please stand.\n"
                           "DEPUTY CLERK OF THE HOUSE (Mr. Schauerte): Mr. McLeo d – Yellowknife South, "
                           "Mr. McLeod of Inuvik Twin Lakes.\nCHAIRMAN (Mr. Bouchard): Votes are two for, two against.\n"
                           "---Defeated\n")
        self.assertEqual(got, ((2, 2, 0), {"c": "Yea", "d": "Yea", "a": "Nay", "b": "Nay"}))

    def test_mixed_case_clerk_and_a_name_printed_twice(self):
        # 3 March 2016 "Clerk of the House (Mr. Mercer):"; 9 March 2017 O'Reilly twice.
        (got,) = self.read("MR. SPEAKER: All those in favour, please stand.\nRECORDED VOTE\n"
                           "Clerk of the House (Mr. Mercer): Mr. O'Reilly, Ms. Green, Mr. O'Reilly.\n"
                           "MR. SPEAKER: All those opposed, please stand. All those abstaining, please stand.\n"
                           "All those in favour, 2; opposed, zero; abstentions, zero. The motion is carried\n")
        self.assertEqual(got, ((2, 0, 0), {"c": "Yea", "d": "Yea"}))

    def test_yes_and_no_with_the_heading_after_the_first_list(self):
        # 29 October 2026.
        (got,) = self.read("CHAIRPERSON (Mrs. Yakeleya): All those in favour, please stand.\n"
                           "DEPUTY CLERK OF THE HOUSE (Mr. Angus Wilson): The Member for Frame Lake. The Membe r "
                           "for Yellowknife Centre.\nCHAIRPERSON (Mrs. Yakeleya): All those opposed, please stand.\n"
                           "RECORDED VOTE\nDEPUTY CLERK OF THE HOUSE (Mr. Angus Wilson): The Member for "
                           "Yellowknife South.\nCHAIRPERSON (Mrs. Yakeleya): All those abstaining, please stand. "
                           "The results of the recorded vote are yes, 2. No, 1. Abstention, zero. The motion is "
                           "carried.\n")
        self.assertEqual(got, ((2, 1, 0), {"c": "Yea", "d": "Yea", "a": "Nay"}))

    def test_split_words_in_the_result(self):
        # 7 October 2015 "abste ntions", 9 March 2017 "oppos ed".
        (got,) = self.read("MR. SPEAKER: All those in favour, please stand.\nRECORDED VOTE\n"
                           "COMMITTEE CLERK TRAINEE (Mrs. Mager): Mr. O'Reilly, Ms. Green.\n"
                           "MR. SPEAKER: All those opposed, please stand. All those abstaining, please stand.\n"
                           "COMMITTEE CLERK TRAINEE (Mrs. Mager): Mr. McLeod - Yellowknife South.\n"
                           "MR. SPEAKER: The results of the recorded vote, 2 in favour; zero oppos ed; one "
                           "abste ntions. The motion is carried.\n")
        self.assertEqual(got, ((2, 0, 1), {"c": "Yea", "d": "Yea", "a": "Abstain"}))

    def test_an_unclosed_constituency_on_a_run_together_cover(self):
        cover = nt.parse_cover("Members of the Legislative Assembly Speaker Hon. Shane Thompson (Nahendeh)  "
                               "______  Mrs. Jane Weyallon Armstrong (Monfwi)  Mrs. Sheryl Yakeleya (Dehcho\n"
                               "______ Officers Clerk of the Legislative Assembly Mr. Glen Rutland\n")
        self.assertEqual([m["riding"] for m in cover["members"]], ["Monfwi", "Dehcho"])

    def test_a_prorogation_ends_the_day(self):
        from src.ingest import prov_nt_hansard as h
        body = ("YELLOWKNIFE, NORTHWEST TERRITORIES\nFriday, February 26, 2010\n"
                "MR. SPEAKER: Please be seated.\n---PROROGATION\nThe House prorogued at 1:15 p.m.\n")
        self.assertEqual(len(h.parse_day(body)), 1)

    def test_unnamed_first_call_and_in_favour_result(self):
        # 5 March 2026: "All those, please stand." names no side, and "results
        # of the recorded vote, 2 in favour. Opposed, zero. Abstentions, two."
        (got,) = self.read("MR. SPEAKER: The Member for Monfwi has asked for a recorded vote. "
                           "All those, please stand.\nRECORDED VOTE\n"
                           "CLERK OF THE HOUSE (Mr. Harjot Sidhu): The Member for Frame Lake. "
                           "The Member for Yellowknife Centre.\n"
                           "MR. SPEAKER: All those opposed, please stand. All those abstaining, please stand.\n"
                           "CLERK OF THE HOUSE (Mr. Harjot Sidhu): The Member for Yellowknife South. "
                           "The Member for Inuvik Twin Lakes.\n"
                           "MR. SPEAKER: Colleagues, results of the recorded vote, 2 in favour. Opposed, zero. "
                           "Abstentions, two. Motion has carried.\n---Carried\n")
        self.assertEqual(got, ((2, 0, 2), {"c": "Yea", "d": "Yea", "a": "Abstain", "b": "Abstain"}))

    def test_untrusted_forms_of_12_november(self):
        # The Speaker printed as reading both lists (4 October 2023, 31 October
        # 2024), "CLERK OF the House" and "CLERK OF OPERATIONS", "Mr. M cLeod",
        # "M s . Green", and "11 in favour. 5 opposed." with no abstentions.
        got = self.read(
            "MR. SPEAKER: All those in favour, please stand.\nRECORDED VOTE\nMR. SPEAKER: The Member for "
            "Frame Lake. The Member for Yellowknife Centre.\nMR. SPEAKER: All those opposed, please stand. "
            "All those abstaining, please stand.\nMR. SPEAKER: The Member for Yellowknife South. The Member "
            "for Inuvik Twin Lakes.\nMR. SPEAKER: Colleagues, all those in favour, 2. Opposed, zero. "
            "Abstentions, 2. Motion has carried.\n---Carried\n"
            "MR. SPEAKER: All those in favour, please stand.\nRECORDED VOTE\nCLERK OF the House (Mr. Glen "
            "Rutland): The Member for Frame Lake. The Member for Inuvik Twin Lakes.\nMR. SPEAKER: All those "
            "opposed, please stand.\nCLERK OF OPERATIONS (Ms. Bennett): Mr. M cLeod, Yellowknife South; "
            "M s . Green.\nMR. SPEAKER: The results of the recorded vote: 2 in favour. 2 opposed. The motion "
            "is carried.\n---Carried\n")
        self.assertEqual(got[0], ((2, 0, 2), {"c": "Yea", "d": "Yea", "a": "Abstain", "b": "Abstain"}))
        self.assertEqual(got[1], ((2, 2, 0), {"c": "Yea", "b": "Yea", "a": "Nay", "d": "Nay"}))

    def test_split_names_and_runs(self):
        self.assertEqual(nt._by_surname("Mr. O 'Reilly, M s . Green, Mr. M cLeod - Yellowknife South."),
                         ["Mr. O'Reilly", "Ms. Green", "Mr. McLeod (Yellowknife South)"])
        self.assertEqual([nt._flat(m) for m in nt._MEMBER.findall(
            "The Member for Nahendeh and the Member for Sahtu. the Member for Nunakput the Member for Kam Lake.")],
            ["Nahendeh", "Sahtu", "Nunakput", "Kam Lake"])

    def test_roll_call_answers_for_and_lowercase_member(self):
        # 28 March 2022: "MR. O'REILLY: For." and "The member for Yellowknife South."
        window = ("CLERK OF THE HOUSE (Mr. Tim Mercer): The Member for Frame Lake. MR. O'REILLY: For. "
                  "CLERK OF THE HOUSE (Mr. Tim Mercer): The member for Yellowknife South. HON. CAROLINE "
                  "WAWZONEK: Agreed. CLERK OF THE HOUSE (Mr. Tim Mercer): For Yellowknife Centre. "
                  "HON. JULIE GREEN: In favour. CLERK OF THE HOUSE (Mr. Tim Mercer): The Member for "
                  "Inuvik Twin Lakes. MR. MCLEOD: Against.")
        lists = nt._roll_call(window)
        self.assertEqual(lists["Yea"], ["Frame Lake", "Yellowknife South", "Yellowknife Centre"])
        self.assertEqual(lists["Nay"], ["Inuvik Twin Lakes"])

    def test_misheard_and_shortened_constituencies(self):
        res = nt.CoverResolver({"speaker": None, "members": [
            {"key": "e", "name": "Richard Edjericon", "riding": "Tu Nedhe-Wiilideh"},
            {"key": "f", "name": "Lesa Semmler", "riding": "Inuvik Twin Lakes"},
            {"key": "g", "name": "Diane Archie", "riding": "Inuvik Boot Lake"},
            {"key": "h", "name": "R.J. Simpson", "riding": "Hay River North"},
            {"key": "i", "name": "Rocky Simpson", "riding": "Hay River South"}]})
        self.assertEqual(res.resolve("Tu Nedhe-Weledeh")[0], "e")
        self.assertEqual(res.resolve("Boot Lake")[0], "g")
        self.assertIsNone(res.resolve("Inuvik")[0])
        great = nt.CoverResolver({"speaker": None, "members": [{"key": "g", "name": "Glen Abernethy",
                                                                "riding": "Great Slave"}]})
        self.assertEqual(great.resolve("Great")[0], "g")                   # 30 October 2018
        self.assertEqual(res.resolve("Inuvik Boot Leg")[0], "g")
        self.assertIsNone(res.resolve("Hay River")[0])
        self.assertIsNone(res.resolve("Hay River sore")[0])


class LongTail1211(unittest.TestCase):
    def test_a_constituency_missing_from_the_days_cover(self):
        # 12 December 2019 prints neither Simpson on its cover.
        cover = {"speaker": None, "members": [{"key": "kevin-oreilly", "name": "Kevin O'Reilly",
                                               "riding": "Frame Lake"}]}
        terms = [("rj-simpson", "Hay River North", "2019-11-01", None),
                 ("rocky-simpson", "Hay River South", "2019-11-01", None)]
        r = nt.CoverResolver(cover, terms, "2019-12-12")
        self.assertEqual(r.resolve("Hay River North")[0], "rj-simpson")
        self.assertEqual(r.resolve("Frame Lake")[0], "kevin-oreilly")
        self.assertIsNone(r.resolve("Nahendeh")[0])

    def test_by_election_picks_the_term_in_force(self):
        terms = [("a", "Monfwi", "2019-11-01", "2023-01-10"), ("b", "Monfwi", "2023-02-01", None)]
        r = nt.CoverResolver({"speaker": None, "members": []}, terms, "2023-03-30")
        self.assertEqual(r.resolve("Monfwi")[0], "b")

    def test_a_bare_spoken_result(self):
        text = "MR. SPEAKER: Abstentions, please stand.\n18 for those in favour, zero opposed, zero\nabstentions. The motion is carried."
        got = nt._results(text)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].counts, ["18", "zero", "zero"])


class RollCalls1312(unittest.TestCase):
    """Roll calls of 2018 to 2024 left untrusted until 13 December 2026."""

    C = "CLERK OF THE HOUSE (Mr. Tim Mercer): "

    def roll(self, *parts):
        return nt._roll_call("RECORDED VOTE\n" + "\n".join(parts))

    def test_confirmations_split_words_and_bare_constituencies(self):   # 28 and 31 March 2022
        got = self.roll(
            self.C + "The Member for Hay River South -- sorry, the Member for Hay River North.", "HON. R.J. SIMPSON: In favour.",
            self.C + "The Member for Kam Lake. She wishes to vote in favour of the bill. The Honourable M ember for "
                     "Range Lake. The Member has indicated she votes in favour of the bill. The Member for Monfwi.",
            "MS. WEYALLON-ARMSTRONG: Against.",
            self.C + "The Member has indicated that she is opp osed to the motion. The Member for Hay River South. The "
                     "Member has indicated that he is for third reading of the bill.",
            self.C + "Yellowknife North.", "MR. JOHNSON: In favour The Member for Tu Nedhe-Wiilideh.",
            "MR. EDJERICON: Against.", self.C + "Member for Sahtu.", "HON. PAULIE CHINNA: Favour.",
            self.C + "The Member for Sahtu has indicated she is in favour of the motion.")
        self.assertEqual(got, {"Yea": ["Hay River North", "Kam Lake", "Range Lake", "Hay River South", "Yellowknife North",
                                       "Sahtu"], "Nay": ["Monfwi", "Tu Nedhe-Wiilideh"], "Abstain": []})

    def test_one_constituency_called_for_two_members(self):             # 3 June 2022
        got = self.roll(self.C + "The Member for Yellowknife South.", "HON. CAROLINE WAWZONEK: In favour.",
                        self.C + "The Member for Sahtu.", "HON. PAULIE CHINNA: In favour.",
                        self.C + "The Member for Yellowknife South.", "HON. JULIE GREEN: In favour.")
        self.assertEqual(got["Yea"], ["Hon. Wawzonek", "Sahtu", "Hon. Green"])
        cover = {"members": [{"key": "caroline-wawzonek", "name": "Caroline Wawzonek", "riding": "Yellowknife South"},
                             {"key": "julie-green", "name": "Julie Green", "riding": "Yellowknife Centre"}]}
        self.assertEqual(nt.CoverResolver(cover).resolve("Hon. Green")[0], "julie-green")

    def test_an_answer_not_caught_is_not_guessed(self):                 # 1 June 2022
        got = self.roll(self.C + "The Member for Deh Cho.", "MR. BONNETROUGE: For.",
                        self.C + "The Member for Yellowknife South.", "HON. CAROLINE WAWZONEK: (audio).",
                        self.C + "The Member for Range Lake.", "HON. CAROLINE COCHRANE: Abstain.",
                        self.C + "The Member for Kam Lake.", "MS. CLEVELAND: For.")
        self.assertEqual(got, {"Yea": ["Deh Cho", "Kam Lake"], "Nay": [], "Abstain": ["Range Lake"]})

    def vote(self, body):
        return nt.parse_votes("YELLOWKNIFE, NORTHWEST TERRITORIES\nMR. SPEAKER: " + body)[0]

    def test_words_the_pdf_split_lose_neither_the_vote_nor_a_name(self):
        for said, want in (("one in fav our, 14 opposed, one abstention", (1, 14, 1)),          # 29 October 2018
                           ("i n favour, 18; opposed, zero; abstentions, zero", (18, 0, 0)),    # 22 September 2017
                           ("four in favour of the motion; 12 opposed to the motion; and no abstentions", (4, 12, 0))):
            d = self.vote("All those in favour, please rise.\nRECORDED VOTE\n" + self.C +
                          "The Member for Kam Lake, the Member fo r Nahendeh, the Member of Inuvik Twin Lakes, the Member "
                          "for Sahtu.\nMR. SPEAKER: The results of the recorded vote: " + said + ". The motion is defeated.")
            self.assertEqual((d["yeas"], d["nays"], d["abstentions"]), want)
            self.assertEqual(d["yea_labels"], ["Kam Lake", "Nahendeh", "Inuvik Twin Lakes", "Sahtu"])

    def test_results_and_calls(self):
        d = self.vote("All those in favour? All those opposed? All those in favour, please rise.\nRECORDED VOTE\n" +
                      self.C + "The Member for Thebacha. The Member Nunakput, the Member for Deh Cho\n"
                      "MR. SPEAKER: All those opposed, please rise. The results of the recorded vote: three in favour, "
                      "zero opposed, zero abstentions. The motion is carried.")
        self.assertEqual((d["yea_labels"], d["problem"]), (["Thebacha", "Nunakput", "Deh Cho"], None))
        d = self.vote("All those in favour, please stand.\nRECORDED VOTE\n" + self.C + "The Member for Sahtu.\n"
                      "MR. SPEAKER: All those opposed, please stand. For all those abstaining, please stand.\n" + self.C +
                      "The Member for Thebacha.\nMR. SPEAKER: The results are 1 in favour, zero opposed, 1 for "
                      "abstaining. The motion has passed.")                          # 29 February 2024
        self.assertEqual((d["abstentions"], d["yea_labels"], d["abs_labels"]), (1, ["Sahtu"], ["Thebacha"]))
        d = self.vote("All those in favour, please stand.\nRECORDED VOTE\n" + self.C + "The Member for Sahtu.\n"
                      "MR. SPEAKER: Those opposed, please stand. Abstentions, please stand. 1 for those in favour, zero "
                      "opposed, zero abstentions. The motion is carried.")           # 28 February 2024
        self.assertEqual((d["yeas"], d["yea_labels"]), (1, ["Sahtu"]))
