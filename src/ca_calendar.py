"""The House of Commons' published sitting calendar (29 October 2026; the UK
parity tracker's Canada "Sitting calendar page" cell: "no expected days or
recesses").

The House adopts a calendar for each year under Standing Order 28(2) and
publishes it at www.ourcommons.ca/en/sitting-calendar/<year>: a month table
whose sitting days carry the class "<ISO day> chamber-meeting". Read with
tools/pull_ca_house_calendar.py into ca_house_calendar; drawn by
src/country_sittings_page.py.

WHAT IT IS AND IS NOT. The calendar is the House's plan, not a record: a
dissolution, a recall or an extended sitting changes it, and the published
agenda (Order Paper and Notice Paper, country_agenda) still decides what is
confirmed. So the page draws a calendar day beyond the agenda as EXPECTED,
the UK page's word for Westminster, and the weekday runs between calendar
days as the House's adjournments:

  * three or more weekdays in a row with no sitting: a recess
    (an adjournment period of the calendar, e.g. the weeks around
    Remembrance Day or the summer);
  * one or two: a non-sitting day (a statutory holiday such as Good Friday,
    Thanksgiving Monday).

Only gaps BETWEEN calendar days are drawn: before a year's first day (a year
that began with Parliament dissolved, as 2025 did until 26 May) and after the
last day of the latest calendar read, nothing is claimed. The Senate's
calendar is drawn by script from a service we do not read, so this is the
House only.
"""

from __future__ import annotations

import datetime
import re

FEED = "ca-house-calendar"
URL = "https://www.ourcommons.ca/en/sitting-calendar/{0}"
RECESS_WEEKDAYS = 3          # a run of this many weekdays or more is a recess

_DAY = re.compile(r'class="(\d{4}-\d{2}-\d{2})\s+chamber-meeting\b')


class Unreadable(ValueError):
    """The page answered but holds no calendar for the year asked."""


def parse(html, year):
    """The ISO days the calendar for `year` marks as sittings, sorted."""
    days = sorted({d for d in _DAY.findall(html or "") if d.startswith(str(year))})
    if not days:
        raise Unreadable("no sitting day marked for {0}".format(year))
    return days


def store(conn, year, days, stamp):
    conn.execute("DELETE FROM ca_house_calendar WHERE year = ?", (year,))
    conn.executemany("INSERT OR REPLACE INTO ca_house_calendar (date, year, last_seen) VALUES (?, ?, ?)",
                     [(d, year, stamp) for d in days])
    return len(days)


def _weekdays(start, end):
    """The weekdays strictly between two ISO days."""
    a, b = datetime.date.fromisoformat(start), datetime.date.fromisoformat(end)
    out, d = [], a + datetime.timedelta(days=1)
    while d < b:
        if d.weekday() < 5:
            out.append(d)
        d += datetime.timedelta(days=1)
    return out


def periods(days):
    """[(kind, start, end)] from sorted calendar days: 'recess' for a run of
    RECESS_WEEKDAYS weekdays or more without a sitting, 'non-sitting' for a
    shorter one. A recess runs from the day after one sitting to the day
    before the next, weekends included, as the UK's recess rows do."""
    out = []
    for prev, nxt in zip(days, days[1:]):
        gap = _weekdays(prev, nxt)
        if not gap:
            continue
        if len(gap) >= RECESS_WEEKDAYS:
            first = datetime.date.fromisoformat(prev) + datetime.timedelta(days=1)
            last = datetime.date.fromisoformat(nxt) - datetime.timedelta(days=1)
            out.append(("recess", first.isoformat(), last.isoformat()))
        else:
            out += [("non-sitting", d.isoformat(), d.isoformat()) for d in gap]
    return out


def load(conn):
    """(sorted days, latest read) from the store; ([], '') where none."""
    try:
        rows = conn.execute("SELECT date, last_seen FROM ca_house_calendar ORDER BY date").fetchall()
    except Exception:                                       # noqa: BLE001 - a store from before the table
        return [], ""
    return [r[0] for r in rows], max((r[1] or "" for r in rows), default="")
