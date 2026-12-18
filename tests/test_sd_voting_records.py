"""tools/sd_voting_records.py: archived Senedd Voting Record PDFs (2014-16)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import sd_voting_records as v  # noqa: E402

TEXT = """                     Cofnod Pleidleisio | Voting Record | 24/09/2014
                          Senedd Cymru | Welsh Parliament
NDM5570 Dadl Ceidwadwyr Cymreig - Cynnig fel y'i diwygiwyd
NDM5570 Welsh Conservatives Debate - Motion as amended
Gwrthodwyd y cynnig fel y'i diwygiwyd
Motion as amended not agreed
O blaid / For: 2                Yn erbyn / Against: 4                                  Ymatal / Abstain: 1
Rhun ap Iorwerth                Leighton Andrews                                       Yr Arglwydd / Lord Elis-Thomas
Jocelyn Davies                  Mick Antoniw
                                Y Dirprwy Lywydd / The Deputy Presiding
                                Officer


                                      Cofnod Pleidleisio | Voting Record | 24/09/2014
                                           Senedd Cymru | Welsh Parliament
Kenneth Skates




       Cofnod Pleidleisio | Voting Record | 24/09/2014
            Senedd Cymru | Welsh Parliament
Gwelliant14
Amendment14
Gwrthodwyd y gwelliant
Amendment not agreed
O blaid / For: 1             Yn erbyn / Against: 0                                  Ymatal / Abstain: 0
Leanne Wood
"""

CDX = """20240802095920 https://business.senedd.wales/documents/s127969/The%20Record%2005-05-2015.pdf
20250501025433 https://business.senedd.wales/documents/s127970/Voting%20Record%2005-05-2015.pdf
20230101000000 https://business.senedd.wales/documents/s127970/Voting%20Record%2005-05-2015.pdf
20230101000000 https://business.senedd.wales/documents/s127502/Cover%20sheet.pdf
"""


class VotingRecordTests(unittest.TestCase):
    def test_parse(self):
        got = v.parse_voting_record(TEXT)
        self.assertEqual(len(got), 2)
        n, title, result, f, ag, ab, votes = got[0]
        self.assertEqual((title, result, f, ag, ab),
                         ("NDM5570 Welsh Conservatives Debate - Motion as amended", "Motion as amended not agreed",
                          2, 4, 1))
        self.assertEqual(sorted(x for x, s in votes if s == "For"), ["Jocelyn Davies", "Rhun ap Iorwerth"])
        self.assertEqual(sorted(x for x, s in votes if s == "Against"),
                         ["David Melding", "Kenneth Skates", "Leighton Andrews", "Mick Antoniw"])
        self.assertEqual([x for x, s in votes if s == "Abstain"], ["Lord Elis-Thomas"])
        self.assertEqual(got[1][1], "Amendment 14")
        self.assertEqual(got[1][6], [("Leanne Wood", "For")])

    def test_cdx(self):
        got = v.parse_cdx(CDX)
        self.assertEqual(list(got), ["2015-05-05"])
        self.assertEqual(got["2015-05-05"]["Voting"][0], "20250501025433")
        self.assertIn("The", got["2015-05-05"])

    def test_stage3_items(self):
        rec = ("3. Dadl Cyfnod 3 ar y Bil Llywodraeth Leol (Cymru)\n"
               "3. Stage 3 Standing Order 26.44 Debate on the Local Government (Wales) Bill\n"
               "4. Motion to Vary the Order of Amendments for Stage 3 of the Public Health (Wales) Bill\n")
        self.assertEqual(v.stage3_items(rec), ["Stage 3 Standing Order 26.44 Debate on the Local Government (Wales) Bill"])


if __name__ == "__main__":
    unittest.main()
