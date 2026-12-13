#!/usr/bin/env python3
"""Italy's regional councils (IT3, 12 October 2026): bills and motions of the
councils with a usable source, into it_reg_acts (src/it_store.py).

    python3 tools/it_regions.py                      # every council below
    python3 tools/it_regions.py --region lom tn      # some of them
    python3 tools/it_regions.py --reclassify         # offline, after a taxonomy change
    python3 tools/it_regions.py --dry-run            # one read per council, store nothing

Scoped, live-probed, in docs/italy-regions-scope.md. Eight councils are read;
the other twelve are listed there with the reason (geo-blocked or timing
out from the UK, a robots.txt that refuses every agent, an Akamai refusal,
search forms only).

  lom  Lombardia. The council's own open data on dati.lombardia.it (Socrata),
       "CRL - Elenco PDL" (8muw-8v6p): every act of the legislature with its
       stage dates (presented, assigned, committee vote, Aula vote, law).
       One SODA query for the current legislature, re-read whole each run.
       Kept: Pdl (regional bills), Plp (bills proposed to Parliament), Pda
       (administrative acts) and Inp (popular initiatives and petitions);
       reports, opinions and appointments are not on our ground.
  tn   Provincia autonoma di Trento (its council is a regional legislature in
       all but name). Open-data XML at /open_data/ (robots.txt disallows
       /opendata/, not this path): disegni di legge, mozioni, ordini del
       giorno and petizioni of the legislature, each file re-read whole.
       Keyed on the council's document id (at_id), because a motion is
       published before it has a number.
  cam  Campania. The council's list of proposte e disegni di legge
       (/leggi-progetti/proposte), newest first, read page by page until the
       legislature changes. No status is published in the list.
  mar  Marche. The council's index of PdL of the legislature
       (iter_degli_atti/pdl/index9.php), ten a page with the outcome
       ("Esito") where there is one.
  laz  Lazio (28 October 2026). The council's "Atti consiliari" app,
       atticrl.regione.lazio.it, a public JSON API (/api/public/): the
       legislature in course, then its proposte di legge and di
       deliberazione, mozioni, risoluzioni, ordini del giorno and ordini del
       giorno collegati, each list paged to its own /count. Status is the
       council's "In corso" / "Concluso" with the outcome; dated by the
       outcome, withdrawal or law. No per-act page: the link is the act's PDF
       where there is one, else the council's list.
  tos  Toscana (28 October 2026). Iter legis,
       iterlegis.consiglio.regione.toscana.it, a public JSON API: proposte di
       legge, mozioni, proposte di risoluzione and ordini del giorno of the
       legislature, each type paged until a short page. The current state is
       dated (statoCorrente). The records carry proponents' contact details
       and tax codes: they are never stored or archived; the raw archive
       holds a slimmed copy (tos_slim) with names, group and role only.
  abr  Abruzzo (10 December 2026). The council's "Progetti di legge" app,
       iter.crabruzzo.it/crabiterfo (answers the UK; only the council's main
       site needs the Italian route): its "Ricerca per Legislatura - Anno"
       asked by GET for each half-year of the legislature (number, title,
       proponents), 25 a page; the next page lives in the server's session,
       so the run keeps cookies (nothing between runs). The detail page of
       the newest ABR_DETAILS bills dates them and names the committee in
       charge; an older bill keeps the date and committee stored when it
       was new. No status: the detail lists committee steps only.
  sar  Sardegna (10 December 2026). www.consregsardegna.it is WordPress; its
       public REST API (/wp-json/, allowed by robots.txt) gives the acts of
       the XVII legislature by category, 100 a page: bills (regional,
       statutory, to Parliament, popular), motions, the orders of the day
       the council approved and committee resolutions. 'presented' is the
       day the council published the act. A bill's page carries its 'iter'
       (assigned, approved, the law it became), a motion's its outcome in
       the chamber, each dated. Some 2024
       posts carry an injected third-party script: it is stripped and never
       run.
  pie  Piemonte (11 December 2026). Arianna, the council's public database
       (arianna.cr.piemonte.it): the bills of the XII legislature by year,
       fifty a page, with the number, date, title, present stage and the law
       a bill became; seven requests. The stage carries no date. Its network
       drops connections made close together, so requests are eight seconds
       apart, and a page that never answers leaves the older bills for the
       next run. Motions live only in the council's script-driven document
       search, which did not answer.
  pug  Puglia (11 December 2026). GIAC, the council's public acts system
       (giac.consiglio.puglia.it): bills and motions, fifteen a page, one
       walk per stage ("In itinere", "Esaminabile", "Concluso": the filter
       is the only place a list says it). A long title is cut short in the
       list. Only an act's own page is dated, so the fifteen newest bills'
       pages are read; an older act is stored without a date.
  bas  Basilicata (11 December 2026). The council's acts database
       (atticonsiglio.consiglio.basilicata.it), one ASP.NET form: pressing a
       type's link with "Tutti" results lists every bill or motion of the
       legislature, with number, day received, title and stage. The list
       cuts a title at some 100 characters, so the ten newest of each type
       are opened for the whole one, which store_all then keeps. An act has
       no address of its own: the link is the database's.
  fvg  Friuli Venezia Giulia (11 December 2026). The council's search forms
       (www.consiglio.regione.fvg.it/pagineinterne/Portale/): one search
       lists every bill of the legislature with its whole title, one per
       stage says which are where, and one per outcome lists the motions
       (dated, titles cut at some 100 characters). The eight newest bills
       are opened for their date, committee and own address.

  emr  Emilia-Romagna (11 December 2026). Demetra, the council's database
       (demetra.regione.emilia-romagna.it/al/): its search of "oggetti",
       twenty a page, narrowed to bills and resolutions. Each row has the
       number, type, full title, date, signatories and stage.

  vda  Valle d'Aosta (11 December 2026). The council's acts database at
       wdd.consiglio.vda.it, which answers the UK although
       www.consiglio.vda.it does not: every bill, motion and resolution of
       the legislature, dated, with its stage. The eight newest bills are
       opened for their own address and, once law, their number.

  sic  Sicilia (13 December 2026). The Assembly's bill search is stopped on
       its side, but each bill keeps a page of its own in "eDemocracy"
       (dati.ars.sicilia.it/edem/ddl.jsp?idCed=N), numbered in order of
       arrival: title, stage with its date, signatories and the history of
       its texts. A run walks up from the newest bill it holds until
       SIC_MISSES numbers in a row have no page, then re-reads SIC_REREAD
       bills not yet concluded, those on our ground first. The first read
       (some 1,290 numbers) is by hand: --region sic --budget-seconds 5400.
       Bills only: motions are in the stopped search.

CLASSIFICATION as the national collector does it (tools/it_rollcalls.py):
config/taxonomy-it.yaml for "it" on the title (plus Trento's subject heading
and Campania's categories), and config/watchlist-it.yaml's `regional`
section BY KEY. Nothing is hand-classified.

STATUS. Lombardia dates every stage, so its status_date is the source's. The
others print only the current status: a run that sees a stored act's status
change stamps the day it saw it (status_seen = 1), and the first sighting of
an act is never a change, so the first run does not report every act as a
stage move.

Exit 0, or 3 when it stored what it could and recorded gaps (the gaps table
and [gap] lines): jobs/it-weekly.sh treats its failure as a [gap] line and
never as the run's.

ROBOTS.TXT AT RUN TIME (12 October 2026): every request goes through
src/robots_guard.GuardedClient, which reads each host's robots.txt once per
run, before the first request, with src/prov_fetch's reader. A disallowed
URL, or a host whose robots.txt answers 5xx or not at all, is a [gap] line
and a gaps row, never fetched and never fatal; a 4xx robots.txt means no
rules; a Crawl-delay raises that host's interval.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import http.cookiejar
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, filter as filt, it_store, rotation  # noqa: E402
from src.regional_agenda import iso as iso_named  # noqa: E402
from src.http import FetchError, HttpClient, _single_attempts, tls_context  # noqa: E402
from src.robots_guard import GuardedClient  # noqa: E402

FEED = "it-regions"
TAXONOMY_IT = os.path.join(ROOT, "config", "taxonomy-it.yaml")
TAXONOMY_COUNTRY = "it"
BUDGET_S = 300

REGIONS = {
    "lom": "Lombardia",
    "tn": "Provincia autonoma di Trento",
    "cam": "Campania",
    "mar": "Marche",
    "laz": "Lazio",
    "tos": "Toscana",
    "abr": "Abruzzo",
    "sar": "Sardegna",
    "pie": "Piemonte",
    "pug": "Puglia",
    "bas": "Basilicata",
    "fvg": "Friuli Venezia Giulia",
    "emr": "Emilia-Romagna",
    "vda": "Valle d'Aosta",
    "sic": "Sicilia",
}
ORDER = ("lom", "laz", "cam", "pie", "pug", "tos", "sar", "mar", "abr", "emr", "fvg", "bas", "vda", "sic", "tn")

# --- Lombardia ---------------------------------------------------------------
LOM_LEGISLATURE = "XII"
LOM_SODA = "https://www.dati.lombardia.it/resource/8muw-8v6p.json"
LOM_KINDS = {"Pdl": "Progetto di legge", "Plp": "Proposta di legge al Parlamento",
             "Pda": "Proposta di atto amministrativo",
             "Inp": "Atto di iniziativa popolare"}
LOM_LIMIT = 5000

# --- Piemonte ----------------------------------------------------------------
PIE_LEGISLATURE, PIE_LEG = "XII", 12
PIE_HOST = "https://arianna.cr.piemonte.it"
PIE_INDEX = PIE_HOST + "/iterlegfo/indiceCronoProgetti.do?numLegislatura={0}".format(PIE_LEG)
PIE_ITER = PIE_HOST + "/iterlegfo/datiiter.do?numProgettoDiLegge={0}&numLegislatura=" + str(PIE_LEG)
PIE_MAX_PAGES = 15
PIE_TIMEOUT = 25.0      # its network drops connections; a dropped one never answers
PIE_INTERVAL = 8.0

# --- Trento ------------------------------------------------------------------
TN_BASE = "https://www.consiglio.provincia.tn.it/open_data/{0}_opendata.xml"
TN_KINDS = ("DDL", "MOZ", "ODG", "PET")

# --- Campania ----------------------------------------------------------------
CAM_LIST = "https://www.cr.campania.it/leggi-progetti/proposte"
CAM_LEGISLATURE = "XII"
CAM_MAX_PAGES = 15

# --- Marche ------------------------------------------------------------------
MAR_LEGISLATURE = "XII"
MAR_LIST = ("https://www.consiglio.marche.it/banche_dati_e_documentazione/iter_degli_atti/"
            "pdl/index9.php")
MAR_PAGE = 10
MAR_MAX_PAGES = 20

# --- Lazio -------------------------------------------------------------------
LAZ_HOST = "https://atticrl.regione.lazio.it"
LAZ_API = LAZ_HOST + "/api/public/"
LAZ_CURRENT = LAZ_API + "legislaturas/incorso"
# endpoint -> (kind, label, the app's list route). propostedilegge holds two
# kinds, told apart by tipoAtto.id: 1 proposta di legge, 2 di deliberazione.
LAZ_LISTS = (("propostedilegge", None, None, "propostedilegge"),
             ("mozionis", "MOZ", "Mozione", "mozioni"),
             ("risoluzionis", "RIS", "Risoluzione", "risoluzioni"),
             ("odgs", "ODG", "Ordine del giorno", "ordinidelgiorno"),
             ("odg-grs", "ODGGR", "Ordine del giorno collegato", "ordinidelgiornogr"))
LAZ_PROPOSTE = {1: ("PL", "Proposta di legge regionale"),
                2: ("PDC", "Proposta di deliberazione consiliare")}
LAZ_PAGE = 100           # honoured (probed 28 October 2026)
LAZ_MAX_PAGES = 20
JSON_ACCEPT = {"Accept": "application/json"}

# --- Toscana -----------------------------------------------------------------
TOS_HOST = "https://iterlegis.consiglio.regione.toscana.it"
TOS_LIST = TOS_HOST + "/api/public/attos"
# The app's own route (AngularJS 1.5, so "#/", no "!"): ui-router state
# atto-view, url /atto/{id}, public.
TOS_ACT = TOS_HOST + "/#/atto/{0}"
TOS_LEGISLATURE = 12
# type -> label when the title does not open with its own ('Mozione n. 243 - ...').
TOS_KINDS = {"PDL": "Proposta di legge", "PDLS": "Proposta di legge statutaria",
             "PDLP": "Proposta di legge", "MOZIONE": "Mozione",
             "PDRIS": "Proposta di risoluzione", "ODG": "Ordine del giorno",
             "PDD": "Proposta di deliberazione"}
TOS_PAGE = 100           # honoured (probed 28 October 2026)
TOS_MAX_PAGES = 20


# Abruzzo (10 December 2026): the council's bill app; the legislature's id
# in the app's own list (12 = XII, from 27 March 2024) and its first half-year.
ABR_ITER = "https://iter.crabruzzo.it/crabiterfo/"
ABR_SEARCH = (ABR_ITER + "showRicerca.do?criterioRicercaLegislatura.idLegislatura={0}"
              "&criterioRicercaLegislatura.anno={1}&criterioRicercaLegislatura.semestre={2}"
              "&action%3AricercaPerLegislatura=Cerca")
ABR_NEXT = ABR_ITER + "continuaRicerca.do?criterioRicerca.pageNumber={0}"
ABR_DETAIL = ABR_ITER + "mostraDettaglio.do?idAtto={0}"
ABR_LEGISLATURE, ABR_LEG_ID, ABR_FIRST = "XII", 12, (2024, 1)
ABR_MAX_PAGES = 8
ABR_DETAILS = 15
ABR_JUMP = 20

# Sardegna (10 December 2026): the WordPress categories of the XVII
# legislature (/wp-json/wp/v2/categories) -> (kind, label).
SAR_LEGISLATURE = "XVII"
SAR_API = "https://www.consregsardegna.it/wp-json/wp/v2/posts"
SAR_KINDS = {1253: ("PDL", "Proposta di legge"),
             1254: ("PDLS", "Proposta di legge statutaria"),
             1255: ("PLIP", "Proposta di legge di iniziativa popolare"),
             1256: ("PLN", "Proposta di legge nazionale"),
             1271: ("MOZ", "Mozione"),
             1267: ("ODG", "Ordine del giorno"),
             1266: ("RIS", "Risoluzione")}
SAR_PAGE = 100           # WordPress's most
SAR_MAX_PAGES = 12


# Puglia (11 December 2026): GIAC, the council's acts system, opening on the
# legislature in progress. Each list is read once per "stato", the only place
# it shows one.
PUG_LEGISLATURE = "XII"
PUG_HOST = "https://giac.consiglio.puglia.it"
PUG_LISTS = (("progetti-legge", "pdl", (1, 2, 3)), ("mozioni", "moz", (1, 2, 3)))
PUG_STATES = {1: "In itinere", 2: "Esaminabile", 3: "Concluso"}
PUG_MAX_PAGES = 30
PUG_DETAILS = 15         # newest bills whose own page is read for their date
PUG_INTERVAL = 1.5


# Basilicata (11 December 2026): the council's acts database, one ASP.NET
# form. button -> (the key's kind, kind, label).
BAS_LEGISLATURE, BAS_YEARS = "XII", "2024 - 2029"
BAS_HOST = "atticonsiglio.consiglio.basilicata.it"
BAS_URL = "https://" + BAS_HOST + "/AD_Elenco_Atti_Segreteria_Commissioni"
BAS_FIELD = "ctl00$MainContent$"
BAS_TYPES = (("PdL - PROPOSTA DI LEGGE", "pdl", "PDL", "Proposta di legge"),
             ("DdL - DISEGNO DI LEGGE", "ddl", "DDL", "Disegno di legge"),
             ("MO - MOZIONE", "moz", "MOZ", "Mozione"))
# The council's own words for where an act is (C.C.P.: a standing committee).
BAS_STATES = {"TRASMESSO A C.C.P.": "Trasmesso alla commissione",
              "IN ATTESA TRASMISSIONE C.C.P.": "In attesa di trasmissione alla commissione",
              "IN ATTESA IMMISSIONE O.D.G.": "In attesa di iscrizione all'ordine del giorno",
              "TRASMESSO/A": "Trasmesso",
              "FINE ATTO": "Concluso (fine atto)"}
BAS_DETAILS = 10         # newest acts of each type opened for their full title
BAS_INTERVAL = 1.5


# Friuli Venezia Giulia (11 December 2026): the council's two search forms.
# A bill's stage is only what the search can be asked for, so each stage is
# asked for; one no stage claims is kept without one.
FVG_LEGISLATURE = "XIII"
FVG_HOST = "www.consiglio.regione.fvg.it"
FVG_BASE = "https://" + FVG_HOST + "/pagineinterne/Portale/"
FVG_BILLS = FVG_BASE + "IterLeggi/IterLeggiRicerca.aspx"
FVG_LIST = FVG_BASE + "IterLeggi/IterLeggiLista.aspx"
FVG_ACT = FVG_BASE + "IterLeggi/IterLeggiDettaglio.aspx?Leg=6&ID={0}"
FVG_MOTIONS = FVG_BASE + "Attivita/AttiIndirizzoRicerca.aspx"
FVG_FIELD = "ctl00$ContentPlaceHolder1$"
# The search's own stages; "concluso" only where the bill's road is over,
# which is how the rest of the monitor reads it.
FVG_STAGES = {31: "presentato, in attesa di assegnazione", 1: "assegnato alla Commissione",
              32: "in esame in Comitato ristretto", 9: "in esame in Commissione",
              3: "esaminato in Commissione, in attesa della relazione",
              43: "esaminato in Commissione, da iscrivere all'ordine del giorno",
              8: "depositata la relazione della Commissione",
              39: "iscritto all'ordine del giorno dell'Assemblea", 10: "in esame in Assemblea",
              26: "rinviato in Commissione", 16: "legge approvata, da promulgare",
              17: "legge approvata, in attesa di promulgazione",
              42: "progetto nazionale approvato, trasmesso alle Camere",
              2: "Concluso: assorbito in altro testo", 29: "Concluso: ritirato",
              36: "Concluso: respinto", 18: "Concluso: legge promulgata e pubblicata",
              24: "Concluso: progetto nazionale presentato alle Camere"}
FVG_OUTCOMES = {"A": "Presentata, in attesa di esame", "B": "Approvata",
                "C": "Conclusa: non approvata", "D": "Ritirata"}
FVG_DETAILS = 8          # newest bills opened for their date, committee and address
FVG_INTERVAL = 1.0


# Emilia-Romagna (11 December 2026). Types of "oggetto": a bill of members, of
# the Giunta, of the people, one for the national Parliament, a resolution.
# Orders of the day hang on a bill and are left.
EMR_LEGISLATURE = "XII"
EMR_HOST = "demetra.regione.emilia-romagna.it"
EMR_BASE = "https://" + EMR_HOST + "/al/"
EMR_START = EMR_BASE + "form/?urn=er:assemblealegislativa:areaoggetti"
EMR_TYPES = (12, 13, 14, 10, 24)
EMR_QUERY = " OR ".join('microtipo:"{0}"'.format(n) for n in EMR_TYPES)
EMR_FIRST = EMR_BASE + "hit-page?" + urllib.parse.urlencode({
    "id_wgt": "query_iter", "fsel": "(" + EMR_QUERY + ")",
    "fqry": "metaleg:12 AND (" + EMR_QUERY + ")", "src": 1, "src_f": 1})
EMR_NEXT = EMR_BASE + "hit-page?id_wgt=query_iter&hlist=next&src=1&src_f=1"
EMR_ACT = EMR_BASE + "articolo?urn=er:assemblealegislativa:iter:{0}-12"
EMR_PAGE = 20
EMR_INTERVAL = 1.0


# Valle d'Aosta (11 December 2026): an XPages form whose state is in the address
# (c: AN bills, AP political acts; s:T all; t: the type).
VDA_LEGISLATURE = "XVII"
VDA_HOST = "wdd.consiglio.vda.it"
VDA_SITE = "https://" + VDA_HOST
VDA_LIST = VDA_SITE + "/consiglio/ilaweb20.nsf/Atti.xsp/v:P/l:" + VDA_LEGISLATURE + "/c:{0}/s:T"
VDA_LISTS = ("AN", "AP/t:MZ", "AP/t:RS")
VDA_ALL = "view:_id1:_id74"                 # the list's "Mostra tutti"
VDA_ROW = "view:_id1:table1:actionlink1"    # a row's title
VDA_DETAILS = 8
VDA_INTERVAL = 1.0


# --- small helpers -------------------------------------------------------------

def text(s):
    """Tags dropped, entities decoded, whitespace folded."""
    s = re.sub(r"<br\s*/?>", " ", s or "", flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def unquote_title(s):
    """Lombardia wraps every title in quotes, straight or curly."""
    s = (s or "").strip()
    s = re.sub(r'^[\s"“”«]+', "", s)
    s = re.sub(r'[\s"“”»]+\.?$', "", s)
    return s.strip()


def iso(s):
    """'2026-10-02T00:00:00.000', '2026-10-02' or '08/10/2026' -> '2026-10-02'."""
    s = (s or "").strip()
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", s)
    if m:
        return "-".join(m.groups())
    m = re.match(r"(\d\d)/(\d\d)/(\d{4})", s)
    if m:
        return "{2}-{1}-{0}".format(*m.groups())
    return None


def roman(n):
    """12 -> 'XII'."""
    out, n = "", int(n)
    for value, sym in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out, n = out + sym, n - value
    return out


def first_and_others(names):
    """['A', 'B', 'C'] -> 'A and 2 other(s)'."""
    names = [x for x in names if x]
    if not names:
        return None
    return names[0] if len(names) == 1 else "{0} and {1} other(s)".format(names[0], len(names) - 1)


def _name(signatory):
    """Lombardia's '-704-Nicola DI MARCO' -> 'Nicola DI MARCO'."""
    return re.sub(r"^-\d+-", "", (signatory or "").strip())


