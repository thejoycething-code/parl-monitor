"""Germany's own store module, for the tables written through the shared
court readers (22 December 2026). The Bundestag's tables (de_vorgaenge,
de_divisions, ...) are still declared in src/db.py, where they began; this
module holds only what src/courts.py shapes: de_rulings, the
Bundesverfassungsgericht's decisions (tools/country_courts.py de,
src/court_sources/de.py)."""

from __future__ import annotations

from src import courts as _courts

SCHEMA = list(_courts.schema("de"))

TABLES = ("de_rulings",)


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    # The German edition shows rows through degate.SHOWN_SQL and the German
    # judge (tools/de_triage.py) scores them, so the table carries the
    # judge's two columns from the start, as every other de_ table does.
    cols = {c[1] for c in conn.execute("PRAGMA table_info(de_rulings)")}
    for col, kind in (("triage_score", "INTEGER"), ("why_it_matters", "TEXT")):
        if col not in cols:
            conn.execute("ALTER TABLE de_rulings ADD COLUMN {0} {1}".format(col, kind))
    conn.commit()
    return conn
