#!/usr/bin/env python3
"""Colombia's Congress: proyectos de ley (both chambers), Cámara plenary
attendance, and the Senate's published plenary roll calls.

    python3 tools/co_rollcalls.py                     # the weekly pull
    python3 tools/co_rollcalls.py --dry-run           # read every source, store nothing
    python3 tools/co_rollcalls.py --reclassify        # re-derive areas, offline
    python3 tools/co_rollcalls.py --db /tmp/co.db --raw-dir /tmp/co-raw   # a scratch run

PHASE 1 (9 October 2026). See docs/colombia-scope.md. No edition reads these
tables yet. Every source is open and keyless:

  * www.camara.gov.co/wp-admin/admin-ajax.php, action get_proyectos_ley_page:
    the Cámara's own bill register, the list its /proyectos-de-ley/ page
    draws. A POST with the page's public nonce (read fresh from the page each
    run; it is the same for every anonymous visitor). 100 rows a page at
    most. Current to the day (426/2026C, filed 1 October, was listed on the
    9th).
  * www.datos.gov.co/resource/kcxp-nxum.json: the same register as open data
    (Socrata), with the 'objeto del proyecto' the listing lacks. It lags the
    site by about three weeks (refreshed 17 September 2026: 302 rows for
    2026-2027 against the site's 402), so the site is the list and the open
    data adds the objeto where it has one.
  * leyes.senado.gov.co/api/search_pdly.php and search_pal.php: the Senate's
    register of proyectos de ley and actos legislativos. A POST per
    legislatura; titles, authors, committee and status, no summary. The
    server drops the connection now and then, so each POST is tried four
    times.
  * www.datos.gov.co/resource/ucmr-52df.json: the Senate's plenary roll calls
    with every senator's yes or no. 16,733 positions, 14 February 2017 to
    25 September 2024; nothing since. Read whole every run (one request) so
    the day the Senate resumes publishing is noticed.
  * www.datos.gov.co/resource/48i3-vuny.json: Cámara plenary attendance, one
    row per representative, one column per sitting (nine sittings, 20 July
    to 25 August 2026, refreshed 18 September).

NO CURRENT ROLL CALLS. Neither chamber publishes the 2026-2030 Congress's
per-member votes in any structured form. They exist only in the Gaceta del
Congreso, months late, and the electronic register is printed there as an
IMAGE (docs/colombia-scope.md, "Votes"). This collector stores what is open;
the edition must say what it cannot see.

CLASSIFICATION: config/watchlist-co.yaml by bill key, and the Spanish
taxonomy (config/taxonomy-es.yaml, approved and generated at the countries
merge; its 'co' terms). Matching folds accents on both sides: Colombian
titles drop them freely ("GENERO", "PROTECCION").

THE SENATE'S ROLL CALLS ARE CLASSIFIED BY THEIR BILL'S WORDS (21 October
2026, branch ar-co-votes). Until then no Colombian vote had an area: a
question in the file names its bill by number only ("Proyecto de Ley número
152 de 2016 Senado, 262 de 2017 Cámara"), a division took its areas from
co_bills by key, and co_bills holds the live legislaturas only (2025-2027)
while the file ends in September 2024. Now each division's bill is looked up
ONCE (bill_title NULL means not yet asked; '' means asked, not found): first
in the Cámara's open register on datos.gov.co (kcxp-nxum, every legislatura
since 2010, title and objeto; one request for the legislaturas the
unlooked-up questions name), by the Senate number or the Cámara number the
question gives; then, for bills that never reached the Cámara, in the
Senate's own register (search_pdly / search_pal for that legislatura, at
most SENATE_LOOKUP_MAX POSTs a run). The title and objeto are stored on the
division (bill_title, bill_objeto, bill_source), the taxonomy and the
watchlist read them (own_areas, matched_terms, tier) and `areas` adds any
co_bills row's areas for either number. Measured on the 21 October store
(309fb0a88efe): 227 of 241 questions titled from the one register request,
10 on our ground before the edition's noise rules (divorce by one spouse's
will, 2023; early-warning system for sexual violence against children,
2021; breastfeeding; infertility as a disease; organ donation; ...).
CO_RECLASSIFY=true (jobs/co-weekly.sh) re-derives them offline.

IS COLLECTION STALE? No: the source is. The Senate's file ucmr-52df was last
updated on 29 October 2024 (Socrata's data_updated_at) and its newest vote
is 25 September 2024; the weekly reads it whole, so the day it moves the
log's "latest" moves. A catalogue search of datos.gov.co for "votaciones"
(21 October 2026) found no other chamber vote dataset. The 2026-2030
Congress's per-member votes exist only as images in the Gaceta del Congreso
(docs/colombia-scope.md, "Votes: the gap").

Separation guarantee: writes co_* tables and the shared gaps table only.
ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import co_store, db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "co-rollcalls"
TAXONOMY_ES = os.path.join(ROOT, "config", "taxonomy-es.yaml")
# The country this collector matches for: a shared language list
# (taxonomy-es, -pt, -nl, -it, -fr, -atch) tags a country's own terms
# [only: ...] and filter.load_taxonomy keeps only ours (10 October 2026).
TAXONOMY_COUNTRY = "co"
WATCHLIST = os.path.join(ROOT, "config", "watchlist-co.yaml")

CAMARA_PAGE = "https://www.camara.gov.co/proyectos-de-ley/"
CAMARA_AJAX = "https://www.camara.gov.co/wp-admin/admin-ajax.php"
CAMARA_BILL = "https://www.camara.gov.co/{0}/"
CAMARA_PER_PAGE = 100           # the server caps per_page at 100 (asked for 500, got 100)
SENADO_SEARCH = "https://leyes.senado.gov.co/api/search_{0}.php"   # pdly / pal
DATOS = "https://www.datos.gov.co/resource/{0}.json"
CAMARA_DATASET = "kcxp-nxum"
SENATE_VOTES_DATASET = "ucmr-52df"
ATTENDANCE_DATASET = "48i3-vuny"

# A proyecto may be considered in at most two legislaturas (Constitution,
# art. 162), so the live set is the current legislatura and the one before.
# The Cámara's own ids for them, from the <select> on its register page.
# Oldest first: a bill listed in both (the Senate's 2026-2027 search returns
# a 2025 bill still in passage) keeps the newer legislatura.
LEGISLATURAS = {"2025-2026": "13", "2026-2027": "20"}
POST_TRIES = 4
SENATE_LOOKUP_MAX = 8  # Senate register POSTs a run for bills the Cámara register lacks
BUDGET_S = 1800
GAPS_EXIT = 3          # stored what it could, recorded gaps: jobs/co-weekly.sh publishes
HIDDEN_AREAS = {11}    # area 11 is collated, never campaigned


# --- small helpers -----------------------------------------------------------

def deaccent(text):
    """Strip accents, keep case: 'GÉNERO' -> 'GENERO'. Ñ becomes N, which is
    what an accentless title writes anyway."""
    norm = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in norm if not unicodedata.combining(ch))


def name_key(chamber, name):
    folded = re.sub(r"\s+", " ", deaccent(name or "").lower()).strip()
    return "{0}/{1}".format(chamber, folded) if folded else None


def _year(raw):
    year = int(raw)
    return year + 2000 if year < 100 else year


_NUMBER = re.compile(r"^\s*0*(\d+)\s*/\s*(\d{4}|\d{2})(?!\d)\s*([CS])?", re.I)


def bill_key(raw, default_chamber, acto=False):
    """'426/2026C' -> 'camara/2026/426'; '012/2025S' -> 'senado/2025/12';
    '289/26' (Senate register) -> 'senado/2026/289'; '152/26 Acum 157/26'
    -> 'senado/2026/152' (the first number is the bill the others joined).
    'No aplica', '' and None -> None.

    THE SENATE NUMBERS ACTOS LEGISLATIVOS IN A SERIES OF THEIR OWN: in
    2026-2027 the Senate's proyecto de ley 01/26 (animal protection) and its
    acto legislativo 01/26 (sport in article 52) are different bills. So a
    Senate acto legislativo is keyed 'senado/2026/AL1'. The Cámara numbers
    both kinds in one series (402 numbers, 402 bills, 2026-2027), so its keys
    carry no prefix."""
    hit = _NUMBER.match(raw or "")
    if not hit:
        return None
    number, year, letter = hit.groups()
    chamber = {"C": "camara", "S": "senado"}.get((letter or "").upper(), default_chamber)
    prefix = "AL" if (acto and chamber == "senado") else ""
    return "{0}/{1}/{2}{3}".format(chamber, _year(year), prefix, int(number))


def split_key(key):
    chamber, year, number = key.split("/")
    return chamber, int(year), int(number.replace("AL", ""))


def _is_acto(kind):
    return "acto legislativo" in deaccent(kind or "").lower()


_QUESTION_BILL = re.compile(
    r"((?:Proyecto\s+de\s+(?:Ley|Acto\s+Legislativo)|Acto\s+Legislativo)[^0-9]{0,40}?)"
    r"(?:n[uú]mero\s+|No\.?\s*|N[°º]\s*)?0*(\d+)\s+de\s+(\d{4})\s+(Senado|C[aá]mara)", re.I)


def question_bill(text):
    """The bill a roll-call question names: 'Ponencia Para Segundo Debate al
    Proyecto de Ley Orgánica 002 de 2016 Senado, 004 de 2016 Cámara.' ->
    'senado/2016/2'. The first number named wins. 'Proyecto de Acto
    Legislativo 38 de 2019 Senado' -> 'senado/2019/AL38'."""
    hit = _QUESTION_BILL.search(text or "")
    if not hit:
        return None
    lead, number, year, chamber = hit.groups()
    chamber = "senado" if chamber.lower().startswith("s") else "camara"
    acto = "acto" in lead.lower()
    return bill_key("{0}/{1}".format(number, year), chamber, acto)


