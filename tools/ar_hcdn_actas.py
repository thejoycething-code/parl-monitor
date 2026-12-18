#!/usr/bin/env python3
"""Argentina: a gentle probe of the Cámara de Diputados' own "actas de
votación" on www.hcdn.gob.ar, and a Diputados roll-call reader that switches
itself on only if the probe finds member-by-member votes there.

    python3 tools/ar_hcdn_actas.py                      # the weekly step (Mac Mini only)
    python3 tools/ar_hcdn_actas.py --probe-only         # never parse or store an acta
    python3 tools/ar_hcdn_actas.py --listing-url URL    # ask this listing, not the remembered one
    python3 tools/ar_hcdn_actas.py --db /tmp/ar.db --raw-dir /tmp/ar-raw --state /tmp/probe.json

WHY (21 October 2026, branch ar-hcdn-actas). Diputados roll calls are the
Argentine edition's known gap: votaciones.hcdn.gob.ar, where HCDN publishes
nominal votes, never completes a TLS handshake from London, the Mac Mini or
GitHub, and the open-data set "Votaciones Nominales" stops at período 137
(2019) (docs/argentina-scope.md, "Diputados roll calls re-tried"). The one
route not tried was the chamber's own "actas de votación" as linked from
www.hcdn.gob.ar, because rule AR4 (Chris, 10 October 2026) lets the
SCHEDULED MONITOR SCRIPT read www.hcdn.gob.ar and no Claude session. On 21
October 2026 Chris agreed that the scheduled Argentina weekly may probe it.

BUILT BLIND. Nothing on www.hcdn.gob.ar was fetched to build this: not a
page, not robots.txt (AR4). What is known comes from the repo's own notes
(docs/argentina-scope.md: www.hcdn.gob.ar answers at once; its robots.txt,
as read once on 9 October 2026, names AI crawlers including Claude-Code and
ClaudeBot and allows '*', and our UA is not on its list) and from public
search-engine listings of HCDN's acta PDFs, every one of them on
votaciones.hcdn.gob.ar (/pdf/acta/<n>, /assets/actas-historicas/<year>/
<período><type><session>_<meeting>_R<n>.pdf), each a "Votación Nominal" with
the expediente, date, majority, totals and every diputado's name, bloc,
district and vote. So the likeliest finding is that the www section only
links to votaciones.hcdn.gob.ar, which this step does not ask again (the
collector, tools/ar_rollcalls.py, knocks on it every run). The reader is
UNMEASURED: its parsers are written against hand-made fixtures
(tests/fixtures/ar/hcdn_*), shaped from those notes, not from a real page.

WHAT ONE RUN DOES (at most twelve page requests on hcdn hosts, plus robots.txt; the
sessions page /sesiones/ is the second hop when the home page names no votes link,
and the newest Trámite Parlamentario linked from the home page is read last, then up
to five older ones while they name bills ar_bills lacks, see Probe.fill_tramites):

  1. robots.txt of www.hcdn.gob.ar, through src/robots_guard (read once a
     run, every redirect hop asked too, a 5xx or no answer read as Disallow
     for the host). The honest UA (CitizenGO-ParlMonitor/1.0). Its
     Crawl-delay, if any, raises the host's interval above our own 10 s.
  2. THE LISTING: the URL remembered from an earlier run (or --listing-url).
     With none remembered, the home page is read ONCE to find the link whose
     text names "actas de votación" or "votaciones", and that link is then
     the listing (so a first run makes two page requests, every later run
     one). A link that points to votaciones.hcdn.gob.ar is recorded and NOT
     followed.
  3. What the listing holds: how many acta documents it links, the newest
     date beside them, their formats (PDF / HTML / CSV / spreadsheet) and the
     hosts that serve them.
  4. Only if the listing was allowed, answered and listed actas on an hcdn
     host other than votaciones: up to MAX_DOCS (3) of the newest acta
     documents, one at a time at the host's interval. Each is read for
     member-by-member votes (a name, a bloc, a district and AFIRMATIVO /
     NEGATIVO / ABSTENCION / AUSENTE / PRESIDENTE on one line). An acta whose
     positions resolve to at least MIN_POSITIONS sitting or former diputados
     in ar_members (the HCDN open-data roster, the same IDs) is stored in
     ar_divisions and ar_votes exactly as the Senate's are, keyed
     'dip-acta-<id>', chamber 'diputados', bloc stored per vote. A name that
     matches no single roster entry is dropped and counted in a gap, never
     stored under a guess (the Senate's rule for former senators).

NEVER AGGRESSIVE. No retries (max_retries=0), a 30 s timeout, a 10 s floor
between requests to one host. Any refusal (robots.txt, 4xx, 5xx), timeout,
dropped connection or bot-check page is a [gap] line and a gaps row (feed
'ar-hcdn-actas') and THE STEP STOPS FOR THE RUN; the next weekly asks again
once. Nothing is worked around: no other user agent, no other network, no
mirror, no cache.

WHAT IT LEAVES. A line per finding in the run log ('ar-hcdn-actas: ...'),
and data/ar-hcdn-actas-probe.json (committed with data/ by mini_run): the
latest probe in full and a short history, so the next run's log and the
file both say whether a Diputados roll-call reader is possible: 'verdict' is
one of

    reader-live          actas with member-by-member votes were parsed and stored
    reader-possible      documents carry member-by-member votes, but none stored this run
    no-member-votes      the documents read carry no member-by-member positions
    actas-on-votaciones  the listing (or its documents) is on votaciones.hcdn.gob.ar: the known block
    listing-unparsed     the listing answered but no acta documents could be found in it
    blocked              robots.txt refused, or the host refused, timed out or served a bot page
    not-found            no listing link on the home page, or the listing URL answered 404

THE COMMITTEE AGENDA (29 October 2026: Chris, "Extend ... the Argentina
Diputados agenda"). Before the actas, each run reads
https://www.hcdn.gob.ar/comisiones/agenda/ (the committees' weekly agenda,
linked from the home page as "Agenda Parlamentaria"): robots.txt asked first,
the same 10 s floor, no retry; then at most ar_hcdn.MAX_DETAILS meeting pages
it links that no earlier run read (their subjects are cached). The meetings
(date, time, committee, subject and the expedientes it names) go to
data/ar-hcdn-agenda.json; tools/country_agenda.py ar, later in the same job,
classifies and stores them in country_agenda (cc 'ar') beside the Senate's
(src/agendas/ar.py fill_from_store). A refusal, timeout or bot page there
stops the whole step for the run, actas included, as any refusal does; a page
that parses to no meeting is a gap ("agenda-unparsed") and the page stays in
the raw archive for the parser to be fitted. Built blind (src/agendas/ar_hcdn.py);
the first scheduled run is the first sample.

MAC MINI, OR GITHUB'S HALF WHEN THE MINI CANNOT REACH THE HOST. AR4 was read
as "the scheduled monitor script on the Mac Mini". Since 22 November 2026
(Chris: "Yes, change AR4"; www.hcdn.gob.ar silent for the Mini from 14
November) jobs/ar-weekly.sh asks GitHub's half to run it (AR_HCDN_HALF) while
the host does not answer the Mini. Any other GitHub run logs one line and skips.

Separation guarantee: writes ar_divisions and ar_votes rows with chamber
'diputados' only, the shared gaps table, and its own probe file.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmllib
import importlib.util
import io
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ar_store, db, drain  # noqa: E402
from src.agendas import ar_hcdn  # noqa: E402
from src.http import FetchError, HttpClient, RobotsRefused  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "ar-hcdn-actas"
WWW = "https://www.hcdn.gob.ar/"
WWW_HOST = "www.hcdn.gob.ar"
# HCDN's nominal-vote site: unreachable from everywhere we run (TLS handshake
# timeout), knocked once a run by tools/ar_rollcalls.py. Never asked here.
NO_MEETINGS = re.compile(r"(?i)no\s+hay\s+reuniones\s+(?:activas|programadas)")
VOTACIONES_HOSTS = ("votaciones.hcdn.gob.ar", "votaciones.hcdn.gov.ar")
STATE = os.path.join(ROOT, "data", "ar-hcdn-actas-probe.json")
HISTORY_KEEP = 12

MAX_DOCS = 3            # acta documents read per run, newest first
THROTTLE_S = 10.0       # our own floor between requests to one hcdn host
TIMEOUT_S = 30
BUDGET_S = 300.0
MIN_POSITIONS = 100     # resolved positions before an acta is stored (the chamber has 257)
CANDIDATES_KEEP = 6
SESIONES = WWW + "sesiones/"   # linked from the home page; the second hop (13 November 2026)
SESIONES_KEEP = 40
TRAMITE_PATH = "/s_t_parlamentario/tp.html"   # the daily bulletin of new expedientes (13 November 2026)
EXPEDIENTE = re.compile(r"\b(\d{1,5})-(D|PE|JGM|OV|P|S|CD)-(20\d{2})\b")
MAX_TRAMITES = 6        # Trámites Parlamentarios read a run (the newest, then back) (13 November 2026)
TRAMITE_ORIGINS = ("D", "PE", "JGM")   # Diputados' own numbering; S and CD are the Senate's
_TIPO = re.compile(r"(?i)proyecto\s+de\s+(ley|resoluci[oó]n|declaraci[oó]n)")
_AUTHOR = re.compile(r"(?i)\bautor(?:es|a|as)?\s*:\s*([^\n;]{3,160}?)(?:\s*[-–.;]\s|$)")

GAPS_EXIT = 3

# A bot check served in place of the page (Cloudflare, Incapsula, Akamai,
# F5 and the CAPTCHA pages behind them). Never answered; a gap.
BOT_MARKERS = (
    "just a moment", "cf-chl", "challenge-platform", "attention required",
    "captcha", "_incapsula_resource", "incapsula incident", "request unsuccessful",
    "access denied", "are you a robot", "bot verification", "verifique que no es un robot",
    "the requested url was rejected",
)

DOC_EXT = {".pdf": "pdf", ".csv": "csv", ".xls": "xls", ".xlsx": "xlsx", ".json": "json",
           ".htm": "html", ".html": "html", ".txt": "txt"}

VOTE_WORDS = ("AFIRMATIVO", "NEGATIVO", "ABSTENCION", "AUSENTE", "PRESIDENTE")
_VOTE_AT_END = re.compile(r"^(.*?)[\s|;,\t]*\b(AFIRMATIVO|NEGATIVO|ABSTENCION|AUSENTE|PRESIDENTE)"
                          r"[\s|;,\t]*$")
COUNT_WORDS = {"AFIRMATIVOS": "ayes", "NEGATIVOS": "noes", "ABSTENCIONES": "abstentions",
               "AUSENTES": "absent"}

# The 24 electoral districts, folded and upper-case, as HCDN prints them.
DISTRICTS = (
    "CIUDAD AUTONOMA DE BUENOS AIRES", "CIUDAD DE BUENOS AIRES", "CABA", "BUENOS AIRES",
    "CATAMARCA", "CHACO", "CHUBUT", "CORDOBA", "CORRIENTES", "ENTRE RIOS", "FORMOSA", "JUJUY",
    "LA PAMPA", "LA RIOJA", "MENDOZA", "MISIONES", "NEUQUEN", "RIO NEGRO", "SALTA", "SAN JUAN",
    "SAN LUIS", "SANTA CRUZ", "SANTA FE", "SANTIAGO DEL ESTERO",
    "TIERRA DEL FUEGO, ANTARTIDA E ISLAS DEL ATLANTICO SUR", "TIERRA DEL FUEGO", "TUCUMAN",
)

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11,
          "diciembre": 12}


def _rollcalls():
    """tools/ar_rollcalls.py, for its classification and keys (one module
    owns how an Argentine division is classified)."""
    name = "ar_rollcalls"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", "ar_rollcalls.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# --- text helpers --------------------------------------------------------------

def _squash(text):
    return re.sub(r"\s+", " ", text or "").strip()


def _text(fragment):
    return _squash(htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or "")))


def _fold(text):
    return ar_store.fold(text or "").lower()


def _upper(text):
    return _squash(ar_store.fold(text or "").upper())


def is_bot_page(text):
    head = _fold((text or "")[:6000])
    return any(m in head for m in BOT_MARKERS)


def _host(url):
    return urllib.parse.urlsplit(url).netloc.lower()


def on_hcdn(url):
    host = _host(url)
    return host == "hcdn.gob.ar" or host.endswith(".hcdn.gob.ar") or host.endswith(".hcdn.gov.ar")


def on_votaciones(url):
    return _host(url) in VOTACIONES_HOSTS


def iso_date(text):
    """The first date in `text` as YYYY-MM-DD: 21/10/2026, 21-10-2026,
    2026-10-21 or '21 de octubre de 2026'. None if none."""
    t = _fold(text)
    for pat, order in ((r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", "ymd"),
                       (r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", "dmy")):
        for m in re.finditer(pat, t):
            a, b, c = (int(x) for x in m.groups())
            y, mo, d = (a, b, c) if order == "ymd" else (c, b, a)
            try:
                return datetime.date(y, mo, d).isoformat()
            except ValueError:
                continue
    m = re.search(r"\b(\d{1,2})\s+de\s+([a-z]+)\s+(?:de|del)\s+(\d{4})\b", t)
    if m and m.group(2) in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def _links(page, base):
    """[(absolute url, link text)] for every <a href>, in page order."""
    out = []
    for attrs, inner in re.findall(r"<a\b([^>]*)>(.*?)</a>", page or "", re.S | re.I):
        m = re.search(r"href\s*=\s*[\"']([^\"']+)[\"']", attrs, re.I)
        if not m:
            continue
        href = htmllib.unescape(m.group(1)).strip()
        if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
            continue
        title = re.search(r"title\s*=\s*[\"']([^\"']+)[\"']", attrs, re.I)
        label = _text(inner) or (htmllib.unescape(title.group(1)) if title else "")
        out.append((urllib.parse.urljoin(base, href), label))
    return out


# --- step 2: finding the listing on the home page ------------------------------

def find_listing_links(page, base=WWW):
    """Links on the home page that name the chamber's votes, best first:
    text naming "actas de votación" or "votaciones nominales" (3), text
    naming "votación"/"votaciones" (2), a path naming them (1). hcdn hosts
    only; never a document."""
    scored = {}
    for url, label in _links(page, base):
        if not on_hcdn(url):
            continue
        path = urllib.parse.urlsplit(url).path.lower()
        if os.path.splitext(path)[1] in (".pdf", ".csv", ".xls", ".xlsx"):
            continue
        text = _fold(label)
        score = 0
        if "actas de votacion" in text or "votaciones nominales" in text:
            score = 3
        elif "votacion" in text:
            score = 2
        elif "votacion" in _fold(path) or "actas" in path:
            score = 1
        if score and score > scored.get(url, (0, ""))[0]:
            scored[url] = (score, label)
    ranked = sorted(scored.items(), key=lambda kv: -kv[1][0])
    return [{"url": u, "label": lab, "score": s} for u, (s, lab) in ranked]


def choose_listing(candidates):
    """(url to ask, None) or (None, the votaciones URL the section points to)
    or (None, None) when there is no candidate at all."""
    for c in candidates:
        if not on_votaciones(c["url"]):
            return c["url"], None
    return None, (candidates[0]["url"] if candidates else None)


# --- step 3: what the listing holds ---------------------------------------------

def _doc_format(url):
    path = urllib.parse.urlsplit(url).path.lower()
    ext = os.path.splitext(path)[1]
    if ext in DOC_EXT:
        return DOC_EXT[ext]
    if "/pdf/" in path or path.endswith("/pdf"):
        return "pdf"
    if "/csv/" in path:
        return "csv"
    return "html"


def _is_doc_link(url, label):
    if not on_hcdn(url):
        return False
    path = urllib.parse.urlsplit(url).path.lower()
    ext = os.path.splitext(path)[1]
    if ext in (".pdf", ".csv", ".xls", ".xlsx", ".json"):
        return True
    lab = _fold(label)
    if ("acta" in path or "votacion" in _fold(path)) and re.search(r"\d", path) is not None:
        return True
    return (
        "acta" in lab and re.search(r"\d", lab or "") is not None and ext not in (".css", ".js"))


def _context_blocks(page):
    """(start, end, text) of each table row or list item, for dating links."""
    out = []
    for m in re.finditer(r"<(tr|li)\b.*?</\1>", page or "", re.S | re.I):
        out.append((m.start(), m.end(), _text(m.group(0))))
    return out


def looks_like_script_shell(page):
    """A page that is only a JavaScript application (the content arrives by
    API calls we would have to discover): unparseable, recorded as such."""
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page or "", flags=re.S | re.I)
    return len(_text(body)) < 200 and "<script" in (page or "").lower()


def parse_listing(page, base):
    """The actas listing -> list of {'url', 'label', 'date', 'format', 'host'},
    newest first (undated last). Raises ValueError on a bot page."""
    if is_bot_page(page):
        raise ValueError("bot-check page served in place of the listing")
    blocks = _context_blocks(page)
    out, seen = [], set()
    for m in re.finditer(r"<a\b[^>]*>.*?</a>", page or "", re.S | re.I):
        links = _links(m.group(0), base)
        if not links:
            continue
        url, label = links[0]
        if url in seen or not _is_doc_link(url, label):
            continue
        seen.add(url)
        ctx = next((t for s, e, t in blocks if s <= m.start() < e), None)
        if ctx is None:
            ctx = _text((page or "")[max(0, m.start() - 400):m.end()])
        date = iso_date(label) or iso_date(ctx) or iso_date(urllib.parse.unquote(url))
        out.append({"url": url, "label": label[:160], "date": date,
                    "format": _doc_format(url), "host": _host(url)})
    out.sort(key=lambda d: (d["date"] is not None, d["date"] or ""), reverse=True)
    return out


def listing_summary(docs):
    formats, hosts = {}, {}
    for d in docs:
        formats[d["format"]] = formats.get(d["format"], 0) + 1
        hosts[d["host"]] = hosts.get(d["host"], 0) + 1
    return {"actas_listed": len(docs),
            "newest_date": max((d["date"] for d in docs if d["date"]), default=None),
            "formats": formats, "doc_hosts": hosts}


# --- step 4: one acta document ----------------------------------------------------

def sniff(data):
    head = (data or b"")[:1024].lstrip()
    if head.startswith(b"%PDF"):
        return "pdf"
    if head[:1] == b"<":
        return "html"
    if head[:1] in (b"{", b"["):
        return "json"
    if head.startswith(b"PK") or head.startswith(b"\xd0\xcf\x11\xe0"):
        return "xls"
    return "csv"


def _pdf_text(data):
    import logging
    import pypdf  # the Mac Mini has it (src/amendtext_*.py); GitHub never runs this step
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def document_lines(data, fmt):
    """One string per row of the acta, cells separated by ' | '."""
    if fmt == "pdf":
        return [ln for ln in _pdf_text(data).splitlines() if ln.strip()]
    text = data.decode("utf-8", errors="replace")
    if fmt == "html":
        if is_bot_page(text):
            raise ValueError("bot-check page served in place of the acta")
        rows = []
        for row in re.findall(r"<tr\b.*?</tr>", text, re.S | re.I):
            cells = [_text(c) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S | re.I)]
            if any(cells):
                rows.append(" | ".join(cells))
        body = re.sub(r"<head\b.*?</head>|<script.*?</script>|<style.*?</style>|<tr\b.*?</tr>",
                      "\n", text, flags=re.S | re.I)
        head = [ln for ln in (_text(x) for x in re.split(r"<br\s*/?>|</p>|</div>|</h\d>|\n", body,
                                                         flags=re.I)) if ln]
        return head + rows
    if fmt in ("csv", "txt"):
        out = []
        for ln in text.splitlines():
            sep = ";" if ln.count(";") > ln.count(",") else ","
            cells = [c.strip().strip('"') for c in ln.split(sep)] if sep in ln else [ln.strip()]
            if any(cells):
                out.append(" | ".join(cells))
        return out
    return []


# The roster as datos.hcdn.gob.ar serves it (measured from the Mac Mini, 21
# October 2026: 382 spells, 257 sitting): names in capitals with no accents
# on vowels, but the datastore DROPS the letters it cannot encode, as it does
# in bloc names ("UNIN POR LA PATRIA"): IBAÑEZ is served "IBAEZ", MUÑOZ
# "MUOZ", NUÑEZ "NUEZ", BRÜGGE "BRGGE". An acta prints the name whole, so a
# line is also read with those letters removed (_LOSSY). A nickname is
# served in quotes ('ALI, ERNESTO "PIPI"'), and the roster is also indexed
# without it.
_LOSSY = re.compile("[\u00d1\u00f1\u00dc\u00fc]")      # Ñ ñ Ü ü
_NICKNAME = re.compile(r'"[^"]*"|\u201c[^\u201d]*\u201d')


def roster_index(conn):
    """{folded name: [member_key, ...]} of every diputado ar_members holds
    (sitting and former: an acta from last year names members who have since
    left). The HCDN open-data roster prints 'APELLIDO, NOMBRE'; a quoted
    nickname is indexed with and without it."""
    idx = {}
    for key, name in conn.execute(
            "SELECT member_key, name FROM ar_members WHERE chamber='diputados' AND name IS NOT NULL"):
        for alias in {_name_key(name), _name_key(_NICKNAME.sub(" ", name))}:
            if alias and key not in idx.setdefault(alias, []):
                idx[alias].append(key)
    return idx


def _name_key(name):
    t = _upper(name).replace(" ,", ",")
    t = re.sub(r"[^A-Z, ]", " ", t)
    t = re.sub(r"\s*,\s*", ", ", t)
    return _squash(t)


def _split_rest(rest):
    """'UNION POR LA PATRIA | BUENOS AIRES' or 'UNION POR LA PATRIA BUENOS AIRES'
    -> (bloc, district). The district is matched at the end, longest first."""
    cells = [c.strip() for c in rest.split("|") if c.strip()]
    if len(cells) >= 2:
        return cells[0], cells[-1]
    flat = _squash(rest.replace("|", " "))
    for d in sorted(DISTRICTS, key=len, reverse=True):
        if flat.endswith(d):
            return flat[: -len(d)].strip(" ,-") or None, d
    return flat or None, None


def _name_part(m):
    before = m.group(1).strip(" |;,\t")
    # A leading row number ('12 | ABAD, ...' or '12 ABAD, ...') is not a name.
    return re.sub(r"^\d+\s*\|?\s*", "", before)


def parse_positions(lines, roster):
    """-> (positions, dropped names). A position is {'member_key', 'name',
    'bloc', 'province', 'position'}; a line counts only when it ends in a
    vote word. Its name is the longest roster name the line starts with;
    a line that starts with none, or with a name two members share, is
    dropped (named in the gap), never stored under a guess."""
    names = sorted(roster, key=len, reverse=True)
    positions, dropped, seen = [], [], set()

    def _hit(flat):
        return next((n for n in names if flat == n or flat.startswith(n + " ")
                     or flat.startswith(n + ",")), None)

    for raw in lines:
        line = _upper(raw)
        m = _VOTE_AT_END.match(line)
        if not m:
            continue
        before = _name_part(m)
        if "," not in before:
            continue                      # a totals or header line, not a member
        hit = _hit(_name_key(before.replace("|", " ")))
        if hit is None and _LOSSY.search(raw or ""):
            # The roster as served lacks Ñ and Ü (see _LOSSY).
            m2 = _VOTE_AT_END.match(_upper(_LOSSY.sub("", raw)))
            hit = _hit(_name_key(_name_part(m2).replace("|", " "))) if m2 else None
        if hit is None or len(roster[hit]) != 1:
            dropped.append(before.split("|")[0].strip()[:60])
            continue
        key = roster[hit][0]
        if key in seen:
            continue
        seen.add(key)
        rest = before
        # Strip the name's words off the front of the line, cell-aware.
        cells = [c.strip() for c in before.split("|")]
        if len(cells) > 1 and _name_key(cells[0]) == hit:
            rest = " | ".join(cells[1:])
        else:
            words = len(hit.replace(",", " ").split())
            toks = before.replace("|", " | ").replace(",", " , ").split()
            n = 0
            while toks and n < words:
                tok = toks.pop(0)
                if tok not in (",", "|"):
                    n += 1
            rest = " ".join(t for t in toks if t != ",").strip(" |")
        bloc, district = _split_rest(rest)
        positions.append({"member_key": key, "name": hit, "bloc": bloc or None,
                          "province": district, "position": m.group(2)})
    return positions, dropped


def parse_header(lines, label=""):
    """The acta's own facts: date, time, acta number, title, expedientes,
    result, majority and totals, from whatever the document prints."""
    flat = " | ".join(_upper(ln) for ln in lines[:80])
    out = {"date": iso_date(flat) or iso_date(label), "time": None, "number": None,
           "title": None, "exp_keys": [], "result": None, "majority": None, "counts": {}}
    t = re.search(r"\b(\d{1,2}:\d{2})\b", flat)
    out["time"] = t.group(1) if t else None
    n = (re.search(r"\bACTA\s*(?:NRO\.?|NUMERO|N\s*[O°º.]+)\s*:?\s*(\d{1,5})\b", flat)
         or re.search(r"\bACTA\s*:?\s*(\d{1,5})\b", flat))
    out["number"] = int(n.group(1)) if n else None
    arr = _rollcalls()
    for num, origin, year in re.findall(r"\b0*(\d{1,5})-([A-Z]{1,3})-(\d{2,4})\b", flat):
        key = arr.dip_key("{0}-{1}-{2}".format(num, origin, year))
        if key and key not in out["exp_keys"]:
            out["exp_keys"].append(key)
    r = re.search(r"\bRESULTADO\s*:?\s*\|?\s*([A-Z]+)", flat)
    out["result"] = r.group(1) if r else None
    mj = re.search(r"\b(?:TIPO DE )?MAYORIA\s*:?\s*\|?\s*([A-Z0-9/ ]{3,40}?)(?:\s*\||\s{2,}|\n|$)", flat)
    out["majority"] = _squash(mj.group(1)) if mj else None
    for a, word, b in re.findall(r"(?:(\d+)\s*\|?\s*)?\b(AFIRMATIVOS|NEGATIVOS|ABSTENCIONES|AUSENTES)"
                                 r"\b\s*:?\s*\|?\s*(\d+)?", flat):
        val = b or a
        if val:
            out["counts"].setdefault(COUNT_WORDS[word], int(val))
    for raw in lines[:40]:
        up = _upper(raw)
        if any(w in up for w in ("EXPEDIENTE", "ORDEN DEL DIA", "PROYECTO", "DICTAMEN")):
            out["title"] = _squash(raw.replace("|", " "))[:400]
            break
    out["title"] = out["title"] or (_squash(label)[:400] or None)
    return out


def acta_id(url):
    """HCDN's own number for the acta when the URL carries one
    ('/pdf/acta/5786' -> '5786'), else the file name's stem."""
    path = urllib.parse.urlsplit(url).path.rstrip("/")
    m = re.search(r"/acta[s]?/(?:[^/]*/)?(\d+)(?:\.\w+)?$", path, re.I)
    if m:
        return m.group(1)
    stem = os.path.splitext(os.path.basename(path))[0]
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    for k in ("id", "acta", "idacta", "votacion"):
        if q.get(k):
            return re.sub(r"[^\w-]", "", q[k][0])
    return re.sub(r"[^\w-]", "", stem) or None


