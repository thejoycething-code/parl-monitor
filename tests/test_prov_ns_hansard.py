"""Nova Scotia Hansard speeches (src/ingest/prov_ns_hansard.py), from the full
sitting of 18 September 2026 (65-1) as the Mac Mini fetched it on 9 November
2026, and the 65th Assembly's roster table."""
import gzip
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_classify as pc, prov_speeches as sp, prov_store as ps  # noqa: E402
from src.ingest import prov_ns as ns, prov_ns_hansard as h  # noqa: E402
from src.prov_fetch import Context  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov")
URL = "https://nslegislature.ca/legislative-business/hansard-debates/assembly-65-session-1/house_26sep18"


def page():
    with gzip.open(os.path.join(FIX, "ns_hansard_260918_full.html.gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


def roster_conn():
    conn = db.init_db(db.connect(":memory:"))
    with open(os.path.join(FIX, "ns_roster_65.html"), encoding="utf-8") as fh:
        rows = ns.parse_roster_table(fh.read())
    for r in rows:
        ps.upsert_member(conn, "ns", r["key"], name=r["name"], surname=r["surname"], given=r["given"],
                         riding=r["riding"], party=r["party"], sitting=1)
        ps.replace_terms(conn, "ns", r["key"], [{"legislature": 65, "party": r["party"],
                                                  "riding": r["riding"], "party_dated": 0}],
                         "roster", legislature=65)
    return conn


class ParseDay(unittest.TestCase):
    def setUp(self):
        self.turns, self.slugs = h.parse_day(page())

    def test_turns_rubrics_and_subjects(self):
        self.assertEqual(len(self.turns), 321)
        rubrics = {t["rubric"] for t in self.turns}
        self.assertIn("Oral Questions Put By Members To Ministers", rubrics)
        self.assertIn("Statements By Members", rubrics)
        subjects = {t["subject"] for t in self.turns if t["subject"]}
        self.assertIn("PREM.: HISTORIC DEFICIT VS. TANGIBLE RESULTS - ADDRESS", subjects)
        # A heading printed over two bold paragraphs is one subject.
        self.assertIn("SACKVILLE-COBEQUID STAFF AND FAMILY: EFFORTS AND SUPPORT - THANKS", subjects)
        self.assertNotIn("Efforts And Support - Thanks", rubrics)
        self.assertIn("57", {t["bill"] for t in self.turns})

    def test_labels_link_their_profile_and_the_speaker_is_the_chair(self):
        self.assertEqual(self.slugs["HON. KENT SMITH"], "kent-smith")
        self.assertEqual(self.slugs["LISA LACHANCE"], "lisa-lachance")
        first = self.turns[3]
        self.assertEqual(first["label"], "HON. KENT SMITH")
        self.assertTrue(first["paras"][0].startswith("Speaker, I beg leave to table two reports."))
        self.assertTrue(sp.is_chair(self.turns[1]["label"]))
        self.assertEqual(sum(sp.is_chair(t["label"]) for t in self.turns), 153)



class OlderLayouts(unittest.TestCase):
    """The backfill from 2010 (12 November 2026): before 2025 a label's name
    anchor is left open ('<a name="speaker0007"><a href=...>'), and before
    2012 the sitting is a WordPerfect page inside the node's text field, its
    labels in plain text and its headings in <STRONG>."""

    def test_unclosed_name_anchor(self):
        html = ('<div class="hsd_body"><p>  <b>GOVERNMENT  NOTICES OF MOTION</b></p>'
                '<p>  <a name="speaker0009"><a href="/members/speaker/" title="View Profile">THE SPEAKER</a> '
                '<a href="#speaker0008" title="Previous">&laquo;</a> : The honourable Premier.</p>'
                '<p>  <a name="stephen-mcneil0002"><a href="/members/profiles/stephen-mcneil" class="hsd_mla" '
                'title="View Profile"> THE PREMIER</a> <a href="#stephen-mcneil0001">&laquo;</a> : '
                'I would like to make an introduction.</p></div>')
        turns, slugs = h.parse_day(html)
        self.assertEqual([t["label"] for t in turns], ["THE SPEAKER", "THE PREMIER"])
        self.assertEqual(slugs, {"THE PREMIER": "stephen-mcneil"})

    def test_wordperfect_page(self):
        html = ('<div class="field field-name-field-order-text field-type-text-long"><div class="field-items">'
                '<div class="field-item even"><HTML><BODY>'
                '<P><STRONG>GOVERNMENT NOTICES OF MOTION</STRONG></P>'
                '<P><SPAN STYLE="font-family: Times New Roman">MR. SPEAKER: The honourable Premier.</SPAN></P>'
                '<P><SPAN STYLE="font-family: Times New Roman">HON. DARRELL DEXTER (The Premier): Mr. Speaker, '
                'I beg leave to table.</SPAN></P>'
                '<P><SPAN>DATE: November 2, 2009</SPAN></P>'
                '<P><SPAN>MR. BELLIVEAU: Thank you.</SPAN></P></BODY></HTML></div></div></div>')
        turns, _slugs = h.parse_day(html)
        self.assertEqual([t["label"] for t in turns],
                         ["MR. SPEAKER", "HON. DARRELL DEXTER (The Premier)", "MR. BELLIVEAU"])
        self.assertEqual(turns[0]["rubric"], "Government Notices Of Motion")
        self.assertIn("DATE: November 2, 2009", turns[1]["paras"])

class UnclosedParagraphs(unittest.TestCase):
    """The pages of 2011 (61-3, house_11nov01) never close a <p>: 36
    sittings were stored unreadable ("no speaker turns parsed")."""

    HTML = ("<html><body><!-- END hansard_toc -->\n<div class=\"hsd_body\">\n"
            "<p class=\"hsd_center\">HALIFAX, TUESDAY,  NOVEMBER 1, 2011\n"
            "<p class=\"hsd_center\">SPEAKER\n"
            "<p class=\"hsd_general\">     <a name=\"speaker0001\"><a href=\"/members/speaker\" "
            "title=\"View Profile\">MR. SPEAKER</a> <a href=\"#speaker0002\" title=\"Next\">&raquo;</a> : "
            "Order, please.\n"
            "<p class=\"hsd_general\">We will begin the daily routine.\n"
            "<p class=\"hsd_general\"><a name=\"Keith_Bain0001\"><a href=\"/members/profiles/keith-bain\" "
            "class=\"hsd_mla\" title=\"View Profile\">MR. KEITH BAIN</a> <a href=\"#Keith_Bain0002\" "
            "title=\"Next\">&raquo;</a> :  Mr. Speaker, I beg leave to table a petition.\n"
            "</div></body></html>")

    def test_turns_are_read(self):
        turns, slugs = h.parse_day(self.HTML)
        self.assertEqual([t["label"] for t in turns], ["MR. SPEAKER", "MR. KEITH BAIN"])
        self.assertEqual(turns[0]["paras"], ["Order, please.", "We will begin the daily routine."])
        self.assertEqual(slugs, {"MR. KEITH BAIN": "keith-bain"})


class StoreDay(unittest.TestCase):
    def test_nearly_every_member_turn_resolves_by_its_link(self):
        conn = roster_conn()
        ctx = Context(conn, None, "ns", log=lambda *a: None)
        day = {"key": "ns-65-1-2026-09-18", "date": "2026-09-18", "legislature": 65,
               "session": 1, "url": URL, "document": URL}
        turns, slugs = h.parse_day(page())
        ctx.ns_slugs = slugs
        t = sp.store_day(ctx, day, turns, h.resolver(ctx), pc.load_taxonomy(), pc.load_watchlist("ns"))
        self.assertEqual(t["status"], "ok")
        self.assertEqual(t["members"], 321 - 153)
        self.assertEqual(t["resolved"], t["members"])
        keys = sp.resolve_turns(conn, "ns", h.resolver(ctx), turns, day["date"], 65)
        hows = [how for key, how in keys if key]
        self.assertGreater(hows.count("profile link"), 0.9 * len(hows))

    def test_a_truncated_page_is_not_stored_as_read(self):
        class Ctx:
            def __init__(self, html):
                self.html = html

            def text(self, url, slug, archive=True):
                return self.html
        day = {"key": "ns-65-1-2026-09-18", "date": "2026-09-18", "url": URL}
        full = page()
        turns, problems = h.read_day(Ctx(full), day)
        self.assertEqual((len(turns), problems), (321, []))
        turns, problems = h.read_day(Ctx(full[:len(full) // 2]), day)
        self.assertIsNone(turns)
        self.assertIn("truncated", problems[0])

    def test_an_unknown_slug_falls_back_to_the_name(self):
        conn = roster_conn()
        r = h.SlugResolver(conn, {"LISA LACHANCE": "not-in-the-store"},
                           __import__("src.prov_names", fromlist=["Resolver"]).Resolver.from_conn(conn, "ns"))
        key, how = r.resolve("LISA LACHANCE", "2026-09-18", 65)
        self.assertNotEqual(how, "profile link")


if __name__ == "__main__":
    unittest.main()