_QUESTION_CAMARA = re.compile(r"0*(\d+)\s+de\s+(\d{4})\s+C[aá]mara", re.I)


def question_keys(text):
    """(Senate key, Cámara key) a question names; either may be None.
    'Proyecto de Ley número 174 de 2017 Senado, 262 de 2017 Cámara' ->
    ('senado/2017/174', 'camara/2017/262'). The Cámara number is the one
    beside the word Cámara, wherever it stands."""
    first = question_bill(text)
    camara = None
    hit = _QUESTION_CAMARA.search(text or "")
    if hit:
        camara = bill_key("{0}/{1}".format(*hit.groups()), "camara")
    senado = first if first and first.startswith("senado/") else None
    return senado, camara or (first if first and first.startswith("camara/") else None)


def _date(raw):
    """'2026 Sep 11 12:00:00 AM', '2026/10/06', '2026-07-20', '1/10/2026' -> ISO, else None."""
    raw = (raw or "").strip()
    for fmt in ("%Y %b %d %I:%M:%S %p", "%Y/%m/%d", "%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            day = datetime.datetime.strptime(raw, fmt).date()
            # A typed year (one vote dated 7025-06-16 in the store, 8 Dec 2026)
            # is no date: the caller treats it as unread.
            return day.isoformat() if 1990 <= day.year <= datetime.date.today().year + 1 else None
        except ValueError:
            continue
    return None


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def _post(client, url, fields, slug, log=print, sleep=time.sleep):
    """post_form never retries (a POST is not obviously safe to repeat). These
    are read-only searches, and leyes.senado.gov.co drops the connection now
    and then (one of eleven POSTs on 9 October 2026), so try a few times."""
    last = None
    for attempt in range(POST_TRIES):
        try:
            return client.post_form(url, fields, FEED, slug, archive=True)
        except FetchError as exc:
            last = exc
            if attempt + 1 < POST_TRIES:
                log("  retry {0}/{1} {2}: {3}".format(attempt + 1, POST_TRIES - 1, slug,
                                                      str(exc.cause)[:60]))
                sleep(5 * (attempt + 1))
    raise last


# --- classification ----------------------------------------------------------

def load_taxonomy_es(path=TAXONOMY_ES):
    """The Spanish taxonomy with every term accent-folded, or None when the
    file does not exist (it is generated only once Chris approves the list)."""
    if not os.path.exists(path):
        return None
    tax = filt.load_taxonomy(path, country=TAXONOMY_COUNTRY)
    for tiers in tax.terms.values():
        for tier, compiled in tiers.items():
            refolded = []
            for term, _pattern, _cs, guards, vetoes in compiled:
                pattern, cs = filt._compile_term(deaccent(term))
                refolded.append((term, pattern, cs, guards, vetoes))
            tiers[tier] = refolded
    return tax


# The watchlist is applied by key below, so the filter itself gets no entities.
_NO_WATCH = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def classify(tax, key, *texts, wl_path=None):
    """(areas, matched_terms, tier) for one bill: the taxonomy over its own
    words (accents folded) and the watchlist by key."""
    areas, terms, tier = set(), [], None
    if tax is not None:
        text = deaccent(" ".join(t for t in texts if t))
        res = filt.filter_item(tax, _NO_WATCH, text)
        areas |= set(res.issue_areas or [])
        terms += list(res.matched_terms or [])
        tier = res.tier
    watched = co_store.watchlist(wl_path or WATCHLIST).get(key)
    if watched:
        areas |= set(watched[0])
        terms.append("watchlist-co:" + key)
        tier = 1 if tier is None else min(tier, 1)
    return sorted(areas), terms, tier


def on_our_ground(areas):
    return any(a not in HIDDEN_AREAS for a in (areas or []))


# --- the Cámara register -----------------------------------------------------

def parse_camara_items(items, legislatura=None):
    """Rows of the Cámara AJAX listing -> bill dicts."""
    out = []
    for it in items or []:
        key = bill_key(it.get("nro_camara"), "camara")
        if not key:
            continue
        authors = "; ".join(part.split("||")[1] for part in (it.get("autores_pack") or "").split("::")
                            if part.count("||") >= 1)
        others = (it.get("otros_autores") or "").strip()
        out.append({
            "bill_key": key, "other_key": bill_key(it.get("nro_senado"), "senado", _is_acto(it.get("tipo"))),
            "kind": it.get("tipo"), "nickname": (it.get("proyecto") or "").strip() or None,
            "title": (it.get("titulo") or "").strip() or None, "objeto": None,
            "status": it.get("estado"), "origin": it.get("origen"),
            "committee": "; ".join(p.split("||")[1] for p in (it.get("comisiones_pack") or "").split("::")
                                   if p.count("||") >= 1) or None,
            "legislatura": it.get("vigencia") or legislatura,
            "authors": "; ".join(x for x in (authors, others) if x) or None,
            "filed_at": None,
            "url": CAMARA_BILL.format(it["link_web"]) if it.get("link_web") else None,
            "source": "camara.gov.co",
        })
    return out


def parse_camara_datos(rows):
    """Rows of datos.gov.co kcxp-nxum -> {bill_key: bill dict}."""
    out = {}
    for r in rows or []:
        key = bill_key(r.get("no_c_mara"), "camara")
        if not key:
            continue
        link = r.get("link_del_proyecto")
        out[key] = {
            "bill_key": key, "other_key": bill_key(r.get("no_senado"), "senado", _is_acto(r.get("tipo_de_ley"))),
            "kind": r.get("tipo_de_ley"), "nickname": (r.get("proyecto") or "").strip() or None,
            "title": (r.get("t_tulo") or "").strip() or None,
            "objeto": (r.get("objeto_del_proyecto") or "").strip() or None,
            "status": r.get("estado_de_ley"), "origin": r.get("origen_de_ley"),
            "committee": r.get("comisi_n_es_"), "legislatura": r.get("legislatura"),
            "authors": r.get("autores"), "filed_at": _date(r.get("fecha_c_mara")),
            "url": link.get("url") if isinstance(link, dict) else link,
            "source": "datos.gov.co/" + CAMARA_DATASET,
        }
    return out


def camara_nonce(page_html):
    hit = re.search(r'PL_NONCE\s*:\s*"([0-9a-f]+)"', page_html or "")
    return hit.group(1) if hit else None


def pull_camara(client, legislaturas=LEGISLATURAS, log=print, sleep=time.sleep):
    """(bills, gap details) from the Cámara site, then the open data merged in."""
    bills, gaps = {}, []
    try:
        nonce = camara_nonce(client.get_text(CAMARA_PAGE, FEED, "camara-proyectos-page", archive=False))
    except FetchError as exc:
        nonce, gaps = None, gaps + ["camara register page: {0}".format(exc)]
    if nonce is None and not gaps:
        gaps.append("camara register page: no PL_NONCE (page changed?)")
    for leg, leg_id in (legislaturas.items() if nonce else []):
        page, pages = 1, 1
        while page <= pages:
            try:
                raw = _post(client, CAMARA_AJAX, {
                    "action": "get_proyectos_ley_page", "_ajax_nonce": nonce, "page": page,
                    "per_page": CAMARA_PER_PAGE, "term": "", "comision": "", "tipo": "All",
                    "estado": "All", "origen": "All", "legislatura": leg_id, "ley_numero": "",
                    "ley_fecha": "", "comision_adv": "All"},
                    "camara-{0}-p{1}".format(leg, page), log=log, sleep=sleep)
                body = json.loads(raw)
                if not body.get("success"):
                    raise ValueError("success=false: {0}".format(str(body)[:80]))
            except (FetchError, ValueError) as exc:
                gaps.append("camara register {0} page {1}: {2}".format(leg, page, exc))
                break
            data = body.get("data") or {}
            pages = int(data.get("total_pages") or 0)
            for b in parse_camara_items(data.get("items"), leg):
                bills[b["bill_key"]] = b
            page += 1
    # The open data: the objeto for bills the site listed, and the whole row
    # for any it did not (the site failed, or a bill fell off its listing).
    where = "legislatura in({0})".format(",".join("'{0}'".format(x) for x in legislaturas))
    url = DATOS.format(CAMARA_DATASET) + "?$limit=50000&$where=" + quote(where)
    try:
        datos = parse_camara_datos(client.get_json(url, FEED, "datos-" + CAMARA_DATASET))
    except (FetchError, ValueError) as exc:
        datos, gaps = {}, gaps + ["datos.gov.co {0}: {1}".format(CAMARA_DATASET, exc)]
    for key, row in datos.items():
        if key in bills:
            bills[key]["objeto"] = row["objeto"]
            bills[key]["filed_at"] = row["filed_at"]
        else:
            bills[key] = row
    return list(bills.values()), gaps


# --- the Senate register -----------------------------------------------------

def parse_senado(body, legislatura, kind):
    out = []
    for r in (body or {}).get("data") or []:
        key = bill_key(r.get("numero_senado"), "senado", kind == "pal")
        if not key:
            continue
        out.append({
            "bill_key": key, "other_key": bill_key(r.get("numero_camara"), "camara"),
            "kind": "Acto Legislativo" if kind == "pal" else "Proyecto de Ley",
            "nickname": None, "title": (r.get("titulo") or "").strip() or None, "objeto": None,
            "status": r.get("estado"), "origin": None,
            "committee": (r.get("comision") or "").strip() or None, "legislatura": legislatura,
            "authors": (r.get("autor") or "").strip() or None, "filed_at": None,
            "url": "https://leyes.senado.gov.co/api/get_detalle_{0}.php?id={1}".format(kind, r.get("id")),
            "source": "leyes.senado.gov.co",
        })
    return out


def pull_senado(client, legislaturas=LEGISLATURAS, log=print, sleep=time.sleep):
    bills, gaps = {}, []
    for leg in legislaturas:
        for kind in ("pdly", "pal"):
            slug = "senado-{0}-{1}".format(kind, leg)
            try:
                body = json.loads(_post(client, SENADO_SEARCH.format(kind), {"legislatura": leg},
                                        slug, log=log, sleep=sleep))
            except (FetchError, ValueError) as exc:
                gaps.append("senado register {0} {1}: {2}".format(kind, leg, exc))
                continue
            rows = parse_senado(body, leg, kind)
            if int(body.get("total_results") or 0) != len(body.get("data") or []):
                gaps.append("senado register {0} {1}: total_results {2} but {3} rows".format(
                    kind, leg, body.get("total_results"), len(body.get("data") or [])))
            for b in rows:
                bills[b["bill_key"]] = b
    return list(bills.values()), gaps


# --- storing bills -----------------------------------------------------------

def store_bill(conn, tax, b, today, wl_path=None):
    chamber, year, number = split_key(b["bill_key"])
    areas, terms, tier = classify(tax, b["bill_key"], b.get("nickname"), b.get("title"),
                                  b.get("objeto"), wl_path=wl_path)
    cols = ("other_key", "kind", "nickname", "title", "objeto", "status", "origin", "committee",
            "legislatura", "authors", "filed_at", "url", "source")
    conn.execute(
        "INSERT INTO co_bills (bill_key, chamber, year, number, {0}, areas, matched_terms, tier, "
        "first_seen, last_seen) VALUES (?,?,?,?,{1},?,?,?,?,?) ON CONFLICT(bill_key) DO UPDATE SET "
        "{2}, areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "last_seen=excluded.last_seen".format(
            ", ".join(cols), ",".join("?" * len(cols)),
            ", ".join("{0}=COALESCE(excluded.{0}, co_bills.{0})".format(c) for c in cols)),
        (b["bill_key"], chamber, year, number) + tuple(b.get(c) for c in cols)
        + (co_store.dumps(areas), co_store.dumps(terms), tier, today, today))
    return areas


