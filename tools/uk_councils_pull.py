"""UK council meetings: read new minutes and keep the moments on our ground.

    python3 tools/uk_councils_pull.py                     # the daily run: last 21 days
    python3 tools/uk_councils_pull.py --days 120          # a longer look back
    python3 tools/uk_councils_pull.py --from 2025-01-01 --to 2025-12-31   # a backfill
    python3 tools/uk_councils_pull.py --only manchester,kent --dry-run

Chris, 22 December 2026: "Build cities and councils for the UK only for now"
(UK only; other countries' councils stay out). Reads every council that
config/uk_councils.yaml marks as Modern.gov (tools/uk_councils_survey.py made
it), less any that config/uk_councils_overrides.yaml marks disabled: true. For each, the
committees worth reading (src/ingest/uk_councils.py wanted(): full council,
executive, scrutiny, health, children, schools, SACRE...), their meetings in
the window, and for each meeting whose minutes are out and that has not been
read yet, every agenda item's minute through the issue filter. Each passage on
our ground is a moment in uk_council_moments (the James Bot top-three alerts
read them); every meeting read is a row in uk_council_meetings, so it is not
read twice. A meeting whose minutes are not out yet is asked again on later
runs until it is 90 days old.

Councils are read side by side (--workers, each its own host); the store is
written from the main thread. A council that fails is a gap row (feed
'uk-councils') and the others go on. Exit 0, or 3 when any council failed.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import uk_councils as ukc  # noqa: E402

FEED = "uk-councils"
CONFIG = os.path.join(ROOT, "config", "uk_councils.yaml")
OVERRIDES = os.path.join(ROOT, "config", "uk_councils_overrides.yaml")
RECHECK_DAYS = 90          # ask again for minutes until the meeting is this old
MOMENTS_PER_ITEM = 3       # the strongest passages of one agenda item


def load_councils(path=CONFIG, overrides=OVERRIDES):
    with open(path, encoding="utf-8") as fh:
        rows = (yaml.safe_load(fh) or {}).get("councils") or []
    extra = {}
    if overrides and os.path.exists(overrides):
        with open(overrides, encoding="utf-8") as fh:
            extra = (yaml.safe_load(fh) or {}).get("councils") or {}
    out = []
    for row in rows:
        row = dict(row, **(extra.get(row["slug"]) or {}))
        if row.get("disabled"):
            continue
        if row.get("platform") == "moderngov" and row.get("base"):
            out.append(row)
        elif row.get("refused") and not row.get("base"):
            # a Modern.gov host that refused the survey's network (the cloud):
            # asked from the Mini; a refusal there is a gap row, nothing worse
            out.append(dict(row, base=row["refused"].rstrip("/") + "/"))
    return out


def moments_for(council, meeting, committee, tax, wl):
    """The moment rows (dicts) of one meeting's minutes."""
    base = council["base"]
    page = ukc.public_meeting_url(base, committee.id, meeting.id)
    out = []
    for item in meeting.items:
        if not item.minute:
            continue
        title_hit = filt.filter_item(tax, wl, item.title)
        matches = filt.match_passages(tax, wl, item.minute, title="")
        picked = [(m.passage, m.result) for m in matches if m.result.issue_areas]
        if not picked and title_hit.tier == 1 and title_hit.issue_areas:
            # the motion's title names our issue; its first paragraph says what it is
            first = filt.split_passages(item.minute)
            if first:
                picked = [(first[0], title_hit)]
        picked.sort(key=lambda pr: (-(1 if pr[1].tier == 1 else 0),
                                    -len(pr[1].matched_terms + pr[1].watchlist_hits)))
        for passage, res in picked[:MOMENTS_PER_ITEM]:
            office, named = ukc.office_in(passage)
            speaker = named or (None if office else ukc.speaker_in(passage, item.minute))
            party, role = ukc.party_of(speaker, meeting.attendees)
            role = office or role
            terms = []
            for t in list(res.matched_terms) + list(res.watchlist_hits):
                if t not in terms:
                    terms.append(t)
            out.append(dict(
                moment_id=ukc.moment_id(council["slug"], meeting.id, item.id, passage),
                council=council["slug"], council_name=council["name"], body=committee.title,
                meeting_id=meeting.id, meeting_date=meeting.date, item_title=item.title,
                source_kind="minutes", source_url=page,
                speaker=("Councillor " + speaker) if speaker else None, party=party or None,
                role=role or None, quote=ukc.quote_of(passage),
                areas=json.dumps(sorted(res.issue_areas)), matched_terms=json.dumps(terms),
                video_url=page if meeting.webcast else None, start_seconds=None))
    return out


