"""United States: the amendment a House or Senate roll call is on (src/amendtext_us.py).

Fixtures (tests/fixtures/amendtext/us, captured live on 19 October 2026,
store sha 6875186d5594): the Congress.gov API's amendment and text records
(asked with the repo's key as a header; no key is in any fixture), the
Congressional Record pages they name, and the Rules Committee reports an en
bloc names, TRIMMED to their "SUMMARY OF THE AMENDMENTS" sections.
index.json holds the stored vote rows and the outcomes measured live.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import amendtext, amendtext_us as us  # noqa: E402
from amendtext_fake import FixtureClient  # noqa: E402

REPORT = """
                SUMMARY OF PROVISIONS OF THE RESOLUTION

    The resolution provides for consideration of H.R. 3935.

   SUMMARY OF THE AMENDMENTS TO H.R. 3935 IN PART A MADE IN ORDER

    1. Graves (MO): Makes technical changes. (10 minutes)
    2. Smith (NJ): Prohibits funds for abortion. (10 minutes)

   SUMMARY OF THE AMENDMENT TO H.R. 3941 IN PART B MADE IN ORDER

    1. Ogles (TN): Defines short-term as a period of up to 72 
hours. (10 minutes)

    PART A--TEXT OF AMENDMENTS TO H.R. 3935 MADE IN ORDER
"""


class UnitedStatesReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = FixtureClient("us")
        cls.reader = us.UnitedStatesReader(cls.client, key="test-key-not-real")
        cls.rows = cls.client.rows()

    def read(self, key):
        row = self.rows[key]
        lk = self.reader.fetch(row, self.reader.refs(row))
        tax, wl, mask = self.reader.taxonomy()
        res, labels = amendtext.match(lk, tax, wl, mask)
        g = amendtext.gated(lk, labels, tax, wl, mask, res) if labels else None
        return lk, res, g

    def test_outcomes_match_the_live_measurement(self):
        self.assertTrue(self.client.expected())
        for key, want in self.client.expected().items():
            lk, res, g = self.read(key)
            self.assertEqual(lk.status, want["status"], key)
            self.assertEqual(lk.gap, want["gap"], key)
            self.assertEqual(res.issue_areas if res else None, want["areas"], key)
            self.assertEqual(g.issue_areas if g else [], want["applied"], key)

    def test_report_items_by_part(self):
        a = us.report_items(REPORT, "A")
        self.assertEqual(a["2"], "Smith (NJ): Prohibits funds for abortion.")
        self.assertEqual(us.report_items(REPORT, "B"), {"1": "Ogles (TN): Defines short-term as a period of up to 72 hours."})
        self.assertEqual(us.report_items(REPORT, None), {})

    def test_a_purpose_that_names_nothing_is_none(self):
        self.assertEqual(us.stated_purpose({"purpose": "To improve the bill."}), "")
        self.assertEqual(us.stated_purpose({"purpose": "In the nature of a substitute."}), "")
        self.assertEqual(us.stated_purpose({"purpose": "To prohibit the use of funds for X."}),
                         "To prohibit the use of funds for X.")
        self.assertEqual(us.stated_purpose({"description": "An amendment numbered 42 printed in House Report 118-125 "
                                                           "to strike the abortion travel policy.",
                                            "purpose": "Amendment sought to strike section 7."}),
                         "An amendment numbered 42 printed in House Report 118-125 to strike the abortion travel "
                         "policy. | Amendment sought to strike section 7.")

    def test_no_key_is_a_gap_not_a_crash(self):
        r = us.UnitedStatesReader(self.client, key="")
        lk = r.fetch({"amendment_key": "119/samdt/2307"}, ["119/samdt/2307"])
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("congress_api_key", lk.gap)

    def test_the_key_never_reaches_a_url(self):
        for url in self.client.asked:
            self.assertNotIn("api_key", url)
            self.assertNotIn("test-key", url)


if __name__ == "__main__":
    unittest.main()
