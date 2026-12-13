"""NI Marshalled Lists of Amendments (src/ingest/ni_marshalled.py, tools/ni_marshalled.py, ni_classify)."""

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.ingest import ni_hansard, ni_marshalled as nm  # noqa: E402

PAGE = """<html><head><title>x</title></head><body>
<a href="/assembly-business/legislation/2011-2016-mandate/primary-legislation-current-bills/welfare-reform-bill/">Welfare Reform Bill</a>
<h1>Welfare Reform Bill Marshalled List of Amendments Further Consideration Stage Tuesday 24 February 2015</h1>
<p>Amendments tabled up to 9.30 am Thursday, 19 February 2015 and selected for debate</p>
<p>Amendment 1</p><p>Clause 10</p><p>, Page 4, Line 38</p><p>At end insert -</p>
<p>&lsquo;(3A) the lower rate shall be no less than two thirds of the higher rate.&rsquo;</p>
<p>Mr Steven Agnew</p>
<p>Amendment 2  [Made]</p><p>Clause 26</p><p>At end insert - &lsquo;(c) abortion services shall not be commissioned.&rsquo;</p>
<p>Mrs Dolores Kelly</p><p> Mr Alex Attwood</p>
<p><span>Amendment 3 </span><span> [Negatived on a cross community vote] </span><span>Clause 2</span>
<span>At end insert - &lsquo;(2B) to promote <em>Irish-medium</em> education.&rsquo;</span></p><p>Mr Trevor Lunn</p>
<p>Find MLAs</p><p>Locate MLAs</p><p>Back to top</p><p>Contact us</p></body></html>"""


class ParseTests(unittest.TestCase):
    def test_list_page(self):
        ml = nm.parse_list(PAGE)
        self.assertEqual((ml.bill, ml.stage, ml.sitting),
                         ("welfare reform bill", "further consideration", datetime.date(2015, 2, 24)))
        self.assertEqual(sorted(ml.amendments), [1, 2, 3])
        self.assertNotIn("Negatived", ml.amendments[3])
        self.assertIn("Irish-medium education", ml.amendments[3])
        self.assertIn("two thirds of the higher rate", ml.amendments[1])
        self.assertNotIn("Agnew", ml.amendments[1])
        self.assertNotIn("Attwood", ml.amendments[2])
        self.assertNotIn("Contact", ml.amendments[2])

    def test_a_lone_unnumbered_amendment_is_number_one(self):
        page = ("<p><strong>Criminal Justice Bill Marshalled List of Amendments Further Consideration Stage<br>"
                "Tuesday 5 March 2013</strong></p><p><strong>Amendment</strong></p><p>New Clause</p>"
                "<p>After Clause 11 insert - Ending the life of an unborn child</p><p>Mr Paul Givan</p>")
        ml = nm.parse_list(page)
        self.assertEqual(ml.sitting, datetime.date(2013, 3, 5))
        self.assertEqual(list(ml.amendments), [1])
        self.assertIn("unborn child", ml.amendments[1])

    def test_not_a_list(self):
        self.assertIsNone(nm.parse_list("<h1>Welfare Reform Bill</h1>"))

    def test_bill_named_in_subjects(self):
        self.assertEqual(nm.bill_in("Amendment 13 - Further Consideration Stage: Domestic Abuse and Family "
                                    "Proceedings Bill (NIA Bill 03/17-22) [Ms X]"),
                         "domestic abuse and family proceedings bill")
        self.assertEqual(nm.bill_in("CS - Inquiry into Historical Institutional Abuse Bill - Amendment 9 [Mr C]"),
                         "inquiry into historical institutional abuse bill")
        self.assertIsNone(nm.bill_in("Rose Energy - Amendment 1: Motion Amendment 1 [Mr M McLaughlin]"))
        self.assertEqual(nm.stage_of("CS - Criminal Justice Bill - Amendment 18"), "consideration")

    def test_links_and_lists(self):
        root = "/assembly-business/legislation/2011-2016-mandate/"
        got = nm.links(PAGE, root)
        self.assertEqual(got, [root + "primary-legislation-current-bills/welfare-reform-bill/"])
        self.assertTrue(nm.is_list(root + "x/welfare-reform-bill-marshalled-list-of-amendments-fcs/"))

    def test_pick_the_days_list_before_an_older_one(self):
        lists = [("b bill", "consideration", "2015-02-03", "u-old"), ("b bill", "consideration", "2015-02-10", "u"),
                 ("b bill", "consideration", "2015-02-10", "u-annotated"),
                 ("b bill", "further consideration", "2015-02-10", "u-fcs")]
        self.assertEqual(nm.pick(lists, "b bill", "consideration", datetime.date(2015, 2, 10)), "u")
        self.assertEqual(nm.pick(lists, "b bill", "consideration", datetime.date(2015, 2, 5)), "u-old")
        self.assertIsNone(nm.pick(lists, "b bill", "consideration", datetime.date(2015, 4, 5)))


