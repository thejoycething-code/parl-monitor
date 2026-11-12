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
import gzip
import json
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient, slugify  # noqa: E402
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


def store_one(conn, client, sid, k, acts, today, log=print):
    """Read one instrument in full and write its uk_sis row: "stored", "skipped" (not ours), None on a gap."""
    v = k["value"]
    try:
        detail = sis.fetch_si_detail(client, sid)
        steps = sis.fetch_business_items(client, sid)
    except (FetchError, ValueError) as exc:
        log("  [gap] instrument {0}: {1}".format(sid, exc))
        return None
    extra, deadline = sis.apply_steps({}, detail.procedure, steps, today)
    enabling = [a for a in (detail.enabling_acts or []) if a]
    bill_id = next((acts[norm(a)] for a in enabling if norm(a) in acts), None)
    if bill_id is not None:
        k["reasons"].add("act")
    if not k["reasons"]:
        return "skipped"                        # replayed, but neither on our issues nor under a board Act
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
    return "stored"


class ArchiveClient:
    """get_json from one day's raw archive (data/raw/<date>), no network.

    For replaying a day's SI reads when the SI API is down (it answered 503 on
    every request from 11 November 2026). A response not in that day's archive
    is a FetchError, as a failed fetch would be.
    """

    def __init__(self, day_dir):
        self.day_dir = day_dir

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        path = os.path.join(self.day_dir, "{0}_{1}.json.gz".format(feed, slugify(slug)))
        if not os.path.exists(path):
            raise FetchError(url, feed, slug, 0, "not in the archive {0}".format(self.day_dir))
        with gzip.open(path, "rb") as handle:
            return json.loads(handle.read().decode("utf-8"))


def replay(conn, day_dir, tax, wl, today=None, log=print):
    """Rebuild uk_sis from one day's archived SI reads; returns a summary dict.

    The list pages are never archived, so the instruments are the ones whose
    detail was read that day (those the live run kept); each is filtered and
    matched to the board's Acts again exactly as collect() does.
    """
    today = today or datetime.date.today().isoformat()
    client = ArchiveClient(day_dir)
    acts = board_acts(conn)
    under = set()
    for act_name in sorted(acts):
        got = under_act(client, act_name, log=lambda *_: None)
        under.update(v.get("id") for v, _ in got or [])
    stored = failed = skipped = 0
    for name in sorted(os.listdir(day_dir)):
        if not (name.startswith("si_detail-") and name.endswith(".json.gz")):
            continue
        with gzip.open(os.path.join(day_dir, name), "rb") as handle:
            payload = json.loads(handle.read().decode("utf-8"))
        v = payload.get("value") or payload
        sid = v.get("id")
        if not sid:
            continue
        r = filt.filter_item(tax, wl, v.get("name") or "", "")
        k = {"value": v, "laid": laid_of(v), "reasons": set(), "areas": [], "matched": []}
        if r.matched():
            k.update(reasons={"taxonomy"}, areas=list(r.issue_areas), matched=list(r.matched_terms))
        if sid in under:
            k["reasons"].add("act")
        got = store_one(conn, client, sid, k, acts, today, log)
        if got is None:
            failed += 1
        elif got == "stored":
            stored += 1
        else:
            skipped += 1
    conn.commit()
    return {"stored": stored, "failed": failed, "skipped": skipped, "acts": len(acts)}


def latest_archived_day(raw_dir, before=None):
    """The newest data/raw/<date> holding archived SI detail reads, or None."""
    try:
        days = sorted((d for d in os.listdir(raw_dir) if re.match(r"^\d{4}-\d{2}-\d{2}$", d)), reverse=True)
    except OSError:
        return None
    for d in days:
        if before and d >= before:
            continue
        path = os.path.join(raw_dir, d)
        if any(n.startswith("si_detail-") for n in os.listdir(path)):
            return path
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
        if store_one(conn, client, sid, k, acts, today, log):
            stored += 1
        else:
            failed += 1
    conn.commit()
    return {"window": len(window), "kept": len(keep), "stored": stored, "failed": failed, "complete": ok,
            "acts": len(acts)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing if uk_sis already has rows (the deploy)")
    ap.add_argument("--from-raw", metavar="DAY_DIR",
                    help="replay one day's archived SI reads (data/raw/<date>) instead of asking the API")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))      # uk_sis is in src/db.py's schema
    if args.if_empty and conn.execute("SELECT 1 FROM uk_sis LIMIT 1").fetchone():
        print("SIs: already stored; nothing to do")
        return 0
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    if args.from_raw:
        got = replay(conn, args.from_raw, tax, wl)
        print("SIs: replayed {0}: {stored} stored, {skipped} not ours, {failed} failed ({acts} board Act(s))"
              .format(args.from_raw, **got))
        return 1 if got["failed"] and not got["stored"] else 0
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    got = collect(conn, client, tax, wl)
    if not got["complete"] and not got["window"] and not got["stored"]:
        # The SI API down (503 on every request from 11 November 2026): keep
        # the last instruments read rather than nothing, and say how old they are.
        day = latest_archived_day(os.path.join(ROOT, "data", "raw"), before=datetime.date.today().isoformat())
        if day:
            back = replay(conn, day, tax, wl)
            print("  [gap] SIs: the API did not answer; replayed the reads of {0}: {stored} stored, {failed} failed"
                  .format(os.path.basename(day), **back))
            return 0                            # as before the fallback: an API outage does not fail the pull
    print("SIs: {window} laid this Parliament read; {kept} on our issues or under a board Act ({acts} Act(s)); "
          "{stored} stored, {failed} failed{0}".format("" if got["complete"] else "; the list was incomplete", **got))
    return 1 if got["failed"] and not got["stored"] else 0


if __name__ == "__main__":
    sys.exit(main())
