"""Colombia's Constitutional Court: every ruling, by the Court's own subject
headings (tools/co_rulings.py; 13 December 2026).

THE LIST. datos.gov.co `v2k4-2t8s`, "Sentencias proferidas por la Corte
Constitucional" (attribution: Corte Constitucional), Socrata, keyless: one row
a ruling since 1992 with its number, date, type (C: a law's
constitutionality; T: a tutela; SU: a unified tutela) and chamber; 11,930 since
2010, the newest of 30 October 2026 when asked on 13 December. It carries no
subject.

THE SUBJECT is at the top of the ruling's page on the Court's Relatoría
(/relatoria/2026/T-356-26.htm, which its robots.txt allows by name): the
Relatoría's headings, each a paragraph that opens with a descriptor in
capitals and ends in what was said of it ("DERECHO A LA CONSULTA PREVIA E
IDENTIDAD CULTURAL -Vulneración por cuanto se omitió el trámite ..."),
before the line that opens the ruling itself. Some are followed by a passage
quoted from the ruling. ONLY THE HEADINGS are read: a judgment cites every
precedent it leans on (src/courts.py), and so do the quoted passages.

A page is 0.1 to 5 MB and the headings are in its first 256 KB, so that is all
that is asked for (a Range request; the host answers 206).
"""

from __future__ import annotations

import html
import re

RELATORIA = "https://www.corteconstitucional.gov.co/relatoria/"
FIRST_BYTES = 262144
TYPES = {"C": "constitutionality of a law", "T": "tutela", "SU": "unified tutela"}
# The line that opens the ruling, after the headings.
OPENS = re.compile(r"^(REP[UÚ]BLICA DE COLOMBIA|CORTE CONSTITUCIONAL\b(?!.*-)|REFERENCIA\b|REF\s*[.:]|"
                   r"EXPEDIENTES?\b|MAGISTRAD[OA]S?\b|SALA (PLENA|\w+ DE REVISI[OÓ]N)\b|BOGOT[AÁ]\b|"
                   r"SENTENCIA\s+(C|T|SU)\s*-?\s*\d+[A-Z]?\s*(/|DE)\s*\d+\s*\W*$)", re.I)
DESCRIPTOR = re.compile(r"^[^a-záéíóúñü]{8,}")


def url_of(number):
    """'T-356/26' -> its page; 'SU-313/26' -> SU313-26.htm. None when the
    number has another shape."""
    m = re.fullmatch(r"(C|T|SU)-(\d{1,4}[A-Z]?)/(\d{2})", (number or "").strip().upper())
    if not m:
        return None
    kind, n, yy = m.groups()
    year = (1900 if int(yy) > 90 else 2000) + int(yy)
    return "{0}{1}/{2}{3}{4}-{5}.htm".format(RELATORIA, year, kind, "" if kind == "SU" else "-", n, yy)


def missing(raw):
    """The site's empty application shell (8,607 bytes, HTTP 200 or 206): what
    it answers when it holds no page at the address. The newest rulings on the
    list had no text yet on 13 December 2026 (C-353/26, C-340/26)."""
    return len(raw) < 20000 and b'<base href="/">' in raw[:2000]


def decode(raw):
    """The page as text: Word's filtered HTML says windows-1252, a few utf-8."""
    if re.search(rb"charset=\W?utf-?8", raw[:4096], re.I):
        return raw.decode("utf-8", "replace")
    return raw.decode("cp1252", "replace")


def paragraphs(text):
    """The page's paragraphs as plain lines, the style sheet left out."""
    body = re.search(r"<body[^>]*>(.*)", text, re.I | re.S)
    text = body.group(1) if body else text
    text = re.sub(r"<(style|script)\b.*?</\1>", " ", text, flags=re.I | re.S)
    for part in re.split(r"</?(?:p|h\d|div|tr|li)\b[^>]*>", text, flags=re.I):
        line = html.unescape(re.sub(r"<[^>]*>", "", part)).replace("\xa0", " ")
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            yield line


def headings(text):
    """(the Relatoría's headings, whether the ruling's own opening was met).
    No opening met means the part read ended inside the headings."""
    out = []
    for line in paragraphs(text):
        if OPENS.match(line):
            if out:
                return out, True
            continue            # '...Sentencia T-356/26' printed above the headings
        m = DESCRIPTOR.match(line)
        if re.match(r"TEMAS\W+SUBTEMAS\W*$", line, re.I):
            continue
        if m and len(re.findall(r"[A-ZÁÉÍÓÚÑÜ]", m.group(0))) >= 6 and line not in out:
            out.append(line)
    return out, False