class ClassifyHookTests(unittest.TestCase):
    def test_no_text_division_gets_the_lists_wording(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ni_classify
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO ni_marshalled VALUES (?,?,?,?,?,?,?)",
                     ("u", 2, "welfare reform bill", "further consideration", "2015-02-24",
                      "At end insert - (c) abortion services shall not be commissioned.", "now"))
        lists = ni_classify.marshalled_lists(conn)
        ev = ni_hansard.Evidence(doc_id="1", when=datetime.date(2015, 2, 24),
                                 item_name="Welfare Reform Bill: Further Consideration Stage")
        row = {"subject": "Amendment 2 - Further Consideration Stage: Welfare Reform Bill (NIA Bill 13/11-15)"}
        got = ni_classify.from_marshalled(conn, lists, ev, row)
        self.assertEqual((got.source, got.amendment_no, got.on_amendment),
                         (ni_hansard.AMENDMENT_TEXT, 2, True))
        self.assertIn("abortion", got.classify_fields[1])
        other = ni_classify.from_marshalled(conn, lists, ev, {"subject": "Amendment 3 - Further Consideration "
                                                                         "Stage: Welfare Reform Bill"})
        self.assertEqual(other.source, ni_hansard.NO_TEXT)


if __name__ == "__main__":
    unittest.main()


class PdfListTests(unittest.TestCase):
    BILL = ("<h1>Severe Fetal Impairment Abortion (Amendment) Bill</h1><h3>Consideration Stage</h3><table><tr>"
            "<td>Annotated Marshalled List of Amendments - </td><td><a href=\"/globalassets/x/aml---con-stage.pdf\">"
            "14 December 2021</a></td></tr></table><h3>Further Consideration Stage</h3><table><tr><td>"
            "Marshalled List of Amendments - </td><td><a href=\"/globalassets/x/ml-fcs.pdf\">8 March 2022</a></td>"
            "</tr></table>")

    def test_bill_page_pdf_lists(self):
        self.assertEqual(nm.bill_name(self.BILL), "severe fetal impairment abortion amendment bill")
        got = nm.pdf_lists(self.BILL)
        self.assertEqual(got, [(nm.BASE + "/globalassets/x/aml---con-stage.pdf", "consideration",
                                datetime.date(2021, 12, 14)),
                               (nm.BASE + "/globalassets/x/ml-fcs.pdf", "further consideration",
                                datetime.date(2022, 3, 8))])

    def test_pdf_text(self):
        text = ("Marshalled List\nAmendment 1 [Negatived on division]\nClause 1, Page 1, Line 5\nLeave out 'fatal'\n"
                "Ms Paula Bradshaw\nSevere Fetal Impairment Abortion (Amendment) Bill ML1 Bill 15/17-22\n"
                "Clause 2 [Question that Clause 2 stand part negatived on division]\nThe Members listed below give "
                "notice of their intention to oppose\nMs Clare Bailey [R]\n"
                "Page 2\nAmendment 2\nLong Title\nAt end insert 'and for connected purposes'\nMr Paul Givan\n")
        self.assertEqual(nm.parse_pdf_text(text), {1: "Clause 1, Page 1, Line 5 Leave out 'fatal'",
                                                   2: "Long Title At end insert 'and for connected purposes'"})
