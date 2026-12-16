"""London Assembly transcripts: documents, speaker turns, the stored rows."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.ingest import london_assembly as la  # noqa: E402

TEXT = """                     Appendix 1
      London Assembly Plenary – 2 November 2023
  Transcript of Agenda Item 4 - Question and Answer Session: Policing in London
Andrew Boff AM (Chair): We now move on to today's principal business,
a question and answer session.
Sadiq Khan (Mayor of London): Thank you, Chair, I will kick off.
Caroline Russell AM: My question is on abortion clinic buffer zones
and what the police are doing.
Sir Mark Rowley QPM (Commissioner of Police of the Metropolis): We are.
"""


class TranscriptTests(unittest.TestCase):
    def test_parse(self):
        dated, turns = la.parse_transcript(TEXT)
        self.assertEqual(dated, "2023-11-02")
        self.assertEqual(turns, [
            ("Andrew Boff", "We now move on to today's principal business, a question and answer session."),
            ("Caroline Russell", "My question is on abortion clinic buffer zones and what the police are doing.")])

    def test_transcript_docs(self):
        B = la.BASE + "documents/"
        docs = [la.Doc("Printed minutes", B + "g7448/Printed%20minutes.pdf"),
                la.Doc("Appendix 1 - Transcript", B + "s108086/Appendix%201%20-%20Transcript.pdf"),
                la.Doc("View as DOCX", B + "s108086/Appendix%201%20-%20Transcript.docx"),
                la.Doc("Appendix 1 - Draft Transcript - 7 Dec 2023", B + "s108090/Appendix%201%20-%20Draft%20Transcript.docx")]
        got = la.transcript_docs(docs)
        self.assertEqual([d.url.rsplit("/", 2)[-2] for d in got], ["s108086", "s108090"])
        self.assertTrue(got[0].url.endswith(".pdf"))


if __name__ == "__main__":
    unittest.main()
