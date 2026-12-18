"""Argentina amendment texts: an Orden del Día printed as images is read by
OCR, page by page, keeping any text layer (13 November 2026)."""

import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext_ar, ocr  # noqa: E402


def blank_pdf(pages):
    import pypdf
    w = pypdf.PdfWriter()
    for _ in range(pages):
        w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


class OcrTextTests(unittest.TestCase):
    def setUp(self):
        self._avail, self._pdf = ocr.available, ocr.pdf_text

    def tearDown(self):
        ocr.available, ocr.pdf_text = self._avail, self._pdf

    def test_image_pages_are_read(self):
        ocr.available = lambda lang="spa", **k: True
        ocr.pdf_text = lambda data, lang="spa", **k: [(1, "PROYECTO DE LEY"), (2, "ARTICULO 1")]
        self.assertEqual(amendtext_ar.ocr_text(blank_pdf(2)), "PROYECTO DE LEY\nARTICULO 1")

    def test_no_tesseract_is_still_a_gap(self):
        ocr.available = lambda lang="spa", **k: False
        self.assertIsNone(amendtext_ar.ocr_text(blank_pdf(1)))


if __name__ == "__main__":
    unittest.main()


class RevisionTextTest(unittest.TestCase):
    """OD-78/2024: the Deputies' text in revision, OCR'd article signs, and
    senators' own bills after it ('PROYECTODELEY' run together)."""

    def test_revision_text_read_not_senators_bill(self):
        from src import amendtext_ar as a
        t = ("el siguiente proyecto de ley que paso en revisión al H. Senado. Capítulo I "
             "Artículo 1%- Índice. Artículo 2*- Haber mínimo. Artículo 3?- Otro. "
             "Saludo a usted muy atentamente. PROYECTODELEY ARTÍCULO 1°- Otro proyecto.")
        bill = a.bill_text(t)
        self.assertNotIn("Otro proyecto", bill)
        self.assertEqual(a.find_part(bill, "articulo", 2)[0], "Artículo 2*- Haber mínimo.")

    def test_joined_phrase(self):
        from src import amendtext_ar as a
        self.assertTrue(a.bill_text("x PROYECTODELEY ARTÍCULO 1°- Algo.").startswith("PROYECTODELEY"))


class MixedCaseHeadingTest(unittest.TestCase):
    """OD-705/2025: the Deputies' text heads chapters 'Capítulo I'."""

    def test_capitulo_mixed_case_not_references(self):
        from src import amendtext_ar as a
        b = "Capítulo I Objeto Artículo 1- x. Capítulo II Penas Artículo 2- y. Ver el capítulo II de la ley."
        self.assertTrue(a.find_part(b, "capitulo", 2)[0].startswith("Capítulo II Penas"))
        self.assertIsNone(a.find_part(b, "capitulo", 3)[0])


class CapitalHeadingWinsTest(unittest.TestCase):
    """OD-699/2025: 'TÍTULO VII' heads the part, 'el Título VII - ...' refers to it."""

    def test_capital_heading_over_mixed_case_reference(self):
        from src import amendtext_ar as a
        b = ("TÍTULO I Uno ARTÍCULO 1- bajo el Título VII, Sección XII. TÍTULO VII Siete ARTÍCULO 2- y. "
             "TÍTULO VIII Ocho ARTÍCULO 3- vigencia del Título VII Siete.")
        part, why = a.find_part(b, "titulo", 7)
        self.assertIsNone(why)
        self.assertTrue(part.startswith("TÍTULO VII Siete"))
        self.assertTrue(part.endswith("y."))
        self.assertTrue(a.find_part(b, "titulo", 1)[0].endswith("Sección XII."))
