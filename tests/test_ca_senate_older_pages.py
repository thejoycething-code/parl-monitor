"""The older headings of the Senate's debates and committee transcripts (read 15 December 2026)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ca_senate_committees as sc  # noqa: E402
import ca_senate_debates as sd  # noqa: E402

BODY = ("<p>The Senate met at 2 p.m., the Speaker in the chair.</p><h1><a id=\"1\">SENATORS' STATEMENTS</a></h1>"
        "<h2><a id=\"2\">The Senate</a></h2><p><b>Hon. Bert Brown:</b> Honourable senators, a few words.</p>")
COMMITTEE = """<html><title>Transcripts</title><div id="content-viewer-document"><h1>Proceedings</h1>
<h2>Issue 1 - Evidence - November 21, 2013 </h2>
<P>OTTAWA, Thursday, November 21, 2013</P>
<P>The Committee met this day, at 10:31 a.m., to study Bill C-4.</P>
<P><B>Senator Kelvin Kenneth Ogilvie</B> (<I>Chair</I>) in the chair.</P>
<P><B>The Chair: </B>Welcome.</P>
<P><B>Senator Seidman:</B> Judith Seidman from Montreal, Quebec.</P>
<P><B>Walter Manning, Director, Health, Safety and Industrial Relations Training
Fund, Unifor:</B> Thank you.</P></div>"""


class Debates(unittest.TestCase):
    def test_the_older_headings_open_the_sitting(self):
        for head in ('<h3 align="center">THE SENATE</h3>', '<h2 align="center">The Senate</h2>',
                     '<h2 align="center"><a id="17">The Senate</a></h2>',
                     '<h2 align="center">THE SENATE</h2>'):
            problem, ivs = sd.parse_sitting("<title>Debates - Issue 16</title>" + head + BODY)
            self.assertIsNone(problem, head)
            self.assertEqual([i["label"] for i in ivs], ["Hon. Bert Brown"])

    def test_a_subject_called_the_senate_is_not_the_heading(self):
        self.assertIn("no THE SENATE heading", sd.parse_sitting("<title>x</title>" + BODY)[0])


class Committees(unittest.TestCase):
    def test_the_issue_heading_opens_the_evidence(self):
        problem, info, ivs = sc.parse_transcript(COMMITTEE)
        self.assertIsNone(problem)
        self.assertEqual((info["date"], info["chair"], info["time"]), ("2013-11-21", "Kelvin Kenneth Ogilvie", "10:31"))
        self.assertEqual([i["label"] for i in ivs][1], "Senator Seidman")
        self.assertEqual(len(ivs), 3)

    def test_minutes_are_not_evidence(self):
        page = COMMITTEE.replace("Issue 1 - Evidence - November", "Issue 1 - Minutes of Proceedings - November")
        self.assertIn("no EVIDENCE heading", sc.parse_transcript(page)[0])


if __name__ == "__main__":
    unittest.main()
