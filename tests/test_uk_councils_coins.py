"""Glasgow's committee pages (src/ingest/uk_councils_coins.py, tools/uk_councils_coins.py)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src.ingest import uk_councils_coins as coins  # noqa: E402
import uk_councils_coins as tool  # noqa: E402

BASE = "https://onlineservices.glasgow.gov.uk/councillorsandcommittees/"


class CoinsTests(unittest.TestCase):
    def test_pages(self):
        bodies = coins.parse_bodies(
            '<a href="committee.asp?bodyid=1875&amp;bodytitle=City+Administration+Committee">City Administration '
            'Committee</a><a href="committee.asp?bodyid=15&amp;bodytitle=Planning">Planning Applications Committee'
            '</a><a href="committee.asp?bodyid=1875&amp;x=1">again</a>')
        self.assertEqual([(b.id, b.title) for b in bodies],
                         [(1875, "City Administration Committee"), (15, "Planning Applications Committee")])
        self.assertEqual([b.title for b in bodies if tool.cmis_tool.wanted(b.title)], ["City Administration Committee"])
        self.assertEqual(coins.meetings_url(BASE, bodies[0], 2026),
                         BASE + "allBodyMeetings.asp?bodyid=1875&bodytitle=City+Administration+Committee&MeetingYear=2026")
        refs = coins.parse_meetings('<a href="Agenda.asp?meetingid=20665">06/08/2026</a><a href="x.asp">Home</a>')
        self.assertEqual([(r.id, r.date) for r in refs], [(20665, "2026-08-06")])
        papers = coins.parse_papers('<a href="viewPack.asp?c=P62A">Public Minutes(0.11MB)</a>'
                                    '<a href="viewPack.asp?c=P62B">Public Agenda(2.7MB)</a>', BASE)
        self.assertEqual(papers, [("Public Minutes", BASE + "viewPack.asp?c=P62A"),
                                  ("Public Agenda", BASE + "viewPack.asp?c=P62B")])
        self.assertEqual(coins.framed_pdf('<iframe src="viewSelectedPack.asp?c=P6J5" height="800px">', BASE),
                         BASE + "viewSelectedPack.asp?c=P6J5")
        self.assertIsNone(coins.framed_pdf("<p>Error</p>", BASE))

    def test_config(self):
        got = {c["slug"]: c for c in tool.load_councils()}
        self.assertTrue(got["glasgow"]["coins_base"].endswith("/councillorsandcommittees/"))


if __name__ == "__main__":
    unittest.main()
