"""Slovakia: the government's answers to Národná rada interpellations (src/pq_answers_sk.py).

Samples abridged from the open data (Interpellation/Interpellations,
MP/MembersOfParliament) and the interpellation pages read on 19 October
2026: 4016 (answered, Tlač 1410) and 4043 (sent, unanswered). The documents
are scans: OCR is a fake module here, and its absence is tested. No network.
"""

import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers_sk as sk  # noqa: E402

OD = sk.OPENDATA
RECORDS = [
    {"id": 4016, "termNr": 9, "stateName": "Uzavretá odpoveď na interpeláciu",
     "description": "vo veci úpravy práv a povinností párov rovnakého pohlavia",
     "registrationNrInt": "PREDS-900/2026", "questionerPersonKey": "Lucia.Plavakova",
     "questionerPersonName": "Plaváková, Lucia", "submissionDateInt": "2026-08-13T00:00:00",
     "expeditionDateInt": "2026-08-14T00:00:00", "answerDeliveryDate": "2026-09-17T00:00:00",
     "respondentPersonName": "Susko, Boris", "respondentPostName": "minister spravodlivosti SR",
     "addresseePostName": "minister spravodlivosti SR"},
    {"id": 4043, "termNr": 9, "stateName": "Interpelácia na expedíciu",
     "description": "vo veci postupu príslušníkov Policajného zboru",
     "questionerPersonKey": "Marian.Caucik", "questionerPersonName": "Čaučík, Marián",
     "submissionDateInt": "2026-10-15T00:00:00", "expeditionDateInt": "2026-10-16T00:00:00",
     "answerDeliveryDate": None},
]
MEMBERS = [{"mpId": 1150, "personKey": "Lucia.Plavakova"}, {"mpId": 1200, "personKey": "Marian.Caucik"}]

PAGE_4016 = """<h2>Priložené dokumenty</h2>
        <a href='https://www.nrsr.sk/web/Dynamic/Download.aspx?DocID=594799' target="_blank">
          <img src="https://www.nrsr.sk/web/img/PDF.gif"
            alt="Interpelácia č. 53 Tlač č. 1410 (Interpelácia)" /></a>
        <a href='https://www.nrsr.sk/web/Dynamic/DocumentPreview.aspx?DocID=594799'>x</a><br />
        <a href='https://www.nrsr.sk/web/Dynamic/Download.aspx?DocID=597620' target="_blank">
          <img src="https://www.nrsr.sk/web/img/PDF.gif"
            alt="Odpoveď na interpeláciu č. 53 Tlač č. 1410 (Odpoveď na interpeláciu)" /></a>"""
PAGE_4043 = """<h2>Priložené dokumenty</h2>
        <a href='https://www.nrsr.sk/web/Dynamic/Download.aspx?DocID=600001' target="_blank">
          <img src="x.gif" alt="Interpelácia č. 70 Tlač č. 1600 (Interpelácia)" /></a>"""


def blank_pdf():
    import pypdf
    w = pypdf.PdfWriter()
    w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


class FakeOCR:
    def __init__(self, texts, ok=True):
        self.texts, self.ok, self.langs = list(texts), ok, []

    def available(self, lang):
        self.langs.append(lang)
        return self.ok

    def why_not(self, lang):
        return "tesseract not installed"

    def page_images(self, raw):
        return [(1, [("p1.png", b"img")])]

    def image_text(self, data, name, lang, psm=6):
        return self.texts.pop(0)


class FakeClient:
    def __init__(self):
        pdf = blank_pdf()
        self.pages = {
            OD + "Interpellation/Interpellations?termNr=9": RECORDS,
            OD + "MP/MembersOfParliament?termNr=9": MEMBERS,
            sk.WEB.format(4016): PAGE_4016, sk.WEB.format(4043): PAGE_4043,
            sk.DOWNLOAD.format(594799): pdf, sk.DOWNLOAD.format(597620): pdf,
            sk.DOWNLOAD.format(600001): pdf}

    def _get(self, url, *a, **k):
        return self.pages[url]

    get_json = get_text = get_bytes = _get


Q_TEXT = ("Vážený pán minister, v súvislosti s úpravou práv a povinností párov rovnakého pohlavia "
          "sa Vás pýtam, kedy predložíte návrh zákona.")
A_TEXT = ("Vážená pani poslankyňa, k Vašej interpelácii uvádzam, že ministerstvo nepripravuje "
          "právnu úpravu registrovaného partnerstva párov rovnakého pohlavia. S pozdravom")


class SlovakiaTests(unittest.TestCase):
    def test_documents_by_kind(self):
        docs = sk.documents(PAGE_4016)
        self.assertEqual([(d, k) for d, k, _ in docs], [(594799, "question"), (597620, "answer")])

    def test_answered_with_ocr(self):
        ocr = FakeOCR([Q_TEXT, A_TEXT])
        a = sk.SlovakiaReader(FakeClient(), ocr_mod=ocr).fetch({"key": "int:4016", "int_id": 4016})
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-09-17")
        self.assertEqual(a.ministry, "minister spravodlivosti SR")
        self.assertEqual(a.answered_by, "Susko, Boris")
        self.assertEqual(a.asker_id, "1150")
        self.assertEqual(a.question_text, Q_TEXT)
        self.assertIn("nepripravuje", a.answer_text)
        self.assertIn("ocr:tesseract", a.refs)
        self.assertIn("PREDS-900/2026", a.refs)
        self.assertEqual(ocr.langs[0], "slk")

    def test_answered_without_ocr_is_a_gap(self):
        a = sk.SlovakiaReader(FakeClient(), ocr_mod=FakeOCR([], ok=False)).fetch(
            {"key": "int:4016", "int_id": 4016})
        self.assertEqual(a.status, "unreadable")
        self.assertIn("scanned PDF with no text layer", a.gap)

    def test_unanswered_due_30_days_after_sending(self):
        a = sk.SlovakiaReader(FakeClient(), ocr_mod=FakeOCR([], ok=False)).fetch(
            {"key": "int:4043", "int_id": 4043})
        self.assertEqual(a.status, "unanswered")
        self.assertEqual(a.due, "2026-11-15")
        self.assertEqual(a.asker_id, "1200")
        self.assertIsNone(a.question_text)
        self.assertTrue(any(r.startswith("question text: scanned PDF") for r in a.refs))

    def test_candidates_and_apply(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO sk_interpellations (int_id, term, subject, submitted, areas) "
                     "VALUES (4016, 9, 'vo veci párov', '2026-08-13', '[9]')")
        conn.execute("INSERT INTO sk_interpellations (int_id, term, subject, submitted, areas) "
                     "VALUES (4017, 9, 'vo veci ciest', '2026-08-14', '[]')")
        reader = sk.SlovakiaReader(None)
        rows = reader.candidates(conn)
        self.assertEqual([r["key"] for r in rows], ["int:4016"])
        from src import filter as filt
        changed = reader.apply(conn, rows[0], filt.FilterResult(matched_terms=["x"], issue_areas=[5],
                                                                 tier=1))
        self.assertTrue(changed)
        self.assertEqual(conn.execute("SELECT areas FROM sk_interpellations WHERE int_id=4016")
                         .fetchone()[0], "[5, 9]")


if __name__ == "__main__":
    unittest.main()
