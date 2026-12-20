#!/usr/bin/env python3
"""Mexico, the SENATE's roll calls from Gobernación's SIL (25 November 2026:
Chris, "keep looking for alternates"). RUNS ON THE MAC MINI (jobs/
mx-senate-backfill.sh): sil.gobernacion.gob.mx answers UK addresses and
serves no bot challenge (Air probe, 25 November 2026); the Senate's own site
(www.senado.gob.mx, Imperva) refuses us everywhere.

    python3 tools/mx_senate.py --legislatures 66 65 --budget-seconds 3600
    python3 tools/mx_senate.py --dry-run --db /tmp/mx.db --legislatures 61

The walk, all on SIL, one request a second:

1. SESSIONS: /Reportes/Sesion/ResultadoSesiones2.php?Camara=2&Cve_Leg=<n>
   &Fec_ini=<dd/mm/yyyy>&Fec_fin=<dd/mm/yyyy> lists a legislature's Senate
   sessions (date, CveSesion), newest first. The Comisión Permanente is not
   in it.
2. ASUNTOS: the same page with &CveSesion=<id> lists that session's asuntos,
   each under <A name='<ClaveAsunto>'></A><heading>, with its title and its
   "Último Trámite". Only a dictamen that was taken up can carry a roll call,
   so only "Dictamen ..." headings (not first readings) whose last trámite is
   not "No se abordó" are asked.
3. THE VOTE: /ActividadLegislativa/Votacion/DetalleVotacion.php?SID=
   &ClaveAsunto=<id> gives the tally, the tally by group and, when the asunto
   was voted by roll call, a link to LegisladoresVotacionAsunto.php
   ?SID=&ClaveAsunto=<id>&ClaveTramite=<t>, which lists every senator with an
   X under A favor / En contra / Abstención / Ausente. A detalle page with no
   such link is an asunto settled without a roll call (votación económica).

STORED ONLY WHEN IT ADDS UP: the list's positions must match the tally's
favor, contra and abstención (and its rows the total). Otherwise a gap, and
the vote is not stored. ONE EXCEPTION, the monitor's one-member-unknown rule
(src/prov_store.PARTIAL, Chris 12 November 2026): a list exactly ONE senator
short of the tally (one name missing, or one row with no single mark, and no
side over its count) is stored, the printed names trusted, with tally_note
starting "*" so every place that shows it can asterisk it.

A SESSION IS READ ONCE (mx_sen_reads), except the last RECENT_DAYS, which are
read again (SIL fills a session's trámites in over the following days).
Newest legislature first, newest session first, until the clock runs out.

robots.txt (25 November 2026) disallows only three legislator-profile scripts
(pp_PerfilLegislador.php and two LegisladorDatos classes), never asked here.
Every request goes through src/http.py behind the robots guard, archived to
data/raw.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could
and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sqlite3
import ssl
import sys
import urllib.request
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db, drain, mx_store  # noqa: E402
from src.prov_store import PARTIAL, PARTIAL_WORDS  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "mx-senate"
# Over TLS (src/http.py plain-HTTP rule): SIL fails to send its intermediate
# certificate, completed from config/mx-ca-intermediates.pem as for SITL
# (verification stays on).
BASE = "https://sil.gobernacion.gob.mx"
EXTRA_CA = os.path.join(ROOT, "config", "mx-ca-intermediates.pem")
# SIL REFUSES A FAST READER (25 November 2026, Air dry run): after about 290
# requests at one a second it answered every page with a 730-byte "This page
# can't be displayed ... The incident ID is" page (tests/fixtures/mx_sil/
# error-page-incident.html), session lists included. That is a refusal: the
# run stops at the first one (a gap; the session stays owed) and never retries
# around it. Five seconds between requests is the pace the backfill keeps.
HOST_DELAY = 5.0
RECENT_DAYS = 21

# Each legislature's span as SIL's own session search gives it (the 66th's
# from its index2 redirect: 29/08/2024 to 31/08/2027).
LEGISLATURES = {
    61: ("29/08/2009", "31/08/2012"),
    62: ("29/08/2012", "31/08/2015"),
    63: ("29/08/2015", "31/08/2018"),
    64: ("29/08/2018", "31/08/2021"),
    65: ("29/08/2021", "31/08/2024"),
    66: ("29/08/2024", "31/08/2027"),
}

POSITIONS = ("A favor", "En contra", "Abstención", "Ausente")


def make_client(raw_dir=None):
    ctx = ssl.create_default_context()
    if os.path.exists(EXTRA_CA):
        ctx.load_verify_locations(cafile=EXTRA_CA)
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
    client = guard(HttpClient(raw_dir or os.path.join(ROOT, "data", "raw"), opener=opener), FEED)
    client.set_host_throttle("sil.gobernacion.gob.mx", HOST_DELAY)
    return client


def decode(raw):
    """SIL serves windows-1252, mostly without saying so."""
    if isinstance(raw, str):
        return raw
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def clean(markup):
    text = html.unescape(re.sub(r"<[^>]+>", " ", markup or ""))
    return re.sub(r"\s+", " ", text).strip()


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if unicodedata.category(c) != "Mn")


def iso(dmy):
    d, m, y = dmy.split("/")
    return "{0}-{1}-{2}".format(y, m, d)


# --- URLs ----------------------------------------------------------------------

def sessions_url(leg, session=None):
    ini, fin = LEGISLATURES[leg]
    url = "{0}/Reportes/Sesion/ResultadoSesiones2.php?".format(BASE)
    if session:
        url += "CveSesion={0}&".format(session)
    url += "Camara=2&Cve_Leg={0}&Fec_ini={1}&Fec_fin={2}".format(leg, ini, fin)
    if session:
        url += "&Origen=BS"
    return url


def detalle_url(asunto):
    return "{0}/ActividadLegislativa/Votacion/DetalleVotacion.php?SID=&ClaveAsunto={1}".format(
        BASE, asunto)


def lista_url(asunto, tramite):
    return ("{0}/ActividadLegislativa/Votacion/LegisladoresVotacionAsunto.php?SID=&ClaveAsunto={1}"
            "&ClaveTramite={2}".format(BASE, asunto, tramite))


# --- parsers -------------------------------------------------------------------

def parse_sessions(page):
    """[(CveSesion, iso date, kind)] of a legislature's session list, as listed."""
    out, seen = [], set()
    for row in re.findall(r"<tr>(.*?)</tr>", page or "", re.S):
        m = re.search(r"CveSesion=(\d+)[^>]*>\s*(\d{2}/\d{2}/\d{4})\s*<", row)
        if not m or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        kind = clean(cells[2]) if len(cells) > 2 else ""
        out.append((int(m.group(1)), iso(m.group(2)), kind))
    return out


