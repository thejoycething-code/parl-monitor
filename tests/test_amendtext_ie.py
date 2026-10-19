"""Ireland: the motion or amendment a Dáil or Seanad division is on (src/amendtext_ie.py).

Fixtures (tests/fixtures/amendtext/ie, captured live on 19 October 2026,
store sha 6875186d5594): the Oireachtas debate records (Akoma Ntoso XML)
TRIMMED to the debate sections the divisions name, wrapped in a bare root.
index.json holds the stored division rows, the carried amendment divisions
the reader looks up, and the outcomes measured live.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import amendtext, amendtext_ie as ie  # noqa: E402
from amendtext_fake import FixtureClient  # noqa: E402


class IrelandReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = FixtureClient("ie")
        cls.reader = ie.IrelandReader(cls.client)
        cls.reader._carried = {(u, s): v for u, s, v in cls.client.index["state"]["carried"]}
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

    def test_refs(self):
        base = {"debate_uri": "https://data.oireachtas.ie/akn/ie/debateRecord/dail/2026-09-23/debate/main",
                "debate_section": "dbsect_35", "amendment_text": None}
        motion = dict(base, debate_title="Energy Policy: Motion (Resumed) [Private Members]",
                      subject='Question put: "That the motion, as amended, be agreed to."')
        self.assertEqual(self.reader.refs(motion), [base["debate_uri"], "dbsect_35"])
        self.assertEqual(self.reader.refs(dict(motion, debate_title="An tOrd Gnó - Order of Business")), [])
        self.assertEqual(self.reader.refs(dict(motion, debate_title="X Bill 2026: Second Stage",
                                               subject='Question put: "That the Bill be now read a Second Time"')), [])
        amend = dict(motion, subject="Amendment put:", amendment_text="")
        self.assertTrue(self.reader.refs(amend))
        # The collector's own read of the mover stands.
        self.assertEqual(self.reader.refs(dict(amend, amendment_text="I move amendment No. 2: ...")), [])

    def test_operative_words_skip_the_considerans(self):
        text = ("That Dáil Éireann: notes that a court has ruled on abortion; recognises the cost of energy; "
                "calls on the Government to cut energy prices.")
        self.assertEqual(ie.operative(text), "calls on the Government to cut energy prices.")
        self.assertEqual(ie.operative("That Dáil Éireann notes the report."), "")

    def test_blocks_from_a_resumed_section(self):
        items = [("summary", ("", None), "The following motion was moved by Deputy X on Wednesday, 16 September 2026:"),
                 ("summary", ("", None), "That Dáil Éireann:"),
                 ("summary", ("", None), "calls on the Government to hold a referendum;"),
                 ("summary", ("", None), "Debates resumed on amendment No. 1:"),
                 ("summary", ("", None), 'To delete all words after "That Dáil Éireann" and substitute the following:'),
                 ("summary", ("", None), "notes that the Government is committed to neutrality;"),
                 ("summary", ("", None), "- (Minister for Defence)"),
                 ("p", ("", 1), "I must now deal with a postponed division.")]
        got = ie.blocks(items)
        self.assertEqual([b["kind"] for b in got], ["motion", "amendment"])
        self.assertEqual(got[1]["number"], "1")
        self.assertNotIn("Minister for Defence", got[1]["text"])

    def test_blocks_from_the_movers_speeches(self):
        items = [("p", ("", 1), "I move:"), ("p", ("indent_1", 1), "That Dáil Éireann:"),
                 ("p", ("indent_1", 1), "calls on the Government to act."), ("p", ("", 1), "I thank colleagues."),
                 ("p", ("", 2), "I move amendment No. 1:"),
                 ("p", ("indent_1", 2), 'To delete all words after "That" and substitute the following:'),
                 ("p", ("indent_1", 2), '"Dáil Éireann welcomes the Government\'s action."')]
        got = ie.blocks(items)
        self.assertEqual([(b["kind"], b["number"]) for b in got], [("motion", None), ("amendment", "1")])
        self.assertNotIn("I thank colleagues", got[0]["text"])


if __name__ == "__main__":
    unittest.main()
