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


if __name__ == "__main__":
    unittest.main()
