import unittest

from src.ingest import ni_hansard_archive as arc

SESSION = '''<a href="reports2010/110321.htm">21 March</a> <a href="reports2010/110321.pdf">pdf</a>
<a href="reports2010/100913.htm">13 Sept</a>'''

REPORT = '''<p class="H3SectionHeading">Executive Committee Business</p>
<p class="H4StageHeading">Renewables Obligation (Amendment) Order (Northern Ireland)  2011</p>
<p class="B1SpeakersName"><strong>The Minister of Enterprise, Trade and  Investment (Mrs Foster)</strong>: I beg to move</p>
<p class="B3BodyTextItalic">That the draft Order be approved.</p>
<p class="B3BodyText">The Order introduces important changes.</p>
<p class="B1SpeakersName"><strong>Mr Deputy Speaker</strong>: Order.</p>
<p class="B1SpeakersName"><strong>Mr P Maskey</strong>: I agree&rsquo;s point.</p>
<p class="H4StageHeading">Abortion Guidance</p>
<p class="B1SpeakersName"><strong>Mr Wells</strong>:</p>
<p class="B3BodyText">The guidance on termination of pregnancy.</p>'''

PDF = ("Tuesday 26 June 2012\n89\nMinisterial Statements: Suicide Prevention\n"
       "Mr Poots: I tend to agree with the Member.\nOften, funding is slow.\n"
       "Mr Brady: Go raibh maith agat.\nI thank the Minister.")

ROSTER = [("1", "Mrs Arlene Foster"), ("2", "Mr Paul Maskey"), ("3", "Mr Alex Maskey"),
          ("4", "Mr Jim Wells"), ("5", "Mr Edwin Poots"), ("6", "Mr Mickey Brady")]


class ArchiveTests(unittest.TestCase):
    def test_session_reports(self):
        self.assertEqual(arc.session_reports(SESSION),
                         [("2010-09-13", "reports2010/100913.htm"),
                          ("2011-03-21", "reports2010/110321.htm")])

    def test_html_speeches(self):
        got = arc.html_speeches(REPORT)
        names = [g[0] for g in got]
        self.assertEqual(names, ["The Minister of Enterprise, Trade and Investment (Mrs Foster)",
                                 "Mr Deputy Speaker", "Mr P Maskey", "Mr Wells"])
        self.assertIn("important changes", got[0][2])
        self.assertTrue(got[0][1].startswith("Renewables Obligation"))
        self.assertEqual(got[3][1], "Abortion Guidance")
        self.assertIn("termination of pregnancy", got[3][2])

    def test_pdf_speeches(self):
        got = arc.pdf_speeches(PDF)
        self.assertEqual([g[0] for g in got], ["Mr Poots", "Mr Brady"])
        self.assertEqual(got[0][1], "Ministerial Statements: Suicide Prevention")
        self.assertIn("funding is slow", got[0][2])

    def test_chair(self):
        self.assertTrue(arc.is_chair("Mr Deputy Speaker"))
        self.assertTrue(arc.is_chair("Madam Deputy Speaker"))
        self.assertTrue(arc.is_chair("Mr Speaker"))
        self.assertFalse(arc.is_chair("Mr Spratt"))

    def test_resolve(self):
        self.assertEqual(arc.resolve("The Minister of Enterprise (Mrs Foster)", ROSTER), "1")
        self.assertEqual(arc.resolve("Mr P Maskey", ROSTER), "2")
        self.assertIsNone(arc.resolve("Mr Maskey", ROSTER))      # two Maskeys
        self.assertEqual(arc.resolve("Mr Wells", ROSTER), "4")
        self.assertIsNone(arc.resolve("Mr Nobody", ROSTER))


if __name__ == "__main__":
    unittest.main()
