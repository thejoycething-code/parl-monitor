import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import sd_committee_pdfs as t  # noqa: E402

TEXT = """Cynulliad Cenedlaethol Cymru
The National Assembly for Wales
Y Pwyllgor Iechyd a Gofal Cymdeithasol
The Health and Social Care Committee
Dydd Iau, 22 Medi 2011
Thursday, 22 September 2011
Cynnwys
Contents
3
Cyflwyniad ac Ymddiheuriadau
Introduction and Apologies
3
Ymchwiliad i Leihau’r Risg o Strôc—Tystiolaeth
Inquiry into Stroke Risk Reduction—Evidence from the Atrial Fibrillation
Association
Aelodau’r pwyllgor yn bresennol
Committee members in attendance
Mick Antoniw
Llafur
Labour
Mark Drakeford
Llafur (Cadeirydd y Pwyllgor)
Labour (Committee Chair)
Darren Millar
Ceidwadwyr Cymreig
Welsh Conservatives
Eraill yn bresennol
Others in Attendance
Jo Jerrome
Atrial Fibrillation Association
The meeting began at 9.30 a.m.
Introduction and Apologies
Mark Drakeford: Bore da. Croeso i’r
cyfarfod.
Mark Drakeford: Good morning. Welcome
to the meeting.
9.31 a.m.
Inquiry into Stroke Risk Reduction—Evidence from the Atrial Fibrillation
Association
Darren Millar: Thank you, Jo, for the
evidence on abortion.
3
22/09/2011
Ms Jerrome: Thank you for inviting us.
"""


class SdCommitteePdfTests(unittest.TestCase):
    def lines(self):
        return [" ".join(ln.split()) for ln in TEXT.split("\n")]

    def test_parse(self):
        committee, dated, members, turns = t.parse_transcript(self.lines())
        self.assertEqual(committee, "Health and Social Care Committee")
        self.assertEqual(dated, "2011-09-22")
        self.assertEqual(members, ["Mick Antoniw", "Mark Drakeford", "Darren Millar"])
        self.assertEqual([n for n, _, _ in turns], ["Mark Drakeford", "Darren Millar", "Ms Jerrome"])
        self.assertIn("Good morning. Welcome to the meeting.", turns[0][2])
        self.assertTrue(turns[1][1].startswith("Inquiry into Stroke Risk Reduction"))
        self.assertEqual(turns[1][2], "Thank you, Jo, for the evidence on abortion.")
        self.assertFalse(t.is_member("Ms Jerrome", members))
        self.assertTrue(t.is_member("Darren Millar", members))

    def test_not_a_transcript(self):
        self.assertIsNone(t.parse_transcript(["Agenda", "1. Introductions"]))

    def test_cdx(self):
        cdx = ("20220808133020 https://www.senedd.assembly.wales/documents/s500000103/22%20September%202011.pdf\n"
               "20220808133021 https://www.senedd.assembly.wales/documents/s9/Agenda.pdf\n"
               "20220808133022 https://www.senedd.assembly.wales/documents/s8/1%20December%202019.pdf\n")
        self.assertEqual(t.parse_cdx(cdx), {"500000103": ("2011-09-22", [(
            "20220808133020", "https://www.senedd.assembly.wales/documents/s500000103/22%20September%202011.pdf")])})


if __name__ == "__main__":
    unittest.main()
