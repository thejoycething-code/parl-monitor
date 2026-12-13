"""London Assembly reader (src/ingest/london_assembly.py, tools/la_pull.py)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.ingest import london_assembly as la  # noqa: E402

MINUTES = """
7.20
Following debate and upon being put to the vote, the amendment to the motion was not
carried, with 7 votes being cast in favour and 11 votes being cast against. In accordance with
Standing Order 2.7, a recorded vote was requested by Emma Best AM on this amendment and
the votes were cast as follows:
For the motion: Lord Bailey of Paddington AM, Emma Best AM, Neil Garratt AM, Alessandro
Georgiou AM, Susan Hall AM, Thomas Turrell AM, and Andrew Boff AM (Chair).
Against the motion: Marina Ahmad AM, Elly Baker AM, Anne Clarke AM, Léonie Cooper AM,
Benali Hamdache AM, Krupesh Hirani AM, Bassam Mahfouz AM, Joanne McCartney AM,
Zack Polanski AM, Caroline Russell AM and James Small-Edwards AM
Abstentions: Hina Bokhari OBE AM, Keith Prince AM and Alex Wilson AM.

Greater London Authority
London Assembly (Plenary)
Thursday 5 November 2026

7.21
Following debate and upon being put to the vote, the motion in the name of Keith Prince AM,
as altered, namely:
“This Assembly notes that floating bus stops, where a cycle lane runs between the
pavement and the bus stop, have spread across London in recent years.”
was carried, with 17 votes being cast in favour and 3 votes being cast against. In accordance
with Standing Order 2.7, a recorded vote was requested by Keith Prince AM on this motion
and the votes were cast as follows:
For the motion: Marina Ahmad AM, Lord Bailey of Paddington AM, Elly Baker AM, Emma Best
AM, Anne Clarke AM, Léonie Cooper AM, Neil Garratt AM, Alessandro Georgiou AM, Susan
Hall AM, Krupesh Hirani AM, Bassam Mahfouz AM, Joanne McCartney AM, Keith Prince AM,
James Small-Edwards AM, Thomas Turrell AM, Alex Wilson AM and Andrew Boff AM (Chair).
Against the motion: Benali Hamdache AM, Zack Polanski AM and Caroline Russell AM.
Abstentions: Hina Bokhari OBE AM.
7.22
Alex Wilson AM proposed and Keith Prince AM seconded the following motion:
“This Assembly believes that the construction of Heathrow Airport's third runway is
fundamental to London's economic future.”
7.23
Upon being put to the vote, the motion was agreed (12 cast votes in favour and 4 votes cast against).
7.26
The motion was agreed (15 votes cast in favour and 6 voted, against), with the voting as follows:
7.24
The motion was carried unanimously.
7.25
Upon being put to the vote, the motion was carried, with 2 votes being cast in favour and 1 abstention. In accordance with
Standing Order 2.7, a recorded vote was requested:
For the motion: Emma Best AM and Andrew Boff AM (Chair).
Abstentions: Caroline Russell AM.
"""

ANSWERS = """Appendix 3
Questions to the Mayor
19 NOVEMBER 2026
WRITTEN ANSWER REPORT
Independent Investigation into TfL's Handling of the A20 Temporary Speed
Limit
Question No: 2026/3547
Thomas Turrell
Given the new information that has recently come to light, will you now commit to an
independent investigation?
Independent Investigation into TfL's Handling of the A20 Temporary Speed Limit
The Mayor
Last updated: 24 November 2026
Every serious injury or life lost on our roads is one too many.
The devolution of business rates
Question No: 2026/3670
Bassam Mahfouz
What does this mean for London?
The devolution of business rates
The Mayor
Last updated: 24 November 2026
Please see my response to Oral MQ 2026/3665.
Black cabs and air pollution
Question No: 3131 / 2010
Darren Johnson
What measures for reducing emissions from black cabs did you reject?
Oral Answer
"""

MEMBERS = """<h2>Labour</h2><ul><li><p>Sadiq Khan</p><!--<p></p>--><p>Labour</p><p>Mayor of London</p></li>
<li><p>Anne Clarke</p><p>Barnet and Camden</p><!--<p></p>--><p>Labour</p></li>
<li><p>Hina Bokhari OBE</p><p>Londonwide</p><p>Liberal Democrat</p></li>
<li><p>Andrew Boff Alternative</p><p>Independent</p></li></ul>"""


class MinutesTests(unittest.TestCase):
    def setUp(self):
        self.divs = {d.para: d for d in la.parse_minutes(MINUTES)}

    def test_recorded_amendment_vote_adds_up(self):
        d = self.divs["7.20"]
        self.assertTrue(d.on_amendment)
        self.assertEqual((d.result, d.for_n, d.against_n), ("not carried", 7, 11))
        self.assertEqual(d.names_status, "exact")
        self.assertIn("Lord Bailey of Paddington", d.names["for"])
        self.assertIn("Hina Bokhari", d.names["abstain"])
        self.assertIn("Andrew Boff", d.names["for"])

    def test_motion_text_and_proposer(self):
        d = self.divs["7.21"]
        self.assertFalse(d.on_amendment)
        self.assertEqual(d.proposer, "Keith Prince")
        self.assertTrue(d.motion.startswith("This Assembly notes that floating bus stops"))
        self.assertEqual(len(d.names["for"]), 17)
        self.assertNotIn("Greater London Authority", " ".join(d.names["against"]))

    def test_totals_only_and_quote_from_the_minute_before(self):
        d = self.divs["7.23"]
        self.assertEqual((d.for_n, d.against_n, d.names_status), (12, 4, "none"))
        self.assertIn("third runway", d.motion)
        self.assertEqual(d.proposer, "Alex Wilson")

    def test_abstentions_without_votes_against(self):
        d = self.divs["7.25"]
        self.assertEqual((d.for_n, d.against_n, d.abstain_n, d.names_status), (2, 0, 1, "exact"))

    def test_a_clerks_slip_in_the_totals(self):
        self.assertEqual((self.divs["7.26"].for_n, self.divs["7.26"].against_n), (15, 6))

    def test_unanimous(self):
        self.assertEqual(self.divs["7.24"].result, "unanimous")

    def test_squashed_text_is_refused(self):
        self.assertTrue(la.squashed("JennyJonesAMmovedandAndrewBoffAMsecondedthefollowing " * 40))
        self.assertFalse(la.squashed(MINUTES * 3))


class AnswersTests(unittest.TestCase):
    def test_questions_titles_and_answers(self):
        qs = {q.number: q for q in la.parse_answers(ANSWERS)}
        self.assertEqual(set(qs), {"2026/3547", "2026/3670", "2010/3131"})
        a = qs["2026/3547"]
        self.assertEqual(a.title, "Independent Investigation into TfL's Handling of the A20 "
                                  "Temporary Speed Limit")
        self.assertEqual(a.asker, "Thomas Turrell")
        self.assertTrue(a.body.startswith("Given the new information"))
        self.assertTrue(a.body.endswith("investigation?"))
        self.assertTrue(a.answer.startswith("Every serious injury"))
        self.assertNotIn("devolution", a.answer)
        self.assertEqual(qs["2026/3670"].answer, "Please see my response to Oral MQ 2026/3665.")
        self.assertEqual(qs["2010/3131"].answer, "Oral answer")
        self.assertEqual(qs["2010/3131"].asker, "Darren Johnson")


class PagesTests(unittest.TestCase):
    def test_members_skip_mayor_and_alternates(self):
        ms = la.parse_members(MEMBERS)
        self.assertEqual([(m.name, m.seat, m.party) for m in ms],
                         [("Anne Clarke", "Barnet and Camden", "Labour"),
                          ("Hina Bokhari", "Londonwide", "Liberal Democrat")])

    def test_meetings_and_documents(self):
        html = ('<a href="ieListDocuments.aspx?CId=179&amp;MId=4505" title="x">24 Oct 2012&nbsp;10.00 am</a>'
                '<a href="ieListDocuments.aspx?CId=183&amp;MId=9" >1 Jan 2012</a>')
        self.assertEqual(la.parse_meetings(html, 179), [(4505, "2012-10-24")])
        page = ('<a href="documents/g4505/Public minutes Wednesday 24-Oct-2012 London Assembly Plenary.pdf?T=11">Printed minutes</a>'
                '<a href="documents/g4505/Printed minutes Wednesday 24-Oct-2012 London Assembly Plenary.doc?T=1&amp;CT=2">View minutes as DOC</a>'
                '<a href="documents/s1250/Minutes - Appendix 3 - MQT Written Answers - 13 October 2010.pdf">a</a>'
                '<a href="documents/s1251/MQT Written Answers - Appendices A B D E F.pdf">b</a>'
                '<a href="documents/s125528/Minutes - Appendix 3 - Written Answer Report.docx?CT=2">c</a>'
                '<a href="documents/s125528/Minutes - Appendix 3 - Written Answer Report.pdf">c</a>')
        docs = la.parse_documents(page)
        word, pdf = la.minutes_docs(docs, 4505)
        self.assertTrue(word.url.split("?")[0].endswith(".doc"))
        self.assertTrue(pdf.url.split("?")[0].endswith(".pdf"))
        got = [d.url.rsplit("/", 1)[-1] for d in la.answer_docs(docs)]
        self.assertEqual(got, ["Minutes%20-%20Appendix%203%20-%20MQT%20Written%20Answers%20-%2013%20October%202010.pdf",
                               "Minutes%20-%20Appendix%203%20-%20Written%20Answer%20Report.pdf"])


class SchemaTests(unittest.TestCase):
    def test_tables_declared_and_created(self):
        conn = db.init_db(db.connect(":memory:"))
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in ("la_members", "la_items", "la_divisions", "la_votes"):
            self.assertIn(t, db.TABLES)
            self.assertIn(t, have)


if __name__ == "__main__":
    unittest.main()
