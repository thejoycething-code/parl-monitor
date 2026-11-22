#!/usr/bin/env python3
"""E-petitions on our issues heading for 100,000 signatures: a DM in time to push our list to them.

    python3 tools/petition_watch.py            # read today's counts, DM what is new
    python3 tools/petition_watch.py --no-dm

Chris, 22 November 2026 ("Build 3 but this will be a rarely used feature for
petitions reaching 100k not 10k"). At 100,000 signatures the Petitions
Committee considers a petition for a Westminster Hall debate. The Sunday pull
(tools/uk_petitions.py) keeps every open petition on our issues in
uk_petitions, with a weekly count in petition_snapshots; this reads the live
count of the ones already past WATCH_FROM, each morning, from
petition.parliament.uk's /petitions/<id>.json (robots-guarded, not archived:
the snapshot table is the record, as for the Sunday feed).

Two alerts per petition, each once (petition_alerts):
  on-course  past WATCH_FROM and, at its pace over the last fortnight, due to
             reach 100,000 before it closes; or already past NEAR.
  reached    100,000 crossed.

Run by jobs/day-sweep.sh in its morning slot. Never fails the job.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.ingest import petitions as pet  # noqa: E402

FEED = "petitions"
TARGET = pet.DEBATE_THRESHOLD
WATCH_FROM = 25000
NEAR = 75000
PACE_DAYS = 14


def candidates(conn):
    """[(id, title, signatures, closing_date, url)] open, on our issues, past WATCH_FROM, not yet alerted 'reached'."""
    try:
        return conn.execute(
            "SELECT petition_id, title, signatures, closing_date, url FROM uk_petitions "
            "WHERE state = 'open' AND signatures >= ? AND petition_id NOT IN "
            "(SELECT petition_id FROM petition_alerts WHERE band = 'reached') ORDER BY signatures DESC",
            (WATCH_FROM,)).fetchall()
    except Exception:                                       # noqa: BLE001 (no Sunday pull yet)
        return []


def pace(conn, pid, now_count, today):
    """Signatures a day over the last PACE_DAYS, from the weekly snapshots and today's count; None when unknown."""
    since = (today - datetime.timedelta(days=PACE_DAYS + 3)).isoformat()
    row = conn.execute("SELECT captured_at, signatures FROM petition_snapshots WHERE petition_id = ? AND captured_at >= ? "
                       "ORDER BY captured_at LIMIT 1", (pid, since)).fetchone()
    if not row:
        return None
    days = (today - datetime.date.fromisoformat(row[0])).days
    return (now_count - row[1]) / days if days > 0 else None


def assess(signatures, rate, closing, today):
    """'reached' | 'on-course' | None, and the projected date (ISO) when on course by pace."""
    if signatures >= TARGET:
        return "reached", None
    due = None
    if rate and rate > 0:
        due = today + datetime.timedelta(days=int((TARGET - signatures) / rate) + 1)
        if closing and due.isoformat() > closing:
            due = None
    if due or signatures >= NEAR:
        return "on-course", due.isoformat() if due else None
    return None, None


def line(band, title, url, signatures, rate, due, closing):
    head = {"reached": "has passed 100,000", "on-course": "is heading for 100,000"}[band]
    bits = ["{0:,} signatures".format(signatures)]
    if rate:
        bits.append("about {0:,} a day".format(int(rate)))
    if due:
        bits.append("due to pass 100,000 around {0}".format(due))
    if closing:
        bits.append("closes {0}".format(closing))
    return "• <{0}|{1}> {2}: {3}.".format(url, title.replace("|", "/").replace(">", ""), head, ", ".join(bits))


def run(conn, client, today, log=print):
    conn.execute(db.PETITION_ALERTS_SQL)
    out = []
    for pid, title, stored, closing, url in candidates(conn):
        try:
            got = client.get_json(pet.PAGE_URL.format(pid) + ".json", FEED, "watch-{0}".format(pid), archive=False)
            p = pet.parse_petition((got or {}).get("data") or {})
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] petition watch: {0}: {1}".format(pid, str(exc)[:160]))
            continue
        count = p.signatures or stored
        rate = pace(conn, pid, count, today)
        band, due = assess(count, rate, p.closing_date or closing, today)
        if not band:
            continue
        cur = conn.execute("INSERT OR IGNORE INTO petition_alerts (petition_id, band, signatures, sent_on) VALUES (?, ?, ?, ?)",
                           (pid, band, count, today.isoformat()))
        if cur.rowcount:
            out.append(line(band, p.action or title, url or pet.PAGE_URL.format(pid), count, rate, due,
                            p.closing_date or closing))
    conn.commit()
    return out


def message(lines, today):
    if not lines:
        return None
    return ("*E-petitions on our issues near 100,000* ({0})\nAt 100,000 the Petitions Committee considers a petition "
            "for a Westminster Hall debate: a push from our list now can carry one over, or brief MPs before "
            "the debate.\n{1}".format(today.isoformat(), "\n".join(lines)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-dm", action="store_true")
    args = ap.parse_args(argv)
    from src import publish, robots_guard
    from src.http import HttpClient
    today = datetime.date.today()
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    lines = run(conn, client, today)
    print("petition watch: {0} new alert(s)".format(len(lines)))
    text = message(lines, today)
    if text and not args.no_dm:
        try:
            result = publish.slack_dm(publish.load_secrets(), text)
            print("DM: {0}".format(result.get("error") or result.get("skipped") or "sent"))
        except Exception as exc:                            # noqa: BLE001
            print("  [gap] petition watch: DM not sent ({0})".format(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
