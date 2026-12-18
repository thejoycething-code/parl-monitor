#!/usr/bin/env python3
"""Mexico, Cámara de Diputados: speeches in the plenary, from the Crónica
Parlamentaria's versiones estenográficas and Diario de los Debates on
cronica.diputados.gob.mx (29 October 2026: Chris, "Extend Mexico ..."). RUNS
ON GITHUB'S RUNNERS ONLY, as a step of jobs/mx-collect.sh in the fortnightly
mx-weekly.yml run: the Chamber's hosts refuse UK addresses, the Mac Mini's too
(X9, docs/mexico-scope.md).

    python3 tools/mx_chamber.py                          # the weekly step
    python3 tools/mx_chamber.py --dry-run --db /tmp/mx.db
    python3 tools/mx_chamber.py --samples DIR            # the one-off sample fetch
    python3 tools/mx_chamber.py --reclassify             # offline, after taxonomy-es changes

WHAT A RUN DOES (every request through src/http.HttpClient wrapped by
src/robots_guard, the project UA, robots.txt asked ON THE RUNNER for every
host and redirect hop; an unreachable robots.txt or a 5xx is Disallow for the
host, the house rule):

  1. FINDS THE RECORD. The Crónica's home page and at most INDEX_PAGES index
     pages it links whose words name the versión estenográfica or the Diario de
     los Debates (remembered in data/mx-chamber-state.json, so a later run asks
     only the index pages, not the home page). Every link on them that carries
     a sitting date (yyyymmdd in its path, or '3 de noviembre de 2026' in its
     text) is a sitting document. No URL pattern is assumed: the Crónica could
     not be read from anywhere we run until a runner reads it.
  2. READS EACH SITTING ONCE. Documents dated from the window's start (the
     first run: chamber_store.FIRST_RUN_FROM; then 21 days back), not read yet
     (mx_record_reads, doc 'cronica/<path>'), oldest first; then the older
     unread sittings of the LXVI (from LXVI_FROM) newest first; at most
     MAX_DOCS a run and within the time budget: incremental after the first run, and the
     raw archive keeps every page (data/raw/<date>/mx-chamber_*).
  3. SPLITS SPEECHES. Fitted to the second sample (run 40957297719, 29 October
     2026): the home page is two frames, /indice.html and /hoy.html, and
     /hoy.html lists every sitting's versión estenográfica as /Ve<dd><mon><yyyy>
     .html ('Ve27oct2026-V.html', the evening sitting; forums and '-Movil'
     copies left out), so the walk stops there. A turn is a paragraph opening
     with its speaker in bold ('<p><b>La diputada María Alemán Muñoz
     Castillo:</b> ...', the colon at times after '(17:31 horas)' or
     missing); the presidency and the secretaries ('La presidenta diputada
     ...', 'La secretaria diputada ...') and senators in Congreso General
     sittings are never stored, and a deputy's speech the chair interrupts
     briefly is kept whole. The debate is the record's own index entry the
     paragraph's anchor points at ('<a name="ofi">' -> 'Lectura al oficio
     ...'), else the nearest heading; an entry naming a speaker ('Diputada
     Ana Lucia Riojas Martínez, SP') gives that speaker's party. Each speech is classified on its own words,
     passage by passage (src/chamber_store.classify_speech: tier 1 in a
     passage, or tier 2 when its debate's title is tier 1), and stored in
     mx_speeches when on our ground. The speaker is matched to mx_members on
     the words of the name in any order (tools/mx_gaceta.name_key), never
     guessed; party AT THE SPEECH is what the record prints in brackets, else
     the deputy's stored party.

THE SAMPLE FETCH (--samples DIR). Nothing here could be read from the laptop
or the Mini, and archive copies and mirrors are out. The first sample (run
40945804392, 29 October 2026) showed the Crónica's home page is a shell of two
iframes (/indice.html, the index; /hoy.html, the day's record), which discovery
now follows, and that every web.diputados.gob.mx path is one Angular shell whose
data comes from a JSON API named in its main bundle. --samples asks robots.txt
and then at most SAMPLE_MAX pages (one a second per host, five minutes): the
Crónica's home, its frames and the index pages they link (six at most), the
three newest sitting documents they list; the web shell, the main.<hash>.js it
names, the API URLs found in it (api-candidates.json) and one response each for
committees, a committee's members, its agenda, the grupos de amistad and the
declaraciones, each only where robots.txt allows that host and path. Written
with an index.json to DIR: the mx-weekly.yml job `samples` (input
samples_only), a three-day artifact; it touches no store and commits nothing.
Declarations are kept as their links, headings and JSON field names only
(never values: a declaration may list relatives, which are never stored).

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could and
recorded gaps; 1: nothing usable.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmllib
import importlib.util
import json
import os
import re
import sys
import urllib.parse
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db, drain, mx_store  # noqa: E402
from src import sweep  # noqa: E402  (daily sweeps, 16 December 2026)
from src.http import FetchError  # noqa: E402

CC = "mx"
FEED = "mx-chamber"
CRONICA = "https://cronica.diputados.gob.mx/"
STATE = os.path.join(ROOT, "data", "mx-chamber-state.json")
LOOKBACK_DAYS = 21
INDEX_PAGES = 6         # frame and index pages asked a run (besides the home page)
MAX_DOCS = 80           # sitting documents read a run; the time budget is the real bound
# THE BACKLOG (13 November 2026, thread "Restore Mexico speeches and questions").
# The first run (7 November) read 8 of the 36 sittings since 1 September and
# stopped at the old cap of 8; the next run's window starts 21 days back, so
# the 28 sittings between 15 September and mid-October would never have been
# asked again, and at 8 a fortnight the cap could not keep up with a chamber
# that sits three times a week. Now every run reads the window's unread
# sittings oldest first, then every older unread sitting of the LXVI (from
# LXVI_FROM) newest first, until the cap or the clock stops it. The 8 read on
# 7 November took 16 seconds of a 300-second budget.
LXVI_FROM = "2024-09-01"
# Back to the LXV (5 December 2026, history probe run 47498237596): /hoy.html
# lists the sittings from mid-2021 on (60 in 2021, then 90 to 120 a year) in
# the same Ve<dd><mon><yyyy> form; the LXIV's (2018-21) are not in it. Each
# speaker is matched to the deputies of the sitting's own legislature.
HISTORY_FROM = "2021-09-01"
# The LXIV (2018-21) is not in /hoy.html: the Crónica's index (/indice.html,
# probe of 5 December 2026) links "Versiones estenográficas" at
# /Estenografia/index.html and "Diario de los Debates Versiones HTML" at
# /DDebates/index.html. Those list the legislatures ('64/index.html' for the
# LXIV, mx-weekly raw archive of 5 December 2026); a legislature's page lists
# its periods ('1er/1P/Ord/index.html', link text 'Primer Periodo Ordinario'),
# and the periods list the sittings. So the walk follows only pages under the
# LXIV's own folder ('/64/'), breadth first, at most LXIV_INDEX_PAGES pages per
# index, and keeps the dated documents from LXIV_FROM to HISTORY_FROM. The
# versiones estenográficas come first; the Diario adds only days they lack (no
# sitting read twice). Found documents are remembered in the state file; the
# backlog then reaches them after the LXV, newest first. A layout the reader
# does not know shows as a 'layout not recognised' gap, never a silent skip.
LXIV_FROM = "2018-09-01"
LXIV_INDEXES = (CRONICA + "Estenografia/index.html", CRONICA + "DDebates/index.html")
LXIV_FOLDER = "64"
LXIV_INDEX_PAGES = 120
# Back to 2009 (13 December 2026, Chris: "keep going ... closing gaps"; the
# Chamber's votes are stored from the LXI on). The same two indexes list the
# older legislatures: the versiones estenográficas under 'LXIII/', 'LXII/',
# 'LXI/', the Diario de los Debates under '63/', '62/', '61/' (mx-weekly raw
# archive of 6 December 2026). One legislature is walked per run, at most
# LXIV_INDEX_PAGES pages per index, and its documents remembered
# (state['docs_<n>']); a legislature whose walk finds no dated document is
# a gap, tried again on the next run, and given up after OLDER_TRIES.
OLDER = ((63, ("63", "LXIII"), "2015-09-01", "2018-09-01"),
         (62, ("62", "LXII"), "2012-09-01", "2015-09-01"),
         (61, ("61", "LXI"), "2009-09-01", "2012-09-01"))
OLDER_TRIES = 3
RECENT_DAYS = 60       # a listing page with a sitting this recent ends the walk
HOST_DELAY = 1.0        # one a second per host, as the Chamber's other readers (no 429 met)
SAMPLE_MAX = 20
SAMPLE_BUDGET_S = 300.0

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11,
          "diciembre": 12}
MON3 = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8,
        "sep": 9, "oct": 10, "nov": 11, "dic": 12}
INDEX_WORDS = ("estenogr", "diario de los debates", "ddebates", "versiones", "sesiones")

# 'La diputada María Pérez López (Morena):', 'El diputado Juan Ruiz (desde la curul):',
# 'La presidenta diputada Kenia López Rabadán:', 'La secretaria diputada ...:'.
SPEAKER = re.compile(
    r"^(?P<art>El|La)\s+(?P<role>(?:vice)?president[ea]\s+|secretari[oa]\s+)?"
    r"(?P<title>diputad[oa]|senador[a]?|ciudadan[oa]|licenciad[oa]|maestr[oa]|doctor[a]?)\s+"
    r"(?P<name>[A-ZÁÉÍÓÚÑÜ][\wÁÉÍÓÚÑÜáéíóúñü.'-]*(?:\s+(?:de\s+la\s+|de\s+los\s+|del\s+|de\s+|y\s+)?"
    r"[A-ZÁÉÍÓÚÑÜ][\wÁÉÍÓÚÑÜáéíóúñü.'-]*){1,6})\s*(?:\((?P<paren>[^)]{1,60})\))?\s*:\s*(?P<rest>.*)$",
    re.S)
# The chair's call: 'Tiene la palabra la diputada María Pérez López, del Grupo
# Parlamentario de Morena' -- the party the record gives a speaker who has none
# in brackets.
CALL = re.compile(r"(?i)(?:tiene|tendr[aá]|se concede|se le concede|ha pedido)\s+(?:ahora\s+|tambi[eé]n\s+)?"
                  r"(?:el uso de\s+)?la\s+palabra[^.;:]{0,60}?\b(?:el|la)\s+diputad[oa]\s+([^,.;]{5,80}),\s+"
                  r"(?:del\s+Grupo\s+Parlamentario\s+(?:de\s+|del\s+)?(?:la\s+|el\s+)?|de\s+|del\s+)([^,.;]{2,60})")
NOT_PARTY = re.compile(r"(?i)desde (?:la )?curul|desde su curul|en tribuna|continúa|continua|"
                       r"interviene")


def _mx_gaceta():
    """tools/mx_gaceta.py, for its client (the TLS chain the Chamber's hosts
    leave out) and its name matching: one module owns both."""
    name = "mx_gaceta"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", "mx_gaceta.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def make_client(raw_dir=None):
    mg = _mx_gaceta()
    client = mg.make_client(raw_dir)
    for host in ("cronica.diputados.gob.mx", "web.diputados.gob.mx", "www.diputados.gob.mx"):
        client.set_host_throttle(host, HOST_DELAY)
    return client


# --- text ----------------------------------------------------------------------------

def decode(data):
    """The Chamber mixes UTF-8 and Latin-1 pages; a line-by-line fallback,
    as the vote lists need (docs/mexico-scope.md)."""
    if isinstance(data, str):
        return data
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        out = []
        for ln in data.split(b"\n"):
            try:
                out.append(ln.decode("utf-8"))
            except UnicodeDecodeError:
                out.append(ln.decode("latin-1"))
        return "\n".join(out)


def links(page, base):
    """[(absolute url, text)] for every <a href> in page order."""
    out = []
    for attrs, inner in re.findall(r"(?is)<a\b([^>]*)>(.*?)</a>", page or ""):
        m = re.search(r"""(?i)href\s*=\s*["']([^"']+)["']""", attrs)
        if not m:
            continue
        href = htmllib.unescape(m.group(1)).strip()
        if not href or href.startswith(("#", "mailto:", "javascript:")):
            continue
        out.append((urllib.parse.urljoin(base, href), " ".join(
            htmllib.unescape(re.sub(r"<[^>]+>", " ", inner)).split())))
    return out


def _fold(text):
    return _mx_gaceta().fold(text)


def date_of(url, text=""):
    """The sitting date a document link carries: yyyymmdd in its path
    (…/2026/oct/20261028.html, …-20261028-I.html), '28 de octubre de 2026' in
    its text, or …/2026/oct/28… pieces. None if none."""
    path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
    # The Crónica's own names (sample of 29 October 2026): /Ve28oct2026.html,
    # /Ve27oct2026-V.html (the evening sitting).
    m = re.search(r"(?i)(?<![a-z\d])Ve(\d{1,2})(ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)(20\d{2})", path)
    if m:
        try:
            return datetime.date(int(m.group(3)), MON3[m.group(2).lower()], int(m.group(1))).isoformat()
        except ValueError:
            return None
    for m in re.finditer(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)", path):
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        except ValueError:
            continue
    t = _fold(text)
    m = re.search(r"\b(\d{1,2})\s+de\s+([a-z]+)\s+(?:de|del)\s+(\d{4})\b", t)
    if m and m.group(2) in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def _on_cronica(url):
    return urllib.parse.urlsplit(url).netloc.lower() == "cronica.diputados.gob.mx"


def index_links(page, base=CRONICA):
    """The home page's links to the record's indexes (estenográfica, Diario de
    los Debates), best first; Crónica host only, never a dated document."""
    scored = {}
    for url, text in links(page, base):
        if not _on_cronica(url) or date_of(url, text):
            continue
        words = _fold(text + " " + urllib.parse.unquote(urllib.parse.urlsplit(url).path))
        score = sum(2 if w in _fold(text) else 1 for w in INDEX_WORDS if w in words)
        if score:
            scored[url] = max(score, scored.get(url, 0))
    return [u for u, _s in sorted(scored.items(), key=lambda kv: -kv[1])]


def document_links(page, base):
    """{url: date} for every dated sitting document an index page links
    (HTML only; a PDF of the Diario is left for a later reader)."""
    out = {}
    for url, text in links(page, base):
        if not _on_cronica(url):
            continue
        path = urllib.parse.urlsplit(url).path.lower()
        if os.path.splitext(path)[1] in (".pdf", ".doc", ".docx", ".zip", ".jpg", ".png"):
            continue
        # Forums ('-PARefEnerg-Foro2') are not sittings; '-Movil' is a copy.
        if "foro" in path or "movil" in path:
            continue
        d = date_of(url, text)
        if d:
            out[url.split("#")[0]] = d
    return out


def doc_id(url):
    return "cronica" + urllib.parse.urlsplit(url).path.lower()


# --- speeches ------------------------------------------------------------------------

def _text(fragment):
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).replace("\xa0", " ").split())


# The record's turn (versiones estenográficas, sample of 29 October 2026): a
# paragraph that opens with the speaker in bold, '<p><b>La diputada Ana Lucía
# Riojas Martínez:</b> Muchas gracias ...', the colon sometimes outside the bold
# after the time, '<b>La presidenta diputada ... </b>(17:31 horas): Se abre ...',
# sometimes missing, after an anchor the index links ('<a name="medi"></a>').
LEAD = re.compile(
    r"^(?P<art>El|La)\s+(?P<role>(?:vice)?president[ea]\s+|secretari[oa]\s+)?"
    r"(?P<title>diputad[oa]|senador[a]?|ciudadan[oa]|licenciad[oa]|maestr[oa]|doctor[a]?)\s+"
    r"(?P<name>[A-ZÁÉÍÓÚÑÜ][\wÁÉÍÓÚÑÜáéíóúñü.'-]*(?:\s+(?:de\s+la\s+|de\s+los\s+|del\s+|de\s+|y\s+)?"
    r"[A-ZÁÉÍÓÚÑÜ][\wÁÉÍÓÚÑÜáéíóúñü.'-]*){1,6})\s*(?:\((?P<paren>[^)]{1,60})\))?\s*:?\s*$")
TIME_PAREN = re.compile(r"^\(\s*\d{1,2}:\d{2}\s*horas?\s*\)\s*")
PARTIES = (("morena", "Morena"), ("accion nacional", "PAN"), ("revolucionario institucional", "PRI"),
           ("verde ecologista", "PVEM"), ("partido del trabajo", "PT"), ("movimiento ciudadano", "MC"),
           ("revolucion democratica", "PRD"), ("encuentro social", "PES"),
           ("partido verde", "PVEM"))
PARTY_CODES = {"morena": "Morena", "pan": "PAN", "pri": "PRI", "pvem": "PVEM", "pt": "PT", "mc": "MC",
               "pmc": "MC", "prd": "PRD", "pes": "PES", "sp": "SP"}


def paragraphs(page):
    """[{text, heading, anchors, lead, rest}] of a record page, in order: each
    <p>, heading or leaf block. `lead` is the bold opening of a paragraph (the
    speaker, in the record's turns) and `rest` the words after it; a heading is
    an <h1-6>, a centred or bold-only paragraph, or a short line in capitals."""
    body = re.sub(r"(?is)<(script|style|head|title)\b.*?</\1>", " ", page or "")
    out = []
    # Leaf blocks only: a <p>, heading or item, or a <div>/<td> holding no
    # other block (a container <div> around the whole record must not swallow it).
    found = [m for m in re.finditer(r"(?is)<(h[1-6]|p|li)\b([^>]*)>(.*?)</\1>", body)]
    found += [m for m in re.finditer(
        r"(?is)<(div|td)\b([^>]*)>((?:(?!<(?:p|div|h\d|li|table|td)\b).)*?)</\1>", body)]
    found.sort(key=lambda m: m.start())
    end = -1
    for m in found:
        if m.start() < end:
            continue
        end = m.end()
        tag, attrs, inner = m.group(1).lower(), m.group(2), m.group(3)
        text = _text(inner)
        if not text:
            continue
        anchors = re.findall(r"""(?is)<a\b[^>]*\bname\s*=\s*["']?([^"'\s>]+)""", inner)
        stripped = re.sub(r"(?is)^\s*(?:<a\b[^>]*>\s*</a>\s*|<span\b[^>]*>\s*)*", "", inner)
        lead = rest = None
        bm = re.match(r"(?is)<(b|strong)\b[^>]*>(.*?)</\1>(.*)$", stripped)
        if bm:
            lead, rest = _text(bm.group(2)), _text(bm.group(3))
        bold_only = bool(bm) and not rest and len(text) < 200
        centred = "center" in attrs.lower()
        letters = [c for c in text if c.isalpha()]
        caps = len(letters) >= 8 and sum(c.isupper() for c in letters) / len(letters) > 0.85
        is_turn = bool((lead and LEAD.match(lead.rstrip())) or SPEAKER.match(text))
        heading = tag.startswith("h") or ((bold_only or centred or caps) and len(text) <= 240
                                          and not is_turn)
        out.append({"text": text, "heading": heading, "anchors": anchors, "lead": lead, "rest": rest})
    return out


def toc_of(page):
    """{anchor: title} of the record's own index ('<a href="#ana">Diputada Ana
    Lucia Riojas Martínez, SP</a>')."""
    return {a: _text(t) for a, t in re.findall(r"""(?is)<a\b[^>]*href\s*=\s*["']#([^"']+)["'][^>]*>(.*?)</a>""",
                                                page or "") if _text(t)}


# Any other speaker the record names by office (third sample, 29 October 2026):
# 'La secretaria Laura Itzel Castillo Juárez:' (a minister appearing),
# 'La secretaria María Luisa Mendoza Mondragón:' (the Mesa's secretary in a
# comparecencia), 'El presidente:'. Never stored; it closes the turn before.
OTHER_TURN = re.compile(
    r"^(?:El|La)\s+(?P<office>[a-záéíóúñ]+(?:\s+(?:de|del|la|las|los|[a-záéíóúñ]+)){0,4})"
    r"(?:\s+(?P<name>[A-ZÁÉÍÓÚÑÜ][\wÁÉÍÓÚÑÜáéíóúñü.'-]*(?:\s+(?:de\s+la\s+|de\s+los\s+|del\s+|de\s+|y\s+)?"
    r"[A-ZÁÉÍÓÚÑÜ][\wÁÉÍÓÚÑÜáéíóúñü.'-]*){0,6}))?\s*(?:\([^)]{1,60}\))?\s*:\s*(?P<rest>.*)$", re.S)


def _turn(par):
    """(role group, title, name, paren, words) of a paragraph that opens a turn,
    else None: the bold lead first, then the plain-text form. The bold often
    closes inside the name ('<b>La diputada Gloria Elizabeth</b> Núñez Sánchez:
    Con su venia'; third sample), so the lead and its words are read together
    first; a lead with no colon at all ('<b>La presidenta diputada X </b>Proceda
    ...') is read alone."""
    if par["lead"]:
        joined = TIME_PAREN.sub("", (par["lead"] + " " + (par["rest"] or "")).strip())
        joined = re.sub(r"\s*\(\s*\d{1,2}:\d{2}\s*horas?\s*\)\s*", " ", joined, count=1)
        m = SPEAKER.match(joined)
        if m:
            return m.group("role"), m.group("title"), m.group("name"), m.group("paren"), m.group("rest")
        o = OTHER_TURN.match(joined)
        if o and joined.find(":") <= 120 and not re.search(r"(?i)diputad", o.group("office") or ""):
            return None, "other", o.group("name") or o.group("office"), None, o.group("rest")
        m = LEAD.match(par["lead"].rstrip())
        if m:
            rest = par["rest"] or ""
            paren = m.group("paren")
            rest = TIME_PAREN.sub("", rest)
            pm = re.match(r"^\(([^)]{1,60})\)\s*", rest)
            if pm and not paren:
                paren, rest = pm.group(1), rest[pm.end():]
            return m.group("role"), m.group("title"), m.group("name"), paren, rest.lstrip(" :")
    m = SPEAKER.match(par["text"])
    if m:
        return m.group("role"), m.group("title"), m.group("name"), m.group("paren"), m.group("rest")
    return None


def speeches(page):
    """[{n, speaker, role, paren, debate, called_party, text}] of one sitting's
    record. role: 'chair' (the presidency and the secretaries), 'member' (a
    deputy), 'other' (a senator or a guest in a Congreso General sitting)."""
    mg = _mx_gaceta()
    toc = toc_of(page)
    out, debate, cur, called = [], None, None, {}
    for par in paragraphs(page):
        for a in par["anchors"]:
            title = toc.get(a)
            if not title:
                continue
            sm = re.match(r"(?i)^(?:(?:diputad[oa]|senador[a]?)\s+)?([A-ZÁÉÍÓÚÑÜ][^,]{4,80}),\s*([^,]{2,40})$",
                          title)
            tail = sm.group(2).strip() if sm else ""
            if sm and (party_of(tail) in PARTY_CODES.values() or re.fullmatch(r"[a-záéíóúñ ]{4,30}", tail)):
                # An index entry naming a speaker ('Claudia Ruiz Massieu Salinas,
                # PMC'; 'Merilyn Gómez Pozos, fundamentación'), under the debate.
                if party_of(tail) in PARTY_CODES.values():
                    called.setdefault(mg.name_key(sm.group(1)), tail)
            else:
                debate = title[:240]
        turn = _turn(par)
        if turn:
            role_g, title, name, paren, words = turn
            name = " ".join(name.split())
            role = "chair" if role_g else ("member" if title.lower().startswith("diputad") else "other")
            cur = {"n": len(out) + 1, "speaker": name, "role": role,
                   "paren": (paren or "").strip() or None, "debate": debate,
                   "called_party": _called(called, mg.name_key(name)) if role == "member" else None,
                   "parts": [(words or "").strip()]}
            out.append(cur)
            if role == "chair":
                for who, party in CALL.findall(words or ""):
                    if known_party(party):
                        called[mg.name_key(who)] = known_party(party)
            continue
        if par["heading"] and not par["anchors"]:
            if not re.fullmatch(r"[-o0\s]+", par["text"]):
                debate = par["text"][:240]
            cur = None
            continue
        if cur is not None:
            cur["parts"].append(par["text"])
    for sp in out:
        sp["text"] = "\n".join(p for p in sp.pop("parts") if p)
    return _resume(out)


RESUME_CHAIR_CHARS = 400


def _resume(turns):
    """A deputy's speech the chair interrupts ('Permítame, diputada ...
    Continúe') is one speech: a member's turn that follows a short chair turn
    following the same member's turn in the same debate joins it."""
    out = []
    for t in turns:
        if (t["role"] == "member" and len(out) >= 2 and out[-1]["role"] == "chair"
                and len(out[-1]["text"]) <= RESUME_CHAIR_CHARS and out[-2]["role"] == "member"
                and out[-2]["speaker"] == t["speaker"] and out[-2]["debate"] == t["debate"]):
            out[-2]["text"] = out[-2]["text"] + "\n" + t["text"]
            continue
        out.append(t)
    return out


def _called(called, key):
    """The party the chair or the index gave this speaker: the same words, or
    the call's words all in the speaker's ('Elena Segura Trejo' called, 'Elena
    Edith Segura Trejo' speaks), one candidate only."""
    if key in called:
        return called[key]
    words = set(key.split())
    hits = {p for k, p in called.items() if len(k.split()) >= 2 and set(k.split()) <= words}
    return hits.pop() if len(hits) == 1 else None


def known_party(text):
    """party_of, but only a party the house knows (never a committee's name)."""
    got = party_of(text)
    return got if got in PARTY_CODES.values() else None


def party_of(paren):
    """The party the record names, short: brackets ('Morena', 'PAN'), an index
    entry's code ('SP', 'PVEM') or the chair's 'del Grupo Parlamentario del
    Partido Verde Ecologista de México'; never a stage direction ('desde la
    curul') or a time."""
    if not paren or NOT_PARTY.search(paren) or re.search(r"\d{1,2}:\d{2}", paren):
        return None
    code = PARTY_CODES.get(_fold(paren).strip(" ."))
    if code:
        return code
    folded = _fold(paren)
    for words, short in PARTIES:
        if words in folded:
            return short
    return paren if len(paren) <= 30 else None


# SPEECHES WITH NO PARTY (16 December 2026, 243 stored): the record printed
# none and the speaker's name did not key to the legislature's member list
# ("Manuel Rafael Huerta Ladrón de Guevara" is "Huerta Ladrón de Guevara Manuel
# R." there), or the member list has no party for them. Filled offline on every
# run: the one member of the sitting's legislature whose name words (initials
# for abbreviations) all appear in the speaker's, with that member's party, else
# the group they voted with most often. Several candidates or none: left empty.
_NAME_STOP = {"de", "la", "del", "y", "los", "las"}


def _name_words(name):
    return [w for w in re.split(r"[\s,]+", _fold(name or "")) if w and w not in _NAME_STOP]


def _one_off(a, b):
    """True when a and b (5+ letters) differ by one letter changed, added or
    dropped: the record's typos ("Zarmora", "Barreras", "Cerillo")."""
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1 or a == b:
        return a == b
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def _has(word, words):
    return word in words or any(_one_off(word, x) for x in words)


def _same_person(member, speaker):
    words = set(_name_words(speaker))
    full = fuzzy = 0
    for w in _name_words(member):
        if w.endswith(".") or w in ("ma", "j"):
            if not any(x.startswith(w.rstrip(".")[:1]) for x in words):
                return False
        elif w in words:
            full += 1
        elif _has(w, words) and not fuzzy:          # one typo per name at most
            fuzzy = 1
            full += 1
        else:
            return False
    return full >= 3 or (full >= 2 and full == len(_name_words(speaker)) - 1)


def _named_by(member, speaker):
    """_same_person, or every word of the speaker's (3 or more) is in the
    member's longer name ("Porfirio Muñoz Ledo" in "Muñoz Ledo y Lazo de la
    Vega Porfirio Alejandro"), one typo allowed."""
    if _same_person(member, speaker):
        return True
    sw, mw = _name_words(speaker), set(_name_words(member))
    off = [w for w in sw if w not in mw]
    return len(sw) >= 3 and len(off) <= 1 and all(_has(w, mw) for w in off)


def _by_surnames(member, speaker):
    """The record misprints a given name ("María Luis Sánchez Meza", "Nora
    Lilia Oropeza Olguín", "José Fernando Rodolfo Fernández Noroña"): the
    member list's two surnames (its first two words) are the speaker's last
    two, and one given name starts the same (4 letters) as one of the
    member's. 18 December 2026."""
    mw, sw = _name_words(member), _name_words(speaker)
    if len(sw) == 2 and len(mw) >= 3:
        return mw[:2] == sw     # surnames only ("Vázquez González"): one member of the legislature only
    if len(mw) < 3 or len(sw) < 3 or mw[:2] != sw[-2:]:
        return False
    return any(len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4] for a in sw[:-2] for b in mw[2:])


def fill_parties(conn):
    """Speeches with no party given the one matching member's (see above).
    Returns how many were filled."""
    leg_of = _mx_gaceta().mxa.leg_of
    try:
        rows = conn.execute("SELECT speech_id, date, speaker, person_id FROM mx_speeches WHERE chamber = "
                            "'Cámara de Diputados' AND (party IS NULL OR party = '')").fetchall()
    except Exception:                               # noqa: BLE001
        return 0
    lists, filled = {}, 0
    for sid, date, speaker, person in rows:
        leg = leg_of(date)
        if leg not in lists:
            lists[leg] = conn.execute("SELECT member_key, name, party FROM mx_members WHERE legislature = ?",
                                      (leg,)).fetchall()
        hits = {k: p for k, n, p in lists[leg] if (k == person if person else _named_by(n, speaker))}
        if not hits and not person:     # a senator in the Comisión Permanente
            if ("sen", leg) not in lists:
                try:
                    lists[("sen", leg)] = conn.execute("SELECT member_key, name, party FROM mx_sen_members "
                                                       "WHERE legislature = ?", (leg,)).fetchall()
                except Exception:                   # noqa: BLE001
                    lists[("sen", leg)] = []
            hits = {k: p for k, n, p in lists[("sen", leg)] if _named_by(n, speaker) and p}
        if not hits and not person:
            # Surnames alone, one member of the legislature only.
            hits = {k: p for k, n, p in lists[leg] if _by_surnames(n, speaker)}
            if len(hits) != 1:
                hits = {}
        if not hits or len(set(hits.values())) != 1:     # one member (or one listed twice, one party)
            continue
        key, party = sorted(hits.items())[0]
        if not party:
            got = conn.execute("SELECT v.party, COUNT(*) FROM mx_votes v JOIN mx_divisions d USING (division_key) "
                               "WHERE v.member_key = ? AND d.legislature = ? AND v.party IS NOT NULL AND v.party "
                               "<> '' GROUP BY 1 ORDER BY 2 DESC LIMIT 1", (key, leg)).fetchone()
            party = got[0] if got else None
        if party:
            conn.execute("UPDATE mx_speeches SET party = ? WHERE speech_id = ?", (party, sid))
            filled += 1
    if filled:
        conn.commit()
    return filled


def member_parties(conn, legislature=None):
    try:
        return {k: p for k, p in conn.execute(
            "SELECT member_key, party FROM mx_members WHERE legislature = ?",
            (legislature or _mx_gaceta().LEGISLATURE,)).fetchall()}
    except Exception:                               # noqa: BLE001
        return {}


# --- state ---------------------------------------------------------------------------

def load_state(path=None):
    try:
        with open(path or STATE, encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state, path=None):
    path = path or STATE
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")


# --- the run -------------------------------------------------------------------------

def _get(run, url, slug, what):
    try:
        return decode(run.client.get_bytes(url, FEED, slug))
    except FetchError as exc:
        if cs.not_found(exc):
            run.log("  mx-chamber: {0} answered 404 ({1})".format(what, url))
        else:
            run.gap("{0} not read: {1}".format(what, str(exc)[:160]))
        return None


def frames(page, base):
    """The <iframe>/<frame> pages a page embeds, on the Crónica's host. The
    Crónica's home page is a shell (sample of 29 October 2026): its index is
    the frame /indice.html and the day's record the frame /hoy.html."""
    out = []
    for m in re.finditer(r"(?is)<i?frame\b[^>]*?\bsrc\s*=\s*[\"']([^\"']+)[\"']", page or ""):
        u = urllib.parse.urljoin(base, htmllib.unescape(m.group(1)).strip())
        if _on_cronica(u) and u not in out:
            out.append(u)
    return out


def discover(get, home, home_url=CRONICA, limit=INDEX_PAGES, recent=None):
    """Walk from the home page through its frames and the index links they
    carry, at most `limit` pages besides the home page, breadth first.
    `get(url, slug)` returns a page or None. Returns (indexes asked, {url: date})."""
    queue = frames(home, home_url) + index_links(home, home_url)
    docs = document_links(home, home_url)
    asked, listing = [], []
    while queue and len(asked) < limit:
        url = queue.pop(0)
        if url in asked or url.rstrip("/") == home_url.rstrip("/"):
            continue
        asked.append(url)
        page = get(url, "index-{0}".format(len(asked)))
        if page is None:
            continue
        got = document_links(page, url)
        docs.update(got)
        if got:
            listing.append(url)
        # The frame /hoy.html lists every sitting of the legislature (sample of
        # 29 October 2026): once a page lists a sitting of the last RECENT_DAYS,
        # the walk stops there.
        if recent is not None and any(d >= recent for d in got.values()):
            break
        for u in frames(page, url) + index_links(page, url):
            if u not in asked and u not in queue:
                queue.append(u)
    return listing, docs


def find_documents(run, state):
    """{url: date} of the sitting documents the indexes list now. The first
    run (or after a layout miss) walks from the home page through its frames;
    later runs ask the remembered index pages only."""
    indexes = list(state.get("indexes") or [])

    def get(url, slug):
        return _get(run, url, slug, "a Crónica index page")

    if not indexes:
        home = _get(run, CRONICA, "home", "the Crónica's home page")
        if home is None:
            return {}
        recent = (datetime.date.fromisoformat(run.today) - datetime.timedelta(days=RECENT_DAYS)).isoformat()
        asked, docs = discover(get, home, recent=recent)
        state["home_read"] = run.today
        # Remember the pages that listed documents, so later runs ask them only.
        state["indexes"] = asked if docs else []
        if not docs:
            run.gap("the Crónica's home page, its frames and index pages ({0} asked) list no dated "
                    "sitting document; layout not recognised (the pages are in the raw archive)"
                    .format(len(asked)))
            state.pop("indexes", None)
        return docs
    docs = {}
    for i, url in enumerate(indexes[:INDEX_PAGES]):
        page = get(url, "index-{0}".format(i))
        if page is not None:
            docs.update(document_links(page, url))
    if not docs:
        run.gap("the Crónica's index pages list no dated sitting document; layout not "
                "recognised, the indexes are asked afresh next run")
        state.pop("indexes", None)
    return docs


def lxiv_pages(page, base, folder=LXIV_FOLDER):
    """The links of an index page that lead into the LXIV's own folder
    ('…/Estenografia/64/…', '…/DDebates/64/…') and are not dated documents:
    the legislature's page, its periods and their month pages. `folder` may
    be a tuple of names (an older legislature's 'LXIII' and '63')."""
    folders = (folder,) if isinstance(folder, str) else tuple(folder)
    out = []
    for url, text in links(page, base):
        url = url.split("#")[0]
        if not _on_cronica(url) or date_of(url, text):
            continue
        parts = [x for x in urllib.parse.urlsplit(url).path.split("/") if x]
        if not set(folders) & set(parts[1:2]):
            continue
        ext = os.path.splitext(parts[-1])[1].lower() if parts else ""
        if ext not in ("", ".html", ".htm") or "movil" in url.lower():
            continue
        if url not in out:
            out.append(url)
    return out


def walk_lxiv(get, page, start, limit=LXIV_INDEX_PAGES, slug="lxiv", folder=LXIV_FOLDER):
    """Breadth first from an index page through the LXIV folder's pages, at
    most `limit` pages. Returns {url: date} of the dated documents found."""
    docs = document_links(page, start)
    queue, asked = lxiv_pages(page, start, folder), []
    while queue and len(asked) < limit:
        url = queue.pop(0)
        if url in asked:
            continue
        asked.append(url)
        got = get(url, "{0}-{1}".format(slug, len(asked)))
        if got is None:
            continue
        docs.update(document_links(got, url))
        for u in lxiv_pages(got, url, folder):
            if u not in asked and u not in queue:
                queue.append(u)
    return docs


def lxiv_documents(run, state):
    """{url: date} of the LXIV's sitting documents, walked once from
    LXIV_INDEXES and remembered (state['lxiv_docs']); {} when none found, and
    the walk is tried again next run."""
    if state.get("lxiv_docs"):
        return dict(state["lxiv_docs"])

    def get(url, slug):
        return _get(run, url, slug, "a Crónica history index page")

    docs = {}
    for i, start in enumerate(LXIV_INDEXES):
        page = get(start, "lxiv-index-{0}".format(i))
        if page is None:
            continue
        got = walk_lxiv(get, page, start, slug="lxiv-{0}".format(i))
        got = {u: d for u, d in got.items() if LXIV_FROM <= d < HISTORY_FROM}
        have = set(docs.values())
        docs.update({u: d for u, d in got.items() if d not in have})
    if docs:
        state["lxiv_docs"] = docs
        run.log("mx-chamber: {0} LXIV sitting document(s) found in the history indexes, "
                "{1} to {2}".format(len(docs), min(docs.values()), max(docs.values())))
    else:
        run.gap("the Crónica's history indexes ({0}) list no LXIV sitting document; layout "
                "not recognised (the pages are in the raw archive)".format(", ".join(LXIV_INDEXES)),
                permanent=False)
    return docs


def older_documents(run, state):
    """{url: date} of the LXIII's, LXII's and LXI's sitting documents: those
    remembered, plus the walk of the first legislature not yet walked (one a
    run). A walk that finds nothing is a gap and is tried again next run, at
    most OLDER_TRIES times."""
    docs = {}
    walked = False

    def get(url, slug):
        return _get(run, url, slug, "a Crónica history index page")

    for leg, folders, start_d, end_d in OLDER:
        key = "docs_{0}".format(leg)
        if state.get(key):
            docs.update(state[key])
            continue
        tries = state.get("tries_{0}".format(leg), 0)
        if walked or tries >= OLDER_TRIES:
            continue
        walked = True
        found = {}
        for i, start in enumerate(LXIV_INDEXES):
            page = get(start, "older-{0}-index-{1}".format(leg, i))
            if page is None:
                continue
            got = walk_lxiv(get, page, start, slug="older-{0}-{1}".format(leg, i), folder=folders)
            got = {u: d for u, d in got.items() if start_d <= d < end_d}
            have = set(found.values())
            found.update({u: d for u, d in got.items() if d not in have})
        if found:
            state[key] = found
            docs.update(found)
            run.log("mx-chamber: {0} sitting document(s) of the {1} found in the history indexes, "
                    "{2} to {3}".format(len(found), leg, min(found.values()), max(found.values())))
        else:
            state["tries_{0}".format(leg)] = tries + 1
            run.gap("the Crónica's history indexes list no sitting document of the {0} under {1}; "
                    "layout not recognised (try {2} of {3}; the pages are in the raw archive)".format(
                        leg, "/".join(folders), tries + 1, OLDER_TRIES), permanent=tries + 1 >= OLDER_TRIES)
    return docs


def read_sitting(run, url, date, members, parties):
    mg = _mx_gaceta()
    page = _get(run, url, "doc-" + date, "the record of " + date)
    if page is None:
        return False
    got = speeches(page)
    members_said = [s for s in got if s["role"] == "member"]
    matched = 0
    for s in members_said:
        title_match = cs.classify_title(run.taxes, s["debate"] or "")
        match = cs.classify_speech(run.taxes, s["text"], title_match)
        if not match:
            continue
        matched += 1
        key = members.get(mg.name_key(s["speaker"]))
        run.speech({"speech_id": "{0}#{1}".format(doc_id(url), s["n"]), "doc_id": doc_id(url),
                    "date": date, "chamber": "Cámara de Diputados",
                    "debate_id": cs.short_id(date, s["debate"] or ""),
                    "debate": s["debate"] or "Sesión del {0}".format(date),
                    "speaker": s["speaker"],
                    "party": known_party(s["paren"]) or known_party(s.get("called_party")) or parties.get(key),
                    "role": "member", "person_id": key, "text": s["text"], "url": url,
                    "title_areas": title_match.areas}, match)
    if not got and len(page) > 20000:
        run.gap("{0}: {1} characters but no speaker turn recognised; layout not recognised "
                "(the page is in the raw archive)".format(url, len(page)), permanent=False)
    run.read(doc_id(url), "speeches", date, None, len(members_said), matched,
             len(page), "read" if got or len(page) <= 20000 else "partial")
    return True


def in_shard(url, shard):
    """True when the sitting is this run's share: shard is (k, n), the
    document id's CRC-32 mod n == k (7 December 2026: Chris, speeches backfill
    "across four or so threads"); None reads all."""
    if not shard:
        return True
    k, n = shard
    return zlib.crc32(doc_id(url).encode("utf-8")) % n == k


def collect(run, state, max_docs=None, shard=None):
    docs = find_documents(run, state)
    if docs:
        for u, d in lxiv_documents(run, state).items():
            docs.setdefault(u, d)
        older = older_documents(run, state)
        for u, d in older.items():
            docs.setdefault(u, d)
    else:
        older = {}
    unread = [(d, u) for u, d in docs.items()
              if (d >= LXIV_FROM or u in older) and in_shard(u, shard)
              and cs.read_state(run.conn, CC, doc_id(u))[1] != "read"]
    window = sorted((d, u) for d, u in unread if d >= run.since)
    backlog = sorted(((d, u) for d, u in unread if d < run.since), reverse=True)
    todo = window + backlog
    for u, d in docs.items():
        if cs.read_state(run.conn, CC, doc_id(u))[1] == "read":
            cs.seen(run.conn, CC, doc_id(u), run.today)
    mg = _mx_gaceta()
    by_leg = {}
    done = 0
    for date, url in todo[:max_docs or MAX_DOCS]:
        if run.out_of_time("Crónica sittings", done):
            break
        leg = mg.mxa.leg_of(date)
        if leg not in by_leg:
            by_leg[leg] = (mg.members_by_name(run.conn, leg), member_parties(run.conn, leg))
        members, parties = by_leg[leg]
        if read_sitting(run, url, date, members, parties):
            done += 1
    print("mx-chamber: {0} sitting document(s) listed, {1} to read since {2} and {3} older "
          "unread since {4}, {5} read this run{6}".format(
              len(docs), len(window), run.since, len(backlog), LXIV_FROM, done,
              "; the rest next run" if len(todo) > done else ""))
    state["last_run"] = run.today
    state["listed"] = len(docs)
    return done


# --- the sample fetch ------------------------------------------------------------------

SAMPLE_START = (
    ("cronica-home", CRONICA),
    # web.diputados.gob.mx is an Angular shell on every path (sample of 29
    # October 2026): one copy, then the main bundle it names.
    ("web-home", "https://web.diputados.gob.mx/"),
)
WEB = "https://web.diputados.gob.mx/"
# What the bundle's API calls are looked for, one sample response each.
API_TOPICS = (("api-committees", re.compile(r"(?i)comisi")),
              ("api-committee-members", re.compile(r"(?i)integrante|miembro|diputadosxcomision|"
                                                   r"comision\w*/\w*diput")),
              ("api-committee-agenda", re.compile(r"(?i)reuni|convocatori|agenda|evento")),
              ("api-amistad", re.compile(r"(?i)amistad")),
              ("declaraciones-api", re.compile(r"(?i)declaraci|patrimon|declaranet")))
PRIVATE = ("declaraciones",)


def bundle_url(shell, base=WEB):
    """The Angular shell's main bundle (main.<hash>.js), as it names it."""
    m = re.search(r"""(?i)<script[^>]+src\s*=\s*["']([^"']*\bmain(?:-es\d+)?\.[0-9a-f]{8,}\.js)["']""",
                  shell or "")
    return urllib.parse.urljoin(base, m.group(1)) if m else None


def api_candidates(bundle):
    """URLs and API paths the bundle names: {'bases': [...], 'urls': [...],
    'paths': [...]}. Full URLs on a diputados.gob.mx host; paths that look like
    endpoints ('/api/...', 'api/Comisiones/...')."""
    text = bundle or ""
    urls = sorted(set(u.rstrip("/\\") for u in re.findall(
        r"https?://[a-z0-9.-]*diputados\.gob\.mx(?::\d+)?/[^\s\"'`<>()\\]*", text, re.I)))
    bases = [u for u in urls if re.search(r"(?i)api|service|ws|backend", u)]
    paths = sorted(set(p for p in re.findall(r"[\"'`](/?api/[A-Za-z0-9_/.-]{2,80})[\"'`]", text)))
    # The bundle's GraphQL endpoint (second sample, 29 October 2026: Apollo on
    # https://micrositios.diputados.gob.mx:4001/graphql, POST, no key in the
    # bundle) and the operations it calls (getAllComisiones, getIntComision,
    # getReunionComision ...). Never queried here: an undocumented POST API.
    graphql = sorted(set(u for u in urls if u.lower().endswith("graphql")))
    operations = sorted(set(re.findall(r"\.data\.(\w+)", text)))
    return {"bases": bases[:40], "urls": urls[:200], "paths": paths[:200],
            "graphql": graphql, "operations": operations[:120]}


def api_samples(cands):
    """[(slug, url)]: one complete URL per topic, taken from the bundle's full
    URLs, else a path joined to the first API base. Never a URL with a
    template piece left in it."""
    out, used = [], set()
    full = [u for u in cands["urls"] if re.search(r"(?i)api", u)]
    joined = []
    if cands["bases"]:
        base = cands["bases"][0].rstrip("/") + "/"
        joined = [urllib.parse.urljoin(base, p.lstrip("/").split("api/", 1)[-1]) for p in cands["paths"]]
    for slug, pat in API_TOPICS:
        for u in full + joined:
            if u in used or re.search(r"[{}$]|[+=?&/]$", u) or not pat.search(u):
                continue
            used.add(u)
            out.append((slug, u))
            break
    return out


def fetch_samples(out_dir, client, budget, log=print):
    """Robots.txt and at most SAMPLE_MAX pages into out_dir with index.json."""
    os.makedirs(out_dir, exist_ok=True)
    index, asked = [], set()

    def get(slug, url, keep=True):
        if url in asked or len(asked) >= SAMPLE_MAX or budget.exhausted():
            return None
        asked.add(url)
        rec = {"slug": slug, "url": url, "allowed": bool(client.allowed(url))}
        index.append(rec)
        if not rec["allowed"]:
            rec["status"] = "robots.txt refuses"
            log("mx-samples: robots.txt refuses {0}".format(url))
            return None
        try:
            page = decode(client.get_bytes(url, "mx-samples", slug))
        except FetchError as exc:
            rec["status"] = "not read: " + str(exc)[:160]
            log("mx-samples: {0} not read ({1})".format(url, str(exc)[:120]))
            return None
        rec["status"], rec["chars"] = "ok", len(page)
        if keep:
            ext = ".js" if url.split("?")[0].endswith(".js") else (
                ".json" if page.lstrip()[:1] in ("{", "[") else ".html")
            name = "{0:02d}-{1}{2}".format(len(index), slug, ext)
            body = page
            if slug.startswith(PRIVATE):
                # Links and headings only: a declaration may list relatives.
                body = "\n".join(["<!-- links and headings only (mx_chamber.py --samples) -->"] +
                                  ["<h>{0}</h>".format(htmllib.escape(q["text"])) for q in paragraphs(page) if q["heading"]][:80] +
                                  ['<a href="{0}">{1}</a>'.format(htmllib.escape(u), htmllib.escape(t))
                                   for u, t in links(page, url)][:400] +
                                  ["<!-- json keys: {0} -->".format(", ".join(sorted(set(
                                      re.findall(r'"([A-Za-z_][\w]{1,40})"\s*:', page)))[:120]))])
            with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
                fh.write(body)
            rec["file"] = name
        log("mx-samples: {0} {1} ({2} characters)".format(slug, url, rec["chars"]))
        return page

    pages = {slug: get(slug, url) for slug, url in SAMPLE_START}
    # The Crónica: its frames, then the index pages they link, then two of the
    # most recent sittings they list (Diario de los Debates / estenográfica).
    home = pages.get("cronica-home")
    if home:
        recent = (datetime.date.today() - datetime.timedelta(days=RECENT_DAYS)).isoformat()
        _asked, docs = discover(lambda u, slug: get("cronica-" + slug, u), home, limit=6, recent=recent)
        for i, (u, _d) in enumerate(sorted(docs.items(), key=lambda kv: kv[1], reverse=True)[:3]):
            get("cronica-doc-{0}".format(i), u)
    # web.diputados.gob.mx: the bundle the shell names, the API it calls, and
    # one response per topic (robots.txt asked for each API host and path).
    shell = pages.get("web-home")
    main_js = bundle_url(shell) if shell else None
    if main_js:
        bundle = get("web-main-bundle", main_js)
        if bundle:
            cands = api_candidates(bundle)
            with open(os.path.join(out_dir, "api-candidates.json"), "w", encoding="utf-8") as fh:
                json.dump(cands, fh, ensure_ascii=False, indent=1)
            for slug, u in api_samples(cands):
                get(slug, u)
            for u in cands.get("graphql") or []:
                rec = {"slug": "graphql-robots", "url": u, "allowed": bool(client.allowed(u)),
                       "status": "robots.txt asked"}
                index.append(rec)
                log("mx-samples: robots.txt {0} {1}".format("allows" if rec["allowed"] else "REFUSES", u))
    elif shell:
        log("mx-samples: the web shell names no main.<hash>.js bundle")
    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, indent=1)
    log("mx-samples: {0} page(s) asked, {1} read, written to {2}".format(
        len(index), sum(1 for r in index if r.get("status") == "ok"), out_dir))
    return index


