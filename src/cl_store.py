"""Tables for the Chile National Congress monitor (phase 1, 9 October 2026):
deputies and senators, bills (proyectos de ley) keyed by boletín, recorded
votes in both chambers and every member's position.

See docs/chile-scope.md for what was measured and why. The schema follows
the US precedent (src/us_store.py): its own module, idempotent statements,
created by db.init_db so every store carries it and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/cl_*.py writes these tables,
and nothing here touches another jurisdiction's table.

KEYS.
  * A bill is its BOLETÍN, '15805-07': the number the Congress gives a bill
    on entry, shared by both chambers and the BCN, with the committee suffix.
    Never the title: Chile files dozens of near-identical "Modifica la ley N°
    20.370 ..." bills a year.
  * A member is '<chamber>-<source id>': 'D-803' is the Cámara's own deputy
    Id, 'S-1110' the Senate's PARLID. A Senate vote names its senators only
    as "Gatica B., María José"; a name the senator list cannot resolve is kept
    as 'S-?<folded name>' rather than guessed (and counted in the summary).
  * A Cámara division is 'camara-<Votacion Id>'. The Senate publishes no vote
    ID at all, so a Senate division is 'senado-<boletín number>-<12 hex>', a
    hash of the session, date, stage, kind and the vote's own text.

PARTY IS STORED PER VOTE. The Cámara gives each deputy's militancias with
dates, so `cl_votes.party` is the party on the day of the vote. The Senate
gives only the current party, so a Senate vote carries the party at the time
of collection; that is weaker and the scope doc says so.

RESULTS ARE STORED IN THE SOURCE'S OWN WORDS. The Cámara labels some split
votes "Unánime" (59-67 on 12 May 2025, vote 82260): never derive a verdict
from that field without the counts beside it.
"""

from __future__ import annotations

