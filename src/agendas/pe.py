"""Peru: the plenary agendas of the Senado and the Cámara de Diputados in the
shared agenda table (src/agenda.py). Added 23 October 2026 (Chris, 'source
the data where we are short'): Peru had no forward agenda in the store; the
Latam monitor's countdown (src/latam_countdown.py) reads the shared agenda
for any Latam country with a module here.

THE SOURCE (docs/peru-scope.md, "Agenda: reachable, PDF"). Each chamber's
Área de Relatoría y Agenda posts the Agenda del Pleno for a sitting, the day
before or that morning, as a Word export with a text layer, in the chamber's
WordPress media library. The library is listed through the WordPress REST
API each site already serves to tools/pe_rollcalls.py (robots.txt: Yoast,
'Disallow:' empty, so everything allowed; asked through src/robots_guard):

    /wp-json/wp/v2/media?search=AGENDA-PLENO&per_page=30&orderby=date

and the files are named for the sitting: AGENDA-PLENO-DIPUTADOS-22-10-2026.pdf,
AGENDA-PLENO-SENADO-21-10-2026-v3-1.pdf, AGENDA-PLENO-SENADORES-16-09-2026-
FINAL2.pdf. A sitting's agenda is revised (V2, v3, -1): the NEWEST upload
for a sitting date wins. The Junta de Portavoces' agendas ("AGENDA-JP-",
"Agenda Informativa") are the spokespeople's, not the plenary's, and are left
out; so is a Pleno del Congreso file (the joint sitting) posted in the wrong
chamber's library unless its name says that chamber.

WHAT IS READ. Two list requests and one PDF a sitting (at most MAX_PDFS a
run), dated from LOOKBACK_DAYS before today to the horizon: a Peruvian
agenda is pending business carried from sitting to sitting (as Panama's
orden del día), so the last sitting's agenda is what the next sitting
takes up, and the countdown shows only points dated ahead. Each numbered
item becomes a point:

  * a Dictamen on 'Proposición(es) legislativa(s) 12, 24 y 121' (Diputados)
    or 'Proyecto(s) de Ley 13' (Senado): refs are the store's pe_bills keys
    for that chamber and the 2026-2031 period ('00012-2026-2031-CD',
    '00013-2026-2031-S'), matched by key, never by title; the committee line
    that follows ('Comisión de Educación. Dictamen por unanimidad ...') is
    the detail;
  * a Moción (interpellation, invitation, investigative or special
    committee), a Concurrencia of a minister, an Informe final, an Oficio:
    the item's own words.
Quoted law (the Constitution's or the Reglamento's articles, printed under
an item for reference) and the Junta's procedural notes are not business and
are left out. Nothing here says what the plenary will decide.

NOT READ: the committees' agendas (each committee's own page, no list); the
Pleno del Congreso's joint sittings are read only when the chamber's own
library carries them.
"""

from __future__ import annotations

import datetime
import io
import json
import re
from urllib.parse import unquote

from src import agenda
from src.http import FetchError

CC = "pe"
SOURCE = "the Senado's and the Cámara de Diputados' Agenda del Pleno (each chamber's media library)"
BILLS = ("pe_bills", "bill_key", "title", "tier")
FEED = "pe-agenda"
PERIOD = "2026-2031"
CHAMBERS = (
    # (label, site, the file name's chamber words, key suffix, body)
    ("Senado", "https://senado.congreso.gob.pe", ("SENADO", "SENADORES"), "S",
     "Pleno del Senado"),
    ("Diputados", "https://diputados.congreso.gob.pe", ("DIPUTADOS",), "CD",
     "Pleno de la Cámara de Diputados"),
)
MEDIA = ("{0}/wp-json/wp/v2/media?search=AGENDA-PLENO&per_page=30&orderby=date&order=desc"
         "&_fields=id,date,source_url,mime_type")
LOOKBACK_DAYS = 7
MAX_PDFS = 6

FILE = re.compile(r"AGENDA-PLENO-([A-Z]+)-(\d{1,2})[-.](\d{1,2})[-.](20\d{2})", re.I)

# --- the PDF's text -------------------------------------------------------------------

_HEADER = re.compile(r"(?i)^\s*(agenda del pleno\b.*\d{4}\s*$|(c[áa]mara de diputados|senado de la "
                     r"rep[úu]blica)\s*\|.*$|\d{1,3}\s*$|p[áa]g\.?\s*$)")
