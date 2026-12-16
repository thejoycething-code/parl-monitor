"""tools/uk_oral_evidence.py: transcript turns matched to committee members."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import uk_oral_evidence as oe  # noqa: E402

DOC = """<html><body>
<p><span>Members present: Mr Alex Barros-Curtis (Chair); Olivia Bailey.</span></p>
<ol start="473"><li><span style="-aw-import:ignore">&#xa0;&#xa0; </span><span style="font-weight:bold">Chair:</span><span> Welcome.</span></li></ol>
<p><span style="font-weight:bold">Dr Stephenson:</span><span> I am Mary-Ann Stephenson.</span></p>
<p><span>A witness's second paragraph.</span></p>
<ol start="512"><li><span style="font-weight:bold">Olivia Bailey:</span><span> On conversion practices,</span></li></ol>
<p><span>a second paragraph of the question.</span></p>
<p><span style="font-weight:bold">Baroness Browning</span><span style="font-weight:bold">:</span><span> Briefly.</span></p>
</body></html>"""


class TurnTests(unittest.TestCase):
    def test_norm(self):
        self.assertEqual(oe.norm("Mr Alex Barros-Curtis MP"), "alex barros-curtis")
        self.assertEqual(oe.norm("Baroness Prentis of Banbury"), "baroness prentis of banbury")

    def test_turns(self):
        known = {"olivia bailey", "baroness browning", "alex barros-curtis"}
        got = oe.turns(oe.paragraphs(DOC), known)
        self.assertEqual(got, [("chair", "Welcome."),
                               ("olivia bailey", "On conversion practices, a second paragraph of the question."),
                               ("baroness browning", "Briefly.")])


if __name__ == "__main__":
    unittest.main()