# --- main ----------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--state", help="the indexes remembered (default data/mx-chamber-state.json)")
    ap.add_argument("--since", help="ISO date; default {0} days back".format(LOOKBACK_DAYS))
    ap.add_argument("--budget-seconds", type=float, default=300.0)
    ap.add_argument("--dry-run", action="store_true", help="fetch and count; store nothing")
    ap.add_argument("--max-docs", type=int, help="sittings read a run (default {0}); the "
                    "history backfill raises it".format(MAX_DOCS))
    ap.add_argument("--shard", help="K/N: read only the sittings whose id's CRC-32 is K mod N")
    ap.add_argument("--reclassify", action="store_true", help="re-derive areas, offline")
    ap.add_argument("--samples", metavar="DIR", help="the one-off sample fetch into DIR; no store")
    args = ap.parse_args(argv)
    shard = None
    if args.shard:
        m = re.fullmatch(r"(\d+)/(\d+)", args.shard.strip())
        if not m or not int(m.group(1)) < int(m.group(2)):
            ap.error("--shard is K/N with K < N")
        shard = (int(m.group(1)), int(m.group(2)))
    if args.samples:
        import tempfile
        client = make_client(tempfile.mkdtemp(prefix="mx-samples-raw-"))
        fetch_samples(args.samples, client, drain.Budget(min(args.budget_seconds, SAMPLE_BUDGET_S)))
        return 0
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    mx_store.ensure_schema(conn)
    cs.ensure_schema(conn, (CC,))
    taxes = cs.load_taxonomies(CC)
    if args.reclassify:
        cs.reclassify(conn, CC, taxes)
        conn.close()
        return 0
    since = args.since or (datetime.date.today() - datetime.timedelta(days=sweep.days(LOOKBACK_DAYS, conn))).isoformat()
    if not args.since and not conn.execute(
            "SELECT 1 FROM mx_record_reads WHERE doc_id LIKE 'cronica/%' LIMIT 1").fetchone():
        since = min(since, cs.FIRST_RUN_FROM)
        print("mx-chamber: first run, reading from {0}".format(since))
    run = cs.Run(CC, conn, make_client(args.raw_dir), today, since,
                 drain.Budget(args.budget_seconds), taxes, dry_run=args.dry_run)
    state = load_state(args.state)
    try:
        collect(run, state, args.max_docs, shard)
    except Exception as exc:                        # noqa: BLE001
        run.gap("speeches failed: {0}: {1}".format(type(exc).__name__, str(exc)[:160]))
    if not args.dry_run:
        save_state(state, args.state)
        conn.commit()
        filled = fill_parties(conn)
        if filled:
            print("mx-chamber: {0} speech(es) with no party given their member's".format(filled))
    print("mx-chamber: {0} document(s) read, {1} speech turn(s) by deputies, {2} speech(es) on our "
          "ground{3}; {4} gap(s){5}.".format(
              run.docs, run.segments, run.speeches, " (dry run, nothing stored)" if args.dry_run else "",
              run.gaps, "; stopped by the time budget, the rest next run" if run.stopped else ""))
    conn.close()
    if run.gaps:
        return 3 if (run.docs or run.speeches) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