def store_division(conn, doc, header, positions, today, tax, wl, key=None):
    """ar_divisions + ar_votes, the Senate's shape, chamber 'diputados'.
    Returns the division key ('dip-acta-<acta id>' unless `key` is given:
    tools/ar_votaciones_ds.py keys by the votaciones site's own id)."""
    arr = _rollcalls()
    ident = acta_id(doc["url"])
    key = key or "dip-acta-{0}".format(ident)
    own, areas = arr.classify_division(tax, wl, header["title"] or "",
                                       arr._bill_areas(conn, header["exp_keys"]))  # noqa: SLF001
    counts = header["counts"]
    if not counts:
        counts = {}
        for p in positions:
            word = {"AFIRMATIVO": "ayes", "NEGATIVO": "noes", "ABSTENCION": "abstentions",
                    "AUSENTE": "absent"}.get(p["position"])
            if word:
                counts[word] = counts.get(word, 0) + 1
    numeric = int(ident) if ident and ident.isdigit() else None
    conn.execute(
        "INSERT INTO ar_divisions (division_key, chamber, acta_id, date, time, acta_number, title, "
        "vote_type, result, majority, exp_keys, orders, ayes, noes, abstentions, absent, has_detail, "
        "own_areas, areas, matched_terms, tier, source_url, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET date=COALESCE(excluded.date, ar_divisions.date), "
        "time=COALESCE(excluded.time, ar_divisions.time), title=excluded.title, "
        "result=excluded.result, majority=excluded.majority, exp_keys=excluded.exp_keys, "
        "ayes=excluded.ayes, noes=excluded.noes, abstentions=excluded.abstentions, "
        "absent=excluded.absent, own_areas=excluded.own_areas, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, source_url=excluded.source_url, "
        "last_seen=excluded.last_seen",
        (key, "diputados", numeric, header["date"] or doc.get("date"), header["time"],
         header["number"], header["title"], None, header["result"], header["majority"],
         ar_store.dumps(header["exp_keys"]), ar_store.dumps([]), counts.get("ayes"),
         counts.get("noes"), counts.get("abstentions"), counts.get("absent"), 1,
         ar_store.dumps(own.issue_areas), ar_store.dumps(areas), ar_store.dumps(own.matched_terms),
         own.tier, doc["url"], today, today))
    for p in positions:
        conn.execute("INSERT OR REPLACE INTO ar_votes (division_key, member_key, position, bloc, "
                     "province) VALUES (?,?,?,?,?)",
                     (key, p["member_key"], p["position"], p["bloc"], p["province"]))
    return key