# --- Cámara attendance -------------------------------------------------------

_SESSION = re.compile(r"^sesi_n_plenaria_(cp_)?(\d{2})_(\d{2})_(\d{4})(?:_\d+)?$")


def parse_attendance(rows):
    """(members, attendance) from datos.gov.co 48i3-vuny: one row per
    representative ('sesion' holds the NAME), one column per sitting."""
    members, marks = [], []
    for r in rows or []:
        key = name_key("camara", r.get("sesion"))
        if not key:
            continue
        members.append({"member_key": key, "chamber": "camara", "name": r.get("sesion"),
                        "party": r.get("partido_politico"), "department": r.get("departamento"),
                        "source": "datos.gov.co/" + ATTENDANCE_DATASET})
        for col, val in r.items():
            hit = _SESSION.match(col)
            if not hit:
                continue
            cp, dd, mm, yyyy = hit.groups()
            marks.append({"member_key": key, "session": col,
                          "date": "{0}-{1}-{2}".format(yyyy, mm, dd), "joint": 1 if cp else 0,
                          "status": (val or "").strip() or None})
    return members, marks


def store_member(conn, m, today):
    conn.execute(
        "INSERT INTO co_members (member_key, chamber, name, party, department, source, first_seen, "
        "last_seen) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET "
        "name=excluded.name, party=COALESCE(excluded.party, co_members.party), "
        "department=COALESCE(excluded.department, co_members.department), "
        "source=excluded.source, last_seen=excluded.last_seen",
        (m["member_key"], m["chamber"], m["name"], m.get("party"), m.get("department"),
         m.get("source"), today, today))


