#!/usr/bin/env python3
"""Mexico, Cámara de Diputados: the GitHub half widened (23 October 2026:
Chris, 'Try everything here now'). RUNS ON GITHUB'S RUNNERS ONLY, as a step
of jobs/mx-collect.sh in the fortnightly mx-weekly.yml run: the Chamber's
hosts refuse UK addresses (X9).

    python3 tools/mx_gaceta.py                        # agenda, proposiciones, seat changes
    python3 tools/mx_gaceta.py --profiles             # + SITL curricula when due (28 days)
    python3 tools/mx_gaceta.py --dry-run --db /tmp/mx.db

Four readers, one walk of the Gaceta Parlamentaria's day issues:

1. THE AGENDA (src/agendas/mx.py, the shared country_agenda table): the
   plenary's orden del día (Anexo O and OV, published the night before the
   sitting) and the committees' convocatorias, one to seven days ahead.

2. PROPOSICIONES CON PUNTO DE ACUERDO (mx_questions, kind 'proposicion',
   the shared chamber layer): each issue's Anexo III lists one page per
   group (III-1 Morena, III-2 PAN ...); every proposición is its index line
   ("Con punto de acuerdo, por el que se exhorta ..., a cargo de la diputada
   X, del Grupo Parlamentario del PAN") and its text. Kept on our ground
   (taxonomy-es for mx over the title and the first QUESTION_TEXT_CAP
   characters). The answer is never tracked ('untracked'): a punto de
   acuerdo is turned to a committee and the Gaceta does not say whether the
   exhorted body replied. Written questions (preguntas parlamentarias) are
   not a Chamber of Deputies instrument in the Gaceta's day issues.

3. SEAT CHANGES (mx_seat_events): the Proyecto de Acta of the previous
   sitting narrates a deputy's oath on taking a seat mid-term ("el ciudadano
   X, diputado electo en el primer distrito electoral del estado de
   Chihuahua, ... rinde protesta de ley y entra en funciones"), a leave
   ("oficio de la diputada X, del Partido Y, por el que solicita licencia
   ..., a partir del 30 de diciembre del año en curso") and a return ("... por
   la que informa su reincorporación a sus actividades legislativas, a
   partir del 25 de febrero"). Names are matched to mx_members on the same
   words in any order (SITL prints surnames first). These are the only DATED
   seat changes the Chamber publishes: SITL's curricula carry none.
   src/member_service.from_mx_store reads the oaths as day-precision starts.

4. PROFILES (mx_profiles, --profiles, every PROFILE_DAYS): each sitting
   deputy's SITL curricula (sitl.diputados.gob.mx/LXVI_leg/curricula.php?
   dipt=N): principio de elección, entidad, distrito, curul, suplente and
   commissions with the post held. One request a deputy (499) at SITL's one
   a second, within its own budget, resumed oldest-read first. Not stored:
   birth date, telephone and e-mail.

Built and tested on the day issues archived by the 21 October 2026 run
(data/raw, mx-reservas_gaceta-*) and Wayback copies of an orden del día
(2 December 2025), a proposiciones page (23 April 2025, III-2) and a
curricula page (dipt 102, 19 February 2026). UNMEASURED live from here:
the first runner run says what it read in its 'mx-gaceta:' lines.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could
and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import os
import re
import ssl
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import agenda, chamber_store as cs, db, drain, mx_store  # noqa: E402
from src.agendas import mx as mxa  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "mx-gaceta"
CC = "mx"
LEGISLATURE = 66
BASE = mxa.BASE
SITL = "https://sitl.diputados.gob.mx/LXVI_leg/"
EXTRA_CA = os.path.join(ROOT, "config", "mx-ca-intermediates.pem")
HOST_DELAY = 1.0
PROFILE_DAYS = 28
PROFILE_BUDGET_S = 600.0
# THE PROPOSICIONES BACKLOG (13 November 2026, thread "Restore Mexico speeches
# and questions"): the walk reads the last LOOKBACK_DAYS of issues only, so
# the store held 13 proposiciones, all from 14 October on. After the walk, the
# older day issues of the LXVI (from LXVI_FROM) are read newest first, on
# their own clock, each day once: a day with no issue (404) or no Anexo III is
# recorded in mx_record_reads too, so it is never asked again.
LXVI_FROM = "2024-09-01"
# Back to the LXIV (5 December 2026, Chris: "merge and continue" on the
# history probe, run 47498237596): every issue since 1 September 2018 is
# filed under its own legislature (mxa.day_url). Before 2024 the Anexo III is
# often the Iniciativas, so the proposiciones anexo is found by its title
# (proposiciones_anexo).
HISTORY_FROM = "2018-09-01"
# Back to the LXII (14 December 2026, Chris: "closing and merging more gaps";
# probe run 49388819855): before the LXIV the anexos are numbered by the day's
# business, so the proposiciones are whichever top-level anexo is titled
# "Proposiciones ..." (the VI on 2 April 2013, the VII on 6 March 2018), never
# a III by default (the III is often "Dictámenes", and "Dictámenes a discusión
# de puntos de acuerdo" is not the proposiciones). The LXI's issues (2009-12)
# have another layout (a single anexo page, relative links) and are not read.
OLDER_FROM = "2012-09-01"
LXII_FROM = "2012-09-01"
OLDER_TITLE = re.compile(r"^\s*proposici", re.I)
BACKLOG_BUDGET_S = 900.0

NUMBER_WORDS = {
    "uno": 1, "primero": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
    "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14,
    "quince": 15, "dieciséis": 16, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18,
    "diecinueve": 19, "veinte": 20, "veintiuno": 21, "veintiún": 21, "veintidós": 22,
    "veintidos": 22, "veintitrés": 23, "veintitres": 23, "veinticuatro": 24,
    "veinticinco": 25, "veintiséis": 26, "veintiseis": 26, "veintisiete": 27,
    "veintiocho": 28, "veintinueve": 29, "treinta": 30, "treinta y uno": 31}


def make_client(raw_dir=None):
    ctx = ssl.create_default_context()
    if os.path.exists(EXTRA_CA):
        ctx.load_verify_locations(cafile=EXTRA_CA)
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
    client = guard(HttpClient(raw_dir or os.path.join(ROOT, "data", "raw"), opener=opener,
                              route_context=ctx), FEED)
    for host in ("sitl.diputados.gob.mx", "gaceta.diputados.gob.mx"):
        client.set_host_throttle(host, HOST_DELAY)
    return client


def fold(text):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if unicodedata.category(c) != "Mn").lower()


def name_key(name):
    """The words of a name in any order: SITL prints 'Villegas Canché Freyda
    Marybel', the acta 'Freyda Marybel Villegas Canché'."""
    return " ".join(sorted(w for w in re.split(r"[^a-z]+", fold(name)) if len(w) > 1))