_ITEM = re.compile(
    r"^(?:(\d{1,3})\.\s*)?(?=(?:Proyectos? de [Ll]ey|Proposici[oó]n(?:es)? [Ll]egislativas?|"
    r"Propuestas? [Ll]egislativas?|Informe final|Moci[oó]n(?: de [Oo]rden del [Dd][ií]a)?\s+\d+|"
    r"Concurrencia|En la sesi[oó]n del Pleno)\b)")
_DETAIL = re.compile(r"^(Comisi[oó]n\b|Iniciativas?\.|Oficios?\s+\d)")
_QUOTE = re.compile(r"(?i)^(constituci[oó]n pol[ií]tica del per[uú]|reglamento (del senado|de la c[áa]mara)"
                    r"|art[ií]culo\s+\d+(?:-[A-Z])?\.)")
_SECTION = re.compile(r"^(?:[IVX]{1,4}\.\s+)?([A-ZÁÉÍÓÚÑ ,]{6,})$")
_NUMS = re.compile(r"(?i)(?:proyectos? de ley|proposici[oó]n(?:es)? legislativas?|propuestas? "
                   r"legislativas?)\s+(?:n[°º.]*\s*)?(\d{1,5}(?:\s*(?:,|y|e)\s*\d{1,5})*)")


def pdf_text(raw):
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(raw))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


_NUMBERED = re.compile(r"^(\d{1,3})\.\s+(?=[A-ZÁÉÍÓÚÑ])")


def blocks(text):
    """[(kind, text)] in reading order: ('section', heading), ('item', a
    numbered item's text), ('para', any other paragraph). Page headers and
    folios are dropped and a paragraph's lines joined (Word's line breaks
    fall mid-sentence). Quoted law (the Constitution's or the Reglamento's
    articles, printed under an item for reference) is skipped up to the next
    section heading or numbered item of the agenda's own."""
    out, cur, kind = [], [], [None]
    in_quote = False
    heading = [False]          # the last line read was a section heading

    def flush():
        if cur:
            out.append((kind[0] or "para", " ".join(" ".join(cur).split())))
            del cur[:]
        kind[0] = None

    for line in (text or "").splitlines():
        if _HEADER.match(line):
            continue
        line = line.strip()
        if not line:
            flush()
            continue
        was_heading, heading[0] = heading[0], False
        if _QUOTE.match(line):
            flush()
            in_quote = True
            continue
        if _SECTION.match(line):
            in_quote = False
            heading[0] = True
            if was_heading and out and out[-1][0] == "section":   # a heading over two lines
                out[-1] = ("section", out[-1][1] + " " + line)
                continue
            flush()
            out.append(("section", line))
            continue
        if in_quote and not cur and _ITEM.match(line):
            in_quote = False             # the agenda's own business again
        if in_quote:
            continue
        if _NUMBERED.match(line) and not line.startswith("1. […]"):
            flush()
            kind[0] = "item"
        cur.append(line)
    flush()
    return out


def bill_numbers(text):
    """The bill numbers an item names in its first sentence: 'Proposiciones
    legislativas 12, 24 y 121.' -> [12, 24, 121]."""
    head = text.split(". Se propone")[0][:300]
    m = _NUMS.search(head)
    if not m:
        return []
    return [int(n) for n in re.findall(r"\d{1,5}", m.group(1))]


