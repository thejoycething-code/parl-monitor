import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import sd_speeches_wayback as w  # noqa: E402

XML = """<dataroot><XML_Plenary_Bilingual>
<MeetingDate>2013-03-05T13:30:00</MeetingDate><Agenda_item_english>Questions to the First Minister</Agenda_item_english>
<Contribution_ID>69034</Contribution_ID><Member_Id>1</Member_Id>
<Member_name_English>Y Llywydd / The Presiding Officer</Member_name_English>
<contribution_verbatim>First this afternoon.</contribution_verbatim><contribution_language>En</contribution_language>
</XML_Plenary_Bilingual><XML_Plenary_Bilingual>
<MeetingDate>2013-03-05T13:30:00</MeetingDate><Agenda_item_english>Questions to the First Minister</Agenda_item_english>
<Contribution_ID>69035</Contribution_ID><Member_Id>143</Member_Id><Member_name_English>Andrew R.T. Davies</Member_name_English>
<contribution_verbatim>A recent consultation.</contribution_verbatim><contribution_translated>Ymgynghoriad.</contribution_translated>
<contribution_language>En</contribution_language></XML_Plenary_Bilingual><XML_Plenary_Bilingual>
<MeetingDate>2013-03-05T13:30:00</MeetingDate><Agenda_item_english>Questions to the First Minister</Agenda_item_english>
<Contribution_ID>69040</Contribution_ID><Member_Id>150</Member_Id><Member_name_English>Rhodri Glyn Thomas</Member_name_English>
<contribution_verbatim>Diolch.</contribution_verbatim><contribution_translated>Thank you &amp; more.</contribution_translated>
<contribution_language>Cy</contribution_language></XML_Plenary_Bilingual></dataroot>"""

CDX = """20130424202449 http://www.assemblywales.org/docs/rop_xml/130305_plenary_bilingual.xml
20140101000000 http://www.assemblywales.org/docs/rop_xml/130305_plenary_bilingual.xml
20130424202449 http://www.assemblywales.org/docs/rop_xml/notes.xml"""


class WaybackTests(unittest.TestCase):
    def test_parse_bilingual(self):
        got = w.parse_bilingual(XML)
        self.assertEqual([g[0] for g in got], ["sda69035", "sda69040"])
        self.assertEqual(got[0][1:5], ("143", "Andrew R.T. Davies", "2013-03-05", "Questions to the First Minister"))
        self.assertEqual(got[0][5], "A recent consultation.")
        self.assertEqual(got[1][5], "Thank you & more.")

    def test_parse_cdx(self):
        got = w.parse_cdx(CDX)
        self.assertEqual(list(got), ["2013-03-05"])
        self.assertEqual(got["2013-03-05"][0][0], "20140101000000")


if __name__ == "__main__":
    unittest.main()
