#!/usr/bin/env python3
"""Spain's regional parliaments: deputies' questions on our ground, from each parliament's own lists.

Scoped 11 December 2026 (tests/fixtures/es_regions_q, saved from each site with our own user agent;
docs/spain-regions-scope.md). Each list is read and every question's title is classified with the
Spanish taxonomy first; only a question on our ground has its own page asked, where the list lacks the
asker or the date. So a full backfill costs the lists plus a handful of item pages.

    cb  Cantabria    the list by type carries number, date and "presentada por D. X, del Grupo Y"
    an  Andalucía    portipo.do, the whole legislature by type on one page: askers, groups, title, date
    ri  La Rioja     the initiatives list by type (number, date, title); the asker from the item page
    cn  Canarias     the year's JSON (number, date, title) for written questions; oral ones (PO/P,
                     PO/C) have no JSON, so the site's own search form, one reply for the whole
                     legislature; the asker from tramites.py
    ar  Aragón       the Domino view (number, title); asker from the item, date from its BOCA page
    ex  Extremadura  the list by type (title, number); asker and date from the item; the "gvertodos" lists hold the whole legislature, answered ones too

    cl  Castilla y León  no list: one page per number (POP, PE, POC), read upwards from where the
                         last run stopped (a cursor row in esr_record_reads); five missing in a row end it

    vc  Valencia     the site's JSON search, a month a request; the asker from a second one per question
    ib  Balears      webGTP, the Parlament's file search, ten a page with the asker
    pv  País Vasco   its open data, a file per type with everything, through the Spanish route
        (ib-bopib: its archived bulletins, June 2023 to June 2026, since webGTP does not answer the Mini)
        (vc-archive: the archived lists of the group leaders' questions to the Valencian president)
    ga  Galicia        its archived bulletins (the parliament refuses us): March 2024 to October 2026
    md  Madrid         the same: 68 archived bulletins, 2024 to January 2026
        (nc-b: Navarra's archived bulletins, 2023 to early 2025)
    nc  Navarra      the Wayback Machine's copies of the item pages (the site itself refuses us): a sample

Stored in esr_questions
(src/chamber_store's questions shape under the prefix 'esr'); question_id is '<region>:<number>'.
Never asks a host that refuses us; no challenge is ever answered.
"""

from __future__ import annotations

import argparse
import base64
import bisect
import datetime
import hashlib
import html as htmlmod
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, cut_pdf, db, drain, es_regions_store, esr_diario  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.pq_answers_ca import cookie_header  # noqa: E402
import es_regions  # noqa: E402
import esr_chamber  # noqa: E402

CC = "esr"
FEED = "esr-questions"
PAGES = 3                 # list pages per type per weekly run; the backfill passes more
MAX_ITEMS = 60            # item pages per region per run

CB_LIST = "https://parlamento-cantabria.es/actividad/tramitacion-parlamentaria?field_tipo_expediente_target_id={t}&page={p}"
CB_TYPES = {"85137": "written", "85135": "oral", "85136": "oral-committee", "85174": "oral-president"}
CB_HOST = "https://parlamento-cantabria.es"
AN_BASE = ("https://www.parlamentodeandalucia.es/webdinamica/portal-web-parlamento/actividadparlamentaria/"
           "tramitacionencurso/")
AN_LIST = AN_BASE + "decontrol.do?indice={i}"
# The whole legislature by type in one page (scoped 11 December 2026); `situacion` must be present.
AN_ALL = ("https://www.parlamentodeandalucia.es/webdinamica/portal-web-parlamento/actividadparlamentaria/"
          "todaslasiniciativas/portipo.do?seleccion=publicadosen&legislatura={leg}&desdemes=null&desdeanyo=null"
          "&hastames=null&hastaanyo=null&tipogeneral=3&tipoespecifico={t}&estado=&situacion="
          "&accion=Ver+iniciativas&sinpaginacion=1")
# An earlier legislature is too long for one page (the XII has 28,906 written questions, and the server takes a tenth of
# a second for each), so it is asked a month at a time, of any legislature. The form counts its months from 0.
AN_MONTH = (AN_ALL.replace("seleccion=publicadosen&legislatura={leg}", "seleccion=publicadosdesde&legislatura=")
            .replace("desdemes=null&desdeanyo=null&hastames=null&hastaanyo=null",
                     "desdemes={m}&desdeanyo={y}&hastames={m}&hastaanyo={y}"))
AN_PAST_LAST = (2026, 6)       # the XIII, read by `an`, began in June 2026
AN_LEG = 13
AN_TYPES = {"PE": "written", "POP": "oral", "POC": "oral-committee"}
RI_LIST = ("https://www.parlamento-larioja.org/actividad-parlamentaria/iniciativas?legislaturas={leg}"
           "&tipologia={t}&b_start:int={i}")
RI_TYPES = {"PE": "written", "POP": "oral", "POPG": "oral-president", "POCO": "oral-committee"}
CN_YEAR = "https://www.parcan.es/api/iniciativas/{y}/{leg}/{t}?format=json"
CN_ITEM = "https://www.parcan.es/iniciativas/tramites.py?id_iniciativa={id}"
CN_TYPES = {"PE": "written"}
CN_SEARCH = "https://www.parcan.es/iniciativas/index.py"
CN_ORAL = {"PO/P": "oral", "PO/C": "oral-committee"}     # no JSON: the site's own search form, one reply each
CN_MONTHS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9,
             "oct": 10, "nov": 11, "dic": 12}
CN_FIRST_YEAR = 2023
AR_HOST = "https://bases.cortesaragon.es"
AR_VIEW = AR_HOST + "/bases/tramitacion.nsf/ALegislaturaW?OpenView&Start={e}.{s}&Count={n}&Expand={e}"
AR_COUNT = 200
# Questions are category 6 of the XII's view, one sub-category per year, newest first: 6.1 is 2026
# (scoped 11 December 2026). A Domino Start is a position, so each year is paged as 6.k.1, 6.k.201...
# and only numbers of that year ('n/26') are taken: the page runs on into the next category.
AR_YEARS = (("6.1", "26"), ("6.2", "25"), ("6.3", "24"), ("6.4", "23"))
CL_ITEM = "https://www.ccyl.es/Publicaciones/PublicacionesIniciativa?Legislatura={leg}&CodigoIniciativa={k}&NumeroExpediente={n}"
CL_LEG = 12
CL_KINDS = {"POP": "oral", "PE": "written", "POC": "oral-committee"}
EX_HOST = "https://www.asambleaex.es/"
OLD_ENOUGH = 3         # lists without dates, newest first: so many questions on our ground found too old, and it ends
EX_TYPES = {"MTJ8MTE=": "written", "MTJ8MTI=": "oral", "MTJ8MTM=": "oral-committee",
            "MTJ8MTQ=": "oral-president"}

# 11 December 2026 (fixtures in tests/fixtures/es_regions_q3): Castilla-La Mancha's kiniciativas search
# (25 a page, the whole XI, not newest first) and Asturias's agoranet (20 a page, newest first, in an
# anonymous session: SInicial sets the cookie the search needs)
CM_LIST = ("https://www.cortesclm.es/kiniciativas/do/search?BBDD_alias=INICIATIVAS&domain=2&NMCMP_2=LEGISLATURA"
           "&VLCMP_2={leg}&OPCMP_2=.Y&NMCMP_3=INICIATIVA&VLCMP_3=pregunta&page={p}")
CM_ITEM = ("https://www.cortesclm.es/kiniciativas/do/view?doc={doc}&qry=.EN+LEGISLATURA+%2811%29&order="
           "&BBDD_alias=INICIATIVAS&domain=2")
# 14 December 2026: the search can't be sorted, but it can be narrowed to the files with steps in a year
# (2026: 89 pages), which is what a weekly run reads
CM_YEAR = "&OPCMP_3=.Y&NMCMP_4=TRAMITACION&VLCMP_4={0}"
CM_YEAR_PAGES = 130
AS_HOST = "https://agoranet.jgpa.es"
AS_LEG = 12
AS_SEARCH = (AS_HOST + "/appAst/SConsIniciat?LB_RLEGIS={leg}&EF_TIPEXP=&EF_NUMEXP=&EF_FECCRE=&EF_FECCRE2="
             "&EF_ORGPRO=&EF_RNOMBR=&EF_EXTRAC=PREGUNTA&CB_ORDER=EXP_FECCRE&RB_ASC=%2FDESC&RB_CONEC=AND"
             "&PB_CONSULTAR=Buscar")
# Catalonia (scoped 11 December 2026): siap-cerca, an Oracle APEX page; the search page then one POST to
# wwv_flow.ajax returns the report. The expedient filter is a substring: "314-" etc., rows checked.
CT_LEG = 15
CT_SEARCH = ("https://www.parlament.cat/ext/r/pcat_portal/siap-cerca/cerca-expedients?clear=10,RR"
             "&p10_legislatura={leg}&p10_num_expedient={num}&p10_ordenacio=DATA_OBERTURA_DESC&p10_cerca_executada=S")
CT_AJAX = "https://www.parlament.cat/ext/wwv_flow.ajax"
CT_ITEM = ("https://www.parlament.cat/ext/r/pcat_portal/siap-cerca/expedient?p15_num_expedient={num}"
           "&p15_branch=10&clear=15")
CT_KINDS = {"314-": "written", "310-": "oral", "311-": "oral-committee"}
CT_LIMIT = 50          # 200 a page timed out (11 December 2026); 50 answers in seconds
CT_WAITS = (8, 20, 40)  # seconds before each further try at one page
CT_MISSES = 3          # pages of a type missed in a row before the type is left

BACKFILL_PAGES = 50    # more list pages than this asked for: the whole legislature, not the newest

# Scoped 13 December 2026 (tests/fixtures/es_regions_q4). Les Corts: the site's search is JSON, one POST for
# as many rows as asked; the asker is in a second POST per question. Balears: webGTP, the Parlament's old
# file search, ten rows a page with asker, group, date and title, answered in Latin-1.
VC_API = "https://www.cortsvalencianes.es/IniciativasCV/"
VC_PAGE = "https://www.cortsvalencianes.es/es/consulta_iniciativas"
VC_LEG = "XI"
VC_FIRST = "2023-06"
VC_ROWS = 3000
VC_KINDS = {"Preguntas escritas": ("PE", "written"), "Preguntas orales pleno": ("PO", "oral"),
            "Preguntas orales comisión": ("POC", "oral-committee"),
            "Preguntas orales pleno por procedimiento especial de urgencia": ("POU", "oral"),
            "Preguntas president del Consell de interés general": ("PIG", "oral-president")}
IB_SEARCH = "https://web.parlamentib.es/webgtp/scripts/cexptran.asp"
IB_ITEM = "https://web.parlamentib.es/webgtp/scripts/Unregexpn.asp?CFnumExp={0}"
IB_TYPES = {"PROP": "oral", "PROC": "oral-committee", "PREE": "written"}
IB_FIRST_YEAR = 2023
IB_UNSET = ("selCodtra", "txtiniciativa", "proponent", "organisme", "txtPle", "txtComissio", "txtsituacio",
            "txtestat")
# The search ignores accents and matches inside words. Only what it finds here is classified, by the
# taxonomies as everywhere; a written question whose title has none of these words is not seen.
IB_WORDS = ("avortament", "abort", "interrupci", "embaras", "embaraz", "anticoncep", "prenatal", "gestaci",
            "eutanasia", "mort digna", "muerte digna", "suicidi", "paliativ", "liatives", "anticipad",
            "genere", "genero", "transsex", "transex", "transg", "persones trans", "personas trans", "menors trans",
            "menores trans", "llei trans", "ley trans", "LGTB", "LGBT", "sexual", "ideolog", "adoctrin",
            "concertad", "concertat", "parental", "potestad", "potestat", "llibertat", "libertad", "odi ", "odio",
            "xarxes socials", "redes sociales", "desinformaci", "verificaci", "pornogr", "prostituci", "trata ",
            "tracta de", "religi", "culte", "culto", "esglesi", "iglesia", "consciencia", "conciencia",
            "subrogad", "natalitat", "natalidad", "maternitat", "maternidad", "nombros", "numerosa", "provida",
            "masclis", "machis")

MONTHS = esr_diario.MONTHS

# Navarra (13 December 2026): only the Wayback Machine's copies, never the site.
NC_PREFIX = "parlamentodenavarra.es/es/expedientes/11-"
NC_PATTERN = r"/es/expedientes/(11-\d{2}(?:pes|por)-\d{5})/?$"
# Read on 13 December 2026 by a parser that missed the numbers written with a four-figure year: once more.
IB_AGAIN = ("ib-q:070",)
IB_BOPIB = "web.parlamentib.es/repositori/PUBLICACIONS/11/bopibs/bopib-11-"
NC_WAITS = (60, 180)
NC_KINDS = {"PES": "written", "POR": "oral", "POC": "oral-committee"}

# País Vasco (13 December 2026): es_regions.py reads the bills from the same open-data page. One file per type.
PV_FILE = es_regions.SOURCES["pv"][0].replace("_13_02.xml", "_13_{0}.xml")
PV_TYPES = {"17": "oral", "18": "oral-committee", "19": "written"}
PV_ITEM = ("https://www.legebiltzarra.eus/ords/f?p=CTP:INICIATIVA_DETALLE::::SESSION:RESETBRCRMB,P18_ID:Y,{0}"
           "&p_lang=es")
PV_WAITS = (5, 15, 30, 60)      # an exit drops a long file half-way about every other time


def _text(fragment):
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def _dmy(s):
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", s or "")
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(2)), int(m.group(1))) if m else None


class Ctx:
    def __init__(self, conn, client, taxes, today, budget, pages=PAGES, max_items=MAX_ITEMS,
                 dry_run=False, log=print):
        self.conn, self.client, self.taxes, self.today = conn, client, taxes, today
        self.budget, self.pages, self.max_items, self.dry_run, self.log = budget, pages, max_items, dry_run, log
        self.listed = self.kept = self.items = self.gaps = self.left = 0
        self._fetched = {}
        self.sleep = time.sleep
        self.ct_from = None       # [(type, first page)]: part of Catalonia's lists only
        self.since = None         # an earlier legislature: nothing tabled before this day
        self.old = 0              # questions on our ground left out for that
        self.bocas = {}           # Aragon: {bulletin number's id: its date}

    def gap(self, detail):
        self.gaps += 1
        self.log("  [gap] esr-questions: " + detail)
        if not self.dry_run:
            self.conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                              (self.today, FEED, detail[:300]))

    def have(self, qid):
        row = self.conn.execute("SELECT asker FROM esr_questions WHERE question_id=?", (qid,)).fetchone()
        return row is not None and bool(row[0])

    def undated(self, qid):
        return bool(self.conn.execute("SELECT 1 FROM esr_questions WHERE question_id=? AND date IS NULL",
                                      (qid,)).fetchone())

    def before(self, rows):
        """True when every dated row of a page, newest first, was tabled before `since`: the list can stop."""
        dates = [r["date"] for r in rows if r.get("date")]
        return bool(self.since and dates and max(dates) < self.since)

    def too_old(self, rec):
        return bool(self.since and rec.get("date") and rec["date"] < self.since)

    def may_fetch(self, region):
        n = self._fetched.get(region, 0)
        if n >= self.max_items or self.budget.exhausted():
            self.left += 1
            return False
        self._fetched[region] = n + 1
        self.items += 1
        return True


# Castilla-La Mancha lists a question before its bulletin prints it: its date comes later, on its own page
UNDATED = {"cm"}


