"""Copy the store into the MCP's Supabase database (schema pm), nightly.

    python3 tools/mcp_sync.py              # needs PM_SYNC_DSN
    python3 tools/mcp_sync.py --dry-run    # fingerprints only, no connection

The Parliamentary Monitor MCP (mcp_server/, Chris 22 October 2026: "for
internal use first so it should get everything readable") answers staff from
a Postgres copy of the store, because the store is one 2.5 GB SQLite file and
Vercel can hold none of it. This is the copy. jobs/mcp-sync.sh runs it on the
Mac Mini after mini_run.sh has pulled the published store.

READ-ONLY on the store: opened with mode=ro, so the run can never change
what the jobs publish. Writes go only to schema pm, as the pm_sync role
(mcp_server/sql/setup.sql), which owns that schema and nothing else.

EVERY TABLE, copied only when it changed; a table that only GREW gets just
its new rows (append_rows, 13 November 2026). Each table's fingerprint is its row
count plus a BLAKE2 hash of every row in the order SQLite returns them; an
unchanged table is skipped, so a quiet night moves almost nothing over the
Mini's home connection. A changed table is loaded beside the live one
(<name>__load) with COPY, given the store's primary key and indexes, then
swapped in by a rename inside one transaction: a reader sees the old table
or the new one, never half of either.

TYPES. SQLite types are advisory, so a column declared INTEGER can hold
text. A column keeps its declared type (bigint, double precision, bytea)
only when every value fits it; otherwise it is copied as text. Text values
with NUL characters, which Postgres refuses, lose them.

ALSO COPIED, from the repo rather than the store: the latest 5CA sheet of
each kind (data/5ca/*.csv) into pm._fiveca, the member profiles
(profiles/<cc>/*.md) into pm._profiles and the editions (editions/*.md) into
pm._editions. Each set is reloaded whole when any of its files changed.

BIG TABLES (22 November 2026). A table of BIG_ROWS rows or more (the vote
tables, us_cosponsors) is copied in its key order and given a BRIN index on
the key's first column instead of a primary key. The copy is read-only and
the store already guarantees the key, so the unique index only cost disk:
2.9 GB of the 10.4 GB database, with no recorded use (pg_stat_user_indexes).
Rows in key order put each division's votes in a few adjacent pages, which a
BRIN index of a few hundred kB finds as fast as a B-tree did; the member
indexes stay as they were. A big table whose copy has no BRIN index yet (the
old form, keyed or with its key dropped by hand on 22 November) is copied
again in the new form, MIGRATE_PER_RUN a night, so the one-off
rewrite never piles up write-ahead log on the Supabase disk.

VOTE ARRAYS (15 December 2026, Chris: "Do what's possible now" on Supabase
size). Postgres spends about 28 bytes on every row before any data, so a
roll-call vote copied as one row each costs 50 to 100 bytes however its
columns are typed: the vote tables were 7.1 GB of the 12 GB copy. A big table
whose key has two or more columns (the vote tables, us_cosponsors) is now
copied as ONE row per value of the key's first column (a division), every
other text column an integer array pointing into a small dictionary
(pm.<table>__keys) and every number column an array of its own type, in
pm.<table>__arr. pm.<table> is a VIEW that unnests
it back into the old columns, in the old order and types, so every query
reads what it read before (Chile on 15 December: 191 MB to 37 MB; one
division's votes 4 ms; one member's every vote 1.0 s against 1.5 s). A
changed table is copied whole in this form (no append): it is several times
smaller than the row form it replaces. Old row-form copies move over
MIGRATE_PER_RUN a night, like the BRIN move. ARRAY_SKIP keeps a table in the
row form.

LOOKUP (15 December 2026, Chris: "Yes build the lookup helper"). A filter on a
member through the view unnests every division first: 6 s for one Hungarian
member's 11,790 votes out of 10.3 million, near the MCP's 10 s limit.
pm.lookup(null::<table>, '<column>', '<value>') returns the same rows from the
arrays themselves (array_positions on the divisions holding the value):
0.2 s. It works on any pm table (a plain WHERE on row-form ones), runs with
the caller's own rights, and falls back to the view where the caller may read
only the view (the allies' tables with hidden columns). The sync remakes it
every run (LOOKUP_SQL) and grants it to both readers.

Tables the store no longer has are dropped from pm. pm._tables records what
each copy held; pm._sync_runs one row per run, for the MCP's freshness line.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import glob
import hashlib
import json
import os
import re
import sqlite3
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from src import vote_intern  # noqa: E402

STORE = os.path.join(ROOT, "data", "parl-monitor.db")
SIDECAR = os.path.join(ROOT, "data", "parl-monitor.db.json")
FIVECA_DIR = os.path.join(ROOT, "data", "5ca")
# The European Parliament's grid is written to briefs/, not data/5ca
# (tools/make_eu_5ca.py OUT), as ONE sheet over every signed area with its
# placement in a "Column" column. Until 13 November 2026 the MCP never saw it,
# so get_5ca_sheet had no EU sheet for 747 MEPs. Read beside data/5ca.
EU_SHEET = os.path.join(ROOT, "briefs", "eu-5ca.csv")
EU_KEY = ("eu:ep-all-issues", "eu", "ep", "all-issues", None)
PROFILES_DIR = os.path.join(ROOT, "profiles")
# The UK, devolved, US, Irish and Australian members (src/mcp_profiles.py,
# 13 November 2026), rendered by tools/mcp_profiles.py just before the sync
# from the staff site's Politician Profiles data; not kept in git.
MCP_PROFILES_DIR = os.path.join(ROOT, "data", "mcp-profiles")
EDITIONS_DIR = os.path.join(ROOT, "editions")

SCHEMA = "pm"
LOAD_SUFFIX = "__load"
# Bookkeeping tables live in pm beside the copies; a store table can never be
# named like them (SQLite names starting with an underscore are not used).
OWN = ("_tables", "_sync_runs", "_fiveca", "_profiles", "_editions", "_moments",
       "_ally_tables", "_ally_profiles", "_ally_editions", "_ally_fiveca")
# CitizenGO's UK campaign tables, ca_* until 24 November 2026 (they read as
# Canada). The store renames them (src/db.py _migrate_campaign_names); until a
# job has run that, the copy is published under the new names anyway, so
# neither connector ever shows the old ones.
LEGACY_NAMES = {
    "ca_campaigns": "cgo_campaigns", "ca_predictions": "cgo_predictions",
    "ca_outcomes": "cgo_outcomes", "ca_snapshots": "cgo_snapshots",
    "ca_member_state": "cgo_member_state",
}
# The allies' connector reads through this role (mcp_server/sql/allies.sql).
ALLY_ROLE = "pm_ally_reader"
# Store tables the MCP never sees (Chris, 10 November 2026). They stay in the
# store for the jobs that use them; a table added here is dropped from pm at
# the next sync, like one the store no longer has.
#   api_spend         the pipeline's own ledger of paid AI calls
#   looker_campaigns  CitizenGO's campaign results from Looker (make_briefs.py)
HIDDEN = ("api_spend", "looker_campaigns")
# Big tables: copied in key order, BRIN on the key's first column, no primary
# key (see the module notes).
BIG_ROWS = 1_000_000
BRIN_PAGES = 32
# MCP_MIGRATE_PER_RUN (~/runner/settings) lifts it for a one-off catch-up.
MIGRATE_PER_RUN = int(os.environ.get("MCP_MIGRATE_PER_RUN") or 3)
# Big tables copied as per-division arrays behind a view (module notes).
ARRAY_SUFFIX = "__arr"
KEYS_SUFFIX = "__keys"
# Poland's 17.4 million votes: a member's every vote would scan them all,
# about 0.5 s a million (br_votes 1.9M in 1.0 s, 15 December 2026), too near
# query_sql's 10 s. It keeps the row form and its member index.
ARRAY_SKIP = ("pl_votes",)
PLACEMENTS = ("++", "+", "0", "-", "--")
CSV_FIELD_LIMIT = 50 * 1024 * 1024


# --- the store side ----------------------------------------------------------------

def open_store(path=STORE):
    return sqlite3.connect("file:{0}?mode=ro".format(path), uri=True)


def q(name):
    """A quoted identifier, for SQLite and Postgres alike."""
    return '"' + str(name).replace('"', '""') + '"'


def _interned(conn):
    """{view name: Spec} for the vote tables stored as numbers
    (src/vote_intern.py). The MCP sees each as the table it always was:
    the view under the old name, with text in every column; its number
    table and dictionary stay out of pm."""
    return {name: spec for name, spec in vote_intern.SPECS.items()
            if vote_intern.is_interned(conn, spec)}


def store_tables(conn):
    interned = _interned(conn)
    behind = {n for spec in interned.values() for n in (spec.store, spec.keys)}
    names = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
        "AND name NOT LIKE '\\_%' ESCAPE '\\'")
        if r[0] not in HIDDEN and r[0] not in behind]
    return sorted(names + list(interned))


def fingerprint(conn, table):
    h = hashlib.blake2b(digest_size=16)
    n = 0
    for row in conn.execute("SELECT * FROM {0}".format(q(table))):
        h.update(repr(row).encode("utf-8", "surrogatepass"))
        n += 1
    return n, "{0}:{1}".format(n, h.hexdigest())


def pg_type(conn, table, column, declared):
    """bigint / double precision / bytea when every value fits, else text."""
    d = (declared or "").upper()
    if "INT" in d:
        want, pg = ("integer",), "bigint"
    elif any(k in d for k in ("REAL", "FLOA", "DOUB")):
        want, pg = ("integer", "real"), "double precision"
    elif "BLOB" in d:
        want, pg = ("blob",), "bytea"
    else:
        return "text"
    bad = conn.execute(
        "SELECT 1 FROM {0} WHERE {1} IS NOT NULL AND typeof({1}) NOT IN ({2}) LIMIT 1".format(
            q(table), q(column), ", ".join("'{0}'".format(w) for w in want))).fetchone()
    return "text" if bad else pg


def columns(conn, table):
    """[(name, pg type, pk position)] in the table's order."""
    spec = _interned(conn).get(table)
    out = []
    for cid, name, declared, notnull, default, pk in conn.execute(
            "PRAGMA table_info({0})".format(q(table))):
        if spec is not None:
            # A view has no key of its own: the number table's.
            pk = spec.pk.index(name) + 1 if name in spec.pk else 0
        out.append((name, pg_type(conn, table, name, declared), pk))
    return out


