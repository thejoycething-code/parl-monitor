#!/usr/bin/env python3
"""Italian Parliament, phase 1: bills of both chambers, the recorded votes of
the Senato and the Camera dei Deputati, and every member's position on the
votes on our ground (docs/italy-scope.md).

    python3 tools/it_rollcalls.py                    # the weekly pull
    python3 tools/it_rollcalls.py --reclassify       # offline, after a taxonomy change
    python3 tools/it_rollcalls.py --dry-run          # one live query each, store nothing

SOURCES, both open and keyless, probed 9 October 2026:

  * dati.senato.it/sparql, the Senate's own Virtuoso endpoint. It carries
    EVERY bill of the legislature, the Camera's readings included (3,159 C.
    and 2,092 S. readings in the 19th), each with the Senate library's TESEO
    subject terms, and every Senate vote with every senator's position and
    the bill it was on. Virtuoso caps an answer at 10,000 rows and refuses an
    ORDER BY ... OFFSET past that cap (HTTP 500), so every large query here
    is cut into ranges by a numeric field instead of paged.
  * Openpolis (service.opdm.openpolis.io/api-openparlamento/v1), for the
    Camera's votes. The Camera's own SPARQL endpoint (dati.camera.it/sparql)
    answered 502 all day and its download portal sits behind a reCAPTCHA,
    which we do not pass. Openpolis keeps the Camera's own vote identifiers
    ('vs19_723_001'), so the day dati.camera.it answers, the source can be
    swapped without re-keying a single row.

CLASSIFICATION. The English taxonomy is blind to Italian: measured on
9 October 2026 it matched 0 of 8,411 bill titles and 0 of 28,150 votes of
the 19th legislature. The Italian term list is a proposal awaiting
Christopher (docs/italy-scope.md), so this collector reads
config/taxonomy-it.yaml when it exists and the English file until then, plus
config/watchlist-it.yaml BY BILL KEY. Run --reclassify once the Italian file
lands: positions for every vote it brings onto our ground follow on the next
run, because a division on our ground with positions_fetched = 0 is fetched.

A VOTE INHERITS ITS BILL'S AREAS. Neither chamber's vote label says what the
vote was about ('Em. 1.1', 'Votazione finale', 'ODG 9/2886/76'); the bill
does. The Senate names the bill on every vote (osr:oggetto). The Camera's
vote titles do in most years ('... DDL n. 0887', 'Ordine del giorno
9/887/19'), but since 2025 its amendment titles are bare ('EM 19.7 -
Votazione'). Those take the bill of the nearest titled vote in the same
sitting (forward for amendments and articles, which precede the bill's
orders of the day; backward for a final vote, which follows them), and say
so in bill_inferred. Motions and resolutions take no bill.

IT2: THE CAMERA'S OWN SERVICE AS BACKUP, OR MAIN WHEN QUICKER (Chris,
10 October 2026). dati.camera.it/sparql answered on 10 October 2026 (0.3 s
a query; it was down for two hours on the 9th), with every Camera vote of
the 19th legislature, totals, and every deputy's vote as an ocd:voto
record. It keys votes exactly as Openpolis does ('vs19_723_001'), so
nothing is re-keyed whichever source a row came from. IT_CAMERA_SOURCE
chooses: 'auto' (the default), 'openpolis' or 'camera'.

  * The vote LIST: Openpolis first (it was two days ahead of the Camera on
    9 October); if Openpolis refuses, the same window is read from
    dati.camera.it by month. With 'camera', dati.camera.it only.
  * POSITIONS: dati.camera.it answers a vote's positions in about 0.3 s
    against Openpolis's 2 to 4, ten times quicker, but it records a deputy
    on mission and an absent one alike ("Non ha votato", stored 'absent'),
    where Openpolis says which ('mission' / 'absent'). So 'auto' reads
    votes ON OUR GROUND from Openpolis first (the richer record) and the
    X15 backlog of votes OFF our ground from dati.camera.it first (the
    quicker), each falling back to the other; a vote Openpolis still shows
    all 'SEC' is taken from dati.camera.it when the Camera has published it.
    `positions_source` records which. The Camera names deputies, not
    Openpolis memberships: each is matched to its Openpolis key by name
    (accents and apostrophes folded, word order ignored) and its Camera ID
    kept in it_members.camera_id; one that matches no member, or two, is
    keyed 'CD:<Camera ID>', never guessed.

THE SENATE REFUSING US (21 October 2026). From 09:50 UTC that day CloudFront
answered 403 to every request from our address, on dati.senato.it and
www.senato.it alike (the block comment above SENATO_HOST says how it was
measured). The Senate's endpoint is now paced (SENATO_INTERVAL), the run
stops asking it after a refusal (SenatoGate, one gap; three in a row until
22 October), and Senate votes and positions come from Openpolis's open API meanwhile, under
the Senate's own vote identifiers (openpolis_senate_votes,
senate_positions; positions_source 'senato' or 'openpolis'). Bills (both
chambers' readings, with TESEO) have no second source: while the Senate
refuses they are not refreshed, and that is a gap.

THE SENATE AS PRIMARY AGAIN (22 October 2026: Chris, 'Action 1'). The
Senate's webmaster replied on 22 October: our address was never blocked;
their bot control had for a while refused many connections from Google's
subnets, and their advice is to keep a low request rate and call from our
own public address, which we do. dati.senato.it/robots.txt answered 303,
not 403, that day. So the Senate's own open data is the first source of
everything above again, at the same pace (SENATO_INTERVAL, now applied by
sparql() itself, whichever collector calls it), and the FIRST refusal now
closes it for the run and, in a Mini job, for the job's later steps
(SENATO_REFUSALS_TO_STOP; SenatoGate closes the host in src/http's
breaker too). Openpolis is read for the Senate only once it has refused.

OMNIBUS. TESEO classifies a bill as a whole ('Generale') and article by
article ('Articoli'). Only the general terms are used: the article terms of
a single budget law span half the thesaurus, and they put 243 Camera votes
on the 2024 budget onto our ground in the first measurement.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, filter as filt, it_store  # noqa: E402
from src import sweep  # noqa: E402  (daily sweeps, 16 December 2026)
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "it-rollcalls"
LEGISLATURE = 19
SENATO_SPARQL = "https://dati.senato.it/sparql"
# IT2: the Camera's own SPARQL endpoint (see the module docstring).
CAMERA_SPARQL = "https://dati.camera.it/sparql"
CAMERA_SOURCES = ("auto", "openpolis", "camera")
# The 19th legislature's first Camera sitting; the first run reads from here.
# Earlier legislatures for the history backfill (23 October 2026: Chris,
# "backfill everyone back to 2010"), each with its last day so a month
# window never runs past it. Asked live that day: Openpolis lists the 18th's
# Camera votes (7,716) and none of the 17th's, so the 16th and 17th are read
# from dati.camera.it (IT_CAMERA_SOURCE=camera).
CAMERA_LEGISLATURE_START = {16: "2008-04-29", 17: "2013-03-15", 18: "2018-03-23",
                            19: "2022-10-13"}
CAMERA_LEGISLATURE_END = {16: "2013-03-14", 17: "2018-03-22", 18: "2022-10-12"}
OPENPOLIS = "https://service.opdm.openpolis.io/api-openparlamento/v1/{0}/"
TAXONOMY_IT = os.path.join(ROOT, "config", "taxonomy-it.yaml")
TAXONOMY_EN = os.path.join(ROOT, "config", "taxonomy.yaml")
# The country this collector matches for: a shared language list
# (taxonomy-es, -pt, -nl, -it, -fr, -atch) tags a country's own terms
# [only: ...] and filter.load_taxonomy keeps only ours (10 October 2026).
TAXONOMY_COUNTRY = "it"
BUDGET_S = drain.DEFAULT_S
# Migration is collated, never campaigned (src/partner.py HIDDEN_AREAS).
HIDDEN_AREAS = (11,)
# Virtuoso's answer cap. A range that comes back this full may be truncated:
# it is a gap, never silently accepted.
SPARQL_CAP = 10000
BILL_RANGE = 400       # idFase values per bill query (about 400 rows, 1 s)
SITTING_RANGE = 25     # Senate sittings per vote query (about 450 votes)
# Camera votes are re-read for this many days behind the newest one stored:
# Openpolis publishes a vote the night after, with positions still 'SEC'
# until the Camera's own record arrives (seen on vs19_723_001, 9 October).
CAMERA_LOOKBACK_DAYS = 14
OPENPOLIS_PAGE = 500   # the API's maximum page size

# The Senate's position predicates. osr:votante and osr:presente are
# supersets of these and are not read; a senator on none of them was absent.
SENATE_POSITIONS = {"favorevole": "aye", "contrario": "no", "astenuto": "abstain",
                    "presenteNonVotante": "present", "richiedenteNonVotante": "present",
                    "inCongedoMissione": "mission"}
CAMERA_POSITIONS = {"AYE": "aye", "NO": "no", "ABST": "abstain", "PRES": "present",
                    "MIS": "mission", "ABSE": "absent", "SEC": "secret"}
# Openpolis's codes on a SENATE vote, mapped so that a row reads exactly as
# the Senate's own would (SENATE_POSITIONS): 'PNV' is presenteNonVotante,
# 'RNV' richiedenteNonVotante. An absent senator ('ABSE') and the presiding
# one ('PRES') have no row in the Senate's data, so none here either.
# Measured on 19-232-24 (21 October 2026): 190 rows, all 190 equal to the
# Senate's own.
OPENPOLIS_SENATE_POSITIONS = {"AYE": "aye", "NO": "no", "ABST": "abstain", "PNV": "present",
                              "RNV": "present", "MIS": "mission"}

# --- the Senate's endpoint refusing us (21 October 2026) -------------------------
#
# WHAT HAPPENED. dati.senato.it and www.senato.it sit behind one CloudFront
# distribution. On 21 October 2026 the Mini's it-weekly asked the Senate's
# SPARQL endpoint for 399 votes' positions between 09:40:25 and 09:50:27
# UTC (about 40 a minute: the client-wide 0.2 s throttle plus the
# endpoint's own answer time), and from 09:50:28 every request was refused:
# HTTP 403 from CloudFront ("x-cache: Error from cloudfront") with the
# Senate's own "Pagina non accessibile" page. The run then asked 481 more
# times, each refused, each a [gap] line. Two and a half hours later EVERY
# path on both hosts, robots.txt and the home page included, still answered
# 403 to our public address (the laptop and the Mini share it), with our
# honest User-Agent and with curl's own alike: not a User-Agent rule and
# not a changed URL, but the address being refused, most likely a rate rule
# tripped by the burst. Runs at 22 to 31 requests a minute (10, 12 and 19
# October) were never refused. The laptop met the same refusal on the
# afternoon of 20 October (src/secondary_leg_sources/it.py). Nothing here
# tries to get past it.
# 22 October 2026, the Senate's webmaster: our address was never blocked;
# their bot control had refused many connections from Google's subnets in
# that window. Keep the rate low (we do) and call from our own public
# address (we do). The Senate is the primary source again (module docstring).
#
# WHAT THIS COLLECTOR DOES ABOUT IT.
#   * PACE: dati.senato.it is asked at most once every SENATO_INTERVAL
#     seconds (24 a minute, under the rate of every run never refused).
#   * STOP: SenatoGate counts refusals (401, 403, 429) in a row; at
#     SENATO_REFUSALS_TO_STOP the host is not asked again this run, and
#     ONE [gap] line says so. A run against a refusing host now costs it
#     one request, not five hundred (three until 22 October).
#   * THE LEGITIMATE ALTERNATIVE: Openpolis, whose open API
#     (src/robots_guard.DOCUMENTED_APIS) already carries the Camera's
#     votes, carries the Senate's too, under the SAME identifiers
#     ('19-284-89' is <dati.senato.it/votazione/19-284-89>): every vote
#     with every senator's vote, and the bills it was on ('S.824'). ONLY
#     with the Senate's endpoint closed (it is the primary source again
#     since 22 October 2026), positions and the list of new votes
#     come from there (positions_source 'openpolis'; 'senato' when the
#     Senate answered). Openpolis names senators by their registry names
#     ('Sebastiano Musumeci', where the Senate says 'Nello Musumeci'):
#     SenatorNames matches them to the Senate's own keys, and a senator it
#     cannot match to exactly one is keyed 'SO:<Openpolis ID>', never
#     guessed. Without the Senate's endpoint the senators come from the
#     store and the bills are not refreshed (a gap: they are the Senate's).
#   * A failing source in the positions loop (either chamber) stops the
#     loop after POSITIONS_FAILURES_TO_STOP failures in a row with one gap;
#     what is left is read next run.
SENATO_HOST = "dati.senato.it"
SENATO_INTERVAL = 2.5
# 22 October 2026 (Chris, 'Action 1'): the Senate is the primary source again
# (the webmaster's reply, docs/italy-scope.md) and is not asked twice after a
# refusal: stop at the FIRST one (was three, 21 October).
SENATO_REFUSALS_TO_STOP = 1
POSITIONS_FAILURES_TO_STOP = 5
REFUSAL_STATUS = (401, 403, 429)


def _status(exc):
    """The HTTP status a FetchError carries, else None."""
    code = getattr(getattr(exc, "cause", None), "code", None)
    if isinstance(code, int):
        return code
    hit = re.search(r"HTTP Error (\d{3})", str(exc))
    return int(hit.group(1)) if hit else None


class SenatoClosed(FetchError):
    """dati.senato.it was not asked: it refused us earlier in this run."""

    def __init__(self, url, feed, slug, reason):
        super().__init__(url, feed, slug, 0, reason)
        self.reason = reason

    def __str__(self):
        return self.reason


class SenatoGate:
    """Refusals of dati.senato.it in a row, for one run's client. Closed
    after `limit` of them: every later Senate query raises SenatoClosed
    without a request. Any other outcome resets the count."""

    def __init__(self, limit=SENATO_REFUSALS_TO_STOP):
        self.limit = limit
        self.in_a_row = 0
        self.closed = None          # the reason, once closed
        self.skipped = 0

    def check(self, url, slug):
        if self.closed:
            self.skipped += 1
            raise SenatoClosed(url, FEED, slug, self.closed)

    def ok(self):
        self.in_a_row = 0

    def failed(self, exc):
        """Count a failure; True when it is the one that closed the gate."""
        status = _status(exc)
        if status not in REFUSAL_STATUS:
            self.in_a_row = 0
            return False
        self.in_a_row += 1
        if self.in_a_row >= self.limit and not self.closed:
            self.closed = ("dati.senato.it refused {0} request(s) in a row (HTTP {1}); not "
                           "asked again this run".format(self.in_a_row, status))
            return True
        return False

    def close_client_host(self, client):
        """Close dati.senato.it in the client's own breaker as well (22 October
        2026), so the other Senate readers of the run (the atti del Governo,
        the amendment idFase) and, through PM_HOST_BREAKER, the job's later
        steps do not ask it again either."""
        close = getattr(client, "close_host", None)
        if self.closed and callable(close):
            close(SENATO_HOST, self.closed)

    def summary(self):
        return "{0}; {1} Senate quer(ies) not sent".format(self.closed, self.skipped)


_GATES = {}


def senato_gate(client):
    """The gate of this client (a run uses one client)."""
    held = _GATES.get(id(client))
    if held is None or held[0] is not client:
        held = (client, SenatoGate())
        _GATES[id(client)] = held
    return held[1]


# --- SPARQL ------------------------------------------------------------------

def sparql(client, query, slug, endpoint=SENATO_SPARQL):
    """Rows of a SELECT as plain {var: value} dicts. The Senate's answers carry
    raw control characters inside some titles, which strict JSON refuses.
    `endpoint` is the Senate's by default; IT2 passes the Camera's."""
    url = endpoint + "?" + urllib.parse.urlencode(
        {"query": query, "format": "application/sparql-results+json"})
    if endpoint != SENATO_SPARQL:
        raw = client.get_bytes(url, FEED, slug)
    else:
        gate = senato_gate(client)
        gate.check(url, slug)
        # 22 October 2026: the pace is the Senate's whoever asks (the weekly,
        # the daily briefs, the day sweep), never faster than SENATO_INTERVAL.
        pace = getattr(client, "set_host_throttle", None)
        if callable(pace):
            pace(SENATO_HOST, SENATO_INTERVAL)
        try:
            raw = client.get_bytes(url, FEED, slug)
        except FetchError as exc:
            if gate.failed(exc):
                gate.close_client_host(client)
            raise
        gate.ok()
    data = json.loads(raw.decode("utf-8"), strict=False)
    return [{k: v.get("value") for k, v in b.items()}
            for b in (data.get("results") or {}).get("bindings") or []]


PREFIXES = ("PREFIX osr: <http://dati.senato.it/osr/>\n"
            "PREFIX ocd: <http://dati.camera.it/ocd/>\n"
            "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
            "PREFIX dc: <http://purl.org/dc/terms/>\n"
            "PREFIX skos: <http://www.w3.org/2004/02/skos/core#>\n")


def q_bill_range(leg):
    return PREFIXES + ("SELECT (MIN(?f) AS ?lo) (MAX(?f) AS ?hi) WHERE {{ ?d a osr:Ddl ; "
                       "osr:legislatura {0} ; osr:idFase ?f }}").format(int(leg))


def q_bills(leg, lo, hi):
    return PREFIXES + """SELECT ?d ?fase ?iddl ?titolo ?breve ?natura ?iniz ?pres ?stato ?statodata ?nlegge ?dlegge WHERE {{
 ?d a osr:Ddl ; osr:legislatura {0} ; osr:idFase ?f ; osr:fase ?fase ; osr:titolo ?titolo .
 OPTIONAL {{ ?d osr:idDdl ?iddl }} OPTIONAL {{ ?d osr:titoloBreve ?breve }}
 OPTIONAL {{ ?d osr:natura ?natura }} OPTIONAL {{ ?d osr:descrIniziativa ?iniz }}
 OPTIONAL {{ ?d osr:dataPresentazione ?pres }} OPTIONAL {{ ?d osr:statoDdl ?stato }}
 OPTIONAL {{ ?d osr:dataStatoDdl ?statodata }} OPTIONAL {{ ?d osr:numeroLegge ?nlegge }}
 OPTIONAL {{ ?d osr:dataLegge ?dlegge }}
 FILTER(?f >= {1} && ?f < {2}) }} LIMIT {3}""".format(int(leg), int(lo), int(hi), SPARQL_CAP)


def q_teseo(leg, lo, hi):
    return PREFIXES + """SELECT DISTINCT ?d ?label WHERE {{
 ?d a osr:Ddl ; osr:legislatura {0} ; osr:idFase ?f ; osr:classificazione ?c .
 ?c osr:livello ?liv ; dc:subject ?t . ?t skos:prefLabel ?label
 FILTER(?f >= {1} && ?f < {2} && STR(?liv) = "Generale") }} LIMIT {3}""".format(int(leg), int(lo), int(hi), SPARQL_CAP)


def q_senators(leg):
    return PREFIXES + """SELECT DISTINCT ?s ?name ?inizio ?fine ?grp WHERE {{
 ?s a osr:Senatore ; rdfs:label ?name ; ocd:aderisce ?a .
 ?a osr:legislatura {0} ; osr:inizio ?inizio ; osr:gruppo ?g .
 OPTIONAL {{ ?a osr:fine ?fine }}
 OPTIONAL {{ ?g osr:denominazione ?dn . ?dn osr:titoloBreve ?grp FILTER NOT EXISTS {{ ?dn osr:fine ?x }} }}
}} LIMIT {1}""".format(int(leg), SPARQL_CAP)


def q_senate_votes(leg, lo, hi):
    return PREFIXES + """SELECT ?v ?label ?num ?date ?esito ?fav ?con ?ast ?fase WHERE {{
 ?v a osr:Votazione ; osr:legislatura {0} ; osr:seduta ?s ; rdfs:label ?label .
 ?s osr:numeroSeduta ?num ; osr:dataSeduta ?date .
 OPTIONAL {{ ?v osr:esito ?esito }} OPTIONAL {{ ?v osr:favorevoli ?fav }}
 OPTIONAL {{ ?v osr:contrari ?con }} OPTIONAL {{ ?v osr:astenuti ?ast }}
 OPTIONAL {{ ?v osr:oggetto ?o . ?o osr:relativoA ?atto . ?atto osr:fase ?fase }}
 FILTER(?num >= {1} && ?num < {2}) }} LIMIT {3}""".format(int(leg), int(lo), int(hi), SPARQL_CAP)


def q_senate_max_sitting(leg):
    return PREFIXES + ("SELECT (MAX(?n) AS ?hi) WHERE {{ ?s a osr:SedutaAssemblea ; "
                       "osr:legislatura {0} ; osr:numeroSeduta ?n }}").format(int(leg))


def q_senate_positions(vote_id):
    """vote_id: '19-232-24'. The IRI is an identifier, written in SPARQL's
    angle brackets, never fetched (the dataset's IRIs are http://)."""
    preds = ", ".join("osr:" + p for p in SENATE_POSITIONS)
    return PREFIXES + ("SELECT ?p ?s WHERE {{ <http://dati.senato.it/votazione/{0}> ?p ?s "
                       "FILTER(?p IN ({1})) }} LIMIT {2}").format(vote_id, preds, SPARQL_CAP)


# --- the Camera's own endpoint (IT2) ---------------------------------------------

CAMERA_PREFIXES = ("PREFIX ocd: <http://dati.camera.it/ocd/>\n"
                   "PREFIX dc: <http://purl.org/dc/elements/1.1/>\n"
                   "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n")
# An identifier in SPARQL's angle brackets, never fetched.
CAMERA_VOTE_IRI = "<http://dati.camera.it/ocd/votazione.rdf/{0}>"


def q_camera_votes(leg, lo, hi):
    """Camera votes dated lo <= date < hi (YYYYMMDD strings). Every resource
    is typed twice, hence DISTINCT. The range is two FILTERs, never one with
    '&&': the Camera's web firewall answers a query holding both '&&' and
    '<' with a 'Request Rejected' page (measured 10 October 2026)."""
    return CAMERA_PREFIXES + """SELECT DISTINCT ?v ?date ?title ?desc ?fin ?seg ?fav ?con ?ast ?appr WHERE {{
 ?v a ocd:votazione ; ocd:rif_leg <http://dati.camera.it/ocd/legislatura.rdf/repubblica_{0}> ;
    dc:date ?date ; dc:title ?title .
 OPTIONAL {{ ?v dc:description ?desc }} OPTIONAL {{ ?v ocd:votazioneFinale ?fin }}
 OPTIONAL {{ ?v ocd:votazioneSegreta ?seg }} OPTIONAL {{ ?v ocd:favorevoli ?fav }}
 OPTIONAL {{ ?v ocd:contrari ?con }} OPTIONAL {{ ?v ocd:astenuti ?ast }}
 OPTIONAL {{ ?v ocd:approvato ?appr }}
 FILTER(?date >= "{1}") FILTER(?date < "{2}") }} LIMIT {3}""".format(int(leg), lo, hi, SPARQL_CAP)


def q_camera_positions(ident):
    """Every deputy's ocd:voto on one vote ('vs19_147_041')."""
    return CAMERA_PREFIXES + """SELECT DISTINCT ?dep ?label ?type ?grp WHERE {{
 ?voto a ocd:voto ; ocd:rif_votazione {0} ; ocd:rif_deputato ?dep ; dc:type ?type .
 OPTIONAL {{ ?voto rdfs:label ?label }} OPTIONAL {{ ?voto ocd:siglaGruppo ?grp }}
}} LIMIT {1}""".format(CAMERA_VOTE_IRI.format(ident), SPARQL_CAP)


# dc:type of an ocd:voto, measured 10 October 2026. "Non ha votato" covers
# both the absent and those on mission; "Ha votato" is a secret ballot.
CAMERA_SPARQL_POSITIONS = {"favorevole": "aye", "contrario": "no", "astensione": "abstain",
                           "astenuto": "abstain", "non ha votato": "absent",
                           "ha votato": "secret", "presidente": "present",
                           "in missione": "mission"}
_GENERIC_TITLE = re.compile(r"^\s*votazione(?:\s+finale)?\s*$", re.I)


def camera_sparql_title(title, desc):
    """The vote's title as Openpolis writes it: the description, then the
    Camera's title unless that is only 'Votazione' / 'Votazione finale'.
    vs19_147_041 -> 'Ordine del giorno n. 9/887 E ABB./19 ZAN ALESSANDRO
    (PD-IDP) - Votazione Ordine del giorno 9/887 E ABB./19 PDL n. 0887';
    vs19_723_001 -> 'PDL 2822-B - VOTO FINALE'."""
    parts = []
    for p in ((desc or "").strip(), (title or "").strip()):
        p = re.sub(r"\s+", " ", p)
        if p and p not in parts and not (p is not None and _GENERIC_TITLE.match(p) and parts):
            parts.append(p)
    return " - ".join(parts)


def _camera_ident(uri):
    hit = re.search(r"/votazione\.rdf/(vs\d+_\d+_\d+)$", uri or "")
    return hit.group(1) if hit else None


def parse_camera_sparql_list(rows, leg=LEGISLATURE):
    """dati.camera.it rows -> the dicts parse_camera_list makes from
    Openpolis, plus the totals (which Openpolis gives only per vote)."""
    out = {}
    for r in rows or []:
        ident = _camera_ident(r.get("v"))
        hit = re.match(r"^vs\d+_(\d+)_(\d+)$", ident or "")
        if not hit:
            continue
        raw = (r.get("date") or "")[:8]
        date = "{0}-{1}-{2}".format(raw[:4], raw[4:6], raw[6:8]) if len(raw) == 8 else None
        d = out.setdefault(ident, {
            "key": "camera-" + ident, "ident": ident, "chamber": "camera",
            "legislature": int(leg), "sitting": int(hit.group(1)), "number": int(hit.group(2)),
            "date": date, "title": camera_sparql_title(r.get("title"), r.get("desc")),
            "is_final": int(r.get("fin") == "1"), "is_secret": r.get("seg") == "1",
            "outcome": {"1": "Approvata", "0": "Respinta"}.get(r.get("appr")),
            "ayes": _int(r.get("fav")), "noes": _int(r.get("con")),
            "abstentions": _int(r.get("ast"))})
        if not d["title"] and (r.get("title") or r.get("desc")):
            d["title"] = camera_sparql_title(r.get("title"), r.get("desc"))
    return sorted(out.values(), key=lambda v: (v["date"] or "", v["sitting"], v["number"]),
                  reverse=True)


def parse_camera_sparql_positions(rows):
    """[(camera_id, name, grp, position)] from q_camera_positions rows. The
    label reads 'CUPERLO GIANNI (PD-IDP) ha votato favorevole'."""
    out = {}
    for r in rows or []:
        hit = re.search(r"/deputato\.rdf/d(\d+)_\d+$", r.get("dep") or "")
        if not hit:
            continue
        label = r.get("label") or ""
        name = re.split(r"\s+\(|\s+ha votato|\s+non ha votato", label, 1)[0].strip() or None
        kind = (r.get("type") or "").strip().lower()
        out[hit.group(1)] = (hit.group(1), name, r.get("grp"),
                             CAMERA_SPARQL_POSITIONS.get(kind, kind or None))
    return sorted(out.values())


def name_tokens(name):
    """'CUPERLO GIANNI' and 'Gianni Cuperlo' -> ('CUPERLO', 'GIANNI'):
    accents folded, apostrophes and hyphens dropped, order ignored."""
    import unicodedata
    text = unicodedata.normalize("NFKD", name or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"['’`]", "", text).replace("-", " ").upper()
    return tuple(sorted(t for t in re.split(r"\s+", text) if t))


class CameraNames:
    """Matches dati.camera.it deputies to the Openpolis member keys already
    stored. By Camera ID first (once matched, kept in it_members.camera_id),
    then by the whole name, then by surname within the group; an ambiguous
    or unknown deputy gets 'CD:<Camera ID>'.

    Why three steps: the two sources name 5 per cent of deputies differently
    (measured on vs19_147_041, 10 October 2026: 379 of 399 matched whole).
    The Camera prints the name in use ('CUPERLO GIANNI', 'BICCHIELLI PINO'),
    Openpolis the registry name ('Giovanni Cuperlo', 'Giuseppe Bicchielli')
    or more given names ('Andrea Giorgio Felice Maria Orsini'). The Camera
    label leads with the surname, so an Openpolis member whose last name
    word appears in the label, in the same group, and who is the only such
    member, is the deputy."""

    def __init__(self, conn):
        self.by_id, by_name, self.members = {}, {}, []
        for key, name, cid, grp in conn.execute(
                "SELECT member_key, name, camera_id, grp FROM it_members WHERE chamber='camera'"):
            # Only an Openpolis key is remembered by Camera ID: a 'CD:' key is
            # a stopgap, and the deputy is matched again once Openpolis has them.
            if cid and key.startswith("C:"):
                self.by_id[cid] = key
            if key.startswith("C:") and name:
                toks = name_tokens(name)
                by_name.setdefault(toks, set()).add(key)
                last = name_tokens(name.split()[-1])
                self.members.append((key, last[-1] if last else None, grp))
        self.by_name = {k: next(iter(v)) for k, v in by_name.items() if len(v) == 1}

    def _by_surname(self, name, grp):
        toks = set(name_tokens(name))
        hits = [k for k, last, g in self.members if last and last in toks]
        if grp:
            same = [k for k in hits if k in {m for m, _l, g in self.members if g == grp}]
            if len(same) == 1:
                return same[0]
        return hits[0] if len(hits) == 1 else None

    def resolve(self, camera_id, name, grp=None):
        """(member_key, matched): matched False for a 'CD:' key."""
        if camera_id in self.by_id:
            return self.by_id[camera_id], True
        key = self.by_name.get(name_tokens(name)) if name else None
        if not key and name:
            key = self._by_surname(name, grp)
        if key:
            self.by_id[camera_id] = key
            return key, True
        return "CD:" + camera_id, False


class SenatorNames:
    """Matches Openpolis's senators to the Senate's own keys ('S:<id>'),
    21 October 2026. By the whole name first; then by the family name, when
    exactly one senator's name holds all its words; then, among several, by
    a given name too. Anything else is 'SO:<Openpolis ID>', never guessed.

    Why: Openpolis gives the registry name ('Sebastiano Musumeci', 'Susanna
    Camusso', 'Salvatore Domenico Antonio Pogliese') where the Senate gives
    the name in use ('Nello Musumeci', 'Susanna Lina Giulia Camusso', 'Salvo
    Pogliese'). On 19-232-24 194 of 205 matched whole and the other 11 by
    family name, and the positions so keyed equalled the Senate's own."""

    def __init__(self, members):
        self.tokens = {k: set(name_tokens(m.get("name"))) for k, m in (members or {}).items()
                       if k.startswith("S:") and m.get("name")}
        self.by_id = {}

    def resolve(self, op_id, given, family):
        """(member_key, matched)."""
        if op_id in self.by_id:
            return self.by_id[op_id], True
        full = set(name_tokens(" ".join(x for x in (given, family) if x)))
        hits = [k for k, t in self.tokens.items() if full and t == full]
        if len(hits) != 1:
            fam = set(name_tokens(family))
            hits = [k for k, t in self.tokens.items() if fam and fam <= t]
            if len(hits) > 1:
                giv = set(name_tokens(given))
                hits = [k for k in hits if giv & self.tokens[k]]
        if len(hits) == 1:
            self.by_id[op_id] = hits[0]
            return hits[0], True
        return "SO:{0}".format(op_id), False


# --- parsing (pure) ------------------------------------------------------------

_TESEO_ACCENT = {"A": "à", "E": "è", "I": "ì", "O": "ò", "U": "ù"}


def teseo_label(raw):
    """'LIBERTA\\' RELIGIOSA' -> 'libertà religiosa'. TESEO writes accented
    capitals as a vowel plus apostrophe; 'DELL\\' UNIONE' is an elision and
    is left alone."""
    text = re.sub(r"([AEIOU])'(?=\s|$|[,;)])", lambda m: _TESEO_ACCENT[m.group(1)], raw or "")
    return re.sub(r"\s+", " ", text).strip().lower()


def bill_key(leg, fase):
    """'C.2822-B' -> '19/C.2822-B'."""
    return "{0}/{1}".format(int(leg), (fase or "").strip())


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def parse_bills(rows, leg=LEGISLATURE):
    """{bill_key: bill}. OPTIONAL fields can repeat a row; the first value of
    each field wins and later ones only fill blanks."""
    out = {}
    for r in rows:
        fase = (r.get("fase") or "").strip()
        if not re.match(r"^[CS]\.\d", fase):
            continue
        key = bill_key(leg, fase)
        b = out.setdefault(key, {"key": key, "legislature": int(leg), "chamber": fase[0],
                                 "number": fase[2:], "uri": r.get("d"), "subjects": []})
        for field, src in (("id_ddl", "iddl"), ("title", "titolo"), ("short_title", "breve"),
                           ("nature", "natura"), ("initiative", "iniz"), ("presented", "pres"),
                           ("status", "stato"), ("status_date", "statodata")):
            if not b.get(field) and r.get(src):
                b[field] = r[src].strip()
        if not b.get("law") and r.get("nlegge"):
            year = (r.get("dlegge") or "")[:4]
            b["law"] = "Legge {0}/{1}".format(r["nlegge"], year) if year else "Legge " + r["nlegge"]
    return out


def attach_subjects(bills, rows):
    by_uri = {b["uri"]: b for b in bills.values()}
    for r in rows:
        b = by_uri.get(r.get("d"))
        label = teseo_label(r.get("label"))
        if b is not None and label and label not in b["subjects"]:
            b["subjects"].append(label)
    for b in bills.values():
        b["subjects"].sort()
    return bills


def senate_vote_key(uri):
    """'<dati.senato.it>/votazione/19-167-42' -> ('senato-19-167-42', 19, 167, 42)."""
    hit = re.search(r"/votazione/(\d+)-(\d+)-(\d+)$", uri or "")
    if not hit:
        return None
    leg, sitting, num = (int(x) for x in hit.groups())
    return "senato-{0}-{1}-{2}".format(leg, sitting, num), leg, sitting, num


def parse_senate_votes(rows):
    """{division_key: division}. A vote on a joint text names every reading
    examined with it (the 16 October 2024 surrogacy votes name S.163, S.245,
    S.475 and S.824): all of them are kept in bill_keys and all lend their
    areas; bill_key is the lowest-numbered, for display only."""
    out = {}
    for r in rows:
        k = senate_vote_key(r.get("v"))
        if not k:
            continue
        key, leg, sitting, num = k
        d = out.setdefault(key, {
            "key": key, "uri": r["v"], "chamber": "senato", "legislature": leg,
            "sitting": sitting, "number": num, "date": r.get("date"),
            "title": (r.get("label") or "").strip(), "outcome": r.get("esito"),
            "ayes": _int(r.get("fav")), "noes": _int(r.get("con")),
            "abstentions": _int(r.get("ast")), "bill_keys": [], "bill_inferred": 0})
        if r.get("fase"):
            bk = bill_key(leg, r["fase"])
            if bk not in d["bill_keys"]:
                d["bill_keys"].append(bk)
    for d in out.values():
        d["bill_keys"].sort(key=_reading_order)
        d["bill_key"] = d["bill_keys"][0] if d["bill_keys"] else None
        d["is_final"] = int("finale" in d["title"].lower())
    return out


def _reading_order(key):
    hit = re.match(r"^\d+/([CS])\.(\d+)", key or "")
    return (hit.group(1), int(hit.group(2)), key) if hit else ("", 0, key or "")


def parse_senators(rows):
    """{member_key: {name, groups [{from, to, grp}], grp}} from the group spells."""
    out = {}
    for r in rows:
        hit = re.search(r"/senatore/(\d+)$", r.get("s") or "")
        if not hit:
            continue
        key = "S:" + hit.group(1)
        m = out.setdefault(key, {"key": key, "name": (r.get("name") or "").strip(), "groups": []})
        spell = {"from": r.get("inizio"), "to": r.get("fine"), "grp": r.get("grp")}
        if spell not in m["groups"]:
            m["groups"].append(spell)
    for m in out.values():
        m["groups"].sort(key=lambda s: (s["from"] or "", s["to"] or "9999"))
        m["grp"] = m["groups"][-1]["grp"] if m["groups"] else None
    return out


def group_on(groups, date):
    """The group a senator sat in on a date, from the spells; None if unknown."""
    for s in groups or []:
        if (s.get("from") or "") <= (date or "") and (not s.get("to") or date <= s["to"]):
            return s.get("grp")
    return None


def parse_senate_positions(rows):
    """[(member_key, position)]; a senator on two lists keeps the first in
    SENATE_POSITIONS order (aye before present, never both)."""
    order = list(SENATE_POSITIONS)
    best = {}
    for r in rows:
        pred = re.sub(r"^.*/osr/", "", r.get("p") or "")
        hit = re.search(r"/senatore/(\d+)$", r.get("s") or "")
        if pred not in SENATE_POSITIONS or not hit:
            continue
        key = "S:" + hit.group(1)
        if key not in best or order.index(pred) < order.index(best[key]):
            best[key] = pred
    return sorted((k, SENATE_POSITIONS[p]) for k, p in best.items())


# --- the Camera's votes (Openpolis) ------------------------------------------

_CAMERA_BILL = (re.compile(r"\b(?:DDL|PDL|DL)\s+(?:n\.\s*)?(?:C\.\s*)?0*(\d+)(-[A-Z]+)?", re.I),
                re.compile(r"\b9/0*(\d+)(-[A-Z]+)?\b"))
_CAMERA_NO_BILL = re.compile(r"^\s*(?:Mozion|MOZ\b|Risoluzion|RIS\b|Doc\b|Question)", re.I)
_CAMERA_FORWARD = re.compile(r"^\s*(?:EM\b|Emendament|Identic|SUBEM|Subemendament|Articol|ART\b|"
                             r"MANTENIMENTO)", re.I)


def camera_own_bill(title, leg=LEGISLATURE):
    """The bill a Camera vote title names, or None. The reading suffix is
    kept ('PDL 2822-B' -> '19/C.2822-B'), the committee's '-A' is not
    ('DDL 3083-A' -> '19/C.3083'); the order-of-the-day form
    '9/887 E ABB./19' names the bill as 887."""
    for pat in _CAMERA_BILL:
        hit = pat.search(title or "")
        if hit:
            # '-A' marks the committee's text of the same reading, not a new
            # reading; '-B' (back from the Senate) is a reading of its own.
            suffix = (hit.group(2) or "").upper()
            return bill_key(leg, "C.{0}{1}".format(int(hit.group(1)), "" if suffix == "-A" else suffix))
    return None


def infer_camera_bills(votes, leg=LEGISLATURE):
    """{division_key: (bill_key, inferred)} for the votes of ONE sitting,
    given as dicts with key, number, title. See the module docstring."""
    vs = sorted(votes, key=lambda v: v["number"] or 0)
    own = [camera_own_bill(v["title"], leg) for v in vs]
    out = {}
    for i, v in enumerate(vs):
        title = v["title"] or ""
        if own[i]:
            out[v["key"]] = (own[i], 0)
        elif _CAMERA_NO_BILL.search(title):
            out[v["key"]] = (None, 0)
        else:
            rng = range(i + 1, len(vs)) if _CAMERA_FORWARD.search(title) else range(i - 1, -1, -1)
            k = next((own[j] for j in rng if own[j]), None)
            out[v["key"]] = (k, 1 if k else 0)
    return out


def parse_camera_list(results, leg=LEGISLATURE):
    out = []
    for r in results or []:
        ident = r.get("identifier") or r.get("slug")
        sitting = r.get("sitting") or {}
        if not ident or sitting.get("branch") not in (None, "C"):
            continue
        out.append({"key": "camera-" + ident, "ident": ident, "chamber": "camera",
                    "legislature": int(leg), "sitting": _int(sitting.get("number")),
                    "number": _int(r.get("number")), "date": sitting.get("date"),
                    "title": (r.get("title") or "").strip(), "is_final": int(bool(r.get("is_final"))),
                    "is_secret": bool(r.get("is_secret")), "outcome": r.get("outcome")})
    return out


def parse_camera_detail(rec):
    """(counts, [(member_key, name, grp, position)], published). published is
    False while every position is still 'SEC' on a vote that was not secret:
    Openpolis has the result but not yet the Camera's record of who voted how."""
    counts = {"ayes": _int(rec.get("n_ayes")), "noes": _int(rec.get("n_nos")),
              "abstentions": _int(rec.get("n_abstained"))}
    positions = []
    for mv in rec.get("members_votes") or []:
        m = mv.get("membership") or {}
        # Keyed on the membership's numeric ID, not its slug: a slug carries
        # the birth date and reads '...-none' until Openpolis has one
        # ('fabio-roscioli-none', 9 October 2026), so it can change.
        if m.get("id") is None:
            continue
        name = " ".join(x for x in (m.get("given_name"), m.get("family_name")) if x) or None
        grp = (mv.get("group") or {}).get("acronym")
        positions.append(("C:{0}".format(m["id"]), name, grp,
                          CAMERA_POSITIONS.get(mv.get("vote"), (mv.get("vote") or "").lower() or None)))
    published = rec.get("is_secret") or any(p[3] != "secret" for p in positions)
    return counts, positions, bool(positions) and bool(published)


# --- classification ------------------------------------------------------------

def empty_watchlist():
    """The Italian watchlist is applied by KEY (it_store.add_watch_areas), so
    the filter itself gets no title entities."""
    return filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def taxonomy_path():
    return TAXONOMY_IT if os.path.exists(TAXONOMY_IT) else TAXONOMY_EN


def on_our_ground(areas):
    return any(a not in HIDDEN_AREAS for a in (areas or []))


def classify_bill(tax, wl, b, watch_path=None):
    res = filt.filter_item(tax, wl, b.get("title") or "", b.get("short_title") or "",
                           " ; ".join(b.get("subjects") or []), title=b.get("title") or "")
    return it_store.add_watch_areas(res, b["key"], watch_path)


def _bill_areas(conn, keys):
    out = set()
    for k in keys or []:
        row = conn.execute("SELECT areas FROM it_bills WHERE bill_key=?", (k,)).fetchone()
        if row:
            out |= set(json.loads(row[0] or "[]"))
    return out


def classify_division(conn, tax, wl, title, bill_keys):
    own = filt.filter_item(tax, wl, title or "")
    return own, sorted(set(own.issue_areas or []) | _bill_areas(conn, bill_keys))


# --- storing -------------------------------------------------------------------

def store_bill(conn, b, res, today):
    conn.execute(
        "INSERT INTO it_bills (bill_key, legislature, chamber, number, id_ddl, title, short_title, "
        "nature, initiative, presented, status, status_date, law, subjects, areas, matched_terms, "
        "tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(bill_key) DO UPDATE SET id_ddl=excluded.id_ddl, title=excluded.title, "
        "short_title=excluded.short_title, nature=excluded.nature, initiative=excluded.initiative, "
        "presented=excluded.presented, status=excluded.status, status_date=excluded.status_date, "
        "law=excluded.law, subjects=excluded.subjects, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
        (b["key"], b["legislature"], b["chamber"], b["number"], b.get("id_ddl"), b.get("title"),
         b.get("short_title"), b.get("nature"), b.get("initiative"), b.get("presented"),
         b.get("status"), b.get("status_date"), b.get("law"), it_store.dumps(b.get("subjects")),
         it_store.dumps(res.issue_areas),
         it_store.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
         res.tier, today, today))


def _keys(d):
    return d.get("bill_keys") or ([d["bill_key"]] if d.get("bill_key") else [])


def store_division(conn, d, tax, wl, today):
    own, areas = classify_division(conn, tax, wl, d["title"], _keys(d))
    conn.execute(
        "INSERT INTO it_divisions (division_key, chamber, legislature, sitting, number, date, "
        "title, bill_key, bill_keys, bill_inferred, is_final, outcome, ayes, noes, abstentions, "
        "own_areas, areas, matched_terms, tier, positions_fetched, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET date=excluded.date, title=excluded.title, "
        "bill_key=excluded.bill_key, bill_keys=excluded.bill_keys, "
        "bill_inferred=excluded.bill_inferred, "
        "is_final=excluded.is_final, outcome=excluded.outcome, "
        "ayes=COALESCE(excluded.ayes, it_divisions.ayes), "
        "noes=COALESCE(excluded.noes, it_divisions.noes), "
        "abstentions=COALESCE(excluded.abstentions, it_divisions.abstentions), "
        "own_areas=excluded.own_areas, areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen",
        (d["key"], d["chamber"], d["legislature"], d.get("sitting"), d.get("number"), d.get("date"),
         d["title"], d.get("bill_key"), it_store.dumps(_keys(d)), d.get("bill_inferred") or 0,
         d.get("is_final"),
         d.get("outcome"), d.get("ayes"), d.get("noes"), d.get("abstentions"),
         it_store.dumps(own.issue_areas), it_store.dumps(areas), it_store.dumps(own.matched_terms),
         own.tier, today, today))
    return areas


def upsert_member(conn, key, chamber, name, grp, groups, today):
    conn.execute(
        "INSERT INTO it_members (member_key, chamber, name, grp, groups, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET "
        "name=COALESCE(excluded.name, it_members.name), grp=COALESCE(excluded.grp, it_members.grp), "
        "groups=COALESCE(excluded.groups, it_members.groups), last_seen=excluded.last_seen",
        (key, chamber, name, grp, json.dumps(groups, ensure_ascii=False) if groups else None,
         today, today))


def store_positions(conn, division_key, positions):
    conn.execute("DELETE FROM it_votes WHERE division_key=?", (division_key,))
    for member, position, grp in positions:
        conn.execute("INSERT OR REPLACE INTO it_votes (division_key, member_key, position, grp) "
                     "VALUES (?,?,?,?)", (division_key, member, position, grp))
    conn.execute("UPDATE it_divisions SET positions_fetched=1 WHERE division_key=?", (division_key,))


def _gap(conn, today, detail, log=print):
    log("  [gap] " + detail)
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


# --- the pulls -------------------------------------------------------------------

def pull_bills(conn, client, today, tax, wl, leg=LEGISLATURE, log=print, budget=None):
    """Every bill reading of the legislature, both chambers, re-read whole
    (which is what re-stamps last_seen). Returns (read, ours, gaps)."""
    try:
        rng = sparql(client, q_bill_range(leg), "bills-range-{0}".format(leg))
        lo, hi = int(rng[0]["lo"]), int(rng[0]["hi"])
    except (FetchError, KeyError, IndexError, TypeError, ValueError) as exc:
        _gap(conn, today, "Senate SPARQL bill range: {0}".format(exc), log)
        # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
        conn.commit()
        return 0, 0, 1
    read = ours = gaps = 0
    for start in range(lo, hi + 1, BILL_RANGE):
        if budget is not None and budget.exhausted():
            log(budget.disclose("bill ranges", read))
            _gap(conn, today, "bills: budget spent at idFase {0}".format(start), log)
            conn.commit()
            return read, ours, gaps + 1
        end = start + BILL_RANGE
        try:
            rows = sparql(client, q_bills(leg, start, end), "bills-{0}-{1}".format(leg, start))
            subj = sparql(client, q_teseo(leg, start, end), "teseo-{0}-{1}".format(leg, start))
        except FetchError as exc:
            _gap(conn, today, "bills idFase {0}-{1}: {2}".format(start, end, exc), log)
            gaps += 1
            conn.commit()
            continue
        if len(rows) >= SPARQL_CAP or len(subj) >= SPARQL_CAP:
            _gap(conn, today, "bills idFase {0}-{1}: answer at the {2}-row cap".format(
                start, end, SPARQL_CAP), log)
            gaps += 1
        bills = attach_subjects(parse_bills(rows, leg), subj)
        for b in bills.values():
            res = classify_bill(tax, wl, b)
            store_bill(conn, b, res, today)
            read += 1
            ours += on_our_ground(res.issue_areas)
        conn.commit()
    return read, ours, gaps


def pull_senators(conn, client, today, leg=LEGISLATURE, log=print):
    try:
        members = parse_senators(sparql(client, q_senators(leg), "senators-{0}".format(leg)))
    except FetchError as exc:
        # The senators already stored stand in (21 October 2026): Openpolis's
        # positions are matched to them, and their group spells date a vote.
        members = stored_senators(conn)
        _gap(conn, today, "Senate SPARQL senators: {0}; the {1} stored senator(s) used".format(
            exc, len(members)), log)
        conn.commit()
        return members, 1
    for m in members.values():
        upsert_member(conn, m["key"], "senato", m["name"], m["grp"], m["groups"], today)
    conn.commit()
    return members, 0


def pull_senate_votes(conn, client, today, tax, wl, leg=LEGISLATURE, log=print, budget=None,
                      members=None):
    """New and recent Senate votes, by sitting range. The first run reads the
    legislature; later runs start two sittings before the newest stored.
    When the Senate's endpoint refuses (21 October 2026), the votes from
    there on are read from Openpolis with their positions
    (openpolis_senate_votes), and the refusal is the one gap.
    Returns (read, ours, gaps)."""
    row = conn.execute("SELECT MAX(sitting) FROM it_divisions WHERE chamber='senato' "
                       "AND legislature=?", (leg,)).fetchone()
    start = max(0, (row[0] or 0) - 2)

    def from_openpolis(lo, why):
        _gap(conn, today, "Senate SPARQL votes from sitting {0}: {1}; read from Openpolis "
             "instead".format(lo, why), log)
        conn.commit()
        r, o, g = openpolis_senate_votes(conn, client, today, tax, wl, lo,
                                         members if members else stored_senators(conn), leg,
                                         log, budget)
        return r, o, g + 1

    try:
        hi = int(sparql(client, q_senate_max_sitting(leg), "senate-max-sitting-{0}".format(leg))
                 [0]["hi"])
    except FetchError as exc:
        return from_openpolis(start, exc)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        _gap(conn, today, "Senate SPARQL sittings: {0}".format(exc), log)
        conn.commit()
        return 0, 0, 1
    read = ours = gaps = 0
    for lo in range(start, hi + 1, SITTING_RANGE):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Senate sitting ranges", read))
            _gap(conn, today, "Senate votes: budget spent at sitting {0}".format(lo), log)
            conn.commit()
            return read, ours, gaps + 1
        try:
            rows = sparql(client, q_senate_votes(leg, lo, lo + SITTING_RANGE),
                          "senate-votes-{0}-{1}".format(leg, lo))
        except SenatoClosed as exc:
            r, o, g = from_openpolis(lo, exc)
            return read + r, ours + o, gaps + g
        except FetchError as exc:
            _gap(conn, today, "Senate votes sittings {0}-{1}: {2}".format(
                lo, lo + SITTING_RANGE, exc), log)
            gaps += 1
            conn.commit()
            continue
        if len(rows) >= SPARQL_CAP:
            _gap(conn, today, "Senate votes sittings {0}-{1}: answer at the cap".format(
                lo, lo + SITTING_RANGE), log)
            gaps += 1
        for d in parse_senate_votes(rows).values():
            ours += on_our_ground(store_division(conn, d, tax, wl, today))
            read += 1
        conn.commit()
    return read, ours, gaps


def camera_source():
    """IT_CAMERA_SOURCE: 'auto' (default), 'openpolis' or 'camera' (IT2)."""
    value = (os.environ.get("IT_CAMERA_SOURCE") or "auto").strip().lower()
    return value if value in CAMERA_SOURCES else "auto"


def _openpolis_list(conn, client, today, leg, cutoff, log, budget):
    """(votes, gaps, refused): refused is True when the first page failed,
    which is when the Camera's own service is asked instead."""
    url = OPENPOLIS.format(leg) + "votings/?branch=C&page_size={0}".format(OPENPOLIS_PAGE)
    seen, page, gaps = [], 0, 0
    while url:
        if budget is not None and budget.exhausted():
            log(budget.disclose("Camera vote pages", page))
            _gap(conn, today, "Camera votes: budget spent at page {0}".format(page + 1), log)
            gaps += 1
            conn.commit()
            break
        try:
            data = client.get_json(url, FEED, "camera-votings-{0}-p{1}".format(leg, page + 1))
        except FetchError as exc:
            if page == 0:
                log("  Openpolis refused the Camera vote list ({0})".format(str(exc)[:80]))
                return [], 0, True
            _gap(conn, today, "Camera votes page {0}: {1}".format(page + 1, exc), log)
            gaps += 1
            conn.commit()
            break
        page += 1
        batch = parse_camera_list(data.get("results"), leg)
        seen.extend(v for v in batch if not cutoff or (v["date"] or "") >= cutoff)
        if cutoff and batch and min(v["date"] or "" for v in batch) < cutoff:
            break
        url = data.get("next")
    return seen, gaps, False


def _months(start, end):
    """[(lo, hi)] YYYYMMDD month windows covering start..end (ISO dates)."""
    d = datetime.date.fromisoformat(start).replace(day=1)
    stop = datetime.date.fromisoformat(end)
    out = []
    while d <= stop:
        nxt = (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        out.append((max(d, datetime.date.fromisoformat(start)).strftime("%Y%m%d"),
                    nxt.strftime("%Y%m%d")))
        d = nxt
    return out


def camera_sparql_list(conn, client, today, leg, cutoff, log=print, budget=None):
    """(votes, gaps): the Camera's votes from dati.camera.it, month by month
    from `cutoff` (the legislature's start on a first run). A month that
    comes back at the 10,000-row cap may be truncated: a gap."""
    start = cutoff or CAMERA_LEGISLATURE_START.get(int(leg), "2022-10-13")
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=1)).isoformat()
    end = min(end, CAMERA_LEGISLATURE_END.get(int(leg), end))
    seen, gaps = [], 0
    for lo, hi in _months(start, end):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Camera vote months", len(seen)))
            _gap(conn, today, "Camera votes (dati.camera.it): budget spent at {0}".format(lo), log)
            conn.commit()
            return seen, gaps + 1
        try:
            rows = sparql(client, q_camera_votes(leg, lo, hi),
                          "camera-sparql-votes-{0}-{1}".format(leg, lo), endpoint=CAMERA_SPARQL)
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "Camera votes (dati.camera.it) {0}: {1}".format(lo, exc), log)
            gaps += 1
            conn.commit()
            continue
        if len(rows) >= SPARQL_CAP:
            _gap(conn, today, "Camera votes (dati.camera.it) {0}: answer at the cap".format(lo), log)
            gaps += 1
        seen.extend(v for v in parse_camera_sparql_list(rows, leg)
                    if not cutoff or (v["date"] or "") >= cutoff)
    return seen, gaps


