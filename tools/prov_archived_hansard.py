#!/usr/bin/env python3
"""Re-read a province's owed Hansard days from our own raw archive.

    python3 tools/prov_archived_hansard.py --prov yt --dir ~/runner/ca-yt-hansard-kept
    python3 tools/prov_archived_hansard.py --prov yt --dir DIR --dry-run      # list, store nothing

A day stored 'unreadable' or 'gap' because OUR reader failed on a file the
site had served us in full needs no second download once the reader is fixed.
Yukon, 13 December 2026: five days' Hansards were refused for a closing line
the reader did not know, and by the time it was fixed the Mini's address had
changed and yukonassembly.ca no longer let it in (config/ip_allowlists.yaml).
The files were in data/raw from 15 November, when the site did let it in.

Days the store never listed are read too when the folder's days.json names
them (named_days). Yukon, 15 December 2026: the site's index links three 2020
Hansards under misnamed files (3-34-037.pdf, 34-0-045.pdf, 33-3-75.pdf), so
they were filed under sessions that do not exist and never read. The copies
are the Wayback Machine's.

--dir holds the archived replies as data/raw names them
(<feed>_hansard-<prov>-<sitting key>.json.gz). data/raw keeps 30 days, so copy
them out of it first. Only days the store already lists as not 'ok' are read;
nothing is ever asked of the site. A day with no archived copy is left as it
is. Exit 3 when gaps were recorded.
"""

from __future__ import annotations

import argparse
import glob
import gzip
import importlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, prov_classify as pc, prov_speeches as sp  # noqa: E402
from src.prov_fetch import Context  # noqa: E402


class ArchiveContext(Context):
    """A Context whose only source is the folder of archived replies."""

    files = {}

    def bytes(self, url, slug, archive=False):
        with gzip.open(self.files[url], "rb") as handle:
            return handle.read()

    def text(self, url, slug, *args, **kwargs):
        raise RuntimeError("the archive re-read asks the site for nothing: {0}".format(url))


def owed_days(conn, prov, folder):
    """[(day, path)] of the store's days not read cleanly with a copy in `folder`."""
    out = []
    for key, leg, sess, date, url in conn.execute(
            "SELECT sitting_key, legislature, session, date, record_url FROM prov_speech_sittings "
            "WHERE prov=? AND status != 'ok' ORDER BY date, sitting_key", (prov,)).fetchall():
        hits = sorted(glob.glob(os.path.join(glob.escape(folder), "*_hansard-{0}-{1}.json.gz".format(prov, key))))
        if hits and url:
            out.append(({"key": key, "date": date, "legislature": leg, "session": sess,
                         "url": url, "document": url}, hits[-1]))
    return out


def named_days(conn, prov, folder):
    """[(day, path)] of the folder's days.json: days the store has never
    listed, each {"key", "date", "legislature", "session", "url", "file"}.
    `url` is where the copy came from (the Wayback Machine), and is stored as
    the day's record. A day already read is passed over."""
    listing = os.path.join(folder, "days.json")
    if not os.path.exists(listing):
        return []
    with open(listing, encoding="utf-8") as handle:
        days = json.load(handle)
    return [({"key": d["key"], "date": d["date"], "legislature": d["legislature"], "session": d["session"],
              "url": d["url"], "document": d["url"]}, os.path.join(folder, d["file"]))
            for d in days if not sp.day_done(conn, d["key"])]


def run(conn, prov, folder, budget_seconds=drain.DEFAULT_S, dry_run=False, log=print):
    reader = importlib.import_module("src.ingest.prov_{0}_hansard".format(prov))
    ctx = ArchiveContext(conn, None, prov, feed=sp.feed(prov), budget=drain.Budget(budget_seconds),
                         dry_run=dry_run, log=log, robots=False)
    found = owed_days(conn, prov, folder) + named_days(conn, prov, folder)
    ctx.files = {day["url"]: path for day, path in found}
    log("{0}: {1} owed day(s) with an archived copy in {2}: {3}".format(
        prov, len(found), folder, " ".join(d["date"] for d, _ in found) or "none"))
    french = reader.LANGUAGE == "fr"
    tax = pc.load_french_taxonomy(prov) if french else pc.load_taxonomy()
    stats = sp.collect_days(ctx, [d for d, _ in found], lambda day: reader.read_day(ctx, day),
                            lambda day: reader.resolver(ctx), tax, pc.load_watchlist(prov), language=reader.LANGUAGE)
    if not dry_run:
        db.record_gaps(conn, ctx.feed, ctx.gaps)
        conn.commit()
    log("{0}: {1}".format(prov, ", ".join("{0}={1}".format(k, v) for k, v in sorted(stats.items()))))
    return stats, ctx.gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prov", required=True, choices=("yt",))
    ap.add_argument("--dir", required=True, help="the folder of archived replies")
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    folder = os.path.expanduser(args.dir)
    if not os.path.isdir(folder):
        ap.error("no such folder: {0}".format(folder))
    conn = db.init_db(db.connect(args.db))
    _stats, gaps = run(conn, args.prov, folder, budget_seconds=args.budget_seconds, dry_run=args.dry_run)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