def indexes(conn, table):
    """[[column, ...]] for each plain-column index (expression indexes skipped)."""
    spec = _interned(conn).get(table)
    if spec is not None:
        return [list(spec.pk)] + [list(c) for _n, c in sorted(spec.indexes.items())]
    out = []
    for row in conn.execute("PRAGMA index_list({0})".format(q(table))):
        cols = [r[2] for r in conn.execute("PRAGMA index_info({0})".format(q(row[1])))]
        if cols and all(c is not None for c in cols) and cols not in out:
            out.append(cols)
    return out


def create_sql(conn, table):
    row = conn.execute("SELECT sql FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
                       (table,)).fetchone()
    return row[0] if row else None


def clean(value):
    if isinstance(value, str) and "\x00" in value:
        return value.replace("\x00", "")
    return value


def text_value(value):
    """A value bound for a text column: bytes become hex, numbers their text."""
    if value is None or isinstance(value, str):
        return clean(value)
    if isinstance(value, bytes):
        return value.hex()
    return str(value)


# --- the repo side -----------------------------------------------------------------

def file_set_fingerprint(paths):
    h = hashlib.blake2b(digest_size=16)
    for p in sorted(paths):
        st = os.stat(p)
        h.update("{0}\0{1}\0{2}\n".format(os.path.relpath(p, ROOT), st.st_size,
                                          int(st.st_mtime)).encode())
    return "{0}:{1}".format(len(paths), h.hexdigest())


SHEET_RE = (
    # UK: 5ca-<issue>[-peers]-<YYYY-MM-DD>.csv
    re.compile(r"^5ca-(?P<issue>.+?)(?P<peers>-peers)?-(?P<date>\d{4}-\d{2}-\d{2})$"),
    # elsewhere: <cc>-5ca-<chamber>-<issue>.csv, or <cc>-5ca-<issue>.csv
    re.compile(r"^(?P<cc>[a-z]+)-5ca-(?P<rest>.+)$"),
)


# The devolved sheets name no chamber: <cc>-5ca-<issue>.csv.
ONE_CHAMBER = {"ni": "assembly", "sp": "holyrood", "sd": "senedd"}