# --- the run ----------------------------------------------------------------------

def _why(exc):
    """A FetchError in one short phrase: 'robots.txt refuses', 'HTTP 403',
    'timeout', 'connection refused' ..."""
    if isinstance(exc, RobotsRefused):
        return "robots.txt refuses: " + str(getattr(exc, "reason", "") or exc)[:160]
    cause = getattr(exc, "cause", None)
    code = getattr(cause, "code", None)
    if code:
        return "HTTP {0}".format(code)
    name = type(cause).__name__ if cause is not None else type(exc).__name__
    text = str(cause or exc)
    if "timed out" in text.lower() or "timeout" in name.lower():
        return "timeout"
    return "{0}: {1}".format(name, text[:120])


def _status_code(exc):
    return getattr(getattr(exc, "cause", None), "code", None)


def tramite_entries(page):
    """[{exp_key, number, origin, year, tipo, title, author}] from a Trámite
    Parlamentario page, built blind (13 November 2026): the page's text is cut
    at each expediente number it names, and what follows a number up to the
    next is that expediente's entry (its type, authors and extracto). A key
    named twice keeps its longer entry. Only Diputados' own numbering
    (TRAMITE_ORIGINS)."""
    text = _text(page)
    marks = list(EXPEDIENTE.finditer(text))
    out = {}
    for i, m in enumerate(marks):
        n, origin, year = m.groups()
        if origin not in TRAMITE_ORIGINS:
            continue
        end = marks[i + 1].start() if i + 1 < len(marks) else min(len(text), m.end() + 1200)
        body = text[m.end():end].strip(" .:-–|")[:1200]
        tipo = _TIPO.search(body)
        author = _AUTHOR.search(body)
        title = _squash(body[tipo.end():] if tipo else body).strip(" .:-–|")
        key = "dip/{0}-{1}-{2}".format(int(n), origin, year)
        rec = {"exp_key": key, "chamber": "diputados", "number": int(n), "origin": origin,
               "year": int(year), "tipo": _upper(tipo.group(1)) if tipo else None,
               "title": title[:600] or None, "author": _squash(author.group(1)) if author else None}
        if key not in out or len(rec["title"] or "") > len(out[key]["title"] or ""):
            out[key] = rec
    return list(out.values())


