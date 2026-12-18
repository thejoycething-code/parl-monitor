"""Argentina: the article or title of a Senate dictamen a roll call voted
"en particular", from the Senate's own Orden del Día (21 October 2026,
branch amendtext-eu-hr-ar, parity package 13).

src/amendtext.py is the design; this is the Senate's source and identifiers.

THE GAP. A bill the Senate passes "en general" is then voted "en particular"
article by article or title by title, and the roll call is stored with only
the bill's name and the part: "Modernización Laboral. Título XIII.",
"Modificación de la Ley 26.639 ... Art. 5°" (125 of the 279 Senate roll calls
in the store of 21 October 2026, sha 4432bac27535). Their areas came from the
bill's title, so a title of a long reform that touches our ground was
invisible.

THE SOURCE, the Senate's own and nothing from the Cámara de Diputados (AR4:
www.hcdn.gob.ar and datos.hcdn.gob.ar are never asked from here):

  * www.senado.gob.ar/parlamentario/parlamentaria/ordenDelDiaResultadoLink/
    <year>/<n>, the Orden del Día the acta names (ar_divisions.orders,
    'OD-699/2025'), which links its document:
  * www.senado.gob.ar/parlamentario/parlamentaria/<id>/downloadOrdenDia, the
    Orden del Día as a PDF (the page's "NORMAL" row) and any annex ("ANEXO"
    rows, which can carry the bill's text): the committees' dictamen and the
    text of the bill they advise ("aconsejan la aprobación del siguiente:
    PROYECTO DE LEY ..."), read with pypdf, the Orden first.

senado.gob.ar's robots.txt shuts out only the Internet Archive's crawlers;
every request goes through the guard.

THE LINK, by the Senate's own identifiers only: the acta's Orden del Día
(exactly one, else a gap) and the part the title names ("Título XIII",
"Capítulo II", "Art. 5°" / "Artículo 8"), found in the dictamen's bill text
(from "PROYECTO DE LEY" to the first minority dictamen, "FUNDAMENTOS" or
annex). A bill that amends other laws quotes their articles with the same
words ("Sustitúyese el artículo 2° ... por el siguiente: ARTÍCULO 2°- ..."),
so an article number that appears more than once is NOT guessed: a gap, as
is a part not found. A title or chapter is read to the next heading of its
rank. An Orden del Día printed as scanned images (the Glaciares reform's OD
700/2025: 11 of 14 pages are images) had no text to read. Since 13 November
2026 (Chris: "find solutions for all the remaining gaps") a page with no text
layer is read by OCR (src/ocr.py, Tesseract 'spa', the Mini's own install):
each page keeps its text layer when it has one, so a mixed Orden is read once,
never twice. With no Tesseract or no Spanish data it stays a gap, as before.
The same gate applies: a part not found or found twice is a gap.

PURPOSE: the part's own text (its heading and first words, clipped by the
gate). Applied to ar_divisions areas AND own_areas, union only, as the
Dominican reader does.
"""

from __future__ import annotations

import io
import json
import re

from src import amendtext

FEED = "ar-amendment-text"
SENADO = "https://www.senado.gob.ar"
OD_PAGE = SENADO + "/parlamentario/parlamentaria/ordenDelDiaResultadoLink/{0}/{1}"
OD_DOC = re.compile(r'href="(/parlamentario/parlamentaria/(\d+)/downloadOrdenDia)"')

ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
# "Título XIII", "Capítulo II", "Art. 5°", "Artículo 8", "Arts. 3 y 4" (not read)
PART = re.compile(r"(?i)\b(t[ií]tulo|cap[ií]tulo)\s+([IVXLC]+|\d+)\b|\bart(?:[ií]culo|\.)\s*(\d+)\s*[°º]?(?!\s*(?:y|a|al)\s+\d)")
END = re.compile(r"(?i)dictamen\s+(?:de|en)\s+minor[ií]a|\bFUNDAMENTOS\b|\bANEXO\s+I\b|De\s+acuerdo\s+a\s+lo\s+establecido")
RUNNING = re.compile(r"“\d{4}\s*-\s*A[ÑN]O\s+DE[^”]{0,120}”")


def roman(s):
    s = s.upper()
    if s.isdigit():
        return int(s)
    total, prev = 0, 0
    for ch in reversed(s):
        v = ROMAN[ch]
        total = total - v if v < prev else total + v
        prev = max(prev, v)
    return total


PLURAL = re.compile(r"(?i)\b(?:t[ií]tulos|cap[ií]tulos|art[ií]culos|arts\.)")


def part_of(title):
    """('titulo'|'capitulo'|'articulo', number, the title it sits in or None)
    from a roll call's title, or None. A range or a list ("capítulos VII a X",
    "Arts. 3 y 4") is not one part: None."""
    if PLURAL.search(title or ""):
        return None
    found = list(PART.finditer(title or ""))
    if not found:
        return None
    got, within = found[-1], None
    if got.group(1) and not got.group(1).lower().startswith("t"):
        before = [m for m in found[:-1] if m.group(1) and m.group(1).lower().startswith("t")]
        within = roman(before[-1].group(2)) if before else None
    if got.group(1):
        kind = "titulo" if got.group(1).lower().startswith("t") else "capitulo"
        return kind, roman(got.group(2)), within
    return "articulo", int(got.group(3)), None


