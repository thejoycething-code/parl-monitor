"""tools/ni_committee_evidence.py: the AIMS Minutes of Evidence list and reports."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import ni_committee_evidence as ne  # noqa: E402

LIST = """<select name="ctl00$MainContentPlaceHolder$SessionDropDownList" id="x" tabindex="3">
<option selected="selected" value="29">2026-2027</option><option value="28">2025-2026</option></select>
<select name="ctl00$MainContentPlaceHolder$CommitteeDropDownList" id="y">
<option selected="selected" value="3">Committee for Agriculture</option><option value="10">Committee for Health</option></select>
<input type="hidden" name="__VIEWSTATE" id="__VIEWSTATE" value="abc&amp;d" />
<table><tr><td><span id="g_ctl02_DayLabel">Tuesday</span>, <span id="g_ctl02_DateLabel">08 December 2026</span></td>
<td><a href="minutesofevidencereport.aspx?AgendaId=42353&eveID=20344">HTML</a>
<a href="minutesofevidencereport.aspx?AgendaId=42353&eveID=20344">x</a></td></tr>
<tr><td><span id="g_ctl03_DateLabel">2 June 2015</span></td><td><a href="minutesofevidencereport.aspx?AgendaId=900&eveID=1">x</a></td></tr>
</table><a href="javascript:__doPostBack(&#39;ctl00$MainContentPlaceHolder$MinutesOfEvidenceGridView&#39;,&#39;Page$2&#39;)">2</a>"""

REPORT = """<h2>Committee for Health, meeting on Thursday, 22 October 2026</h2>
<div class='Report'><a name='1'></a><p>Abortion Services: Department of Health</p></div>
<div class='Contribution'><a name='2'></a><p><b><a href="http://aims.niassembly.gov.uk/mlas/details.aspx?&aff=21126&per=8652&sel=1" onmouseover="popup('<img src=&quot; http://x/8652_s.jpg &quot; />');">The Chairperson (Ms D Armstrong):</a></b> I welcome <i>officials</i>.</p></div>
<div class='Contribution'><a name='3'></a><p><b>Mr Keith Carlisle (Department of Health):</b> Thank you.</p></div>"""


class ListTests(unittest.TestCase):
    def test_form_state_and_rows(self):
        f = ne.form_state(LIST)
        self.assertEqual(f["__VIEWSTATE"], "abc&d")
        self.assertEqual(f[ne.P + "SessionDropDownList"], "29")
        self.assertEqual(f[ne.P + "CommitteeDropDownList"], "3")
        self.assertEqual(ne.list_rows(LIST), [("42353", "2026-12-08"), ("900", "2015-06-02")])
        self.assertEqual(ne.grid_pages(LIST), [2])
        self.assertEqual(ne._options(LIST, "SessionDropDownList"), ([("29", "2026-2027"), ("28", "2025-2026")], "29"))


class ReportTests(unittest.TestCase):
    def test_parse_report_keeps_members_only(self):
        committee, rows = ne.parse_report(REPORT)
        self.assertEqual(committee, "Committee for Health")
        self.assertEqual(rows, [("2", "8652", "The Chairperson (Ms D Armstrong)",
                                 "Abortion Services: Department of Health", "I welcome officials .")])


ARCHIVE = """<main role="main"><div class="synopsis"><p><strong>Date:</strong>&nbsp;29 March 2012</p></div>
<h2>Committee for Justice</h2><p>&nbsp;</p><h3>Foreign National Prisoners</h3>
<p><strong>The Chairperson: </strong>I welcome Alan Smyth.</p>
<p><strong>Mr Max Murray (Prison Service): </strong>Thank you.</p>
<p><strong>Mr Murray: </strong>Some are lifers.</p>
<p><strong>Mr Givan: </strong>On abortion,</p><p>a second paragraph.</p>
<p><strong>The Deputy Chairperson: </strong>Thank you.</p></main>
<aside><h3>Members present</h3><a  href="http://aims.niassembly.gov.uk/mlas/details.aspx?&amp;aff=2380&amp;per=268&amp;sel=1" >
            Givan, Paul (Chairperson)
        </a><a href="http://aims.niassembly.gov.uk/mlas/details.aspx?&amp;per=155&amp;sel=1" >McCartney, Raymond (Deputy Chairperson)</a>
<a href="http://aims.niassembly.gov.uk/mlas/details.aspx?&amp;per=99" >Murray, Bob</a></aside>"""


class ArchiveTests(unittest.TestCase):
    def test_surname_and_chair_matching_and_witness_clash(self):
        self.assertEqual(ne.parse_archive_report(ARCHIVE), (
            "2012-03-29", "Committee for Justice",
            [(1, "268", "The Chairperson", "Foreign National Prisoners", "I welcome Alan Smyth."),
             (2, "268", "Mr Givan", "Foreign National Prisoners", "On abortion, a second paragraph."),
             (3, "155", "The Deputy Chairperson", "Foreign National Prisoners", "Thank you.")]))


if __name__ == "__main__":
    unittest.main()
