"""What the target lists foretold: each week's list kept, then marked against the next division.

    from src import target_outcomes as to
    to.snapshot(conn, chambers, today)     # weekly (tools/target_outcomes.py --snapshot, Monday)
    to.report(conn)                        # Markdown: per division, and what each opening foretold
    to.learned_weights(conn)               # {opening kind: weight} once there is evidence enough

Chris, 22 November 2026 ("build 3"). A target list is a forecast: these
members may come our way. Keeping each week's list (target_snapshots) and
reading the next Commons division on the bill says which openings were worth
their weight. The weights in src/mp_brief.WEIGHTS are judgement; once an
opening has been tested on at least MIN_N members who then voted, its weight
becomes the judgement scaled by how much better (or worse) than the average
persuadable those members did, between half and double. Below MIN_N the
judgement stands: a dozen votes teach nothing.

CORRELATION, NEVER CAUSATION (as src/evaluate.py): that a member named in one
of our campaigns voted with us does not mean the campaign moved them. The
report counts; the campaigner attributes.

The Commons only: uk_bill_divisions holds the Commons divisions on board
bills (tools/pull_bill_stages.py); a Lords list is kept but not yet marked.
"""

from __future__ import annotations

import datetime
import json

from src import db

MIN_N = 30
SNAP_EVERY_DAYS = 6
CLAMP = (0.5, 2.0)


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
                             (table,)).fetchone())


def ask_status(conn):
    """{bill_id: {member_id: 'ask draft' | 'ask approved'}} from tools/target_asks.py."""
    if not _has(conn, "target_asks"):
        return {}
    out = {}
    for bid, mid, status in conn.execute("SELECT bill_id, member_id, status FROM target_asks "
                                         "WHERE status != 'rejected'"):
        out.setdefault(bid, {})[mid] = "ask " + status
    return out


