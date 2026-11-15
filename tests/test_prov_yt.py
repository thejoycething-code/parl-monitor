"""Yukon Legislative Assembly (src/ingest/prov_yt.py), from pages the Mac Mini
fetched on 9 November 2026 (the Assembly allowlisted its address): the
members listing, the Journals page, and the 2026 Fall Sitting's Votes and
Proceedings as pypdf reads it."""
import gzip
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_names as pn, prov_store as ps  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.ingest import prov_yt as yt  # noqa: E402
from src.prov_fetch import Context  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov")
VP_URL = "https://yukonassembly.ca/sites/default/files/2026-10/vps-2026-fall-sitting.pdf"


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


def vp_text():
    with gzip.open(os.path.join(FIX, "yt_vp_2026_fall.txt.gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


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


def bills_page():
    with gzip.open(os.path.join(FIX, "yt_progress_bills.html.gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


def _pages():
    pages = {"https://yukonassembly.ca/robots.txt": fx("yt_robots.txt"),
             yt.ROSTER: fx("yt_mlas.html"), yt.JOURNALS: fx("yt_journals.html"),
             yt.BILLS: bills_page(), VP_URL: b"%PDF-1.7 stand-in: pdf_text is mocked"}
    for b in yt.parse_bills(bills_page()):
        if (b["legislature"], b["session"]) == (36, 1) and b["href"]:
            pages[b["href"]] = b"%PDF-1.7 bill stand-in"
    return pages


def _pdf_text(raw):
    return vp_text() if b"pdf_text is mocked" in raw else "An Act to amend the Elections Act."


def _roster_conn():
    conn = db.init_db(db.connect(":memory:"))
    for r in yt.parse_roster(fx("yt_mlas.html")):
        ps.upsert_member(conn, "yt", r["key"], name=r["name"], surname=r["surname"],
                         given=r["given"], riding=r["riding"], party=r["party"], sitting=1)
        ps.replace_terms(conn, "yt", r["key"], [{"legislature": 36, "party": r["party"],
                                                  "riding": r["riding"], "party_dated": 0}],
                         "roster", legislature=36)
    return conn


class Roster(unittest.TestCase):
    def test_the_listing_gives_21_members_with_slug_riding_and_party(self):
        rows = yt.parse_roster(fx("yt_mlas.html"))
        self.assertEqual(len(rows), 21)
        by = {r["key"]: r for r in rows}
        self.assertEqual((by["brad-cathers"]["name"], by["brad-cathers"]["surname"],
                          by["brad-cathers"]["riding"], by["brad-cathers"]["party"]),
                         ("Brad Cathers", "Cathers", "Lake Laberge", "Yukon Party"))
        self.assertEqual(by["debra-leigh-reti"]["surname"], "Reti")
        self.assertEqual(by["debra-leigh-reti"]["party"], "Yukon Liberal Party")
        self.assertEqual(sum(r["party"] == "New Democratic Party" for r in rows), 6)
        self.assertTrue(by["kate-white"]["photo"].startswith("https://yukonassembly.ca/"))



class ThirtyFifthLists(unittest.TestCase):
    """The 35th Legislature's V&P lists (May 2021 on, from the Mini's store
    on 10 November 2026): 'Clarke, N.' and 'Clarke, Y.' (two Clarkes), the
    two-word 'Van Bibber', and a heading under the NAYs ('SPEAKER'S
    STATEMENT', 'CASTING VOTE') that is not a name."""

    def setUp(self):
        with gzip.open(os.path.join(FIX, "yt_past_members.html.gz"), "rt", encoding="utf-8") as fh:
            html = fh.read()
        self.conn = db.init_db(db.connect(":memory:"))
        ctx = Context(self.conn, _Client({yt.PAST_MEMBERS: html}), "yt", log=lambda *a: None)
        yt.fetch_past_members(ctx, 35)
        self.res = yt.make_resolver(self.conn)

    def test_initialled_and_two_word_surnames_are_one_label_each(self):
        vocab = self.res.surname_vocab()
        yea = pn.split_name_run(["Silver Clarke, N. White", "McPhee McLean Blake"], vocab)
        nay = pn.split_name_run(["Dixon Cathers Istchenko", "Clarke, Y. Van Bibber"], vocab)
        self.assertEqual(yea, ["Silver", "Clarke, N.", "White", "McPhee", "McLean", "Blake"])
        self.assertEqual(nay, ["Dixon", "Cathers", "Istchenko", "Clarke, Y.", "Van Bibber"])
        keys = [self.res.resolve(l, "2021-05-13", 35)[0] for l in yea + nay]
        self.assertEqual(keys[1], "nils-clarke")
        self.assertEqual(keys[-2:], ["yvonne-clarke", "geraldine-van-bibber"])
        self.assertTrue(all(keys))

    def test_a_heading_ends_the_list(self):
        tokens = pn.vocab_tokens(self.res.surname_vocab())
        lines = ["Dixon Cathers", "7", "CASTING VOTE", "The Speaker voted"]
        names, total, _i = yt._take_list(lines, 0, tokens)
        self.assertEqual((names, total), (["Dixon Cathers"], 7))

    def test_a_surname_split_over_two_lines(self):
        # Journals, 6 October 2010: "Mitchell Fairclo" / "ugh Cardiff". The
        # 32nd Legislature's surnames.
        tokens = {"mitchell", "fairclough", "cardiff", "mcrobb", "inverarity", "cathers", "elias"}
        lines = ["Mitchell Fairclo", "ugh Cardiff  ", "McRobb Inverarity Cathers 7 ", "Elias", " ",
                 " A debate arising on the motion as amended"]
        names, total, _i = yt._take_list(lines, 0, tokens)
        self.assertEqual((names, total),
                         (["Mitchell Fairclough", "Cardiff", "McRobb Inverarity Cathers", "Elias"], 7))

    def test_a_nay_of_zero_is_an_empty_list(self):
        # Journals, 26 March 2014: "NAY / 0 / Document Filed" read as two names.
        tokens = pn.vocab_tokens(self.res.surname_vocab())
        lines = ["   0 ", " ", "Document Filed ", "During Government Private Member' Business"]
        names, total, _i = yt._take_list(lines, 0, tokens)
        self.assertEqual((names, total), ([], 0))


class MembersElected(unittest.TestCase):
    """12 November 2026: the past-members page lists each Legislature at
    dissolution, so the 32nd lacked Todd Hardy (died 2010) and Steve Cardiff,
    and 70 of Yukon's 2010 divisions failed. The returns read at the first
    sitting (Hansard of 23 November 2006 and 1 December 2011) name them."""

    TEXT_2006 = ("REPORT ON MEMBERS ELECTED \nClerk:   Pursuant to the provisions of the Elections Act, \n"
                 "were duly elected:  \nthe Electoral District of Copperbelt, Arthur Mitchell;  \n"
                 "the Electoral District of Mount Lorne, Steve Cardiff;  \n"
                 "the Electoral District of Whitehorse Centre, Todd Hardy;  \n"
                 "the Electoral District of Whitehorse West, Elaine Taylor. \n"
                 "Signed by Patrick L. Michael, \nClerk of the Yukon Legislative Assembly.\u201d \n")
    TEXT_2011 = ("REPORT ON MEMBERS ELECTED \nbeen elected: \n\u201cCopperbelt North, Currie Dixon; \n"
                 "\u201cMount Lorne-Southern Lakes, Kevin Barr; \n\u201cWhitehorse Centre, Liz Hanson; \n"
                 "\u201cSincerely, \n\u201cJo-Ann Waugh \n")

    def setUp(self):
        with gzip.open(os.path.join(FIX, "yt_past_members.html.gz"), "rt", encoding="utf-8") as fh:
            html = fh.read()
        self.conn = db.init_db(db.connect(":memory:"))
        self.gaps = []
        self.ctx = Context(self.conn, _Client({yt.PAST_MEMBERS: html}), "yt", log=lambda *a: None)
        self.ctx.gap = self.gaps.append
        yt.fetch_past_members(self.ctx)

    def test_both_forms_read(self):
        self.assertEqual(yt.parse_members_elected(self.TEXT_2006),
                         [("Copperbelt", "Arthur Mitchell"), ("Mount Lorne", "Steve Cardiff"),
                          ("Whitehorse Centre", "Todd Hardy"), ("Whitehorse West", "Elaine Taylor")])
        self.assertEqual(yt.parse_members_elected(self.TEXT_2011),
                         [("Copperbelt North", "Currie Dixon"), ("Mount Lorne-Southern Lakes", "Kevin Barr"),
                          ("Whitehorse Centre", "Liz Hanson")])

    def test_only_members_missing_from_the_legislature_are_added(self):
        self.assertEqual(yt.add_members_elected(self.ctx, 32, yt.parse_members_elected(self.TEXT_2006)), 2)
        self.assertEqual(yt.add_members_elected(self.ctx, 33, yt.parse_members_elected(self.TEXT_2011)), 0)
        res = yt.make_resolver(self.conn)
        self.assertEqual(res.resolve("Cardiff", "2010-04-07", 32)[0], "steve-cardiff")
        self.assertEqual(res.resolve("Hardy", "2010-04-06", 32)[0], "todd-hardy")
        self.assertEqual(res.resolve("Hanson", "2011-12-07", 33)[0], "liz-hanson")

    def test_a_legislature_before_the_page_is_no_gap(self):
        self.assertEqual(yt.fetch_past_members(self.ctx, 31), 0)
        self.assertEqual(self.gaps, [])


class PastMembers(unittest.TestCase):
    def setUp(self):
        with gzip.open(os.path.join(FIX, "yt_past_members.html.gz"), "rt", encoding="utf-8") as fh:
            self.html = fh.read()

    def test_each_past_legislature_at_dissolution(self):
        rows = yt.parse_past_members(self.html)
        counts = {}
        for r in rows:
            counts[r["legislature"]] = counts.get(r["legislature"], 0) + 1
        self.assertEqual(counts, {35: 19, 34: 19, 33: 19, 32: 17})
        by = {(r["legislature"], r["key"]): r for r in rows}
        # A link split mid-name ("Harpe" + "r") is one name; the role is not.
        self.assertEqual((by[(35, "jeremy-harper")]["name"], by[(35, "jeremy-harper")]["riding"]),
                         ("Jeremy Harper", "Mayo-Tatchun"))
        self.assertEqual(by[(35, "ranj-pillai")]["name"], "Ranj Pillai")
        # Unlinked: the site's slug of the name. Linked: the page's own slug.
        self.assertEqual(by[(34, "ted-adel")]["party"], "Liberal Party")
        self.assertIsNone(by[(34, "ted-adel")]["href"])
        self.assertEqual(by[(32, "liz-hanson")]["name"], "Elizabeth Hanson")
        self.assertEqual(by[(34, "don-hutton")]["party"], "Independent")

    def test_stored_as_terms_without_touching_the_current_roster(self):
        conn = _roster_conn()
        ctx = Context(conn, _Client({yt.PAST_MEMBERS: self.html}), "yt", log=lambda *a: None)
        self.assertEqual(yt.fetch_past_members(ctx, 35), 19)
        cathers = conn.execute("SELECT name, sitting FROM prov_members WHERE prov='yt' AND "
                               "member_key='brad-cathers'").fetchone()
        self.assertEqual(tuple(cathers), ("Brad Cathers", 1))
        self.assertEqual(conn.execute("SELECT sitting FROM prov_members WHERE member_key='ranj-pillai'")
                         .fetchone()[0], 0)
        res = yt.make_resolver(conn)
        self.assertEqual(res.resolve("Ms. White", "2025-03-06", 35)[0], "kate-white")
        self.assertIsNone(res.resolve("Mr. Silver", "2026-10-29", 36)[0])
        # Read again: the same terms, not a second set.
        yt.fetch_past_members(ctx, 35)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_member_terms WHERE legislature=35")
                         .fetchone()[0], 19)

    def test_jeanie_mclean_sat_as_dendys(self):
        """The 34th Legislature's lists print "Dendys"; the past-members page
        lists her as Jeanie McLean (other_surnames, 10 November 2026)."""
        conn = _roster_conn()
        ctx = Context(conn, _Client({yt.PAST_MEMBERS: self.html}), "yt", log=lambda *a: None)
        yt.fetch_past_members(ctx, 34)
        res = yt.make_resolver(conn)
        self.assertEqual(res.resolve("Ms. Dendys", "2018-03-01", 34)[0], "jeanie-mclean")

    def test_the_34th_returns_add_no_second_dendys(self):
        """The 34th's returns print "Mountainview, Jeanie Dendys": not a new
        Member, and a key an earlier read made loses its term (12 November
        2026 left 180 divisions ambiguous between the two)."""
        conn = _roster_conn()
        ctx = Context(conn, _Client({yt.PAST_MEMBERS: self.html}), "yt", log=lambda *a: None)
        yt.fetch_past_members(ctx, 34)
        ps.upsert_member(conn, "yt", "jeanie-dendys", name="Jeanie Dendys", surname="Dendys",
                         given="Jeanie", riding="Mountainview", party=None, sitting=0, page_url=None)
        ps.replace_terms(conn, "yt", "jeanie-dendys", [{"legislature": 34, "riding": "Mountainview"}],
                         "members-elected", legislature=34)
        self.assertEqual(yt.add_members_elected(ctx, 34, [("Mountainview", "Jeanie Dendys")]), 0)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_member_terms WHERE prov='yt' "
                                      "AND member_key='jeanie-dendys'").fetchone()[0], 0)
        res = yt.make_resolver(conn)
        self.assertEqual(res.resolve("Dendys", "2018-03-01", 34)[0], "jeanie-mclean")

class Bills(unittest.TestCase):
    def test_every_legislature_tab_and_a_bills_newest_row(self):
        bills = yt.parse_bills(bills_page())
        self.assertEqual(len(bills), 428)
        self.assertEqual({(b["legislature"], b["session"]) for b in bills},
                         {(36, 1), (35, 1), (34, 3), (34, 2), (34, 1), (33, 1), (32, 1), (31, 1)})
        by = {(b["legislature"], b["number"]): b for b in bills}
        tenancy = by[(36, "8")]
        self.assertEqual((tenancy["sponsor"], tenancy["government"], tenancy["stages"][-1]),
                         ("Bellmore", True, {"stage": "Royal Assent", "date": "2026-11-05"}))
        self.assertTrue(tenancy["href"].startswith("https://yukonassembly.ca/sites/default/files/"))
        self.assertEqual(by[(36, "300")]["government"], False)          # Reti's elections bill
        self.assertEqual([s["stage"] for s in by[(36, "11")]["stages"]], ["First Reading", "Second Reading"])

    def test_older_tables_two_digit_dates_either_way_round(self):
        bills = yt.parse_bills(bills_page())
        by = {(b["legislature"], b["number"]): b for b in bills}
        self.assertEqual(by[(33, "62")]["stages"][0], {"stage": "First Reading", "date": "2013-11-06"})
        for b in bills:
            dates = [s["date"] for s in b["stages"]]
            self.assertEqual(dates, sorted(dates), (b["legislature"], b["number"]))


class Journals(unittest.TestCase):
    def test_sitting_periods_by_legislature_and_session(self):
        recs = yt.list_records(fx("yt_journals.html"))
        cur = [r for r in recs if (r["legislature"], r["session"]) == (36, 1)]
        self.assertEqual([(r["first"], r["last"]) for r in cur],
                         [("2025-12-08", "2025-12-18"), ("2026-03-19", "2026-05-11"),
                          ("2026-10-05", "2026-11-05")])
        self.assertEqual(cur[-1]["url"], VP_URL)
        self.assertTrue(all(r["legislature"] == 35 for r in recs if r not in cur))


class VotesAndProceedings(unittest.TestCase):
    def setUp(self):
        self.conn = _roster_conn()
        self.base = yt.make_resolver(self.conn)
        self.days, self.divs = yt.parse_vp(vp_text(), self.base.surname_vocab())

    def test_days_from_the_page_headers(self):
        self.assertEqual(len(self.days), 19)
        self.assertEqual(self.days[38], "2026-10-05")
        self.assertEqual(self.days[56], "2026-11-05")

    def test_every_division_passes_the_tally(self):
        self.assertEqual(len(self.divs), 26)
        res = pn.Aliased(self.base, pn.load_aliases("yt"), base=self.base)
        for d in self.divs:
            _votes, ok, note = yt.resolve_division(d, res, d["date"], 36)
            self.assertTrue(ok, "{0} {1}: {2}".format(d["date"], d["seq"], note))

    def test_a_bill_division_and_a_unanimous_one(self):
        first = self.divs[0]
        self.assertEqual((first["date"], first["yeas"], first["nays"], first["bill_number"],
                          first["stage"], first["result"]),
                         ("2026-10-06", 13, 7, "203", "Second Reading", "agreed to"))
        self.assertIn("Dixon", first["yea_labels"])
        self.assertIn("Reti", first["nay_labels"])
        nil = [d for d in self.divs if d["nays"] == 0]
        self.assertTrue(nil)
        self.assertEqual(nil[0]["nay_labels"], [])

    def test_a_long_ruling_before_the_division_keeps_its_bill(self):
        # A Speaker's ruling of twenty lines between the bill's call and a
        # division whose clause does not name the bill: the bill and stage
        # still come from the item, and an earlier item's never leak in.
        lines = vp_text().splitlines()
        at = next(i for i, l in enumerate(lines) if "Second Reading of Bill No. 203" in l)
        ruling = ["Speaker\u2019s ruling: the Member for Klondike rose on a point of order "
                  "about remarks made earlier in the debate, line {0}.".format(k) for k in range(20)]
        lines[at:at + 3] = ruling + ["A debate arising on the motion, and the question being put, "
                                     "it was agreed to on the following recorded division:"]
        _days, divs = yt.parse_vp("\n".join(lines), self.base.surname_vocab())
        first = divs[0]
        self.assertEqual((first["date"], first["bill_number"], first["stage"]),
                         ("2026-10-06", "203", "Second Reading"))
        motion = [d for d in divs if d["date"] == "2026-10-14"][0]     # Motion No. 175
        self.assertIsNone(motion["bill_number"])
        # Motion No. 195 rescinds Bill No. 8's Third Reading, behind a Speaker's
        # ruling: on the bill, at no stage of it.
        rescind = [d for d in divs if d["date"] == "2026-11-04"][2]
        self.assertEqual((rescind["bill_number"], rescind["stage"], rescind["result"]),
                         ("8", None, "negatived"))
        self.assertTrue(rescind["question"].startswith("Motion No. 195 \u2014 Rescinding Third Reading"))
        self.assertNotIn("practice in this House", rescind["question"])
        self.assertLessEqual(len(rescind["question"]), 600)

    def test_paired_members_are_no_vote(self):
        # The pairs of December 2020 follow the NAY list under "PAIRED".
        lines = vp_text().splitlines()
        at = next(i for i, l in enumerate(lines) if _LIST_HEAD_NAY(l))
        end = at + 1
        while end < len(lines) and lines[end].strip() and not lines[end].strip().startswith("The "):
            end += 1
        lines[end:end] = ["PAIRED", "Mr. Kent", "Ms. McPhee"]
        _days, divs = yt.parse_vp("\n".join(lines), self.base.surname_vocab())
        self.assertNotIn("PAIRED", divs[0]["nay_labels"])
        self.assertFalse([l for l in divs[0]["nay_labels"] if "Kent" in l])

    def test_an_amendment_is_said(self):
        self.assertEqual(self.divs[3]["vote_on"], "amendment")


def _LIST_HEAD_NAY(line):
    return yt._LIST_HEAD.match(line) and yt._LIST_HEAD.match(line).group(1) == "NAY"


class Collect(unittest.TestCase):
    def test_collect_stores_each_day_once(self):
        conn = db.init_db(db.connect(":memory:"))
        client = _Client(_pages())
        ctx = Context(conn, client, "yt", since="2026-10-01", log=lambda *a: None)
        with mock.patch.object(yt, "pdf_text", side_effect=_pdf_text):
            stats = yt.collect(ctx)
        self.assertEqual(stats["members"], 21)
        self.assertEqual(stats["records_listed"], 1)
        self.assertEqual((stats["bills"], stats["bill_texts"]), (19, 11))
        self.assertEqual(tuple(conn.execute("SELECT latest_stage, royal_assent FROM prov_bills WHERE "
                                      "bill_key=?", (ps.bill_key("yt", 36, 1, "8"),)).fetchone()),
                         ("Royal Assent", "2026-11-05"))
        self.assertEqual((stats["days_read"], stats["divisions"], stats["tally_gaps"]), (19, 26, 0))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_divisions WHERE prov='yt' "
                                      "AND positions_ok=1").fetchone()[0], 26)
        link = conn.execute("SELECT source_url FROM prov_divisions WHERE division_key="
                            "'yt-36-1-2026-10-06-1'").fetchone()[0]
        self.assertEqual(link, VP_URL + "#No.39")
        self.assertFalse(ctx.gaps)
        # The running V&P read again next week: nothing already read is stored again.
        ctx2 = Context(conn, _Client(_pages()), "yt", since="2026-10-01", log=lambda *a: None)
        with mock.patch.object(yt, "pdf_text", side_effect=_pdf_text):
            again = yt.collect(ctx2, roster=False)
        self.assertEqual((again["days_read"], again["divisions"]), (0, 0))