def consider(ctx, rec, detail=None):
    """Classify one listed question on its own words; keep it if on our ground. `detail(rec)` fills
    what the list lacks (asker, party, date), asked only for a question on our ground not yet held."""
    ctx.listed += 1
    if ctx.too_old(rec):
        return False
    region = rec["question_id"].split(":", 1)[0]
    match = cs.classify_question(esr_chamber.taxes_for(ctx.taxes, region), rec.get("title"), rec.get("text"))
    if not match.areas:
        return False
    if detail and not rec.get("asker"):
        if ctx.have(rec["question_id"]) and not (region in UNDATED and ctx.undated(rec["question_id"])):
            return True
        if not ctx.may_fetch(region):
            return False
        try:
            detail(rec)
        except FetchError as e:
            ctx.gap("{0}: {1}".format(rec["question_id"], str(e)[:120]))
            return False
        if ctx.too_old(rec):
            ctx.old += 1
            return False
    ctx.kept += 1
    if not ctx.dry_run:
        cs.store_question(ctx.conn, CC, rec, match, ctx.today)
    return True


# --- Cantabria ---------------------------------------------------------------------------------------

def parse_cb_list(page, kind):
    out = []
    for row in re.findall(r"(?s)<tr>(.*?)</tr>", page or ""):
        num = re.search(r'views-field-field-numexp"><a href="([^"]+)"[^>]*>([^<]+)</a>', row)
        if not num:
            continue
        date = re.search(r'<time datetime="[^"]*" class="datetime">([^<]+)</time>', row)
        ext = re.search(r'views-field-field-extracto">(.*?)</td>', row, re.S)
        title = _text(ext.group(1)) if ext else ""
        asker, party = None, None
        m = re.search(r",? presentada por (?:D\.ª|Dña\.|D\.|Dª)?\s*(.+?),\s*(?:del (Grupo Parlamentario [^,.]+)|"
                      r"(Diputad[oa] no adscrit[oa]))", title)
        if m:
            asker, party = m.group(1).strip(), (m.group(2) or m.group(3)).strip()
        out.append({"question_id": "cb:" + num.group(2).strip(), "kind": kind,
                    "date": _dmy(date.group(1) if date else ""), "title": title, "asker": asker,
                    "party": party, "url": CB_HOST + num.group(1)})
    return out


def cantabria(ctx, narrow="", slug="cb-q-{0}-{1}"):
    for t, kind in CB_TYPES.items():
        for p in range(ctx.pages):
            if ctx.budget.exhausted():
                ctx.left += 1
                return
            try:
                rows = parse_cb_list(ctx.client.get_text(CB_LIST.format(t=t, p=p) + narrow, FEED,
                                                         slug.format(t, p)), kind)
            except FetchError as e:
                ctx.gap("cb list {0} page {1}: {2}".format(t, p, str(e)[:120]))
                break
            if not rows:
                break
            for r in rows:
                consider(ctx, r)
            if ctx.before(rows):
                break
            if p == ctx.pages - 1:
                ctx.left += 1             # the list goes on past this run's pages


# --- Andalucía ---------------------------------------------------------------------------------------

def parse_an_list(page):
    out = []
    for block in re.findall(r"(?s)<dl class=\"row mt-3\">(.*?)</dl>", page or ""):
        fields = dict((_text(k).rstrip(":").lower(), v) for k, v in
                      re.findall(r"(?s)<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", block))
        num = _text(fields.get("número expediente", ""))
        if not num:
            continue
        people = re.findall(r"([^,\[\]]+?)\s*\[([^\]]+)\]", _text(fields.get("proponente", "")))
        kind = "written" if "/PE-" in num else "oral" if "/PO" in num else "other"
        out.append({"question_id": "an:" + num, "kind": kind,
                    "date": _dmy(_text(fields.get("fecha creación", ""))),
                    "title": _text(fields.get("extracto", "")),
                    "asker": "; ".join(p.strip() for p, _ in people) or None,
                    "party": "; ".join(sorted(set(g.strip() for _, g in people))) or None,
                    "url": AN_BASE + "decontrol.do?numexp=" + urllib.parse.quote(num, safe="/-")})
    return out


def andalucia(ctx, leg=AN_LEG):
    """Every question of the legislature, one page per type (sinpaginacion=1: about 800 a page)."""
    for t, kind in AN_TYPES.items():
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        try:
            rows = parse_an_list(ctx.client.get_text(AN_ALL.format(leg=leg, t=t), FEED, "an-q-{0}-{1}".format(leg, t),
                                                     timeout=300, fallback_encoding="latin-1"))
        except FetchError as e:
            ctx.gap("an {0} list: {1}".format(t, str(e)[:120]))
            continue
        for r in rows:
            r["kind"] = kind
            consider(ctx, r)


def andalucia_months(ctx, first=(2022, 1), last=AN_PAST_LAST):
    """Every question published from `first` to `last`, newest month first, one page per type and month."""
    y, m = last
    while (y, m) >= first:
        for t, kind in AN_TYPES.items():
            if ctx.budget.exhausted():
                ctx.left += 1
                return
            doc = "an-q:{0}-{1:02d}-{2}".format(y, m, t)
            if already_read(ctx, doc, "an"):
                continue
            try:
                page = ctx.client.get_text(AN_MONTH.format(t=t, m=m - 1, y=y), FEED, doc.replace(":", "-"), timeout=300,
                                           fallback_encoding="latin-1")
            except FetchError as e:
                ctx.gap("an {0} {1}-{2:02d}: {3}".format(t, y, m, str(e)[:120]))
                continue
            rows = parse_an_list(page)
            total = re.search(r"Resultados de la b(?:&uacute;|\u00fa)squeda: (\d+)", page or "")
            if rows and total and int(total.group(1)) > len(rows):
                ctx.gap("an {0} {1}-{2:02d}: {3} of {4} questions came".format(t, y, m, len(rows), total.group(1)))
            kept = 0
            for r in rows:
                r["kind"] = kind
                kept += consider(ctx, r)
            if not ctx.dry_run:
                cs.mark_read(ctx.conn, CC, doc, "questions", "{0}-{1:02d}-01".format(y, m), None, len(rows), kept, 0, ctx.today)
                ctx.conn.commit()
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)


AN_BROKEN = (2023, 12, "PE", 1574)      # of 7,296: the server gives up on the one long page part way down it
AN_STEP = 5


def andalucia_rest(ctx, month=AN_BROKEN):
    """The rest of a month too long for one page, as the site itself pages it: five questions at a time, some
    1,150 pages. The place reached is kept every 20 pages, so a run that stops is taken up where it left off."""
    y, m, t, start = month
    doc = "an-q:{0}-{1:02d}-{2}-rest".format(y, m, t)
    row = ctx.conn.execute("SELECT segments, matched FROM esr_record_reads WHERE doc_id=?", (doc,)).fetchone()
    at, kept = row if row else (start - start % AN_STEP, 0)
    total, n = at + 1, 0

    def keep():
        if not ctx.dry_run:
            cs.mark_read(ctx.conn, CC, doc, "questions", "{0}-{1:02d}-01".format(y, m), None, at, kept, 0, ctx.today)
            ctx.conn.commit()
    while at < total:
        if ctx.budget.exhausted():
            ctx.left += 1
            break
        try:
            page = ctx.client.get_text(AN_MONTH.format(t=t, m=m - 1, y=y).replace("&sinpaginacion=1", "&indice={0}".format(at)),
                                       FEED, "{0}-{1}".format(doc.replace(":", "-"), at), timeout=120, fallback_encoding="latin-1")
        except FetchError as e:
            page, why = "", str(e)[:120]
        else:
            why = "no questions on the page"
        rows = parse_an_list(page)
        found = re.search(r"Resultados de la b(?:&uacute;|\u00fa)squeda: (\d+)", page)
        if not rows or not found:
            ctx.gap("an {0} {1}-{2:02d} from {3}: {4}".format(t, y, m, at, why))
            ctx.left += 1
            break
        total = int(found.group(1))
        for r in rows:
            r["kind"] = AN_TYPES[t]
            kept += consider(ctx, r)
        at, n = at + AN_STEP, n + 1
        if n % 20 == 0:
            keep()
    keep()


# --- La Rioja ----------------------------------------------------------------------------------------

def parse_ri_list(page, kind):
    out = []
    for num, date, url, title in re.findall(
            r'(?s)<p class="tileItem">\s*<span class="muestra-block">([^<]+)</span>\s*'
            r'<span class="discreet muestra-block">([^<]+)</span>\s*<a href="([^"]+)">(.*?)</a>', page or ""):
        out.append({"question_id": "ri:" + num.strip(), "kind": kind, "date": _dmy(date),
                    "title": _text(title), "url": url})
    return out


def parse_ri_item(page):
    m = re.search(r"(?s)Proponentes:</h3>\s*<ul>(.*?)</ul>", page or "")
    askers, parties = [], []
    for li in re.findall(r"(?s)<li>(.*?)</li>", m.group(1) if m else ""):
        parts = [x.strip() for x in _text(li).split(" - ")]
        askers.append(parts[0])
        if len(parts) > 2:
            parties.append(parts[-1])
    return "; ".join(askers) or None, "; ".join(sorted(set(parties))) or None


def la_rioja(ctx, leg=11):
    def detail(rec):
        rec["asker"], rec["party"] = parse_ri_item(ctx.client.get_text(rec["url"], FEED, rec["question_id"]
                                                                       .replace(":", "-").replace("/", "-")))
    for t, kind in RI_TYPES.items():
        for p in range(ctx.pages):
            if ctx.budget.exhausted():
                ctx.left += 1
                return
            try:
                rows = parse_ri_list(ctx.client.get_text(RI_LIST.format(t=t, i=p * 10, leg=leg), FEED,
                                                         "ri-q-{0}{1}-{2}".format("" if leg == 11 else str(leg) + "-", t, p)),
                                     kind)
            except FetchError as e:
                ctx.gap("ri list {0} page {1}: {2}".format(t, p, str(e)[:120]))
                break
            if not rows:
                break
            for r in rows:
                consider(ctx, r, detail)
            if ctx.before(rows):
                break
            if p == ctx.pages - 1 and len(rows) >= 10:
                ctx.left += 1             # the list goes on past this run's pages


# --- Canarias ----------------------------------------------------------------------------------------

def parse_cn_item(page):
    def dd(label):
        m = re.search(r"(?s)<dt>\s*" + label + r"\s*</dt>\s*<dd>(.*?)</dd>", page or "")
        return _text(m.group(1)) if m else ""
    who = dd("Proponentes")
    askers, parties = [], []
    for part in re.split(r";|\s+y\s+(?=Excm|Ilm|Sr|D)", who):
        m = re.match(r"(?:.*?\b(?:D\.ª|Dña\.|D\.)\s+)?(.+?)(?:,\s*(GP .+))?$", part.strip())
        if m and m.group(1):
            askers.append(m.group(1).strip())
            if m.group(2):
                parties.append(m.group(2).strip())
    return "; ".join(askers) or None, "; ".join(sorted(set(parties))) or None, esr_diario.first_date(dd("Fecha de alta"))


def canarias(ctx, this_year=None, leg=11, first_year=CN_FIRST_YEAR):
    this_year = this_year or int(ctx.today[:4])

    def detail(rec):
        rec["asker"], rec["party"], date = parse_cn_item(ctx.client.get_text(
            CN_ITEM.format(id=urllib.parse.quote(rec["question_id"][3:], safe="")), FEED,
            rec["question_id"].replace(":", "-").replace("/", "-")))
        rec["date"] = rec.get("date") or date
    years = list(range(this_year, first_year - 1, -1))[:max(1, ctx.pages)]
    for y in years:
        for t, kind in CN_TYPES.items():
            if ctx.budget.exhausted():
                ctx.left += 1
                return
            try:
                data = ctx.client.get_json(CN_YEAR.format(y=y, t=t, leg=leg), FEED, "cn-q-{0}{1}-{2}".format(
                    "" if leg == 11 else str(leg) + "-", y, t.replace("/", "")))
            except (FetchError, ValueError) as e:
                if not (isinstance(e, FetchError) and cs.not_found(e)):
                    ctx.gap("cn {0} {1}: {2}".format(y, t, str(e)[:120]))
                continue
            for d in (data if isinstance(data, list) else (data or {}).get("results") or []):
                if not d.get("id_iniciativa"):
                    continue
                consider(ctx, {"question_id": "cn:" + d["id_iniciativa"], "kind": kind,
                               "date": d.get("f_creacion"), "title": d.get("extracto") or "",
                               "answered": "yes" if (d.get("tipo_finalizacion") or "").startswith("Contestada") else None,
                               "url": CN_ITEM.format(id=d["id_iniciativa"])}, detail)


def parse_cn_search(page, kind):
    out = []
    for row in re.findall(r"(?s)<!-- RESULT ITEM START -->(.*?)<!-- RESULT ITEM END -->", page or ""):
        m = re.search(r'id_iniciativa=([^"&]+)"[^>]*>([^<]+)</a>.*?<td class="text">(.*?)</td>', row, re.S)
        if not m:
            continue
        cell = m.group(3)
        d = re.search(r"Creada el (\d{1,2})/(\w{3})/(\d{4})", cell)
        date = "{0}-{1:02d}-{2:02d}".format(d.group(3), CN_MONTHS.get(d.group(2).lower(), 0), int(d.group(1))) \
            if d and d.group(2).lower() in CN_MONTHS else None
        title = _text(re.sub(r'(?s)<em class="fecha_iniciativa">.*?</em>', "", cell))
        out.append({"question_id": "cn:" + m.group(2).strip(), "kind": kind, "date": date, "title": title,
                    "url": CN_ITEM.format(id=m.group(1))})
    return out


def canarias_oral(ctx, leg=11):
    def detail(rec):
        rec["asker"], rec["party"], date = parse_cn_item(ctx.client.get_text(
            rec["url"], FEED, rec["question_id"].replace(":", "-").replace("/", "-")))
        rec["date"] = rec.get("date") or date
    for t, kind in CN_ORAL.items():
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        try:
            page = ctx.client.post_form(CN_SEARCH, {"LEGIS": str(leg), "TIPO": t, "EXTRACTO": "", "PROPONENTE": "",
                                                    "SITUACION": "*", "rango": "", "BUSCAR": "Buscar"},
                                        FEED, "cn-q-{0}{1}".format("" if leg == 11 else str(leg) + "-", t.replace("/", "")),
                                        timeout=600, archive=True)
        except FetchError as e:
            ctx.gap("cn {0} search: {1}".format(t, str(e)[:120]))
            continue
        for r in parse_cn_search(page, kind):
            consider(ctx, r, detail)


# --- Aragón ------------------------------------------------------------------------------------------

def parse_ar_view(page):
    out = []
    for href, num, title in re.findall(r'(?is)<a href="(/bases/tramitacion\.nsf/\(ID\)/[0-9A-F]+\?OpenDocument)"[^>]*>'
                                       r'\s*(\d+/\d+)(?:&nbsp;|\s)+(.*?)</a>', page or ""):
        out.append({"question_id": "ar:" + num, "kind": "question", "title": _text(title),
                    "url": AR_HOST + htmlmod.unescape(href)})
    return out


AR_OLD_ASKER = r"(?:Sr|Sra)\. ([^,]+), Diputad[oa] del (?:G\. ?P\. ?)+(.+?)\.?$"


