"""Australia: what the open sources say is coming in the Commonwealth
Parliament, in the shared agenda table (src/agenda.py), for the countdown
layout of the Australian edition (tools/au_monitor.py, 19 October 2026).

(29 October 2026) Committees' REPORTING DATES and the Senate's NOTICES OF
MOTION given aloud, from the Hansard: see the end of this module.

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
import re

from src import agenda

CC = "au"
SOURCE = ("HouseLive (the House's calendar, Daily Program and Notice Paper) and the Federal "
          "Register of Legislation's disallowance clocks, read by tools/au_schedule.py; committees' "
          "reporting dates and the Senate's notices of motion given aloud, from the Hansard "
          "(tools/au_committees.py, tools/au_debates.py); the Senate's Notice Paper is on aph.gov.au, "
          "which is blocked")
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
    points += committee_dates(conn, today, until)
    points += notices(conn, today, until)
    sit = sorted({p["date"] for p in points if p["item_id"].startswith("sitting-")})
    log("au-agenda: {0} sitting day(s), {1} House business line(s), {2} disallowance deadline(s), {3} committee "
        "reporting date(s) and {4} Senate notice(s) of motion in the window (read {5})".format(
            len(sit), sum(1 for p in points if p["item_id"].startswith("house-")),
            sum(1 for p in points if p["item_id"].startswith("disallow-")),
            sum(1 for p in points if p["item_id"].startswith("cmte-")),
            sum(1 for p in points if p["item_id"].startswith("notice-")), latest))
    return agenda.fetched(points, next_sitting=sit[0] if sit else None,
                          note="the House's days and business are HouseLive's (a Daily Program is up the "
                               "afternoon before its sitting); the Senate's days are those on which a "
                               "disallowance clock ends, and its Notice Paper is on aph.gov.au, which is blocked: "
                               "of the Senate's business only the notices of motion given aloud in the Hansard "
                               "(one sitting day ahead) and the committees' reporting dates the Hansard records "
                               "are here")


# --- what the Hansard says is coming (29 October 2026) ------------------------------
#
# The Senate's Notice Paper is on aph.gov.au (blocked). Two things its Hansard
# says are read instead (Chris, 29 October 2026, "fill all gaps we can"):
#   * a committee's REPORTING DATE: set when the Senate refers a bill or a
#     matter "for inquiry and report by <date>" (a reference motion, or the
#     Selection of Bills Committee's report it adopts) or extends one
#     (au_committee_events, tools/au_committees.py). The latest date set for
#     an inquiry stands; a negatived motion sets none. Kind 'committee',
#     item 'cmte-<event>', refs its bills (au_bills joins their areas);
#   * a NOTICE OF MOTION given aloud ("I give notice that, on the next day of
#     sitting, I shall move ..."), stored with the debates on our ground
#     (au_speeches kind 'notice', tools/au_debates.py), dated to the next
#     sitting day the store knows within three weeks (au_sitting_days); one
#     with no known next sitting day is left out, never guessed. It reaches
#     one sitting day ahead only, and notices given in writing (most of them)
#     are on the Notice Paper alone.

NOTICE_DAYS = 21
_SHALL = re.compile(r"^.*?\bI shall move:?\s*", re.I)
SENATE_URL = "https://www.openaustralia.org.au/senate/?id={0}"


def committee_dates(conn, today, until):
    rows = _rows(conn, "SELECT * FROM au_committee_events WHERE report_by IS NOT NULL AND "
                       "(outcome IS NULL OR outcome != 'negatived') AND kind IN ('referral', 'reference', "
                       "'appointment', 'reporting_date') ORDER BY date, event_key") or []
    latest = {}
    for r in rows:
        try:
            bills = [b for b in json.loads(r["bills"] or "[]") if b]
            titles = [t for t in json.loads(r["bill_titles"] or "[]") if t]
        except (TypeError, ValueError):
            bills, titles = [], []
        key = (r["committee"].lower(), tuple(sorted(bills)) or tuple(sorted(titles)) or (r["subject"] or "").lower())
        latest[key] = (r, bills, titles)        # the last one set stands
    out = []
    for r, bills, titles in latest.values():
        if not (today <= r["report_by"] <= until):
            continue
        what = "; ".join(titles) or r["subject"] or r["committee"]
        out.append(agenda.point(
            "cmte-" + r["event_key"], r["report_by"], "Report due: {0}".format(what),
            body="{0} committee: {1}".format("Senate" if r["chamber"] == "senate" else "House", r["committee"]),
            kind="committee", refs=bills, url=r["url"],
            detail="reporting date set in the Senate on {0}{1}".format(
                r["date"], " ({0})".format(r["via"]) if r["via"] else ""),
            status="reporting date", text="{0} {1}".format(what, r["excerpt"] or "")))
    return out


def notices(conn, today, until):
    days = sorted({r[0] for r in (_rows(conn, "SELECT DISTINCT date FROM au_sitting_days") or [])})
    out = []
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=NOTICE_DAYS)).isoformat()
    for r in _rows(conn, "SELECT * FROM au_speeches WHERE kind = 'notice' AND chamber = 'senate' AND date >= ? "
                         "ORDER BY date, speech_key", (since,)) or []:
        text = r["excerpt"] or ""
        if "give notice" not in text.lower():
            continue
        cap = (datetime.date.fromisoformat(r["date"]) + datetime.timedelta(days=NOTICE_DAYS)).isoformat()
        nxt = next((d for d in days if r["date"] < d <= cap), None)
        if not nxt or not (today <= nxt <= until):
            continue
        try:
            bills = [b for b in json.loads(r["bill_ids"] or "[]") if b]
        except (TypeError, ValueError):
            bills = []
        out.append(agenda.point(
            "notice-" + r["speech_key"], nxt, _SHALL.sub("", text).strip() or text,
            body="Senate: notice of motion by {0}".format(r["name"] or "a senator"), kind="other",
            refs=bills, url=r["url"], status="notice given {0} for the next day of sitting".format(r["date"])))
    return out