def sheet_of(stem):
    """(key, country, chamber, issue, date) for a 5CA file name, or None.
    The key names the sheet across dates, so only the latest of each is kept."""
    m = SHEET_RE[0].match(stem)
    if m:
        chamber = "lords" if m.group("peers") else "commons"
        return ("uk:{0}:{1}".format(chamber, m.group("issue")), "uk", chamber,
                m.group("issue"), m.group("date"))
    m = SHEET_RE[1].match(stem)
    if m:
        cc, rest = m.group("cc"), m.group("rest")
        dated = re.match(r"^(.+)-(\d{4}-\d{2}-\d{2})$", rest)
        date = dated.group(2) if dated else None
        rest = dated.group(1) if dated else rest
        if cc in ONE_CHAMBER:
            chamber, issue = ONE_CHAMBER[cc], rest
        else:
            parts = rest.split("-", 1)
            chamber, issue = (parts[0], parts[1]) if len(parts) == 2 else (None, rest)
        return ("{0}:{1}".format(cc, rest), cc, chamber, issue, date)
    return None


def eu_sheet_path(directory=FIVECA_DIR):
    """briefs/eu-5ca.csv when reading the real data/5ca and it exists (a test's
    own directory gets an eu-5ca.csv placed beside its sheets instead)."""
    if os.path.abspath(directory) == os.path.abspath(FIVECA_DIR):
        path = EU_SHEET
    else:
        path = os.path.join(directory, "eu-5ca.csv")
    return path if os.path.exists(path) else None


def latest_sheets(directory=FIVECA_DIR):
    """{key: (path, country, chamber, issue, date)}, the newest file of each sheet.
    An undated file is the sheet as it stands (its job rewrites it in place), so
    it beats the dated copies kept beside it; among dated files the latest wins."""
    best = {}
    for path in glob.glob(os.path.join(directory, "*.csv")):
        stem = os.path.basename(path)[:-4]
        if "evaluate" in stem:      # a vote's evaluation (5ca-evaluate-tia-*), not a sheet
            continue
        got = sheet_of(stem)
        if not got:
            continue
        key, cc, chamber, issue, date = got
        rank = (date or "9999-99-99", os.path.getmtime(path))
        if key not in best or rank > best[key][0]:
            best[key] = (rank, (path, cc, chamber, issue, date))
    out = {k: v[1] for k, v in best.items()}
    eu_sheet = eu_sheet_path(directory)
    if eu_sheet:
        out[EU_KEY[0]] = (eu_sheet,) + EU_KEY[1:]
    # The Westminster sheets are written as a set, every one dated the Monday it
    # was built. One whose latest file is older than its chamber's newest is a
    # retired name ("prostitution" became "prostitution-trafficking-and-sexual-
    # exploitation"), not the current view: leave it out. Elsewhere a sheet's
    # latest file stands, dated or not.
    newest = {}
    for path, cc, chamber, issue, date in out.values():
        if cc == "uk":
            newest[chamber] = max(newest.get(chamber, ""), date)
    return {k: v for k, v in out.items() if v[1] != "uk" or v[4] == newest[v[2]]}


# The footer lines every sheet writer adds under its members (tools/*_5ca.py,
# src/readings5ca.py): the column totals, the voice votes, the untrusted
# divisions. Read as members they were 263 "Totals" rows placed at ++ on
# 22 October 2026, one per sheet in every country.
FOOTER = ("totals", "passed on voice", "not trusted", "readings for", "automatic")


def is_footer(name, row):
    """A sheet's footer line, not a member: a known footer heading, or a row
    with more than one placement column filled (the totals hold a count in
    every column; a member has one mark)."""
    if name.lower().startswith(FOOTER):
        return True
    return sum(1 for p in PLACEMENTS if str(row.get(p) or "").strip()) > 1


def placement_of(row):
    for p in PLACEMENTS:
        if str(row.get(p) or "").strip():
            return p
    # The EU grid (tools/make_eu_5ca.py) names the placement in one column.
    col = str(row.get("Column") or "").strip()
    return col if col in PLACEMENTS else None


def _int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def fiveca_rows(directory=FIVECA_DIR):
    csv.field_size_limit(CSV_FIELD_LIMIT)
    for key, (path, cc, chamber, issue, date) in sorted(latest_sheets(directory).items()):
        sheet = os.path.basename(path)[:-4]
        with open(path, newline="", encoding="utf-8") as f:
            # A NUL byte is dropped before the csv module sees it: Python
            # before 3.11 refuses a line that holds one ("line contains NUL").
            for i, row in enumerate(csv.DictReader(line.replace("\0", "") for line in f), 1):
                name = (row.get("Decision-Maker") or "").strip()
                if not name or is_footer(name, row):
                    continue
                yield (sheet, cc, chamber, issue, date, i, clean(name), placement_of(row),
                       clean(row.get("Target (Y/N)")), clean(row.get("Based on")),
                       clean(row.get("Confidence")), _int(row.get("Evidence items")),
                       json.dumps({k: clean(v) for k, v in row.items() if k}, ensure_ascii=False))


def profile_paths(directories=(PROFILES_DIR, MCP_PROFILES_DIR)):
    """[(directory, path)] of every profile file, the repo's first."""
    return [(d, p) for d in directories for p in sorted(glob.glob(os.path.join(d, "*", "*.md")))]


def profile_rows(directory=None):
    dirs = (directory,) if directory else (PROFILES_DIR, MCP_PROFILES_DIR)
    for directory, path in profile_paths(dirs):
        cc = os.path.basename(os.path.dirname(path))
        if cc == "samples" or os.path.basename(path) == "index.md":
            continue
        body = open(path, encoding="utf-8").read()
        first = body.split("\n", 1)[0]
        name = first[2:].strip() if first.startswith("# ") else os.path.basename(path)[:-3]
        yield (cc, os.path.relpath(path, directory), clean(name), clean(body))