if __name__ == "__main__":
    unittest.main()


class OlderJournals(unittest.TestCase):
    """10 November 2026: before the 34th the page lists bare links; the file
    name carries legislature, session and dates. The '-Motions' twin and
    the territorial council before the 25th are not read."""

    HTML = ('<a href="//yukonassembly.ca/sites/default/files/inline-files/Journals-33-1-2015-04-02-2015-05-28.pdf">x</a>'
            '<a href="//yukonassembly.ca/sites/default/files/inline-files/Journals-33-1-2015-04-02-2015-05-28-Motions.pdf">x</a>'
            '<a href="//yukonassembly.ca/sites/default/files/inline-files/Journals-28-2-1996-02-15-1996-04-26.pdf">x</a>'
            '<a href="//yukonassembly.ca/sites/default/files/inline-files/Journals-18-2-1959-11-18-1959-12-11.pdf">x</a>')

    def test_periods_from_file_names(self):
        recs = yt.list_records(self.HTML)
        self.assertEqual([(r["legislature"], r["session"], r["first"], r["last"]) for r in recs],
                         [(33, 1, "2015-04-02", "2015-05-28"), (28, 2, "1996-02-15", "1996-04-26")])
        self.assertTrue(recs[0]["url"].startswith("https://yukonassembly.ca/"))


