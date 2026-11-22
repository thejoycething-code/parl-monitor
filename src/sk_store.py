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
import re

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
    # 22 October 2026 (branch sk-votes-alt): where a vote's positions came
    # from. NULL = the Národná rada's own vote page (www.nrsr.sk, read up to
    # 20 October 2026); otherwise the mirror and its commit,
    # 'github:zltastopa/nrsr-dochadzka@<sha12>' (tools/sk_positions_mirror.py).
    ("sk_divisions", "positions_src", "TEXT"),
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


# --- Slov-Lex, read for the edition and the staff pages (21 October 2026) ---
#
# tools/sk_slovlex.py (#324) fills sk_slovlex; until this date nothing read
# it. Since 20 October 2026 www.nrsr.sk answers every program with a bot
# check (never worked around), so the Národná rada's own record of a bill's
# stage cannot be read. Slov-Lex, the Ministry of Justice's legislative
# portal, still follows every government bill into and out of the Národná
# rada, and every MP's bill the government gives its opinion on (with the
# print number in the title). The edition (src/editions/sk.py), the bill
# timelines and the tracker (src/country_votes.py) read the rows below and
# always NAME THE SOURCE: the stage is the ministry's record, not the
# Národná rada's, and Slov-Lex says nothing about readings or committees.

SLOVLEX_SOURCE = "Slov-Lex, the Ministry of Justice's legislative portal"
SLOVLEX_SHORT = "Slov-Lex"
# Slov-Lex's stage codes at and after the Národná rada, in English.
SLOVLEX_STAGES = {
    "ROKOVANIE_NRSR": "before the Národná rada",
    "VYHODNOTENIE_ROKOVANIA_NRSR": "the Národná rada's outcome being recorded",
    "PRIPOMIENKOVANIE_POZMEN_NAVRHOV_NRSR": "comments on the Národná rada's amendments",
    "VYHLASENE_V_ZBIERKE": "promulgated in the Collection of Laws",
    "PROCES_UKONCENY": "process ended",
}
# AN MP'S BILL IS DIFFERENT. Its Slov-Lex process is the GOVERNMENT'S OPINION
# on the bill (§ 70(2) of the Rules of Procedure), not the bill's passage:
# "Proces ukončený" there means the opinion round is over, never that the
# bill has ended (found on the live rows of 21 October 2026: Paula
# Puškárová's Family Act prints 1252 and 1254 are "Proces ukončený", their
# opinion given in September and October, while the bills stay before the
# House). So an MP's bill is never ended or promulgated by its Slov-Lex row,
# and its stage is always worded as the government's opinion.
SLOVLEX_MP_BILL = "Poslanecký návrh zákona"
SLOVLEX_OPINION_STAGES = {
    "MPK": "out for inter-ministerial comment",
    "VYHODNOTENIE_MPK": "the comments being evaluated",
    "ROKOVANIE_POV": "before the government's advisory bodies",
    "ROKOVANIE_VLADA": "before the government",
    "PROCES_UKONCENY": "the opinion round is over",
}
SLOVLEX_AT_NRSR = ("ROKOVANIE_NRSR", "VYHODNOTENIE_ROKOVANIA_NRSR",
                   "PRIPOMIENKOVANIE_POZMEN_NAVRHOV_NRSR")
SLOVLEX_LAW = "VYHLASENE_V_ZBIERKE"
SLOVLEX_ENDED = "PROCES_UKONCENY"


def slovlex_is_mp_bill(row):
    return (row.get("type_name") or "").strip() == SLOVLEX_MP_BILL


def slovlex_english(row):
    """The stage in English, or None for a code not listed."""
    table = SLOVLEX_OPINION_STAGES if slovlex_is_mp_bill(row) else SLOVLEX_STAGES
    return table.get(row.get("stage") or "")


def slovlex_end(row):
    """'law', 'ended' or None: what a Slov-Lex row says of the bill's end. An
    MP's bill: always None (its row is the government's opinion)."""
    if slovlex_is_mp_bill(row):
        return None
    if row.get("stage") == SLOVLEX_LAW:
        return "law"
    return "ended" if row.get("stage") == SLOVLEX_ENDED else None


def _json_list(raw):
    try:
        got = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        return []
    return got if isinstance(got, list) else []


