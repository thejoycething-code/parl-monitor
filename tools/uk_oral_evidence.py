#!/usr/bin/env python3
"""Westminster select committee questioning on our ground (16 December 2026,
thread "Fill all remaining UK gaps").

    python3 tools/uk_oral_evidence.py                     # every transcript not yet read
    python3 tools/uk_oral_evidence.py --days 21           # the Sunday pull: the last three weeks
    python3 tools/uk_oral_evidence.py --dry-run --limit 5

tools/pull_committees.py stores each kept inquiry's sessions and witnesses and
links its transcript, but committees.parliament.uk refuses non-browser
clients, so what MPs and peers SAID in committee was never read. The
Committees API serves every published transcript itself
(/api/OralEvidence/{id}/Document/Html: the Word export as base64 in JSON),
about 16,500 since 2015 (the API holds almost none earlier).

Each turn opens on a bold label ("Chair:", "Danny Beales:", "Baroness
Prentis of Banbury:"); a label is matched to the committee's own membership
(/api/Committees/{id}/Members, with every Member's MNIS id; "Chair" is the
member holding the chair on the day). Witnesses, ministers giving evidence
and any label not on the committee are left out. Turns are classified
passage by passage (src/filter.match_passages) and stored only with an area,
in the ledger (mp_events kind 'debate', ref 'oe:<transcript id>-<turn>',
line "Committee: <committee> -- <business>"). uk_oral_evidence_reads records
each transcript read. A failed fetch is a gap, never a guess.

Exit 0, 3 (stored with gaps), 1 (nothing read).
"""

from __future__ import annotations

import argparse
import base64
import datetime
import html as _html
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, intel, members  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "uk-oral-evidence"
API = "https://committees-api.parliament.uk/api"
TAKE = 100
_TITLES = re.compile(r"^(?:(?:Mr|Mrs|Ms|Miss|Dr|Sir|Dame|Rt Hon|The Rt Hon|Hon|Professor|Prof)\.?\s+)+", re.I)
_SUFFIX = re.compile(r"\s+(?:MP|KC|QC|OBE|MBE|CBE|PC)\b\.?", re.I)


def norm(name):
    n = _html.unescape(name or "").replace("\xa0", " ").replace("’", "'")
    n = _SUFFIX.sub("", _TITLES.sub("", n.strip()))
    return re.sub(r"\s+", " ", n).strip(" :.,").lower()


def paragraphs(doc_html):
    """Text of each <p> and <li>, in order, with the bold label kept at the front."""
    body = doc_html[doc_html.find("<body"):] if "<body" in doc_html else doc_html
    out = []
    for block in re.findall(r"<(?:p|li)\b[^>]*>(.*?)</(?:p|li)>", body, re.S):
        block = re.sub(r"<span[^>]*-aw-import:ignore[^>]*>.*?</span>", "", block, flags=re.S)
        text = _html.unescape(re.sub(r"<[^>]+>", "", block)).replace("\xa0", " ")
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            out.append(text)
    return out


_LABEL = re.compile(r"^(?:Q\d+\s+)?([A-Z][^:]{1,70}?):\s+(.*)$")


def turns(paras, known):
    """[(label key, words)] for labels in `known` (normalised names, plus 'chair');
    a paragraph with no label continues the turn before it, an unknown label
    (a witness) closes it."""
    out, cur = [], None
    for p in paras:
        m = _LABEL.match(p)
        if m and (norm(m.group(1)) in known or m.group(1).strip().lower() == "chair"):
            cur = [norm(m.group(1)) if m.group(1).strip().lower() != "chair" else "chair", m.group(2)]
            out.append(cur)
        elif m and len(m.group(1).split()) <= 8:
            cur = None
        elif cur is not None:
            cur[1] += " " + p
    return [(k, w) for k, w in out]


def committee_members(client, cid, cache):
    """{normalised name: mnis id}, and the chairs [(mnis, start, end)]."""
    if cid in cache:
        return cache[cid]
    names, chairs, skip = {}, [], 0
    while True:
        page = client.get_json("{0}/Committees/{1}/Members?MembershipStatus=All&Skip={2}&Take=100".format(
            API, cid, skip), FEED, "members-{0}-{1}".format(cid, skip), archive=False)
        items = page.get("items") or []
        for it in items:
            info = it.get("memberInfo") or {}
            mnis = info.get("mnisId")
            if not mnis:
                continue
            for key in (info.get("displayAs"), info.get("fullTitle"), it.get("name")):
                if key:
                    names[norm(key)] = mnis
            for r in it.get("roles") or []:
                if (r.get("role") or {}).get("isChair"):
                    chairs.append((mnis, (r.get("startDate") or "")[:10], (r.get("endDate") or "9999")[:10]))
        skip += len(items)
        if not items or skip >= (page.get("totalResults") or 0):
            break
    cache[cid] = (names, chairs)
    return cache[cid]