def parse_ar_item(page):
    m = re.search(r"Formulada por:\s*([^<\n]+)", page or "")
    who = _text(m.group(1)) if m else ""
    asker, party = None, None
    n = re.match(r"(?:Sr\.|Sra\.)?\s*([^,]+),\s*([^,]+),\s*Diputad[oa] del G\.\s*P\.\s*(.+?)\.?$", who)
    if n:
        asker, party = "{0} {1}".format(n.group(2).strip(), n.group(1).strip()), n.group(3).strip()
    elif re.match(AR_OLD_ASKER, who):       # the X's items give the surnames alone
        asker, party = re.match(AR_OLD_ASKER, who).groups()
    elif who:
        asker = who
    kind = re.search(r"Respuesta solicitada:\s*(\w+)", page or "")
    boca = re.search(r'###linkBOCAAdmision###\s*begin -->\s*<a href="([^"]+)"', page or "")
    return asker, party, (kind.group(1).lower() if kind else None), (AR_HOST + htmlmod.unescape(boca.group(1))
                                                                       if boca else None)


def ar_dates(page):
    """The question's date on its BOCA page: the earliest 'Zaragoza, d de mes de aaaa' (signed)."""
    dates = [esr_diario.first_date(m.group(1)) for m in re.finditer(r"Zaragoza,?\s*(?:a\s+)?(\d{1,2} de \w+ de \d{4})",
                                                                     _text(page))]
    dates = [d for d in dates if d]
    return min(dates) if dates else None


def ar_boca_pdf(page):
    """The PDF of the whole number a BOCA page belongs to."""
    m = re.search(r'href="(https://bases\.cortesaragon\.es/bases/original\.nsf/[^"]+\.pdf[^"]*)"', page or "", re.I)
    # 'BOCA 65.pdf', 'BOCA n\u00famero 70.pdf'
    return urllib.parse.quote(htmlmod.unescape(m.group(1)), safe=":/?=&()$%") if m else None


def ar_pdf_date(raw):
    """The date on a BOCA number's first page: its publication."""
    out = subprocess.run(["pdftotext", "-l", "1", "-", "-"], input=raw, capture_output=True, timeout=120)
    return esr_diario.first_date(out.stdout.decode("utf-8", "replace"))


def ar_boca_date(ctx, url, slug):
    """The day a question was signed, as its BOCA page prints it; many print none, and then the day that number of
    the bulletin, which is where the question was first published, came out."""
    page = ctx.client.get_text(url, FEED, slug)
    date, pdf = ar_dates(page), ar_boca_pdf(page)
    if date or not pdf:
        return date
    name = re.search(r"/([0-9A-F]{32})/", pdf)
    key = name.group(1).lower() if name else slug
    if key not in ctx.bocas:
        ctx.bocas[key] = ar_pdf_date(ctx.client.get_bytes(pdf, FEED, "ar-boca-" + key))
    return ctx.bocas[key]


def ar_detail(ctx):
    def detail(rec):
        asker, party, kind, boca = parse_ar_item(ctx.client.get_text(rec["url"], FEED, rec["question_id"]
                                                                     .replace(":", "-").replace("/", "-")))
        rec.update(asker=asker, party=party)
        if kind:
            rec["kind"] = {"escrita": "written", "oral": "oral"}.get(kind, kind)
        if boca:
            try:
                rec["date"] = ar_boca_date(ctx, boca, rec["question_id"].replace(":", "-").replace("/", "-") + "-boca")
            except FetchError as e:
                ctx.log("  esr-questions: {0}: its BOCA page did not answer ({1}); no date".format(
                    rec["question_id"], str(e)[:80]))
    return detail


AR_ALL = AR_HOST + "/bases/tramitacion.nsf/LegislaturaW?OpenView&Start={s}&Count={n}"
AR_ALL_COUNT = 1000
AR_PAST_LEGS = {"X": 10, "XI": 11}


def parse_ar_all(page):
    """(rows, legislatures seen) of the view of every initiative, newest legislature first. The numbers start again
    in each legislature, so a past one's questions carry it ('ar:11-120/24')."""
    out, legs = [], set()
    for href, title, leg in re.findall(r'(?is)<a href="(/bases/tramitacion\.nsf/\(ID\)/[0-9A-F]+\?OpenDocument)"[^>]*>(.*?)</a>'
                                       r'\s*<div class="infoadicional">\s*Legislatura: ([IVXL]+)\.', page or ""):
        legs.add(leg)
        m = re.match(r"(?i)pregunta n\.?\s*[\u00ba\u00b0o]?\s*(\d+/\d\d)\s+(.+)", _text(title))
        if m and leg in AR_PAST_LEGS:
            out.append({"question_id": "ar:{0}-{1}".format(AR_PAST_LEGS[leg], m.group(1)), "kind": "question",
                        "title": m.group(2), "url": AR_HOST + htmlmod.unescape(href)})
    return out, legs


def aragon_past(ctx):
    """The X from January 2022 and the XI: one view holds every legislature's initiatives, 1,000 to a page."""
    detail, start, seen = ar_detail(ctx), 1, 0
    while True:
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        try:
            page = ctx.client.get_text(AR_ALL.format(s=start, n=AR_ALL_COUNT), FEED, "ar-q-all-{0}".format(start), timeout=180)
        except FetchError as err:
            ctx.gap("ar all from {0}: {1}".format(start, str(err)[:120]))
            ctx.left += 1
            return
        rows, legs = parse_ar_all(page)
        if not legs:
            ctx.gap("ar all from {0}: no initiative on the page".format(start))
            ctx.left += 1
            return
        seen += len(rows)
        for r in rows:
            if int(r["question_id"][-2:]) >= int(SINCE[2:4]):
                consider(ctx, r, detail)
        if not legs & (set(AR_PAST_LEGS) | {"XII"}):
            if not seen:
                ctx.gap("ar all: no question of the X or XI in the view")
            return
        start += AR_ALL_COUNT


def aragon(ctx):
    detail = ar_detail(ctx)
    for e, yy in AR_YEARS:
        for p in range(ctx.pages):
            if ctx.budget.exhausted():
                ctx.left += 1
                return
            try:
                rows = parse_ar_view(ctx.client.get_text(AR_VIEW.format(s=1 + p * AR_COUNT, e=e, n=AR_COUNT),
                                                         FEED, "ar-q-{0}-{1}".format(e, p)))
            except FetchError as err:
                ctx.gap("ar view {0} page {1}: {2}".format(e, p, str(err)[:120]))
                break
            mine = [r for r in rows if r["question_id"].endswith("/" + yy)]
            for r in mine:
                consider(ctx, r, detail)
            if len(mine) < len(rows) or not mine:
                break


# --- Extremadura -------------------------------------------------------------------------------------

def parse_ex_list(page, kind, leg=12):
    out = []
    for href, title, num in re.findall(r'(?s)<li><a href="(gdocparlamentario-[^"]+)" class="pn-title">(.*?)</a>'
                                       r'.*?<strong>Expediente</strong>\s*([A-Z0-9]+-\d+)', page or ""):
        out.append({"question_id": "ex:" + ("" if leg == 12 else str(leg) + "-") + num, "kind": kind, "title": _text(title), "url": EX_HOST + href})
    return out


def parse_ex_item(page):
    def field(label):
        m = re.search(r"<strong>" + label + r"</strong>\s*([^<]+)", page or "")
        return _text(m.group(1)) if m else None
    author, group = field("Autor/Remitente"), field("Proponente")
    if author and "," in author:
        # 'Vega Prieto, Soraya; Mejias Tapia, Manuel': each asker turned about, kept in order (22 December 2026:
        # turning the whole field at its first comma gave 'Soraya; Mejias Tapia, Manuel Vega Prieto')
        people = []
        for one in (x.strip() for x in author.split(";")):
            if "," in one:
                sur, given = [x.strip() for x in one.split(",", 1)]
                one = "{0} {1}".format(given.title(), sur.title())
            if one:
                people.append(one)
        author = "; ".join(people)
    m = re.search(r"Registro\s+Fecha:\s*(\d{2}-\d{2}-\d{4})", _text(page))
    return author, (group.title() if group else None), _dmy(m.group(1)) if m else None


def ex_answered(page):
    m = re.search(r"Respuesta de la Junta de Extremadura\s+Fecha:\s*(\d{2}-\d{2}-\d{4})", _text(page))
    return _dmy(m.group(1)) if m else None


def ex_type(code, leg):
    """The list's own code for a type in another legislature: '12|11' is written questions of the XII."""
    return base64.b64encode("{0}|{1}".format(leg, base64.b64decode(code).decode().split("|")[1]).encode()).decode()


def ex_check(page):
    """The firewall's browser check: a page of one script, served in place of any other (15 December 2026). It is
    never answered, and not a list that has ended: until that day it was read as one, and 2,100 questions went unsaid."""
    return "fwb_dat" in (page or "")


def ex_last(page):
    """The first row of the list's last page, from the page's own links; 0 when it has none."""
    return max([int(n) for n in re.findall(r"gvertodos-[\w=]+-(\d+)", page or "")] or [0])


def extremadura(ctx, leg=12):
    """Past legislatures: the numbers start again in each, so theirs carry it ('ex:11-PREE-3486')."""
    def detail(rec):
        page = ctx.client.get_text(rec["url"], FEED, rec["question_id"].replace(":", "-"), fallback_encoding="cp1252")
        if ex_check(page):
            raise FetchError(rec["url"], FEED, rec["question_id"], 1, "the site asks for a browser check")
        rec["asker"], rec["party"], rec["date"] = parse_ex_item(page)
        rec["answered"] = ex_answered(page)
    for t, kind in EX_TYPES.items():
        t, old, last = ex_type(t, leg), ctx.old, 0
        for p in range(ctx.pages):
            if ctx.budget.exhausted():
                ctx.left += 1
                return
            url = EX_HOST + "gvertodos-" + t + ("-{0}".format(1 + p * 20) if p else "")
            try:
                page = ctx.client.get_text(url, FEED, "ex-q-{0}-{1}".format(t.strip("="), p), fallback_encoding="cp1252")
            except FetchError as e:
                ctx.gap("ex list {0} page {1}: {2}".format(kind, p, str(e)[:120]))
                break
            if ex_check(page):
                ctx.gap("ex list {0} page {1}: the site asks for a browser check, which is not answered; "
                        "the rest is unread".format(kind, p))
                ctx.left += 1
                return
            rows, last = parse_ex_list(page, kind, leg), max(last, ex_last(page))
            if not rows and 1 + p * 20 <= last:
                ctx.gap("ex list {0} page {1}: no questions, and the list goes on to {2}".format(kind, p, last))
                continue
            if not rows:
                break
            for r in rows:
                consider(ctx, r, detail)
            if p == ctx.pages - 1 and len(rows) >= 10:
                ctx.left += 1             # the list goes on past this run's pages
            if len(rows) < 20 or ctx.old - old >= OLD_ENOUGH:
                break


# --- Castilla y León ---------------------------------------------------------------------------------

def parse_cl_item(page, code, n, leg=CL_LEG):
    """(title, text, askers, party, date) from one initiative's page, or None when it has no such number."""
    m = re.search(r"<h4>\s*" + re.escape("{0} {1}/{2}".format(code, n, leg)) + r"\s+(.*?)</h4>", page or "", re.S)
    if not m:
        return None
    title = _text(m.group(1))
    body = re.search(r'(?s)cc_pub_PublicacionTextos"[^>]*>(.*?)</div>', page)
    body = _text(body.group(1)) if body else ""
    date = re.search(r'(?s)cc_pub_Publicacionfecha">.*?(\d{2}/\d{2}/\d{4})', page)
    who = re.search(r"por (?:el|la|los|las) Procurador(?:a|es|as)? (.+?)(?:, relativa|, sobre|$)", body)
    askers, party = [], None
    if who:
        names = who.group(1)
        g = re.search(r",\s*(?:Portavoz )?del (Grupo Parlamentario [^,.]+)", names)
        if g:
            party, names = g.group(1).strip(), names[:g.start()]
        for part in re.split(r",\s*|\s+y\s+", names):
            part = re.sub(r"^(?:D\.ª|Dña\.|D\.|Dª)\s*", "", part.strip())
            if part and not part.lower().startswith(("portavoz", "procurador")):
                askers.append(part)
    return title, body, "; ".join(askers) or None, party, _dmy(date.group(1)) if date else None


def castilla_leon(ctx, leg=CL_LEG, misses_end=5):
    for code, kind in CL_KINDS.items():
        cursor = "cl-q-cursor:{0}-{1}".format(leg, code)
        row = ctx.conn.execute("SELECT segments FROM esr_record_reads WHERE doc_id=?", (cursor,)).fetchone()
        n, last_found, misses = (row[0] if row else 0), (row[0] if row else 0), 0
        while misses < misses_end:
            n += 1
            if not ctx.may_fetch("cl"):
                break
            try:
                page = ctx.client.get_text(CL_ITEM.format(leg=leg, k=code, n=n), FEED, "cl-q-{0}-{1}".format(code, n))
            except FetchError as e:
                if cs.not_found(e):
                    misses += 1
                    continue
                ctx.gap("cl {0} {1}: {2}".format(code, n, str(e)[:120]))
                break
            got = parse_cl_item(page, code, n, leg)
            if not got:
                misses += 1
                continue
            misses, last_found = 0, n
            title, body, asker, party, date = got
            consider(ctx, {"question_id": "cl:{0} {1}/{2}".format(code, n, leg), "kind": kind, "date": date,
                           "title": title, "text": body, "asker": asker, "party": party,
                           "url": CL_ITEM.format(leg=leg, k=code, n=n)})
        if not ctx.dry_run and last_found:
            cs.mark_read(ctx.conn, CC, cursor, "questions", ctx.today, None, last_found, 0, 0, ctx.today)


# --- Castilla-La Mancha ------------------------------------------------------------------------------

def parse_cm_list(page):
    """The kiniciativas search's rows: doc id, kind and title (no asker or date in the list)."""
    out = []
    for doc, body in re.findall(r'(?s)<dl id="n(\d+)".*?<dd[^>]*>(.*?)</dd>', page or ""):
        parts = [_text(p) for p in re.split(r"<br\s*/?>", body)]
        parts = [p for p in parts if p]
        if len(parts) < 3 or not parts[1].lower().startswith("pregunta"):
            continue
        typ, title = parts[1], " ".join(parts[2:])
        num = re.search(r"expediente (\d+/P[A-Z]+-\d+)", title)
        low = typ.lower()
        kind = "written" if "escrita" in low else "oral-committee" if "comisi" in low else "oral"
        out.append({"question_id": "cm:" + (num.group(1) if num else "doc-" + doc), "kind": kind,
                    "title": title, "url": CM_ITEM.format(doc=doc)})
    return out


def parse_cm_item(page):
    """(asker, party, date, answered) from a kiniciativas document."""
    def field(cls):
        return [_text(x) for x in re.findall(r'(?s)<p class="%s"[^>]*>(.*?)</p>' % cls, page or "")]
    prop = (field("PROPONENTE") or [None])[0]
    asker = None
    if prop:
        name = re.sub(r"\s*\([^)]*\)\s*$", "", prop)
        if "," in name:
            sur, given = [x.strip() for x in name.split(",", 1)]
            name = "{0} {1}".format(given, sur)
        asker = name or None
    party = (field("GRUPOCONSEJERIA") or [None])[0] or None
    if asker and not party and asker.lower().startswith("grupo parlamentario"):
        party, asker = asker, None            # a group's question: no one deputy asks it
    tram = " ".join(field("TRAMITACION"))
    if not re.search(r"\d{2}/\d{2}/\d{4}", tram):           # since spring 2026 its paragraphs carry no class
        tram = _text(re.sub(r"(?s)^.*?Tramitaci(?:\u00f3|&oacute;)n:|</table>.*$", "", page or "")) if re.search(
            r"Tramitaci(?:\u00f3|&oacute;)n:", page or "") else ""
    dates = re.findall(r"\((\d{2}/\d{2}/\d{4})\)", tram)
    ans = re.search(r"[Rr]espuesta:?\s+(?:BOCCLM[^(]*\()?(\d{2}/\d{2}/\d{4})", tram)
    return asker, party, _dmy(dates[0]) if dates else None, _dmy(ans.group(1)) if ans else None


