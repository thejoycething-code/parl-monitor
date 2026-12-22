"""Suffolk County Council (committeeminutes.suffolk.gov.uk): read new minutes, keep the moments on our ground.

    python3 tools/uk_councils_suffolk.py --dry-run

22 December 2026. The site is explained in src/ingest/uk_councils_suffolk.py. Its front page lists about the
last three months of meetings, so this reads those (no backfill). Committees, papers and moments as the CMIS
reader's (tools/uk_councils_cmis.py).
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.ingest import uk_councils_cmis as cmis  # noqa: E402
from src.ingest import uk_councils_suffolk as sf  # noqa: E402
from src.ingest.uk_councils_pages import meeting_id  # noqa: E402
import uk_councils_cmis as cmis_tool  # noqa: E402
import uk_councils_pull as pull  # noqa: E402

FEED = "uk-councils"
COUNCIL = {"slug": "suffolk", "name": "Suffolk County Council", "nation": "England"}


def read(client, since, until, done, tax, wl, budget_s):
    slug = COUNCIL["slug"]
    started = time.monotonic()
    last = min(until, datetime.date.today())
    meetings, moments, gaps = [], [], []
    try:
        refs = sf.parse_front(client.get_text(sf.BASE, FEED, slug + "-front", archive=False))
    except FetchError as exc:
        return meetings, moments, ["{0}: meeting list unreadable ({1})".format(slug, exc)]
    for ref in refs:
        mid = meeting_id(ref.url)
        day = datetime.date.fromisoformat(ref.date)
        if day > last or day < since or (slug, mid) in done or not cmis_tool.wanted(ref.title):
            continue
        if time.monotonic() - started > budget_s:
            gaps.append("{0}: stopped at its {1} s budget; the next run carries on".format(slug, budget_s))
            break
        try:
            page = client.get_text(ref.url, FEED, "{0}-m{1}".format(slug, mid))
        except FetchError as exc:
            gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, ref.url, exc))
            continue
        fields = cmis.form_fields(page)
        targets = dict((t, g) for g, t in sf.parse_docs(page))
        docs = cmis.docs_to_read([cmis.Doc(t, targets[t]) for t in targets])
        appt = cmis.Appointment(id=mid, internal="", date=ref.date, time="", title=ref.title)
        found = []
        for doc in docs:
            try:
                # the paper is the postback's answer; read as Latin-1 so the PDF's bytes come back whole
                raw = client.post_form(ref.url, dict(fields, __EVENTTARGET=doc.url, __EVENTARGUMENT=""), FEED,
                                       "{0}-m{1}-doc".format(slug, mid), encoding="latin-1").encode("latin-1")
            except FetchError as exc:
                gaps.append("{0}: a paper of {1} unreadable ({2})".format(slug, ref.url, exc))
                continue
            if not raw.startswith(b"%PDF"):
                continue
            found.extend(cmis_tool.moment_rows(COUNCIL, appt, ref.title, ref.url, None, cmis.Doc(doc.title, ref.url),
                                               cmis_tool.paragraphs(cmis_tool.pdf_text(raw)), tax, wl))
        moments.extend(found)
        meetings.append(dict(council=slug, meeting_id=mid, committee_id=None, committee=ref.title, dated=ref.date,
                             webcast=0, minutes_published=int(bool(docs)), items=len(targets), moments=len(found),
                             url=ref.url))
    return meetings, moments, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("--only", help="comma list of council slugs (only suffolk is read here)")
    ap.add_argument("--budget-seconds", type=int, default=1800)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gaps-ok", action="store_true")
    args = ap.parse_args(argv)
    if args.only and "suffolk" not in args.only.split(","):
        return 0
    until = datetime.date.fromisoformat(args.date_to) if args.date_to else datetime.date.today()
    since = (datetime.date.fromisoformat(args.date_from) if args.date_from
             else until - datetime.timedelta(days=args.days))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    conn = None if args.dry_run else db.init_db(db.connect(args.db))
    done = pull.already_read(conn, since.isoformat()) if conn is not None else set()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        meetings, moments, gaps = read(cmis_tool.make_client(), since, until, done, tax, wl, args.budget_seconds)
    except Exception as exc:                                # noqa: BLE001
        meetings, moments, gaps = [], [], ["suffolk: {0!r}".format(exc)]
    if args.dry_run:
        for mo in moments:
            print("  {0} {1} | {2} | {3} | {4}".format(mo["meeting_date"], mo["council"], mo["body"], mo["speaker"],
                                                       mo["quote"][:160]))
    elif meetings or moments:
        pull.save(conn, meetings, moments, now)
    if conn is not None and gaps:
        db.record_gaps(conn, FEED, gaps)
    print("uk-councils suffolk: {0} meeting(s), {1} moment(s) on our ground, {2} gap(s){3}".format(
        len(meetings), len(moments), len(gaps), "  [gap] " + "; ".join(gaps)[:300] if gaps else ""))
    return 3 if (gaps and not args.gaps_ok) else 0


if __name__ == "__main__":
    sys.exit(main())
