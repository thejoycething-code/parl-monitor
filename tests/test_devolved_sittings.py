import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import sitting_days as sd  # noqa: E402

DIARY = """<?xml version="1.0" encoding="utf-8"?><BusinessDiary>
<DiaryItem><EventDate>2026-11-02T00:00:00+00:00</EventDate><EventType>Sitting of the Assembly</EventType>
<StartTime>2026-11-02T12:00:00+00:00</StartTime><EndTime>2026-11-02T17:30:00+00:00</EndTime></DiaryItem>
<DiaryItem><EventDate>2026-11-03T00:00:00+00:00</EventDate><EventType>Committee Meeting</EventType>
<StartTime>2026-11-03T09:30:00+00:00</StartTime><EndTime>2026-11-03T11:30:00+00:00</EndTime></DiaryItem>
</BusinessDiary>"""


class DevolvedSittings(unittest.TestCase):
    def test_ni_business_diary_plenaries_only(self):
        self.assertEqual(sd.parse_ni_diary(DIARY), [("NI Assembly", "plenary", "2026-11-02", "2026-11-02", "12:00-17:30")])
        self.assertEqual(sd.parse_ni_diary("<BusinessDiary></BusinessDiary>"), [])

    def test_holyrood_chamber_days_carry_their_start(self):
        programme = {"2026-10-27": [("2pm", "Time for Reflection"), ("", "followed by Topical Questions")],
                     "2026-10-29": [("", "General Questions"), ("1.30pm", "First Minister's Questions")]}
        self.assertEqual(sd.holyrood_chamber(programme), [("Holyrood", "chamber", "2026-10-27", "2026-10-27", "2pm"),
                                                          ("Holyrood", "chamber", "2026-10-29", "2026-10-29", "1.30pm")])

    def test_chamber_and_plenary_rows_never_read_as_recess(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        sd.ensure_table(conn)
        conn.execute("INSERT INTO sitting_calendar (legislature, kind, start, end, label, source, fetched_at) VALUES "
                     "('Holyrood', 'chamber', '2026-10-27', '2026-10-27', '2pm', 'x', 'x'), "
                     "('NI Assembly', 'plenary', '2026-10-26', '2026-10-26', '12:00-17:30', 'x', 'x')")
        line = sd.sitting_line(conn, "2026-10-26")
        self.assertNotIn("recess", str(line).lower())


if __name__ == "__main__":
    unittest.main()