EDITION_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def edition_rows(directory=EDITIONS_DIR):
    for path in sorted(glob.glob(os.path.join(directory, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(path, directory)
        base = os.path.basename(path)
        m = EDITION_DATE.search(base)
        country = None
        if base.startswith("parliamentary-monitor-"):
            country = "uk"          # the Westminster edition's own name
        elif "-monitor-" in base:
            country = base.split("-", 1)[0]
        yield (rel, country, m.group(1) if m else None,
               clean(open(path, encoding="utf-8").read()))


def key_order_select(conn, table, cols, pk):
    """SELECT for a big table's whole copy, in key order without a sort: an
    interned table read straight from its number table in that table's own
    (WITHOUT ROWID) key order, joined to its dictionary; any other table by
    ORDER BY its key, which SQLite answers from the key's index."""
    names = [c for c, _, _ in cols]
    spec = _interned(conn).get(table)
    if spec is None:
        sql = "SELECT {0} FROM {1}".format(", ".join(q(c) for c in names), q(table))
        return sql + (" ORDER BY " + ", ".join(q(c) for c in pk) if pk else "")
    kinds = dict(spec.columns)
    sel, joins = [], []
    for i, c in enumerate(names):
        if not kinds.get(c):
            sel.append("v.{0}".format(q(c)))
            continue
        alias = "k{0}".format(i)
        sel.append("{0}.k".format(alias))
        joins.append("{0} {1} {2} ON {2}.id = v.{3}".format(
            "JOIN" if c in spec.pk else "LEFT JOIN", q(spec.keys), alias, q(c)))
    return "SELECT {0} FROM {1} v {2} ORDER BY {3}".format(
        ", ".join(sel), q(spec.store), " ".join(joins),
        ", ".join("v." + q(c) for c in spec.pk))


def pk_of(cols):
    return [c for c, _, k in sorted(cols, key=lambda c: c[2]) if k]


def array_eligible(table, cols, rows):
    """A big table with a key of two or more columns and no binary column
    is copied in the array form."""
    return (rows >= BIG_ROWS and table not in ARRAY_SKIP and len(pk_of(cols)) >= 2
            and all(t != "bytea" for _c, t, _k in cols))


# --- the Postgres side -------------------------------------------------------------

def drop_rel(cur, name):
    """Drop pm.<name> whatever it is now: a table, or an array-form view with
    its arrays and dictionary."""
    cur.execute("SELECT c.relkind FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = %s AND c.relname = %s", (SCHEMA, name))
    row = cur.fetchone()
    kind = row[0] if row else None
    if kind == "v":
        cur.execute("DROP VIEW {0}.{1}".format(SCHEMA, q(name)))
    elif kind is not None:
        cur.execute("DROP TABLE {0}.{1}".format(SCHEMA, q(name)))
    for suffix in (ARRAY_SUFFIX, KEYS_SUFFIX):
        cur.execute("DROP TABLE IF EXISTS {0}.{1}".format(SCHEMA, q(name + suffix)))


def array_view_sql(dest, cols):
    """The view that reads pm.<dest>__arr back as the old table."""
    g = pk_of(cols)[0]
    pk = set(pk_of(cols))
    rest = [(c, t) for c, t, _k in cols if c != g]
    sel, joins = [], []
    for i, (c, t, _k) in enumerate(cols):
        if c == g:
            sel.append("d.{0} AS {0}".format(q(c)))
            continue
        if t != "text":
            # Numbers are stored as themselves, never through the dictionary:
            # a cast over the shared dictionary would be tried on every
            # string in it once a filter is pushed into the join.
            sel.append("u.{0} AS {0}".format(q(c)))
            continue
        alias = "k{0}".format(i)
        sel.append("{0}.k AS {1}".format(alias, q(c)))
        joins.append("{0} {1}.{2} {3} ON {3}.id = u.{4}".format(
            "JOIN" if c in pk else "LEFT JOIN", SCHEMA, q(dest + KEYS_SUFFIX), alias, q(c)))
    return ("CREATE VIEW {0}.{1} AS SELECT {2} FROM {0}.{3} d CROSS JOIN LATERAL unnest({4}) "
            "AS u({5}) {6}").format(
                SCHEMA, q(dest), ", ".join(sel), q(dest + ARRAY_SUFFIX),
                ", ".join("d." + q(c) for c, _t in rest), ", ".join(q(c) for c, _t in rest),
                " ".join(joins))


def copy_array_table(pg, store, table, cols, dest=None, run_tag=None):
    """Copy a big table into the array form (module notes) and swap it in
    for whatever pm.<dest> was. Returns the number of store rows."""
    dest = dest or table
    # Unique per copy: the live table's indexes keep their names until the swap.
    run_tag = "{0}{1:x}".format(run_tag or "", time.time_ns())
    pk = pk_of(cols)
    g = pk[0]
    gi = [c for c, _t, _k in cols].index(g)
    gtype = dict((c, t) for c, t, _k in cols)[g]
    rest = [i for i in range(len(cols)) if i != gi]
    arr, keys = dest + ARRAY_SUFFIX + LOAD_SUFFIX, dest + KEYS_SUFFIX + LOAD_SUFFIX
    ids = {}
    n = 0
    with pg.cursor() as cur:
        for t in (arr, keys):
            cur.execute("DROP TABLE IF EXISTS {0}.{1}".format(SCHEMA, q(t)))
        cur.execute("CREATE TABLE {0}.{1} ({2} {3}, {4})".format(
            SCHEMA, q(arr), q(g), gtype, ", ".join("{0} {1}[]".format(q(cols[i][0]), "integer" if cols[i][1] == "text" else cols[i][1])
                      for i in rest)))
        with cur.copy("COPY {0}.{1} ({2}) FROM STDIN".format(
                SCHEMA, q(arr), ", ".join(q(c) for c in [g] + [cols[i][0] for i in rest]))) as cp:
            group, arrays = object(), None
            for row in store.execute(key_order_select(store, table, cols, pk)):
                if row[gi] != group:
                    if arrays is not None:
                        cp.write_row([text_value(group) if gtype == "text" else group] + arrays)
                    group, arrays = row[gi], [[] for _ in rest]
                for a, i in zip(arrays, rest):
                    v = row[i]
                    if v is None or cols[i][1] != "text":
                        a.append(v)
                        continue
                    v = text_value(v)
                    k = ids.get(v)
                    if k is None:
                        k = ids[v] = len(ids) + 1
                    a.append(k)
                n += 1
            if arrays is not None:
                cp.write_row([text_value(group) if gtype == "text" else group] + arrays)
        cur.execute("CREATE TABLE {0}.{1} (id integer PRIMARY KEY, k text NOT NULL)".format(SCHEMA, q(keys)))
        with cur.copy("COPY {0}.{1} (id, k) FROM STDIN".format(SCHEMA, q(keys))) as cp:
            for k, i in ids.items():
                cp.write_row([i, k])
        cur.execute("CREATE UNIQUE INDEX {0} ON {1}.{2} (k)".format(
            q("uk_{0}_{1}".format(hashlib.md5(dest.encode()).hexdigest()[:12], run_tag)), SCHEMA, q(keys)))
        cur.execute("CREATE INDEX {0} ON {1}.{2} ({3})".format(
            q("ix_{0}_{1}_a".format(hashlib.md5(dest.encode()).hexdigest()[:12], run_tag)), SCHEMA, q(arr), q(g)))
        drop_rel(cur, dest)
        cur.execute("ALTER TABLE {0}.{1} RENAME TO {2}".format(SCHEMA, q(arr), q(dest + ARRAY_SUFFIX)))
        cur.execute("ALTER TABLE {0}.{1} RENAME TO {2}".format(SCHEMA, q(keys), q(dest + KEYS_SUFFIX)))
        cur.execute(array_view_sql(dest, cols))
        cur.execute("ANALYZE {0}.{1}".format(SCHEMA, q(dest + ARRAY_SUFFIX)))
        cur.execute("ANALYZE {0}.{1}".format(SCHEMA, q(dest + KEYS_SUFFIX)))
    return n


def array_tables(pg):
    """Names of the pm copies in the array form (a view over <name>__arr)."""
    with pg.cursor() as cur:
        cur.execute("SELECT viewname FROM pg_views WHERE schemaname = %s", (SCHEMA,))
        views = {r[0] for r in cur.fetchall()}
        cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s AND tablename LIKE %s",
                    (SCHEMA, "%" + ARRAY_SUFFIX))
        arrs = {r[0][:-len(ARRAY_SUFFIX)] for r in cur.fetchall()}
    return views & arrs


def copy_table(pg, store, table, cols, big=False, dest=None):
    """Load a store table into pm.<dest>__load (a big one in key order);
    dest defaults to the table's own name. Returns the row count."""
    load = (dest or table) + LOAD_SUFFIX
    select = key_order_select(store, table, cols, pk_of(cols)) if big else \
        "SELECT {0} FROM {1}".format(", ".join(q(c) for c, _, _ in cols), q(table))
    with pg.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS {0}.{1}".format(SCHEMA, q(load)))
        cur.execute("CREATE TABLE {0}.{1} ({2})".format(
            SCHEMA, q(load), ", ".join("{0} {1}".format(q(c), t) for c, t, _ in cols)))
        text_cols = [i for i, (_, t, _) in enumerate(cols) if t == "text"]
        n = 0
        with cur.copy("COPY {0}.{1} ({2}) FROM STDIN".format(
                SCHEMA, q(load), ", ".join(q(c) for c, _, _ in cols))) as cp:
            for row in store.execute(select):
                if text_cols:
                    row = list(row)
                    for i in text_cols:
                        row[i] = text_value(row[i])
                cp.write_row(row)
                n += 1
    return n


def finish_table(pg, table, cols, idx, run_tag, big=False):
    """Key, index and swap pm.<table>__load in for pm.<table>. A big table
    gets a BRIN index on its key's first column in place of the key."""
    load = table + LOAD_SUFFIX
    pk = pk_of(cols)
    with pg.cursor() as cur:
        if pk and big:
            name = "brin_{0}_{1}".format(hashlib.md5(table.encode()).hexdigest()[:12], run_tag)
            cur.execute("CREATE INDEX {0} ON {1}.{2} USING brin ({3}) WITH (pages_per_range = {4})".format(
                q(name), SCHEMA, q(load), q(pk[0]), BRIN_PAGES))
        elif pk:
            # SQLite lets a key hold NULLs and duplicates that Postgres refuses;
            # the copy is still useful without the constraint, so keep it.
            cur.execute("SAVEPOINT pk")
            try:
                cur.execute("ALTER TABLE {0}.{1} ADD PRIMARY KEY ({2})".format(
                    SCHEMA, q(load), ", ".join(q(c) for c in pk)))
                cur.execute("RELEASE SAVEPOINT pk")
            except Exception as e:   # noqa: BLE001 - any refusal leaves it unkeyed
                cur.execute("ROLLBACK TO SAVEPOINT pk")
                print("  {0}: no primary key ({1})".format(table, str(e).splitlines()[0]))
        for i, icols in enumerate(idx):
            if icols == pk:
                continue
            name = "ix_{0}_{1}".format(hashlib.md5(table.encode()).hexdigest()[:12],
                                       "{0}_{1}".format(run_tag, i))
            cur.execute("CREATE INDEX {0} ON {1}.{2} ({3})".format(
                q(name), SCHEMA, q(load), ", ".join(q(c) for c in icols)))
        drop_rel(cur, table)
        cur.execute("ALTER TABLE {0}.{1} RENAME TO {2}".format(SCHEMA, q(load), q(table)))
        cur.execute("ANALYZE {0}.{1}".format(SCHEMA, q(table)))


def record_table(pg, table, rows, fp, cols, sql):
    with pg.cursor() as cur:
        cur.execute(
            "INSERT INTO pm._tables (name, rows, fingerprint, columns, create_sql, synced_at) "
            "VALUES (%s, %s, %s, %s, %s, now()) ON CONFLICT (name) DO UPDATE SET "
            "rows = excluded.rows, fingerprint = excluded.fingerprint, "
            "columns = excluded.columns, create_sql = excluded.create_sql, synced_at = now()",
            (table, rows, fp, json.dumps([{"name": c, "type": t} for c, t, _ in cols]), sql))


def brin_tables(pg):
    """Names of the pm copies that have a BRIN index (the big-table form)."""
    with pg.cursor() as cur:
        cur.execute("SELECT DISTINCT c.relname FROM pg_index x JOIN pg_class i ON i.oid = x.indexrelid "
                    "JOIN pg_am a ON a.oid = i.relam JOIN pg_class c ON c.oid = x.indrelid "
                    "JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = %s AND a.amname = 'brin' AND i.relname NOT LIKE 'zz\\_%%'",
                    (SCHEMA,))
        return {r[0] for r in cur.fetchall()}


def known_fingerprints(pg):
    with pg.cursor() as cur:
        cur.execute("SELECT name, fingerprint FROM pm._tables")
        return dict(cur.fetchall())


def known_columns(pg):
    """{table: [(name, type)]} as each copy was made."""
    with pg.cursor() as cur:
        cur.execute("SELECT name, columns FROM pm._tables")
        out = {}
        for name, cols in cur.fetchall():
            try:
                got = json.loads(cols) if isinstance(cols, str) else (cols or [])
                out[name] = [(c.get("name"), c.get("type")) for c in got]
            except (TypeError, ValueError, AttributeError):
                continue
        return out


def append_rows(pg, store, table, cols, old_fp, dest=None):
    """Add only the new rows when a table has only grown (13 November 2026).

    A changed table used to be copied whole: it_votes, 3.9 million rows, 92 s
    for a night's few hundred new votes; 15 minutes a day in all. The rows
    are read in the order the fingerprint reads them; when the first N hash
    to the copy's fingerprint (N its row count), everything after them is new
    and is COPYed into the live table in the caller's transaction. Returns
    (rows, fingerprint), or None when the table did not only grow (a row
    changed or went), and the caller copies it whole as before."""
    try:
        old_n = int(str(old_fp).split(":", 1)[0])
    except (TypeError, ValueError):
        return None
    if old_n <= 0:
        return None
    h = hashlib.blake2b(digest_size=16)
    text_cols = [i for i, (_, t, _) in enumerate(cols) if t == "text"]
    rows = store.execute("SELECT * FROM {0}".format(q(table)))
    n = 0
    for row in rows:
        h.update(repr(row).encode("utf-8", "surrogatepass"))
        n += 1
        if n == old_n:
            break
    if n < old_n or "{0}:{1}".format(n, h.hexdigest()) != old_fp:
        return None
    added = 0
    with pg.cursor() as cur:
        with cur.copy("COPY {0}.{1} ({2}) FROM STDIN".format(
                SCHEMA, q(dest or table), ", ".join(q(c) for c, _, _ in cols))) as cp:
            for row in rows:
                h.update(repr(row).encode("utf-8", "surrogatepass"))
                n += 1
                added += 1
                out = list(row)
                for i in text_cols:
                    out[i] = text_value(out[i])
                cp.write_row(out)
    if not added:
        return None
    return n, "{0}:{1}".format(n, h.hexdigest())


def reload_set(pg, table, cols, rows):
    """Replace a bookkeeping table's contents whole, in the caller's transaction."""
    with pg.cursor() as cur:
        cur.execute("DELETE FROM pm.{0}".format(table))
        n = 0
        with cur.copy("COPY pm.{0} ({1}) FROM STDIN".format(table, ", ".join(cols))) as cp:
            for row in rows:
                cp.write_row(row)
                n += 1
    return n


FILE_SETS = (
    ("_fiveca", lambda: glob.glob(os.path.join(FIVECA_DIR, "*.csv")) + ([EU_SHEET] if os.path.exists(EU_SHEET) else []),
     ("sheet", "country", "chamber", "issue", "sheet_date", "row_no", "decision_maker",
      "placement", "target", "based_on", "confidence", "evidence_items", "data"),
     fiveca_rows),
    ("_profiles", lambda: [p for _d, p in profile_paths()],
     ("country", "file", "name", "body"), profile_rows),
    ("_editions", lambda: glob.glob(os.path.join(EDITIONS_DIR, "**", "*.md"), recursive=True),
     ("file", "country", "published", "body"), edition_rows),
)


# The campaigns calendar (src/moments.py), worked out from the store at each
# sync: the desk's Calendar shows its big dates as Parliament markers (E4,
# Chris 22 November 2026; citizengo-meta-reports lib/parl.js bigDates).
MOMENTS_COLS = ("key", "date", "kind", "title", "url", "note")
MOMENTS_SQL = ("CREATE TABLE IF NOT EXISTS pm._moments (key text primary key, date date, kind text, "
               "title text, url text, note text)")


def moments_rows(store, today=None):
    from src import moments
    seen, out = set(), []
    for m in moments.gather(store, today or datetime.date.today()):
        if m["key"] in seen:
            continue
        seen.add(m["key"])
        out.append((m["key"], m["date"], m["kind"], m["title"], m.get("url"), m.get("note")))
    return out


def sidecar():
    try:
        with open(SIDECAR, encoding="utf-8") as f:
            d = json.load(f)
        return d.get("sha256"), d.get("published_utc")
    except (OSError, ValueError):
        return None, None


# --- the allies' copy (24 November 2026) -------------------------------------------

ALLY_SQL = (
    "CREATE TABLE IF NOT EXISTS pm._ally_tables (name text primary key, rows bigint, "
    "columns jsonb, create_sql text, synced_at timestamptz)",
    "CREATE TABLE IF NOT EXISTS pm._ally_profiles (country text not null, file text primary key, "
    "name text not null, body text not null)",
    "CREATE TABLE IF NOT EXISTS pm._ally_editions (file text primary key, country text, "
    "published date, body text not null)",
)


LOOKUP_SQL = r"""
CREATE OR REPLACE FUNCTION pm.lookup(tbl anyelement, col text, val text)
RETURNS SETOF anyelement LANGUAGE plpgsql STABLE SECURITY INVOKER
SET search_path = pm, pg_catalog AS $fn$
DECLARE
  rel oid; nm text; arr regclass; g text; ctype text; etype text;
  lit text; sel text := ''; a record;
BEGIN
  SELECT c.oid, c.relname INTO rel, nm FROM pg_type t JOIN pg_class c ON c.oid = t.typrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE t.oid = pg_typeof(tbl) AND n.nspname = 'pm';
  IF rel IS NULL THEN
    RAISE EXCEPTION 'lookup: pass a pm table as null::<table>, e.g. lookup(null::hu_votes, ''member_id'', ''...'')';
  END IF;
  SELECT format_type(atttypid, atttypmod) INTO ctype FROM pg_attribute
   WHERE attrelid = rel AND attname = col AND attnum > 0 AND NOT attisdropped;
  IF ctype IS NULL THEN
    RAISE EXCEPTION 'lookup: % has no column %', nm, col;
  END IF;
  arr := to_regclass(format('pm.%I', nm || '__arr'));
  IF arr IS NOT NULL THEN
    SELECT attname INTO g FROM pg_attribute WHERE attrelid = arr AND attnum = 1;
  END IF;
  IF arr IS NULL OR col = g
     OR NOT has_table_privilege(arr, 'SELECT')
     OR NOT has_table_privilege(format('pm.%I', nm || '__keys'), 'SELECT') THEN
    RETURN QUERY EXECUTE format('SELECT * FROM pm.%I WHERE %I = CAST($1 AS %s)', nm, col, ctype) USING val;
    RETURN;
  END IF;
  IF ctype = 'text' THEN
    EXECUTE format('SELECT id::text FROM pm.%I WHERE k = $1', nm || '__keys') INTO lit USING val;
    IF lit IS NULL THEN RETURN; END IF;
    lit := lit || '::integer';
  ELSE
    lit := format('CAST(%L AS %s)', val, ctype);
  END IF;
  FOR a IN SELECT attname, format_type(atttypid, atttypmod) AS typ FROM pg_attribute
            WHERE attrelid = rel AND attnum > 0 AND NOT attisdropped ORDER BY attnum LOOP
    sel := sel || CASE WHEN sel = '' THEN '' ELSE ', ' END || CASE
      WHEN a.attname = g THEN format('d.%I', a.attname)
      WHEN a.typ = 'text' THEN format('(SELECT k.k FROM pm.%I k WHERE k.id = d.%I[i])', nm || '__keys', a.attname)
      ELSE format('d.%I[i]', a.attname) END;
  END LOOP;
  RETURN QUERY EXECUTE format(
    'SELECT %s FROM %s d CROSS JOIN LATERAL unnest(array_positions(d.%I, %s)) i WHERE d.%I @> ARRAY[%s]',
    sel, arr, col, lit, col, lit);
END
$fn$
"""


def lookup_refresh(pg):
    """(Re)make pm.lookup (module notes, LOOKUP) and let both readers call it."""
    with pg.cursor() as cur:
        cur.execute(LOOKUP_SQL)
        cur.execute("REVOKE ALL ON FUNCTION pm.lookup(anyelement, text, text) FROM PUBLIC")
        for role in ("pm_reader", ALLY_ROLE):
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
            if cur.fetchone():
                cur.execute("GRANT EXECUTE ON FUNCTION pm.lookup(anyelement, text, text) TO " + role)
    pg.commit()


def ally_profile_rows():
    from src import ally_policy
    for cc, file, name, body in profile_rows():
        if ally_policy.profile_allowed(cc, file):
            yield (cc, file, name, ally_policy.clean_text(body))


def ally_edition_rows():
    from src import ally_policy
    for file, country, published, body in edition_rows():
        yield (file, country, published, ally_policy.clean_text(body))


def ally_refresh(pg, reloaded=()):
    """The allies' view of this copy (src/ally_policy.py), in one transaction.

    Writes _ally_tables (the allowed tables only) every run, _ally_profiles and
    _ally_editions (cleaned) when their sources changed or they are empty, then
    grants SELECT to pm_ally_reader on exactly the allowed tables and revokes it
    everywhere else. Does nothing until mcp_server/sql/allies.sql has made the
    role, so the staff sync never depends on the allies' setup."""
    from src import ally_policy
    with pg.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (ALLY_ROLE,))
        if not cur.fetchone():
            print("  allies: no {0} role yet (mcp_server/sql/allies.sql); skipped".format(ALLY_ROLE))
            return
        for sql in ALLY_SQL:
            cur.execute(sql)
        cur.execute("SELECT name, rows, columns, create_sql, synced_at FROM pm._tables")
        allowed = set()
        partial = {}     # allowed table -> the columns allies may read, when some are hidden
        rows = []
        for name, n, cols, sql, at in cur.fetchall():
            if name.startswith("_"):
                continue
            col_names = [c.get("name") for c in (cols or []) if isinstance(c, dict)]
            if ally_policy.allowed(name, col_names):
                allowed.add(name)
                hidden = set(ally_policy.hidden_columns(col_names))
                if hidden:
                    partial[name] = [c for c in col_names if c not in hidden]
                    cols = [c for c in cols if c.get("name") not in hidden]
                rows.append((name, n, json.dumps(cols), sql, at))
        cur.execute("DELETE FROM pm._ally_tables")
        with cur.copy("COPY pm._ally_tables (name, rows, columns, create_sql, synced_at) FROM STDIN") as cp:
            for r in rows:
                cp.write_row(r)
        for table, cols, gen, source in (
                ("_ally_profiles", ("country", "file", "name", "body"), ally_profile_rows, "_profiles"),
                ("_ally_editions", ("file", "country", "published", "body"), ally_edition_rows, "_editions")):
            cur.execute("SELECT count(*) FROM pm.{0}".format(table))
            if source in reloaded or not cur.fetchone()[0]:
                n = reload_set(pg, table, cols, gen())
                print("  {0}: {1:,} rows (cleaned)".format(table, n))
        # The 5CA sheets without CitizenGO's campaign evaluation columns,
        # rebuilt server-side from _fiveca whenever it was reloaded.
        # A view since 15 December 2026 (it was a 326 MB copy); rebuilt when
        # the denied keys change, or while it is still the old table.
        view_sql = ("SELECT sheet, country, chamber, issue, sheet_date, row_no, decision_maker, "
                    "placement, target, based_on, confidence, evidence_items, data - {0} AS data "
                    "FROM pm._fiveca").format(
                        " - ".join("'{0}'".format(k) for k in ally_policy.DENY_FIVECA_KEYS))
        cur.execute("SELECT definition FROM pg_views WHERE schemaname = 'pm' AND viewname = '_ally_fiveca'")
        row = cur.fetchone()
        if row is None or "_fiveca" in reloaded or \
                any(k not in row[0] for k in ally_policy.DENY_FIVECA_KEYS):
            drop_rel(cur, "_ally_fiveca")
            cur.execute("CREATE VIEW pm._ally_fiveca AS " + view_sql)
            print("  _ally_fiveca: view (re)made")
        want = allowed | set(ally_policy.ALLY_OWN)
        cur.execute("SELECT name, has_table_privilege(%s, 'pm.' || quote_ident(name), 'SELECT') FROM "
                    "(SELECT tablename AS name FROM pg_tables WHERE schemaname = 'pm' UNION "
                    "SELECT viewname FROM pg_views WHERE schemaname = 'pm') r", (ALLY_ROLE,))
        granted = revoked = 0
        for name, has in cur.fetchall():
            if name.endswith(LOAD_SUFFIX):
                continue
            if name.endswith((ARRAY_SUFFIX, KEYS_SUFFIX)):
                # pm.lookup reads an array table's own arrays: allowed with its
                # view, unless the view hides columns (lookup then uses the view).
                base = name[:-len(ARRAY_SUFFIX if name.endswith(ARRAY_SUFFIX) else KEYS_SUFFIX)]
                ok = base in want and base not in partial
                if ok and not has:
                    cur.execute("GRANT SELECT ON pm.{0} TO {1}".format(q(name), ALLY_ROLE))
                elif has and not ok:
                    cur.execute("REVOKE ALL ON pm.{0} FROM {1}".format(q(name), ALLY_ROLE))
                continue
            if name in partial:
                # Column by column, every run: a swapped-in copy starts with no
                # grants, and has_table_privilege is false for column grants.
                cur.execute("REVOKE ALL ON pm.{0} FROM {1}".format(q(name), ALLY_ROLE))
                cur.execute("GRANT SELECT ({0}) ON pm.{1} TO {2}".format(
                    ", ".join(q(c) for c in partial[name]), q(name), ALLY_ROLE))
                granted += 1
            elif name in want and not has:
                cur.execute("GRANT SELECT ON pm.{0} TO {1}".format(q(name), ALLY_ROLE))
                granted += 1
            elif name not in want and has:
                cur.execute("REVOKE ALL ON pm.{0} FROM {1}".format(q(name), ALLY_ROLE))
                revoked += 1
    pg.commit()
    print("  allies: {0} table(s) allowed, {1} granted, {2} revoked this run".format(
        len(allowed), granted, revoked))


def sync(dsn, store_path=STORE, only=None):
    import psycopg   # the Mini's venv only (docs/mcp-server.md); nothing else needs it

    started = datetime.datetime.now(datetime.timezone.utc)
    run_tag = started.strftime("%y%m%d%H%M")
    store = open_store(store_path)
    loaded = kept = 0
    with psycopg.connect(dsn, autocommit=False) as pg:
        pg.execute("SET statement_timeout = 0")
        known = known_fingerprints(pg)
        known_cols = known_columns(pg)
        in_new_form = brin_tables(pg)
        in_arrays = array_tables(pg)
        pg.commit()
        lookup_refresh(pg)
        migrations = 0
        tables = store_tables(store)
        for table in tables:
            if only and table not in only:
                continue
            dst = LEGACY_NAMES.get(table, table)
            if dst != table and dst in tables:
                continue        # the store has both: the renamed one is the live one
            t0 = time.time()
            rows, fp = fingerprint(store, table)
            big = rows >= BIG_ROWS
            cols = columns(store, table) if big else None
            arrays = big and bool(cols) and array_eligible(table, cols, rows)
            # A big copy not yet in its form (arrays, else a BRIN index) is
            # copied again in it, a few a night (MIGRATE_PER_RUN).
            form = in_arrays if arrays else in_new_form
            migrate = big and dst not in form and migrations < MIGRATE_PER_RUN
            if known.get(dst) == fp and not migrate:
                kept += 1
                continue
            if dst not in form and not migrate and arrays:
                # Changed, but tonight's migrations are used up: the row form
                # still takes appended rows as before.
                arrays = False
            cols = cols or columns(store, table)
            if not cols:
                continue
            if migrate:
                migrations += 1
            if arrays:
                n = copy_array_table(pg, store, table, cols, dest=dst, run_tag=run_tag)
                record_table(pg, dst, n, fp, cols, create_sql(store, table))
                pg.commit()
                loaded += 1
                print("  {0}: {1:,} rows as division arrays in {2:.0f}s".format(dst, n, time.time() - t0))
                continue
            if not migrate and rows > int(str(known.get(dst) or "0:").split(":", 1)[0] or 0) and \
                    known_cols.get(dst) == [(c, t) for c, t, _ in cols]:
                try:
                    got = append_rows(pg, store, table, cols, known.get(dst), dest=dst)
                except Exception as exc:   # noqa: BLE001 - a refused row (a key clash): copy it whole
                    pg.rollback()
                    print("  {0}: could not add rows ({1}); copying whole".format(
                        table, str(exc).splitlines()[0] if str(exc) else exc))
                    got = None
                if got is not None:
                    n, fp = got
                    record_table(pg, dst, n, fp, cols, create_sql(store, table))
                    pg.commit()
                    loaded += 1
                    print("  {0}: {1:,} new row(s) added, {2:,} in all, in {3:.0f}s".format(
                        dst, rows - int(str(known.get(dst)).split(":", 1)[0]), n, time.time() - t0))
                    continue
                pg.rollback()
            n = copy_table(pg, store, table, cols, big, dest=dst)
            finish_table(pg, dst, cols, indexes(store, table), run_tag, big)
            record_table(pg, dst, n, fp, cols, create_sql(store, table))
            pg.commit()
            loaded += 1
            print("  {0}: {1:,} rows in {2:.0f}s".format(dst, n, time.time() - t0))
        if not only:
            gone = sorted(set(known) - {LEGACY_NAMES.get(t, t) for t in tables} - set(OWN))
            for table in gone:
                with pg.cursor() as cur:
                    drop_rel(cur, table)
                pg.execute("DELETE FROM pm._tables WHERE name = %s", (table,))
                print("  {0}: gone from the store, dropped".format(table))
            pg.commit()
            reloaded = set()
            for name, paths, cols, rows in FILE_SETS:
                fp = file_set_fingerprint(paths())
                if known.get(name) == fp:
                    continue
                reloaded.add(name)
                n = reload_set(pg, name, cols, rows())
                record_table(pg, name, n, fp, [(c, "", 0) for c in cols], None)
                pg.commit()
                print("  {0}: {1:,} rows".format(name, n))
            try:
                rows_m = moments_rows(store)
                fp = "{0}:{1}".format(len(rows_m), hashlib.blake2b(json.dumps(rows_m).encode(), digest_size=16).hexdigest())
                if known.get("_moments") != fp:
                    pg.execute(MOMENTS_SQL)
                    n = reload_set(pg, "_moments", MOMENTS_COLS, rows_m)
                    record_table(pg, "_moments", n, fp, [(c, "", 0) for c in MOMENTS_COLS], None)
                    pg.commit()
                    print("  _moments: {0:,} rows".format(n))
            except Exception as exc:   # noqa: BLE001 - the calendar copy never fails the sync
                pg.rollback()
                print("  [gap] _moments not copied: {0}".format(exc))
            try:
                ally_refresh(pg, reloaded)
            except Exception as exc:   # noqa: BLE001 - never fails the staff sync; allies just see yesterday's
                pg.rollback()
                print("  [gap] allies' copy not refreshed: {0}".format(exc))
            # The MCP's brute-force log keeps 30 days (mcp_server/sql/setup.sql).
            pg.execute("DELETE FROM public.pm_auth_failures WHERE at < now() - interval '30 days'")
            pg.commit()
        sha, published = sidecar()
        pg.execute(
            "INSERT INTO pm._sync_runs (started_at, finished_at, store_sha256, "
            "store_published_utc, tables_loaded, tables_kept) VALUES (%s, now(), %s, %s, %s, %s)",
            (started, sha, published, loaded, kept))
        pg.commit()
    print("mcp_sync: {0} table(s) copied, {1} unchanged".format(loaded, kept))
    return loaded, kept


def dry_run(store_path=STORE):
    store = open_store(store_path)
    for table in store_tables(store):
        rows, fp = fingerprint(store, table)
        print("{0}\t{1}\t{2}".format(table, rows, fp))
    for name, paths, _, _ in FILE_SETS:
        print("{0}\t-\t{1}".format(name, file_set_fingerprint(paths())))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="fingerprints only, no connection")
    ap.add_argument("--table", action="append", help="copy only this table (repeatable)")
    args = ap.parse_args(argv)
    if not os.path.exists(STORE):
        print("mcp_sync: no store at {0}".format(STORE))
        return 1
    if args.dry_run:
        dry_run()
        return 0
    dsn = os.environ.get("PM_SYNC_DSN")
    if not dsn:
        print("mcp_sync: PM_SYNC_DSN is not set (~/runner/env on the Mini)")
        return 1
    sync(dsn, only=set(args.table) if args.table else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
