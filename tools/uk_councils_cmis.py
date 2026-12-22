"""UK councils on CMIS: read new minutes, motions and written answers, keep the moments on our ground.

    python3 tools/uk_councils_cmis.py                     # the daily run: last 21 days
    python3 tools/uk_councils_cmis.py --from 2024-01-01   # a backfill
    python3 tools/uk_councils_cmis.py --only birmingham --dry-run

The second platform after Modern.gov (tools/uk_councils_pull.py), 22 December 2026: Birmingham first, then the
other CMIS councils. Which councils, and where their calendar is, comes from config/uk_councils_overrides.yaml
(platform: cmis, cmis_meetings: <.../Meetings.aspx>). src/ingest/uk_councils_cmis.py explains the pages.

For each council: the calendar month by month back to the window's start; each meeting worth reading (the same
committees as Modern.gov: council, cabinet, scrutiny, health, children, schools...) that has happened and has
not been read; its page (the calendar's own click postback); and its minutes, motions, amendments and written
questions and answers (PDFs, pdftotext) through the issue filter. Moments go in uk_council_moments and meetings
in uk_council_meetings, as the Modern.gov reader writes them, so the James Bot alerts and the staff site's
Sitting alerts page read both alike.
"""

from __future__ import annotations

import argparse
import datetime
import http.cookiejar
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import yaml  # noqa: E402

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient, tls_context  # noqa: E402
from src.ingest import uk_councils as ukc  # noqa: E402
from src.ingest import uk_councils_cmis as cmis  # noqa: E402
import uk_councils_pull as pull  # noqa: E402

FEED = "uk-councils"
MOMENTS_PER_DOC = 6
MAX_MONTHS = 40
EMPTY_MONTHS = 3      # empty calendar months in a row before the walk back stops


def load_councils(path=pull.CONFIG, overrides=pull.OVERRIDES):
    """Councils marked platform: cmis with a cmis_meetings address (config plus overrides)."""
    with open(path, encoding="utf-8") as fh:
        rows = {r["slug"]: r for r in (yaml.safe_load(fh) or {}).get("councils") or []}
    extra = {}
    if overrides and os.path.exists(overrides):
        with open(overrides, encoding="utf-8") as fh:
            extra = (yaml.safe_load(fh) or {}).get("councils") or {}
    out = []
    for slug, add in extra.items():
        row = dict(rows.get(slug) or {"slug": slug, "name": slug}, **(add or {}))
        if row.get("platform") == "cmis" and row.get("cmis_meetings") and not row.get("disabled"):
            out.append(row)
    return out


def wanted(title):
    return ukc.wanted(ukc.Committee(id=0, title=title))


def pdf_text(raw):
    """Text of a PDF in reading order (pdftotext); "" when it is not a PDF or cannot be read."""
    if not raw or not raw[:5].startswith(b"%PDF"):
        return ""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        try:
            got = subprocess.run(["pdftotext", "-enc", "UTF-8", fh.name, "-"], capture_output=True, timeout=120)
            if got.returncode == 0:
                return got.stdout.decode("utf-8", "replace")
        except (OSError, subprocess.TimeoutExpired):
            pass
    try:
        import io
        import pypdf
        return "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(io.BytesIO(raw)).pages)
    except Exception:                                       # noqa: BLE001
        return ""


def paragraphs(text):
    """pdftotext breaks every line: join the lines of a paragraph, keep the blank lines between paragraphs, drop
    page furniture (form feeds, lone page numbers)."""
    text = (text or "").replace("\f", "\n\n")
    text = re.sub(r"(?m)^\s*(?:Page \d+ of \d+|\d{1,3})\s*$", "", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


_ASKER = re.compile(r"\bFROM COUNCILLOR ((?:[A-Z][A-Z'’-]+ ?){1,4})")


def asker_in(passage):
    """The councillor a written question is from ("... FROM COUNCILLOR ROBERT ALDEN"), in title case."""
    m = _ASKER.search(passage)
    return " ".join(w.capitalize() for w in m.group(1).split()) if m else None


def moment_rows(council, appt, title, page_url, webcast, doc, text, tax, wl):
    """Moments from one document's text. The id is the passage's, not the meeting's: a meeting's minutes come
    round again in the next meeting's pack, and must not be counted twice."""
    out = []
    picked = [(m.passage, m.result) for m in filt.match_passages(tax, wl, text, title="") if m.result.issue_areas]
    picked.sort(key=lambda pr: (-(1 if pr[1].tier == 1 else 0),
                                -len(pr[1].matched_terms + pr[1].watchlist_hits)))
    for passage, res in picked[:MOMENTS_PER_DOC]:
        office, named = ukc.office_in(passage)
        speaker = named or (None if office else (asker_in(passage) or ukc.speaker_in(passage, passage)))
        terms = []
        for t in list(res.matched_terms) + list(res.watchlist_hits):
            if t not in terms:
                terms.append(t)
        out.append(dict(
            moment_id=ukc.moment_id(council["slug"], 0, "cmis", passage),
            council=council["slug"], council_name=council["name"], body=title,
            meeting_id=appt.id, meeting_date=appt.date, item_title=doc.title,
            source_kind="minutes", source_url=doc.url or page_url,
            speaker=("Councillor " + speaker) if speaker else None, party=None, role=office or None,
            quote=ukc.quote_of(passage), areas=json.dumps(sorted(res.issue_areas)),
            matched_terms=json.dumps(terms), video_url=webcast, start_seconds=None))
    return out


def make_client():
    jar = http.cookiejar.CookieJar()
    return HttpClient(os.path.join(ROOT, "data", "raw"), max_retries=1,
                      opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=tls_context()),
                                                         urllib.request.HTTPCookieProcessor(jar)))