def members_by_name(conn, legislature=LEGISLATURE):
    out = {}
    try:
        rows = conn.execute("SELECT member_key, name FROM mx_members WHERE legislature = ?",
                            (legislature,)).fetchall()
    except Exception:                               # noqa: BLE001
        return out
    for key, name in rows:
        k = name_key(name)
        out[k] = None if k in out else key
    return out


def spoken_date(text, year):
    """'25 de febrero', 'diez de abril', 'quince de septiembre' (+ year) -> ISO."""
    m = re.search(r"\b(\d{1,2}|[a-záéíóúñ]+(?: y uno)?)\s+de\s+([a-záéíóú]+)", (text or "").lower())
    if not m:
        return None
    day = m.group(1)
    day = int(day) if day.isdigit() else NUMBER_WORDS.get(day)
    month = mxa.MONTHS.get(fold(m.group(2)))
    if not day or not month or not year:
        return None
    try:
        return datetime.date(int(year), month, day).isoformat()
    except ValueError:
        return None


# --- proposiciones --------------------------------------------------------------------

PRESENTER = re.compile(
    r",\s*(?:a cargo|suscrita|presentada)\s+(?:de la|del|de los|de las|por la|por el|por las|por los|por)\s+"
    r"(.+?)(?:,\s*(?:del|de)\s+(?:Grupo Parlamentario|Partido)\s+(?:del?\s+)?(.+?))?\.?\s*$", re.S)


# An Anexo III that is the proposiciones (its index title reads "Proposiciones
# con punto de acuerdo ..." or similar).
PROPOSICIONES_TITLE = re.compile(r"proposici|punto de acuerdo|puntos de acuerdo", re.I)
INICIATIVAS_TITLE = re.compile(r"^\s*iniciativas\b", re.I)


# The LXI's anexos (16 December 2026, raw-2026-12-16) index them "#Propo<n>"
# with self-closing anchors <a name="Propo1"/>; some issues also carry
# "#ProposicionUOR<n>" (urgente u obvia resolución) and "#ProposicionOG<n>".
PROP_INDEX = re.compile(r'class="Indice" href="#(Propo(?:sicion)?(?:UOR|OG|Ac)?)(\d+)">(.*?)</a>', re.S)
PROP_ANCHOR = re.compile(r'<a name="([A-Za-z]+?)(\d+[-A-Za-z0-9]*)?"\s*(?:/>|>\s*</a>)', re.I)
# Before about May 2010 (18 December 2026, raw-2026-12-18) the anexos index each
# one as <li><font><a href="#Prop20091110-1">C</a>on punto de acuerdo ...</font>
# and open its block with <a NAME="Prop20091110-1"></a>: the title is the link
# letter and the text after it.
PROP_INDEX_2009 = re.compile(r'<a href="#(Prop)(\d{8}[-A-Za-z0-9]*)">(.*?)(?:</font>|</li>)', re.S | re.I)
OWN_PROP = re.compile(r"(?:Con punto de acuerdo|Proposici[oó]n|Propuesta)\b", re.I)
# A few 2009 extra pages (20091028-I) carry one proposición alone: no index,
# a red capitals heading "PROPOSICIÓN CON PUNTO DE ACUERDO ..., SUSCRITA POR
# EL DIPUTADO X DEL GRUPO PARLAMENTARIO DEL Y" and the text after it.
LONE_HEADING = re.compile(r'<font color="#[cC]00000">(?:<font[^>]*>)?\s*((?:PROPOSICI(?:&Oacute;|Ó|O)N\s+)?CON\s+PUNTO'
                          r'\s+DE\s+ACUERDO.*?)</font>', re.S)
LONE_PRESENTER = re.compile(r",?\s*(?:a cargo|suscrita|presentada|recibida)\s+(?:de la|del|por la|por el|por)\s+"
                            r"(?:diputad[oa]\s+)?(.+?),?\s+del?\s+(?:Grupo Parlamentario|Partido)\s+(?:del?\s+)?"
                            r"([^,]+?)\.?\s*(?:,.*)?$", re.S | re.I)
DISCARD_LIST = re.compile(r"DESECHAMIENTO\s+DE\s+[\d,.]+\s+PROPOSICIO", re.I)
# The Junta "hace suyas" (adopts) proposiciones that deputies presented on
# earlier days (20101215-I): not new ones either.
ADOPTED_LIST = re.compile(r"hace suyas\s+(?:las\s+)?proposiciones", re.I)
# A deputy's proposición names its presenter; a page with none holds only the
# governing bodies' acuerdos (Junta, Conferencia) or communications.
DEPUTY_PRESENTER = re.compile(r"(?:a cargo|suscrit[oa]s?|presentada)\s+(?:de|del|de la|por|por la|por el|por los)\s+"
                              r"(?:las?\s+|los?\s+)?diputad", re.I)


def _caps_party(text):
    """'CONVERGENCIA' -> 'Convergencia'; 'PRI' stays."""
    t = (text or "").strip().rstrip(".")
    return t.title().replace(" De ", " de ") if t.isupper() and len(t) > 6 else t


def _key(n):
    return int(n) if n.isdigit() else n


def _prop_blocks(page):
    out = {}
    marks = list(PROP_ANCHOR.finditer(page or ""))
    for i, m in enumerate(marks):
        if m.group(2):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(page)
            out[(m.group(1), _key(m.group(2)))] = page[m.end():end]
    return out


