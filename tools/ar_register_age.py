#!/usr/bin/env python3
"""Is the Diputados register stale? (13 November 2026, jobs/ar-weekly.sh.)

Exits 0 when the newest stored Diputados expediente (ar_bills, chamber
'diputados', by its Trámite Parlamentario date `published`) is older than
--stale-days, or none is stored: the AR weekly then asks GitHub for its half
(one more datos.hcdn.gob.ar turn, from GitHub's address). Exits 1 when the
register is fresh, and 2 when the store cannot be read (the weekly then asks
nothing extra). Offline: reads the store only.

    python3 tools/ar_register_age.py --stale-days 14 && echo stale
"""

from __future__ import annotations

import argparse
import datetime
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def newest(conn):
    row = conn.execute("SELECT MAX(published) FROM ar_bills WHERE chamber='diputados'").fetchone()
    return row[0] if row else None


def stale(conn, today, days):
    """(is it stale, the newest date or None)."""
    last = newest(conn)
    if not last:
        return True, None
    age = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(last[:10])).days
    return age > days, last


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--stale-days", type=int, default=14)
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    args = ap.parse_args(argv)
    if not os.path.exists(args.db):
        print("ar-register-age: no store at {0}; nothing asked".format(args.db))
        return 2
    try:
        conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
        is_stale, last = stale(conn, args.today, args.stale_days)
        conn.close()
    except (sqlite3.Error, ValueError) as exc:
        print("ar-register-age: the store could not be read ({0}); nothing asked".format(exc))
        return 2
    print("ar-register-age: newest Diputados expediente stored {0}; {1}".format(
        last or "none", "stale (over {0} days)".format(args.stale_days) if is_stale else "fresh"))
    return 0 if is_stale else 1


if __name__ == "__main__":
    sys.exit(main())
