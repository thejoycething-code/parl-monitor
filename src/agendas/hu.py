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

COMMITTEE MEETINGS (21 October 2026, UK-parity package 7). The W-API's
`bizottsag` record names each committee's NEXT meeting (its invitation's date
and time and a link to the invitation on parlament.hu), which
tools/hu_rollcalls.py keeps in hu_committee_meetings (every invitation it has
seen, so a meeting stays listed after the API moves on). One committee point
per invitation dated from today to `days` on: body the committee's name
verbatim, title "Bizottsági ülés" with the time, the invitation as its URL.
The invitation's agenda (napirend) is on that page, behind the CAPTCHA, and
is not read: a point has no refs and is on our ground only through the
committee's own name, never guessed from what it might discuss. On 21
October 2026, 3 of 28 bodies had an invitation out (22, 21 and 27 October).

INVITATIONS FROM THE PUBLIC PAGES (15 November 2026, tools/hu_felicitas.py
invitations_step, while the W-API refuses us). The invitation's own page
gives the agenda, so a point from it carries the agenda items as its detail
and as the text it is classified on, the papers the items name ('T/961',
joined to hu_papers by key) as refs, and the room. A withdrawn invitation (no
longer listed) is not a point.
"""

from __future__ import annotations

import datetime
import json
import re

from src import agenda

CC = "hu"
SOURCE = ("the Országgyűlés's W-API (sitting days, papers' events and committees' meeting "
          "invitations), read by tools/hu_rollcalls.py")
BILLS = ("hu_papers", "paper_key", "title", "tier")
PAPER_KEY = re.compile(r"\b([A-Z]{1,2}/\d+)\b")
SKIP_EVENTS = ("ülésvezetés", "felszólalás", "kétperces felszólalás", "vezérszónoki felszólalás",
               "Előadói válasz", "felkért szószóló")


def read_store(conn, today, days, log=print):
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    try:
        latest = conn.execute("SELECT MAX(date), MAX(last_seen) FROM hu_sittings").fetchone()
    except Exception:                               # noqa: BLE001 - the table is missing
        latest = None
    no_days = not latest or not latest[0]
    last_day, read_on = (None, None) if no_days else latest
    rows = [] if no_days else conn.execute("SELECT date, day_no, kind, session, note FROM hu_sittings WHERE date >= ? "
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
    try:
        meetings = conn.execute(
            "SELECT m.committee_id, m.date, m.time, COALESCE(c.name, m.name), m.url, c.kind, "
            "m.place, m.agenda FROM hu_committee_meetings m LEFT JOIN hu_committees c "
            "USING (committee_id) WHERE m.date >= ? AND m.date <= ? AND m.withdrawn IS NULL "
            "ORDER BY m.date, m.time", (today, until)).fetchall()
    except Exception:                               # noqa: BLE001 - an older store
        try:
            meetings = [r + (None, None) for r in conn.execute(
                "SELECT m.committee_id, m.date, m.time, COALESCE(c.name, m.name), m.url, c.kind "
                "FROM hu_committee_meetings m LEFT JOIN hu_committees c USING (committee_id) "
                "WHERE m.date >= ? AND m.date <= ? ORDER BY m.date, m.time", (today, until))]
        except Exception:                           # noqa: BLE001 - no committees yet
            meetings = []
    for cid, date, time_, name, url, kind, place, raw in meetings:
        try:
            items = [str(x) for x in json.loads(raw)] if raw else []
        except (TypeError, ValueError):
            items = []
        text = " ".join(items) or None
        refs = []
        for key in sorted(set(PAPER_KEY.findall(text or ""))):
            if conn.execute("SELECT 1 FROM hu_papers WHERE paper_key = ?", (key,)).fetchone():
                refs.append(key)
        detail = "; ".join(x for x in ([place] if place else []) + items) or kind
        points.append(agenda.point("hu-bizottsag-{0}-{1}{2}".format(cid, date, (
            "-" + time_.replace(":", "")) if time_ else ""), date, "Bizottsági ülés", body=name,
            kind="committee", time=time_ or None, detail=detail, url=url, refs=refs, text=text))
    if no_days:
        # The committees' invitations stand on their own (the sitting days come
        # from the same collector's ulesnap step, which may not have run yet).
        return agenda.fetched(points, horizon=max([p["date"] for p in points] or [today]),
                              gaps=["the Országgyűlés's sitting days have not been read into "
                                    "this store (tools/hu_rollcalls.py)"])
    nxt = next((p["date"] for p in points if p["date"] >= today and p["kind"] == "plenary"), None)
    note = ("the W-API lists sitting days as they are held, not ahead; the last was {0}"
            .format(last_day) if not nxt or nxt == today else None)
    if read_on and read_on < today:
        note = ((note + "; ") if note else "") + "the sitting days were read {0}".format(read_on)
    log("hu-agenda: {0} sitting day(s) and {1} committee meeting(s) from {2}; last sitting day "
        "on record {3}".format(len(rows), len(meetings), today, last_day))
    return agenda.fetched(points, horizon=max([p["date"] for p in points] or [today]),
                          next_sitting=nxt, note=note)