def snapshot(conn, chambers, today, log=print):
    """Keep each live bill's list as it stands today, at most once a week per bill. Rows written."""
    from src import mp_brief
    conn.execute(db.TARGET_SNAPSHOTS_SQL)
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    since = (today - datetime.timedelta(days=SNAP_EVERY_DAYS)).isoformat()
    by_slug = {ch["slug"]: ch["people"] for ch in chambers}
    weights = learned_weights(conn)
    n = 0
    for bill in mp_brief.live_bills(conn):
        people = by_slug.get(mp_brief.HOUSE_SLUG[bill["house"].lower()])
        if not people or conn.execute("SELECT 1 FROM target_snapshots WHERE bill_id = ? AND snapped_on > ?",
                                      (bill["bill_id"], since)).fetchone():
            continue
        persuadable, allies = mp_brief.rank(bill, people, today, weights)
        rows = [(bill["bill_id"], int(p["key"]), today.isoformat(), "persuadable", score,
                 json.dumps(sorted({k for _w, k, _s in ops})), w, b, p.get("supporters"), int(bool(p.get("campaigned"))))
                for score, p, ops, w, b in persuadable if str(p.get("key", "")).isdigit()]
        rows += [(bill["bill_id"], int(p["key"]), today.isoformat(), "ally", None, "[]", w, b, p.get("supporters"),
                  int(bool(p.get("campaigned")))) for _k, p, w, b in allies if str(p.get("key", "")).isdigit()]
        conn.executemany("INSERT OR REPLACE INTO target_snapshots (bill_id, member_id, snapped_on, kind, score, "
                         "openings, record_with, record_against, supporters, campaigned) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        n += len(rows)
    conn.commit()
    log("target snapshots: {0} row(s) kept".format(n))
    return n


def _division_votes(conn, division_id):
    """{member_id: True (with us) | False (against us)} at one Commons division, from the stance readings."""
    rows = conn.execute(
        "SELECT e.member_id, s.stance FROM mp_events e JOIN stance s ON s.ref = e.ref "
        "WHERE e.kind = 'vote' AND e.ref IN (?, ?) AND s.stance IS NOT NULL AND s.stance != 0",
        ("div:c{0}:aye".format(division_id), "div:c{0}:no".format(division_id))).fetchall()
    return {mid: st > 0 for mid, st in rows}


def marked(conn):
    """[{bill_id, division_id, date, title, snapped_on, member_id, kind, openings, with_us, moved,
    campaigned, supporters}] for every snapshotted member who voted at the first Commons
    division on the bill after their snapshot."""
    if not (_has(conn, "target_snapshots") and _has(conn, "uk_bill_divisions") and _has(conn, "mp_events")
            and _has(conn, "stance")):
        return []
    out = []
    divisions = conn.execute("SELECT division_id, bill_id, date, title FROM uk_bill_divisions "
                             "WHERE bill_id IN (SELECT DISTINCT bill_id FROM target_snapshots) ORDER BY date").fetchall()
    for div_id, bill_id, date, title in divisions:
        snap = conn.execute("SELECT MAX(snapped_on) FROM target_snapshots WHERE bill_id = ? AND snapped_on < ?",
                            (bill_id, (date or "")[:10])).fetchone()[0]
        if not snap:
            continue
        votes = _division_votes(conn, div_id)
        for mid, kind, ops, w, b, camp, sup in conn.execute(
                "SELECT member_id, kind, openings, record_with, record_against, campaigned, supporters "
                "FROM target_snapshots WHERE bill_id = ? AND snapped_on = ?", (bill_id, snap)):
            if mid not in votes:
                continue
            out.append({"bill_id": bill_id, "division_id": div_id, "date": (date or "")[:10], "title": title,
                        "snapped_on": snap, "member_id": mid, "kind": kind, "openings": json.loads(ops or "[]"),
                        "with_us": votes[mid], "moved": votes[mid] and (b or 0) > (w or 0),
                        "campaigned": bool(camp), "supporters": sup})
    return out


def _rate(rows):
    return (sum(1 for r in rows if r["with_us"]) / len(rows)) if rows else None


def learned_weights(conn, rows=None):
    """{opening kind: weight} for the openings tested on at least MIN_N persuadables; {} before then."""
    from src import mp_brief
    try:
        rows = [r for r in (marked(conn) if rows is None else rows) if r["kind"] == "persuadable"]
    except Exception:                                       # noqa: BLE001
        return {}
    base = _rate(rows)
    if not base or len(rows) < MIN_N:
        return {}
    out = {}
    for kind, default in mp_brief.WEIGHTS.items():
        got = [r for r in rows if kind in r["openings"]]
        if len(got) >= MIN_N:
            out[kind] = round(default * min(CLAMP[1], max(CLAMP[0], _rate(got) / base)), 2)
    return out


def report(conn, rows=None):
    """Markdown: each marked division, then what each opening and our campaigns foretold."""
    from src import mp_brief
    rows = marked(conn) if rows is None else rows
    out = ["# What the target lists foretold", "",
           "Each week's list is kept; the next Commons division on the bill marks it. Correlation, never "
           "causation: the counts say who voted with us, not why.", ""]
    if not rows:
        return "\n".join(out + ["No division on a listed bill since lists were first kept."]) + "\n"
    out += ["## Divisions", "", "| Date | Division | Persuadable who voted | With us | Moved our way | "
            "Allies who voted | Allies with us |", "|---|---|---|---|---|---|---|"]
    seen = []
    for r in rows:
        if (r["division_id"]) not in seen:
            seen.append(r["division_id"])
    for div in seen:
        got = [r for r in rows if r["division_id"] == div]
        p = [r for r in got if r["kind"] == "persuadable"]
        a = [r for r in got if r["kind"] == "ally"]
        out.append("| {0} | {1} | {2} | {3} | {4} | {5} | {6} |".format(
            got[0]["date"], (got[0]["title"] or "").replace("|", "/"), len(p), sum(r["with_us"] for r in p),
            sum(r["moved"] for r in p), len(a), sum(r["with_us"] for r in a)))
    p = [r for r in rows if r["kind"] == "persuadable"]
    base = _rate(p)
    weights = learned_weights(conn, rows)
    out += ["", "## What each opening foretold", "",
            "Among persuadable members who voted: how many voted with us when the list gave this reason. "
            "All persuadable: {0} of {1} ({2}).".format(sum(r["with_us"] for r in p), len(p),
                                                        "{0:.0%}".format(base) if base is not None else "none"), "",
            "| Opening | Members | With us | Rate | Weight now |", "|---|---|---|---|---|"]
    for kind, default in mp_brief.WEIGHTS.items():
        got = [r for r in p if kind in r["openings"]]
        rate = _rate(got)
        out.append("| {0} | {1} | {2} | {3} | {4} |".format(
            kind, len(got), sum(r["with_us"] for r in got), "{0:.0%}".format(rate) if rate is not None else "",
            "{0} (learned)".format(weights[kind]) if kind in weights else "{0} (judgement; {1} more to learn)".format(
                default, max(0, MIN_N - len(got)))))
    camp = [r for r in p if r["campaigned"]]
    rest = [r for r in p if not r["campaigned"]]
    sup = sorted((r for r in p if r["supporters"] is not None), key=lambda r: r["supporters"])
    out += ["", "## Our campaigns and supporters", "",
            "- Named in one of our campaigns: {0} voted, {1} with us; not named: {2} voted, {3} with us.".format(
                len(camp), sum(r["with_us"] for r in camp), len(rest), sum(r["with_us"] for r in rest))]
    if len(sup) >= 4:
        half = len(sup) // 2
        lo, hi = sup[:half], sup[half:]
        out.append("- Seats with more of our supporters (top half, {0} members): {1:.0%} with us; the bottom half: "
                   "{2:.0%}.".format(len(hi), _rate(hi), _rate(lo)))
    return "\n".join(out).rstrip() + "\n"
