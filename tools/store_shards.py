"""The store, published as country shards (docs/store-split-plan.md).

THE PROBLEM (measured 4-11 November 2026 on the Mac Mini). Every job that
publishes uploads the whole store: about 650 MB gzipped, about six minutes
on the home line (~2.2 MB/s), ninety times a week, 8 to 9 hours of upload a
week. Most jobs touch one country.

THE DESIGN. The working store stays ONE local file, so no query, schema or
collector changes: everything that reads or writes the store is untouched.
Only the PUBLISHED form changes. At push the store is exported, table by
table, into one SQLite file per shard (a country, the UK group, and "core"
for everything shared); each shard is hashed, and only shards whose bytes
changed are compressed and uploaded. A pull downloads the shards it lacks
and rebuilds the single store from them.

Correctness does not depend on the classification. Every row of every table
lands in exactly one shard and comes back from it, rowids included, so a
table filed under the "wrong" shard only costs upload time. That is why the
map below can be a plain list of prefixes.

WHY NOT ATTACH (the plan's first design). Splitting the LIVE store into
attached files breaks code in three ways found on 11 November 2026: an
unqualified CREATE TABLE lands in main (a second, empty copy), CREATE INDEX
on an attached table fails, and sqlite_master lists main only (49 readers in
src/ and tools/). Publish-time shards avoid all three.

DETERMINISM. An export of unchanged content must give identical bytes, or
every shard would look changed on every push. Tables are created and filled
in name order, rows copied in rowid (or primary key) order in a single
transaction with no journal, indexes built after the rows. Two exports of
the same store on one machine are byte-identical (tested). A different
SQLite version may lay bytes out differently, which costs one extra upload
of the shards it touches, never a wrong store.

Stdlib only. The functions take paths and return plain data; tools/db_state.py
does the network side.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import shutil
import sqlite3

# Table-name prefixes that get their own shard: the text before the first
# underscore. Anything not listed (bills, items, stance, members, ...) is core.
COUNTRY_SHARDS = (
    "ar", "arp", "at", "atl", "au", "aus", "be", "ber", "bo", "br", "brs", "ca",
    "ch", "cl", "co", "de", "do", "ec", "es", "esr", "eu", "fr", "gt", "hn", "hr",
    "hu", "ie", "it", "mx", "mxs", "nic", "nl", "pa", "pe", "pl", "plr", "prov",
    "pt", "sk", "sv", "us", "uss", "uy", "ve",
)
# Shards export() writes at once (20 December 2026); 1 = one after another.
EXPORT_WORKERS = int(os.environ.get("SHARD_EXPORT_WORKERS") or 3)
# Groups: several prefixes publish as one shard.
GROUPS = {
    "uk": ("uk", "sp", "sd", "ni", "cv", "dv"),   # the devolved legislatures ride with the UK
    "un": ("un", "upr"),
}
# CitizenGO's UK campaign-alignment tables ride in core. Until 24 November
# 2026 they were named ca_* and looked like Canada (11 November 2026); now
# cgo_*, which no country uses. The old names stay listed so a store that has
# not run the rename (src/db.py _migrate_campaign_names) still shards right.
CORE_TABLES = frozenset(("cgo_campaigns", "cgo_member_state", "cgo_outcomes",
                         "cgo_predictions", "cgo_snapshots",
                         "ca_campaigns", "ca_member_state", "ca_outcomes",
                         "ca_predictions", "ca_snapshots"))
CORE = "core"
# Tables with a shard of their own whatever their name. source_runs is the
# heartbeat every push stamps (db_state.stamp_heartbeat): alone, it costs a
# few kilobytes a push instead of making core (about 21 MB) change every time.
TABLE_SHARDS = {"source_runs": "runs",
                # The merge's own ledger (src/store_delta.APPLIED, 14 November
                # 2026): every save writes it, so in core it would make core
                # change on every save.
                "_delta_applied": "runs"}
# Shared tables keyed by country are split BY ROW on this column.
ROW_KEY = "cc"
# cc values that belong to a group rather than a shard of their own name.
CC_GROUPS = {"uk": "uk", "gb": "uk", "sp": "uk", "sd": "uk", "ni": "uk"}

GZ_LEVEL = 4
CHUNK = 1 << 20

_PREFIX_SHARD = {p: s for s, ps in GROUPS.items() for p in ps}
_PREFIX_SHARD.update({p: p for p in COUNTRY_SHARDS})


def uri(path, mode=None):
    """An SQLite URI for path. Every connection here is opened with uri=True,
    so an ATTACHed URI is read as one on any SQLite build (one without
    SQLITE_USE_URI would otherwise take "file:...?mode=ro" as a file name)."""
    from urllib.parse import quote
    return "file:{0}{1}".format(quote(os.path.abspath(path)), "?mode=" + mode if mode else "")


def q(name):
    """A quoted SQL identifier."""
    return '"' + name.replace('"', '""') + '"'


def table_shard(name):
    """The shard a table belongs to by its name (CORE if none)."""
    if name in TABLE_SHARDS:
        return TABLE_SHARDS[name]
    if name in CORE_TABLES or "_" not in name:
        return CORE
    return _PREFIX_SHARD.get(name.split("_", 1)[0], CORE)


def cc_shard(value):
    """The shard a row of a shared, cc-keyed table belongs to."""
    if value is None:
        return CORE
    value = str(value)
    if value in CC_GROUPS:
        return CC_GROUPS[value]
    return _PREFIX_SHARD.get(value, CORE)


def _tables(conn, schema="main"):
    """[(name, sql)] of the user tables, in name order."""
    return conn.execute(
        "SELECT name, sql FROM {0}.sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite\\_%' ESCAPE '\\' ORDER BY name".format(schema)).fetchall()


def _indexes(conn, schema="main"):
    """[(name, table, sql)] of the explicit indexes (autoindexes come with
    their table), in name order."""
    return conn.execute(
        "SELECT name, tbl_name, sql FROM {0}.sqlite_master WHERE type='index' "
        "AND sql IS NOT NULL ORDER BY name".format(schema)).fetchall()


def _others(conn, schema="main"):
    """[(type, name, tbl_name, sql)] of the views and triggers: views first,
    then triggers, each in name order. A view goes to the shard of its own
    name, a trigger to the shard of the table or view it is on (the interned
    vote tables, src/vote_intern.py: the view it_votes, its tables it_votes_n
    and it_vote_keys and its triggers all land in the "it" shard). They are
    created after every table and row, so no trigger fires during a copy."""
    return conn.execute(
        "SELECT type, name, tbl_name, sql FROM {0}.sqlite_master "
        "WHERE type IN ('view', 'trigger') AND sql IS NOT NULL "
        "ORDER BY type = 'trigger', name".format(schema)).fetchall()


def _columns(conn, schema, table):
    """(insertable columns, has_rowid, rowid_is_a_column, order_by)."""
    info = conn.execute("PRAGMA {0}.table_xinfo({1})".format(schema, q(table))).fetchall()
    # table_xinfo: cid, name, type, notnull, dflt, pk, hidden (2/3 = generated)
    cols = [r[1] for r in info if r[6] not in (2, 3)]
    pks = sorted((r for r in info if r[5]), key=lambda r: r[5])
    sql = conn.execute("SELECT sql FROM {0}.sqlite_master WHERE type='table' AND name=?"
                       .format(schema), (table,)).fetchone()[0] or ""
    has_rowid = not re.search(r"\bWITHOUT\s+ROWID\b", sql, re.I)
    alias = (has_rowid and len(pks) == 1 and (pks[0][2] or "").upper() == "INTEGER")
    if has_rowid:
        order = "rowid"
    else:
        order = ", ".join(q(r[1]) for r in pks) or ", ".join(q(c) for c in cols)
    return cols, has_rowid, alias, order


def _copy_rows(conn, src, dst, table, where=None, params=()):
    """INSERT the rows of src.table (matching `where`) into dst.table,
    rowids kept, in a fixed order."""
    cols, has_rowid, alias, order = _columns(conn, src, table)
    names = [q(c) for c in cols]
    if has_rowid and not alias and "rowid" not in {c.lower() for c in cols}:
        names = ["rowid"] + names
    listing = ", ".join(names)
    conn.execute("INSERT INTO {dst}.{t} ({c}) SELECT {c} FROM {src}.{t}{w} ORDER BY {o}".format(
        dst=dst, src=src, t=q(table), c=listing, o=order,
        w=" WHERE " + where if where else ""), params)


def plan(conn, schema="main"):
    """{shard: [(table, where, params)]} for the store open as `schema`.

    A table goes whole to its shard by name. A CORE table with a cc column
    is split by row: each country's rows to that country's shard, the rest
    (and NULLs) to core. Every shard named in a split gets the table, even
    with no rows, so the schema is never lost."""
    out = {}
    for name, _sql in _tables(conn, schema):
        shard = table_shard(name)
        cols = [r[1] for r in conn.execute("PRAGMA {0}.table_info({1})".format(schema, q(name)))]
        if shard != CORE or ROW_KEY not in cols:
            out.setdefault(shard, []).append((name, None, ()))
            continue
        values = [r[0] for r in conn.execute(
            "SELECT DISTINCT {0} FROM {1}.{2}".format(q(ROW_KEY), schema, q(name)))]
        by_shard = {}
        for value in values:
            by_shard.setdefault(cc_shard(value), []).append(value)
        elsewhere = sorted(v for s, vs in by_shard.items() if s != CORE for v in vs)
        for shard_name in sorted(s for s in by_shard if s != CORE):
            vals = sorted(by_shard[shard_name])
            out.setdefault(shard_name, []).append((
                name, "{0} IN ({1})".format(q(ROW_KEY), ", ".join("?" * len(vals))), tuple(vals)))
        if elsewhere:
            core_where = "{0} IS NULL OR {0} NOT IN ({1})".format(
                q(ROW_KEY), ", ".join("?" * len(elsewhere)))
            out.setdefault(CORE, []).append((name, core_where, tuple(elsewhere)))
        else:
            out.setdefault(CORE, []).append((name, None, ()))
    out.setdefault(CORE, [])
    return out


def _fresh(path):
    for suffix in ("", "-journal", "-wal", "-shm"):
        if os.path.exists(path + suffix):
            os.remove(path + suffix)


def _fast(conn):
    conn.execute("PRAGMA journal_mode=OFF")
    conn.execute("PRAGMA synchronous=OFF")


def export(db, out_dir, log=None, only=None):
    """Write one SQLite file per shard into out_dir from the store at `db`.
    -> {shard: path}. The store is opened read-only. `only`: export just
    these shards (a save that knows what it touched; touched_shards)."""
    os.makedirs(out_dir, exist_ok=True)
    src = sqlite3.connect(uri(db, "ro"), uri=True)
    try:
        others = _others(src)
        layout = plan(src)
        for _type, name, on, _sql in others:
            layout.setdefault(table_shard(on), [])
        sqls = dict(_tables(src))
        indexes = _indexes(src)
        try:
            seqs = dict(src.execute("SELECT name, seq FROM sqlite_sequence").fetchall())
        except sqlite3.Error:
            seqs = {}
        user_version = src.execute("PRAGMA user_version").fetchone()[0]
    finally:
        src.close()
    def one(shard):
        path = os.path.join(out_dir, shard + ".db")
        _fresh(path)
        conn = sqlite3.connect(uri(path), uri=True, isolation_level=None)
        try:
            _fast(conn)
            conn.execute("PRAGMA page_size=4096")
            conn.execute("ATTACH DATABASE ? AS src", (uri(db, "ro"),))
            conn.execute("BEGIN")
            tables = [t for t, _w, _p in layout[shard]]
            for table in tables:
                conn.execute(sqls[table])
            for table, where, params in layout[shard]:
                _copy_rows(conn, "src", "main", table, where, params)
            for name, table, sql in indexes:
                if table in tables:
                    conn.execute(sql)
            for table in tables:
                if table in seqs:
                    # SQLite's own counter table; unqualified it is the
                    # shard's (main is searched before any attached file).
                    conn.execute("UPDATE sqlite_sequence SET seq=? WHERE name=?",
                                 (seqs[table], table))
                    conn.execute("INSERT INTO sqlite_sequence (name, seq) SELECT ?, ? "
                                 "WHERE NOT EXISTS (SELECT 1 FROM sqlite_sequence "
                                 "WHERE name=?)", (table, seqs[table], table))
            for _type, _name, on, sql in others:
                if table_shard(on) == shard:
                    conn.execute(sql)
            if shard == CORE and user_version:
                conn.execute("PRAGMA user_version={0:d}".format(int(user_version)))
            conn.execute("COMMIT")
            conn.execute("DETACH DATABASE src")
        finally:
            conn.close()
        if log:
            log("  shard {0}: {1} table(s), {2:.1f} MB".format(
                shard, len(layout[shard]), os.path.getsize(path) / 1e6))
        return path

    # Shards are written side by side (20 December 2026): each is its own
    # file and connection, and SQLite lets go of the GIL while it copies, so
    # a Europe save's 19 shards (115 s one after another) share the cores.
    todo = [sh for sh in sorted(layout) if only is None or sh in only]
    workers = max(1, min(EXPORT_WORKERS, len(todo)))
    if workers == 1:
        return {sh: one(sh) for sh in todo}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {sh: pool.submit(one, sh) for sh in todo}
        paths = {sh: futures[sh].result() for sh in todo}
    return paths


def shard_tables(db):
    """{shard: set(tables)} for the store at `db`: where export puts each
    table (a cc-split table is listed under every shard it spans)."""
    conn = sqlite3.connect(uri(db, "ro"), uri=True)
    try:
        layout = plan(conn)
        for _type, _name, on, _sql in _others(conn):
            layout.setdefault(table_shard(on), [])
    finally:
        conn.close()
    return {shard: {t for t, _w, _p in entries} for shard, entries in layout.items()}


def touched_shards(layout, names):
    """The shards a change to tables `names` can alter, given shard_tables'
    layout: every shard holding one of them (a split table's every shard), a
    view or a table not in the layout by its name, and "runs" (every push
    stamps its heartbeat there). 'table#cc' is one country's rows of a split
    table: that country's shard alone (src/store_delta.touched)."""
    narrow = {n for n in names if "#" in n}
    names = set(names) - narrow
    out = {TABLE_SHARDS["source_runs"]}
    for n in narrow:
        table, cc = n.split("#", 1)
        shard = table_shard(table)
        if shard != CORE:
            out.add(shard)                  # not a split table: whole, by its name
        else:
            out.add(cc_shard(cc or None))
    listed = set()
    for shard, tables in layout.items():
        hit = tables & names
        if hit:
            out.add(shard)
            listed |= hit
    out |= {table_shard(n) for n in names - listed}
    return out


def rebuild(shard_paths, dest, prepare=None, done=None):
    """Rebuild the single store at `dest` from {shard: path}. Core first,
    then the shards in name order; each table is created once, from the
    first shard holding it, filled from every shard holding it, and indexed
    after its rows are in.

    `prepare(shard)`, if given, is called just before a shard is read and
    returns its path (a pull decompresses one shard at a time, so the disk
    never holds every shard and the rebuilt store at once); `done(shard,
    path)` is called after it, to remove it."""
    _fresh(dest)
    conn = sqlite3.connect(uri(dest), uri=True, isolation_level=None)
    try:
        _fast(conn)
        conn.execute("PRAGMA page_size=4096")
        order = [CORE] if CORE in shard_paths else []
        order += sorted(s for s in shard_paths if s != CORE)
        created, indexes, seqs, user_version = set(), {}, {}, 0
        others = {}
        conn.execute("BEGIN")
        for shard in order:
            path = prepare(shard) if prepare else shard_paths[shard]
            conn.execute("ATTACH DATABASE ? AS s", (uri(path, "ro"),))
            for table, sql in _tables(conn, "s"):
                if table not in created:
                    conn.execute(sql)
                    created.add(table)
                _copy_rows(conn, "s", "main", table)
            for name, _table, sql in _indexes(conn, "s"):
                indexes.setdefault(name, sql)
            for kind, name, _on, sql in _others(conn, "s"):
                others.setdefault(name, (kind == "trigger", sql))
            try:
                for name, seq in conn.execute("SELECT name, seq FROM s.sqlite_sequence"):
                    seqs[name] = max(seq, seqs.get(name, seq))
            except sqlite3.Error:
                pass
            if shard == CORE:
                user_version = conn.execute("PRAGMA s.user_version").fetchone()[0]
            conn.execute("COMMIT")
            conn.execute("DETACH DATABASE s")
            if done:
                done(shard, path)
            conn.execute("BEGIN")
        for name in sorted(indexes):
            conn.execute(indexes[name])
        for _trigger, name in sorted((t, n) for n, (t, _sql) in others.items()):
            conn.execute(others[name][1])
        for name, seq in sorted(seqs.items()):
            conn.execute("UPDATE sqlite_sequence SET seq=? WHERE name=?", (seq, name))
        if user_version:
            conn.execute("PRAGMA user_version={0:d}".format(int(user_version)))
        conn.execute("COMMIT")
        conn.execute("PRAGMA journal_mode=DELETE")   # the store's own mode
    finally:
        conn.close()
    return dest


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def compress(src, dest, level=GZ_LEVEL):
    """gzip src to dest with no name or time in the header, so equal input
    gives equal bytes. -> (gz_sha256, gz_bytes)."""
    with open(src, "rb") as fin, open(dest, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=level,
                           mtime=0) as fout:
            shutil.copyfileobj(fin, fout, CHUNK)
    return sha256(dest), os.path.getsize(dest)


def decompress(src, dest):
    """gunzip src to dest. -> sha256 of dest."""
    h = hashlib.sha256()
    with gzip.open(src, "rb") as fin, open(dest, "wb") as fout:
        for block in iter(lambda: fin.read(CHUNK), b""):
            h.update(block)
            fout.write(block)
    return h.hexdigest()


def asset_name(shard, gz_sha):
    """Release asset name for one shard's bytes. Named by content, so an
    upload never replaces an asset a reader may be fetching: a new shard is
    a new name, and the manifest decides which names are current."""
    return "store-{0}-{1}.db.gz".format(shard, gz_sha[:16])


def manifest_id(shards):
    """The store's identity in shard form: a hash over each shard's own
    sha, in shard order. Two publishes with the same shards have the same
    id, whichever machine rebuilt them."""
    h = hashlib.sha256()
    for shard in sorted(shards):
        h.update("{0}:{1}\n".format(shard, shards[shard]["sha256"]).encode())
    return h.hexdigest()


def changed(new, old):
    """Shards whose bytes differ from the last publish's (or are new)."""
    old = old or {}
    return sorted(s for s, meta in new.items()
                  if (old.get(s) or {}).get("sha256") != meta["sha256"]
                  or not (old.get(s) or {}).get("asset"))


def describe(paths, old=None, out_dir=None, log=None, compress_changed=True):
    """{shard: {sha256, bytes, gz_sha256, gz_bytes, asset}} for exported
    shard files. A shard whose sha matches the last publish keeps that
    publish's gz and asset (nothing to compress or upload); a changed one
    is compressed beside its file (path + '.gz')."""
    old = old or {}
    out = {}
    for shard in sorted(paths):
        digest, size = sha256(paths[shard]), os.path.getsize(paths[shard])
        prev = old.get(shard) or {}
        if prev.get("sha256") == digest and prev.get("asset"):
            out[shard] = dict(prev)          # a delta shard keeps its base and delta
            continue
        if not compress_changed:
            # The caller compresses it only if it goes up whole (a delta
            # shard never needs its own gz; db_state._publish_shards).
            out[shard] = {"sha256": digest, "bytes": size}
            continue
        gz_sha, gz_size = compress(paths[shard], paths[shard] + ".gz")
        out[shard] = {"sha256": digest, "bytes": size, "gz_sha256": gz_sha,
                      "gz_bytes": gz_size, "asset": asset_name(shard, gz_sha)}
        if log:
            log("  shard {0} changed: {1:.1f} MB, {2:.1f} MB compressed".format(
                shard, size / 1e6, gz_size / 1e6))
    return out


def _count(conn, name):
    """COUNT(*); an interned vote view (src/vote_intern.py) is counted on
    its number table, the same rows without the joins."""
    if (conn.execute("SELECT 1 FROM sqlite_master WHERE type='view' AND name=?", (name,)).fetchone()
            and conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                             (name + "_n",)).fetchone()):
        name = name + "_n"
    return conn.execute("SELECT COUNT(*) FROM {0}".format(q(name))).fetchone()[0]