# --- parsers (pure: text in, acts out) -----------------------------------------

def lom_url(leg=LOM_LEGISLATURE):
    where = "legislatura='{0}' AND tipo_atto in({1})".format(
        leg, ",".join("'{0}'".format(k) for k in LOM_KINDS))
    return LOM_SODA + "?" + urllib.parse.urlencode(
        {"$where": where, "$limit": LOM_LIMIT, "$order": "id_atto"})


def parse_lombardia(rows):
    """Acts from the SODA rows (a list of dicts)."""
    out = []
    for r in rows:
        kind = r.get("tipo_atto")
        if kind not in LOM_KINDS or not r.get("id_atto"):
            continue
        leg = r.get("legislatura") or LOM_LEGISLATURE
        stages = [("presented", iso(r.get("data_presentazione")), None),
                  ("assigned", iso(r.get("data_assegnazione_referente")), None),
                  ("committee", iso(r.get("data_votazione_com_commissione_referente_o_redigente_o_deliberante")),
                   r.get("esito_votazione_com_referente_o_redigente_o_deliberante")),
                  ("aula", iso(r.get("data_votazione_aula")), r.get("esito_votazione_aula")),
                  ("law", iso(r.get("data_lr")), None)]
        dated = [d for _, d, _ in stages if d]
        status = r.get("stato") or None
        bits = [status] if status else []
        if r.get("esito_votazione_aula"):
            bits.append("Aula: {0}".format(r["esito_votazione_aula"].lower()))
        elif r.get("esito_votazione_com_referente_o_redigente_o_deliberante"):
            bits.append("commissione: {0}".format(
                r["esito_votazione_com_referente_o_redigente_o_deliberante"].lower()))
        if r.get("tipo_chiusura"):
            bits.append(r["tipo_chiusura"].lower())
        law = None
        if r.get("n_lr") and r.get("data_lr"):
            law = "l.r. {0}/{1}".format(str(r["n_lr"]).split(".")[0], iso(r["data_lr"])[:4])
        first = _name(r.get("primo_firmatario"))
        signers = [_name(x) for x in (r.get("firmatari") or "").split(";") if x.strip()]
        initiative = first or None
        if first and len(signers) > 1:
            initiative = "{0} and {1} other(s)".format(first, len(signers) - 1)
        elif not first and r.get("tipo_iniziativa"):
            initiative = re.sub(r"^\d+_", "", r["tipo_iniziativa"]).capitalize()
        out.append({
            "key": "lom/{0}/{1}".format(leg, r["id_atto"].rsplit("-", 1)[0]),
            "region": "lom", "kind": kind, "legislature": leg, "number": r.get("n_atto"),
            "label": "{0} n. {1}/{2}".format(LOM_KINDS[kind], r.get("n_atto"), leg),
            "title": unquote_title(r.get("oggetto")), "presented": iso(r.get("data_presentazione")),
            "status": "; ".join(bits) or None, "status_date": max(dated) if dated else None,
            "initiative": initiative,
            "committee": r.get("com_referente_co_referente_redigente_o_deliberante") or None,
            "law": law, "subject": None, "url": r.get("link_atto_bancadati") or None})
    return out


