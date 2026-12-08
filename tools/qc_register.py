"""Checks Quebec's untrusted divisions against the Assembly's own vote register (src/ingest/qc_register.py).

    python3 tools/qc_register.py --untrusted          # every positions_ok = 0 division from the 42nd on
    python3 tools/qc_register.py --division qc-42-1-2021-03-11-820
    python3 tools/qc_register.py --apply              # the register's priority, again, over every stored check

Stores the register's record beside the PV annex's (prov_register_votes, prov_register_checks) and prints each
verdict. The register outranks the annex (Chris, 8 December 2026): a complete register record makes the division
trusted, and where the annex differs prov_votes takes the register's positions, the annex's kept in
prov_annex_votes (src/ingest/qc_register.apply). Run on the Mini: jobs/prov-backfill.sh ONE_OFF=qc-register.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.ingest import qc_register as qr  # noqa: E402


def _get(url):
    import urllib.request
    from src.es_video import user_agent
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": user_agent()}), timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def untrusted(conn):
    return [r[0] for r in conn.execute(
        "SELECT division_key FROM prov_divisions WHERE prov = 'qc' AND positions_ok = 0 AND legislature >= ? "
        "ORDER BY date, division_key", (qr.FIRST_LEGISLATURE,))]


def apply_stored(conn):
    """The register's priority over every stored check -> {outcome: count}."""
    if not qr.has_checks(conn):
        return {}
    counts = {}
    for (key,) in conn.execute("SELECT division_key FROM prov_register_checks ORDER BY division_key").fetchall():
        got = qr.apply(conn, key)
        if got:
            counts[got] = counts.get(got, 0) + 1
    conn.commit()
    return counts


def main(argv=None, get=_get, sleep=time.sleep):
    ap = argparse.ArgumentParser()
    ap.add_argument("--untrusted", action="store_true")
    ap.add_argument("--division", action="append", default=[])
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    a = ap.parse_args(argv)
    conn = sqlite3.connect(a.db)
    if a.apply:
        print("applied the register's priority: %s" % (apply_stored(conn) or "no stored checks"))
    keys = (untrusted(conn) if a.untrusted else []) + a.division
    if not keys and a.apply:
        return 0
    if not keys:
        print("nothing to check")
        return 0
    missing = 0
    for n, key in enumerate(keys):
        if n:
            sleep(3.0)
        got = qr.check(conn, key, get)
        if got is None:
            missing += 1
            print("%s: no register page" % key)
            continue
        (listed_ok, printed_ok, annex_ok, note), url = got
        print("%s: listed %s, PV totals %s, PV annex %s: %s (%s)" % (
            key, "ok" if listed_ok else "short", "agree" if printed_ok else "differ",
            "agrees" if annex_ok else "differs", note, url))
    print("%d checked, %d without a register page" % (len(keys) - missing, missing))
    return 3 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
