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

    def test_joint_committee(self):
        page = ('<html><title>House of Lords - House of Commons - Joint Committee on Human Rights - Minutes of Evidence'
                '</title><body><TABLE><TR><TD><CENTER>Oral Evidence</CENTER>\n<P>\n<CENTER>Taken before the Joint '
                'Committee on Human\nRights</CENTER>\n<P>\n<CENTER>on Tuesday 14 December 2010</CENTER>\n<P>\n'
                '<CENTER>Members present</CENTER>\n<P>\n<BR>\n<P>\n<CENTER>\n<P>\nDr Hywel Francis (Chairman)\n'
                '<TABLE WIDTH="60%">\n<TR><TD VALIGN=TOP>Lord Bowness</TD><TD VALIGN=TOP>Mr Dominic Raab\n</TD></TR>\n'
                '<TR><TD VALIGN=TOP>Lord Dubs</TD><TD VALIGN=TOP></TD></TR>\n</TABLE>\n<P>\n</CENTER>\n<P>x<P>y<P>z'
                '<P>w<P>v</body></html>')
        committee, dated, named, _paras = t.parse_page(page)
        self.assertEqual(dated, "2010-12-14")
        self.assertIn("Human Rights", committee)
        self.assertEqual(named, [("Dr Hywel Francis", True), ("Lord Bowness", False), ("Mr Dominic Raab", False),
                                 ("Lord Dubs", False)])
        cdx = ("20110715035907 http://www.publications.parliament.uk/pa/jt201011/jtselect/jtrights/123/10121401.htm\n"
               "20110715035907 http://www.publications.parliament.uk/pa/jt201011/jtselect/jtrights/123/12302.htm\n")
        self.assertEqual(list(t.parse_cdx(cdx)), ["/pa/jt201011/jtselect/jtrights/123/101214.htm"])
    def test_lords_committee(self):
        page = ('<html><title>House of Lords - Constitution Committee - Minutes of Evidence</title><body>'
                '<FONT size=+1><B> Examination of Witnesses (Questions 53-89)</B></FONT><BR><BR>\n<P>\n'
                'Rt Hon Nick Clegg MP\n<P>\n13 O<FONT SIZE=-1>CTOBER</FONT> 2010<BR>\n<P>\n'
                '&nbsp;&nbsp;Q53&nbsp;&nbsp;<B>The Chairman:</B> Good morning everyone.\n<P>\n'
                '<B>Mr Clegg:</B> Thank you.\n<P>\nQ54&nbsp;&nbsp;<B>Lord Norton of Louth:</B> What about abortion?\n'
                '<P>\n<B>Baroness Jay of Paddington:</B> And euthanasia?\n<P>\n<B>Lord Norton of Louth:</B> More.'
                '\n<P>x<P>y</body></html>')
        committee, _dated, named, paras = t.parse_page(page)
        self.assertEqual(committee, "Constitution Committee")
        self.assertEqual(named, [("Lord Norton of Louth", False), ("Baroness Jay of Paddington", False)])
        got = turns(paras, set(t.keys_for(named)))
        self.assertEqual([w for w, _ in got], ["lord norton of louth", "baroness jay of paddington",
                                               "lord norton of louth"])
        self.assertIsNone(t.parse_page("<html><title>House of Lords - Report</title><p>Conclusions</p></html>"))


if __name__ == "__main__":
    unittest.main()
