"""Tables for the Mexico monitor (phase 1, 9 October 2026): the Chamber of
Deputies' members, iniciativas with their progress, recorded votes and
every deputy's position.

See docs/mexico-scope.md for what was measured and why. The schema follows
the US precedent (src/us_store.py): its own module, idempotent statements,
created by db.init_db so every store carries it and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/mx_*.py writes these tables,
and nothing here touches another jurisdiction's table.

KEYS, NEVER TITLES.
  * A deputy is '<legislature>/<dipt>', '66/391': the Chamber's own
    information system (SITL, sitl.diputados.gob.mx) numbers deputies per
    legislature, and the same person in the next legislature is a new key.
  * An iniciativa is '<legislature>/<number>', '66/7223': the sequence
    number the Gaceta Parlamentaria prints at the end of every entry. The
    newest entries carry a PROVISIONAL number instead ('(783X)'), which is
    replaced within weeks; they are stored under '66/p/<gaceta anchor>' with
    provisional=1 and re-keyed in place when the real number appears (the
    Gaceta anchor is the link between the two). The watchlist only ever
    uses real numbers.
  * A division is 'dip-<legislature>-<votaciont>', 'dip-66-2': SITL's own
    vote id, unique across the legislature.

PARTY IS STORED PER VOTE: `mx_votes.party` is the parliamentary group SITL
filed that deputy under on that vote. `mx_members.party` is only the latest.

A LEGISLATURE ENDS ON 31 AUGUST OF ITS THIRD YEAR (the LXVI on 31 August
2027). Pending iniciativas do not all die then (Reglamento article 287
carries some over), so `mx_iniciativas.status` is what the board reads.
"""

from __future__ import annotations

