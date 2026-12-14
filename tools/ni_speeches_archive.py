#!/usr/bin/env python3
"""Northern Ireland Assembly speeches on our ground, January 2010 to September
2012, from the Assembly's own archived Official Reports (14 December 2026,
thread "Fill all remaining UK gaps"; src/ingest/ni_hansard_archive.py).

    python3 tools/ni_speeches_archive.py                       # 2010-01-01 to 2012-09-09
    python3 tools/ni_speeches_archive.py --since 2011-01-01 --budget-seconds 1800

The open data (tools/ni_speeches.py) starts on 10 September 2012; this reads
the sittings before it: HTML for 2010 and 2011, PDFs for 2012. Writes
ni_speeches ('nia<YYYYMMDD>-<n>' keys) and ni_speech_reads, the same table the
open-data reader resumes from, so each sitting is read once. Classified
passage by passage (src/filter.match_passages), stored only with an area.

Exit 0, 3 (stored with gaps), 1 (nothing read).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import ni_hansard_archive as arc, niassembly  # noqa: E402

FEED = "ni-speeches"
FLOOR = "2010-01-01"
OPEN_DATA_START = "2012-09-10"
PDF_PAGES = 8


def sittings(client, since, until):
    """{iso date: ("html", rel) | ("pdf", year, yyyymmdd)}, HTML first."""
    out, gaps = {}, []
    for s in arc.SESSIONS:
        try:
            page = client.get_text(arc.SESSION_URL.format(s), FEED, "archive-session-{0}".format(s),
                                   fallback_encoding="latin-1")
        except FetchError as exc:
            gaps.append("session {0}: {1}".format(s, str(exc)[:120]))
            continue
        for day, rel in arc.session_reports(page):
            out.setdefault(day, ("html", rel))
    for n in range(1, PDF_PAGES + 1):
        try:
            page = client.get_text(arc.PDF_LIST_URL.format(n), FEED, "reports-11-12-p{0}".format(n))
        except FetchError as exc:
            gaps.append("PDF list page {0}: {1}".format(n, str(exc)[:120]))
            break
        rows = arc.pdf_reports(page)
        if not rows:
            break
        for day, year, d in rows:
            out.setdefault(day, ("pdf", year, d))
    keep = {d: v for d, v in out.items() if since <= d <= until and d < OPEN_DATA_START}
    return keep, gaps


def pdf_text(data):
    import io
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    return "\f".join((p.extract_text() or "") for p in reader.pages)


def roster_at(client, day, cache):
    month = day[:7]
    if month not in cache:
        members, err = niassembly.fetch_members_at(client, day)
        cache[month] = [(m.person_id, m.display_name) for m in members] if members else []
    return cache[month]


def read_day(conn, client, day, src, tax, wl, today, cache):
    if src[0] == "html":
        page = client.get_text(arc.REPORT_URL.format(src[1]), FEED, "archive-" + day,
                               fallback_encoding="latin-1")
        speeches = arc.html_speeches(page)
    else:
        raw = client.get_bytes(arc.PDF_URL.format(src[1], src[2]), FEED, "report-pdf-" + day)
        speeches = arc.pdf_speeches(pdf_text(raw))
    if not speeches:
        raise FetchError(day, FEED, day, 1, "no speeches parsed")
    roster = roster_at(client, day, cache)
    n = ours = 0
    for i, (speaker, heading, text) in enumerate(speeches, 1):
        if arc.is_chair(speaker):
            continue
        n += 1
        matches = filt.match_passages(tax, wl, text, title=heading or "")
        if not matches:
            continue
        areas, terms, excerpt = filt.aggregate_passages(matches)
        if not areas:
            continue
        ours += 1
        conn.execute(
            "INSERT INTO ni_speeches (speech_key, dated, person_id, speaker, heading, areas, "
            "matched_terms, excerpt, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(speech_key) DO UPDATE SET areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, excerpt=excluded.excerpt, "
            "heading=excluded.heading, person_id=excluded.person_id, last_seen=excluded.last_seen",
            ("nia{0}-{1}".format(day.replace("-", ""), i), day, arc.resolve(speaker, roster),
             speaker, heading, json.dumps(sorted(areas)), json.dumps(terms), excerpt, today, today))
    conn.execute("INSERT OR REPLACE INTO ni_speech_reads (dated, speeches, ours, read_on) "
                 "VALUES (?,?,?,?)", (day, n, ours, today))
    conn.commit()
    return n, ours


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--since", default=FLOOR)
    ap.add_argument("--until", default="2012-09-09")
    ap.add_argument("--budget-seconds", type=float, default=5400)
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    today = datetime.date.today().isoformat()
    days, gaps = sittings(client, args.since, args.until)
    for g in gaps:
        print("  [gap] {0}: {1}".format(FEED, g))
    done = {r[0] for r in conn.execute("SELECT dated FROM ni_speech_reads")}
    todo = sorted((d for d in days if d not in done), reverse=True)
    print("ni-speeches-archive: {0} sitting(s) {1} to {2}, {3} to read".format(
        len(days), args.since, args.until, len(todo)))
    started, read, ours, cache = time.monotonic(), 0, 0, {}
    for day in todo:
        if time.monotonic() - started > args.budget_seconds:
            print("  time budget reached after {0} sitting(s); the rest on a later run".format(read))
            gaps.append("budget")
            break
        try:
            n, o = read_day(conn, client, day, days[day], tax, wl, today, cache)
        except (FetchError, ValueError) as exc:
            print("  [gap] {0}: sitting {1}: {2}".format(FEED, day, str(exc)[:160]))
            gaps.append(day)
            continue
        read += 1
        ours += o
        if read % 20 == 0:
            print("  ...{0} read, {1} on our ground (at {2})".format(read, ours, day))
    print("ni-speeches-archive: {0} sitting(s) read, {1} speech(es) on our ground; {2} gap(s)".format(
        read, ours, len(gaps)))
    conn.close()
    if gaps and not args.gaps_ok:
        return 3 if read else 1
    return 0 if read or not todo else 1


if __name__ == "__main__":
    sys.exit(main())
