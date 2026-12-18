"""Tables for the Peru Congress monitor (phase 1, 9 October 2026): members of
both chambers, proyectos de ley, plenary votes and every member's position.

See docs/peru-scope.md for what was measured and why. The schema follows the
US precedent (src/us_store.py): its own module, idempotent statements,
created by db.init_db so every store carries it and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/pe_*.py writes these tables,
and nothing here touches another jurisdiction's table.

BICAMERAL SINCE 27 JULY 2026. The 2026-2031 Congress has a Senado (60) and a
Camara de Diputados (130). `chamber` is 'senado' or 'diputados' everywhere;
a proyecto of the old single chamber (and the few still filed to the
Congress as a whole) carries 'congreso'.

KEYS. A proyecto is the Congress's own number string, exactly as the
Sistema de Proyectos de Ley prints it: '00553-2026-2031-CD',
'00013-2026-2031-S', '00006-2026-2031-CR', and for the 2021-2026 Congress
'14864/2025-CR'. Numbers restart per chamber and per period, so the bare
number is never a key and the title never is. A member is
'<chamber>/<slug>', the chamber site's own WordPress slug
('senado/velasquez-garcia-miguel-angel'). A division is
'<chamber>/<record id>': the vote system prints a record id at the foot of
every page ('41010 - 58450 - 10009 - S'), unique per vote.

POSITIONS COME FROM PROVISIONAL RECORDS. The signed vote records are
printer scans with no text layer; the provisional "copia informativa"
uploaded first is a digital export with one (docs/peru-scope.md). So a
division row says `provisional = 1`, and `counts_match` says whether the
positions parsed add up to the totals the record itself prints. Names on
the record are cut to a column width ('JAUREGUI MARTINEZ DE'), so
`pe_votes.name_raw` is always kept and `member_key` is filled only when the
name resolves to exactly one member of that chamber.

PARTY IS STORED PER VOTE: `pe_votes.bancada` is the group code the record
printed ('FP', 'JP'); `pe_members.bancada` is only the latest seen.
"""

from __future__ import annotations

import json
import os

