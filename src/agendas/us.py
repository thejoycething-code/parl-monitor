"""The US Congress: committee meetings and the Senate's next sitting in the
shared agenda table (src/agenda.py), for the countdown layout of the US
edition (tools/us_monitor.py, 19 October 2026).

NO SECOND READ OF THE SOURCE. tools/us_schedule.py reads docs.house.gov
(the Majority Leader's weekly floor list and every House committee meeting)
and senate.gov (committee hearings and the floor schedule) into us_schedule,
us_meetings and us_schedule_weeks; its docstring has the sources, the
robots.txt reading and why the Senate half runs where senate.gov answers.
This module only maps what that step stored (`read_store`), so
jobs/us-weekly.sh runs `tools/country_agenda.py us` AFTER it.

  * COMMITTEES: one point per meeting in us_meetings dated today to `days`
    on (body 'House <committee>' or 'Senate <committee>', its kind, its
    title verbatim, its time, its status: a cancelled or postponed meeting
    stays listed with that word); refs are the bill KEYS the meeting names
    ('119/hr/4615'), joined to us_bills for areas and tier;
  * SENATE FLOOR: the next sitting the floor schedule names ("2026-10-20:
    Convene for a pro forma session at 3:00 p.m.") as a plenary point;
  * THE HOUSE FLOOR LIST IS BY WEEK; the Majority Leader's weekly schedule
    dates most of its items (us_schedule.date, 20 October 2026), and the
    edition's adapter (src/editions/us.py, timeline_extra) shows them as
    dated rows ("Mon 14 Sep", "From Tue 15 Sep" for the balance of the week),
    the rest as "Week of 19 Oct"; they are not repeated here. The Clerk's next
    House sitting (us_schedule_weeks, source 'clerk') is a plenary point;
  * THE SENATE FLOOR from the Congressional Record (20 October 2026): a
    dated Senate floor row (us_schedule, kind 'floor', chamber 'senate',
    with a date) is a plenary point with its bill as ref.

Classification is src/agenda.py's (the shared taxonomy, config/
watchlist-us.yaml by key) on each point's own words, plus the stored areas of
the bills it names.
"""

from __future__ import annotations

import datetime
import json
import re

from src import agenda

CC = "us"
SOURCE = ("the House's committee calendar, the Clerk's next sitting, the Senate's committee and "
          "floor schedules and the Congressional Record's next Senate meeting, read by "
          "tools/us_schedule.py")
BILLS = ("us_bills", "bill_key", "title")
FEED = "us-schedule"
_NOTE_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2}):\s*(.+)$")
KIND = {"hearing": "hearing", "markup": "committee", "meeting": "committee"}


def _rows(conn, sql, params=()):
    import sqlite3
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        return None


def read_store(conn, today, days, log=print):
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    meetings = _rows(conn, "SELECT * FROM us_meetings WHERE date >= ? AND date <= ? "
                           "ORDER BY date, time, meeting_key", (today, until))
    if meetings is None:
        return agenda.fetched([], gaps=["the Congress schedule has not been read into this store "
                                        "(tools/us_schedule.py)"])
    points = []
    for m in meetings:
        try:
            refs = [k for k in json.loads(m["bills"] or "[]") if k]
        except (TypeError, ValueError):
            refs = []
        chamber = "Senate" if m["chamber"] == "senate" else "House"
        status = m["status"] if m["status"] not in (None, "scheduled") else None
        points.append(agenda.point(m["meeting_key"], m["date"], m["title"] or "Meeting",
                                   body="{0} {1}".format(chamber, m["committee"] or "committee"),
                                   kind=KIND.get(m["kind"], "committee"), time=m["time"],
                                   detail=m["kind"], refs=refs, url=m["url"], status=status))
    notes = []
    for w in _rows(conn, "SELECT week_of, status, note FROM us_schedule_weeks WHERE chamber='senate' "
                         "AND source='floor' AND status='listed' ORDER BY week_of") or []:
        mt = _NOTE_DATE.match(w["note"] or "")
        if mt and today <= mt.group(1) <= until:
            points.append(agenda.point("senate-floor-" + mt.group(1), mt.group(1), mt.group(2),
                                       body="Senate floor", kind="plenary",
                                       url="https://www.senate.gov/legislative/schedule/floor_schedule.htm"))
    for w in _rows(conn, "SELECT note FROM us_schedule_weeks WHERE chamber='house' AND source='clerk'") or []:
        mt = _NOTE_DATE.match(w["note"] or "")
        if mt and today <= mt.group(1) <= until:
            points.append(agenda.point("house-floor-" + mt.group(1), mt.group(1), mt.group(2),
                                       body="House floor", kind="plenary",
                                       url="https://clerk.house.gov/FloorSummary"))
    for r in _rows(conn, "SELECT * FROM us_schedule WHERE chamber='senate' AND kind='floor' AND "
                         "date >= ? AND date <= ? AND status='listed'", (today, until)) or []:
        points.append(agenda.point(r["sched_key"], r["date"], r["text"] or "Senate floor",
                                   body="Senate floor", kind="plenary", refs=[r["bill_key"]],
                                   url=r["doc_url"]))
    monday = datetime.date.fromisoformat(today)
    monday = (monday - datetime.timedelta(days=monday.weekday())).isoformat()
    refused = _rows(conn, "SELECT COUNT(*) AS n FROM us_schedule_weeks WHERE chamber='senate' AND "
                          "week_of >= ? AND status='refused'", (monday,))
    if refused and refused[0]["n"]:
        notes.append("senate.gov refused the machine that read the schedule this week, so the "
                     "Senate's committees and floor are missing until its GitHub half runs")
    house = _rows(conn, "SELECT week_of, status, items FROM us_schedule_weeks WHERE chamber='house' "
                        "AND source='floor' AND week_of >= ? ORDER BY week_of", (monday,)) or []
    if house and all(h["status"] == "none" for h in house):
        notes.append("the House posted no floor list for the week of {0} (it is not sitting)".format(
            house[-1]["week_of"]))
    plenary = sorted(p["date"] for p in points if p["kind"] == "plenary")
    log("us-agenda: {0} committee meeting(s), {1} Senate floor sitting(s) in the window".format(
        len(meetings), len(plenary)))
    return agenda.fetched(points, next_sitting=plenary[0] if plenary else None,
                          note="; ".join(notes) or None)