def table_rows(path):
    """{table: rows} for a store or shard file, views included (an
    interned vote table's rows are counted under its old name too)."""
    conn = sqlite3.connect(uri(path, "ro"), uri=True)
    try:
        names = [t for t, _sql in _tables(conn)]
        names += [n for kind, n, _on, _sql in _others(conn) if kind == "view"]
        return {t: _count(conn, t) for t in sorted(names)}
    finally:
        conn.close()


def same_content(a, b):
    """True when two stores hold the same tables, schema, indexes and rows
    (rowids included). For tests and for a push to prove a rebuild."""
    ca = sqlite3.connect(uri(a, "ro"), uri=True)
    try:
        ca.execute("ATTACH DATABASE ? AS b", (uri(b, "ro"),))
        if (_tables(ca) != _tables(ca, "b") or _indexes(ca) != _indexes(ca, "b")
                or _others(ca) != _others(ca, "b")):
            return False
        for table, _sql in _tables(ca):
            cols, has_rowid, alias, _o = _columns(ca, "main", table)
            listing = ", ".join(([] if alias or not has_rowid else ["rowid"]) + [q(c) for c in cols])
            for x, y in (("main", "b"), ("b", "main")):
                diff = ca.execute("SELECT COUNT(*) FROM (SELECT {c} FROM {x}.{t} EXCEPT "
                                  "SELECT {c} FROM {y}.{t})".format(c=listing, x=x, y=y,
                                                                    t=q(table))).fetchone()[0]
                if diff:
                    return False
            n = [ca.execute("SELECT COUNT(*) FROM {0}.{1}".format(s, q(table))).fetchone()[0]
                 for s in ("main", "b")]
            if n[0] != n[1]:
                return False
        return True
    finally:
        ca.close()