CM_LEG = "11+.O+XI"


def castilla_la_mancha(ctx, leg=CM_LEG, years=None):
    """The search isn't newest first. A backfill reads every page of the XI; any other run reads the pages of
    this year (and, in January, of the year before), or a new question could sit on a page never asked for."""
    def detail(rec):
        page = ctx.client.get_text(rec["url"], FEED, rec["question_id"].replace(":", "-").replace("/", "-"))
        rec["asker"], rec["party"], rec["date"], rec["answered"] = parse_cm_item(page)
    if years:
        parts = [(CM_YEAR.format(y), "cm-q-past-" + str(y) + "-{0}", ctx.pages) for y in years]
    elif ctx.pages > BACKFILL_PAGES:
        parts = [("", "cm-q-{0}", ctx.pages)]
    else:
        year = int(ctx.today[:4])
        years = [year] + ([year - 1] if ctx.today[5:7] == "01" else [])
        parts = [(CM_YEAR.format(y), "cm-q-" + str(y) + "-{0}", CM_YEAR_PAGES) for y in years]
    for narrow, slug, last in parts:
        for p in range(1, last + 1):
            if ctx.budget.exhausted():
                ctx.left += 1
                return
            try:
                rows = parse_cm_list(ctx.client.get_text(CM_LIST.format(p=p, leg=leg) + narrow, FEED, slug.format(p)))
            except FetchError as e:
                ctx.gap("cm list page {0}: {1}".format(p, str(e)[:120]))
                return
            if not rows:
                break
            for r in rows:
                consider(ctx, r, detail)
            if p == last and len(rows) >= 20:
                ctx.left += 1


# --- Asturias ----------------------------------------------------------------------------------------

AS_KINDS = {"0186": "oral", "0187": "oral-urgent", "0188": "oral-committee", "0252": "oral-committee-urgent",
            "0189": "written"}


def parse_as_list(page):
    out = []
    for code, title in re.findall(r'(?s)SConsDetallIniciat\?C=([0-9/]+)[^"]*"[^>]*>[^<]*</a>\s*</dt>\s*<dd>(.*?)</dd>',
                                  page or ""):
        parts = code.split("/")
        if len(parts) < 3 or parts[1] not in AS_KINDS:
            continue
        out.append({"question_id": "as:" + "/".join(parts[:3]), "kind": AS_KINDS[parts[1]],
                    "title": _text(title), "url": AS_HOST + "/appAst/SConsDetallIniciat?C=" + code})
    return out


def parse_as_item(page):
    """(asker, party, date) from an expediente: 'Proponentes: Grupo ... - Surname, Given' and the first
    trámite's date ('entrada de la iniciativa dd.mm.yyyy')."""
    t = _text(page)
    asker = party = None
    m = re.search(r"Proponentes:\s*(Grupo Parlamentario[^-]+?|Diputad[oa][^-]*?)\s+-\s+([^,]+),\s*(.+?)\s+"
                  r"(?:Procedimiento|Situaci|Trámites|Tr.mites)", t)
    if m:
        party, asker = m.group(1).strip(), "{0} {1}".format(m.group(3).strip(), m.group(2).strip())
    d = re.search(r"entrada (?:de la )?iniciativa\s+(\d{2})\.(\d{2})\.(\d{4})", t)
    return asker, party, "{0}-{1}-{2}".format(d.group(3), d.group(2), d.group(1)) if d else None


AS_RENEWALS = 3       # fresh sessions for one page before it is a gap


def as_error(page):
    """agoranet's own error page (200 OK): what an expired session answers to any request."""
    return bool(re.search(r"JGPA\s*-\s*Error", page or ""))


def as_session(ctx, leg=AS_LEG):
    """(open_session, ask): agoranet answers inside an anonymous session (a JSESSIONID cookie) that ends after about
    a quarter of an hour; `ask` opens a new one when it meets the site's error page."""
    cookie, own = {}, "" if leg == AS_LEG else str(leg) + "-"

    def get(url, slug):
        return ctx.client.get_text(url, FEED, slug, fallback_encoding="latin-1", headers=dict(cookie) or None)

    def open_session():
        # a slug of its own each time: a session served from today's archive is a dead one
        cookie.clear()
        get(AS_HOST + "/appAst/SInicial?HC=0", "as-q-session-{0}".format(int(time.time())))
        got = cookie_header(getattr(ctx.client, "last_set_cookies", None))
        if got:
            cookie["Cookie"] = got
        return get(AS_SEARCH.format(leg=leg), "as-q-" + own + "0")

    def ask(url, slug):
        page = get(url, slug)
        for _ in range(AS_RENEWALS):
            if not as_error(page):
                return page
            open_session()
            page = get(url, slug)
        if as_error(page):
            raise FetchError(url, FEED, slug, AS_RENEWALS, "agoranet's error page, in a new session too")
        return page

    return open_session, ask


def asturias(ctx, leg=AS_LEG):
    """agoranet's search, newest first, 20 a page, inside its anonymous session (a JSESSIONID cookie).
    The session ends after about a quarter of an hour (11 December 2026: page 163 of 461 was its error
    page, read as the end of the list): an error page opens a new one, repeats the search and asks again."""
    own, old = "" if leg == AS_LEG else str(leg) + "-", ctx.old
    open_session, ask = as_session(ctx, leg)

    def detail(rec):
        page = ask(rec["url"], rec["question_id"].replace(":", "-").replace("/", "-"))
        rec["asker"], rec["party"], rec["date"] = parse_as_item(page)

    try:
        first = open_session()
    except FetchError as e:
        ctx.gap("as: no session ({0})".format(str(e)[:120]))
        return
    for p in range(ctx.pages):
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        try:
            page = first if p == 0 else ask(AS_HOST + "/appAst/SConsIniciat?M={0}".format(p * 20),
                                            "as-q-{0}{1}".format(own, p))
        except FetchError as e:
            ctx.gap("as list page {0}: {1}".format(p, str(e)[:120]))
            return
        if as_error(page):
            ctx.gap("as list page {0}: agoranet's error page".format(p))
            return
        for r in parse_as_list(page):
            consider(ctx, r, detail)
        m = re.search(r"(\d+) resultados - Mostrando del \d+ al (\d+)", page or "")
        if not m or int(m.group(2)) >= int(m.group(1)):
            return                                    # the last page
        if ctx.old - old >= OLD_ENOUGH:
            return
        if p == ctx.pages - 1:
            ctx.left += 1


# --- Catalonia ---------------------------------------------------------------------------------------

def parse_ct_rows(reply, prefix):
    """The siap-cerca report's rows whose expedient starts with `prefix` ('314-'): number, date, title and
    the proponents ('Name (GP X), Name (GP X)': the first is the asker)."""
    out = []
    for row in re.findall(r"(?s)<tr>(.*?)</tr>", reply or ""):
        def cell(h):
            m = re.search(r'(?s)headers="%s"[^>]*>(.*?)</td>' % h, row)
            return _text(m.group(1)) if m else ""
        num = cell("NUM_EXPEDIENT")
        if not num.startswith(prefix):
            continue
        props = cell("PROPONENTS_BREU")
        first = re.match(r"\s*([^,(]+?)\s*\(([^)]+)\)", props)
        out.append({"question_id": "ct:" + num, "kind": CT_KINDS[prefix], "date": _dmy(cell("DATA_OBERTURA")),
                    "title": cell("TITOL_TRAMITACIO"),
                    "asker": first.group(1).strip() if first else (props or None),
                    "party": first.group(2).strip() if first else None,
                    "url": CT_ITEM.format(num=urllib.parse.quote(num, safe=""))})
    return out


def _ct_input(page, ident):
    m = re.search(r'<input[^>]*id="%s"[^>]*>' % re.escape(ident), page or "")
    v = re.search(r'value="([^"]*)"', m.group()) if m else None
    return htmlmod.unescape(v.group(1)) if v else ""


def ct_request(page, prefix, offset, limit, leg=CT_LEG):
    """(url, fields) of the one wwv_flow.ajax POST that returns the search's report (Oracle APEX), built
    from the search page's own tokens, as the page's script would send it."""
    ms = re.findall(r'"?([\w-]*)"?,"(UkVH[^"]+)",\{"pageItems":"([^"]+)"', page or "")
    if not ms:
        raise ValueError("no report region on the search page")
    ms = [m for m in ms if "result" in m[0]] or ms
    ident = json.loads('"%s"' % ms[0][1])
    items = [x[1:] for x in ms[0][2].split(",")]
    rid = re.search(r"report_(\d{10,})", page)
    cks = dict((a, htmlmod.unescape(b)) for a, b in re.findall(r'data-for="([^"]+)" value="([^"]+)"', page))
    vals = {"P10_CERCA_EXECUTADA": "S", "P10_NUM_EXPEDIENT": prefix, "P10_LEGISLATURA": str(leg),
            "P10_PAGE_OFFSET": str(offset), "P10_ORDENACIO": "DATA_OBERTURA_DESC", "P10_PAGE_LIMIT": str(limit)}
    lst = []
    for n in items:
        d = {"n": n, "v": vals.get(n, _ct_input(page, n) if n in cks else "")}
        if n in cks:
            d["ck"] = cks[n]
        lst.append(d)
    pj = {"pageItems": {"itemsToSubmit": lst, "protected": _ct_input(page, "pPageItemsProtected"),
                        "rowVersion": "", "formRegionChecksums": []}, "salt": _ct_input(page, "pSalt")}
    fields = {"p_flow_id": "300", "p_flow_step_id": "10", "p_instance": _ct_input(page, "pInstance"),
              "p_debug": "", "p_request": "PLUGIN=" + ident, "p_widget_action": "reset",
              "x01": rid.group(1) if rid else "", "p_json": json.dumps(pj)}
    return CT_AJAX + "?p_context=" + urllib.parse.quote(_ct_input(page, "pContext"), safe=""), fields


def ct_page(ctx, prefix, p, leg=CT_LEG):
    """One page's reply: a fresh search page (its tokens and cookie), then the POST."""
    slug = "ct-q-{0}{1}{2}".format("" if leg == CT_LEG else str(leg) + "-", prefix.strip("-"), p)
    for wait in CT_WAITS + (None,):
        try:
            # a slug of its own each time: a form served from today's archive has dead tokens
            page = ctx.client.get_text(CT_SEARCH.format(num=prefix, leg=leg), FEED,
                                       "{0}-form-{1}".format(slug, int(time.time())))
            url, fields = ct_request(page, prefix, p * CT_LIMIT, CT_LIMIT, leg)
            cookies = cookie_header(getattr(ctx.client, "last_set_cookies", None))
            reply = ctx.client.post_form(url, fields, FEED, slug, timeout=120, archive=True,
                                         headers={"Cookie": cookies} if cookies else None)
            if re.match(r"\s*<!doctype html", reply or "", re.I):
                raise ValueError("the search page came back, not the report")
            return reply
        except (FetchError, ValueError) as e:
            if wait is None:
                raise
            ctx.sleep(wait)


def ct_parts(spec):
    """'314:120,310' -> [('314-', 120), ('310-', 0)] (CT_KINDS only)."""
    out = [(k.strip() + "-", int(n or 0)) for k, _, n in (x.partition(":") for x in spec.split(",") if x.strip())]
    for k, _ in out:
        if k not in CT_KINDS:
            raise ValueError("no such Catalan type: " + k)
    return out or None


def catalonia(ctx, leg=CT_LEG):
    """parlament.cat's siap-cerca, newest first: for each type, a fresh search page and one POST per page
    of CT_LIMIT rows. The site times out often: CT_WAITS, and a page missed is a gap, not the end."""
    for prefix, first in ctx.ct_from or [(k, 0) for k in CT_KINDS]:
        misses = 0
        for p in range(first, ctx.pages):
            if ctx.budget.exhausted():
                ctx.left += 1
                return
            try:
                reply = ct_page(ctx, prefix, p, leg)
            except (FetchError, ValueError) as e:
                ctx.gap("ct list {0} page {1}: {2}".format(prefix, p, str(e)[-120:]))
                misses += 1
                if misses >= CT_MISSES:
                    ctx.left += 1
                    break
                continue
            misses = 0
            rows = parse_ct_rows(reply, prefix)
            if not rows:
                break
            for r in rows:
                consider(ctx, r)
            if ctx.before(rows):
                break
            if p == ctx.pages - 1 and len(rows) >= CT_LIMIT // 2:
                ctx.left += 1
            if len(rows) < CT_LIMIT // 2:
                break


# --- Comunitat Valenciana ------------------------------------------------------------------------------

def vc_months(today, first=VC_FIRST, months=None):
    """(first day, last day) of each month back to `first`, newest first; `months` keeps the newest."""
    y, m = int(today[:4]), int(today[5:7])
    out = []
    while "{0}-{1:02d}".format(y, m) >= first and (months is None or len(out) < months):
        last = (datetime.date(y + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)).day
        out.append(("01-{0:02d}-{1}".format(m, y), "{0}-{1:02d}-{2}".format(last, m, y)))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return out


def _vc_json(reply):
    d = json.loads(reply, strict=False)
    if d.get("estat") != "correcte":
        raise ValueError("the search answered " + str(d.get("missatge"))[:100])
    return d["dades"]


def parse_vc_list(reply):
    """(total, rows, keys): the rows of one mostrarLista reply; `keys` gives each question's record key."""
    d = _vc_json(reply)
    rows, keys = [], {}
    for key, kind, title, date, _state, num, _year, leg in d.get("items") or []:
        if kind not in VC_KINDS:
            continue
        code, kind = VC_KINDS[kind]
        qid = "vc:{0}/{1}/{2}".format(leg, code, num)
        rows.append({"question_id": qid, "kind": kind, "date": _dmy(date), "title": _text(title),
                     "url": VC_PAGE})
        keys[qid] = key
    return int(d.get("total") or 0), rows, keys


def parse_vc_item(reply):
    """(askers, groups) of one mostrarDetalle reply."""
    it = _vc_json(reply).get("iniciativa") or []
    if len(it) < 9:
        return None, None
    return "; ".join(x.strip() for x in it[7]) or None, "; ".join(x.strip() for x in it[8]) or None