def slovlex_rows(conn):
    """Every sk_slovlex row as a dict, with `areas` the union of its own
    (Slov-Lex's title) and its print's in sk_bills (title, documents and the
    watchlist, as the collector stored them), `print_title` the print's own
    title where the row names a stored print, and `promulgated` a list.
    [] on a store without the table (before #324)."""
    try:
        cur = conn.execute(
            "SELECT s.lp, s.type_name, s.title, s.stage, s.stage_name, s.stage_since, s.tlac, "
            "s.bill_key, s.nrsr_result, s.promulgated, s.ministry, s.url, s.areas, "
            "s.matched_terms, s.tier, s.first_seen, s.last_seen, b.title, b.areas, b.tier "
            "FROM sk_slovlex s LEFT JOIN sk_bills b ON b.bill_key = s.bill_key "
            "ORDER BY s.stage_since DESC, s.lp")
    except Exception:                                   # noqa: BLE001 (an old store)
        return []
    out = []
    for r in cur.fetchall():
        own, printed = _json_list(r[12]), _json_list(r[18])
        tiers = [t for t in (r[14], r[19]) if t is not None]
        out.append({
            "lp": r[0], "type_name": r[1], "title": r[2], "stage": r[3], "stage_name": r[4],
            "stage_since": r[5], "tlac": r[6], "bill_key": r[7], "nrsr_result": r[8],
            "promulgated": [str(x) for x in _json_list(r[9]) if x], "ministry": r[10],
            "url": r[11], "own_areas": sorted(set(own)),
            "areas": sorted(set(own) | set(printed)), "matched_terms": r[13],
            "tier": min(tiers) if tiers else None, "first_seen": r[15], "last_seen": r[16],
            "print_title": r[17]})
    return out


def slovlex_stage_text(row):
    """'Rokovanie Národnej rady SR (before the Národná rada)': Slov-Lex's own
    words, with the English where the code is known; for an MP's bill, "The
    government's opinion (§ 70(2)): Proces ukončený (the opinion round is
    over)"."""
    words = (row.get("stage_name") or row.get("stage") or "").strip()
    en = slovlex_english(row)
    text = "{0} ({1})".format(words, en) if words and en else (words or en or "")
    if slovlex_is_mp_bill(row) and text:
        return "The government's opinion (§ 70(2)): " + text
    return text


def slovlex_by_bill(conn):
    """{bill_key: row} for the rows naming a print (the newest stage if a
    print had two materials)."""
    out = {}
    for r in slovlex_rows(conn):
        if r["bill_key"]:
            out.setdefault(r["bill_key"], r)
    return out


# --- one speech, two corpora (27 October 2026: Chris, "build the Zenodo readers") ---
#
# The NR SR's plenary speeches of 2010 to 2023 come from two published
# corpora built from the same transcripts: SloPal (tools/sk_slopal.py,
# speech_id 'slopal/...') and SVKCorp (tools/sk_svkcorp.py, 'svkcorp/...').
# Measured on 27 October 2026: of 225 SloPal speeches dated 2010-2023 (three
# pages of its corpus), 156 have a SVKCorp speech of the same day with the
# same words and 58 more one that starts with them; 11 have none. So each
# reader asks, before it stores a speech, whether the other corpus's copy is
# already stored: the same sitting day, and the same words (letters and
# digits only, case folded) or, for a speech of 200 characters or more, the
# one's first 200 inside the other. Only rows on our ground are stored, so a
# day holds a handful to compare.

SAME_SPEECH_PREFIX = 200
_NOT_WORD = re.compile(r"[^\w]+")


def speech_words(text):
    return " ".join(_NOT_WORD.sub(" ", text or "").split()).casefold()


def same_speech(a, b):
    """Two speeches' words (speech_words) are the same speech."""
    if not a or not b:
        return False
    if a == b:
        return True
    if min(len(a), len(b)) < SAME_SPEECH_PREFIX:
        return False
    return a[:SAME_SPEECH_PREFIX] in b or b[:SAME_SPEECH_PREFIX] in a


def stored_copy(conn, date, text, other_prefix):
    """The speech_id of another corpus's stored copy of this speech (rows
    whose speech_id starts with other_prefix, 'slopal/' or 'svkcorp/', on the
    same date), or None."""
    words = speech_words(text)
    try:
        rows = conn.execute("SELECT speech_id, text FROM sk_speeches WHERE date = ? AND "
                            "speech_id LIKE ?", (date, other_prefix + "%")).fetchall()
    except Exception:                                   # noqa: BLE001 (no table yet)
        return None
    for sid, other in rows:
        if same_speech(words, speech_words(other)):
            return sid
    return None
