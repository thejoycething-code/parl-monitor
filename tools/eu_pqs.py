"""EP written questions on our ground -- the last parity item, by cost.

    python3 tools/eu_pqs.py

The parliamentary-questions listing returns id-only stubs, so every title
costs a detail fetch: the reason this was deferred to last. Same
capped-drain pattern as the committee documents -- 150 detail fetches per
run against the shared 500/5min budget, the backlog drains over weeks,
the cap disclosed every time it bites. EN titles are taxonomy-matched;
the asker's person id joins the MEP roster so a question can eventually
ride its author's tracker card.

Separation guarantee: writes eu_pqs only.
ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, eulabel, filter as filt
from src.http import FetchError, HttpClient

LIST = ("https://data.europarl.europa.eu/api/v2/parliamentary-questions"
        "?year={0}&limit=1000&offset={1}&format=application%2Fld%2Bjson")
DOC = ("https://data.europarl.europa.eu/api/v2/parliamentary-questions/{0}"
       "?format=application%2Fld%2Bjson")
FETCH_CAP = 300        # same drain arithmetic as the committee cap
BUDGET_S = drain.DEFAULT_S   # and a clock: 19 Sept 2026, twice cancelled at this step
THROTTLE_S = 0.65


def pull(conn, client, today, log=print, budget_s=BUDGET_S, year=None, cap=FETCH_CAP):
    """`year` (the history backfill's --year, 23 October 2026: Chris,
    "backfill everyone back to 2010"): that year's questions, not this
    year's; `cap` the detail fetches of the run."""
    budget = drain.Budget(budget_s)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    known = {r[0] for r in conn.execute("SELECT identifier FROM eu_pqs")}
    stubs, offset = [], 0
    while True:
        try:
            reply = client.get_json(LIST.format(year or today[:4], offset), "eu-pqs",
                                    "list-{0}{1}".format("{0}-".format(year) if year else "", offset),
                                    archive=False)
        except (FetchError, ValueError) as exc:
            log("  [gap] pq listing: {0}".format(exc))
            return 0, 0, 1
        batch = reply.get("data") or []
        stubs.extend(batch)
        if len(batch) < 1000:
            break
        offset += 1000
    # Newest first, so the drain spends its cap on the current backlog
    # before history.
    stubs.sort(key=lambda s: s.get("identifier") or "", reverse=True)
    new = ours = 0
    left = 0
    for s in stubs:
        ident = s.get("identifier") or ""
        if not ident or ident in known:
            continue
        if new >= cap:
            log("  fetch cap ({0}) reached; the rest drains on later runs "
                "-- disclosed, not silent".format(cap))
            left = 1
            break
        if budget.exhausted():
            log(budget.disclose("question fetches", new))
            left = 1
            break
        new += 1
        time.sleep(THROTTLE_S)
        try:
            det = client.get_json(DOC.format(ident), "eu-pqs", ident,
                                  archive=False)
            d = (det.get("data") or [{}])[0]
        except (FetchError, ValueError) as exc:
            log("  [gap] pq {0}: {1}".format(ident, exc))
            continue
        title = eulabel.english(d.get("title_dcterms"))
        if not title:
            continue
        res = filt.filter_item(tax, wl, title)
        areas = res.issue_areas or []
        if areas:
            ours += 1
        creators = d.get("creator") or []
        asker = str(creators[0]).rsplit("/", 1)[-1] if creators else None
        conn.execute(
            "INSERT INTO eu_pqs (identifier, date, title, asker, areas, "
            "matched_terms, tier, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(identifier) DO UPDATE "
            "SET title=excluded.title, areas=excluded.areas, "
            "last_seen=excluded.last_seen",
            (ident, d.get("document_date"), title, asker,
             json.dumps(areas), json.dumps(res.matched_terms or []),
             res.tier, today, today))
        # Commit per question: this loop is paced (THROTTLE_S and the
        # backfill's floor) for up to --cap 3000 questions, and committing
        # only after it held SQLite's write lock for the whole drain, so
        # every other backfill plan died "database is locked" (ec:votes, 23
        # October) (24 October 2026: Chris, 'fix the Ecuador lock issue now').
        conn.commit()
    conn.commit()
    # Questions left unread count as a gap (20 December 2026): the 2024
    # history period stopped at its cap of 3,000, exited 0 and was marked
    # done with about 250 of the 9th term's 2024 questions unread.
    return new, ours, left


def main():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    conn = db.init_db(db.connect(os.path.join(ROOT, "data",
                                              "parl-monitor.db")))
    today = datetime.date.today().isoformat()
    # The history backfill (23 October 2026): --year Y, --cap N, --budget-seconds S.
    arg = lambda name, cast, default: cast(sys.argv[sys.argv.index(name) + 1]) \
        if name in sys.argv else default  # noqa: E731
    new, ours, gaps = pull(conn, client, today, year=arg("--year", int, None),
                           cap=arg("--cap", int, FETCH_CAP),
                           budget_s=arg("--budget-seconds", float, BUDGET_S))
    total = conn.execute("SELECT COUNT(*) FROM eu_pqs WHERE areas != '[]'"
                         ).fetchone()[0]
    print("eu-pqs: {0} new question(s) fetched, {1} on our ground "
          "({2} matched held); {3} gap(s).".format(new, ours, total, gaps))
    for r in conn.execute("SELECT p.date, p.title, m.name FROM eu_pqs p "
                          "LEFT JOIN eu_meps m ON m.person_id = p.asker "
                          "WHERE p.areas != '[]' ORDER BY p.date DESC "
                          "LIMIT 6").fetchall():
        print("  {0} {1} - {2}".format(r[0], (r[2] or "?")[:28],
                                       (r[1] or "")[:70]))
    conn.close()
    # Exit 3 on a gap (16 December 2026): the history periods 2024 and 2025
    # ran 5 and 23 seconds on 24 October, their listing failed, and exit 0
    # marked them done with nothing stored (eu_pqs held no 2024 or 2025
    # question). A gap now leaves the period partial, so the drain retries.
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
