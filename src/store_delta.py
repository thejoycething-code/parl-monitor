"""What a job changed in its own copy of the store, and merging it into the latest.

14 November 2026 (Chris: "Can we start running jobs simultaneously now"). Every
job that writes the store took the Mac Mini's one lock from its first request
to its publish, because it wrote into the one store and then published it: two
at once would each publish their own copy and the second would discard the
first's work. So a Brazil speeches step held the lock for four hours while the
Monday edition, the vote briefs and two weeklies waited.

A job can instead work on a COPY of the published store and take the lock only
to merge what it changed into the latest store and publish. This module is the
merge, in three steps:

  begin(conn)          on the copy, before the job: change capture. Every
                       table gets AFTER INSERT/UPDATE/DELETE triggers that note
                       the keys the job touches (_delta_* tables, never
                       published: the copy is thrown away).
  export(conn, path)   on the copy, after the job: the net change, written to a
                       small staging file: for every row the job touched, its
                       final form (or its key, if the job deleted it); new
                       tables, columns, indexes, views and triggers; tables
                       the job rebuilt (DROP and CREATE) whole.
  apply(conn, path)    on the latest store, under the lock, in ONE transaction:
                       the staging file's change. Anything it cannot place
                       safely raises Conflict and nothing is changed.

How each kind of table merges:

  keyed       a primary key (or WITHOUT ROWID): the job's final row replaces
              the row with the same key; a key the job deleted is deleted.
              This is what running the job after the other writers would
              have done to those rows. Other rows are not touched.
  surrogate   an INTEGER PRIMARY KEY with another UNIQUE key beside it (or
              AUTOINCREMENT): its id is a number this store gave, not the
              source's. Merged as keyed, but if the latest store gave the
              same id to another row, or the same unique key to another id,
              that is a Conflict (renumbering would break what points at it).
  interned    a vote table stored as numbers (src/vote_intern.py): merged as
              text, through the latest store's own view, so its strings are
              numbered by ITS dictionary. The dictionary (<cc>_vote_keys)
              itself is never copied: two copies number new strings alike.
  no key      rows the job added are appended; a row it changed or deleted
              is found in the latest store by its old values (one match) and
              removed first.
  rebuilt     a table that existed at begin but lost its capture triggers
              (the job dropped and re-created it): replaced whole.
  dropped     a table the job dropped is KEPT in the latest store.
  new         created by the job: created in the latest store with its rows
              (merged by key if another writer created it meanwhile).

A staging file is applied once: its id goes in the store's _delta_applied
table, and applying it again is a no-op, so a save that merged but did not
publish can simply run again on a fresh pull.

Never deletes a record the job did not delete (14 November 2026 data rule:
never delete votes or speech records).
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sqlite3
import uuid

VERSION = 1
PREFIX = "_delta"          # every capture object's name starts with it
APPLIED = "_delta_applied"  # in the published store: staging files applied


class Conflict(Exception):
    """A change that cannot be placed in the latest store without guessing."""


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def q(name):
    return '"' + str(name).replace('"', '""') + '"'


def _ours(name):
    return name.startswith(PREFIX) or name.startswith("sqlite_")


# --- the schema, as this module sees it ----------------------------------------

def tables(conn, schema="main"):
    """{name: sql} of the ordinary tables (not views, not virtual tables, not
    SQLite's own, not ours)."""
    out = {}
    for name, sql in conn.execute(
            "SELECT name, sql FROM {0}.sqlite_master WHERE type='table'".format(schema)):
        if _ours(name) or (sql or "").upper().startswith("CREATE VIRTUAL"):
            continue
        out[name] = sql
    return out


def objects(conn, schema="main"):
    """{(type, name): (tbl_name, sql)} of indexes, views and triggers with SQL
    (automatic indexes have none), not ours."""
    out = {}
    for typ, name, tbl, sql in conn.execute(
            "SELECT type, name, tbl_name, sql FROM {0}.sqlite_master "
            "WHERE type IN ('index','view','trigger') AND sql IS NOT NULL".format(schema)):
        if _ours(name):
            continue
        out[(typ, name)] = (tbl, sql)
    return out


def columns(conn, table, schema="main"):
    """[(name, decl type, notnull, default, pk)] in order, generated and hidden
    columns left out (they cannot be inserted)."""
    rows = conn.execute("PRAGMA {0}.table_xinfo({1})".format(schema, q(table))).fetchall()
    return [(r[1], r[2] or "", r[3], r[4], r[5]) for r in rows if r[6] == 0]


def _without_rowid(sql):
    return bool(re.search(r"\)\s*WITHOUT\s+ROWID\s*;?\s*$", sql or "", re.I))


def unique_keys(conn, table, schema="main"):
    """Column lists of the UNIQUE indexes that are not the primary key."""
    out = []
    for row in conn.execute("PRAGMA {0}.index_list({1})".format(schema, q(table))).fetchall():
        name, unique, origin = row[1], row[2], row[3]
        if not unique or origin == "pk":
            continue
        cols = [r[2] for r in conn.execute(
            "PRAGMA {0}.index_info({1})".format(schema, q(name))).fetchall()]
        if cols and None not in cols:
            out.append(cols)
    return out


def interned_specs():
    try:
        from src import vote_intern
    except ImportError:                                      # pragma: no cover
        import vote_intern                                   # type: ignore
    return vote_intern.SPECS


def describe(conn, table, schema="main", views=None):
    """How `table` merges: {mode, cols, key, unique, rowid}."""
    sql = conn.execute("SELECT sql FROM {0}.sqlite_master WHERE type='table' AND name=?"
                       .format(schema), (table,)).fetchone()[0] or ""
    cols = columns(conn, table, schema)
    names = [c[0] for c in cols]
    pk = [c[0] for c in sorted((c for c in cols if c[4]), key=lambda c: c[4])]
    rowid = not _without_rowid(sql)
    specs = interned_specs()
    if views is None:
        views = {n for (n,) in conn.execute(
            "SELECT name FROM {0}.sqlite_master WHERE type='view'".format(schema))}
    if table.endswith("_vote_keys"):
        return {"mode": "dictionary", "cols": names, "key": pk, "unique": [], "rowid": rowid}
    if table.endswith("_n") and table[:-2] in specs and table[:-2] in views:
        spec = specs[table[:-2]]
        return {"mode": "interned", "cols": names, "key": list(spec.pk), "unique": [],
                "rowid": rowid, "view": spec.table, "keys": spec.keys,
                "interned": [c for c, i in spec.columns if i]}
    if not pk:
        return {"mode": "nokey", "cols": names, "key": [], "unique": [], "rowid": rowid}
    alias = (rowid and len(pk) == 1 and
             [c for c in cols if c[0] == pk[0]][0][1].strip().upper() == "INTEGER")
    uniq = unique_keys(conn, table, schema)
    surrogate = alias and (bool(uniq) or "AUTOINCREMENT" in sql.upper())
    return {"mode": "surrogate" if surrogate else "keyed", "cols": names, "key": pk,
            "unique": uniq, "rowid": rowid}


# --- begin: change capture on the copy -----------------------------------------

def begin(conn, base=None):
    """Install change capture on this copy of the store. `base` names the
    store it was pulled from (the sidecar's id), for the record. Idempotent:
    a second begin keeps what was captured so far."""
    have = conn.execute("SELECT 1 FROM sqlite_master WHERE name='_delta_meta'").fetchone()
    if have:
        return
    conn.execute("CREATE TABLE _delta_meta (k TEXT PRIMARY KEY, v TEXT)")
    conn.execute("CREATE TABLE _delta_tables (n INTEGER PRIMARY KEY, name TEXT UNIQUE, "
                 "mode TEXT, key TEXT)")
    conn.execute("CREATE TABLE _delta_log (seq INTEGER PRIMARY KEY, n INTEGER, op TEXT, "
                 "rid INTEGER)")
    names = tables(conn)
    views = {n for (n,) in conn.execute("SELECT name FROM sqlite_master WHERE type='view'")}
    for n, name in enumerate(sorted(names), 1):
        d = describe(conn, name, views=views)
        conn.execute("INSERT INTO _delta_tables VALUES (?,?,?,?)",
                     (n, name, d["mode"], json.dumps(d["key"])))
        for sql in _capture_sql(n, name, d):
            conn.execute(sql)
    meta = {"version": VERSION, "base": base or "",
            "begun": _now(),
            "objects": json.dumps(sorted("{0}:{1}".format(t, nm) for t, nm in objects(conn)))}
    conn.executemany("INSERT INTO _delta_meta VALUES (?,?)", [(k, str(v)) for k, v in meta.items()])
    conn.commit()


def _capture_sql(n, name, d):
    t = q(name)
    pre = "{0}_{1}".format(PREFIX, n)
    if d["mode"] == "dictionary":
        return []                      # never copied (see the module's note)
    if d["mode"] == "nokey":
        cols = d["cols"]
        if not d["rowid"]:             # pragma: no cover (a WITHOUT ROWID table has a key)
            return []
        old = "{0}_old".format(pre)
        olds = ", ".join("OLD." + q(c) for c in cols)
        return [
            "CREATE TABLE {0} (seq INTEGER PRIMARY KEY, {1})".format(
                q(old), ", ".join(q(c) for c in cols)),
            "CREATE TRIGGER {0} AFTER INSERT ON {1} BEGIN "
            "INSERT INTO _delta_log (n, op, rid) VALUES ({2}, 'i', NEW.rowid); END".format(
                q(pre + "_i"), t, n),
            "CREATE TRIGGER {0} AFTER UPDATE ON {1} BEGIN "
            "INSERT INTO _delta_log (n, op, rid) VALUES ({2}, 'u', OLD.rowid); "
            "INSERT INTO {3} VALUES (last_insert_rowid(), {4}); END".format(
                q(pre + "_u"), t, n, q(old), olds),
            "CREATE TRIGGER {0} AFTER DELETE ON {1} BEGIN "
            "INSERT INTO _delta_log (n, op, rid) VALUES ({2}, 'd', OLD.rowid); "
            "INSERT INTO {3} VALUES (last_insert_rowid(), {4}); END".format(
                q(pre + "_d"), t, n, q(old), olds),
        ]
    key = d["key"]
    keyt = "{0}_key".format(pre)
    kc = ", ".join(q(c) for c in key)

    # Never INSERT OR IGNORE in a trigger: SQLite applies the OUTER
    # statement's conflict rule to the trigger's own statements, so an
    # upsert's DO UPDATE or an UPDATE OR ABORT made "OR IGNORE" fail with
    # "UNIQUE constraint failed: _delta_N_key" and the job's write with it
    # (14 November 2026, first trial: ni_divisions, br_rollcalls, ...).
    # A guarded plain INSERT never meets the unique index at all.
    def note(table, cols, row, match):
        return ("INSERT INTO {0} SELECT {1} WHERE NOT EXISTS (SELECT 1 FROM {0} WHERE {2});"
                .format(q(table), ", ".join(row.format(q(c)) for c in cols),
                        " AND ".join("{0} IS {1}".format(q(c), row.format(q(c))) for c in match)))

    new_k = note(keyt, key, "NEW.{0}", key)
    old_k = note(keyt, key, "OLD.{0}", key)
    out = [
        "CREATE TABLE {0} ({1})".format(q(keyt), kc),
        "CREATE UNIQUE INDEX {0} ON {1} ({2})".format(q(keyt + "_u"), q(keyt), kc),
        "CREATE TRIGGER {0} AFTER INSERT ON {1} BEGIN {2} END".format(q(pre + "_i"), t, new_k),
        "CREATE TRIGGER {0} AFTER UPDATE ON {1} BEGIN {2} {3} END".format(
            q(pre + "_u"), t, old_k, new_k),
        "CREATE TRIGGER {0} AFTER DELETE ON {1} BEGIN {2} END".format(q(pre + "_d"), t, old_k),
    ]
    if d["mode"] in ("keyed", "surrogate"):
        # The row as it was before the job first touched it, so the merge can
        # tell the job's own change of a row from another writer's row
        # (surrogate ids), and which columns the job really changed (keyed and
        # surrogate: 23 December 2026, see _merged_rows).
        oldt = "{0}_old".format(pre)
        cols = d["cols"]
        first = note(oldt, cols, "OLD.{0}", key)
        out += [
            "CREATE TABLE {0} ({1}, PRIMARY KEY ({2}))".format(
                q(oldt), ", ".join(q(c) for c in cols), kc),
            "CREATE TRIGGER {0} BEFORE UPDATE ON {1} BEGIN {2} END".format(
                q(pre + "_bu"), t, first),
            "CREATE TRIGGER {0} BEFORE DELETE ON {1} BEGIN {2} END".format(
                q(pre + "_bd"), t, first),
        ]
    return out


def captured(conn):
    """{name: (n, mode, key)} of the tables under capture at begin."""
    return {name: (n, mode, json.loads(key)) for n, name, mode, key in
            conn.execute("SELECT n, name, mode, key FROM _delta_tables")}


def _triggers_intact(conn, n, mode):
    if mode == "dictionary":
        return True
    have = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='trigger' AND name IN (?,?,?)",
        ("{0}_{1}_i".format(PREFIX, n), "{0}_{1}_u".format(PREFIX, n),
         "{0}_{1}_d".format(PREFIX, n)))}
    return len(have) == 3


