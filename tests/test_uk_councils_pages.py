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


if __name__ == "__main__":
    unittest.main()
