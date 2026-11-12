"""Vote tables stored as numbers, read as text (12 November 2026, Chris's
efficiency list, item 5: "Build 5").

A roll-call table repeats the same few strings millions of times: Italy's
it_votes held 3.9 million rows of 'camera-vs19_013_001', 'C:207', 'aye',
'M5S' (279 MB, plus 113 MB for its member index). Stored as integers that
point into one dictionary of the country's strings, the same rows take 91 MB
(measured on the 11 November store; 37 MB to 28 MB compressed).

NO READER CHANGES. The table's old name becomes a VIEW with the old columns
in the old order, joined back to text, so every SELECT reads exactly what it
read before. Writers keep working too: INSTEAD OF triggers turn an INSERT
(also INSERT OR REPLACE / OR IGNORE, whose conflict rule applies to the row)
and a DELETE on the view into the same change on the number table. An
UPDATE on the view fails loudly (no writer updates a vote row in place).

    <table>_n      the numbers, same primary key and secondary indexes
    <cc>_vote_keys (id INTEGER PRIMARY KEY, k TEXT UNIQUE): every string once
    <table>        the view; triggers <table>_ins, <table>_del

The dictionary only grows, and an id never changes once given, so a number
means the same string in every copy of the store.

    ensure(conn, spec)    a new store: create the form above (an old-form
                          table is left exactly as it is)
    migrate(conn, spec)   an old-form table -> this form, in one transaction,
                          checked row for row (tools/votes_intern.py)
"""

from __future__ import annotations

import hashlib
import re


class Spec:
    """One vote table: its name, its columns in order (name, interned),
    its primary key columns and its secondary indexes {name: [columns]}."""

    def __init__(self, table, columns, pk, indexes=None, keys=None):
        self.table = table
        self.columns = list(columns)
        self.pk = list(pk)
        self.indexes = dict(indexes or {})
        self.keys = keys or table.split("_", 1)[0] + "_vote_keys"
        self.store = table + "_n"

    def interned(self, col):
        return dict(self.columns)[col]


# Italy first; the other countries follow once it has run clean.
IT_VOTES = Spec("it_votes", [("division_key", True), ("member_key", True),
                             ("position", True), ("grp", True)],
                pk=["division_key", "member_key"],
                indexes={"it_votes_member": ["member_key"]})

SPECS = {s.table: s for s in (IT_VOTES,)}


def q(name):
    return '"' + str(name).replace('"', '""') + '"'


def kind(conn, name):
    """'table', 'view' or None."""
    row = conn.execute("SELECT type FROM sqlite_master WHERE name=? AND type IN ('table', 'view')",
                       (name,)).fetchone()
    return row[0] if row else None


def is_interned(conn, spec):
    return kind(conn, spec.table) == "view" and kind(conn, spec.store) == "table"


def _ddl(spec):
    # An interned column holds dictionary ids; any other column keeps no
    # declared type, so every value is stored exactly as given (an INTEGER
    # affinity would turn a numeric-looking string into a number).
    cols = ",\n    ".join("{0}{1}{2}".format(q(c), " INTEGER" if i else "",
                                           " NOT NULL" if c in spec.pk else "")
                          for c, i in spec.columns)
    out = [
        "CREATE TABLE IF NOT EXISTS {0} (id INTEGER PRIMARY KEY, k TEXT NOT NULL UNIQUE)".format(
            q(spec.keys)),
        "CREATE TABLE {0} (\n    {1},\n    PRIMARY KEY ({2})\n) WITHOUT ROWID".format(
            q(spec.store), cols, ", ".join(q(c) for c in spec.pk)),
    ]
    for name, cols in sorted(spec.indexes.items()):
        out.append("CREATE INDEX {0} ON {1} ({2})".format(
            q(name), q(spec.store), ", ".join(q(c) for c in cols)))
    return out


def _view_sql(spec):
    sel, joins = [], []
    for i, (c, interned) in enumerate(spec.columns):
        if not interned:
            sel.append("v.{0} AS {0}".format(q(c)))
            continue
        alias = "k{0}".format(i)
        sel.append("{0}.k AS {1}".format(alias, q(c)))
        joins.append("{0} {1} {2} ON {2}.id = v.{3}".format(
            "JOIN" if c in spec.pk else "LEFT JOIN", q(spec.keys), alias, q(c)))
    return "CREATE VIEW {0} AS SELECT {1} FROM {2} v {3}".format(
        q(spec.table), ", ".join(sel), q(spec.store), " ".join(joins))


def _id(spec, ref):
    return "(SELECT id FROM {0} WHERE k = {1})".format(q(spec.keys), ref)


