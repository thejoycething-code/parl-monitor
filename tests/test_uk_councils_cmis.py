"""UK councils on CMIS (src/ingest/uk_councils_cmis.py, tools/uk_councils_cmis.py): the calendar's client
state, the click postback's meeting page, which documents are read, and the moments from a PDF's text."""

import datetime
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import filter as filt  # noqa: E402
from src.ingest import uk_councils_cmis as cmis  # noqa: E402
import uk_councils_cmis as tool  # noqa: E402

APPTS = [
    {"domElements": ["x"], "id": 15095, "subject": "14:00 Meeting of the City Council : Council Chamber",
     "internalID": "eyJWYWx1ZSI6MTUwOTUsIlR5cGVOYW1lIjoiU3lzdGVtLkludDMyIn0=", "start": "2026/12/01 14:00",
     "end": "2026/12/01 14:00"},
    {"domElements": ["y"], "id": 15322, "subject": "10:00 Licensing Sub-Committee A : On-line meeting",
     "internalID": "eyJWYWx1ZSI6MTUzMjIsIlR5cGVOYW1lIjoiU3lzdGVtLkludDMyIn0=", "start": "2026/11/30 10:00",
     "end": "2026/11/30 10:00"},
]
CALENDAR = (
    '<form><input type="hidden" name="__VIEWSTATE" id="__VIEWSTATE" value="abc&amp;def" />'
    '<input type="hidden" name="__EVENTVALIDATION" value="ev" /><input type="text" name="q" value="no" />'
    '<script>Sys.Application.add_init(function() { $create(Telerik.Web.UI.RadScheduler, {"_renderMode":2,'
    '"_uniqueId":"dnn$ctr397$MeetingCalendarPublic$radSchedPublicMeetings","appointments":'
    + json.dumps(json.dumps(APPTS)) + ',"attributes":{}}); });</script></form>')
MEETING = (
    '<a href="/Birmingham/Document.ashx?czJK=AJE&amp;rUzw=pwR">Agenda Document Pack - Meeting of the City Council'
    ' - 01/12/2026</a> <a href="/Birmingham/Document.ashx?czJK=8UB&amp;rUzw=pwR">03.11.26_City Council Minutes v1'
    '</a> <a href="/Birmingham/Document.ashx?czJK=k22&amp;rUzw=pwR">Agenda Item 09_IRP City Council</a> '
    '<a href="/Birmingham/Document.ashx?czJK=q7a&amp;rUzw=pwR">City Council - 1 December 2026 - Written Questions'
    ' and Answers</a> <a href="https://birmingham.public-i.tv/core/portal/home/15095">Webcast</a> '
    '<a href="http://birmingham.cmis.uk.com/birmingham/login.aspx?ReturnUrl=%2fbirmingham%2fMeetings%2ftabid%2f70'
    '%2fctl%2fViewMeetingPublic%2fmid%2f397%2fMeeting%2f15095%2fCommittee%2f39%2fSelectedTab%2fDocuments%2f'
    'Default.aspx">Sign in</a>')
BASE = "https://birmingham.cmis.uk.com/birmingham/Meetings.aspx"


class PageTests(unittest.TestCase):
    def test_calendar(self):
        got = cmis.appointments(CALENDAR)
        self.assertEqual([a.id for a in got], [15095, 15322])
        self.assertEqual((got[0].date, got[0].time, got[0].title, got[0].venue),
                         ("2026-12-01", "14:00", "Meeting of the City Council", "Council Chamber"))
        self.assertEqual(cmis.scheduler(CALENDAR), "dnn$ctr397$MeetingCalendarPublic$radSchedPublicMeetings")
        self.assertEqual(cmis.form_fields(CALENDAR), {"__VIEWSTATE": "abc&def", "__EVENTVALIDATION": "ev"})
        self.assertEqual(json.loads(cmis.click_argument(got[0])),
                         {"Command": "Click", "AppointmentID": APPTS[0]["internalID"]})

    def test_meeting_page(self):
        mp = cmis.parse_meeting_page(MEETING, BASE)
        self.assertEqual((mp.meeting_id, mp.committee_id, mp.module_id), (15095, 39, 397))
        self.assertEqual(mp.webcast, "https://birmingham.public-i.tv/core/portal/home/15095")
        self.assertTrue(mp.docs[0].url.startswith("https://birmingham.cmis.uk.com/Birmingham/Document.ashx?czJK=AJE&"))
        self.assertEqual([d.title for d in cmis.docs_to_read(mp.docs)],
                         ["03.11.26_City Council Minutes v1",
                          "City Council - 1 December 2026 - Written Questions and Answers"])
        self.assertEqual(cmis.meeting_url(BASE, MEETING),
                         "https://birmingham.cmis.uk.com/birmingham/Meetings/tabid/70/ctl/ViewMeetingPublic/mid/397/"
                         "Meeting/15095/Committee/39/SelectedTab/Documents/Default.aspx")
        self.assertIsNone(cmis.parse_meeting_page("<p>An unexpected error has occurred</p>", BASE))

    def test_wanted(self):
        self.assertTrue(tool.wanted("Meeting of the City Council"))
        self.assertTrue(tool.wanted("Education, Children and Young People Overview and Scrutiny Committee"))
        self.assertFalse(tool.wanted("Licensing Sub-Committee A"))
        self.assertFalse(tool.wanted("Planning Committee"))