SCHEMA = (
    # A 2026 chamber row that ran two or three members together, as it was
    # stored before tools/pe_rollcalls.split_rows made it the last one's (16 December 2026).
    """CREATE TABLE IF NOT EXISTS pe_votes_split (
    division_key TEXT NOT NULL,     -- a row that held two or three members
    name_raw     TEXT NOT NULL,     -- as it was stored
    member_key   TEXT,
    bancada      TEXT,
    position     TEXT,
    made_into    TEXT NOT NULL,     -- the member whose position it was: the last named
    done         TEXT NOT NULL,
    PRIMARY KEY (division_key, name_raw)
) WITHOUT ROWID""",
    # The 2016-2021 bill register's proposals read for the 2016 Congress's
    # roster (tools/pe_congress_roster.py, 10 December 2026): one row each.
    """CREATE TABLE IF NOT EXISTS pe_roster_docs (
        period    TEXT NOT NULL,      -- '2016-2019'
        number    TEXT NOT NULL,      -- '00051'
        proponent TEXT,               -- 'Congreso', 'Poder Ejecutivo', ...
        authors   INTEGER,
        read_on   TEXT,
        PRIMARY KEY (period, number))""",
    # A partly printed name linked to the one member absent from that vote who
    # fits it (tools/pe_congress_roster.py link_one_absent; Chris, 18 December
    # 2026: "Link them, flagged"): every such link, so it shows as inferred and
    # undo_one_absent can take it back.
    """CREATE TABLE IF NOT EXISTS pe_votes_inferred_links (
        division_key TEXT NOT NULL,
        name_raw     TEXT NOT NULL,
        member_key   TEXT NOT NULL,
        rule         TEXT NOT NULL,      -- 'one-absent': the only member missing from the vote who fits
        linked_on    TEXT,
        PRIMARY KEY (division_key, name_raw))""",
    # The 2006-2021 registers' bill pages read for proponent and authors
    # (tools/pe_congress_roster.py --bill-authors, 18 December 2026): one row each.
    """CREATE TABLE IF NOT EXISTS pe_bill_docs (
        bill_key  TEXT PRIMARY KEY,   -- '00643/2016-2021' (pe_bills)
        printed   TEXT,               -- the number as the page prints it: '00643/2016-CR'
        proponent TEXT,
        authors   INTEGER,            -- named on the page
        linked    INTEGER,            -- of them, matched to one member of that Congress
        read_on   TEXT)""",
    """CREATE TABLE IF NOT EXISTS pe_members (
        member_key   TEXT PRIMARY KEY,   -- 'senado/velasquez-garcia-miguel-angel'
        chamber      TEXT NOT NULL,      -- 'senado' / 'diputados'
        name         TEXT,               -- as the site prints it: 'Velasquez Garcia, Miguel Angel'
        bancada      TEXT,               -- grupo parlamentario slug, latest seen
        party        TEXT,               -- partido politico slug
        district     TEXT,               -- distrito electoral slug
        period       TEXT,               -- '2026-2031'
        status       TEXT,               -- condicion: 'en-ejercicio', ...
        wp_id        INTEGER,
        link         TEXT,
        as_of        TEXT,               -- the record's own modified date
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS pe_bills (
        bill_key     TEXT PRIMARY KEY,   -- '00553-2026-2031-CD', never the title
        period       INTEGER NOT NULL,   -- perParId: 2026, 2021
        chamber      TEXT NOT NULL,      -- 'senado' / 'diputados' / 'congreso'
        number       INTEGER NOT NULL,   -- pleyNum, restarts per chamber and period
        title        TEXT,
        status       TEXT,               -- desEstado, the Congress's own words
        presented    TEXT,               -- ISO date
        proponent    TEXT,               -- desProponente
        authors      TEXT,               -- JSON list of 'Surname, Name'
        areas        TEXT,               -- JSON list; taxonomy + watchlist-pe by key
        matched_terms TEXT,              -- JSON list
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS pe_divisions (
        division_key TEXT PRIMARY KEY,   -- 'senado/41010-58450-10009'
        chamber      TEXT NOT NULL,
        date         TEXT,               -- ISO date
        time         TEXT,               -- '01:06 PM', as printed
        subject      TEXT,               -- the record's Asunto
        bill_refs    TEXT,               -- JSON list of bill_keys the subject names (resolved)
        source_url   TEXT,
        provisional  INTEGER,            -- 1: positions from the provisional copy
        yes          INTEGER,            -- A FAVOR (SI), as printed
        no           INTEGER,
        abstain      INTEGER,
        no_answer    INTEGER,            -- SIN RESPUESTA
        absent       INTEGER,
        on_leave     INTEGER,            -- every LIC. line added up
        counts_match INTEGER,            -- 1 when parsed positions equal the printed totals
        own_areas    TEXT,               -- JSON: matched on the subject itself
        areas        TEXT,               -- JSON: own + the named bills'
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS pe_votes (
        division_key TEXT NOT NULL,
        name_raw     TEXT NOT NULL,      -- as printed, cut to the column
        member_key   TEXT,               -- NULL unless exactly one member matches
        bancada      TEXT,               -- AT THE VOTE: 'FP', 'JP', ...
        position     TEXT,               -- 'SI' / 'NO' / 'ABST' / 'AUS' / 'LO' / 'LE' / 'LP' / 'LV' / 'SUS' / 'PRES' / 'SR'
                                         -- / 'COM' (away on committee business, printed CO; never scored)
        inferred     INTEGER,            -- 1: not read, proven from the printed totals (flagged)
        PRIMARY KEY (division_key, name_raw)
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS pe_vote_files (
        url          TEXT PRIMARY KEY,   -- a vote record PDF in a chamber's media library
        chamber      TEXT NOT NULL,
        uploaded     TEXT,               -- the media item's own date
        text_layer   INTEGER,            -- 0: a scan, nothing to read
        divisions    INTEGER,            -- votes parsed from it
        read_at      TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS pe_votes_member ON pe_votes (member_key)",
    "CREATE INDEX IF NOT EXISTS pe_bills_chamber ON pe_bills (chamber, number)",
)

# X8 (10 October 2026): the constitutional court's rulings on our ground, one
# shape for every country (src/courts.py); written only by tools/pe_courts.py.
from src import courts as _courts  # noqa: E402

SCHEMA = SCHEMA + _courts.schema("pe")

# PE4 (12 October 2026): the regional governments' and Lima Metropolitana's
# council acts (ordenanzas, acuerdos) and the regional executive's decretos,
# from El Peruano's Normas Legales and the institutions' gob.pe pages;
# written only by tools/pe_regions.py (docs/peru-regions-scope.md).
#
# KEY: '<region>/<kind>/<n>-<year>', the norm's own number reduced to its
# first integer and its year ('arequipa/ordenanza/561-2026'), never the
# title. The two sources print one norm's number differently ('000013-2026-
# GR.LAMB/CR' in the gazette, '0013-2026-GR.LAMB/CR' on gob.pe); the
# reduced key is what lets them meet on one row. `number` keeps the printed
# form.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS pe_regional_norms (
        norm_key     TEXT PRIMARY KEY,   -- 'arequipa/ordenanza/561-2026'
        region       TEXT NOT NULL,      -- config/pe-regions.yaml key: 'arequipa', 'lima-metropolitana'
        body         TEXT,               -- the issuer as printed: 'GOBIERNO REGIONAL DE AREQUIPA'
        kind         TEXT NOT NULL,      -- 'ordenanza' / 'acuerdo' / 'decreto' / 'resolucion' / 'otro'
        number       TEXT,               -- as printed: '561-AREQUIPA'
        date         TEXT,               -- ISO: El Peruano's publication date, else gob.pe's
        title        TEXT,               -- the heading as printed: 'ORDENANZA N° 561-AREQUIPA'
        summary      TEXT,               -- the sumilla, verbatim (what is classified)
        url          TEXT,               -- the gazette's dispositivo page, else gob.pe's
        pdf_url      TEXT,
        source       TEXT,               -- 'elperuano', 'gob.pe' or 'elperuano+gob.pe'
        areas        TEXT,               -- JSON list; taxonomy-es (pe) + watchlist-pe by key
        matched_terms TEXT,              -- JSON list
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS pe_regional_norms_date ON pe_regional_norms (date)",
    "CREATE INDEX IF NOT EXISTS pe_regional_norms_region ON pe_regional_norms (region, kind)",
)

# X7 (10 October 2026; tools/pe_ocr.py, src/ocr.py): Tesseract's reading of
# the scan-only vote records (pe_vote_files.text_layer = 0). Stored as
# evidence beside the scan, never parsed into positions (src/ocr.py).
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS pe_vote_ocr (
        url          TEXT PRIMARY KEY,   -- the scan, as in pe_vote_files
        engine       TEXT,               -- 'tesseract 5.5.1' as it reports itself
        lang         TEXT,               -- 'spa'
        pages        INTEGER,
        chars        INTEGER,
        text         TEXT,               -- page texts joined, '\f' between pages
        read_at      TEXT
    )""",
)

