"""Tables for the fifty state legislatures (phase 4, 9 October 2026), from
Open States (tools/us_states.py). Every table is prefixed `uss_`.

See docs/us-states-scope.md for what was measured and why. The schema
follows src/us_store.py: its own module, idempotent statements, created by
db.init_db so every store carries it and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/us_states.py writes these
tables (the judge writes only triage_score and why_it_matters), and
nothing here touches another jurisdiction's table.

KEYS. A bill is Open States' own ID, 'ocd-bill/<uuid>', which never
changes. Beside it sits a readable key, '<ST>/<session>/<identifier>' with
the identifier's spaces removed ('TX/89R/HB229'), which is what a person
types into config/watchlist-us-states.yaml. Never a title: state titles
repeat ('relating to education') and a bill number restarts every session.
A vote is 'ocd-vote/<uuid>', a person 'ocd-person/<uuid>'.

WHAT IS STORED. Only bills the classifier puts on any area (migration
included, as us_bills does; the edition hides it), with their actions,
sponsors, votes and EVERY legislator's position on each vote. The rest is
counted per session in uss_sessions, never stored: the most recent session
of the fifty is 209,743 bills with 7.6 million recorded positions, which
would take the store past its 2 GB release-asset ceiling (it was 963 MB on
9 October 2026). A taxonomy change that widens the net is applied by
re-reading the bulk files (tools/us_states.py --full), not from the store.
"""

from __future__ import annotations

import json
import os
import re