import json
import os

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS mx_members (
        member_key   TEXT PRIMARY KEY,   -- '66/391': legislature/SITL dipt
        legislature  INTEGER NOT NULL,
        dipt         INTEGER NOT NULL,
        name         TEXT,               -- as SITL prints it: surnames first
        party        TEXT,               -- latest seen; see mx_votes.party
        entidad      TEXT,               -- the state
        distrito     TEXT,               -- 'Dtto. 6' or 'Circ. 3' (list seat)
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS mx_iniciativas (
        ini_key      TEXT PRIMARY KEY,   -- '66/7223', or '66/p/<anchor>' (provisional)
        legislature  INTEGER NOT NULL,
        number       INTEGER,            -- NULL while provisional
        provisional  INTEGER NOT NULL DEFAULT 0,
        kind         TEXT,               -- 'iniciativa' / 'minuta' (sent by the Senate)
        title        TEXT,
        presenter    TEXT,               -- the 'Presentada por' line, verbatim
        origin       TEXT,               -- diputados / senado / ejecutivo / congreso_local / ciudadanos / otro
        party        TEXT,               -- as printed after the presenter, if any
        turno        TEXT,               -- committee(s) it was sent to
        status       TEXT,               -- latest step: turnada, dictaminada, aprobada, ...
        status_lines TEXT,               -- JSON list: every progress line, verbatim
        presented    TEXT,               -- ISO date of the Gaceta issue
        period       TEXT,               -- the Gaceta list it came from: 'a3primero'
        gaceta_ref   TEXT,               -- '/Gaceta/66/2026/sep/20260901-II.html#Iniciativa3'
        vote_tables  TEXT,               -- JSON list of Gaceta vote tables it links to
        areas        TEXT,               -- JSON list; taxonomy-es (once approved) + watchlist-mx
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS mx_divisions (
        division_key TEXT PRIMARY KEY,   -- 'dip-66-2'
        chamber      TEXT NOT NULL,      -- 'diputados' (the Senate is blocked; see the scope doc)
        legislature  INTEGER NOT NULL,
        votaciont    INTEGER NOT NULL,   -- SITL's vote id
        pert         INTEGER,            -- SITL's period id
        period       TEXT,               -- 'Primer Período de Sesiones Ordinarias del Tercer Año'
        date         TEXT,               -- ISO date
        title        TEXT,               -- what was voted, as SITL prints it (upper case)
        favor        INTEGER,
        contra       INTEGER,
        abstencion   INTEGER,
        solo_asistencia INTEGER,         -- present, did not vote ('Quórum' in the Gaceta)
        ausente      INTEGER,
        total        INTEGER,
        groups       TEXT,               -- JSON {group: [favor, contra, abst, asist, ausente, total]}
        gaceta_tabla TEXT,               -- '/Gaceta/Votaciones/66/tabla1or1-1.php3', when matched
        ini_keys     TEXT,               -- JSON: iniciativas whose Gaceta entry links that table
        positions    INTEGER,            -- positions stored; NULL until the lists are read
        own_areas    TEXT,               -- JSON: matched on the vote's OWN title
        areas        TEXT,               -- JSON: own + its iniciativas' + watchlist-mx
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS mx_votes (
        division_key TEXT NOT NULL,
        member_key   TEXT NOT NULL,
        position     TEXT,               -- 'A favor' / 'En contra' / 'Abstención' / 'Solo asistencia' / 'Ausente'
        party        TEXT,               -- AT THE VOTE: 'MORENA', 'PAN', ...
        PRIMARY KEY (division_key, member_key)
    ) WITHOUT ROWID""",
    "CREATE INDEX IF NOT EXISTS mx_votes_member ON mx_votes (member_key)",
    "CREATE INDEX IF NOT EXISTS mx_iniciativas_ref ON mx_iniciativas (gaceta_ref)",
)

# The reservas the Chamber decided before a vote on reserved articles (20
# October 2026, branch gaps-latam): written only by tools/mx_reservas.py, from
# the Gaceta Parlamentaria's "Proyecto de Acta" of the sitting, tied to the
# vote by its date and its printed tally. One row per reserva as the acta
# narrates it: who presented it, for which group, and its fate.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS mx_reservas (
        division_key TEXT NOT NULL,      -- the reserved-articles vote, 'dip-66-119'
        seq          INTEGER NOT NULL,   -- order in the acta
        presenter    TEXT,               -- as the acta prints the deputy
        party        TEXT,               -- the group named with the presenter
        fate         TEXT,               -- 'aceptada' / 'desechada' / 'retirada' / 'admitida' / NULL
        text         TEXT,               -- the acta's own words on the reserva (what it proposed)
        acta_url     TEXT,               -- the Gaceta day issue carrying the acta
        areas        TEXT,               -- JSON: taxonomy-es (mx) on the reserva's words; review only
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        PRIMARY KEY (division_key, seq)
    )""",
)

# The GitHub half widened (23 October 2026: Chris, 'Try everything here now';
# tools/mx_gaceta.py). Seat changes narrated by the Gaceta's Proyecto de Acta
# (a deputy's oath on taking a seat, a leave, a return), and each sitting
# deputy's SITL curricula. Written only by tools/mx_gaceta.py.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS mx_seat_events (
        event_key    TEXT PRIMARY KEY,   -- sha1 of name|event|effective
        legislature  INTEGER NOT NULL,
        member_key   TEXT,               -- '66/<dipt>' when the name matches one deputy
        name         TEXT,               -- as the acta prints it
        party        TEXT,               -- as the acta prints it, if it does
        event        TEXT NOT NULL,      -- 'protesta' (takes the seat) / 'licencia' / 'reincorporacion'
        effective    TEXT,               -- ISO: the oath's sitting, or 'a partir del ...'
        sitting      TEXT,               -- ISO: the sitting the acta narrates
        seat         TEXT,               -- 'cuarto distrito electoral del estado de Veracruz'
        text         TEXT,               -- the acta's sentence, verbatim
        url          TEXT,               -- the Gaceta day issue carrying the acta
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS mx_profiles (
        member_key   TEXT PRIMARY KEY,   -- '66/<dipt>'
        principio    TEXT,               -- 'Mayoría Relativa' / 'Representación Proporcional'
        entidad      TEXT,
        distrito     TEXT,               -- the district number, or the circunscripción
        curul        TEXT,               -- the seat in the chamber, 'K-407'
        suplente     TEXT,               -- the substitute elected with the deputy
        commissions  TEXT,               -- JSON: [{"name", "role", "comt"}]
        url          TEXT,
        read_on      TEXT,
        first_seen   TEXT
    )""",
)

# THE SENATE (25 November 2026: Chris, "keep looking for alternates"). The
# Senate's own site is closed to us (Imperva refuses the cloud, the Mini and
# GitHub's runners), but the Secretaría de Gobernación's Legislative
# Information System (SIL, sil.gobernacion.gob.mx) publishes the Senate's
# sessions, the asuntos of each and, for an asunto voted by roll call, every
# senator's vote. Written only by tools/mx_senate.py, on the Mac Mini. Kept in
# tables of its own so nothing that reads the deputies (mx_members: SITL ids,
# "sitting" = the newest legislature) mistakes a senator for one.
#   * A senator is 'sen/<legislature>/<name-slug>': SIL's vote lists carry no
#     id, and the same person in the next legislature is a new key.
#   * A division is 'sen-<legislature>-<asunto>-<tramite>': SIL's own ids.
#     SIL itemises one roll call per asunto (OpenCodice's notes agree); the
#     asunto's other nominal votes keep only the tally in its trámites.
#   * A session read is 'sen-<legislature>-<CveSesion>' in mx_sen_reads.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS mx_sen_members (
        member_key   TEXT PRIMARY KEY,   -- 'sen/66/heriberto-marcelo-aguilar-castillo'
        legislature  INTEGER NOT NULL,
        name         TEXT,               -- as SIL prints it, without 'Sen.' and the party
        party        TEXT,               -- latest seen; see mx_sen_votes.party
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS mx_sen_divisions (
        division_key TEXT PRIMARY KEY,   -- 'sen-66-5146374-5147018'
        legislature  INTEGER NOT NULL,
        asunto       INTEGER NOT NULL,   -- SIL ClaveAsunto
        tramite      INTEGER NOT NULL,   -- SIL ClaveTramite
        session      INTEGER,            -- SIL CveSesion
        date         TEXT,               -- ISO date of the session
        kind         TEXT,               -- the session list's heading: 'Dictamen a discusión'
        title        TEXT,               -- SIL's denominación
        favor        INTEGER,
        contra       INTEGER,
        abstencion   INTEGER,
        ausente      INTEGER,
        total        INTEGER,
        groups       TEXT,               -- JSON: SIL's tally by group
        url          TEXT,               -- the vote list on SIL
        first_seen   TEXT,
        tally_note   TEXT                -- '* ...' when one senator's vote is unknown
    )""",
    """CREATE TABLE IF NOT EXISTS mx_sen_votes (
        division_key TEXT NOT NULL,
        member_key   TEXT NOT NULL,
        position     TEXT,               -- 'A favor' / 'En contra' / 'Abstención' / 'Ausente'
        party        TEXT,               -- AT THE VOTE, as SIL prints it
        PRIMARY KEY (division_key, member_key)
    ) WITHOUT ROWID""",
    "CREATE INDEX IF NOT EXISTS mx_sen_votes_member ON mx_sen_votes (member_key)",
    """CREATE TABLE IF NOT EXISTS mx_sen_reads (
        session_key  TEXT PRIMARY KEY,   -- 'sen-61-2723536'
        legislature  INTEGER NOT NULL,
        session      INTEGER NOT NULL,
        date         TEXT,
        asuntos      INTEGER,            -- asuntos the session lists
        asked        INTEGER,            -- of them, dictámenes asked for a roll call
        votes        INTEGER,            -- roll calls stored
        status       TEXT,               -- 'read' / 'partial'
        read_on      TEXT
    )""",
)

# Parity package 6 (21 October 2026): the top court's rulings on our ground,
# the shared shape (src/courts.py); written only by tools/country_courts.py mx.
from src import courts as _courts  # noqa: E402

SCHEMA = SCHEMA + _courts.schema("mx")

TABLES = ("mx_members", "mx_iniciativas", "mx_divisions", "mx_votes", "mx_reservas", "mx_rulings",
          "mx_seat_events", "mx_profiles", "mx_sen_members", "mx_sen_divisions", "mx_sen_votes",
          "mx_sen_reads")


# Columns added after a table first shipped (CREATE TABLE IF NOT EXISTS
# leaves an existing table as it was).
ADDED_COLUMNS = (("mx_sen_divisions", "tally_note", "TEXT"),
                 # Areas on SIL's own title (5 December 2026), as mx_divisions.own_areas.
                 ("mx_sen_divisions", "areas", "TEXT"),
                 ("mx_sen_divisions", "matched_terms", "TEXT"),
                 ("mx_sen_divisions", "tier", "INTEGER"))


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    for table, column, kind in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if column not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, column, kind))
    conn.commit()
    return conn