class ReviewedTotal(unittest.TestCase):
    """8 November 2023, Motion No. 821: the Journals print YEA 15 over eleven
    names; the Hansard poll and the Clerk say 11 yea, seven nay."""

    class Stub:
        def resolve(self, label, date, legislature, document=None):
            return "k" + label, "stub"

        def party_at(self, key, date, legislature):
            return None

    def raw(self, yeas):
        return {"yeas": yeas, "nays": 7, "yea_labels": ["Y{0}".format(i) for i in range(11)],
                "nay_labels": ["N{0}".format(i) for i in range(7)], "problem": None}

    def test_the_hansard_count_replaces_the_misprint(self):
        raw = self.raw(15)
        votes, ok, note = yt.resolve_division(raw, self.Stub(), "2023-11-08", 35,
                                              reviewed=pn.ReviewedDivisions.load("yt"),
                                              division_key="yt-35-1-2023-11-08-1")
        self.assertTrue(ok, note)
        self.assertEqual(raw["yeas"], 11)

    def test_without_the_entry_it_stays_untrusted(self):
        votes, ok, note = yt.resolve_division(self.raw(15), self.Stub(), "2023-11-08", 35)
        self.assertFalse(ok)


class ThirtyThirdJournals(unittest.TestCase):
    """Before the 34th Legislature the day's number stands alone above
    "VOTES AND PROCEEDINGS" and the date (2015); pypdf 6.14 puts a total
    between two names (backfill, 10 November 2026)."""

    TEXT = ("- 678 - \n \nNo. 200 \nVOTES AND PROCEEDINGS  \nOF THE  \nYUKON LEGISLATIVE ASSEMBLY \n"
            "First Session 33rd Legislature \nWednesday, April 22, 2015 \n"
            "The Speaker took the Chair at 1:00 p.m. \n"
            "A debate arising on Motion No. 926, and the question being put, it was agreed to on the \n"
            "following recorded division: \nYEA \nPasloski Kent Cathers \n4 Elias \n"
            "NAY \nHanson White  Barr 3 \n \nMotion No. 942 \n")

    def test_day_and_mid_line_total(self):
        vocab = {"Pasloski", "Kent", "Cathers", "Elias", "Hanson", "White", "Barr"}
        days, (d,) = yt.parse_vp(self.TEXT, vocab)
        self.assertEqual(days, {200: "2015-04-22"})
        self.assertEqual((d["date"], d["yeas"], d["nays"]), ("2015-04-22", 4, 3))
        self.assertEqual(d["nay_labels"], ["Hanson", "White", "Barr"])
        mid = yt.parse_vp(self.TEXT.replace("Hanson White  Barr 3", "Hanson 3 White Barr"), vocab)[1][0]
        self.assertEqual((mid["nays"], mid["nay_labels"]), (3, ["Hanson", "White", "Barr"]))

    def test_2010_blank_lines_and_nay_list_on_next_page(self):
        """2010 Journals (11 November 2026): blank lines between "No. 199" and
        the date, and a NAY list that starts after the next page's number."""
        text = ("No. 199 \n \nVOTES AND PROCEEDINGS \n \nof the \n \nYUKON LEGISLATIVE ASSEMBLY \n \n"
                "First Session 32nd Legislature \n \nTuesday, April 6, 2010 \n \n"
                "the question being put, it was agreed to on the following recorded Division: \n"
                "YEA \nPasloski Kent Cathers 3 \n \n \n -  408  -   \nNAY \nHanson White 2 \n \n")
        vocab = {"Pasloski", "Kent", "Cathers", "Hanson", "White"}
        days, (d,) = yt.parse_vp(text, vocab)
        self.assertEqual(days, {199: "2010-04-06"})
        self.assertEqual((d["yeas"], d["nays"], d["problem"]), (3, 2, None))
        self.assertEqual(d["nay_labels"], ["Hanson", "White"])
