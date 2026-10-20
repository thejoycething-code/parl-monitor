"""A government answer's document as text: the PDF's text layer, else OCR (19 October 2026).

Shared by the country answer readers (src/pq_answers_pl.py, _sk.py, _hr.py).
Measured on 19 October 2026: the Sejm's replies are mostly PDFs with a text
layer (the ministries' own letters, exported); the Národná rada's
interpellations and answers (nrsr.sk Download.aspx) and the Sabor's
questions and answers (edoc.sabor.hr DocumentView.aspx) are SCANS, one image a
page, with no text at all: every one of six sampled across 2023 to 2026.

So a document is read in this order:

  1. its text layer (src/prov_fetch.pdf_text, pypdf, already pinned);
  2. when that holds next to nothing (MIN_TEXT characters), OCR through
     src/ocr.py (Tesseract, approved for the Mac Mini on 10 October 2026, X7),
     in the document's language, page images straight from pypdf;
  3. when OCR is not installed on this machine (it was on neither the laptop
     nor the Mini on 19 October 2026), Unreadable with that reason: the
     question is a gap, "could not read the answer (scanned PDF ...)", never
     "unanswered".

OCR text is marked as such (the method returned, which the readers put in
the answer's refs as "ocr:tesseract"), so it is never mistaken for the
document's own text. No new dependencies.
"""

from __future__ import annotations

import gzip

MIN_TEXT = 80            # fewer non-space characters than this: a scan
OCR_PSM = 3              # Tesseract's automatic layout: letters, not vote tables


class Unreadable(Exception):
    """The document could not be turned into text; str() is the reason."""


def ungzip(raw):
    """A body sent gzip-compressed without saying so (edoc.sabor.hr)."""
    if raw and raw[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(raw)
        except (OSError, EOFError):
            return raw
    return raw


def substantive(text):
    return len("".join((text or "").split())) >= MIN_TEXT


def pdf_text(raw, lang, ocr_mod=None):
    """(text, method) for a PDF: method 'text' (its own layer) or 'ocr'.
    Raises Unreadable with the reason."""
    from src import prov_fetch
    raw = ungzip(raw)
    if not raw or raw[:5] != b"%PDF-":
        head = (raw or b"")[:16]
        raise Unreadable("not a PDF ({0} bytes, starts {1!r})".format(len(raw or b""), head))
    try:
        text = prov_fetch.pdf_text(raw, joiner="\n")
    except prov_fetch.Unreadable as exc:
        raise Unreadable(str(exc))
    if substantive(text):
        return text.strip(), "text"
    if ocr_mod is None:
        from src import ocr as ocr_mod
    if not ocr_mod.available(lang):
        raise Unreadable("scanned PDF with no text layer; OCR not available here: {0}".format(
            ocr_mod.why_not(lang)))
    if getattr(ocr_mod, "jbig2_blocked", None) and ocr_mod.jbig2_blocked(raw):
        # The text is in JBIG2 images (the Národná rada's scans) and pypdf
        # needs the jbig2dec command for them; OCR of the JPEG background left
        # would not be the answer (src/ocr.py, 20 October 2026).
        raise Unreadable("scanned PDF in JBIG2; jbig2dec is not installed here (brew install jbig2dec)")
    pages = []
    for _n, imgs in ocr_mod.page_images(raw):
        pages.append("\n".join(ocr_mod.image_text(data, name, lang, psm=OCR_PSM) or ""
                               for name, data in imgs))
    text = "\n".join(p.strip() for p in pages if p.strip())
    if not substantive(text):
        raise Unreadable("scanned PDF: OCR ({0}) read nothing".format(lang))
    return text, "ocr"
