"""27 October 2026: the Bills API lagged twice. Health Bill NC142 and NC143
were voted down on 8 September 2026 but stayed "NoDecision", and the Terminally
Ill Adults (End of Life) Bill (4157) lost its second reading on 11 September but
was not flagged defeated. The Commons divisions decide both."""

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import board, bills_page  # noqa: E402
from src.ingest.bills import Bill, Stage  # noqa: E402

TIA = "Terminally Ill Adults (End of Life) Bill"


class LostReading(unittest.TestCase):
    DIVS = [{"date": "2024-11-29", "title": TIA + ": Second Reading", "ayes": 330, "noes": 275},
            {"date": "2026-09-11", "title": TIA + ": Second Reading", "ayes": 270, "noes": 286}]

    def test_only_this_bills_own_sittings_count(self):
        lost = board.lost_reading(self.DIVS, datetime.date(2026, 6, 20))
        self.assertEqual((lost["reading"], lost["ayes"], lost["noes"]), ("second", 270, 286))
        self.assertIsNone(board.lost_reading(self.DIVS[:1], None))           # the 2024 namesake passed
        self.assertIsNone(board.lost_reading([{"date": "2026-09-08", "title": "Health Bill: Report Stage: New Clause 142",
                                               "ayes": 108, "noes": 357}]))   # an amendment is not a reading

    def test_a_lost_reading_closes_the_board_row(self):
        bill = Bill(bill_id=4157, short_title=TIA, is_act=False, is_defeated=False, originating_house="Commons",
                    current_house="Commons", current_stage="2nd reading", introduced_session_id=40,
                    included_session_ids=[40], last_update="", sponsor_name="", sponsor_party="",
                    stages=[Stage("2nd reading", "Commons", [datetime.date(2026, 9, 11)])])
        row = board.build_row(bill, 40, datetime.date(2026, 10, 27), lost=board.lost_reading(self.DIVS, datetime.date(2026, 9, 11)))
        self.assertEqual((row.status, row.transition, row.closed_note),
                         ("closed", board.DEFEATED, "Defeated at second reading, 270 to 286 (11 Sep 2026)"))
        self.assertEqual(board.build_row(bill, 40, datetime.date(2026, 10, 27)).status, "live")


class DivisionDecidesAmendment(unittest.TestCase):
    def test_new_clause_voted_down_reads_negatived(self):
        b = {"title": "Health Bill", "status": "live", "first": "c", "is_act": False, "stages": [], "amendments": [
            {"amendment_id": 1, "stage_id": 21130, "stage": "Report stage", "house": "Commons", "marshalled": "NC142",
             "decision": "NoDecision", "summary": "To move the following Clause— Puberty blockers", "lead": "Dr Caroline Johnson",
             "sponsors": "[]", "tier": 2}]}
        divisions = [{"id": "cv:2421", "event_date": "2026-09-08", "url": "u",
                      "title": "Division #2421 (108-357): Health Bill: Report Stage: New Clause 142"}]
        bills_page.attach(b, divisions, [], [], [], {})
        self.assertEqual((b["arows"][0]["oc"], b["arows"][0]["tl"]), ("Negatived on division", "108–357"))

    def test_watchlist_note_wins_over_the_edition(self):
        self.assertIn("defeated on division", bills_page.watch_whys().get(4124, ""))


if __name__ == "__main__":
    unittest.main()
