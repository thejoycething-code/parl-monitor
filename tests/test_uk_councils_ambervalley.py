"""Amber Valley's democracy web service (tools/uk_councils_ambervalley.py)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import uk_councils_ambervalley as av  # noqa: E402


class OwnMinutesTests(unittest.TestCase):
    def test_only_this_meetings_public_minutes(self):
        docs = [
            {"docId": "22830", "docAgendaNum": "0 Minutes", "contentType": "application/pdf", "confidential": False,
             "documentTitle": "Minutes of the Full Council meeting held on 23 September 2026 (to be confirmed)",
             "fileName": ".Minutes - Full Council - 23 September 2026.pdf"},
            {"docId": "22790", "docAgendaNum": "3 Minutes", "contentType": "application/pdf", "confidential": False,
             "documentTitle": "Minutes of the Full Council meeting held on 15 July 2026",
             "fileName": "Minutes - Full Council - 15 July 2026.pdf"},
            {"docId": "22791", "docAgendaNum": "0 Minutes", "contentType": "application/pdf", "confidential": True,
             "documentTitle": "Minutes of the Full Council meeting held on 23 September 2026 (exempt)",
             "fileName": "Exempt minutes - 23 September 2026.pdf"},
            {"docId": "22792", "docAgendaNum": "5 Report", "contentType": "application/pdf", "confidential": False,
             "documentTitle": "Budget report", "fileName": "Report - 23 September 2026.pdf"},
        ]
        self.assertEqual([d["docId"] for d in av.own_minutes(docs, "2026-09-23")], ["22830"])

    def test_meetings_list(self):
        raw = ('[{"meetingRef":"2503","committeeName":"Full  Council","meetingDate":"2026-09-23T00:00:00"},'
               '{"meetingRef":"","committeeName":"x","meetingDate":"2026-01-01T00:00:00"}]')
        self.assertEqual(av.meetings_of(raw), [("2503", "2026-09-23", "Full Council")])

    def test_only_flag_skips_other_councils(self):
        self.assertEqual(av.main(["--only", "leeds", "--dry-run"]), 0)


if __name__ == "__main__":
    unittest.main()
