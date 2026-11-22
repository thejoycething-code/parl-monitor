"""Ireland: the Dáil, the Seanad and the Oireachtas committees' week ahead,
in the shared agenda table (src/agenda.py), for the countdown layout of the
Irish edition (tools/ie_monitor.py, 19 October 2026).

NO SECOND READ OF THE SOURCE. The Oireachtas's "Detailed schedule" page
(www.oireachtas.ie/en/detailed-schedule/) is read once a run by
tools/ie_schedule.py, which stores every line in ie_schedule and every day's
state in ie_schedule_days (its docstring has the source, the robots.txt
reading and when each House posts its week). This module only maps what that
step stored into points (`read_store`), so jobs/ie-weekly.sh runs
`tools/country_agenda.py ie` AFTER `tools/ie_schedule.py`.

  * one point per scheduled line of the LATEST read (last_seen = the newest
    read in ie_schedule), dated today to `days` on: the Dáil's and the
    Seanad's lines are plenary points (body 'Dáil Éireann', 'Seanad
    Éireann'), a committee meeting a committee point (body the committee's
    name), each with its time and the page's own words verbatim;
  * refs: the bill KEY the line links ('2026/95', tools/ie_rollcalls.bill_key),
    joined to ie_bills by key for its areas and tier; a bill the line only
    NAMES stays words (`detail`), never a key (CLAUDE.md: never by title);
  * the next sitting: the first day ahead a House has business listed, else
    the day its "resumes on" note gives (ie_schedule_days.note), so a recess
    week's sitting line can say when the Dáil is back.

Lines the page prints only as stage directions ("SOS", "Dáil adjourns") are
left out: they are timings, not business. Classification is src/agenda.py's
(the shared taxonomy, config/watchlist-ie.yaml by key) on the line's own
words with members' offices stripped, as tools/ie_schedule.py classifies.
"""

from __future__ import annotations

import datetime
import re

from src import agenda

CC = "ie"
SOURCE = "the Oireachtas's detailed schedule (Dáil, Seanad and committees), read by tools/ie_schedule.py"
BILLS = ("ie_bills", "bill_key", "title")
FEED = "ie-schedule"
PAGE_URL = "https://www.oireachtas.ie/en/detailed-schedule/"
BODY = {"dail": "Dáil Éireann", "seanad": "Seanad Éireann"}
STAGE_DIRECTION = re.compile(r"^(SOS|Suspension of sitting|(Dáil|Seanad)( Éireann)? adjourns?\.?)$", re.I)
_RESUMES = re.compile(r"resumes on \w+,?\s+(\d{1,2})\s+(\w+)\s+(\d{4})", re.I)
MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july",
                                      "august", "september", "october", "november", "december"), 1)}


def _strip(text):
    try:
        import ie_rollcalls
        return ie_rollcalls.strip_offices(text)
    except Exception:                               # noqa: BLE001 - tools/ not on the path
        return text


def resumes_on(note):
    """'Dáil Éireann resumes on Tuesday, 20 October 2026' -> '2026-10-20'."""
    m = _RESUMES.search(note or "")
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def point_of(r):
    """An agenda point from one ie_schedule row (a sqlite3.Row or a dict)."""
    chamber = r["chamber"]
    text = " ".join(str(r["text"] or "").split())
    plenary = chamber in BODY
    body = BODY.get(chamber) or (r["committee"] or "Oireachtas committee")
    refs = [r["bill_key"]] if r["bill_key"] else []
    title = text or ("Meeting" if not plenary else "Business")
    detail = "names {0}".format(r["bill_named"]) if r["bill_named"] and not refs else None
    return agenda.point(r["item_key"], r["date"], title, body=body,
                        kind="plenary" if plenary else "committee", time=r["time"], detail=detail,
                        refs=refs, url=r["url"] or PAGE_URL, text=_strip(text))


def read_store(conn, today, days, log=print):
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    try:
        latest = conn.execute("SELECT MAX(last_seen) FROM ie_schedule").fetchone()[0]
    except Exception:                               # noqa: BLE001 - the table is missing
        latest = None
    if not latest:
        return agenda.fetched([], gaps=["the Oireachtas schedule has not been read into this store "
                                        "(tools/ie_schedule.py)"])
    import sqlite3
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM ie_schedule WHERE last_seen = ? AND date >= ? AND date <= ? "
                        "ORDER BY date, time, item_key", (latest, today, until)).fetchall()
    points = [point_of(r) for r in rows
              if not STAGE_DIRECTION.match(" ".join(str(r["text"] or "").split()))]
    # The next sitting: a House's first listed day ahead, else its "resumes on".
    plenary = sorted(p["date"] for p in points if p["kind"] == "plenary")
    nxt = plenary[0] if plenary else None
    notes = []
    for chamber in ("dail", "seanad"):
        got = conn.execute("SELECT date, status, note FROM ie_schedule_days WHERE chamber = ? AND "
                           "last_seen = ? AND date >= ? ORDER BY date", (chamber, latest, today)).fetchall()
        back = next((resumes_on(g["note"]) for g in got if resumes_on(g["note"])), None)
        if back and back >= today and not any(p["kind"] == "plenary" and p["body"] == BODY[chamber]
                                              for p in points):
            notes.append("{0}: no business posted yet; it resumes on {1}".format(BODY[chamber], back))
            nxt = min(x for x in (nxt, back) if x)
    log("ie-agenda: {0} line(s) from the schedule read {1} ({2} Dáil/Seanad, {3} committee)".format(
        len(points), latest, sum(p["kind"] == "plenary" for p in points),
        sum(p["kind"] != "plenary" for p in points)))
    note = "; ".join(notes) or None
    if latest < today:
        note = ((note + "; ") if note else "") + "the schedule was read {0}".format(latest)
    return agenda.fetched(points, next_sitting=nxt, note=note)
