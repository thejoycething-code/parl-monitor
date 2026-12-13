#!/usr/bin/env python3
"""Argentina's National Congress: members, expedientes, Senate roll calls.

    python3 tools/ar_rollcalls.py                     # the weekly pull
    python3 tools/ar_rollcalls.py --years 2024 2025 2026   # a backfill of Senate actas
    python3 tools/ar_rollcalls.py --dry-run           # read the listings, store nothing
    python3 tools/ar_rollcalls.py --reclassify        # re-derive areas, offline
    python3 tools/ar_rollcalls.py --db /tmp/ar.db --raw-dir /tmp/ar-raw   # a scratch run

PHASE 1 (9 October 2026). See docs/argentina-scope.md. No edition reads these
tables yet. Every source is open and keyless:

  * www.senado.gob.ar/votaciones/actas -- every Senate roll call of a year in
    one page (a plain form POST picks the year), and one detail page per acta
    (/votaciones/detalleActa/<id>) with EVERY senator's position, bloc and
    province. Sitting senators carry a link with the Senate's own ID; FORMER
    senators are printed without one, so they are resolved by exact name
    against the Senate's historic roster, and a name that matches no single
    ID is dropped and recorded as a gap, never stored under a guess.
  * www.senado.gob.ar/parlamentario/comisiones/verExp/<n>.<yy>/<origin>/<type>
    -- the expediente an acta names: its extracto, the Diputados number when
    it came from there, committees and the law number.
  * www.senado.gob.ar/micrositios/DatosAbiertos/ExportarListadoSenadores/json
    -- the sitting Senate.
  * datos.hcdn.gob.ar (CKAN) -- the Diputados register of expedientes
    ("Proyectos Parlamentarios", updated daily) and the diputados with their
    bloc spells, both through CKAN's datastore SQL endpoint.
  * es.wikipedia.org/wiki/Anexo:Diputados_nacionales_de_Argentina_(...) --
    the sitting Cámara, only when datos.hcdn.gob.ar refuses the roster (a
    gap all the same; "THE ROSTER'S SECOND ROUTE" below).

DIPUTADOS ROLL CALLS ARE NOT COLLECTED. votaciones.hcdn.gob.ar, the only
place HCDN publishes them since 2019, never completed a TLS handshake from
the laptop (London) or from a GitHub runner on 9 October 2026. Each run asks
it once, briefly, and says what it got; a refusal is the known state and is
NOT a gap (it would turn every weekly red for a block we already know of).
If it ever answers, the log says so loudly.

  Re-tried 21 October 2026 (branch ar-co-votes), every route we could find:
  votaciones.hcdn.gob.ar timed out in the TLS handshake from the laptop
  (London) and from the Mac Mini (three patient robots.txt attempts each,
  150 s), and from GitHub's runner in the 17 October weekly's log; the CKAN
  portal's own search (package_search?q=votaciones, one request) lists only
  "Votaciones Nominales", whose resources stop at período 137 (last modified
  3 February 2020); the one third-party dataset found (the legislAr R
  package, La Década Votada) was last pushed in January 2022. HCDN's own
  "actas de votación" are linked from www.hcdn.gob.ar, which AR4 keeps away
  from Claude sessions, so they were not explored. The 12 October request
  to HCDN's open-data office (dtl.dgis@hcdn.gob.ar) is unanswered; a
  follow-up is drafted in docs/argentina-scope.md. Diputados votes stay a
  known gap, reported, never routed around.

  Since 21 October 2026 the scheduled weekly on the Mac Mini also probes
  HCDN's own actas on www.hcdn.gob.ar (tools/ar_hcdn_actas.py, Chris's
  agreement under AR4), and stores Diputados roll calls only if they carry
  member-by-member votes. This collector's knock is unchanged.

SENATE BACKFILL AND BILL LINKAGE (21 October 2026). The weekly reads the
current year's listing, and then each earlier year back to
SENATE_FIRST_YEAR (2010, the monitor's history start; 2023 until 8 December
2026, when the gaps audit found 2010-22 unread though the form reaches it) until
every acta on that year's listing is stored (ar_reads 'senate-year/<y>'),
newest first, within the run's budget. An acta that names no expediente but
an Orden del Día (54 of the 139 stored 2026 actas did: the Banco Central
charter, biofuels, judicial nominations) is linked through the Orden del
Día's own page (/parlamentario/parlamentaria/ordenDelDiaResultadoLink/
<year>/<n>), which lists its expedientes; the page is read once per Orden
(ar_reads 'od/<year>/<n>'), and stored actas still unlinked are repaired a
few Ordenes a run (OD_REPAIR_LIMIT).

DATOS.HCDN.GOB.AR TURNS CLIENTS AWAY. On 9 October 2026 it stopped
accepting connections from the laptop five times, for ten to sixty minutes,
while a GitHub runner was answered throughout. The first blocks came straight
after requests that hung (the 5 MB CSV download, aggregate, sorted and
OFFSET queries); by the evening the laptop got one request per block, even a
one-month query that had answered in three seconds that morning. The rule is
not documented; a fresh address got about twenty-five requests before its
first block. So: one calendar month per request, no ORDER BY and no OFFSET,
at most DATOS_MAX_REQUESTS a run, one every DATOS_THROTTLE_S seconds, and
the first refusal ends the pull for the run (a gap; the next run starts
again). The weekly re-reads the last 45 days (three months) and then walks
the backfill one month further back per spare request, newest first, until
FIRST_PROYECTOS_DATE. The watched expedientes (config/watchlist-ar.yaml) are
asked for by key in one request of their own (21 October 2026, pull_watched),
so they reach the store and the bill timelines without waiting for the
backfill, while one is missing (after the roster: see below).

ONE datos.hcdn.gob.ar REQUEST A RUN (21 October 2026). From the Mac Mini the
portal has answered exactly one request a run (the 10 and 17 October
weeklies each read October and were refused September), so the run now
makes one, never more, with no retry (its own HttpClient, max_retries=0),
and a refusal is one gap. The request goes to the first of, in order:

  1. the Diputados roster (pull_diputados), whenever it is due (roster_due):
     fewer than ROSTER_MIN_SITTING sitting diputados stored, the newest
     reading older than ROSTER_MAX_AGE_DAYS, or a new chamber since it was
     read (the Cámara renews half its seats on 10 December of odd years);
  2. the watched expedientes, while one is missing from ar_bills;
  3. the register, one calendar month: this run's turn of the rotation
     (register_turn, below).

Until 21 October the roster came last and was skipped whenever the register
was refused, which on the Mini was every run: the store held 72 senators and
no diputado, and tools/ar_hcdn_actas.py can store an HCDN acta only once 100
of its names resolve against that roster. The roster is one resource
("Legisladores" / "Diputados", one row per bloc spell, about 2,200 rows, the
sitting chamber filtered by the mandate's end date), so it fits the ration.
The cost is the register: one month a run, and in a week the roster or a
watched key takes the request the register gets nothing.

THE REGISTER'S TURN ROTATES (21 October 2026, approved by Chris). Read
newest-window-first, the one register month a run was always the current
month: the last days of each month were never read again once it closed,
and the backfill never moved. Now each register turn takes, in order: the
month just ended, once, one to two weeks after it closed (late filings; the
window runs to LATE_UNTIL_DAYS so a turn lost to the roster is made up);
every BACKFILL_EVERY-th turn, one older month, a cursor walking back to
FIRST_PROYECTOS_DATE (March 2024, about thirty months, so the backfill takes
the better part of two years at one month in three); otherwise the current
month. The rotation is kept in ar_reads ('register/rotation' and
'register/month/YYYY-MM'); a refused turn moves nothing. `--since` still
forces the old windowed re-read (register_windows), one month of it a run.

THE ROSTER'S SECOND ROUTE (21 October 2026, branch ar-roster-alt). That
morning's weekly gave the roster its request and the portal refused it
outright, so a refused roster is still a gap and then the sitting chamber
is read from Spanish Wikipedia's list of the current Cámara
(pull_diputados_fallback: es.wikipedia.org/wiki/Anexo:Diputados_nacionales_
de_Argentina_(<start>-<end>), one page, robots.txt asked through
robots_guard). No official source outside HCDN publishes the roster: the
national portal datos.gob.ar holds no HCDN dataset (and its robots.txt
disallows /api/), the Cámara Nacional Electoral publishes candidacy
statistics and not who sits, and Wikidata's P39 statements for the Cámara
mostly carry no dates (2 of the 760 open ones start on 10 December 2025),
so it cannot say who sits today. The page (CC BY-SA 4.0) names all 257,
and 256 of them match the HCDN roster the Mini read the same day (district
and mandate end agreeing for every one); its blocs carry the page's own
"actualizada al" date (14 May 2026 when built: it still printed Innovación
Federal for the nine HCDN lists as Argentina Federal). A member already on
the store under an HCDN key keeps it, and HCDN's spelling and bloc; the
rest are stored as 'dip/wp-<name>' and handed to their HCDN key
(retire_fallback_keys, votes included) the next time HCDN answers.
datos.hcdn.gob.ar stays the preferred route: it is asked first whenever
the roster is due.

CLASSIFICATION. The English taxonomy is blind to Spanish (docs/germany-scope.md
made the same finding for German). Until Christopher approves a Spanish term
list and config/taxonomy-es.yaml is generated, the only areas stored are
config/watchlist-ar.yaml's, applied by expediente key. When that file exists
it is used automatically, and `--reclassify` re-derives every stored row.
Text is folded (accents and n-tilde removed) before matching, because HCDN
prints older titles in capitals without accents; the Spanish terms are
therefore written unaccented.

  Why 138 of the 139 stored 2026 Senate actas carry no area (measured 21
  October 2026): they are not on our ground. Read one by one, the 2026 roll
  calls are the labour reform (26 titles), the Banco Central charter (20),
  biofuels (10), Inocencia Fiscal II, property rights, the juvenile penal
  regime, trade and tax treaties, glaciers, and judicial, diplomatic and
  military nominations. The one that matched was a false hit: the
  diplomats' promotions name the "Ministerio de Relaciones Exteriores,
  Comercio Internacional y Culto", and "culto*" (taxonomy-es area 8, tier 2)
  read the ministry's name as worship. NEUTRAL_PHRASES strips that
  ministry's name (and, found in the 2023-2025 backfill, its older name
  "Relaciones Exteriores y Culto" on 34 consular expedientes, and Ley
  27.743's "Medidas Fiscales Paliativas", 16 actas read as palliative care)
  before matching: the collector's text, not the shared taxonomy, so the
  Secretaría de Culto and any "libertad de culto" still match.

Separation guarantee: writes ar_* tables and the shared gaps table only.
ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmllib
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ar_store, db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "ar-rollcalls"
TAXONOMY_ES = os.path.join(ROOT, "config", "taxonomy-es.yaml")
# The country this collector matches for: a shared language list
# (taxonomy-es, -pt, -nl, -it, -fr, -atch) tags a country's own terms
# [only: ...] and filter.load_taxonomy keeps only ours (10 October 2026).
TAXONOMY_COUNTRY = "ar"

SENADO = "https://www.senado.gob.ar"
ACTAS = SENADO + "/votaciones/actas"
ACTA_DETAIL = SENADO + "/votaciones/detalleActa/{0}"
ACTA_PDF = SENADO + "/votaciones/verActaVotacion/{0}"
VER_EXP = SENADO + "/parlamentario/comisiones/verExp/{0}.{1:02d}/{2}/{3}"
SENATORS = SENADO + "/micrositios/DatosAbiertos/ExportarListadoSenadores/json"
SENATORS_HIST = SENADO + "/micrositios/DatosAbiertos/ExportarListadoSenadoresHistorico/json"

DATOS = "https://datos.hcdn.gob.ar/api/3/action/datastore_search_sql"
PROYECTOS_RES = "22b2d52c-7a0e-426b-ac0a-a3326c388ba6"   # Proyectos Parlamentarios
DIPUTADOS_RES = "169de2eb-465f-4007-a4c2-39a5ba4c0df3"   # Diputados, one row per bloc spell
DATOS_WINDOW_CAP = 5000     # rows; a month is about 650, so hitting this is a gap
DATOS_THROTTLE_S = 20.0
DATOS_MAX_REQUESTS = 1      # per run, everything included; see the docstring (21 October 2026)
ROSTER_MAX_AGE_DAYS = 30    # the Diputados roster is asked again once it is this old
ROSTER_MIN_SITTING = 200    # fewer sitting diputados stored than this reads as no roster
SENADO_THROTTLE_S = 1.0
VOTACIONES_HCDN = "https://votaciones.hcdn.gob.ar/"

# The parliamentary year runs 1 March to 28 February. The weekly re-reads the
# register from this many days back: HCDN publishes a Trámite Parlamentario
# a few days after entry and occasionally back-dates a correction.
PROYECTOS_LOOKBACK_DAYS = 45
FIRST_PROYECTOS_DATE = "2024-03-01"     # period 142, the start of phase 1's window

BUDGET_S = drain.DEFAULT_S
GAPS_EXIT = 3          # stored what it could, recorded gaps: jobs/ar-weekly.sh publishes
EXP_REPAIR_LIMIT = 25  # Senate expediente pages re-asked per run after a refusal
ORDEN_DIA = SENADO + "/parlamentario/parlamentaria/ordenDelDiaResultadoLink/{0}/{1}"
OD_REPAIR_LIMIT = 40   # Ordenes del Día read per run for actas stored before the link
SENATE_FIRST_YEAR = 2010   # the backfill floor: the monitor's history start (was 2023 to 8 Dec 2026)
# Phrases removed from the folded text before matching (see the docstring):
# the foreign ministry's name carries "Culto", which is not worship (now
# "... Comercio Internacional y Culto", until 2023 "Relaciones Exteriores y
# Culto"), and Ley 27.743's name carries "Paliativas", which is not palliative
# care (taxonomy-es area 2 notes it was measured and dropped for Argentina, but
# the generated file still carries the shared "paliativ*").
NEUTRAL_PHRASES = (
    re.compile(r"relaciones\s+exteriores,?\s+(?:comercio\s+internacional\s+)?y\s+culto", re.I),
    re.compile(r"medidas\s+fiscales\s+paliativas", re.I),
)
HIDDEN_AREAS = (11,)   # migration is collated, never campaigned (src/partner.py)

COUNT_WORDS = {"AFIRMATIVOS": "ayes", "NEGATIVOS": "noes", "ABSTENCIONES": "abstentions",
               "AUSENTES": "absent"}


def _squash(text):
    return re.sub(r"\s+", " ", text or "").strip() or None


def _text(fragment):
    return _squash(htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))) or ""


def _name_key(name):
    return " ".join(ar_store.fold(name).upper().replace(",", " , ").split())


def on_our_ground(areas):
    return any(a not in HIDDEN_AREAS for a in (areas or []))


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def full_year(yy):
    yy = int(yy)
    return yy if yy >= 1000 else (1900 + yy if yy >= 80 else 2000 + yy)


# --- keys ----------------------------------------------------------------------

def dip_key(exp):
    """'5346-D-2026' (HCDN's own form, zero-padded or not) -> 'dip/5346-D-2026'."""
    hit = re.match(r"^\s*0*(\d+)-([A-Z]+)-(\d{2,4})\s*$", exp or "")
    if not hit:
        return None
    return "dip/{0}-{1}-{2}".format(int(hit.group(1)), hit.group(2), full_year(hit.group(3)))


def sen_key(number, origin, year):
    return "sen/{0}-{1}-{2}".format(int(number), origin.upper(), full_year(year))


def parse_ver_exp_href(href):
    """'/parlamentario/comisiones/verExp/159.25/PE/PL' -> ('sen/159-PE-2025', 159, 'PE', 2025, 'PL')."""
    hit = re.search(r"verExp/(\d+)\.(\d+)/([A-Za-z]+)/([A-Za-z]+)", href or "")
    if not hit:
        return None
    n, yy, origin, tipo = hit.groups()
    return sen_key(n, origin, yy), int(n), origin.upper(), full_year(yy), tipo.upper()


def parse_hcd_crossref(text):
    """'Exp. HCD: 10-PE-24 Y OTROS OD 4' -> 'dip/10-PE-2024' (the first number)."""
    hit = re.search(r"Exp\.\s*HCD:\s*0*(\d+)-([A-Z]+)-(\d{2,4})", text or "")
    return "dip/{0}-{1}-{2}".format(int(hit.group(1)), hit.group(2), full_year(hit.group(3))) if hit else None


# --- Senate: the listing of actas ----------------------------------------------

def parse_actas(page):
    """The year's listing -> list of dicts, one per acta row."""
    out = []
    for row in re.findall(r"<tr>(.*?)</tr>", page, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 7:
            continue
        date_hit = re.search(r"display:none\">\s*(\d{8})\s*<", cells[0])
        if not date_hit:
            continue
        d = date_hit.group(1)
        title_cell = cells[2]
        title = _text(re.split(r"<a onclick=\"mostrar", title_cell)[0])
        exps, seen = [], set()
        for href in re.findall(r"href=\"(/parlamentario/comisiones/verExp/[^\"]+)\"", title_cell):
            parsed = parse_ver_exp_href(href)
            if parsed and parsed[0] not in seen:
                seen.add(parsed[0])
                exps.append(parsed)
        orders = ["OD-{1}/{0}".format(*o) for o in
                  re.findall(r"ordenDelDiaResultadoLink/(\d{4})/(\d+)", title_cell)]
        result = _text(re.sub(r"<span[^>]*display:none[^>]*>.*?</span>", " ", cells[4], flags=re.S))
        detail = re.search(r"detalleActa/(\d+)", row)
        pdf = re.search(r"verActaVotacion/(\d+)", row)
        acta_id = int(detail.group(1)) if detail else (int(pdf.group(1)) if pdf else None)
        try:
            number = int(_text(cells[1]))
        except ValueError:
            number = None
        date = "{0}-{1}-{2}".format(d[:4], d[4:6], d[6:])
        out.append({
            "date": date, "number": number, "title": title, "exps": exps, "orders": orders,
            "vote_type": _text(cells[3]) or None, "result": result or None,
            "majority": _text(cells[6]) or None, "acta_id": acta_id,
            "has_detail": bool(detail),
            "key": "sen-acta-{0}".format(acta_id) if acta_id else "sen-{0}-{1}".format(date, number),
        })
    return out


# --- Senate: one acta's detail page --------------------------------------------

def parse_acta_detail(page):
    """-> {'time', 'counts': {...}, 'votes': [{'id', 'name', 'bloc', 'province', 'position'}]}."""
    head = page.split("<tbody", 1)[0]
    flat = _text(head)
    time_hit = re.search(r"\d{2}/\d{2}/\d{4}\s*-\s*(\d{1,2}:\d{2})", flat)
    counts = {}
    for n, word in re.findall(r"(\d+)\s+(AFIRMATIVOS|NEGATIVOS|ABSTENCIONES|AUSENTES)\b", flat):
        counts.setdefault(COUNT_WORDS[word], int(n))
    votes = []
    body = page.split("<tbody", 1)[1] if "<tbody" in page else ""
    body = body.split("</tbody>", 1)[0]
    for row in re.findall(r"<tr>(.*?)</tr>", body, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 5:
            continue
        link = re.search(r"/senadores/senador/(\d+)", cells[0])
        votes.append({"id": link.group(1) if link else None, "name": _text(cells[1]),
                      "bloc": _text(cells[2]) or None, "province": _text(cells[3]) or None,
                      "position": _text(cells[4]) or None})
    return {"time": time_hit.group(1) if time_hit else None, "counts": counts, "votes": votes}


def parse_ver_exp(page):
    """An expediente page -> {'title', 'origin_name', 'tipo_name', 'exp_other', 'law'}."""
    flat = _text(re.sub(r"<script.*?</script>|<style.*?</style>", " ", page, flags=re.S))
    title = origin = tipo = None
    # The summary table: N°, Origen, Tipo, Extracto. Its cells are never
    # closed (<td>...<td>...), so split on the opening tags.
    table = re.search(r"<th>\s*Extracto\s*</th>.*?<tbody>(.*?)</tbody>", page, re.S)
    if table:
        cells = [_text(c) for c in re.split(r"<td[^>]*>", table.group(1))[1:]]
        if len(cells) >= 4:
            origin, tipo, title = cells[1] or None, cells[2] or None, cells[3] or None
    law = re.search(r"NUMERO DE LEY:\s*(\d+)", flat)
    return {"title": _squash(title), "origin_name": origin, "tipo_name": tipo,
            "exp_other": parse_hcd_crossref(flat),
            "law": "Ley {0}".format(law.group(1)) if law else None}


# --- classification ------------------------------------------------------------

def load_terms(path=None):
    """The Spanish taxonomy if it has been generated, else an empty one: the
    English file would only produce false comfort (see the module docstring)."""
    path = path or TAXONOMY_ES
    if os.path.exists(path):
        return filt.load_taxonomy(path, country=TAXONOMY_COUNTRY)
    return filt.Taxonomy(version="none", terms={}, exclusions=set())


def empty_watchlist():
    return filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def match_text(title):
    """The folded text the terms are matched on, with NEUTRAL_PHRASES removed."""
    text = ar_store.fold(title or "")
    for pattern in NEUTRAL_PHRASES:
        text = pattern.sub(" ", text)
    return text


def classify_bill(tax, wl, exp_key, title, wl_path=None):
    text = match_text(title)
    res = filt.filter_item(tax, wl, text, title=text)
    return ar_store.add_watch_areas(res, exp_key, wl_path)


def classify_division(tax, wl, title, bill_areas):
    """(own FilterResult, combined areas)."""
    text = match_text(title)
    own = filt.filter_item(tax, wl, text, title=text)
    combined = set(own.issue_areas or [])
    for areas in bill_areas:
        combined |= set(areas or [])
    return own, sorted(combined)


def _bill_areas(conn, keys):
    out = []
    for k in keys or []:
        row = conn.execute("SELECT areas FROM ar_bills WHERE exp_key=?", (k,)).fetchone()
        out.append(json.loads(row[0] or "[]") if row else [])
    return out


# --- storing -------------------------------------------------------------------

def store_bill(conn, tax, wl, rec, today, wl_path=None):
    res = classify_bill(tax, wl, rec["exp_key"], rec.get("title"), wl_path)
    conn.execute(
        "INSERT INTO ar_bills (exp_key, chamber, number, origin, year, tipo, title, author, "
        "published, publication, proyecto_id, exp_other, law, areas, matched_terms, tier, "
        "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(exp_key) DO UPDATE SET "
        "tipo=COALESCE(excluded.tipo, ar_bills.tipo), title=COALESCE(excluded.title, ar_bills.title), "
        "author=COALESCE(excluded.author, ar_bills.author), "
        "published=COALESCE(excluded.published, ar_bills.published), "
        "publication=COALESCE(excluded.publication, ar_bills.publication), "
        "proyecto_id=COALESCE(excluded.proyecto_id, ar_bills.proyecto_id), "
        "exp_other=COALESCE(excluded.exp_other, ar_bills.exp_other), "
        "law=COALESCE(excluded.law, ar_bills.law), areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
        (rec["exp_key"], rec["chamber"], rec.get("number"), rec.get("origin"), rec.get("year"),
         rec.get("tipo"), rec.get("title"), rec.get("author"), rec.get("published"),
         rec.get("publication"), rec.get("proyecto_id"), rec.get("exp_other"), rec.get("law"),
         ar_store.dumps(res.issue_areas),
         ar_store.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
         res.tier, today, today))
    return res


def store_member(conn, key, chamber, today, name=None, bloc=None, province=None, alliance=None,
                 term_start=None, term_end=None, current=None, as_of=None):
    """Latest-wins on the descriptive fields, but only from a fact at least as
    new as the one stored (a 2024 acta must not overwrite a 2026 bloc)."""
    as_of = as_of or today
    newer = "COALESCE(excluded.as_of, '') >= COALESCE(ar_members.as_of, '')"
    conn.execute(
        "INSERT INTO ar_members (member_key, chamber, name, bloc, province, alliance, term_start, "
        "term_end, current, as_of, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(member_key) DO UPDATE SET "
        "name=CASE WHEN {n} THEN COALESCE(excluded.name, ar_members.name) ELSE ar_members.name END, "
        "bloc=CASE WHEN {n} THEN COALESCE(excluded.bloc, ar_members.bloc) ELSE ar_members.bloc END, "
        "province=COALESCE(ar_members.province, excluded.province), "
        "alliance=COALESCE(excluded.alliance, ar_members.alliance), "
        "term_start=COALESCE(excluded.term_start, ar_members.term_start), "
        "term_end=COALESCE(excluded.term_end, ar_members.term_end), "
        "current=COALESCE(excluded.current, ar_members.current), "
        "as_of=CASE WHEN {n} THEN excluded.as_of ELSE ar_members.as_of END, "
        "last_seen=excluded.last_seen".format(n=newer),
        (key, chamber, name, bloc, province, alliance, term_start, term_end, current, as_of,
         today, today))


def store_division(conn, a, detail, tax, wl, today, resolve=None):
    """Returns (areas, dropped names). A position whose senator cannot be
    identified is dropped and reported, never stored under a guessed ID."""
    keys = [e[0] for e in a["exps"]]
    own, areas = classify_division(tax, wl, a["title"], _bill_areas(conn, keys))
    counts = (detail or {}).get("counts") or {}
    url = ACTA_DETAIL.format(a["acta_id"]) if a["has_detail"] else (
        ACTA_PDF.format(a["acta_id"]) if a["acta_id"] else ACTAS)
    conn.execute(
        "INSERT INTO ar_divisions (division_key, chamber, acta_id, date, time, acta_number, title, "
        "vote_type, result, majority, exp_keys, orders, ayes, noes, abstentions, absent, has_detail, "
        "own_areas, areas, matched_terms, tier, source_url, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET time=COALESCE(excluded.time, ar_divisions.time), "
        "title=excluded.title, vote_type=excluded.vote_type, result=excluded.result, "
        "majority=excluded.majority, exp_keys=excluded.exp_keys, orders=excluded.orders, "
        "ayes=COALESCE(excluded.ayes, ar_divisions.ayes), noes=COALESCE(excluded.noes, ar_divisions.noes), "
        "abstentions=COALESCE(excluded.abstentions, ar_divisions.abstentions), "
        "absent=COALESCE(excluded.absent, ar_divisions.absent), "
        "has_detail=MAX(excluded.has_detail, ar_divisions.has_detail), "
        "own_areas=excluded.own_areas, areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, source_url=excluded.source_url, last_seen=excluded.last_seen",
        (a["key"], "senado", a["acta_id"], a["date"], (detail or {}).get("time"), a["number"],
         a["title"], a["vote_type"], a["result"], a["majority"], ar_store.dumps(keys),
         ar_store.dumps(a["orders"]), counts.get("ayes"), counts.get("noes"),
         counts.get("abstentions"), counts.get("absent"), int(bool(detail)),
         ar_store.dumps(own.issue_areas), ar_store.dumps(areas),
         ar_store.dumps(own.matched_terms), own.tier, url, today, today))
    dropped = []
    for v in (detail or {}).get("votes") or []:
        sid = v["id"] or (resolve(v["name"], a["date"]) if resolve else None)
        if not sid:
            dropped.append(v["name"] or "?")
            continue
        key = "sen/" + sid
        store_member(conn, key, "senado", today, name=v["name"], bloc=v["bloc"],
                     province=v["province"], as_of=a["date"])
        conn.execute("INSERT OR REPLACE INTO ar_votes (division_key, member_key, position, bloc, "
                     "province) VALUES (?,?,?,?,?)",
                     (a["key"], key, v["position"], v["bloc"], v["province"]))
    return areas, dropped


# --- Senate: members -------------------------------------------------------------

def parse_senators(raw):
    rows = json.loads(raw)["table"]["rows"]
    out = []
    for r in rows:
        name = "{0}, {1}".format((r.get("APELLIDO") or "").strip(), (r.get("NOMBRE") or "").strip())
        out.append({"id": str(r["ID"]).strip(), "name": name, "bloc": _squash(r.get("BLOQUE")),
                    "province": _squash(r.get("PROVINCIA")),
                    "alliance": _squash(r.get("PARTIDO O ALIANZA")),
                    "start": r.get("D_REAL") or r.get("D_LEGAL"), "end": r.get("C_LEGAL")})
    return out


def pull_senators(conn, client, today):
    senators = parse_senators(client.get_bytes(SENATORS, FEED, "senadores").decode("utf-8"))
    if len(senators) < 60:
        raise ValueError("the Senate roster listed {0} senators, expected 72".format(len(senators)))
    conn.execute("UPDATE ar_members SET current=0 WHERE chamber='senado'")
    for s in senators:
        store_member(conn, "sen/" + s["id"], "senado", today, name=s["name"], bloc=s["bloc"],
                     province=s["province"], alliance=s["alliance"], term_start=s["start"],
                     term_end=s["end"], current=1)
    conn.commit()
    return len(senators)


class HistoricRoster:
    """Name -> Senate ID for senators printed without a link (former members).
    Fetched once, only when such a name appears. A name with several IDs is
    narrowed by the term that covers the vote's date; still ambiguous, it is
    refused."""

    def __init__(self, client=None, raw=None):
        self.client = client
        self._rows = None if raw is None else json.loads(raw)["table"]["rows"]
        self.failed = None

    def rows(self):
        if self._rows is None and self.failed is None:
            try:
                raw = self.client.get_bytes(SENATORS_HIST, FEED, "senadores-historico")
                self._rows = json.loads(raw.decode("utf-8"))["table"]["rows"]
            except (FetchError, ValueError, KeyError) as exc:
                self.failed = str(exc)
                self._rows = []
        return self._rows or []

    def __call__(self, name, date):
        key = _name_key(name)
        hits = [r for r in self.rows() if _name_key(r.get("SENADOR")) == key]
        ids = {str(r["ID"]).strip() for r in hits}
        if len(ids) > 1:
            hits = [r for r in hits if (r.get("INICIO PERIODO REAL") or "") <= date
                    <= (r.get("CESE PERIODO REAL") or "9999")]
            ids = {str(r["ID"]).strip() for r in hits}
        return ids.pop() if len(ids) == 1 else None


# --- Senate: actas ---------------------------------------------------------------

def fetch_senate_expediente(conn, client, today, tax, wl, exp_key, number, origin, eyear, tipo,
                            log=print, wl_path=None):
    """Read one expediente page and store it. Stored even when refused (with
    no title), so the acta's link resolves and the repair pass finds it.
    Returns False on a refusal (a gap is recorded)."""
    ok = True
    try:
        exp = parse_ver_exp(client.get_text(
            VER_EXP.format(number, eyear % 100, origin, tipo), FEED,
            "senado-exp-{0}-{1}-{2}".format(origin, number, eyear)))
    except FetchError as exc:
        _gap(conn, today, "senado expediente {0}: {1}".format(exp_key, exc))
        log("  [gap] expediente {0}: {1}".format(exp_key, str(exc)[:70]))
        exp, ok = {}, False
    store_bill(conn, tax, wl, {"exp_key": exp_key, "chamber": "senado", "number": number,
                               "origin": origin, "year": eyear, "tipo": tipo,
                               "title": exp.get("title"), "exp_other": exp.get("exp_other"),
                               "law": exp.get("law")}, today, wl_path)
    return ok


# --- Senate: the Orden del Día an acta names (21 October 2026) -----------------

def parse_orden_dia(page):
    """An Orden del Día page -> its expedientes, as parse_ver_exp_href tuples,
    in page order, without repeats. Only the listing table's links count (the
    search form above it has none, but be strict)."""
    table = page.split('summary="Listado de Ordenes', 1)
    body = table[1] if len(table) == 2 else ""
    out, seen = [], set()
    for href in re.findall(r"href=\"(/parlamentario/comisiones/verExp/[^\"]+)\"", body):
        parsed = parse_ver_exp_href(href)
        if parsed and parsed[0] not in seen:
            seen.add(parsed[0])
            out.append(parsed)
    return out


def _od_parts(order):
    """'OD-367/2026' -> (2026, 367), else None."""
    hit = re.match(r"^OD-(\d+)/(\d{4})$", order or "")
    return (int(hit.group(2)), int(hit.group(1))) if hit else None


def orden_expedientes(conn, client, today, orders, log=print):
    """The expedientes behind an acta's Ordenes del Día: each page read once
    (ar_reads), a refusal a gap and an empty answer this run. Returns (list of
    parse_ver_exp_href tuples, pages read, gaps)."""
    out, seen, read, gaps = [], set(), 0, 0
    for order in orders or []:
        parts = _od_parts(order)
        if not parts:
            continue
        key = "od/{0}/{1}".format(*parts)
        row = conn.execute("SELECT payload FROM ar_reads WHERE read_key=?", (key,)).fetchone()
        if row:
            exps = [tuple(e) for e in json.loads(row[0] or "[]")]
        else:
            try:
                exps = parse_orden_dia(client.get_text(ORDEN_DIA.format(*parts), FEED,
                                                       "senado-od-{0}-{1}".format(*parts)))
            except FetchError as exc:
                _gap(conn, today, "senado orden del dia {0}: {1}".format(order, exc))
                log("  [gap] orden del dia {0}: {1}".format(order, str(exc)[:70]))
                gaps += 1
                continue
            read += 1
            conn.execute("INSERT OR REPLACE INTO ar_reads (read_key, kind, payload, read_on) "
                         "VALUES (?,?,?,?)", (key, "od", json.dumps(exps), today))
        for e in exps:
            if e[0] not in seen:
                seen.add(e[0])
                out.append(e)
    return out, read, gaps


# --- Senate: which years' listings to read (21 October 2026) -------------------

def senate_years(conn, today, first=SENATE_FIRST_YEAR):
    """The weekly's years: the current one (and the last in January and
    February), then every earlier year back to `first` whose listing is not
    yet wholly stored, newest first."""
    current = default_years(today)
    done = {int(k.split("/")[1]) for (k,) in conn.execute(
        "SELECT read_key FROM ar_reads WHERE kind='senate-year'")}
    back = [y for y in range(min(current) - 1, first - 1, -1) if y not in done]
    return sorted(current, reverse=True) + back


def _mark_year(conn, today, year, actas, page=None):
    """Record a past year whose every listed acta is stored: the backfill then
    stops asking for its listing. The current year is never marked."""
    if year >= int(today[:4]):
        return False
    if not actas:
        if not (page and "busqueda_actas" in page and "detalleActa" not in page):
            return False
        # The real listing, with its search form, and no acta at all: a year
        # before the Senate's online record. Recorded so it is not asked again.
        conn.execute("INSERT OR REPLACE INTO ar_reads (read_key, kind, payload, read_on) "
                     "VALUES (?,?,?,?)", ("senate-year/{0}".format(year), "senate-year",
                                          json.dumps({"listed": 0, "stored": 0}), today))
        conn.commit()
        return True
    stored = {k for (k,) in conn.execute("SELECT division_key FROM ar_divisions")}
    have = sum(1 for a in actas if a["key"] in stored)
    if have < len(actas):
        return False
    conn.execute("INSERT OR REPLACE INTO ar_reads (read_key, kind, payload, read_on) "
                 "VALUES (?,?,?,?)", ("senate-year/{0}".format(year), "senate-year",
                                      json.dumps({"listed": len(actas), "stored": have}), today))
    conn.commit()
    return True


def pull_senate(conn, client, today, years, tax, wl, log=print, budget=None, wl_path=None,
                limit=None):
    stats = {"listed": 0, "new": 0, "ours": 0, "gaps": 0, "votes": 0, "dropped": 0,
             "expedientes": 0, "ordenes": 0, "relinked": 0}
    resolve = HistoricRoster(client)
    have = {k: d for k, d in conn.execute("SELECT division_key, has_detail FROM ar_divisions "
                                          "WHERE chamber='senado'")}
    fetched_exps = set()
    done = 0

    def fetch_exps(exps):
        for exp_key, number, origin, eyear, tipo in exps:
            if exp_key in fetched_exps:
                continue
            row = conn.execute("SELECT title FROM ar_bills WHERE exp_key=?", (exp_key,)).fetchone()
            if row and row[0]:
                continue
            fetched_exps.add(exp_key)
            if not fetch_senate_expediente(conn, client, today, tax, wl, exp_key, number, origin,
                                           eyear, tipo, log, wl_path):
                stats["gaps"] += 1
            stats["expedientes"] += 1

    def ordenes(orders):
        exps, read, gaps = orden_expedientes(conn, client, today, orders, log=log)
        stats["ordenes"] += read
        stats["gaps"] += gaps
        return exps

    # Repair first: an expediente whose page was refused on an earlier run is
    # stored with no title, and no new acta may ever name it again.
    for exp_key, number, origin, eyear, tipo in conn.execute(
            "SELECT exp_key, number, origin, year, tipo FROM ar_bills WHERE chamber='senado' "
            "AND title IS NULL AND number IS NOT NULL LIMIT ?", (EXP_REPAIR_LIMIT,)).fetchall():
        fetched_exps.add(exp_key)
        if not fetch_senate_expediente(conn, client, today, tax, wl, exp_key, number, origin,
                                       eyear, tipo, log, wl_path):
            stats["gaps"] += 1
        stats["expedientes"] += 1
    # Then the actas stored before the Orden del Día link (or whose Orden was
    # refused): a few Ordenes a run, the acta's exp_keys filled from them.
    asked = 0
    for dkey, orders in conn.execute(
            "SELECT division_key, orders FROM ar_divisions WHERE chamber='senado' AND "
            "COALESCE(exp_keys, '[]') = '[]' AND COALESCE(orders, '[]') != '[]' "
            "ORDER BY date DESC").fetchall():
        if asked >= OD_REPAIR_LIMIT or (budget is not None and budget.exhausted()):
            break
        before = stats["ordenes"]
        exps = ordenes(json.loads(orders))
        asked += stats["ordenes"] - before
        if exps:
            fetch_exps(exps)
            conn.execute("UPDATE ar_divisions SET exp_keys=? WHERE division_key=?",
                         (ar_store.dumps([e[0] for e in exps]), dkey))
            stats["relinked"] += 1
        conn.commit()
    for year in years:
        try:
            page = client.post_form(ACTAS, {"busqueda_actas[anio]": str(year),
                                            "busqueda_actas[titulo]": ""},
                                    FEED, "senado-actas-{0}".format(year), archive=True)
        except FetchError as exc:
            _gap(conn, today, "senado actas {0}: {1}".format(year, exc))
            log("  [gap] senado actas {0}: {1}".format(year, str(exc)[:80]))
            stats["gaps"] += 1
            continue
        actas = parse_actas(page)
        if not actas and "busqueda_actas" not in page and "detalleActa" not in page:
            # Not the listing at all. On 13 December 2026 the whole site
            # answered 200 "Sitio Web en Mantenimiento", and twelve years read
            # as 0 actas with no gap. Every year is the same page: stop here.
            what = ("the site is down for maintenance" if "mantenimiento" in page.lower()
                    else "the answer is not the listing")
            _gap(conn, today, "senado actas {0}: {1}; nothing more asked".format(year, what))
            log("  [gap] senado actas {0}: {1}; nothing more asked of the Senate this run".format(
                year, what))
            stats["gaps"] += 1
            break
        stats["listed"] += len(actas)
        if not actas and "detalleActa" in page:
            _gap(conn, today, "senado actas {0}: listing changed shape".format(year))
            log("  [gap] senado actas {0}: rows present but none parsed".format(year))
            stats["gaps"] += 1
        for a in actas:
            if a["key"] in have and (have[a["key"]] or not a["has_detail"]):
                continue                      # a vote is final: read once
            if budget is not None and budget.exhausted():
                log(budget.disclose("actas", done))
                return stats
            if limit is not None and done >= limit:
                return stats
            if not a["exps"] and a["orders"]:
                a = dict(a, exps=ordenes(a["orders"]))
            fetch_exps(a["exps"])
            detail = None
            if a["has_detail"]:
                try:
                    detail = parse_acta_detail(client.get_text(
                        ACTA_DETAIL.format(a["acta_id"]), FEED, "senado-acta-{0}".format(a["acta_id"])))
                except FetchError as exc:
                    _gap(conn, today, "senado acta {0}: {1}".format(a["acta_id"], exc))
                    log("  [gap] acta {0}: {1}".format(a["acta_id"], str(exc)[:70]))
                    stats["gaps"] += 1
                    continue                  # not stored: the next run tries again
                if not detail["votes"]:
                    _gap(conn, today, "senado acta {0}: no positions parsed".format(a["acta_id"]))
                    log("  [gap] acta {0}: no positions parsed".format(a["acta_id"]))
                    stats["gaps"] += 1
                    continue
            areas, dropped = store_division(conn, a, detail, tax, wl, today, resolve=resolve)
            if dropped:
                _gap(conn, today, "senado acta {0}: {1} position(s) with no identifiable senator: "
                     "{2}".format(a["acta_id"], len(dropped), "; ".join(dropped[:5])))
                log("  [gap] acta {0}: {1} unidentified senator(s)".format(a["acta_id"], len(dropped)))
                stats["gaps"] += 1
                stats["dropped"] += len(dropped)
            stats["new"] += 1
            stats["ours"] += on_our_ground(areas)
            stats["votes"] += len((detail or {}).get("votes") or []) - len(dropped)
            done += 1
            conn.commit()
        if _mark_year(conn, today, year, actas, page):
            log("ar-rollcalls: Senate {0}: every listed acta stored; the backfill will not ask "
                "for that year again".format(year))
    if resolve.failed:
        log("  historic roster unavailable: {0}".format(resolve.failed[:80]))
    return stats


# --- Diputados: the register and the members (datos.hcdn.gob.ar) ----------------

def _sql_url(sql):
    return DATOS + "?" + urllib.parse.urlencode({"sql": sql})


def proyectos_sql(start, end):
    """One calendar window of the register: a plain filter, no ORDER BY and
    no OFFSET (see the docstring: a query that hangs gets the client
    turned away)."""
    return ('SELECT "PROYECTO_ID","TITULO","PUBLICACION_FECHA","PUBLICACION_ID","CAMARA_ORIGEN",'
            '"EXP_DIPUTADOS","EXP_SENADO","TIPO","AUTOR" FROM "{0}" WHERE "PUBLICACION_FECHA" >= '
            "'{1}' AND \"PUBLICACION_FECHA\" < '{2}' LIMIT {3}".format(
                PROYECTOS_RES, start, end, DATOS_WINDOW_CAP))


def _month_start(d):
    return d.replace(day=1)


def _next_month(d):
    return (d.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)


def register_windows(today, newest=None, oldest=None, first=FIRST_PROYECTOS_DATE,
                     lookback=PROYECTOS_LOOKBACK_DAYS):
    """The month windows a run should read, in order: the refresh (the last
    `lookback` days before the newest stored date, newest month first), then
    the backfill (every month before the oldest stored one, back to `first`,
    newest first). With nothing stored it is all backfill, from this month."""
    t = datetime.date.fromisoformat(today)
    floor = _month_start(datetime.date.fromisoformat(first))
    out = []
    if newest:
        since = datetime.date.fromisoformat(newest) - datetime.timedelta(days=lookback)
        m = _month_start(t)
        while m >= _month_start(since):
            out.append((max(m, since).isoformat(), _next_month(m).isoformat()))
            m = _month_start(m - datetime.timedelta(days=1))
        # The oldest stored month is read again whole (a run that stopped
        # mid-backfill may have read only its end), unless it is the floor:
        # then the backfill is done.
        m = _month_start(datetime.date.fromisoformat(oldest or first))
        if m <= floor:
            return out
    else:
        m = _month_start(t)
    while m >= floor:
        if (m.isoformat(), _next_month(m).isoformat()) not in out:
            out.append((m.isoformat(), _next_month(m).isoformat()))
        m = _month_start(m - datetime.timedelta(days=1))
    return out


def proyecto_record(r):
    """A register row -> an ar_bills record keyed on the Diputados number.
    Rows with no Diputados number (none seen, but the column allows it) are
    skipped by the caller."""
    key = dip_key(r.get("EXP_DIPUTADOS"))
    if not key:
        return None
    n, origin, year = key[4:].split("-")
    sen = r.get("EXP_SENADO") or ""
    hit = re.match(r"^\s*0*(\d+)-([A-Z]+)-(\d{2,4})\s*$", sen)
    return {"exp_key": key, "chamber": "diputados", "number": int(n), "origin": origin,
            "year": int(year), "tipo": _squash(r.get("TIPO")),
            # The register carries HTML entities in some titles ("20&deg; ANIVERSARIO").
            "title": _squash(htmllib.unescape(r.get("TITULO") or "")),
            "author": _squash(htmllib.unescape(r.get("AUTOR") or "")), "published": (r.get("PUBLICACION_FECHA") or "")[:10] or None,
            "publication": r.get("PUBLICACION_ID") or None, "proyecto_id": r.get("PROYECTO_ID") or None,
            "exp_other": sen_key(*hit.groups()) if hit else None}


# --- the register's turn: which month (21 October 2026) ---------------------------
#
# Why. With one datos.hcdn.gob.ar request a run (above), the register's turn
# went to the newest window of register_windows, which is always the current
# month: a filing that lands in the last days of a month (HCDN publishes a
# Trámite Parlamentario a few days after entry and back-dates corrections)
# was never read once the month turned, and the backfill to
# FIRST_PROYECTOS_DATE never moved. Chris approved a rotation on 21 October.
#
# What. Each register turn reads one calendar month, the first that applies:
#
#   1. LATE: the month just ended, once, LATE_FROM_DAYS to LATE_UNTIL_DAYS
#      after it closed (one to two weeks; the extra week lets a turn taken by
#      the roster or the watched keys be made up), for the late filings;
#   2. BACKFILL: after BACKFILL_EVERY - 1 other register turns, one older
#      month, walking back from the month before last to FIRST_PROYECTOS_DATE
#      (the cursor, ar_reads 'register/rotation'); none once the floor is read;
#   3. CURRENT: otherwise, the month containing today.
#
# State lives in ar_reads: 'register/rotation' ({"since_backfill": n,
# "cursor": "YYYY-MM-01"}, the oldest month the backfill has read) and
# 'register/month/YYYY-MM' (what each read stored, and on which day). A
# refused turn changes nothing, so the same month is asked next time; still
# one request a run, no retry. `--since` keeps the old windowed re-read.

LATE_FROM_DAYS = 7      # after the month closes (its last day + 1 = day 0)
LATE_UNTIL_DAYS = 20
BACKFILL_EVERY = 3      # every third register turn goes to the backfill
ROTATION_KEY = "register/rotation"


def _read_payload(conn, key):
    row = conn.execute("SELECT payload, read_on FROM ar_reads WHERE read_key=?", (key,)).fetchone()
    if not row:
        return None, None
    try:
        return json.loads(row[0] or "{}"), row[1]
    except ValueError:
        return {}, row[1]


def _month_key(start):
    return "register/month/" + start[:7]


def register_turn(conn, today, first=FIRST_PROYECTOS_DATE):
    """This run's register month: (kind, start, end), kind 'late', 'backfill'
    or 'current' (see above). Reads ar_reads, writes nothing."""
    t = datetime.date.fromisoformat(today)
    this = _month_start(t)
    last = _month_start(this - datetime.timedelta(days=1))
    floor = _month_start(datetime.date.fromisoformat(first))
    since_close = (t - this).days
    if LATE_FROM_DAYS <= since_close <= LATE_UNTIL_DAYS and last >= floor:
        _, read_on = _read_payload(conn, _month_key(last.isoformat()))
        late_from = (this + datetime.timedelta(days=LATE_FROM_DAYS)).isoformat()
        if not read_on or read_on[:10] < late_from:
            return "late", last.isoformat(), this.isoformat()
    state, _ = _read_payload(conn, ROTATION_KEY)
    state = state or {}
    cursor = datetime.date.fromisoformat(state.get("cursor") or last.isoformat())
    nxt = _month_start(min(cursor, last) - datetime.timedelta(days=1))
    if state.get("since_backfill", 0) >= BACKFILL_EVERY - 1 and nxt >= floor:
        return "backfill", nxt.isoformat(), _next_month(nxt).isoformat()
    return "current", this.isoformat(), _next_month(this).isoformat()


def record_turn(conn, today, kind, start, rows):
    """After a register month was read: remember it and move the rotation."""
    conn.execute("INSERT OR REPLACE INTO ar_reads (read_key, kind, payload, read_on) "
                 "VALUES (?, 'register-month', ?, ?)",
                 (_month_key(start), json.dumps({"rows": rows, "turn": kind}), today))
    state, _ = _read_payload(conn, ROTATION_KEY)
    state = state or {}
    if kind == "backfill":
        state["since_backfill"] = 0
        state["cursor"] = start
    else:
        state["since_backfill"] = state.get("since_backfill", 0) + 1
    conn.execute("INSERT OR REPLACE INTO ar_reads (read_key, kind, payload, read_on) "
                 "VALUES (?, 'register', ?, ?)", (ROTATION_KEY, json.dumps(state), today))


def pull_proyectos(conn, client, today, tax, wl, since=None, log=print, wl_path=None,
                   budget=None, max_requests=DATOS_MAX_REQUESTS):
    """The register, a calendar month per request. Without `since` the month
    is this run's turn (register_turn: late, backfill or current); `since`
    forces the old windowed re-read from that date (register_windows). Stops
    at the first refusal (one gap) or quietly at `max_requests`, saying so.
    Returns (rows, on our ground, gaps)."""
    turn = None
    if since:
        windows = register_windows(today, newest=today, oldest=FIRST_PROYECTOS_DATE, lookback=(
            datetime.date.fromisoformat(today) - datetime.date.fromisoformat(since)).days)
    else:
        turn = register_turn(conn, today)
        windows = [turn[1:]]
        log("  register: this run's month {0} ({1})".format(turn[1][:7], turn[0]))
    rows, ours = 0, 0
    for asked, (start, end) in enumerate(windows):
        if asked >= max_requests or (budget is not None and budget.exhausted()):
            log("  register: stopped after {0} month(s), {1} left (the host's ration); "
                "they are read on later runs -- disclosed, not silent".format(asked, len(windows) - asked))
            return rows, ours, 0
        try:
            payload = client.get_json(_sql_url(proyectos_sql(start, end)), FEED,
                                      "hcdn-proyectos-{0}".format(start))
            recs = payload["result"]["records"]
        except (FetchError, KeyError, TypeError, ValueError) as exc:
            _gap(conn, today, "hcdn proyectos {0} to {1}: {2}".format(start, end, exc))
            conn.commit()
            log("  [gap] hcdn proyectos {0}: {1}".format(start, str(exc)[:80]))
            return rows, ours, 1
        if len(recs) >= DATOS_WINDOW_CAP:
            _gap(conn, today, "hcdn proyectos {0}: {1} rows, the window cap; some may be "
                 "missing".format(start, len(recs)))
            log("  [gap] hcdn proyectos {0}: hit the window cap".format(start))
            return rows, ours, 1
        for r in recs:
            rec = proyecto_record(r)
            if not rec:
                continue
            res = store_bill(conn, tax, wl, rec, today, wl_path)
            rows += 1
            ours += on_our_ground(res.issue_areas)
        if turn:
            record_turn(conn, today, turn[0], start, len(recs))
        conn.commit()
    return rows, ours, 0


# --- the watched expedientes, by key (21 October 2026) ---------------------------
#
# Why. config/watchlist-ar.yaml names Diputados expedientes from June to
# October 2026, but the register reaches them only through the month-by-month
# backfill, and on the Mini datos.hcdn.gob.ar has answered one request a run:
# the 10 and 17 October weeklies each read October and were refused September
# (gaps table, "hcdn proyectos 2026-09-01 to 2026-10-01"). So on 20 October
# the store held none of the 14 watched Diputados expedientes, the bill
# timelines (src/country_votes.timelines) had nothing to draw for Argentina,
# and its tracker's bills board fell back to the edition's own table.
#
# What. One small datastore SQL request for exactly the watched keys
# ('"EXP_DIPUTADOS" IN (...)', no ORDER BY, no OFFSET: the shape the host
# answers), each row stored through store_bill as the register would store it.
# It is asked only while a watched key is missing from ar_bills, and since
# 21 October 2026 only when the Diputados roster is not due (pull_datos: one
# datos.hcdn.gob.ar request a run, the roster first). Measured from the
# laptop on 20 October 2026: three keys in 1.3 seconds.

def watched_dip_numbers(wl_path=None):
    """{'4139-D-2026': 'dip/4139-D-2026'} for every watched Diputados key."""
    return {key[4:]: key for key in ar_store.watchlist(wl_path) if key.startswith("dip/")}


def watched_sql(numbers):
    quoted = ",".join("'{0}'".format(n.replace("'", "")) for n in sorted(numbers))
    return ('SELECT "PROYECTO_ID","TITULO","PUBLICACION_FECHA","PUBLICACION_ID","CAMARA_ORIGEN",'
            '"EXP_DIPUTADOS","EXP_SENADO","TIPO","AUTOR" FROM "{0}" WHERE "EXP_DIPUTADOS" IN ({1}) '
            "LIMIT {2}".format(PROYECTOS_RES, quoted, DATOS_WINDOW_CAP))


def watched_missing(conn, wl_path=None):
    have = {r[0] for r in conn.execute("SELECT exp_key FROM ar_bills WHERE chamber='diputados'")}
    return sorted(k for k in watched_dip_numbers(wl_path).values() if k not in have)


def pull_watched(conn, client, today, tax, wl, log=print, wl_path=None):
    """The watched Diputados expedientes, by key, in one request. Returns
    (stored, still missing, gaps)."""
    numbers = watched_dip_numbers(wl_path)
    if not numbers:
        return 0, [], 0
    try:
        payload = client.get_json(_sql_url(watched_sql(numbers)), FEED, "hcdn-proyectos-watched")
        recs = payload["result"]["records"]
    except (FetchError, KeyError, TypeError, ValueError) as exc:
        _gap(conn, today, "hcdn proyectos (watched expedientes): {0}".format(exc))
        conn.commit()
        log("  [gap] hcdn watched expedientes: {0}".format(str(exc)[:80]))
        return 0, watched_missing(conn, wl_path), 1
    stored = 0
    for r in recs:
        rec = proyecto_record(r)
        if not rec or rec["exp_key"] not in numbers.values():
            continue
        store_bill(conn, tax, wl, rec, today, wl_path)
        stored += 1
    conn.commit()
    missing = watched_missing(conn, wl_path)
    if missing:
        # Not a gap: the register may simply not print the number (a key
        # mistyped in the watchlist, or an item of another kind).
        log("  watched expedientes not in the register: {0}".format(", ".join(missing)))
    return stored, missing, 0


# --- the decrees' expedientes (23 October 2026) -----------------------------------
#
# Chris, 23 October 2026: "Do whatever else is possible for parity". The
# secondary legislation step (src/secondary_leg_sources/ar.py, Ley 26.122)
# reads the Comisión Bicameral's dictámenes from HCDN's open data, and a
# dictamen names its expediente by HCDN's PROYECTO_ID alone: 125 of the 127
# since October 2023 could not be joined to their decree, because the
# register (above) had not reached their months. The Senate's open data has
# no expedientes dataset and its pages carry no PROYECTO_ID, so the join
# needs HCDN's register: the step leaves the unjoined ids in ar_reads
# (DNU_UNJOINED_KEY), and this turn of the run's one datos.hcdn.gob.ar
# request (after the roster and the watched keys, before the month of the
# register) asks for those expedientes BY ID, in one query, and stores them
# as the register does. Once they are in ar_bills the step joins them, and
# the turn is not taken again (AR4: only the scheduled monitor asks HCDN).

DNU_UNJOINED_KEY = "secleg/dnu-unjoined"
DNU_IDS_MAX = 200


def dnu_unjoined(conn):
    """The dictámenes' PROYECTO_IDs the secondary legislation step could not
    join, less those ar_bills now holds; [] when none is recorded."""
    try:
        row = conn.execute("SELECT payload FROM ar_reads WHERE read_key=?", (DNU_UNJOINED_KEY,)).fetchone()
    except Exception:                                   # noqa: BLE001 - an old store
        return []
    if not row or not row[0]:
        return []
    try:
        ids = json.loads(row[0]).get("ids") or []
    except (TypeError, ValueError, AttributeError):
        return []
    have = {r[0] for r in conn.execute("SELECT proyecto_id FROM ar_bills WHERE proyecto_id IS NOT NULL")}
    return sorted({str(i) for i in ids if re.match(r"^HCDN\d+$", str(i))} - have)


def proyecto_ids_sql(ids):
    quoted = ",".join("'{0}'".format(i) for i in sorted(ids)[:DNU_IDS_MAX])
    return ('SELECT "PROYECTO_ID","TITULO","PUBLICACION_FECHA","PUBLICACION_ID","CAMARA_ORIGEN",'
            '"EXP_DIPUTADOS","EXP_SENADO","TIPO","AUTOR" FROM "{0}" WHERE "PROYECTO_ID" IN ({1}) '
            "LIMIT {2}".format(PROYECTOS_RES, quoted, DATOS_WINDOW_CAP))


def pull_dnu_expedientes(conn, client, today, tax, wl, log=print, wl_path=None):
    """The decrees' expedientes the Bicameral's dictámenes name, by
    PROYECTO_ID, in one request. Returns (stored, still unjoined, gaps)."""
    ids = dnu_unjoined(conn)
    if not ids:
        return 0, [], 0
    try:
        payload = client.get_json(_sql_url(proyecto_ids_sql(ids)), FEED, "hcdn-proyectos-dnu")
        recs = payload["result"]["records"]
    except (FetchError, KeyError, TypeError, ValueError) as exc:
        _gap(conn, today, "hcdn proyectos (the decrees' expedientes): {0}".format(exc))
        conn.commit()
        log("  [gap] hcdn the decrees' expedientes: {0}".format(str(exc)[:80]))
        return 0, ids, 1
    stored = 0
    wanted = set(ids)
    for r in recs:
        rec = proyecto_record(r)
        if not rec or rec.get("proyecto_id") not in wanted:
            continue
        store_bill(conn, tax, wl, rec, today, wl_path)
        stored += 1
    conn.commit()
    left = dnu_unjoined(conn)
    if left:
        # Not a gap: an id the register does not print (none expected).
        log("  decrees' expedientes not in the register: {0}{1}".format(
            ", ".join(left[:10]), " and {0} more".format(len(left) - 10) if len(left) > 10 else ""))
    return stored, left, 0


def diputados_sql(today):
    return ('SELECT "ID","APELLIDO","NOMBRE","DISTRITO","INICIO","FIN","BLOQUE","BLOQUE_INICIO",'
            '"BLOQUE_FIN" FROM "{0}" WHERE "FIN" >= \'{1}\' LIMIT 2000'.format(DIPUTADOS_RES, today))


def pull_diputados(conn, client, today):
    """The sitting chamber: every spell whose mandate is open today. A member
    is current when one of their bloc spells is open."""
    recs = client.get_json(_sql_url(diputados_sql(today)), FEED, "hcdn-diputados")["result"]["records"]
    current = {}
    for r in recs:
        if (r.get("BLOQUE_FIN") or "9999") < today or (r.get("BLOQUE_INICIO") or "") > today:
            continue
        current[r["ID"]] = r
    if len(current) < 200:
        raise ValueError("HCDN listed {0} sitting diputados, expected 257".format(len(current)))
    conn.execute("UPDATE ar_members SET current=0 WHERE chamber='diputados'")
    for hid, r in current.items():
        store_member(conn, "dip/" + hid, "diputados", today,
                     name="{0}, {1}".format(r["APELLIDO"].strip(), r["NOMBRE"].strip()),
                     bloc=_squash(r.get("BLOQUE")), province=_squash(r.get("DISTRITO")),
                     term_start=(r.get("INICIO") or "")[:10] or None,
                     term_end=(r.get("FIN") or "")[:10] or None, current=1)
    retire_fallback_keys(conn)
    conn.commit()
    return len(current)


# --- Diputados: the roster's fallback (21 October 2026) ------------------------
#
# When datos.hcdn.gob.ar refuses the roster, the sitting chamber is read from
# Spanish Wikipedia's list of the current Cámara ("Anexo:Diputados nacionales
# de Argentina (2025-2027)"), one page through robots_guard. Why that and not
# an official source: the module docstring and docs/argentina-scope.md, "The
# Diputados roster: a second route". The page gives every sitting diputado's
# name (a Sortname template: surname, given names), district, bloc, legal
# mandate and the date they actually took the seat.
#
# Keys. Wikipedia carries no HCDN ID, so a member is first matched to a
# diputado the HCDN roster already gave the store (same_diputado: the same
# folded name, else the same district with compatible surnames and a given
# name in common, and only when exactly one matches) and refreshed under
# that key, keeping HCDN's spelling and bloc. Anyone else is stored under
# 'dip/wp-<folded name>'. When the HCDN roster next answers,
# retire_fallback_keys moves each such member's votes to their HCDN key and
# drops the stand-in row, so the two routes never leave one person twice.

WIKI_ROSTER = "https://es.wikipedia.org/wiki/Anexo:Diputados_nacionales_de_Argentina_({0}-{1})"
WIKI_LICENCE = "CC BY-SA 4.0, Wikipedia contributors"
_NAME_PARTICLES = {"DE", "DEL", "LA", "LAS", "LOS", "Y"}
_FOOTNOTE = re.compile(r"\[\s*[a-z0-9]{1,3}\s*\]")


def chamber_period(today):
    """(2025, 2027) for any day from 10 December 2025 to 9 December 2027: a
    Cámara sits from 10 December of an odd year for two years."""
    d = datetime.date.fromisoformat(today)
    y = d.year if d.year % 2 else d.year - 1
    if d < datetime.date(y, 12, 10):
        y -= 2
    return y, y + 2


def diputado_name(name):
    """'Martínez , Germán Pedro' -> 'MARTINEZ, GERMAN PEDRO': in capitals with
    the vowel accents folded, HCDN's own printing. Ñ and Ü are KEPT
    ('IBAÑEZ, MARIA CECILIA'): HCDN's datastore drops them ('IBAEZ'), and
    tools/ar_hcdn_actas.py folds a stored Ñ to N and also reads an acta's
    line with them dropped, so either acta spelling still finds the member."""
    t = (htmllib.unescape(name or "").upper().replace("\u00d1", "\x00N").replace("\u00dc", "\x00U"))
    t = ar_store.fold(t).replace("\x00N", "\u00d1").replace("\x00U", "\u00dc")
    t = re.sub(r"\s*,\s*", ", ", t)
    return _squash(t)


def _variants(name):
    """The printings a diputado's name can match under: as given, Ñ/Ü
    folded to N/U, and Ñ/Ü dropped (HCDN's datastore)."""
    t = diputado_name(name) or ""
    return {t, _squash(ar_store.fold(t)), _squash(_lossy(t))} - {None, ""}


def _district(name):
    t = _squash(ar_store.fold(name or "").upper())
    if not t:
        return None
    if t.startswith("CIUDAD") or t == "CABA":
        return "CIUDAD DE BUENOS AIRES"
    if t.startswith("TIERRA DEL FUEGO"):
        return "TIERRA DEL FUEGO"
    return t.replace("PROVINCIA DE ", "")


def _dmy(text):
    hit = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", text or "")
    return "{2}-{1:0>2}-{0:0>2}".format(*hit.groups()) if hit else None


def parse_wikipedia_roster(page, today):
    """-> (members, the page's 'actualizada al' date for its blocs). Every row
    of the members table (the wikitable with "Mandato real") whose real
    mandate is open today."""
    def bare(fragment):
        return _squash(htmllib.unescape(re.sub(r"<[^>]+>", "", fragment or ""))) or ""

    stamp = re.search(r"actualizada al (\d{1,2}/\d{1,2}/\d{4})", page or "")
    out = []
    for table in re.findall(r"<table[^>]*wikitable.*?</table>", page or "", re.S):
        if "Mandato real" not in table:
            continue
        district = None
        for row in re.findall(r"<tr.*?</tr>", table, re.S):
            cells = re.findall(r"<td([^>]*)>(.*?)</td>", row, re.S)
            if len(cells) == 9:            # a district's first row carries it (rowspan)
                district = _text(cells[0][1])
                cells = cells[1:]
            if len(cells) != 8:
                continue
            raw = cells[1][1]
            hidden = re.search(r'<span style="display:none;?"[^>]*>(.*?)</span>', raw, re.S)
            name = diputado_name(bare(hidden.group(1) if hidden else raw))
            legal_start, legal_end = _dmy(_text(cells[4][1])), _dmy(_text(cells[5][1]))
            real_start = _dmy(_FOOTNOTE.sub("", _text(cells[6][1])))
            real_end = _text(cells[7][1])
            open_ = "en el cargo" in real_end.lower() or (_dmy(real_end) or "") >= today
            # The seat on THIS Cámara: from the later of the legal start and
            # the day taken (a substitute's); a re-elected member's real start
            # is their first term's.
            start = max([d for d in (legal_start, real_start) if d], default=None)
            if not name or not open_ or (start or "") > today:
                continue
            out.append({"name": name, "district": _district(district),
                        "bloc": _squash(ar_store.fold(_text(cells[3][1])).upper()),
                        "term_start": start, "term_end": legal_end})
    return out, (_dmy(stamp.group(1)) if stamp else None)


def _name_parts(name):
    """'SANTILLAN Y JUAREZ BRAHIM, JULIANA' -> ({SANTILLAN, JUAREZ, BRAHIM},
    {JULIANA}); a quoted nickname, initials and particles are left out."""
    t = re.sub(r'"[^"]*"|“[^”]*”', " ", ar_store.fold(name or "").upper())
    surname, _, given = t.partition(",")

    def words(s):
        return {w for w in re.findall(r"[A-Z]+", s) if w not in _NAME_PARTICLES and len(w) > 1}
    return words(surname), words(given)


def _lossy(name):
    """HCDN's datastore drops Ñ and Ü ('IBAEZ'): the same name, so dropped."""
    return re.sub("[ÑñÜü]", "", name or "")


def same_diputado(name, district, other, other_district):
    """True when two printings name the same diputado: the same folded name
    (with or without Ñ/Ü), or, in the same district, one surname's words
    within the other's and a given name in common ('LEMOINE, LILIA' and
    'BOLUKALO LEMOINE, LILIA ADELA'; 'VELAZQUEZ, M. ELENA' and 'VELAZQUEZ,
    MARIA ELENA')."""
    if _variants(name) & _variants(other):
        return True
    if not district or _district(district) != _district(other_district):
        return False
    for x in _variants(name):
        for y in _variants(other):
            (s1, g1), (s2, g2) = _name_parts(x), _name_parts(y)
            if s1 and s2 and (s1 <= s2 or s2 <= s1) and g1 & g2:
                return True
    return False


def _match_one(name, district, rows):
    """The one key in rows (key, name, district) naming this diputado: an
    exact folded name first, else the looser same_diputado; never a guess
    between two."""
    mine = _variants(name)
    exact = {k for k, n, _d in rows if mine & _variants(n)}
    keys = exact or {k for k, n, d in rows if same_diputado(name, district, n, d)}
    return keys.pop() if len(keys) == 1 else None


def _wp_key(name, taken):
    slug = re.sub(r"[^a-z0-9]+", "-", ar_store.fold(name).lower()).strip("-")
    key, n = "dip/wp-" + slug, 2
    while key in taken:
        key, n = "dip/wp-{0}-{1}".format(slug, n), n + 1
    return key


def pull_diputados_fallback(conn, client, today, log=print):
    """The sitting chamber from Spanish Wikipedia (see above), one request.
    Returns (sitting diputados stored, of which matched to an HCDN key)."""
    start, end = chamber_period(today)
    page = client.get_bytes(WIKI_ROSTER.format(start, end), FEED,
                            "wp-diputados-{0}-{1}".format(start, end)).decode("utf-8")
    members, blocs_as_of = parse_wikipedia_roster(page, today)
    if len(members) < ROSTER_MIN_SITTING:
        raise ValueError("Wikipedia listed {0} sitting diputados, expected 257".format(len(members)))
    hcdn = conn.execute("SELECT member_key, name, province FROM ar_members WHERE "
                        "chamber='diputados' AND member_key LIKE 'dip/HCDN%'").fetchall()
    conn.execute("UPDATE ar_members SET current=0 WHERE chamber='diputados'")
    taken, matched = set(), 0
    for m in members:
        key = _match_one(m["name"], m["district"], hcdn)
        if key:
            matched += 1
            # HCDN's own spelling and bloc stand; the page confirms the seat.
            store_member(conn, key, "diputados", today, province=m["district"],
                         term_start=m["term_start"], term_end=m["term_end"], current=1)
        else:
            key = _wp_key(m["name"], taken)
            store_member(conn, key, "diputados", today, name=m["name"], bloc=m["bloc"],
                         province=m["district"], term_start=m["term_start"],
                         term_end=m["term_end"], current=1)
        taken.add(key)
    conn.commit()
    log("ar-rollcalls: {0} sitting diputados from es.wikipedia.org, the fallback for the HCDN "
        "roster ({1}; blocs as of {2} by the page; {3} matched to an HCDN key)".format(
            len(members), WIKI_LICENCE, blocs_as_of or "an undated note", matched))
    return len(members), matched


def retire_fallback_keys(conn):
    """After an HCDN roster read: each 'dip/wp-' member who is one HCDN
    diputado hands their votes to the HCDN key and the stand-in row goes.
    Returns how many were retired; an unmatched one stays, not current."""
    hcdn = conn.execute("SELECT member_key, name, province FROM ar_members WHERE "
                        "chamber='diputados' AND member_key LIKE 'dip/HCDN%'").fetchall()
    retired = 0
    for key, name, district in conn.execute(
            "SELECT member_key, name, province FROM ar_members "
            "WHERE member_key LIKE 'dip/wp-%'").fetchall():
        target = _match_one(name, district, hcdn)
        if not target:
            continue
        conn.execute("UPDATE OR IGNORE ar_votes SET member_key=? WHERE member_key=?", (target, key))
        conn.execute("DELETE FROM ar_votes WHERE member_key=?", (key,))
        conn.execute("DELETE FROM ar_members WHERE member_key=?", (key,))
        retired += 1
    return retired


def term_changes_between(after, upto):
    """The 10 Decembers of odd years in (after, upto]: the days a new Cámara
    (half the seats renewed) takes office. ISO dates in, ISO dates out."""
    a, b = datetime.date.fromisoformat(after), datetime.date.fromisoformat(upto)
    return [datetime.date(y, 12, 10).isoformat() for y in range(a.year, b.year + 1)
            if y % 2 == 1 and a < datetime.date(y, 12, 10) <= b]


def roster_due(conn, today, max_age=ROSTER_MAX_AGE_DAYS):
    """Why the Diputados roster should take this run's datos.hcdn.gob.ar
    request, or None when the stored one is fresh. Its age is the newest
    last_seen of a sitting diputado (store_member sets it on every read)."""
    n, last = conn.execute("SELECT COUNT(*), MAX(last_seen) FROM ar_members "
                           "WHERE chamber='diputados' AND current=1").fetchone()
    if n < ROSTER_MIN_SITTING:
        return "empty ({0} sitting diputados stored)".format(n) if not n else \
            "short ({0} sitting diputados stored)".format(n)
    last = (last or "")[:10]
    if not last:
        return "undated"
    age = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(last)).days
    if age > max_age:
        return "stale (read {0}, {1} days ago)".format(last, age)
    changes = term_changes_between(last, today)
    if changes:
        return "a new chamber took office on {0} (read {1})".format(changes[-1], last)
    return None


def pull_datos(conn, client, today, tax, wl, members=True, proyectos=True, since=None,
               log=print, wl_path=None, budget=None, fallback_client=None):
    """This run's one datos.hcdn.gob.ar request (see the docstring): the
    roster when due, else the watched expedientes while one is missing, else
    the decrees' expedientes the Bicameral's dictámenes name while one is
    unjoined (23 October 2026), else one month of the register. A refused roster is a gap, and then (with a
    fallback_client) the roster is read from Spanish Wikipedia instead.
    Returns (what was asked, gaps)."""
    due = roster_due(conn, today) if members else None
    if due:
        log("ar-rollcalls: datos.hcdn.gob.ar request: the Diputados roster ({0}); the "
            "register and the watched expedientes wait for a later run".format(due))
        try:
            n = pull_diputados(conn, client, today)
        except (FetchError, ValueError, KeyError, TypeError) as exc:
            _gap(conn, today, "members diputados: {0}".format(exc))
            conn.commit()
            log("  [gap] members diputados: {0}".format(str(exc)[:300]))
            if fallback_client is None:
                return "roster", 1
            try:
                pull_diputados_fallback(conn, fallback_client, today, log=log)
            except (FetchError, ValueError, KeyError, TypeError, UnicodeDecodeError) as exc2:
                _gap(conn, today, "members diputados (Wikipedia fallback): {0}".format(exc2))
                conn.commit()
                log("  [gap] members diputados (Wikipedia fallback): {0}".format(str(exc2)[:300]))
                return "roster", 2
            return "roster", 1
        log("ar-rollcalls: {0} sitting diputados".format(n))
        return "roster", 0
    if members:
        log("ar-rollcalls: Diputados roster fresh, not asked")
    if not proyectos:
        return None, 0
    if not since and watched_missing(conn, wl_path):
        n, missing, g = pull_watched(conn, client, today, tax, wl, log=log, wl_path=wl_path)
        log("ar-rollcalls: datos.hcdn.gob.ar request: the watched expedientes: {0} stored, {1} "
            "still missing; {2} gap(s); the register waits for a later run".format(
                n, len(missing), g))
        return "watched", g
    if not since and dnu_unjoined(conn):
        n, left, g = pull_dnu_expedientes(conn, client, today, tax, wl, log=log, wl_path=wl_path)
        log("ar-rollcalls: datos.hcdn.gob.ar request: the decrees' expedientes the Bicameral's "
            "dictámenes name: {0} stored, {1} still unjoined; {2} gap(s); the register waits for a "
            "later run".format(n, len(left), g))
        return "decrees", g
    rows, ours, g = pull_proyectos(conn, client, today, tax, wl, since=since, log=log,
                                   wl_path=wl_path, budget=budget, max_requests=DATOS_MAX_REQUESTS)
    log("ar-rollcalls: datos.hcdn.gob.ar request: the register: {0} Diputados expediente(s) "
        "read, {1} on our ground; {2} gap(s)".format(rows, ours, g))
    return "register", g


def skip_hcdn(conn, client, today, members=True, log=print):
    """The HCDN hold (src/hcdn_hold.py): no datos.hcdn.gob.ar turn and no
    votaciones knock this run. The Diputados roster, when due, is read from
    Spanish Wikipedia (the roster's second route), so a long hold does not
    leave the sitting Cámara unknown. The register waits: that is the known
    gap the access request is about, logged once, never counted. Returns gaps."""
    log("ar-rollcalls: hcdn.gob.ar held (bot challenge; access requested 25 November 2026): "
        "the Diputados register and roll calls are not asked this run")
    due = roster_due(conn, today) if members else None
    if not due:
        return 0
    log("ar-rollcalls: the Diputados roster is due ({0}); reading it from Wikipedia".format(due))
    try:
        pull_diputados_fallback(conn, client, today, log=log)
    except (FetchError, ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
        _gap(conn, today, "members diputados (Wikipedia, HCDN held): {0}".format(exc))
        conn.commit()
        log("  [gap] members diputados (Wikipedia, HCDN held): {0}".format(str(exc)[:300]))
        return 1
    return 0


def knock_votaciones(client, log=print):
    """One short request to the Diputados roll-call site. Never a gap."""
    if hasattr(client, "allowed") and not client.allowed(VOTACIONES_HCDN):
        # robots.txt asked first (src/robots_guard); its reason is the log.
        log("ar-rollcalls: votaciones.hcdn.gob.ar not knocked: robots.txt refuses or is "
            "unreachable; Diputados roll calls not collected (known, see docs/argentina-scope.md)")
        return False
    try:
        client._opener.open(  # noqa: SLF001 -- a probe, deliberately outside the retry ladder
            __import__("urllib.request").request.Request(
                VOTACIONES_HCDN, headers={"User-Agent": client.user_agent}), timeout=20).read(2048)
    except Exception as exc:  # noqa: BLE001 -- any refusal is the known state
        log("ar-rollcalls: votaciones.hcdn.gob.ar still unreachable ({0}); Diputados roll calls "
            "not collected (known, see docs/argentina-scope.md)".format(type(exc).__name__))
        return False
    log("ar-rollcalls: VOTACIONES.HCDN.GOB.AR ANSWERED. The Diputados roll-call collector can "
        "now be built: tell Christopher.")
    return True


# --- offline ---------------------------------------------------------------------

def reclassify(conn, tax=None, log=print, wl_path=None):
    """Re-derive expediente areas, then division areas. Bills first: divisions
    inherit from them."""
    tax = tax if tax is not None else load_terms()
    wl = empty_watchlist()
    changed_b = changed_d = 0
    for key, title, areas in conn.execute("SELECT exp_key, title, areas FROM ar_bills").fetchall():
        res = classify_bill(tax, wl, key, title, wl_path)
        new = ar_store.dumps(res.issue_areas)
        changed_b += new != (areas or "[]")
        conn.execute("UPDATE ar_bills SET areas=?, matched_terms=?, tier=? WHERE exp_key=?",
                     (new, ar_store.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
                      res.tier, key))
    for key, title, exps, areas in conn.execute(
            "SELECT division_key, title, exp_keys, areas FROM ar_divisions").fetchall():
        own, combined = classify_division(tax, wl, title, _bill_areas(conn, json.loads(exps or "[]")))
        new = ar_store.dumps(combined)
        changed_d += new != (areas or "[]")
        conn.execute("UPDATE ar_divisions SET own_areas=?, areas=?, matched_terms=?, tier=? "
                     "WHERE division_key=?",
                     (ar_store.dumps(own.issue_areas), new, ar_store.dumps(own.matched_terms),
                      own.tier, key))
    conn.commit()
    log("ar-rollcalls: reclassified (terms: {0}); {1} expediente(s) and {2} division(s) "
        "changed area".format(tax.version, changed_b, changed_d))
    return changed_b, changed_d


def summary(conn, log=print):
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    ours = lambda t: sum(on_our_ground(json.loads(a or "[]"))  # noqa: E731
                         for (a,) in conn.execute("SELECT areas FROM {0}".format(t)))
    log("  store: {0} expediente(s) ({1} Diputados, {2} Senate), {3} on our ground; "
        "{4} Senate division(s), {5} on our ground; {6} member(s) ({7} sitting), "
        "{8} position(s)".format(
            n("SELECT COUNT(*) FROM ar_bills"),
            n("SELECT COUNT(*) FROM ar_bills WHERE chamber='diputados'"),
            n("SELECT COUNT(*) FROM ar_bills WHERE chamber='senado'"), ours("ar_bills"),
            n("SELECT COUNT(*) FROM ar_divisions"), ours("ar_divisions"),
            n("SELECT COUNT(*) FROM ar_members"),
            n("SELECT COUNT(*) FROM ar_members WHERE current=1"),
            n("SELECT COUNT(*) FROM ar_votes")))


def make_client(raw_dir=None, retries=1):
    """retries=0 for datos.hcdn.gob.ar: a retry would be a second request."""
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"),
                              max_retries=retries), FEED)
    client.set_host_throttle("datos.hcdn.gob.ar", DATOS_THROTTLE_S)
    client.set_host_throttle("www.senado.gob.ar", SENADO_THROTTLE_S)
    return client


def default_years(today):
    """The Senate listing is by calendar year. In January and February the
    previous year's last sessions may still be landing, so read both."""
    d = datetime.date.fromisoformat(today)
    return [d.year - 1, d.year] if d.month <= 2 else [d.year]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", help="archive raw payloads here instead of data/raw "
                    "(for a scratch run beside --db)")
    ap.add_argument("--years", type=int, nargs="+",
                    help="Senate listing years to read (default: the current one, then the backfill "
                    "back to SENATE_FIRST_YEAR until each earlier year is wholly stored)")
    ap.add_argument("--since", help="read the Diputados register from this date (YYYY-MM-DD)")
    ap.add_argument("--no-members", action="store_true")
    ap.add_argument("--no-senate", action="store_true")
    ap.add_argument("--no-proyectos", action="store_true")
    ap.add_argument("--no-hcdn", action="store_true",
                    help="ask no hcdn.gob.ar host (src/hcdn_hold.py: the bot challenge); the "
                         "Diputados roster comes from Wikipedia when due")
    ap.add_argument("--reclassify", action="store_true",
                    help="re-derive areas for stored expedientes and divisions, offline")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--limit", type=int, help="stop after this many new actas")
    ap.add_argument("--dry-run", action="store_true",
                    help="read the current year's Senate listing, store nothing")
    args = ap.parse_args()
    client = make_client(args.raw_dir)
    today = datetime.date.today().isoformat()
    if args.dry_run:
        year = default_years(today)[-1]
        actas = parse_actas(client.post_form(ACTAS, {"busqueda_actas[anio]": str(year),
                                                     "busqueda_actas[titulo]": ""}, FEED, "dry"))
        print("ar-rollcalls: Senate {0}: {1} acta(s) listed, {2} with a detail page, the last on "
              "{3}".format(year, len(actas), sum(a["has_detail"] for a in actas),
                           max((a["date"] for a in actas), default="-")))
        knock_votaciones(client)
        return 0
    conn = db.init_db(db.connect(args.db))
    if args.reclassify:
        reclassify(conn)
        summary(conn)
        conn.close()
        return 0
    tax = load_terms()
    wl = empty_watchlist()
    budget = drain.Budget(args.budget_seconds)
    gaps = 0
    def members(label, fn):
        try:
            count = fn(conn, client, today)
            print("ar-rollcalls: {0} sitting {1}".format(count, label))
            return 0
        except (FetchError, ValueError, KeyError, TypeError) as exc:
            _gap(conn, today, "members {0}: {1}".format(label, exc))
            conn.commit()
            print("  [gap] members {0}: {1}".format(label, str(exc)[:80]))
            return 1

    if not args.no_members:
        gaps += members("senadores", pull_senators)
    # ONE datos.hcdn.gob.ar request a run, no retry: the roster when due,
    # else the watched expedientes while one is missing, else a month of the
    # register (the docstring, 21 October 2026).
    if args.no_hcdn:
        gaps += skip_hcdn(conn, client, today, members=not args.no_members)
    else:
        _, g = pull_datos(conn, make_client(args.raw_dir, retries=0), today, tax, wl,
                          members=not args.no_members, proyectos=not args.no_proyectos,
                          since=args.since, budget=budget, fallback_client=client)
        gaps += g
    if not args.no_senate:
        s = pull_senate(conn, client, today, args.years or senate_years(conn, today), tax, wl,
                        budget=budget, limit=args.limit)
        gaps += s["gaps"]
        print("ar-rollcalls: Senate: {0} acta(s) listed, {1} new, {2} on our ground; {3} "
              "position(s), {4} dropped as unidentified; {5} expediente(s) and {6} Orden(es) del Dia "
              "read, {7} stored acta(s) linked to their bills; {8} gap(s)".format(
                  s["listed"], s["new"], s["ours"], s["votes"], s["dropped"], s["expedientes"],
                  s["ordenes"], s["relinked"], s["gaps"]))
    if not args.no_hcdn:
        knock_votaciones(client)
    # Divisions inherit from expedientes, and an expediente can gain an area
    # after its division was stored (a watchlist entry): settle both.
    reclassify(conn, tax)
    summary(conn)
    conn.close()
    return GAPS_EXIT if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
