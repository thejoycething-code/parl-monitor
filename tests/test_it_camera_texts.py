"""src/it_camera_texts.py: the Camera's 16th-legislature bill texts (26 December 2026)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import it_camera_texts as ict  # noqa: E402

SINGLE = ("<html><body><p>Relazione ... articolo 32 della Costituzione</p>"
          "<CENTER>Art. 1.</CENTER><CENTER><I>(Tutela della vita e della salute).</I></CENTER>"
          "<P>&nbsp;&nbsp;1. La presente legge riconosce e tutela la vita umana, quale diritto inviolabile.</P>"
          "<CENTER>Art. 2.</CENTER><CENTER><I>(Consenso informato).</I></CENTER>"
          "<P>1. Salvo i casi previsti dalla legge, ogni trattamento sanitario &egrave; attivato previo consenso.</P>"
          "</body></html>")

TWO = ("<TABLE>"
       "<TR><TD width=50%><CENTER>TESTO</CENTER><CENTER>approvato dal Senato della Repubblica</CENTER>"
       "<TD width=50%><CENTER>TESTO</CENTER><CENTER>della Commissione</CENTER>"
       "<TR><TD width=50%><CENTER>Art. 1.</CENTER><CENTER><I>(Tutela della vita e della salute).</I></CENTER>"
       "<TD width=50%><CENTER>Art. 1.</CENTER><CENTER><I>(Tutela della vita e della salute).</I></CENTER>"
       "<TR><TD width=50%>1. La presente legge, tenendo conto degli articoli 2, 13 e 32 della Costituzione:"
       "<TD width=50%>1. La presente legge, tenendo conto degli articoli 2, <B>3,</B> 13 e 32 della Costituzione:"
       "<TR><TD width=50%><I>a) </I>vieta ogni forma di eutanasia e di aiuto al suicidio;"
       "<TD width=50%><I>a) identica;</I>"
       "</TABLE>")


class CameraTextTests(unittest.TestCase):
    def test_single(self):
        got = ict.parse_single(SINGLE)
        self.assertEqual([g[0] for g in got], ["1", "2"])
        self.assertEqual(got[0][1], "Tutela della vita e della salute")
        self.assertIn("diritto inviolabile", got[0][2])
        self.assertIn("è attivato", got[1][2])
        self.assertNotIn("Relazione", got[0][2])

    def test_committee_columns(self):
        senate, comm = ict.parse_committee(TWO)
        self.assertEqual([a[0] for a in senate], ["1"])
        self.assertEqual([a[0] for a in comm], ["1"])
        self.assertIn("2, 3, 13", comm[0][2])
        self.assertNotIn("2, 3, 13", senate[0][2])
        # "identica" takes the Senate's words
        self.assertIn("eutanasia", comm[0][2])
        self.assertNotIn("identica", comm[0][2])

    def test_nothing(self):
        self.assertEqual(ict.parse_single("<p>no articles</p>"), [])
        self.assertEqual(ict.parse_committee("<p>none</p>"), ([], []))


if __name__ == "__main__":
    unittest.main()