def pull_camera_votes(conn, client, today, tax, wl, leg=LEGISLATURE, log=print, budget=None,
                      source=None):
    """Camera votes, newest first, down to CAMERA_LOOKBACK_DAYS behind the
    newest stored (the whole legislature on the first run): from Openpolis,
    or from dati.camera.it when Openpolis refuses or IT_CAMERA_SOURCE says
    'camera' (IT2). Returns (read, ours, gaps)."""
    source = source or camera_source()
    row = conn.execute("SELECT MAX(date) FROM it_divisions WHERE chamber='camera' "
                       "AND legislature=?", (leg,)).fetchone()
    cutoff = None
    if row[0]:
        cutoff = (datetime.date.fromisoformat(row[0]) -
                  datetime.timedelta(days=sweep.days(CAMERA_LOOKBACK_DAYS, conn))).isoformat()
    refused = True
    seen, gaps = [], 0
    if source != "camera":
        seen, gaps, refused = _openpolis_list(conn, client, today, leg, cutoff, log, budget)
    if refused and source != "openpolis":
        log("it-rollcalls: Camera vote list from dati.camera.it (IT2)")
        seen, gaps = camera_sparql_list(conn, client, today, leg, cutoff, log, budget)
    elif refused:
        _gap(conn, today, "Camera votes: Openpolis refused page 1", log)
        gaps += 1
    # A vote already stored keeps its title: the two sources word some titles
    # differently, and the title is what the bill inference read.
    stored_titles = {}
    if refused:
        for v in seen:
            got = conn.execute("SELECT title FROM it_divisions WHERE division_key=?",
                               (v["key"],)).fetchone()
            if got and got[0]:
                stored_titles[v["key"]] = got[0]
                v["title"] = got[0]
    # Bills by sitting: a sitting's votes may straddle two pages, and the
    # inference reads the whole sitting, stored rows included.
    sittings = {}
    for v in seen:
        sittings.setdefault(v["sitting"], {})[v["key"]] = v
    ours = 0
    for sitting, votes in sittings.items():
        for key, number, title in conn.execute(
                "SELECT division_key, number, title FROM it_divisions WHERE chamber='camera' "
                "AND legislature=? AND sitting=?", (leg, sitting)):
            votes.setdefault(key, {"key": key, "number": number, "title": title, "stored": True})
        bills = infer_camera_bills(votes.values(), leg)
        for key, v in votes.items():
            if v.get("stored"):
                continue
            v["bill_key"], v["bill_inferred"] = bills.get(key, (None, 0))
            ours += on_our_ground(store_division(conn, v, tax, wl, today))
    conn.commit()
    return len(seen), ours, gaps