def listing(client, since):
    """[transcript item] newest first, down to `since`."""
    out, skip = [], 0
    while True:
        page = client.get_json("{0}/OralEvidence?Skip={1}&Take={2}".format(API, skip, TAKE), FEED,
                               "list-{0}".format(skip), archive=False, timeout=120)
        items = page.get("items") or []
        out.extend(i for i in items if (i.get("meetingDate") or "")[:10] >= since)
        skip += len(items)
        if not items or skip >= (page.get("totalResults") or 0):
            break
        if since and min((i.get("meetingDate") or "9")[:10] for i in items) < since:
            break
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--since", default="2010-01-01")
    ap.add_argument("--days", type=int, default=0, help="read only the last N days (overrides --since)")
    ap.add_argument("--budget-seconds", type=float, default=18000)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    if args.days:
        args.since = (datetime.date.today() - datetime.timedelta(days=args.days)).isoformat()
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    today = datetime.date.today().isoformat()
    deadline = time.time() + args.budget_seconds
    gaps = []
    try:
        items = listing(client, args.since)
    except FetchError as exc:
        print("  [gap] transcript list: {0}".format(exc.cause))
        db.record_gap(conn, FEED, "transcript list: {0}".format(exc.cause))
        return 0 if args.gaps_ok else 1
    held = {r[0] for r in conn.execute("SELECT oral_evidence_id FROM uk_oral_evidence_reads")}
    todo = [i for i in items if str(i.get("id")) not in held and i.get("document")]
    print("{0} transcript(s) listed since {1}, {2} to read".format(len(items), args.since, len(todo)), flush=True)
    if args.limit:
        todo = todo[:args.limit]
    cache, resolved = {}, {}
    read = nturns = ours = 0
    for it in todo:
        if time.time() > deadline:
            gaps.append("time budget spent: {0} transcript(s) left for the next run".format(len(todo) - read))
            break
        oid, day = str(it["id"]), (it.get("meetingDate") or "")[:10]
        comms = it.get("committees") or []
        business = "; ".join((b.get("title") or "") for b in it.get("committeeBusinesses") or [])
        if not comms:
            gaps.append("transcript {0}: no committee".format(oid))
            continue
        try:
            names, chairs = {}, []
            for c in comms:
                n, ch = committee_members(client, c["id"], cache)
                names.update(n)
                chairs.extend(ch)
            raw = client.get_json("{0}/OralEvidence/{1}/Document/Html".format(API, oid), FEED,
                                  "doc-{0}".format(oid), archive=False, timeout=120)
            doc = base64.b64decode(raw.get("data") or "").decode("utf-8-sig", "replace")
        except (FetchError, ValueError) as exc:
            gaps.append("transcript {0}: {1}".format(oid, getattr(exc, "cause", exc)))
            continue
        chair = next((m for m, s, e in chairs if s <= day <= e), None)
        read += 1
        n = t = 0
        label = "Committee: {0} -- {1}".format(comms[0].get("name") or "?", business or "?")
        for k, (who, words) in enumerate(turns(paragraphs(doc), set(names)), 1):
            nturns += 1
            t += 1
            mnis = chair if who == "chair" else names.get(who)
            if not mnis:
                continue
            matches = filt.match_passages(tax, wl, words, title="")
            if not matches:
                continue
            areas, terms, excerpt = filt.aggregate_passages(matches)
            if not areas:
                continue
            n += 1
            if args.dry_run:
                continue
            if mnis not in resolved:
                try:
                    resolved[mnis] = members.resolve(conn, client, mnis) is not None
                except FetchError:
                    resolved[mnis] = False
            if not resolved[mnis]:
                gaps.append("transcript {0}: member {1} not resolved".format(oid, mnis))
                continue
            intel.record_event(conn, mnis, day, "debate", "oe:{0}-{1}".format(oid, k),
                               intel.annotated_line(label, terms), areas=areas, excerpt=excerpt,
                               commit=False)
        ours += n
        if not args.dry_run:
            conn.execute("INSERT OR REPLACE INTO uk_oral_evidence_reads VALUES (?,?,?,?,?)",
                         (oid, day, t, n, today))
            conn.commit()
        if read % 100 == 0:
            print("  ...{0} transcript(s), {1} on our ground (at {2})".format(read, ours, day), flush=True)
    for g in gaps[:100]:
        print("  [gap] " + g)
    if gaps and not args.dry_run:
        db.record_gaps(conn, FEED, gaps)
    print("done: {0} transcript(s) read, {1} Members' turn(s), {2} on our ground{3}; {4} gap(s)".format(
        read, nturns, ours, " (dry run, nothing stored)" if args.dry_run else "", len(gaps)))
    conn.close()
    if not read and todo:
        return 1
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