# --- export: the net change, to a staging file ---------------------------------

def export(conn, path, job=""):
    """Write what the job changed since begin() to a new staging file at
    `path`. Returns a summary {tables, rows, deletes}. The copy is left as it
    is (its capture tables included)."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='_delta_meta'").fetchone():
        raise ValueError("no change capture on this store (store_delta.begin was not run)")
    if os.path.exists(path):
        raise ValueError("staging file exists already: " + path)
    meta = dict(conn.execute("SELECT k, v FROM _delta_meta"))
    tmp = path + ".part"
    if os.path.exists(tmp):
        os.remove(tmp)
    conn.commit()
    conn.execute("ATTACH DATABASE ? AS st", (tmp,))
    summary = {"tables": 0, "rows": 0, "deletes": 0}
    try:
        conn.execute("CREATE TABLE st._stage_meta (k TEXT PRIMARY KEY, v TEXT)")
        conn.execute("CREATE TABLE st._stage_tables (n INTEGER PRIMARY KEY, name TEXT, mode TEXT, "
                     "cols TEXT, key TEXT, uniq TEXT, ddl TEXT, extra TEXT)")
        conn.execute("CREATE TABLE st._stage_ddl (seq INTEGER PRIMARY KEY, type TEXT, name TEXT, "
                     "tbl TEXT, sql TEXT)")
        conn.execute("CREATE TABLE st._stage_drop (name TEXT)")
        stage_id = "{0}-{1}".format(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S"),
                                    uuid.uuid4().hex[:12])
        conn.executemany("INSERT INTO st._stage_meta VALUES (?,?)", [
            ("id", stage_id), ("version", str(VERSION)), ("job", job),
            ("base", meta.get("base", "")), ("begun", meta.get("begun", "")),
            ("exported", _now())])
        cap = captured(conn)
        now = tables(conn)
        views = {n for (n,) in conn.execute("SELECT name FROM sqlite_master WHERE type='view'")}
        seq = 0
        # Tables under capture since begin.
        for name, (n, mode, key) in sorted(cap.items(), key=lambda kv: kv[1][0]):
            if name not in now:
                conn.execute("INSERT INTO st._stage_drop VALUES (?)", (name,))
                continue
            if mode == "dictionary":
                continue
            if not _triggers_intact(conn, n, mode):
                seq += 1
                summary["rows"] += _stage_whole(conn, seq, name, "rebuilt", now[name], views)
                summary["tables"] += 1
                continue
            got = _stage_captured(conn, seq + 1, name, n, mode, key, views)
            if got:
                seq += 1
                summary["tables"] += 1
                summary["rows"] += got[0]
                summary["deletes"] += got[1]
        # Tables the job created.
        for name in sorted(set(now) - set(cap)):
            d = describe(conn, name, views=views)
            if d["mode"] in ("dictionary", "interned"):
                # A vote table turned into numbers by the job (src/vote_intern.py
                # migrate): its numbers mean nothing in another store.
                raise Conflict("{0}: the job converted a vote table to numbers; run that "
                               "under the lock".format(name))
            seq += 1
            summary["rows"] += _stage_whole(conn, seq, name, "new", now[name], views)
            summary["tables"] += 1
        # Indexes, views and triggers the job created.
        before = set(json.loads(meta.get("objects", "[]")))
        rebuilt = {r[0] for r in conn.execute("SELECT name FROM st._stage_tables WHERE mode IN "
                                              "('rebuilt','new')")}
        for (typ, name), (tbl, sql) in sorted(objects(conn).items()):
            if "{0}:{1}".format(typ, name) in before and tbl not in rebuilt:
                continue
            conn.execute("INSERT INTO st._stage_ddl (type, name, tbl, sql) VALUES (?,?,?,?)",
                         (typ, name, tbl, sql))
        conn.commit()
    finally:
        conn.execute("DETACH DATABASE st")
    os.replace(tmp, path)
    return summary


def _stage_table_row(conn, n, name, mode, cols, key, uniq, ddl, extra=None):
    conn.execute("INSERT INTO st._stage_tables VALUES (?,?,?,?,?,?,?,?)",
                 (n, name, mode, json.dumps(cols), json.dumps(key), json.dumps(uniq), ddl,
                  json.dumps(extra or {})))


def _stage_whole(conn, n, name, mode, ddl, views):
    d = describe(conn, name, views=views)
    cols = d["cols"]
    _stage_table_row(conn, n, name, mode, cols, d["key"], d["unique"], ddl,
                     {"kind": d["mode"]})
    conn.execute("CREATE TABLE st.{0} AS SELECT {1} FROM main.{2}".format(
        q("up_{0}".format(n)), ", ".join(q(c) for c in cols), q(name)))
    return conn.execute("SELECT count(*) FROM st.{0}".format(q("up_{0}".format(n)))).fetchone()[0]


def _match(left, right, cols):
    return " AND ".join("{0}.{2} IS {1}.{2}".format(left, right, q(c)) for c in cols)


def _stage_captured(conn, n, name, cap_n, mode, key, views):
    """Stage one captured table's net change. Returns (rows, deletes) or None
    when the job did not touch it."""
    d = describe(conn, name, views=views)
    cols = d["cols"]
    t = q(name)
    up, de = q("up_{0}".format(n)), q("del_{0}".format(n))
    if mode == "nokey":
        touched = conn.execute("SELECT count(*) FROM _delta_log WHERE n=?", (cap_n,)).fetchone()[0]
        if not touched:
            return None
        oldt = q("{0}_{1}_old".format(PREFIX, cap_n))
        _stage_table_row(conn, n, name, "nokey", cols, [], [], None)
        # Per rowid, its FIRST event says whether the row was there before the
        # job (an update or delete) or is the job's own (an insert).
        first = ("SELECT rid, min(seq) AS seq FROM _delta_log WHERE n={0} GROUP BY rid"
                 .format(int(cap_n)))
        conn.execute(
            "CREATE TABLE st.{0} AS SELECT {1} FROM main.{2} m WHERE m.rowid IN "
            "(SELECT rid FROM ({3}))".format(up, ", ".join("m." + q(c) for c in cols), t, first))
        conn.execute(
            "CREATE TABLE st.{0} AS SELECT {1} FROM ({2}) f JOIN _delta_log l ON l.seq = f.seq "
            "JOIN {3} o ON o.seq = f.seq WHERE l.op IN ('u','d')".format(
                de, ", ".join("o." + q(c) for c in cols), first, oldt))
    else:
        keyt = q("{0}_{1}_key".format(PREFIX, cap_n))
        if not conn.execute("SELECT 1 FROM {0} LIMIT 1".format(keyt)).fetchone():
            return None
        if mode == "interned":
            return _stage_interned(conn, n, name, d, keyt, up, de)
        _stage_table_row(conn, n, name, mode, cols, key, d["unique"], None)
        conn.execute(
            "CREATE TABLE st.{0} AS SELECT {1} FROM main.{2} m JOIN {3} k ON {4}".format(
                up, ", ".join("m." + q(c) for c in cols), t, keyt, _match("m", "k", key)))
        conn.execute(
            "CREATE TABLE st.{0} AS SELECT {1} FROM {2} k WHERE NOT EXISTS "
            "(SELECT 1 FROM main.{3} m WHERE {4})".format(
                de, ", ".join("k." + q(c) for c in key), keyt, t, _match("m", "k", key)))
        oldt = "{0}_{1}_old".format(PREFIX, cap_n)
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (oldt,)).fetchone():
            # A keyed table's old rows are there only when begin() ran with
            # this code (a job begun before 23 December 2026 has none).
            conn.execute("CREATE TABLE st.{0} AS SELECT * FROM {1}".format(
                q("old_{0}".format(n)), q(oldt)))
    rows = conn.execute("SELECT count(*) FROM st.{0}".format(up)).fetchone()[0]
    dels = conn.execute("SELECT count(*) FROM st.{0}".format(de)).fetchone()[0]
    return rows, dels


def _stage_interned(conn, n, name, d, keyt, up, de):
    """A vote table stored as numbers: its rows staged as TEXT, as its view
    reads them, so the latest store numbers them by its own dictionary."""
    spec = interned_specs()[d["view"]]
    keys = q(spec.keys)
    view_cols = [c for c, _i in spec.columns]

    def text(alias, c):
        if spec.interned(c):
            return "(SELECT k FROM {0} WHERE id = {1}.{2}) AS {2}".format(keys, alias, q(c))
        return "{0}.{1} AS {1}".format(alias, q(c))

    _stage_table_row(conn, n, d["view"], "interned", view_cols, list(spec.pk), [], None,
                     {"store": name})
    conn.execute("CREATE TABLE st.{0} AS SELECT {1} FROM main.{2} m JOIN {3} k ON {4}".format(
        up, ", ".join(text("m", c) for c in view_cols), q(name), keyt,
        _match("m", "k", spec.pk)))
    conn.execute("CREATE TABLE st.{0} AS SELECT {1} FROM {2} k WHERE NOT EXISTS "
                 "(SELECT 1 FROM main.{3} m WHERE {4})".format(
                     de, ", ".join(text("k", c) for c in spec.pk), keyt, q(name),
                     _match("m", "k", spec.pk)))
    rows = conn.execute("SELECT count(*) FROM st.{0}".format(up)).fetchone()[0]
    dels = conn.execute("SELECT count(*) FROM st.{0}".format(de)).fetchone()[0]
    return rows, dels


# --- apply: into the latest store ----------------------------------------------

def stage_info(path):
    conn = sqlite3.connect("file:{0}?mode=ro".format(path), uri=True)
    try:
        meta = dict(conn.execute("SELECT k, v FROM _stage_meta"))
        meta["tables"] = conn.execute("SELECT count(*) FROM _stage_tables").fetchone()[0]
        return meta
    finally:
        conn.close()


def applied(conn, stage_id):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name=?", (APPLIED,)).fetchone():
        return False
    return bool(conn.execute("SELECT 1 FROM {0} WHERE id=?".format(APPLIED),
                             (stage_id,)).fetchone())


def apply(conn, path, log=print):
    """Merge one staging file into this store, all or nothing. Returns a
    summary dict; {"skipped": True} when it was applied before. Raises
    Conflict (nothing changed) when a change cannot be placed safely."""
    info = stage_info(path)
    sid = info["id"]
    if applied(conn, sid):
        log("  {0}: applied before; skipped".format(sid))
        return {"skipped": True, "id": sid}
    conn.commit()
    conn.execute("ATTACH DATABASE ? AS st", (path,))
    summary = {"id": sid, "job": info.get("job", ""), "tables": 0, "rows": 0, "deletes": 0,
               "conflicts": 0, "names": touched(path, conn)}
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            _apply_all(conn, summary, log)
            conn.execute("CREATE TABLE IF NOT EXISTS {0} (id TEXT PRIMARY KEY, job TEXT, "
                         "applied TEXT, tables INTEGER, rows INTEGER, deletes INTEGER)"
                         .format(APPLIED))
            conn.execute("INSERT INTO {0} VALUES (?,?,?,?,?,?)".format(APPLIED), (
                sid, summary["job"],
                _now(),
                summary["tables"], summary["rows"], summary["deletes"]))
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.execute("DETACH DATABASE st")
    return summary


KEY_LOOKUP_MAX = 200000   # more changed keys than this: the whole table, as before
ROW_KEY = "cc"      # tools/store_shards.ROW_KEY: a shared table is split by country


def _countries(conn, n, name, mode, cols, key, hung, store):
    """The cc values of one staged table's changes, or None when they cannot be
    told. Only for a table whose key holds cc (a changed row cannot come from
    another country), or a keyless one with a cc column (16 December 2026: its
    staged rows and deletes are whole rows, so each carries its own cc; the
    member tables mi_* and ms_* made every weekly's save export 27 to 34 of
    48 shards), with nothing hung on it and no column this store lacks."""
    cols, key = json.loads(cols), json.loads(key)
    if store is None or name in hung:
        return None
    by_key = mode == "keyed" and ROW_KEY not in key and ROW_KEY in cols and key
    if not ((mode == "keyed" and ROW_KEY in key) or (mode == "nokey" and ROW_KEY in cols)
            or by_key):
        return None
    if not set(cols) <= {r[1] for r in store.execute("PRAGMA main.table_info({0})".format(q(name)))}:
        return None
    out = set()
    for t in ("up_{0}".format(n), "del_{0}".format(n)):
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(q(t)))}
        if ROW_KEY in have:
            out |= {r[0] for r in conn.execute("SELECT DISTINCT {0} FROM {1}".format(q(ROW_KEY), q(t)))}
    if by_key:
        # 20 December 2026: a table keyed on something else that has a cc
        # column (regional_agenda, keyed on its own 'key') made every daily
        # sweep's save export the shards of every country it spans. Its
        # changed rows' countries are their own cc and the cc the store holds
        # for the same keys now (a row may move country).
        keys = []
        for t in ("up_{0}".format(n), "del_{0}".format(n)):
            have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(q(t)))}
            if not set(key) <= have:
                return None
            keys += conn.execute("SELECT {0} FROM {1}".format(
                ", ".join(q(k) for k in key), q(t))).fetchall()
            if len(keys) > KEY_LOOKUP_MAX:
                return None
        if keys:
            was_open = store.in_transaction
            store.execute("CREATE TEMP TABLE IF NOT EXISTS _touch_keys_{0} ({1})".format(
                len(key), ", ".join("k{0}".format(i) for i in range(len(key)))))
            tmp = "temp._touch_keys_{0}".format(len(key))
            try:
                store.execute("DELETE FROM {0}".format(tmp))
                store.executemany("INSERT INTO {0} VALUES ({1})".format(
                    tmp, ", ".join("?" * len(key))), keys)
                on = " AND ".join("x.{0} = k.k{1}".format(q(c), i) for i, c in enumerate(key))
                out |= {r[0] for r in store.execute(
                    "SELECT DISTINCT x.{0} FROM main.{1} x JOIN {2} k ON {3}".format(
                        q(ROW_KEY), q(name), tmp, on))}
            finally:
                store.execute("DELETE FROM {0}".format(tmp))
                if not was_open and store.in_transaction:
                    store.commit()          # only the temp table was written
    return out


def touched(path, store=None):
    """Every table (or view) a staging file can write when merged: its
    tables, the tables its indexes, views and triggers hang on, and the
    ledger. A save publishes only the shards these live in
    (tools/store_shards.touched_shards; 14 November 2026).

    With `store` (the store it is about to be merged into), a table every
    country shares is named once a country changed, 'amendment_text#nl'
    (11 December 2026: the Netherlands' texts re-exported 21 countries'
    shards, some 4 GB, and history_backfill_progress made every backfill's
    save export 31)."""
    conn = sqlite3.connect(path)
    try:
        names = {r[0] for r in conn.execute("SELECT tbl FROM _stage_ddl") if r[0]}
        names |= {r[0] for r in conn.execute("SELECT name FROM _stage_ddl") if r[0]}
        hung = set(names)
        for row in conn.execute("SELECT n, name, mode, cols, key FROM _stage_tables").fetchall():
            ccs = _countries(conn, *row, hung, store)
            if ccs is None:
                names.add(row[1])
            else:
                names |= {"{0}#{1}".format(row[1], "" if c is None else c) for c in ccs}
    finally:
        conn.close()
    return sorted(names | {APPLIED})


def _apply_all(conn, summary, log):
    stage = conn.execute("SELECT n, name, mode, cols, key, uniq, ddl, extra FROM st._stage_tables "
                         "ORDER BY n").fetchall()
    have = tables(conn)
    views = {r[0] for r in conn.execute("SELECT name FROM main.sqlite_master WHERE type='view'")}
    # New and rebuilt tables first (their DDL), then every table's rows.
    for n, name, mode, cols, key, uniq, ddl, extra in stage:
        cols, key, uniq = json.loads(cols), json.loads(key), json.loads(uniq)
        up, de = "st." + q("up_{0}".format(n)), "st." + q("del_{0}".format(n))
        if mode == "rebuilt":
            if name in views:
                raise Conflict("{0}: rebuilt as a table by the job, a view here".format(name))
            if name in have and not _count(conn, up) and conn.execute(
                    "SELECT 1 FROM main.{0} LIMIT 1".format(q(name))).fetchone():
                # 18 December 2026: a migration re-created un_delegates in
                # lanes whose copy held none of its rows; every save then
                # emptied the published 71,333 and was refused at publish.
                # An empty rebuild never replaces rows here.
                log("  {0}: rebuilt empty by the job, kept here".format(name))
                continue
            if name in have:
                conn.execute("DROP TABLE main.{0}".format(q(name)))
            conn.execute(ddl)
            have[name] = ddl
            _insert(conn, name, cols, up, "")
            summary["tables"] += 1
            summary["rows"] += _count(conn, up)
            log("  {0}: rebuilt by the job, replaced whole ({1} rows)".format(name, _count(conn, up)))
            continue
        if mode == "new":
            if name in views:
                raise Conflict("{0}: a new table in the job's copy, a view here".format(name))
            if name not in have:
                conn.execute(ddl)
                have[name] = ddl
                _insert(conn, name, cols, up, "")
            elif not _count(conn, up):
                # Created empty by the job's code in its copy (an init_db
                # migration) and published meanwhile by its own job, perhaps
                # keyed differently (18 December 2026: un_delegates refused two
                # Australian saves): nothing of it to merge.
                continue
            else:
                _add_columns(conn, name, cols, n)
                kind = json.loads(extra or "{}").get("kind")
                if kind in ("keyed", "surrogate") and key:
                    if kind == "surrogate":
                        _surrogate_check(conn, name, key, uniq, up, None)
                    _upsert(conn, name, cols, key, up)
                else:
                    _insert(conn, name, cols, up, "OR IGNORE")
            summary["tables"] += 1
            summary["rows"] += _count(conn, up)
            continue
        if mode == "interned":
            target = name                         # the view (or a plain table, unconverted)
            if target not in views and target not in have:
                raise Conflict("{0}: interned vote table missing here".format(name))
            if _count(conn, de):
                conn.execute("DELETE FROM main.{0} WHERE ({1}) IN (SELECT {1} FROM {2})".format(
                    q(target), ", ".join(q(c) for c in key), de))
            _insert(conn, target, cols, up, "OR REPLACE")
        elif mode in ("keyed", "surrogate"):
            if name not in have:
                raise Conflict("{0}: changed by the job but missing here (dropped meanwhile?)"
                               .format(name))
            _add_columns(conn, name, cols, n)
            if mode == "surrogate":
                _surrogate_check(conn, name, key, uniq, up, "st." + q("old_{0}".format(n)))
            if _count(conn, de):
                conn.execute("DELETE FROM main.{0} WHERE ({1}) IN (SELECT {1} FROM {2})".format(
                    q(name), ", ".join(q(c) for c in key), de))
            _upsert(conn, name, cols, key, _merged_rows(conn, name, cols, key, n, up))
        elif mode == "nokey":
            if name not in have:
                raise Conflict("{0}: changed by the job but missing here".format(name))
            _add_columns(conn, name, cols, n)
            cl = ", ".join(q(c) for c in cols)
            for row in conn.execute("SELECT {0} FROM {1}".format(cl, de)).fetchall():
                conn.execute("DELETE FROM main.{0} WHERE rowid = (SELECT rowid FROM main.{0} "
                             "WHERE {1} LIMIT 1)".format(
                                 q(name), " AND ".join("{0} IS ?".format(q(c)) for c in cols)),
                             row)
            # A row both sides added, whole-row unique here (gaps, 11 December
            # 2026: two French runs of one day logged the same gap, and the
            # merge refused 911 amendment texts over it), is one row.
            same = any(set(k) == set(cols) for k in unique_keys(conn, name))
            _insert(conn, name, cols, up, "OR IGNORE" if same else "")
        summary["tables"] += 1
        summary["rows"] += _count(conn, up)
        summary["deletes"] += _count(conn, de) if mode != "rebuilt" else 0
    # Indexes, views and triggers the job created (or a rebuilt table's).
    existing = objects(conn)
    for typ, name, tbl, sql in conn.execute(
            "SELECT type, name, tbl, sql FROM st._stage_ddl ORDER BY seq").fetchall():
        if (typ, name) in existing:
            continue
        if typ != "view" and tbl not in tables(conn) and tbl not in views:
            continue
        conn.execute(sql)
    # A table the job dropped stays here: records are never deleted by a
    # merge (a vote table converted to numbers drops its old table, and that
    # conversion belongs under the lock, not in a merge).
    for (name,) in conn.execute("SELECT name FROM st._stage_drop").fetchall():
        if name in tables(conn):
            log("  {0}: dropped in the job's copy; kept here".format(name))


def _merged_rows(conn, name, cols, key, n, up):
    """The job's rows, with every column the job did not change taken from
    this store instead.

    23 December 2026: two El Salvador lanes began from the same store. The
    first saved 4,154 re-read sv_divisions totals; the second had rewritten
    the same rows (links and areas) from its older copy, and its merge put
    every old total back, row by row, with no conflict. A column whose final
    value in the job's copy IS its value when the job first touched the row
    was not the job's change, so the latest store's value stands. Rows the
    job inserted (no old row) and stages without old rows (begun with older
    code) merge whole, as before."""
    old = "st." + q("old_{0}".format(n))
    if not conn.execute("SELECT 1 FROM st.sqlite_master WHERE type='table' AND name=?",
                        ("old_{0}".format(n),)).fetchone():
        return up
    here = set(_target_cols(conn, name))
    had = {r[1] for r in conn.execute("PRAGMA st.table_info({0})".format(q("old_{0}".format(n))))}
    sets = [c for c in cols if c not in key and c in here and c in had]
    if not sets:
        return up
    tmp = "temp." + q("_merge_{0}".format(n))
    conn.execute("DROP TABLE IF EXISTS {0}".format(tmp))
    conn.execute("CREATE TABLE {0} AS SELECT * FROM {1}".format(tmp, up))
    conn.execute(
        "UPDATE {0} AS u SET {1} FROM {2} AS o, main.{3} AS m WHERE {4} AND {5}".format(
            tmp,
            ", ".join("{0} = CASE WHEN o.{0} IS u.{0} THEN m.{0} ELSE u.{0} END".format(q(c))
                      for c in sets),
            old, q(name), _match("o", "u", key), _match("m", "u", key)))
    return tmp


def _count(conn, ref):
    try:
        return conn.execute("SELECT count(*) FROM {0}".format(ref)).fetchone()[0]
    except sqlite3.OperationalError:
        return 0


def _insert(conn, name, cols, src, verb):
    here = set(_target_cols(conn, name))
    use = [c for c in cols if c in here]
    cl = ", ".join(q(c) for c in use)
    conn.execute("INSERT {0} INTO main.{1} ({2}) SELECT {2} FROM {3}".format(
        verb, q(name), cl, src))


def _target_cols(conn, name):
    try:
        return [r[1] for r in conn.execute("PRAGMA main.table_xinfo({0})".format(q(name)))
                if r[6] == 0]
    except sqlite3.OperationalError:                         # pragma: no cover
        return []


def _upsert(conn, name, cols, key, src):
    """The job's rows over the rows with the same key. An UPSERT keeps a
    column the latest store has and the job's copy does not (new code that
    ran meanwhile); a table with another UNIQUE key needs REPLACE."""
    here = _target_cols(conn, name)
    use = [c for c in cols if c in here]
    cl = ", ".join(q(c) for c in use)
    sets = [c for c in use if c not in key]
    if sets:
        action = "DO UPDATE SET " + ", ".join("{0}=excluded.{0}".format(q(c)) for c in sets)
    else:
        action = "DO NOTHING"
    try:
        conn.execute("INSERT INTO main.{0} ({1}) SELECT {1} FROM {2} WHERE true "
                     "ON CONFLICT ({3}) {4}".format(q(name), cl, src,
                                                    ", ".join(q(c) for c in key), action))
    except sqlite3.IntegrityError:
        conn.execute("INSERT OR REPLACE INTO main.{0} ({1}) SELECT {1} FROM {2}".format(
            q(name), cl, src))


def _add_columns(conn, name, cols, n):
    """Columns the job's copy has and this store lacks (the job's code added
    them), added with the copy's declaration."""
    here = set(_target_cols(conn, name))
    missing = [c for c in cols if c not in here]
    if not missing:
        return
    decl = {}
    try:
        for r in conn.execute("PRAGMA st.table_xinfo({0})".format(q("up_{0}".format(n)))):
            decl[r[1]] = r[2] or ""
    except sqlite3.OperationalError:                         # pragma: no cover
        pass
    for c in missing:
        conn.execute("ALTER TABLE main.{0} ADD COLUMN {1} {2}".format(q(name), q(c),
                                                                      decl.get(c, "")))


