"""Australia: what the open sources say is coming in the Commonwealth
Parliament, in the shared agenda table (src/agenda.py), for the countdown
layout of the Australian edition (tools/au_monitor.py, 19 October 2026).

THE CALENDAR IS BLOCKED, as tools/au_schedule.py says at length: the APH
sitting calendar, both Notice Papers, the Daily Programs and committee
deadlines live on www.aph.gov.au and ParlInfo, which refuse the laptop, the
Mac Mini and GitHub's runners (an Azure WAF 403). They are not worked around,
and no other official host mirrors them (data.gov.au, the Parliamentary
Handbook API and the Federal Register of Legislation were checked on 9
October 2026). So there is no order of business here: no bill is dated.

WHAT IS HERE, from the store tools/au_schedule.py fills (no second request):

  * SITTING DAYS (au_sitting_days): every day still ahead on which an
    instrument's disallowance clock ends in a House. Each is a day that House
    is due to sit, by the Federal Register's own copy of the calendar; not
    every sitting day (a day on which no clock ends is missing). One plenary
    point per House per day, 'Sitting day', which the sitting-days line reads
    and which is never on our ground by itself;
  * DISALLOWANCE DEADLINES (au_instruments, open): one point per instrument
    and House whose last day to give notice of a disallowance motion is
    ahead, titled with the instrument's name verbatim and keyed by its
    Register id ('F2026L01347'), which joins au_instruments for the areas the
    collector gave it (its own name, a watched enabling Act, the bill whose
    Act enables it). A point on our ground is a DEADLINE-like row in the
    tables: "Last day to disallow (Senate)".
"""

from __future__ import annotations

import datetime

from src import agenda

CC = "au"
SOURCE = ("the Federal Register of Legislation's disallowance clocks (sitting days and "
          "last days to disallow), read by tools/au_schedule.py; the APH calendar is blocked")
BILLS = ("au_instruments", "title_id", "name")
FEED = "au-schedule"
HOUSE = {"house": "House of Representatives", "senate": "Senate"}
FRL_TITLE = "https://www.legislation.gov.au/{0}/latest/text"


def _rows(conn, sql, params=()):
    import sqlite3
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        return None


def read_store(conn, today, days, log=print):
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    latest = _rows(conn, "SELECT MAX(last_seen) AS d FROM au_sitting_days")
    if latest is None or not latest[0]["d"]:
        return agenda.fetched([], gaps=["the Register's sitting days have not been read into this "
                                        "store (tools/au_schedule.py)"])
    latest = latest[0]["d"]
    points = []
    for r in _rows(conn, "SELECT * FROM au_sitting_days WHERE last_seen = ? AND date >= ? AND "
                         "date <= ? ORDER BY date, chamber", (latest, today, until)) or []:
        points.append(agenda.point("sitting-{0}-{1}".format(r["chamber"], r["date"]), r["date"],
                                   "Sitting day ({0} instrument(s)' disallowance clocks end)".format(
                                       r["instruments"] or 0),
                                   body=HOUSE.get(r["chamber"], r["chamber"]), kind="plenary",
                                   status="due to sit"))
    for r in _rows(conn, "SELECT * FROM au_instruments WHERE open = 1 AND last_seen = ?", (latest,)) or []:
        for chamber, col in (("house", "last_day_house"), ("senate", "last_day_senate")):
            day = (r[col] or "")[:10]
            if not day or not (today <= day <= until):
                continue
            points.append(agenda.point(
                "disallow-{0}-{1}".format(r["title_id"], chamber), day, r["name"],
                body="Last day to disallow ({0})".format(HOUSE[chamber]), kind="other",
                refs=[r["title_id"]], url=FRL_TITLE.format(r["title_id"]),
                status="disallowance deadline"))
    sit = sorted(p["date"] for p in points if p["kind"] == "plenary")
    log("au-agenda: {0} sitting day(s) and {1} disallowance deadline(s) in the window "
        "(the Register, read {2})".format(len(sit), len(points) - len(sit), latest))
    return agenda.fetched(points, next_sitting=sit[0] if sit else None,
                          note="sitting days are those on which a disallowance clock ends; the APH "
                               "calendar and Notice Papers are blocked, so no business is dated")
