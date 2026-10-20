"""Australia (federal): the House of Representatives' forward days and its
business, from HouseLive (20 October 2026).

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
    called that day (the Notice Paper is not a schedule; each point says so).

The page data sits in the Next.js payload (self.__next_f.push strings) as
escaped HTML, so it is decoded and read there; nothing is rendered or run.

The Senate has no such site (live.senate.gov.au does not resolve; its Notice
Paper, Order of Business and Dynamic Red are on aph.gov.au): its forward days
are still only those its disallowance clocks give (au_sitting_days,
'frl-disallowance'), and the edition says so.

Keyed on the Parliament's own bill IDs ('r7553', 's1518'), the au_bills key:
a point's refs are the bill IDs its item links, never a title.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import json
import re

from src import agenda
from src.http import FetchError

CC = "au"
SOURCE = "HouseLive (live.reps.gov.au), the House of Representatives' Daily Program and Notice Paper"
BILLS = ("au_bills", "bill_id", "title")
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
    """A Daily Program page -> (points, next sitting ISO date or None)."""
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
        points.append(agenda.point("dp/{0}/{1}".format(date, n), date, text, body=BODY,
                                   kind="plenary", time=time, refs=bills,
                                   url=DAILY_PROGRAM.format(date), status=status))
    return points, nxt


def parse_notice_paper(markup, date):
    """A Notice Paper page -> points for its items that link a bill (orders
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
        out.append(agenda.point("np/{0}/{1}".format(date, "+".join(bills)), date, text, body=BODY,
                                kind="other", refs=bills, url=NOTICE_PAPER.format(date),
                                status="On the Notice Paper (may be called; not a schedule)"))
    return out


def _published(markup):
    """False for HouseLive's placeholders: 'Nothing is published for it yet'
    on a day page, and a not-yet-published document's soft 404 (served with
    status 200: "This page could not be found. The Daily Program for this
    day isn't stored here.", 20 October 2026)."""
    m = markup or ""
    return not ("Nothing is published for it yet" in m or "This page could not be found" in m
                or "stored here." in m)


def fetch(client, today, days, log=print):
    gaps, points = [], []
    try:
        cal = client.get_text(CALENDAR, FEED, "houselive-calendar")
    except FetchError as exc:
        return agenda.fetched([], note="HouseLive calendar unreadable",
                              gaps=["HouseLive calendar: {0}".format(str(exc)[:160])])
    dates = sitting_dates(cal)
    if not dates:
        return agenda.fetched([], gaps=["HouseLive calendar: no sitting dates in the page (has it changed?)"])
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    ahead = [d for d in dates if today <= d <= until]
    nxt = next((d for d in dates if d > today), None)
    read = 0
    for d in ahead[:PROGRAM_DAYS]:
        try:
            dp = client.get_text(DAILY_PROGRAM.format(d), FEED, "houselive-dp-" + d)
        except FetchError as exc:
            gaps.append("HouseLive Daily Program {0}: {1}".format(d, str(exc)[:120]))
            continue
        if not _published(dp):
            continue
        got, nxt2 = parse_daily_program(dp, d)
        points += got
        read += 1
        try:
            npaper = client.get_text(NOTICE_PAPER.format(d), FEED, "houselive-np-" + d)
            if _published(npaper):
                points += parse_notice_paper(npaper, d)
        except FetchError as exc:
            gaps.append("HouseLive Notice Paper {0}: {1}".format(d, str(exc)[:120]))
    note = ("House sitting days ahead (HouseLive calendar): {0}. {1} Daily Program(s) published so far. "
            "The Senate's own forward business is on aph.gov.au, which refuses us.".format(
                ", ".join(ahead) or "none in the window", read))
    return agenda.fetched(points, horizon=max(ahead) if ahead else None, next_sitting=nxt,
                          note=note, gaps=gaps)


def house_days(client, today):
    """The House's sitting days from today on (for au_sitting_days)."""
    return [d for d in sitting_dates(client.get_text(CALENDAR, FEED, "houselive-calendar-days"))
            if d >= today]