REVISION = re.compile(r"(?i)siguiente\s+proyecto\s+de\s+ley\s+que\s+pas[oó]\s+en\s+revisi[oó]n")
NEW_BILL = re.compile(r"PROYECTO\s*DE\s*LEY")
SIGN_OFF = re.compile(r"(?i)\bSaludo\s+a\s+(?:la\s+se[ñn]ora\s+presidente|el\s+se[ñn]or\s+presidente|usted)")


def bill_text(text):
    """The dictamen's bill: from its "PROYECTO DE LEY" to a minority
    dictamen, the grounds or an annex; None when it is not there.

    A dictamen on a bill come from the Deputies (OD-78/2024, 16 December
    2026) prints the Chamber's note "el siguiente proyecto de ley que pasó
    en revisión" with the text voted, then senators' own bills: that text is
    read, to the note's sign-off or the next bill. An OCR'd text layer may
    run the words together ("PROYECTODELEY")."""
    t = RUNNING.sub(" ", " ".join((text or "").split()))
    rev = REVISION.search(t)
    if rev:
        start = rev.start()
        ends = [m.start() for m in (END.search(t, rev.end()), NEW_BILL.search(t, rev.end()),
                                    SIGN_OFF.search(t, rev.end())) if m]
        return t[start:min(ends) if ends else len(t)]
    m = NEW_BILL.search(t)
    if m is None:
        return None
    start = m.start()
    end = END.search(t, start + 15)
    return t[start:end.start() if end else len(t)]


_HEAD = {
    # 'TÍTULO II' in the Senate's dictámenes, 'Capítulo I' in the Deputies'
    # text in revision (OD-705/2025): a capital first letter, never a
    # reference in running text ('el capítulo II de la ley')
    "titulo": re.compile(r"\bT(?i:[ÍI]TULO)\s+([IVXLC]+|\d+)\b(?!\s+(?:de|del|bis)\b)"),
    "capitulo": re.compile(r"\bC(?i:AP[ÍI]TULO)\s+([IVXLC]+|\d+)\b(?!\s+(?:de|del|bis)\b)"),
    # OCR reads the degree sign as %, *, ? or o ("Artículo 1%-", OD-78/2024)
    "articulo": re.compile(r"(?i)\bART[ÍI]CULO\s+(\d+)\s*[°º%*?o]?\s*(?:bis\s*)?[-–.:]"),
}


def _upper(m):
    """True for a heading printed in capitals ("TÍTULO", "CAPÍTULO")."""
    word = m.group(0).split()[0]
    return word == word.upper()


def find_part(bill, kind, number, within=None):
    """(text of the part, None) or (None, reason). `within`: the title a
    chapter sits in ("Título I, capítulo VI"), read first."""
    if within is not None:
        section, why = find_part(bill, "titulo", within)
        if section is None:
            return None, why
        bill = section
    heads = [m for m in _HEAD[kind].finditer(bill)]
    hits = [m for m in heads if roman(m.group(1)) == number]
    if not hits:
        return None, "{0} {1} not in the dictamen's text".format(kind, number)
    if len(hits) > 1 and sum(1 for h in hits if _upper(h)) == 1:
        # the bill's own heading is in capitals ("TÍTULO VII"); its text
        # refers to parts in mixed case ("el Título VII - Régimen...", OD-699/2025)
        hits = [h for h in hits if _upper(h)]
    if len(hits) > 1:
        return None, "{0} {1} appears {2} times in the dictamen (quoted laws): not guessed".format(
            kind, number, len(hits))
    m = hits[0]
    if kind != "articulo" and _upper(m):
        heads = [h for h in heads if _upper(h)]     # mixed-case ones are references
    if kind == "articulo":
        # To the bill's next article (the first "ARTÍCULO number + 1" after
        # this one), so the text an article substitutes or adds, quoted with
        # its own "ARTÍCULO n", stays with it; else to the next heading.
        after = [h for h in heads if h.start() > m.start()]
        follow = [h for h in after if roman(h.group(1)) == number + 1]
        nxt = follow[0] if follow else (after[0] if after else None)
    else:
        same = [h for h in heads if h.start() > m.start()]
        nxt = same[0] if same else None
        if kind == "capitulo":
            ts = [t for t in _HEAD["titulo"].finditer(bill, m.end()) if _upper(t) or not _upper(m)]
            t = ts[0] if ts else None
            if t and (nxt is None or t.start() < nxt.start()):
                nxt = t
    return bill[m.start():nxt.start() if nxt else len(bill)].strip(), None


