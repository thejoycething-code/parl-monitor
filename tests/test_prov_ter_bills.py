"""The Northwest Territories' and Nunavut's bills (src/ingest/prov_ter_bills.py).

Rows as their lists printed them on 15 December 2026, cut to the parts read."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src import db, prov_classify as pc  # noqa: E402
from src.ingest import prov_ter_bills as tb  # noqa: E402


def nt_row(number, href, title, *steps):
    return ('<tr> <td class="views-field views-field-field-bill-number">{0} </td> <td><em><a href="{1}" hreflang="en">{2}</a></em>'
            '</td> <td>{3}</td> </tr>').format(number, href, title, "".join(
                '<span class="fill-teal" title="{0}"> </span>'.format(s) for s in steps))


NT = ("<table><tr> <th class=\"views-field-field-bill-number\">No.</th> </tr>"
      + nt_row("58 - 20(1)", "/documents-proceedings/bills/elections-act", "Elections Act",
               "First Reading - Completed on October 28, 2026", "Second Reading - Completed on October 29, 2026",
               "Committee Review - Completed on October 29, 2026", "Third Reading - Not completed", "Assent - Not completed")
      + nt_row("78 - 19(2)", "/content/a-bill", "A Bill", "First Reading - Completed on March 28, 2023",
               "Second Reading - Completed on March 29, 2023", "Committee Review - Completed on October 31, 0023",
               "Third Reading - Completed on October 04, 2023", "Assent - Completed on October 06, 2023")
      + nt_row("63 - 19(2)", "/documents-proceedings/bills/x", "X", "First Reading - Completed on November 01, 2022",
               "Second Reading - Completed on November 02, 2022", "Committee Review - Completed on November 01, 2022",
               "Third Reading - Completed on March 28, 2022", "Assent - Completed on March 30, 2022") + "</table>")

NU = """<table><tr class="odd"> <td class="views-field views-field-title"><strong> BILL 14<br>
 <span> <a href="/sites/default/files/2026-10/Bill_14_EF.pdf" type="application/pdf">AN ACT TO AMEND THE MEDICAL PROFESSION ACT</a></span></strong> </td>
 <td class="views-field views-field-field-date-of-notice"><time datetime="2026-10-22T09:00:00Z">October 22, 2026</time> </td>
 <td class="views-field views-field-field-first-reading"><time datetime="2026-10-23T13:30:00Z">October 23, 2026</time> </td>
 <td class="views-field views-field-field-reported"> </td>
 <td class="views-field views-field-field-reported-whole"><time datetime="2026-11-05T01:30:00Z">November 04, 2026</time> </td> </tr></table>"""
NU_COVER = "SECOND SESSION  \nSEVENTH LEGISLATIVE ASSEMBLY \nOF NUNAVUT \nBILL 14 \nAN ACT TO AMEND " + "the Medical Profession Act " * 20


def ctx_for(prov, texts):
    conn = db.init_db(db.connect(":memory:"))
    ctx = mock.Mock(conn=conn, tax=pc.load_taxonomy(), gaps=[], stop=lambda: False, refresh=False)
    ctx.gap = ctx.gaps.append
    ctx.text = lambda url, slug: texts.get(url)
    ctx.bytes = lambda url, slug: b"pdf"
    return ctx


class NorthwestTerritories(unittest.TestCase):
    def test_the_list_gives_number_assembly_session_title_and_completed_steps(self):
        first = tb.parse_nt_list(NT)[0]
        self.assertEqual((first["number"], first["legislature"], first["session"], first["title"], first["latest"]),
                         ("58", 20, 1, "Elections Act", "Committee Review"))
        self.assertEqual([(s["stage"], s["date"]) for s in first["stages"]],
                         [("First Reading", "2026-10-28"), ("Second Reading", "2026-10-29"), ("Committee Review", "2026-10-29")])

    def test_impossible_and_contradicting_dates_are_not_stored(self):
        _, typo, backwards = tb.parse_nt_list(NT)
        self.assertEqual([s["stage"] for s in typo["stages"]], ["First Reading", "Second Reading", "Third Reading", "Royal Assent"])
        self.assertEqual(typo["dropped"], ["Committee Review (impossible date)"])
        self.assertEqual([s["stage"] for s in backwards["stages"]], ["Committee Review"])
        self.assertEqual(backwards["latest"], "Royal Assent")

    def test_the_weekly_reads_the_newest_assembly_and_a_backfill_all(self):
        page = '<div class="field field--name-field-bill-full-text"><a href="/sites/default/files/b.pdf">Full Text of Bill</a></div>'
        texts = {tb.NT_LIST.format(0): NT}
        texts.update({b["page_url"]: page for b in tb.parse_nt_list(NT)})
        for every, n in ((False, 1), (True, 3)):
            ctx = ctx_for("nt", texts)
            with mock.patch.object(tb, "pdf_text", return_value="an act about elections " * 30):
                stats = tb.fetch_nt(ctx, pc.load_watchlist("nt"), every=every)
            self.assertEqual((stats["bills"], stats["bill_texts"], ctx.gaps), (n, n, []))
            row = ctx.conn.execute("SELECT title_en, latest_stage, royal_assent, text_read, text_url FROM prov_bills "
                                   "WHERE bill_key='nt-20-1/58'").fetchone()
            self.assertEqual(tuple(row), ("Elections Act", "Committee Review", None, 1,
                                          "https://www.ntlegislativeassembly.ca/sites/default/files/b.pdf"))


class Nunavut(unittest.TestCase):
    def test_the_dates_are_those_printed_not_the_utc_stamps(self):
        bill = tb.parse_nu_list(NU)[0]
        self.assertEqual((bill["number"], bill["title"]), ("14", "AN ACT TO AMEND THE MEDICAL PROFESSION ACT"))
        self.assertEqual([(s["stage"], s["date"]) for s in bill["stages"]],
                         [("First Reading", "2026-10-23"), ("Committee of the Whole", "2026-11-04")])

    def test_the_session_comes_from_the_cover_or_the_bill_is_a_gap(self):
        for text, stored in ((NU_COVER, 1), ("words about medicine " * 40, 0)):
            ctx = ctx_for("nu", {tb.NU_LIST: NU})
            with mock.patch.object(tb, "pdf_text", return_value=text):
                stats = tb.fetch_nu(ctx, pc.load_watchlist("nu"))
            self.assertEqual((stats["bills"], len(ctx.gaps)), (stored, 1 - stored))
            self.assertEqual([r[0] for r in ctx.conn.execute("SELECT bill_key FROM prov_bills")], ["nu-7-2/14"] * stored)
        self.assertEqual(tb.cover_session("FIRST SESSION,\nTWENTIETH LEGISLATIVE ASSEMBLY"), None)


if __name__ == "__main__":
    unittest.main()
