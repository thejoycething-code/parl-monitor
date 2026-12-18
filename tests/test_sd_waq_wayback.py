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

ARCHIVE = """<div class="body-text"><h1 style="text-align&#58;left;"><strong>Written Assembly Questions tabled on 20 February 2015 for answer on 27 February 2015</strong></h1>
<h2>To ask the Minister for Health and Social Services</h2><p><strong>Simon Thomas (Mid and West Wales)&#58; </strong>What action is the Minister taking? (WAQ68403)</p><p><strong>Answer received on 3 March 2015 (WAQ68403)</strong></p><p><span lang="EN-GB"></span><strong>The Minister for Health and Social Services (Mark Drakeford)&#58;</strong><br>
Powys Teaching Health Board is working on this.</p></div></div>
<div class="content-page__right-col"><h2 class="side-bar__title">Helpful Links</h2><p><strong>X (Y): </strong>Not a question (WAQ1)</p></div>"""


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

    def test_senedd_archive_page(self):
        got = w.parse_page(ARCHIVE)
        self.assertEqual(len(got), 1)
        q = got[0]
        self.assertEqual((q["reference"], q["member_name"], q["constituency"], q["dated"]),
                         ("WAQ68403", "Simon Thomas", "Mid and West Wales", "2015-02-20"))
        self.assertEqual((q["answered"], q["answered_by"]), ("2015-03-03", "Mark Drakeford"))
        self.assertEqual(q["answer"], "Powys Teaching Health Board is working on this.")

    def test_archive_days(self):
        self.assertEqual(list(w.archive_days("2015-02-27", "2015-03-01")),
                         [("2015-02-27", "27-02-2015"), ("2015-02-28", "28-02-2015"), ("2015-03-01", "01-03-2015")])


if __name__ == "__main__":
    unittest.main()
