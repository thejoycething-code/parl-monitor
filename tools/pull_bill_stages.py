#!/usr/bin/env python3
"""Every Westminster bill on the bills board, as the Bills API holds it ->
uk_bill_details and uk_bill_stages (the Bills section, src/bills_page.py;
Christopher, 26 October 2026, page option P1: "a journey down the page,
each stage with its own amendments, votes and debates").

    python3 tools/pull_bill_stages.py               # every board bill
    python3 tools/pull_bill_stages.py --if-empty    # the deploy: only if none stored yet
    python3 tools/pull_bill_stages.py --bill 4124   # one bill

Source: the UK Parliament Bills API (bills-api.parliament.uk, free, no key):
/api/v1/Bills/{id} for the bill's type, sponsors and current stage, and
/api/v1/Bills/{id}/Stages for each stage with its sitting dates. The
bills board (bills_board) has only the current stage; bill_amendments
carries each amendment's stage_id, which is the API's bill-stage id, so the
page can hang each amendment on its own stage.

A bill whose fetch fails keeps what was stored before; nothing is guessed.
Runs in the Sunday pull (jobs/sunday-pull.sh) and, until the store first
has it, in the deploy.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

BILLS_API = "https://bills-api.parliament.uk/api/v1"
VOTES_API = ("https://commonsvotes-api.parliament.uk/data/divisions.json/search"
             "?queryParameters.searchTerm={0}&queryParameters.skip={1}&queryParameters.take=25")
DIVISION_URL = "https://votes.parliament.uk/votes/commons/division/{0}"
# /api/v1/BillTypes, 26 October 2026 (stable ids; the name is the API's own).
BILL_TYPES = {1: "Government Bill", 2: "Private Members' Bill (Starting in the House of Lords)",
              3: "Consolidation Bill", 4: "Hybrid Bill", 5: "Private Members' Bill (Ten Minute Rule)",
              6: "Private Bill", 7: "Private Members' Bill (Ballot Bill)",
              8: "Private Members' Bill (Presentation Bill)", 9: "Draft Bill", 10: "Supply and Appropriation Bill"}


def parse_bill(payload):
    """The Bills API's bill record -> the uk_bill_details row (a dict)."""
    cur = payload.get("currentStage") or {}
    sponsors = []
    for s in payload.get("sponsors") or []:
        m = s.get("member") or {}
        org = (s.get("organisation") or {}).get("name")
        if m.get("name") or org:
            sponsors.append({"name": m.get("name"), "member_id": m.get("memberId"), "party": m.get("party"),
                             "house": m.get("house"), "organisation": org})
    withdrawn = payload.get("billWithdrawn")
    return {"bill_id": payload.get("billId"), "short_title": payload.get("shortTitle"),
            "long_title": payload.get("longTitle"), "bill_type": BILL_TYPES.get(payload.get("billTypeId")),
            "sponsors": sponsors, "originating_house": payload.get("originatingHouse"),
            "current_house": payload.get("currentHouse"), "current_stage": cur.get("description"),
            "current_stage_id": cur.get("id"), "is_act": 1 if payload.get("isAct") else 0,
            "is_defeated": 1 if payload.get("isDefeated") else 0,
            "withdrawn": (withdrawn or "")[:10] or None,
            "session_ids": json.dumps(payload.get("includedSessionIds") or []),
            "last_update": (payload.get("lastUpdate") or "")[:19] or None}


def parse_stages(payload):
    """The Stages payload -> [uk_bill_stages row dicts], in the API's order."""
    out = []
    for s in payload.get("items") or []:
        dates = sorted({(x.get("date") or "")[:10] for x in s.get("stageSittings") or [] if x.get("date")})
        out.append({"id": s.get("id"), "stage_type": s.get("stageId"), "description": s.get("description"),
                    "abbreviation": s.get("abbreviation"), "house": s.get("house"),
                    "sort_order": s.get("sortOrder"), "session_id": s.get("sessionId"), "sittings": dates})
    return sorted(out, key=lambda r: (r["sort_order"] is None, r["sort_order"] or 0))


