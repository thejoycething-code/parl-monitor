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


PAGE = """<p>Dydd Mawrth, 24 Ionawr 2012<br/>Tuesday, 24 January 2012</p>
<h2>Cwestiynau i’r Prif Weinidog<br/>Questions to the First Minister<a name="q1"></a></h2>
<table><tr><td><p><strong>Y Llywydd: </strong>Galwaf ar.</p></td><td><p><strong>The Presiding Officer: </strong>I call.</p></td></tr>
<tr><td><p><strong>Y Prif Weinidog (Carwyn Jones): </strong>Diolch am hynny. Yn gyntaf, yr wyf wedi mynegi fy marn yn gyhoeddus mai rhywbeth i bobl yr Alban yw dyfodol.</p></td>
<td><p><strong>The First Minister (Carwyn Jones): </strong>Thank you for that. First, I have made public my view that the future of Scotland is for its people.</p></td></tr>
<tr><td><p><strong>2. Julie Morgan: </strong>Does the First Minister agree that voters should consider this?</p></td>
<td><p><strong>Julie Morgan:</strong> A yw’r Prif Weinidog yn cytuno y dylai pleidleiswyr yn yr Alban ystyried hyn?</p></td></tr>
<tr><td><p><strong>The First Minister: </strong>I very much hope so.</p></td><td><p><strong>Y Prif Weinidog: </strong>Rwyf yn gobeithio hynny yn fawr.</p></td></tr></table>"""

HTML_CDX = """20120908074036 http://www.assemblywales.org/bus-home/bus-chamber-fourth-assembly-rop.htm?act=dis&id=229789&ds=1/2012
20131111030255 http://www.assemblywales.org/bus-home/bus-chamber-fourth-assembly-rop.htm?act=dis&id=229789&ds=1%2F2012
20110714052105 http://www.assemblywales.org:80/bus-home/bus-chamber-fourth-assembly-rop.htm?"""


class HtmlTests(unittest.TestCase):
    def test_parse_rop_html(self):
        day, got = w.parse_rop_html(PAGE)
        self.assertEqual(day, "2012-01-24")
        self.assertEqual([g[1] for g in got], ["The First Minister (Carwyn Jones)", "Julie Morgan", "The First Minister"])
        self.assertTrue(got[0][3].startswith("Thank you for that"))
        self.assertTrue(got[1][3].startswith("Does the First Minister"))
        self.assertEqual(got[0][2], "Questions to the First Minister")

    def test_resolve_name(self):
        idx = {"carwyn jones": "102", "julie morgan": "200", "dafydd elisthomas": "150", "mark drakeford": "300"}
        titles = {}
        self.assertEqual(w.resolve_name("The First Minister (Carwyn Jones)", idx, titles), "102")
        self.assertEqual(w.resolve_name("The First Minister", idx, titles), "102")
        self.assertEqual(w.resolve_name("Lord Elis-Thomas", idx, titles), "150")
        self.assertEqual(w.resolve_name("Julie Morgan", idx, titles), "200")
        self.assertIsNone(w.resolve_name("Someone Else", idx, titles))

    def test_parse_html_cdx(self):
        got = w.parse_html_cdx(HTML_CDX)
        self.assertEqual(list(got), ["229789"])
        self.assertEqual(len(got["229789"]), 2)


VOTES = """<h2>9. Dadl y Ceidwadwyr Cymreig<br/>9. Welsh Conservatives Debate: Communities First</h2>
<p>Cynnig NDM4896 Paul Davies</p>
<h2>Cyfnod Pleidleisio<br/>Voting Time</h2>
<p class="full"><p><q>Cynnig NDM4896 fel y diwygiwyd: O blaid 2, Ymatal 1, Yn erbyn 1.<br/>Motion NDM4896 as amended: For 2, Abstain 3, Against 1.<br/></q></p></p>
<table> <caption>The Record</caption>
<tr><td><p>Pleidleisiodd yr Aelodau canlynol o blaid:<br/>The following Members voted for:</p></td>
<td><p>Pleidleisiodd yr Aelodau canlynol yn erbyn:<br/>The following Members voted against:</p></td></tr>
<tr><td><p>Andrews, Leighton<br/>Davies, Andrew R.T. <br/></p></td><td><p>Jones, Ieuan Wyn <br/></p></td></tr>
<tr><td><p>Ymataliodd yr Aelodau canlynol:<br/>The following Members abstained:Black, Peter</p></td><td><p></p></td></tr>
<tr><td><p>Burns, Angela<br/>Elis-Thomas, Yr Arglwydd/Lord<br/></p></td><td><p></p></td></tr>
<tr><td><p>Yn galw ar Lywodraeth Cymru, gyda chynnwys y gymuned yn egwyddor</p></td><td><p>Calls on the Welsh Government, to ensure targets.</p></td></tr>
</table>
<p><q>Derbyniwyd y cynnig.<br/>Motion NDM4896 as amended agreed.</q></p>"""


