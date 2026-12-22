"""The Sitting alerts page (src/alerts_page.py): James Bot's sent alerts and the UK council moments."""

import json
import os
import sqlite3
import tempfile
import unittest
from datetime import date

from src import alerts_page


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE uk_council_moments (moment_id TEXT, council TEXT, council_name TEXT, body TEXT, "
                 "meeting_id INTEGER, meeting_date TEXT, source_url TEXT, speaker TEXT, party TEXT, role TEXT, "
                 "quote TEXT, areas TEXT, video_url TEXT, start_seconds REAL, item_title TEXT, source_kind TEXT)")
    rows = [
        ("a", "islington", "Islington", "Children's Scrutiny", 9, "2026-12-10", "https://x.gov.uk/mins", "Jo Bloggs",
         "Labour", "", "Elective home education <rose>", "[3]",
         "https://islington.public-i.tv/core/portal/webcast_interactive/1/start_time/5492000", 5492, "EHE", "minutes"),
        ("b", "kirklees", "Kirklees", "Council", 4, "2026-12-01", "https://k.gov.uk/m", "", "", "", "Said aloud",
         "[1]", "https://www.youtube.com/watch?v=abc", 125, "", "video_captions"),
        ("c", "old", "Old", "Council", 1, "2026-01-01", "https://o.gov.uk", "", "", "", "Too old", "[1]", None, None,
         "", "minutes"),
    ]
    conn.executemany("INSERT INTO uk_council_moments VALUES (%s)" % ",".join("?" * 16), rows)
    return conn


class AlertsPageTests(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            sent = os.path.join(d, "sent.json")
            with open(sent, "w") as fh:
                json.dump({"uk-councils:islington:9": {"date": "2026-12-10", "sent": "2026-12-20",
                                                       "body": "Islington Children's Scrutiny",
                                                       "top": [{"who": "Jo Bloggs", "quote": "EHE",
                                                                "url": "https://x", "why": "Tip"}]},
                           "uk-evidence:1": {"date": "2026-10-01", "sent": "2026-10-02", "body": "Old", "top": []}}, fh)
            path, n = alerts_page.build(d, store(), today=date(2026, 12, 22), sent_path=sent)
            page = open(path, encoding="utf-8").read()
        self.assertEqual(n, 2)                               # the January meeting is outside 60 days
        self.assertIn("Islington Children&#x27;s Scrutiny", page)
        self.assertIn("Alert sent", page)
        self.assertIn("&lt;rose&gt;", page)                 # quotes escaped
        self.assertIn("Watch at 1:31:32", page)
        self.assertIn("start_time/5492000", page)           # Public-i keeps its own time
        self.assertIn("watch?v=abc&amp;t=125", page)        # YouTube gets t=
        self.assertNotIn("Too old", page)
        self.assertNotIn(">Old<", page)                      # alerts older than 28 days left out

    def test_no_table(self):
        with tempfile.TemporaryDirectory() as d:
            path, n = alerts_page.build(d, sqlite3.connect(":memory:"), today=date(2026, 12, 22),
                                        sent_path=os.path.join(d, "none.json"))
            self.assertEqual(n, 0)
            self.assertIn("No alert sent", open(path, encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