# DELTA SHARDS (19 December 2026, Chris: "yes build that and other
# efficiencies possible"). A daily sweep changes a few thousand rows of a
# country, but the shard holding them went up whole: the Europe sweep of 19
# December uploaded 709 MB (nl 145 MB, pl 140 MB, it 130 MB, hu 184 MB ...),
# 46 minutes under the writers' lock. Now a changed shard can be published
# as its BASE (the last full upload, already on the release) plus ONE delta:
# the rows that differ from the base, as a small SQLite file. Each publish
# makes the delta afresh from the base (never a chain), so a reader needs
# the base and at most one delta. When the delta grows past DELTA_MAX_RATIO
# of the base, or the schema moved, the shard goes up whole and becomes the
# new base.
#
# A delta is only published once it is proved: applied to a copy of the base
# and exported again, it must give the very bytes of the new shard (the
# export is deterministic; module docstring). Anything else is a full upload.
DELTA_MAX_RATIO = 0.25          # delta gz over this share of the base gz: upload whole
DELTA_MIN_BASE = 4 * 1024 * 1024   # a base under this (gz) always goes up whole
DELTA_FORMAT = "1"


def delta_asset_name(shard, gz_sha):
    return "store-{0}-delta-{1}.db.gz".format(shard, gz_sha[:16])