class ArgentinaReader(amendtext.Reader):
    cc, table, key_col = "ar", "ar_divisions", "division_key"
    version = "ar-5"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._ods = {}

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            import os
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            spec = importlib.util.spec_from_file_location(
                "ar_rollcalls_for_amendtext", os.path.join(root, "tools", "ar_rollcalls.py"))
            arr = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(arr)
            self._tax = (arr.load_terms(), arr.empty_watchlist(), arr.match_text)
        return self._tax

    def candidates(self, conn):
        out = []
        for key, date, title, orders, areas in conn.execute(
                "SELECT division_key, date, title, orders, areas FROM ar_divisions "
                "WHERE chamber='senado' ORDER BY date DESC, division_key DESC"):
            part = part_of(title)
            if not part:
                continue
            try:
                ods = json.loads(orders or "[]")
            except ValueError:
                ods = []
            out.append({"key": key, "date": date, "title": (title or "")[:200], "areas": areas,
                        "orders": ods, "part": part})
        return out

    def refs(self, row):
        kind, number, within = row["part"]
        return list(row.get("orders") or []) + [
            ("titulo {0}, ".format(within) if within else "") + "{0} {1}".format(kind, number)]

    def _od(self, ref):
        if ref in self._ods:
            return self._ods[ref]
        m = re.match(r"^OD-(\d+)/(\d{4})$", ref)
        if not m:
            raise ValueError("not an Orden del Día reference: {0}".format(ref))
        page = self.client.get_text(OD_PAGE.format(m.group(2), m.group(1)), FEED,
                                    "od-page-{0}-{1}".format(m.group(2), m.group(1)))
        docs = od_documents(page)
        if not docs or sum(1 for kind, _p, _i in docs if kind == "N") != 1:
            raise ValueError("{0}: {1} document link(s) on its page, not one Orden plus annexes".format(
                ref, len(docs)))
        url, texts = None, []
        for kind, path, ident in docs:                  # the Orden itself first, then its annexes
            data = self.client.get_bytes(SENADO + path, FEED, "od-{0}".format(ident), archive=False)
            if not data or data[:5] != b"%PDF-":
                raise ValueError("{0}: document {1} is not a PDF".format(ref, ident))
            if kind == "N":
                url = SENADO + path
            texts.append(pdf_text(data))
            if not bill_text(texts[-1]):
                scanned = ocr_text(data)
                if scanned:
                    texts[-1] = scanned
        self._ods[ref] = (url, "\n".join(texts))
        return self._ods[ref]

    def fetch(self, row, refs):
        if len(row.get("orders") or []) != 1:
            return amendtext.unreadable(refs, "the acta names {0} Orden(es) del Día, not one".format(
                len(row.get("orders") or [])))
        ref = row["orders"][0]
        try:
            url, text = self._od(ref)
        except Exception as exc:                        # noqa: BLE001
            return amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
        bill = bill_text(text)
        if not bill:
            return amendtext.unreadable(refs, "{0}: no dictamen text to read (a scanned Orden del Día, "
                                              "or no 'PROYECTO DE LEY')".format(ref))
        kind, number, within = row["part"]
        part, why = find_part(bill, kind, number, within)
        if not part:
            return amendtext.unreadable(refs, "{0}: {1}".format(ref, why))
        where = ("título {0}, ".format(within) if within else "") + "{0} {1}".format(kind, number)
        label = "{0} of the dictamen in {1}".format(where, ref)
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
            label, kind, "{0}#{1}".format(ref, where.replace(" ", "-")), url, part, part)])

    def apply(self, conn, row, result):
        changed = amendtext.apply_columns(conn, "ar_divisions", "division_key", row["key"], result)
        return amendtext.apply_columns(conn, "ar_divisions", "division_key", row["key"], result,
                                       areas_col="own_areas", terms_col=None, tier_col=None) or changed


OD_ROW = re.compile(r"\((N|A)\)(?:(?!\([NA]\)).){0,8000}?href=\"(/parlamentario/parlamentaria/(\d+)/downloadOrdenDia)\"",
                    re.S)


def od_documents(page):
    """[(kind, path, id)] of an Orden del Día's page: 'N' the Orden itself
    (NORMAL), 'A' an annex (ANEXO, the bill's text when the Orden prints
    only the dictamen), the Orden first."""
    got = [(m.group(1), m.group(2), m.group(3)) for m in OD_ROW.finditer(page or "")]
    return sorted(dict(((p, (k, p, i)) for k, p, i in got)).values(), key=lambda d: d[0] != "N")


def pdf_text(data):
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    return "\n".join(p.extract_text() or "" for p in reader.pages)


def ocr_text(data, run=None):
    """The document's text with each image-only page read by OCR (Spanish),
    or None when OCR is unavailable or added nothing."""
    import logging
    import pypdf
    from src import ocr
    kw = {"run": run} if run else {}
    if not ocr.available("spa", **kw):
        return None
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    layer = [p.extract_text() or "" for p in pypdf.PdfReader(io.BytesIO(data)).pages]
    if all(t.strip() for t in layer):
        return None
    scanned = dict(ocr.pdf_text(data, "spa", **kw) or [])
    if not scanned:
        return None
    pages = [t if t.strip() else (scanned.get(n) or "") for n, t in enumerate(layer, 1)]
    return "\n".join(pages)


def make_reader(client):
    return ArgentinaReader(client)