def read_council(client, council, since, until, done, tax, wl, budget_s, log=print):
    slug = council["slug"]
    url = council["cmis_meetings"]
    started = time.monotonic()
    today = datetime.date.today()
    last = min(until, today)
    meetings, moments, gaps = [], [], []
    try:
        page = client.get_text(url, FEED, slug + "-cmis-calendar", archive=False)
    except FetchError as exc:
        return meetings, moments, ["{0}: calendar unreadable ({1})".format(slug, exc)]
    if cmis.month_picker(page) and not cmis.scheduler(page):
        return read_list_view(client, council, page, since, last, done, tax, wl, budget_s, started)
    seen = set()
    empty, cursor = 0, last
    for _month in range(MAX_MONTHS):
        target = cmis.scheduler(page)
        appts = cmis.appointments(page)
        if not target:
            gaps.append("{0}: no calendar on the meetings page".format(slug))
            break
        fields = cmis.form_fields(page)
        for appt in sorted(appts, key=lambda a: a.date, reverse=True):
            if appt.id in seen:
                continue
            seen.add(appt.id)
            day = datetime.date.fromisoformat(appt.date)
            if day > last or day < since or (slug, appt.id) in done or not wanted(appt.title):
                continue
            if time.monotonic() - started > budget_s:
                gaps.append("{0}: stopped at its {1} s budget; the next run carries on".format(slug, budget_s))
                return meetings, moments, gaps
            try:
                answer = client.post_form(url, dict(fields, __EVENTTARGET=target,
                                                    __EVENTARGUMENT=cmis.click_argument(appt)),
                                          FEED, "{0}-m{1}".format(slug, appt.id))
            except FetchError as exc:
                gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, appt.id, exc))
                continue
            mp = cmis.parse_meeting_page(answer, url)
            if mp is None:
                gaps.append("{0}: meeting {1} gave no meeting page".format(slug, appt.id))
                continue
            page_url = cmis.meeting_url(url, answer) or url
            found, read = [], cmis.docs_to_read(mp.docs)
            for doc in read:
                try:
                    raw = client.get_bytes(doc.url, FEED, "{0}-m{1}-doc".format(slug, appt.id))
                except FetchError as exc:
                    gaps.append("{0}: a document of meeting {1} unreadable ({2})".format(slug, appt.id, exc))
                    continue
                found.extend(moment_rows(council, appt, appt.title, page_url, mp.webcast, doc,
                                         paragraphs(pdf_text(raw)), tax, wl))
            moments.extend(found)
            meetings.append(dict(
                council=slug, meeting_id=appt.id, committee_id=mp.committee_id, committee=appt.title,
                dated=appt.date, webcast=int(bool(mp.webcast)), minutes_published=int(bool(read)),
                items=len(mp.docs), moments=len(found), url=page_url))
        oldest = min((a.date for a in appts), default=None)
        if oldest is None:
            # a month with no meetings (Midlothian has none in July) is a recess, not the end of the calendar:
            # step on, counting the months, and stop only after EMPTY_MONTHS empty ones in a row
            empty += 1
            cursor = (cursor.replace(day=1) - datetime.timedelta(days=1)) if cursor else None
            if empty >= EMPTY_MONTHS or cursor is None or cursor < since:
                break
        else:
            empty, cursor = 0, datetime.date.fromisoformat(oldest)
            if oldest <= since.isoformat():
                break
        try:
            page = client.post_form(url, dict(fields, __EVENTTARGET=target, __EVENTARGUMENT=cmis.PREVIOUS),
                                    FEED, slug + "-cmis-calendar-prev")
        except FetchError as exc:
            gaps.append("{0}: the month before {1} unreadable ({2})".format(slug, oldest, exc))
            break
    return meetings, moments, gaps