def pull_attendance(conn, client, today):
    rows = client.get_json(DATOS.format(ATTENDANCE_DATASET) + "?$limit=5000", FEED,
                           "datos-" + ATTENDANCE_DATASET)
    members, marks = parse_attendance(rows)
    for m in members:
        store_member(conn, m, today)
    conn.executemany(
        "INSERT INTO co_attendance (member_key, session, date, joint, status) VALUES (?,?,?,?,?) "
        "ON CONFLICT(member_key, session) DO UPDATE SET status=excluded.status",
        [(x["member_key"], x["session"], x["date"], x["joint"], x["status"]) for x in marks])
    return len(members), len({x["session"] for x in marks})


# --- the Senate's published roll calls ---------------------------------------

def division_key(chamber, date, question):
    digest = hashlib.sha1((question or "").strip().encode("utf-8")).hexdigest()[:10]
    return "{0}-{1}-{2}".format(chamber, date, digest)


def parse_senate_votes(rows):
    """Rows of datos.gov.co ucmr-52df (fecha, fullname, proyecto, vote) ->
    {division_key: division}. One division is one question on one day."""
    divisions = {}
    for r in rows or []:
        date = _date(r.get("fecha"))
        question = (r.get("proyecto") or "").strip()
        member = name_key("senado", r.get("fullname"))
        vote = (r.get("vote") or "").strip().lower()
        if not (date and question and member):
            continue
        key = division_key("senado", date, question)
        d = divisions.setdefault(key, {"division_key": key, "chamber": "senado", "date": date,
                                       "question": question, "bill_key": question_bill(question),
                                       "votes": {}, "names": {}})
        d["votes"][member] = {"si": "yes", "sí": "yes", "no": "no"}.get(vote, vote)
        d["names"][member] = r.get("fullname").strip()
    return divisions