# --- the Senate's votes from Openpolis (21 October 2026) --------------------------

def parse_openpolis_senate_detail(rec, leg=LEGISLATURE):
    """(division, [(openpolis_id, given, family, group, position)], published)
    from an Openpolis Senate vote. The division is shaped as
    parse_senate_votes shapes the Senate's own: 'original_title' is the
    Senate's label ('Votazione finale', 'Em. 11.15, Di Girolamo e altri'),
    the bills are its readings ('S.824' -> '19/S.824'), and the outcome is
    Openpolis's own word ('Respinta'), never translated."""
    ident = rec.get("identifier") or rec.get("slug") or ""
    k = senate_vote_key("/votazione/" + ident)
    if not k:
        return None, [], False
    key, lg, sitting, num = k
    sit = rec.get("sitting") or {}
    keys = []
    for b in rec.get("bills") or []:
        bk = bill_key(lg, b.get("identifier")) if b.get("identifier") else None
        if bk and bk not in keys:
            keys.append(bk)
    keys.sort(key=_reading_order)
    title = (rec.get("original_title") or rec.get("title") or "").strip()
    d = {"key": key, "chamber": "senato",
         "legislature": lg, "sitting": sitting, "number": num, "date": sit.get("date"),
         "title": title, "outcome": rec.get("outcome"), "ayes": _int(rec.get("n_ayes")),
         "noes": _int(rec.get("n_nos")), "abstentions": _int(rec.get("n_abstained")),
         "bill_keys": keys, "bill_key": keys[0] if keys else None, "bill_inferred": 0,
         "is_final": int(bool(rec.get("is_final")) or "finale" in title.lower())}
    positions = []
    for mv in rec.get("members_votes") or []:
        m = mv.get("membership") or {}
        if m.get("id") is None or mv.get("vote") not in OPENPOLIS_SENATE_POSITIONS:
            continue
        positions.append((m["id"], m.get("given_name"), m.get("family_name"),
                          (mv.get("group") or {}).get("acronym"),
                          OPENPOLIS_SENATE_POSITIONS[mv["vote"]]))
    published = bool(rec.get("is_secret")) or bool(rec.get("members_votes"))
    return d, positions, published


