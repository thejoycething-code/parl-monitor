#!/usr/bin/env python3
"""Switzerland: the Federal Supreme Court's ordinary judgments, from
entscheidsuche.ch, into ch_rulings (16 December 2026).

    python3 tools/ch_bger_backfill.py                                  # 26 May 2025 to 15 June 2026
    python3 tools/ch_bger_backfill.py --since 2025-06-01 --until 2025-06-30 --dry-run
    python3 tools/ch_bger_backfill.py --budget-seconds 9000

WHY. ch_rulings is fed by the Court's daily lists on search.bger.ch
(src/court_sources/ch.py), which read only the weekly window: the store held
3 decisions from 26 May 2025 to March 2026. search.bger.ch answers the Mini
with a bot check, which is never got round (not from another network
either). entscheidsuche.ch, the Swiss court-decision archive, mirrors every
judgment with no such check: docs/CH_BGer/<name>.json (date and docket, no
subject) beside <name>.html (the full text, whose "Gegenstand" / "Objet" /
"Oggetto" line is the daily list's subject). robots.txt allows /docs/.

One request for the folder's index (large: every judgment since 2000), then
one HTML page per judgment in the window, 1 s apart. A judgment already held
under its docket ('ch:1C_2/2026', the daily lists' key) is skipped, so a
re-run continues where a budget stopped it.

WHAT IS STORED. title "<docket>: <subject>", summary the subject, classified
by src/courts.upsert over the German and French lists (an Italian case is
stored unclassified, as for the daily lists). ONE WRITER AT A TIME. Exit 3
when something was recorded as a gap.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmllib
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "ch"
FEED = "ch-bger"
COURT = "Bundesgericht"
SOURCE = "entscheidsuche.ch (BGer)"
BASE = "https://entscheidsuche.ch/docs/CH_BGer/"
FILE = re.compile(r'href="(CH_BGer_\d+_(\d+[A-Z])-(\d+)-(\d{4})_(\d{4}-\d{2}-\d{2})\.html)"')
SUBJECT = re.compile(r"\b(Gegenstand|Objet|Oggetto)\s*:?\s+(.{3,600})", re.S)
STOP = re.compile(r"\s(Beschwerde gegen|Beschwerden gegen|recours contre|recours en matière|"
                  r"ricorso contro|ricorso in materia|Sachverhalt\s*:|Faits\s*:|Fatti\s*:|"
                  r"Erwägungen|Considérant|Considerando)", re.I)
DAILY_FROM = "2025-05-26"
UNTIL = "2026-06-15"


def listing(page, since, until):
    """[(file, docket, date)] of the index's judgments dated in [since, until], newest first."""
    seen = {}
    for name, div, n, year, date in FILE.findall(page or ""):
        if since <= date <= until:
            seen[name] = ("{0}_{1}/{2}".format(div, n, year), date)
    return sorted(((k, v[0], v[1]) for k, v in seen.items()), key=lambda x: (x[2], x[0]), reverse=True)


def subject(page_html):
    """The judgment's subject line, or None."""
    text = re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", page_html or "")))
    m = SUBJECT.search(text)
    if not m:
        return None
    s = m.group(2)
    cut = STOP.search(s)
    if cut:
        s = s[:cut.start()]
    s = s.strip(" ,;.")
    if len(s) > 300:
        s = s[:300].rsplit(" ", 1)[0] + " ..."
    return s or None


def run(conn, client, since, until, today, budget=None, dry_run=False, log=print, sleep=time.sleep):
    started = time.time()
    gaps = []
    try:
        page = client.get_bytes(BASE, FEED, "index", archive=False).decode("utf-8", "replace")
    except FetchError as exc:
        gaps.append("the BGer index was unreadable: {0}".format(str(exc)[:120]))
        return 0, 0, 0, gaps
    files = listing(page, since, until)
    tax = courts.load_taxonomy(CC)
    read = stored = ours = 0
    for name, docket, date in files:
        if budget and time.time() - started > budget:
            gaps.append("budget spent with {0} of {1} judgments read; a re-run resumes "
                        "(held judgments are skipped)".format(read, len(files)))
            break
        if conn.execute("SELECT 1 FROM ch_rulings WHERE ruling_key = ?", ("ch:" + docket,)).fetchone():
            continue
        try:
            body = client.get_bytes(BASE + name, FEED, name, archive=False).decode("utf-8", "replace")
        except FetchError as exc:
            gaps.append("{0} unreadable: {1}".format(name, str(exc)[:100]))
            continue
        read += 1
        subj = subject(body)
        row = {"ruling_key": "ch:" + docket, "court": COURT, "kind": "ruling", "case_no": docket,
               "date": date, "title": "{0}: {1}".format(docket, subj or "(no subject line)"),
               "summary": subj, "decision": None, "formation": None,
               "url": BASE + name, "source": SOURCE}
        if dry_run:
            areas = courts.classify(tax, row["title"], row["summary"])[0]
        else:
            _new, areas = courts.upsert(conn, CC, row, tax, today)
            stored += 1
            if stored % 50 == 0:
                conn.commit()
        if areas:
            ours += 1
            log("  [{0}] {1} {2}".format(",".join(map(str, areas)), date, row["title"][:90]))
        sleep(1.0)
    if not dry_run:
        for g in gaps:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, "ch-courts", g))
        conn.commit()
    log("ch-bger: {0} judgment(s) listed {1} to {2}, {3} read, {4} stored, {5} on our ground, "
        "{6} gap(s).".format(len(files), since, until, read, stored, ours, len(gaps)))
    return read, stored, ours, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", default=DAILY_FROM)
    ap.add_argument("--until", default=UNTIL)
    ap.add_argument("--budget-seconds", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=None, help="read at most N (trials)")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0, max_retries=1)
    if args.limit:
        global listing
        _full = listing
        listing = lambda p, s, u: _full(p, s, u)[:args.limit]  # noqa: E731
    _read, _stored, _ours, gaps = run(conn, client, args.since, args.until,
                                      datetime.date.today().isoformat(),
                                      budget=args.budget_seconds, dry_run=args.dry_run)
    for g in gaps[:20]:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