def proposiciones(page, date, url):
    """[{n, title, text, asker, party, url}] of one Anexo III page (or a III-k
    page): the index lines are the titles, the blocks the texts. n is the
    number of a "#Proposicion<n>" (the ids stored before 16 December 2026),
    else the anchor ("Propo3", "ProposicionUOR2")."""
    index, seen = [], set()
    for name, n, t in PROP_INDEX.findall(page or ""):
        if (name, int(n)) not in seen:
            seen.add((name, int(n)))
            index.append((name, int(n), mxa.text_of(t)))
    for name, n, t in PROP_INDEX_2009.findall(page or ""):
        title = mxa.text_of(re.sub(r"</?a\b[^>]*>", "", t))
        # The Oficios list also links "#Prop..." items that other congresses or
        # the Senate remit: not this Chamber's deputies'.
        if (name, n) not in seen and OWN_PROP.match(title):
            seen.add((name, n))
            index.append((name, n, title))
    blocks = _prop_blocks(page)
    # 20091022-I: a block "Prop20091022-1" the index never lists; its red
    # heading is its title.
    for (name, n), block in blocks.items():
        if name == "Prop" and isinstance(n, str) and re.match(r"\d{8}-\d+$", n) and (name, n) not in seen:
            head = re.search(r'<font color="#c00000">(.*?)</font>\s*</font>', block, re.S | re.I)
            if head:
                seen.add((name, n))
                index.append((name, n, mxa.text_of(head.group(1))))
    out = []
    if not index:
        # Only within the Proposiciones section when the page has one
        # (2010-02-05: one proposición, no link, no anchor).
        section = re.search(r'<a NAME="Proposiciones"></a>(.*?)(?:<a NAME="[A-Za-z]+"></a>|$)', page or "",
                            re.S | re.I)
        lone = LONE_HEADING.search(section.group(1) if section else page or "")
        if lone and section:
            page = section.group(1)
        if lone:
            title = mxa.text_of(lone.group(1))
            m = LONE_PRESENTER.search(title)
            text = mxa.text_of(page[lone.end():])
            return [{"n": "Prop{0}".format(date.replace("-", "")), "title": title, "text": text,
                     "asker": m.group(1).strip().title() if m else None,
                     "party": _caps_party(m.group(2)) if m else None, "url": url, "date": date}]
    for name, n, title in index:
        m = PRESENTER.search(title)
        asker = party = None
        if m:
            asker = re.sub(r"^(?:las? |los? )?(?:diputad[oa]s?|dip\.)\s+", "", m.group(1).strip(),
                           flags=re.I)
            party = (m.group(2) or "").strip().rstrip(".") or None
        elif title.isupper():
            m = LONE_PRESENTER.search(title)
            if m:
                asker, party = m.group(1).strip().title(), _caps_party(m.group(2))
        text = mxa.text_of(blocks.get((name, n), ""))
        out.append({"n": n if name == "Proposicion" else "{0}{1}".format(name, n), "title": title, "text": text,
                    "asker": asker, "party": party, "url": "{0}#{1}{2}".format(url, name, n), "date": date})
    return out


# PDF-ONLY ANEXOS (10 December 2026, the 2018-24 backfill): five day issues
# (2018-10-15, 2020-03-26, 2020-03-31, 2021-11-25, 2023-07-21) carry their
# proposiciones anexo as a PDF only. Its text (pypdf) is split at each heading
# "(Proposición) con punto de acuerdo ..., a cargo/suscrita del diputado X, del
# Grupo Parlamentario de Y." and read like the HTML. No heading found: the gap
# stays, "PDF text layout not recognised"; a PDF with no text layer the same.
PDF_HEADING = re.compile(
    r"(?m)^\s*((?:\d+\.\s*)?(?:Proposici[oó]n\s+)?[Cc]on\s+punto\s+de\s+acuerdo\b.{10,900}?"
    r"(?:a\s+cargo|suscrita|presentada)\s+(?:de|del|de\s+la|de\s+los|de\s+las|por)\b.{3,300}?"
    r"(?:Grupo\s+Parlamentario|Partido)\b[^.\n]*(?:\n[^.\n]*)?\.)", re.S)


def pdf_text(data):
    """The words of a PDF, or '' (never raises)."""
    try:
        import io
        import logging
        import pypdf
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)
        reader = pypdf.PdfReader(io.BytesIO(data))
        return "\n".join((pg.extract_text() or "") for pg in reader.pages)
    except Exception:                                   # noqa: BLE001
        return ""


# The real PDFs (10 December 2026, raw archive of run 48547508746) open with a
# CONTENIDO page listing each item: a section heading ("Proposiciones",
# "Iniciativas", "Efemérides", ...), then entries "Con punto de acuerdo, ...,
# a cargo de la diputada X, del Grupo Parlamentario de Y" (no full stop),
# then a column of page numbers; a long list goes on after "Pase a la página
# 2" / "Anexo IV" / the running head. The bodies have no regular heading, so
# the contents entry is the title and the text. A CONTENIDO with no
# "Proposiciones" section (an acuerdo, dictámenes, comunicaciones) holds none.
CONTENTS_START = re.compile(r"^\s*CONTENIDO\s*$")
CONTENTS_ENTRY = re.compile(r"^\s*Con\s+punto\s+de\s+acuerdo\b")
CONTENTS_SECTION = re.compile(r"^\s*(Proposiciones|Iniciativas|Efem[eé]rides|Comunicaciones|Acuerdos|"
                              r"Dict[aá]menes\b.*|Agenda\s+pol[ií]tica|Convocatorias|Avisos|"
                              r"Informes|Minutas|Declaratorias?)\s*$")
CONTENTS_SKIP = re.compile(r"^\s*(\d+\s*|Pase a la p[aá]gina.*|Anexo\s+[IVX]+(-\d+)?\s*|"
                           r"Gaceta Parlamentaria\b.*)$")


def pdf_contents(text):
    """(found, proposiciones_section, [entry title]) from a PDF's CONTENIDO."""
    lines = (text or "").splitlines()
    start = next((i for i, ln in enumerate(lines[:40]) if CONTENTS_START.match(ln)), None)
    if start is None:
        return False, False, []
    section = False
    entries, cur, skipped = [], None, False
    for ln in lines[start + 1:]:
        if not ln.strip():
            continue
        sec = CONTENTS_SECTION.match(ln)
        if sec:
            section = section or sec.group(1) == "Proposiciones"
            cur, skipped = None, False
            continue
        if CONTENTS_SKIP.match(ln):
            cur, skipped = None, True
            continue
        if CONTENTS_ENTRY.match(ln):
            cur = [ln.strip()]
            entries.append(cur)
            skipped = False
            continue
        if cur is not None and not skipped:
            cur.append(ln.strip())
            continue
        if skipped or cur is None:
            if entries or skipped:
                break            # the body begins
            continue             # an entry of another section
    titles = [" ".join(" ".join(e).split()) for e in entries]
    return True, section, titles


