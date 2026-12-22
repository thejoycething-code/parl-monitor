#!/usr/bin/env python3
"""Put the courts' stricter gate (src/court_gate.py, 22 December 2026) over the
UK rulings already held.

    python3 tools/regate_courts.py               # re-read the Scottish and NI PDFs on our ground; items by terms
    python3 tools/regate_courts.py --terms-only  # no fetching: stored matched terms only (narrows, never widens)
    python3 tools/regate_courts.py --dry-run     # report, change nothing

Two stores hold UK rulings:

  * uk_court_rulings (Scottish and NI courts, tools/uk_courts.py): each ruling
    on our ground has its PDF read again and goes through the new gate whole.
    When a PDF cannot be read, its stored terms decide.
  * items, feed 'judgment' (the weekly sweep of Find Case Law): judged on the
    stored terms alone. Find Case Law's texts are not fetched again
    (tools/pull_judgments.py: computational analysis needs its licence). A
    judgment that falls off our ground keeps its row, with issue_areas '[]'
    and triage_score 0, and its old values under extra.court_gate_was, so the
    change can be undone.

Nothing is deleted.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import court_gate, db, filter as filt  # noqa: E402


def _json(raw, default):
    try:
        return json.loads(raw) if raw else default
    except (TypeError, ValueError):
        return default


def regate_items(conn, tax, wl, dry_run, now):
    changed = off = 0
    rows = conn.execute("SELECT id, issue_areas, matched_terms, triage_score, extra FROM items "
                        "WHERE item_type = 'judgment'").fetchall()
    for iid, areas_raw, terms_raw, score, extra_raw in rows:
        areas, terms = _json(areas_raw, []), _json(terms_raw, [])
        extra = _json(extra_raw, {}) or {}
        if not areas:
            continue
        new = court_gate.regate_terms(terms + list(extra.get("terms") or []), areas, tax, wl)
        if new == sorted(areas):
            continue
        changed += 1
        extra.setdefault("court_gate_was", {"issue_areas": areas, "triage_score": score, "when": now})
        if not new:
            off += 1
        if not dry_run:
            conn.execute("UPDATE items SET issue_areas=?, triage_score=?, extra=? WHERE id=?",
                         (json.dumps(new), score if new else 0, json.dumps(extra), iid))
    print("items (Find Case Law judgments): {0} held on our ground, {1} narrowed, {2} now off our ground".format(
        sum(1 for r in rows if _json(r[1], [])), changed, off))
    return changed


def regate_rulings(conn, tax, wl, dry_run, terms_only, deadline):
    from src.http import HttpClient
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import uk_courts as tool
    client = None if terms_only else HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    if client:
        client.set_host_throttle("www.judiciaryni.uk", tool.NI_PACE_SECONDS)
    rows = conn.execute(
        "SELECT key, title, pdf_url, areas, matched_terms FROM uk_court_rulings "
        "WHERE areas IS NOT NULL AND areas != '[]' AND key NOT LIKE 'et:%' AND key NOT LIKE 'eat:%' "
        "AND key NOT LIKE 'utaac:%' AND key NOT LIKE 'nit:%' "
        "ORDER BY decided DESC").fetchall()
    kept = off = reread = 0
    for key, title, pdf_url, areas_raw, terms_raw in rows:
        areas, terms = _json(areas_raw, []), _json(terms_raw, [])
        hit = None
        if client and pdf_url and time.time() < deadline:
            try:
                text = tool.pdf_words(client, pdf_url)
                reread += 1
                hit = court_gate.classify(filt, tax, wl, title, text) or False
            except Exception:  # noqa: BLE001  unreadable or unreachable: the terms decide
                hit = None
        if hit is None:
            new = court_gate.regate_terms(terms, areas, tax, wl)
            new_terms, excerpt = [t for t in terms if str(t).lower() not in court_gate.WEAK], None
            keep_excerpt = True
        elif hit is False:
            new, new_terms, excerpt, keep_excerpt = [], [], None, False
        else:
            res, new_terms, excerpt = hit
            new, keep_excerpt = res.issue_areas, False
        if new:
            kept += 1
        else:
            off += 1
        if dry_run or (new == sorted(areas) and keep_excerpt):
            continue
        if keep_excerpt:
            conn.execute("UPDATE uk_court_rulings SET areas=?, matched_terms=? WHERE key=?",
                         (json.dumps(new), json.dumps(new_terms[:8]) if new else "[]", key))
        else:
            conn.execute("UPDATE uk_court_rulings SET areas=?, matched_terms=?, excerpt=? WHERE key=?",
                         (json.dumps(new), json.dumps(new_terms[:8]), (excerpt or "")[:400] or None, key))
        if (kept + off) % 50 == 0:
            conn.commit()
            print("  ...{0} done, {1} still ours, {2} re-read".format(kept + off, kept, reread), flush=True)
    print("uk_court_rulings (Scotland, NI): {0} held on our ground, {1} still ours, {2} now off our ground, "
          "{3} PDFs re-read".format(len(rows), kept, off, reread))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--terms-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--budget-seconds", type=int, default=10800)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    regate_items(conn, tax, wl, args.dry_run, now)
    conn.commit()
    regate_rulings(conn, tax, wl, args.dry_run, args.terms_only, time.time() + args.budget_seconds)
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