def _tn_text(el, tag):
    got = el.find(tag)
    return re.sub(r"\s+", " ", got.text or "").strip() if got is not None and got.text else ""


def parse_trento(raw, kind=None):
    """Acts from one of Trento's open-data XML files (bytes or str)."""
    if isinstance(raw, str):
        raw = raw.encode("iso-8859-1", "replace")
    root = ET.fromstring(raw)
    out = []
    for a in root.findall("atto"):
        k = _tn_text(a, "tipo_atto") or kind
        url = _tn_text(a, "url")
        m = re.search(r"at_id=(\d+)", url)
        if not m:
            continue
        leg = _tn_text(a, "legislatura") or "XVII"
        status = re.sub(r"^\(stato\)\s*", "", _tn_text(a, "stato_corrente")) or None
        esito = _tn_text(a, "esito")
        if esito and status and esito.lower() not in status.lower():
            status = "{0}; {1}".format(status, esito)
        mat = a.find("materia_principale")
        subject = _tn_text(mat, "voce") if mat is not None else ""
        ddl = a.find("disegno_di_legge")
        title = _tn_text(a, "oggetto")
        if ddl is not None and _tn_text(ddl, "rappresentazione"):
            subject = "{0}; on {1}".format(subject, _tn_text(ddl, "rappresentazione")).strip("; ")
        out.append({
            "key": "tn/{0}/at{1}".format(leg, m.group(1)), "region": "tn", "kind": k,
            "legislature": leg, "number": _tn_text(a, "numero_atto") or None,
            "label": _tn_text(a, "rappresentazione") or k, "title": title,
            "presented": iso(_tn_text(a, "data_presentazione")), "status": status,
            "status_date": None, "initiative": _tn_text(a, "primo_firmatario") or None,
            "committee": _tn_text(a, "commissione_competente") or None, "law": None,
            "subject": subject or None, "url": url})
    return out


_CAM_FIELD = re.compile(r'views-label-(value(?:-\d)?)">[^<]*</strong>\s*<span class="field-content">(.*?)</span>',
                        re.S)


def parse_campania(page):
    """Acts from one page of Campania's list."""
    out = []
    for li in re.findall(r'<li class="views-row.*?</li>', page, re.S):
        f = {k: text(v) for k, v in _CAM_FIELD.findall(li)}
        link = re.search(r'href="(/leggi-progetti/proposte/dettaglio-documento\?id=(\d+))"', li)
        if not link:
            continue
        leg = f.get("value-5") or None
        number = f.get("value") or None
        signers = ", ".join(x.strip() for x in (f.get("value-3") or "").split(",") if x.strip())
        out.append({
            "key": "cam/{0}/{1}".format(leg or "?", link.group(2)), "region": "cam",
            "kind": "PDL", "legislature": leg, "number": number,
            "label": "Proposta di legge n. {0}/{1}".format(number, leg) if number else "Proposta di legge",
            "title": f.get("value-2") or "", "presented": iso(f.get("value-1")),
            "status": None, "status_date": None, "initiative": signers or None,
            "committee": None, "law": None, "subject": f.get("value-6") or None,
            "url": "https://www.cr.campania.it" + html.unescape(link.group(1))})
    return out


def parse_marche(page, leg=MAR_LEGISLATURE):
    """Acts from one page of the Marche council's PdL index."""
    out = []
    for row in re.findall(r"<tr class='altrow\d'>(.*?)</tr>", page, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 4:
            continue
        link = re.search(r'href="(scheda9\.php\?id=(\d+))"', cells[2])
        # '72/26 del 08/10/2026'; a statutory bill reads '65/26 PDLS del ...'.
        m = re.match(r"(\d+)/(\d\d)\s*([A-Z]*)\s*del\s*(\d\d/\d\d/\d{4})", text(cells[0]))
        if not link or not m:
            continue
        status = text(cells[3]) or None
        # An enacted bill's outcome links its law: 'Legge n. 6 del 22/06/2026'.
        law = re.search(r"Legge n\. (\d+) del \d\d/\d\d/(\d{4})", status or "")
        statutory = m.group(3) == "PDLS"
        out.append({
            "key": "mar/{0}/pdl-{1}".format(leg, m.group(1)), "region": "mar",
            "kind": m.group(3) or "PDL", "legislature": leg, "number": m.group(1),
            "label": "Proposta di legge {0}n. {1}/{2}".format(
                "statutaria " if statutory else "", m.group(1), leg),
            "title": text(cells[2]), "presented": iso(m.group(4)), "status": status,
            "status_date": None, "initiative": text(cells[1]) or None, "committee": None,
            "law": "l.r. {0}/{1}".format(*law.groups()) if law else None, "subject": None,
            "url": MAR_LIST.rsplit("/", 1)[0] + "/" + link.group(1)})
    return out


def abr_halves(today, first=ABR_FIRST):
    """(year, half) from the legislature's first half-year to today's."""
    t = datetime.date.fromisoformat(today)
    y, h, out = first[0], first[1], []
    while (y, h) <= (t.year, 1 if t.month <= 6 else 2):
        out.append((y, h))
        y, h = (y, 2) if h == 1 else (y + 1, 1)
    return out


def parse_abruzzo(page, year, leg=ABR_LEGISLATURE):
    """Bills from one page of the Abruzzo bill app's results (number, title,
    proponents); the search's year is the bill's ('Progetto di legge n.
    173/2026', as the council's convocations cite it)."""
    out = []
    for row in re.findall(r"<tr[^>]*>\s*<td>(.*?)</tr>", page or "", re.S):
        cells = re.findall(r"(?:^|<td>)(.*?)</td>", row, re.S)
        link = re.search(r'href="mostraDettaglio\.do\?idAtto=(\d+)"', row)
        num = re.match(r"\s*(\d+)\s*$", text(cells[0])) if cells else None
        if not link or not num or len(cells) < 3:
            continue
        n = num.group(1)
        out.append({
            "key": "abr/{0}/pdl-{1}".format(leg, n), "region": "abr", "kind": "PDL",
            "legislature": leg, "number": n,
            "label": "Progetto di legge n. {0}/{1}".format(n, year),
            "title": text(cells[1])[:800], "presented": None, "status": None,
            "status_date": None, "initiative": text(cells[2]) or None, "committee": None,
            "law": None, "subject": None, "url": ABR_DETAIL.format(link.group(1))})
    return out


def abr_this_legislature(acts):
    """The rows of the legislature's first half-year that are its own: the
    app's search for that half-year also lists the previous legislature's
    last bills of the same months (XI's 389 to 398, February 2024, next to
    XII's 1 to 15). A new legislature numbers from 1, so the run of numbers
    from the smallest is kept and everything after a jump of more than
    ABR_JUMP is dropped."""
    keep, last = [], None
    for a in sorted(acts, key=lambda a: int(a["number"])):
        n = int(a["number"])
        if last is not None and n - last > ABR_JUMP:
            break
        keep.append(a)
        last = n
    return keep


def abr_next_page(page):
    """The number of the results' next page, or None."""
    m = re.search(r'class="nextPage"><a[^>]*href="continuaRicerca\.do\?criterioRicerca\.pageNumber=(\d+)"',
                  page or "")
    return int(m.group(1)) if m else None


def parse_abruzzo_detail(page):
    """(presented, committee) from a bill's detail page: 'Progetto di Legge
    numero: 144 del 09/07/26', and the committee 'Merito' in the assignment
    table."""
    t = page or ""
    m = re.search(r"numero:\s*\d+\s+del\s+(\d\d)/(\d\d)/(\d{2,4})", text(t))
    presented = None
    if m:
        y = m.group(3) if len(m.group(3)) == 4 else "20" + m.group(3)
        presented = "{0}-{1}-{2}".format(y, m.group(2), m.group(1))
    committee = None
    for row in re.findall(r"<tr>(.*?)</tr>", t, re.S):
        cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) >= 2 and cells[1] == "Merito":
            committee = re.sub(r"^[IVXL]+\s*-\s*", "", cells[0]) or None
            break
    return presented, committee


def sar_url(page):
    return "{0}?categories={1}&per_page={2}&page={3}&_fields={4}".format(
        SAR_API, ",".join(str(c) for c in SAR_KINDS), SAR_PAGE, page,
        "id,date,link,title,excerpt,categories,content")


_SAR_SURNAME = r"(?:[A-ZÀÈÉÌÒÙ][A-ZÀÈÉÌÒÙ'’]+(?: [A-ZÀÈÉÌÒÙ'’]{2,})*(?: [A-Z][a-zàèéìòù]+)?(?: \(promotore\))?)"
_SAR_HEAD = re.compile(r"^(?:MOZIONE |COMITATO PROMOTORE )?({0}(?:\s*[–-]\s*{0})*)\s*(?:[–,-]\s*|\s)(\S.{{20,}})$".format(
    _SAR_SURNAME))
_SAR_DAY = r"(\d{1,2})[°º]?\s*(?:/\s*(\d{1,2})\s*/|\s([a-z]+)\s)\s*(\d{4})"


def _sar_day(m, at):
    """ISO of a _SAR_DAY match whose groups start at `at`."""
    return iso_named(m.group(at), m.group(at + 1) or m.group(at + 2), m.group(at + 3))


def sar_status(body, kind):
    """(status, its date, committee, law) of an act's page."""
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body or "", flags=re.S | re.I)
    t = text(re.sub(r"</(?:p|li|h\d|div)>", " . ", t))
    committee = law = None
    if kind == "MOZ":                                   # 'Mozione n. 132 ( Approvata in Aula il 01/12/2026)'
        m = re.search(r"Mozione n\. \d+[ .]*\(([^)]{5,200})\)", t)
        hits = re.findall(r"((?:Approvat|Respint|Discuss|Ritirat|Decadut)[ao])(?: in Aula)? (?:il |l.)" + _SAR_DAY,
                          m.group(1), re.I) if m else []
        if not hits:
            return (None, None, None, None)
        hit = next((h for h in hits if h[0].lower().startswith(("approvata", "respinta"))), hits[0])
        return (hit[0].capitalize() + " in Aula", iso_named(hit[1], hit[2] or hit[3], hit[4]), None, None)
    m = re.search(r"assegnat[ao] alla (.{3,160}?)\s(?:il |l.)?" + _SAR_DAY, t, re.I)
    found = None
    if m:
        committee = re.sub(r"\s+permanente\b", "", m.group(1)).strip()
        committee = re.sub(r"\s+ed? alla\s+", " e ", committee)
        found = ("Assegnata alla " + committee, _sar_day(m, 2))
    if kind == "ODG":
        m = re.search(r"approvato dal Consiglio regionale nella seduta[^.]{0,40}? del(?:l.)?\s*" + _SAR_DAY, t, re.I)
        return ("Approvato dal Consiglio regionale" if m else None, _sar_day(m, 1) if m else None, None, None)
    if kind == "RIS":
        m = re.search(r"(Approvata dalla .{3,80}?)\s(?:il |l.)" + _SAR_DAY, t, re.I)
        return (m.group(1), _sar_day(m, 2), None, None) if m else (None, None, None, None)
    m = re.search(r"Approvat[ao] in Aula (?:il |l.)" + _SAR_DAY, t, re.I)
    if m:
        found = ("Approvata in Aula", _sar_day(m, 1))
    m = re.search(r"Diventat[ao] legge regionale\s*" + _SAR_DAY + r"(?:[,.]?\s*n\.\s*(\d+))?", t, re.I)
    if m:
        if m.group(5):
            law = "l.r. {0}/{1}".format(m.group(5), m.group(4))
        found = ("Approvata: diventata legge regionale" + (" n. {0}/{1}".format(m.group(5), m.group(4)) if law else ""),
                 _sar_day(m, 1))
    return (found[0] if found else None, found[1] if found else None, committee, law)