def _surrogate_check(conn, name, key, uniq, up, old):
    """Refuse a merge that would need renumbering: the job's row and a row
    here share a unique key under different ids, or share an id with
    different unique keys where the row here is not the one the job changed."""
    t = "main." + q(name)
    k = key[0]
    for cols in uniq:
        same = " AND ".join("t.{0} IS u.{0}".format(q(c)) for c in cols)
        bad = conn.execute("SELECT count(*) FROM {0} u JOIN {1} t ON {2} WHERE t.{3} IS NOT u.{3}"
                           .format(up, t, same, q(k))).fetchone()[0]
        if bad:
            raise Conflict("{0}: {1} row(s) whose {2} has another id here (renumbering needed)"
                           .format(name, bad, "/".join(cols)))
        diff = " OR ".join("t.{0} IS NOT u.{0}".format(q(c)) for c in cols)
        if old:
            was = " AND ".join("t.{0} IS o.{0}".format(q(c)) for c in cols)
            bad = conn.execute(
                "SELECT count(*) FROM {0} u JOIN {1} t ON t.{2} = u.{2} LEFT JOIN {3} o "
                "ON o.{2} = u.{2} WHERE ({4}) AND (o.{2} IS NULL OR NOT ({5}))".format(
                    up, t, q(k), old, diff, was)).fetchone()[0]
        else:
            bad = conn.execute("SELECT count(*) FROM {0} u JOIN {1} t ON t.{2} = u.{2} WHERE {3}"
                               .format(up, t, q(k), diff)).fetchone()[0]
        if bad:
            raise Conflict("{0}: {1} id(s) the job gave that another writer gave to other rows"
                           .format(name, bad))
