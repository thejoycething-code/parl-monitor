#!/usr/bin/env python3
"""Ireland, the week ahead: what the Dáil, the Seanad and committees have scheduled.

    python3 tools/ie_schedule.py                        # read the schedule, store it
    python3 tools/ie_schedule.py --dry-run              # fetch and parse, store nothing
    python3 tools/ie_schedule.py --file page.html       # parse a saved page (tests, repairs)
    python3 tools/ie_schedule.py --db /tmp/ie.db --raw-dir /tmp/ie-raw   # a scratch run

PHASE 2 (9 October 2026); see docs/ireland-scope.md.

THE SOURCE. The Oireachtas Open Data API has no schedule: /debates and
/questions return nothing for a future date (measured), and its swagger
lists no order paper. The keyless official source is the Oireachtas's own
"Detailed schedule" page, www.oireachtas.ie/en/detailed-schedule/, one
HTML page with a tab each for the Dáil, the Seanad and committees, from
about two weeks back to as far ahead as anything is scheduled. Its
robots.txt disallows only URLs with a query string ('/*?') and search, so
the page is read without one, once a run, through src/http.py. (The rest of
oireachtas.ie's debate and question pages answer an AWS WAF CAPTCHA, 405;
they are not used. dailbusiness.oir.ie, the Dáil's order paper app, has a
keyless JSON API at dailbusinessapi.oir.ie/api/v1/dailbusiness/items, but
on 9 October 2026 it held no business for the coming week, so there was
nothing to build a parser against: docs/ireland-scope.md lists it.)

WHEN IT IS PUBLISHED. The Seanad and committee schedules for the coming
week were up on Friday morning (9 October 2026: the Seanad's Media
Regulation Bill Committee Stage on 14 October, 27 committee meetings from
13 to 16 October). The Dáil's arrives with its Business Committee report,
later: that morning the Dáil tab said only "No business is currently
scheduled. Dáil Éireann resumes on Tuesday, 13 October 2026". The edition
says which, plainly.

KEYED ON BILL IDS. A line that links a bill ('/en/bills/bill/2026/19/')
stores that bill's key, so the line carries the bill's areas and score by
join. A line that only NAMES a bill (the Dáil tab and most committee
agendas print the title without a link) keeps the printed name in
`bill_named`, as text, and no key: nothing is joined on a title
(CLAUDE.md). Every line's own text is classified too (own_areas).

THE DÁIL'S ORDER PAPER AND ITS BUSINESS COMMITTEE (20 October 2026). The
detailed schedule reaches about a week ahead. Two more reads go further, both
the Dáil's own and keyless (dailbusinessapi.oir.ie's robots.txt is a 404, so
robots.txt sets no rule; asked every run through the guard all the same):

  * dailbusinessapi.oir.ie/api/v1/dailbusiness/items -- the JSON behind
    dailbusiness.oir.ie, the Dáil's order paper app (the empty reply of 9
    October was a recess). One request: `dailSchedule`, a day each for about
    two weeks with `isSittingDay`, its sections (Leaders' Questions, Private
    Members' Business, Government business ...) and their work items, which
    print the Dáil's own bill number ("Defence (Amendment) Bill 2026 - Bill 63
    of 26 - Second Stage": bill key 2026/63, the API's own number); and
    `upcomingThursdayBusiness`, the Business Committee's Thursday-evening
    slots about five weeks ahead (20 October 2026: 5, 12, 19 and 26 November),
    which name a bill by its title only (kept in bill_named, never joined);
  * the Business Committee report the reply links (a PDF on
    proceduralsystem.blob.core.windows.net, about 1 MB, pypdf): read only for
    the day the Dáil resumes after a recess ("the Dáil on its rising shall
    adjourn until 2 p.m. on Tuesday, 3rd November 2026"), which the JSON does
    not carry.

These fill only what the detailed schedule leaves empty: an order paper day
or a Thursday slot is stored for a Dáil date the page lists no business for,
and the page wins wherever both print the day (it is re-read every run, so a
slot the page later lists is replaced by the page's lines). The Seanad has no
such app: its schedule is still the page's alone. The Dáil and Seanad sitting
calendars (data.oireachtas.ie's provisional calendar of Dáil sittings is a
colour-coded grid PDF whose day cells carry no text) are not read.

Separation guarantee: writes ie_schedule, ie_schedule_days, the shared gaps
table and its own source_runs heartbeat ('IE schedule'). ONE WRITER AT A
TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt, ie_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402
import ie_rollcalls as roll  # noqa: E402

FEED = "ie-schedule"
HEARTBEAT = "IE schedule"
PAGE_URL = "https://www.oireachtas.ie/en/detailed-schedule/"
ORDER_PAPER = "https://dailbusinessapi.oir.ie/api/v1/dailbusiness/items"
ORDER_PAPER_PAGE = "https://dailbusiness.oir.ie/"
SITE = "https://www.oireachtas.ie"
TAXONOMY = roll.TAXONOMY
TABS = ("dail", "seanad", "committee")
TEXT_CHARS = 400
TZ = "Europe/Dublin"

_TAB = re.compile(r'<div id="(dail|seanad|committee|tv)" class="tab[^"]*"')
_DAY = re.compile(r'<div class="schedule-day js-day[^"]*"[^>]*data-day="(\d+)"')
_EVENT = re.compile(r'<div class="event">')
_TIME = re.compile(r'<div class="event-time"[^>]*>\s*([0-9]{1,2}[:.][0-9]{2})', re.S)
_BILL_LINK = re.compile(r'href="(?:https://www\.oireachtas\.ie)?/en/bills/bill/(\d{4})/(\d+)/?"')
_COMMITTEE = re.compile(r'<div class="committee-heading">.*?<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_AGENDA = re.compile(r'<div class="agenda-title"[^>]*>(.*?)</div>', re.S)
_ROOM = re.compile(r'<div class="room-name[^"]*">.*?</div>', re.S)
_WATCH = re.compile(r'<div class="c-schedule-item__watch-live">.*?</div>', re.S)
_RESUMES = re.compile(r"((?:Dáil Éireann|Seanad Éireann|The Dáil|The Seanad)[^<]{0,40}?resumes on [^<]{5,60})")
_NAMED = re.compile(r"([A-Z][\w’'(),\- ]*?\bBill,? \d{4})")
# What a committee agenda puts before a bill's name.
_NAME_LEAD = re.compile(r"^.*?(?:General Scheme of(?: the)?|Scrutiny of(?: the)?|Consideration:|: )\s*")


def text_of(markup):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", markup or "", flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return " ".join(t.replace("—", " - ").split())


def day_of(epoch):
    """The schedule's data-day (local midnight, Irish time) -> 'YYYY-MM-DD'."""
    from zoneinfo import ZoneInfo
    return datetime.datetime.fromtimestamp(int(epoch), ZoneInfo(TZ)).date().isoformat()