def tramite_url(link, numero):
    """The same bulletin URL with another numero."""
    parts = urllib.parse.urlsplit(link)
    q = urllib.parse.parse_qs(parts.query)
    q["numero"] = [str(numero)]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(q, doseq=True)))


class Probe:
    """One run. `client` is the guarded HttpClient (src/robots_guard)."""

    def __init__(self, conn, client, today, state=None, log=print, budget=None,
                 max_docs=MAX_DOCS, parse=True, tax=None, wl=None, clock=time.time):
        self.conn, self.client, self.today = conn, client, today
        self.state = state or {}
        self.log = log
        self.budget = budget
        self.max_docs = max_docs
        self.parse = parse
        self.tax, self.wl = tax, wl
        self.gaps = []
        self.requests = 0
        self.r = {"date": today,
                  "run_at": datetime.datetime.fromtimestamp(clock(), datetime.timezone.utc)
                  .strftime("%Y-%m-%dT%H:%MZ"),
                  "host": WWW_HOST, "robots": {},
                  "reader": "built blind on 21 October 2026 from hand-written fixtures; unmeasured until a run stores an acta", "listing_url": None,
                  "listing_source": None, "home_status": None, "listing_status": None,
                  "candidates": [], "actas_listed": 0, "newest_date": None, "formats": {},
                  "doc_hosts": {}, "documents": [], "member_by_member": None,
                  "divisions_stored": 0, "positions_stored": 0, "requests": 0,
                  "verdict": None, "gaps": [], "agenda": None}

    # -- gaps and logging --

    def gap(self, detail):
        self.gaps.append(detail)
        self.r["gaps"].append(detail)
        self.log("  [gap] {0}: {1}".format(FEED, detail))
        if self.conn is not None:
            self.conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                              (self.today, FEED, detail))
            self.conn.commit()

    def say(self, text):
        self.log("{0}: {1}".format(FEED, text))

    def _out_of_time(self):
        return self.budget is not None and self.budget.exhausted()

    # -- robots --

    def ask_robots(self, url):
        """Allowed by robots.txt? Logged with the rules that apply to us and
        the Crawl-delay; an unreadable robots.txt counts as a refusal."""
        allowed = self.client.allowed(url)
        rules = self.client.disallows_for_us(url) if hasattr(self.client, "disallows_for_us") else []
        delay = None
        try:
            delay = self.client.crawl_delay(_host(url)) if hasattr(self.client, "crawl_delay") else None
        except Exception:  # noqa: BLE001 -- a delay we cannot read is no delay
            delay = None
        host = _host(url)
        rec = self.r["robots"].setdefault(host, {"disallows_for_us": rules[:20], "crawl_delay": delay,
                                                  "asked": []})
        rec["asked"].append({"url": url, "allowed": bool(allowed)})
        if delay:
            # RobotsGuard already raised the host's interval; say so once.
            self.client.set_host_throttle(host, float(delay))
        self.say("robots.txt of {0}: {1} {2}{3}{4}".format(
            host, "allows" if allowed else "REFUSES", url,
            "; Crawl-delay {0} s".format(delay) if delay else "",
            "; rules for us: " + ", ".join(rules[:6]) if rules else "; no rule names us"))
        return allowed

    # -- fetching --

    def fetch(self, url, slug, what):
        """Text or bytes of `url`, or None after recording why (and the step
        stops: the caller checks the return)."""
        if self._out_of_time():
            self.gap("{0} not asked: the step's time budget ran out".format(what))
            return None
        self.requests += 1
        self.r["requests"] = self.requests
        try:
            data = self.client.get_bytes(url, FEED, slug, timeout=TIMEOUT_S)
        except RobotsRefused as exc:
            self.gap("{0} refused by robots.txt ({1}); the step stops for this run".format(
                what, str(getattr(exc, "reason", exc))[:160]))
            return None
        except FetchError as exc:
            code = _status_code(exc)
            if code == 404:
                self.r["_last_status"] = 404
                self.gap("{0} answered 404 ({1}); the step stops for this run".format(what, url))
            else:
                self.gap("{0} not read ({1}); the step stops for this run, never retried".format(
                    what, _why(exc)))
            return None
        if sniff(data) == "html" and is_bot_page(data[:8000].decode("utf-8", errors="replace")):
            self.gap("{0}: a bot-check page was served ({1}); not answered, the step stops for "
                     "this run".format(what, url))
            self.r["_last_status"] = "bot page"
            return None
        return data

    # -- the steps --

    def find_listing(self, given=None):
        remembered = (self.state.get("latest") or {}).get("listing_url")
        if given:
            self.r["listing_source"] = "given (--listing-url)"
            return given
        if remembered and not on_votaciones(remembered):
            self.r["listing_source"] = "remembered from {0}".format(
                (self.state.get("latest") or {}).get("date") or "an earlier run")
            return remembered
        if not self.ask_robots(WWW):
            self.r["home_status"] = "robots.txt refuses"
            self.gap("www.hcdn.gob.ar home page: robots.txt refuses us; nothing on the host asked")
            return None
        page = self.fetch(WWW, "home", "www.hcdn.gob.ar home page")
        if page is None:
            self.r["home_status"] = self.r.pop("_last_status", None) or "not read"
            return None
        self.r["home_status"] = "ok"
        self._home_page = page.decode("utf-8", errors="replace")
        cands = find_listing_links(page.decode("utf-8", errors="replace"), WWW)
        self.r["candidates"] = cands[:CANDIDATES_KEEP]
        url, votaciones = choose_listing(cands)
        if url is None and votaciones:
            self.r["listing_url"] = votaciones
            self.r["listing_status"] = "on votaciones (not asked)"
            self.say("the home page's votes link goes to {0}: votaciones.hcdn.gob.ar, the known "
                     "block (the collector knocks on it each run); not asked here".format(votaciones))
            return None
        if url is None:
            url, votaciones = self.sessions_hop()
            if url is None and votaciones:
                self.r["listing_url"] = votaciones
                self.r["listing_status"] = "on votaciones (not asked)"
                self.say("the sessions page's votes link goes to {0}: votaciones.hcdn.gob.ar, "
                         "the known block; not asked here".format(votaciones))
                return None
            if url is not None:
                self.r["listing_source"] = "found on the sessions page"
                self.say("listing found on the sessions page: {0}".format(url))
                return url
            self.r["listing_status"] = "no listing link"
            self.say("no link naming 'actas de votación' or 'votaciones' on the home page "
                     "({0} link(s) read) or the sessions page".format(
                         len(_links(page.decode("utf-8", errors="replace"), WWW))))
            return None
        self.r["listing_source"] = "found on the home page ({0!r})".format(cands[0]["label"][:60])
        self.say("listing found on the home page: {0}".format(url))
        return url

    def stopped(self):
        """A refusal, timeout or bot page this run stops the step (NEVER AGGRESSIVE)."""
        return any("the step stops" in g and "answered 404" not in g for g in self.gaps)

    def read_tramite(self, home):
        """THE TRAMITE PARLAMENTARIO (13 November 2026). The Cámara's daily
        bulletin of new expedientes, linked from the home page
        (/secparl/dsecretaria/s_t_parlamentario/tp.html?periodo=144&numero=135
        on 29 October). datos.hcdn.gob.ar, the register's only route so far,
        answers a request a run now and then (docs/argentina-scope.md), so this
        reads the newest bulletin once a run as a MEASUREMENT: the expediente
        numbers it names (1234-D-2026), how many ar_bills lacks, and the page in
        the raw archive, so a register reader can be fitted to the real page.
        One request, robots.txt first; then fill_tramites stores what it names."""
        link = next((u for u, _lab in _links(home, WWW) if TRAMITE_PATH in u), None)
        if not link:
            self.r["tramite"] = {"status": "no link on the home page"}
            self.say("trámite parlamentario: no link on the home page")
            return
        if not self.ask_robots(link):
            self.r["tramite"] = {"url": link, "status": "robots.txt refuses"}
            self.gap("trámite parlamentario {0}: robots.txt refuses us; not asked".format(link))
            return
        data = self.fetch(link, "tramite", "trámite parlamentario")
        if data is None:
            self.r["tramite"] = {"url": link, "status": "not read"}
            return
        text = data.decode("utf-8", errors="replace")
        keys = sorted({"dip/{0}-{1}-{2}".format(int(n), o, y)
                       for n, o, y in EXPEDIENTE.findall(htmllib.unescape(text))})
        have = set()
        if self.conn is not None and keys:
            try:
                have = {r[0] for r in self.conn.execute("SELECT exp_key FROM ar_bills")}
            except Exception:                               # noqa: BLE001 - an old store
                have = set()
        missing = [k for k in keys if k not in have]
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
        self.r["tramite"] = {"url": link, "status": "ok", "bytes": len(data),
                             "periodo": (q.get("periodo") or [None])[0],
                             "numero": (q.get("numero") or [None])[0],
                             "expedientes": len(keys), "not_in_store": len(missing),
                             "sample": keys[:12]}
        self.say("trámite parlamentario {0}: {1} expediente number(s) named, {2} not in ar_bills; "
                 "{3} byte(s), in the raw archive".format(link, len(keys), len(missing), len(data)))
        self.fill_tramites(link, text, have)

    def fill_tramites(self, link, text, have):
        """THE REGISTER FROM THE BULLETINS (13 November 2026: Chris, "explore
        all other options"). datos.hcdn.gob.ar refuses the Mini most weeks and
        nothing published after 6 October was stored, so the Trámites
        Parlamentarios themselves fill ar_bills: the newest (already read
        above), then numero-1, numero-2 ... while a bulletin still names
        expedientes ar_bills lacks, at most MAX_TRAMITES a run, one request each
        at the host's interval. Each entry (tramite_entries) is stored through
        ar_rollcalls.store_bill with the bulletin's date as `published` and
        'HCDN<periodo>TP<numero>' as publication; the register, when it
        answers, overwrites the title and author with its own. An entry with
        no readable extracto (under 15 characters) is counted, not stored.
        Built blind: the counts and a sample go to the probe file's
        'tramite'."""
        tr = self.r.get("tramite") or {}
        try:
            numero = int(tr.get("numero"))
        except (TypeError, ValueError):
            return
        periodo = tr.get("periodo")
        stored, unparsed, pages, newest_missing = 0, 0, 0, None
        arr = _rollcalls() if self.parse and self.conn is not None else None
        samples = []
        page, n = text, numero
        while True:
            pages += 1
            date = iso_date(page[:20000]) or self.today
            fresh = [e for e in tramite_entries(page) if e["exp_key"] not in have]
            for e in fresh:
                if len(e["title"] or "") < 15:
                    unparsed += 1
                    continue
                e.update(published=date, publication="HCDN{0}TP{1}".format(periodo, n))
                if len(samples) < 5:
                    samples.append({k: e[k] for k in ("exp_key", "tipo", "author", "title")})
                if arr is not None:
                    arr.store_bill(self.conn, self.tax, self.wl, e, self.today)
                    have.add(e["exp_key"])
                    stored += 1
            if arr is not None:
                self.conn.commit()
            if not fresh or pages >= MAX_TRAMITES or n <= 1 or self.stopped():
                break
            n -= 1
            url = tramite_url(link, n)
            data = self.fetch(url, "tramite-{0}".format(n), "trámite parlamentario N° {0}".format(n))
            if data is None:
                break
            page = data.decode("utf-8", errors="replace")
        tr.update({"bulletins_read": pages, "oldest_numero": n, "bills_stored": stored,
                   "entries_unparsed": unparsed, "stored_sample": samples})
        self.r["tramite"] = tr
        self.say("trámites parlamentarios N° {0} to {1}: {2} bill(s) stored in ar_bills, {3} "
                 "entr(y/ies) with no readable extracto".format(numero, n, stored, unparsed))

    def sessions_hop(self):
        """THE SESSIONS PAGE (13 November 2026). The home page names no votes
        link (every run from 29 October: 'no listing link'); it links /sesiones/,
        the plenary sittings. One more request: that page's votes link, if any,
        becomes the listing, and its links naming votes, actas or the versiones
        taquigráficas are kept in the probe file (sesiones_links), so a
        Diputados votes or speeches reader can be fitted to the real page.
        (url to ask, None) / (None, votaciones URL) / (None, None)."""
        if not self.ask_robots(SESIONES):
            self.gap("www.hcdn.gob.ar sessions page: robots.txt refuses us; not asked")
            return None, None
        data = self.fetch(SESIONES, "sesiones", "www.hcdn.gob.ar sessions page")
        if data is None:
            self.r["sesiones_status"] = self.r.pop("_last_status", None) or "not read"
            return None, None
        page = data.decode("utf-8", errors="replace")
        self.r["sesiones_status"] = "ok"
        keep = []
        for link, label in _links(page, SESIONES):
            if re.search(r"(?i)votac|acta|taquigr|versi[oó]n|diario de sesiones", _fold(label) + " " + link):
                keep.append({"url": link, "label": label[:80]})
        self.r["sesiones_links"] = keep[:SESIONES_KEEP]
        self.say("sessions page: {0} link(s) naming votes, actas or the record".format(len(keep)))
        cands = find_listing_links(page, SESIONES)
        return choose_listing(cands)

    def read_listing(self, url):
        self.r["listing_url"] = url
        if on_votaciones(url):
            self.r["listing_status"] = "on votaciones (not asked)"
            return None
        if not on_hcdn(url):
            self.r["listing_status"] = "not an hcdn host (not asked)"
            self.gap("listing URL {0} is not on an hcdn host; not asked".format(url))
            return None
        if not self.ask_robots(url):
            self.r["listing_status"] = "robots.txt refuses"
            self.gap("actas listing {0}: robots.txt refuses us; not asked".format(url))
            return None
        data = self.fetch(url, "listing", "actas listing")
        if data is None:
            st = self.r.pop("_last_status", None)
            self.r["listing_status"] = {404: "not found", "bot page": "bot page"}.get(st, "refused or timed out")
            return None
        page = data.decode("utf-8", errors="replace")
        if looks_like_script_shell(page):
            self.r["listing_status"] = "script page"
            self.say("the listing is a JavaScript application with no links in its HTML; "
                     "unparsed (its data API would need finding and permission first)")
            return []
        try:
            docs = parse_listing(page, url)
        except ValueError as exc:
            self.r["listing_status"] = "bot page"
            self.gap("actas listing: {0}; the step stops for this run".format(exc))
            return None
        self.r.update(listing_summary(docs))
        self.r["listing_status"] = "ok" if docs else "no actas found"
        self.say("listing {0}: {1} acta document(s) linked, newest {2}; formats {3}; hosts {4}".format(
            url, len(docs), self.r["newest_date"] or "undated",
            ", ".join("{0} {1}".format(k, v) for k, v in sorted(self.r["formats"].items())) or "-",
            ", ".join("{0} {1}".format(k, v) for k, v in sorted(self.r["doc_hosts"].items())) or "-"))
        return docs

    def read_documents(self, docs):
        readable = [d for d in docs if not on_votaciones(d["url"])]
        if docs and not readable:
            self.say("every acta it lists is on votaciones.hcdn.gob.ar (the known block); "
                     "no document asked")
            return
        roster = roster_index(self.conn) if (self.conn is not None and self.parse) else {}
        if self.parse and not roster:
            self.say("no diputados in ar_members (the HCDN roster comes from datos.hcdn.gob.ar); "
                     "documents are read for their shape only, nothing is stored")
        for doc in readable[: self.max_docs]:
            if not self.ask_robots(doc["url"]):
                self.gap("acta {0}: robots.txt refuses us; the step stops for this run".format(doc["url"]))
                return
            data = self.fetch(doc["url"], "acta-" + (acta_id(doc["url"]) or "x"), "acta document")
            if data is None:
                return
            rec = {"url": doc["url"], "listed_date": doc["date"], "format": sniff(data),
                   "bytes": len(data), "positions": 0, "resolved": 0, "dropped": 0, "stored": None}
            self.r["documents"].append(rec)
            try:
                lines = document_lines(data, rec["format"])
            except ValueError as exc:
                rec["error"] = str(exc)
                self.gap("acta {0}: {1}; the step stops for this run".format(doc["url"], exc))
                return
            except Exception as exc:  # noqa: BLE001 -- an unreadable file is a finding, not a crash
                rec["error"] = "{0}: {1}".format(type(exc).__name__, str(exc)[:120])
                self.say("acta {0} ({1}) could not be read: {2}".format(doc["url"], rec["format"],
                                                                         rec["error"]))
                continue
            vote_lines = sum(1 for ln in lines if _VOTE_AT_END.match(_upper(ln)))
            rec["positions"] = vote_lines
            rec["lines"] = len(lines)
            positions, dropped = parse_positions(lines, roster) if roster else ([], [])
            rec["resolved"], rec["dropped"] = len(positions), len(dropped)
            header = parse_header(lines, doc.get("label") or "")
            rec["acta_date"] = header["date"]
            member_votes = vote_lines >= MIN_POSITIONS
            if member_votes:
                self.r["member_by_member"] = True
            elif self.r["member_by_member"] is None:
                self.r["member_by_member"] = False
            self.say("acta {0}: {1}, {2} byte(s), {3} line(s), {4} member-vote line(s), {5} "
                     "matched to the roster, {6} dropped".format(
                         doc["url"], rec["format"].upper(), len(data), len(lines), vote_lines,
                         len(positions), len(dropped)))
            if self.parse and member_votes and len(positions) >= MIN_POSITIONS:
                key = store_division(self.conn, doc, header, positions, self.today, self.tax, self.wl)
                self.conn.commit()
                rec["stored"] = key
                self.r["divisions_stored"] += 1
                self.r["positions_stored"] += len(positions)
                if dropped:
                    self.gap("{0}: {1} diputado(s) matched no single roster entry, dropped: {2}".format(
                        key, len(dropped), "; ".join(dropped[:5])))
            elif self.parse and member_votes:
                self.say("acta {0}: only {1} position(s) matched the roster (need {2}); not "
                         "stored".format(doc["url"], len(positions), MIN_POSITIONS))

    def read_agenda(self, cache_path=None):
        """The committees' weekly agenda (see the docstring). Returns False
        when the host refused us, so the run stops there; True otherwise."""
        a = self.r["agenda"] = {"url": ar_hcdn.AGENDA_URL, "status": None, "meetings": 0,
                                "ahead": 0, "with_subject": 0, "details_read": 0}
        if not self.ask_robots(ar_hcdn.AGENDA_URL):
            a["status"] = "robots.txt refuses"
            self.gap("committee agenda: robots.txt refuses us; not asked")
            return False
        gaps_before = len(self.gaps)
        data = self.fetch(ar_hcdn.AGENDA_URL, "agenda", "committee agenda")
        if data is None:
            a["status"] = self.r.pop("_last_status", None) or "not read"
            return False
        page = data.decode("utf-8", errors="replace")
        if looks_like_script_shell(page):
            a["status"] = "script page"
            self.gap("committee agenda: a JavaScript application with no meetings in its HTML; "
                     "agenda-unparsed (the page is in the raw archive)")
            return True
        try:
            meetings = ar_hcdn.parse_listing(page, self.today)
        except ValueError as exc:
            a["status"] = "bot page"
            self.gap("committee agenda: {0}; the step stops for this run".format(exc))
            return False
        old = ar_hcdn.load_cache(cache_path)
        details = dict(old.get("details") or {})
        todo = [m for m in meetings if m.get("url") and m["url"] not in details
                and m["date"] >= self.today]
        for m in sorted(todo, key=lambda m: (m["date"], m.get("time") or ""))[:ar_hcdn.MAX_DETAILS]:
            if self._out_of_time():
                self.say("committee agenda: time budget spent; the other meeting pages next run")
                break
            if not self.ask_robots(m["url"]):
                details[m["url"]] = {"subject": None, "room": None, "read_on": self.today,
                                     "status": "robots.txt refuses"}
                continue
            got = self.fetch(m["url"], "agenda-" + m["id"].split("/")[-1], "committee meeting page")
            if got is None:
                if len(self.gaps) > gaps_before and self.r.pop("_last_status", None) != 404:
                    a["status"] = "meeting page refused"
                    break
                continue
            a["details_read"] += 1
            try:
                details[m["url"]] = dict(ar_hcdn.parse_detail(got.decode("utf-8", errors="replace")),
                                         read_on=self.today)
            except ValueError as exc:
                self.gap("committee meeting page {0}: {1}; the step stops for this run".format(m["url"], exc))
                a["status"] = "bot page"
                break
        for m in meetings:
            d = details.get(m.get("url") or "")
            if d:
                m["subject"] = m.get("subject") or d.get("subject")
                m["room"] = m.get("room") or d.get("room")
        a["meetings"] = len(meetings)
        a["ahead"] = sum(1 for m in meetings if m["date"] >= self.today)
        a["with_subject"] = sum(1 for m in meetings if m.get("subject"))
        if not meetings and NO_MEETINGS.search(page):
            # "No hay reuniones activas por el momento" (17 Dec 2026): an empty week
            a["status"] = a["status"] or "no-meetings"
            ar_hcdn.save_cache(meetings, self.today, a["status"], cache_path, details)
            self.say("committee agenda: the page lists no meetings this week")
            return True
        if not meetings:
            a["status"] = a["status"] or "agenda-unparsed"
            self.gap("committee agenda: the page answered ({0} byte(s)) but no meeting was "
                     "recognised; agenda-unparsed, the page is in the raw archive "
                     "(ar-hcdn-actas_agenda) for the parser to be fitted".format(len(data)))
            return a["status"] != "meeting page refused"
        a["status"] = a["status"] or "ok"
        ar_hcdn.save_cache(meetings, self.today, a["status"], cache_path, details)
        self.say("committee agenda: {0} meeting(s), {1} from today on, {2} with a subject; {3} "
                 "meeting page(s) read; cached for the agenda step".format(
                     a["meetings"], a["ahead"], a["with_subject"], a["details_read"]))
        return a["status"] == "ok"

    def verdict(self):
        r = self.r
        if r["divisions_stored"]:
            return "reader-live"
        if r["member_by_member"]:
            return "reader-possible"
        if r["member_by_member"] is False:
            return "no-member-votes"
        status = r["listing_status"] or ""
        if "votaciones" in status or (r["doc_hosts"] and all(
                h in VOTACIONES_HOSTS for h in r["doc_hosts"])):
            return "actas-on-votaciones"
        if status in ("not found", "no listing link") or r["home_status"] == "not found":
            return "not-found"
        if status in ("script page", "no actas found"):
            return "listing-unparsed"
        if self.gaps:
            return "blocked"
        return "listing-unparsed"

    def run(self, listing_url=None, agenda=False, agenda_cache=None):
        if agenda and not self.read_agenda(agenda_cache):
            self.r["verdict"] = "blocked"
            self.say("the committee agenda was refused or cut short; the actas are not asked this run")
            return self.r
        url = self.find_listing(listing_url)
        docs = self.read_listing(url) if url else None
        if docs:
            self.read_documents(docs)
        if getattr(self, "_home_page", None) and not self.stopped():
            self.read_tramite(self._home_page)
        self.r["verdict"] = self.verdict()
        self.r.pop("_last_status", None)
        self.say("VERDICT {0}: listing {1} ({2}); {3} acta(s) listed, newest {4}; member-by-member "
                 "votes: {5}; {6} division(s) and {7} position(s) stored; {8} request(s) to hcdn "
                 "hosts, {9} gap(s)".format(
                     self.r["verdict"], self.r["listing_url"] or "-",
                     self.r["listing_status"] or self.r["home_status"] or "-",
                     self.r["actas_listed"], self.r["newest_date"] or "-",
                     {True: "yes", False: "no", None: "not known"}[self.r["member_by_member"]],
                     self.r["divisions_stored"], self.r["positions_stored"], self.requests,
                     len(self.gaps)))
        return self.r


