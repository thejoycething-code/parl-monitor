#!/usr/bin/env python3
"""Delete the 8 wrong Sí rows of the Dominican Senate's acta 0123, vote 001
(8 July 2026), once, by Chris's decision (18 December 2026, decision card:
"Delete them"; "a one-off exception to the never-delete rule").

An earlier board reading stored 27 Sí; the vote's own board (data/do/
senate-boards/2026-07-08.json) shows 19, and so does the acta. The 8 senators
it does not show stay in the store only because store_board never deletes;
nothing reads them back, since that board file names only the 19.

The rows are written to data/do/removed/ first. Nothing is deleted unless all
8 are there exactly as stored (Sí from a board reading) and the vote's other
rows are the 19 of its board; run again, it finds none and changes nothing.

    python3 tools/do_senate_drop_rows.py [--db PATH] [--dry-run]
"""

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

KEY = "sen/2026-07-08/123/001"
LABEL = "Sí (tablero de votación)"
MEMBERS = ("sen/bernardo-aleman-rodrigues", "sen/carlos-manuel-gomes-urena",
           "sen/cristobal-venerado-antonio-castillo-liriano", "sen/eduard-alexis-espiritusanto-castillo",
           "sen/felix-ramon-bautista-rosario", "sen/julito-fulcar-encarnacion",
           "sen/manuel-maria-rodrigues-ortega", "sen/rafael-baron-duluc-rijo")
KEEP = 19
SAVED = os.path.join(ROOT, "data", "do", "removed", "2026-12-18-sen-2026-07-08-123-001.json")


def drop(conn, saved=SAVED, dry_run=False, log=print):
    """Returns the rows deleted (0 when there is nothing to do or the store
    is not as expected)."""
    rows = conn.execute("SELECT division_key, member_key, name, party, position, label FROM do_votes "
                        "WHERE division_key=? AND member_key IN (%s)" % ",".join("?" * len(MEMBERS)),
                        (KEY,) + MEMBERS).fetchall()
    if not rows:
        log("do-senate-drop-rows: none of the 8 rows is in the store; nothing to do")
        return 0
    others = conn.execute("SELECT COUNT(*) FROM do_votes WHERE division_key=? AND member_key NOT IN (%s)"
                          % ",".join("?" * len(MEMBERS)), (KEY,) + MEMBERS).fetchone()[0]
    if len(rows) != len(MEMBERS) or any(r[4] != "SI" or r[5] != LABEL for r in rows) or others != KEEP:
        log("do-senate-drop-rows: the store is not as expected (%d of the 8 rows, %d others); nothing "
            "deleted" % (len(rows), others))
        return 0
    if dry_run:
        log("do-senate-drop-rows: would delete %d rows" % len(rows))
        return 0
    os.makedirs(os.path.dirname(saved), exist_ok=True)
    with open(saved, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"deleted": "2026-12-18", "why": "Chris's decision card, 18 December 2026: the "
                             "8 Sí rows the vote's own board does not show", "division_key": KEY,
                             "rows": [dict(zip(("division_key", "member_key", "name", "party", "position",
                                                "label"), r)) for r in rows]},
                            ensure_ascii=False, indent=1) + "\n")
    conn.execute("DELETE FROM do_votes WHERE division_key=? AND member_key IN (%s)" % ",".join("?" * len(MEMBERS)),
                 (KEY,) + MEMBERS)
    conn.execute("UPDATE do_divisions SET positions=? WHERE division_key=?", (KEEP, KEY))
    conn.commit()
    log("do-senate-drop-rows: deleted %d rows of %s (saved to %s); %d remain" % (
        len(rows), KEY, os.path.relpath(saved, ROOT), KEEP))
    return len(rows)


def main(argv=None):
    from src import db
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    drop(conn, dry_run=args.dry_run)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