def _schema_rows(conn, schema):
    return conn.execute(
        "SELECT type, name, tbl_name, sql FROM {0}.sqlite_master "
        "WHERE name NOT LIKE 'sqlite\\_%' ESCAPE '\\' ORDER BY type, name".format(schema)).fetchall()


def _kc(j):
    return "_k{0}".format(j)


def _keys(conn, schema, table, has_rowid):
    """The columns that name a row: rowid, or a WITHOUT ROWID table's primary
    key (quoted). None when a key column may be NULL (no safe match)."""
    if has_rowid:
        return ["rowid"]
    info = conn.execute("PRAGMA {0}.table_info({1})".format(schema, q(table))).fetchall()
    pks = [r[1] for r in sorted((r for r in info if r[5]), key=lambda r: r[5])]
    return [q(c) for c in pks] or None


def make_delta(base, new, dest):
    """Write the delta that turns shard file `base` into `new`'s rows at
    `dest`. -> True, or False when no delta can carry it (schema changed, a
    virtual or WITHOUT ROWID table changed): publish `new` whole."""
    _fresh(dest)
    conn = sqlite3.connect(uri(dest), uri=True, isolation_level=None)
    try:
        _fast(conn)
        conn.execute("ATTACH DATABASE ? AS b", (uri(base, "ro"),))
        conn.execute("ATTACH DATABASE ? AS n", (uri(new, "ro"),))
        if _schema_rows(conn, "b") != _schema_rows(conn, "n"):
            return False
        conn.execute("BEGIN")
        conn.execute("CREATE TABLE _sd_meta (k TEXT PRIMARY KEY, v TEXT)")
        conn.execute("CREATE TABLE _sd_tables (name TEXT PRIMARY KEY, ins TEXT, del TEXT)")
        conn.execute("CREATE TABLE _sd_seq (name TEXT PRIMARY KEY, seq INTEGER)")
        conn.executemany("INSERT INTO _sd_meta VALUES (?, ?)", [
            ("format", DELTA_FORMAT),
            ("user_version", str(conn.execute("PRAGMA n.user_version").fetchone()[0]))])
        try:
            conn.execute("INSERT INTO _sd_seq SELECT name, seq FROM n.sqlite_sequence")
        except sqlite3.Error:
            pass
        for i, (table, sql) in enumerate(_tables(conn, "n")):
            cols, has_rowid, _alias, _order = _columns(conn, "n", table)
            if re.match(r"\s*CREATE\s+VIRTUAL", sql or "", re.I):
                listing = ", ".join(q(c) for c in cols)
                differs = conn.execute(
                    "SELECT EXISTS (SELECT {c} FROM n.{t} EXCEPT SELECT {c} FROM b.{t}) "
                    "OR EXISTS (SELECT {c} FROM b.{t} EXCEPT SELECT {c} FROM n.{t})".format(
                        c=listing, t=q(table))).fetchone()[0]
                if differs:
                    return False
                continue
            keys = _keys(conn, "n", table, has_rowid)
            if keys is None:
                return False
            ins, dele = "i{0}".format(i), "d{0}".format(i)
            on = " AND ".join("y.{0} = x.{0}".format(k) for k in keys)
            same = " AND ".join("x.{0} IS y.{0}".format(q(c)) for c in cols) or "1"
            first = keys[0]
            xk = ", ".join("x.{0} AS {1}".format(k, _kc(j)) for j, k in enumerate(keys))
            yk = ", ".join("y.{0} AS {1}".format(k, _kc(j)) for j, k in enumerate(keys))
            conn.execute(
                "CREATE TABLE {ins} AS SELECT {xk}{sep}{xc} FROM n.{t} x "
                "LEFT JOIN b.{t} y ON {on} "
                "WHERE y.{first} IS NULL OR NOT ({same})".format(
                    ins=ins, t=q(table), same=same, on=on, first=first, xk=xk,
                    sep=", " if cols else "",
                    xc=", ".join("x.{0}".format(q(c)) for c in cols)))
            conn.execute(
                "CREATE TABLE {d} AS SELECT {yk} FROM b.{t} y "
                "WHERE NOT EXISTS (SELECT 1 FROM n.{t} x WHERE {on})".format(
                    d=dele, t=q(table), yk=yk, on=on))
            n_ins = conn.execute("SELECT COUNT(*) FROM {0}".format(ins)).fetchone()[0]
            n_del = conn.execute("SELECT COUNT(*) FROM {0}".format(dele)).fetchone()[0]
            if n_ins or n_del:
                conn.execute("INSERT INTO _sd_tables VALUES (?, ?, ?)", (table, ins, dele))
            else:
                conn.execute("DROP TABLE {0}".format(ins))
                conn.execute("DROP TABLE {0}".format(dele))
        conn.execute("COMMIT")
        conn.execute("DETACH DATABASE b")
        conn.execute("DETACH DATABASE n")
        conn.execute("VACUUM")
        return True
    finally:
        conn.close()