def store(conn, bill, stages, today):
    conn.execute(
        "INSERT OR REPLACE INTO uk_bill_details (bill_id, short_title, long_title, bill_type, sponsors, originating_house, "
        "current_house, current_stage, current_stage_id, is_act, is_defeated, withdrawn, session_ids, last_update, seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (bill["bill_id"], bill["short_title"], bill["long_title"], bill["bill_type"], json.dumps(bill["sponsors"]),
         bill["originating_house"], bill["current_house"], bill["current_stage"], bill["current_stage_id"],
         bill["is_act"], bill["is_defeated"], bill["withdrawn"], bill["session_ids"], bill["last_update"], today))
    conn.execute("DELETE FROM uk_bill_stages WHERE bill_id = ?", (bill["bill_id"],))
    for s in stages:
        conn.execute(
            "INSERT OR REPLACE INTO uk_bill_stages (id, bill_id, stage_type, description, abbreviation, house, sort_order, "
            "session_id, sittings, seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (s["id"], bill["bill_id"], s["stage_type"], s["description"], s["abbreviation"], s["house"],
             s["sort_order"], s["session_id"], json.dumps(s["sittings"]), today))


def bill_divisions(client, title):
    """The Commons divisions whose title starts with the bill's short title
    ("Health Bill: Report Stage: New Clause 142"), newest first."""
    from urllib.parse import quote
    out, skip, want = [], 0, (title or "").strip().lower()
    while want and skip < 500:
        page = client.get_json(VOTES_API.format(quote(title), skip), "commons-votes", "bill-divisions", archive=False) or []
        for d in page:
            t = (d.get("Title") or "").strip()
            if t.lower().startswith(want + ":") or t.lower().startswith(want + " "):
                out.append({"id": d.get("DivisionId"), "date": (d.get("Date") or "")[:10], "title": t,
                            "ayes": d.get("AyeCount"), "noes": d.get("NoCount")})
        if len(page) < 25:
            break
        skip += 25
    return out


def pull(conn, client, bill_ids, today=None, log=print):
    """Fetch and store each bill; returns (stored, failed)."""
    today = today or datetime.date.today().isoformat()
    stored = failed = 0
    for bid in bill_ids:
        try:
            bill = parse_bill(client.get_json("{0}/Bills/{1}".format(BILLS_API, bid), "bills", "bill-{0}".format(bid)))
            stages = parse_stages(client.get_json("{0}/Bills/{1}/Stages?Take=200".format(BILLS_API, bid),
                                                  "bills", "stages-{0}".format(bid)))
        except (FetchError, ValueError) as exc:
            log("  [gap] bill {0}: {1}".format(bid, exc))
            failed += 1
            continue
        if not bill["bill_id"]:
            log("  [gap] bill {0}: no bill in the reply".format(bid))
            failed += 1
            continue
        store(conn, bill, stages, today)
        try:
            for d in bill_divisions(client, bill["short_title"]):
                conn.execute("INSERT OR REPLACE INTO uk_bill_divisions (division_id, bill_id, date, title, ayes, noes, url, seen) "
                             "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (d["id"], bill["bill_id"], d["date"], d["title"], d["ayes"],
                                                                d["noes"], DIVISION_URL.format(d["id"]), today))
        except (FetchError, ValueError) as exc:
            log("  [gap] bill {0} divisions: {1}".format(bid, exc))
        stored += 1
        log("  {0}: {1} stage(s), now {2}, {3}".format(bill["short_title"], len(stages), bill["current_house"],
                                                     bill["current_stage"]))
    conn.commit()
    return stored, failed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing if uk_bill_stages already has rows (the deploy)")
    ap.add_argument("--bill", type=int, action="append", help="a bill id (repeatable); default every board bill")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))      # uk_bill_details/uk_bill_stages are in src/db.py's schema
    if args.if_empty and conn.execute("SELECT 1 FROM uk_bill_stages LIMIT 1").fetchone():
        print("bill stages: already stored; nothing to do")
        return 0
    ids = args.bill or [r[0] for r in conn.execute("SELECT bill_id FROM bills_board WHERE bill_id > 0 ORDER BY bill_id")]
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    stored, failed = pull(conn, client, ids)
    n = conn.execute("SELECT COUNT(*) FROM uk_bill_stages").fetchone()[0]
    print("bill stages: {0} bill(s) stored, {1} failed; {2} stage(s) in the store".format(stored, failed, n))
    return 1 if failed and not stored else 0


if __name__ == "__main__":
    sys.exit(main())
