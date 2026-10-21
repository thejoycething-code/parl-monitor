"""Tables for the Slovak monitor (phase 1, 9 October 2026): the members of
the Národná rada, its parliamentary prints (tlače), its recorded votes with
every member's position, and interpellations.

See docs/slovakia-scope.md for what was measured and why. Same shape as
src/us_store.py: its own module, idempotent statements, created by
db.init_db so every store carries it and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/sk_*.py writes these tables,
and nothing here touches another jurisdiction's table.

KEYS.
  * A member is the Národná rada's own PoslanecID (`mpId` in the open data,
    `PoslanecID=` in every vote page). It is stable across terms.
  * A bill is '<term>/<tlač>', '9/733': print numbers restart every
    electoral term (volebné obdobie), so the number alone is ambiguous
    across terms. Never the title: Slovak titles name the law being
    amended ("...ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine"),
    and dozens of prints share one.
  * A vote is the parliament's own voting ID (`id` in Voting/Votings, `ID=`
    in the vote pages), unique across terms.

CLUB IS STORED PER VOTE. `sk_votes.club` is the club (poslanecký klub) the
vote page grouped the member under on that day. Slovak MPs change clubs
mid-term (HLAS listed 40 members ever and 24 current on 9 October 2026), so
`sk_members.club` is only the latest the open data reports.

BILL DOCUMENTS (SK6, Chris, 10 October 2026; added additively): a print's
title names the act it amends, not what it does, so the collector reads the
bill text and the explanatory memorandum of amending bills and of prints on
our ground, and matches them passage by passage (src/filter.match_passages,
tier-1 passages only, as src/eudoc.py does for the EU). sk_bills gains
`docs_read` (when, NULL = not yet), `doc_ids` (JSON: the documents read,
with what came of each), `doc_areas`, `doc_terms` and `doc_excerpt`.
`areas` is the title's areas, the watchlist's and doc_areas together, and
stays so through every re-read of the title (ADDED_COLUMNS).

POSITIONS ARE FETCHED ONLY WHERE THEY MATTER. The vote list is one JSON
call; each vote's positions are one slow HTML page (1.7 to 96 seconds each,
measured). `sk_divisions.positions_at` says when they were read; NULL means
not yet, which the collector fills for votes on our ground.
"""

from __future__ import annotations

