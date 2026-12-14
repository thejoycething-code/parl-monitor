#!/usr/bin/env python3
"""Yukon: the party at the vote, from Hansards already in our raw archive.

    python3 tools/yt_party_lists.py --dir ~/runner/ca-yt-hansard-lists [--dry-run]

Each Yukon Hansard since autumn 2013 opens with the day's Members grouped by
party (src/ingest/prov_yt_hansard.py, store_party_list). New days are read as
they are collected; this reads the days collected before that was built (14
December 2026), from the replies data/raw held, copied into --dir under the
names it gave them (*_hansard-yt-yt-<leg>-<session>-<date>.json.gz). Only days
with a recorded vote that has no party are opened. Nothing is asked of the
site. Votes before autumn 2013 stay without a party: the Hansard prints none.
"""

from __future__ import annotations

import argparse
import collections
import gzip
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_names as pn, prov_store as ps  # noqa: E402
from src.ingest import prov_yt_hansard as yh  # noqa: E402
from src.prov_fetch import Unreadable, pdf_text  # noqa: E402

_FILE = re.compile(r"_hansard-yt-yt-(\d+)-(\d+)-(\d{4}-\d\d-\d\d)(?:-\d+)?\.json\.gz$")
FRONT_PAGES = range(4)


def run(conn, folder, dry_run=False, log=print):
    """(votes with a party before, after)."""
    count = lambda: conn.execute(  # noqa: E731
        "SELECT COUNT(*) FROM prov_votes v JOIN prov_divisions d USING (division_key) "
        "WHERE d.prov='yt' AND v.party_at_vote IS NOT NULL").fetchone()[0]
    owed = {d for (d,) in conn.execute(
        "SELECT DISTINCT d.date FROM prov_votes v JOIN prov_divisions d USING (division_key) "
        "WHERE d.prov='yt' AND v.member_key IS NOT NULL AND v.party_at_vote IS NULL")}
    before, tally, sessions = count(), collections.Counter(), set()
    for name in sorted(os.listdir(folder), key=lambda n: (_FILE.search(n) or [n])[0][-18:]):
        m = _FILE.search(name)
        if not m or m.group(3) not in owed:
            continue
        leg, sess, date = int(m.group(1)), int(m.group(2)), m.group(3)
        try:
            with gzip.open(os.path.join(folder, name), "rb") as handle:
                text = pdf_text(handle.read(), pages=FRONT_PAGES)
        except (OSError, EOFError, Unreadable) as exc:
            log("  yt {0}: not read ({1})".format(date, exc))
            tally["unreadable"] += 1
            continue
        n, problems = yh.store_party_list(conn, text, date, leg, sess, refresh=False)
        tally["days with a list" if n else "days without one"] += 1
        sessions.add((leg, sess))
        for problem in problems:
            log("  yt {0}: {1}".format(date, problem))
    for leg, sess in sorted(sessions):
        n, have = ps.refresh_party(conn, "yt", pn.Resolver.from_conn(conn, "yt"), leg, sess)
        log("  yt {0}-{1}: {2} of {3} votes now carry a party".format(leg, sess, have, n))
    after = count()
    log("yt parties: {0}; votes with a party {1} -> {2}".format(
        ", ".join("{0} {1}".format(v, k) for k, v in sorted(tally.items())) or "nothing owed", before, after))
    conn.rollback() if dry_run else conn.commit()
    return before, after


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, help="the folder of archived replies")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    folder = os.path.expanduser(args.dir)
    if not os.path.isdir(folder):
        ap.error("no such folder: {0}".format(folder))
    conn = db.init_db(db.connect(args.db))
    run(conn, folder, dry_run=args.dry_run)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
