#!/usr/bin/env python3
"""The reviewed state's answer to UPR recommendations our store still holds
as 'examined' (24 December 2026).

    python3 tools/upr_info_answers.py             # every symbol with an unanswered recommendation
    python3 tools/upr_info_answers.py --dry-run

tools/un_upr.py reads each state's answer from the report's addendum
(A/HRC/<s>/<n>/Add.1). Where the addendum has no position table it can read,
or the state answered in the plenary instead, the recommendation stays
'examined'. UPR Info's database (upr-info-database.uwazi.io, an open Uwazi
instance; keyless JSON search API) records every recommendation of every
cycle with the state's response, titled with the report's own paragraph
number ('123.109') from the third cycle on. A row is filled only where the
number AND the words agree with ours, so a number reused by another cycle
never matches; first- and second-cycle rows carry no number, so there the
words must agree and every matching row must give the same answer. Statuses read
from the addendum are never overwritten. ONE WRITER AT A TIME.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import unicodedata
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "un-upr"
BASE = "https://upr-info-database.uwazi.io/api/search"
STATE_TEMPLATE = "5d8cdec361cde0408222d3ec"
REC_TEMPLATE = "5d8ce04361cde0408222e9a8"
PAGE = 2000
STATUS = {"supported": "supported", "noted": "noted", "accepted in part": "partly supported"}
ALIASES = {"turkey": "turkiye", "czech republic": "czechia", "swaziland": "eswatini",
           "cabo verde": "cape verde", "congo": "republic of congo",
           "sao tome and principe": "sao tome principe",
           "the former yugoslav republic of macedonia": "north macedonia"}


def norm_name(name):
    s = (name or "").replace("\u2019", "'").replace("&", " ")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    m = re.match(r"^(.*?)\s*\((.*)\)\s*$", s)          # 'Venezuela (Bolivarian Republic of)'
    if m:
        s = m.group(2) + " " + m.group(1)
    elif "," in s:                                       # 'Korea, Republic of'
        a, _, b = s.partition(",")
        s = b + " " + a
    s = re.sub(r"\b(the|kingdom of)\b", " ", s)
    s = " ".join(re.sub(r"[^a-z' ]", " ", s).split())
    return ALIASES.get(s, s)


def norm_words(text):
    s = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"&#0?39;|&amp;|&quot;", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)


def same_words(ours, theirs):
    """Our words and UPR Info's for one recommendation: equal, or one begins
    the other (their copy or ours may be cut or carry the state's name)."""
    a, b = norm_words(ours), norm_words(theirs)
    if not a or not b:
        return False
    n = min(len(a), len(b), 80)
    return n >= 20 and a[:n] == b[:n]


def search(client, query, slug):
    url = BASE + "?" + urllib.parse.urlencode(query)
    return client.get_json(url, FEED, slug, timeout=120)


def state_index(client):
    d = search(client, {"types": json.dumps([STATE_TEMPLATE]), "limit": "500"}, "upr-info-states")
    return {norm_name(r["title"].strip()): r["sharedId"] for r in d.get("rows", [])}


def find_state(reviewed, index):
    key = norm_name(reviewed)
    if key in index:
        return index[key]
    starts = [sid for name, sid in index.items() if len(key) >= 12 and name.startswith(key)]
    return starts[0] if len(starts) == 1 else None      # 'United Kingdom of Great Britain and Northern'


def recommendations(client, sid):
    """{paragraph number: [(words, status)]} for one state under review, all cycles."""
    out, start = {}, 0
    while True:
        q = {"types": json.dumps([REC_TEMPLATE]), "limit": str(PAGE), "from": str(start),
             "filters": json.dumps({"state_under_review": {"values": [sid]}}),
             "select": json.dumps(["title", "metadata.recommendation", "metadata.response"])}
        d = search(client, q, "upr-info-recs-{0}-{1}".format(sid, start))
        rows = d.get("rows", [])
        for r in rows:
            meta = r.get("metadata") or {}
            words = " ".join(x.get("value") or "" for x in meta.get("recommendation") or [])
            labels = [(x.get("label") or "").strip().lower() for x in meta.get("response") or []]
            status = STATUS.get(labels[0]) if len(labels) == 1 else None
            out.setdefault((r.get("title") or "").strip(), []).append((words, status))
        start += len(rows)
        if not rows or start >= int(d.get("totalRows") or 0):
            return out


def answer(number, words, found):
    """The one status UPR Info gives this recommendation, or None. Cycles 3
    and 4 are titled with the report's paragraph number; earlier cycles are
    titled 'N/A', so there the words alone decide, and only when every
    recommendation to this state with those words has the same answer."""
    titles = {number, number.rstrip("0")} if "." in number else {number}   # '134.170' is titled '134.17'
    st = {s for t in titles for w, s in found.get(t, []) if s and same_words(words, w)}
    if not st:
        same = [s for title, recs in found.items() if title in ("", "N/A")
                for w, s in recs if same_words(words, w)]
        st = set(same) if same and all(same) else set()
    return st.pop() if len(st) == 1 else None


def run(conn, client, today, dry_run=False, log=print):
    rows = conn.execute("SELECT rec_id, symbol, reviewed, number, words FROM un_upr_recs"
                        " WHERE status='examined' OR status IS NULL OR status=''"
                        " ORDER BY reviewed, symbol").fetchall()
    if not rows:
        return 0, 0, []
    index = state_index(client)
    by_state = {}
    for r in rows:
        by_state.setdefault(r[2], []).append(r)
    filled, gaps = 0, []
    for reviewed, recs in sorted(by_state.items()):
        sid = find_state(reviewed, index)
        if not sid:
            gaps.append("UPR Info: no state named {0!r} ({1} recommendation(s))".format(reviewed, len(recs)))
            continue
        try:
            found = recommendations(client, sid)
        except (FetchError, ValueError) as exc:
            gaps.append("UPR Info {0}: {1}".format(reviewed, str(getattr(exc, "cause", exc))[:80]))
            continue
        left = {}
        for rec_id, symbol, _, number, words in recs:
            st = answer(number, words, found)
            if st:
                filled += conn.execute("UPDATE un_upr_recs SET status=?, last_seen=? WHERE rec_id=?"
                                       " AND (status='examined' OR status IS NULL OR status='')",
                                       (st, today, rec_id)).rowcount
            else:
                left[symbol] = left.get(symbol, 0) + 1
        for symbol, n in sorted(left.items()):
            gaps.append("{0}: {1} recommendation(s) with no answer in the addendum or UPR Info".format(symbol, n))
        log("  {0}: {1} unanswered, {2} left".format(reviewed, len(recs), sum(left.values())))
        if not dry_run:
            conn.commit()
    if dry_run:
        conn.rollback()
    else:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return len(rows), filled, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=2)
    today = datetime.date.today().isoformat()
    asked, filled, gaps = run(conn, client, today, dry_run=args.dry_run)
    print("upr-info: {0} unanswered recommendation(s), {1} answered from UPR Info{2}; {3} gap(s).".format(
        asked, filled, " (dry run)" if args.dry_run else "", len(gaps)))
    for g in gaps[:20]:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