def _trigger_sql(spec):
    interned = [c for c, i in spec.columns if i]
    # A plain INSERT with NOT IN, never INSERT OR IGNORE: the outer statement's
    # conflict rule (an INSERT OR REPLACE on the view) would apply to it, and
    # REPLACE on the dictionary renumbers a string -- every row pointing at
    # the old number would lose it (found in the 12 November prototype).
    new_keys = " UNION ALL ".join("SELECT NEW.{0} AS x".format(q(c)) for c in interned)
    values = ", ".join(_id(spec, "NEW." + q(c)) if i else "NEW." + q(c) for c, i in spec.columns)
    ins = ("CREATE TRIGGER {0} INSTEAD OF INSERT ON {1} BEGIN\n"
           "  INSERT INTO {2} (k) SELECT DISTINCT x FROM ({3}) "
           "WHERE x IS NOT NULL AND x NOT IN (SELECT k FROM {2});\n"
           "  INSERT INTO {4} ({5}) VALUES ({6});\nEND").format(
               q(spec.table + "_ins"), q(spec.table), q(spec.keys), new_keys, q(spec.store),
               ", ".join(q(c) for c, _i in spec.columns), values)
    where = " AND ".join("{0} = {1}".format(
        q(c), _id(spec, "OLD." + q(c)) if spec.interned(c) else "OLD." + q(c)) for c in spec.pk)
    dele = ("CREATE TRIGGER {0} INSTEAD OF DELETE ON {1} BEGIN\n"
            "  DELETE FROM {2} WHERE {3};\nEND").format(
                q(spec.table + "_del"), q(spec.table), q(spec.store), where)
    return [ins, dele]


def ensure(conn, spec):
    """Create the interned form unless the table is already there in either form."""
    if kind(conn, spec.table) is not None:
        return False
    for stmt in _ddl(spec) + [_view_sql(spec)] + _trigger_sql(spec):
        conn.execute(stmt)
    return True


def _digest(rows):
    h = hashlib.sha256()
    n = 0
    for row in rows:
        h.update(repr(tuple(row)).encode("utf-8", "surrogatepass"))
        n += 1
    return n, h.hexdigest()


def migrate(conn, spec, log=print):
    """An old-form table -> the interned form, in ONE transaction: copy,
    check every row (count and a sha256 over the rows in key order, read
    back through the view), then drop the old table. A failure rolls the
    whole table back as it was. Returns (rows, done)."""
    if is_interned(conn, spec):
        log("  {0}: already interned".format(spec.table))
        return 0, False
    if kind(conn, spec.table) != "table":
        log("  {0}: no such table; nothing to do".format(spec.table))
        return 0, False
    have = [r[1] for r in conn.execute("PRAGMA table_info({0})".format(q(spec.table)))]
    want = [c for c, _i in spec.columns]
    if have != want:
        raise ValueError("{0} has columns {1}, the spec says {2}".format(spec.table, have, want))
    order = ", ".join(q(c) for c in spec.pk)
    cols = ", ".join(q(c) for c in want)
    old_sql = "SELECT {0} FROM {1} ORDER BY {2}".format(cols, "{0}", order)
    in_tx = conn.in_transaction
    if not in_tx:
        conn.execute("BEGIN IMMEDIATE")
    try:
        before = _digest(conn.execute(old_sql.format(q(spec.table))))
        old = spec.table + "__old"
        conn.execute("ALTER TABLE {0} RENAME TO {1}".format(q(spec.table), q(old)))
        for name in spec.indexes:
            conn.execute("DROP INDEX IF EXISTS {0}".format(q(name)))
        for stmt in _ddl(spec):
            conn.execute(stmt)
        interned = [c for c, i in spec.columns if i]
        conn.execute("INSERT INTO {0} (k) SELECT x FROM ({1}) WHERE x IS NOT NULL "
                     "AND x NOT IN (SELECT k FROM {0}) GROUP BY x ORDER BY MIN(o)".format(
                         q(spec.keys), " UNION ALL ".join(
                             "SELECT {0} AS x, {1} AS o FROM {2}".format(q(c), n, q(old))
                             for n, c in enumerate(interned))))
        sel = ", ".join(_id(spec, "o." + q(c)) if i else "o." + q(c) for c, i in spec.columns)
        conn.execute("INSERT INTO {0} ({1}) SELECT {2} FROM {3} o".format(
            q(spec.store), cols, sel, q(old)))
        conn.execute(_view_sql(spec))
        for stmt in _trigger_sql(spec):
            conn.execute(stmt)
        after = _digest(conn.execute(old_sql.format(q(spec.table))))
        if after != before:
            raise ValueError("{0}: the interned rows differ ({1} rows {2} before, {3} {4} after)"
                             .format(spec.table, before[0], before[1][:12], after[0], after[1][:12]))
        conn.execute("DROP TABLE {0}".format(q(old)))
        if not in_tx:
            conn.execute("COMMIT")
    except Exception:
        if not in_tx:
            conn.execute("ROLLBACK")
        raise
    log("  {0}: {1:,} rows interned and checked".format(spec.table, before[0]))
    return before[0], True


_NAME = re.compile(r"^[a-z]{2}_vote_keys$")


def is_keys_table(name):
    return bool(_NAME.match(name or ""))