import json
import os

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS cl_members (
        member_key   TEXT PRIMARY KEY,   -- 'D-803' (Cámara Id), 'S-1110' (Senate PARLID)
        chamber      TEXT NOT NULL,      -- 'camara' / 'senado'
        source_id    TEXT,               -- the chamber's own ID; NULL if unresolved
        name         TEXT,               -- 'René Alinco Bustos'
        party        TEXT,               -- latest seen; see cl_votes.party
        sex          TEXT,
        region       TEXT,
        district     TEXT,               -- distrito (Cámara) or circunscripción (Senado)
        as_of        TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS cl_party_spells (
        member_key   TEXT NOT NULL,
        party        TEXT NOT NULL,      -- the Cámara's alias: 'PC', 'IND', 'REP'
        party_name   TEXT,
        start        TEXT NOT NULL,      -- ISO date
        end          TEXT,               -- ISO date, NULL when open
        PRIMARY KEY (member_key, start)
    )""",
    """CREATE TABLE IF NOT EXISTS cl_bills (
        boletin      TEXT PRIMARY KEY,   -- '15805-07'
        number       INTEGER NOT NULL,   -- 15805: what the Senate's vote service takes
        title        TEXT,
        introduced   TEXT,               -- ISO date
        initiative   TEXT,               -- 'Moción' (members) / 'Mensaje' (the President)
        origin       TEXT,               -- chamber of origin, as printed
        stage        TEXT,               -- Senate 'etapa': 'Segundo trámite constitucional (Senado)'
        substage     TEXT,
        status       TEXT,               -- 'En tramitación', 'Publicado', 'Archivado' ...
        urgency      TEXT,               -- current urgency: 'Suma', 'Discusión inmediata'
        law_number   TEXT,               -- once published
        subjects     TEXT,               -- JSON list: the Senate's materias
        authors      TEXT,               -- JSON list of names as printed
        areas        TEXT,               -- JSON list; taxonomy + watchlist-cl by boletín
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS cl_divisions (
        division_key TEXT PRIMARY KEY,   -- 'camara-90328' / 'senado-15805-1a2b3c4d5e6f'
        chamber      TEXT NOT NULL,      -- 'camara' / 'senado'
        source_id    TEXT,               -- the Cámara's Votacion Id; the Senate's session '29/372'
        date         TEXT,               -- ISO date (Cámara: date and time)
        boletin      TEXT,               -- NULL for resolutions, agreements, procedure
        kind         TEXT,               -- Cámara Tipo ('Proyecto de Ley', 'Proyecto de Resolución'),
                                         -- Senate TIPOVOTACION ('Discusión general')
        description  TEXT,               -- Cámara Descripcion: 'Boletín N° 15805-07'
        text         TEXT,               -- what was voted: Cámara Articulo, Senate TEMA
        stage        TEXT,               -- trámite constitucional / etapa
        quorum       TEXT,
        result       TEXT,               -- the source's own words, never derived
        yes          INTEGER,
        no           INTEGER,
        abstain      INTEGER,
        paired       INTEGER,            -- Cámara TotalDispensado / Senate PAREO
        own_areas    TEXT,               -- JSON: matched on the vote's OWN text
        areas        TEXT,               -- JSON: own + the bill's
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS cl_votes (
        division_key TEXT NOT NULL,
        member_key   TEXT NOT NULL,
        position     TEXT,               -- the source's word: 'Afirmativo', 'En Contra', 'Si', 'Pareo'
        party        TEXT,               -- AT THE VOTE (Cámara); at collection (Senado)
        PRIMARY KEY (division_key, member_key)
    ) WITHOUT ROWID""",
    # Proyectos de resolución of the Cámara (23 October 2026: RIS-IT Support /
    # Cámara Unidad de Informática replies): from the Open Data's
    # WSProyectosResolucion (tools/cl_resolutions.py), never www.camara.cl.
    # A resolution's NUMBER is unique only within a legislative period, so
    # the key is '<period>:<number>' ('2026-2030:76'); a Cámara vote on
    # "Proyecto de Resolución N° 76" finds it by the period of its date
    # (period_for). Every resolution listed is stored (a vote may name one
    # off our ground); areas are matched on the materia.
    """CREATE TABLE IF NOT EXISTS cl_resolutions (
        res_key      TEXT PRIMARY KEY,   -- '2026-2030:76'
        source_id    INTEGER NOT NULL,   -- the Cámara's Id (8875), what the detail call takes
        number       INTEGER NOT NULL,   -- 76: unique within the period
        period       TEXT NOT NULL,      -- '2026-2030', the Cámara's Periodo Nombre
        period_id    INTEGER,            -- 11
        date         TEXT,               -- FechaIngreso, ISO date
        status       TEXT,               -- Estado: 'En trámite', 'Aprobado', 'Rechazado' ...
        materia      TEXT,               -- what it asks, the Cámara's own words
        authors      TEXT,               -- JSON [{"key": "D-1114", "name": ..., "order": 1}], from the detail
        replies      TEXT,               -- JSON: the oficios answered (RespuestasRecibidas)
        areas        TEXT,               -- JSON; taxonomy-es (cl) on the materia
        matched_terms TEXT,
        tier         INTEGER,
        detail_read  TEXT,               -- when the detail (authors) was last read; NULL never
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS cl_resolutions_num ON cl_resolutions (period, number)",
    "CREATE INDEX IF NOT EXISTS cl_divisions_bill ON cl_divisions (boletin)",
    "CREATE INDEX IF NOT EXISTS cl_votes_member ON cl_votes (member_key)",
)

# The BCN's and the Senate's old list's ids for senators the Senate itself gives
# another (11 December 2026): read from both, one senator stood twice in 28
# votes. The Senate's own id is the one kept.
SENATE_ID = {"1264": "1512",      # Andrés Longton Herrera
             "1144": "1513"}      # Vlado Mirosevic Verdugo


def senate_id(pid):
    return SENATE_ID.get(str(pid), str(pid))


def one_senate_id(conn):
    """Votes stored under a senator's other id, given the one kept; a vote
    already holding that one is left (src/votes_set_aside.py). Returns the count."""
    n = 0
    for old, new in SENATE_ID.items():
        old, new = "S-" + old, "S-" + new
        if not conn.execute("SELECT 1 FROM cl_members WHERE member_key=?", (new,)).fetchone():
            continue
        for (div,) in conn.execute(
                "SELECT division_key FROM cl_votes WHERE member_key=? AND division_key NOT IN "
                "(SELECT division_key FROM cl_votes WHERE member_key=?)", (old, new)).fetchall():
            conn.execute("UPDATE cl_votes SET member_key=? WHERE division_key=? AND member_key=?",
                         (new, div, old))
            n += 1
    conn.commit()
    return n


# The Tribunal Constitucional's judgments (tools/cl_tc_rulings.py, 22 December
# 2026), in the shared court shape (src/courts.py).
from src import courts as _courts  # noqa: E402

SCHEMA = tuple(SCHEMA) + tuple(_courts.schema("cl"))

TABLES = ("cl_members", "cl_party_spells", "cl_bills", "cl_divisions", "cl_votes", "cl_resolutions",
          "cl_rulings")


def ensure_schema(conn):
    from src import votes_set_aside   # duplicate vote rows, kept
    from src import vote_intern   # the votes table is stored as numbers (src/vote_intern.py)
    vote_intern.run_schema(conn, SCHEMA)
    votes_set_aside.ensure_schema(conn, 'cl')
    conn.commit()
    return conn


# --- the Chile watchlist, applied by BOLETÍN ---------------------------------
#
# Keyed, never titled, as in the US: the Chilean euthanasia bill is called
# "Sobre muerte digna y cuidados paliativos", and "cuidados paliativos" alone
# would also claim every palliative-care funding bill.

_WATCH = {}


def watchlist(path=None):
    """{boletin: (areas, why)} from config/watchlist-cl.yaml."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-cl.yaml")
    if path not in _WATCH:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _WATCH[path] = {str(k): (list(v.get("areas") or []), v.get("why"))
                        for k, v in (raw.get("bills") or {}).items()}
    return _WATCH[path]


def add_watch_areas(res, boletin, path=None):
    """Union a watched bill's areas into a FilterResult, in place."""
    hit = watchlist(path).get(boletin or "")
    if not hit:
        return res
    areas, _why = hit
    res.issue_areas = sorted(set(res.issue_areas or []) | set(areas))
    res.watchlist_hits = list(res.watchlist_hits or []) + ["watch:" + boletin]
    if res.tier is None:
        res.tier = 2
    return res


# --- vote-level watch, by DIVISION KEY ------------------------------------------
#
# A few Cámara votes say nothing on their own and hang on no bill that would
# lend them an area: a "Creación Comisión Investigadora" or "Otros" line, or
# one of hundreds of budget-glosa votes whose bill (the Ley de Presupuestos)
# is on no ground at all. The `votes:` section of the same file names them by
# division key ('camara-41286'); their areas are the vote's OWN (13 October
# 2026, the puberty blocker vote audit: the four PAIG votes).

_VOTE_WATCH = {}


def vote_watchlist(path=None):
    """{division_key: (areas, why)} from the `votes:` section of config/watchlist-cl.yaml."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-cl.yaml")
    if path not in _VOTE_WATCH:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _VOTE_WATCH[path] = {str(k): (list(v.get("areas") or []), v.get("why"))
                             for k, v in (raw.get("votes") or {}).items()}
    return _VOTE_WATCH[path]


def add_vote_watch_areas(res, division_key, path=None):
    """Union a watched vote's areas into its own FilterResult, in place."""
    hit = vote_watchlist(path).get(division_key or "")
    if not hit:
        return res
    areas, _why = hit
    res.issue_areas = sorted(set(res.issue_areas or []) | set(areas))
    res.matched_terms = list(res.matched_terms or []) + ["watch:" + division_key]
    if res.tier is None:
        res.tier = 2
    return res


def dumps(values):
    return json.dumps(values or [], ensure_ascii=False)


# --- resolutions: the legislative period of a date and of a vote ----------------
#
# The Cámara's periods run from 11 March every four years ('2022-2026' began
# on 11 March 2022, '2026-2030' on 11 March 2026); a resolution's number is
# unique only within one (23 October 2026: RIS-IT Support / Cámara Unidad de Informática
# replies).

import re as _re

PERIOD_START_MD = "03-11"
_RES = _re.compile(r"Proyecto\s+de\s+Resoluci[óo]n\s+N[°º]?\s*(?P<n>\d[\d.]*)", _re.I)


def period_for(date):
    """'2026-2030' for '2026-10-21'; '2022-2026' for '2026-03-10'."""
    d = str(date or "")[:10]
    if not _re.match(r"\d{4}-\d{2}-\d{2}$", d):
        return None
    y = int(d[:4])
    start = 2002 + 4 * ((y - 2002) // 4)
    if d < "{0}-{1}".format(start, PERIOD_START_MD):
        start -= 4
    return "{0}-{1}".format(start, start + 4)


def resolution_number(text):
    """76 for 'Proyecto de Resolución N° 76' (or 'N° 1.044'), else None."""
    m = _RES.search(" ".join(str(text or "").split()))
    return int(m.group("n").replace(".", "")) if m else None


def resolution_key(date, text):
    """'2026-2030:76' for a Cámara vote on a numbered resolution, else None."""
    n, period = resolution_number(text), period_for(date)
    return "{0}:{1}".format(period, n) if n is not None and period else None
