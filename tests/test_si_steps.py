"""SI business items: the procedure record behind the tracker's SI status.

The detail record said the CWSA regulations were "awaiting the Lords" in
October 2026; the business items show Lords approval on 13 July and the
instrument made on 16 July. Fixtures are the live payloads of 18 Oct 2026.
"""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.ingest import sis  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "si")


def _load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return json.load(handle)


class DraftAffirmative(unittest.TestCase):
    def setUp(self):
        self.s = sis.summarise_steps(_load("bi-draft-affirmative.json"))

    def test_both_houses_approved_and_made(self):
        self.assertEqual(self.s["approved"], {"Commons": "2026-07-08", "Lords": "2026-07-13"})
        self.assertEqual(self.s["made"], "2026-07-16")
        self.assertEqual(self.s["concluded"], "2026-07-13")

    def test_status_is_not_awaiting_the_lords(self):
        line = sis.status_from_steps("Draft affirmative", self.s, "2026-10-18")
        self.assertEqual(line, "Approved by both Houses; made 2026-07-16")

    def test_committee_reports_kept_with_links(self):
        texts = [c["text"] for c in self.s["committees"]]
        self.assertTrue(any("Joint Committee on Statutory Instruments" in t for t in texts))
        self.assertFalse(any(c["flagged"] for c in self.s["committees"]))
        self.assertTrue(all(c["link"] for c in self.s["committees"]))

    def test_steps_in_date_order(self):
        dates = [r["date"] for r in self.s["steps"]]
        dated = [d for d in dates if d]
        self.assertEqual(dated, sorted(dated))
        self.assertEqual(dates[:len(dated)], dated)     # undated steps sort last

    def test_no_deadline_for_draft_affirmative(self):
        self.assertIsNone(self.s["deadline"])


class MadeNegative(unittest.TestCase):
    def setUp(self):
        self.s = sis.summarise_steps(_load("bi-made-negative.json"))

    def test_objection_period_end_read_not_counted(self):
        self.assertEqual(self.s["deadline"], {"date": "2026-11-23", "kind": "objection"})
        self.assertEqual(self.s["in_force"], "2026-11-05")

    def test_status_while_open_and_after(self):
        self.assertEqual(sis.status_from_steps("Made negative", self.s, "2026-10-18"),
                         "Objection period ends 2026-11-23")
        self.assertEqual(sis.status_from_steps("Made negative", self.s, "2026-11-30"),
                         "Objection period ended 2026-11-23")


class Partial(unittest.TestCase):
    def test_commons_only_approval(self):
        s = sis.summarise_steps([{"itemDate": "2026-07-08T00:00:00", "houses": ["Commons"],
                                  "steps": ["Instrument approved"]}])
        self.assertEqual(sis.status_from_steps("Draft affirmative", s, "2026-10-18"),
                         "Commons approved 2026-07-08; awaiting the Lords")

    def test_empty(self):
        s = sis.summarise_steps([])
        self.assertEqual(sis.status_from_steps("Draft affirmative", s, "2026-10-18"),
                         "Awaiting approval by both Houses")
        self.assertEqual(sis.status_from_steps("Made negative", s, "2026-10-18"),
                         "status not yet recorded")


if __name__ == "__main__":
    unittest.main()
