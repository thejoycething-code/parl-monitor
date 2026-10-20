"""Australia: what the open sources say is coming in the Commonwealth
Parliament, in the shared agenda table (src/agenda.py), for the countdown
layout of the Australian edition (tools/au_monitor.py, 19 October 2026).

THE APH CALENDAR IS BLOCKED, as tools/au_schedule.py says at length: the APH
sitting calendar, both Notice Papers, the Daily Programs and committee
deadlines live on www.aph.gov.au and ParlInfo, which refuse the laptop, the
Mac Mini and GitHub's runners (an Azure WAF 403). They are not worked around.
Since 20 October 2026 the HOUSE's own calendar, Daily Program and Notice
Paper are read from HouseLive (live.reps.gov.au, the House of
Representatives' own site; src/au_houselive.py), so a House bill set down
for a day is dated; the Senate's business still is not.

WHAT IS HERE, from the store tools/au_schedule.py fills (no second request):

  * SITTING DAYS (au_sitting_days): every day still ahead on which an
    instrument's disallowance clock ends in a House. Each is a day that House
    is due to sit, by the Federal Register's own copy of the calendar; not
    every sitting day (a day on which no clock ends is missing). One plenary
    point per House per day, 'Sitting day', which the sitting-days line reads
    and which is never on our ground by itself;
  * THE HOUSE'S BUSINESS (au_house_business, 20 October 2026): one point per
    Daily Program item (plenary, its time and rubric) and per Notice Paper
    entry that links a bill (kind 'other', "may be called"), refs the
    ParlInfo bill IDs it links ('r7553'), joined to au_bills for areas and
    tier (BILLS names both tables);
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
import json

from src import agenda

CC = "au"
SOURCE = ("HouseLive (the House's calendar, Daily Program and Notice Paper) and the Federal "
          "Register of Legislation's disallowance clocks, read by tools/au_schedule.py; the Senate's "
          "business is on aph.gov.au, which is blocked")
BILLS = (("au_instruments", "title_id", "name"), ("au_bills", "bill_id", "title"))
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
        what = ("Sitting day (the House's calendar)" if r["source"] == "houselive-calendar" else
                "Sitting day ({0} instrument(s)' disallowance clocks end)".format(r["instruments"] or 0))
        points.append(agenda.point("sitting-{0}-{1}".format(r["chamber"], r["date"]), r["date"], what,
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
    for r in _rows(conn, "SELECT * FROM au_house_business WHERE date >= ? AND date <= ? "
                         "ORDER BY date, item_id", (today, until)) or []:
        try:
            bills = [b for b in json.loads(r["bills"] or "[]") if b]
        except (TypeError, ValueError):
            bills = []
        points.append(agenda.point("house-" + r["item_id"], r["date"], r["text"], body=HOUSE["house"],
                                   kind="plenary" if r["source"] == "program" else "other",
                                   time=r["time"], refs=bills, url=r["url"], status=r["status"]))
    sit = sorted({p["date"] for p in points if p["item_id"].startswith("sitting-")})
    log("au-agenda: {0} sitting day(s), {1} House business line(s) and {2} disallowance deadline(s) "
        "in the window (read {3})".format(
            len(sit), sum(1 for p in points if p["item_id"].startswith("house-")),
            sum(1 for p in points if p["item_id"].startswith("disallow-")), latest))
    return agenda.fetched(points, next_sitting=sit[0] if sit else None,
                          note="the House's days and business are HouseLive's (a Daily Program is up the "
                               "afternoon before its sitting); the Senate's days are those on which a "
                               "disallowance clock ends, and its business is on aph.gov.au, which is blocked")