def _split(markup, pattern):
    """[(match, segment up to the next match)]."""
    hits = list(pattern.finditer(markup))
    return [(m, markup[m.end():hits[i + 1].start() if i + 1 < len(hits) else len(markup)])
            for i, m in enumerate(hits)]


def parse_event(chamber, seg):
    """One scheduled item: time, text, committee, bill keys, bills named."""
    time = _TIME.search(seg)
    clean = _WATCH.sub(" ", _ROOM.sub(" ", seg))
    committee = url = None
    if chamber == "committee":
        head = _COMMITTEE.search(clean)
        if head:
            url = head.group(1) if head.group(1).startswith("http") else SITE + head.group(1)
            committee = text_of(head.group(2))
        # The whole meeting: its topics, witnesses and bills, not only the
        # agenda lines (a topic often sits in the item's title instead).
        body = clean.split('<div class="event-body-committee">', 1)[-1]
        body = re.sub(r'<div class="committee-heading">.*?</div>', " ", body, count=1, flags=re.S)
        text = text_of(body)
        text = re.sub(r"\s*(?:Members View Members|View Members|Contact Contact Details|"
                      r"Contact Details)\b", " ", text)
        text = " ".join(re.sub(r"(?<![\w.])\d{1,2}[:.]\d{2}(?![\w.])", " ", text).split()) or "Meeting"
    else:
        body = clean.split('<div class="event-time"', 1)[-1]
        body = body.split(">", 1)[-1] if ">" in body else body
        text = text_of(re.sub(r"^\s*[0-9]{1,2}[:.][0-9]{2}", "", body))
    keys = []
    for y, n in _BILL_LINK.findall(seg):
        k = roll.bill_key(y, n)
        if k not in keys:
            keys.append(k)
    named = [] if keys else list(dict.fromkeys(
        _NAME_LEAD.sub("", m).strip(" -") for m in _NAMED.findall(text)))
    return {"time": time.group(1).replace(".", ":") if time else None,
            "text": text[:TEXT_CHARS], "committee": committee, "url": url,
            "bill_keys": keys, "bill_named": named}