def read_list_view(client, council, page, since, last, done, tax, wl, budget_s, started):
    """CMIS sites that list a month's meetings in a grid: turn the month picker back a month at a time and
    open each meeting's own page."""
    slug, url = council["slug"], council["cmis_meetings"]
    meetings, moments, gaps = [], [], []
    picker = cmis.month_picker(page)
    year, month = last.year, last.month
    for _month in range(MAX_MONTHS):
        if datetime.date(year, month, 1) < since.replace(day=1):
            break
        try:
            page = client.post_form(url, cmis.month_fields(cmis.form_fields(page), picker, year, month),
                                    FEED, "{0}-cmis-list-{1}-{2:02d}".format(slug, year, month))
        except FetchError as exc:
            gaps.append("{0}: the list for {1}-{2:02d} unreadable ({3})".format(slug, year, month, exc))
            break
        for appt in cmis.list_rows(page, url):
            day = datetime.date.fromisoformat(appt.date)
            if (day.year, day.month) != (year, month):
                continue
            if day > last or day < since or (slug, appt.id) in done or not wanted(appt.title):
                continue
            if time.monotonic() - started > budget_s:
                gaps.append("{0}: stopped at its {1} s budget; the next run carries on".format(slug, budget_s))
                return meetings, moments, gaps
            try:
                answer = client.get_text(appt.url, FEED, "{0}-m{1}".format(slug, appt.id))
            except FetchError as exc:
                gaps.append("{0}: meeting {1} unreadable ({2})".format(slug, appt.id, exc))
                continue
            mp = cmis.parse_meeting_page(answer, appt.url)
            if mp is None:
                gaps.append("{0}: meeting {1} gave no meeting page".format(slug, appt.id))
                continue
            found, read = [], cmis.docs_to_read(mp.docs)
            for doc in read:
                try:
                    raw = client.get_bytes(doc.url, FEED, "{0}-m{1}-doc".format(slug, appt.id))
                except FetchError as exc:
                    gaps.append("{0}: a document of meeting {1} unreadable ({2})".format(slug, appt.id, exc))
                    continue
                found.extend(moment_rows(council, appt, appt.title, appt.url, mp.webcast, doc,
                                         paragraphs(pdf_text(raw)), tax, wl))
            moments.extend(found)
            meetings.append(dict(
                council=slug, meeting_id=appt.id, committee_id=mp.committee_id, committee=appt.title,
                dated=appt.date, webcast=int(bool(mp.webcast)), minutes_published=int(bool(read)),
                items=len(mp.docs), moments=len(found), url=appt.url))
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    return meetings, moments, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("--only", help="comma list of council slugs")
    ap.add_argument("--budget-seconds", type=int, default=1800, help="per council")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gaps-ok", action="store_true")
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
    conn = None if args.dry_run else db.init_db(db.connect(args.db))
    done = pull.already_read(conn, since.isoformat()) if conn is not None else set()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("uk-councils cmis: {0} council(s), {1} to {2}".format(len(councils), since, until))
    all_gaps, tot = [], dict(meetings=0, minutes=0, moments=0)
    for c in councils:
        try:
            meetings, moments, gaps = read_council(make_client(), c, since, until, done, tax, wl, args.budget_seconds)
        except Exception as exc:                            # noqa: BLE001  one council must not stop the rest
            meetings, moments, gaps = [], [], ["{0}: {1!r}".format(c["slug"], exc)]
        tot["meetings"] += len(meetings)
        tot["minutes"] += sum(m["minutes_published"] for m in meetings)
        tot["moments"] += len(moments)
        all_gaps.extend(gaps)
        if args.dry_run:
            for mo in moments:
                print("  {0} {1} | {2} | {3} | {4} | {5}".format(
                    mo["meeting_date"], mo["council"], mo["body"], mo["item_title"][:50], mo["speaker"],
                    mo["quote"][:160]))
        elif meetings or moments:
            pull.save(conn, meetings, moments, now)
        print("  {0}: {1} meeting(s), {2} moment(s){3}".format(
            c["slug"], len(meetings), len(moments), "  [gap] " + "; ".join(gaps)[:300] if gaps else ""))
    if conn is not None and all_gaps:
        db.record_gaps(conn, FEED, all_gaps)
    print("uk-councils cmis: {meetings} meeting(s), {minutes} with papers read, {moments} moment(s) on our "
          "ground, {0} gap(s)".format(len(all_gaps), **tot))
    return 3 if (all_gaps and not args.gaps_ok) else 0


if __name__ == "__main__":
    sys.exit(main())