def parse_asuntos(page):
    """[{asunto, heading, title, tramite}] of one session's ASUNTOS section."""
    start = page.find("ASUNTOS</")
    body = page[start:] if start >= 0 else page
    parts = re.split(r"<A name='(\d+)'></A>", body)
    out = []
    for i in range(1, len(parts) - 1, 2):
        asunto, block = int(parts[i]), parts[i + 1]
        heading = clean(block.split("</td>", 1)[0])
        tm = re.search(r"simpletextmayor2'\s+style='text-align:justify'><br>(.*?)</td>", block, re.S)
        title = clean(tm.group(1)) if tm else ""
        um = re.search(r"&Uacute;ltimo Tr&aacute;mite:<br></font>\s*<font[^>]*>(.*?)(?:<BR>|</font>)",
                       block, re.S | re.I)
        tramite = clean(um.group(1)).rstrip(":").strip() if um else ""
        iv = re.search(r"Intervenciones:&nbsp;</font>\s*<font[^>]*>\s*(\d+)", block)
        out.append({"asunto": asunto, "heading": heading, "title": title, "tramite": tramite,
                    "intervenciones": int(iv.group(1)) if iv else None})
    return out


# SENATORS' PROPOSICIONES (18 December 2026): the session page already lists
# every "Proposición con punto de acuerdo" with its title, SIL's summary
# ("Aspectos Relevantes"), its presenters ("Sen. NAME (PARTY)") and the
# document. Stored in mx_questions (kind proposicion, id "S/<leg>/prop/<key>",
# so member_questions matches the presenters among senators) when on our
# ground; no extra request.
PROP_HEAD = "proposicion con punto de acuerdo"
_PRESENTER = re.compile(r">\s*(Sen|Dip)\.\s+([^<(]+?)\s*\(([^)<]+)\)\s*<br", re.I)


def parse_proposiciones(page):
    """[{asunto, title, text, presenters [(Sen|Dip, name, party)], pdf}] of one session page."""
    start = page.find("ASUNTOS</")
    body = page[start:] if start >= 0 else page
    parts = re.split(r"<A name='(\d+)'></A>", body)
    out = []
    for i in range(1, len(parts) - 1, 2):
        block = parts[i + 1]
        if not fold(clean(block.split("</td>", 1)[0])).lower().startswith(PROP_HEAD):
            continue
        tm = re.search(r"simpletextmayor2'\s+style='text-align:justify'><br>(.*?)</td>", block, re.S)
        am = re.search(r"Aspectos Relevantes:.*?<font class='simpletextmayor2'>(.*?)</font>", block,
                       re.S | re.I)
        pm = re.search(r"href='([^']+\.pdf)'", block, re.I)
        bm = re.search(r"Presentadora/Presentador:<br></font>(.*?)</td>", block, re.S | re.I)
        lines = [clean(x) for x in re.split(r"<br>", bm.group(1), flags=re.I)] if bm else []
        lines = [x for x in lines if x]
        out.append({"asunto": int(parts[i]), "title": clean(tm.group(1)) if tm else "",
                    "text": clean(am.group(1)) if am else "",
                    "presenters": [(k.capitalize(), clean(n), clean(pa))
                                   for k, n, pa in _PRESENTER.findall(block)],
                    "pdf": pm.group(1) if pm else None, "by": by_body(lines)})
    return out


