"""UK councils on Northgate's .asp committee pages (Glasgow): read new minutes, keep the moments on our ground.

    python3 tools/uk_councils_coins.py                     # the daily run: last 21 days
    python3 tools/uk_councils_coins.py --from 2024-01-01   # a backfill
    python3 tools/uk_councils_coins.py --only glasgow --dry-run

22 December 2026, the third platform after Modern.gov and CMIS. Councils come from
config/uk_councils_overrides.yaml (platform: coins, coins_base: <.../councillorsandcommittees/>). The pages are
explained in src/ingest/uk_councils_coins.py. The committees worth reading are the same as everywhere
(src/ingest/uk_councils.py wanted()); the papers read and the moments made are the CMIS reader's
(tools/uk_councils_cmis.py: minutes, motions, questions; PDFs; one moment per passage).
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

import yaml  # noqa: E402

from src import db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.ingest import uk_councils_cmis as cmis  # noqa: E402
from src.ingest import uk_councils_coins as coins  # noqa: E402
import uk_councils_cmis as cmis_tool  # noqa: E402
import uk_councils_pull as pull  # noqa: E402

FEED = "uk-councils"


def load_councils(path=pull.CONFIG, overrides=pull.OVERRIDES):
    with open(path, encoding="utf-8") as fh:
        rows = {r["slug"]: r for r in (yaml.safe_load(fh) or {}).get("councils") or []}
    extra = {}
    if overrides and os.path.exists(overrides):
        with open(overrides, encoding="utf-8") as fh:
            extra = (yaml.safe_load(fh) or {}).get("councils") or {}
    out = []
    for slug, add in extra.items():
        row = dict(rows.get(slug) or {"slug": slug, "name": slug}, **(add or {}))
        if row.get("platform") == "coins" and row.get("coins_base") and not row.get("disabled"):
            out.append(row)
    return out


def read_council(client, council, since, until, done, tax, wl, budget_s):
    slug, base = council["slug"], council["coins_base"]
    started = time.monotonic()
    last = min(until, datetime.date.today())
    meetings, moments, gaps = [], [], []
    try:
        bodies = coins.parse_bodies(client.get_text(coins.bodies_url(base), FEED, slug + "-bodies", archive=False))
    except FetchError as exc:
        return meetings, moments, ["{0}: committee list unreadable ({1})".format(slug, exc)]
    for body in [b for b in bodies if cmis_tool.wanted(b.title)]:
        for year in range(since.year, last.year + 1):
            if time.monotonic() - started > budget_s:
                gaps.append("{0}: stopped at its {1} s budget; the next run carries on".format(slug, budget_s))
                return meetings, moments, gaps
            try:
                refs = coins.parse_meetings(client.get_text(coins.meetings_url(base, body, year), FEED,
                                                            "{0}-b{1}-{2}".format(slug, body.id, year)))
            except FetchError as exc:
                gaps.append("{0}: {1} {2} unreadable ({3})".format(slug, body.title, year, exc))
                continue
            for ref in refs:
                day = datetime.date.fromisoformat(ref.date)
                if day > last or day < since or (slug, ref.id) in done:
                    continue
                url = coins.agenda_url(base, ref.id)
                try:
                    papers = coins.parse_papers(client.get_text(url, FEED, "{0}-m{1}".format(slug, ref.id)), base)
                except FetchError as exc:
                    gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, ref.id, exc))
                    continue
                docs = cmis.docs_to_read([cmis.Doc(t, u) for t, u in papers])
                appt = cmis.Appointment(id=ref.id, internal="", date=ref.date, time="", title=body.title)
                found = []
                for doc in docs:
                    try:
                        # the paper's page answers an error unless it is opened from its agenda (Referer)
                        frame = client.get_text(doc.url, FEED, "{0}-m{1}-pack".format(slug, ref.id), archive=False,
                                                headers={"Referer": url})
                        pdf = coins.framed_pdf(frame, base)
                        raw = client.get_bytes(pdf, FEED, "{0}-m{1}-doc".format(slug, ref.id)) if pdf else b""
                    except FetchError as exc:
                        gaps.append("{0}: a paper of meeting {1} unreadable ({2})".format(slug, ref.id, exc))
                        continue
                    found.extend(cmis_tool.moment_rows(council, appt, body.title, url, None,
                                                       cmis.Doc(doc.title, pdf or doc.url),
                                                       cmis_tool.paragraphs(cmis_tool.pdf_text(raw)), tax, wl))
                moments.extend(found)
                meetings.append(dict(council=slug, meeting_id=ref.id, committee_id=body.id, committee=body.title,
                                     dated=ref.date, webcast=0, minutes_published=int(bool(docs)),
                                     items=len(papers), moments=len(found), url=url))
    return meetings, moments, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("--only")
    ap.add_argument("--budget-seconds", type=int, default=1800)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gaps-ok", action="store_true")
    args = ap.parse_args(argv)
    until = datetime.date.fromisoformat(args.date_to) if args.date_to else datetime.date.today()
    since = (datetime.date.fromisoformat(args.date_from) if args.date_from
             else until - datetime.timedelta(days=args.days))
    councils = load_councils()
    if args.only:
        councils = [c for c in councils if c["slug"] in set(args.only.split(","))]
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    conn = None if args.dry_run else db.init_db(db.connect(args.db))
    done = pull.already_read(conn, since.isoformat()) if conn is not None else set()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("uk-councils coins: {0} council(s), {1} to {2}".format(len(councils), since, until))
    all_gaps, tot = [], dict(meetings=0, moments=0)
    for c in councils:
        try:
            meetings, moments, gaps = read_council(cmis_tool.make_client(), c, since, until, done, tax, wl,
                                                   args.budget_seconds)
        except Exception as exc:                            # noqa: BLE001
            meetings, moments, gaps = [], [], ["{0}: {1!r}".format(c["slug"], exc)]
        tot["meetings"] += len(meetings)
        tot["moments"] += len(moments)
        all_gaps.extend(gaps)
        if args.dry_run:
            for mo in moments:
                print("  {0} {1} | {2} | {3} | {4}".format(mo["meeting_date"], mo["council"], mo["body"],
                                                           mo["speaker"], mo["quote"][:160]))
        elif meetings or moments:
            pull.save(conn, meetings, moments, now)
        print("  {0}: {1} meeting(s), {2} moment(s){3}".format(
            c["slug"], len(meetings), len(moments), "  [gap] " + "; ".join(gaps)[:300] if gaps else ""))
    if conn is not None and all_gaps:
        db.record_gaps(conn, FEED, all_gaps)
    print("uk-councils coins: {meetings} meeting(s), {moments} moment(s) on our ground, {0} gap(s)".format(
        len(all_gaps), **tot))
    return 3 if (all_gaps and not args.gaps_ok) else 0


if __name__ == "__main__":
    sys.exit(main())
