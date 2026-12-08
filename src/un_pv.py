"""Who spoke for whom at a UN meeting, from its verbatim record (PV), read since Chris's decisions to ignore
robots.txt (7 December 2026) and "Wire the UN" (8 December 2026).

  * the symbol: a Security Council meeting is S/PV.<number> ("Maritime security - Security Council, 10282nd
    meeting" on UN Web TV), a General Assembly plenary A/<session>/PV.<number> ("... 45th plenary meeting");
    the Human Rights Council keeps summary records, not verbatim ones, and is left out;
  * the record: docs.un.org/en/<symbol>?direct=true -> documents.un.org/api/symbol/access -> the PDF (the
    provisional record of a Security Council meeting is out within about a week; a General Assembly one
    later); a symbol not yet issued redirects to documents.un.org/error;
  * the speakers: each turn opens "Mr. Fu Cong (China) (spoke in Chinese):" and the cover lists the members
    with their representatives ("China .... Mr. Fu Cong").

The chair gives the floor to "the representative of China", seldom by name: the record turns a person asked
for into the country to listen for, and a country into the person who spoke for it.
Measured 7 and 8 December 2026 (tests/fixtures/un_pv/).
"""

from __future__ import annotations

import re
import unicodedata

DOC = "https://docs.un.org/en/{0}?direct=true"
TURN = re.compile(r"^\s*((?:Mr|Ms|Mrs|Miss|Dame|Sir|Dr|Archbishop|Monsignor|Prince|Princess|Sheikh|Sheikha|"
                  r"King|Queen|Lord|Lady)\.?\s+[^:()\n]{2,80}?)\s*\(([^()\n]{3,80})\)\s*(?:\(\s*spoke in [^)]*\))?\s*:",
                  re.M)


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z ]+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).split()


def ga_session(day):
    """The General Assembly's session in being on `day`: the 81st from September 2026."""
    return day.year - 1945 if day.month >= 9 else day.year - 1946


def symbol(body, meeting_title, day):
    """The PV symbol of a UN Web TV meeting, or None (the HRC, or a title without its meeting number)."""
    t = meeting_title or ""
    if body == "sc":
        m = re.search(r"\b(\d{4,5})(?:st|nd|rd|th)\s+meeting\b", t, re.I)
        return "S/PV.%s" % m.group(1) if m else None
    if body == "ga":
        m = re.search(r"\b(\d{1,3})(?:st|nd|rd|th)\s+plenary\s+meeting\b", t, re.I)
        return "A/%d/PV.%s" % (ga_session(day), m.group(1)) if m else None
    return None


def _get(url):
    import urllib.request
    from src.es_video import user_agent
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": user_agent()}), timeout=90) as r:
        return r.read()


def text(sym, get=_get):
    """The record's text, or "" when it is not issued yet."""
    import io
    import pypdf
    raw = get(DOC.format(sym))
    if raw[:5] != b"%PDF-":
        return ""
    return "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(io.BytesIO(raw)).pages)


def speakers(record):
    """[(person as printed, country or body as printed)] in the order they spoke, each once."""
    out, seen = [], set()
    for m in TURN.finditer(record or ""):
        person = " ".join(m.group(1).split())
        where = " ".join(m.group(2).split())
        if (person, where) not in seen:
            seen.add((person, where))
            out.append((person, where))
    return out


TITLE_WORDS = {"mr", "ms", "mrs", "miss", "dame", "sir", "dr", "archbishop", "monsignor", "prince", "princess",
               "sheikh", "sheikha", "king", "queen", "lord", "lady"}


def country_of(record, name):
    """The country (or body) the asked person spoke for, when the record names one person by their surname."""
    want = [w for w in fold(name) if w not in TITLE_WORDS]
    if not want:
        return None
    got = {where for person, where in speakers(record)
           if set(want[-1:]) <= set(fold(person)) and (len(want) == 1 or set(want) & set(fold(person)) == set(want)
                                                        or set(fold(person)) - TITLE_WORDS <= set(want))}
    return got.pop() if len(got) == 1 else None


def person_for(record, country):
    """{"name", "title"} of whoever spoke for `country` ("the United Kingdom", "China"), or None."""
    want = [w for w in fold(country) if w not in ("the", "of")]
    for person, where in speakers(record):
        have = [w for w in fold(where) if w not in ("the", "of")]
        if have and (have == want or (len(want) >= 1 and set(want) <= set(have) and len(have) - len(want) <= 3)):
            bare = re.sub(r"^(Mr|Ms|Mrs|Miss|Dr)\.?\s+", "", person)
            return {"name": bare, "title": "Representative, %s" % where}
    return None