def by_body(lines):
    """A proposición no senator signs (20 December 2026): presented by a party
    group (SIL prints the party alone: "PAN") or by Senate committees
    ("Senado:", "Energía"). (asker, party) or (None, None)."""
    if not lines or any(re.match(r"(Sen|Dip)\.\s", x) for x in lines):
        return None, None
    if len(lines) == 1 and len(lines[0]) <= 12 and ":" not in lines[0]:
        return "Grupo Parlamentario del {0}".format(lines[0]), lines[0]
    names = [x for x in lines if not x.endswith(":")]
    return ("; ".join("Comisión de {0}".format(x) for x in names) or None), None


_TAXES = []


def store_proposiciones(conn, leg, session, date, page, today):
    """Senators' proposiciones on our ground from one session page: (seen, stored)."""
    if not _TAXES:
        _TAXES.append(cs.load_taxonomies("mx"))
    props = parse_proposiciones(page)
    if props:
        cs.ensure_schema(conn, ("mx",))
    stored = 0
    for prop in props:
        if not prop["title"]:
            continue
        m = cs.classify_question(_TAXES[0], prop["title"], prop["text"][:cs.QUESTION_TEXT_CAP])
        if not m.areas:
            continue
        names = [n for _k, n, _p in prop["presenters"]]
        parties = {p for _k, _n, p in prop["presenters"]}
        # ONE ROW PER PROPOSICIÓN: SIL lists one still pending at each later
        # session under a new asunto (one 2011 item at five sessions), so the
        # key is its title and presenters; the first session's date and the
        # first document link stand.
        # "S/": senators only, matched among senators; "P/": a deputy among
        # the presenters (a Comisión Permanente sitting), matched among all.
        side = "S" if all(k == "Sen" for k, _n, _p in prop["presenters"]) else "P"
        qid = "{0}/{1}/prop/{2}".format(side, leg, cs.short_id(fold(prop["title"]).lower(), *names))
        url = prop["pdf"] or sessions_url(leg, session)
        had = conn.execute("SELECT date, url FROM mx_questions WHERE question_id = ?",
                           (qid,)).fetchone()
        first = date
        if had:
            if had[0] and had[0] < date:
                first = had[0]
            if had[1] and (had[1].endswith(".pdf") or not prop["pdf"]):
                url = had[1]
        cs.store_question(conn, "mx", {
            "question_id": qid, "kind": "proposicion",
            "date": first, "title": prop["title"], "text": prop["text"],
            "asker": "; ".join(names) or prop["by"][0],
            "party": parties.pop() if len(parties) == 1 else (None if names else prop["by"][1]),
            "addressee": None,
            "answered": "untracked", "url": url}, m, today)
        stored += 1
    return len(props), stored


# VOTED ON FIRST READING (20 December 2026): the Senate often dispenses with
# a dictamen's second reading and votes it the day it is first read. SIL then
# keeps the heading "Dictamen de primera lectura / Declaratoria de
# publicidad" but its last trámite is the outcome ("Túrnese al Ejecutivo
# Federal", "Túrnese a la Cámara de Diputados", "Publíquese ..."): 28 such in
# 95 LXVI sessions, none asked before. A ratification of an appointment or a
# minuta that was settled on the floor is asked too.
FINAL_TRAMITES = ("turnese al ejecutivo", "turnese a la camara", "turnese a los congresos",
                  "publiquese", "se devuelve", "comuniquese", "toma de protesta")
ALSO_VOTED = ("ratificacion de nombramiento", "minuta")


def may_have_roll_call(item):
    """An asunto settled on the floor: the only asuntos that can carry a roll call."""
    head = fold(item["heading"]).lower()
    last = fold(item["tramite"]).lower()
    if head.startswith(ALSO_VOTED) or (head.startswith("dictamen") and "primera lectura" in head):
        return last.startswith(FINAL_TRAMITES)
    if not head.startswith("dictamen"):
        return False
    return not last.startswith("no se abord") and not last.startswith("se turno")


def asked_before_20_december(item):
    """The rule above as it stood until 20 December 2026 (what earlier runs asked)."""
    head = fold(item["heading"]).lower()
    if not head.startswith("dictamen") or "primera lectura" in head:
        return False
    last = fold(item["tramite"]).lower()
    return not last.startswith("no se abord") and not last.startswith("se turno")


# FEWER REQUESTS PER ROLL CALL (6 December 2026: Chris, "Do 1, 2 and 4"). SIL
# refuses a run after about a hundred pages, and 268 of the 485 dictámenes
# asked by then had no roll call: their DetalleVotacion page was a request
# spent on nothing. Over those 485 (LXV and LXVI), a dictamen nobody spoke to
# (no "Intervenciones" count on the session page) whose last trámite is
# "Comuníquese" or "Archívese" never had one: 194 such, 0 roll calls. Those
# are not asked. The rule is held to the legislatures it was measured on;
# older ones are asked in full until their own pages show the same.
SKIP_TESTED_LEGISLATURES = (65, 66)
SKIP_LAST_TRAMITES = ("comuniq", "archiv")