def pdf_proposiciones(text, date, url):
    """[{n, title, text, asker, party, url}] from a PDF anexo's text: its
    CONTENIDO list, else headings in the body."""
    found, _section, titles = pdf_contents(text)
    if found and titles:
        out = []
        for i, title in enumerate(titles):
            pm = PRESENTER.search(title)
            asker = party = None
            if pm:
                asker = re.sub(r"^(?:las? |los? )?(?:diputad[oa]s?|dip\.)\s+", "",
                               pm.group(1).strip(), flags=re.I)
                party = (pm.group(2) or "").strip().rstrip(".") or None
                both = re.match(r"(.+?)\s+e\s+integrantes\s+del\s+Grupo\s+Parlamentario\s+(?:del?\s+)?(.+)$",
                                asker)
                if both and not party:
                    asker, party = both.group(1), both.group(2).rstrip(".")
            out.append({"n": i + 1, "title": title, "text": title, "asker": asker,
                        "party": party, "url": url, "date": date})
        return out
    heads = list(PDF_HEADING.finditer(text or ""))
    out = []
    for i, m in enumerate(heads):
        title = " ".join(re.sub(r"^\s*\d+\.\s*", "", m.group(1)).split())
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = " ".join(text[m.end():end].split())
        pm = PRESENTER.search(title)
        asker = party = None
        if pm:
            asker = re.sub(r"^(?:las? |los? )?(?:diputad[oa]s?|dip\.)\s+", "", pm.group(1).strip(),
                           flags=re.I)
            party = (pm.group(2) or "").strip().rstrip(".") or None
        out.append({"n": i + 1, "title": title, "text": body, "asker": asker, "party": party,
                    "url": url, "date": date})
    return out


def sub_pages(page, code="III"):
    """The per-group pages an Anexo III (or the proposiciones anexo `code`)
    lists: [(code, href, title)]."""
    return [(c, h, t) for c, h, t in mxa.anexos(page)
            if re.match(r"{0}-\d+$".format(re.escape(code)), c) and h.endswith(".html")]


def proposiciones_anexo(page, iso=None):
    """(code, href, title) of the issue's proposiciones anexo, or None. The
    Anexo III, unless the issue titles it otherwise (before 2024 the III is
    often the Iniciativas) and another top-level anexo is titled
    proposiciones / puntos de acuerdo, which is then taken. An issue before
    HISTORY_FROM: only an anexo titled "Proposiciones ..." (OLDER_TITLE)."""
    top = [(c, h, t) for c, h, t in mxa.anexos(page) if "-" not in c]
    if iso and iso < HISTORY_FROM:
        # The LXI's issues can list the next day's anexos first: the issue's own only.
        named = [a for a in top if older_title(a[2], iso) and own_day(a[1], iso)]
        return named[0] if named else None
    third = [a for a in top if a[0] == "III"]
    if third and (PROPOSICIONES_TITLE.search(third[0][2] or "") or not INICIATIVAS_TITLE.search(
            third[0][2] or "")):
        return third[0]
    named = [a for a in top if PROPOSICIONES_TITLE.search(a[2] or "")]
    if named:
        return named[0]
    return third[0] if third else None


# LXI ISSUES WITH NO ANEXO (18 December 2026): recess days (the Comisión
# Permanente) and short sittings print their few proposiciones in the issue
# itself, in the anexos' layouts (2009-11-09, 2010-08-27, 2011-08-22: 15).
# Read there; an issue with none and no "Proposiciones" section is read
# empty; one with a section the reader cannot parse stays owed ('partial').
ISSUE_PROP_SECTION = re.compile(r'href="#Propo?(?:siciones)?"', re.I)


def read_issue_proposiciones(run, doc_id, iso, url, page):
    got = proposiciones(page, iso, url)
    n = matched = chars = 0
    anchor = url.rsplit("/", 1)[-1].replace(".html", "")
    for prop in got:
        n += 1
        chars += len(prop["text"])
        m = cs.classify_question(run.taxes, prop["title"], prop["text"][:cs.QUESTION_TEXT_CAP])
        if not m:
            continue
        matched += 1
        run.question({"question_id": "{0}/prop/{1}#{2}".format(mxa.leg_of(iso), anchor, prop["n"]),
                      "kind": "proposicion", "date": iso, "title": prop["title"],
                      "text": prop["text"], "asker": prop["asker"], "party": prop["party"],
                      "addressee": None, "answered": "untracked", "url": prop["url"]}, m)
    if n:
        run.read(doc_id, "questions", iso, "no Anexo III, issue read", n, matched, chars)
        run.log("  mx-gaceta: proposiciones of {0}: {1} read in the issue itself, {2} on our "
                "ground".format(iso, n, matched))
    elif ISSUE_PROP_SECTION.search(page or ""):
        run.read(doc_id, "questions", iso, "no Anexo III", 0, 0, len(page), "partial")
    else:
        run.read(doc_id, "questions", iso, "no Anexo III, none in issue", 0, 0, len(page))