def parse_page(markup):
    """{chamber: {date: {"items": [...], "note": str or None}}}.

    Each tab lists its days more than once (a desktop and a mobile list);
    the copy with the most items wins."""
    out = {c: {} for c in TABS}
    for tab, seg in _split(markup, _TAB):
        chamber = tab.group(1)
        if chamber not in TABS:
            continue
        for day, dseg in _split(seg, _DAY):
            date = day_of(day.group(1))
            items = [parse_event(chamber, e) for _m, e in _split(dseg, _EVENT)]
            items = [i for i in items if i["time"] or i["text"]]
            note = _RESUMES.search(dseg)
            have = out[chamber].get(date)
            if have is None or len(items) > len(have["items"]):
                out[chamber][date] = {"items": items,
                                      "note": " ".join(note.group(1).split()) if note else
                                      (have or {}).get("note")}
            elif note and not have.get("note"):
                have["note"] = " ".join(note.group(1).split())
    return out


_BILL_NO = re.compile(r"\bBill (\d+) of (\d{2,4})\b")
_ADJOURN = re.compile(r"adjourn until\s+(?:[\d.:]+\s*[ap]\.?m\.?\s+on\s+)?(\w+day),?\s+(\d{1,2})(?:st|nd|rd|th)?\s+"
                      r"(\w+)\s+(\d{4})", re.I)


def _utc_to_local(stamp):
    """'2026-10-21T10:00:00.0000000Z' -> ('2026-10-21', '11:00') in Irish time."""
    from zoneinfo import ZoneInfo
    if not stamp:
        return None, None
    try:
        t = datetime.datetime.fromisoformat(stamp[:19]).replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return stamp[:10] or None, None
    local = t.astimezone(ZoneInfo(TZ))
    return local.date().isoformat(), local.strftime("%H:%M")


def _work_item(title, section=None, url=None):
    """One order paper work item as parse_event's dict: the Dáil's own bill
    number ('Bill 63 of 26') is the key; a title alone stays a name."""
    text = text_of(title)
    keys = []
    for n, y in _BILL_NO.findall(text):
        year = int(y) + 2000 if len(y) == 2 else int(y)
        k = roll.bill_key(year, n)
        if k not in keys:
            keys.append(k)
    named = []
    if not keys:
        # The title before its stage ("... (No. 2) Bill 2026 - Second Stage"),
        # else any 'X Bill YYYY' in the line: a name, never a key.
        head = text.split(" - ", 1)[0].strip()
        named = [head] if re.search(r"\bBill,? \d{4}$", head) else list(
            dict.fromkeys(m.strip(" -") for m in _NAMED.findall(text)))
    line = "{0}: {1}".format(section, text) if section else text
    return {"time": None, "text": line[:TEXT_CHARS], "committee": None, "url": url,
            "bill_keys": keys, "bill_named": named}


def parse_order_paper(payload):
    """The Dáil order paper app's reply -> ({date: {"items", "note", "sitting"}},
    [(date, item)] upcoming Thursday business, the Business Committee report's URL)."""
    days, upcoming, report = {}, [], None
    for day in (payload or {}).get("dailSchedule") or []:
        head = day.get("dailScheduleDay") or {}
        date = (head.get("scheduleDayDate") or "")[:10]
        if not date:
            continue
        report = report or day.get("bcrReportFileUrl") or head.get("bcrReportFileUrl")
        items = []
        for sec in day.get("dailScheduleSections") or []:
            _d, time = _utc_to_local(sec.get("businessDaySectionStartTime"))
            title = text_of(sec.get("businessDaySectionTitleEng") or "")
            works = sec.get("dailScheduleWorkItems") or []
            for w in works:
                it = _work_item(w.get("workItemTitleEng") or "", title, ORDER_PAPER_PAGE)
                it["time"] = time
                items.append(it)
            if not works and title:
                items.append({"time": time, "text": title[:TEXT_CHARS], "committee": None,
                              "url": ORDER_PAPER_PAGE, "bill_keys": [], "bill_named": []})
        days[date] = {"items": items if head.get("isSittingDay") else [], "note": None,
                      "sitting": bool(head.get("isSittingDay"))}
        for u in day.get("upcomingThursdayBusiness") or []:
            when = (u.get("date") or "")[:10]
            if when:
                upcoming.append((when, _work_item(u.get("workItemTitleEng") or "",
                                                  "Thursday evening business (Business Committee)",
                                                  ORDER_PAPER_PAGE)))
    seen, out = set(), []
    for when, it in upcoming:
        if (when, it["text"]) not in seen:
            seen.add((when, it["text"]))
            out.append((when, it))
    return days, out, report


