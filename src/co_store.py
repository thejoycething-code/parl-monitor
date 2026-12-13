"""Tables for the Colombia Congress monitor (phase 1, 9 October 2026):
proyectos de ley from both chambers, Cámara plenary attendance, members, and
the Senate's published plenary roll calls with every senator's position.

See docs/colombia-scope.md for what was measured and why. Own module, as for
Canada, the US and Australia: idempotent statements, created by db.init_db so
every store carries them and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/co_*.py writes these tables, and
nothing here touches another jurisdiction's table.

KEYS. A proyecto is '<chamber>/<year>/<number>' in the chamber that gave the
number: 'camara/2026/426', 'senado/2026/289'. Numbers restart every
legislatura year, and a bill that crosses chambers carries a number in each,
so one bill can have two rows, linked by `other_key`. Never a title: the
Cámara files several bills a year under the same nickname
("TARIFA ESPECIAL PARA ENTIDADES RELIGIOSAS" is both 058/2026C and 361/2026C).

A member is '<chamber>/<folded name>': no source shared by both chambers
carries a stable member ID (docs/colombia-scope.md, "Members").

AREAS ARE EMPTY UNTIL A SPANISH TAXONOMY IS APPROVED. The English taxonomy
matched 2 of 2,405 Cámara bills of the last four legislaturas. Until
config/taxonomy-es.yaml exists, `areas` holds only what
config/watchlist-co.yaml gives a bill by its key. (The Spanish list was
approved and generated at the countries merge, 10 October 2026; since 21
October 2026 a Senate division is classified on its bill's title and objeto,
looked up once and stored on the division: see ADDED_COLUMNS.)
"""

from __future__ import annotations