def _bill_areas(conn, key):
    row = conn.execute("SELECT areas FROM co_bills WHERE bill_key=?", (key,)).fetchone() if key else None
    return json.loads(row[0] or "[]") if row else []


def pull_senate_votes(conn, client, today):
    rows = client.get_json(DATOS.format(SENATE_VOTES_DATASET) + "?$limit=100000", FEED,
                           "datos-" + SENATE_VOTES_DATASET)
    divisions = parse_senate_votes(rows)
    for d in divisions.values():
        for member, name in d["names"].items():
            conn.execute("INSERT INTO co_members (member_key, chamber, name, source, first_seen, "
                         "last_seen) VALUES (?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET "
                         "last_seen=excluded.last_seen",
                         (member, "senado", name, "datos.gov.co/" + SENATE_VOTES_DATASET, today, today))
        yes = sum(1 for v in d["votes"].values() if v == "yes")
        no = sum(1 for v in d["votes"].values() if v == "no")
        other = question_keys(d["question"])[1]
        other = other if other != d["bill_key"] else None
        conn.execute(
            "INSERT INTO co_divisions (division_key, chamber, date, question, bill_key, other_key, "
            "yes, no, source, areas, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(division_key) DO UPDATE SET yes=excluded.yes, no=excluded.no, "
            "bill_key=excluded.bill_key, other_key=excluded.other_key, last_seen=excluded.last_seen",
            (d["division_key"], "senado", d["date"], d["question"], d["bill_key"], other, yes, no,
             "datos.gov.co/" + SENATE_VOTES_DATASET,
             co_store.dumps(_bill_areas(conn, d["bill_key"])), today, today))
        conn.executemany(
            "INSERT INTO co_votes (division_key, member_key, position) VALUES (?,?,?) "
            "ON CONFLICT(division_key, member_key) DO UPDATE SET position=excluded.position",
            [(d["division_key"], m, v) for m, v in d["votes"].items()])
    latest = max((d["date"] for d in divisions.values()), default=None)
    return len(divisions), sum(len(d["votes"]) for d in divisions.values()), latest


