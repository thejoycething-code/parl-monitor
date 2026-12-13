"""The Camera's questions as its sitting records print them (13 December 2026).

dati.camera.it's SPARQL, which tools/it_chamber.py asks, has answered 503 to
everything since 6 December 2026. The same questions are printed in "Allegato
B" of the sitting each was announced at, one HTML page a sitting on
documenti.camera.it (robots.txt allows it; aic.camera.it, the question search,
disallows everything and is never asked):

    /leg19/resoconti/assemblea/html/sed0740/allegato_b.htm

Pure reading: tools/it_allegato_b.py fetches and stores. A question has its
official number ('4-09554', stored '19/4/09554' as the SPARQL's is), its
kind from the heading above it, its signatories, the ministers asked and the
whole text. Not given: the signatory's group. A later section of some pages
prints the written answers received, under the question's number.

Two layouts: to mid-2012 a question is paragraphs after <p id="n4-06551">;
since, a <div id="si.4-09554">. Both close with the number in brackets, an
interpellation's signatories after it.
"""

from __future__ import annotations

import html
import re

URL = "https://documenti.camera.it/leg{0}/resoconti/assemblea/html/sed{1:04d}/allegato_b.htm"
MONTHS = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
          "settembre", "ottobre", "novembre", "dicembre")

# Numbers 2 to 5 are the sindacato ispettivo; 1, 6, 7, 8 and 9 are motions,
# resolutions and orders of the day.
KIND_OF = {"2": ("interpellation", "Interpellanza"), "3": ("oral", "Interrogazione a risposta orale"),
           "4": ("written", "Interrogazione a risposta scritta"),
           "5": ("oral", "Interrogazione a risposta in commissione")}
_START = re.compile(r'<(?:div|p)\b[^>]*\bid="(?:si\.|n)([1-9]-\d{5})"[^>]*>')
_HEADING = re.compile(r'<p[^>]*>\s*<em>\s*((?:Interrogazion|Interpellanz|Mozion|Risoluzion)[^<]{0,80}?)\s*:?\s*</em>')
_SECTION = re.compile(r'<div id="(\w+)" class="sezione"')
_DATE = re.compile(r"(?i)Seduta\s+(?:n\.\s*\d+\s+)?d[ie]\w*\s+[^\d<]{0,40}?(\d{1,2})\s*[°º]?\s+([a-z]+)\s+(\d{4})")
_LINK = re.compile(r'title="Vai alla scheda personale: ([^"]+)"')
_TO = re.compile(r"^(?P<who>.{1,3000}?)\.?\s*[—–-]\s*(?P<to>(?:Al|Ai|Alla|Alle|Agli|All['’])\s?\b.{0,900}?)"
                 r"\s*\.?\s*[—–-]+\s+(?P<rest>(?:Per\s(?:sapere|conoscere)|Per\s).*)$", re.S)
_ASK = re.compile(r"(?i)\b(?:interpellare|interrogare)\s+(?P<to>.{3,900}?),?\s+per\s+(?:sapere|conoscere)")


def words(markup):
    text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</p>|</div>", " ", markup)))
    return " ".join(text.split())


def sitting_date(page):
    """The ISO date the page's heading prints, or None. Early pages glue the
    weekday to the day ("mercoledì 8")."""
    hit = _DATE.search(html.unescape(page[:8000]))
    if hit and hit.group(2).lower() in MONTHS:
        return "{0}-{1:02d}-{2:02d}".format(hit.group(3), MONTHS.index(hit.group(2).lower()) + 1,
                                            int(hit.group(1)))
    return None


def _label(heading, number):
    """('oral', 'Interrogazione a risposta orale') from the heading above."""
    kind, label = KIND_OF[number[0]]
    h = re.sub(r"\s*\(.*$", "", words(heading or "")).strip(" :")
    h = h.replace("Interrogazioni", "Interrogazione").replace("Interpellanze", "Interpellanza")
    h = h.replace("urgenti", "urgente").replace("Commissione", "commissione")
    return kind, h if h.startswith(label.split()[0]) else label


def _name(link):
    """'ZOFFILI Eugenio' -> 'ZOFFILI EUGENIO', as the SPARQL prints it."""
    return " ".join(html.unescape(link).split()).upper()


def question(number, heading, markup):
    """One question's fields, from the markup of its block."""
    kind, label = _label(heading, number)
    text = words(markup)
    close = "({0})".format(number)
    body, _, signed = text.partition(close)
    body = body.strip()
    links = [_name(n) for n in _LINK.findall(markup)]
    to = None
    hit = _TO.match(body)
    if hit:
        who, to, body = hit.group("who"), hit.group("to"), hit.group("rest").strip()
        # Deputies named in the text are linked too: only those before the dash sign.
        head = re.split(r"</a>\s*\.?\s*(?:</\w+>\s*)*[—–-]", markup, maxsplit=1)[0]
        links = [_name(n) for n in _LINK.findall(head)]
    else:
        ask = _ASK.search(body[:1500])
        to = ask.group("to") if ask else None
        who = signed.strip(" .«»")
        tail = markup.split(close, 1)[1] if close in markup else ""
        links = [_name(n) for n in _LINK.findall(tail)]
    printed = [p for p in (x.strip(" .") for x in re.split(r",\s*|\s+ed?\s+(?=[A-ZÀ-Ý])", who)) if p]
    names = links or [p.upper() for p in printed]
    to = re.sub(r"^(?:Al|Ai|Alla|Alle|Agli|All['’]|il|la|lo|i|gli|le|l['’])\s*", "", (to or "").strip(" .,"))
    return {"number": number, "kind": kind, "label": label, "text": body,
            "asker": (names[0] + (" and {0} other(s)".format(len(names) - 1) if len(names) > 1 else ""))
            if names else None,
            "addressee": (to[:1].upper() + to[1:]) or None}


def read(page):
    """(ISO date, [questions], [numbers answered in writing]). A number printed
    twice keeps its first text."""
    marks = [(m.start(), "section", m.group(1)) for m in _SECTION.finditer(page)]
    marks += [(m.start(), "heading", m.group(1)) for m in _HEADING.finditer(page)]
    marks += [(m.start(), "item", m.group(1)) for m in _START.finditer(page)]
    marks.sort()
    section = heading = None
    out, answered = {}, []
    for at, (pos, what, value) in enumerate(marks):
        end = marks[at + 1][0] if at + 1 < len(marks) else len(page)
        if what == "section":
            section, heading = value, None
        elif what == "heading":
            heading = value
        elif value[0] in KIND_OF:
            if section == "risposteScritte":
                answered.append(value)
            elif section != "comunicazioni" and value not in out:
                out[value] = question(value, heading, page[pos:end])
    return sitting_date(page), list(out.values()), sorted(set(answered))
