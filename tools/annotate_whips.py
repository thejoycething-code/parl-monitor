"""Capture Lords isWhipped flags into the division_whip table.

    python3 tools/annotate_whips.py                   # offline: the raw archive only
    python3 tools/annotate_whips.py --fetch-missing   # first fetch ledgered Lords
                                                      # divisions with no payload

The Lords votes API states explicitly whether each division was whipped;
the Commons API does not (Commons free votes are covered by the
conscience-convention list in config/stance_overrides.yaml). Reads the
archived detail payloads in data/raw. With --fetch-missing it first fetches,
through src/http.py (archived to data/raw before parsing), the detail of each
Lords division in the ledger that has neither a flag nor an archived payload;
nothing else is refetched. Idempotent.
"""

from __future__ import annotations

import argparse
import glob
import gzip
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, stance

LEDGER_REF = re.compile(r"^div:l(\d+):")


def archived_payloads(raw_dir):
    """Every archived Lords division detail payload, oldest folder first."""
    for path in sorted(glob.glob(os.path.join(raw_dir, "*", "division_ldetail-*.json.gz"))):
        with gzip.open(path, "rb") as handle:
            yield json.loads(handle.read().decode("utf-8"))


def archived_ids(raw_dir):
    ids = set()
    for path in glob.glob(os.path.join(raw_dir, "*", "division_ldetail-*.json.gz")):
        m = re.search(r"division_ldetail-(\d+)\.json\.gz$", path)
        if m:
            ids.add(int(m.group(1)))
    return ids


def missing_ids(conn, raw_dir):
    """Ledgered Lords divisions with no whip flag and no archived payload."""
    flagged = {r[0] for r in conn.execute("SELECT ref_base FROM division_whip")}
    have = archived_ids(raw_dir)
    out = set()
    for (ref,) in conn.execute(
            "SELECT DISTINCT ref FROM mp_events WHERE kind = 'vote' AND ref LIKE 'div:l%'"):
        m = LEDGER_REF.match(ref)
        if not m:
            continue
        div_id = int(m.group(1))
        if "div:l{0}".format(div_id) not in flagged and div_id not in have:
            out.add(div_id)
    return sorted(out)


def fetch_missing(conn, raw_dir, client=None, log=print):
    """Fetch each missing division's detail (archived by the client). Returns
    (fetched, gaps)."""
    from src.ingest import divisions
    ids = missing_ids(conn, raw_dir)
    if not ids:
        log("fetch: no ledgered Lords division is missing its payload")
        return 0, 0
    if client is None:
        from src.http import HttpClient
        client = HttpClient(raw_dir=raw_dir)
    fetched = gaps = 0
    for div_id in ids:
        try:
            divisions.fetch_lords_breakdown(client, div_id)
            fetched += 1
        except Exception as exc:                                # noqa: BLE001
            log("  [gap] Lords division {0}: detail unavailable: {1}".format(div_id, exc))
            gaps += 1
    log("fetch: {0} of {1} missing Lords division(s) fetched".format(fetched, len(ids)))
    return fetched, gaps


def annotate(conn, raw_dir):
    stance.ensure_whip_table(conn)
    n = {True: 0, False: 0}
    for payload in archived_payloads(raw_dir):
        whipped = payload.get("isWhipped")
        div_id = payload.get("divisionId")
        if whipped is None or div_id is None:
            continue
        conn.execute(
            "INSERT OR REPLACE INTO division_whip (ref_base, whipped) VALUES (?, ?)",
            ("div:l{0}".format(div_id), 1 if whipped else 0))
        n[bool(whipped)] += 1
    conn.commit()
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fetch-missing", action="store_true",
                    help="fetch ledgered Lords divisions that have no archived payload first")
    args = ap.parse_args(argv)
    raw_dir = os.path.join(ROOT, "data", "raw")
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))
    stance.ensure_whip_table(conn)
    gaps = 0
    if args.fetch_missing:
        _, gaps = fetch_missing(conn, raw_dir)
    n = annotate(conn, raw_dir)
    print("division_whip: {0} whipped, {1} free (Lords)".format(n[True], n[False]))
    left = missing_ids(conn, raw_dir)
    if left:
        print("  still missing: {0} Lords division(s): {1}".format(
            len(left), ", ".join(str(i) for i in left)))
    conn.close()
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
