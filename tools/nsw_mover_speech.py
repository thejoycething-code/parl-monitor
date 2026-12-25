"""New South Wales: the mover's second-reading speech, as context for a vote
the judge could not read (25 December 2026).

THE GAP. 151 NSW votes were unclear for want of their text: the bill pages
and the amendment sheets ("amendment No. 3 on sheet c2021-241B") are on
www.parliament.nsw.gov.au, behind a Cloudflare challenge that is never
worked around. The Hansard API (api.parliament.nsw.gov.au, keyless) is open,
and it holds what the bill is for in the words of the member who moved it:
the second-reading speech.

THE SOURCE. tools/au_states.py's own endpoints. A bill keyed by the
Parliament's bill ID (2016 on) has its "Second Reading Speech" stage and day
in aus_bill_events; that day's contents document names the topic. A bill
heard by its title (before 2016) is looked for in the contents documents of
the sitting days before the vote, newest first, in both Houses: the speech is
the topic of that title whose fragment says "I move: That this bill be now
read a second time" (a later day's "Debate resumed" is not it). At most
MAX_DAYS contents documents a bill.

WHAT IS STORED. amendment_text (cc 'aus', the division key), reader version
"nsw-speech-1", one text whose label says plainly that it is the mover's
words and not the bill's: "the mover's second-reading speech, not the bill
text (The Hon. X, Legislative Council, 2010-10-27, Surrogacy Bill 2010)",
and the opening of the speech from "read a second time" (SPEECH_CHARS).
The judge sees it as context; it is never matched as the vote's own text
(the row has no areas or match source). A vote that already has a text is
left alone.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import au_states as au                                          # noqa: E402
from src import amendtext, db                                   # noqa: E402
from src.http import FetchError, HttpClient                     # noqa: E402
from src.robots_guard import guard                              # noqa: E402

VERSION = "nsw-speech-1"
MAX_DAYS = 40
SPEECH_CHARS = 1200
_MOVE = re.compile(r"(?:I\s+move|move)[:,]?\s*(?:that|That)\s+(?:this|the)\s+bill\s+be\s+now\s+read\s+a\s+second\s+time\.?",
                   re.I)
# A speaker's heading in the fragment: "The Hon. DON HARWIN [9.46 p.m.]:", "Mr ALEX GREENWICH (Sydney) (10:05):"
_SPEAKER = re.compile(r"(?:^|\s)(?:The\s+Hon\.\s+|Mr\s+|Ms\s+|Mrs\s+|Miss\s+|Dr\s+)[A-Z][A-Z'’\-]+(?:\s+[A-Z][A-Z'’\-]+)*"
                      r"\s*(?:\([^)]*\)\s*)*(?:\[[^\]]*\]\s*)?:")


def plain(fragment):
    body = fragment[fragment.find("<fragment.text"):] if "<fragment.text" in fragment else fragment
    body = re.sub(r"<[^>]+>", " ", body)
    for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&#39;", "'"), ("&nbsp;", " ")):
        body = body.replace(a, b)
    return " ".join(body.split())


def speech(fragment):
    """(speaker heading, the speech's opening) of the mover's second-reading
    speech in a topic's fragment, or None when the fragment does not move the
    second reading."""
    text = plain(fragment)
    m = _MOVE.search(text)
    if not m:
        return None
    heads = list(_SPEAKER.finditer(text[:m.start()]))
    who = heads[-1].group(0).strip().rstrip(":") if heads else None
    if who:
        # the name alone: "The Hon. DON HARWIN (Minister for ...) ( 20:05 :35 )" -> "The Hon. DON HARWIN"
        who = re.sub(r"\s*(?:\([^)]*\)|\[[^\]]*\])", "", who).strip() or None
    rest = text[m.end():]
    nxt = _SPEAKER.search(rest)
    words = rest[:nxt.start()] if nxt else rest
    words = words.strip()
    if len(words) < 80:
        return None
    return who, amendtext.clip(words, SPEECH_CHARS)


def bill_of(conn, key):
    row = conn.execute("SELECT date, chamber, heading, bill_keys FROM aus_divisions WHERE division_key=?",
                       (key,)).fetchone()
    if not row:
        return None
    keys = json.loads(row[3] or "[]")
    title = row[2]
    if keys:
        t = conn.execute("SELECT title FROM aus_bills WHERE bill_key=?", (keys[0],)).fetchone()
        title = (t[0] if t and t[0] else None) or title
    return {"date": row[0], "chamber": row[1], "title": title, "bill_key": keys[0] if keys else None}


def candidate_days(conn, bill, max_days=MAX_DAYS):
    """[(date, chamber, toc_id)] to look in, best first."""
    if bill["bill_key"]:
        out = []
        for date, chamber in conn.execute(
                "SELECT date, chamber FROM aus_bill_events WHERE bill_key=? AND stage LIKE 'Second Reading Speech%' "
                "AND date<=? ORDER BY date", (bill["bill_key"], bill["date"])):
            t = conn.execute("SELECT toc_id FROM aus_hansard_days WHERE state='nsw' AND date=? AND chamber=?",
                             (date, chamber)).fetchone()
            if t and t[0]:
                out.append((date, chamber, t[0]))
        if out:
            # the speech in the vote's own House first (each House hears its own)
            out.sort(key=lambda d: (d[1] != bill["chamber"], d[0]))
            return out
    since = (datetime.date.fromisoformat(bill["date"]) - datetime.timedelta(days=550)).isoformat()
    return [tuple(r) for r in conn.execute(
        "SELECT date, chamber, toc_id FROM aus_hansard_days WHERE state='nsw' AND date<=? AND date>=? "
        "AND toc_id IS NOT NULL ORDER BY date DESC, chamber=? DESC LIMIT ?",
        (bill["date"], since, bill["chamber"], max_days))]


def topics_for(toc, bill):
    """uids of the day's topics on this bill with a second-reading stage."""
    want = au.fold(bill["title"] or "").lower()
    out = []
    for t in toc["topics"]:
        ids = [b[0] for b in t["bills"]]
        names = [b[1].lower() for b in t["bills"]] + [(t["heading"] or "").lower()]
        on = (bill["bill_key"] and bill["bill_key"].split(":", 1)[-1] in ids) or (want and want in names)
        if on and any("second reading" in (s or "").lower() for s in t["stages"]):
            out.append(t["uid"])
    return out


def find_speech(conn, client, bill, cache, budget):
    """{label, text, url, uid} of the mover's speech, or (None, reason)."""
    days = candidate_days(conn, bill)
    if not days:
        return None, "no sitting day to look in"
    for date, chamber, toc_id in days:
        if budget():
            return None, "time budget reached"
        if toc_id not in cache:
            raw = client.get_text(au.NSW_TOC.format(id=toc_id), au.FEED, "nsw-toc-" + toc_id)
            cache[toc_id] = au.parse_nsw_toc(raw)
        for uid in topics_for(cache[toc_id], bill):
            frag = client.get_text(au.NSW_FRAGMENT.format(id=uid), au.FEED, "nsw-fragment-" + uid)
            got = speech(frag)
            if got:
                who, words = got
                label = ("the mover's second-reading speech, not the bill text ({0}, {1}, {2}, {3})"
                         .format(who or "the member in charge", chamber, date, bill["title"]))
                return {"label": label, "text": words, "url": au.NSW_HANSARD_URL.format(id=uid), "uid": uid}, None
    return None, "no second-reading speech found in {0} sitting day(s)".format(len(days))


def votes(conn, unclear_only=True):
    sql = "SELECT division_key FROM vote_verdicts WHERE cc='aus' AND division_key LIKE 'nsw:%'"
    if unclear_only:
        sql += " AND with_us_side IS NULL"
    have = {r[0] for r in conn.execute("SELECT division_key FROM amendment_text WHERE cc='aus'")}
    return [r[0] for r in conn.execute(sql) if r[0] not in have]


def main(argv=None, client=None, today=None, clock=time.monotonic):
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--all", action="store_true", help="every NSW vote with a verdict, not only the unclear")
    ap.add_argument("--budget-seconds", type=int, default=1800)
    args = ap.parse_args(argv)
    today = today or datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    client = client or guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), au.FEED)
    start = clock()
    budget = lambda: clock() - start > args.budget_seconds           # noqa: E731
    keys = votes(conn, unclear_only=not args.all)
    found, cache, missed, gaps = {}, {}, {}, 0
    stored = 0
    bills = {k: bill_of(conn, k) for k in keys}
    # A motion ("Hate Speech Legislation") has no second reading; bills keyed
    # by the Parliament's ID are found in one contents document, so first.
    keys = sorted((k for k in keys if bills[k] and re.search(r"\bBill\b", bills[k]["title"] or "", re.I)),
                  key=lambda k: (bills[k]["bill_key"] is None, k))
    for key in keys:
        bill = bills[key]
        bid = (bill["bill_key"], bill["title"])
        if bid not in found and bid not in missed:
            try:
                got, why = find_speech(conn, client, bill, cache, budget)
            except FetchError as e:
                got, why = None, au._cause(e)
            if got:
                found[bid] = got
            else:
                missed[bid] = why
        got = found.get(bid)
        if not got:
            continue
        lk = amendtext.Lookup("ok", refs=[got["uid"]], texts=[amendtext.entry(
            got["label"], "speech", "nsw-speech#" + got["uid"], got["url"], got["text"], got["text"],
            purpose_chars=SPEECH_CHARS)])
        amendtext.store(conn, "aus", key, lk, today, VERSION)
        conn.commit()
        stored += 1
    conn.commit()
    for (bk, title), why in missed.items():
        au._gap(conn, today, "NSW mover's speech for {0}: {1}".format(title, why))
        gaps += 1
    conn.commit()
    print("nsw-mover-speech: {0} vote(s) without a text; {1} bill(s) with a speech, {2} without; {3} vote(s) "
          "given the speech".format(len(keys), len(found), len(missed), stored))
    return 0


if __name__ == "__main__":
    sys.exit(main())
