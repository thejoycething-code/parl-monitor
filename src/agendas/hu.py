"""Hungary: the Országgyűlés's sitting days in the shared agenda table
(src/agenda.py), from what tools/hu_rollcalls.py stored (20 October 2026).

NO SECOND READ OF THE SOURCE. The W-API's `ulesnap` service (the term's
sitting days: date, the term's sitting-day number, the session, ordinary or
extraordinary) is read once a run by tools/hu_rollcalls.py into hu_sittings,
and every paper's events (`iromany`) into hu_paper_events. This module only
maps them into points (`read_store`), so jobs/hu-weekly.sh runs
`tools/country_agenda.py hu` AFTER the collector.

  * one plenary point per sitting day from today to `days` on, titled with
    the record's own words ("Rendes ülésnap, 38. ülésnap");
  * refs: the papers with an event dated that day (a debate opened, a vote,
    a committee report), joined to hu_papers by key for their areas and tier
    (never by title). Chairing lines ("ülésvezetés") and speeches are not
    business of their own and are left out;
  * the next sitting: the first listed day ahead.

MEASURED (20 October 2026): `ulesnap` lists the days as they are held (the
newest was 19 October, day 37), not the days announced ahead, and the W-API
has no agenda (napirend) service. So the agenda's horizon is usually today;
the Coverage line says so ("the W-API lists sitting days as they are held;
the last was ..."). The parliament's published agenda sits on its web pages,
behind the CAPTCHA; it is not read.
"""

from __future__ import annotations

import datetime

from src import agenda

CC = "hu"
SOURCE = "the Országgyűlés's W-API (sitting days and papers' events), read by tools/hu_rollcalls.py"
BILLS = ("hu_papers", "paper_key", "title", "tier")
SKIP_EVENTS = ("ülésvezetés", "felszólalás", "kétperces felszólalás", "vezérszónoki felszólalás",
               "Előadói válasz", "felkért szószóló")


def read_store(conn, today, days, log=print):
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    try:
        latest = conn.execute("SELECT MAX(date), MAX(last_seen) FROM hu_sittings").fetchone()
    except Exception:                               # noqa: BLE001 - the table is missing
        latest = None
    if not latest or not latest[0]:
        return agenda.fetched([], gaps=["the Országgyűlés's sitting days have not been read into "
                                        "this store (tools/hu_rollcalls.py)"])
    last_day, read_on = latest
    rows = conn.execute("SELECT date, day_no, kind, session, note FROM hu_sittings WHERE date >= ? "
                        "AND date <= ? ORDER BY date", (today, until)).fetchall()
    points = []
    for date, day_no, kind, session, note in rows:
        refs = [r[0] for r in conn.execute(
            "SELECT DISTINCT paper_key FROM hu_paper_events WHERE date = ? AND description NOT IN "
            "({0}) ORDER BY paper_key".format(",".join("?" * len(SKIP_EVENTS))),
            (date,) + SKIP_EVENTS)]
        title = "{0} ülésnap{1}".format(kind or "", ", {0}. ülésnap".format(day_no) if day_no else "")
        points.append(agenda.point("hu-ulesnap-{0}".format(date), date, title.strip(),
                                   body="Országgyűlés", kind="plenary", detail=note or session,
                                   refs=refs, url="https://www.parlament.hu/"))
    nxt = next((p["date"] for p in points if p["date"] >= today), None)
    note = ("the W-API lists sitting days as they are held, not ahead; the last was {0}"
            .format(last_day) if not nxt or nxt == today else None)
    if read_on and read_on < today:
        note = ((note + "; ") if note else "") + "the sitting days were read {0}".format(read_on)
    log("hu-agenda: {0} sitting day(s) from {1}; last sitting day on record {2}".format(
        len(points), today, last_day))
    return agenda.fetched(points, horizon=max([p["date"] for p in points] or [today]),
                          next_sitting=nxt, note=note)