def ours(council, committee):
    """committee_prefix: two councils on one Modern.gov host (South Hams and West Devon share
    democracy.swdevon.gov.uk) each read only the committees whose names start with theirs."""
    prefix = council.get("committee_prefix")
    return not prefix or committee.title.lower().startswith(prefix.lower())


def read_council(client, council, since, until, done, tax, wl, budget_s):
    """Everything new at one council: (meeting rows, moment rows, gaps)."""
    base = council["base"]
    slug = council["slug"]
    started = time.monotonic()
    meetings, moments, gaps = [], [], []
    try:
        raw = client.get_text(ukc.committees_url(base), FEED, slug + "-committees")
        committees = ukc.parse_committees(raw)
    except FetchError as exc:
        return meetings, moments, ["{0}: committees unreadable ({1})".format(slug, exc)]
    if not committees:
        # an empty list is a gap, not a quiet council: Surrey's host answered a bot-check page, not the service
        return meetings, moments, ["{0}: no committees in the service's answer ({1} bytes{2})".format(
            slug, len(raw or ""), ", a bot check" if re.search(r"incapsula|captcha|cf-chl|just a moment", raw or "",
                                                               re.I) else "")]
    today = datetime.date.today()
    for com in [c for c in committees if ukc.wanted(c) and ours(council, c)]:
        if time.monotonic() - started > budget_s:
            gaps.append("{0}: stopped at its {1} s budget; the next run carries on".format(slug, budget_s))
            break
        try:
            refs = ukc.parse_meetings(client.get_text(
                ukc.meetings_url(base, com.id, since, until), FEED,
                "{0}-c{1}-{2}".format(slug, com.id, since.isoformat())))
        except FetchError as exc:
            gaps.append("{0}: {1} meetings unreadable ({2})".format(slug, com.title, exc))
            continue
        for ref in refs:
            day = datetime.date.fromisoformat(ref.date)
            if day > today or (slug, ref.id) in done:
                continue
            try:
                meeting = ukc.parse_meeting(client.get_text(
                    ukc.meeting_url(base, ref.id), FEED, "{0}-m{1}".format(slug, ref.id)))
            except FetchError as exc:
                gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, ref.id, exc))
                continue
            if meeting is None:
                gaps.append("{0}: meeting {1} answered no meeting".format(slug, ref.id))
                continue
            has_minutes = meeting.minutes_published or any(i.minute for i in meeting.items)
            found = moments_for(council, meeting, com, tax, wl) if has_minutes else []
            moments.extend(found)
            meetings.append(dict(
                council=slug, meeting_id=meeting.id, committee_id=com.id, committee=com.title,
                dated=meeting.date or ref.date, webcast=int(meeting.webcast or ref.webcast),
                minutes_published=int(bool(has_minutes)), items=len(meeting.items),
                moments=len(found), url=ukc.public_meeting_url(base, com.id, meeting.id)))
    return meetings, moments, gaps


def already_read(conn, oldest):
    """(council, meeting) pairs that need no reading: minutes read, or the
    meeting is past the age at which we stop asking for them."""
    cutoff = (datetime.date.today() - datetime.timedelta(days=RECHECK_DAYS)).isoformat()
    rows = conn.execute(
        "SELECT council, meeting_id FROM uk_council_meetings WHERE dated >= ? AND "
        "(minutes_published = 1 OR dated < ?)", (oldest, cutoff)).fetchall()
    return {(c, int(m)) for c, m in rows}


