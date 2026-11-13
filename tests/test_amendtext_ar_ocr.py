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