# --- the Mexico watchlist, applied by iniciativa KEY -------------------------
#
# Keyed by the Gaceta's iniciativa number, never by title: Mexican titles
# are formulaic ("Que reforma el artículo 4o. de la Constitución...") and
# hundreds share their opening words. A vote carries no iniciativa number,
# so an entry may also name the SITL votes (votaciont) that decided it.

_WATCH = {}


def watchlist(path=None):
    """{ini_key: {"areas": [...], "why": str, "votaciones": [int, ...]}}."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-mx.yaml")
    if path not in _WATCH:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _WATCH[path] = {str(k): {"areas": list(v.get("areas") or []), "why": v.get("why"),
                                 "votaciones": [int(x) for x in (v.get("votaciones") or [])]}
                        for k, v in (raw.get("iniciativas") or {}).items()}
    return _WATCH[path]


def watched_votes(path=None):
    """{votaciont: (ini_key, areas)} from the watchlist's `votaciones` lists."""
    out = {}
    for key, spec in watchlist(path).items():
        for v in spec["votaciones"]:
            out[v] = (key, spec["areas"])
    return out


def add_watch_areas(res, ini_key, path=None):
    """Union a watched iniciativa's areas into a FilterResult, in place, and
    say so in watchlist_hits so the stored row shows where the area came from."""
    hit = watchlist(path).get(ini_key)
    if not hit:
        return res
    res.issue_areas = sorted(set(res.issue_areas or []) | set(hit["areas"]))
    res.watchlist_hits = list(res.watchlist_hits or []) + ["watch:" + ini_key]
    if res.tier is None:
        res.tier = 2
    return res


def dumps(values):
    return json.dumps(values or [], ensure_ascii=False)
