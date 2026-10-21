"""EU dossier tracker: the bills-board analog for watched EP procedures.

    python3 tools/eu_dossiers.py

Phase 2a of the EU monitor (Christopher, 2026-09-01: build phase 2 in the
spec's order). Each dossier in config/eu_watchlist.yaml is fetched from the
EP Open Data procedures endpoint weekly; a change of current_stage is
MOVEMENT and is recorded and marked in the EU edition, exactly as the
Westminster board marks "▲ moved".

Why a watchlist and not enumeration: the procedures listing returns ids
without titles, so taxonomy-matching every EU procedure would cost one
detail fetch each against a 500-requests-per-5-minutes limit. The board is
curated -- verified ids with a why: line -- and matched adopted texts will
auto-PROPOSE additions later (phase 2c); a human confirms, as with the
Westminster watchlist.

DATES (21 October 2026, UK-parity package 14). The same procedure record
lists every activity of the dossier with its date (consists_of: referral,
draft report and opinions tabled, committee votes, trilogues, plenary
debate, vote and decision) and the plenary slots it was booked into
(was_scheduled_in). The board used to keep the stage alone, so the bill
timelines had one dated event for one of the three watched dossiers; each
activity is now kept in eu_dossier_events (no extra request: the reply was
already fetched). An activity no longer listed is left alone, never deleted:
the record only grows. The fetch goes through src/robots_guard.guard like
every other (data.europarl.europa.eu/api/ is a documented API, so it passes
unasked).

Separation guarantee: writes eu_dossiers and eu_dossier_events only.
ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, eulabel
from src.http import FetchError, HttpClient
from src.robots_guard import guard

PROC = ("https://data.europarl.europa.eu/api/v2/procedures/{0}"
        "?format=application%2Fld%2Bjson")

# The procedure-phase authority codes seen so far, spelled out for the
# edition. An UNKNOWN code renders as itself -- never guessed.
STAGE_LABEL = {
    "RDG1": "First reading",
    "RDG2": "Second reading",
    "RDG3": "Third reading",
    "CONCIL": "Conciliation",
    "PREPAR": "Preparatory phase",
    "AWAITING_DECISION": "Awaiting decision",
}


def stage_code(uri):
    """'.../procedure-phase/RDG1' -> 'RDG1'; None stays None."""
    return uri.rstrip("/").rsplit("/", 1)[-1] if uri else None


def activities(data):
    """[(activity_id, date, type code, stage code, foreseen)] of one
    procedure record: its activities, then its booked plenary slots."""
    out = []
    for key, foreseen in (("consists_of", 0), ("was_scheduled_in", 1)):
        for a in data.get(key) or []:
            if not isinstance(a, dict):
                continue
            aid = a.get("activity_id") or stage_code(a.get("id"))
            date = (a.get("activity_date") or "")[:10] or None
            if not aid or not date:
                continue
            out.append((aid, date, stage_code(a.get("had_activity_type")),
                        stage_code(a.get("occured_at_stage")), foreseen))
    return out


def store_events(conn, pid, data, today):
    """Upsert one dossier's activities into eu_dossier_events; returns how
    many are new."""
    new = 0
    for aid, date, kind, stage, foreseen in activities(data):
        held = conn.execute("SELECT 1 FROM eu_dossier_events WHERE process_id = ? AND "
                            "activity_id = ?", (pid, aid)).fetchone()
        conn.execute(
            "INSERT INTO eu_dossier_events (process_id, activity_id, date, activity_type, "
            "stage, foreseen, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?) "
            "ON CONFLICT(process_id, activity_id) DO UPDATE SET date=excluded.date, "
            "activity_type=excluded.activity_type, stage=excluded.stage, "
            "foreseen=excluded.foreseen, last_seen=excluded.last_seen",
            (pid, aid, date, kind, stage, foreseen, today, today))
        new += 0 if held else 1
    return new


def load_watchlist():
    import yaml
    with open(os.path.join(ROOT, "config", "eu_watchlist.yaml"),
              encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get("dossiers") or []


def track(conn, client, watchlist, today, log=print):
    moved = gaps = 0
    for d in watchlist:
        pid = d["process_id"]
        try:
            reply = client.get_json(PROC.format(pid), "eu-dossiers", pid,
                                    archive=False)
        except FetchError as exc:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) "
                         "VALUES (?,?,?)",
                         (today, "eu-dossiers", "{0}: {1}".format(pid,
                                                                  exc.cause)))
            log("  [gap] {0}: {1}".format(pid, exc.cause))
            gaps += 1
            continue
        data = (reply.get("data") or [{}])[0]
        events = store_events(conn, pid, data, today)
        if events:
            log("  {0}: {1} dated activit{2} new".format(
                d.get("label") or pid, events, "y" if events == 1 else "ies"))
        stage = stage_code(data.get("current_stage"))
        title = eulabel.english(data.get("process_title")) or d.get("title")
        prev = conn.execute("SELECT stage FROM eu_dossiers WHERE "
                            "process_id = ?", (pid,)).fetchone()
        prev_stage = prev["stage"] if prev else None
        if prev and prev_stage != stage:
            moved += 1
            log("  MOVED: {0} {1} -> {2}".format(d.get("title") or pid,
                                                 prev_stage, stage))
        conn.execute(
            "INSERT INTO eu_dossiers (process_id, label, title, stage, "
            "prev_stage, moved_date, areas, why, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(process_id) DO UPDATE SET title=excluded.title, "
            "prev_stage=CASE WHEN eu_dossiers.stage != excluded.stage "
            "THEN eu_dossiers.stage ELSE eu_dossiers.prev_stage END, "
            "moved_date=CASE WHEN eu_dossiers.stage != excluded.stage "
            "THEN excluded.last_seen ELSE eu_dossiers.moved_date END, "
            "stage=excluded.stage, areas=excluded.areas, why=excluded.why, "
            "last_seen=excluded.last_seen",
            (pid, d.get("label"), title, stage, None, None,
             ",".join(str(a) for a in d.get("areas") or []),
             (d.get("why") or "").strip(), today, today))
    conn.commit()
    return moved, gaps


def board_rows(conn, today):
    """The edition's dossier board, movement first."""
    rows = conn.execute("SELECT * FROM eu_dossiers ORDER BY label").fetchall()
    out = []
    for r in rows:
        if r["first_seen"] == today:
            movement = "NEW"
        elif r["moved_date"] == today:
            movement = "▲ moved ({0} → {1})".format(
                STAGE_LABEL.get(r["prev_stage"], r["prev_stage"]),
                STAGE_LABEL.get(r["stage"], r["stage"]))
        else:
            movement = "no change"
        out.append({
            "label": r["label"], "title": r["title"],
            "stage": STAGE_LABEL.get(r["stage"], r["stage"] or "?"),
            "movement": movement, "why": r["why"],
            "url": "https://oeil.europarl.europa.eu/oeil/en/procedure-file"
                   "?reference={0}".format(r["label"]),
        })
    return out


def main():
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), "eu-dossiers")
    conn = db.init_db(db.connect(os.path.join(ROOT, "data",
                                              "parl-monitor.db")))
    today = datetime.date.today().isoformat()
    wl = load_watchlist()
    moved, gaps = track(conn, client, wl, today)
    dated = conn.execute("SELECT COUNT(DISTINCT process_id), COUNT(*) FROM eu_dossier_events "
                         "WHERE foreseen = 0").fetchone()
    print("eu-dossiers: {0} tracked, {1} moved, {2} gap(s); {3} dossier(s) dated, "
          "{4} dated activities held.".format(len(wl), moved, gaps, dated[0], dated[1]))
    for r in board_rows(conn, today):
        print("  {0} | {1} | {2} | {3}".format(
            r["label"], (r["title"] or "?")[:60], r["stage"], r["movement"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
