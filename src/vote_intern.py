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
    """One vote table: its name, its columns in order (name, interned) or
    (name, False, declared type) for a column kept as it is, its primary
    key columns and its secondary indexes {name: [columns]}."""

    def __init__(self, table, columns, pk, indexes=None, keys=None):
        self.table = table
        self.columns = [(c[0], bool(c[1])) for c in columns]
        self.types = {c[0]: (c[2] if len(c) > 2 else "") for c in columns}
        self.pk = list(pk)
        self.indexes = dict(indexes or {})
        self.keys = keys or table.split("_", 1)[0] + "_vote_keys"
        self.store = table + "_n"

    def interned(self, col):
        return dict(self.columns)[col]


def _cols(*names, keep=()):
    """Columns in order, every one interned except those in `keep`
    ({name: declared type}), which are stored as they are."""
    keep = dict(keep)
    return [(n, False, keep[n]) if n in keep else (n, True) for n in names]


def _spec(table, columns, pk, indexes):
    return Spec(table, columns, pk, indexes)  # keys: "<cc>_vote_keys"


# Italy first (12 November 2026); the other countries the same day (Chris,
# "Do 1, 2, 4 and 5"). Measured on the 11 November store: 1,137 MB of vote
# tables and member indexes to 471 MB. Column order is the store's own.
# prov_votes is not here: its writers UPDATE rows in place (src/prov_store.py).
IT_VOTES = _spec("it_votes", _cols("division_key", "member_key", "position", "grp"),
                 ["division_key", "member_key"], {"it_votes_member": ["member_key"]})
BR_VOTES = _spec("br_votes", _cols("division_key", "member_key", "position", "party", "uf"),
                 ["division_key", "member_key"], {"br_votes_member": ["member_key"]})
PL_VOTES = _spec("pl_votes", _cols("division_key", "mp_key", "position", "club", "list_votes"),
                 ["division_key", "mp_key"], {"pl_votes_member": ["mp_key"]})
FR_VOTES = _spec("fr_votes", _cols("division_key", "acteur_ref", "position", "group_ref",
                                   "by_delegation", "cause", "intended",
                                   keep={"by_delegation": "INTEGER"}),
                 ["division_key", "acteur_ref"], {"fr_votes_member": ["acteur_ref"]})
BE_VOTES = _spec("be_votes", _cols("division_key", "member_name", "member_key", "position",
                                   "group_seen"),
                 ["division_key", "member_name"], {"be_votes_member": ["member_key"]})
AU_VOTES = _spec("au_votes", _cols("division_key", "person_id", "office_id", "position", "party",
                                   "electorate"),
                 ["division_key", "person_id"], {"au_votes_member": ["person_id"]})
ES_VOTES = _spec("es_votes", _cols("division_key", "name", "grupo", "position", "seat"),
                 ["division_key", "name"], {"es_votes_member": ["name"]})
CH_VOTES = _spec("ch_votes", _cols("division_key", "person_number", "position", "parl_group",
                                   "canton", keep={"person_number": "INTEGER"}),
                 ["division_key", "person_number"], {"ch_votes_member": ["person_number"]})
GT_VOTES = _spec("gt_votes", _cols("division_key", "name", "name_key", "estado", "position"),
                 ["division_key", "name"], {"gt_votes_member": ["name_key"]})
US_VOTES = _spec("us_votes", _cols("division_key", "bioguide", "position", "party", "state"),
                 ["division_key", "bioguide"], {"us_votes_member": ["bioguide"]})
CL_VOTES = _spec("cl_votes", _cols("division_key", "member_key", "position", "party"),
                 ["division_key", "member_key"], {"cl_votes_member": ["member_key"]})
NL_VOTES = _spec("nl_votes", _cols("stemming_id", "besluit_id", "kind", "fractie", "fractie_id",
                                   "persoon_id", "actor", "position", "zetels", "vergissing",
                                   keep={"stemming_id": "TEXT", "zetels": "INTEGER",
                                         "vergissing": "INTEGER"}),
                 ["stemming_id"], {"nl_votes_besluit": ["besluit_id"],
                                   "nl_votes_persoon": ["persoon_id"]})
EU_VOTES = _spec("eu_votes", _cols("vote_id", "person_id", "position"),
                 ["vote_id", "person_id"], {})
SP_VOTES = _spec("sp_votes", _cols("division_key", "person_id", "vote", "party", "shares_party"),
                 ["division_key", "person_id"], {})

SPECS = {s.table: s for s in (IT_VOTES, BR_VOTES, PL_VOTES, FR_VOTES, BE_VOTES, AU_VOTES,
                              ES_VOTES, CH_VOTES, GT_VOTES, US_VOTES, CL_VOTES, NL_VOTES,
                              EU_VOTES, SP_VOTES)}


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
    # An interned column holds dictionary ids; any other column keeps its
    # own declared type (none if the spec gives none), so a value is stored
    # exactly as the old table stored it.
    cols = ",\n    ".join("{0}{1}{2}".format(
        q(c), " INTEGER" if i else (" " + spec.types[c] if spec.types[c] else ""),
        " NOT NULL" if c in spec.pk else "") for c, i in spec.columns)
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
    # An UPDATE through the view (tools/be_rollcalls.py resolves member keys
    # in place) updates the number row found by the OLD key; the outer
    # statement's OR IGNORE / OR REPLACE carries over to it.
    sets = ", ".join("{0} = {1}".format(q(c), _id(spec, "NEW." + q(c)) if i else "NEW." + q(c))
                     for c, i in spec.columns)
    upd = ("CREATE TRIGGER {0} INSTEAD OF UPDATE ON {1} BEGIN\n"
           "  INSERT INTO {2} (k) SELECT DISTINCT x FROM ({3}) "
           "WHERE x IS NOT NULL AND x NOT IN (SELECT k FROM {2});\n"
           "  UPDATE {4} SET {5} WHERE {6};\nEND").format(
               q(spec.table + "_upd"), q(spec.table), q(spec.keys), new_keys, q(spec.store),
               sets, where)
    return [ins, dele, upd]


_CREATE = re.compile(r'CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+"?(\w+)"?', re.I)
_INDEX_ON = re.compile(r'\s*CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?'
                       r'"?\w+"?\s+ON\s+"?(\w+)"?', re.I)


def ensure_for(conn, sql):
    """Create in the interned form each SPECS table that the schema text
    `sql` creates and the store does not have yet. Its own CREATE TABLE IF
    NOT EXISTS is then a no-op (a view of that name exists)."""
    for name in sorted(set(_CREATE.findall(sql))):
        if name in SPECS:
            ensure(conn, SPECS[name])


def run_schema(conn, stmts):
    """Run a store module's schema statements (src/<cc>_store.py SCHEMA)
    with its vote table interned on a new store. A CREATE INDEX on an
    interned view is skipped: the spec builds the same index on the number
    table, and a view cannot be indexed. An old-form table is untouched."""
    stmts = list(stmts)
    ensure_for(conn, "\n".join(stmts))
    for stmt in stmts:
        m = _INDEX_ON.match(stmt)
        if m and m.group(1) in SPECS and kind(conn, m.group(1)) == "view":
            continue
        conn.execute(stmt)


def ensure(conn, spec):
    """Create the interned form unless the table is already there in either form."""
    if kind(conn, spec.table) is not None:
        if is_interned(conn, spec) and not conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='trigger' AND name=?",
                (spec.table + "_upd",)).fetchone():
            conn.execute(_trigger_sql(spec)[2])   # stores interned before UPDATE support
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