def parse_sardegna(rows):
    """Acts from one page of Sardegna's posts."""
    out = []
    for r in rows:
        cat = next((c for c in r.get("categories") or [] if c in SAR_KINDS), None)
        head = text((r.get("title") or {}).get("rendered"))
        num = re.search(r"\bn\.?\s*(\d+)", head, re.I)
        if cat is None or not num:
            continue
        kind, label = SAR_KINDS[cat]
        if head.upper().startswith("DISEGNO DI LEGGE"):
            kind, label = "DDL", "Disegno di legge"
        n = num.group(1)
        part = re.search(r"\bparte\s+([IVX]+)\b", head)  # 'DISEGNO DI LEGGE N. 208 - parte II'
        body = (r.get("content") or {}).get("rendered")
        summary = text((r.get("excerpt") or {}).get("rendered"))
        m = _SAR_HEAD.match(summary)
        names = [x.strip() for x in re.split(r"\s*[–]\s*|\s*-\s*", m.group(1))] if m else []
        title = m.group(2) if m else re.sub(r"^N\. \d+ – ", "", summary)
        if cat == 1255 and not m and " – " in title:
            by, title = title.split(" – ", 1)
            names = [by]
        names = ["Giunta regionale" if x == "GIUNTA REGIONALE" else x for x in names]
        status, dated, committee, law = sar_status(body, kind) if body else (None, None, None, None)
        if summary.strip(" .").upper() == "RITIRATA":
            status = "Ritirata"
        # A DDL and a PDL share one run of numbers, so one key prefix.
        prefix = {"DDL": "pdl"}.get(kind, kind.lower())
        out.append({
            "key": "sar/{0}/{1}-{2}{3}".format(SAR_LEGISLATURE, prefix, n, "-" + part.group(1).lower() if part else ""),
            "region": "sar", "kind": kind, "legislature": SAR_LEGISLATURE, "number": n,
            "label": "{0} n. {1}{2}".format(label, n, ", parte " + part.group(1) if part else ""),
            "title": (title[:1].upper() + title[1:])[:800], "presented": iso(r.get("date")),
            "status": status, "status_date": dated, "initiative": first_and_others(names),
            "committee": committee, "law": law, "subject": None, "url": r.get("link")})
    return out


def laz_list_url(endpoint, leg_id, page=None):
    """A Lazio list (page given) or its /count (page None)."""
    q = [("legislaturaId.in", leg_id)]
    if page is None:
        return LAZ_API + endpoint + "/count?" + urllib.parse.urlencode(q)
    q += [("page", page), ("size", LAZ_PAGE), ("sort", "id,desc")]
    return LAZ_API + endpoint + "?" + urllib.parse.urlencode(q, safe=",")


def parse_lazio(rows, endpoint, leg_id, leg):
    """Acts from one Lazio list (a list of dicts). leg is 'XII'."""
    spec = next(x for x in LAZ_LISTS if x[0] == endpoint)
    out = []
    for r in rows:
        if (r.get("statoAtto") or {}).get("stato", "PUBBLICATO") != "PUBBLICATO":
            continue
        if spec[1]:
            kind, name = spec[1], spec[2]
        else:
            kind, name = LAZ_PROPOSTE.get((r.get("tipoAtto") or {}).get("id"), (None, None))
            if not kind:
                continue
        number = r.get("numeroAtto") if spec[1] is None else r.get("numero")
        if number is None:
            continue
        stato = (r.get("stato") or {}).get("stato")
        esito = (r.get("esito") or {}).get("esito")
        bits = [x for x in (stato, esito.lower() if esito else None) if x]
        if r.get("dataRitiro") and "ritirat" not in " ".join(bits).lower():
            bits.append("ritirata")
        law = None
        if r.get("numeroLeggeRegionale"):
            year = (iso(r.get("dataLeggeRegionale")) or iso(r.get("data")) or "")[:4]
            law = "l.r. {0}/{1}".format(r["numeroLeggeRegionale"], year)
            bits.append(law)
        dated = [d for d in (iso(r.get("dataEsito")), iso(r.get("dataRitiro")),
                             iso(r.get("dataApprovazione")), iso(r.get("dataLeggeRegionale")))
                 if d]
        if spec[1] is None:
            first = (r.get("primoFirmatario") or {}).get("nominativo")
            others = [(p.get("proponente") or p).get("nominativo")
                      for p in (r.get("proponentiPropostes") or [])]
            initiative = first_and_others([first] + [x for x in others if x != first])
        else:
            initiative = first_and_others(
                [x.strip() for x in (r.get("proponenti") or r.get("nomiProponenti") or "").split(",")])
        subject = None
        linked = r.get("propostaCollegata") or {}
        if linked.get("numeroAtto"):
            subject = "on proposta n. {0}: {1}".format(linked["numeroAtto"], text(linked.get("oggetto")))
        pdf = (r.get("testoProposto") or {}).get("url")
        url = (LAZ_HOST + urllib.parse.quote(pdf) if pdf else
               "{0}/legislatura/{1}/{2}".format(LAZ_HOST, leg_id, spec[3]))
        out.append({
            "key": "laz/{0}/{1}-{2}".format(leg, kind.lower(), number), "region": "laz",
            "kind": kind, "legislature": leg, "number": str(number),
            "label": "{0} n. {1}/{2}".format(name, number, leg),
            "title": text(r.get("oggetto")), "presented": iso(r.get("data")),
            "status": "; ".join(bits) or None, "status_date": max(dated) if dated else None,
            "initiative": initiative, "committee": None, "law": law, "subject": subject,
            "url": url})
    return out


def tos_url(kind, page, leg=TOS_LEGISLATURE):
    return TOS_LIST + "?" + urllib.parse.urlencode(
        [("page", page), ("size", TOS_PAGE), ("sort", "id,desc"), ("type", kind),
         ("legislaturaSearch", leg)], safe=",")


def _tos_state(st):
    st = st or {}
    return {"name": (st.get("statoAtto") or {}).get("name"), "date": st.get("dataStato")}


def tos_slim(rec):
    """What is kept of one Iter legis record: never contact details, tax
    codes or staff accounts, which the API serves alongside the names.
    A record already slimmed (the archive, served again by the client when
    the host refuses a same-day retry) is returned as it is."""
    if "proponenti" in rec:
        return rec
    people = []
    for p in (rec.get("proponente") or {}).get("proponenti") or []:
        a = p.get("anagraficaProtocollo") or {}
        people.append({"name": a.get("displayName") or p.get("descrizione"),
                       "role": a.get("campoExtra1") or None, "group": a.get("campoExtra2") or None,
                       "person": a.get("tipoContatto") == "PERSONA_FISICA"})
    keep = ("id", "legislatura", "tipoAtto", "numeroAtto", "anno", "dataProtocollo", "titolo",
            "titoloModificato", "tipoProponente", "decaduto", "numeroLegge", "dataPromulgazione")
    out = {k: rec.get(k) for k in keep}
    out["proponenti"] = people
    out["statoCorrente"] = _tos_state(rec.get("statoCorrente"))
    out["storico"] = [_tos_state(x) for x in rec.get("storico") or []]
    return out


def parse_toscana(rows):
    """Acts from Iter legis records, slimmed (tos_slim) or as served."""
    out = []
    for r in rows:
        if "proponenti" not in r:
            r = tos_slim(r)
        kind = r.get("tipoAtto")
        if kind not in TOS_KINDS or not r.get("id") or not r.get("numeroAtto"):
            continue
        leg = roman(r.get("legislatura") or TOS_LEGISLATURE)
        number = str(int(r["numeroAtto"])) if str(r["numeroAtto"]).isdigit() else r["numeroAtto"]
        title = text(r.get("titoloModificato") or r.get("titolo"))
        # 'Proposta di Legge n. 55 - Disposizioni ...': the label says it.
        head = re.match(r"^([^-]{0,80}?)\s*\bn\.\s*\d+\s*-\s*", title)
        name = TOS_KINDS[kind]
        if head:
            title = title[head.end():]
            name = re.sub(r"\s+", " ", head.group(1)).strip().capitalize() or name
        state = r.get("statoCorrente") or {}
        status = (state.get("name") or "").capitalize() or None
        if r.get("decaduto") and status != "Decaduto":
            status = "; ".join(x for x in (status, "decaduto") if x)
        law = None
        if r.get("numeroLegge"):
            year = (iso(r.get("dataPromulgazione")) or "")[:4] or str(r.get("anno") or "")
            law = "l.r. {0}/{1}".format(r["numeroLegge"], year)
            status = "; ".join(x for x in (status, law) if x)
        if r.get("tipoProponente") == "GR":
            initiative = "Giunta regionale"
        else:
            initiative = first_and_others(
                ["{0} ({1})".format(p["name"], p["group"]) if p.get("group") else p["name"]
                 for p in r.get("proponenti") or [] if p.get("person") and p.get("name")])
        out.append({
            "key": "tos/{0}/{1}-{2}".format(leg, kind.lower(), number), "region": "tos",
            "kind": kind, "legislature": leg, "number": number,
            "label": "{0} n. {1}/{2}".format(name, number, leg),
            "title": title, "presented": iso(r.get("dataProtocollo")), "status": status,
            "status_date": iso(state.get("date")), "initiative": initiative, "committee": None,
            "law": law, "subject": None, "url": TOS_ACT.format(r["id"])})
    return out


# --- classification and storing --------------------------------------------------

def empty_watchlist():
    return filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def classify(tax, wl, a, watch_path=None):
    res = filt.filter_item(tax, wl, a.get("title") or "", a.get("subject") or "",
                           title=a.get("title") or "")
    return it_store.add_watch_areas(res, a["key"], watch_path)


def store_act(conn, a, res, today):
    """Insert or update one act. Returns 'new', 'moved' or 'same'."""
    old = conn.execute("SELECT status, status_date, status_seen FROM it_reg_acts WHERE act_key=?",
                       (a["key"],)).fetchone()
    status_date, seen = a.get("status_date"), 0
    state = "new" if old is None else "same"
    if old is not None:
        if a.get("status_date"):
            if a["status_date"] != old[1]:
                state = "moved"
        elif (a.get("status") or None) != (old[0] or None):
            status_date, seen, state = today, 1, "moved"
        else:
            status_date, seen = old[1], old[2] or 0
    conn.execute(
        "INSERT INTO it_reg_acts (act_key, region, kind, legislature, number, label, title, "
        "presented, status, status_date, status_seen, initiative, committee, law, subject, url, "
        "areas, matched_terms, tier, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(act_key) DO UPDATE SET kind=excluded.kind, number=excluded.number, "
        "label=excluded.label, title=excluded.title, "
        # A source that dates only its newest acts (Abruzzo's detail pages)
        # leaves an older act's date and committee as stored.
        "presented=COALESCE(excluded.presented, it_reg_acts.presented), "
        "status=excluded.status, status_date=excluded.status_date, "
        "status_seen=excluded.status_seen, initiative=excluded.initiative, "
        "committee=COALESCE(excluded.committee, it_reg_acts.committee), law=COALESCE(excluded.law, it_reg_acts.law), subject=excluded.subject, "
        "url=excluded.url, areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen",
        (a["key"], a["region"], a["kind"], a.get("legislature"), a.get("number"), a.get("label"),
         a.get("title"), a.get("presented"), a.get("status"), status_date, seen,
         a.get("initiative"), a.get("committee"), a.get("law"), a.get("subject"), a.get("url"),
         it_store.dumps(res.issue_areas),
         it_store.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
         res.tier, today, today))
    return state