def valencia(ctx):
    """Les Corts's own search (a JSON reply to one POST), a month a request, newest first."""
    answered = False
    for start, end in vc_months(ctx.today, months=None if ctx.pages > BACKFILL_PAGES else 2):
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        fields = {"idioma": "es_ES", "rpp": str(VC_ROWS), "member": "1", "select": "", "seleccionados": "",
                  "orden": "fecha", "ordenModo": "desc", "f_num_expediente": "", "f_titulo": "",
                  "f_tipo_iniciativa": ",".join('"%s"' % k for k in VC_KINDS), "f_legislatura": '"%s"' % VC_LEG,
                  "fdr_f_fecha_apertura": start, "fdr_t_fecha_apertura": end}
        try:
            total, rows, keys = parse_vc_list(ctx.client.post_form(VC_API + "mostrarLista", fields, FEED,
                                                                   "vc-q-" + start[3:], timeout=120, archive=True))
        except (FetchError, ValueError, KeyError) as e:
            ctx.gap("vc list {0}: {1}".format(start[3:], str(e)[-120:]))
            if isinstance(e, FetchError) and not answered:
                return                    # the site does not answer us at all: one gap, not one a month
            continue
        answered = True
        if total > len(rows):
            ctx.gap("vc list {0}: {1} of {2} questions came".format(start[3:], len(rows), total))

        def detail(rec):
            key = keys[rec["question_id"]]
            try:
                rec["asker"], rec["party"] = parse_vc_item(ctx.client.post_form(
                    VC_API + "mostrarDetalle", {"idioma": "es_ES", "clave": key}, FEED, "vc-q-item-" + key,
                    timeout=60, archive=True))
            except ValueError as e:
                raise FetchError(VC_API + "mostrarDetalle", FEED, key, 1, e)
        for r in rows:
            consider(ctx, r, detail)


# --- Illes Balears -------------------------------------------------------------------------------------

def ib_name(s):
    """'Malena RIUDAVETS I SUÁREZ' -> 'Malena Riudavets i Suárez'."""
    return " ".join(w.lower() if w in ("I", "DE", "DEL", "LA", "Y") else w.title() if w.isupper() else w
                    for w in _text(s).split())


def parse_ib_list(page, kind):
    """(total, rows) of one results page; the site's 'nothing found' page is (0, [])."""
    if "No existeix cap Expedient" in (page or ""):
        return 0, []
    total = re.search(r"Nombre expedients seleccionats\s*:\s*([\d.]+)", page or "")
    if not total:
        raise ValueError("not a results page")
    rows = []
    for block in page.split("<!-- Número d'expedient-->")[1:]:
        num = re.search(r"cridaUnExpTra\('(\w+-\d+)'\)\"\s+title=\"[^\"]*\">\d+-(\d{4}/\w+-\d+)</a>", block)
        if not num:
            continue
        date = re.search(r"<!-- Data-->\s*<br>\s*([\d/]+)", block)
        who = re.search(r"cridaUnRegPers\('[^']*'\)\">(.*?)</a>", block, re.S)
        org = re.search(r"<!-- Organisme-->\s*<br>(.*?)</td>", block, re.S)
        title = re.search(r"<!-- Extracte-->\s*<td[^>]*>(.*?)</td>", block, re.S)
        rows.append({"question_id": "ib:" + num.group(2), "kind": kind, "date": _dmy(date.group(1) if date else ""),
                     "title": _text(title.group(1)) if title else "",
                     "asker": ib_name(who.group(1)) if who else None,
                     "party": re.sub(r"\s*i altres organismes\.*$", "", _text(org.group(1))) or None if org else None,
                     "url": IB_ITEM.format(num.group(1))})
    return int(total.group(1).replace(".", "")), rows


def ib_next(page, n):
    """The form fields behind the results page's own link to page n, as the page gives them; None when it
    has no such link. They go back unchanged: nothing in them is written here."""
    for a, b, p in re.findall(r"canviaPag\('((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)','?(\d+)'?\)", page or ""):
        if int(p) == n:
            a, b = (re.sub(r"\\(.)", r"\1", urllib.parse.unquote(x, encoding="latin-1")) for x in (a, b))
            return [("CFnumExp", ""), ("CFstrSQL", a.encode("latin-1")), ("CFdescrConsulta", b.encode("latin-1")),
                    ("CFPageNo", str(n))]
    return None


def ib_search(ctx, code, kind, slug, start="", end="", word=""):
    """Every results page of one search (ten a page), considered as it comes. False: not even the first came."""
    fields = dict.fromkeys(IB_UNSET, "-1")
    fields.update({"hProponent": "", "hOrganisme": "", "legis11": "29", "txtnumexpe": "", "txttipex": code,
                   "txtdataini": start, "txtdatafi": end, "txttema": word.encode("latin-1"), "opConnectius": "AND",
                   "submit1": "Consultar"})
    n, seen = 1, 0
    while fields:
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        try:
            for wait in (10, 30, None):
                try:
                    page = ctx.client.post_form(IB_SEARCH, fields, FEED, "{0}-p{1}".format(slug, n), timeout=120,
                                                archive=True, encoding="latin-1")
                    total, rows = parse_ib_list(page, kind)
                    break
                except (FetchError, ValueError):
                    if wait is None:
                        raise
                    ctx.sleep(wait)
        except (FetchError, ValueError) as e:
            ctx.gap("{0} page {1}: {2}".format(slug, n, str(e)[-120:]))
            return n > 1
        for r in rows:
            consider(ctx, r)
        seen += len(rows)
        n += 1
        fields = ib_next(page, n) if rows and seen < total else None
    if seen < total:
        ctx.gap("{0}: {1} of {2} questions came".format(slug, seen, total))
    return True


def balears(ctx):
    """webGTP, the Parlament's own file search. Weekly: the last two weeks of each type. Backfill: every
    oral question a quarter at a time; the written ones (34,000 in the XI, ten a page) by IB_WORDS."""
    day = datetime.date.fromisoformat(ctx.today)
    if ctx.pages <= BACKFILL_PAGES:
        start = day - datetime.timedelta(days=14)
        for code, kind in IB_TYPES.items():
            if ib_search(ctx, code, kind, "ib-q-{0}-{1}".format(code, start), start.strftime("%d/%m/%Y"),
                         day.strftime("%d/%m/%Y")) is False:
                return                    # the site does not answer us: one gap
        return
    for word in IB_WORDS:
        if ib_search(ctx, "PREE", "written", "ib-q-PREE-" + re.sub(r"\W+", "_", word), word=word) is False:
            return
    for y in range(day.year, IB_FIRST_YEAR - 1, -1):
        for m in (10, 7, 4, 1):
            start, end = datetime.date(y, m, 1), datetime.date(y + m // 12, (m + 2) % 12 + 1, 1)
            if start > day:
                continue
            for code in ("PROP", "PROC"):
                ib_search(ctx, code, IB_TYPES[code], "ib-q-{0}-{1}-{2}".format(code, y, m),
                          start.strftime("%d/%m/%Y"), (end - datetime.timedelta(days=1)).strftime("%d/%m/%Y"))


# --- Navarra -----------------------------------------------------------------------------------------

def parse_nc_item(page):
    """(title, asker, date) of one expediente page, or None."""
    def field(name):
        m = re.search(r'(?s)field-name-field-' + name + r'\b.*?<div class="field-item even">(.*?)</div>', page or "")
        return _text(m.group(1)) if m else None
    title = field("expediente-extracto")
    if not title:
        return None
    askers = []
    for x in re.findall(r'(?s)field-name-field-referencia-persona\b.*?<div class="field-item even">(.*?)</div>', page):
        name = re.sub(r"^(Sra?|D\.?ª?|Dña)\.?\s+", "", _text(x))
        last, _, first = name.partition(",")
        name = (first.strip() + " " + last.strip()).strip()
        if name and name not in askers:
            askers.append(name)
    date = re.search(r'field-name-field-fecha .*?content="(\d{4}-\d{2}-\d{2})', page, re.S)
    return title, "; ".join(askers) or None, date.group(1) if date else None


# 14 December 2026: Galicia, Navarre and the Basque Country are also classified with their own languages'
# lists (esr_chamber.regional_list). A document of theirs read before that day is read once more; the
# Basque Country's open-data files are read whole every run, so need nothing.
LIST_SINCE = {"ga": "2026-12-14", "nc": "2026-12-14", "nc-b": "2026-12-14"}


def already_read(ctx, doc, region):
    row = ctx.conn.execute("SELECT read_on FROM esr_record_reads WHERE doc_id=?", (doc,)).fetchone()
    if row is None:
        return False
    since = LIST_SINCE.get(region)
    return since is None or (row[0] or "") >= since


def navarra(ctx):
    """parlamentodenavarra.es answers us with a browser check, so it is not asked: its pages are read from the
    Wayback Machine's copies (165 questions of the 11th legislature on 13 December 2026, June 2023 to June 2025,
    a sample and not the whole list). The title is only on the item's page, so each is read once."""
    q = urllib.parse.urlencode([("url", NC_PREFIX), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                ("fl", "timestamp,original")])
    try:
        rows = esr_chamber.parse_cdx(ctx.client.get_text(esr_chamber.CDX + "?" + q, FEED, "nc-q-wayback-cdx",
                                                         timeout=180))
    except FetchError as e:
        ctx.gap("nc: Wayback index: {0}".format(str(e)[:120]))
        return
    for num, url in esr_chamber.wayback_items(rows, NC_PATTERN, "nc"):
        num = num.split(":", 1)[1].upper()
        doc = "nc-q:" + num
        if already_read(ctx, doc, "nc"):
            continue
        if not ctx.may_fetch("nc"):
            return
        page = None
        for wait in NC_WAITS + (None,):           # the archive shuts the door for some minutes after a run of asks
            try:
                page = ctx.client.get_text(url, FEED, "nc-q-" + num)
                break
            except FetchError as e:
                if wait is None or ctx.budget.exhausted():
                    ctx.gap("nc {0}: {1}".format(num, str(e)[:120]))
                    break
                ctx.sleep(wait)
        if page is None:
            continue
        got = parse_nc_item(page)
        if not got:
            ctx.gap("nc {0}: no title on the archived page".format(num))
            continue
        title, asker, date = got
        leg, code, n = num.split("-")             # 11-25PES-00215, which the site writes 11-25/PES-00215
        kept = consider(ctx, {"question_id": "nc:{0}-{1}/{2}-{3}".format(leg, code[:2], code[2:], n),
                              "kind": NC_KINDS[code[2:]], "date": date, "title": title, "asker": asker,
                              "url": url.replace("id_/", "/", 1)})
        if not ctx.dry_run:
            cs.mark_read(ctx.conn, CC, doc, "questions", date, url, 1, int(bool(kept)), 0, ctx.today)


# --- País Vasco --------------------------------------------------------------------------------------

def parse_pv(text, kind):
    """One open-data file of the Parlamento Vasco: every question of a type in the legislature. A file cut
    short (the connection drops often) has no closing tag: ValueError, never a short list."""
    if "</iniciativas_open_data>" not in (text or "")[-200:]:
        raise ValueError("the file was cut short")
    out = []
    for rec in text.split("<iniciativas_expediente>")[1:]:
        def tags(name):
            return [_text(re.sub(r"<!\[CDATA\[|\]\]>", " ", x)) for x in
                    re.findall(r"(?s)<iniciativas_{0}>(.*?)</iniciativas_{0}>".format(name), rec)]
        num = re.search(r'clave="(\d+(?:\\\d+){4})"', rec)
        title = (tags("titulo") or [""])[0]
        if not num or not title:
            continue
        askers = []
        for person in tags("proponente_persona"):
            last, _, first = person.partition(",")
            name = (first.strip() + " " + last.strip()).strip()
            if name and name not in askers:
                askers.append(name)
        page = re.search(r"P18_ID:Y,\\?(\d+)", rec)
        date = re.match(r"(\d{2})\.(\d{2})\.(\d{4})$", (tags("alta_fecha") or [""])[0])
        out.append({"question_id": "pv:" + num.group(1).replace("\\", "/"), "kind": kind, "title": title,
                    "date": "-".join(reversed(date.groups())) if date else None,
                    "text": "; ".join(tags("descriptor")) or None, "asker": "; ".join(askers) or None,
                    "party": "; ".join(dict.fromkeys(tags("proponente_grupo"))) or None,
                    "addressee": "; ".join(dict.fromkeys(tags("dirigida_a"))) or None,
                    "url": PV_ITEM.format(page.group(1)) if page else None})
    return out


def pais_vasco(ctx, leg=13):
    """Its open-data page, through the free Spanish route (config/geo_routes.yaml): a file per type holds the
    whole legislature, so every run reads all of it."""
    for n, kind in PV_TYPES.items():
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        for wait in PV_WAITS + (None,):
            try:
                # Declared ISO-8859-1, with a few Windows-1252 quotation marks in it.
                rows = parse_pv(re.sub("[\x80-\x9f]", "", ctx.client.get_text(
                    PV_FILE.replace("_data_13_", "_data_{0}_".format(leg)).format(n), FEED,
                    "pv-q-" + ("" if leg == 13 else str(leg) + "-") + n, timeout=300, fallback_encoding="latin-1")), kind)
                break
            except (FetchError, ValueError) as e:
                if wait is None:
                    ctx.gap("pv file {0}: {1}".format(n, str(e)[-120:]))
                    rows = []
                else:
                    ctx.sleep(wait)
        for r in rows:
            consider(ctx, r)


# --- Illes Balears, from the archived bulletins --------------------------------------------------------

def parse_bopib(lines):
    """(rows, summary): the questions of one Butlletí Oficial, with their own words, and how many its summary
    announces. An item is a letter alone on its line, then 'RGE núm. 347/26, de la diputada X, del Grup
    Parlamentari Y, relativa a Z.', the form of words, the question and its date."""
    text = "\n".join(" ".join((x or "").split()) for x in lines
                     if not re.match(r"^\s*(?:\d+ )?BOPIB núm\. \d+", x or ""))
    out, summary, kind = [], 0, None
    for part in re.split(r"\n(?=\d\.\d+\. ?[A-Z])", text):
        head = " ".join(part.split("\n")[:4])
        m = re.match(r"\d\.\d+\. ?PREGUNTES AMB SOL\S*LICITUD DE\s+RESPOSTA (ESCRITA|ORAL)(?: DAVANT (PLE|COMISSI))?", head)
        if not m:
            continue
        code = "PREE" if m.group(1) == "ESCRITA" else "PROC" if m.group(2) == "COMISSI" else "PROP"
        kind = IB_TYPES[code]
        summary += len(re.findall(r"(?m)^[A-Z]{1,3}\) RGE núm\.", part))
        for item in re.split(r"\n[A-Z]{1,3}\)\n(?=RGE núm\.)", part)[1:]:
            h = re.match(r"(?s)RGE núm\. (\d+)/(?:20)?(\d{2}), (.+?)[,;]\srelativ[ae]s?\s(?:a|al|als)\s(.+?)\.\n", item)
            if not h:
                continue
            who, title = " ".join(h.group(3).split()), " ".join(h.group(4).split())
            group = re.search(r", del (Grup Parlamentari .+)$", who)
            asker = re.sub(r"^(?:de la|del|de l['’]|dels|de les) (?:diputad[ae]s?|diputats?)(?: no adscrit[ae]?)? ", "",
                           who[:group.start()] if group else who)
            body = item[h.end():]
            body = re.sub(r"(?s)^(?:D['’]acord|De acuerdo).{0,700}?(?:resposta|respuesta)\s(?:escrita|oral[^.]{0,60})\.\n", "",
                          body)
            signed = list(re.finditer(r"(?mi)^(\d{1,2} d(?:e |['’])\S+ de \d{4})$", body))
            if signed:
                body = body[:signed[0].start()]
            out.append({"question_id": "ib:20{0}/{1}-{2}".format(h.group(2), code, h.group(1)), "kind": kind,
                        "title": title, "asker": asker, "party": group.group(1).upper() if group else None,
                        "text": " ".join(body.split()) or None,
                        "date": esr_diario.first_date(signed[0].group(1)) if signed else None})
    return out, summary


def balears_bulletins(ctx, leg=11, first=1):
    """The Parlament does not answer the Mini, but the Wayback Machine keeps its bulletins: every number of
    the XI from June 2023 to 5 June 2026 (141) on 13 December 2026, each with every question admitted, whole.
    The register's number is the one webGTP uses, so `balears` would update the same rows."""
    q = urllib.parse.urlencode([("url", IB_BOPIB.replace("11", str(leg))), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                ("fl", "timestamp,original")])
    try:
        rows = esr_chamber.parse_cdx(ctx.client.get_text(esr_chamber.CDX + "?" + q, FEED, "ib-bopib-wayback-cdx" + ("" if leg == 11 else "-" + str(leg)),
                                                         timeout=180))
    except FetchError as e:
        ctx.gap("ib bulletins: Wayback index: {0}".format(str(e)[:120]))
        return
    copies = {}
    for ts, url in sorted(rows, reverse=True):
        m = re.search(r"/bopib-{0}-(\d{{3}})\.pdf$".format(leg), url, re.I)
        if m and int(m.group(1)) >= first:
            copies.setdefault("ib-q:" + ("" if leg == 11 else str(leg) + "-") + m.group(1), []).append(esr_chamber.RAW.format(ts=ts, url=url))
    for doc in sorted(copies, reverse=True):
        held = ctx.conn.execute("SELECT status FROM esr_record_reads WHERE doc_id=?", (doc,)).fetchone()
        if held and not (doc in IB_AGAIN and held[0] == "read"):
            continue
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        lines, url, err = [], None, "no text in any copy"
        for url in copies[doc][:4]:              # some copies were cut at 1 MB and have no text: an older one
            for wait in NC_WAITS + (None,):
                try:
                    lines = esr_chamber._pdf_lines(ctx.client.get_bytes(url, FEED, doc.replace(":", "-"), timeout=180))
                    break
                except FetchError as e:
                    err = str(e)[:120]
                    if wait is None or ctx.budget.exhausted():
                        break
                    ctx.sleep(wait)
            if lines:
                break
        if not lines:
            ctx.gap("{0}: {1}".format(doc, err))
            continue
        issue = esr_diario.first_date("\n".join(lines[:30]))
        questions, summary = parse_bopib(lines)
        if len(questions) < summary * 0.9:
            ctx.gap("{0}: {1} of {2} questions could be read".format(doc, len(questions), summary))
        kept = 0
        for r in questions:
            r["date"], r["url"] = r["date"] or issue, url.replace("id_/", "/", 1)
            kept += consider(ctx, r)
        if not ctx.dry_run:
            cs.mark_read(ctx.conn, CC, doc, "questions", issue, url, len(questions), kept, 0, ctx.today,
                         status="read again" if doc in IB_AGAIN else "read")
            ctx.conn.commit()


# --- Comunitat Valenciana, from the archived pages of the questions to the president -------------------

VC_ARCHIVE = ("www.cortsvalencianes.es/es/actividad/pregunta", "www.cortsvalencianes.es/ca-va/activitat/pregunta")
VC_ARCHIVE_FROM = "20230915"
# Of some 2,900 copies, the lists the XI's questions are on: no filter, the XI, its years, the first pages.
VC_ARCHIVE_PAGE = re.compile(r"/pregunta/?(?:\?(?:field_taxon_legislature_target_id=1133|field_year_value=202[3-9]|"
                             r"page=(?:\d|1\d)))?$")


def parse_vc_archived(page, url):
    """The questions of the XI on one 'Preguntas de interés general' page (es or ca): the question, the
    group that asked it, its number, and the plenary it was answered in, whose date is the one kept."""
    out = []
    for item in re.split(r'<div class="item-group-date">', page or "")[1:]:
        field = lambda n: (lambda m: _text(m.group(1)) if m else "")(
            re.search(r'(?s)views-field-field-' + n + r' .*?<div class="field-content">(.*?)</div>', item))
        title = re.search(r'(?s)<p class="item-title-simple">(.*?)</p>', item)
        num, leg = field("number"), field("taxon-legislature").split(" ")[0]
        date = re.search(r"\d{1,2}/\d{1,2}/\d{4}", field("newsletter-date"))
        if not (title and num.isdigit() and leg == VC_LEG):
            continue
        out.append({"question_id": "vc:{0}/PIG/{1}".format(leg, num), "kind": "oral-president",
                    "date": _dmy(date.group(0)) if date else None, "title": _text(title.group(1)),
                    "asker": field("author") or None, "party": field("author") or None, "url": url})
    return out


def valencia_archived(ctx):
    """The Corts do not answer the Mini, but the Wayback Machine keeps their lists of the group leaders'
    questions to the president ('de interés general'), September 2023 to October 2026. The written and other
    oral questions are only in the search form (`valencia`), which it does not hold."""
    copies = []
    for prefix in VC_ARCHIVE:
        q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("from", VC_ARCHIVE_FROM),
                                    ("filter", "statuscode:200"), ("collapse", "digest"),
                                    ("fl", "timestamp,original"), ("limit", "5000")])
        try:
            rows = esr_chamber.parse_cdx(ctx.client.get_text(esr_chamber.CDX + "?" + q, FEED,
                                                             "vc-archive-cdx-" + prefix.split("/")[1], timeout=180))
        except FetchError as e:
            ctx.gap("vc archive: Wayback index: {0}".format(str(e)[:120]))
            continue
        # Castilian first: a question is kept as first read, and only its Valencian copy may be archived.
        copies += sorted((r for r in rows if VC_ARCHIVE_PAGE.search(r[1])), reverse=True)
    seen = set()
    for ts, url in copies:
        doc = "vc-q:{0}-{1}".format(ts, "es" if "/es/" in url else "ca")
        if ctx.conn.execute("SELECT 1 FROM esr_record_reads WHERE doc_id=?", (doc,)).fetchone():
            continue
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        page = None
        for wait in NC_WAITS + (None,):
            try:
                page = ctx.client.get_text(esr_chamber.RAW.format(ts=ts, url=url), FEED, doc.replace(":", "-"),
                                           timeout=120)
                break
            except FetchError as e:
                if wait is None or ctx.budget.exhausted():
                    ctx.gap("{0}: {1}".format(doc, str(e)[:120]))
                    break
                ctx.sleep(wait)
        if page is None:
            continue
        rows = parse_vc_archived(page, "https://web.archive.org/web/{0}/{1}".format(ts, url))
        if 'class="view-results"' not in page:
            ctx.gap("{0}: the page is not a list of questions".format(doc))
            continue
        kept = 0
        for r in rows:
            if r["question_id"] in seen or ctx.have(r["question_id"]):
                continue
            seen.add(r["question_id"])
            kept += consider(ctx, r)
        if not ctx.dry_run:
            cs.mark_read(ctx.conn, CC, doc, "questions", "-".join((ts[:4], ts[4:6], ts[6:8])), url, len(rows), kept, 0,
                         ctx.today)
            ctx.conn.commit()


