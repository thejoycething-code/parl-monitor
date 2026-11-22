"""Tell a bill's Campaigns Brief that its bill has moved on.

    python3 tools/brief_stage_updates.py             # compare, comment, record
    python3 tools/brief_stage_updates.py --dry-run   # print; comment and record nothing

Chris, 22 November 2026 ("Build 1"): a brief is written once, when its bill
first reaches the board, and nothing told it when the bill then advanced,
reached Royal Assent or fell. One brief per subject EVER still holds (a
campaigner's edits must not be overwritten, tools/make_briefs.py), so this
never rewrites a brief. It compares each bill brief's subject with the board
every Monday and, when the stage has changed or the bill has closed, adds a
comment to the brief's Asana review task: from what, to what, the next key
date, and what to revisit (Timeline and RF#4 on a move; the Evaluate stage on
a close, tools/brief_evaluate.py).

The baseline is the stage when this first saw the brief (brief_stage_watch),
which for a new brief is the stage it was written at, since both run in the
same Monday publish, briefs first. Bills are matched to briefs by bill ID
once known; the first match is by the brief's own slug rule (make_briefs:
"bill-" + slugify(title)), the only link brief_log has, after which the ID
is stored and the title is never read again.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, publish  # noqa: E402


def ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS brief_stage_watch ("
                 "slug TEXT PRIMARY KEY, bill_id INTEGER, stage TEXT, status TEXT, "
                 "next_key_date TEXT, first_seen TEXT, updated_at TEXT, last_comment TEXT)")
    conn.commit()


def _slugify(text):
    import make_briefs
    return make_briefs.slugify(text)


def pairs(conn):
    """[(brief row, board row)] for every bill brief not rejected."""
    board = conn.execute("SELECT bill_id, title, stage, status, next_key_date, closed_note "
                         "FROM bills_board").fetchall()
    by_id = {r[0]: r for r in board}
    by_slug = {}
    for r in board:
        by_slug.setdefault("bill-" + _slugify(r[1] or ""), r)
    out = []
    for slug, asana_gid, status in conn.execute(
            "SELECT slug, asana_gid, status FROM brief_log WHERE slug LIKE 'bill-%'"):
        if status == "rejected":
            continue
        watched = conn.execute("SELECT bill_id FROM brief_stage_watch WHERE slug = ?", (slug,)).fetchone()
        row = by_id.get(watched[0]) if watched and watched[0] else by_slug.get(slug)
        if row:
            out.append(((slug, asana_gid), row))
    return out


def change_text(old_stage, old_status, row):
    bill_id, title, stage, status, next_key, closed_note = row
    url = "https://bills.parliament.uk/bills/{0}".format(bill_id)
    if status == "closed" and old_status != "closed":
        return ("Monitor update: {0} has closed ({1}). The campaign this brief planned has reached its "
                "end point: time for the Evaluate stage (tools/brief_evaluate.py pre-fills what the "
                "monitor knows; the judgement cells stay yours). {2}").format(
                    title, closed_note or "Royal Assent or fall", url)
    if (stage or "") != (old_stage or ""):
        nxt = " Next key date: {0}.".format(next_key) if next_key else " Next key date: TBA."
        return ("Monitor update: {0} has moved from {1} to {2}.{3} Worth revisiting the brief's "
                "Timeline and RF#4 (gain if we win, cost if we lose) at this stage. {4}").format(
                    title, old_stage or "an earlier stage", stage or "a new stage", nxt, url)
    return None


def run(conn, today, secrets, dry_run=False, transport=None, log=print):
    ensure(conn)
    noted = 0
    for (slug, asana_gid), row in pairs(conn):
        bill_id, _title, stage, status, next_key, _note = row
        prior = conn.execute("SELECT stage, status FROM brief_stage_watch WHERE slug = ?", (slug,)).fetchone()
        if not prior:
            if not dry_run:
                conn.execute("INSERT INTO brief_stage_watch (slug, bill_id, stage, status, next_key_date, "
                             "first_seen, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (slug, bill_id, stage, status, next_key, today, today))
            log("  {0}: baseline {1}".format(slug, stage or status))
            continue
        text = change_text(prior[0], prior[1], row)
        if not text:
            continue
        noted += 1
        log("  {0}: {1}".format(slug, text))
        if dry_run:
            continue
        sent = "no review task"
        if asana_gid:
            got = publish.asana_comment(secrets, asana_gid, text, transport=transport)
            sent = got.get("error") or got.get("skipped") or "commented"
            if got.get("error"):
                log("  {0}: Asana {1} (recorded anyway; the board change is in the store)".format(slug, sent))
        conn.execute("UPDATE brief_stage_watch SET bill_id = ?, stage = ?, status = ?, next_key_date = ?, "
                     "updated_at = ?, last_comment = ? WHERE slug = ?",
                     (bill_id, stage, status, next_key, today, sent, slug))
    conn.commit()
    log("brief stage updates: {0} brief(s) told their bill moved on".format(noted))
    return noted


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    run(conn, datetime.date.today().isoformat(), publish.load_secrets(), dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
