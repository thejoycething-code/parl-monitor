"""NSW: the mover's second-reading speech as context (tools/nsw_mover_speech.py, 25 December 2026).
The fragment and contents document are abridged from the Hansard API's
replies of 25 December 2026 (Surrogacy Bill 2010, Legislative Council,
HANSARD-1820781676-41911), in their own XML shapes."""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import nsw_mover_speech as n  # noqa: E402
from src import db  # noqa: E402

FRAGMENT = """<hansard.fragment><fragment.text><body>
<p>SURROGACY BILL 2010</p><p>Second Reading</p>
<p>The Hon. JOHN HATZISTERGOS (Attorney General, Minister for Citizenship) [5.03 p.m.]: I move:</p>
<p>That this bill be now read a second time.</p>
<p>In May this year I announced the Government's intention to introduce new surrogacy laws for New South
Wales, to provide certainty for the parties to surrogacy arrangements and to protect the interests of
children born through them. The bill makes commercial surrogacy an offence.</p>
<p>The Hon. DON HARWIN [5.40 p.m.]: I lead for the Opposition on this bill.</p>
</body></fragment.text></hansard.fragment>"""

RESUMED = FRAGMENT.replace("I move:</p>\n<p>That this bill be now read a second time.</p>", "Debate resumed.</p>")

TOC = """<hansard.toc><hansard.header><date>2010-09-14T00:00:00+10:00</date>
<chamber>Legislative Council</chamber></hansard.header>
<proceeding pos="1"><proceedinginfo><text>Bills</text></proceedinginfo>
<topic pdfid="" pos="2" uid="HANSARD-1820781676-41911" ref="1"><topicinfo><text>Surrogacy Bill 2010</text></topicinfo>
<subproceeding pos="3"><subproceedinginfo><text>Second Reading</text></subproceedinginfo></subproceeding>
</topic></proceeding></hansard.toc>"""


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_text(self, url, feed, slug, archive=True):
        self.urls.append(url)
        return TOC if "tableofcontents" in url else FRAGMENT


class SpeechTests(unittest.TestCase):
    def test_the_movers_speech(self):
        who, words = n.speech(FRAGMENT)
        self.assertEqual(who, "The Hon. JOHN HATZISTERGOS")
        self.assertTrue(words.startswith("In May this year"))
        self.assertNotIn("Opposition", words)

    def test_a_resumed_debate_is_not_the_speech(self):
        self.assertIsNone(n.speech(RESUMED))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "s.db")
        conn = db.init_db(db.connect(self.path))
        conn.execute("INSERT INTO aus_hansard_days (state, date, chamber, toc_id) VALUES "
                     "('nsw', '2010-09-14', 'Legislative Council', 'HANSARD-1820781676-41900')")
        conn.execute("INSERT INTO aus_divisions (division_key, state, chamber, date, heading, stage, bill_keys) "
                     "VALUES ('nsw:2010-10-27:lc:3', 'nsw', 'Legislative Council', '2010-10-27', "
                     "'Surrogacy Bill 2010', 'In Committee', '[]')")
        conn.execute("INSERT INTO vote_verdicts (cc, division_key, with_us_side, basis, positions_version, reason) "
                     "VALUES ('aus', 'nsw:2010-10-27:lc:3', NULL, 'judge', 'v', 'Judge: unclear.')")
        conn.commit()
        conn.close()

    def test_the_speech_is_stored_as_the_movers_words(self):
        n.main(["--db", self.path], client=FakeClient(), today="2026-12-25")
        conn = db.connect(self.path)
        row = conn.execute("SELECT texts, reader_version FROM amendment_text WHERE cc='aus' AND "
                           "division_key='nsw:2010-10-27:lc:3'").fetchone()
        texts = json.loads(row[0])
        self.assertEqual(row[1], "nsw-speech-1")
        self.assertTrue(texts[0]["label"].startswith("the mover's second-reading speech, not the bill text"))
        self.assertIn("Surrogacy Bill 2010", texts[0]["label"])
        self.assertIn("commercial surrogacy", texts[0]["purpose"])

    def test_a_vote_with_a_text_is_left_alone(self):
        conn = db.connect(self.path)
        conn.execute("INSERT INTO amendment_text (cc, division_key, refs, texts, fetched_at, reader_version) "
                     "VALUES ('aus', 'nsw:2010-10-27:lc:3', '[]', '[]', '2026-12-01', 'x')")
        conn.commit()
        client = FakeClient()
        n.main(["--db", self.path], client=client, today="2026-12-25")
        self.assertEqual(client.urls, [])


if __name__ == "__main__":
    unittest.main()
