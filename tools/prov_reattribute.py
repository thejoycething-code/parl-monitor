#!/usr/bin/env python3
"""Ask again who spoke, for the stored speeches that name nobody.

    python3 tools/prov_reattribute.py --prov ab qc yt
    python3 tools/prov_reattribute.py --prov ab --dry-run      # list, store nothing

A speech whose label resolved to no member keeps the label as printed and a
NULL member_key (src/prov_speeches.py). When a reviewed fact is added later (a
title, a former surname) the weekly never looks at that day again. This asks
each province's own Hansard resolver about those labels only, on the speech's
own date, and fills in the member when it names exactly one. No Hansard is
fetched, no text is touched (but for a name cut in two, cut_name), a speech that already names a member is never
looked at, and what still names nobody stays as it is. The day's counts in
prov_speech_sittings are raised to match.
"""

from __future__ import annotations

import argparse
import importlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, prov_speeches as sp  # noqa: E402
from src.http import HttpClient  # noqa: E402
from src.prov_fetch import Context  # noqa: E402


_REST = re.compile(r"\s*([^\s:]+(?: [^\s:]+){0,3}): ?")


def cut_name(conn, speech_id, label):
    """(whole name, text, excerpt) of a speech whose label was cut at a colon
    INSIDE the name, its rest left at the head of the text: "\u00c1\u2019a" and
    "l\u00edya Warbus: April is ..." for \u00c1\u2019a:l\u00edya Warbus (BC, read before
    the name's spans were joined on 9 October 2026). None when the text does
    not open that way. The caller keeps it only if the whole name resolves.
    Repaired in place: reading the day again would store it by today's
    taxonomy, and drop a speech stored under an earlier one."""
    text, excerpt = conn.execute("SELECT text, excerpt FROM prov_speeches WHERE speech_id=?", (speech_id,)).fetchone()
    m = _REST.match(text or "")
    if not m:
        return None
    if (excerpt or "").startswith(m.group(0)):
        excerpt = excerpt[m.end():]
    return "{0}:{1}".format(label, m.group(1)), text[m.end():], excerpt


def run(conn, prov, client=None, dry_run=False, budget_seconds=drain.DEFAULT_S, log=print):
    reader = importlib.import_module("src.ingest.prov_{0}_hansard".format(prov))
    ctx = Context(conn, client, prov, feed=sp.feed(prov), raw_feed="prov-" + prov,
                  budget=drain.Budget(budget_seconds), dry_run=dry_run, log=log)
    resolver = reader.resolver(ctx)
    rows = conn.execute(
        "SELECT speech_id, sitting_key, date, legislature, speaker_label, source_url FROM prov_speeches "
        "WHERE prov=? AND member_key IS NULL ORDER BY date, speech_id", (prov,)).fetchall()
    named = 0
    for speech_id, sitting, date, leg, label, url in rows:
        if ctx.stop():
            break
        key, how = sp.resolve_label(resolver, label, date, leg, url)
        whole = None if key else cut_name(conn, speech_id, label)
        if whole:
            key, how = sp.resolve_label(resolver, whole[0], date, leg, url)
            if key:
                log("  {0} {1} {2!r} was cut at the colon in {3!r}".format(prov, date, label, whole[0]))
                if not dry_run:
                    conn.execute("UPDATE prov_speeches SET speaker_label=?, text=?, excerpt=? WHERE speech_id=? "
                                 "AND member_key IS NULL", whole + (speech_id,))
        if not key:
            found, why = sp.reviewed_label(conn, prov, label, date, leg, url)
            key, how = (found, why) if found else (key, how)
        if not key:
            log("  {0} {1} {2!r}: {3}".format(prov, date, label, how))
            continue
        named += 1
        log("  {0} {1} {2!r} -> {3} ({4})".format(prov, date, label, key, how))
        if dry_run:
            continue
        conn.execute("UPDATE prov_speeches SET member_key=?, how=? WHERE speech_id=? AND member_key IS NULL",
                     (key, how, speech_id))
        conn.execute("UPDATE prov_speech_sittings SET resolved=MIN(members, resolved+1), "
                     "unresolved=MAX(0, unresolved-1) WHERE sitting_key=?", (sitting,))
    if not dry_run:
        conn.commit()
    log("{0}: {1} of {2} unattributed speech(es) now name a member".format(prov, named, len(rows)))
    return named, len(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prov", required=True, nargs="+")
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S, help="per province")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.1)
    for prov in args.prov:
        run(conn, prov, client=client, dry_run=args.dry_run, budget_seconds=args.budget_seconds)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