# --- Galicia, from the archived bulletins ---------------------------------------------------------------

GA_BULLETINS = "parlamentodegalicia.es/sitios/web/BibliotecaBoletinsOficiais/B12"     # the XII legislature's
GA_KINDS = {"PRE": "written", "POC": "oral-committee", "POP": "oral", "PUP": "oral", "POPX": "oral-president"}
GA_ITEM = re.compile(r"^\W{0,3}[ıi•]?\s*\d{1,6}(?: ?- ?\d{1,6})? \((1[12])/(P[A-Z]{2,3})-(\d{6})\)\s*$")

GA_ABOUT = re.compile(r"(?i)(?:sobre|acerca|en relación|relativ)")
GA_FURNITURE = re.compile(r"(?:\d{5,6}$|CSV:|Verificación:|https://sede\.|XII? lexislatura\. Número)")


def ga_summary_lines(raw):
    """The bulletin's first pages, while they list initiatives: the summary is ten or so of some 300 pages,
    and reading them all takes a quarter of a minute."""
    import pypdf
    out, bare = [], 0
    for n, page in enumerate(pypdf.PdfReader(io.BytesIO(raw)).pages):
        text = page.extract_text() or ""
        out += text.splitlines()
        bare = 0 if re.search(r"\(1[12]/[A-Z]{2,5}-\d{6}\)", text) else bare + 1
        if n > 3 and bare > 1:
            break
    return out


def ga_first_pages(raw):
    """The XI's: pypdf gives many of 2022 as 'PA R LA M EN TO', so pdftotext reads them."""
    out = subprocess.run(["pdftotext", "-l", "40", "-", "-"], input=raw, capture_output=True, timeout=120)
    return out.stdout.decode("utf-8", "replace").split("\n")


def parse_ga_bulletin(lines):
    """(date, rows) of one fascicle of the Boletín Oficial: every question its summary lists, admitted or
    answered. An entry is the register number and the question's own ('64370 (12/PRE-021180)'), the group,
    who asks, and what about ('Sobre ...'), to the next blank line. Answered ones carry no date: the
    bulletin's is the answer's. The full questions follow in the bulletin; the subject is enough to classify."""
    lines = [" ".join((x or "").split()) for x in lines]
    head = re.search(r"(?m)^Número \d+\n(\d{1,2} de [a-zñ]+ de \d{4})", "\n".join(lines[:60]))
    date = esr_diario.first_date(head.group(1) if head else "\n".join(lines[:20]))
    out, seen, answered = [], set(), False
    for k, line in enumerate(lines):
        if re.match(r"\d\.\d\.\d+\.", line):
            answered = "respostas a preguntas" in line.lower()
        m = GA_ITEM.match(line)
        if not m or m.group(2) not in GA_KINDS:
            continue
        block, about, broken = [], False, False
        for x in lines[k + 1:k + 45]:             # a page may end inside an entry: its furniture is stepped over
            if GA_ITEM.match(x) or re.match(r"\d\.\d", x):
                break
            if GA_FURNITURE.match(x):
                broken = True
            elif not x:
                if about and not broken:
                    break
            elif about and broken and not re.match(r"[a-zà-ÿ\d(]", x):
                break                             # the subject ended with the page
            else:
                about = about or (len(block) > 1 and bool(GA_ABOUT.match(x)))
                broken = False
                block.append(x)
        qid = "ga:{0}/{1}-{2}".format(*m.groups())
        if qid in seen or len(block) < 3 or not re.match(r"(?i)grupo|deputad", block[0]):
            continue
        start = next((n for n, x in enumerate(block) if n > 1 and GA_ABOUT.match(x)), 2)
        seen.add(qid)
        out.append({"question_id": qid, "kind": GA_KINDS[m.group(2)], "date": None if answered else date,
                    "title": re.sub(r" \d{5,6}$", "", re.sub(r"(?<=[a-zà-ÿ])- (?=[a-zà-ÿ])", "", " ".join(block[start:]))),
                    "asker": " ".join(block[1:start]), "party": block[0]})
    return date, out


def galicia_bulletins(ctx):
    """The Parlamento refuses us (Akamai, 403), and no Galician host is asked: the Wayback Machine keeps its
    bulletins of the XII, 648 fascicles of 378 of the 446 numbers on 13 December 2026, to 15 October; most of
    May to September 2026 is missing, though a question answered since is listed again with its answer."""
    archived_bulletins(ctx, "ga", GA_BULLETINS, r"/B(12\d{4}(?:_\d+)?)\.pdf$", ga_summary_lines, parse_ga_bulletin)


COPIES = 3                 # copies of one bulletin tried, the fullest first


def bulletin_copies(text, pattern):
    """{number: [each archived copy's url, the fullest first]}. Until 14 December 2026 only the first copy was
    asked for, and the archive's first copy of a large bulletin is often cut at 1 or 5 MB."""
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        m = re.search(pattern, parts[1], re.I) if len(parts) >= 2 and re.match(r"^\d{14}$", parts[0]) else None
        if m:
            size = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
            out.setdefault(m.group(1), []).append((size, parts[0], parts[1]))
    return {k: [esr_chamber.RAW.format(ts=ts, url=url) for _, ts, url in sorted(v, reverse=True)] for k, v in out.items()}


def fetch_copy(ctx, url, doc):
    for wait in NC_WAITS + (None,):
        try:
            return ctx.client.get_bytes(url, FEED, doc.replace(":", "-"), timeout=240, archive=False)
        except FetchError:
            if wait is None or ctx.budget.exhausted():
                return None
            ctx.sleep(wait)


def read_copy(read, raw):
    """(lines, None), or (None, why not)."""
    try:
        lines = read(raw)
    except Exception as e:                                # pypdf's many errors: a copy cut short
        return None, "the PDF cannot be read ({0})".format(type(e).__name__)
    return (lines, None) if any(x.strip() for x in lines) else (None, "no text in the copy")


def archived_bulletins(ctx, region, prefix, pattern, read, parse, first="", slug=""):
    """Every bulletin the Wayback Machine holds under `prefix`, newest first, each read once. The PDFs (several
    GB in all) are not copied into our raw archive: each row names its copy there."""
    if not ctx.dry_run:
        # 22 December 2026: a question first met with its answer was stored with neither a date nor its answer;
        # it takes the day of the bulletin that listed it with its answer, offline
        ctx.conn.execute(
            "UPDATE esr_questions SET answered=(SELECT MAX(r.date) FROM esr_record_reads r WHERE "
            "REPLACE(r.version, 'id_/', '/')=esr_questions.url AND r.date IS NOT NULL) WHERE question_id LIKE ? "
            "AND (date IS NULL OR date='') AND answered IS NULL AND EXISTS (SELECT 1 FROM esr_record_reads r WHERE "
            "REPLACE(r.version, 'id_/', '/')=esr_questions.url AND r.date IS NOT NULL)", (region.split("-")[0] + ":%",))
        ctx.conn.commit()
    q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                ("fl", "timestamp,original,length")])
    copies = None
    for wait in NC_WAITS + (None,):
        try:
            # its own name: until 14 December 2026 a refused index was answered from the same day's older one,
            # which named one copy of each bulletin
            copies = bulletin_copies(ctx.client.get_text(esr_chamber.CDX + "?" + q, FEED,
                                                         region + slug + "-bulletins-copies-cdx", timeout=180), pattern)
            break
        except FetchError as e:
            if wait is None or ctx.budget.exhausted():
                ctx.gap("{0} bulletins: Wayback index: {1}".format(region, str(e)[:120]))
                return
            ctx.sleep(wait)
    for key in sorted((k for k in copies if k >= first), reverse=True):
        doc = "{0}-q:{1}".format(region, key)
        if already_read(ctx, doc, region):
            continue
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        url, date, questions, why = None, None, [], None
        longest, missed = None, False
        for copy in copies[key][:COPIES]:
            raw = fetch_copy(ctx, copy, doc)
            if raw is None:
                why, missed = "fetch failed", True
                continue
            if longest is None or len(raw) > len(longest[1]):
                longest = (copy, raw)
            lines, why = read_copy(read, raw)
            if lines:
                url = copy
                break
        status = "read"
        if url is None and longest and not missed and cut_pdf.is_cut(longest[1]):       # every copy is cut short
            whole, _ = cut_pdf.mend(longest[1])
            lines, _ = read_copy(read, whole) if whole else (None, None)
            if lines and parse(lines)[0]:
                url, status = longest[0], "partial"
        if url is None:
            ctx.gap("{0}: {1}".format(doc, why))
            continue
        date, questions = parse(lines)
        kept = 0
        for r in questions:
            if not r["date"] and date:
                r["answered"] = date                      # listed with its answer: the bulletin's day
            held = ctx.conn.execute("SELECT date FROM esr_questions WHERE question_id=?", (r["question_id"],)).fetchone()
            if held and (held[0] or not r["date"]):
                if r.get("answered") and not ctx.dry_run:  # its answer: what was read when it was asked stays
                    ctx.conn.execute("UPDATE esr_questions SET answered=? WHERE question_id=? AND answered IS NULL",
                                     (r["answered"], r["question_id"]))
                continue
            r["url"] = url.replace("id_/", "/", 1)
            kept += consider(ctx, r)
        if not ctx.dry_run:
            cs.mark_read(ctx.conn, CC, doc, "questions", date, url, len(questions), kept, 0, ctx.today, status=status)
            ctx.conn.commit()


