"""UK councils with only web pages for their meetings: read new minutes, keep the moments on our ground.

    python3 tools/uk_councils_pages.py                     # the daily run: last 21 days
    python3 tools/uk_councils_pages.py --from 2024-01-01   # a backfill (as far back as the list pages go)
    python3 tools/uk_councils_pages.py --only causeway-coast-and-glens --dry-run

22 December 2026, the fourth way in after Modern.gov, CMIS and Glasgow's pages. Councils and their list pages
are in config/uk_councils_overrides.yaml (platform: pages); src/ingest/uk_councils_pages.py explains the reading.
The committees, papers and moments are as the other readers have them.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import yaml  # noqa: E402
from urllib.parse import unquote  # noqa: E402

from src import db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.ingest import uk_councils_cmis as cmis  # noqa: E402
from src.ingest import uk_councils_pages as pages  # noqa: E402
import uk_councils_cmis as cmis_tool  # noqa: E402
import uk_councils_pull as pull  # noqa: E402

FEED = "uk-councils"


MAX_LIST_PAGES = 200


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
        if row.get("platform") == "pages" and (row.get("pages_list") or row.get("pages_months") or row.get("qualigraf") or row.get("tribe") or row.get("ical") or row.get("pages_sitemap")) and (row.get("pages_meeting") or
                                                                       row.get("pages_flat") or row.get("pages_rows") or row.get("pages_headings") or row.get("pages_entries") or row.get("qualigraf") or row.get("tribe") or row.get("ical") or
                                                                       row.get("pages_codes")) \
                and not row.get("disabled"):
            out.append(row)
    return out


def list_urls(council, since, last):
    """The council's list pages. pages_months: a month-archive address ("...?month={m}&year={y}"), one page for
    each month of the window (Clackmannanshire), newest first."""
    fmt = council.get("pages_months")
    if not fmt:
        return council["pages_list"]
    out, y, m = [], last.year, last.month
    while (y, m) >= (since.year, since.month):
        out.append(fmt.format(m=m, y=y))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return out


LATER_AHEAD_DAYS = 21   # a coming meeting's papers (with the last meeting's minutes) are up a week or two before it


def later_minutes(client, council, refs, since, last, gaps):
    """{meeting url: [(title, url)]} for councils whose minutes are papers of a later meeting."""
    slug = council["slug"]
    out = {m.url: [] for m in refs.values()}
    own, copies = set(), {}
    by_day = {}
    for m in refs.values():
        by_day.setdefault(m.date, []).append(m)
    ahead = last + datetime.timedelta(days=LATER_AHEAD_DAYS)
    for ref in sorted(refs.values(), key=lambda m: m.date, reverse=True):
        day = datetime.date.fromisoformat(ref.date)
        if day > ahead or day < since:
            continue
        try:
            papers = pages.parse_papers(client.get_text(ref.url, FEED, "{0}-m{1}".format(slug, ref.id)), ref.url,
                                        council.get("pages_doc"), council.get("pages_doc_skip"))
        except FetchError as exc:
            gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, ref.url, exc))
            continue
        for title, url in papers:
            if not re.search(r"[mn]inute", title, re.I):
                # a motion or question paper is the meeting's own
                if day <= last and (title, url) not in out[ref.url]:
                    out[ref.url].append((title, url))
                continue
            target = None
            held = pages.uk_date(title)
            if held and held in by_day:
                target = ([m for m in by_day[held] if m.title == ref.title] or by_day[held])[0]
            elif not held and re.search(r"previous meeting", title, re.I):
                # East Staffordshire: "CL 260928 03 Minutes of the previous meeting": the same committee's last
                earlier = [m for m in refs.values() if m.title == ref.title and m.date < ref.date]
                target = max(earlier, key=lambda m: m.date) if earlier else None
            if target is not None and (title, url) not in out[target.url]:
                out[target.url].append((title, url))
                if target.url == ref.url:
                    own.add(target.url)
                else:
                    copies.setdefault(target.url, []).append((title, url))
    # a meeting whose own page carries its minutes keeps those, not the copy put up later for approval (Rossendale)
    for url in own:
        out[url] = [p for p in out[url] if p not in copies.get(url, [])]
    return out


def read_council(client, council, since, until, done, tax, wl, budget_s):
    slug = council["slug"]
    started = time.monotonic()
    last = min(until, datetime.date.today())
    meetings, moments, gaps, refs, flat = [], [], [], {}, {}
    host = council.get("qualigraf")
    if host:
        # Qualigraf (Canterbury): one JSON list per month of the window
        y, mo = last.year, last.month
        while (y, mo) >= (since.year, since.month):
            url = "{0}/vji/public/agenda/agendaview/action=datalist/yr={1}/mn={2}".format(host.rstrip("/"), y, mo)
            try:
                for m in pages.qualigraf_list(client.get_text(url, FEED, "{0}-list-{1}-{2}".format(slug, y, mo),
                                                              archive=False), host):
                    refs.setdefault(m.url, m)
            except (FetchError, ValueError) as exc:
                gaps.append("{0}: list {1} unreadable ({2})".format(slug, url, exc))
            y, mo = (y, mo - 1) if mo > 1 else (y - 1, 12)
    tribe = council.get("tribe")
    if tribe:
        # WordPress Events Calendar (North East Lincolnshire): the events API, 50 meetings a page
        url = "{0}/wp-json/tribe/events/v1/events?start_date={1}&end_date={2}&per_page=50".format(
            tribe.rstrip("/"), since.isoformat(), last.isoformat())
        for k in range(MAX_LIST_PAGES):
            try:
                found, url = pages.tribe_events(client.get_text(url, FEED, "{0}-list{1}".format(slug, k),
                                                                archive=False))
            except (FetchError, ValueError) as exc:
                gaps.append("{0}: list {1} unreadable ({2})".format(slug, url, exc))
                break
            for m, docs in found:
                refs.setdefault(m.url, m)
                flat[m.url] = docs
            if not url:
                break
    feeds = council.get("ical") or {}
    for n, (url, name) in enumerate(feeds.items()):
        # iCalendar feeds, one per committee: {feed url: committee title} (Orkney)
        try:
            for m in pages.ical_events(client.get_text(url, FEED, "{0}-ical{1}".format(slug, n), archive=False),
                                       name):
                refs.setdefault(m.url, m)
        except FetchError as exc:
            gaps.append("{0}: feed {1} unreadable ({2})".format(slug, url, exc))
    sitemap = council.get("pages_sitemap")
    if sitemap:
        # every meeting page from the site's sitemap, those in the window's months; the day comes from the page
        try:
            for m in pages.sitemap_meetings(client.get_text(sitemap, FEED, "{0}-sitemap".format(slug), archive=False),
                                            council["pages_meeting"]):
                if since.replace(day=1).isoformat() <= m.date <= last.isoformat():
                    refs.setdefault(m.url, m)
        except FetchError as exc:
            gaps.append("{0}: sitemap {1} unreadable ({2})".format(slug, sitemap, exc))
    for n, url in enumerate([] if host or tribe or feeds or sitemap else list_urls(council, since, last)):
        if council.get("pages_codes"):
            # one page of every committee's minutes, the committee a code in the file name: {code: committee}
            try:
                for m, docs in pages.parse_coded(client.get_text(url, FEED, "{0}-list{1}".format(slug, n),
                                                                 archive=False), url, council["pages_codes"]):
                    refs.setdefault(m.url, m)
                    flat[m.url] = docs
            except FetchError as exc:
                gaps.append("{0}: list {1} unreadable ({2})".format(slug, url, exc))
            continue
        if council.get("pages_entries"):
            # one directory page naming every document; minutes found by their entry names (East Riding)
            try:
                for m in pages.parse_entries(client.get_text(url, FEED, "{0}-list{1}".format(slug, n),
                                                             archive=False), url):
                    refs.setdefault(m.url, m)
            except FetchError as exc:
                gaps.append("{0}: list {1} unreadable ({2})".format(slug, url, exc))
            continue
        if council.get("pages_headings"):
            # one page with every meeting under its own heading and its papers below (Stratford-on-Avon)
            try:
                for m, docs in pages.parse_headings(client.get_text(url, FEED, "{0}-list{1}".format(slug, n),
                                                                    archive=False), url, council.get("pages_doc")):
                    refs.setdefault(m.url, m)
                    flat[m.url] = docs
            except FetchError as exc:
                gaps.append("{0}: list {1} unreadable ({2})".format(slug, url, exc))
            continue
        if council.get("pages_rows"):
            # one table of past meetings, a row each with its papers (Mid and East Antrim)
            try:
                for m, docs in pages.parse_rows(client.get_text(url, FEED, "{0}-list{1}".format(slug, n),
                                                                archive=False), url, council.get("pages_doc"),
                                                (council.get("pages_titles") or {}).get(url)):
                    refs.setdefault(m.url, m)
                    flat[m.url] = docs
            except FetchError as exc:
                gaps.append("{0}: list {1} unreadable ({2})".format(slug, url, exc))
            continue
        if council.get("pages_flat"):
            # one page per committee with every meeting's papers on it: {url: committee title}
            try:
                for m, docs in pages.parse_flat(client.get_text(url, FEED, "{0}-list{1}".format(slug, n),
                                                                archive=False), url, council["pages_flat"][url],
                                                     council.get("pages_doc")):
                    refs.setdefault(m.url, m)
                    flat[m.url] = docs
            except FetchError as exc:
                gaps.append("{0}: list {1} unreadable ({2})".format(slug, url, exc))
            continue
        # pages_more: the list's further pages ("?page={n}"), read until a page is older than the window or empty
        more = council.get("pages_more")
        listed_seen = set()
        for k in range(MAX_LIST_PAGES if more else 1):
            page_url = url if k == 0 else url + more.format(n=k, n1=k + 1)
            try:
                # listed unfiltered: the walk goes on while a page holds anything new, even when every meeting
                # on it is a skipped committee (a page of planning meetings is not the end of the list)
                listed = pages.parse_list(client.get_text(page_url, FEED, "{0}-list{1}-{2}".format(slug, n, k),
                                                          archive=False),
                                          page_url, council["pages_meeting"], None,
                                          council.get("pages_near", 0), bool(council.get("pages_yymmdd")))
            except FetchError as exc:
                gaps.append("{0}: list {1} unreadable ({2})".format(slug, page_url, exc))
                break
            skip = council.get("pages_skip")
            found = [m for m in listed if not (skip and re.search(skip, m.url, re.I))]
            if (council.get("pages_titles") or {}).get(url):
                # the list's links are bare dates (Dundee): the committee's name comes from the config
                found = [dataclasses.replace(m, title=council["pages_titles"][url]) for m in found]
            if council.get("pages_is_doc"):
                # each listed link is itself the minutes file (Stafford's "Minutes - Cabinet 12 November 2026 (pdf)")
                found = [dataclasses.replace(m, title=pages.doc_link_title(m.title)) for m in found]
                for m in found:
                    flat.setdefault(m.url, [(m.title + " minutes", m.url)])
            fresh = [m for m in listed if m.url not in listed_seen]
            listed_seen.update(m.url for m in listed)
            for m in found:
                refs.setdefault(m.url, m)
            # stop once a page holds nothing new, or nothing new inside the window (lists are not always in
            # strict date order: Lisburn's pages mix in older meetings)
            if not fresh or max(m.date for m in fresh) < since.isoformat():
                break
    if council.get("pages_minutes_later"):
        # a meeting's minutes are put up at a later meeting (Angus: "Minute of Meeting of 12 March 2026" on the
        # 25 June page): read each meeting page in the window and file every minutes paper under the meeting
        # its title dates, the same committee first
        flat.update(later_minutes(client, council, refs, since, last, gaps))
    for ref in sorted(refs.values(), key=lambda m: m.date, reverse=True):
        day = datetime.date.fromisoformat(ref.date)
        # a meeting before the window whose minutes a meeting in it has just put up is read too (pages_minutes_later)
        early = day < since and not (council.get("pages_minutes_later") and flat.get(ref.url)) and not sitemap
        if day > last or early or (slug, ref.id) in done or not cmis_tool.wanted(ref.title):
            continue
        if time.monotonic() - started > budget_s:
            gaps.append("{0}: stopped at its {1} s budget; the next run carries on".format(slug, budget_s))
            break
        if council.get("pages_self") or host:
            try:
                if host:
                    text = pages.qualigraf_text(client.get_text(
                        "{0}/vji/public/agenda/agendaview/action=detaildata/ag={1}".format(
                            host.rstrip("/"), ref.url.rsplit("/", 1)[-1]), FEED, "{0}-m{1}".format(slug, ref.id)))
                else:
                    text = pages.page_text(client.get_text(ref.url, FEED, "{0}-m{1}".format(slug, ref.id)))
            except (FetchError, ValueError) as exc:
                gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, ref.url, exc))
                continue
            appt = cmis.Appointment(id=ref.id, internal="", date=ref.date, time="", title=ref.title)
            found = cmis_tool.moment_rows(council, appt, ref.title, ref.url, None,
                                          cmis.Doc(ref.title + " minutes", ref.url), text, tax, wl)
            moments.extend(found)
            meetings.append(dict(council=slug, meeting_id=ref.id, committee_id=None, committee=ref.title,
                                 dated=ref.date, webcast=0, minutes_published=int(bool(text)), items=1,
                                 moments=len(found), url=ref.url))
            continue
        try:
            page = None if ref.url in flat else client.get_text(ref.url, FEED, "{0}-m{1}".format(slug, ref.id))
            papers = flat[ref.url] if ref.url in flat else pages.parse_papers(
                page, ref.url, council.get("pages_doc"), council.get("pages_doc_skip"))
        except FetchError as exc:
            gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, ref.url, exc))
            continue
        if sitemap:
            # the sitemap gave the month; the page gives the day
            held = pages.meeting_page_date(page or "", council.get("pages_date_label", "Date"))
            if not held or held < since.isoformat() or held > last.isoformat():
                continue
            ref = dataclasses.replace(ref, date=held)
        if council.get("pages_doc_own"):
            # only the meeting's own minutes: their address carries the meeting's own stem ("26-07-09"); the
            # earlier meeting's minutes, put up for approval, carry theirs (Vale of Glamorgan)
            stem = ref.url.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            papers = [(t, u) for t, u in papers if "/" + stem + "/" in unquote(u)]
        appt = cmis.Appointment(id=ref.id, internal="", date=ref.date, time="", title=ref.title)
        found = []
        for title, url in papers:
            try:
                raw = client.get_bytes(url, FEED, "{0}-m{1}-doc".format(slug, ref.id))
            except FetchError as exc:
                gaps.append("{0}: a paper of {1} unreadable ({2})".format(slug, ref.url, exc))
                continue
            found.extend(cmis_tool.moment_rows(council, appt, ref.title, ref.url, None, cmis.Doc(title, url),
                                               cmis_tool.paragraphs(cmis_tool.pdf_text(raw)) or pages.docx_text(raw),
                                               tax, wl))
        moments.extend(found)
        meetings.append(dict(council=slug, meeting_id=ref.id, committee_id=None, committee=ref.title,
                             dated=ref.date, webcast=0, minutes_published=int(bool(papers)), items=len(papers),
                             moments=len(found), url=ref.url))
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
    print("uk-councils pages: {0} council(s), {1} to {2}".format(len(councils), since, until))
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
    print("uk-councils pages: {meetings} meeting(s), {moments} moment(s) on our ground, {0} gap(s)".format(
        len(all_gaps), **tot))
    return 3 if (all_gaps and not args.gaps_ok) else 0


if __name__ == "__main__":
    sys.exit(main())