def save(conn, meetings, moments, now):
    for m in meetings:
        conn.execute(
            "INSERT INTO uk_council_meetings (council, meeting_id, committee_id, committee, dated, webcast, "
            "minutes_published, items, moments, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(council, meeting_id) DO UPDATE SET committee_id=excluded.committee_id, "
            "committee=excluded.committee, dated=excluded.dated, webcast=excluded.webcast, "
            "minutes_published=excluded.minutes_published, items=excluded.items, moments=excluded.moments, "
            "url=excluded.url, last_seen=excluded.last_seen",
            (m["council"], m["meeting_id"], m["committee_id"], m["committee"], m["dated"], m["webcast"],
             m["minutes_published"], m["items"], m["moments"], m["url"], now, now))
    cols = ("moment_id", "council", "council_name", "body", "meeting_id", "meeting_date", "item_title",
            "source_kind", "source_url", "speaker", "party", "role", "quote", "areas", "matched_terms",
            "video_url", "start_seconds")
    for mo in moments:
        conn.execute(
            "INSERT INTO uk_council_moments ({0}, first_seen, last_seen) VALUES ({1}) "
            "ON CONFLICT(moment_id) DO UPDATE SET {2}, last_seen=excluded.last_seen".format(
                ", ".join(cols), ",".join("?" * (len(cols) + 2)),
                ", ".join("{0}=excluded.{0}".format(c) for c in cols[1:])),
            tuple(mo[c] for c in cols) + (now, now))
    conn.commit()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=21, help="look back this many days (default 21)")
    ap.add_argument("--from", dest="date_from", help="YYYY-MM-DD (a backfill)")
    ap.add_argument("--to", dest="date_to", help="YYYY-MM-DD (default today)")
    ap.add_argument("--only", help="comma list of council slugs")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--budget-seconds", type=int, default=900, help="per council")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true", help="print the moments, write nothing")
    ap.add_argument("--gaps-ok", action="store_true", help="exit 0 even when a council failed")
    args = ap.parse_args(argv)

    until = datetime.date.fromisoformat(args.date_to) if args.date_to else datetime.date.today()
    since = (datetime.date.fromisoformat(args.date_from) if args.date_from
             else until - datetime.timedelta(days=args.days))
    councils = load_councils()
    if args.only:
        want = set(args.only.split(","))
        councils = [c for c in councils if c["slug"] in want]
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(os.path.join(ROOT, "data", "raw"))
    conn = None if args.dry_run else db.init_db(db.connect(args.db))
    done = already_read(conn, since.isoformat()) if conn is not None else set()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("uk-councils: {0} council(s), {1} to {2}".format(len(councils), since, until))
    totals = dict(councils=0, meetings=0, minutes=0, moments=0, failed=0)
    all_gaps = []
    with concurrent.futures.ThreadPoolExecutor(max(1, args.workers)) as pool:
        futures = {pool.submit(read_council, client, c, since, until, done, tax, wl, args.budget_seconds): c
                   for c in councils}
        for fut in concurrent.futures.as_completed(futures):
            c = futures[fut]
            try:
                meetings, moments, gaps = fut.result()
            except Exception as exc:  # one council's surprise must not stop the rest
                meetings, moments, gaps = [], [], ["{0}: {1!r}".format(c["slug"], exc)]
            totals["councils"] += 1
            totals["meetings"] += len(meetings)
            totals["minutes"] += sum(m["minutes_published"] for m in meetings)
            totals["moments"] += len(moments)
            if gaps:
                totals["failed"] += 1
                all_gaps.extend(gaps)
            if args.dry_run:
                for mo in moments:
                    print("  {0} {1} | {2} | {3} ({4}) | {5}".format(
                        mo["meeting_date"], mo["council"], mo["body"], mo["speaker"], mo["party"],
                        mo["quote"][:160]))
            elif meetings or moments:
                save(conn, meetings, moments, now)
            print("  {0}: {1} meeting(s), {2} moment(s){3}".format(
                c["slug"], len(meetings), len(moments), "  [gap] " + "; ".join(gaps)[:300] if gaps else ""))
    if conn is not None and all_gaps:
        db.record_gaps(conn, FEED, all_gaps)
    print("uk-councils: {councils} council(s) read, {meetings} meeting(s), {minutes} with minutes, "
          "{moments} moment(s) on our ground, {failed} council(s) with gaps".format(**totals))
    return 3 if (all_gaps and not args.gaps_ok) else 0


if __name__ == "__main__":
    sys.exit(main())