def read_proposiciones(run, client, issues, wl=None):
    """Every issue's Anexo III, its group pages, each proposición classified."""
    for iso, (url, page) in sorted(issues.items()):
        chosen = proposiciones_anexo(page, iso)
        if not chosen:
            continue
        third = [chosen]
        doc_id = "prop/{0}".format(iso)
        if not run.dry_run and done_day(run.conn, doc_id) and iso < run.today:
            cs.seen(run.conn, CC, doc_id, run.today)
            continue
        code, href, title = third[0][0], absolute(third[0][1], iso), third[0][2] or ""
        if href.endswith(".html") and INICIATIVAS_TITLE.search(title):
            # Before 2024 (history probe, 5 December 2026) the III is often the
            # Iniciativas, and no anexo of that issue is titled proposiciones:
            # read, version saying why, so a later reader can ask these again.
            run.read(doc_id, "questions", iso, "no proposiciones anexo", 0, 0, 0)
            continue
        if not href.endswith(".html"):
            if not PROPOSICIONES_TITLE.search(title):
                # A PDF Anexo III that holds something else (25 November 2026,
                # mx-annex-probe on 3 of 21 such days: a committee's acuerdo or
                # programme, or the iniciativas received by the Comisión
                # Permanente, which mx_iniciativas already holds from the
                # Gaceta's lists). No proposiciones to read: the day is read.
                run.read(doc_id, "questions", iso, "Anexo III is not proposiciones", 0, 0, 0)
                continue
            try:
                data = client.get_bytes(BASE + href, FEED, "gaceta-{0}-{1}-pdf".format(iso, code))
            except FetchError as exc:
                run.gap("proposiciones of {0}: PDF anexo unreadable: {1}".format(iso, str(exc)[:100]))
                continue
            ptext = pdf_text(data)
            got = pdf_proposiciones(ptext, iso, BASE + href)
            found, section, _t = pdf_contents(ptext)
            if not got and (found and not section or DISCARD_LIST.search(ptext[:3000] or "")):
                # 20120713-II: the Mesa's list of 710 proposiciones of 2009-10
                # discarded unanswered, not new ones (18 December 2026).
                run.read(doc_id, "questions", iso, "Anexo III (PDF): no proposiciones", 0, 0, 0)
                continue
            if not got:
                run.gap("proposiciones of {0}: Anexo III is a PDF ({1}); PDF text layout not "
                        "recognised (the file is in the raw archive)".format(iso, href[-30:]))
                continue
            n = matched = chars = 0
            for prop in got:
                n += 1
                chars += len(prop["text"])
                m = cs.classify_question(run.taxes, prop["title"], prop["text"][:cs.QUESTION_TEXT_CAP])
                if not m:
                    continue
                matched += 1
                run.question({"question_id": "{0}/prop/{1}-pdf#{2}".format(mxa.leg_of(iso), iso, prop["n"]),
                              "kind": "proposicion", "date": iso, "title": prop["title"],
                              "text": prop["text"], "asker": prop["asker"], "party": prop["party"],
                              "addressee": None, "answered": "untracked", "url": prop["url"]}, m)
            run.read(doc_id, "questions", iso, "Anexo III (PDF)", n, matched, chars)
            run.log("  mx-gaceta: proposiciones of {0}: {1} read from the PDF anexo, {2} on our "
                    "ground".format(iso, n, matched))
            continue
        pages = []
        try:
            ipage = mxa.decode(client.get_bytes(BASE + href, FEED, "gaceta-{0}-{1}".format(iso, code)))
        except FetchError as exc:
            run.gap("proposiciones of {0} unreadable: {1}".format(iso, str(exc)[:100]))
            continue
        pages.append((BASE + href, ipage))
        missed = 0
        for sub_code, sub, _t in sub_pages(ipage, code) + more_anexos(page, iso, code):
            if run.out_of_time("proposiciones pages", len(pages)):
                break
            try:
                pages.append((BASE + absolute(sub, iso), mxa.decode(client.get_bytes(
                    BASE + absolute(sub, iso), FEED, "gaceta-{0}-{1}".format(iso, sub_code)))))
            except FetchError as exc:
                missed += 1
                run.gap("proposiciones {0} of {1} unreadable: {2}".format(sub_code, iso, str(exc)[:100]))
        n = matched = chars = 0
        for purl, p in pages:
            pdate = anexo_date(purl, iso)
            for prop in proposiciones(p, pdate, purl):
                n += 1
                chars += len(prop["text"])
                m = cs.classify_question(run.taxes, prop["title"], prop["text"][:cs.QUESTION_TEXT_CAP])
                if not m:
                    continue
                matched += 1
                anchor = purl.rsplit("/", 1)[-1].replace(".html", "")
                run.question({"question_id": "{0}/prop/{1}#{2}".format(mxa.leg_of(iso), anchor, prop["n"]),
                              "kind": "proposicion", "date": pdate, "title": prop["title"],
                              "text": prop["text"], "asker": prop["asker"], "party": prop["party"],
                              "addressee": None, "answered": "untracked", "url": prop["url"]}, m)
        # A group page that would not download leaves the day 'partial', still
        # owed (10 December 2026: 2023-09-19 was marked read with III-3 and
        # III-7 missing). A whole read says so in its version.
        if not n and iso < LXII_FROM and not any(DEPUTY_PRESENTER.search(mxa.text_of(p)) and not
                                                 ADOPTED_LIST.search(mxa.text_of(p)) for _u, p in pages):
            # 18 December 2026: 20100414-I, 20100905-II, 20101118-I and
            # 20101215-I hold only the Junta's or the Conferencia's acuerdos:
            # nothing owed, read with none.
            run.log("  mx-gaceta: proposiciones of {0}: none, the anexo holds only governing-body "
                    "acuerdos".format(iso))
        elif not n and iso < LXII_FROM:
            # An LXI anexo page whose layout the reader does not know: owed,
            # never marked read empty (15 December 2026).
            run.gap("proposiciones of {0}: {1} read 0 (LXI layout not recognised)".format(iso, href[-30:]))
            continue
        status = "partial" if run.stopped or missed else "read"
        run.read(doc_id, "questions", iso, LXI_ALL_PAGES if iso < LXII_FROM else ALL_PAGES, n, matched, chars,
                 status)
        run.log("  mx-gaceta: proposiciones of {0}: {1} read in {2} page(s), {3} on our ground"
                .format(iso, n, len(pages), matched))


# A PROPOSICIÓN'S DATE IS ITS ANEXO'S (14 December 2026): two neighbouring
# issues can link the same anexo (20140115-III.html from the issues of 14 and
# 15 January 2014); the rows are one (the id is the anexo's), but each read
# stamped its own issue's date, so the last save won and some dates were a
# day or more out. The anexo's file name carries the date of the issue it
# belongs to.
ANEXO_DATE = re.compile(r"/(\d{4})(\d{2})(\d{2})-[^/]*\.html?(?:#.*)?$")


def anexo_date(url, iso):
    m = ANEXO_DATE.search(url or "")
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        except ValueError:
            pass
    return iso


def absolute(href, iso):
    """An anexo link as a path from BASE: the LXI's issues link their anexos
    relatively ("20100310-II.html"), resolved against the issue's folder."""
    if not href or href.startswith("/") or "://" in href:
        return href
    return mxa.day_url(iso)[len(BASE):].rsplit("/", 1)[0] + "/" + href


