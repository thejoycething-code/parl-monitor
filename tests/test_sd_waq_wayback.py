"""tools/sd_waq_wayback.py: archived days of Senedd written questions."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import sd_waq_wayback as w  # noqa: E402

PAGE = """<h1><strong>Written Assembly Questions tabled on 20 December 2013 for answer on 2 January 2014</strong></h1>
<p><strong>R - Signifies the Member has declared an interest.</strong></p>
<h2><strong>To ask the Minister for Communities and Tackling Poverty</strong></h2>
<p><strong>Janet Finch-Saunders (Aberconwy): </strong>Will the Minister provide an update? (WAQ66177)</p>
<p><strong>Answer received for publication on 02 January 2014</strong></p>
<p><strong>The Minister for Communities and Tackling Poverty (Jeff Cuthbert):</strong> I will make an announcement.</p>
<p>A second paragraph.</p>
<h2><strong>To ask the Minister for Health</strong></h2>
<p><strong>Joyce Watson (Mid and West Wales): </strong>Will the Minister make a statement? (WAQ66180)</p>"""


class WaqTests(unittest.TestCase):
    def test_parse_page(self):
        got = w.parse_page(PAGE)
        self.assertEqual([q["reference"] for q in got], ["WAQ66177", "WAQ66180"])
        a, b = got
        self.assertEqual((a["member_name"], a["constituency"], a["dated"]), ("Janet Finch-Saunders", "Aberconwy", "2013-12-20"))
        self.assertEqual(a["body"], "Will the Minister provide an update?")
        self.assertEqual((a["answered"], a["answered_by"]), ("2014-01-02", "Jeff Cuthbert"))
        self.assertEqual(a["answer"], "I will make an announcement. A second paragraph.")
        self.assertEqual((b["answered"], b["answer"]), (None, ""))
        self.assertEqual(b["minister"], "To ask the Minister for Health")


if __name__ == "__main__":
    unittest.main()
