"""Councils with only web pages (src/ingest/uk_councils_pages.py, tools/uk_councils_pages.py)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src.ingest import uk_councils_pages as pages  # noqa: E402
import uk_councils_pages as tool  # noqa: E402

LIST = "https://causewaycoastandglens.gov.uk/council/minutes"


class PagesTests(unittest.TestCase):
    def test_list(self):
        got = pages.parse_list(
            '<a href="https://causewaycoastandglens.gov.uk/council/minutes/3-november-2026-the-council-meeting">'
            '<span>3 November 2026</span> The Council Meeting Agenda Minutes Audio View Details</a>'
            '<a href="/council/minutes/15-december-leisure-and-development-committee">Leisure and Development '
            'Committee</a>'
            '<a href="/council/minutes/legacy-council-minutes">Legacy 1 May 2014</a>'
            '<a href="/council/strategic-assets">Strategic Assets</a>', LIST, r"/council/minutes/[^/\"?#]+$",
            "legacy")
        self.assertEqual([(m.date, m.title) for m in got], [("2026-11-03", "The Council Meeting")])
        self.assertEqual(got[0].id, pages.meeting_id(got[0].url.upper()))
        self.assertEqual(pages.uk_date("15-december-2026-finance"), "2026-12-15")

    def test_papers(self):
        got = pages.parse_papers(
            '<a href="/assets/minutes/261103-Council-Meeting-Agenda.pdf">Download Agenda</a>'
            '<a href="/assets/minutes/261103-Council-Meeting-FINAL-Unconfirmed.pdf">Download Minutes</a>'
            '<a href="/assets/general/261103-CM-Item-6-Planning-Committee-Minutes.pdf">copy attached</a>'
            '<a href="/assets/general/261103-CM-Item-14-Consultation-Schedule.pdf">report attached</a>', LIST)
        self.assertEqual([t for t, _ in got], ["261103 Council Meeting FINAL Unconfirmed",
                                               "261103 CM Item 6 Planning Committee Minutes"])

    def test_flat(self):
        page = ('<a href="https://www.newrymournedown.org/media/uploads/council%5Fagenda%2Dpack%5F%5F2026%5F06%5F01%2Epdf">'
                'Agenda</a><a href="https://www.newrymournedown.org/media/uploads/council%5Fminutes%5F2026%2D06%2D01'
                '%2Epdf">Minutes</a><a href="https://www.newrymournedown.org/media/uploads/council%5Fmeeting%5F2026'
                '%2D06%2D01%2Emp3">Audio</a>')
        got = pages.parse_flat(page, "https://www.newrymournedown.org/council-committee-agenda-minutes-audio-council",
                               "Council")
        self.assertEqual(len(got), 1)
        meeting, docs = got[0]
        self.assertEqual((meeting.date, meeting.title), ("2026-06-01", "Council"))
        self.assertEqual(len(docs), 1)                   # the minutes; the agenda pack and the audio are not read
        self.assertIn("minutes", docs[0][0])

    def test_config(self):
        got = {c["slug"]: c for c in tool.load_councils()}
        self.assertIn("causeway-coast-and-glens", got)
        self.assertIn("newry-mourne-down", got)
        self.assertIn("highland", got)
        self.assertIn("dundee", got)
        self.assertIn("ards-and-north-down", got)
        self.assertIn("antrim-newtownabbey", got)
        self.assertIn("lisburn-castlereagh", got)

    def test_numeric_dates_and_pages_that_are_the_minutes(self):
        self.assertEqual(pages.uk_date("21/09/2026"), "2026-09-21")
        got = pages.parse_list('<a href="/minutes/fulltext?meeting_ref=8524">21/09/2026</a>',
                               "https://www.dundeecity.gov.uk/minutes/meetings?in_cc=11",
                               r"/minutes/fulltext\?meeting_ref=[0-9]+$")
        self.assertEqual([(m.date, m.url) for m in got],
                         [("2026-09-21", "https://www.dundeecity.gov.uk/minutes/fulltext?meeting_ref=8524")])
        text = pages.page_text("<script>x()</script><p>It was reported that the Council</p><p>agreed &amp; noted"
                               "</p>")
        self.assertIn("agreed & noted", text)
        self.assertNotIn("x()", text)
        self.assertEqual(len([p for p in text.split("\n\n") if p.strip()]), 2)

    def test_list_titles_from_the_config(self):
        import datetime

        class Client:
            def get_text(self, url, *a, **k):
                if "fulltext" in url:
                    return "<p>Minutes</p>"
                return '<a href="/minutes/fulltext?meeting_ref=9">10/12/2026</a>'

        url = "https://d.test/minutes/meetings?in_cc=11"
        council = {"slug": "dundee", "pages_list": [url], "pages_meeting": r"/minutes/fulltext\?meeting_ref=[0-9]+$",
                   "pages_self": True, "pages_titles": {url: "Dundee City Council"}}
        from unittest import mock
        with mock.patch.object(tool.cmis_tool, "moment_rows", return_value=[]) as rows:
            meetings, moments, gaps = tool.read_council(Client(), council, datetime.date(2026, 12, 1),
                                                        datetime.date(2026, 12, 31), set(), None, None, 60)
        self.assertEqual([m["committee"] for m in meetings], ["Dundee City Council"])
        self.assertEqual(rows.call_args[0][6], "Minutes")
        self.assertEqual(gaps, [])

    def test_committees_told_apart_by_a_code_in_the_file_name(self):
        page = ('<a href="/media/3691/C-2026.01.28-MinutesPM/doc/glC_2026.01.28_MinutesPM.docx?m=1">Council</a>'
                '<a href="/media/3689/SpC-2026.02.10-Minutes/doc/ghSpC_2026.02.10_Minutes.docx?m=2">Special</a>'
                '<a href="/media/3699/2026.02.05-PP-Minutes-PM/doc/sb2026.02.05_PP_Minutes_PM.docx?m=3">PP</a>'
                '<a href="/media/3698/EC-2026.01.07-MinutesPM/doc/r5EC_2026.01.07_MinutesPM.docx?m=4">EC</a>')
        got = pages.parse_coded(page, "https://www.ardsandnorthdown.gov.uk/Minutes-2026",
                                {"C": "Council", "SpC": "Special Council", "PP": "Place and Prosperity"})
        self.assertEqual([(m.date, m.title, len(d)) for m, d in got],
                         [("2026-02-10", "Special Council", 1), ("2026-02-05", "Place and Prosperity", 1),
                          ("2026-01-28", "Council", 1)])

    def test_word_minutes(self):
        import io
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("word/document.xml", '<w:document><w:body><w:p><w:r><w:t>That this Council</w:t></w:r>'
                                            '<w:r><w:t xml:space="preserve"> notes &amp; agrees</w:t></w:r></w:p>'
                                            '<w:p><w:r><w:t>Second</w:t></w:r></w:p></w:body></w:document>')
        self.assertEqual(pages.docx_text(buf.getvalue()), "That this Council notes & agrees\n\nSecond")
        self.assertEqual(pages.docx_text(b"%PDF-1.4"), "")

    def test_iso_dates_and_word_dates_in_flat_file_names(self):
        self.assertEqual(pages.uk_date("full-council-2026-10-27"), "2026-10-27")
        page = ('<a href="/getmedia/9716/08-Minutes-Full-Council-24-August-2026-web.pdf.aspx">Minutes</a>'
                '<a href="/getmedia/1b28/05-Web-Agenda-Full-Council-26-May-2026.pdf.aspx">Agenda</a>')
        base = "https://antrimandnewtownabbey.gov.uk/council/committees-meetings/council-monthly-meetings/2025-(1)/"
        self.assertEqual(pages.parse_flat(page, base, "Council"), [])            # not .pdf addresses
        got = pages.parse_flat(page, base, "Council", "/getmedia/")
        self.assertEqual([(m.date, m.title, len(d)) for m, d in got], [("2026-08-24", "Council", 1)])

    def test_documents_without_pdf_in_the_address(self):
        page = ('<a href="/download/meetings/id/88011/Download%2520the%2520Minutes">Download the Minutes</a>'
                '<a href="/download/meetings/id/87900/3.%2520Outstanding%2520Achievements">3. Outstanding</a>'
                '<a href="/meetings/meeting/5435/education-committee">Education Committee</a>')
        base = "https://www.highland.gov.uk/meetings/meeting/5435/education-committee"
        self.assertEqual(pages.parse_papers(page, base), [])
        docs = pages.parse_papers(page, base, "/download/meetings/id/")
        self.assertEqual(docs, [("Download the Minutes",
                                 "https://www.highland.gov.uk/download/meetings/id/88011/Download%2520the%2520Minutes")])

    def test_further_list_pages_until_older_than_the_window(self):
        import datetime

        def listing(k):
            day = datetime.date(2026, 12, 20) - datetime.timedelta(days=10 * k)
            return '<a href="/meetings/meeting/{0}/council">{1} {2} {3}: The Highland Council</a>'.format(
                100 - k, day.day, day.strftime("%B"), day.year)

        class Client:
            asked = []

            def get_text(self, url, *a, **k):
                self.asked.append(url)
                n = int(url.split("page=")[1]) if "page=" in url else 0
                return listing(n) if url.startswith("https://h.test/meetings") else ""

        council = {"slug": "highland", "pages_list": ["https://h.test/meetings"], "pages_more": "?page={n}",
                   "pages_meeting": "/meetings/meeting/[0-9]+/", "pages_doc": "/download/"}
        client = Client()
        meetings, moments, gaps = tool.read_council(client, council, datetime.date(2026, 11, 25),
                                                    datetime.date(2026, 12, 31), set(), None, None, 60)
        lists = [u for u in client.asked if "meetings/meeting" not in u]
        self.assertEqual(lists, ["https://h.test/meetings", "https://h.test/meetings?page=1",
                                 "https://h.test/meetings?page=2", "https://h.test/meetings?page=3"])
        self.assertEqual(len(meetings), 3)
        self.assertEqual(gaps, [])


if __name__ == "__main__":
    unittest.main()


class NearDateTests(unittest.TestCase):
    def test_date_in_row_below_link(self):
        page = ('<p><a href="/meetings/meeting/3899"><span>Petitions Committee</span></a></p>'
                '<p><span>Date: </span><span>07/01/2027</span></p>'
                '<p><a href="/meetings/meeting/3900"><span>Inverclyde Council</span></a></p>'
                '<p><span>Date: </span><span>04/12/2026</span></p>')
        got = pages.parse_list(page, "https://www.inverclyde.gov.uk/meetings", "/meetings/meeting/[0-9]+", near=600)
        self.assertEqual([(m.date, m.title) for m in got],
                         [("2027-01-07", "Petitions Committee"), ("2026-12-04", "Inverclyde Council")])
        self.assertEqual(pages.parse_list(page, "https://www.inverclyde.gov.uk/meetings", "/meetings/meeting/[0-9]+"), [])

    def test_spaces_in_document_address(self):
        got = pages.parse_papers('<a href="/meetings/documents/20599/16 Minute  LPFS  19 11 26.pdf">Minute</a>',
                                 "https://www.inverclyde.gov.uk/meetings/meeting/3891")
        self.assertEqual(got[0][1], "https://www.inverclyde.gov.uk/meetings/documents/20599/16%20Minute%20%20LPFS%20%2019%2011%2026.pdf")
        self.assertEqual(got[0][0], "16 Minute  LPFS  19 11 26")


class MonthsTests(unittest.TestCase):
    def test_one_page_per_month_newest_first(self):
        import datetime
        c = {"pages_months": "https://x/archive/?month={m}&year={y}"}
        self.assertEqual(tool.list_urls(c, datetime.date(2025, 11, 20), datetime.date(2026, 1, 5)),
                         ["https://x/archive/?month=1&year=2026", "https://x/archive/?month=12&year=2025",
                          "https://x/archive/?month=11&year=2025"])
        self.assertEqual(tool.list_urls({"pages_list": ["a"]}, None, None), ["a"])


class DocSkipTests(unittest.TestCase):
    def test_minutes_for_approval_left_to_their_own_meeting(self):
        page = ('<a href="/f/ELC20260825%2001%20ELC20260623%20Draft%20Minute%20for%20approval_0.pdf">'
                '1. Minutes for Approval - East Lothian Council, 23 June 2026</a>'
                '<a href="/f/ELC20260825%20Minute.pdf">East Lothian Council Minutes, 25 08 26</a>')
        got = pages.parse_papers(page, "https://www.eastlothian.gov.uk/x", None, "for approval|draft minute")
        self.assertEqual([t for t, _ in got], ["ELC20260825 Minute"])
        self.assertEqual(len(pages.parse_papers(page, "https://www.eastlothian.gov.uk/x")), 2)


class RowsTests(unittest.TestCase):
    def test_a_row_per_meeting(self):
        page = ('<table><tr><th>Date</th><th>Meeting</th></tr>'
                '<tr><td>15 October 2026</td><td><strong>Planning</strong></td><td>10:00</td><td>'
                '<a href="/media/852/p/pdf/pack.pdf?m=1"><span>Meeting pack</span></a>'
                '<a href="/media/1008/x/pdf/8310.26_Planning_Minutes.pdf?m=2"><span>Minutes</span></a></td></tr>'
                '<tr><td>12 October 2026</td><td><strong>Full Council</strong></td><td>18:30</td><td>'
                '<a href="/media/1006/x/pdf/6a10-26_Full_Council_Mins.pdf?m=3"><span>Minutes</span></a></td></tr>'
                '<tr><td>1 December 2026</td><td><strong>Neighbourhoods</strong></td><td>'
                '<a href="/media/1/x/pdf/pack.pdf">Meeting pack</a></td></tr></table>')
        got = pages.parse_rows(page, "https://www.midandeastantrim.gov.uk/Past-Meetings")
        self.assertEqual([(m.date, m.title, m.url.split("#")[1], len(d)) for m, d in got],
                         [("2026-10-15", "Planning", "2026-10-15-planning", 1),
                          ("2026-10-12", "Full Council", "2026-10-12-full-council", 1)])


class EntriesTests(unittest.TestCase):
    def test_minutes_named_by_entry(self):
        page = ('<a href="/url-directory/committees-resource/?entry=the_cabinet_minutes_-_15_july_2025">x</a>'
                '<a href="/url-directory/committees-resource/?entry=the_cabinet_agenda_-_15_july_2025">x</a>'
                '<a href="/url-directory/committees-resource/?entry=children_and_young_people_sub-committee_minutes_3_march_2026">x</a>'
                '<a href="/url-directory/committees-resource/?entry=appointment_committee_minutes_30_may_22">x</a>')
        got = pages.parse_entries(page, "https://www.eastriding.gov.uk/council/committees/minutes-and-agendas/")
        self.assertEqual([(m.date, m.title, m.url) for m in got],
                         [("2025-07-15", "The Cabinet", "https://www.eastriding.gov.uk/url-directory/committees-resource/?entry=the_cabinet_minutes_-_15_july_2025"),
                          ("2026-03-03", "Children and Young People Sub Committee",
                           "https://www.eastriding.gov.uk/url-directory/committees-resource/?entry=children_and_young_people_sub-committee_minutes_3_march_2026")])

    def test_download_button_file(self):
        page = ('<a href="/url-directory/committee-minutes-or-agenda/?entry=the_cabinet_minutes_08_december_2026" '
                'data-asset-directory-download="/files/x/the_cabinet_minutes_08_december_2026/the_cabinet_minutes_-_08_december_2026.pdf" '
                'class="er-btn-download">Download</a>')
        got = pages.parse_papers(page, "https://www.eastriding.gov.uk/url-directory/committees-resource/?entry=x")
        self.assertEqual(got, [("the cabinet minutes 08 december 2026",
                                "https://www.eastriding.gov.uk/files/x/the_cabinet_minutes_08_december_2026/the_cabinet_minutes_-_08_december_2026.pdf")])


class QualigrafTests(unittest.TestCase):
    def test_month_list_and_minutes(self):
        listing = ('[{"cancelled":0,"datum":"26-11-2026 19:00","hexkey":"8a08a220a2208a82028282a2089a0dcb",'
                   '"title":"Overview  Committee","type":"agenda"},'
                   '{"cancelled":1,"datum":"05-11-2026 19:00","hexkey":"88a0a2020a2a0a8a0282a2a0a8b085df",'
                   '"title":"Overview Committee","type":"agenda"}]')
        got = pages.qualigraf_list(listing, "https://canterbury.qualigraf.co.uk/")
        self.assertEqual([(m.date, m.title, m.url) for m in got],
                         [("2026-11-26", "Overview Committee",
                           "https://canterbury.qualigraf.co.uk/app/public/agenda/8a08a220a2208a82028282a2089a0dcb")])
        detail = ('{"points":[{"title":"Apologies","minutes":""},'
                  '{"title":"PSPO","minutes":"<p>Members debated the report.</p><ul><li><p>Concern was expressed.</p></li></ul>"}]}')
        text = pages.qualigraf_text(detail)
        self.assertTrue(text.startswith("PSPO\n\nMembers debated the report."))
        self.assertIn("Concern was expressed.", text)
        self.assertEqual(pages.qualigraf_text('{"points":[]}'), "")


class TribeTests(unittest.TestCase):
    def test_only_this_meetings_minutes(self):
        raw = ('{"events":[{"title":"Council","start_date":"2026-09-24 18:30:00",'
               '"url":"https://www.nelincs.gov.uk/meetings/council-40/","description":'
               '"<a href=\\"https://www.nelincs.gov.uk/assets/uploads/2026/09/003.-Minutes-Council-30th-July-2026.pdf\\">3. Minutes</a>'
               '<a href=\\"https://www.nelincs.gov.uk/assets/uploads/2026/10/Minutes-Council-24th-September-2026.pdf\\">Minutes</a>'
               '<a href=\\"https://www.nelincs.gov.uk/assets/uploads/2026/09/5.-Report.pdf\\">5. Report</a>"},'
               '{"title":"Cancelled &#8211; Cabinet","start_date":"2026-10-07 17:00:00","url":"https://x/c/","description":""}],'
               '"next_rest_url":"https://www.nelincs.gov.uk/wp-json/tribe/events/v1/events?page=2"}')
        found, nxt = pages.tribe_events(raw)
        self.assertEqual(len(found), 1)
        m, docs = found[0]
        self.assertEqual((m.date, m.title), ("2026-09-24", "Council"))
        self.assertEqual([u.rsplit("/", 1)[-1] for _, u in docs], ["Minutes-Council-24th-September-2026.pdf"])
        self.assertTrue(nxt.endswith("page=2"))


class CompactFileDateTests(unittest.TestCase):
    def test_wyre_forest_committee_page(self):
        page = ("<h2><A NAME='#mt9089'></a> Meeting Date: 25/03/26 </h2>"
                "<li><A HREF='../docs/doc61226_20260325_audit_committee_agenda.pdf'>Agenda: Final PDF Agenda 25-03-2026</a>"
                "<li><A HREF='../docs/doc61358_20260325_audit_committee_minute.pdf'>Minute: Minutes 25-03-2026</a>")
        got = pages.parse_flat(page, "https://forms.wyreforestdc.gov.uk/council/meetings/com57.htm", "Audit Committee",
                               r"_minute\.pdf$")
        self.assertEqual([(m.date, m.title, [u.rsplit("/", 1)[-1] for _, u in d]) for m, d in got],
                         [("2026-03-25", "Audit Committee", ["doc61358_20260325_audit_committee_minute.pdf"])])


class DocLinkTitleTests(unittest.TestCase):
    def test_stafford_minutes_link(self):
        self.assertEqual(pages.doc_link_title("Minutes - Cabinet 12 November 2026 (pdf 123kb)"), "Cabinet")
        self.assertEqual(pages.doc_link_title("Minutes - Community Wellbeing Scrutiny Committee 3 December 2026 (pdf 1kb)"),
                         "Community Wellbeing Scrutiny Committee")


class CommaDateTests(unittest.TestCase):
    def test_angus_list(self):
        got = pages.parse_list('<a href="/committees/angus_council/angus_council_10_december_2026">'
                               'Angus Council - 10 December, 2026</a>',
                               "https://www.angus.gov.uk/committees/angus_council", "/committees/angus_council/")
        self.assertEqual([(m.date, m.title) for m in got], [("2026-12-10", "Angus Council")])


class YymmddTests(unittest.TestCase):
    def test_vale_of_glamorgan_list(self):
        base = "https://www.valeofglamorgan.gov.uk/en/our_council/Council-Structure/minutes,_agendas_and_reports/agendas/cabinet/Cabinet-Agendas.aspx"
        page = '<a href="/en/our_council/Council-Structure/minutes,_agendas_and_reports/agendas/cabinet/2026/26-07-09.aspx">View Agenda and Minutes</a>'
        self.assertEqual(pages.parse_list(page, base, r"/20\d\d/\d\d-\d\d-\d\d\.aspx$"), [])
        got = pages.parse_list(page, base, r"/20\d\d/\d\d-\d\d-\d\d\.aspx$", yymmdd=True)
        self.assertEqual([m.date for m in got], ["2026-07-09"])



class LaterMinutesTests(unittest.TestCase):
    def test_previous_meeting_and_dated_minutes(self):
        import datetime
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import uk_councils_pages as tool
        base = "https://www.eaststaffsbc.gov.uk/council-democracy/committees/council/"
        refs = {base + d: pages.Meeting(i, d, "Council", base + d)
                for i, d in enumerate(["2026-07-06", "2026-09-28", "2026-12-07"])}
        papers = {
            base + "2026-09-28": '<a href="/f/CL 260928 03 Minutes of the previous meeting.pdf">Minutes</a>'
                                 '<a href="/f/CL 260928 09 Motion.pdf">Motion on notice</a>',
            base + "2026-12-07": '<a href="/f/CL 261207 03 Minutes of meeting of 28 September 2026.pdf">x</a>',
            base + "2026-07-06": "",
        }

        class Client:
            def get_text(self, url, *a, **k):
                return papers[url]
        gaps = []
        out = tool.later_minutes(Client(), {"slug": "east-staffordshire"}, refs, datetime.date(2026, 6, 1),
                                 datetime.date(2026, 11, 30), gaps)
        names = {d: [u.rsplit("/", 1)[-1] for _, u in v] for d, v in
                 ((k.rsplit("/", 1)[-1], v) for k, v in out.items())}
        self.assertEqual(names["2026-07-06"], ["CL%20260928%2003%20Minutes%20of%20the%20previous%20meeting.pdf"])
        self.assertEqual(sorted(names["2026-09-28"]), ["CL%20260928%2009%20Motion.pdf",
                                                       "CL%20261207%2003%20Minutes%20of%20meeting%20of%2028%20September%202026.pdf"])
        self.assertEqual(names["2026-12-07"], [])

    def test_own_minutes_beat_the_later_copy(self):
        import datetime
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import uk_councils_pages as tool
        base = "https://www.rossendale.gov.uk/meetings/meeting/"
        refs = {base + "1": pages.Meeting(1, "2026-09-23", "Cabinet", base + "1"),
                base + "2": pages.Meeting(2, "2026-10-21", "Cabinet", base + "2")}
        papers = {base + "1": '<a href="/m/Minutes of Cabinet 23rd September 2026.pdf">Minutes</a>',
                  base + "2": '<a href="/m/A2. Minutes of Cabinet 23rd September 2026.pdf">A2</a>'}

        class Client:
            def get_text(self, url, *a, **k):
                return papers[url]
        out = tool.later_minutes(Client(), {"slug": "rossendale"}, refs, datetime.date(2026, 9, 1),
                                 datetime.date(2026, 11, 30), [])
        self.assertEqual([u.rsplit("/", 1)[-1] for _, u in out[base + "1"]],
                         ["Minutes%20of%20Cabinet%2023rd%20September%202026.pdf"])
        self.assertEqual(out[base + "2"], [])



class IcalTests(unittest.TestCase):
    FEED = ("BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nDTSTART;TZID=Europe/London:20260630T103000\r\n"
            "SUMMARY:General Meeting of the Council\r\nURL:https://www.orkney.gov.uk/meeting/general-meeting-of-the-c\r\n"
            " ouncil-30-june-2026\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nDTSTART:20260506T103000\r\n"
            "SUMMARY:General Meeting (cancelled)\r\nURL:https://www.orkney.gov.uk/meeting/x\r\nEND:VEVENT\r\n"
            "BEGIN:VEVENT\r\nDTSTART:20260410\r\nSUMMARY:No address\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")

    def test_events_with_addresses_unfolded_and_not_cancelled(self):
        got = pages.ical_events(self.FEED)
        self.assertEqual([(m.date, m.title, m.url) for m in got],
                         [("2026-06-30", "General Meeting of the Council",
                           "https://www.orkney.gov.uk/meeting/general-meeting-of-the-council-30-june-2026")])

    def test_the_configured_title_wins(self):
        self.assertEqual(pages.ical_events(self.FEED, "Council")[0].title, "Council")


class EastAyrshireRowsTests(unittest.TestCase):
    PAGE = ('<table><tr><th>Date</th></tr><tr><td>29 Oct 26</td><td><a href="https://docs.east-ayrshire.gov.uk/'
            'r?f=http://docs.east-ayrshire.gov.uk/CRPADMMIN/2012%20AGENDAS/COUNCIL/29%20October%202026/Council%20'
            'Agenda%20-%2029%20October%202026.pdf" title="Council Agenda">Agenda</a></td><td><a href="https://docs.'
            'east-ayrshire.gov.uk/r?f=http://docs.east-ayrshire.gov.uk/CRPADMMIN/2012%20AGENDAS/COUNCIL/17%20'
            'December%202026/East%20Ayrshire%20Council%20-%2029%20October%202026.pdf" title="x">Minutes</a></td>'
            '</tr><tr><td>18 Apr 95</td><td><a href="/old/minutes.pdf">Minutes</a></td></tr></table>')

    def test_short_year_dates(self):
        self.assertEqual(pages.short_year_date("26 Nov 26"), "2026-11-26")
        self.assertEqual(pages.short_year_date("18 Apr 95"), "1995-04-18")
        self.assertIsNone(pages.short_year_date("3 Ju 26"))

    def test_one_committee_table_and_the_redirect_unwrapped(self):
        got = pages.parse_rows(self.PAGE, "https://www.east-ayrshire.gov.uk/MVC/Committees/Services/Index/364/8",
                               None, "Council")
        self.assertEqual([(m.date, m.title) for m, _ in got], [("2026-10-29", "Council"), ("1995-04-18", "Council")])
        self.assertEqual(got[0][1], [("East Ayrshire Council   29 October 2026",
                                      "https://docs.east-ayrshire.gov.uk/CRPADMMIN/2012%20AGENDAS/COUNCIL/17%20"
                                      "December%202026/East%20Ayrshire%20Council%20-%2029%20October%202026.pdf")])


class SitemapTests(unittest.TestCase):
    MAP = ("<urlset><url><loc>https://www.chelmsford.gov.uk/committee-meetings/full-council-july-2026/</loc></url>"
           "<url><loc>https://www.chelmsford.gov.uk/committee-meetings/planning-committee-12-january-2027/</loc></url>"
           "<url><loc>https://www.chelmsford.gov.uk/committee-meetings/cabinet-june-2026-cancelled/</loc></url>"
           "<url><loc>https://www.chelmsford.gov.uk/news/</loc></url></urlset>")

    def test_meetings_by_address(self):
        got = pages.sitemap_meetings(self.MAP, "/committee-meetings/[a-z0-9-]+-20[0-9][0-9]/?$")
        self.assertEqual([(m.date, m.title) for m in got],
                         [("2026-07-01", "Full Council"), ("2027-01-12", "Planning Committee")])

    def test_the_day_from_the_page(self):
        page = '<h2 class="dt">Venue</h2><p>Civic Centre</p><h2 class="dt">Date</h2><div><p>\n 13 October 2026\n</p>'
        self.assertEqual(pages.meeting_page_date(page, "Date"), "2026-10-13")
        self.assertIsNone(pages.meeting_page_date("<p>no date here</p>", "Date"))


class StrayTailTitleTests(unittest.TestCase):
    def test_east_cambridgeshire_link_text(self):
        page = '<a href="/node/2660">Full Council 21/05/2026 "&gt; 6:00 pm</a>'
        got = pages.parse_list(page, "https://eastcambs.gov.uk/x", "/node/[0-9]+$")
        self.assertEqual([(m.date, m.title) for m in got], [("2026-05-21", "Full Council")])


class HeadingsTests(unittest.TestCase):
    def test_meetings_under_headings_with_their_papers(self):
        page = ('<h3>December 2026</h3><h4>Planning Committee 16th December 2026 - 6.00pm</h4>'
                '<p><a href="/doc/1/name/Planning%20agenda.pdf">Notice of Meeting</a></p>'
                '<h4>Full Council 14th December 2026 - 2.00pm</h4><p><a href="/doc/2/name/Notice.pdf">Notice</a></p>'
                '<p><a href="/doc/3/name/Minute%20392.pdf">Minute 392 - Local Development Scheme</a></p>'
                '<h4>Extraordinary Meeting, Council 18th January 2027 - 2.00pm</h4><p>The agenda will be displayed</p>')
        got = pages.parse_headings(page, "https://www.stratford.gov.uk/council-democracy/council-meetings.cfm")
        self.assertEqual([(m.date, m.title) for m, _ in got], [("2026-12-14", "Full Council")])
        self.assertEqual([u for _, u in got[0][1]], ["https://www.stratford.gov.uk/doc/3/name/Minute%20392.pdf"])
