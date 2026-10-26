#!/usr/bin/env python3
"""Statutory instruments for the Bills section -> uk_sis (Christopher, 26
October 2026, SI option S1: an Act keeps its page with a "Regulations made
under this Act" card; the index's SIs switch lists every tracked instrument).

    python3 tools/pull_sis.py               # this Parliament's instruments
    python3 tools/pull_sis.py --if-empty    # the deploy: only if none stored yet

Source: the UK Parliament Statutory Instruments API
(statutoryinstruments-api.parliament.uk/api/v2, free, no key), the same
service src/ingest/sis.py reads for the weekly sweep. Two routes in:

  * every instrument laid since this Parliament first met (9 July 2024),
    paged newest first (Take 500), kept when the taxonomy or the watchlist
    matches its title (src/filter.py, as tools/pull_pq_awaiting.py does);
  * every instrument made under an Act that is on the bills board: the
    Act's id from /ActOfParliament?Name=, then
    /StatutoryInstrument?ActOfParliamentId=.

Each kept instrument is then read in full (its enabling Acts and text link)
with its business items, Parliament's own procedure record, which dates the
end of the objection (or approval) period as a step: nothing is counted in
sitting days here (src/ingest/sis.summarise_steps). An instrument that fails
to read keeps what was stored before. No AI, no paid service.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import sis  # noqa: E402

API = "https://statutoryinstruments-api.parliament.uk/api/v2"
SINCE = "2024-07-09"            # the 2024 Parliament first met
TAKE = 500
MAX_PAGES = 40                  # a stop, never reached: about four pages cover this Parliament


def norm(name):
    """An Act or bill title for matching: straight apostrophes, no case."""
    return re.sub(r"\s+", " ", (name or "").replace("’", "'").replace("‘", "'")).strip().lower()


def laid_of(value):
    for k in ("commonsLayingDate", "lordsLayingDate", "paperMadeDate"):
        if value.get(k):
            return value[k][:10]
    return None


def board_acts(conn):
    """{normalised Act name: bill_id} for every board bill that is an Act."""
    out = {}
    rows = conn.execute("SELECT b.bill_id, b.title, b.stage, d.short_title, d.is_act FROM bills_board b "
                        "LEFT JOIN uk_bill_details d ON d.bill_id = b.bill_id").fetchall()
    for bid, title, stage, short, is_act in rows:
        name = short or title or ""
        if is_act or "royal assent" in (stage or "").lower() or re.search(r"\bAct \d{4}$", name):
            out[norm(name)] = bid
    return out


def list_window(client, log=print):
    """[(value, laid)] for every instrument laid since SINCE; (rows, ok)."""
    out, ok = [], True
    for page in range(MAX_PAGES):
        url = "{0}/StatutoryInstrument?Take={1}&Skip={2}".format(API, TAKE, page * TAKE)
        try:
            payload = client.get_json(url, "si", "list-{0}".format(page), archive=False)
        except FetchError as exc:
            log("  [gap] instrument list, page {0}: {1}".format(page + 1, exc))
            return out, False
        items = [i.get("value") or {} for i in payload.get("items") or []]
        if not items:
            break
        recent = [(v, laid_of(v)) for v in items if (laid_of(v) or "9999") >= SINCE]
        out.extend(recent)
        if not recent:                  # a whole page from before this Parliament: done
            break
    return out, ok


def under_act(client, act_name, log=print):
    """Every instrument made under the named Act, [(value, laid)]."""
    try:
        acts = client.get_json("{0}/ActOfParliament?Name={1}".format(API, quote(act_name.replace("’", "'"))),
                               "si", "act-{0}".format(norm(act_name)[:60]))
    except FetchError as exc:
        log("  [gap] Act {0!r}: {1}".format(act_name, exc))
        return None
    ids = [a.get("id") for a in (acts if isinstance(acts, list) else acts.get("items") or [])
           if norm(a.get("name")) == norm(act_name)]
    out = []
    for aid in ids:
        try:
            payload = client.get_json("{0}/StatutoryInstrument?ActOfParliamentId={1}&Take={2}".format(API, aid, TAKE),
                                      "si", "under-{0}".format(aid))
        except FetchError as exc:
            log("  [gap] instruments under {0!r}: {1}".format(act_name, exc))
            return None
        out.extend((i.get("value") or {}, laid_of(i.get("value") or {})) for i in payload.get("items") or [])
    return out


def paper(value):
    if value.get("paperNumber") and value.get("paperYear"):
        return "{0} {1}/{2}".format(value.get("paperPrefix") or "SI", value["paperYear"], value["paperNumber"])
    return None


def collect(conn, client, tax, wl, today=None, log=print):
    """Find, read and store the instruments; returns a summary dict."""
    today = today or datetime.date.today().isoformat()
    acts = board_acts(conn)
    keep = {}                                   # id -> {value, laid, reason, areas, matched}
    window, ok = list_window(client, log)
    for value, laid in window:
        r = filt.filter_item(tax, wl, value.get("name") or "", "")
        if r.matched():
            keep[value["id"]] = {"value": value, "laid": laid, "reasons": {"taxonomy"},
                                 "areas": list(r.issue_areas), "matched": list(r.matched_terms)}
    for act_name, bid in sorted(acts.items()):
        got = under_act(client, act_name, log)
        if got is None:
            ok = False
            continue
        for value, laid in got:
            k = keep.setdefault(value["id"], {"value": value, "laid": laid, "reasons": set(), "areas": [], "matched": []})
            k["reasons"].add("act")
    stored = failed = 0
    for sid, k in keep.items():
        v = k["value"]
        try:
            detail = sis.fetch_si_detail(client, sid)
            steps = sis.fetch_business_items(client, sid)
        except (FetchError, ValueError) as exc:
            log("  [gap] instrument {0}: {1}".format(sid, exc))
            failed += 1
            continue
        extra, deadline = sis.apply_steps({}, detail.procedure, steps, today)
        enabling = [a for a in (detail.enabling_acts or []) if a]
        bill_id = next((acts[norm(a)] for a in enabling if norm(a) in acts), None)
        if bill_id is not None:
            k["reasons"].add("act")
        reason = "both" if len(k["reasons"]) == 2 else next(iter(k["reasons"]))
        dl = extra.get("deadline") or {}
        first = conn.execute("SELECT first_seen FROM uk_sis WHERE id = ?", (sid,)).fetchone()
        conn.execute(
            "INSERT OR REPLACE INTO uk_sis (id, name, procedure, paper, laid, made, acts, bill_id, reason, areas, matched, "
            "deadline, deadline_kind, status, in_force, text_link, url, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, v.get("name") or detail.name, detail.procedure or (v.get("procedure") or {}).get("name"), paper(v),
             k["laid"] or (detail.laid_date.isoformat() if detail.laid_date else None),
             extra.get("made") or ((v.get("paperMadeDate") or "")[:10] or None), json.dumps(enabling), bill_id, reason,
             json.dumps(k["areas"]), json.dumps(k["matched"]), deadline, dl.get("kind"), extra.get("status"),
             extra.get("in_force"), detail.text_link, detail.tracker_url, first[0] if first else today, today))
        stored += 1
    conn.commit()
    return {"window": len(window), "kept": len(keep), "stored": stored, "failed": failed, "complete": ok,
            "acts": len(acts)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing if uk_sis already has rows (the deploy)")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))      # uk_sis is in src/db.py's schema
    if args.if_empty and conn.execute("SELECT 1 FROM uk_sis LIMIT 1").fetchone():
        print("SIs: already stored; nothing to do")
        return 0
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    got = collect(conn, client, tax, wl)
    print("SIs: {window} laid this Parliament read; {kept} on our issues or under a board Act ({acts} Act(s)); "
          "{stored} stored, {failed} failed{0}".format("" if got["complete"] else "; the list was incomplete", **got))
    return 1 if got["failed"] and not got["stored"] else 0


if __name__ == "__main__":
    sys.exit(main())
