"""Suffolk County Council's papers site (src/ingest/uk_councils_suffolk.py, tools/uk_councils_suffolk.py)."""

import datetime
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src.ingest import uk_councils_suffolk as sf  # noqa: E402
import uk_councils_suffolk as tool  # noqa: E402

FRONT = ('<a href="javascript:__doPostBack(&#39;ctl00$MainContent$docGrid$ctl05$ctl00&#39;,&#39;&#39;)">'
         '(03-12-2026), County Council</a>'
         '<a href="javascript:__doPostBack(&#39;ctl00$MainContent$docGrid$ctl06$ctl00&#39;,&#39;&#39;)">'
         '(25-11-2026), Audit Committee</a>')
MEETING = ('<input type="hidden" name="__VIEWSTATE" id="__VIEWSTATE" value="abc" />'
           '<a href="javascript:__doPostBack(&#39;ctl00$MainContent$docGrid$ctl02$ctl00&#39;,&#39;&#39;)">'
           'County Council - Agenda - 3 December 2026</a>'
           '<a href="javascript:__doPostBack(&#39;ctl00$MainContent$docGrid$ctl04$ctl00&#39;,&#39;&#39;)">'
           'Agenda Item 5 - Unconfirmed Minutes of the meeting held on 8 October 2026</a>'
           '<a href="javascript:__doPostBack(&#39;ctl00$MainContent$DataGrid1$ctl02$ctl00&#39;,&#39;&#39;)">'
           'Agenda Item 5 - Unconfirmed Minutes of the meeting held on 8 October 2026</a>')


class SuffolkTests(unittest.TestCase):
    def test_front_page(self):
        got = sf.parse_front(FRONT)
        self.assertEqual([(m.date, m.title) for m in got],
                         [("2026-12-03", "County Council"), ("2026-11-25", "Audit Committee")])
        self.assertEqual(got[0].url, "https://committeeminutes.suffolk.gov.uk/DocSetPage.aspx?MeetingTitle="
                                     "%2803-12-2026%29%2C%20County%20Council")

    def test_papers_once_each(self):
        self.assertEqual([t for _, t in sf.parse_docs(MEETING)],
                         ["County Council - Agenda - 3 December 2026",
                          "Agenda Item 5 - Unconfirmed Minutes of the meeting held on 8 October 2026"])

    def test_reads_the_minutes_by_postback(self):
        posted = []

        class Client:
            def get_text(self, url, *a, **k):
                return FRONT if url == sf.BASE else MEETING

            def post_form(self, url, fields, *a, **k):
                posted.append(fields["__EVENTTARGET"])
                self.assertViewState = fields.get("__VIEWSTATE")
                return "%PDF-1.4 minutes"

        with mock.patch.object(tool.cmis_tool, "pdf_text", return_value="text"), \
                mock.patch.object(tool.cmis_tool, "moment_rows", return_value=[]):
            meetings, moments, gaps = tool.read(Client(), datetime.date(2026, 11, 1), datetime.date(2026, 12, 31),
                                                set(), None, None, 60)
        self.assertEqual([m["committee"] for m in meetings], ["County Council"])   # audit is not read
        self.assertEqual(posted, ["ctl00$MainContent$docGrid$ctl04$ctl00"])          # the minutes, not the agenda
        self.assertEqual(gaps, [])


if __name__ == "__main__":
    unittest.main()