# --- the divisions' bills: titles looked up once (21 October 2026) -----------

def legislaturas_for(key):
    """A bill numbered in year Y was filed in legislatura (Y-1)-Y or Y-(Y+1)
    (a legislatura runs 20 July to 20 June)."""
    if not key:
        return set()
    year = split_key(key)[1]
    return {"{0}-{1}".format(year - 1, year), "{0}-{1}".format(year, year + 1)}


def _camara_index(raw_rows):
    """kcxp-nxum rows -> ({senado key: [rows]}, {camara key: [rows]}). Lists:
    the register repeats a Cámara number now and then (004/2016C is both a
    card-fees bill and the Ley Orgánica on the peace spokesmen)."""
    by_sen, by_cam = {}, {}
    for raw in raw_rows or []:
        for key, row in parse_camara_datos([raw]).items():
            by_cam.setdefault(key, []).append(row)
            if row.get("other_key"):
                by_sen.setdefault(row["other_key"], []).append(row)
    return by_sen, by_cam


def _pick(candidates, question):
    """One register row for a question, or None when it cannot be told: a
    single title, or the one whose kind ('Ley Orgánica', 'Acto Legislativo')
    the question names. Never a guess between two different bills."""
    rows = list({(r.get("title") or "", r.get("kind") or ""): r for r in candidates or []}.values())
    if len(rows) == 1:
        return rows[0]
    q = deaccent(question or "").lower()
    named = [r for r in rows if r.get("kind") and deaccent(r["kind"]).lower() in q]
    return named[0] if len(named) == 1 else None


def _set_title(conn, dkey, row, source):
    conn.execute("UPDATE co_divisions SET bill_title=?, bill_objeto=?, bill_source=? "
                 "WHERE division_key=?",
                 (" ".join(x for x in ((row.get("nickname") or "").strip(),
                                       (row.get("title") or "").strip()) if x) or "",
                  row.get("objeto"), source, dkey))


