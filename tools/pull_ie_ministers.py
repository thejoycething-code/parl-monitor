#!/usr/bin/env python3
"""Ireland's Government, Ministers of State, the Tánaiste and the opposition's
spokespeople -> ie_gov_posts, ie_spokespeople (29 October 2026: the Ireland
"Ministers and departments" page, src/country_ministers_page.py).

    python3 tools/pull_ie_ministers.py                 # the weekly step (jobs/ie-weekly.sh)
    python3 tools/pull_ie_ministers.py --db PATH       # another store (default data/parl-monitor.db)
    python3 tools/pull_ie_ministers.py --no-wiki       # the Oireachtas API only

Six requests a run, each through src/robots_guard with the project's
User-Agent, at least PACE_S seconds apart on each host: the Oireachtas
members API for the 34th Dáil and the 27th Seanad (api.oireachtas.ie, a
documented API), and four English Wikipedia articles through its Action API
(en.wikipedia.org/w/api.php, maxlag=5; Chris approved Wikipedia for the
spokespeople on 29 October 2026): "Tánaiste" (the incumbent: the API has no
such office) and the Sinn Féin, Labour and Social Democrats front benches.
Parsing, matching and storing are src/ie_ministers.py. The members API is
read after tools/ie_rollcalls.py has refreshed ie_members, which the
matching reads.

A REFUSAL IS A GAP, NEVER A WORKAROUND. A source refused or unreadable is
one [gap] line and a gaps row (feed ie-ministers); its stored rows stand and
nobody is marked gone. A front-bench entry that fits no single sitting
member (name and constituency) is a gap and is not stored.

Exit 3 = stored what it could, with gaps (the house pattern); 0 = all read.
No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, ie_ministers as im, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5                 # at least 2.5 seconds apart on each host


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in ("api.oireachtas.ie", "en.wikipedia.org"):
        client.set_host_throttle(host, PACE_S)
    return robots_guard.guard(client, im.FEED)


def _wiki(client, title, slug):
    return im.wiki_page(client.get_json(im.WIKI_API.format(quote(title)), im.FEED, slug))


def run(conn, client, stamp, wiki=True, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = stamp[:10]
    gaps = []
    for chamber, no in im.HOUSES:
        url = im.MEMBERS_URL.format(chamber, no)
        try:
            rows = im.parse_offices(client.get_json(url, im.FEED, "members-{0}-{1}".format(chamber, no)), chamber, no)
        except (FetchError, im.Unreadable, ValueError) as exc:
            gaps.append("the {0} {1} members list ({2}) unreadable: {3}; the offices stored stand".format(
                chamber, no, url, str(exc)[:160]))
            continue
        n = im.store_offices(conn, rows, stamp)
        log("ie-ministers: {0}/{1}: {2} office(s), {3} held now".format(chamber, no, n, sum(1 for r in rows if not r["ended"])))
    if wiki:
        try:
            title, rev, _ts, text = _wiki(client, im.TANAISTE_ARTICLE, "wiki-tanaiste")
            got = im.parse_tanaiste(text)
        except (FetchError, im.Unreadable, ValueError) as exc:
            gaps.append("the Tánaiste (Wikipedia) unreadable: {0}; the row stored stands".format(str(exc)[:160]))
        else:
            code = im.store_tanaiste(conn, got, title, rev, stamp)
            log("ie-ministers: Tánaiste (Wikipedia rev {0}): {1}{2}".format(
                rev, got["name"], "" if code else ", fits no single sitting TD: not stored"))
            if not code:
                gaps.append("Wikipedia's Tánaiste {0} fits no single sitting TD by name; not stored".format(got["name"]))
        for article, party in im.FRONT_BENCHES:
            try:
                title, rev, _ts, text = _wiki(client, article, "wiki-" + im.fold(article).replace(" ", "-"))
                entries = im.parse_front_bench(text)
            except (FetchError, im.Unreadable, ValueError) as exc:
                gaps.append("{0} (Wikipedia) unreadable: {1}; the rows stored stand, nobody marked gone".format(
                    article, str(exc)[:160]))
                continue
            n, unmatched, skipped, gone = im.store_front_bench(conn, article, party, rev, entries, stamp)
            log("ie-ministers: {0} (rev {1}): {2} entr(ies), {3} role(s) stored, {4} unmatched, {5} not Oireachtas "
                "members, {6}".format(article, rev, len(entries), n, len(unmatched), skipped,
                                      "{0} no longer listed".format(gone) if gone is not None else
                                      "too few matched: nobody marked gone"))
            for en in unmatched:
                gaps.append("{0}: {1} ({2}; {3}) fits no single sitting member by name and constituency; "
                            "not stored".format(article, en["name"], en["elected"] or "no elected office",
                                                "; ".join(en["roles"])))
            if gone is None:
                gaps.append("{0} matched {1} role(s), under half those last stored; nobody marked gone".format(article, n))
    if gaps:
        db.record_gaps(conn, im.FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(im.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--no-wiki", action="store_true", help="skip Wikipedia (the Tánaiste and the front benches)")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, wiki=not args.no_wiki)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} office(s) held now ({1} Minister, {2} Minister of State); {3} spokesperson role(s)".format(
        n("SELECT COUNT(*) FROM ie_gov_posts WHERE ended IS NULL"),
        n("SELECT COUNT(*) FROM ie_gov_posts WHERE ended IS NULL AND kind = 'minister'"),
        n("SELECT COUNT(*) FROM ie_gov_posts WHERE ended IS NULL AND kind = 'minister_of_state'"),
        n("SELECT COUNT(*) FROM ie_spokespeople WHERE gone_seen IS NULL")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