def resumes_note(report_text):
    """'Dáil Éireann resumes on Tuesday, 3 November 2026' from the Business
    Committee report's adjournment, or None."""
    m = _ADJOURN.search(" ".join((report_text or "").split()))
    if not m:
        return None
    return "Dáil Éireann resumes on {0}, {1} {2} {3}".format(m.group(1).title(), int(m.group(2)),
                                                            m.group(3).title(), m.group(4))


def merge_order_paper(parsed, days, upcoming, note=None, today=None):
    """Fill the Dáil dates the detailed schedule leaves empty (module
    docstring). Returns (order paper days used, Thursday slots used)."""
    dail = parsed.setdefault("dail", {})
    used_days = used_slots = 0
    for date, day in sorted(days.items()):
        have = dail.get(date)
        if have and have["items"]:
            continue
        if day["items"]:
            dail[date] = {"items": day["items"], "note": (have or {}).get("note")}
            used_days += 1
        elif have is None and not day["sitting"]:
            dail[date] = {"items": [], "note": note}
    for when, it in upcoming:
        if today and when <= today:
            continue
        have = dail.get(when)
        if have and have["items"] and not have.get("slots"):
            continue
        if not have or not have["items"]:
            have = dail[when] = {"items": [], "note": (have or {}).get("note"), "slots": True}
        have["items"].append(it)
        used_slots += 1
    if note:
        for date in sorted(dail):
            if dail[date]["items"] or (today and date <= today):
                continue
            # A recess day the page still marks with the last resumption
            # ("resumes on Tuesday, 20 October 2026", already past) takes the
            # Business Committee's newer one.
            old = re.search(r"(\d{1,2}) (\w+) (\d{4})", dail[date].get("note") or "")
            try:
                stale = old is None or datetime.datetime.strptime(" ".join(old.groups()), "%d %B %Y").date() \
                    .isoformat() <= date
            except ValueError:
                stale = True
            if stale:
                dail[date]["note"] = note
    return used_days, used_slots


def read_order_paper(client, parsed, today, archive=True, log=print):
    """Fetch and merge the order paper app and (in a recess) its report.
    Returns gap lines ([] when it read)."""
    try:
        payload = client.get_json(ORDER_PAPER, FEED, "dail-order-paper", archive=archive)
    except FetchError as exc:
        return ["ie-schedule: the Dáil order paper app: {0}".format(str(exc)[:160])]
    days, upcoming, report = parse_order_paper(payload)
    note, gaps = None, []
    if report and any(not d["sitting"] for d in days.values()):
        try:
            from src.member_registers import pdf_text
            note = resumes_note(pdf_text(client.get_bytes(report, FEED, "dail-bcr", archive=archive)))
        except (FetchError, ImportError, ValueError) as exc:
            gaps.append("ie-schedule: the Business Committee report: {0}".format(str(exc)[:160]))
    used_days, used_slots = merge_order_paper(parsed, days, upcoming, note, today)
    log("ie-schedule: Dáil order paper: {0} day(s) ({1} sitting), {2} Thursday slot(s) ahead; "
        "{3} day(s) and {4} slot(s) filled where the page listed nothing{5}".format(
            len(days), sum(1 for d in days.values() if d["sitting"]),
            sum(1 for w, _i in upcoming if w > today), used_days, used_slots,
            "; " + note if note else ""))
    return gaps