def older_title(title, iso):
    """An anexo holding proposiciones, before HISTORY_FROM: titled
    "Proposiciones ...", or in the LXI also a mixed one ("Iniciativas y
    proposiciones", "Comunicaciones, proposiciones de acuerdo y oficios";
    16 December 2026), never "Dictámenes negativos de proposiciones"."""
    t = title or ""
    if OLDER_TITLE.search(t):
        return True
    return bool(iso and iso < LXII_FROM and re.search(r"proposici", t, re.I)
                and not re.search(r"dict[áa]men", t, re.I))


def own_day(href, iso):
    """False for a relative (LXI) anexo link of another day's issue."""
    return href.startswith("/") or "://" in href or anexo_date("/" + href, iso) == iso


def more_anexos(page, iso, code):
    """Before HISTORY_FROM, the issue's other top-level anexos also titled
    "Proposiciones ..." (the LXI split them: III to VI on 10 November 2009)."""
    if not iso or iso >= HISTORY_FROM:
        return []
    return [(c, absolute(h, iso), t) for c, h, t in mxa.anexos(page) if "-" not in c and c != code
            and older_title(t, iso) and h.endswith(".html") and own_day(h, iso)]


def fix_dates(conn):
    """Stored proposiciones whose date is not their anexo's: re-dated in place
    (offline, every run; nothing else changes). Returns how many."""
    try:
        rows = conn.execute("SELECT question_id, date, url FROM mx_questions WHERE kind = 'proposicion'").fetchall()
    except Exception:                               # noqa: BLE001
        return 0
    fixed = 0
    for qid, date, url in rows:
        want = anexo_date((url or "").split("#")[0], date)
        if want != date:
            conn.execute("UPDATE mx_questions SET date = ? WHERE question_id = ?", (want, qid))
            fixed += 1
    if fixed:
        conn.commit()
    return fixed


# Days marked read (version "Anexo III") before a missing group page kept a
# day owed; asked once more, until a whole read replaces the version.
REREAD = {"prop/2023-09-19"}


# Before 2018-09 the anexos also index "#ProposicionUOR<n>" (urgente u obvia
# resolución) and "#Propo<n>" items, which the reader missed until 16 December
# 2026: such days read with the old version are asked once more.
OLD_ALL_PAGES = "Anexo III, all pages"
ALL_PAGES = "Anexo III, all pages (all anchors)"
# 18 December 2026: the LXI's one-proposición extra pages (20090908-IV) and
# unlisted blocks were read as none beside a day's main anexo: its days read
# before are read again once.
LXI_ALL_PAGES = "Anexo III, all pages (LXI lone pages)"


def done_day(conn, doc_id):
    """True when a day's proposiciones need no more reading (both the backlog
    and read_proposiciones ask this, so a REREAD day gets through both)."""
    version, status = cs.read_state(conn, CC, doc_id)
    if status == "read" and version in (OLD_ALL_PAGES, ALL_PAGES) and doc_id[5:15] < LXII_FROM:
        return False                    # read before the LXI's lone pages were (18 December 2026)
    if status == "read" and version == OLD_ALL_PAGES and doc_id[5:15] < HISTORY_FROM:
        return False                    # read before the UOR / Propo anchors were (16 December 2026)
    return status == "read" and not (doc_id in REREAD and version == "Anexo III")


def read_backlog(run, client, budget, floor=OLDER_FROM, shard=None):
    """Proposiciones of the day issues older than the walk, newest first, back
    to floor, until budget runs out. Returns the days asked. shard (k, n):
    only the days whose ordinal is k mod n (the history backfill side by side,
    10 December 2026)."""
    if run.stopped:
        return 0
    main_budget, run.budget = run.budget, budget
    day = datetime.date.fromisoformat(run.today) - datetime.timedelta(days=mxa.LOOKBACK_DAYS + 1)
    asked = 0
    try:
        while day.isoformat() >= floor:
            iso = day.isoformat()
            day -= datetime.timedelta(days=1)
            doc_id = "prop/{0}".format(iso)
            if shard and (day + datetime.timedelta(days=1)).toordinal() % shard[1] != shard[0]:
                continue
            if done_day(run.conn, doc_id):
                continue
            if run.out_of_time("older Gaceta issues", asked):
                break
            asked += 1
            url = mxa.day_url(iso)
            try:
                page = mxa.decode(client.get_bytes(url, FEED, "gaceta-{0}".format(iso)))
            except FetchError as exc:
                if cs.not_found(exc):
                    run.read(doc_id, "questions", iso, "no issue", 0, 0, 0)
                else:
                    run.gap("Gaceta issue of {0} unreadable: {1}".format(iso, str(exc)[:100]))
                continue
            if not proposiciones_anexo(page, iso):
                if iso < LXII_FROM:
                    read_issue_proposiciones(run, doc_id, iso, url, page)
                else:
                    run.read(doc_id, "questions", iso, "no Anexo III", 0, 0, len(page))
                continue
            read_proposiciones(run, client, {iso: (url, page)})
    finally:
        run.budget = main_budget
    return asked


# --- seat changes from the Proyecto de Acta --------------------------------------------

PROTESTA = re.compile(
    r"(?:el|la) ciudadan[oa] ([A-ZÁÉÍÓÚÑ][^,]{3,80}?), (?:(?:diputad[oa] )?(?:federal, )?"
    r"elect[oa] en (?:el |la )?([^,]{3,120}?)), designa una comisi[óo]n de cortes[íi]a.{0,300}?"
    r"rinde protesta de ley y entra en funciones", re.I | re.S)
LICENCIA = re.compile(
    r"(?:oficio|comunicaci[óo]n) (?:de la|del) diputad[oa] ([A-ZÁÉÍÓÚÑ][^,]{3,80}?), (?:de |del )"
    r"([^,]{2,60}?), por (?:el|la) que solicita licencia(.{0,300}?)a partir del? ([^.;]{3,60})",
    re.I | re.S)
REINCORPORA = re.compile(
    r"(?:de la|del) diputad[oa] ([A-ZÁÉÍÓÚÑ][^,]{3,80}?), (?:de |del )([^,]{2,60}?), por la que "
    r"informa su reincorporaci[óo]n a sus actividades legislativas, a partir del? ([^.;]{3,60})",
    re.I | re.S)