def settled_without_roll_call(leg, item):
    """True for a dictamen the session page already shows was settled without a
    roll call (the measured rule above), so its vote page is not asked."""
    if leg not in SKIP_TESTED_LEGISLATURES or item.get("intervenciones") is not None:
        return False
    if not asked_before_20_december(item):
        return False                    # measured on second-reading dictámenes only
    return fold(item["tramite"]).lower().startswith(SKIP_LAST_TRAMITES)


def _ints(cells):
    out = []
    for c in cells:
        t = clean(c)
        out.append(int(t) if t.isdigit() else None)
    return out


def parse_detalle(page):
    """{title, favor, contra, abstencion, total, groups: [...], tramites: [...]}."""
    tm = re.search(r"tddatosazul'[^>]*>(.*?)</td>", page or "", re.S)
    out = {"title": clean(tm.group(1)) if tm else "", "favor": None, "contra": None,
           "abstencion": None, "total": None, "groups": [], "tramites": []}
    gen = page.find("Votación General")
    grp = page.find("Votación por Grupo Parlamentario")
    if gen >= 0:
        seg = page[gen:grp if grp > gen else None]
        for row in re.findall(r"<tr>(.*?)</tr>", seg, re.S):
            vals = _ints(re.findall(r"<td class=\"beige\"[^>]*>(.*?)</td>", row, re.S))
            if len(vals) == 4 and None not in vals:
                out["favor"], out["contra"], out["abstencion"], out["total"] = vals
                break
    if grp >= 0:
        for row in re.findall(r"<tr>(.*?)</tr>", page[grp:], re.S):
            cells = re.findall(r"<td class=\"beige\"[^>]*>(.*?)</td>", row, re.S)
            if len(cells) != 6:
                continue
            vals = _ints(cells[1:])
            if clean(cells[0]).lower() == "total":
                continue
            out["groups"].append({"group": clean(cells[0]), "favor": vals[0], "contra": vals[1],
                                  "abstencion": vals[2], "ausente": vals[3], "total": vals[4]})
    seen = []
    for t in re.findall(r"LegisladoresVotacionAsunto\.php\?SID=&(?:amp;)?ClaveAsunto=\d+"
                        r"&(?:amp;)?ClaveTramite=(\d+)", page or ""):
        if int(t) not in seen:
            seen.append(int(t))
    out["tramites"] = seen
    return out


NAME = re.compile(r"^(?:Sen\.\s*)?(.+?)\s*\(([^()]*)\)\s*$")


