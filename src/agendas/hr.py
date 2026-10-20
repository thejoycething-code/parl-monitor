"""Croatia: the Sabor's committee sittings ahead and its plenary sitting days
(added 20 October 2026, branch parity-committees; UK-parity package 5).

Croatia had no agenda source in the shared agenda: the edition's week ahead
was the current session's pending items (src/editions/hr.py, from hr_items),
undated, and neither committees nor a sitting-days line were collected. The
Sabor has no API and no open dataset (docs/croatia-scope.md); every page
read here is on www.sabor.hr, whose robots.txt allows them (asked through
src/robots_guard on every run).

TWO SOURCES, both measured 20 October 2026:

  * The press office's announcements, /hr/press/najave, newest first, ten a
    page: every committee sitting (`36. sjednica Odbora za zaštitu okoliša i
    prirode`, `Zajednička tematska sjednica Odbora za turizam i ...`) with
    its date, time and room, beside receptions, press conferences and
    delegations (left out: only a title naming a 'sjednica' of an 'Odbor',
    'Povjerenstvo' or other working body is a committee sitting). Each
    sitting's own page carries its proposed agenda ("Predloženi dnevni red
    je: 1. ... P.Z. br. 356; 2. RAZNO."), one numbered item per bill or
    report, printing the bill number that is hr_items' bill key ('11/356'). The
    sittings are announced a few days ahead, so the read reaches about a
    week.
  * The plenary's current agenda, /hr/sjednice/dnevni-red, whose opening
    sentence names every day the session is convened for ("sazvao je 12.
    sjednicu Hrvatskoga sabora, za 15., 16., ... rujna i 1., 2., 13., ...
    listopada 2026."). Each such day ahead is one plenary point: it carries
    no business (the Sabor does not date its items, src/editions/hr.py keeps
    the pending items as "This session" rows), so it is never on our ground
    by itself; it is what the countdown's sitting-days line reads.

Refs are '<saziv>/<number>' (src/hr_store.py: PZ and PZE share one number
sequence). One request for the plenary page, one or two for the
announcements, one per committee sitting ahead (about 15 a week).
"""

from __future__ import annotations

import datetime
import html
import re

from src import agenda
from src.http import FetchError

CC = "hr"
SOURCE = "the Sabor's announcements (Najave) and the plenary's agenda"
# The Sabor has no bill table of its own: hr_items holds one row per agenda
# appearance, keyed (and its areas set) by bill key; any appearance will do.
BILLS = ("hr_items", "bill_key", "title")
FEED = "hr-agenda"
SAZIV = 11
SITE = "https://www.sabor.hr"
NAJAVE = SITE + "/hr/press/najave?page={0}"
PLENARY = SITE + "/hr/sjednice/dnevni-red"
MAX_PAGES = 3

MONTHS = {"siječnja": 1, "veljače": 2, "ožujka": 3, "travnja": 4, "svibnja": 5,
          "lipnja": 6, "srpnja": 7, "kolovoza": 8, "rujna": 9, "listopada": 10,
          "studenoga": 11, "studenog": 11, "prosinca": 12}

ROW = re.compile(r'(?s)<div class="date">\s*(\d{1,2})\.(\d{1,2})\.(\d{4})\.\s*(\d{1,2}:\d{2})?\s*'
                 r'</div>\s*<div class="title">(.*?)</div>(.*?)(?=<div class="views-row"|$)')
LINK = re.compile(r'href="(/hr/press/[^"]+)"')
PLACE = re.compile(r'(?s)<div class="place">(.*?)</div>')
BODY = re.compile(r'(?s)<div class="body field-value">(.*?)</div>')
BILL = re.compile(r"P\.\s*Z\.\s*(?:E\.?)?\s*br\.\s*(\d+)", re.I)
ITEM = re.compile(r"^\s*(\d{1,2})\.\s+(.*)$")
COMMITTEE = re.compile(r"\bsjednic\w*\b.*\b(odbor\w*|povjerenstv\w*|radn\w+ skupin\w*|"
                       r"izaslanstv\w*|klub\w*)", re.I)
CONVENED = re.compile(r"(?s)sazvao je\s+(\d+)\.\s*sjednicu(.*?)(\d{4})\.")
DAYS = re.compile(r"((?:\d{1,2}\.\s*,?\s*(?:i\s+)?)+)\s*(" + "|".join(MONTHS) + r")\b", re.I)


