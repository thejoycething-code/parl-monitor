"""Australia: the amendment or motion a House or Senate division is on (src/amendtext_au.py).

Fixtures (tests/fixtures/amendtext/au, captured live on 19 October 2026,
store sha 6875186d5594): OpenAustralia day files TRIMMED to the headings,
speeches and division of each division read. index.json holds the stored
division rows and the outcomes measured live.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import amendtext, amendtext_au as au  # noqa: E402
from amendtext_fake import FixtureClient  # noqa: E402

DAY = """<debates>
<minor-heading>Aged Care Bill 2026; Second Reading</minor-heading>
<speech speakername="A"><p>I move the second reading amendment on sheet No. 4176:</p>
<p>At the end of the motion, add ", but the Senate notes that aged care providers should have the right to
refuse to provide a voluntary assisted dying process".</p></speech>
<speech speakername="B"><p>I rise to oppose the amendment.</p></speech>
<speech speakername="PRESIDENT"><p>The question is that the second reading amendment as moved by Senator Roberts be
agreed to.</p></speech>
<division divnumber="6"><divisioncount ayes="10" noes="30"/></division>
</debates>"""


class AustraliaReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = FixtureClient("au")
        cls.reader = au.AustraliaReader(cls.client)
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

    def test_division_texts_are_whole(self):
        question, movers = au.division_texts(DAY.encode("utf-8"), 6)
        self.assertTrue(question.startswith("The question is that the second reading amendment"))
        self.assertEqual(len(movers), 1)
        self.assertIn("voluntary assisted dying", movers[0])
        self.assertIsNone(au.division_texts(DAY.encode("utf-8"), 7))

    def test_purpose(self):
        p, n = au.purpose_of('At the end of the motion, add ", but the Senate: (a) notes the report; (b) calls on '
                             'the Government to fund palliative care".')
        self.assertTrue(p.startswith("calls on the Government"))
        p, n = au.purpose_of('(1) Schedule 1, item 4, page 3 (line 15), omit "is", substitute "was".')
        self.assertTrue(p.startswith("(1) Schedule 1"))
        self.assertEqual(n, amendtext.PURPOSE_CHARS)
        p, n = au.purpose_of("but the Senate notes that providers should have the right to refuse voluntary assisted dying")
        self.assertIn("voluntary assisted dying", p)

    def test_refs_skip_procedural_questions(self):
        row = {"chamber": "senate", "date": "2026-10-13", "number": 6}
        self.assertTrue(self.reader.refs(dict(row, question="The question is that the amendment be agreed to.")))
        self.assertFalse(self.reader.refs(dict(row, question="The question is that the question be now put.")))
        self.assertFalse(self.reader.refs(dict(row, question="The question is that the bill be read a second time.")))
        self.assertFalse(self.reader.refs(dict(row, question=None)))


if __name__ == "__main__":
    unittest.main()
