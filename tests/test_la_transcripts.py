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


OLD = """London Assembly (Plenary) Meeting – 6 November 2013
Transcript of Agenda Item 4: Question and Answer Session
Darren Johnson (Chair):  Thank you. We move on.
Boris Johnson (Mayor of London):  Good morning.
Jenny Jones:  On abortion clinics,
a second line.
Boris Johnson:  A reply.
The Chairman:  Order.
One or two other things:  are not a speaker.
"""


class OlderTranscriptTests(unittest.TestCase):
    def test_members_without_am(self):
        dated, turns = la.parse_transcript(OLD)
        self.assertEqual(dated, "2013-11-06")
        self.assertEqual(turns, [("Darren Johnson", "Thank you. We move on."),
                                 ("Jenny Jones", "On abortion clinics, a second line.")])


class SquashedFallbackTests(unittest.TestCase):
    def test_poppler_text_used_when_pypdf_loses_spaces(self):
        from unittest import mock
        from tools import la_pull
        squashed = "JennyJonesAMmovedandAndrewBoffAMseconded " * 40
        fine = "Jenny Jones AM moved and Andrew Boff AM seconded " * 40

        class Client:
            def get_bytes(self, url, feed, slug):
                return b"%PDF-1.4 x %%EOF"

        doc = la.Doc("Appendix 1 - Transcript", "https://example/s1/T.pdf")
        with mock.patch.object(la_pull, "read_doc", return_value=squashed), \
                mock.patch.object(la_pull, "poppler_text", return_value=fine):
            self.assertEqual(la_pull.fetch_text(Client(), doc, "t"), fine)
        with mock.patch.object(la_pull, "read_doc", return_value=squashed), \
                mock.patch.object(la_pull, "poppler_text", return_value=None):
            with self.assertRaises(ValueError):
                la_pull.fetch_text(Client(), doc, "t")


    def test_symbol_font_spaces_become_spaces(self):
        from unittest import mock
        from tools import la_pull
        boxed = "Boris\u2423Johnson\u2423(Mayor\u2423of\u2423London):\u2423Thank\u2423you. " * 60

        class Client:
            def get_bytes(self, url, feed, slug):
                return b"%PDF-1.4 x %%EOF"

        doc = la.Doc("Transcript", "https://example/s1/T.pdf")
        with mock.patch.object(la_pull, "read_doc", return_value=boxed):
            got = la_pull.fetch_text(Client(), doc, "t")
        self.assertIn("Boris Johnson (Mayor of London): Thank you.", got)
        self.assertEqual(la_pull.unbox("a\x04b\x05c\x01d\nx"), "a b c d\nx")


if __name__ == "__main__":
    unittest.main()