def text_of(fragment):
    t = re.sub(r"<br\s*/?>", "\n", fragment or "", flags=re.I)
    t = re.sub(r"</p>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t).replace("\xa0", " ")
    return "\n".join(" ".join(line.split()) for line in t.split("\n"))


def one_line(fragment):
    return " ".join(text_of(fragment).split())


def refs_of(text):
    return ["{0}/{1}".format(SAZIV, n) for n in BILL.findall(text or "")]


def parse_najave(page):
    """[(date, time, title, place, path)] from one page of announcements."""
    out = []
    for d, m, y, time, title, rest in ROW.findall(page or ""):
        try:
            date = datetime.date(int(y), int(m), int(d)).isoformat()
        except ValueError:
            continue
        link = LINK.search(rest)
        place = PLACE.search(rest)
        out.append((date, time or None, one_line(title), one_line(place.group(1)) if place
                    else None, link.group(1) if link else None))
    return out


def is_committee(title):
    return bool(COMMITTEE.search(title or ""))


def parse_sitting(page):
    """[(number, title, detail)] from a committee sitting's proposed agenda:
    each numbered item with the lines under it. 'RAZNO' (any other business)
    and the minutes ('Usvajanje zapisnika', numbered or not) are left out."""
    m = BODY.search(page or "")
    if not m:
        return []
    items, cur = [], None
    for line in text_of(m.group(1)).split("\n"):
        line = line.strip()
        if not line:
            continue
        got = ITEM.match(line)
        if got:
            cur = [got.group(1), got.group(2).rstrip(" ;."), []]
            items.append(cur)
        elif cur is not None and not line.lower().startswith(("izravan prijenos", "https://")):
            cur[2].append(line)
    out = []
    for n, title, more in items:
        if not title or title.upper().startswith(("RAZNO", "USVAJANJE ZAPISNIKA")):
            continue
        out.append((n, title, " ".join(more) or None))
    return out


def sitting_days(page):
    """(session number, [ISO dates]) the plenary page says the session is
    convened for, or (None, [])."""
    m = CONVENED.search(text_of(page or ""))
    if not m:
        return None, []
    year = int(m.group(3))
    out = []
    for days, month in DAYS.findall(m.group(2)):
        for d in re.findall(r"\d{1,2}", days):
            try:
                out.append(datetime.date(year, MONTHS[month.lower()], int(d)).isoformat())
            except ValueError:
                continue
    return m.group(1), sorted(set(out))


def plenary_points(page, today, end):
    number, days = sitting_days(page)
    if not number:
        return [], None
    body = "Plenary, {0}. sjednica Hrvatskoga sabora".format(number)
    pts = [agenda.point("plen-{0}-{1}".format(number, d), d,
                        "{0}. sjednica Hrvatskoga sabora: sitting day".format(number), body,
                        "plenary", url=PLENARY, status="Convened")
           for d in days if today <= d <= end]
    return pts, (min(p["date"] for p in pts) if pts else None)


def committee_points(date, time, title, place, path, page):
    url = SITE + path if path else NAJAVE.format(0)
    key = (path or title).rstrip("/").rsplit("/", 1)[-1]
    items = parse_sitting(page) if page else []
    if not items:
        return [agenda.point("cmte-{0}".format(key), date, title, title, "committee", time,
                             detail=place, refs=refs_of(title), url=url)]
    return [agenda.point("cmte-{0}-{1}".format(key, n), date, item, title, "committee", time,
                         detail=more, refs=refs_of(item + " " + (more or "")), url=url)
            for n, item, more in items]


def fetch(client, today, days, log=print):
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    points, gaps, nxt = [], [], None
    try:
        plen, nxt = plenary_points(client.get_text(PLENARY, FEED, "dnevni-red-" + today),
                                   today, end)
        points += plen
    except FetchError as exc:
        gaps.append("plenary agenda unreadable: {0}".format(str(exc)[:120]))
    ahead = []
    for n in range(MAX_PAGES):
        try:
            rows = parse_najave(client.get_text(NAJAVE.format(n), FEED,
                                                "najave-{0}-{1}".format(today, n)))
        except FetchError as exc:
            gaps.append("announcements page {0} unreadable: {1}".format(n, str(exc)[:100]))
            break
        ahead += [r for r in rows if today <= r[0] <= end and is_committee(r[2])]
        if not rows or min(r[0] for r in rows) < today:
            break
    seen = set()
    for date, time, title, place, path in ahead:
        if (path or title) in seen:
            continue
        seen.add(path or title)
        page = None
        if path:
            try:
                page = client.get_text(SITE + path, FEED, "sjednica-" + path.rsplit("/", 1)[-1][:80])
            except FetchError as exc:
                gaps.append("{0}: page unreadable: {1}".format(title[:60], str(exc)[:80]))
        points += committee_points(date, time, title, place, path, page)
    n_cmte = len({p["body"] for p in points if p["kind"] == "committee"})
    note = "{0} committee sitting(s) announced".format(n_cmte)
    if not nxt:
        note += "; no plenary day convened ahead on the agenda page"
    return agenda.fetched(points, next_sitting=nxt, note=note, gaps=gaps)
