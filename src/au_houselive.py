"""Australia (federal): the House of Representatives' forward days and its
business, from HouseLive (20 October 2026). The reader; tools/au_schedule.py
stores what it returns (au_sitting_days, au_house_business) and
src/agendas/au.py maps it into the shared agenda.

WHY THIS HOST. Everything the Parliament publishes about its forward business
(the sitting calendar, the Notice Papers, the Daily Programs) lives on
www.aph.gov.au and parlinfo.aph.gov.au, which answer us 403 (an Azure WAF, to
robots.txt itself; the APH Web Manager was emailed on 9 October 2026 and has
not answered). HouseLive, live.reps.gov.au, is the House of Representatives'
own live site (the Department of the House's domain, reps.gov.au): it
re-renders the House's documents "from Parliament's own systems" and links
the official PDFs on aph.gov.au. Its robots.txt is a 404 (no rules); it is
asked at run time all the same (tools/au_schedule.py wraps the client in
src/robots_guard.guard). Measured 20 October 2026:

  * /calendar: the House's sitting days for the current calendar year, as
    the page's own data (`"sittingDates":[...]`, 68 days in 2026, past and
    future; 26 to 29 October and 23 to 26 November still ahead). The next
    year is not offered until it is published. One request, 91 KB.
  * /docs/daily-program/<date>: the Daily Program ("the Blue") for a sitting
    day, usually up the afternoon before: every item of business in order
    under its time ("9 am", "At 2 pm") and rubric ("Government business",
    "Orders of the day"), each bill item linking its ParlInfo bill ID
    ("BillId:r7553"), and its last line, when the next sitting is expected.
    47 KB.
  * /docs/notice-paper/<date>: the Notice Paper for that day: every order of
    the day still on the paper, with its stage ("Second reading -- Resumption
    of debate (from 14 October 2026 -- Mr McCormack)"), bill IDs linked. 600
    KB; only its items that link a bill are kept, as orders that MAY be
    called that day (the Notice Paper is not a schedule; each line says so).

The page data sits in the Next.js payload (self.__next_f.push strings) as
escaped HTML, so it is decoded and read there; nothing is rendered or run.

The Senate has no such site (live.senate.gov.au does not resolve; its Notice
Paper, Order of Business and Dynamic Red are on aph.gov.au): its forward days
are still only those its disallowance clocks give (au_sitting_days,
'frl-disallowance'), and the edition says so.

Keyed on the Parliament's own bill IDs ('r7553', 's1518'), the au_bills key:
an item's bills are the IDs it links, never a title.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import json
import re

from src.http import FetchError

SITE = "https://live.reps.gov.au"
CALENDAR = SITE + "/calendar"
DAILY_PROGRAM = SITE + "/docs/daily-program/{0}"
NOTICE_PAPER = SITE + "/docs/notice-paper/{0}"
FEED = "au-agenda"
BODY = "House of Representatives"
PROGRAM_DAYS = 4          # Daily Programs asked for: the next few sitting days (only the next is ever up)

_PUSH = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')
_SITTING = re.compile(r'"sittingDates":\[([^\]]*)\]')
_DP = re.compile(r'<div class="(dp-heading|dp-subheading|dp-item)">(.*?)</div>', re.S)
_NP_ITEM = re.compile(r'<div class="np-item"[^>]*>(.*?)</div>', re.S)
_BILL_ID = re.compile(r"BillId(?:%3A|:)\s*([rs]\d{3,5})", re.I)
_TIME_HEAD = re.compile(r"^(?:At )?(\d{1,2}(?:[.:]\d{2})?\s*[ap]m)$", re.I)
_NEXT = re.compile(r"next sitting of the House is expected to commence at ([\w.: ]+?) on \w+, (\d{1,2} \w+ \d{4})", re.I)
_PROCEDURAL = re.compile(r"^(?:Debate to be adjourned|Minister to move|\(|If matter submitted|Question expected)", re.I)


def item(item_id, date, source, text, time, bills, url, status):
    """One stored line (au_house_business)."""
    return {"item_id": item_id, "date": date, "source": source, "text": text, "time": time,
            "bills": list(bills), "url": url, "status": status}


def payload(markup):
    """The page's Next.js payload, decoded and joined: the escaped HTML of
    its documents and its data."""
    out = []
    for m in _PUSH.finditer(markup or ""):
        try:
            out.append(json.loads(m.group(1)))
        except ValueError:
            continue
    return "".join(out)


def _text(fragment):
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))
    return " ".join(t.replace("—", " - ").split())


def sitting_dates(markup):
    """The calendar page -> sorted ISO dates the House is scheduled to sit."""
    m = _SITTING.search(payload(markup))
    if not m:
        return []
    return sorted(set(re.findall(r'"(\d{4}-\d{2}-\d{2})"', m.group(1))))


def _clock(head):
    m = re.match(r"(\d{1,2})(?:[.:](\d{2}))?\s*([ap])m", head.replace(" ", ""), re.I)
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
    return "{0:02d}:{1}".format(h, m.group(2) or "00")


def parse_daily_program(markup, date):
    """A Daily Program page -> (items, next sitting ISO date or None)."""
    data = payload(markup)
    points, time, rubric, sub, n = [], None, None, None, 0
    nxt = None
    for cls, inner in _DP.findall(data):
        text = _text(inner)
        if not text:
            continue
        if cls == "dp-heading":
            tm = _TIME_HEAD.match(text)
            if tm:
                time, rubric, sub = _clock(tm.group(1)), None, None
            elif not re.match(r"^\w+day, \d{1,2} \w+ \d{4}$", text):
                rubric, sub = text, None
            continue
        if cls == "dp-subheading":
            sub = text
            continue
        m = _NEXT.search(text)
        if m:
            try:
                nxt = datetime.datetime.strptime(m.group(2), "%d %B %Y").date().isoformat()
            except ValueError:
                pass
            continue
        if _PROCEDURAL.match(text):
            continue
        n += 1
        bills = list(dict.fromkeys(b.lower() for b in _BILL_ID.findall(inner)))
        status = " - ".join(x for x in (rubric, sub) if x) or None
        points.append(item("dp/{0}/{1}".format(date, n), date, "program", text, time, bills,
                           DAILY_PROGRAM.format(date), status))
    return points, nxt


def parse_notice_paper(markup, date):
    """A Notice Paper page -> items for its entries that link a bill (orders
    of the day and notices to present a bill), as orders that may be called."""
    data = payload(markup)
    out, seen = [], set()
    for inner in _NP_ITEM.findall(data):
        bills = list(dict.fromkeys(b.lower() for b in _BILL_ID.findall(inner)))
        if not bills:
            continue
        text = re.sub(r"^\*?\d+\s*", "", _text(inner))
        key = (tuple(bills), text[:120])
        if key in seen:
            continue
        seen.add(key)
        out.append(item("np/{0}/{1}".format(date, "+".join(bills)), date, "notice paper", text, None, bills,
                        NOTICE_PAPER.format(date), "On the Notice Paper (may be called; not a schedule)"))
    return out


def _published(markup):
    """False for HouseLive's placeholders: 'Nothing is published for it yet'
    on a day page, and a not-yet-published document's soft 404 (served with
    status 200: "This page could not be found. The Daily Program for this
    day isn't stored here.", 20 October 2026)."""
    m = markup or ""
    return not ("Nothing is published for it yet" in m or "This page could not be found" in m
                or "stored here." in m)