def keep_what_was_opened(conn, a):
    """What an earlier run read from the act's own page stays when today's
    is only the list: its own address, and the whole of a title the list
    cuts short ('... a tempo ...')."""
    if a.get("url_is_list"):
        old = conn.execute("SELECT url FROM it_reg_acts WHERE act_key=?", (a["key"],)).fetchone()
        a["url"] = (old and old[0]) or a["url"]
    t = re.sub(r"\s*\.\.\.$", "", a.get("title") or "")
    if t == (a.get("title") or ""):
        return
    old = conn.execute("SELECT title FROM it_reg_acts WHERE act_key=?", (a["key"],)).fetchone()
    if old and old[0] and len(old[0]) > len(t) and old[0].lstrip('“"').startswith(t.lstrip('“"')):
        a["title"] = old[0]


def store_all(conn, acts, tax, wl, today):
    """(read, on our ground, new, moved)."""
    n = ours = new = moved = 0
    for a in acts:
        keep_what_was_opened(conn, a)
        res = classify(tax, wl, a)
        state = store_act(conn, a, res, today)
        n += 1
        if [x for x in (res.issue_areas or []) if x != 11]:
            ours += 1
        new += state == "new"
        moved += state == "moved"
    conn.commit()
    return n, ours, new, moved


def _gap(conn, today, detail, log=print):
    log("  [gap] " + detail)
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))
    conn.commit()


# --- fetching --------------------------------------------------------------------

def fetch_lombardia(client, log=print, budget=None):
    rows = client.get_json(lom_url(), FEED, "lombardia-pdl")
    return parse_lombardia(rows or []), 0


def fetch_trento(client, log=print, budget=None):
    acts, gaps = [], 0
    for kind in TN_KINDS:
        if budget is not None and budget.exhausted():
            log(budget.disclose("Trento files", len(acts)))
            return acts, gaps + 1
        raw = client.get_bytes(TN_BASE.format(kind), FEED, "trento-" + kind.lower())
        acts += parse_trento(raw, kind)
    return acts, gaps


def fetch_campania(client, log=print, budget=None):
    acts = []
    for page in range(CAM_MAX_PAGES):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Campania pages", page))
            return acts, 1
        url = CAM_LIST + ("?page={0}".format(page) if page else "")
        got = parse_campania(client.get_text(url, FEED, "campania-p{0}".format(page),
                                             headers={"Accept": "text/html"}))
        mine = [a for a in got if a["legislature"] == CAM_LEGISLATURE]
        acts += mine
        if not got or len(mine) < len(got):
            break
    return acts, 0


def fetch_marche(client, log=print, budget=None):
    acts = []
    for page in range(MAR_MAX_PAGES):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Marche pages", page))
            return acts, 1
        url = MAR_LIST + ("?start={0}&leg={1}".format(page * MAR_PAGE, MAR_LEGISLATURE)
                          if page else "")
        page_text = client.get_text(url, FEED, "marche-p{0}".format(page),
                                    fallback_encoding="cp1252")
        acts += parse_marche(page_text)
        if len(re.findall(r"<tr class='altrow\d'>", page_text)) < MAR_PAGE:
            break
    return acts, 0


def fetch_lazio(client, log=print, budget=None):
    cur = json.loads(client.get_text(LAZ_CURRENT, FEED, "lazio-legislatura", headers=JSON_ACCEPT))
    leg_id, leg = cur["id"], roman(cur["numero"])
    acts = []
    for endpoint, kind, _, _ in LAZ_LISTS:
        count = int(client.get_text(laz_list_url(endpoint, leg_id), FEED,
                                    "lazio-{0}-count".format(endpoint), headers=JSON_ACCEPT))
        got = 0
        for page in range(LAZ_MAX_PAGES):
            if got >= count:
                break
            if budget is not None and budget.exhausted():
                log(budget.disclose("Lazio pages", len(acts)))
                return acts, 1
            rows = json.loads(client.get_text(laz_list_url(endpoint, leg_id, page), FEED,
                                              "lazio-{0}-p{1}".format(endpoint, page),
                                              headers=JSON_ACCEPT))
            if not rows:
                break
            got += len(rows)
            acts += parse_lazio(rows, endpoint, leg_id, leg)
    return acts, 0


def fetch_toscana(client, log=print, budget=None):
    acts = []
    for kind in TOS_KINDS:
        for page in range(TOS_MAX_PAGES):
            if budget is not None and budget.exhausted():
                log(budget.disclose("Toscana pages", len(acts)))
                return acts, 1
            slug = "toscana-{0}-p{1}".format(kind.lower(), page)
            # Not archived as served: the records carry contact details and
            # tax codes. The slimmed copy is the archive.
            rows = [tos_slim(r) for r in json.loads(client.get_text(
                tos_url(kind, page), FEED, slug, archive=False, headers=JSON_ACCEPT))]
            client.archive(json.dumps(rows, ensure_ascii=False).encode("utf-8"), FEED, slug)
            acts += parse_toscana(rows)
            if len(rows) < TOS_PAGE:
                break
    return acts, 0


def fetch_abruzzo(client, log=print, budget=None, today=None):
    acts = []
    for year, half in abr_halves(today or datetime.date.today().isoformat()):
        url, slug = ABR_SEARCH.format(ABR_LEG_ID, year, half), "abruzzo-{0}-{1}".format(year, half)
        got_half = []
        for page in range(1, ABR_MAX_PAGES + 1):
            if budget is not None and budget.exhausted():
                log(budget.disclose("Abruzzo pages", len(acts)))
                return acts, 1
            got = client.get_text(url, FEED, "{0}-p{1}".format(slug, page),
                                  headers={"Accept": "text/html"})
            got_half += parse_abruzzo(got, year)
            nxt = abr_next_page(got)
            if not nxt or nxt <= page:
                break
            url = ABR_NEXT.format(nxt)
        acts += abr_this_legislature(got_half) if (year, half) == ABR_FIRST else got_half
    newest = sorted(acts, key=lambda a: -int(a["number"]))[:ABR_DETAILS]
    for a in newest:
        if budget is not None and budget.exhausted():
            log(budget.disclose("Abruzzo bill pages", newest.index(a)))
            return acts, 1
        a["presented"], a["committee"] = parse_abruzzo_detail(client.get_text(
            a["url"], FEED, "abruzzo-pdl-{0}".format(a["number"]), headers={"Accept": "text/html"}))
    return acts, 0


def fetch_sardegna(client, log=print, budget=None):
    acts = []
    for page in range(1, SAR_MAX_PAGES + 1):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Sardegna pages", page))
            return acts, 1
        try:
            rows = client.get_json(sar_url(page), FEED, "sardegna-p{0}".format(page))
        except FetchError as e:
            # WordPress answers 400 to the page after the last one.
            if page > 1 and "400" in str(e.cause):
                break
            raise
        acts += parse_sardegna(rows or [])
        if len(rows or []) < SAR_PAGE:
            break
    return acts, 0


# --- Piemonte ----------------------------------------------------------------

def pie_pages(index):
    """The list pages the index links, one for each fifty bills of a year,
    newest year and highest numbers first."""
    seen = {}
    for href in re.findall(r'href="(elencoProgetti\.do\?[^"]+)"', index or ""):
        q = dict(urllib.parse.parse_qsl(html.unescape(href).partition("?")[2]))
        if q.get("numLegislatura") == str(PIE_LEG) and q.get("anno") and q.get("progettoIniziale"):
            seen[(int(q["anno"]), int(q["progettoIniziale"]))] = (
                PIE_HOST + "/iterlegfo/elencoProgetti.do?" + urllib.parse.urlencode(
                    [(k, q[k]) for k in ("numLegislatura", "progettoIniziale", "progettoFinale",
                                         "anno", "pagina") if k in q]))
    return [seen[k] for k in sorted(seen, reverse=True)]


def parse_piemonte(page):
    acts = []
    for row in re.findall(r"<tr>\s*<td class=\"atto\">(.*?)</tr>", page or "", re.S):
        cells = re.split(r"</td>\s*<td[^>]*>", row)
        head = text(cells[0])
        m = re.match(r"(Progetto|Disegno) di Legge n\. ?(\d+) del (\d\d)/(\d\d)/(\d{4})\s*(.*)$", head)
        title = text(cells[1]) if len(cells) > 1 else ""
        if not m or not title:
            continue
        kind, n = ("DDL" if m.group(1) == "Disegno" else "PDL"), m.group(2)
        law = re.search(r"diventata L\.R\. (\d+)/(\d{4})", m.group(6))
        status = ("Approvata: diventata legge regionale n. {0}/{1}".format(*law.groups()) if law
                  else m.group(6).strip() or None)
        acts.append({
            # The two kinds share one run of numbers, as the site's own ids do.
            "key": "pie/{0}/pdl-{1}".format(PIE_LEGISLATURE, n), "region": "pie", "kind": kind,
            "legislature": PIE_LEGISLATURE, "number": n,
            "label": "{0} di legge n. {1}".format("Disegno" if kind == "DDL" else "Progetto", n),
            "title": title, "presented": "{0}-{1}-{2}".format(m.group(5), m.group(4), m.group(3)),
            "status": status, "status_date": None,
            "initiative": "Giunta regionale" if kind == "DDL" else None, "committee": None,
            "law": "l.r. {0}/{1}".format(*law.groups()) if law else None, "subject": None,
            "url": PIE_ITER.format(n)})
    return acts


def fetch_piemonte(client, log=print, budget=None):
    throttle = getattr(client, "set_host_throttle", None)
    if throttle:
        throttle("arianna.cr.piemonte.it", PIE_INTERVAL)
    pages = pie_pages(client.get_text(PIE_INDEX, FEED, "piemonte-index", timeout=PIE_TIMEOUT))
    acts = []
    for i, url in enumerate(pages[:PIE_MAX_PAGES]):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Piemonte pages", i))
            return acts, 1
        try:
            page = client.get_text(url, FEED, "piemonte-p{0}".format(i + 1), timeout=PIE_TIMEOUT)
        except FetchError:
            # A dropped connection costs the older pages, never the newest
            # ones already in hand.
            if not acts:
                raise
            return acts, 1
        acts += parse_piemonte(page)
    return acts, 0


# --- Puglia ------------------------------------------------------------------

def pug_url(path, state, page):
    return "{0}/web/{1}?stato={2}&page={3}".format(PUG_HOST, path, state, page)


def pug_pages(page):
    """How many pages the list runs to."""
    return max([int(n) for n in re.findall(r"[?&](?:amp;)?page=(\d+)", page or "")] + [1])


def parse_puglia(page, prefix, state):
    acts = []
    for card in re.findall(r"<!--start card-->(.*?)<!--end card-->", page or "", re.S):
        card = re.sub(r"<!--.*?-->", "", card, flags=re.S)
        n = re.search(r"font-size: 1\.2rem;\">\s*(\d+)", card)
        title = re.search(r'<h5 class="card-title">(.*?)</h5>', card, re.S)
        url = re.search(r'href="([^"]*/web/timeline/\d+)"', card)
        label = re.search(r'class="text-left"\s*>(.*?)</div>', card, re.S)
        who = re.search(r"Proponenti:</span>(.*?)</p>", card, re.S)
        lead = re.search(r'<span class="card-text">(comm-\w+)</span>\s*<span class="badge[^>]*>Capofila', card)
        if not (n and title and url):
            continue
        n, label = n.group(1), text(label.group(1)) if label else None
        kind = {"Disegno di Legge": "DDL", "Mozione": "MOZ"}.get(label, "PDL" if prefix == "pdl" else "MOZ")
        acts.append({
            "key": "pug/{0}/{1}-{2}".format(PUG_LEGISLATURE, prefix, n), "region": "pug", "kind": kind,
            "legislature": PUG_LEGISLATURE, "number": n,
            "label": "{0} n. {1}".format(label or "Progetto di legge", n),
            "title": text(title.group(1)), "presented": None,
            "status": PUG_STATES[state], "status_date": None,
            "initiative": (text(who.group(1)) or None) if who else None,
            "committee": "Commissione " + roman(int(lead.group(1)[5:])) if lead and lead.group(1)[5:].isdigit() else None,
            "law": None, "subject": None, "url": url.group(1)})
    return acts