def senate_detail_openpolis(client, ident, leg=LEGISLATURE):
    return client.get_json(OPENPOLIS.format(leg) + "votings/{0}/".format(ident),
                           FEED, "senate-voting-" + ident)


def senate_positions_openpolis(conn, client, today, key, date, members, names, leg=LEGISLATURE,
                               rec=None):
    """[(member_key, position, group)] from Openpolis, or None while it has
    no member's vote yet, or has not the vote at all: Openpolis leaves out
    the Senate's annulled votes ('ANNULLATA') and counter-checks
    ('Controprova'), answering 404 (19-257-5, 19-267-2, 21 October 2026);
    those wait for the Senate's own endpoint, not a gap. Raises FetchError."""
    ident = key[len("senato-"):]
    if rec is None:
        try:
            rec = senate_detail_openpolis(client, ident, leg)
        except FetchError as exc:
            if _status(exc) == 404:
                return None
            raise
    _d, plist, published = parse_openpolis_senate_detail(rec, leg)
    if not published:
        return None
    best = {}
    order = list(OPENPOLIS_SENATE_POSITIONS.values())
    for op_id, given, family, grp, position in plist:
        member, matched = names.resolve(op_id, given, family)
        if matched:
            grp = group_on((members.get(member) or {}).get("groups"), date) or grp
        else:
            upsert_member(conn, member, "senato",
                          " ".join(x for x in (given, family) if x) or None, grp, None, today)
        # never two rows for one senator (aye before present, as the Senate's)
        if member not in best or order.index(position) < order.index(best[member][0]):
            best[member] = (position, grp)
    return sorted((m, p, g) for m, (p, g) in best.items())


