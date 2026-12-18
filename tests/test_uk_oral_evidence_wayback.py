import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import uk_oral_evidence_wayback as t  # noqa: E402
from tools.uk_oral_evidence import turns  # noqa: E402

PAGE = """<html><head><title>House of Commons - Health Committee - No - Minutes of Evidence: HC 6-ii</title></head>
<body><p>Oral Evidence</p><p>Taken before the Health Committee</p><p>on Tuesday 24 January 2012</p>
<p>Members present:</p><p>Mr Stephen Dorrell (Chair)</p><p>Rosie Cooper</p><p>Dr Sarah Wollaston</p>
<p>________________</p><p>Examination of Witnesses</p>
<p>Witnesses: Dame Julie Moore DBE, gave evidence.</p>
<p><b>Q202 Chair:</b> Good morning and thank you.</p>
<p><b>Dame Julie Moore:</b> I am Julie Moore.</p>
<p><b>Q203 Dr Wollaston:</b> What about abortion services?</p>
<p>And a second paragraph.</p>
<p><b>Rosie Cooper:</b> Thank you.</p></body></html>"""

REAL = """<html><head><title>House of Commons - Health Committee - Minutes of Evidence</title></head><body>
<h1 class="mainTitle">Health Committee - Minutes of Evidence<span>HC 6-ii</span></h1>
<h2 class="XFCTitle2B">Oral Evidence</h2><h4 class="XFCTitle4">Taken before the Health Committee</h4>
<h4 class="XFCTitle4">on Tuesday 24 January 2012</h4><h2 class="XFCTitle2B">Members present:</h2>
<p class="memberName">Mr Stephen Dorrell (Chair)</p><p class="memberName">Valerie Vaz</p>
<h2>________________</h2><p class="Para"><em>Witnesses: </em><strong>Dame Julie Moore</strong>.</p>
<p class="Para"><strong>Q210 Valerie Vaz:</strong> Could that not have been done?</p></body></html>"""

OLD = """<HTML><HEAD><TITLE>House of Commons - Value for money in the NHS - Health Committee</TITLE></HEAD><BODY>
<CENTER>Oral evidence</CENTER><P><CENTER>Taken before the Health Committee<BR>on</CENTER>
<P><CENTER>Thursday 25 March 2010</CENTER><P><CENTER>Members present</CENTER><P><CENTER><P>
<TABLE WIDTH="60%"><TR><TD VALIGN=TOP>Mr Kevin Barron, in the Chair
</TD><TD VALIGN=TOP>Dr Doug Naysmith</TD></TR></TABLE><P></CENTER>
<P><I>Witnesses: </I><B>Mr Andrew Haldenby</B>, Director, Reform, gave evidence.<BR>
<P>&nbsp;&nbsp;<B>Q1 Chair:</B> Good morning,
gentlemen.<BR>
<P>&nbsp;&nbsp;<I><B>Mr Haldenby:</B></I> Andrew Haldenby.<BR>
<P>&nbsp;&nbsp;<B>Q2&nbsp;&nbsp;Dr Naysmith:</B> What about abortion?
<P>&nbsp;&nbsp;<I><B>Mr Haldenby:</B></I> No.</BODY></HTML>"""


class WaybackEvidenceTests(unittest.TestCase):
    def test_parse_page(self):
        committee, dated, named, paras = t.parse_page(PAGE)
        self.assertEqual(committee, "Health Committee")
        self.assertEqual(dated, "2012-01-24")
        self.assertEqual(named, [("Mr Stephen Dorrell", True), ("Rosie Cooper", False),
                                 ("Dr Sarah Wollaston", False)])
        keys = t.keys_for(named)
        got = turns(paras, set(keys))
        self.assertEqual([w for w, _ in got], ["chair", "wollaston", "rosie cooper"])
        self.assertEqual(got[1][1], "What about abortion services? And a second paragraph.")
        self.assertEqual(keys["wollaston"], "Dr Sarah Wollaston")

    def test_heading_date_and_member_paras(self):
        committee, dated, named, paras = t.parse_page(REAL)
        self.assertEqual((committee, dated), ("Health Committee", "2012-01-24"))
        self.assertEqual(named, [("Mr Stephen Dorrell", True), ("Valerie Vaz", False)])
        got = turns(paras, set(t.keys_for(named)))
        self.assertEqual(got, [("valerie vaz", "Could that not have been done?")])

    def test_old_layout(self):
        committee, dated, named, paras = t.parse_page(OLD)
        self.assertEqual((committee, dated), ("Health Committee", "2010-03-25"))
        self.assertEqual(named, [("Mr Kevin Barron", True), ("Dr Doug Naysmith", False)])
        got = turns(paras, set(t.keys_for(named)))
        self.assertEqual(got, [("chair", "Good morning, gentlemen."), ("naysmith", "What about abortion?")])

    def test_not_evidence(self):
        self.assertIsNone(t.parse_page("<html><title>Report</title><p>Conclusions</p></html>"))

    def test_cdx(self):
        cdx = ("20120726070802 http://www.publications.parliament.uk/pa/cm201213/cmselect/cmhealth/6/120124.htm\n"
               "20130523072826 http://www.publications.parliament.uk/pa/cm201213/cmselect/cmhealth/1110/111002.htm\n"
               "20130523072826 http://www.publications.parliament.uk/pa/cm201213/cmselect/cmhealth/132/120417.htm\n"
               "20130523072826 http://www.publications.parliament.uk/pa/cm201213/cmselect/cmhealth/1/120131.htm\n")
        got = t.parse_cdx(cdx)
        self.assertEqual(sorted(got), ["/pa/cm201213/cmselect/cmhealth/1/120131.htm",
                                       "/pa/cm201213/cmselect/cmhealth/132/120417.htm",
                                       "/pa/cm201213/cmselect/cmhealth/6/120124.htm"])
        self.assertEqual(got["/pa/cm201213/cmselect/cmhealth/6/120124.htm"][0], "2012-01-24")

    def test_numbered_pages_join(self):
        cdx = ("20100101000000 http://www.publications.parliament.uk/pa/cm200809/cmselect/cmhealth/151/09042302.htm\n"
               "20100101000000 http://www.publications.parliament.uk/pa/cm200809/cmselect/cmhealth/151/09042301.htm\n"
               "20110101000000 http://www.publications.parliament.uk/pa/cm200809/cmselect/cmhealth/151/09042301.htm\n")
        t.FLOOR, floor = "2009-01-01", t.FLOOR
        try:
            got = t.parse_cdx(cdx)
        finally:
            t.FLOOR = floor
        self.assertEqual(list(got), ["/pa/cm200809/cmselect/cmhealth/151/090423.htm"])
        parts = t.parts_of(got["/pa/cm200809/cmselect/cmhealth/151/090423.htm"][1])
        self.assertEqual(sorted(parts), ["01", "02"])
        self.assertEqual(parts["01"][0][0], "20110101000000")


if __name__ == "__main__":
    unittest.main()
