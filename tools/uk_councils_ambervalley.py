"""Amber Valley Borough Council: read new minutes from its democracy web service, keep the moments on our ground.

    python3 tools/uk_councils_ambervalley.py --dry-run

22 December 2026. The council's committee pages are filled by a public JSON service
(info.ambervalley.gov.uk/WebServices/AVBCFeeds/DemocracyJSON.asmx): GetCommittees (publicOnly=true),
GetMeetingsByCommitteeRef, GetCommitteeDocs, and StreamCommitteeDoc, the form the page posts to open a paper.
Only documents marked public (confidential false) are read, with no sign-in. A meeting's own minutes are the
document whose agenda number or title says "Minutes" and whose title names this meeting. Committees and
moments as the CMIS reader's (tools/uk_councils_cmis.py).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.ingest import uk_councils_cmis as cmis  # noqa: E402
from src.ingest.uk_councils_pages import uk_date  # noqa: E402
import uk_councils_cmis as cmis_tool  # noqa: E402
import uk_councils_pull as pull  # noqa: E402

FEED = "uk-councils"
COUNCIL = {"slug": "amber-valley", "name": "Amber Valley Borough Council", "nation": "England"}
SERVICE = "https://info.ambervalley.gov.uk/WebServices/AVBCFeeds/DemocracyJSON.asmx/"
PAGE = "https://www.ambervalley.gov.uk/council/committees-and-meetings/committee-documents/?MeetingRef={0}"


def own_minutes(docs, day):
    """The meeting's own minutes among its papers: public, called minutes, and dated this meeting
    (a meeting's papers also carry the last meeting's minutes, for approval)."""
    out = []
    for d in docs or []:
        if d.get("confidential") or (d.get("contentType") or "").lower() != "application/pdf":
            continue
        label = " ".join([d.get("docAgendaNum") or "", d.get("documentTitle") or "", d.get("fileName") or ""])
        if not re.search(r"\bminutes?\b", label, re.I):
            continue
        held = re.search(r"held on (\d{1,2} \w+ 20\d\d)", d.get("documentTitle") or "", re.I)
        named = uk_date(held.group(1)) if held else uk_date(
            (d.get("fileName") or "").replace("-", " "))
        if named == day:
            out.append(d)
    return out


def meetings_of(raw):
    """[(meetingRef, date, committee)] from GetMeetingsByCommitteeRef."""
    return [(str(m["meetingRef"]), (m.get("meetingDate") or "")[:10], " ".join((m.get("committeeName") or "").split()))
            for m in json.loads(raw or "[]") or [] if m.get("meetingRef") and m.get("meetingDate")]


def read(client, since, until, done, tax, wl, budget_s):
    slug = COUNCIL["slug"]
    started = time.monotonic()
    last = min(until, datetime.date.today())
    meetings, moments, gaps = [], [], []
    try:
        committees = json.loads(client.post_form(SERVICE + "GetCommittees", {"publicOnly": "true"}, FEED,
                                                 slug + "-committees"))
    except (FetchError, ValueError) as exc:
        return meetings, moments, ["{0}: committee list unreadable ({1})".format(slug, exc)]
    for com in committees:
        name = " ".join((com.get("committeeName") or "").split())
        if not cmis_tool.wanted(name):
            continue
        try:
            listed = meetings_of(client.post_form(SERVICE + "GetMeetingsByCommitteeRef",
                                                  {"committeeRef": com["committeeRef"], "sortOrder": "DESC"},
                                                  FEED, "{0}-{1}".format(slug, com["committeeRef"])))
        except (FetchError, ValueError) as exc:
            gaps.append("{0}: {1} meetings unreadable ({2})".format(slug, name, exc))
            continue
        for ref, date, title in listed:
            day = datetime.date.fromisoformat(date)
            mid = int(ref)
            if day > last or day < since or (slug, mid) in done:
                continue
            if time.monotonic() - started > budget_s:
                gaps.append("{0}: stopped at its {1} s budget; the next run carries on".format(slug, budget_s))
                return meetings, moments, gaps
            url = PAGE.format(ref)
            try:
                docs = own_minutes(json.loads(client.post_form(SERVICE + "GetCommitteeDocs",
                                                               {"meetingRef": ref, "publicOnly": "true"},
                                                               FEED, "{0}-m{1}".format(slug, ref))), date)
            except (FetchError, ValueError) as exc:
                gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, url, exc))
                continue
            appt = cmis.Appointment(id=mid, internal="", date=date, time="", title=title or name)
            found = []
            for d in docs:
                try:
                    raw = client.post_form(SERVICE + "StreamCommitteeDoc",
                                           {"docId": d["docId"], "uniqueToken": "", "authUserName": "",
                                            "committeeRef": com["committeeRef"]}, FEED,
                                           "{0}-m{1}-doc".format(slug, ref), encoding="latin-1").encode("latin-1")
                except FetchError as exc:
                    gaps.append("{0}: a paper of {1} unreadable ({2})".format(slug, url, exc))
                    continue
                if not raw.startswith(b"%PDF"):
                    continue
                found.extend(cmis_tool.moment_rows(COUNCIL, appt, title or name, url, None,
                                                   cmis.Doc(d.get("documentTitle") or "Minutes", url),
                                                   cmis_tool.paragraphs(cmis_tool.pdf_text(raw)), tax, wl))
            moments.extend(found)
            meetings.append(dict(council=slug, meeting_id=mid, committee_id=None, committee=title or name,
                                 dated=date, webcast=0, minutes_published=int(bool(docs)), items=len(docs),
                                 moments=len(found), url=url))
    return meetings, moments, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("--only", help="comma list of council slugs (only amber-valley is read here)")
    ap.add_argument("--budget-seconds", type=int, default=1800)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gaps-ok", action="store_true")
    args = ap.parse_args(argv)
    if args.only and COUNCIL["slug"] not in args.only.split(","):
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
        meetings, moments, gaps = [], [], ["amber-valley: {0!r}".format(exc)]
    if args.dry_run:
        for mo in moments:
            print("  {0} {1} | {2} | {3} | {4}".format(mo["meeting_date"], mo["council"], mo["body"], mo["speaker"],
                                                       mo["quote"][:160]))
    elif meetings or moments:
        pull.save(conn, meetings, moments, now)
    if conn is not None and gaps:
        db.record_gaps(conn, FEED, gaps)
    print("uk-councils amber-valley: {0} meeting(s), {1} moment(s) on our ground, {2} gap(s){3}".format(
        len(meetings), len(moments), len(gaps), "  [gap] " + "; ".join(gaps)[:300] if gaps else ""))
    return 3 if (gaps and not args.gaps_ok) else 0


if __name__ == "__main__":
    sys.exit(main())