SCHEMA = (
    # One row per legislative session Open States lists for a state, with
    # what was last read of it. read_zip_updated is the bulk file's own
    # generation stamp at the time we read it: a later stamp means the file
    # has changed. data_through is how far the store is good for: the day
    # before the bulk file's stamp after a bulk read (the nightly file lags
    # the scrapers by about a day), the run date after an API read.
    """CREATE TABLE IF NOT EXISTS uss_sessions (
        state        TEXT NOT NULL,      -- 'tx'
        session      TEXT NOT NULL,      -- Open States identifier: '89R', '2025-2026'
        name         TEXT,               -- '89th Legislature (2025)'
        classification TEXT,             -- 'primary' / 'special' / '' as Open States gives it
        start_date   TEXT,               -- as listed; NOT reliable (see the scope doc)
        end_date     TEXT,
        zip_url      TEXT,               -- the per-session CSV bulk file
        zip_updated  TEXT,               -- its generation stamp, as listed
        read_zip_updated TEXT,           -- the stamp of the file we last read
        read_via     TEXT,               -- 'bulk' / 'api'
        data_through TEXT,               -- ISO date the stored rows are good to
        bills_read   INTEGER,            -- bills in the session at the last full read
        bills_ours   INTEGER,            -- of those, on any area
        read_at      TEXT,               -- when we last read anything of it
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (state, session)
    )""",
    """CREATE TABLE IF NOT EXISTS uss_bills (
        bill_id      TEXT PRIMARY KEY,   -- 'ocd-bill/<uuid>'
        bill_key     TEXT NOT NULL,      -- 'TX/89R/HB229'
        state        TEXT NOT NULL,
        session      TEXT NOT NULL,
        identifier   TEXT NOT NULL,      -- as Open States prints it: 'HB 229'
        title        TEXT,
        classification TEXT,             -- JSON list: ['bill'], ['resolution'], ...
        subjects     TEXT,               -- JSON list (many states give none)
        abstract     TEXT,               -- joined abstracts (many states give none)
        chamber      TEXT,               -- of origin: 'lower' / 'upper' / 'legislature'
        url          TEXT,               -- the state's own page, where Open States lists one
        introduced_at TEXT,              -- first action's date
        latest_action TEXT,
        latest_action_at TEXT,
        passed_lower_at TEXT,            -- first passage action in each chamber
        passed_upper_at TEXT,
        law_at       TEXT,               -- 'became-law' or 'executive-signature'
        vetoed_at    TEXT,
        sponsor      TEXT,               -- the first primary sponsor's name
        sponsors     INTEGER,            -- sponsorships of every kind
        areas        TEXT,               -- JSON list; taxonomy + watchlist-us-states by key
        matched_terms TEXT,
        tier         INTEGER,
        triage_score INTEGER,
        why_it_matters TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS uss_actions (
        bill_id      TEXT NOT NULL,
        ord          INTEGER NOT NULL,   -- Open States' own order within the bill
        date         TEXT,               -- ISO date
        description  TEXT,
        classification TEXT,             -- JSON list: ['passage'], ['executive-signature'], ...
        chamber      TEXT,               -- 'lower' / 'upper' / 'executive' / 'legislature'
        PRIMARY KEY (bill_id, ord)
    )""",
    """CREATE TABLE IF NOT EXISTS uss_sponsors (
        bill_id      TEXT NOT NULL,
        seq          INTEGER NOT NULL,
        name         TEXT,
        person_id    TEXT,               -- 'ocd-person/<uuid>', or NULL: never guessed
        is_primary   INTEGER,
        classification TEXT,             -- 'primary' / 'cosponsor' / ...
        PRIMARY KEY (bill_id, seq)
    )""",
    """CREATE TABLE IF NOT EXISTS uss_votes (
        vote_id      TEXT PRIMARY KEY,   -- 'ocd-vote/<uuid>'
        bill_id      TEXT NOT NULL,
        state        TEXT NOT NULL,
        session      TEXT,
        date         TEXT,               -- ISO date
        motion       TEXT,
        motion_classification TEXT,      -- JSON list
        result       TEXT,               -- 'pass' / 'fail', as given
        chamber      TEXT,               -- 'lower' / 'upper' / 'legislature'
        yes          INTEGER,
        no           INTEGER,
        other        INTEGER,            -- every other option, summed
        url          TEXT,
        positions    INTEGER,            -- positions listed in uss_vote_people
        positions_ok INTEGER,            -- 1 when they account for yes + no + other
                                         -- exactly; 2 when every Yes and No is named
                                         -- and only the other tallies differ; 3 when
                                         -- one Yes or one No is unnamed (trusted, *;
                                         -- positions_state); 0 is stored, never "fixed"
        first_seen   TEXT,
        last_seen    TEXT
    ) WITHOUT ROWID""",
    # Every legislator's position. Rewritten whole each time its vote is
    # read. person_id is NULL where Open States could not link the name
    # (Colorado links 18%, New Hampshire 56%; see the scope doc): the name
    # is kept; tools/us_states.py link_named_voters links it only on an exact
    # first-and-last-name match with one legislator (Chris, 24 November 2026). Alaska and Missouri
    # give vote totals with no positions at all; Alabama, Arkansas, Kansas
    # and New Jersey give no votes.
    """CREATE TABLE IF NOT EXISTS uss_vote_people (
        vote_id      TEXT NOT NULL,
        seq          INTEGER NOT NULL,
        voter_name   TEXT,
        person_id    TEXT,
        option       TEXT,               -- 'yes' / 'no' / 'other' / 'absent' / 'excused' ...
        PRIMARY KEY (vote_id, seq)
    )""",
    # Past legislators, from Open States' people repository (data/<st>/retired,
    # CC0; tools/us_states_past_people.py, 25 November 2026): their names and
    # seats, so a position the older bulk files name without an id can be
    # linked to whoever held the seat on the vote's date.
    """CREATE TABLE IF NOT EXISTS uss_people_past (
        person_id    TEXT PRIMARY KEY,
        state        TEXT NOT NULL,
        name         TEXT,
        given_name   TEXT,
        family_name  TEXT,
        other_names  TEXT,               -- JSON list of names
        roles        TEXT,               -- JSON: [{type, district, start_date, end_date}]
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # Which positions tools/us_states_past_people.py linked, and how (25
    # November 2026): a later decision (surname-only matches off, say) can
    # reset exactly these rows' person_id and nothing else.
    """CREATE TABLE IF NOT EXISTS uss_vote_links (
        vote_id      TEXT NOT NULL,
        seq          INTEGER NOT NULL,
        person_id    TEXT NOT NULL,
        kind         TEXT NOT NULL,      -- 'past-people:surname' / ':initial' / ':full name'
        linked_on    TEXT NOT NULL,
        PRIMARY KEY (vote_id, seq)
    )""",
    # Sitting legislators, from the open per-state CSV
    # (data.openstates.org/people/current/<st>.csv, no key).
    """CREATE TABLE IF NOT EXISTS uss_people (
        person_id    TEXT PRIMARY KEY,
        state        TEXT NOT NULL,
        name         TEXT,
        party        TEXT,
        chamber      TEXT,               -- 'lower' / 'upper' / 'legislature'
        district     TEXT,
        given_name   TEXT,
        family_name  TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # Keyed Open States requests per UTC day, across every run that shares
    # the store (the Mini, GitHub's backup, a hand run): the default tier
    # allows 250 a day and refuses the rest, so tools/us_states.py checks
    # this before each request and writes it before sending (see Ledger).
    """CREATE TABLE IF NOT EXISTS uss_api_ledger (
        day          TEXT PRIMARY KEY,   -- UTC date, as Open States counts
        requests     INTEGER NOT NULL,
        last_at      TEXT                -- UTC time of the latest request
    )""",
    # ALTERNATIVE SOURCES (13 October 2026, additive; Christopher: "We can't
    # pay for Open States access so may need to explore alternatives whilst
    # keeping the current tier we have"). One row per bill a source other
    # than Open States has given us: LegiScan's free public API
    # (tools/us_states_legiscan.py) and the states' own feeds
    # (tools/us_states_direct.py: Kansas KLISS, California's leginfo
    # downloads, the Texas Legislative Council's FTP). It is the provenance
    # of every row such a source wrote, and its change detection: a bill
    # whose change_hash is unchanged is never fetched or merged again.
    # bill_key is the NORMALISED key (norm_key below), so a later Open States
    # read of the same bill finds and supersedes the source's own row.
    # source_id 'file:...' rows record a file read (California's daily
    # deltas), with the file's stamp as change_hash.
    """CREATE TABLE IF NOT EXISTS uss_bill_sources (
        source       TEXT NOT NULL,      -- 'legiscan' / 'ks-kliss' / 'ca-leginfo' / 'tx-ftp' / 'pa-ldpc' / 'mo-house' / 'ar-arkleg' / 'nj-leg' / 'ma-api' / 'mi-leg'
        source_id    TEXT NOT NULL,      -- the source's own bill ID ('1167968', 'HB2010', ...)
        state        TEXT,
        bill_key     TEXT,               -- norm_key: 'TX/89R/HB229'
        bill_id      TEXT,               -- the uss_bills row it wrote or merged into
        change_hash  TEXT,               -- LegiScan's change_hash, or our hash of what we read
        latest_action_at TEXT,
        url          TEXT,               -- the source's page for the bill (never a keyed URL)
        fetched_at   TEXT,
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (source, source_id)
    )""",
    # Requests per source per period, for allowances that are not Open
    # States' day: LegiScan's public key is monthly (period 'YYYY-MM').
    """CREATE TABLE IF NOT EXISTS uss_source_ledger (
        source       TEXT NOT NULL,
        period       TEXT NOT NULL,
        requests     INTEGER NOT NULL,
        last_at      TEXT,
        PRIMARY KEY (source, period)
    )""",
    # The bill's printed versions and documents as Open States' bulk files
    # list them (20 December 2026, Chris: "work on scoring them"): each
    # version of the text, each amendment a state prints as its own document
    # (Iowa H-1027, Colorado L.001, Wyoming SF0099H3001, Illinois House
    # Amendment 001, Louisiana #2260), each digest, analysis or summary. Links
    # only: src/amendtext_uss.py reads the texts a held vote needs and caches
    # them in amendment_text. Rewritten whole when the bill is read from a
    # bulk file; an API read leaves them as they are.
    """CREATE TABLE IF NOT EXISTS uss_documents (
        bill_id      TEXT NOT NULL,
        doc_id       TEXT NOT NULL,      -- Open States' own id of the version or document
        kind         TEXT NOT NULL,      -- 'version' / 'document'
        ord          INTEGER,            -- the bulk file's order within the bill
        note         TEXT,               -- 'Amendment H-1027', 'Digest of HB484 Engrossed', 'Introduced'
        date         TEXT,               -- ISO date, where given (many states give none)
        url          TEXT,               -- one link: HTML first, then PDF, then any
        media_type   TEXT,
        PRIMARY KEY (bill_id, doc_id)
    ) WITHOUT ROWID""",
    "CREATE INDEX IF NOT EXISTS uss_bill_sources_key ON uss_bill_sources (bill_key)",
    "CREATE INDEX IF NOT EXISTS uss_bills_key ON uss_bills (bill_key)",
    "CREATE INDEX IF NOT EXISTS uss_bills_state ON uss_bills (state, session)",
    "CREATE INDEX IF NOT EXISTS uss_actions_date ON uss_actions (date)",
    "CREATE INDEX IF NOT EXISTS uss_votes_bill ON uss_votes (bill_id)",
    "CREATE INDEX IF NOT EXISTS uss_vote_people_person ON uss_vote_people (person_id)",
)

TABLES = ("uss_sessions", "uss_bills", "uss_actions", "uss_sponsors", "uss_votes",
          "uss_vote_people", "uss_people", "uss_people_past", "uss_vote_links", "uss_api_ledger", "uss_bill_sources",
          "uss_source_ledger", "uss_documents")

# Sources other than Open States (13 October 2026), as the edition names them.
SOURCE_NAMES = {
    "legiscan": "LegiScan (CC BY 4.0)",
    "ks-kliss": "the Kansas Legislature's KLISS API",
    "ca-leginfo": "California's leginfo downloads",
    "tx-ftp": "the Texas Legislative Council's FTP",
    # tools/us_states_routes.py (13 October 2026, "where states block find
    # other routes"): each legislature's own publication.
    "pa-ldpc": "the Pennsylvania LDPC's bill history export",
    "mo-house": "the Missouri House's XML exports",
    "ar-arkleg": "the Arkansas Legislature's bill pages",
    # tools/us_states_github.py (13 October 2026, "Add the GitHub step, skip
    # NY"): hosts that answer GitHub's runners only.
    "nj-leg": "the New Jersey Legislature's data downloads",
    "ma-api": "the Massachusetts Legislature's API",
    "mi-leg": "the Michigan Legislature's website",
}

# Where Open States gives no recorded votes, or totals with no positions
# (measured 9 October 2026, docs/us-states-scope.md): a vote another source
# gives for these states is KEPT when Open States later re-reads the bill.
# Elsewhere Open States' own vote supersedes the other source's copy.
OPENSTATES_VOTE_GAPS = ("al", "ar", "ks", "nj", "ak", "mo")

# The fifty, by postal code. DC and Puerto Rico are in Open States but not
# in the decision (Christopher, 9 October 2026: all 50 state legislatures).
STATES = {
    "al": "Alabama", "ak": "Alaska", "az": "Arizona", "ar": "Arkansas", "ca": "California",
    "co": "Colorado", "ct": "Connecticut", "de": "Delaware", "fl": "Florida", "ga": "Georgia",
    "hi": "Hawaii", "id": "Idaho", "il": "Illinois", "in": "Indiana", "ia": "Iowa",
    "ks": "Kansas", "ky": "Kentucky", "la": "Louisiana", "me": "Maine", "md": "Maryland",
    "ma": "Massachusetts", "mi": "Michigan", "mn": "Minnesota", "ms": "Mississippi",
    "mo": "Missouri", "mt": "Montana", "ne": "Nebraska", "nv": "Nevada", "nh": "New Hampshire",
    "nj": "New Jersey", "nm": "New Mexico", "ny": "New York", "nc": "North Carolina",
    "nd": "North Dakota", "oh": "Ohio", "ok": "Oklahoma", "or": "Oregon", "pa": "Pennsylvania",
    "ri": "Rhode Island", "sc": "South Carolina", "sd": "South Dakota", "tn": "Tennessee",
    "tx": "Texas", "ut": "Utah", "vt": "Vermont", "va": "Virginia", "wa": "Washington",
    "wv": "West Virginia", "wi": "Wisconsin", "wy": "Wyoming",
}


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    conn.commit()
    return conn


def state_of(jurisdiction_id):
    """'ocd-jurisdiction/country:us/state:tx/government' -> 'tx'."""
    hit = re.search(r"/state:([a-z]{2})/", jurisdiction_id or "")
    return hit.group(1) if hit else None


def bill_key(state, session, identifier):
    """('tx', '89R', 'HB 229') -> 'TX/89R/HB229'."""
    return "{0}/{1}/{2}".format(state.upper(), session, re.sub(r"\s+", "", identifier or ""))


# --- the watchlist, applied by bill KEY -------------------------------------

_WATCH = {}


def watchlist(path=None):
    """{bill_key: (areas, why)} from config/watchlist-us-states.yaml."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-us-states.yaml")
    if path not in _WATCH:
        raw = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                raw = yaml.safe_load(fh) or {}
        _WATCH[path] = {k: (list(v.get("areas") or []), v.get("why"))
                        for k, v in (raw.get("bills") or {}).items()}
    return _WATCH[path]


def add_watch_areas(res, key, path=None):
    """Union a watched bill's areas into a FilterResult, in place, and say so
    in watchlist_hits so the stored row shows where the area came from."""
    hit = watchlist(path).get(key)
    if not hit:
        return res
    areas, _why = hit
    res.issue_areas = sorted(set(res.issue_areas or []) | set(areas))
    res.watchlist_hits = list(res.watchlist_hits or []) + ["watch:" + key]
    if res.tier is None:
        res.tier = 2
    return res


def norm_ident(identifier):
    """'HB 229', 'HB229', 'HB0229', 'hb 229' -> 'HB229'. Spaces removed,
    upper case, leading zeros of the number dropped (LegiScan and the states
    pad some numbers; Open States does not)."""
    ident = re.sub(r"\s+", "", identifier or "").upper()
    return re.sub(r"^([A-Z.]*?)0+(\d)", r"\1\2", ident)


def norm_key(state, session, identifier):
    """bill_key with the identifier normalised: how a bill from another
    source is matched with Open States' row for it."""
    return "{0}/{1}/{2}".format((state or "").upper(), session, norm_ident(identifier))


def session_for(conn, state, year_start, year_end=None, special=False):
    """The Open States session identifier (as uss_sessions holds it) for a
    session another source names by its years, or None when the store has
    no session for the state yet.

    Open States' dates are not reliable (see the scope doc), so the
    identifier is tried first: a non-special session whose identifier
    carries the start year ('2025-2026', '20252026', '2026'), then one whose
    start_date falls in the years; the latest start wins. A special session
    is matched only to a special one starting in that year."""
    year_end = year_end or year_start
    rows = conn.execute("SELECT session, name, classification, start_date FROM uss_sessions "
                        "WHERE state=?", (state,)).fetchall()
    cands = []
    for session, name, classification, start in rows:
        spec = (classification == "special" or any(
            w in (name or "").lower() for w in ("special", "extraordinary", "called",
                                                 "extra session")))
        if bool(spec) != bool(special):
            continue
        y = int((start or "0")[:4] or 0)
        by_ident = str(year_start) in (session or "") or str(year_end) in (session or "")
        by_date = year_start <= y <= year_end
        if by_ident or by_date:
            cands.append((by_ident, start or "", session))
    return sorted(cands)[-1][2] if cands else None


def dumps(values):
    return json.dumps(values or [])


# --- whether a roll call's names can be trusted (20 December 2026) ----------------------
#
# A roll call counts for a legislator only when its names account for its
# tally. Until 20 December 2026 that meant every option exactly (1), which
# held back 355 roll calls on our ground whose Yes and No names were all
# there: South Carolina lists the excused separately from its "not voting"
# tally, Texas counts the absent apart, and South Carolina's Speaker or
# President often votes without being named (one short). Chris's rule for
# every parliament (15 November 2026): a vote one name short of the Clerk's
# count is trusted, the missing member unknown, the division asterisked.
# 2 and 3 are trusted; 0 is not, and a row is never moved down.
POS_EXACT, POS_SIDES, POS_ONE_SHORT = 1, 2, 3
TRUSTED = (POS_EXACT, POS_SIDES, POS_ONE_SHORT)
ONE_SHORT_NOTE = "* one Yes or No voter on this roll call is not named; the names listed are trusted"


def positions_state(counts, options):
    """1, 2, 3 or 0 (the uss_votes.positions_ok codes) for a roll call whose
    tally is `counts` ({option: n}) and whose named positions are `options`."""
    counts = {str(k).lower(): int(v or 0) for k, v in (counts or {}).items()}
    named = {}
    for o in options or []:
        o = str(o or "").lower()
        named[o] = named.get(o, 0) + 1
    total = sum(named.values())
    if not total:
        return 0
    if total == sum(counts.values()):
        return POS_EXACT
    yes, no = counts.get("yes", 0), counts.get("no", 0)
    ny, nn = named.get("yes", 0), named.get("no", 0)
    if not (yes or no):
        return 0
    if (ny, nn) == (yes, no):
        return POS_SIDES
    if (yes - ny, no - nn) in ((1, 0), (0, 1)):
        return POS_ONE_SHORT
    return 0


def recheck_positions(conn):
    """Re-read every untrusted roll call's stored names against its tally
    (offline): {code: rows raised}. Only 0 rows are looked at."""
    raised = {}
    rows = conn.execute(
        "SELECT v.vote_id, v.yes, v.no, v.other, "
        "(SELECT COUNT(*) FROM uss_vote_people p WHERE p.vote_id = v.vote_id AND lower(p.option) = 'yes'), "
        "(SELECT COUNT(*) FROM uss_vote_people p WHERE p.vote_id = v.vote_id AND lower(p.option) = 'no'), "
        "(SELECT COUNT(*) FROM uss_vote_people p WHERE p.vote_id = v.vote_id) "
        "FROM uss_votes v WHERE COALESCE(v.positions_ok, 0) = 0").fetchall()
    for vote_id, yes, no, other, ny, nn, total in rows:
        options = ["yes"] * ny + ["no"] * nn + ["other"] * (total - ny - nn)
        code = positions_state({"yes": yes, "no": no, "other": other}, options)
        if code:
            conn.execute("UPDATE uss_votes SET positions_ok = ? WHERE vote_id = ?", (code, vote_id))
            raised[code] = raised.get(code, 0) + 1
    return raised