# Written requests for information (pedidos de información, art. 96 of the
# Constitution) to ministries and public bodies, both chambers, and the
# answers' dates (20 October 2026, branch gaps-latam): written only by
# tools/pe_questions.py; the answers' texts are pq_answers' (src/pq_answers_pe.py).
#
# KEY: '<chamber>/PI <number>/<year>' as the system prints the request's
# number ('diputados/PI 00058/2026', 'senado/PI 00104/2026'); numbers restart
# per chamber and year. A request of the 2021-2026 single chamber would be
# 'congreso/PI 02924/2025' (read once by the history backfill, --period 2021;
# its year is the legislative year's start, so '/2025' runs to mid-2026).
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS pe_questions (
        question_key TEXT PRIMARY KEY,   -- 'diputados/PI 00058/2026'
        chamber      TEXT NOT NULL,      -- 'diputados' / 'senado' / 'congreso' (2021-2026)
        number       INTEGER,
        year         INTEGER,
        source_id    INTEGER,            -- the system's pedidoId
        date         TEXT,               -- the request's oficio date (detail), ISO
        due          TEXT,               -- fecVencimiento: the answer's due date
        addressee    TEXT,               -- the body asked, verbatim ('Ministerio de Salud')
        summary      TEXT,               -- the sumilla: what was asked, verbatim
        askers       TEXT,               -- JSON list of names as printed ('Surname Surname, Names')
        asker_keys   TEXT,               -- JSON list of pe_members keys; NULL entries unresolved
        origin       TEXT,               -- 'Despacho' (a member's own) / 'Comisión' (a committee's)
        committee    TEXT,               -- the committee, for a committee's request
        oficio       TEXT,               -- the request's own document number
        attention    TEXT,               -- tipoAtencion as listed (NOT an answered flag)
        url          TEXT,
        areas        TEXT,               -- JSON list; taxonomy-es for pe
        matched_terms TEXT,
        tier         INTEGER,
        detail_read  TEXT,               -- date the detail was read
        first_seen   TEXT,
        last_seen    TEXT
    )""",
)

TABLES = ("pe_members", "pe_bills", "pe_divisions", "pe_votes", "pe_vote_files", "pe_rulings",
          "pe_vote_ocr", "pe_questions", "pe_roster_docs", "pe_votes_split", "pe_bill_docs",
          "pe_votes_inferred_links")


def ensure_schema(conn):
    from src import votes_set_aside   # duplicate vote rows, kept
    for stmt in SCHEMA:
        conn.execute(stmt)
    # pe_votes gained `inferred` on 10 December 2026, after rows existed.
    if "inferred" not in {r[1] for r in conn.execute("PRAGMA table_info(pe_votes)")}:
        conn.execute("ALTER TABLE pe_votes ADD COLUMN inferred INTEGER")
    votes_set_aside.ensure_schema(conn, 'pe')
    votes_set_aside.ensure_schema(conn, 'pediv')
    conn.commit()
    return conn


# --- watchlist ---------------------------------------------------------------

WATCHLIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "config", "watchlist-pe.yaml")


def watchlist(path=None):
    """{bill_key: (areas, why)} from config/watchlist-pe.yaml. Keyed by the
    proyecto number string, never the title."""
    import yaml
    path = path or WATCHLIST
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    out = {}
    for key, spec in (raw.get("bills") or {}).items():
        spec = spec or {}
        out[str(key)] = (sorted(int(a) for a in (spec.get("areas") or [])), spec.get("why"))
    return out


def add_watch_areas(res, bill_key, path=None, wl=None):
    """Union a watched proyecto's areas into a FilterResult, in place, and say
    so in watchlist_hits so the stored row shows where the area came from."""
    hit = (wl if wl is not None else watchlist(path)).get(bill_key)
    if not hit:
        return res
    areas, _why = hit
    res.issue_areas = sorted(set(res.issue_areas or []) | set(areas))
    res.watchlist_hits = list(res.watchlist_hits or []) + ["watch:" + bill_key]
    if res.tier is None:
        res.tier = 2
    return res


def dumps(values):
    return json.dumps(values or [], ensure_ascii=False)