def lookup_division_bills(conn, client, today, log=print, sleep=time.sleep):
    """Title every division whose bill has not been looked up yet. Returns
    (titled, not found, gap details). A register that fails leaves its rows
    NULL, so the next run asks again; only a lookup that succeeded and found
    nothing writes ''."""
    todo = conn.execute("SELECT division_key, bill_key, other_key, question FROM co_divisions "
                        "WHERE bill_title IS NULL").fetchall()
    questions = {d: q for d, _b, _o, q in todo}
    todo = [(d, b, o) for d, b, o, _q in todo]
    if not todo:
        return 0, 0, []
    gaps, titled = [], 0
    legs = set()
    for _dkey, bkey, okey in todo:
        legs |= legislaturas_for(bkey) | legislaturas_for(okey)
    found = {}
    camara_ok = senado_ok = True
    if legs:
        where = "legislatura in({0})".format(",".join("'{0}'".format(x) for x in sorted(legs)))
        url = DATOS.format(CAMARA_DATASET) + "?$limit=50000&$where=" + quote(where)
        try:
            by_sen, by_cam = _camara_index(
                client.get_json(url, FEED, "datos-{0}-divisions".format(CAMARA_DATASET)))
        except (FetchError, ValueError) as exc:
            gaps.append("datos.gov.co {0} (division bills): {1}".format(CAMARA_DATASET, exc))
            by_sen, by_cam, camara_ok = {}, {}, False
        for dkey, bkey, okey in todo:
            q = questions[dkey]
            row = None
            for index, key in ((by_sen, bkey), (by_cam, bkey), (by_cam, okey), (by_sen, okey)):
                row = _pick(index.get(key), q) if key else None
                if row:
                    break
            if row:
                found[dkey] = (row, "datos.gov.co/" + CAMARA_DATASET)
    # Bills that never reached the Cámara: the Senate's own register.
    left = [(d, b) for d, b, _o in todo if d not in found and b and b.startswith("senado/")]
    asks = sorted({(leg, "pal" if "/AL" in b else "pdly") for _d, b in left
                   for leg in legislaturas_for(b)}, reverse=True)
    if len(asks) > SENATE_LOOKUP_MAX:
        log("  division bills: {0} Senate register searches wanted, {1} asked this run; the "
            "rest next run".format(len(asks), SENATE_LOOKUP_MAX))
        asks, senado_ok = asks[:SENATE_LOOKUP_MAX], False
    senate = {}
    for leg, kind in asks:
        slug = "senado-{0}-{1}-divisions".format(kind, leg)
        try:
            body = json.loads(_post(client, SENADO_SEARCH.format(kind), {"legislatura": leg},
                                    slug, log=log, sleep=sleep))
        except (FetchError, ValueError) as exc:
            gaps.append("senado register {0} {1} (division bills): {2}".format(kind, leg, exc))
            senado_ok = False
            continue
        for b in parse_senado(body, leg, kind):
            senate.setdefault(b["bill_key"], b)
    for dkey, bkey in left:
        if bkey in senate:
            found[dkey] = (senate[bkey], "leyes.senado.gov.co")
    missing = 0
    for dkey, _bkey, _okey in todo:
        if dkey in found:
            _set_title(conn, dkey, *found[dkey])
            titled += 1
        elif camara_ok and senado_ok:
            conn.execute("UPDATE co_divisions SET bill_title='' WHERE division_key=?", (dkey,))
            missing += 1
    conn.commit()
    return titled, missing, gaps


def classify_division(conn, tax, bill_key, other_key, title, objeto, wl_path=None):
    """(own areas, combined areas, matched terms, tier) for one division: the
    taxonomy and the watchlist over its bill's words, plus whatever co_bills
    or the watchlist says of either number the question gives."""
    own, terms, tier = classify(tax, bill_key or other_key, title, objeto, wl_path=wl_path)
    combined = set(own) | set(_bill_areas(conn, bill_key)) | set(_bill_areas(conn, other_key))
    if other_key and bill_key:
        watched = co_store.watchlist(wl_path or WATCHLIST).get(other_key)
        if watched:
            combined |= set(watched[0])
            terms = terms + ["watchlist-co:" + other_key]
            tier = 1 if tier is None else min(tier, 1)
    return own, sorted(combined), terms, tier


def classify_divisions(conn, tax, wl_path=None):
    """Re-derive every division's areas. Offline. Returns the number on our ground."""
    ours = 0
    for dkey, bkey, okey, title, objeto in conn.execute(
            "SELECT division_key, bill_key, other_key, bill_title, bill_objeto "
            "FROM co_divisions").fetchall():
        own, areas, terms, tier = classify_division(conn, tax, bkey, okey, title, objeto, wl_path)
        conn.execute("UPDATE co_divisions SET own_areas=?, areas=?, matched_terms=?, tier=? "
                     "WHERE division_key=?",
                     (co_store.dumps(own), co_store.dumps(areas), co_store.dumps(terms), tier, dkey))
        ours += on_our_ground(areas)
    conn.commit()
    return ours


# --- reclassify, summary, main -----------------------------------------------

def reclassify(conn, tax=None, wl_path=None, log=print):
    """Re-derive every stored bill's areas (taxonomy-es + watchlist-co), then
    every division's (its bill's words, and its bills' rows). Offline."""
    tax = load_taxonomy_es() if tax is None else tax
    n = 0
    for key, nick, title, objeto in conn.execute(
            "SELECT bill_key, nickname, title, objeto FROM co_bills").fetchall():
        areas, terms, tier = classify(tax, key, nick, title, objeto, wl_path=wl_path)
        conn.execute("UPDATE co_bills SET areas=?, matched_terms=?, tier=? WHERE bill_key=?",
                     (co_store.dumps(areas), co_store.dumps(terms), tier, key))
        n += 1
    conn.commit()
    classify_divisions(conn, tax, wl_path=wl_path)
    log("co-rollcalls: reclassified {0} bill(s){1}".format(
        n, "" if tax is not None else " (no config/taxonomy-es.yaml yet: watchlist-co only)"))
    return n


