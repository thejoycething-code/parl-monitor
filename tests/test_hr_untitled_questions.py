"""Croatia: question cards with no subject line (23 December 2026).

Most e-Doc cards of 2010-11 and 2014-15 carry an asker, a date and the
question's document but no "vezano uz ..." subject, and were walked past
unclassified. They are now read from the question's own text: a written
card's PDF (OCR where it is a scan; a gap without it) or an oral card's
per-question transcript.

Fixtures, from the Mini's raw archive of e-Doc (read December 2026):
card_3600 (oral, 18 April 2012, with a subject), card_6000 (oral, 15 April
2015, no subject; question_fonogram_6000 is its transcript), card_144
(written, 4 March 2004, no subject, a PDF question document) and card_159
(withheld, with an asker). The PDF is a blank page read by a stand-in OCR
module. No network.
"""

import gzip
import io
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hr_chamber  # noqa: E402
from src import chamber_store as cs, db, pq_answers_hr as hr  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "hr")


def fixture(name):
    with gzip.open(os.path.join(FIX, name)) as f:
        return f.read().decode("utf-8")


def blank_pdf():
    import pypdf
    w = pypdf.PdfWriter()
    w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


class FakeOCR:
    def __init__(self, texts, ok=True):
        self.texts, self.ok = list(texts), ok

    def available(self, lang):
        return self.ok and lang == "hrv"

    def why_not(self, lang):
        return "tesseract not installed"

    def page_images(self, raw):
        return [(1, [("p1.png", b"img")])]

    def image_text(self, data, name, lang, psm=6):
        return self.texts.pop(0)


# What OCR reads off card 144's scan, shortened and given words on our ground:
# the Sabor's covering letter, the member's letter head, then the question.
SCAN_144 = ("Klasa:021-12/04-18/28\nZagreb, 5. ožujka 2004.\nU prilogu upućujem zastupničko "
            "pitanje Miljenka Dorića, zastupnika u Hrvatskom saboru.\nPREDSJEDNIKU HRVATSKOG "
            "SABORA\nZASTUPNIČKO PITANJE\nHoće li Vlada izmijeniti zakon o pobačaju i prekidu "
            "trudnoće u bolnicama na otocima? Mještani su se obratili Ministarstvu.")

LIST = '<a href="ZastupnickoPitanjeKarticaView.aspx?id={0}">x</a>'


class Client:
    """Cards by id; documents and transcripts by URL."""

    def __init__(self, cards, docs=None):
        self.cards, self.docs, self.asked = cards, docs or {}, []

    def enable_gzip(self, host):
        pass

    def get_text(self, url, feed, slug, **kw):
        self.asked.append(slug)
        if slug == "pitanja":
            return LIST.format(max(self.cards))
        if slug.startswith("pitanje-") and slug[8:].isdigit():
            return self.cards.get(int(slug[8:]), "")
        return self.docs[url]

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(slug)
        return self.docs[url]


def walk(cards, docs=None, ocr=None, floor=None, since="2000-01-01", conn=None):
    conn = conn or db.init_db(sqlite3.connect(":memory:"))
    client = Client(cards, docs)
    run = mock.Mock(conn=conn, client=client, since=since, until="2026-10-01",
                    today="2026-12-23", dry_run=False, taxes=cs.load_taxonomies("hr"),
                    stopped=False)
    run.out_of_time.return_value = False
    env = {"HR_Q_FLOOR": floor} if floor else {}
    with mock.patch.dict(os.environ, env), mock.patch.object(hr_chamber, "OCR_MOD", ocr), \
            mock.patch.object(hr_chamber, "Q_LOOKAHEAD", 0), \
            mock.patch.object(hr_chamber, "Q_MAX_BACKFILL", max(cards) - min(cards) + 1):
        hr_chamber.questions(run)
    stored = {c.args[0]["question_id"]: (c.args[0], c.args[1]) for c in run.question.call_args_list}
    gaps = [c.args[0] for c in run.gap.call_args_list]
    return stored, gaps, client, run