def parse_puglia_detail(page):
    """The day the act reached the council."""
    m = re.search(r"Data di arrivo</th>\s*<td>\s*(\d\d/\d\d/\d{4})", page or "")
    return iso(m.group(1)) if m else None


def fetch_puglia(client, log=print, budget=None):
    throttle = getattr(client, "set_host_throttle", None)
    if throttle:
        throttle("giac.consiglio.puglia.it", PUG_INTERVAL)
    acts = []
    for path, prefix, states in PUG_LISTS:
        for state in states:
            page = last = 1
            while page <= min(last, PUG_MAX_PAGES):
                if budget is not None and budget.exhausted():
                    log(budget.disclose("Puglia pages", len(acts)))
                    return acts, 1
                got = client.get_text(pug_url(path, state, page), FEED,
                                      "puglia-{0}-{1}-p{2}".format(prefix, state, page),
                                      headers={"Accept": "text/html"})
                last = max(last, pug_pages(got))
                acts += parse_puglia(got, prefix, state)
                page += 1
    newest = sorted((a for a in acts if "/pdl-" in a["key"]), key=lambda a: -int(a["number"]))[:PUG_DETAILS]
    for i, a in enumerate(newest):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Puglia bill pages", i))
            return acts, 1
        a["presented"] = parse_puglia_detail(client.get_text(
            a["url"], FEED, "puglia-pdl-{0}".format(a["number"]), headers={"Accept": "text/html"}))
    return acts, 0


# --- Basilicata --------------------------------------------------------------

def bas_form(page, target, argument=""):
    """The page's own form, filled as it stands, with one of its links pressed."""
    out = {}
    for tag in re.findall(r'<input type="hidden"[^>]*>', page or ""):
        name, value = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
        if name:
            out[html.unescape(name.group(1))] = html.unescape(value.group(1)) if value else ""
    out.update({BAS_FIELD + "DDLRisultati": "Tutti", BAS_FIELD + "DDLLegislatura": BAS_YEARS,
                BAS_FIELD + "DDLStato": "", BAS_FIELD + "TxtRicerca": "",
                "__EVENTTARGET": BAS_FIELD + target, "__EVENTARGUMENT": argument})
    return out


def bas_button(page, label):
    """(the link's id, how many acts it says it holds) or (None, 0)."""
    m = re.search(r'id="MainContent_(LnkTipoAtto\d+)"[^>]*>\s*' + re.escape(label) + r"\s*\[(\d+)\]",
                  page or "")
    return (m.group(1), int(m.group(2))) if m else (None, 0)


def parse_basilicata(page):
    """[(row, number, received, title, stage)] of the results table."""
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", (page or "").partition("indice_elenco")[2], re.S):
        pick = re.search(r"Select\$(\d+)", row)
        cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if pick and len(cells) >= 8 and cells[3]:
            out.append((pick.group(1), cells[3], iso(cells[5]), cells[6], cells[7]))
    return out


def bas_title(s):
    """The heading without 'P.D.L.:' before it and its wrapping quotes."""
    s = re.sub(r"^(?:P\.D\.L\.|D\.D\.L\.|MOZIONE|Mozione)\s*[:.]*\s*", "", s or "").strip()
    s = re.sub(r"^avente ad oggetto\s*:\s*", "", s, flags=re.I)
    m = re.match(r'^[“"]([^“”"]*)[”"][\s.]*$', s)
    return (m.group(1) if m else s).strip()


def parse_basilicata_detail(page):
    """{field: text} of an opened act ('Oggetto', 'Proponente', 'LRN'...)."""
    return {m.group(1): text(m.group(2)) for m in
            re.finditer(r'id="MainContent_LblDettaglio(\w+)"[^>]*>(.*?)</span>', page or "", re.S)}


def fetch_basilicata(client, log=print, budget=None):
    throttle = getattr(client, "set_host_throttle", None)
    if throttle:
        throttle(BAS_HOST, BAS_INTERVAL)
    start = client.get_text(BAS_URL, FEED, "basilicata-index", headers={"Accept": "text/html"})
    acts = []
    for label, prefix, kind, name in BAS_TYPES:
        if budget is not None and budget.exhausted():
            log(budget.disclose("Basilicata lists", len(acts)))
            return acts, 1
        button, said = bas_button(start, label)
        if not button:
            raise ValueError("Basilicata: no '{0}' in the form".format(label))
        page = client.post_form(BAS_URL, bas_form(start, button), FEED,
                                "basilicata-" + prefix, archive=True) if said else ""
        rows = parse_basilicata(page)
        if len(rows) != said:
            raise ValueError("Basilicata: {0} of {1} {2}".format(len(rows), said, label))
        got = {}
        for pick, n, received, title, stage in rows:
            key = "bas/{0}/{1}-{2}".format(BAS_LEGISLATURE, prefix, n.lower().replace("/", "-"))
            # A number used twice stays two acts.
            key = key if key not in got else "{0}-{1}".format(key, received)
            got[key] = (pick, {
                "key": key, "region": "bas", "kind": kind, "legislature": BAS_LEGISLATURE,
                "number": n, "label": "{0} n. {1}".format(name, n), "title": bas_title(title),
                "presented": received, "status": BAS_STATES.get(stage, stage.capitalize() or None),
                "status_date": None, "initiative": "Giunta regionale" if kind == "DDL" else None,
                "committee": None, "law": None, "subject": None, "url": BAS_URL})
        acts += [a for _, a in got.values()]
        newest = sorted(got.values(), key=lambda pa: pa[1]["presented"] or "", reverse=True)[:BAS_DETAILS]
        for pick, a in newest:
            if budget is not None and budget.exhausted():
                log(budget.disclose("Basilicata acts opened", len(acts)))
                return acts, 1
            d = parse_basilicata_detail(client.post_form(
                BAS_URL, bas_form(page, "GVElenco", "Select$" + pick), FEED,
                a["key"].replace("/", "-"), archive=True))
            if d.get("AttoNumero") != a["number"]:
                continue
            a["title"] = bas_title(d.get("Oggetto")) or a["title"]
            a["initiative"] = "; ".join(x.strip() for x in (d.get("Proponente") or "").split(";")
                                        if x.strip()) or a["initiative"]
            a["committee"] = ", ".join("Commissione " + roman(i) for i in range(1, 6)
                                       if d.get("Commissione%d" % i) == "SI") or None
    return acts, 0


# --- Friuli Venezia Giulia ----------------------------------------------------

def fvg_form(page, press=None, target="", **chosen):
    """An ASP.NET form as it stands, with one button or link pressed and
    the fields named in `chosen` set."""
    out = {}
    for tag in re.findall(r"<input[^>]*>", page or ""):
        name, value = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
        if name and re.search(r'type="(?:hidden|text|date)"', tag):
            out[html.unescape(name.group(1))] = html.unescape(value.group(1)) if value else ""
    for name, options in re.findall(r'<select(?![^>]*multiple)[^>]*name="([^"]*)"[^>]*>(.*?)</select>',
                                    page or "", re.S):
        pick = (re.search(r'selected="selected"[^>]*value="([^"]*)"', options) or
                re.search(r'value="([^"]*)"', options))
        out[html.unescape(name)] = html.unescape(pick.group(1)) if pick else ""
    out.update({FVG_FIELD + k: v for k, v in chosen.items()})
    out.update({"__EVENTTARGET": target, "__EVENTARGUMENT": ""})
    if press:
        out[FVG_FIELD + press] = "Ricerca"
    return out


def fvg_found(page):
    """How many acts the search says it found."""
    m = re.search(r"Sono stati trovati (\d+)", page or "")
    return int(m.group(1)) if m else 0


def parse_fvg(page):
    """[(link, key, act)] of a list of bills."""
    out = []
    for m in re.finditer(r'ctrl(\d+)\$LkBlinkDettaglio[^>]*>(.*?)</a>.*?LblNumero_\d+">(?:N°)?\s*([^<]+)</span>'
                         r'.*?LblTipoProgetto_\d+">([^<]+)</span>', page or "", re.S):
        row, title, n, kind = m.group(1), text(m.group(2)), text(m.group(3)), text(m.group(4))
        # Bills for the national Parliament run on numbers of their own.
        prefix = "pln" if "nazionale" in kind else "pdl"
        law = re.search(r"anno=(\d{4})\D+?legge=(\d+)", page[m.end():].partition("</tr>")[0])
        out.append(("{0}LVlistaRisultati$ctrl{1}$LkBlinkDettaglio".format(FVG_FIELD, row), {
            "key": "fvg/{0}/{1}-{2}".format(FVG_LEGISLATURE, prefix, n), "region": "fvg",
            "kind": {"pln": "PLN"}.get(prefix, "DDL" if kind.startswith("Disegno") else "PDL"),
            "legislature": FVG_LEGISLATURE, "number": n, "label": "{0} n. {1}".format(kind, n),
            "title": title, "presented": None, "status": None, "status_date": None,
            "initiative": "Giunta regionale" if kind.startswith("Disegno") else None,
            "committee": None, "law": "l.r. {0}/{1}".format(law.group(2), law.group(1)) if law else None, "subject": None, "url": FVG_BILLS, "url_is_list": True}))
    return out


def parse_fvg_detail(page):
    """(number, presented, by, committee, address) of an opened bill."""
    body = text(page)
    who = re.search(r"PRESENTAT\w+ IL (\d\d/\d\d/\d{4})(?: DA (.*?))?\s+(?:\d+\S*\.pdf|ASSEGNAZIONE|NOTE|Vedi inoltre)", body)
    n = re.search(r'tipoenumero">[^<]*<b>\s*([\w-]+)\s*</b>', page or "")
    com = re.search(r"ASSEGNAZIONE ALLA COMMISSIONE ([IVX]+)", body)
    i = re.search(r"IterLeggiDettaglio\.aspx\?(?:Leg=6&(?:amp;)?ID=(\d+)|ID=(\d+)&(?:amp;)?Leg=6)", page or "")
    return (n.group(1) if n else None, iso(who.group(1)) if who else None,
            (who.group(2) or None) if who else None, "Commissione " + com.group(1) if com else None,
            FVG_ACT.format(i.group(1) or i.group(2)) if i else None)


def parse_fvg_motions(page, outcome):
    acts = []
    for m in re.finditer(r"Data presentazione\s*(?:<[^>]*>\s*)*(\d\d/\d\d/\d{4}).*?"
                         r'attiIndirizzoDettaglio_\d+"[^>]*>\s*(\d+) - (.*?)</a>', page or "", re.S):
        n = m.group(2)
        acts.append({"key": "fvg/{0}/moz-{1}".format(FVG_LEGISLATURE, n), "region": "fvg", "kind": "MOZ",
                     "legislature": FVG_LEGISLATURE, "number": n, "label": "Mozione n. " + n,
                     "title": text(m.group(3)), "presented": iso(m.group(1)), "status": outcome,
                     "status_date": None, "initiative": None, "committee": None, "law": None,
                     "subject": None, "url": FVG_MOTIONS})
    return acts