REINCORPORAN = re.compile(
    r"informan la reincorporaci[óo]n a sus actividades legislativas, (?:ambos |todos )?a partir "
    r"del? ([^:]{3,60}?):(.*?)(?:\.\s|$)", re.I | re.S)
LISTED = re.compile(r"•\s*([A-ZÁÉÍÓÚÑ][^,•]{3,80}?), (?:de |del )([^;•.]{2,60}?)(?:;| y\b|\.|$)")


def actas(page):
    """[(sitting ISO, text)] of the issue's Proyecto(s) de Acta."""
    out = []
    for (_k, _n), block in sorted(mxa._blocks(page, ("ProyectodeActa",)).items()):
        text = mxa.text_of(block)
        m = re.search(r"celebrada el\s+" + mxa.WEEKDAY + r"\s+(\d{1,2}\s+de\s+[a-záéíóú]+\s+de\s+\d{4})",
                      text, re.I)
        sitting = mxa.spanish_date(m.group(1)) if m else None
        if sitting:
            out.append((sitting, text))
    return out


def seat_events(page, url):
    """[{name, party, event, effective, sitting, seat, text, url}] narrated by
    the issue's actas."""
    out = []
    for sitting, text in actas(page):
        year = sitting[:4]
        for m in PROTESTA.finditer(text):
            out.append({"name": m.group(1).strip(), "party": None, "event": "protesta",
                        "effective": sitting, "sitting": sitting, "seat": m.group(2).strip(),
                        "text": m.group(0)})
        for m in LICENCIA.finditer(text):
            seat = re.search(r"como diputad[oa] electa? en (?:el |la )?(.+?),\s*$", m.group(3) or "")
            out.append({"name": m.group(1).strip(), "party": m.group(2).strip(),
                        "event": "licencia", "effective": spoken_date(m.group(4), year),
                        "sitting": sitting, "seat": seat.group(1) if seat else None,
                        "text": m.group(0)})
        for m in REINCORPORA.finditer(text):
            out.append({"name": m.group(1).strip(), "party": m.group(2).strip(),
                        "event": "reincorporacion", "effective": spoken_date(m.group(3), year),
                        "sitting": sitting, "seat": None, "text": m.group(0)})
        for m in REINCORPORAN.finditer(text):
            when = spoken_date(m.group(1), year)
            for who, party in LISTED.findall(m.group(2)):
                out.append({"name": who.strip(), "party": party.strip(),
                            "event": "reincorporacion", "effective": when, "sitting": sitting,
                            "seat": None, "text": m.group(0)[:600]})
    for e in out:
        e["url"] = url
        e["text"] = re.sub(r"\s+", " ", e["text"]).strip()[:800]
    return out


def store_seat_events(conn, events, members, today):
    n = 0
    for e in events:
        key = hashlib.sha1("{0}|{1}|{2}".format(name_key(e["name"]), e["event"], e["effective"] or
                                                e["sitting"]).encode("utf-8")).hexdigest()[:16]
        conn.execute(
            "INSERT INTO mx_seat_events (event_key, legislature, member_key, name, party, event, "
            "effective, sitting, seat, text, url, first_seen, last_seen) VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(event_key) DO UPDATE SET "
            "member_key=COALESCE(excluded.member_key, mx_seat_events.member_key), "
            "last_seen=excluded.last_seen",
            (key, LEGISLATURE, members.get(name_key(e["name"])), e["name"], e["party"], e["event"],
             e["effective"], e["sitting"], e["seat"], e["text"], e["url"], today, today))
        n += 1
    return n


# --- SITL curricula --------------------------------------------------------------------

def curricula(page):
    """The curricula's public fields: principio, entidad, distrito, curul,
    suplente and the commissions with the post held (from the commission
    link's words: 'Justicia (Secretaría)')."""
    t = page or ""

    def field(label):
        m = re.search(label + r"\s*:?\s*(?:</[a-z0-9]+>\s*)*<b>\s*(.*?)\s*</b>", t, re.I | re.S)
        return mxa.text_of(m.group(1)) or None if m else None

    comms = []
    for comt, words in re.findall(r'integrantes_de_comision\w*\.php\?comt=(\d+)"[^>]*>(.*?)</a>', t, re.S):
        w = mxa.text_of(words).replace("\xad", "")
        m = re.match(r"(.+?)\s*\(([^)]+)\)\s*$", w)
        comms.append({"name": (m.group(1) if m else w).strip(), "role": m.group(2).strip() if m else None,
                      "comt": int(comt)})
    return {"principio": field(r"Principio de elecci(?:&oacute;|ó)n"), "entidad": field("Entidad"),
            "distrito": field("Distrito") or field(r"Circunscripci(?:&oacute;|ó)n"),
            "curul": field("Curul"), "suplente": field("Suplente"), "commissions": comms}


def profiles_due(conn, today, days=PROFILE_DAYS):
    row = conn.execute("SELECT MAX(read_on) FROM mx_profiles").fetchone()
    if not row or not row[0]:
        return True
    return (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(row[0][:10])).days >= days


def read_profiles(conn, client, today, budget, dry_run=False, log=print):
    """Each sitting deputy's curricula, oldest-read first, within `budget`.
    Returns (read, listed, gaps)."""
    rows = conn.execute(
        "SELECT m.member_key, m.dipt FROM mx_members m LEFT JOIN mx_profiles p "
        "ON p.member_key = m.member_key WHERE m.legislature = ? "
        "AND m.last_seen = (SELECT MAX(last_seen) FROM mx_members WHERE legislature = ?) "
        "ORDER BY COALESCE(p.read_on, ''), m.dipt", (LEGISLATURE, LEGISLATURE)).fetchall()
    read, gaps = 0, []
    for key, dipt in rows:
        if budget.exhausted():
            log(budget.disclose("curricula", read))
            break
        url = "{0}curricula.php?dipt={1}".format(SITL, dipt)
        try:
            raw = client.get_bytes(url, FEED, "sitl-curricula-{0}".format(dipt))
        except FetchError as exc:
            gaps.append("curricula of {0} unreadable: {1}".format(key, str(exc)[:80]))
            if len(gaps) >= 3:
                break
            continue
        try:
            page = raw.decode("utf-8")
        except UnicodeDecodeError:
            page = raw.decode("cp1252", errors="replace")
        got = curricula(page)
        if not any(got[k] for k in ("principio", "entidad", "curul")):
            gaps.append("curricula of {0} carried none of its fields (layout changed?)".format(key))
            if len(gaps) >= 3:
                break
            continue
        read += 1
        if not dry_run:
            conn.execute(
                "INSERT INTO mx_profiles (member_key, principio, entidad, distrito, curul, suplente, "
                "commissions, url, read_on, first_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(member_key) DO UPDATE SET principio=excluded.principio, "
                "entidad=excluded.entidad, distrito=excluded.distrito, curul=excluded.curul, "
                "suplente=excluded.suplente, commissions=excluded.commissions, url=excluded.url, "
                "read_on=excluded.read_on",
                (key, got["principio"], got["entidad"], got["distrito"], got["curul"],
                 got["suplente"], json.dumps(got["commissions"], ensure_ascii=False), url, today,
                 today))
            if read % 25 == 0:
                conn.commit()
    if not dry_run:
        conn.commit()
    return read, len(rows), gaps


