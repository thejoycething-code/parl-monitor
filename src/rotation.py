"""Fair turns for steps that read many sources under one time budget.

8 December 2026 (Chris, "solve all issues"): it_regions, be_regions and
pl_regions read their councils in a fixed order, so the ones at the end
(Marche, Trento and Tuscany; COCOF, COCOM and FWB; the Kujawsko-Pomorskie
register) were the ones the budget left out, week after week. Each source
read (or tried) is now recorded, and the next run starts with the one tried
least recently: a source skipped for time goes first next run.
src/regional_agenda.by_staleness does the same for the agenda step.
"""

from __future__ import annotations

SCHEMA = ("CREATE TABLE IF NOT EXISTS rotation_reads (feed TEXT NOT NULL, key TEXT NOT NULL, "
          "tried_on TEXT, PRIMARY KEY (feed, key))")


def order(conn, feed, keys):
    """`keys` with the least recently tried first, never-tried first of all,
    ties in the given order."""
    keys = list(keys)
    conn.execute(SCHEMA)
    last = dict(conn.execute("SELECT key, tried_on FROM rotation_reads WHERE feed=?",
                             (feed,)).fetchall())
    pos = {k: i for i, k in enumerate(keys)}
    return sorted(keys, key=lambda k: (last.get(str(k)) or "", pos[k]))


def tried(conn, feed, key, today):
    conn.execute(SCHEMA)
    conn.execute("INSERT INTO rotation_reads (feed, key, tried_on) VALUES (?,?,?) "
                 "ON CONFLICT(feed, key) DO UPDATE SET tried_on=excluded.tried_on",
                 (feed, str(key), today))
    conn.commit()