def load_state(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def save_state(path, state, result):
    latest = dict(result)
    if not latest.get("listing_url") and (state.get("latest") or {}).get("listing_url"):
        latest["listing_url"] = state["latest"]["listing_url"]
    history = [{k: result.get(k) for k in ("date", "run_at", "verdict", "listing_status",
                                           "actas_listed", "newest_date", "formats",
                                           "member_by_member", "divisions_stored", "requests")}]
    history += list(state.get("history") or [])
    out = {
        "about": "Probe of the Camara de Diputados' own actas de votacion on www.hcdn.gob.ar by "
                 "the scheduled Argentina weekly on the Mac Mini (tools/ar_hcdn_actas.py; AR4: "
                 "never a Claude session). Built blind on 21 October 2026; the first run is the "
                 "first measurement.",
        "latest": latest,
        "history": history[:HISTORY_KEEP],
    }
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")
    return out


def make_client(raw_dir=None):
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), max_retries=0,
                              default_timeout=TIMEOUT_S, throttle=THROTTLE_S), FEED)
    client.set_host_throttle(WWW_HOST, THROTTLE_S)
    return client


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", help="archive raw payloads here instead of data/raw")
    ap.add_argument("--state", default=STATE, help="the probe-results file (default %(default)s)")
    ap.add_argument("--listing-url", help="ask this listing instead of the remembered one")
    ap.add_argument("--probe-only", action="store_true",
                    help="probe and read the documents' shape, never store an acta")
    ap.add_argument("--max-docs", type=int, default=MAX_DOCS)
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--no-agenda", action="store_true",
                    help="skip the committee agenda (www.hcdn.gob.ar/comisiones/agenda/)")
    ap.add_argument("--agenda-cache", help="the parsed agenda's file (default "
                                           "data/ar-hcdn-agenda.json)")
    args = ap.parse_args(argv)
    # AR4 as changed by Chris on 22 November 2026 ("Yes, change AR4"): on
    # GitHub only as the weekly's half, when www.hcdn.gob.ar does not
    # answer the Mini (jobs/ar-weekly.sh sets AR_HCDN_HALF).
    if os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("AR_HCDN_HALF") != "true":
        print("{0}: not run on GitHub (AR4: www.hcdn.gob.ar is read by the scheduled monitor on "
              "the Mac Mini only)".format(FEED))
        return 0
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    arr = _rollcalls()
    state = load_state(args.state)
    probe = Probe(conn, make_client(args.raw_dir), today, state=state,
                  budget=drain.Budget(args.budget_seconds), max_docs=min(args.max_docs, MAX_DOCS),
                  parse=not args.probe_only, tax=arr.load_terms(), wl=arr.empty_watchlist())
    result = probe.run(args.listing_url, agenda=not args.no_agenda, agenda_cache=args.agenda_cache)
    save_state(args.state, state, result)
    print("{0}: probe results written to {1}".format(FEED, os.path.relpath(args.state, ROOT)))
    conn.close()
    return GAPS_EXIT if probe.gaps else 0


if __name__ == "__main__":
    sys.exit(main())