def fetch(client, today, days=63, log=print):
    """(days ahead, items, next sitting, programs read, gaps). One calendar
    request, then the Daily Program and Notice Paper of the next
    PROGRAM_DAYS sitting days (only those already published give items;
    each document on its own)."""
    gaps, items = [], []
    cal = client.get_text(CALENDAR, FEED, "houselive-calendar")
    dates = sitting_dates(cal)
    if not dates:
        raise ValueError("HouseLive calendar: no sitting dates in the page (has it changed?)")
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    ahead = [d for d in dates if d >= today]
    nxt = next((d for d in dates if d > today), None)
    read = 0
    for d in [d for d in ahead if d <= until][:PROGRAM_DAYS]:
        # The Notice Paper is read whether or not the day's Daily Program is
        # up (13 November 2026 audit: au_house_business had never held a
        # row). The weekly runs on Friday, Canberra's lunchtime, when the
        # next sitting's Daily Program is never yet published, and the daily
        # sweep that does see it stores into a throwaway store. A Notice
        # Paper not yet up (a soft or hard 404) is not a gap.
        dp_up = False
        try:
            dp = client.get_text(DAILY_PROGRAM.format(d), FEED, "houselive-dp-" + d)
        except FetchError as exc:
            gaps.append("HouseLive Daily Program {0}: {1}".format(d, str(exc)[:120]))
            dp = None
        if dp is not None and _published(dp):
            got, _nxt = parse_daily_program(dp, d)
            items += got
            read += 1
            dp_up = True
        try:
            npaper = client.get_text(NOTICE_PAPER.format(d), FEED, "houselive-np-" + d)
            if _published(npaper):
                items += parse_notice_paper(npaper, d)
        except FetchError as exc:
            if dp_up:
                gaps.append("HouseLive Notice Paper {0}: {1}".format(d, str(exc)[:120]))
    return ahead, items, nxt, read, gaps
