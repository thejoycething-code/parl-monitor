"""The Camera's own bill texts, 16th legislature (26 December 2026).

For the end-of-life (DAT) votes whose Senate text is in no print we read
(164 Camera votes on C.2350, 78 Senate votes on 16/S.24), the Camera prints
the text as HTML on documenti.camera.it (robots.txt allows it; read through
the guarded client). docs/api-notes.md, "Camera, 16th legislature", has the
addresses and how to find a print's codice.

Two layouts:

  * a single text (C.2350 as the Senate passed it): "Art. N." centred, the
    heading in italics "(Tutela della vita e della salute).", then paragraphs;
  * a committee text (C.2350-...-A): a two-column table, one row per
    paragraph, the Senate's text on the left and the committee's on the right.
    The committee's cell reads "identica;" / "Identico." where it keeps the
    Senate's words; there the Senate's cell stands in.

Parsing only: no network, no store. tools/it_camera_texts.py (to come) reads
the prints and links the votes.
"""

from __future__ import annotations

import html as _html
import re

TEXT_CHARS = 6000

_ART = re.compile(r"\bArt\.\s*(\d{1,3}(?:-\s?(?:bis|ter|quater|quinquies|sexies))?)\.\s*"
                  r"(?:\(\s*([^)]{3,200}?)\s*\)\.?\s*)?")
_SAME = re.compile(r"^\s*(?:[a-z]\)\s*|\d+\.\s*)?identic[aoi]\s*[.;:]?\s*$", re.I)


def plain(fragment):
    """Text of an HTML fragment: tags out, entities decoded, spaces folded."""
    t = re.sub(r"<[^>]+>", " ", str(fragment or ""))
    return " ".join(_html.unescape(t).replace("\xa0", " ").split())


def _norm(num):
    return re.sub(r"\s+", "", num).lower()


def split_articles(text):
    """[(article, heading, body)] of a text in which each article opens with
    "Art. N. (heading)."; an article printed twice keeps its longer body."""
    heads = list(_ART.finditer(text))
    best, order = {}, []
    for n, m in enumerate(heads):
        end = heads[n + 1].start() if n + 1 < len(heads) else len(text)
        num = _norm(m.group(1))
        body = text[m.end():end].strip()
        if num not in order:
            order.append(num)
        if len(body) >= len(best.get(num, (None, ""))[1]):
            best[num] = ((m.group(2) or "").strip() or None, body)
    return [(num, best[num][0], best[num][1][:TEXT_CHARS]) for num in order if best[num][1]]


def parse_single(raw):
    """Articles of a one-column Camera print."""
    t = raw.decode("utf-8", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw or "")
    p = plain(t)
    i = p.find("Art. 1.")
    return split_articles(p[i:]) if i >= 0 else []


def columns(raw):
    """(left, right) texts of a two-column print's table rows; a right cell
    that only says "identica" takes the left cell's words."""
    t = raw.decode("utf-8", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw or "")
    left, right = [], []
    for row in re.split(r"<TR\b[^>]*>", t, flags=re.I)[1:]:
        cells = re.split(r"<TD\b[^>]*>", row, flags=re.I)[1:]
        if len(cells) != 2:
            continue
        a, b = plain(cells[0]), plain(cells[1])
        if _SAME.match(b):
            b = a
        left.append(a)
        right.append(b)
    return " ".join(x for x in left if x), " ".join(x for x in right if x)


def parse_committee(raw):
    """(senate_articles, committee_articles) of a two-column committee print."""
    left, right = columns(raw)
    cut = lambda s: s[s.find("Art. 1."):] if "Art. 1." in s else ""     # noqa: E731
    return split_articles(cut(left)), split_articles(cut(right))