GA_ADMITTED = re.compile(r"^\W{0,3}[ıi•-]?\s*(\d{1,6}) \((1[12])/([A-Z]{2,5})-(\d{6})\)\s*$")
GA_ANSWERED = re.compile(r"^\W{0,3}[ıi•-]?\s*\d{1,6} ?- ?(\d{1,6}) \((1[12])/PRE-(\d{6})\)\s*$")
GA_STAMP = re.compile(r"REXISTRO ELECTR.NICO na data (\d\d)/(\d\d)/(\d{4}) \d")
GA_WORDS = 3               # long words a subject needs to be told apart
GA_FIT, GA_CLEAR = 0.7, 0.15     # the share of them a text must hold, and by how much more than of any other item's
GA_RUN = 4                 # items a count must cover to mean anything
GA_PACE = 190              # register numbers to a bulletin, 2025
GA_TRIES = 8               # bulletins read for one undated question before it is left


def ga_title_words(lines):
    """The long words of an item's subject: from its 'Sobre ...' line to the next blank one."""
    out = []
    for x in lines:
        if GA_ADMITTED.match(x) or (out and not x.strip()):
            break
        if out or GA_ABOUT.match(x.strip()):
            out.append(x)
    return set(re.findall(r"[a-z]{6,}", esr_diario.fold(re.sub(r"(?<=\w)-$", "", " ".join(out))).lower()))


def ga_by_count(items, stamps):
    """The items and stamps matched one to one, when the items of one run of kinds (most texts are printed kind by
    kind, and some kinds carry no stamp) are as many as the stamps and the days then run in the register's order."""
    kinds = list(dict.fromkeys(key[2] for key, _ in items))
    for a in range(len(kinds)):
        for b in range(a + 1, len(kinds) + 1):
            keys = [key for key, _ in items if key[2] in kinds[a:b]]
            if len(keys) < GA_RUN or len(keys) != len(stamps):
                continue
            days = [day for _, day in sorted(zip((int(k[0]) for k in keys), (d for _, d in stamps)))]
            if sum(x <= y for x, y in zip(days, days[1:])) >= 0.95 * (len(days) - 1):
                return [(key, day) for key, (_, day) in zip(keys, stamps)]
    return []


def ga_by_title(lines, items, stamps):
    """Each text with the item whose subject's words it holds, and no other's so well."""
    words = [(key, w) for key, w in items if len(w) >= GA_WORDS]
    out, start = [], max((k for k, x in enumerate(lines[:stamps[0][0]]) if GA_ADMITTED.match(x)), default=0)
    while start < stamps[0][0] and lines[start].strip():       # past the last item's own subject
        start += 1
    for k, day in stamps:
        body = set(re.findall(r"[a-z]{6,}", esr_diario.fold(" ".join(lines[start:k])).lower()))
        start = k + 1
        fits = sorted(((len(w & body) / len(w), key) for key, w in words), reverse=True)
        if fits and fits[0][0] >= GA_FIT and (len(fits) == 1 or fits[1][0] <= fits[0][0] - GA_CLEAR):
            out.append((fits[0][1], day))
    return out


def ga_days(text):
    """{(legislature, register number): (day, question number or None)} for what one bulletin admits. Its summary
    lists the items, and each text that follows ends with the register's own stamp, in the same order: matched by
    count where the counts agree, else by the words of the subject. The register runs in order, so a day out of
    step with those before and after it is left out."""
    lines, items, seen, stamps, found = text.split("\n"), [], set(), [], {}
    for k, line in enumerate(lines):
        m = GA_ADMITTED.match(line)
        if m and m.groups() not in seen:
            seen.add(m.groups())
            items.append((m.groups(), ga_title_words(lines[k + 1:k + 25])))
        s = GA_STAMP.search(line)
        if s:
            stamps.append((k, "{0}-{1}-{2}".format(s.group(3), s.group(2), s.group(1))))
    if not items or not stamps:
        return {}
    for key, day in ga_by_count(items, stamps) or ga_by_title(lines, items, stamps):
        found.setdefault(key, set()).add(day)
    pairs = sorted((int(leg), int(reg), max(d), int(n) if kind == "PRE" else None)
                   for (reg, leg, kind, n), d in found.items() if len(d) == 1)
    return {(leg, reg): (day, n) for k, (leg, reg, day, n) in enumerate(pairs)
            if (k == 0 or pairs[k - 1][2] <= day) and (k == len(pairs) - 1 or day <= pairs[k + 1][2])}


def ga_day(days, leg, reg):
    """The day of register number reg: known when the nearest ones before and after it share one; else None."""
    known = sorted((k, v[0]) for (l, k), v in days.items() if l == leg)
    i = bisect.bisect(known, (reg, ""))
    if i < len(known) and known[i][0] == reg:
        return known[i][1]
    if 0 < i < len(known) and known[i - 1][1] == known[i][1]:
        return known[i][1]
    return None


def ga_guess(marks, n):
    """The bulletin number question n was probably printed in, between those of the questions around it."""
    marks = sorted(marks)
    i = bisect.bisect(marks, (n, 0))
    lo, hi = marks[max(0, i - 1)], marks[min(i, len(marks) - 1)]
    if hi[0] == lo[0]:
        return lo[1]
    return round(lo[1] + (hi[1] - lo[1]) * (n - lo[0]) / (hi[0] - lo[0]))


def ga_steer(regs, reg):
    """The bulletin number that register number `reg` was probably printed in, from the (register number, bulletin)
    pairs read so far: between the two around it, or past the last one at the register's usual pace."""
    below, above = [x for x in regs if x[0] <= reg], [x for x in regs if x[0] > reg]
    if below and above:
        return ga_guess([max(below), min(above)], reg)
    near = max(below) if below else min(above)
    return near[1] + round((reg - near[0]) / GA_PACE)


def galicia_dates(ctx):
    """The day each written question known from its answer alone was registered. The bulletin that admitted it is
    not in the archive, but the ones around it are, and the register runs in one sequence (ga_days, ga_day).
    Nothing but the date is written, and a question that is not pinned to one day keeps none."""
    copies = {}
    for leg in (11, 12):
        q = urllib.parse.urlencode([("url", GA_BULLETINS[:-1] + str(leg)[1]), ("matchType", "prefix"),
                                    ("filter", "statuscode:200"), ("fl", "timestamp,original,length")])
        for wait in NC_WAITS + (None,):
            try:
                copies.update(bulletin_copies(ctx.client.get_text(
                    esr_chamber.CDX + "?" + q, FEED, "ga-dates-cdx-{0}".format(leg), timeout=180), r"/B(1[12]\d{4}(?:_\d+)?)\.pdf$"))
                break
            except FetchError as e:
                if wait is None or ctx.budget.exhausted():
                    ctx.gap("ga dates: Wayback index: {0}".format(str(e)[:120]))
                    break
                ctx.sleep(wait)
    rows = ctx.conn.execute("SELECT question_id, date, url FROM esr_questions WHERE question_id LIKE 'ga:%/PRE-%'").fetchall()
    marks, regs, undated, days, read, answers = {11: [], 12: []}, {11: [], 12: []}, [], {}, set(), {}

    def words(url, key):
        raw = fetch_copy(ctx, url, "ga-q:" + key)
        if raw is None:
            ctx.gap("ga dates: B{0}: fetch failed".format(key))
            return ""
        if cut_pdf.is_cut(raw):                              # the archive cuts many at 5 MB, and cut they read as blank
            raw = cut_pdf.mend(raw)[0] or raw
        out = subprocess.run(["pdftotext", "-", "-"], input=raw, capture_output=True, timeout=300)
        text = out.stdout.decode("utf-8", "replace")
        ctx.log("  esr-questions: ga dates: B{0} read, {1} characters; {2} dated so far".format(key, len(text), ctx.kept))
        return text

    for qid, date, url in rows:
        leg, n = int(qid[3:5]), int(qid[-6:])
        b = re.search(r"/B1[12](\d{4})(?:_\d+)?\.pdf", url or "")
        if date and b:
            marks[leg].append((n, int(b.group(1))))
        elif not date:
            undated.append((leg, n, qid, url or ""))
    for leg, n, qid, url in sorted(undated, reverse=True):
        ctx.listed += 1
        if url not in answers and not ctx.budget.exhausted():       # its answer's bulletin gives its register number
            text = words(re.sub(r"/web/(\d{14})/", r"/web/\1id_/", url), url.rsplit("/", 1)[-1][1:-4])
            answers[url] = {(int(m.group(2)), int(m.group(3))): int(m.group(1))
                            for m in map(GA_ANSWERED.match, text.split("\n")) if m}
        reg = answers.get(url, {}).get((leg, n))
        if reg is None:
            ctx.log("  esr-questions: {0}: no register number".format(qid))
            continue
        for _ in range(GA_TRIES):
            if ga_day(days, leg, reg) or not marks[leg]:
                break
            if ctx.budget.exhausted():
                ctx.left += 1
                break
            want = ga_steer(regs[leg], reg) if regs[leg] else ga_guess(marks[leg], n)
            near = [k for k in copies if k.startswith(str(leg)) and k not in read and abs(int(k[2:6]) - want) <= 8]
            if not near:
                break
            key = min(near, key=lambda k: (abs(int(k[2:6]) - want), k))
            read.add(key)
            got = ga_days(words(copies[key][0], key))
            days.update(got)
            regs[leg] += [(k, int(key[2:6])) for lg, k in got if lg == leg]
        day = ga_day(days, leg, reg)
        if ctx.listed % 20 == 0:
            ctx.log("  esr-questions: ga dates: {0} of {1} so far, {2} bulletins read".format(ctx.kept, ctx.listed, len(read)))
        if day:
            ctx.kept += 1
            if not ctx.dry_run:
                ctx.conn.execute("UPDATE esr_questions SET date=? WHERE question_id=? AND (date IS NULL OR date='')", (day, qid))
                ctx.conn.commit()
    ctx.log("  esr-questions: ga dates: {0} of {1} found, {2} bulletins read, {3} days known".format(
        ctx.kept, ctx.listed, len(read), len(days)))


# --- Madrid, from the archived bulletins ----------------------------------------------------------------

MD_BULLETINS = "asambleamadrid.es/static/doc/publicaciones/BOAM_13_"
MD_KINDS = {"PE": "written", "PCOP": "oral", "PCOC": "oral-committee"}
MD_ENTRY = re.compile(r"(?s)^(P[A-Z]{1,3}) ?- ?(\d+)/(\d{4}) RGEP[ .]*\d+\. (?:De la|Del|De los|De las) (.+?), del? (?:la |los )?"
                      r"(G[A-Z]+)\b.*?con el siguiente objeto: ?(.+)$")


def md_summary_lines(raw):
    """The bulletin's first pages, to the first whole text ('──── PE-1329/2024 RGEP.15106 ────')."""
    import pypdf
    out = []
    for page in pypdf.PdfReader(io.BytesIO(raw)).pages:
        text = page.extract_text() or ""
        out += text.splitlines()
        if "────" in text:
            break
    return out


def parse_md_bulletin(lines):
    """(date, rows): the questions the summary of one Boletín Oficial lists ('─ PE-1329/2024 RGEP.15106. De la
    Diputada Sra. X, del GPS, al Gobierno, con el siguiente objeto: ... .... 11632'). Requests for
    information (PI), several hundred a number, are not questions. Answered ones carry no date."""
    lines = [" ".join((x or "").split()) for x in lines]
    head = re.search(r"Número \d+ (\d{1,2} de [a-z]+ de \d{4})", " ".join(lines[:30]))
    date = esr_diario.first_date(head.group(1)) if head else None
    out, seen, answered, entry = [], set(), False, None

    def close():
        m = MD_ENTRY.match(" ".join(entry)) if entry else None
        if not m or m.group(1) not in MD_KINDS:
            return
        qid = "md:{0}-{1}/{2}".format(*m.groups()[:3])
        title = re.sub(r"[ .…]*(?:\.{3,}|…)[ .…]*[\d -]*$", "", m.group(6)).strip()
        if qid not in seen and title:
            seen.add(qid)
            out.append({"question_id": qid, "kind": MD_KINDS[m.group(1)], "date": None if answered else date,
                        "title": title, "asker": re.sub(r"^Diputad[oa]s? Sra?e?s?\. ", "", m.group(4)),
                        "party": m.group(5)})
    for x in lines:
        if x.startswith("────"):
            break
        if x.startswith("─") or re.match(r"\d\.\d", x):
            close()
            entry = [x.lstrip("─ ")] if x.startswith("─") else None
            if entry is None:
                answered = x.upper().find("RESPUESTAS A PREGUNTAS") >= 0
        elif not x:
            close()
            entry = None
        elif entry and "BOLETÍN OFICIAL DE LA ASAMBLEA" not in x:
            entry.append(x)
    close()
    return date, out


def madrid_bulletins(ctx):
    """The Asamblea puts a browser check in front of every page, which is never answered: the Wayback Machine
    keeps 68 of some 140 numbers of the XIII's BOAM, January 2024 to January 2026 (13 December 2026)."""
    archived_bulletins(ctx, "md", MD_BULLETINS, r"/BOAM_(13_\d{5})\.pdf$", md_summary_lines, parse_md_bulletin)


# --- Navarra, from the archived bulletins ---------------------------------------------------------------

NC_BULLETINS = "parlamentodenavarra.es/sites/default/files/boletines/B202"
NC_ENTRY = re.compile(r"^(11-\d{2}/(PES|POR|POC)-\d{5})\. (?:Pregunta )?(.+?) ?\((?:Pág|pág)s?\.? ?[\d y-]+\)")


def nc_entries(lines):
    """The summary's entries, each made one line."""
    entries = []
    for x in lines:
        if re.match(r"—|SERIE ", x):
            entries.append(re.sub(r"^— ?", "", x))
        elif entries and x and not x.isdigit() and "(Pág" not in entries[-1]:
            entries[-1] += x if re.search(r"[a-zà-ÿ] ?-$", entries[-1]) else " " + x
    return [re.sub(r"(?<=[a-zà-ÿ]) ?-(?=[a-zà-ÿ])", "", e) for e in entries]       # words split at the end of a line


def nc_asker(s):
    return re.sub(r"(?:el|la|los|las|l[oa]s)? ?Ilm[oa]s?\. ?Sra?e?s?\. ?D\.?ª?\.? ?", "", s).strip(" .") or None


def parse_nc_bulletin(lines):
    """(date, rows): the questions in the summary of one Boletín Oficial ('— 11-24/PES-00401. Pregunta sobre
    ..., formulada por la Ilma. Sra. D.ª X (Pág. 15).'), or answered ('. Contestación de la Diputación Foral'),
    those without a date or an asker. The full text repeats the number without the dash or the page."""
    lines = [" ".join((x or "").split()) for x in lines]
    head = re.search(r"Pamplona, (\d{1,2} de [a-z]+ de \d{4}) NÚM", " ".join(lines))
    date = esr_diario.first_date(head.group(1)) if head else None
    entries = nc_entries(lines)
    out, seen = [], set()
    for e in entries:
        m = NC_ENTRY.match(re.sub(r"^11 -", "11-", e))
        if not m or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        title, asked, asker = re.sub(r" ([,.])", r"\1", m.group(3)).partition(", formulada por ")
        title, answered, _ = title.partition(". Contestación")
        out.append({"question_id": "nc:" + m.group(1), "kind": NC_KINDS[m.group(2)], "date": None if answered else date,
                    "title": title.strip(" ."), "url": None,
                    "asker": nc_asker(asker)})
    return date, out


