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

# Parity package 6 (21 October 2026): the top court's rulings on our ground,
# the shared shape (src/courts.py); written only by tools/country_courts.py mx.
from src import courts as _courts  # noqa: E402

SCHEMA = SCHEMA + _courts.schema("mx")

# The Chamber's committees from the GraphQL API behind web.diputados.gob.mx
# (tools/mx_committees.py, 29 October 2026: Chris approved, "Yes"; GitHub
# runners only). Office location and telephone extension are never asked for.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS mx_committees (
        oid          TEXT PRIMARY KEY,   -- the API's Oid (the uuid in /inicio/comision/<uuid>)
        legislature  TEXT,               -- the Legislacion the list was asked for: 'LXVI'
        name         TEXT,               -- Nombre
        short_name   TEXT,               -- NombreCorto
        acronym      TEXT,               -- AcronimoComision
        id_comision  TEXT,               -- IdComision
        members_read TEXT,               -- the day getIntComision was last read
        meetings_read TEXT,              -- the day getReunionComision was last read
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS mx_committee_members (
        committee_oid TEXT NOT NULL,
        member_oid   TEXT NOT NULL,      -- OidDiputado
        member_key   TEXT,               -- '66/<dipt>' when the name matches one deputy (mx_members)
        name         TEXT,               -- DiputadoNombre; NULL when the API says OcultarNombre
        party        TEXT,               -- Partido, as served
        role         TEXT,               -- Rol: 'Presidente', 'Secretaria', 'Integrante' ...
        role_order   INTEGER,            -- OrdenRol
        state        TEXT,               -- Estado (the deputy's state)
        on_leave     TEXT,               -- Licencia, as served
        last_seen    TEXT,
        PRIMARY KEY (committee_oid, member_oid)
    )""",
    """CREATE TABLE IF NOT EXISTS mx_committee_meetings (
        oid          TEXT PRIMARY KEY,   -- the meeting's Oid
        committee_oid TEXT,
        committee    TEXT,               -- NombreComision
        name         TEXT,               -- NombreReunion: 'Décima Reunión Ordinaria'
        date         TEXT,               -- ISO, from Fecha
        time         TEXT,               -- 'HH:MM' when Fecha carries one
        convocatoria TEXT,               -- UrlConvocatoria
        orden_dia    TEXT,               -- UrlOrdenDia
        asistencia   TEXT,               -- UrlListaAsistencia
        acta         TEXT,               -- UrlActa
        estenografica TEXT,              -- UrlVersionEstenografica
        first_seen   TEXT,
        last_seen    TEXT
    )""",
)

TABLES = ("mx_members", "mx_iniciativas", "mx_divisions", "mx_votes", "mx_reservas", "mx_rulings",
          "mx_seat_events", "mx_profiles", "mx_committees", "mx_committee_members",
          "mx_committee_meetings")


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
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
