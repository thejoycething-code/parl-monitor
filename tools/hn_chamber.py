#!/usr/bin/env python3
"""Honduras: what was said in the Congreso Nacional's plenary, from its minutes
of 2011 to 2018.

    python3 tools/hn_chamber.py --only speeches --since 2018-01-01 --until 2018-12-31
    python3 tools/hn_chamber.py --reclassify

Built 13 December 2026 (Chris: "keep going in every thread closing gaps"), on
the shared chamber layer (src/chamber_store.py).

THE SOURCE. The Congreso publishes no record of debate itself and the national
transparency portal, where it files its actas, refuses us with a bot check. The
free-expression committee C-Libre (clibrehonduras.com) had asked for them and
put them on its own open site: 402 actas, 2011 to 2021, one page a year
('/2022/03/15/actas-2018/'), each a PDF with its text. robots.txt allows them.

The actas of 2011 to 2018 ('G-') set each contribution down in full:
    El Honorable Diputado Jorge Luis Cálix Espinal expresó: En el 2013 ...
Those of 2019 to 2021 ('E-', extracts) only say what was moved and approved:
they are read, and hold next to nothing. The history backfill reads those
years; the weekly only asks the site whether a later year has been put up.

The chair and the secretaries are never stored. No member's vote is printed
('A votación. APROBADA').

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "hn"
FEED = "hn-chamber"
READER = "hn-1"
HOST = "clibrehonduras.com"
BASE = "https://clibrehonduras.com"
LIST = BASE + "/wp-json/wp/v2/posts?categories=88&per_page=100&_fields=slug,link"     # its category of actas
LAST = 2021                    # the last year up on 13 December 2026
TIMEOUT = 300
CHAMBER = "Congreso Nacional"


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, 2.0)


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


def listed(page, year):
    """[{'id': 'G-10-2018', 'title': 'Acta 10', 'url'}] of a year's page."""
    out = {}
    for href, text in re.findall(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', page, re.S | re.I):
        url = urllib.parse.urljoin(BASE + "/", html.unescape(href)).replace("http://", "https://")
        name = url.rsplit("/", 1)[1][:-4]
        if name.endswith(str(year)):
            out.setdefault(name, {"id": name, "title": " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split()),
                                  "url": url})
    return list(out.values())


def pdf_text(raw):
    exe = shutil.which("pdftotext") or "/opt/homebrew/bin/pdftotext"
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        return subprocess.run([exe, "-raw", "-enc", "UTF-8", fh.name, "-"], check=True, capture_output=True,
                              timeout=600).stdout.decode("utf-8", "replace")


# --- the day, printed in words ---------------------------------------------------------

MONTHS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")
_UNITS = ("un", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece",
          "catorce", "quince", "dieciseis", "diecisiete", "dieciocho", "diecinueve", "veinte")
NUMBERS = {w: i for i, w in enumerate(_UNITS, 1)}
NUMBERS.update({"uno": 1, "primer": 1, "primero": 1, "treinta": 30})
NUMBERS.update({"veinti" + w: 20 + i for i, w in enumerate(_UNITS[:9], 1)})
NUMBERS["veintiuno"] = 21


def number(words):
    """'veintiuno', 'treinta y un', '21' -> int, else None."""
    words = [w for w in re.findall(r"[a-z]+|\d+", fold(words)) if w != "y"]
    if not words or len(words) > 3:
        return None
    if words[0].isdigit():
        return int(words[0])
    if any(w not in NUMBERS for w in words):
        return None
    if words[0] == "diez" and len(words) == 2:               # 'diez y ocho'
        return 10 + NUMBERS[words[1]]
    return sum(NUMBERS[w] for w in words)


_WHEN = (r"\s*,?\s+(?:del?\s+)?(?:mes\s+(?:de\s+)?)?([a-z]+)\s*,?\s+(?:del?\s+)?(?:ano\s+)?"
         r"(?:dos\s+mil\s+([a-z]+(?:\s+y\s+[a-z]+)?)|(20\d\d))")
_DAY = re.compile(r"(?:\ba(?:l|\s+los?)?|\bel(?:\s+dia)?)\s+([a-z0-9 ]{2,24}?)(?:\s+dias?)?" + _WHEN)
# An acta runs over several days: 'reanudó la sesión el día Martes 21 de Julio del año Dos Mil Quince'.
_AGAIN = re.compile(r"reanud[oó]\s+la\s+sesi[oó]n\s+(?:el|del)\s+d[ií]a\s+(?:[a-zá-ú]+,?\s+)??([a-z0-9]+(?:\s+y\s+[a-z]+)?)" + _WHEN)


def as_date(m, year):
    month = m.group(2).replace("setiembre", "septiembre")
    if month not in MONTHS:
        return None
    said = int(m.group(4)) if m.group(4) else 2000 + (number(m.group(3).split(" sien")[0]) or 0)
    try:
        return datetime.date(said if abs(said - year) <= 1 else year, MONTHS.index(month) + 1,
                             number(m.group(1)) or 0).isoformat()
    except ValueError:
        return None


def printed_date(text, year):
    """The sitting's first day, from the opening sentence; the year is the
    file's own when the words are not one of it or its neighbours."""
    for m in _DAY.finditer(" ".join(fold(text[:3000]).split())):
        got = as_date(m, year)
        if got:
            return got
    return None


# --- the minutes' text -------------------------------------------------------------------

_VERB = (r"(?:apunt[óo]|manifest[óo]|expres[óo]|enfatiz[óo]|puntualiz[óo]|extern[óo]|exterioriz[óo]|argument[óo]|"
         r"señal[óo]|indic[óo]|dijo|agreg[óo]|coment[óo])")
_NAME = r"[A-ZÁÉÍÓÚÑ][^.:;?!()]{4,110}?"
_LABEL = re.compile(r"(?:\b(?P<lead>(?:El|La|el|la)\s+)?Honorable\s+(?:Señora?\s+)?(?P<dip>Diputad?[oa]?\s+)?(?P<name>" + _NAME + r")|"
                    r"(?<=[.?!”\"] )(?:El|La)\s+(?P<guest>(?:Señora?|Comisionad[oa]|Ingenier[oa]|Abogad[oa]|Licenciad[oa]|Doctora?|"
                    r"Ministr[oa]|General|Coronel|Magistrad[oa]|Fiscal|Profesora?|Padre|Pastor|Alcalde|Alcaldesa)\s+" + _NAME
                    + r"(?:\(\w+\))?))\s*,?\s+(?:quien\s+)?(?:también\s+)?" + _VERB + r"\s?:\s*")
_CHAIR = re.compile(r"^(?:Vice\s?-?\s?)?(?:President[ea]|Secretari[oa]|Pro\s?-?\s?[Ss]ecretari[oa])\b", re.I)
_LEAD_IN = re.compile(r"(?:\s*(?:Continuando|Siguiendo|Prosiguiendo|Haciendo|Seguidamente|Acto\s+seguido|En\s+(?:el\s+)?uso|"
                      r"Con\s+la\s+palabra|A\s+continuación)[^.:]{0,120})?\s*(?:\b(?:el|la|El|La))?\s*$")
MARK = "\x01"                  # in front of a line that opens an item
_OPENS = re.compile(r"^(?:\d{1,2}\.\s?-|\d{1,2}\)|[a-zñ]\))\s*\S")
_ITEM = re.compile(MARK + r"(\d{1,2}\.\s?-|\d{1,2}\)|[a-zñ]\))\s*([^" + MARK + r"]{12,700}?)(?:[.:](?=\s|$)|(?=" + MARK + r")|$)")
_BUSINESS = re.compile(r"^(?:Dictamen|Pasó|Se\s+\w+[óo]\s|Continu|Prosigui|Proyecto|PROYECTO|Present|"
                       r"En\s+(?:primer|segundo|tercer)|(?:El|La)\s+Honorable\s.{5,120}(?:introdujo|present))")
_ABOUT = re.compile(r"(?:\b(?:el|del|los|las|la)\s+)?((?:Proyecto|PROYECTO|Decreto|LEY|Ley|CONTRATO|Contrato|CONVENIO|Convenio)\b.*)$")


def flat(text):
    """One line, without the page numbers ('- 51 -'), an item's line marked."""
    out = []
    for line in text.replace("\f", "\n").splitlines():
        line = re.sub(r"(?<=\S)\s?-\s\d{1,4}\s-$", "", line.strip())
        if line and not re.match(r"^[-–\s]*\d{1,4}[-–\s]*$", line):
            out.append((MARK if _OPENS.match(line) else "") + line)
    return " ".join(" ".join(out).split())


def business(item):
    """What an item is about: 'Proyecto de Decreto orientado a ...', or None
    for an article's own list."""
    number, words = item.group(1), item.group(2)
    if number.endswith("-"):
        return ""                                            # a new item of the sitting: nothing before the house yet
    if not _BUSINESS.match(words):
        return None
    words = re.sub(r"^.{0,60}?\bdiscusión\s+(?:en\s+(?:su\s+)?\w+(?:\s+y\s+último)?\s+debate\s+)?(?:del?|en)\s+(?:la\s+|el\s+|los\s+)?(?=[A-ZÁÉÍÓÚ])",
                   "", words)
    got = None if words[:1].isupper() and re.match(r"(?:TÍTULO|CAPÍTULO|LIBRO|SECCIÓN)\b", words) else _ABOUT.search(words)
    return (got.group(1) if got else words)[:300].strip()


def contributions(text, year=None):
    """[{'kind': member|guest|chair, 'name', 'text', 'debate', 'date'}] in order."""
    text = flat(text)
    marks = list(_LABEL.finditer(text))
    items = [(m.start(), t) for m in _ITEM.finditer(text) for t in [business(m)] if t is not None]
    plain = "".join(fold(c) if len(fold(c)) == 1 else c for c in text)            # the same length as text
    days = [(m.start(), d) for m in _AGAIN.finditer(plain) for d in [as_date(m, year or 2015)] if d]
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        end = next((s for s, _t in items if m.end() < s < end), end)      # the next business ends it
        name = (m.group("name") or m.group("guest")).strip(" ,").replace(MARK, "")
        name = re.sub(r"^.*\bDiputad[oa]\s+", "", name)                  # 'Vicepresidente y el Honorable Diputado X'
        kind = "chair" if _CHAIR.match(name) else "guest" if m.group("guest") or not m.group("dip") else "member"
        debate = next((t for s, t in reversed(items) if s < m.start()), "")
        out.append({"kind": kind, "name": name if kind == "guest" else name.split(",")[0].strip(),
                    "text": whole(text[m.end():end].replace(MARK, "").strip()), "debate": debate,
                    "date": next((d for s, d in reversed(days) if s < m.start()), None)})
    return out


def whole(said):
    """Without the minutes' own words that lead to the next speaker
    ('... En la discusión de este Artículo 4, intervino el')."""
    said = _LEAD_IN.sub("", said).strip()
    if not re.search(r"[.?!…”\"]$", said):
        cut = max(said.rfind(mark) for mark in (". ", "? ", "! "))
        if cut > 0 and len(said) - cut < 400 and re.search(
                r"\b(?:intervino|intervinieron|discusión|palabra|consideración)\b", said[cut:]):
            said = said[:cut + 1]
    return said


# --- who spoke ---------------------------------------------------------------------------

def tokens(name):
    return {t for t in re.findall(r"[a-z]+", fold(name)) if t not in ("de", "del", "la", "las", "los", "y")}


class Roster:
    """Today's members: the store holds no earlier Congress. A member of 2011 to
    2018 who sits again is joined; the party of the day is not known."""

    def __init__(self, conn):
        self.people = [(str(r[0]), r[1], tokens(r[1])) for r in conn.execute(
            "SELECT user_id, display_name FROM hn_members")]

    def resolve(self, printed):
        want = tokens(printed)
        hits = [p for p in self.people if len(want & p[2]) >= 3 and (want <= p[2] or p[2] <= want)]
        return hits[0] if len(hits) == 1 else None


def proper(name):
    small = {"de", "del", "la", "las", "los", "y"}
    return " ".join(w if i and w in small else w[:1].upper() + w[1:]
                    for i, w in enumerate((name or "").lower().split()))


# --- the run -----------------------------------------------------------------------------

def speeches(run):
    until = run.until or run.today
    todo = []
    first = int(run.since[:4]) if run.until else LAST + 1
    pages = json.loads(run.client.get_bytes(LIST, FEED, "list", timeout=120).decode("utf-8"))
    years = {int(m.group(1)): p["link"] for p in pages for m in [re.match(r"^actas-(20\d\d)$", p["slug"])] if m}
    if not years:
        run.gap("the site lists no year of actas")
    for year in sorted(years):
        if not first <= year <= int(until[:4]):
            continue
        page = run.client.get_bytes(years[year], FEED, "actas-{0}".format(year), timeout=120).decode(
            "utf-8", "replace")
        found = listed(page, year)
        if not found:
            run.gap("the page of {0} lists no acta".format(year))
        for a in found:
            version, status = cs.read_state(run.conn, CC, a["id"])
            if status == "read" and version == READER:
                continue
            todo.append((year, a))
    run.log("  [actas] {0} to read from {1} to {2}".format(len(todo), run.since, until))
    roster = Roster(run.conn)
    for i, (year, a) in enumerate(reversed(todo)):
        if run.out_of_time("actas", len(todo) - i):
            return
        try:
            process(run, year, a, roster)
        except (FetchError, subprocess.SubprocessError, OSError) as exc:
            run.gap("acta {0}: {1}: {2}".format(a["id"], type(exc).__name__, str(exc)[:120]),
                    permanent=cs.not_found(exc))


def process(run, year, acta, roster):
    raw = run.client.get_bytes(acta["url"], FEED, acta["id"], archive=False, timeout=TIMEOUT)
    text = pdf_text(raw)
    date = printed_date(text, year)
    if not date:
        run.gap("acta {0}: no day read in its opening".format(acta["id"]), permanent=True)
        return
    turns = contributions(text, year)
    said = matched = chars = 0
    for i, t in enumerate(turns, 1):
        if t["kind"] == "chair" or not t["text"]:
            continue
        said += 1
        chars += len(t["text"])
        about = cs.classify_title(run.taxes, t["debate"])
        m = cs.classify_speech(run.taxes, t["text"], about)
        if not m:
            continue
        matched += 1
        who = roster.resolve(t["name"]) if t["kind"] == "member" else None
        title = t["debate"] or acta["title"]
        run.speech({"speech_id": "{0}#{1}".format(acta["id"], i), "doc_id": acta["id"], "date": t["date"] or date,
                    "chamber": CHAMBER, "debate_id": cs.short_id(acta["id"], title), "debate": title,
                    "speaker": proper(who[1]) if who else t["name"], "party": None, "role": t["kind"],
                    "person_id": who[0] if who else None, "text": t["text"], "url": acta["url"],
                    "title_areas": about.areas}, m)
    run.read(acta["id"], "speeches", date, READER, said, matched, chars, "read")
    run.log("  [actas] {0} {1}: {2} contribution(s), {3} on our ground".format(acta["id"], date, said, matched))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__, configure=configure))