def apply_delta(path, delta):
    """Apply delta file `delta` to shard file `path` in place. Triggers are
    set aside while rows go in (an INSTEAD OF or capture trigger must not
    fire) and put back after."""
    conn = sqlite3.connect(uri(path), uri=True, isolation_level=None)
    try:
        _fast(conn)
        conn.execute("ATTACH DATABASE ? AS d", (uri(delta, "ro"),))
        meta = dict(conn.execute("SELECT k, v FROM d._sd_meta").fetchall())
        if meta.get("format") != DELTA_FORMAT:
            raise ValueError("delta format {0!r} not understood".format(meta.get("format")))
        conn.execute("BEGIN")
        triggers = conn.execute("SELECT name, sql FROM main.sqlite_master "
                                "WHERE type='trigger' AND sql IS NOT NULL ORDER BY name").fetchall()
        for name, _sql in triggers:
            conn.execute("DROP TRIGGER main.{0}".format(q(name)))
        for table, ins, dele in conn.execute(
                "SELECT name, ins, del FROM d._sd_tables ORDER BY name").fetchall():
            cols, has_rowid, _alias, _order = _columns(conn, "main", table)
            keys = _keys(conn, "main", table, has_rowid)
            kcs = ", ".join(_kc(j) for j in range(len(keys)))
            conn.execute("DELETE FROM main.{t} WHERE ({k}) IN (SELECT {kc} FROM d.{d})".format(
                t=q(table), d=q(dele), k=", ".join(keys), kc=kcs))
            listing = ", ".join(q(c) for c in cols)
            if has_rowid:
                conn.execute("INSERT OR REPLACE INTO main.{t} (rowid{sep}{c}) "
                             "SELECT _k0{sep}{c} FROM d.{i} ORDER BY _k0".format(
                                 t=q(table), i=q(ins), c=listing, sep=", " if cols else ""))
            else:
                conn.execute("INSERT OR REPLACE INTO main.{t} ({c}) SELECT {c} FROM d.{i}".format(
                    t=q(table), i=q(ins), c=listing))
        try:
            seqs = conn.execute("SELECT name, seq FROM d._sd_seq").fetchall()
            conn.execute("DELETE FROM main.sqlite_sequence")
            conn.executemany("INSERT INTO main.sqlite_sequence (name, seq) VALUES (?, ?)", seqs)
        except sqlite3.Error:
            pass
        for _name, sql in triggers:
            conn.execute(sql)
        conn.execute("COMMIT")
        uv = int(meta.get("user_version") or 0)
        conn.execute("PRAGMA main.user_version={0:d}".format(uv))
        conn.execute("DETACH DATABASE d")
    finally:
        conn.close()


def prove_delta(shard, base, delta, new_sha, work):
    """True when base + delta exports to exactly the bytes whose sha is
    new_sha (the shard being published)."""
    trial = os.path.join(work, shard + ".trial.db")
    out = os.path.join(work, shard + ".trial-out")
    try:
        shutil.copyfile(base, trial)
        apply_delta(trial, delta)
        got = export(trial, out, only={shard})
        return shard in got and sha256(got[shard]) == new_sha
    except (sqlite3.Error, OSError, ValueError):
        return False
    finally:
        _fresh(trial)
        shutil.rmtree(out, ignore_errors=True)


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")