def summary(conn, log=print):
    def n(sql):
        return conn.execute(sql).fetchone()[0]

    def ours(table):
        return sum(1 for (a,) in conn.execute("SELECT areas FROM {0}".format(table))
                   if on_our_ground(json.loads(a or "[]")))

    log("store: co_bills {0} ({1} on our ground; camara {2}, senado {3}), co_members {4}, "
        "co_attendance {5}, co_divisions {6} ({7} on our ground), co_votes {8}".format(
            n("SELECT COUNT(*) FROM co_bills"), ours("co_bills"),
            n("SELECT COUNT(*) FROM co_bills WHERE chamber='camara'"),
            n("SELECT COUNT(*) FROM co_bills WHERE chamber='senado'"),
            n("SELECT COUNT(*) FROM co_members"), n("SELECT COUNT(*) FROM co_attendance"),
            n("SELECT COUNT(*) FROM co_divisions"), ours("co_divisions"),
            n("SELECT COUNT(*) FROM co_votes")))


def make_client(raw_dir=None):
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw")), FEED)
    # Small government servers: a second between requests to each.
    for host in ("www.camara.gov.co", "leyes.senado.gov.co", "www.datos.gov.co"):
        client.set_host_throttle(host, 1.0)
    return client


def run(conn, client, today, tax=None, log=print, sleep=time.sleep, budget=None,
        do_bills=True, do_attendance=True, do_votes=True):
    """One weekly pull. Returns the number of gaps recorded."""
    gaps = 0
    if do_bills:
        for name, puller in (("camara", pull_camara), ("senado", pull_senado)):
            bills, g = puller(client, log=log, sleep=sleep)
            for b in bills:
                store_bill(conn, tax, b, today)
            for detail in g:
                _gap(conn, today, detail)
                log("  [gap] " + detail[:110])
            gaps += len(g)
            conn.commit()
            log("co-rollcalls: {0} register: {1} bill(s), {2} on our ground, {3} gap(s)".format(
                name, len(bills),
                sum(1 for b in bills if on_our_ground(_bill_areas(conn, b["bill_key"]))), len(g)))
    if do_attendance:
        try:
            members, sessions = pull_attendance(conn, client, today)
            log("co-rollcalls: Cámara attendance: {0} representative(s), {1} sitting(s)".format(
                members, sessions))
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "attendance {0}: {1}".format(ATTENDANCE_DATASET, exc))
            log("  [gap] attendance: {0}".format(str(exc)[:90]))
            gaps += 1
        conn.commit()
    if do_votes:
        try:
            divisions, votes, latest = pull_senate_votes(conn, client, today)
            log("co-rollcalls: Senate published roll calls: {0} division(s), {1} position(s), "
                "latest {2}".format(divisions, votes, latest))
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "senate votes {0}: {1}".format(SENATE_VOTES_DATASET, exc))
            log("  [gap] senate votes: {0}".format(str(exc)[:90]))
            gaps += 1
        conn.commit()
        titled, missing, g = lookup_division_bills(conn, client, today, log=log, sleep=sleep)
        for detail in g:
            _gap(conn, today, detail)
            log("  [gap] " + detail[:110])
        gaps += len(g)
        if titled or missing or g:
            log("co-rollcalls: division bills looked up: {0} titled, {1} in neither register, "
                "{2} gap(s)".format(titled, missing, len(g)))
    return gaps


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", help="archive raw payloads here instead of data/raw "
                    "(for a scratch run beside --db)")
    ap.add_argument("--no-bills", action="store_true")
    ap.add_argument("--no-attendance", action="store_true")
    ap.add_argument("--no-votes", action="store_true")
    ap.add_argument("--reclassify", action="store_true",
                    help="re-derive areas for stored bills and divisions, offline")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--dry-run", action="store_true",
                    help="read every source into a throwaway in-memory store")
    args = ap.parse_args()
    today = datetime.date.today().isoformat()
    if args.reclassify:
        conn = db.init_db(db.connect(args.db))
        reclassify(conn)
        summary(conn)
        conn.close()
        return 0
    client = make_client(args.raw_dir)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    tax = load_taxonomy_es()
    if tax is None:
        print("co-rollcalls: no config/taxonomy-es.yaml yet; areas come from watchlist-co only")
    gaps = run(conn, client, today, tax=tax, budget=drain.Budget(args.budget_seconds),
               do_bills=not args.no_bills, do_attendance=not args.no_attendance,
               do_votes=not args.no_votes)
    reclassify(conn, tax=tax, log=lambda *_: None)
    summary(conn)
    conn.close()
    return GAPS_EXIT if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