def parse_nc_bulletin_10(lines):
    """The same of the X's bulletins, whose summary gives no number ('— Pregunta sobre ..., formulada por la Ilma.
    Sra. D.ª X (Pág. 10).'): the question is known by its own words, so its answer, listed in a later number, finds it.
    From some time in 2022 the number is there ('— 10-22/PES-00123. Pregunta sobre ...') and is used."""
    lines = [" ".join((x or "").split()) for x in lines]
    text = " ".join(lines)
    if not re.search(r"\bX Legislatura", text):
        return None, []
    head = re.search(r"Pamplona, (\d{1,2} de [a-z]+ de \d{4}) NÚM", text)
    date = esr_diario.first_date(head.group(1)) if head else None
    out = {}
    for e in nc_entries(lines):
        m = re.match(r"(?:(10 ?-\d{2}/(PES|POR|POC)-\d{5})\. )?(?:Pregunta )?(.+?) ?\((?:Pág|pág)s?\.? ?[\d y-]+\)", e)
        if not m or not (m.group(1) or e.startswith("Pregunta ")):
            continue
        title, _, asker = re.sub(r" ([,.])", r"\1", m.group(3)).partition(", formulada por ")
        title, answered, _ = title.partition(". Contestación")
        title = title.strip(" .")
        key = "nc:" + m.group(1).replace(" ", "") if m.group(1) else "nc:10/" + hashlib.sha1(
            re.sub(r"\W+", " ", esr_diario.fold(title)).strip().encode()).hexdigest()[:10]
        out.setdefault(key, {"question_id": key, "kind": NC_KINDS[m.group(2)] if m.group(2) else "question", "date": None if answered else date,
                             "title": title, "url": None, "asker": nc_asker(asker)})
    return date, list(out.values())


def navarra_bulletins(ctx):
    """Navarra's site shows a browser check, which is never answered: the Wayback Machine keeps 112 numbers of
    its bulletin, January 2023 to early 2025 (13 December 2026), beside the 165 question pages `nc` reads."""
    archived_bulletins(ctx, "nc-b", NC_BULLETINS, r"/B(202[3-9]\d{3})\.pdf$", esr_chamber._pdf_lines, parse_nc_bulletin)


READERS = {"cb": cantabria, "vc": valencia, "an": andalucia, "ri": la_rioja, "cn": canarias, "cn-oral": canarias_oral, "ar": aragon, "ex": extremadura, "cl": castilla_leon,
           "cm": castilla_la_mancha, "as": asturias, "ct": catalonia, "ib": balears, "nc": navarra, "pv": pais_vasco, "ib-bopib": balears_bulletins,
           "vc-archive": valencia_archived, "ga": galicia_bulletins, "md": madrid_bulletins, "nc-b": navarra_bulletins}


# The legislatures that were sitting in January 2022 (15 December 2026), by --only alone: no weekly run reads them.
# Castilla y León's XI and Extremadura's XI also cover 2023 to 2025, as both voted again since.
SINCE = "2022-01-01"
GA_11_FIRST = "110240"


NC_ASKED = re.compile(r"formulada por (.{10,600}?), ?publicada en el Bolet.n Oficial del Parlamento de Navarra n.m\. ?\d+,? de "
                      r"(\d{1,2} de [a-z]+ de \d{4})")


def nc_asked(text, title):
    """The date of the bulletin that printed a question first, from its answer ('... formulada por la Ilma. Sra. X sobre
    ..., publicada en el Bolet\u00edn Oficial del Parlamento de Navarra n\u00fam. 9 de 20 de enero de 2023')."""
    def bare(s):
        return re.sub(r"\W+", "", esr_diario.fold(s or "").lower())
    want = bare(title)[:60]
    text = re.sub(r"(?<=[a-z\u00e0-\u00ff]) ?- (?=[a-z\u00e0-\u00ff])", "", " ".join(text.split()))
    dates = {esr_diario.first_date(m.group(2)) for m in NC_ASKED.finditer(text) if len(want) > 15 and want in bare(m.group(1))}
    return dates.pop() if len(dates) == 1 else None


def navarra_dates(ctx):
    """The date of each Navarrese question known from its answer alone, as the answer prints it."""
    texts = {}
    for qid, title, url in ctx.conn.execute("SELECT question_id, title, url FROM esr_questions WHERE question_id LIKE 'nc:%' "
                                            "AND (date IS NULL OR date='') AND url LIKE '%/B202%.pdf'").fetchall():
        ctx.listed += 1
        if url not in texts:
            raw = fetch_copy(ctx, re.sub(r"/web/(\d{14})/", r"/web/\1id_/", url), "nc-b-q:" + url.rsplit("/", 1)[-1][1:-4])
            if raw is not None and cut_pdf.is_cut(raw):
                raw = cut_pdf.mend(raw)[0] or raw
            if raw is None:
                ctx.gap("{0}: its bulletin's fetch failed".format(qid))
            out = subprocess.run(["pdftotext", "-", "-"], input=raw or b"", capture_output=True, timeout=300)
            texts[url] = out.stdout.decode("utf-8", "replace")
        date = nc_asked(texts[url], title)
        if not date:
            ctx.log("  esr-questions: {0}: its answer gives no date".format(qid))
            continue
        ctx.kept += 1
        if not ctx.dry_run:
            ctx.conn.execute("UPDATE esr_questions SET date=? WHERE question_id=? AND (date IS NULL OR date='')", (date, qid))
            ctx.conn.commit()


def redate(ctx):
    """The date of each question stored without one, from its own page, for the parliaments whose pages answer us:
    nothing else of the row is touched. Galicia's, Madrid's and Navarre's are known from their answers alone."""
    rows = ctx.conn.execute("SELECT question_id, url FROM esr_questions WHERE (date IS NULL OR date='') AND url IS NOT NULL "
                            "AND substr(question_id,1,3) IN ('ar:','as:','cm:') ORDER BY question_id").fetchall()
    sessions = {}
    for qid, url in rows:
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        ctx.listed += 1
        slug, date = qid.replace(":", "-").replace("/", "-"), None
        try:
            if qid.startswith("ar:"):
                rec = {"question_id": qid, "url": url}
                ar_detail(ctx)(rec)
                date = rec.get("date")
            elif qid.startswith("cm:"):
                date = parse_cm_item(ctx.client.get_text(url, FEED, slug))[2]
            else:
                leg = int(re.match(r"as:(\d+)", qid).group(1))
                if leg not in sessions:
                    sessions[leg] = as_session(ctx, leg)
                    sessions[leg][0]()
                date = parse_as_item(sessions[leg][1](url, slug))[2]
        except Exception as e:              # noqa: BLE001 - one odd address is that question's gap, not the run's end
            ctx.gap("{0}: {1}".format(qid, str(e)[:120]))
            continue
        if not date:
            ctx.log("  esr-questions: {0}: its page gives no date".format(qid))
            continue
        ctx.kept += 1
        if not ctx.dry_run:
            ctx.conn.execute("UPDATE esr_questions SET date=? WHERE question_id=? AND (date IS NULL OR date='')", (date, qid))
            ctx.conn.commit()


# The answer's day on a question's own page, for the parliaments whose pages give it (22 December 2026; Cantabria
# the 23rd). The lists
# these regions are read from carry no answer, so every question of theirs was stored unanswered. A written answer
# only: an oral question answered in its sitting has no such line, and keeps none.
ANSWER_DAY = {
    # trámites 'Fecha: 02/04/2025 Descripción: Contestación del Consejo de Gobierno a la Pregunta escrita'
    "an": re.compile(r"Fecha:\s*(\d\d/\d\d/\d{4})\s*Descripci.n:\s*(?:Publicaci.n de la )?Contestaci.n", re.I),
    # 'Publicación RESPUESTA 14/03/2025', 'Publicación contestación 09/09/2025'
    "ri": re.compile(r"Publicaci.n (?:de la )?(?:respuesta|contestaci.n)\s+(\d\d/\d\d/\d{4})", re.I),
    # '27/01/2023 Contestación de la Junta de Castilla y León a la pregunta'
    "cl": re.compile(r"(\d\d/\d\d/\d{4})\s+Contestaci.n de la Junta", re.I),
    # '21/03/2025 - 12:00 Contestación del Gobierno Registro de entrada nº 1109072'
    "cb": re.compile(r"(\d\d/\d\d/\d{4})\s*-\s*\d\d:\d\d\s+Contestaci.n del Gobierno", re.I),
}


def answer_day(region, page):
    """The ISO day of the first answer a question's page gives, or None."""
    m = ANSWER_DAY[region].search(_text(page))
    return _dmy(m.group(1)) if m else None


def answers(ctx, regions=tuple(ANSWER_DAY), before_days=21):
    """Each question of these regions stored with no answer, oldest first, from its own page: its answer's day is
    written and nothing else of the row is touched. One asked in the last three weeks is left for a later run."""
    cut = (datetime.date.fromisoformat(ctx.today) - datetime.timedelta(days=before_days)).isoformat()
    rows = ctx.conn.execute(
        "SELECT question_id, url FROM esr_questions WHERE answered IS NULL AND url IS NOT NULL AND date < ? AND "
        "substr(question_id, 1, instr(question_id, ':') - 1) IN (%s) ORDER BY date, question_id"
        % ",".join("?" * len(regions)), (cut,) + tuple(regions)).fetchall()
    for qid, url in rows:
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        ctx.listed += 1
        region = qid.split(":", 1)[0]
        try:
            day = answer_day(region, ctx.client.get_text(url, FEED, "answer-" + re.sub(r"[^A-Za-z0-9.-]+", "-", qid)))
        except FetchError as e:
            ctx.gap("{0} answer: {1}".format(qid, str(e)[:120]))
            continue
        if not day:
            continue
        ctx.kept += 1
        if not ctx.dry_run:
            ctx.conn.execute("UPDATE esr_questions SET answered=? WHERE question_id=? AND answered IS NULL", (day, qid))
            ctx.conn.commit()


def past(fn, **kw):
    def read(ctx):
        ctx.since = SINCE
        try:
            fn(ctx, **kw)
        finally:
            ctx.since = None
    return read


PAST = {"answers": answers, "dates": redate, "ga-dates": galicia_dates, "nc-dates": navarra_dates, "an-12": past(andalucia_months), "an-12-rest": past(andalucia_rest), "ar-11": past(aragon_past), "ri-10": past(la_rioja, leg=10),
        "cn-10": past(canarias, this_year=2023, leg=10, first_year=2022), "cn-10-oral": past(canarias_oral, leg=10),
        "ex-11": past(extremadura, leg=11), "ex-10": past(extremadura, leg=10), "cl-11": past(castilla_leon, leg=11),
        "cm-10": past(castilla_la_mancha, leg="10+.O+X", years=(2023, 2022)), "as-11": past(asturias, leg=11),
        "cb-10": past(cantabria, narrow="&field_legislatura_agora_target_id=87019", slug="cb-q-10-{0}-{1}"),
        "ct-14": past(catalonia, leg=13), "pv-12": past(pais_vasco, leg=12),
        # from the Wayback Machine's copies alone, each from the first bulletin of 2022 or a little before
        "ib-bopib-10": past(balears_bulletins, leg=10, first=134),
        "md-12": past(archived_bulletins, region="md", prefix=MD_BULLETINS.replace("_13_", "_12_"), slug="-12",
                      pattern=r"/BOAM_(12_\d{5})\.pdf$", read=md_summary_lines, parse=parse_md_bulletin, first="12_00026"),
        "nc-b-10": past(archived_bulletins, region="nc-b10", prefix=NC_BULLETINS, pattern=r"/B(202[23]\d{3})\.pdf$",
                        read=esr_chamber._pdf_lines, parse=parse_nc_bulletin_10),
        "ga-11": past(archived_bulletins, region="ga", prefix=GA_BULLETINS[:-1] + "1", slug="-11",
                      pattern=r"/B(11\d{4}(?:_\d+)?)\.pdf$", read=ga_first_pages, parse=parse_ga_bulletin,
                      first=GA_11_FIRST)}


def stalest_first(conn, keys):
    """The weekly's readers, the one read longest ago first (22 December 2026). Its 10-minute budget reaches about
    eight of the twenty-one lists, always the same eight in a fixed order, so Castilla-La Mancha, Asturias,
    Catalonia, Galicia and the rest were read only by backfills. Each list read to its end (or to its gap) is noted
    in esr_reads as 'q-<key>'; one never read comes first, in READERS' order."""
    try:
        seen = {s[2:]: d or "" for s, d in conn.execute(
            "SELECT source, last_seen FROM esr_reads WHERE source LIKE 'q-%'").fetchall()}
    except sqlite3.Error:
        seen = {}
    return sorted(keys, key=lambda k: seen.get(k, ""))


def note_read(conn, key, today, gaps):
    """Note that one reader's list was read to its end (or to its gap) today."""
    conn.execute("INSERT INTO esr_reads (source, last_seen, last_day, items, status) VALUES (?,?,NULL,NULL,?) "
                 "ON CONFLICT(source) DO UPDATE SET last_seen=excluded.last_seen, status=excluded.status",
                 ("q-" + key, today, "ok" if not gaps else "gap"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir")
    ap.add_argument("--only", help="comma-separated regions: " + ",".join(list(READERS) + list(PAST)))
    ap.add_argument("--pages", type=int, default=PAGES, help="list pages per type per run")
    ap.add_argument("--max-items", type=int, default=MAX_ITEMS, help="item pages per region per run")
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--ct-from", default="", help="Catalonia: only these types, from this page: 314:120,310")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = es_regions_store.ensure_schema(db.init_db(db.connect(args.db)))
    ctx = Ctx(conn, esr_chamber.make_client(args.raw_dir), esr_chamber.taxonomies(),
              datetime.date.today().isoformat(), drain.Budget(args.budget_seconds), args.pages,
              args.max_items, dry_run=args.dry_run)
    ctx.ct_from = ct_parts(args.ct_from)
    only = args.only.split(",") if args.only else list(READERS)
    order = [(k, READERS[k]) for k in stalest_first(conn, list(READERS))] + list(PAST.items())
    for region, fn in order:
        if region not in only:
            continue
        if ctx.budget.exhausted():
            ctx.left += 1
            continue
        left, gaps = ctx.left, ctx.gaps
        try:
            fn(ctx)
        except Exception as e:                       # noqa: BLE001
            ctx.gap("{0} failed: {1}: {2}".format(region, type(e).__name__, str(e)[:160]))
        if region in READERS and ctx.left == left and not ctx.budget.exhausted() and not args.dry_run:
            note_read(conn, region, ctx.today, ctx.gaps - gaps)
        conn.commit()
    conn.close()
    print("esr-questions: {listed} listed, {kept} on our ground, {items} item page(s) asked; {gaps} gap(s); "
          "{left} left{dry}".format(dry=" (dry run)" if args.dry_run else "",
                                   **{k: v for k, v in vars(ctx).items() if not k.startswith("_")}))
    if ctx.gaps or ctx.left:
        return 3 if ctx.listed else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