import json
import os

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS co_bills (
        bill_key      TEXT PRIMARY KEY,   -- 'camara/2026/426'
        chamber       TEXT NOT NULL,      -- 'camara' / 'senado': the chamber that numbered it
        year          INTEGER NOT NULL,
        number        INTEGER NOT NULL,
        other_key     TEXT,               -- the same bill's number in the other chamber
        kind          TEXT,               -- 'Ley Ordinaria', 'Acto Legislativo', ...
        nickname      TEXT,               -- the Cámara's short name ('LEY LOS PADRES EDUCAN')
        title         TEXT,
        objeto        TEXT,               -- 'objeto del proyecto' (Cámara open data only)
        status        TEXT,               -- the chamber's own estado, verbatim
        origin        TEXT,               -- 'Cámara' / 'Senado'
        committee     TEXT,
        legislatura   TEXT,               -- '2026-2027'
        authors       TEXT,
        filed_at      TEXT,
        url           TEXT,
        source        TEXT,               -- which feed last wrote the row
        areas         TEXT,               -- JSON list; taxonomy-es (when approved) + watchlist-co by key
        matched_terms TEXT,               -- JSON list
        tier          INTEGER,
        first_seen    TEXT,
        last_seen     TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS co_members (
        member_key  TEXT PRIMARY KEY,     -- 'camara/abasolo gomez alejandra gabriela'
        chamber     TEXT NOT NULL,
        name        TEXT,
        party       TEXT,                 -- latest seen
        department  TEXT,
        source      TEXT,
        first_seen  TEXT,
        last_seen   TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS co_attendance (
        member_key  TEXT NOT NULL,
        session     TEXT NOT NULL,        -- the open-data column: 'sesi_n_plenaria_cp_20_07_2026'
        date        TEXT,                 -- '2026-07-20'
        joint       INTEGER,              -- 1 for a joint sitting (Congreso pleno, 'CP')
        status      TEXT,                 -- 'ASISTIO', 'EXCUSA', ... verbatim
        PRIMARY KEY (member_key, session)
    )""",
    """CREATE TABLE IF NOT EXISTS co_divisions (
        division_key TEXT PRIMARY KEY,    -- 'senado-2017-02-14-<hash of the question>'
        chamber      TEXT NOT NULL,
        date         TEXT NOT NULL,
        question     TEXT,                -- what was put, verbatim
        bill_key     TEXT,                -- parsed from the question; NULL when it names none
        yes          INTEGER,
        no           INTEGER,
        source       TEXT,
        areas        TEXT,                -- JSON: the bill's words (bill_title, bill_objeto) + its rows' areas
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS co_votes (
        division_key TEXT NOT NULL,
        member_key   TEXT NOT NULL,
        position     TEXT NOT NULL,       -- 'yes' / 'no' (the Senate file carries no other value)
        PRIMARY KEY (division_key, member_key)
    ) WITHOUT ROWID""",
    "CREATE INDEX IF NOT EXISTS co_divisions_bill ON co_divisions(bill_key)",
    "CREATE INDEX IF NOT EXISTS co_votes_member ON co_votes(member_key)",
)

# X8 (10 October 2026): the constitutional court's rulings on our ground, one
# shape for every country (src/courts.py); written only by tools/co_courts.py.
from src import courts as _courts  # noqa: E402

SCHEMA = SCHEMA + _courts.schema("co")


# The Gaceta del Congreso ledger (13 November 2026, tools/co_gaceta.py): one
# row per issue number asked for, so a run never classifies an issue twice.
# The Senate's open-data roll calls end on 25 September 2024; since then the
# only per-member record is the plenary acta printed in the Gaceta, read from
# redjurista.com's keyless copy of every issue (the Imprenta's own index
# answers nobody). `kind` says what page 1 is: 'senado_acta' (a Senate
# plenary acta: read for its "Votación nominal" lists), 'camara_acta' (a
# Cámara plenary acta: the register is a scanned picture, kept for an OCR
# pass), 'other', or 'missing' (404 below a number that exists).
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS co_gacetas (
        gaceta_key   TEXT PRIMARY KEY,    -- '2026/0769'
        year         INTEGER NOT NULL,
        number       INTEGER NOT NULL,
        kind         TEXT NOT NULL,       -- senado_acta / camara_acta / other / missing
        actas        TEXT,                -- JSON: [[acta number, sitting date], ...]
        size         INTEGER,             -- bytes, when known
        divisions    INTEGER,             -- named votes read (senado_acta)
        stored       INTEGER,             -- of which stored (after 2024-09-25, counts agree)
        note         TEXT,                -- why a listing was not stored
        checked_at   TEXT,
        read_at      TEXT                 -- when the whole issue was read; NULL = owed
    )""",
    # The Cámara's vote registers, read by OCR from the pictures in its
    # actas (tools/co_camara_ocr.py): every register an issue gave, stored
    # as a division or not, with the reason, so a later run can settle it
    # again without a fresh download when the roster has grown.
    """CREATE TABLE IF NOT EXISTS co_registers (
        register_key TEXT PRIMARY KEY,    -- '2026/0464#2': the issue and the register's place in it
        gaceta_key   TEXT NOT NULL,
        ordinal      INTEGER NOT NULL,
        pages        TEXT,                -- JSON: the issue's pages it is printed on
        date         TEXT,                -- 'Inicio de la votación', as read
        time         TEXT,
        question     TEXT,                -- 'Nombre de la votación', as read (OCR)
        totals       TEXT,                -- JSON: {"yes": [count, percent], "no": [...]}, as read
        rows         TEXT,                -- JSON: [[printed name, vote cell], ...], as read
        manual       INTEGER,             -- 1: a hand-kept sheet (never stored)
        status       TEXT,                -- stored / gap / covered / unsettled
        note         TEXT,                -- why not stored, or the asterisk note
        division_key TEXT,                -- set when stored
        read_at      TEXT
    )""",
)


# Added 21 October 2026 (branch ar-co-votes): the Senate file's questions
# name a bill by number only ("Proyecto de Ley número 152 de 2016 Senado"),
# and co_bills holds the live legislaturas only, so no 2017-2024 division
# could inherit an area. The bill's title and objeto are looked up once in
# the Cámara's open register (datos.gov.co kcxp-nxum, every legislatura since
# 2010) or the Senate's register, stored on the division, and classified.
ADDED_COLUMNS = (
    ("co_divisions", "other_key", "TEXT"),      # the other chamber's number the question names
    ("co_divisions", "bill_title", "TEXT"),     # '' = looked up, not found in either register
    ("co_divisions", "bill_objeto", "TEXT"),
    ("co_divisions", "bill_source", "TEXT"),    # where bill_title came from
    ("co_divisions", "own_areas", "TEXT"),      # JSON: the taxonomy on the bill's words
    ("co_divisions", "matched_terms", "TEXT"),  # JSON
    ("co_divisions", "tier", "INTEGER"),
    # 13 November 2026 (tools/co_gaceta.py): the one-member-unknown rule of
    # src/prov_store.py (Chris, 12 November 2026). A Gaceta list one name
    # short of the Secretaría's total is stored with the names printed and a
    # note starting '*'; every other division leaves it NULL.
    ("co_divisions", "tally_note", "TEXT"),
)


def ensure_schema(conn):
    from src import votes_set_aside   # duplicate vote rows, kept
    for statement in SCHEMA:
        conn.execute(statement)
    for table, column, kind in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if column not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, column, kind))
    votes_set_aside.ensure_schema(conn, "co")
    conn.commit()
    return conn


def dumps(value):
    return json.dumps(sorted(set(value or [])) if isinstance(value, (list, set, tuple))
                      else value, ensure_ascii=False)


# --- the Colombian watchlist, applied by bill KEY -----------------------------

_WATCH = {}


def watchlist(path=None):
    """{bill_key: (areas, why)} from config/watchlist-co.yaml."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-co.yaml")
    if path not in _WATCH:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _WATCH[path] = {k: (list(v.get("areas") or []), v.get("why"))
                        for k, v in (raw.get("bills") or {}).items()}
    return _WATCH[path]
