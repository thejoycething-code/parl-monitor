"""Venezuela's Supreme Tribunal: the Sala Constitucional's rulings as the
Wayback Machine holds them (tools/ve_rulings.py; 14 December 2026).

WHY THE ARCHIVE. tsj.gob.ve and historico.tsj.gob.ve time out from the UK and
from GitHub, and no Tor exit is in Venezuela (docs/venezuela-scope.md,
docs/geo-routes.md). web.archive.org holds about 3,000 of the Chamber's
rulings of 2000 to 2026 at historico.tsj.gob.ve/decisiones/scon/<month>/,
some 730 of them since 2021. It is a part, never all: the archive keeps what
it happened to capture, so nothing here may be counted as the Court's output.

THE FILE NAME says what the ruling is: 206827-0001-11118-2018-17-1219.HTML is
ruling 1 of 11 January 2018 (day, month, year without zeros; the folder gives
the month) in case 17-1219. Until 2012 the name has no serial
(1526-161112-2012-12-0246.html); until about 2008 no year either
(01-200105-03-1254.HTM).

WHAT IS CLASSIFIED: the opening, which says who asked for what against what,
and the operative words, never the reasoning (src/courts.py: a judgment cites
every precedent it leans on). The Court gives no headings and no summary.
Identity-card, bar and company-register numbers are taken out of what is
kept: the parties are often private people.
"""

from __future__ import annotations

import gzip
import html
import re
import urllib.parse

MONTHS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")
HOST = "historico.tsj.gob.ve"
FOLDER = HOST + "/decisiones/scon/{0}/"
OPENING_CHARS, DECISION_CHARS = 2200, 600

NAMED = re.compile(r"^(?:\d{5,7}-)?0*(?P<n>\d{1,4})-(?P<d>\d{4,8})-(?P<y>(?:19|20)\d\d)-(?:20(?=\d\d-))?(?P<c>\d\d-\w{1,6})\b")
OLD = re.compile(r"^0*(?P<n>\d{1,4})-(?P<d>\d{6})-(?P<c>\d\d-\w{1,6})\b")
# how an opening starts, after the judge's name and the case number
OPENS = re.compile(r"\b(?:El (?:d[ií]a )?\d|El \w+ \(\d|En fecha|Mediante|Consta|Por (?:escrito|oficio|auto)|Adjunto|Anexo|"
                   r"Con (?:oficio|fecha)|Se recibi|Fue recibid|Visto|En (?:el|la) )")
DECISION = re.compile(r"D\s?E\s?C\s?I\s?S\s?I\s?[ÓO]\s?N\b")
LAW = re.compile(r"autoridad de la ley\W{0,4}", re.I)
DECLARES = re.compile(r"\b(?:declara|decide|decreta)\b", re.I)
NUMBERS = re.compile(r"(?:,?\s*(?:venezolan[oa]s?|mayor(?:es)? de edad)\b)?,?\s*(?:y\s+)?(?:titular(?:es)?\s+de\s+)?"
                     r"(?:con\s+)?(?:la|las)?\s*c[ée]dulas?\s+de\s+identidad\s*(?:personal(?:es)?)?[^A-Za-z\d]{0,6}"
                     r"(?:n\s?\.?\s?os?\b\s?\.?\s*:?\s*|n[^\s\d]{0,8}\s*)?(?:[VE]\s?[-.]{0,3}\s?)?\d[\d.]*"
                     r"(?:(?:\s*,\s*|\s+y\s+)(?:[VE]\s?[-.]?\s?)?\d[\d.]{5,})*(?:,?\s*respectivamente)?", re.I)
BAR = re.compile(r",?\s*(?:e\s+)?(?:inscrit[oa]s?|con\s+inscripci[oó]n)\s+en\s+el\s+(?:Instituto\s+(?:de\s+)?Previsi[oó]n\s+Social\s+"
                 r"del\s+Abogado|I\.?P\.?S\.?A\.?|INPREABOGADO)[^\d]{0,40}\d[\d.]*(?:(?:\s*,\s*|\s+y\s+)\d[\d.]{2,})*"
                 r"(?:,?\s*respectivamente)?", re.I)


