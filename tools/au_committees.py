#!/usr/bin/env python3
"""Australia's Federal Parliament committees: the Handbook's committees and
seats, and the committee business the Hansard records (src/au_committees.py
says what and why).

    python3 tools/au_committees.py                          # both parts, the weekly step
    python3 tools/au_committees.py --no-handbook            # the Hansard part only
    python3 tools/au_committees.py --no-hansard             # the Handbook part only
    python3 tools/au_committees.py --budget-seconds 300     # stop after five minutes, resume next run
    python3 tools/au_committees.py --reclassify             # re-derive the events' areas, offline
    python3 tools/au_committees.py --db /tmp/au.db --raw-dir /tmp/au-raw   # a scratch run

Built 29 October 2026 (Chris: "fill all gaps we can including exploring
alternative methods"): aph.gov.au refuses us, so its committee pages
cannot be read.

THE HANDBOOK (handbookapi.aph.gov.au/api/, documented, keyless, robots.txt a
404): one request for the current committees, then one per committee for
its members, PACE_S apart, the committees read longest ago first, under the
budget (70 committees: about three minutes). A refused or unreadable answer
is a gap; the stored rows stand.

THE HANSARD: the scrapedxml day files of the Parliament (the divisions'
source). NO DOUBLE DOWNLOAD: a day file tools/au_rollcalls.py fetched in this
run is read from today's archive (feed au-rollcalls); the listing too. Only
a day the archive does not hold (the backfill, a re-parsed old day) is
fetched, unarchived, PACE_S apart. Each day of the Parliament not yet read,
or whose listing stamp moved, is read, newest first.

CLASSIFICATION, as the debates' (tools/au_debates.py): what was said and
the inquiry's subject, passage by passage (filter.match_passages, a
passage counting only on a tier-1 term); a bill the item names (tagged, or
joined to au_bills by its title) lends its stored areas ('bill'), a watched
bill (config/watchlist-au.yaml) its watch areas ('watch').

Exit 0 when all read, 3 when something was stored with gaps (feed
au-committees). Separation guarantee: writes au_committees,
au_committee_members, au_committee_events, au_committee_days and the shared
gaps table. ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import importlib.util
import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import au_committees as C  # noqa: E402
from src import au_store, db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient, slugify  # noqa: E402
from src.robots_guard import guard  # noqa: E402


def _rollcalls():
    spec = importlib.util.spec_from_file_location(
        "au_rollcalls", os.path.join(ROOT, "tools", "au_rollcalls.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


aur = _rollcalls()

TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
PACE_S = 2.5
BUDGET_S = 420.0
HIDDEN = (11,)


def _gap(conn, today, detail):
    db.record_gap(conn, C.FEED, detail, today)


def archived(raw_dir, feed, slug, today):
    if not raw_dir:
        return None
    path = os.path.join(raw_dir, today, "{0}_{1}.json.gz".format(feed, slugify(slug)))
    if not os.path.exists(path):
        return None
    try:
        with gzip.open(path, "rb") as fh:
            return fh.read()
    except (OSError, EOFError):
        return None


# --- the Handbook ------------------------------------------------------------

def handbook(conn, client, today, log=print, budget=None):
    """(committees, member lists read, gaps)."""
    try:
        committees = C.parse_committees(client.get_json(C.COMMITTEES_URL, C.FEED, "committees-current"))
    except (FetchError, C.Unreadable, ValueError) as exc:
        _gap(conn, today, "the Handbook's committees ({0}) unreadable: {1}; the rows stored stand".format(
            C.COMMITTEES_URL, str(exc)[:160]))
        log("  [gap] Handbook committees: {0}".format(str(exc)[:80]))
        return 0, 0, 1
    C.store_committees(conn, committees, today)
    read_on = dict(conn.execute("SELECT cid, members_read FROM au_committees"))
    order = sorted(committees, key=lambda c: (read_on.get(c["cid"]) or "", c["cid"]))
    read = gaps = 0
    for n, c in enumerate(order):
        if read_on.get(c["cid"]) == today:
            continue
        if budget is not None and budget.exhausted():
            log("  {0} committee member list(s) left for the next run -- disclosed, not silent".format(len(order) - n))
            break
        url = C.MEMBERS_URL.format(c["cid"])
        try:
            rows = C.parse_members(client.get_json(url, C.FEED, "members-" + c["cid"]))
        except (FetchError, C.Unreadable, ValueError) as exc:
            _gap(conn, today, "{0}'s members ({1}) unreadable: {2}; the rows stored stand".format(
                c["cid"], url, str(exc)[:160]))
            gaps += 1
            continue
        C.store_members(conn, c, rows, today)
        read += 1
    stale = conn.execute("SELECT COUNT(*) FROM au_committees WHERE stale IS NOT NULL AND last_seen = ?",
                         (today,)).fetchone()[0]
    log("au-committees: the Handbook lists {0} current committee(s), {1} of them stale; {2} member list(s) "
        "read".format(len(committees), stale, read))
    return len(committees), read, gaps


# --- the Hansard ---------------------------------------------------------------

class Classifier:
    def __init__(self, conn, tax=None, watch=None):
        self.conn = conn
        self.tax = tax if tax is not None else filt.load_taxonomy(TAXONOMY)
        self.wl = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])
        self.watch = watch if watch is not None else au_store.watchlist()
        self.titles = {}
        for bid, title in conn.execute("SELECT bill_id, title FROM au_bills WHERE title IS NOT NULL"):
            self.titles.setdefault(" ".join(title.lower().split()), bid)

    def bill_areas(self, bid):
        row = self.conn.execute("SELECT areas FROM au_bills WHERE bill_id = ?", (bid,)).fetchone()
        return [int(a) for a in C.loads(row[0]) if str(a).isdigit()] if row else []

    def __call__(self, e):
        bills = list(e.get("bills") or [])
        for t in e.get("bill_titles") or []:
            bid = self.titles.get(" ".join(t.lower().split()))
            if bid and bid not in bills:
                bills.append(bid)
        matches = filt.match_passages(self.tax, self.wl, e.get("text") or "", title=e.get("subject"))
        own, terms, _excerpt = filt.aggregate_passages(matches, max_excerpt=C.EXCERPT)
        tier = 1 if any(m.result.tier == 1 for m in matches) else (2 if matches else None)
        areas, source, terms = set(own), ("own" if own else None), list(terms)
        for b in bills:
            if b in self.watch:
                areas |= set(self.watch[b][0])
                terms.append("watch:" + b)
                source = source or "watch"
            else:
                lent = [a for a in self.bill_areas(b) if a not in HIDDEN]
                if lent:
                    areas |= set(lent)
                    terms.append("bill:" + b)
                    source = source or "bill"
        return dict(e, bills=bills, own_areas=sorted(own), areas=sorted(areas), areas_from=source, terms=terms,
                    tier=tier or (2 if areas else None))


def hansard(conn, client, today, raw_dir=None, log=print, budget=None, limit=None, classify=None,
            parliament=aur.CURRENT_PARLIAMENT):
    """{days, fetched, from_archive, events, ours, gaps, left}."""
    classify = classify or Classifier(conn)
    first, last = aur.PARLIAMENTS[parliament]
    stats = {"days": 0, "fetched": 0, "from_archive": 0, "events": 0, "ours": 0, "gaps": 0, "left": 0}
    todo = []
    for chamber, folder in aur.CHAMBERS:
        try:
            raw = archived(raw_dir, aur.FEED, "listing-" + folder, today)
            text = raw.decode("utf-8", "replace") if raw else client.get_text(
                aur.LISTING.format(folder), C.FEED, "listing-" + folder, archive=False)
            days = aur.parse_listing(text)
        except FetchError as exc:
            _gap(conn, today, "listing {0}: {1}".format(folder, exc))
            stats["gaps"] += 1
            continue
        if not days:
            _gap(conn, today, "listing {0}: no day files on the page".format(folder))
            stats["gaps"] += 1
            continue
        held = dict(conn.execute("SELECT path, listed_modified FROM au_committee_days WHERE chamber=?", (chamber,)))
        for date, modified in days:
            if date < first or (last and date > last):
                continue
            path = "{0}_debates/{1}.xml".format(folder, date)
            if held.get(path) == modified:
                conn.execute("UPDATE au_committee_days SET last_seen=? WHERE path=?", (today, path))
                continue
            todo.append((date, chamber, folder, path, modified))
        conn.commit()
    todo.sort(reverse=True)
    for n, (date, chamber, folder, path, modified) in enumerate(todo):
        if (limit is not None and n >= limit) or (budget is not None and budget.exhausted()):
            stats["left"] = len(todo) - n
            log("  {0} day file(s) left for the next run (newest read first) -- disclosed, not silent".format(
                stats["left"]))
            break
        raw = archived(raw_dir, aur.FEED, "{0}-{1}".format(chamber, date), today)
        try:
            if raw is None:
                raw = client.get_bytes(aur.DAY.format(folder, date), C.FEED, "{0}-{1}".format(chamber, date),
                                       archive=False)
                stats["fetched"] += 1
            else:
                stats["from_archive"] += 1
            events = [classify(e) for e in C.parse_committee_business(raw, chamber, date)]
        except (FetchError, ET.ParseError) as exc:
            _gap(conn, today, "{0}: {1}".format(path, exc))
            log("  [gap] {0}: {1}".format(path, str(exc)[:70]))
            stats["gaps"] += 1
            continue
        # 'other' items (a scrutiny digest, a meeting authorised) are kept
        # only on our ground; the rest always, for the cards' history.
        keep = [e for e in events if e["kind"] != "other" or [a for a in e["areas"] if a not in HIDDEN]]
        C.store_events(conn, chamber, date, keep, today)
        ours = sum(1 for e in keep if [a for a in e["areas"] if a not in HIDDEN])
        conn.execute("INSERT OR REPLACE INTO au_committee_days (path, chamber, date, listed_modified, read_at, events, "
                     "ours, last_seen) VALUES (?,?,?,?,?,?,?,?)",
                     (path, chamber, date, modified, today, len(keep), ours, today))
        conn.commit()
        stats["days"] += 1
        stats["events"] += len(keep)
        stats["ours"] += ours
    return stats


def reclassify(conn, log=print):
    """The events' text is not stored whole, so a taxonomy change re-reads
    the days: every stamp is cleared and the next run reads them again."""
    n = conn.execute("UPDATE au_committee_days SET listed_modified = NULL").rowcount
    conn.commit()
    log("au-committees: {0} day(s) queued to be read again".format(n))
    return n


def make_client(raw_dir=None):
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle("handbookapi.aph.gov.au", PACE_S)
    client.set_host_throttle("data.openaustralia.org.au", PACE_S)
    return guard(client, C.FEED)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"),
                    help="where the Handbook's answers are archived and today's au-rollcalls archive is read")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--limit", type=int, help="stop after this many day files")
    ap.add_argument("--no-handbook", action="store_true")
    ap.add_argument("--no-hansard", action="store_true")
    ap.add_argument("--reclassify", action="store_true", help="queue every day to be read again")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    today = datetime.date.today().isoformat()
    if args.reclassify:
        reclassify(conn)
        return 0
    client = make_client(args.raw_dir)
    budget = drain.Budget(args.budget_seconds)
    gaps = 0
    if not args.no_handbook:
        # The Handbook first, on under half the budget (its 71 requests take
        # about three minutes); the Hansard has the rest.
        gaps += handbook(conn, client, today, budget=drain.Budget(args.budget_seconds * 0.45))[2]
    if not args.no_hansard:
        s = hansard(conn, client, today, raw_dir=args.raw_dir, budget=budget, limit=args.limit)
        gaps += s["gaps"]
        print("au-committees: {0} Hansard day(s) read ({1} from today's archive, {2} fetched), {3} committee item(s), "
              "{4} on our ground, {5} day(s) left, {6} gap(s)".format(
                  s["days"], s["from_archive"], s["fetched"], s["events"], s["ours"], s["left"], s["gaps"]))
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("au-committees: store: {0} committee(s) ({1} stale), {2} open seat(s), {3} committee item(s) from {4} day(s)".format(
        n("SELECT COUNT(*) FROM au_committees"), n("SELECT COUNT(*) FROM au_committees WHERE stale IS NOT NULL"),
        n("SELECT COUNT(*) FROM au_committee_members WHERE ended IS NULL AND stale IS NULL"),
        n("SELECT COUNT(*) FROM au_committee_events"), n("SELECT COUNT(*) FROM au_committee_days")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