class TextTests(unittest.TestCase):
    def test_paragraphs(self):
        raw = "WRITTEN QUESTION TO THE CABINET MEMBER\nFROM COUNCILLOR ROBERT ALDEN\n\n12\n\fNext page\n"
        self.assertEqual(tool.paragraphs(raw),
                         "WRITTEN QUESTION TO THE CABINET MEMBER FROM COUNCILLOR ROBERT ALDEN\n\nNext page")
        self.assertEqual(tool.asker_in("QUESTION FROM COUNCILLOR ROBERT ALDEN “Single Sex Spaces”"), "Robert Alden")
        self.assertEqual(tool.pdf_text(b"<html>not a pdf</html>"), "")

    def test_moments(self):
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        text = tool.paragraphs(
            "WRITTEN QUESTION TO THE CABINET MEMBER FOR EQUALITIES FROM COUNCILLOR ROBERT ALDEN\n"
            "Question: What steps has the council taken to implement the EHRC code of practice\n"
            "on single sex spaces following the Supreme Court ruling?\n\n"
            "The council's bin collections will change in January.\n")
        appt = cmis.appointments(CALENDAR)[0]
        doc = cmis.Doc("Written Questions and Answers", "https://x/Document.ashx?a=1")
        council = {"slug": "birmingham", "name": "Birmingham City Council"}
        rows = tool.moment_rows(council, appt, appt.title, BASE, "https://w", doc, text, tax, wl)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["speaker"], r["meeting_id"], r["meeting_date"], r["source_url"], r["video_url"]),
                         ("Councillor Robert Alden", 15095, "2026-12-01", "https://x/Document.ashx?a=1", "https://w"))
        self.assertIn("single sex spaces", r["quote"])
        # the same passage in the next meeting's pack is the same moment
        later = cmis.Appointment(id=15200, internal="z", date="2027-01-12", time="14:00", title=appt.title)
        again = tool.moment_rows(council, later, later.title, BASE, None, doc, text, tax, wl)
        self.assertEqual(again[0]["moment_id"], r["moment_id"])


class ConfigTests(unittest.TestCase):
    def test_cmis_councils(self):
        got = {c["slug"]: c for c in tool.load_councils()}
        self.assertIn("birmingham", got)
        self.assertTrue(got["birmingham"]["cmis_meetings"].endswith("/Meetings.aspx"))
        self.assertEqual(got["birmingham"]["name"], "Birmingham City Council")


if __name__ == "__main__":
    unittest.main()


class ListViewTests(unittest.TestCase):
    PAGE = ('<input type="text" name="dnn$ctr397$MeetingCalendarPublicList$monthYearPicker" />'
            '<a id="x" title="Click to view" href="https://www.nottinghamshire.gov.uk/dms/Meetings/tabid/70/ctl/'
            'ViewMeetingPublic/mid/397/Meeting/6177/Committee/538/SelectedTab/Documents/Default.aspx">'
            '3 Dec 2026 10:30 - Full Council</a><td>Oak House</td>')

    def test_rows_and_picker(self):
        from src.ingest import uk_councils_cmis as c
        picker = c.month_picker(self.PAGE)
        self.assertEqual(picker, "dnn$ctr397$MeetingCalendarPublicList$monthYearPicker")
        self.assertIsNone(c.scheduler(self.PAGE))
        [row] = c.list_rows(self.PAGE, "https://www.nottinghamshire.gov.uk/dms/Meetings.aspx")
        self.assertEqual((row.id, row.date, row.time, row.title), (6177, "2026-12-03", "10:30", "Full Council"))
        self.assertTrue(row.url.endswith("/Meeting/6177/Committee/538/SelectedTab/Documents/Default.aspx"))
        f = c.month_fields({"__VIEWSTATE": "v"}, picker, 2026, 10)
        self.assertEqual(f[picker], "2026-10-01")
        self.assertEqual(f[picker + "$dateInput"], "October 2026")
        self.assertIn('"valueAsString":"2026-10-01-00-00-00"',
                      f["dnn_ctr397_MeetingCalendarPublicList_monthYearPicker_dateInput_ClientState"])
        self.assertEqual(f["__EVENTTARGET"], picker)


class EmptyMonthTests(unittest.TestCase):
    """A month with no meetings (Midlothian's July) must not end the walk back through the calendar."""

    @staticmethod
    def calendar(appts):
        return ('<form><input type="hidden" name="__VIEWSTATE" value="v" />'
                '<script>$create(Telerik.Web.UI.RadScheduler, {"_uniqueId":"dnn$ctr397$MeetingCalendarPublic$'
                'radSchedPublicMeetings","appointments":' + json.dumps(json.dumps(appts)) + ',"attributes":{}});'
                '</script></form>')

    @staticmethod
    def appt(i, day, title="Midlothian Council"):
        return {"id": i, "subject": "10:00 %s : Chamber" % title, "internalID": "x%d" % i,
                "start": day.replace("-", "/") + " 10:00"}

    def test_walks_past_an_empty_month(self):
        months = [[self.appt(1, "2026-09-08")], [self.appt(2, "2026-08-20")], [],
                  [self.appt(3, "2026-06-23")], [self.appt(4, "2026-05-12")]]
        pages = [self.calendar(m) for m in months]

        class Client:
            def __init__(self):
                self.k, self.clicked = 0, []

            def get_text(self, *a, **k):
                return pages[0]

            def post_form(self, url, fields, *a, **k):
                arg = fields["__EVENTARGUMENT"]
                if "Click" in arg:
                    self.clicked.append(json.loads(arg)["AppointmentID"])
                    return "<p>no meeting page</p>"
                self.k += 1
                return pages[self.k] if self.k < len(pages) else pages[2]

        client = Client()
        council = {"slug": "midlothian", "cmis_meetings": BASE}
        _m, _mo, gaps = tool.read_council(client, council, datetime.date(2026, 5, 1), datetime.date(2026, 9, 30),
                                          set(), None, None, 600, log=lambda *a: None)
        self.assertEqual(client.clicked, ["x1", "x2", "x3", "x4"])
        self.assertEqual(len(gaps), 4)   # each fake meeting page is unreadable; none is skipped