def stored_senators(conn):
    """The senators already in the store, shaped as parse_senators shapes
    them: what the run uses when the Senate's endpoint will not answer."""
    out = {}
    for key, name, grp, groups in conn.execute(
            "SELECT member_key, name, grp, groups FROM it_members WHERE chamber='senato' "
            "AND member_key LIKE 'S:%'"):
        out[key] = {"key": key, "name": name, "grp": grp, "groups": json.loads(groups or "[]")}
    return out


def openpolis_senate_votes(conn, client, today, tax, wl, start, members, leg=LEGISLATURE,
                           log=print, budget=None):
    """New Senate votes from sitting `start` on, with their positions, from
    Openpolis: the fallback for the vote list when the Senate's endpoint
    refuses. The list (500 a page, newest first) names the votes; each vote
    not stored with its positions is read once, which gives its bills (for
    its areas), its tally and every senator's vote. Returns (read, ours, gaps)."""
    url = OPENPOLIS.format(leg) + "votings/?branch=S&page_size={0}".format(OPENPOLIS_PAGE)
    listed, page, gaps = [], 0, 0
    while url:
        try:
            data = client.get_json(url, FEED, "senate-votings-{0}-p{1}".format(leg, page + 1))
        except FetchError as exc:
            _gap(conn, today, "Senate votes from Openpolis, page {0}: {1}".format(page + 1, exc), log)
            conn.commit()
            return 0, 0, 1
        page += 1
        batch = [r for r in data.get("results") or []
                 if (r.get("sitting") or {}).get("branch") in (None, "S")]
        listed.extend(r for r in batch if (_int((r.get("sitting") or {}).get("number")) or 0) >= start)
        # newest first: a page reaching below `start` is the last one needed
        if not batch or min(_int((r.get("sitting") or {}).get("number")) or 0 for r in batch) < start:
            break
        url = data.get("next")
    names = SenatorNames(members)
    done = {k for (k,) in conn.execute(
        "SELECT division_key FROM it_divisions WHERE chamber='senato' AND legislature=? "
        "AND sitting>=? AND positions_fetched=1", (leg, start))}
    read = ours = 0
    failures = []
    for r in listed:
        ident = r.get("identifier") or r.get("slug") or ""
        if "senato-" + ident in done:
            continue
        if budget is not None and budget.exhausted():
            log(budget.disclose("Senate votes from Openpolis", read))
            _gap(conn, today, "Senate votes from Openpolis: budget spent with {0} still to "
                 "read".format(len(listed) - read), log)
            conn.commit()
            return read, ours, gaps + 1
        try:
            rec = senate_detail_openpolis(client, ident, leg)
        except FetchError as exc:
            failures.append("{0}: {1}".format(ident, exc))
            if len(failures) >= POSITIONS_FAILURES_TO_STOP:
                _gap(conn, today, "Senate votes from Openpolis: stopped after {0} failures in a "
                     "row (last {1})".format(len(failures), failures[-1][:200]), log)
                conn.commit()
                return read, ours, gaps + 1
            continue
        for f in failures:
            _gap(conn, today, "Senate vote from Openpolis " + f, log)
        gaps += len(failures)
        failures = []
        conn.commit()
        d, _plist, _pub = parse_openpolis_senate_detail(rec, leg)
        if d is None:
            continue
        areas = store_division(conn, d, tax, wl, today)
        conn.commit()
        positions = senate_positions_openpolis(conn, client, today, d["key"], d["date"], members,
                                               names, leg, rec=rec)
        if positions is not None:
            store_positions(conn, d["key"], positions)
            conn.execute("UPDATE it_divisions SET positions_source='openpolis' WHERE "
                         "division_key=?", (d["key"],))
        conn.commit()
        read += 1
        ours += on_our_ground(areas)
    for f in failures:
        _gap(conn, today, "Senate vote from Openpolis " + f, log)
    return read, ours, gaps + len(failures)