def facts(url):
    """{'number', 'date', 'case_no', 'year'} from a ruling's address, or None (a picture, an index, another name)."""
    path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
    bits = path.rsplit("/", 2)
    m = re.match(r"(.+)\.html?$", bits[-1].strip(), re.I)
    month = MONTHS.index(bits[-2].lower()) + 1 if len(bits) > 2 and bits[-2].lower() in MONTHS else None
    if not m or not month:
        return None
    got = NAMED.match(m.group(1).strip()) or OLD.match(m.group(1).strip())
    if not got:
        return None
    digits, year = got.group("d"), got.groupdict().get("y")
    year = int(year) if year else 2000 + int(digits[-2:])
    for tail in ("%02d%04d" % (month, year), "%02d%02d" % (month, year % 100), "%d%04d" % (month, year),
                 "%d%02d" % (month, year % 100)):
        day = digits[:-len(tail)] if digits.endswith(tail) else ""
        if day and 1 <= int(day) <= 31:
            return {"number": int(got.group("n")), "year": year, "case_no": got.group("c"),
                    "date": "%04d-%02d-%02d" % (year, month, int(day))}
    return None


def key_of(f):
    return "ve:scon:%d/%04d" % (f["year"], f["number"])


def decode(raw):
    """windows-1252 nearly always; the few utf-8 pages say so; a handful of 2012 are in the Mac's alphabet;
    some captures are kept gzipped."""
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    if re.search(rb"charset=\W?utf-?8", raw[:4096], re.I):
        return raw.decode("utf-8", "replace")
    if re.search(rb"charset=\W?macintosh|charset=\W?x-mac", raw[:4096], re.I) or raw.count(b"\x97n ") > 5 * (raw.count(b"\xf3n ") + 1):
        return raw.decode("mac_roman", "replace")
    return raw.decode("cp1252", "replace")


def plain(page):
    page = re.sub(r"(?s)<!--.*?-->|<(script|style|title|head)\b.*?</\1>", " ", page, flags=re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).replace("\xa0", " ").split())


def without_numbers(text):
    text = BAR.sub("", NUMBERS.sub("", text))
    return re.sub(r"\s+([,.;])", r"\1", re.sub(r"\(\s*\)", "", text)).strip()


def read(raw):
    """{'opening', 'decision', 'judge'} of a ruling's page, or None when it is no ruling."""
    text = plain(decode(raw))
    start = re.search(r"Ponente\s*:?\s*", text[:1500], re.I)
    if len(text) < 600 or not start and "sala constitucional" not in text.lower():
        return None
    judge, body = "", text[start.end():] if start else text
    m = OPENS.search(body[:260])
    if m:
        head, body = body[:m.start()], body[m.start():]
        head = re.split(r"\bExp(?:ediente)?\b|\bCaracas\b|\d", head)[0].strip(" .,;:-")
        judge = head if start and 2 <= len(head.split()) <= 7 else ""
    marks = [k.start() for k in DECISION.finditer(text)]
    decision = ""
    if marks:
        decision = text[marks[-1]:]
        law, says = list(LAW.finditer(decision[:900])), DECLARES.search(decision[:900])
        decision = decision[law[-1].end() if law else says.start() if says else 0:]
        decision = re.split(r"\b(?:Publ[ií]quese|Reg[ií]strese|Dada,? (?:firmada|en))\b", decision)[0]
    cut = min([k for k in marks if k > 300] + [OPENING_CHARS * 2])
    return {"opening": without_numbers(body[:min(cut, OPENING_CHARS * 2)])[:OPENING_CHARS],
            "decision": without_numbers(decision)[:DECISION_CHARS], "judge": judge}