# --- the run ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=300.0,
                    help="for the Gaceta walk and the proposiciones")
    ap.add_argument("--profiles", action="store_true",
                    help="also SITL curricula, when {0} days have passed".format(PROFILE_DAYS))
    ap.add_argument("--profile-budget-seconds", type=float, default=PROFILE_BUDGET_S)
    ap.add_argument("--backlog-seconds", type=float, default=BACKLOG_BUDGET_S,
                    help="for the older issues' proposiciones, back to {0} (0: none)".format(OLDER_FROM))
    ap.add_argument("--dry-run", action="store_true", help="fetch and count; store nothing")
    ap.add_argument("--backlog-only", action="store_true",
                    help="the older issues' proposiciones only (the history backfill): no "
                         "agenda, no recent walk, no seat changes, no profiles")
    ap.add_argument("--shard", help="K/N with --backlog-only: the days whose ordinal is K mod N")
    ap.add_argument("--floor", default=OLDER_FROM,
                    help="with --backlog-only: ask back to this day (default {0}; 2009-09-01 reads the LXI, whose "
                         "anexos stay owed until their layout is read)".format(OLDER_FROM))
    args = ap.parse_args(argv)
    shard = None
    if args.shard:
        m = re.fullmatch(r"(\d+)/(\d+)", args.shard.strip())
        if not m or not int(m.group(1)) < int(m.group(2)):
            ap.error("--shard is K/N with K < N")
        shard = (int(m.group(1)), int(m.group(2)))
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    mx_store.ensure_schema(conn)
    cs.ensure_schema(conn, (CC,))
    client = make_client(args.raw_dir)
    if not args.dry_run:
        fixed = fix_dates(conn)
        if fixed:
            print("mx-gaceta: {0} proposición(es) re-dated to their anexo's issue".format(fixed))
    run = cs.Run(CC, conn, client, today, today, drain.Budget(args.budget_seconds),
                 cs.load_taxonomies(CC), dry_run=args.dry_run)
    if args.backlog_only:
        asked = read_backlog(run, client, drain.Budget(args.backlog_seconds), floor=args.floor, shard=shard)
        if not args.dry_run:
            conn.commit()
        print("mx-gaceta: backlog only{0}: {1} older day(s) asked back to {2}, {3} proposición(es) "
              "on our ground, {4} gap(s)".format(" (shard {0}/{1})".format(*shard) if shard else "",
                                                 asked, args.floor, run.questions, run.gaps))
        conn.close()
        return 3 if run.gaps else 0
    # 1. The agenda (and the walk every other reader uses).
    if args.dry_run:
        got = mxa.fetch(client, today, agenda.FETCH_DAYS)
        for g in got.gaps:
            run.gap("agenda: " + g)
        print("mx-gaceta: agenda {0} point(s), reaching {1} (dry run)".format(
            len(got.points), got.horizon or "no dated point ahead"))
    else:
        n_pts, n_ground, n_gaps = agenda.collect(conn, CC, client, today, mod=mxa)
        run.gaps += n_gaps
        print("mx-gaceta: agenda {0} point(s), {1} on our ground".format(n_pts, n_ground))
    issues = dict(mxa.ISSUES)
    # 2. Proposiciones.
    read_proposiciones(run, client, issues)
    # 2b. The older issues' proposiciones, on their own clock.
    if args.backlog_seconds > 0:
        before = run.questions
        asked = read_backlog(run, client, drain.Budget(args.backlog_seconds))
        print("mx-gaceta: backlog: {0} older day(s) asked back to {1}, {2} proposición(es) on our "
              "ground".format(asked, OLDER_FROM, run.questions - before))
    # 3. Seat changes.
    members = members_by_name(conn)
    events = []
    for iso, (url, page) in sorted(issues.items()):
        events += seat_events(page, url)
    if not args.dry_run:
        store_seat_events(conn, events, members, today)
        conn.commit()
    matched = sum(1 for e in events if members.get(name_key(e["name"])))
    print("mx-gaceta: {0} seat change(s) in the actas ({1} protesta, {2} licencia, {3} "
          "reincorporación), {4} matched to a deputy".format(
              len(events), sum(e["event"] == "protesta" for e in events),
              sum(e["event"] == "licencia" for e in events),
              sum(e["event"] == "reincorporacion" for e in events), matched))
    # 4. Profiles, when due.
    if args.profiles:
        if profiles_due(conn, today):
            got, listed, pgaps = read_profiles(conn, client, today,
                                               drain.Budget(args.profile_budget_seconds),
                                               args.dry_run)
            for g in pgaps:
                run.gap(g)
            print("mx-gaceta: {0} of {1} curricula read{2}".format(
                got, listed, "; the rest next run" if got < listed else ""))
        else:
            print("mx-gaceta: curricula read within {0} days; not due".format(PROFILE_DAYS))
    print("mx-gaceta: {0} Gaceta issue(s), {1} proposición(es) on our ground{2}; {3} gap(s){4}."
          .format(len(issues), run.questions, " (dry run, nothing stored)" if args.dry_run else "",
                  run.gaps, "; stopped by the time budget, the rest next run" if run.stopped else ""))
    if not args.dry_run:
        if not run.gaps:
            cs.stamp(conn, cs.heartbeat(CC), today, "step heartbeat: tools/mx_gaceta.py")
        conn.commit()
    conn.close()
    if run.gaps:
        return 3 if (issues or run.questions) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