class VoteTests(unittest.TestCase):
    def test_parse_rop_votes(self):
        got = w.parse_rop_votes(VOTES)
        self.assertEqual(len(got), 1)
        n, label, heading, f, ab, ag, result, votes = got[0]
        self.assertEqual(label, "Motion NDM4896 as amended")
        self.assertEqual(heading, "9. Welsh Conservatives Debate: Communities First")
        self.assertEqual((f, ab, ag), (2, 3, 1))
        self.assertEqual(result, "Motion NDM4896 as amended agreed.")
        self.assertEqual(votes, [("Leighton Andrews", "For"), ("Andrew R.T. Davies", "For"),
                                 ("Ieuan Wyn Jones", "Against"), ("Peter Black", "Abstain"),
                                 ("Angela Burns", "Abstain"), ("Lord Elis-Thomas", "Abstain")])

    def test_votes_from_page_keeps_unnumbered_members_by_name(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.executescript("CREATE TABLE sd_divisions (key TEXT PRIMARY KEY, meeting_id INTEGER, dated TEXT, "
                           "title TEXT, total_for INTEGER, total_against INTEGER, total_abstain INTEGER, result TEXT, "
                           "areas TEXT, matched_terms TEXT, tier INTEGER, first_seen TEXT, last_seen TEXT);"
                           "CREATE TABLE sd_votes (division_key TEXT, member_id TEXT, member_name TEXT, result TEXT, "
                           "PRIMARY KEY (division_key, member_id));")
        tax = w.filt.load_taxonomy(os.path.join(w.ROOT, "config", "taxonomy.yaml"))
        wl = w.filt.load_watchlist(os.path.join(w.ROOT, "config", "watchlist.yaml"))
        got = w.votes_from_page(conn, "229789", VOTES, "2012-01-24", {"andrew rt davies": "143"}, tax, wl, "now")
        self.assertEqual(got[0], 1)
        self.assertEqual(got[2], 5)
        rows = dict(conn.execute("SELECT member_name, member_id FROM sd_votes").fetchall())
        self.assertEqual(rows["Andrew R.T. Davies"], "143")
        self.assertEqual(rows["Ieuan Wyn Jones"], "name:ieuan wyn jones")


class GluedNameTests(unittest.TestCase):
    def test_split_glued(self):
        self.assertEqual(w._split_glued(["Jones, ElinJones, Ieuan Wyn", "Jones, Ann Jones, Elin", "McDonald, Ann"]),
                         ["Jones, Elin", "Jones, Ieuan Wyn", "Jones, Ann", "Jones, Elin", "McDonald, Ann"])


ASPX = """<span id="ctl00_PlaceHolderMain_enROPTitle" class="en">The Record of Proceedings</span>
<div id="ropDate"><span id="ctl00_PlaceHolderMain_ropMeetingDateLabel">03/03/2015</span></div>
<div id="c3" class="contributionContainer"><div class="contribContainer leftDiv"><span id="1" class="agendaHeading">1. Cwestiynau i'r Prif Weinidog</span></div><div class="contribContainer rightDiv"><span id="1" class="agendaHeading">1. Questions to the First Minister</span></div></div>
<div id="c4" class="contributionContainer"><div class="memberNameContainer"><span class="memberName">Y Llywydd</span><a href="http://senedd.assemblywales.org/mgUserInfo.aspx?UID=1">Biography</a><span class="memberJob">Y Llywydd / The Presiding Officer</span></div><div class="contribContainer leftDiv">Question 1.</div></div>
<div id="c5" class="contributionContainer"><div class="memberNameContainer"><span class="memberName">Rhun ap Iorwerth</span><a href="http://senedd.assemblywales.org/mgUserInfo.aspx?UID=4983">Biography</a></div><div class="contribContainer leftDiv">A ydy'r Prif Weinidog yn gweld cymhariaeth yn fan hyn efo'n galwad ni?</div><div class="contribContainer rightDiv">Does the First Minister see a comparison here with our call?</div></div>"""

ASPX_CDX = """20150312162042 http://www.assembly.wales:80/en/bus-home/pages/rop.aspx?meetingid=3111&
20170718081826 http://www.assembly.wales:80/en/bus-home/pages/rop.aspx?meetingid=4304&language=en&
20170718081827 http://www.assembly.wales:80/en/bus-home/pages/rop.aspx?meetingid=4304&language=cy&
20150308143138 http://www.assembly.wales:80/en/bus-home/pages/rop.aspx?"""


class AspxTests(unittest.TestCase):
    def test_parse_rop_aspx(self):
        day, got = w.parse_rop_aspx(ASPX)
        self.assertEqual(day, "2015-03-03")
        self.assertEqual(len(got), 1)
        n, uid, name, heading, text = got[0]
        self.assertEqual((uid, name, heading), ("4983", "Rhun ap Iorwerth", "Questions to the First Minister"))
        self.assertEqual(text, "Does the First Minister see a comparison here with our call?")

    def test_not_a_record_page(self):
        self.assertEqual(w.parse_rop_aspx("<html>committee</html>"), (None, []))

    def test_parse_aspx_cdx(self):
        got = w.parse_aspx_cdx(ASPX_CDX)
        self.assertEqual(sorted(got), ["3111", "4304"])
        self.assertEqual(len(got["4304"]), 1)


class ThirdAssemblyTests(unittest.TestCase):
    def test_third_assembly_pages_listed(self):
        cdx = ("20130601023355 http://assemblywales.org/bus-home/bus-third-assembly/bus-chamber/"
               "bus-chamber-third-assembly-rop.htm?act=dis&id=215849&ds=3/2011")
        self.assertEqual(list(w.parse_html_cdx(cdx)), ["215849"])
        self.assertEqual(len(w.HTML_PREFIXES), 3)


class ContinuationTests(unittest.TestCase):
    def test_html_unnamed_rows_join_the_speaker(self):
        page = PAGE.replace("</table>", """<tr><td><p>2.15 p.m.</p></td></tr>
<tr><td><p>I add that the people will decide.</p></td></tr></table>
<h2>Datganiad<br/>Statement</h2><table><tr><td><p>Stray line.</p></td></tr></table>""")
        day, got = w.parse_rop_html(page)
        self.assertEqual(len(got), 3)
        self.assertEqual(got[2][3], "I very much hope so.\n\nI add that the people will decide.")

    def test_aspx_unnamed_paragraphs_join_the_speaker(self):
        page = ASPX + """<div id="c6" class="contributionContainer"><div class="contribContainer leftDiv">Ac yr ydym ni yn y Cynulliad.</div><div class="contribContainer rightDiv">And we in the Assembly agree.</div></div>
<div id="c7" class="contributionContainer"><div class="contribContainer leftDiv"><span class="contributeTypeI">Cynigiwyd.</span></div><div class="contribContainer rightDiv"><span class="contributeTypeI">Moved.</span></div></div>
<div id="c8" class="contributionContainer"><div class="contribContainer leftDiv"><span class="agendaSubHeading">Grwp 2</span></div></div>
<div id="c9" class="contributionContainer"><div class="contribContainer leftDiv">Not hers.</div></div>"""
        day, got = w.parse_rop_aspx(page)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0][4], "Does the First Minister see a comparison here with our call?\n\nAnd we in the Assembly agree.")


class LordTests(unittest.TestCase):
    def test_lord_with_first_name(self):
        page = VOTES.replace("Elis-Thomas, Yr Arglwydd/Lord<br/>", "Elis-Thomas, Yr Arglwydd/Lord Dafydd<br/>")
        names = [nm for nm, _ in w.parse_rop_votes(page)[0][7]]
        self.assertIn("Lord Elis-Thomas", names)