def parse_lista(page):
    """[(name, party, position)] of a LegisladoresVotacionAsunto page."""
    out = []
    for row in re.findall(r"<tr>(.*?)</tr>", page or "", re.S):
        cells = re.findall(r"<td class=\"beige\"[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 6 or not clean(cells[0]).isdigit():
            continue
        m = NAME.match(clean(cells[1]))
        name, party = (m.group(1), m.group(2).strip()) if m else (clean(cells[1]), None)
        marks = [i for i, c in enumerate(cells[2:6]) if clean(c).upper() == "X"]
        out.append((name, party, POSITIONS[marks[0]] if len(marks) == 1 else None))
    return out


def member_key(leg, name):
    slug = re.sub(r"[^a-z0-9]+", "-", fold(name).lower()).strip("-")
    return "sen/{0}/{1}".format(leg, slug)


def check(detalle, rows):
    """None when the list adds up to the tally, else what does not."""
    if any(p is None for _n, _p, p in rows):
        return "{0} row(s) with no single mark".format(sum(p is None for _n, _p, p in rows))
    got = {p: sum(1 for _n, _q, x in rows if x == p) for p in POSITIONS}
    want = {"A favor": detalle["favor"], "En contra": detalle["contra"],
            "Abstención": detalle["abstencion"]}
    bad = ["{0} {1} listed, {2} counted".format(k, got[k], v)
           for k, v in want.items() if v is not None and got[k] != v]
    if detalle["favor"] is None:
        bad.append("no tally")
    return "; ".join(bad) or None


def one_unknown(detalle, rows):
    """True when the list is exactly one senator short of the tally: one name
    missing from a side, or one row with no single mark, and nothing else
    wrong (no side over its count). The monitor's one-member-unknown rule."""
    if detalle["favor"] is None:
        return False
    unmarked = sum(1 for _n, _p, x in rows if x is None)
    got = {p: sum(1 for _n, _q, x in rows if x == p) for p in POSITIONS}
    want = {"A favor": detalle["favor"], "En contra": detalle["contra"],
            "Abstención": detalle["abstencion"]}
    short = 0
    for k, v in want.items():
        if v is None:
            continue
        if got[k] > v:
            return False
        short += v - got[k]
    return short == 1 and unmarked <= 1


def partial_note(bad):
    return "{0} {1} (SIL's list: {2})".format(PARTIAL, PARTIAL_WORDS, bad)


# Sessions read before the one-unknown rule reached the Senate (2 December
# 2026) whose votes were held back as one short are read once more.
ONE_UNKNOWN_SINCE = "2026-12-02"
HELD_BACK = re.compile(r"^Senate vote \d+/\d+ \((\d{4}-\d{2}-\d{2})\) not stored: ")


def held_back_dates(conn):
    """Dates of sessions with a vote held back before ONE_UNKNOWN_SINCE."""
    try:
        rows = conn.execute("SELECT detail FROM gaps WHERE feed = ? AND detail LIKE "
                            "'Senate vote % not stored: %'", (FEED,)).fetchall()
    except Exception:
        return set()
    return {m.group(1) for (d,) in rows for m in [HELD_BACK.match(d or "")] if m}


# --- areas --------------------------------------------------------------------
# A Senate vote is classified on SIL's own title (its denominación), as a
# Chamber vote's own_areas are (tools/mx_rollcalls.classify: taxonomy-es over
# the text and its accent-free copy). SIL names no iniciativa number for the
# Chamber's watchlist, so the title is all there is.

_TAX = []


def taxonomy():
    if not _TAX:
        import mx_rollcalls
        _TAX.append(mx_rollcalls.load_taxonomy())
    return _TAX[0]


def classify(title):
    """(areas JSON, matched_terms JSON, tier) for a Senate vote's title."""
    import mx_rollcalls
    res = mx_rollcalls.classify(taxonomy(), title or "")
    return (mx_store.dumps(res.issue_areas or []), mx_store.dumps(res.matched_terms or []),
            res.tier)


def reclassify(conn, log=print):
    changed = 0
    for key, title, areas in conn.execute(
            "SELECT division_key, title, areas FROM mx_sen_divisions").fetchall():
        new, terms, tier = classify(title)
        changed += new != (areas or "[]")
        conn.execute("UPDATE mx_sen_divisions SET areas=?, matched_terms=?, tier=? "
                     "WHERE division_key=?", (new, terms, tier, key))
    conn.commit()
    log("mx-senate: reclassified; {0} vote(s) changed area".format(changed))
    return changed


# --- the walk ------------------------------------------------------------------

class Refused(Exception):
    """SIL's refusal page: stop the run, never retry around it."""


def refused(page):
    head = (page or "")[:2000]
    return "<title>Error</title>" in head and "incident ID" in head


class Run:
    def __init__(self, conn, client, today, budget, dry_run=False, log=print):
        self.conn, self.client, self.today, self.budget = conn, client, today, budget
        self.dry_run, self.log = dry_run, log
        self.gaps = self.votes = self.sessions = self.asked = self.skipped = self.props = 0
        self.unreadable = set()         # asuntos whose vote pages failed this run
        self.stopped = self.refused = False

    def gap(self, detail):
        self.gaps += 1
        db.record_gap(self.conn, FEED, detail)

    def get(self, url, slug):
        page = decode(self.client.get_bytes(url, FEED, slug))
        if refused(page):
            raise Refused(url)
        return page


def read_state(conn, key):
    row = conn.execute("SELECT status, date FROM mx_sen_reads WHERE session_key = ?",
                       (key,)).fetchone()
    return row


def owed(conn, leg, session, date, today, held_back=()):
    key = "sen-{0}-{1}".format(leg, session)
    row = read_state(conn, key)
    if not row or row[0] not in ("read", "short"):
        return True
    if date in held_back:
        on = conn.execute("SELECT read_on FROM mx_sen_reads WHERE session_key = ?",
                          (key,)).fetchone()
        if on and (on[0] or "") < ONE_UNKNOWN_SINCE:
            return True
    recent = (datetime.date.fromisoformat(today) - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    if (date or "") < recent:
        return False
    # Four runs a day (6 December 2026): a recent sitting is re-checked once a day.
    on = conn.execute("SELECT read_on FROM mx_sen_reads WHERE session_key = ?", (key,)).fetchone()
    return not (on and on[0] == today)


def store_vote(conn, leg, session, date, item, detalle, tramite, rows, today, note=None):
    key = "sen-{0}-{1}-{2}".format(leg, item["asunto"], tramite)
    aus = sum(1 for r in rows if r[2] == "Ausente")
    conn.execute(
        "INSERT INTO mx_sen_divisions (division_key, legislature, asunto, tramite, session, date, "
        "kind, title, favor, contra, abstencion, ausente, total, groups, url, first_seen, tally_note) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(division_key) DO UPDATE SET "
        "tally_note=excluded.tally_note, "
        "session=excluded.session, date=excluded.date, kind=excluded.kind, title=excluded.title, "
        "favor=excluded.favor, contra=excluded.contra, abstencion=excluded.abstencion, "
        "ausente=excluded.ausente, total=excluded.total, groups=excluded.groups, url=excluded.url",
        (key, leg, item["asunto"], tramite, session, date, item["heading"],
         detalle["title"] or item["title"], detalle["favor"], detalle["contra"],
         detalle["abstencion"], aus, detalle["total"],
         json.dumps(detalle["groups"], ensure_ascii=False), lista_url(item["asunto"], tramite),
         today, note))
    areas, terms, tier = classify(detalle["title"] or item["title"])
    conn.execute("UPDATE mx_sen_divisions SET areas=?, matched_terms=?, tier=? WHERE division_key=?",
                 (areas, terms, tier, key))
    for name, party, pos in rows:
        if pos is None:
            continue  # the one unknown: no vote is stored for that row
        mk = member_key(leg, name)
        conn.execute(
            "INSERT INTO mx_sen_members (member_key, legislature, name, party, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET "
            "party=CASE WHEN excluded.last_seen >= COALESCE(mx_sen_members.last_seen, '') "
            "THEN excluded.party ELSE mx_sen_members.party END, "
            "last_seen=MAX(COALESCE(mx_sen_members.last_seen, ''), excluded.last_seen)",
            (mk, leg, name, party, date, date))
        conn.execute("INSERT OR REPLACE INTO mx_sen_votes (division_key, member_key, position, party) "
                     "VALUES (?,?,?,?)", (key, mk, pos, party))
    return key


def ask_item(run, leg, session, date, item):
    """One asunto's vote page and roll-call lists: (stored, held back)."""
    stored = held = 0
    a = item["asunto"]
    try:
        detalle = parse_detalle(run.get(detalle_url(a), "sil-detalle-{0}".format(a)))
    except FetchError as exc:
        run.gap("Senate asunto {0} ({1}): vote detail unreadable: {2}".format(a, date, str(exc)[:100]))
        run.unreadable.add(a)
        return 0, 0
    for tramite in detalle["tramites"]:
        try:
            rows = parse_lista(run.get(lista_url(a, tramite), "sil-lista-{0}-{1}".format(a, tramite)))
        except FetchError as exc:
            run.gap("Senate vote {0}/{1} ({2}): list unreadable: {3}".format(
                a, tramite, date, str(exc)[:100]))
            run.unreadable.add(a)
            continue
        bad = check(detalle, rows)
        note = None
        if bad and one_unknown(detalle, rows):
            note = partial_note(bad)
            run.log("  mx-senate: vote {0}/{1} ({2}) stored with one senator unknown: {3}".format(
                a, tramite, date, bad))
        elif bad:
            held += 1
            run.gap("Senate vote {0}/{1} ({2}) not stored: {3}".format(a, tramite, date, bad))
            continue
        if not run.dry_run:
            store_vote(run.conn, leg, session, date, item, detalle, tramite, rows, run.today, note)
        stored += 1
    return stored, held


def read_session(run, leg, session, date):
    """Every dictamen of one session asked for its roll call. True when read to the end."""
    try:
        page = run.get(sessions_url(leg, session), "sil-sesion-{0}-{1}".format(leg, session))
    except FetchError as exc:
        run.gap("Senate session {0} ({1}) unreadable: {2}".format(session, date, str(exc)[:100]))
        return False
    items = parse_asuntos(page)
    if not run.dry_run:
        _seen, props = store_proposiciones(run.conn, leg, session, date, page, run.today)
        run.props += props
    asked = stored = held = 0
    for item in items:
        if not may_have_roll_call(item):
            continue
        if settled_without_roll_call(leg, item):
            run.skipped += 1
            continue
        if run.budget.exhausted():
            run.stopped = True
            break
        asked += 1
        got, bad = ask_item(run, leg, session, date, item)
        stored += got
        held += bad
    run.asked += asked
    run.votes += stored
    done = not run.stopped
    if not run.dry_run:
        run.conn.execute(
            "INSERT OR REPLACE INTO mx_sen_reads (session_key, legislature, session, date, asuntos, "
            "asked, votes, status, read_on) VALUES (?,?,?,?,?,?,?,?,?)",
            ("sen-{0}-{1}".format(leg, session), leg, session, date, len(items), asked, stored,
             ("short" if held else "read") if done else "partial", run.today))
        run.conn.commit()
    run.sessions += 1
    run.log("  mx-senate: {0} session {1} ({2}): {3} asunto(s), {4} dictamen(es) asked, "
            "{5} roll call(s) stored{6}".format(leg, session, date, len(items), asked, stored,
                                                "" if done else " (clock ran out)"))
    return done


# HISTORY FIRST (6 December 2026): SIL lets a run ask a few hundred pages
# before its refusal page, and on 5-6 December 17 of the 25 sessions read were
# re-checks of the last RECENT_DAYS' sittings (already read; asked again in case
# SIL added a vote late). So unread sessions come first, every legislature in
# turn, and the re-checks take what is left, except on RECHECK_WEEKDAY
# (Sunday's run), when they go first so a recent sitting is never more than a
# week stale.
RECHECK_WEEKDAY = 6


def is_recheck(conn, leg, session):
    row = read_state(conn, "sen-{0}-{1}".format(leg, session))
    return bool(row) and row[0] in ("read", "short")


def legislature_todo(run, leg):
    """(unread, re-checks) of one legislature: [(session, date)] each."""
    try:
        page = run.get(sessions_url(leg), "sil-sesiones-{0}".format(leg))
    except FetchError as exc:
        run.gap("Senate sessions of the {0}th legislature unreadable: {1}".format(leg, str(exc)[:100]))
        return [], []
    sessions = parse_sessions(page)
    held_back = held_back_dates(run.conn)
    todo = [(s, d) for s, d, _k in sessions if owed(run.conn, leg, s, d, run.today, held_back)]
    rechecks = [(s, d) for s, d in todo if is_recheck(run.conn, leg, s)]
    unread = [(s, d) for s, d in todo if not is_recheck(run.conn, leg, s)]
    run.log("mx-senate: legislature {0}: {1} session(s) listed, {2} unread, {3} recent re-check(s)"
            .format(leg, len(sessions), len(unread), len(rechecks)))
    if not sessions:
        run.gap("Senate: SIL listed no session for the {0}th legislature".format(leg))
    return unread, rechecks


def read_sessions(run, leg, todo):
    for session, date in todo:
        if run.budget.exhausted():
            run.stopped = True
        if run.stopped:
            break
        read_session(run, leg, session, date)


def read_legislature(run, leg):
    unread, rechecks = legislature_todo(run, leg)
    read_sessions(run, leg, rechecks + unread)


def read_all(run, legislatures):
    """Unread sessions of every legislature first, then the recent re-checks
    (re-checks first on RECHECK_WEEKDAY)."""
    weekly = datetime.date.fromisoformat(run.today).weekday() == RECHECK_WEEKDAY
    later = []
    for leg in legislatures:
        if run.stopped:
            break
        unread, rechecks = legislature_todo(run, leg)
        if weekly:
            read_sessions(run, leg, rechecks)
        else:
            later.append((leg, rechecks))
        read_sessions(run, leg, unread)
    if not run.stopped:
        ask_owed(run, legislatures)
    for leg, rechecks in later:
        if run.stopped:
            break
        read_sessions(run, leg, rechecks)


# ASUNTOS OWED A LOOK (20 December 2026): the sessions read before the
# first-reading rule (may_have_roll_call) are not read again; --replay-raw
# finds, in their archived pages, the asuntos the rule now asks and notes each
# in mx_record_reads ('sen-ask/<legislature>/<asunto>', status 'owed', the
# session's details in version). Every run asks them after the unread
# sessions, newest first, within its clock.
ASK_DOC = "sen-ask/{0}/{1}"


def queue_owed(conn, leg, session, date, page, today):
    """Note the asuntos of an archived session page owed a look: count noted."""
    noted = 0
    for item in parse_asuntos(page):
        if (not may_have_roll_call(item) or asked_before_20_december(item)
                or settled_without_roll_call(leg, item)):
            continue
        doc = ASK_DOC.format(leg, item["asunto"])
        if conn.execute("SELECT 1 FROM mx_record_reads WHERE doc_id = ?", (doc,)).fetchone():
            continue
        if conn.execute("SELECT 1 FROM mx_sen_divisions WHERE asunto = ?", (item["asunto"],)).fetchone():
            continue
        cs.mark_read(conn, "mx", doc, FEED, date, json.dumps(
            {"session": session, "heading": item["heading"], "title": item["title"],
             "tramite": item["tramite"]}, ensure_ascii=False), 0, 0, 0, today, status="owed")
        noted += 1
    return noted


def reowe_unreadable(conn):
    """Asuntos marked asked (nothing stored) by a run whose vote page failed to
    download (before 20 December 2026 a failure was marked asked): owed again."""
    back = 0
    try:
        conn.execute("SELECT 1 FROM gaps LIMIT 1")
    except sqlite3.OperationalError:
        return 0
    for doc, in conn.execute("SELECT doc_id FROM mx_record_reads WHERE doc_id LIKE 'sen-ask/%' "
                             "AND status = 'asked' AND COALESCE(matched, 0) = 0").fetchall():
        a = doc.split("/")[2]
        if conn.execute("SELECT 1 FROM gaps WHERE feed = ? AND (detail LIKE ? OR detail LIKE ?) "
                        "LIMIT 1", (FEED, "Senate asunto {0} (%unreadable%".format(a),
                                    "Senate vote {0}/%list unreadable%".format(a))).fetchone():
            conn.execute("UPDATE mx_record_reads SET status = 'owed' WHERE doc_id = ?", (doc,))
            back += 1
    return back


def ask_owed(run, legislatures):
    if run.conn is None:
        return
    try:
        rows = owed_rows(run.conn)
    except sqlite3.OperationalError:
        return                          # no mx_record_reads yet: nothing noted
    _ask_rows(run, legislatures, rows)


def owed_rows(conn):
    return conn.execute("SELECT doc_id, date, version FROM mx_record_reads WHERE feed = ? "
                            "AND status = 'owed' AND doc_id LIKE 'sen-ask/%' ORDER BY date DESC",
                            (FEED,)).fetchall()


def _ask_rows(run, legislatures, rows):
    for doc, date, version in rows:
        leg, asunto = (int(x) for x in doc.split("/")[1:3])
        if leg not in legislatures:
            continue
        if run.budget.exhausted():
            run.stopped = True
        if run.stopped:
            break
        info = json.loads(version)
        item = {"asunto": asunto, "heading": info["heading"], "title": info["title"],
                "tramite": info["tramite"]}
        got, held = ask_item(run, leg, info["session"], date, item)
        run.asked += 1
        run.votes += got
        if not run.dry_run and not run.stopped and asunto not in run.unreadable:
            run.conn.execute("UPDATE mx_record_reads SET status = ?, matched = ?, read_on = ? "
                             "WHERE doc_id = ?", ("short" if held else "asked", got, run.today, doc))
            run.conn.commit()
        run.log("  mx-senate: owed asunto {0} ({1}, {2}): {3} roll call(s) stored".format(
            asunto, date, info["heading"][:40], got))


def replay_raw(conn, raw_dir, today, log=print):
    """Senators' proposiciones from every archived session page (newest copy of each)."""
    import glob
    import gzip
    pages = {}
    for path in sorted(glob.glob(os.path.join(raw_dir, "*", FEED + "_sil-sesion-*.json.gz"))):
        m = re.search(r"sil-sesion-(\d+)-(\d+)\.json\.gz$", path)
        if m:
            pages[(int(m.group(1)), int(m.group(2)))] = path      # sorted: the latest folder wins
    sessions = seen = stored = undated = owed_n = 0
    for (leg, session), path in sorted(pages.items()):
        row = conn.execute("SELECT date FROM mx_sen_reads WHERE session_key = ?",
                           ("sen-{0}-{1}".format(leg, session),)).fetchone()
        if not row or not row[0]:
            undated += 1
            continue
        with gzip.open(path) as fh:
            page = decode(fh.read())
        got = store_proposiciones(conn, leg, session, row[0], page, today)
        owed_n += queue_owed(conn, leg, session, row[0], page, today)
        sessions += 1
        seen += got[0]
        stored += got[1]
    owed_n += reowe_unreadable(conn)
    conn.commit()
    log("mx-senate: replayed {0} session page(s) ({1} with no read date): {2} proposición(es), "
        "{3} on our ground stored; {4} asunto(s) noted as owed a roll-call look".format(
            sessions, undated, seen, stored, owed_n))
    return sessions, seen, stored


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--legislatures", nargs="+", type=int, default=[66, 65, 64, 63, 62, 61])
    ap.add_argument("--budget-seconds", type=float, default=3600.0)
    ap.add_argument("--dry-run", action="store_true", help="fetch and check; store nothing")
    ap.add_argument("--replay-raw", action="store_true",
                    help="store senators' proposiciones from the session pages already in "
                         "--raw-dir (no request)")
    ap.add_argument("--reclassify", action="store_true",
                    help="re-derive the stored votes' areas from their titles, offline")
    args = ap.parse_args(argv)
    bad = [x for x in args.legislatures if x not in LEGISLATURES]
    if bad:
        ap.error("unknown legislature(s): {0}".format(bad))
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    mx_store.ensure_schema(conn)
    cs.ensure_schema(conn, ("mx",))
    if args.replay_raw:
        replay_raw(conn, args.raw_dir, today)
        conn.close()
        return 0
    if args.reclassify:
        reclassify(conn)
        conn.close()
        return 0
    run = Run(conn, make_client(args.raw_dir), today, drain.Budget(args.budget_seconds),
              dry_run=args.dry_run)
    try:
        read_all(run, args.legislatures)
    except Refused as exc:
        run.stopped = run.refused = True
        run.gap("Senate: SIL refused the reader (its 'page can't be displayed' page) at {0}; "
                "stopped, the rest stays owed".format(str(exc)[-90:]))
    conn.commit()
    print("mx-senate: {0} session(s) read, {1} dictamen(es) asked ({5} settled without a roll "
          "call, not asked), {2} roll call(s) stored, {6} proposición(es) on our ground, "
          "{3} gap(s){4}".format(run.sessions, run.asked, run.votes, run.gaps,
                                 "; " + run.budget.disclose("sessions", run.sessions)
                                 if run.stopped and not run.refused else "", run.skipped, run.props))
    return 3 if run.gaps else 0


if __name__ == "__main__":
    sys.exit(main())
