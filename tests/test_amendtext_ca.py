"""Canada: the motion or amendment a Commons or Senate vote is on (src/amendtext_ca.py).

Fixtures (tests/fixtures/amendtext/ca, captured live on 19 October 2026,
store sha 6875186d5594): each Commons vote page TRIMMED to its "Motion Text"
block and its Journals link (the page is about 700 KB of member positions),
the Commons Journals trimmed to the day's divisions, the Senate vote page
trimmed to its Journals link, and the Journals of the Senate without page
chrome. index.json holds the stored vote rows and the outcomes measured
live.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import amendtext, amendtext_ca as ca  # noqa: E402
from amendtext_fake import FixtureClient  # noqa: E402


class CanadaReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = FixtureClient("ca")
        cls.reader = ca.CanadaReader(cls.client)
        cls.reader.day_ids = {d: list(v) for d, v in cls.client.index["state"]["day_ids"].items()}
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

    def test_candidates(self):
        yes = [{"doc_type": "Supply", "subject": "Opposition Motion (Economic policies)"},
               {"doc_type": "Supply", "subject": "Opposition Motion (Automotive strategy ) (amendment)"},
               {"doc_type": "Report Stage", "subject": "Bill C-12, An Act ... (report stage amendment) (Motion No. 22)"},
               {"doc_type": "Legislative Process",
                "subject": "2nd reading of Bill C-64, An Act respecting pharmacare (reasoned amendment)"},
               {"doc_type": "Private Members' Motions", "subject": "Private Members' Business M-62 (...)"}]
        no = [{"doc_type": "Legislative Process", "subject": "2nd reading of Bill C-39, An Act respecting ..."},
              {"doc_type": "Other", "subject": "Time allocation for Bill C-20, An Act respecting ..."},
              {"doc_type": "Supply", "subject": "Concurrence in an opposed item"},
              {"doc_type": "Routine Proceedings", "subject": "Eighth report of the Standing Committee on Public Accounts"}]
        for row in yes:
            self.assertTrue(ca.commons_candidate(row), row["subject"])
        for row in no:
            self.assertFalse(ca.commons_candidate(row), row["subject"])
        self.assertTrue(ca.senate_candidate({"subject": "Combatting Hate Act – C-9 – Third Reading – Amendment (Sen. Martin)"}))
        self.assertTrue(ca.senate_candidate({"subject": "Non-Government Motion no. 13 – The Situation in Gaza"}))
        self.assertFalse(ca.senate_candidate({"subject": "Combatting Hate Act – C-9 – Third Reading"}))
        self.assertFalse(ca.senate_candidate(
            {"subject": "Government Motion no. 57 – Extend Sitting of March 11, 2026 – Adjournment of debate"}))

    def test_motion_block_says_when_there_is_none(self):
        page = ('<div id="mip-vote-text-collapsible-text" class="collapse">\nThe information is not available '
                'at this time.</div>')
        self.assertIsNone(ca.motion_block(page))
        page = ('<div class="collapse" id="mip-vote-text-collapsible-text">\nThat the House call on the '
                'Government to<br /><br /> act.</div>')
        self.assertEqual(ca.motion_block(page), "That the House call on the Government to act.")

    def test_commons_journals_motion_is_the_one_above_its_own_division(self):
        lines = ["The House proceeded to the taking of the deferred recorded division on Motion No. 1 of A, "
                 "seconded by B, — That Bill C-12 be amended by deleting the short title.",
                 "The question was put on Motion No. 1 and it was negatived on the following division:",
                 "(Division No. 56 -- Vote no 56)", "YEAS: 10, NAYS: 300",
                 "The House proceeded to the taking of the deferred recorded division on Motion No. 2 of C, "
                 "seconded by D, — That Bill C-12 be amended by deleting Clause 28.",
                 "The question was put on Motion No. 2 and it was negatived on the following division:",
                 "(Division No. 57 -- Vote no 57)"]
        self.assertEqual(ca.commons_journal_motion(lines, 57), "That Bill C-12 be amended by deleting Clause 28.")
        self.assertEqual(ca.commons_journal_motion(lines, 56), "That Bill C-12 be amended by deleting the short title.")
        self.assertIsNone(ca.commons_journal_motion(lines, 58))

    def test_senate_votes_carry_their_tallies(self):
        lines = ["In amendment, the Honourable Senator Martin moved, seconded by the Honourable Senator Batters:",
                 "That Bill C-9 be not now read a third time, but that it be amended in clause 4.",
                 "After debate,",
                 "The question being put on the motion in amendment, it was negatived on the following vote:",
                 "YEAS", "The Honourable Senators", "Audette", "Wells—21", "NAYS", "The Honourable Senators",
                 "Arnold", "Yussuff—40", "ABSTENTIONS", "Moodie—2"]
        self.assertEqual(ca.senate_votes(lines),
                         [("That Bill C-9 be not now read a third time, but that it be amended in clause 4.", 21, 40)])


if __name__ == "__main__":
    unittest.main()