def camera_positions_openpolis(conn, client, today, key, leg, log=print):
    """(positions, counts) from Openpolis, or (None, None) while every
    position is still 'SEC'. Raises FetchError."""
    ident = key[len("camera-"):]
    rec = client.get_json(OPENPOLIS.format(leg) + "votings/{0}/".format(ident),
                          FEED, "camera-voting-" + ident)
    counts, plist, published = parse_camera_detail(rec)
    if not published:
        return None, None
    positions = []
    for member, name, grp, position in plist:
        upsert_member(conn, member, "camera", name, grp, None, today)
        positions.append((member, position, grp))
    note_op_persons(conn, rec)
    return positions, counts


def note_op_persons(conn, rec):
    """Keep each membership's Openpolis person ID (it_members.op_person), the
    link between one deputy's memberships of two legislatures (it_people)."""
    from src.it_people import op_person
    for mv in rec.get("members_votes") or []:
        m = mv.get("membership") or {}
        pid = op_person(m)
        if m.get("id") is not None and pid:
            conn.execute("UPDATE it_members SET op_person=? WHERE member_key=? AND "
                         "(op_person IS NULL OR op_person<>?)", (pid, "C:{0}".format(m["id"]), pid))


def camera_positions_sparql(conn, client, today, key, names, log=print):
    """Positions from dati.camera.it (IT2), deputies matched to their
    Openpolis keys by `names` (CameraNames). None when the Camera has no
    record of the vote's positions yet. Raises FetchError."""
    ident = key[len("camera-"):]
    rows = sparql(client, q_camera_positions(ident), "camera-sparql-positions-" + ident,
                  endpoint=CAMERA_SPARQL)
    plist = parse_camera_sparql_positions(rows)
    if not plist:
        return None
    positions, unmatched = [], 0
    for cid, name, grp, position in plist:
        member, matched = names.resolve(cid, name, grp)
        if matched:
            conn.execute("UPDATE it_members SET camera_id=? WHERE member_key=? "
                         "AND camera_id IS NULL", (cid, member))
        else:
            unmatched += 1
            upsert_member(conn, member, "camera", name, grp, None, today)
            conn.execute("UPDATE it_members SET camera_id=? WHERE member_key=?", (cid, member))
        positions.append((member, position, grp))
    if unmatched:
        log("  {0}: {1} deputy(ies) matched no Openpolis member; keyed by Camera ID".format(
            key, unmatched))
    return positions