def store(conn, parsed, today, tax=None, wl=None):
    """Upsert every line and day; lines no longer listed for a day re-read
    now are dropped (a schedule changes). Returns (days, items, ours)."""
    tax = tax if tax is not None else filt.load_taxonomy(TAXONOMY)
    wl = wl if wl is not None else roll.empty_watchlist()
    days = items = ours = 0
    for chamber, by_date in parsed.items():
        for date, day in sorted(by_date.items()):
            keep = []
            for n, it in enumerate(day["items"], 1):
                res = filt.filter_item(tax, wl, roll.strip_offices(it["text"]),
                                       title=roll.strip_offices(it["text"]))
                for b, bkey in enumerate(it["bill_keys"] or [None]):
                    key = "{0}/{1}/{2}/{3}{4}".format(chamber, date, it["time"] or "--:--", n,
                                                     "" if b == 0 else "." + str(b))
                    keep.append(key)
                    url = it["url"] or ("{0}/en/bills/bill/{1}/".format(SITE, bkey) if bkey else None)
                    conn.execute(
                        "INSERT INTO ie_schedule (item_key, chamber, date, time, committee, text, "
                        "bill_key, bill_named, own_areas, matched_terms, url, first_seen, last_seen) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(item_key) DO UPDATE SET "
                        "time=excluded.time, committee=excluded.committee, text=excluded.text, "
                        "bill_key=excluded.bill_key, bill_named=excluded.bill_named, "
                        "own_areas=excluded.own_areas, matched_terms=excluded.matched_terms, "
                        "url=excluded.url, last_seen=excluded.last_seen",
                        (key, chamber, date, it["time"], it["committee"], it["text"], bkey,
                         "; ".join(it["bill_named"]) or None, ie_store.dumps(res.issue_areas),
                         ie_store.dumps(res.matched_terms), url or None, today, today))
                    items += 1
                    ours += roll.on_our_ground(res.issue_areas)
            marks = ",".join("?" * len(keep)) or "''"
            conn.execute("DELETE FROM ie_schedule WHERE chamber=? AND date=? AND item_key NOT IN "
                         "({0})".format(marks), (chamber, date, *keep))
            conn.execute(
                "INSERT INTO ie_schedule_days (chamber, date, status, items, note, first_seen, "
                "last_seen) VALUES (?,?,?,?,?,?,?) ON CONFLICT(chamber, date) DO UPDATE SET "
                "status=excluded.status, items=excluded.items, note=excluded.note, "
                "last_seen=excluded.last_seen",
                (chamber, date, "listed" if day["items"] else "none", len(day["items"]),
                 day["note"], today, today))
            days += 1
    conn.commit()
    return days, items, ours


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--file", help="parse this saved page instead of fetching")
    ap.add_argument("--dry-run", action="store_true", help="fetch and parse; store nothing")
    args = ap.parse_args()
    today = datetime.date.today().isoformat()
    conn = None if args.dry_run else db.init_db(db.connect(args.db))
    try:
        if args.file:
            with open(args.file, encoding="utf-8") as fh:
                markup = fh.read()
        else:
            markup = guard(HttpClient(raw_dir=args.raw_dir), FEED).get_text(PAGE_URL, FEED, "detailed-schedule",
                                                               archive=not args.dry_run)
    except (FetchError, OSError) as exc:
        print("  [gap] the Oireachtas schedule: {0}".format(str(exc)[:90]))
        if conn is not None:
            roll._gap(conn, today, "ie-schedule: {0}".format(str(exc)[:200]))
            conn.commit()
        return 1
    parsed = parse_page(markup)
    found = sum(len(v) for v in parsed.values())
    if not found:
        # The page answered but held no day at all: a changed page, not a recess
        # (a recess still lists the days, each "No business is currently scheduled").
        print("  [gap] the Oireachtas schedule: no day found on the page (has it changed?)")
        if conn is not None:
            roll._gap(conn, today, "ie-schedule: no day found on the page")
            conn.commit()
        return 1
    op_gaps = [] if args.file else read_order_paper(
        guard(HttpClient(raw_dir=args.raw_dir), FEED), parsed, today, archive=not args.dry_run)
    for g in op_gaps:
        print("  [gap] " + g)
        if conn is not None:
            roll._gap(conn, today, g[:240])
    for chamber in TABS:
        ahead = {d: v for d, v in parsed[chamber].items() if d > today}
        print("ie-schedule: {0}: {1} day(s) on the page, {2} ahead with {3} item(s){4}".format(
            chamber, len(parsed[chamber]), len(ahead), sum(len(v["items"]) for v in ahead.values()),
            "; " + next((v["note"] for v in parsed[chamber].values() if v["note"]), "")
            if any(v["note"] for v in parsed[chamber].values()) else ""))
    if args.dry_run:
        return 0
    days, items, ours = store(conn, parsed, today)
    ie_store.stamp(conn, HEARTBEAT, today, "step heartbeat: tools/ie_schedule.py")
    conn.commit()
    print("ie-schedule: {0} day(s), {1} line(s) stored, {2} on our ground by their own text; "
          "{3} line(s) carry a bill key".format(
              days, items, ours,
              conn.execute("SELECT COUNT(*) FROM ie_schedule WHERE bill_key IS NOT NULL").fetchone()[0]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