def fetch_friuli(client, log=print, budget=None):
    throttle = getattr(client, "set_host_throttle", None)
    if throttle:
        throttle(FVG_HOST, FVG_INTERVAL)

    def spent(what, n):
        if budget is None or not budget.exhausted():
            return False
        log(budget.disclose("Friuli Venezia Giulia " + what, n))
        return True
    start = client.get_text(FVG_BILLS, FEED, "friuli-ricerca", headers={"Accept": "text/html"})
    page = client.post_form(FVG_BILLS, fvg_form(start, "btnIterCerca"), FEED, "friuli-pdl", archive=True)
    rows = parse_fvg(page)
    if not rows or len(rows) != fvg_found(page):
        raise ValueError("Friuli Venezia Giulia: {0} of {1} bills".format(len(rows), fvg_found(page)))
    bills = {a["key"]: a for _, a in rows}
    for code, stage in FVG_STAGES.items():
        if spent("stages", code):
            return [], 1          # stages half read would call the rest moved
        got = client.post_form(FVG_BILLS, fvg_form(start, "btnIterCerca", LB_stato_iter=str(code)),
                               FEED, "friuli-stato-{0}".format(code), archive=True)
        for _, a in parse_fvg(got):
            if a["key"] in bills:
                bills[a["key"]]["status"] = stage[0].upper() + stage[1:]
    acts = list(bills.values())
    if spent("motions", len(acts)):
        return acts, 1
    start = client.get_text(FVG_MOTIONS, FEED, "friuli-mozioni", headers={"Accept": "text/html"})
    for code, outcome in FVG_OUTCOMES.items():
        if spent("motions", len(acts)):
            return acts, 1
        acts += parse_fvg_motions(client.post_form(
            FVG_MOTIONS, fvg_form(start, "btnAtti", DD_tipoatto="1", DD_stato_atto=code), FEED,
            "friuli-mozioni-" + code.lower(), archive=True), outcome)
    newest = sorted(rows, key=lambda ra: -int(re.match(r"\d*", ra[1]["number"]).group(0) or 0))[:FVG_DETAILS]
    for i, (link, a) in enumerate(newest):
        if spent("bills opened", i):
            return acts, 1
        n, day, who, committee, url = parse_fvg_detail(client.post_form(
            FVG_LIST, fvg_form(page, target=link), FEED, a["key"].replace("/", "-"), archive=True))
        if n != a["number"]:
            continue
        a.update(presented=day, committee=committee, initiative=who or a["initiative"])
        if url:
            a.update(url=url, url_is_list=False)
    return acts, 0


# --- Emilia-Romagna ----------------------------------------------------------

def emr_found(page):
    m = re.search(r"ha prodotto <b>(\d+)</b>", page or "")
    return int(m.group(1)) if m else 0


def emr_stage(marks):
    """The act's stage from the two marks the list draws (committee, Aula)."""
    said = " | ".join(marks)
    if said.startswith("Chiuso"):
        how = re.search(r"con esito (\w+)", said)
        return "Concluso" + (" con esito " + how.group(1) if how else "")
    if "discusso in aula" in said.replace("non discusso in aula", ""):
        return "In discussione in Assemblea"
    if "discusso in commissione" in said.replace("non discusso in commissione", ""):
        return "In esame in Commissione"
    return "Presentato" if said else None


def parse_emr(page):
    acts = []
    for block in (page or "").split('<div class="tabledivhitlement"')[1:]:
        head = re.search(r"<h3>\s*Oggetto num\. (\d+) - (.*?)</h3>", block, re.S)
        kind = re.search(r"Tipo Oggetto: ([^<]+)<", block)
        if not head or not kind:
            continue
        n, kind = head.group(1), text(kind.group(1))
        said, _, who = head.group(2).partition("A firma de")
        said = text(said)
        day = re.search(r"\(\s*(\d\d) (\d\d) (\d\d)\s*\)\s*\.?$", said)
        who = text(who.partition(":")[2])
        bill = kind.startswith("Progetto")
        title = said[:day.start()].strip() if day else said
        if bill:
            # 'Progetto di legge d'iniziativa Giunta recante: "Title". (Delibera di Giunta n. ...)'
            quoted = re.search(r'recante:?\s*["“](.+)["”]', title)
            title = quoted.group(1) if quoted else title
        state = emr_stage(list(dict.fromkeys(re.findall(r'title="((?:Aperto|Chiuso)[^"]*)"', block))))
        prefix = "ris" if not bill else "pdl"
        # The Giunta's bills carry no date: the day the bill was entered.
        entered = re.search(r"Iscrizione(?: e assegnazione alla Commissione Referente: ([IVX]+))?[^<]*"
                            r"\bdel (\d\d/\d\d/\d{4})", block)
        acts.append({
            "key": "emr/{0}/{1}-{2}".format(EMR_LEGISLATURE, prefix, n), "region": "emr",
            "kind": ("RIS" if not bill else "PLN" if "camere" in kind.lower() else
                     "DDL" if "Giunta" in kind else "PDL"),
            "legislature": EMR_LEGISLATURE, "number": n,
            "label": "{0} n. {1}".format("Progetto di legge" if bill else "Risoluzione", n), "title": title,
            "presented": ("20{2}-{1}-{0}".format(*day.groups()) if day else
                          iso(entered.group(2)) if entered else None),
            "status": state, "status_date": None,
            "initiative": ("Giunta regionale" if "Giunta" in kind and bill else who or
                           ("Iniziativa popolare" if "popolare" in kind else None)),
            "committee": "Commissione " + entered.group(1) if entered and entered.group(1) else None, "law": None, "subject": None, "url": EMR_ACT.format(n)})
    return acts


EMR_LAWS = 12            # newest adopted bills whose own page is read for the law they became


def emr_law(page):
    """('l.r. 10/2026', '2026-07-28') when the act's own page says it became a regional law."""
    m = re.search(r">\s*Legge regionale:\s*n\.\s*(\d+) del (\d\d/\d\d/\d{4})", page or "")
    return ("l.r. {0}/{1}".format(m.group(1), m.group(2)[-4:]), iso(m.group(2))) if m else (None, None)


