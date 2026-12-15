"""Ontario's reading dates from our own stored decisions (src/prov_bill_dates.py)."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src import db, prov_bill_dates as pbd, prov_store as ps  # noqa: E402

CARRIED = "Carried on the following division"
ROWS = (
    # bill, stage, date, kind, result, question
    ("1", "First Reading", "2026-10-28", "voice", "read the first time", None),
    ("1", "Second Reading", "2026-11-03", "recorded", "Lost on the following division", "Mr. X moved the adjournment of the debate."),
    ("1", "Second Reading", "2026-11-04", "recorded", CARRIED, "Second Reading of Bill 1. Mr. X moved, That the question be now put."),
    ("1", "Second Reading", "2026-11-05", "recorded", CARRIED, "Second Reading of Bill 1, An Act to amend the Election Act."),
    ("1", "Third Reading", "2026-11-25", "voice", "Carried.", None),
    ("2", "First Reading", "2026-11-01", "voice", "read the first time", None),
    ("2", "Second Reading", "2026-11-09", "voice", "Lost.", None),
    # 2010: the item before is still in the question
    ("3", "Second Reading", "2010-06-03", "recorded", "carried on the following division",
     "Mr. Y moved the adjournment of the debate. The deferred vote on the motion for Second Reading of Bill 3, An Act with "
     "respect to the Far North was carried on the following division:-"),
    ("4", "Time Allocation", "2026-11-10", "recorded", CARRIED, "Motion for allocation of time on Bill 4."),
)


class ReadingDates(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        for n in "1234":
            ps.store_bill(self.conn, {"bill_key": "on-44-1/" + n, "prov": "on", "legislature": 44, "session": 1, "number": n,
                                      "title_en": "Bill " + n, "latest_stage": "Current status" if n == "1" else None})
        for i, (bill, stage, date, kind, result, question) in enumerate(ROWS):
            ps.store_division(self.conn, {
                "division_key": "d{0}".format(i), "prov": "on", "legislature": 44, "session": 1, "date": date, "seq": i,
                "kind": kind, "question": question, "bill_key": "on-44-1/" + bill, "stage": stage, "result": result,
                "source_url": "u", "areas": [], "matched_terms": [], "tier": None, "votes": []})

    def stages(self, n):
        row = self.conn.execute("SELECT stages FROM prov_bills WHERE bill_key=?", ("on-44-1/" + n,)).fetchone()
        return [(s["stage"], s["date"]) for s in json.loads(row[0] or "[]")]

    def test_only_a_reading_that_was_agreed_is_a_date(self):
        self.assertEqual(pbd.from_decisions(self.conn, log=lambda _m: None), 3)
        self.assertEqual(self.stages("1"), [("First Reading", "2026-10-28"), ("Second Reading", "2026-11-05"),
                                            ("Third Reading", "2026-11-25")])
        self.assertEqual(self.stages("2"), [("First Reading", "2026-11-01")])
        self.assertEqual(self.stages("3"), [("Second Reading", "2010-06-03")])
        self.assertEqual(self.stages("4"), [])
        self.assertEqual(self.conn.execute("SELECT latest_stage FROM prov_bills WHERE number='1'").fetchone()[0], "Current status")
        self.assertEqual(pbd.from_decisions(self.conn, log=lambda _m: None), 0)


if __name__ == "__main__":
    unittest.main()
