"""English taxonomy v1.29 (20 October 2026): MAiD at tier 1.

Christopher, 20 October 2026: "raise MAiD to tier 1". "medical assistance in
dying" and MAiD are Canada's statutory name for euthanasia and assisted
suicide; at tier 2 the Canadian MAiD amendments (Senate C-7, Commons C-62)
went to review only under the amendment-text gate and never placed members.
MAiD stays case-sensitive, so a domestic "maid" never matches.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import filter as filt  # noqa: E402

EN = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def hit(text):
    return filt.filter_item(EN, WL, text, title="")


class MaidTierOne(unittest.TestCase):
    def test_version(self):
        self.assertIn(EN.version, ("1.29", "1.30", "1.31", "1.32"))

    def test_spelled_out_is_tier_one(self):
        res = hit("That Bill C-7, An Act to amend the Criminal Code (medical assistance in dying), be amended")
        self.assertIn(2, res.issue_areas)
        self.assertEqual(res.tier, 1)

    def test_acronym_is_tier_one(self):
        res = hit("The committee will review the expansion of MAiD to mental illness.")
        self.assertIn(2, res.issue_areas)
        self.assertEqual(res.tier, 1)

    def test_a_maid_is_not_maid(self):
        res = hit("The hotel employed a maid and two porters.")
        self.assertNotIn(2, res.issue_areas)


if __name__ == "__main__":
    unittest.main()