def fetch_emilia(client, log=print, budget=None):
    throttle = getattr(client, "set_host_throttle", None)
    if throttle:
        throttle(EMR_HOST, EMR_INTERVAL)
    jar = {}

    def get(url, slug):
        """The search remembers where it is by session, like a browser's."""
        headers = {"Accept": "text/html"}
        if jar:
            headers["Cookie"] = "; ".join(k + "=" + v for k, v in jar.items())
        page = client.get_text(url, FEED, slug, headers=headers)
        for line in getattr(client, "last_set_cookies", None) or []:
            name, _, value = line.split(";", 1)[0].partition("=")
            jar[name.strip()] = value
        return page
    get(EMR_BASE + "home", "emilia-home")
    get(EMR_START, "emilia-oggetti")
    page = get(EMR_FIRST, "emilia-p01")
    total, acts = emr_found(page), {a["key"]: a for a in parse_emr(page)}
    # More than these types hold: the narrowing was not applied.
    if not acts or total > 2500:
        raise ValueError("Emilia-Romagna: {0} acts on the first page of {1}".format(len(acts), total))
    for n in range(2, -(-total // EMR_PAGE) + 1):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Emilia-Romagna acts", len(acts)))
            return list(acts.values()), 1
        page = get(EMR_NEXT, "emilia-p{0:02d}".format(n))
        new = [a for a in parse_emr(page) if a["key"] not in acts]
        if not new or emr_found(page) != total:
            break
        acts.update((a["key"], a) for a in new)
    if len(acts) < total:
        log("  [gap] Emilia-Romagna: {0} of {1} acts given".format(len(acts), total))
        return list(acts.values()), 1
    adopted = sorted((a for a in acts.values() if "/pdl-" in a["key"] and "positivo" in (a["status"] or "")),
                     key=lambda a: -int(a["number"]))[:EMR_LAWS]
    for i, a in enumerate(adopted):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Emilia-Romagna laws", i))
            return list(acts.values()), 1
        a["law"], a["status_date"] = emr_law(get(a["url"], "emilia-pdl-{0}".format(a["number"])))
    return list(acts.values()), 0


# --- Valle d'Aosta -----------------------------------------------------------

def vda_form(page, press, row=None):
    """(address, fields) of the page's form with one of its links pressed."""
    action = re.search(r'<form[^>]*action="([^"]*)"', page or "")
    out = {}
    for tag in re.findall(r"<input[^>]*>", page or ""):
        name, value = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
        if name:
            out[html.unescape(name.group(1))] = html.unescape(value.group(1)) if value else ""
    for name, options in re.findall(r'<select[^>]*name="([^"]*)"[^>]*>(.*?)</select>', page or "", re.S):
        tags = re.findall(r"<option[^>]*>", options)
        pick = [t for t in tags if " selected" in t] or tags
        value = re.search(r'value="([^"]*)"', pick[0]) if pick else None
        out[name] = html.unescape(value.group(1)) if value else ""
    out.update({"bs:whoami:id": press, "$$xspsubmitid": press})
    if row is not None:
        out.update({"view:_id1:table1:item": row, "view:_id1:table1:whoiam": press})
    return VDA_SITE + html.unescape(action.group(1)) if action else None, out


def vda_found(page):
    m = re.search(r"Trovati (\d+) atti", page or "")
    return int(m.group(1)) if m else 0


def vda_state(said):
    """The council's own word for a stage; a rejection in the word the rest
    of the monitor reads as an end."""
    said = said.strip()
    said = said[:1].upper() + said[1:].lower()
    said = re.sub(r"^Approvazione con", "Approvato con", said)
    return "Respinto" if said == "Reiezione" else said.replace("all'odg", "all'ordine del giorno") or None


def parse_vda(page, where):
    """[(row, act)] of a list."""
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page or "", re.S):
        link = re.search(r'id="' + VDA_ROW + r'"[^>]*data="(\d+)"[^>]*>(.*?)</a>', tr, re.S)
        cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        kind = re.search(r'table1:label2"[^>]*>([^<]+)<', tr)
        short = re.search(r'table1:label6"[^>]*>([^<]+)<', tr)
        day = re.search(r"\d\d/\d\d/\d{4}", cells[1]) if len(cells) > 4 else None
        if not link or not kind or not day:
            continue
        title, kind, day = text(link.group(2)), text(kind.group(1)), iso(day.group(0))
        prefix = {"Mozione": "moz", "Risoluzione": "ris"}.get(kind) or (
            re.sub(r"\W", "", short.group(1)).lower() if short else "atto")
        n = re.search(r"N\. (\S+)", cells[1])
        # A motion's number is on its own page only: told apart by day and subject.
        mark = n.group(1) if n else day.replace("-", "") + "-" + hashlib.sha1(
            re.sub(r"\W+", " ", title).lower().strip().encode("utf-8")).hexdigest()[:6]
        debated = re.search(r"(\d{1,2}) (\w+) (\d{4})", cells[3])
        out.append((link.group(1), {
            "key": "vda/{0}/{1}-{2}".format(VDA_LEGISLATURE, prefix, mark), "region": "vda",
            "kind": {"moz": "MOZ", "ris": "RIS", "dl": "DDL", "dlst": "DDL", "ps": "PLN"}.get(prefix, "PDL"),
            "legislature": VDA_LEGISLATURE, "number": mark if n else None,
            "label": kind + (" n. " + mark if n else " del {2}/{1}/{0}".format(*day.split("-"))),
            "title": title, "presented": day, "status": vda_state(cells[5]) if len(cells) > 5 else None,
            "status_date": iso_named(*debated.groups()) if debated else None,
            "initiative": cells[4] or None, "committee": None, "law": None, "subject": None,
            "url": where, "url_is_list": True}))
    return out


def parse_vda_act(page):
    """(label as '22/XVII', own address, law) of an opened act."""
    body = text(page)
    n = re.search(r"Numero: (\d+)/" + VDA_LEGISLATURE, body)
    url = re.search(r'href="(' + re.escape(VDA_SITE) + r'/[^"]*/Atto\.xsp/pub/[^"?]*)\?lang=it"', page or "")
    law = re.search(r"Legge regionale: \d+ \w+ (\d{4}) , n\. (\d+)", body)
    return (n.group(1) if n else None, url.group(1) + "?lang=it" if url else None,
            "l.r. {1}/{0}".format(*law.groups()) if law else None)


def fetch_valledaosta(client, log=print, budget=None):
    throttle = getattr(client, "set_host_throttle", None)
    if throttle:
        throttle(VDA_HOST, VDA_INTERVAL)
    jar = {}

    def keep(page):
        for line in getattr(client, "last_set_cookies", None) or []:
            name, _, value = line.split(";", 1)[0].partition("=")
            jar[name.strip()] = value
        return page

    def press(page, what, slug, row=None):
        url, fields = vda_form(page, what, row)
        if not url:
            raise ValueError("Valle d'Aosta: no form on the page")
        cookie = {"Cookie": "; ".join(k + "=" + v for k, v in jar.items())} if jar else None
        return keep(client.post_form(url, fields, FEED, slug, archive=True, headers=cookie))
    acts = []
    for path in VDA_LISTS:
        where, slug = VDA_LIST.format(path.partition("/")[0]), "aosta-" + path[-2:].lower()
        if "/t:" in path:
            where = where.replace("/s:T", "/" + path.partition("/")[2] + "/s:T")
        jar.clear()
        page = keep(client.get_text(where, FEED, slug, headers={"Accept": "text/html"}))
        total = vda_found(page)
        if total > len(parse_vda(page, where)):
            page = press(page, VDA_ALL, slug + "-tutti")
        rows = parse_vda(page, where)
        if not rows or len(rows) != total:
            raise ValueError("Valle d'Aosta {0}: {1} of {2} acts".format(path, len(rows), total))
        acts += [a for _, a in rows]
        if path == "AN":
            for row, a in rows[:VDA_DETAILS]:
                if budget is not None and budget.exhausted():
                    break
                n, url, law = parse_vda_act(press(page, VDA_ROW, a["key"].replace("/", "-"), row))
                if n == a["number"]:
                    a["law"] = law
                    if url:
                        a.update(url=url, url_is_list=False)
        if budget is not None and budget.exhausted():
            log(budget.disclose("Valle d'Aosta acts", len(acts)))
            return acts, 1
    return acts, 0


# --- Sicilia -----------------------------------------------------------------

SIC_LEGISLATURE = "XVIII"       # elected September 2022; the next one needs its own number and first page
SIC_PAGE = "https://dati.ars.sicilia.it/edem/ddl.jsp?idCed={0}"
SIC_HOST, SIC_INTERVAL = "dati.ars.sicilia.it", 1.0
SIC_FIRST = 8288                # bill 3 is page 8292; the last legislature ends below
SIC_MISSES, SIC_LATE, SIC_REREAD = 25, 30, 40     # the longest run of missing pages seen was seven
SIC_MONTHS = {m[:3]: "%02d" % (i + 1) for i, m in enumerate(
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())}
SIC_COMMITTEES = {"PRIMA": "I", "SECONDA": "II", "TERZA": "III", "QUARTA": "IV", "QUINTA": "V", "SESTA": "VI"}


def parse_sicilia(page, ced):
    """The act of a bill's own page, or None when the page holds no bill."""
    blocks = re.findall(r'<h3 class="edemocracy">(Titolo|Iter)</h3>.*?<div class="testo_gestionale">(.*?)</div>',
                        page or "", re.S)
    blocks = dict(reversed(blocks))
    title = text(blocks.get("Titolo") or "")
    if not title:
        return None
    head = re.search(r"Disegno di Legge n\. (\d+) del\s*(\d\d-\d\d-\d{4})?", text(page))
    pres = re.findall(r"<pre>(.*?)</pre>", page, re.S)
    body = text(pres[0])[:900] if pres else ""
    first = re.search(r"\((\d\d)\.(\d\d)\.(\d{4})[^)]*\) Testo presentato", text(" ".join(pres[1:])))
    n = head.group(1) if head and head.group(1) != "0" else None
    stralcio = re.search(r"(?i)(?:disegno di legge|ddl) n\. ?(\d+)(?: ?[-/]?stralcio\b ?([IVX]+\b)?)?", body)
    if not n and stralcio:
        n = stralcio.group(1) + (" stralcio" if "stralcio" in stralcio.group(0).lower() else "") + (
            " " + stralcio.group(2).upper() if stralcio.group(2) else "")
    presented = None
    if head and head.group(2):
        presented = "-".join(reversed(head.group(2).split("-")))
    elif first:
        presented = "{2}-{1}-{0}".format(*first.groups())
    now = re.split(r"<strong>Storico", blocks.get("Iter") or "")[0]
    steps = []
    for line in re.split(r"<br ?/?>|</p>", now):
        m = re.match(r"(\d\d) (\w{3})\w* (\d{4}) (.+)", text(line))
        if m and m.group(2).lower() in SIC_MONTHS:
            steps.append(("{0}-{1}-{2}".format(m.group(3), SIC_MONTHS[m.group(2).lower()], m.group(1)), m.group(4)))
    step = next((s for s in steps if "per esame" in s[1]), steps[0] if steps else (None, ""))
    committee = re.search(r"Commissione\s+([A-Z]+)", step[1])
    committee = SIC_COMMITTEES.get(committee.group(1)) if committee else None
    status = re.sub(r"\s*(Seduta n\.|\d{4} Commissione|Commissione\s+[A-Z]{4,}).*$", "", step[1]).strip() or None
    passed = re.search(r"LEGGE APPROVATA IL (\d{1,2})\S* (\w+) (\d{4})", body)
    if status == "Concluso" and passed:
        status = "Concluso: legge approvata il {0} {1} {2}".format(passed.group(1), passed.group(2).lower(), passed.group(3))
    by = re.search(r"(?i)presentat[oi] (?:dall['a]|dal|dai|da) ?(?:deputat[oi]\s*:?)? ?(.{3,400}?)\.? (?:in data |il |l')\d", body)
    return {"key": "sic/{0}/{1}".format(SIC_LEGISLATURE, ced), "region": "sic", "kind": "DDL",
            "legislature": SIC_LEGISLATURE, "number": n,
            "label": "Disegno di legge n. " + n if n else "Disegno di legge", "title": title,
            "presented": presented, "status": status, "status_date": step[0],
            "initiative": by.group(1).strip(" :") if by else None, "committee": committee, "law": None,
            "subject": None, "url": SIC_PAGE.format(ced)}


def sicilia_known(conn):
    """[(page number, concluded)] of the bills held, in the order to read them again: ours first, then the
    longest unread."""
    rows = conn.execute("SELECT act_key, status FROM it_reg_acts WHERE region='sic' ORDER BY "
                        "CASE WHEN areas NOT IN ('[]','[11]') THEN 0 ELSE 1 END, last_seen, act_key").fetchall()
    return [(int(k.rsplit("/", 1)[-1]), (s or "").startswith(("Concluso", "Respinto", "Ritirato")))
            for k, s in rows]


def fetch_sicilia(client, log=print, budget=None, known=()):
    throttle = getattr(client, "set_host_throttle", None)
    if throttle:
        throttle(SIC_HOST, SIC_INTERVAL)

    def read(ced):
        return parse_sicilia(client.get_text(SIC_PAGE.format(ced), FEED, "sicilia-{0}".format(ced),
                                             headers={"Accept": "text/html"}), ced)
    held = {n for n, _ in known}
    top = max(held, default=SIC_FIRST - 1)
    late = [n for n in range(max(SIC_FIRST, top - SIC_LATE), top) if n not in held]  # a page that came after its turn
    acts, misses, n = [], 0, top
    while late or misses < SIC_MISSES:
        if budget is not None and budget.exhausted():
            log(budget.disclose("Sicilia bills", len(acts)))
            return acts, 1
        past = bool(late)
        if past:
            ced = late.pop(0)
        else:
            n += 1
            ced = n
        a = None
        try:
            with _single_attempts(client):      # a number with no page answers 500, which the client would ask again
                a = read(ced)
        except FetchError as e:
            if getattr(e.cause, "code", None) != 500:
                raise
        if a:
            acts.append(a)
        if not past:
            misses = 0 if a else misses + 1
    if not held and not acts:
        raise ValueError("Sicilia: no bill page answers")
    for ced in [k for k, done in known if not done][:SIC_REREAD]:
        if budget is not None and budget.exhausted():
            break
        try:
            a = read(ced)
        except FetchError as e:
            log("  [gap] Sicilia: bill page {0} not read again ({1})".format(ced, str(e.cause)[:80]))
            return acts, 1
        if a:
            acts.append(a)
    return acts, 0


FETCH = {"sic": fetch_sicilia, "vda": fetch_valledaosta, "emr": fetch_emilia, "fvg": fetch_friuli, "bas": fetch_basilicata, "pug": fetch_puglia, "pie": fetch_piemonte, "lom": fetch_lombardia, "tn": fetch_trento, "cam": fetch_campania,
         "mar": fetch_marche, "laz": fetch_lazio, "tos": fetch_toscana, "abr": fetch_abruzzo,
         "sar": fetch_sardegna}


def reclassify(conn, tax, watch_path=None):
    wl = empty_watchlist()
    n = 0
    for r in conn.execute("SELECT act_key, title, subject FROM it_reg_acts").fetchall():
        res = classify(tax, wl, {"key": r[0], "title": r[1], "subject": r[2]}, watch_path)
        conn.execute("UPDATE it_reg_acts SET areas=?, matched_terms=?, tier=? WHERE act_key=?",
                     (it_store.dumps(res.issue_areas),
                      it_store.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
                      res.tier, r[0]))
        n += 1
    conn.commit()
    print("it-regions: reclassified {0} regional act(s)".format(n))


def summary(conn):
    for region in ORDER:
        row = conn.execute("SELECT COUNT(*), SUM(CASE WHEN areas NOT IN ('[]','[11]') THEN 1 "
                           "ELSE 0 END), MAX(presented) FROM it_reg_acts WHERE region=?",
                           (region,)).fetchone()
        print("it-regions: {0}: {1} act(s) stored, {2} on our ground, newest presented {3}".format(
            REGIONS[region], row[0], row[1] or 0, row[2] or "-"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--region", nargs="*", choices=ORDER, help="default: every council")
    ap.add_argument("--reclassify", action="store_true")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--dry-run", action="store_true",
                    help="read each council once, print what was parsed, store nothing")
    args = ap.parse_args(argv)
    # robots.txt asked on THIS run, per host, before any request
    # (src/robots_guard). A refusal raises RobotsRefused, a FetchError, so
    # the council becomes a "not read" gap below and the run goes on.
    # Cookies kept for the run: Abruzzo's next page of results lives in the
    # server's session (fetch_abruzzo). Nothing is stored between runs. No
    # host read here is behind an in-country route.
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=tls_context()),
                                         urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    client = GuardedClient(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), opener=opener), FEED)
    today = datetime.date.today().isoformat()
    regions = args.region or list(ORDER)
    if args.dry_run:
        for region in regions:
            try:
                acts, _ = FETCH[region](client, budget=drain.Budget(60))
            except (FetchError, ValueError, KeyError, TypeError, ET.ParseError) as e:
                print("it-regions: {0}: FAILED {1}".format(REGIONS[region], e))
                continue
            newest = max((a["presented"] or "" for a in acts), default="-")
            print("it-regions: {0}: {1} act(s), newest presented {2}".format(
                REGIONS[region], len(acts), newest))
        return 0
    if not os.path.exists(TAXONOMY_IT):
        print("it-regions: config/taxonomy-it.yaml is missing; nothing classified")
        return 1
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(TAXONOMY_IT, country=TAXONOMY_COUNTRY)
    print("it-regions: taxonomy taxonomy-it.yaml (v{0})".format(tax.version))
    if args.reclassify:
        reclassify(conn, tax)
        summary(conn)
        conn.close()
        return 0
    wl = empty_watchlist()
    budget = drain.Budget(args.budget_seconds)
    gaps = 0
    if not args.region:
        regions = rotation.order(conn, FEED, regions)   # fair turns (src/rotation.py)
    for region in regions:
        if budget.exhausted():
            print(budget.disclose("councils", regions.index(region)))
            _gap(conn, today, "{0}: time budget spent before it was read".format(REGIONS[region]))
            gaps += 1
            continue
        rotation.tried(conn, FEED, region, today)
        try:
            more = {"known": sicilia_known(conn)} if region == "sic" else {}
            acts, g = FETCH[region](client, budget=budget, **more)
        except (FetchError, ValueError, KeyError, TypeError, ET.ParseError) as e:
            _gap(conn, today, "{0}: not read ({1})".format(REGIONS[region], str(e)[:200]))
            gaps += 1
            continue
        if g:
            _gap(conn, today, "{0}: read in part (time budget, or a page that did not answer)".format(REGIONS[region]))
        gaps += g
        if not acts and not (region == "sic" and more["known"]):      # nothing new, and nothing left open
            _gap(conn, today, "{0}: the source answered with no acts".format(REGIONS[region]))
            gaps += 1
            continue
        n, ours, new, moved = store_all(conn, acts, tax, wl, today)
        print("it-regions: {0}: {1} act(s) read, {2} on our ground, {3} new to the store, "
              "{4} with a changed status".format(REGIONS[region], n, ours, new, moved))
    summary(conn)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
