"""tools/backfill_debates_twfy.py: day files, speeches and the member-day rule."""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import backfill_debates_twfy as bd  # noqa: E402

INDEX = ('<a href="debates2016-06-06a.xml">a</a><a href="debates2016-06-06b.xml">b</a>'
         '<a href="debates2016-06-07a.xml">c</a><a href="westminster2016-06-07a.xml">w</a>')

DAY = """<publicwhip>
<major-heading id="uk.org.publicwhip/debate/2016-06-06b.817.0">HOME DEPARTMENT</major-heading>
<minor-heading id="uk.org.publicwhip/debate/2016-06-06b.817.1">Foreign Offenders</minor-heading>
<speech id="uk.org.publicwhip/debate/2016-06-06b.817.2" nospeaker="true" colnum="817"><p>Order.</p></speech>
<speech id="uk.org.publicwhip/debate/2016-06-06b.817.4" person_id="uk.org.publicwhip/person/25168" speakername="Sarah Champion" colnum="817"><p>What steps is the Department &amp; taking?</p></speech>
</publicwhip>"""


class TwfyDebateTests(unittest.TestCase):
    def test_latest_files(self):
        self.assertEqual(bd.latest_files(INDEX, "debates", "2016-06-01", "2016-06-30"),
                         {"2016-06-06": "debates2016-06-06b.xml", "2016-06-07": "debates2016-06-07a.xml"})
        self.assertEqual(list(bd.latest_files(INDEX, "westminster", "2016-06-01", "2016-06-30")), ["2016-06-07"])

    def test_parse_day(self):
        got = bd.parse_day(DAY)
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0]["speaker"], "")
        self.assertEqual(got[1], {"id": "debate/2016-06-06b.817.4", "heading": "Home Department: Foreign Offenders",
                                  "speaker": "uk.org.publicwhip/person/25168",
                                  "text": "What steps is the Department & taking?"})

    def test_held_member_days(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT)")
        conn.executemany("INSERT INTO mp_events VALUES (?,?,?,?)",
                         [(10, "2016-06-06", "debate", "hansard:x"), (11, "2016-06-06", "pq", "pq:1"),
                          (12, "2016-07-01", "debate", "hansard:y")])
        self.assertEqual(bd.held_member_days(conn, "2016-06-01", "2016-06-30"), {(10, "2016-06-06")})


if __name__ == "__main__":
    unittest.main()