def pull_positions(conn, client, today, members, leg=LEGISLATURE, log=print, budget=None,
                   source=None, chamber=None):
    """Positions for every division that has none yet, newest first, our
    ground before the rest (X15, Chris, 10 October 2026: store every member
    position; until then only our ground was read). Returns (fetched, gaps).
    A budget spent with OUR ground still owed is a gap; the rest of the
    backlog is disclosed in the log and drains week by week.

    The Camera's positions come from Openpolis or dati.camera.it in the
    order IT_CAMERA_SOURCE and the vote's ground choose (IT2, the module
    docstring); either failing, the other is asked."""
    source = source or camera_source()
    names = None
    senators = None
    rows = conn.execute(
        "SELECT division_key, chamber, date, areas FROM it_divisions WHERE legislature=? "
        "AND positions_fetched=0 AND (? IS NULL OR chamber=?) "
        "ORDER BY date DESC, division_key DESC", (leg, chamber, chamber)).fetchall()
    ours = [r for r in rows if on_our_ground(json.loads(r[3] or "[]"))]
    todo = ours + [r for r in rows if not on_our_ground(json.loads(r[3] or "[]"))]
    fetched = gaps = 0
    # Failures in a row are held back: an isolated one is its own gap once a
    # later vote succeeds; POSITIONS_FAILURES_TO_STOP in a row end the loop
    # with ONE gap (21 October 2026: 481 refused requests, 481 gap lines).
    failing = []
    for i, (key, chamber, date, _areas) in enumerate(todo):
        conn.commit()   # the previous division's writes, before this one's requests
        if len(failing) >= POSITIONS_FAILURES_TO_STOP:
            _gap(conn, today, "positions: stopped after {0} failures in a row ({1} to {2}; last: "
                 "{3}); {4} division(s) left for the next run".format(
                     len(failing), failing[0][0], failing[-1][0], failing[-1][1][:240],
                     len(todo) - i + len(failing)), log)
            conn.commit()
            return fetched, gaps + 1
        if budget is not None and budget.exhausted():
            for k, err in failing:
                _gap(conn, today, "positions {0}: {1}".format(k, err), log)
            gaps += len(failing)
            log(budget.disclose("division positions", fetched))
            if fetched < len(ours):
                _gap(conn, today, "positions: budget spent with {0} division(s) on our ground "
                     "left".format(len(ours) - fetched), log)
                conn.commit()
                return fetched, gaps + 1
            log("  positions: {0} division(s) off our ground still owed; next run".format(
                len(todo) - fetched))
            conn.commit()
            return fetched, gaps
        try:
            if chamber == "senato":
                if senators is None:
                    senators = SenatorNames(members or stored_senators(conn))
                positions, used = senate_positions(conn, client, today, key, date,
                                                   members or {}, senators, leg)
                if positions is None:
                    log("  {0}: positions not on Openpolis (yet); left for the Senate's "
                        "endpoint or the next run".format(key))
                    continue
                conn.execute("UPDATE it_divisions SET positions_source=? WHERE division_key=?",
                             (used, key))
                conn.commit()
            else:
                if names is None:
                    names = CameraNames(conn)
                if source == "openpolis":
                    order = ("openpolis",)
                elif source == "camera":
                    order = ("camera",)
                elif on_our_ground(json.loads(_areas or "[]")):
                    order = ("openpolis", "camera")
                else:
                    order = ("camera", "openpolis")
                positions, used, errors, unpublished = None, None, [], False
                for src in order:
                    try:
                        if src == "openpolis":
                            positions, counts = camera_positions_openpolis(
                                conn, client, today, key, leg, log)
                            if positions is None:
                                unpublished = True
                            else:
                                conn.execute("UPDATE it_divisions SET ayes=?, noes=?, "
                                             "abstentions=? WHERE division_key=?",
                                             (counts["ayes"], counts["noes"],
                                              counts["abstentions"], key))
                            conn.commit()
                        else:
                            positions = camera_positions_sparql(conn, client, today, key,
                                                                names, log)
                            if positions is None:
                                unpublished = True
                    except (FetchError, ValueError) as exc:
                        errors.append("{0}: {1}".format(src, exc))
                        positions = None
                    conn.commit()
                    if positions is not None:
                        used = src
                        break
                if positions is None:
                    if errors and not unpublished:
                        raise FetchError(key, FEED, key, 1, "; ".join(errors))
                    log("  {0}: positions not yet published; next run".format(key))
                    continue
                conn.execute("UPDATE it_divisions SET positions_source=? WHERE division_key=?",
                             (used, key))
        except FetchError as exc:
            failing.append((key, str(exc)))
            continue
        for k, err in failing:
            _gap(conn, today, "positions {0}: {1}".format(k, err), log)
        gaps += len(failing)
        failing = []
        store_positions(conn, key, positions)
        conn.commit()
        fetched += 1
    for k, err in failing:
        _gap(conn, today, "positions {0}: {1}".format(k, err), log)
    return fetched, gaps + len(failing)