def parse_agenda(text):
    """[{'n', 'title', 'detail', 'section', 'refs_n'}] from one agenda's text:
    a numbered item, or an unnumbered paragraph that opens business (a
    Dictamen's bill, a Moción, a Concurrencia, an Informe final); the
    committee, initiative and Oficio lines under it are its detail."""
    bl = blocks(text)
    # Business starts after the index (the line 'ÍNDICE' and its entries).
    start = 0
    for i, (k, t) in enumerate(bl):
        if k == "section" and t.upper().lstrip("Í").startswith(("NDICE", "INDICE")) or \
                t.upper().startswith(("ÍNDICE", "INDICE")):
            start = i + 1
            while start < len(bl) and re.search(r"\s\d{1,3}$", bl[start][1]):
                start += 1
            break
    items, section, cur = [], None, None
    for k, t in bl[start:]:
        if k == "section":
            section = " ".join(re.sub(r"^[IVX]{1,4}\.\s+", "", t).split()).capitalize()
            cur = None
            continue
        m = _NUMBERED.match(t)
        if k == "item" or _ITEM.match(t):
            title = t[m.end():] if m else t
            # The Oficio that sent an item is printed on its last line.
            ofi = re.search(r"\s(Oficios?\s+\d\S*,\s+presentado\b.*)$", title)
            cur = {"n": m.group(1) if m else None,
                   "title": title[:ofi.start()].strip() if ofi else title,
                   "detail": [ofi.group(1)] if ofi else [], "section": section}
            cur["refs_n"] = bill_numbers(cur["title"])
            items.append(cur)
            continue
        if cur is not None and _DETAIL.match(t) and len(cur["detail"]) < 3:
            cur["detail"].append(t)
    out, seen = [], set()
    for it in items:
        it["detail"] = " ".join(it["detail"]) or None
        # An agenda revised in place can print a block twice (the Senate's
        # Oficios on 21 October 2026): one point per item.
        if it["title"] in seen:
            continue
        seen.add(it["title"])
        out.append(it)
    return out


def agenda_files(media, words):
    """{iso date: url} of one chamber's plenary agendas: the newest upload for
    each sitting, the chamber's own files only."""
    best = {}
    for m in media or ():
        url = m.get("source_url") or ""
        if not url.lower().endswith(".pdf"):
            continue
        f = FILE.search(unquote(url.rsplit("/", 1)[-1]))
        if not f or f.group(1).upper() not in words:
            continue
        try:
            dated = datetime.date(int(f.group(4)), int(f.group(3)), int(f.group(2))).isoformat()
        except ValueError:
            continue
        uploaded = m.get("date") or ""
        if dated not in best or uploaded > best[dated][0]:
            best[dated] = (uploaded, url)
    return {d: u for d, (_, u) in best.items()}


def points_for(items, dated, suffix, body, url):
    out = []
    for i, it in enumerate(items, 1):
        refs = ["{0:05d}-{1}-{2}".format(n, PERIOD, suffix) for n in it["refs_n"]]
        title = it["title"] if len(it["title"]) <= 600 else it["title"][:599].rstrip() + "…"
        kind = "plenary"
        out.append(agenda.point("pe-{0}-{1}-{2}".format(suffix.lower(), dated, i), dated, title,
                               body=body, kind=kind, detail=" · ".join(
                                   x for x in (it["section"], it["detail"]) if x) or None,
                               refs=refs, url=url, text=" ".join(
                                   x for x in (it["title"], it["detail"]) if x)))
    return out


def fetch(client, today, days, log=print):
    first = (datetime.date.fromisoformat(today) - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    points, gaps, notes = [], [], []
    for label, site, words, suffix, body in CHAMBERS:
        try:
            media = client.get_json(MEDIA.format(site), FEED, "media-" + label.lower())
            files = {d: u for d, u in agenda_files(media, words).items() if first <= d <= end}
            got = 0
            for dated in sorted(files, reverse=True)[:MAX_PDFS // len(CHAMBERS)]:
                url = files[dated]
                raw = client.get_bytes(url, FEED, "pleno-{0}-{1}".format(label.lower(), dated),
                                       timeout=90)
                pts = points_for(parse_agenda(pdf_text(raw)), dated, suffix, body, url)
                points += pts
                got += 1
            notes.append("{0}: {1} agenda(s) from {2}".format(label, got, first) if got else
                         "{0}: no plenary agenda posted from {1}".format(label, first))
        except (FetchError, ValueError, KeyError, ImportError, json.JSONDecodeError) as exc:
            gaps.append("{0} agenda unreadable: {1}".format(label, str(exc)[:120]))
            log("  [gap] pe-agenda: the {0}'s agenda unreadable: {1}".format(label, str(exc)[:120]))
    ahead = sorted({p["date"] for p in points if p["date"] >= today})
    log("pe-agenda: {0} point(s); sittings ahead: {1}".format(len(points), ", ".join(ahead) or "none"))
    return agenda.fetched(points, next_sitting=ahead[0] if ahead else None,
                          note="; ".join(notes) or None, gaps=gaps)