import json
import os

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS sk_members (
        mp_id        INTEGER PRIMARY KEY, -- PoslanecID
        name         TEXT,                -- 'Bajo Holečková, Martina' as the source prints it
        first_name   TEXT,
        last_name    TEXT,
        party        TEXT,                -- the party on whose list they stood
        club         TEXT,                -- latest club abbreviation; see sk_votes.club
        club_id      INTEGER,
        region       TEXT,
        term         INTEGER,             -- latest electoral term seen
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS sk_bills (
        bill_key     TEXT PRIMARY KEY,    -- '9/733'
        term         INTEGER NOT NULL,
        tlac         TEXT NOT NULL,       -- the print number, '733'
        od_id        INTEGER,             -- the open data's own id (NOT the web MasterID)
        type_id      INTEGER,             -- 1 bill, 2 information, 3 report, 4 other, 5 treaty, 6 petition
        type_name    TEXT,
        title        TEXT,
        delivered    TEXT,                -- ISO date
        areas        TEXT,                -- JSON list; taxonomy-sk + watchlist-sk by key
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS sk_divisions (
        voting_id    INTEGER PRIMARY KEY, -- the parliament's own voting ID
        term         INTEGER NOT NULL,
        meeting      INTEGER,             -- schôdza number
        number       INTEGER,             -- vote number within the meeting
        date         TEXT,                -- ISO datetime as published
        name         TEXT,                -- the vote's own label, often the print's title + the question
        bill_key     TEXT,                -- '9/733', or NULL (procedure, elections)
        vote_type    TEXT,                -- 'štandardné hlasovanie' / 'tajné hlasovanie' / 'hromadné hlasovanie'
        is_secret    INTEGER,
        is_constitutional INTEGER,       -- as published; FALSE on every vote of term 9, amendments included
        result       TEXT,                -- the source's own words, never derived
        present      INTEGER,
        agreed       INTEGER,             -- [Z] za
        disagreed    INTEGER,             -- [P] proti
        abstained    INTEGER,             -- [?] zdržal sa
        not_voting   INTEGER,             -- [N] nehlasoval
        absent       INTEGER,             -- [0] neprítomný; WRONG on 12% of votes, see check_totals
        own_areas    TEXT,                -- JSON: matched on the vote's OWN label
        areas        TEXT,                -- JSON: own + the print's
        matched_terms TEXT,
        tier         INTEGER,
        positions_at TEXT,                -- when the per-member page was read; NULL = not yet
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS sk_votes (
        voting_id    INTEGER NOT NULL,
        mp_id        INTEGER NOT NULL,
        position     TEXT,                -- 'Z' / 'P' / '?' / 'N' / '0', the source's own codes
        club         TEXT,                -- AT THE VOTE, as the page grouped it; NULL = no club
        PRIMARY KEY (voting_id, mp_id)
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS sk_interpellations (
        int_id       INTEGER PRIMARY KEY,
        term         INTEGER,
        subject      TEXT,                -- 'Vo veci ...'
        questioner   TEXT,
        addressee    TEXT,                -- the office addressed, 'minister vnútra SR'
        state        TEXT,
        submitted    TEXT,
        answered     TEXT,
        satisfactory INTEGER,             -- the House's verdict on the answer, when voted
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS sk_divisions_bill ON sk_divisions (bill_key)",
    "CREATE INDEX IF NOT EXISTS sk_votes_member ON sk_votes (mp_id)",
)

# Slov-Lex (21 October 2026, branch sk-alt-routes, parity package 17): since
# 20 October www.nrsr.sk answers a bot check and disallows everything in
# robots.txt, so the bills' parliamentary stage comes from the Ministry of
# Justice's legislative portal instead (tools/sk_slovlex.py): each government
# bill at or past the Národná rada, with the stage, the Národná rada's result
# and the Collection of Laws number, and each MP's bill the government gave an
# opinion on (§ 70(2) of the Rules of Procedure), whose title carries the
# print number (bill_key). Written only by tools/sk_slovlex.py.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS sk_slovlex (
        lp           TEXT PRIMARY KEY,    -- Slov-Lex's own number, 'LP/2026/326'
        type_name    TEXT,                -- 'Zákon', 'Poslanecký návrh zákona', ...
        title        TEXT,
        stage        TEXT,                -- Slov-Lex's stage code, 'ROKOVANIE_NRSR'
        stage_name   TEXT,                -- its words, 'Rokovanie Národnej rady SR'
        stage_since  TEXT,                -- ISO date the stage began
        tlac         TEXT,                -- the print number its title names, when it does
        bill_key     TEXT,                -- '9/1262' when the title names the print
        nrsr_result  TEXT,                -- the Národná rada's result as Slov-Lex records it
        promulgated  TEXT,                -- JSON list: the Collection of Laws numbers
        ministry     TEXT,                -- the responsible institution, short name
        url          TEXT,
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS sk_slovlex_bill ON sk_slovlex (bill_key)",
)

# Parity package 6 (21 October 2026): the top court's rulings on our ground,
# the shared shape (src/courts.py); written only by tools/country_courts.py sk.
from src import courts as _courts  # noqa: E402

SCHEMA = SCHEMA + _courts.schema("sk")

TABLES = ("sk_members", "sk_bills", "sk_divisions", "sk_votes", "sk_interpellations", "sk_rulings",
          "sk_slovlex")

# Columns added after a table was first shipped: (table, column, type).
# SK6 (10 October 2026): the bill documents.
ADDED_COLUMNS = (
    ("sk_bills", "docs_read", "TEXT"),     # ISO date the documents were read; NULL = not yet
    ("sk_bills", "doc_ids", "TEXT"),       # JSON [{id, name, fmt, chars}] read, or the reason not
    ("sk_bills", "doc_areas", "TEXT"),     # JSON: areas the documents' passages support
    ("sk_bills", "doc_terms", "TEXT"),     # JSON: the terms those passages matched
    ("sk_bills", "doc_excerpt", "TEXT"),   # the strongest matching passage, clipped
)

# The source's position codes, for display. Stored as the code itself.
POSITIONS = {"Z": "za", "P": "proti", "?": "zdržal sa", "N": "nehlasoval", "0": "neprítomný"}


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    for table, column, kind in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if column not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, column, kind))
    conn.commit()
    return conn


def add_document_areas(conn, res, bill_key):
    """Union a print's stored document areas and terms (SK6) into a title
    FilterResult, in place, so re-reading the title never drops what the
    documents found. A print on our ground by its documents alone is tier 2:
    a term deep in a long text is weaker evidence than one in the title."""
    try:
        row = conn.execute("SELECT doc_areas, doc_terms FROM sk_bills WHERE bill_key=?",
                           (bill_key,)).fetchone() if bill_key else None
    except Exception:                                   # noqa: BLE001 (an old store)
        row = None
    areas = json.loads(row[0] or "[]") if row else []
    if not areas:
        return res
    res.issue_areas = sorted(set(res.issue_areas or []) | set(areas))
    terms = list(res.matched_terms or [])
    terms += [t for t in json.loads(row[1] or "[]") if t not in terms]
    res.matched_terms = terms
    if res.tier is None:
        res.tier = 2
    return res


# --- the Slovak watchlist, applied by print KEY -----------------------------
#
# As in the US: a key is exact, a title never is. The 2025 constitutional
# amendment (tlač 733) is titled only "Vládny návrh ústavného zákona, ktorým
# sa mení a dopĺňa Ústava Slovenskej republiky", like twenty other prints
# this term.

_WATCH = {}


def watchlist(path=None):
    """{bill_key: (areas, why)} from config/watchlist-sk.yaml."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-sk.yaml")
    if path not in _WATCH:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _WATCH[path] = {str(k): (list(v.get("areas") or []), v.get("why"))
                        for k, v in (raw.get("bills") or {}).items()}
    return _WATCH[path]


def add_watch_areas(res, bill_key, path=None):
    """Union a watched print's areas into a FilterResult, in place, and say so
    in watchlist_hits so the stored row shows where the area came from."""
    hit = watchlist(path).get(bill_key) if bill_key else None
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