def senate_positions(conn, client, today, key, date, members, names, leg=LEGISLATURE):
    """(positions, source) for a Senate vote: the Senate's endpoint first,
    Openpolis when it refuses or is closed for the run (21 October 2026).
    positions is None while Openpolis has no member's vote yet. Raises
    FetchError when neither answers."""
    _, lg, sitting, num = key.split("-")
    vote_id = "{0}-{1}-{2}".format(lg, sitting, num)
    try:
        rows = sparql(client, q_senate_positions(vote_id), "senate-positions-" + key)
    except FetchError as first:
        try:
            return senate_positions_openpolis(conn, client, today, key, date, members, names,
                                              leg), "openpolis"
        except (FetchError, ValueError) as exc:
            raise FetchError(key, FEED, key, 1, "senato: {0}; openpolis: {1}".format(
                str(first)[:160], str(exc)[:160]))
    positions = []
    for member, position in parse_senate_positions(rows):
        groups = (members.get(member) or {}).get("groups")
        positions.append((member, position, group_on(groups, date)))
    return positions, "senato"


# --- offline ---------------------------------------------------------------------

def reclassify(conn, tax=None, log=print, watch_path=None):
    """Re-derive bill areas, then division areas, offline, after a taxonomy or
    watchlist change. Bills first: divisions inherit from them, through every
    reading in bill_keys."""
    tax = tax if tax is not None else filt.load_taxonomy(taxonomy_path(), country=TAXONOMY_COUNTRY)
    wl = empty_watchlist()
    changed_b = changed_d = 0
    for key, title, short, subjects, areas in conn.execute(
            "SELECT bill_key, title, short_title, subjects, areas FROM it_bills").fetchall():
        b = {"key": key, "title": title, "short_title": short,
             "subjects": json.loads(subjects or "[]")}
        res = classify_bill(tax, wl, b, watch_path)
        new = it_store.dumps(res.issue_areas)
        changed_b += new != (areas or "[]")
        conn.execute("UPDATE it_bills SET areas=?, matched_terms=?, tier=? WHERE bill_key=?",
                     (new, it_store.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
                      res.tier, key))
    # Votes read from another legislature's record (tools/it_stenografici.py
    # mark_wrong) stay off our ground.
    for key, title, bkeys, areas in conn.execute(
            "SELECT division_key, title, bill_keys, areas FROM it_divisions "
            "WHERE COALESCE(positions_source,'') != 'wrong legislature'").fetchall():
        own, combined = classify_division(conn, tax, wl, title, json.loads(bkeys or "[]"))
        new = it_store.dumps(combined)
        changed_d += new != (areas or "[]")
        conn.execute("UPDATE it_divisions SET own_areas=?, areas=?, matched_terms=?, tier=? "
                     "WHERE division_key=?",
                     (it_store.dumps(own.issue_areas), new, it_store.dumps(own.matched_terms),
                      own.tier, key))
    conn.commit()
    log("it-rollcalls: reclassified; {0} bill(s) and {1} division(s) changed area".format(
        changed_b, changed_d))
    return changed_b, changed_d


def summary(conn, log=print):
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    ours = lambda t: sum(on_our_ground(json.loads(a or "[]"))  # noqa: E731
                         for (a,) in conn.execute("SELECT areas FROM {0}".format(t)))
    log("  store: {0} bill reading(s), {1} on our ground; {2} division(s) (Senate and Camera), "
        "{3} on our ground; {4} member(s), {5} position(s)".format(
            n("SELECT COUNT(*) FROM it_bills"), ours("it_bills"),
            n("SELECT COUNT(*) FROM it_divisions"), ours("it_divisions"),
            n("SELECT COUNT(*) FROM it_members"), n("SELECT COUNT(*) FROM it_votes")))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--legislature", type=int, default=LEGISLATURE)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--taxonomy", help="taxonomy file (default: taxonomy-it.yaml if present, "
                                       "else the English taxonomy)")
    ap.add_argument("--no-bills", action="store_true")
    ap.add_argument("--no-senate", action="store_true")
    ap.add_argument("--no-camera", action="store_true")
    ap.add_argument("--no-positions", action="store_true")
    ap.add_argument("--positions-chamber", choices=("senato", "camera"),
                    help="read the positions owed for one chamber only (default both)")
    ap.add_argument("--reclassify", action="store_true",
                    help="re-derive areas for stored bills and divisions, offline")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--dry-run", action="store_true",
                    help="one live query to each source, store nothing")
    args = ap.parse_args()
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    # 21 October 2026: never faster than the runs the Senate never refused.
    client.set_host_throttle(SENATO_HOST, SENATO_INTERVAL)
    today = datetime.date.today().isoformat()
    leg = args.legislature
    tax_path = args.taxonomy or taxonomy_path()
    if args.dry_run:
        rng = sparql(client, q_bill_range(leg), "dry-bills")
        data = client.get_json(OPENPOLIS.format(leg) + "votings/?branch=C&page_size=1",
                               FEED, "dry-camera", archive=False)
        print("it-rollcalls: Senate SPARQL idFase {0}-{1}; Openpolis {2} Camera vote(s), "
              "newest {3}".format(rng[0].get("lo"), rng[0].get("hi"), data.get("count"),
                                  (data.get("results") or [{}])[0].get("identifier")))
        return 0
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(tax_path, country=TAXONOMY_COUNTRY)
    print("it-rollcalls: taxonomy {0} (v{1})".format(os.path.basename(tax_path), tax.version))
    if args.reclassify:
        reclassify(conn, tax)
        summary(conn)
        conn.close()
        return 0
    wl = empty_watchlist()
    budget = drain.Budget(args.budget_seconds)
    gaps = 0
    members, g = pull_senators(conn, client, today, leg)
    gaps += g
    print("it-rollcalls: {0} senator(s) of the {1}th legislature".format(len(members), leg))
    if not args.no_bills:
        read, ours, g = pull_bills(conn, client, today, tax, wl, leg, budget=budget)
        gaps += g
        print("it-rollcalls: {0} bill reading(s) read, {1} on our ground, {2} gap(s)".format(
            read, ours, g))
    if not args.no_senate:
        read, ours, g = pull_senate_votes(conn, client, today, tax, wl, leg, budget=budget,
                                          members=members)
        gaps += g
        print("it-rollcalls: {0} Senate vote(s) read, {1} on our ground, {2} gap(s)".format(
            read, ours, g))
    print("it-rollcalls: Camera source {0} (IT_CAMERA_SOURCE; IT2)".format(camera_source()))
    if not args.no_camera:
        read, ours, g = pull_camera_votes(conn, client, today, tax, wl, leg, budget=budget)
        gaps += g
        print("it-rollcalls: {0} Camera vote(s) read, {1} on our ground, {2} gap(s)".format(
            read, ours, g))
    if not args.no_positions:
        fetched, g = pull_positions(conn, client, today, members, leg, budget=budget,
                                    chamber=args.positions_chamber)
        gaps += g
        print("it-rollcalls: positions for {0} division(s), {1} gap(s)".format(fetched, g))
    from src import it_people
    it_people.link(conn)
    gate = senato_gate(client)
    if gate.closed:
        _gap(conn, today, "Senate open data: " + gate.summary())
        conn.commit()
        gaps += 1
    summary(conn)
    conn.close()
    # 3: stored what it could and recorded gaps (jobs/it-weekly.sh publishes it).
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