class ParseTests(unittest.TestCase):
    def test_a_card_with_a_subject_is_unchanged(self):
        q = hr.parse_question(fixture("card_3600.html.gz"), 3600)
        self.assertEqual(q["title"], "problem neisplate državnih potpora poljoprivrednicima")
        self.assertFalse(q["untitled"])
        self.assertEqual((q["kind"], q["date"], q["asker"]), ("oral", "2012-04-18", "Đakić, Josip"))

    def test_an_untitled_card_is_a_record(self):
        q = hr.parse_question(fixture("card_6000.html.gz"), 6000)
        self.assertTrue(q["untitled"])
        self.assertIsNone(q["title"])
        self.assertEqual((q["kind"], q["date"], q["asker"], q["fonogram"]),
                         ("oral", "2015-04-15", "Baranović, Petar", "6000"))
        q = hr.parse_question(fixture("card_144.html.gz"), 144)
        self.assertTrue(q["untitled"])
        self.assertEqual((q["kind"], q["question_doc"]), ("written", "2007113"))

    def test_withheld_cards_are_none(self):
        self.assertIsNone(hr.parse_question(fixture("card_159.html.gz"), 159))
        self.assertIsNone(hr.parse_question(
            '<span id="ctl00_ContentPlaceHolder_lblzastupnikValue"></span>', 14500))

    def test_the_question_is_cut_from_its_covering_letter(self):
        body = hr.question_body(SCAN_144)
        self.assertTrue(body.startswith("Hoće li Vlada izmijeniti zakon o pobačaju"))
        self.assertNotIn("Klasa", body)
        self.assertEqual(hr.question_body("Samo pitanje bez naslova."), "Samo pitanje bez naslova.")

    def test_the_title_is_the_first_full_sentence(self):
        text = hr.fonogram_question(fixture("question_fonogram_6000.html.gz"), "Baranović, Petar")
        self.assertTrue(text.startswith("Hvala lijepo gospodine potpredsjedniče."))
        title = hr.untitled_title(text)
        self.assertTrue(title.startswith("Gospodine predsjedniče Hrvatske Vlade"))
        self.assertLessEqual(len(hr.untitled_title("riječ " * 200 + ".")), hr.TITLE_CHARS)
        self.assertIsNone(hr.untitled_title(""))

    def test_a_transcript_of_someone_else_gives_nothing(self):
        self.assertIsNone(hr.fonogram_question(fixture("question_fonogram_6000.html.gz"),
                                               "Lugarić, Marija"))


class WalkTests(unittest.TestCase):
    def test_a_titled_card_is_classified_on_its_subject_and_reads_no_document(self):
        stored, gaps, client, _run = walk({3600: fixture("card_3600.html.gz")})
        self.assertEqual(stored, {})                    # not on our ground, as before
        self.assertEqual(gaps, [])
        self.assertFalse([s for s in client.asked if "doc" in s or "fonogram" in s])

    def test_an_untitled_written_card_is_classified_on_its_text(self):
        docs = {hr.DOC.format("2007113"): blank_pdf()}
        stored, gaps, _client, _run = walk({144: fixture("card_144.html.gz")}, docs,
                                           FakeOCR([SCAN_144]))
        self.assertEqual(gaps, [])
        rec, match = stored["144"]
        self.assertIn(1, match.areas)
        self.assertEqual(rec["title"], "Hoće li Vlada izmijeniti zakon o pobačaju i prekidu "
                                       "trudnoće u bolnicama na otocima?")
        self.assertTrue(rec["text"].startswith("Hoće li Vlada"))

    def test_an_untitled_oral_card_reads_its_transcript(self):
        docs = {hr.FONO.format("6000"): fixture("question_fonogram_6000.html.gz")}
        with mock.patch.object(hr_chamber.cs, "classify_question",
                               wraps=cs.classify_question) as classify:
            stored, gaps, client, _run = walk({6000: fixture("card_6000.html.gz")}, docs)
        self.assertEqual(gaps, [])
        self.assertIn("pitanje-fonogram-6000", client.asked)
        said = classify.call_args.args[1]
        self.assertTrue(said.startswith("Hvala lijepo gospodine potpredsjedniče."))
        self.assertLessEqual(len(said), hr.CLASSIFY_CHARS)
        self.assertNotIn("Pretvorba i privatizacija", said)     # never the policy fields

    def test_without_ocr_a_scan_is_a_gap_never_a_guess(self):
        docs = {hr.DOC.format("2007113"): blank_pdf()}
        stored, gaps, _client, _run = walk({144: fixture("card_144.html.gz")}, docs,
                                           FakeOCR([], ok=False))
        self.assertEqual(stored, {})
        self.assertEqual(len(gaps), 1)
        self.assertIn("OCR not available", gaps[0])

    def test_the_untitled_window_reads_only_untitled_cards_not_yet_stored(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO hr_questions (question_id, title) VALUES ('6000', 'x')")
        docs = {hr.DOC.format("2007113"): blank_pdf()}
        cards = {144: fixture("card_144.html.gz"), 3600: fixture("card_3600.html.gz"),
                 6000: fixture("card_6000.html.gz")}
        stored, gaps, client, run = walk(cards, docs, FakeOCR([SCAN_144]),
                                         floor=hr_chamber.Q_UNTITLED_FLOOR, conn=conn)
        self.assertNotIn("pitanje-6000", client.asked)          # stored: not read again
        self.assertIn("pitanje-3600", client.asked)
        self.assertEqual(set(stored), {"144"})                  # 3600 has a subject: left alone
        floor = conn.execute("SELECT segments FROM hr_record_reads WHERE doc_id=?",
                             (hr_chamber.Q_UNTITLED_FLOOR,)).fetchone()
        self.assertIsNotNone(floor)
        logged = " ".join(str(c.args[0]) for c in run.log.call_args_list)
        self.assertIn("1 untitled card(s) read from their text (untitled cards only)", logged)


if __name__ == "__main__":
    unittest.main()
