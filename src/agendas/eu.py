"""The European Parliament: plenary debates and votes, and the watched
committees' meetings, in the shared agenda table (src/agenda.py), for the
countdown layout of the EU edition (tools/eu_monitor.py, 19 October 2026).

NO SECOND READ OF THE SOURCES. tools/eu_agenda.py reads each plenary
sitting's foreseen activities from the EP's Open Data API (90 days ahead)
into eu_agenda; tools/eu_committees.py reads the watched committees'
meetings (LIBE, FEMM, JURI, EMPL, CULT, DROI; three months ahead) from
eMeeting into eu_cmte_meetings. Their docstrings have the sources. This
module maps what they stored (`read_store`), so jobs/eu-weekly.sh runs
`tools/country_agenda.py eu` after both.

  * PLENARY: one point per foreseen debate or vote (activity type
    PLENARY_*; the sitting's own section headers, MEETING_PART, are left
    out), dated by its sitting day, the EP's English label verbatim;
  * COMMITTEES: one point per meeting, body 'Committee <ORGAN>', its title
    as eMeeting prints it; these points mainly date the committees' weeks
    for the sitting-days line;
  * COMMITTEE AGENDA POINTS (20 October 2026, branch gaps-europe): each
    point of a published committee agenda (eu_cmte_agenda, src/eu_cmte_agenda.py:
    eMeeting's agenda route, every committee), one point each, body
    'Committee <ORGAN>', its title, its OEIL procedure as a ref (so a watched
    dossier's point is watched), 'vote' or 'debate' as the detail. Procedural
    points (adoption of the agenda, next meetings) are left out.

Refs: a procedure reference printed in a label ('2022/0155(COD)') becomes
the dossier key ('2022-0155'), joined to eu_dossiers; config/eu_watchlist.yaml
is the edition adapter's watchlist (src/editions/eu.py).
"""

from __future__ import annotations

import datetime
import re

from src import agenda

CC = "eu"
SOURCE = ("the European Parliament's foreseen plenary activities (Open Data API) and its "
          "committees' meetings (eMeeting), read by tools/eu_agenda.py and tools/eu_committees.py")
BILLS = ("eu_dossiers", "process_id", "title", None)
FEED = "eu-agenda"
PLENARY_URL = "https://www.europarl.europa.eu/plenary/en/agenda.html"
EMEETING = "https://emeeting.europarl.europa.eu/emeeting/committee/en/agenda/{0}"
_PROC = re.compile(r"\b(\d{4})/(\d{4})\((?:COD|CNS|APP|NLE|INI|INL|BUD|DEC|RSP|RPS|ACI|AVC)\)")
KIND = {"PLENARY_VOTE": "plenary", "PLENARY_DEBATE": "plenary", "PLENARY_KEY_DEBATE": "plenary"}


def _rows(conn, sql, params=()):
    import sqlite3
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        return None


def refs_of(text):
    return ["{0}-{1}".format(a, b) for a, b in _PROC.findall(text or "")]


def read_store(conn, today, days, log=print):
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    plen = _rows(conn, "SELECT * FROM eu_agenda WHERE date >= ? AND date <= ? ORDER BY date, activity_id",
                 (today, until))
    if plen is None:
        return agenda.fetched([], gaps=["the plenary agenda has not been read into this store "
                                        "(tools/eu_agenda.py)"])
    seen = _rows(conn, "SELECT MAX(last_seen) AS d FROM eu_agenda")
    latest = seen[0]["d"] if seen else None
    points = []
    for r in plen:
        if r["last_seen"] != latest or not str(r["activity_type"] or "").startswith("PLENARY"):
            continue
        kind_word = str(r["activity_type"]).replace("PLENARY_", "").replace("_", " ").lower()
        points.append(agenda.point(r["activity_id"], r["date"], r["label"], body="Plenary",
                                   kind="plenary", detail=kind_word, refs=refs_of(r["label"]),
                                   url=PLENARY_URL, status=kind_word))
    cm_seen = _rows(conn, "SELECT MAX(last_seen) AS d FROM eu_cmte_meetings")
    cm_latest = cm_seen[0]["d"] if cm_seen else None
    for r in _rows(conn, "SELECT * FROM eu_cmte_meetings WHERE date >= ? AND date <= ? AND last_seen = ? "
                         "ORDER BY date, uid", (today, until, cm_latest)) or []:
        points.append(agenda.point(r["uid"], (r["date"] or "")[:10], r["title"] or r["committee"],
                                   body="Committee {0}".format(r["committee"]), kind="committee",
                                   detail=r["reference"], refs=refs_of(r["title"]),
                                   url=EMEETING.format(r["reference"]) if r["reference"] else None))
    pts_seen = _rows(conn, "SELECT MAX(last_seen) AS d FROM eu_cmte_agenda")
    pts_latest = pts_seen[0]["d"] if pts_seen else None
    n_items = 0
    for r in _rows(conn, "SELECT * FROM eu_cmte_agenda WHERE kind = 'item' AND dropped = 0 AND date >= ? "
                         "AND date <= ? AND last_seen = ? ORDER BY date, time, meeting_ref, item_no",
                   (today, until, pts_latest)) or []:
        n_items += 1
        points.append(agenda.point("{0}#{1}".format(r["meeting_ref"], r["item_key"]), r["date"], r["title"],
                                   body="Committee {0}".format(r["committee"]), kind="committee",
                                   time=r["time"], detail="vote" if r["vote"] else "debate",
                                   refs=refs_of(r["procedure_ref"] or "") + refs_of(r["title"]),
                                   url=EMEETING.format(r["meeting_ref"]),
                                   status="vote" if r["vote"] else None))
    sit = sorted(p["date"] for p in points if p["kind"] == "plenary")
    log("eu-agenda (shared): {0} plenary point(s), {1} committee meeting(s), {2} committee agenda point(s) "
        "in the window".format(len(sit), len(points) - len(sit) - n_items, n_items))
    return agenda.fetched(points, next_sitting=sit[0] if sit else None)
